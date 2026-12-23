# -*- coding: utf-8 -*-
"""VMware 가상화 보안점검 서버. 등록한 vCenter · NSX에는 읽기 조회만 한다. 장비 암호는 점검하는 동안 메모리에만 두고 저장하지 않는다."""
import base64, datetime as dt, gzip, hashlib, hmac, json, os, re, secrets, socket, ssl, struct, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import quote
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../vendor')]
import assist, baseline, collect, figs, i18n, mgmt, model, net, report, rules, summary, upgrade
DATA = os.environ.get('SC_DATA') or os.path.join(HERE, '../var'); os.makedirs(DATA, mode=0o700, exist_ok=True)
CERT, KEY = os.environ.get('SC_CERT'), os.environ.get('SC_KEY'); BIND, PORT = os.environ.get('SC_BIND', '127.0.0.1'), int(os.environ.get('SC_PORT', '8900'))
IDLE, LIFE = 30 * 60, 12 * 3600; LK = threading.RLock(); JOB = {}; SES = {}; BAD = {}; CACHE = {}
now = lambda: dt.datetime.now().replace(microsecond=0).isoformat(' ')
def fp(*p): return os.path.join(DATA, *p)
def rd(f, d=None):
    try: return json.load(open(fp(f), encoding='utf-8-sig'))
    except FileNotFoundError: return d
def wr(f, o):
    t = fp(f + '.new'); h = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(h, 'w', encoding='utf-8') as q: json.dump(o, q, ensure_ascii=False); q.flush(); os.fsync(q.fileno())
    os.replace(t, fp(f))
def log(who, what):
    h = os.open(fp('audit.log'), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(h, 'a', encoding='utf-8') as q: q.write('%s\t%s\t%s\n' % (now(), who, re.sub(r'[\t\r\n]', ' ', what)))
UPGRADER, UPRES = os.environ.get('SC_UPGRADER', '/usr/local/sbin/vmsec-upgrade'), os.environ.get('SC_UPRES', '/run/vmsec-upgrade/result.json')
def upinfo():
    try: r = json.load(open(UPRES, encoding='utf-8'))
    except (OSError, ValueError): r = None
    return dict(ver=summary.VERSION, can=os.path.exists(UPGRADER), pending=os.path.exists(fp('upgrade', 'pending.vup')), last=r)
UPL = threading.Lock()
ASK = {}      # 내장 AI 답변 작업. 질문 하나에 하나, 답을 받으면 10분 뒤 지운다
def local_on():
    """내장 AI를 쓰는 상태인지: 관리자가 켰고, 모델 팩이 있고, 실행기가 있다"""
    i = model.info(DATA); return bool((rd('assist.json') or {}).get('local')) and i['installed'] and i['can']
def ask_local(jid, qs, B, en, talk=False, screen='', hist=()):
    j = ASK[jid]; model.busy(1)
    try: model.start(DATA); j['ai'] = assist.llm(model.cfg(), qs, B, en, timeout=600, cap=6000, out=500, talk=talk, screen=screen, hist=hist)
    except Exception as x: j['note'] = '내장 AI에서 답을 받지 못해 내장 자료의 답만 표시합니다.'; log('server', '내장 AI 실패: %s' % (str(x) if isinstance(x, model.Bad) else type(x).__name__))
    finally: model.busy(-1); j['done'] = True; j['at'] = time.time()
BASEERR = baseline.load(DATA)      # 저장된 점검 기준 갱신 파일을 다시 확인해서 쓴다
if BASEERR: log('server', '점검 기준 갱신 파일을 쓰지 않음: ' + BASEERR)
def kdf(pw, salt): return hashlib.scrypt(pw.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=2**26).hex()
def pwbad(pw): return '암호는 10자 이상이어야 합니다.' if len(pw) < 10 else '영문, 숫자, 특수문자를 모두 넣어야 합니다.' if not all(re.search(x, pw) for x in ('[A-Za-z]', r'\d', r'[^A-Za-z0-9]')) else '암호가 너무 깁니다.' if len(pw) > 200 else ''
# 계정: auth.json 맨 위가 기본 관리자(admin), users 아래가 필요할 때 만드는 로컬 사용자. 2단계 인증(TOTP, RFC 6238: HMAC-SHA1, 30초, 6자리)은 모든 계정에 필수이고 SC_MFA=0(시험용)일 때만 끈다
MFA = os.environ.get('SC_MFA', '1') != '0'; UNAME = re.compile(r'[a-z][a-z0-9._-]{2,31}$'); USED = {}; PEND = {}
def acct(n):
    a = rd('auth.json') or {}; return (a if a.get('hash') else None) if n == 'admin' else (a.get('users') or {}).get(n)
def put_acct(n, **kw):      # kw가 없으면 계정을 지운다
    with LK:
        a = rd('auth.json') or {}; u = a.setdefault('users', {}); keep = kw.pop('_keep', 0)
        if n == 'admin': a.update(kw)
        elif kw: u.setdefault(n, {}).update(kw)
        else: u.pop(n, None)
        wr('auth.json', a)
        for i in [i for i, x in SES.items() if x.get('name', 'admin') == n and not keep]: SES.pop(i, None)
def setpw(pw, n='admin', **kw):
    s = secrets.token_bytes(16); put_acct(n, salt=s.hex(), hash=kdf(pw, s), **kw)
def checkpw(pw, n='admin'):      # 없는 계정도 같은 계산을 해서 응답 시간이 같게 한다
    a = acct(n) or {}; h = kdf(pw, bytes.fromhex(a.get('salt', '00' * 16))); return bool(a.get('hash')) and hmac.compare_digest(h, a['hash'])
def totp(sec, step):
    h = hmac.new(base64.b32decode(sec + '=' * (-len(sec) % 8)), struct.pack('>Q', step), 'sha1').digest(); o = h[-1] & 15
    return '%06d' % ((struct.unpack('>I', h[o:o + 4])[0] & 0x7fffffff) % 1000000)
def otp_ok(n, code, sec):      # 앞뒤 30초까지 받는다. 한 번 쓴 코드는 다시 받지 않는다
    code = re.sub(r'\s', '', str(code or '')); t = int(time.time() // 30)
    if not sec or not re.fullmatch(r'\d{6}', code): return False
    with LK:
        for st in (t - 1, t, t + 1):
            if st > USED.get((n, sec), 0) and hmac.compare_digest(totp(sec, st), code): USED[(n, sec)] = st; return True
    return False
def need_of(n):
    a = acct(n) or {}; return 'pw' if a.get('must') else 'mfa' if MFA and not a.get('totp') else ''
def envs(): return rd('envs.json', {})
HOST = re.compile(r'(?=.{1,253}$)[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$')
def result(k):
    f, a = fp(k + '.json'), fp(k + '-answers.json')
    if not os.path.exists(f): return None
    s = (os.stat(f).st_mtime_ns, os.stat(a).st_mtime_ns if os.path.exists(a) else 0)
    with LK:
        c = CACHE.get(k); kl = CACHE.setdefault(k + ':lock', threading.Lock())
    if c and c[0] == s: return c[1]
    with kl:      # 큰 환경의 판정은 몇 초 걸린다. 그동안 로그인과 다른 환경 조회가 멈추지 않게 전체 잠금 밖에서 계산한다
        with LK: c = CACHE.get(k)
        if c and c[0] == s: return c[1]
        r = rules.evaluate(rd(k + '.json'), rd(k + '-answers.json', {}))
        with LK: CACHE[k] = (s, r)
        return r
def result_en(k, r):      # 판정 결과를 영문으로 바꾼 사본. 장비 이름과 사용자가 적은 글은 그대로 둔다
    with LK: c = CACHE.get(k + ':en')
    if c and c[0] is r: return c[1]
    x = tr_of(k, r).walk(r, ('ans', 'form')); 
    with LK: CACHE[k + ':en'] = (r, x)
    return x
def figs_of(k, r, en):      # 보안 강화 그림. 언어마다 따로 그려 둔다
    c = k + ':fig:' + ('en' if en else 'ko')
    with LK: z = CACHE.get(c)
    if z and z[0] is r: return z[1]
    x = figs.build(r, tr_of(k, r) if en else None)['svg']
    with LK: CACHE[c] = (r, x)
    return x
def tr_of(k, r, *more):
    a = rd(k + '-answers.json', {}); return i18n.T(i18n.names([rd(k + '.json'), envs().get(k), a.get('_report'), [v.get('note') for v in a.values()], *more]))
STEPS = ('vCenter에 접속', '가상 머신 목록', 'ESX 호스트', '권한과 이벤트', 'vCenter 설정', 'vCenter 관리 화면(5480)', 'NSX 설정', '관리 제품')
def steps(e): return [s for s in STEPS if (s != 'NSX 설정' or e.get('nsx')) and (s != '관리 제품' or e.get('mg'))]
def snap(r):      # 점검 이력 한 건: 항목마다 결과만 남긴다(장비 값과 대상 이름은 남기지 않는다)
    return dict(at=r['at'], version=r['version'], build=r['build'], hosts=r['hosts'], vms=r['vms'], cnt=r['cnt'], vcnt=r['vcnt'], kcnt=r['kcnt'], score=(lambda z: dict(s=z['score'], g=z['grade'], p0=z['pc']['P0']['fail']) if z else None)(r.get('score')),
        st={i['id']: i['status'] for i in r['items']}, vs={a['id']: a['s'] for a in r['advs']}, ks={x['code']: x['s'] for x in r['kisa']})
def keep(k):      # 최근 20번까지 보관
    r = result(k)
    with LK: z = [x for x in rd(k + '-history.json', []) if x['at'] != r['at']] + [snap(r)]; wr(k + '-history.json', z[-20:])
def scan(k, e, who):
    j = JOB[k]; SP = steps(e)
    try:
        d = collect.run(e, lambda m: j.update(msg=m, no=next((i for i, t in enumerate(SP) if m.startswith(t)), j.get('no', 0))), lambda: j.get('stop'))
        with LK:
            if k not in envs(): raise collect.Stop('환경이 삭제되어 결과를 저장하지 않았습니다.')
            wr(k + '.json', d)
        keep(k)
        sk = [h['name'] for h in d['hosts'] if 'skip' in h]; w = []
        if sk: w.append('ESX %d대는 읽지 못했습니다(%s)' % (len(sk), ', '.join(sk[:3])))
        if d['vmskip']: w.append('VM %d대는 읽지 못했습니다' % d['vmskip'])
        if d['nsxerr']: w.append(d['nsxerr'])
        if d.get('vsanerr'): w.append(d['vsanerr'])
        w += ['%s(%s): %s' % (mgmt.name(m['k']), m['host'], m['err'].rstrip('.')) for m in d.get('mg') or [] if m['err']]
        JOB[k] = dict(run=False, msg='', warn='. '.join(w)); log(who, '점검 완료: ' + e['name'])
    except (collect.Stop, net.CertChanged) as x: JOB[k] = dict(run=False, msg=str(x)); log(who, '점검 실패: %s, %s' % (e['name'], x))
    except OSError as x: JOB[k] = dict(run=False, msg='vCenter에 접속하지 못했습니다. 주소와 방화벽(443)을 확인하십시오. (%s)' % type(x).__name__); log(who, '점검 실패: %s, %r' % (e['name'], x))
    except Exception as x: JOB[k] = dict(run=False, msg='점검 중 오류가 났습니다: %s %s' % (type(x).__name__, str(x)[:200])); log(who, '점검 오류: %s, %r' % (e['name'], x))
MIME = dict(js='text/javascript; charset=utf-8', css='text/css; charset=utf-8', svg='image/svg+xml', woff2='font/woff2')
STATIC = {'/app.js': (os.path.join(HERE, 'app.js'), MIME['js'])}      # 시작할 때 만든 목록에 있는 파일만 보낸다
for d0, _, fs in os.walk(os.path.join(HERE, 'static')):
    for f0 in fs:
        if f0.rsplit('.', 1)[-1] in MIME: STATIC['/' + os.path.relpath(os.path.join(d0, f0), HERE).replace(os.sep, '/')] = (os.path.join(d0, f0), MIME[f0.rsplit('.', 1)[-1]])
class Bad(Exception): pass
class H(BaseHTTPRequestHandler):
    timeout = 60; server_version = 'SecurityCheck'; sys_version = ''
    def log_message(self, *a): pass
    def send(self, code, body, ct='application/json; charset=utf-8', extra=()):
        if code >= 400 and isinstance(body, dict) and body.get('msg') and self.en(): body = dict(body, msg=i18n.tr(body['msg'], False))
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode(); self.send_response(code)
        if len(b) > 2000 and 'gzip' in self.headers.get('Accept-Encoding', ''): b = gzip.compress(b, 4); self.send_header('Content-Encoding', 'gzip')
        for k, v in (('Content-Type', ct), ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'), ('X-Frame-Options', 'DENY'), ('Referrer-Policy', 'no-referrer'),
                     ('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'"), *([('Strict-Transport-Security', 'max-age=31536000')] if CERT else []), *extra, ('Content-Length', str(len(b)))): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def ck(self, n):
        try: c = SimpleCookie(self.headers.get('Cookie', '')).get(n); return c and c.value
        except Exception: return None
    def sid(self): return self.ck('sc')
    def en(self): return self.ck('lang') != 'ko'
    def user(self, touch=True):
        with LK:
            i = self.sid(); s = SES.get(i); t = time.time()
            if not s or t - s['at'] > IDLE or t - s['born'] > LIFE: SES.pop(i, None); return None
            if touch: s['at'] = t
            return s.get('name', 'admin') + '@' + self.client_address[0]
    def name(self):
        with LK: return (SES.get(self.sid()) or {}).get('name', 'admin')
    def cookie(self, v, age): return ('Set-Cookie', 'sc=%s; Path=/; HttpOnly; SameSite=Strict; Max-Age=%d%s' % (v, age, '; Secure' if CERT else ''))
    def do_GET(self):
        p = self.path.split('?')[0]
        if p in ('/', '/index.html'): 
            t = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read(); return self.send(200, (i18n.source(t).replace('lang="ko"', 'lang="en"') if self.en() else t).encode(), 'text/html; charset=utf-8')
        if p == '/app.js' and self.en(): return self.send(200, i18n.source(open(STATIC[p][0], encoding='utf-8').read()).encode(), STATIC[p][1])
        if p in STATIC: return self.send(200, open(STATIC[p][0], 'rb').read(), STATIC[p][1])
        if p == '/oss':
            f = os.path.join(HERE, '../THIRD-PARTY.txt'); return self.send(200, open(f, 'rb').read() if os.path.exists(f) else b'', 'text/plain; charset=utf-8')
        if p == '/api/me':
            ok = bool(self.user()); n = self.name() if ok else ''
            return self.send(200, dict(ok=ok, setup=acct('admin') is None, ver=summary.VERSION, n=[rules.advisories.DB['n'], len(rules.SCG), 25], name=n, admin=n == 'admin', need=need_of(n) if ok else '', mfa=MFA, base=baseline.info() if ok else None, js=int(os.path.getmtime(STATIC['/app.js'][0]))))      # js = 화면 코드의 판. 열어 둔 화면이 옛 판이면 화면이 스스로 다시 읽는다(업그레이드 뒤)
        if not self.user(touch=not p.startswith('/api/job/')): return self.send(401, {})
        if need_of(self.name()): return self.send(403, {'need': need_of(self.name())})      # 암호 변경과 2단계 인증 등록을 마치기 전에는 다른 화면을 쓸 수 없다
        if p == '/api/users':
            if self.name() != 'admin': return self.send(403, {})
            a = rd('auth.json') or {}; return self.send(200, [dict(name=n, admin=n == 'admin', mfa=bool(u.get('totp')), off=bool(u.get('off')), must=bool(u.get('must')), last=u.get('last', ''), made=u.get('made', '')) for n, u in [('admin', a)] + sorted((a.get('users') or {}).items())])
        if p == '/api/envs': return self.send(200, [dict(key=k, **{x: v.get(x, '') for x in ('name', 'vc', 'user', 'nsx', 'nsxuser', 'grp')}, mg=[{x: m[x] for x in ('k', 'host', 'user')} for m in v.get('mg') or []], done=os.path.exists(fp(k + '.json')), at=(h := (rd(k + '-history.json', []) or [{}])[-1]).get('at', ''), last={x: h[x] for x in ('version', 'hosts', 'vms', 'cnt', 'vcnt', 'kcnt') if x in h}) for k, v in sorted(envs().items(), key=lambda z: z[1]['name'])])
        if p == '/api/upgrade': return self.send(200, upinfo()) if self.name() == 'admin' else self.send(403, {})
        if p == '/api/model': return self.send(200, dict(model.info(DATA), on=bool((rd('assist.json') or {}).get('local')))) if self.name() == 'admin' else self.send(403, {})
        if p.startswith('/api/askjob/'):
            j = ASK.get(p.rsplit('/', 1)[-1])
            if not j or j['who'] != self.name(): return self.send(404, {})
            return self.send(200, dict(done=j['done'], ai=j.get('ai', ''), note=i18n.tr(j.get('note', '')) if self.en() else j.get('note', ''), state=model.state()))
        if p == '/api/assist': c = rd('assist.json') or {}; return self.send(200, dict(on=bool(c.get('on') and c.get('url')), local=local_on(), url=c.get('url', ''), model=c.get('model', ''), verify=c.get('verify', True), key=bool(c.get('key'))) if self.name() == 'admin' else dict(on=bool(c.get('on') and c.get('url')), local=local_on()))
        if p == '/api/audit':
            try: L = open(fp('audit.log'), encoding='utf-8').read().splitlines()[-500:]
            except FileNotFoundError: L = []
            L = [x.split('\t', 2) for x in reversed(L)]; return self.send(200, [[i18n.tr(y, False) if j else y for j, y in enumerate(x)] for x in L] if self.en() else L)
        k = p.rsplit('/', 1)[-1]
        if k not in envs(): return self.send(404, {})
        if p.startswith('/api/history/'): return self.send(200, rd(k + '-history.json', []))
        if p.startswith('/api/job/'): j = JOB.get(k, {}); f = i18n.tr if self.en() else str; return self.send(200, dict(run=bool(j.get('run')), msg=f(j.get('msg', '')), warn=f(j.get('warn', '')), no=j.get('no', 0), steps=[f(x) for x in steps(envs()[k])]))
        if p.startswith('/api/result/'):
            r = result(k); return self.send(200, dict(result_en(k, r) if self.en() else r, figs=figs_of(k, r, self.en()), form=rd(k + '-answers.json', {}).get('_report', {}))) if r else self.send(404, {})
        self.send(404, {})
    def do_PUT(self):
        """모델 팩 올리기. 크기가 커서 본문을 메모리에 두지 않고 읽으면서 디스크에 쓴다. 기본 관리자(admin)만 한다."""
        self.close_connection = True; o = self.headers.get('Origin'); who = self.user()
        try: n = int(self.headers.get('Content-Length') or 0)
        except ValueError: n = 0
        def no(code, body):      # 작은 본문은 읽고 답한다(읽지 않고 끊으면 보내는 쪽이 답을 받지 못한다)
            if 0 < n <= 16 << 20: self.rfile.read(n)
            return self.send(code, body)
        if self.path.split('?')[0] != '/api/model': return no(404, {})
        if self.headers.get('X-Scan') != '1' or (o and o.split('://', 1)[-1] != self.headers.get('Host')): return no(403, {})
        if not who: return no(401, {})
        me = who.split('@')[0]
        if need_of(me): return no(403, {'need': need_of(me)})
        if me != 'admin': return no(403, {'msg': '관리자만 할 수 있습니다.'})
        if not UPL.acquire(False): return self.send(409, {'msg': '다른 모델 팩을 올리는 중입니다.'})
        try: m = model.install(DATA, self.rfile, n, now())
        except model.Bad as x: log(who, '모델 팩 거부: ' + str(x)); return self.send(400, {'msg': str(x)})
        except Exception as x: log('server', '모델 팩 처리 오류: %s' % repr(x)); return self.send(500, {'msg': '처리하지 못했습니다. 오류 내용은 감사 기록에 남겼습니다.'})
        finally: UPL.release()
        log(who, '모델 팩 설치: %s %s, %s GB, SHA-256 %s, 라이선스 %s, 출처 %s, 라이선스 파일 %s' % (m['name'], m['version'], '%.2f' % (m['size'] / (1 << 30)), m['sha256'], m['license'] or '-', m['source_url'] or '-', '있음' if m['licfile'] else '없음'))
        return self.send(200, dict(model.info(DATA), on=bool((rd('assist.json') or {}).get('local'))))
    def do_POST(self):
        try: n = int(self.headers.get('Content-Length') or 0)
        except ValueError: n = -1
        if not 0 <= n <= ({'/api/baseline': 2 << 20, '/api/upgrade': 96 << 20}.get(self.path.split('?')[0], 20000)): self.close_connection = True; return self.send(413, {'msg': '파일이 너무 큽니다.'})
        b = self.rfile.read(n); o = self.headers.get('Origin')
        if self.headers.get('X-Scan') != '1' or (o and o.split('://', 1)[-1] != self.headers.get('Host')): return self.send(403, {})
        try:
            q = json.loads(b or b'{}')
            if not isinstance(q, dict): raise ValueError
        except ValueError: return self.send(400, {'msg': '요청 형식이 맞지 않습니다.'})
        try: return self.post(self.path, q)
        except Bad as x: return self.send(400, {'msg': str(x)})
        except Exception as x: log('server', '처리 오류: %s %r' % (self.path, x)); return self.send(500, {'msg': '처리하지 못했습니다. 오류 내용은 감사 기록에 남겼습니다.'})
    def post(self, p, q):
        S = lambda k, m=200: str(q.get(k) or '').strip()[:m]; ip = self.client_address[0]
        if p in ('/api/login', '/api/setup'):
            pw = str(q.get('pw') or '')[:300]; n = 'admin' if p == '/api/setup' else S('id', 64).lower()
            if p == '/api/setup':      # 암호가 아직 없는 처음 한 번만
                with LK:
                    if acct('admin') is not None: return self.send(403, {'msg': '이미 설정되었습니다.'})
                    if pwbad(pw): raise Bad(pwbad(pw))
                    setpw(pw)
                log('admin@' + ip, '관리자 암호 설정')
            with LK: c, t = BAD.get(ip, (0, 0))
            if c >= 5 and time.time() - t < 600: return self.send(429, {'msg': '로그인에 5번 실패했습니다. 10분 뒤에 다시 시도하십시오.'})
            a = acct(n) or {}; bad = lambda: BAD.__setitem__(ip, ((c if time.time() - t < 600 else 0) + 1, time.time()))
            if not checkpw(pw, n) or a.get('off'):
                with LK: bad()
                log((n if a else '알 수 없는 아이디') + '@' + ip, '로그인 실패'); return self.send(401, {'msg': '아이디 또는 암호가 맞지 않습니다.'})
            if MFA and a.get('totp'):
                if not S('otp', 12): return self.send(401, {'mfa': 1, 'msg': ''})
                if not otp_ok(n, S('otp', 12), a['totp']):
                    with LK: bad()
                    log(n + '@' + ip, '로그인 실패(인증 코드)'); return self.send(401, {'mfa': 1, 'msg': '인증 코드가 맞지 않습니다. 휴대폰의 시간이 맞는지 확인하고 지금 표시된 코드를 입력하십시오.'})
            i = secrets.token_urlsafe(32); put_acct(n, last=now(), _keep=1)
            with LK: BAD.pop(ip, None); SES[i] = dict(at=time.time(), born=time.time(), name=n)
            log(n + '@' + ip, '로그인'); return self.send(200, {}, extra=[self.cookie(i, LIFE)])
        who = self.user(); me = self.name()
        if not who: return self.send(401, {})
        if p == '/api/logout':
            with LK: SES.pop(self.sid(), None)
            log(who, '로그아웃'); return self.send(200, {}, extra=[self.cookie('', 0)])
        if p == '/api/password':
            pw = str(q.get('pw') or '')[:300]
            if not checkpw(str(q.get('old') or '')[:300], me): raise Bad('현재 암호가 맞지 않습니다.')
            if pwbad(pw): raise Bad(pwbad(pw))
            if checkpw(pw, me): raise Bad('현재 암호와 다른 암호를 사용하십시오.')
            setpw(pw, me, must=0)
            log(who, '암호 변경'); return self.send(200, {}, extra=[self.cookie('', 0)])
        if p == '/api/mfa':      # 내 2단계 인증. begin: 새 키 발급(이미 등록했으면 지금 코드 확인), confirm: 앱에 표시된 코드로 등록 완료
            a = acct(me); do = S('do')
            if do == 'begin':
                if a.get('totp') and not otp_ok(me, S('code', 12), a['totp']): raise Bad('인증 코드가 맞지 않습니다.')
                sec = base64.b32encode(secrets.token_bytes(20)).decode().rstrip('=')
                with LK: PEND[me] = (sec, time.time() + 600)
                return self.send(200, dict(secret=sec, uri='otpauth://totp/%s:%s?secret=%s&issuer=%s&algorithm=SHA1&digits=6&period=30' % (quote('Security Assessment'), quote(me), sec, quote('Security Assessment'))))
            if do == 'confirm':
                with LK: sec, exp = PEND.get(me, ('', 0))
                if time.time() > exp: raise Bad('등록 시간이 지났습니다. 처음부터 다시 진행하십시오.')
                if not otp_ok(me, S('code', 12), sec): raise Bad('인증 코드가 맞지 않습니다. 휴대폰의 시간이 맞는지 확인하고 지금 표시된 코드를 입력하십시오.')
                put_acct(me, totp=sec, _keep=1)
                with LK: PEND.pop(me, None)
                log(who, '2단계 인증 등록'); return self.send(200, {})
            raise Bad('요청 형식이 맞지 않습니다.')
        if need_of(me): return self.send(403, {'need': need_of(me)})
        if p == '/api/upgrade':      # 제품 업그레이드 파일을 확인해 맡겨 둔다. 교체는 root로 도는 vmsec-upgrade 가 다시 확인한 뒤 한다
            if who.split('@')[0] != 'admin': return self.send(403, {'msg': '관리자만 할 수 있습니다.'})
            if not os.path.exists(UPGRADER): raise Bad('이 실행 환경에서는 제품 업그레이드를 할 수 없습니다. 어플라이언스에서만 할 수 있습니다.')
            if any(j.get('run') for j in JOB.values()): raise Bad('점검이 실행 중입니다. 점검이 끝난 뒤 다시 시도하십시오.')
            raw = str(q.get('file') or '').encode()
            try: man, _ = upgrade.read(raw, summary.VERSION)
            except upgrade.Bad as x: log(who, '제품 업그레이드 거부: ' + str(x)); raise Bad(str(x))
            os.makedirs(fp('upgrade'), 0o700, exist_ok=True); t = fp('upgrade', 'pending.vup.new'); h = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(h, 'wb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())
            log(who, '제품 업그레이드 시작: %s → %s' % (summary.VERSION, man['version'])); os.replace(t, fp('upgrade', 'pending.vup')); return self.send(200, man)
        if p == '/api/baseline':      # 점검 기준 갱신. 기본 관리자(admin)만 한다
            if who.split('@')[0] != 'admin': return self.send(403, {'msg': '관리자만 할 수 있습니다.'})
            if any(j.get('run') for j in JOB.values()): raise Bad('점검이 실행 중입니다. 점검이 끝난 뒤 다시 시도하십시오.')
            b0 = baseline.info()['made']
            try:
                with LK: i = baseline.drop(DATA) if q.get('do') == 'drop' else baseline.put(DATA, str(q.get('file') or '').encode()); CACHE.clear()
            except baseline.Bad as x: log(who, '점검 기준 갱신 거부: ' + str(x)); raise Bad(str(x))
            log(who, ('점검 기준 되돌림: %s → %s (보안 권고 %d건)' if q.get('do') == 'drop' else '점검 기준 갱신: %s → %s (보안 권고 %d건)') % (b0, i['made'], i['n'])); return self.send(200, i)
        if p == '/api/model':      # 내장 AI 켜기, 끄기, 모델 지우기. 기본 관리자(admin)만 한다
            if me != 'admin': return self.send(403, {'msg': '관리자만 할 수 있습니다.'})
            do = S('do'); c = rd('assist.json') or {}; i = model.info(DATA)
            if do == 'on':
                if not i['can']: raise Bad('이 실행 환경에는 내장 AI 실행기가 없습니다.')
                if not i['installed']: raise Bad('모델 팩을 먼저 올리십시오.')
                if i['addcpu'] or i['addgb']: raise Bad('이 VM의 자원이 모자랍니다. vCPU %d개, 메모리 %d GB를 더한 뒤 다시 켜십시오.' % (i['addcpu'], i['addgb']))
                c['local'] = True; c['on'] = False; wr('assist.json', c); log(who, '내장 AI 사용: %s' % i['name'])
            elif do == 'off': c['local'] = False; wr('assist.json', c); model.stop(); log(who, '내장 AI 사용 안 함')
            elif do == 'drop': c['local'] = False; wr('assist.json', c); model.drop(DATA); log(who, '모델 팩 삭제: %s' % (i['name'] or '-'))
            else: raise Bad('요청 형식이 맞지 않습니다.')
            return self.send(200, dict(model.info(DATA), on=bool(c.get('local'))))
        if p == '/api/assist':      # AI 모델 연결 설정. 기본 관리자(admin)만 한다. 키는 저장만 하고 다시 내보내지 않는다
            if me != 'admin': return self.send(403, {'msg': '관리자만 할 수 있습니다.'})
            u = S('url', 300); c = rd('assist.json') or {}
            if u and not re.fullmatch(r'https?://[A-Za-z0-9.\-\[\]:]+(/[\w./\-]*)?', u): raise Bad('주소는 http:// 또는 https://로 시작하는 서버 주소여야 합니다.')
            c = dict(on=bool(q.get('on')) and bool(u), url=u, model=S('model', 100), verify=q.get('verify') is not False, key=str(q.get('key') or '')[:400] or (c.get('key', '') if q.get('keep') and u == c.get('url') else ''), local=bool(c.get('local')) and not (bool(q.get('on')) and bool(u)))
            if not c['local']: model.stop()
            wr('assist.json', c); log(who, ('AI 모델 연결 사용: %s' if c['on'] else 'AI 모델 연결 사용 안 함: %s') % (u or '-')); return self.send(200, {})
        if p.startswith('/api/ask/'):      # Assistant. 어플라이언스 안의 자료로 답하고, AI 모델 연결을 켰으면 같은 근거를 모델이 문장으로 정리한다
            k = p.rsplit('/', 1)[-1]; r = result(k) if k in envs() else None; qs = S('q', 500); en = self.en(); t = (tr_of(k, r) if r else i18n.T()) if en else None; tab = S('tab', 20); B = assist.answer(qs, r, t, tab); scr = assist.screen_of(tab, en); hist = [x for x in (q.get('h') if isinstance(q.get('h'), list) else [])[-3:] if isinstance(x, dict)]; CTX = B; B = [{k: v for k, v in b.items() if k != 'full'} for b in B if not b.get('ctx')] or [dict(talk=1, p=[])]; c = rd('assist.json') or {}; mode = 'basic'; note = ''; talk = bool(B and B[0].get('talk'))      # 인사나 자료가 없는 질문. AI가 있으면 근거 없이 짧게 받는다
            if local_on() and qs:
                jid = secrets.token_urlsafe(12); ASK[jid] = dict(who=me, done=False)
                for x in [x for x, j in ASK.items() if j.get('at') and time.time() - j['at'] > 600]: ASK.pop(x, None)
                threading.Thread(target=ask_local, args=(jid, qs, CTX, en, talk, scr, hist), daemon=True).start()
                log(who, 'Assistant 질문(내장 AI)'); return self.send(200, dict(mode='local', job=jid, state=model.state(), note='', talk=talk and B[0].get('talk') == 1, blocks=B))
            if c.get('on') and c.get('url') and qs:
                try: txt = assist.llm(c, qs, CTX, en, talk=talk, screen=scr, hist=hist); B = [dict(ai=txt, talk=1)] if talk and B[0].get('talk') == 1 else [dict(ai=txt)] + B; mode = 'ai'
                except Exception as x: note = 'AI 모델 서버에서 답을 받지 못해 내장 자료의 답만 표시합니다.'; log('server', 'AI 모델 연결 실패: %s' % type(x).__name__)
            log(who, 'Assistant 질문(AI 모델)' if mode == 'ai' else 'Assistant 질문(내장 자료)'); return self.send(200, dict(mode=mode, note=note, blocks=B))
        if p == '/api/users':      # 로컬 사용자 관리. 기본 관리자(admin)만 한다
            if me != 'admin': return self.send(403, {'msg': '관리자만 할 수 있습니다.'})
            do, n = S('do'), S('name', 64).lower(); pw = str(q.get('pw') or '')[:300]
            if do == 'add':
                if not UNAME.match(n) or n == 'admin': raise Bad('아이디는 영문 소문자로 시작하고 영문 소문자, 숫자, 마침표, 밑줄, 빼기 기호를 써서 3~32자로 정합니다.')
                if acct(n): raise Bad('이미 있는 아이디입니다.')
                if len((rd('auth.json') or {}).get('users') or {}) >= 20: raise Bad('사용자는 20명까지 만들 수 있습니다.')
                if pwbad(pw): raise Bad(pwbad(pw))
                setpw(pw, n, must=1, totp='', off=0, made=now(), last=''); log(who, '사용자 추가: ' + n); return self.send(200, {})
            if n == 'admin' or not acct(n): raise Bad('없는 사용자입니다.')
            if do == 'pw':
                if pwbad(pw): raise Bad(pwbad(pw))
                setpw(pw, n, must=1); log(who, '사용자 암호 초기화: ' + n)
            elif do == 'mfa': put_acct(n, totp=''); log(who, '사용자 2단계 인증 초기화: ' + n)
            elif do in ('off', 'on'): put_acct(n, off=int(do == 'off')); log(who, '사용자 %s: %s' % ('사용 중지' if do == 'off' else '사용 재개', n))
            elif do == 'del': put_acct(n); log(who, '사용자 삭제: ' + n)
            else: raise Bad('요청 형식이 맞지 않습니다.')
            return self.send(200, {})
        if p in ('/api/peer', '/api/env'):
            e = {k: S(k) for k in ('name', 'vc', 'user', 'nsx', 'nsxuser')}
            if not (e['name'] and e['vc'] and e['user']): raise Bad('환경 이름, vCenter 주소, 사용자 이름을 채워 주십시오.')
            if '@' not in e['user'] and '\\' not in e['user']: raise Bad('vCenter 사용자 이름은 계정@도메인 형식으로 적어 주십시오.')
            e['grp'] = S('grp', 80); e['mg'] = []
            for m in (q.get('mg') if isinstance(q.get('mg'), list) else [])[:20]:
                m = {x: str(m.get(x) or '').strip()[:200] for x in ('k', 'host', 'user', 'pin')} if isinstance(m, dict) else {}
                if m.get('k') not in mgmt.KIND: raise Bad('관리 제품 형식이 맞지 않습니다.')
                if not HOST.match(m['host']) or not m['user']: raise Bad('%s의 주소와 계정을 채워 주십시오. 주소는 https:// 없이 적습니다.' % mgmt.name(m['k']))
                if m['pin'] and not re.fullmatch('[0-9a-f]{64}', m['pin']): raise Bad('인증서 지문 형식이 맞지 않습니다.')
                e['mg'].append(m)
            for k, t in (('vc', 'vCenter'), ('nsx', 'NSX Manager')):
                if e[k] and not HOST.match(e[k]): raise Bad(t + ' 주소는 https:// 없이 이름이나 IP만 적어 주십시오.')
            if e['nsx'] and not e['nsxuser']: raise Bad('NSX 사용자 이름을 채워 주십시오.')
            if p == '/api/peer':
                for k, t in (('vc', 'vCenter'), ('nsx', 'NSX Manager')):
                    if e[k]:
                        try: e['pin' if k == 'vc' else 'nsxpin'] = net.peer(e[k])
                        except OSError as x: raise Bad('%s(%s)에 접속하지 못했습니다. 주소와 방화벽(443)을 확인하십시오. (%s)' % (t, e[k], type(x).__name__))
                for m in e['mg']:
                    try: m['pin'] = net.peer(m['host'], mgmt.KIND[m['k']][1])
                    except OSError as x: raise Bad('%s(%s)에 접속하지 못했습니다. 주소와 방화벽(%d)을 확인하십시오. (%s)' % (mgmt.name(m['k']), m['host'], mgmt.KIND[m['k']][1], type(x).__name__))
                try: e['ldappin'] = net.peer(e['vc'], 636, 5)
                except OSError: e['ldappin'] = ''
                return self.send(200, e)
            for k in ('pin', 'nsxpin', 'ldappin'):
                e[k] = S(k)
                if e[k] and not re.fullmatch('[0-9a-f]{64}', e[k]): raise Bad('인증서 지문 형식이 맞지 않습니다.')
            if not e['pin'] or (e['nsx'] and not e['nsxpin']) or any(not m['pin'] for m in e['mg']): raise Bad('인증서 지문을 먼저 확인해 주십시오.')
            k = S('key')
            with LK:
                a = envs()
                if k and k not in a: raise Bad('이미 삭제된 환경입니다.')
                if any(v['name'] == e['name'] and x != k for x, v in a.items()): raise Bad('같은 이름의 환경이 있습니다.')
                if not k and len(a) >= 50: raise Bad('환경은 50개까지 등록할 수 있습니다.')
                k = k or 'e' + secrets.token_hex(6); a[k] = e; wr('envs.json', a)
            log(who, '환경 저장: %s (%s)' % (e['name'], e['vc'])); return self.send(200, {'key': k})
        if p == '/api/discover':      # SDDC Manager에서 도메인과 vCenter, NSX 목록을 가져온다. 암호는 저장하지 않는다
            h, u, w = S('host'), S('user'), str(q.get('pw') or '')[:300]
            if not HOST.match(h) or not u: raise Bad('SDDC Manager 주소와 계정을 채워 주십시오.')
            if not S('pin'):
                try: return self.send(200, dict(pin=net.peer(h)))
                except OSError as x: raise Bad('SDDC Manager(%s)에 접속하지 못했습니다. 주소와 방화벽(443)을 확인하십시오. (%s)' % (h, type(x).__name__))
            if not re.fullmatch('[0-9a-f]{64}', S('pin')) or not w: raise Bad('암호를 넣어 주십시오.')
            o = mgmt.read(dict(k='sddc', host=h, user=u, pin=S('pin')), w); log(who, 'VCF 도메인 조회: %s, %s' % (h, o['err'] or '완료'))
            if o['err']: raise Bad(o['err'])
            if not o['v'].get('domains'): raise Bad('도메인 목록을 읽지 못했습니다. 계정 권한을 확인하십시오.')
            return self.send(200, dict(ver=o['ver'], domains=o['v']['domains']))
        if p == '/api/sitereport':
            m = {x: S(x, 80) for x in ('customer', 'target', 'org', 'date')}; a = envs()
            if not all(m.values()): raise Bad('빈 칸을 모두 채워 주십시오.')
            m['style'] = S('style') if S('style') in report.STYLES else 'navy'
            L = [(e['name'], e.get('grp', ''), result(x)) for x, e in sorted(a.items(), key=lambda z: (z[1].get('grp', ''), z[1]['name'])) if result(x)]
            if not L: raise Bad('점검 결과가 없습니다.')
            en = S('lang') != 'ko'; t = i18n.T(i18n.names([m, a] + [rd(x + '.json') for x in a])) if en else None
            b = report.pdf(None, m, t, report.site(L, m)); name = re.sub(r'[\\/:*?"<>|\s]+', '-', ('VMware-Security-Assessment-Site-Report-%s-%s.pdf' if en else 'VMware-가상화-보안점검-통합보고서-%s-%s.pdf') % (m['customer'], m['date']))
            log(who, '통합 보고서 다운로드: 환경 %d개' % len(L)); return self.send(200, b, 'application/octet-stream', [('X-Name', quote(name))])
        k = p.rsplit('/', 1)[-1]; a = envs()
        if k not in a: return self.send(404, {'msg': '등록되지 않은 환경입니다.'})
        if p.startswith('/api/delete/'):
            with LK:
                if JOB.get(k, {}).get('run'): raise Bad('점검이 끝나거나 중지된 뒤에 삭제할 수 있습니다.')
                a = envs(); e = a.pop(k); wr('envs.json', a); CACHE.pop(k, None); JOB.pop(k, None)
                for f in (k + '.json', k + '-answers.json', k + '-history.json'):
                    if os.path.exists(fp(f)): os.remove(fp(f))
            log(who, '환경과 점검 결과 삭제: ' + e['name']); return self.send(200, {})
        if p.startswith('/api/stop/'):
            if k in JOB: JOB[k]['stop'] = True
            return self.send(200, {})
        if p.startswith('/api/scan/'):
            pw, np = str(q.get('pw') or '')[:300], str(q.get('nsxpw') or '')[:300]
            if not pw or (a[k]['nsx'] and not np): raise Bad('암호를 넣어 주십시오.')
            with LK:
                if JOB.get(k, {}).get('run'): raise Bad('이미 점검하고 있습니다.')
                JOB[k] = dict(run=True, msg='vCenter에 접속하는 중')
            log(who, '점검 시작: ' + a[k]['name']); threading.Thread(target=scan, args=(k, dict(a[k], pw=pw, nsxpw=np, mgpw={str(x)[:3]: str(v or '')[:300] for x, v in q['mgpw'].items()} if isinstance(q.get('mgpw'), dict) else {}), who), daemon=True).start(); return self.send(200, {})
        if p.startswith('/api/answer/'):
            i, st, note = S('id', 100), S('s', 10), S('note', 500)
            if not (i in rules.IDS or re.fullmatch(r'CL-\d\d', i)) or st not in ('pass', 'fail', 'na', 'exc', ''): raise Bad('답변 형식이 맞지 않습니다.')
            with LK:
                z = rd(k + '-answers.json', {})
                if st or note: z[i] = dict(s=st, note=note)
                else: z.pop(i, None)
                wr(k + '-answers.json', z)
            r = result(k); return self.send(200, dict(result_en(k, r) if self.en() else r, figs=figs_of(k, r, self.en()))) if r else self.send(404, {})
        if p.startswith('/api/report/'):
            r = result(k); kind = S('kind')
            if not r or kind not in ('pdf', 'xlsx'): raise Bad('점검 결과가 없습니다.')
            m = {x: S(x, 80) for x in ('customer', 'target', 'org', 'date')}
            if not all(m.values()): raise Bad('빈 칸을 모두 채워 주십시오.')
            m['style'] = S('style') if S('style') in report.STYLES else 'navy'
            with LK: z = rd(k + '-answers.json', {}); z['_report'] = m; wr(k + '-answers.json', z)
            en = (S('lang') or ('en' if self.en() else 'ko')) != 'ko'; t = tr_of(k, r) if en else None
            b = report.pdf(r, m, t) if kind == 'pdf' else report.xlsx(r, m, t); name = re.sub(r'[\\/:*?"<>|\s]+', '-', ('VMware-Security-Assessment-%s-%s-%s.%s' if en else 'VMware-가상화-보안점검-%s-%s-%s.%s') % ((('Report', 'Action-List') if en else ('보고서', '조치목록'))[kind != 'pdf'], m['customer'], m['date'], kind))
            log(who, '보고서 다운로드: %s, %s' % (a[k]['name'], kind)); return self.send(200, b, 'application/octet-stream', [('X-Name', quote(name))])
        self.send(404, {})
class Server(ThreadingHTTPServer):
    daemon_threads = True; request_queue_size = 64
    if CERT: tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); tls.minimum_version = ssl.TLSVersion.TLSv1_2; tls.load_cert_chain(CERT, KEY)
    def finish_request(self, s, a):      # TLS 협상은 연결마다 따로 해서, 느린 접속 하나가 다른 접속을 막지 않게 한다
        if CERT:
            s.settimeout(15)
            try: s = self.tls.wrap_socket(s, server_side=True)
            except (OSError, ssl.SSLError): return
        try: super().finish_request(s, a)
        finally:
            if CERT: s.close()
    def handle_error(self, s, a): pass
if __name__ == '__main__':
    if sys.argv[1:2] == ['reset-2fa']:      # 휴대폰을 잃었을 때 콘솔에서: 2단계 인증 등록을 지운다. 다음 로그인에서 다시 등록한다
        n = (sys.argv[2:] + ['admin'])[0]
        if not acct(n): print('No such account: ' + n); sys.exit(1)
        put_acct(n, totp=''); log('console', '2단계 인증 초기화: ' + n); print('Two-step verification was reset for %s. Log in and register again.' % n); sys.exit(0)
    if sys.argv[1:] == ['setpw']:      # 첫 부팅: 표준 입력으로 받은 암호를 저장
        w = sys.stdin.readline().rstrip('\n'); m = pwbad(w); print(m) if m else setpw(w); sys.exit(1 if m else 0)
    model.watch(); Server((BIND, PORT), H).serve_forever()
