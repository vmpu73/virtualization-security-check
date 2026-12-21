# -*- coding: utf-8 -*-
"""VMware 가상화 보안점검 서버. 등록한 vCenter · NSX에는 읽기 조회만 한다. 장비 암호는 점검하는 동안 메모리에만 두고 저장하지 않는다."""
import datetime as dt, gzip, hashlib, hmac, json, os, re, secrets, socket, ssl, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import quote
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../vendor')]
import collect, i18n, mgmt, net, report, rules, summary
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
def kdf(pw, salt): return hashlib.scrypt(pw.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=2**26).hex()
def pwbad(pw): return '암호는 10자 이상이어야 합니다.' if len(pw) < 10 else '영문, 숫자, 특수문자를 모두 넣어야 합니다.' if not all(re.search(x, pw) for x in ('[A-Za-z]', r'\d', r'[^A-Za-z0-9]')) else '암호가 너무 깁니다.' if len(pw) > 200 else ''
def setpw(pw):
    s = secrets.token_bytes(16); wr('auth.json', dict(salt=s.hex(), hash=kdf(pw, s))); SES.clear()
def checkpw(pw):
    a = rd('auth.json'); return bool(a) and hmac.compare_digest(kdf(pw, bytes.fromhex(a['salt'])), a['hash'])
def envs(): return rd('envs.json', {})
HOST = re.compile(r'(?=.{1,253}$)[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$')
def result(k):
    f, a = fp(k + '.json'), fp(k + '-answers.json')
    if not os.path.exists(f): return None
    s = (os.stat(f).st_mtime_ns, os.stat(a).st_mtime_ns if os.path.exists(a) else 0)
    with LK:
        c = CACHE.get(k)
        if not c or c[0] != s: c = CACHE[k] = (s, rules.evaluate(rd(k + '.json'), rd(k + '-answers.json', {})))
        return c[1]
def result_en(k, r):      # 판정 결과를 영문으로 바꾼 사본. 장비 이름과 사용자가 적은 글은 그대로 둔다
    with LK: c = CACHE.get(k + ':en')
    if c and c[0] is r: return c[1]
    x = tr_of(k, r).walk(r, ('ans', 'form')); 
    with LK: CACHE[k + ':en'] = (r, x)
    return x
def tr_of(k, r, *more):
    a = rd(k + '-answers.json', {}); return i18n.T(i18n.names([rd(k + '.json'), envs().get(k), a.get('_report'), [v.get('note') for v in a.values()], *more]))
STEPS = ('vCenter에 접속', '가상 머신 목록', 'ESX 호스트', '권한과 이벤트', 'vCenter 설정', 'vCenter 관리 화면(5480)', 'NSX 설정', '관리 제품')
def steps(e): return [s for s in STEPS if (s != 'NSX 설정' or e.get('nsx')) and (s != '관리 제품' or e.get('mg'))]
def snap(r):      # 점검 이력 한 건: 항목마다 결과만 남긴다(장비 값과 대상 이름은 남기지 않는다)
    return dict(at=r['at'], version=r['version'], build=r['build'], hosts=r['hosts'], vms=r['vms'], cnt=r['cnt'], vcnt=r['vcnt'], kcnt=r['kcnt'],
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
            return 'admin@' + self.client_address[0]
    def cookie(self, v, age): return ('Set-Cookie', 'sc=%s; Path=/; HttpOnly; SameSite=Strict; Max-Age=%d%s' % (v, age, '; Secure' if CERT else ''))
    def do_GET(self):
        p = self.path.split('?')[0]
        if p in ('/', '/index.html'): 
            t = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read(); return self.send(200, (i18n.source(t).replace('lang="ko"', 'lang="en"') if self.en() else t).encode(), 'text/html; charset=utf-8')
        if p == '/app.js' and self.en(): return self.send(200, i18n.source(open(STATIC[p][0], encoding='utf-8').read()).encode(), STATIC[p][1])
        if p in STATIC: return self.send(200, open(STATIC[p][0], 'rb').read(), STATIC[p][1])
        if p == '/oss':
            f = os.path.join(HERE, '../THIRD-PARTY.txt'); return self.send(200, open(f, 'rb').read() if os.path.exists(f) else b'', 'text/plain; charset=utf-8')
        if p == '/api/me': return self.send(200, dict(ok=bool(self.user()), setup=rd('auth.json') is None, ver=summary.VERSION, n=[rules.advisories.DB['n'], len(rules.SCG), 25]))
        if not self.user(touch=not p.startswith('/api/job/')): return self.send(401, {})
        if p == '/api/envs': return self.send(200, [dict(key=k, **{x: v.get(x, '') for x in ('name', 'vc', 'user', 'nsx', 'nsxuser', 'grp')}, mg=[{x: m[x] for x in ('k', 'host', 'user')} for m in v.get('mg') or []], done=os.path.exists(fp(k + '.json')), at=(h := (rd(k + '-history.json', []) or [{}])[-1]).get('at', ''), last={x: h[x] for x in ('version', 'hosts', 'vms', 'cnt', 'vcnt', 'kcnt') if x in h}) for k, v in sorted(envs().items(), key=lambda z: z[1]['name'])])
        if p == '/api/audit':
            try: L = open(fp('audit.log'), encoding='utf-8').read().splitlines()[-500:]
            except FileNotFoundError: L = []
            L = [x.split('\t', 2) for x in reversed(L)]; return self.send(200, [[i18n.tr(y, False) if j else y for j, y in enumerate(x)] for x in L] if self.en() else L)
        k = p.rsplit('/', 1)[-1]
        if k not in envs(): return self.send(404, {})
        if p.startswith('/api/history/'): return self.send(200, rd(k + '-history.json', []))
        if p.startswith('/api/job/'): j = JOB.get(k, {}); f = i18n.tr if self.en() else str; return self.send(200, dict(run=bool(j.get('run')), msg=f(j.get('msg', '')), warn=f(j.get('warn', '')), no=j.get('no', 0), steps=[f(x) for x in steps(envs()[k])]))
        if p.startswith('/api/result/'):
            r = result(k); return self.send(200, dict(result_en(k, r) if self.en() else r, form=rd(k + '-answers.json', {}).get('_report', {}))) if r else self.send(404, {})
        self.send(404, {})
    def do_POST(self):
        try: n = int(self.headers.get('Content-Length') or 0)
        except ValueError: n = -1
        if not 0 <= n <= 20000: self.close_connection = True; return self.send(413, {})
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
            pw = str(q.get('pw') or '')[:300]; known = p == '/api/setup' or S('id').lower() == 'admin'
            if p == '/api/setup':      # 암호가 아직 없는 처음 한 번만
                with LK:
                    if rd('auth.json') is not None: return self.send(403, {'msg': '이미 설정되었습니다.'})
                    if pwbad(pw): raise Bad(pwbad(pw))
                    setpw(pw)
                log('admin@' + ip, '관리자 암호 설정')
            with LK: c, t = BAD.get(ip, (0, 0))
            if c >= 5 and time.time() - t < 600: return self.send(429, {'msg': '로그인에 5번 실패했습니다. 10분 뒤에 다시 시도하십시오.'})
            if not (checkpw(pw) and known):      # 아이디가 틀려도 암호를 계산해 응답 시간이 같게 한다
                with LK: BAD[ip] = ((c if time.time() - t < 600 else 0) + 1, time.time())
                log(('admin@' if known else '알 수 없는 아이디@') + ip, '로그인 실패'); return self.send(401, {'msg': '아이디 또는 암호가 맞지 않습니다.'})
            i = secrets.token_urlsafe(32)
            with LK: BAD.pop(ip, None); SES[i] = dict(at=time.time(), born=time.time())
            log('admin@' + ip, '로그인'); return self.send(200, {}, extra=[self.cookie(i, LIFE)])
        who = self.user()
        if not who: return self.send(401, {})
        if p == '/api/logout':
            with LK: SES.pop(self.sid(), None)
            log(who, '로그아웃'); return self.send(200, {}, extra=[self.cookie('', 0)])
        if p == '/api/password':
            if not checkpw(str(q.get('old') or '')[:300]): raise Bad('현재 암호가 맞지 않습니다.')
            m = pwbad(str(q.get('pw') or ''))
            if m: raise Bad(m)
            with LK: setpw(q['pw'])
            log(who, '관리자 암호 변경'); return self.send(200, {}, extra=[self.cookie('', 0)])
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
            r = result(k); return self.send(200, result_en(k, r) if self.en() else r) if r else self.send(404, {})
        if p.startswith('/api/report/'):
            r = result(k); kind = S('kind')
            if not r or kind not in ('pdf', 'xlsx'): raise Bad('점검 결과가 없습니다.')
            m = {x: S(x, 80) for x in ('customer', 'target', 'org', 'date')}
            if not all(m.values()): raise Bad('빈 칸을 모두 채워 주십시오.')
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
    if sys.argv[1:] == ['setpw']:      # 첫 부팅: 표준 입력으로 받은 암호를 저장
        w = sys.stdin.readline().rstrip('\n'); m = pwbad(w); print(m) if m else setpw(w); sys.exit(1 if m else 0)
    Server((BIND, PORT), H).serve_forever()
