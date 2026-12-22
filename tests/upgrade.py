"""제품 업그레이드 시험. 웹 서비스가 파일을 확인해 맡기는 단계와, root 적용기(deploy/vmsec-upgrade)가 다시 확인해 교체 · 되돌리는 단계를 임시 폴더에서 확인한다.
systemd 연결(vmsec-upgrade.path)은 어플라이언스 배포 시험에서 확인한다. 사용: python tests/upgrade.py"""
import http.client, io, json, os, secrets, shutil, stat, subprocess, sys, tarfile, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); T = tempfile.mkdtemp(prefix='vmsec-up-'); D = T + '/data'; os.makedirs(D); PORT = '8934'; sys.path[:0] = [R + '/app', R + '/vendor']
import ed25519
SK = secrets.token_bytes(32); HOOK = T + '/hook.sh'; open(HOOK, 'w').write('#!/bin/sh\n[ "$1" != "1.0.2" ]\n'); os.chmod(HOOK, 0o755)
os.environ.update(SC_DATA=D, SC_PORT=PORT, SC_MFA='0', SC_BASEPUB=ed25519.public(SK).hex(), SC_UPGRADER=HOOK, SC_UPRES=T + '/run/result.json')
import baseline, server as S, signed, upgrade
PW = 'Test-only-2026!'; n = [0, 0]; S.setpw(PW); S.setpw('First-only-2026!', 'kim', must=0, totp='', off=0, made='', last='')
def tree(v, extra=None):
    d = tempfile.mkdtemp(dir=T); shutil.copytree(R + '/app', d + '/app', ignore=shutil.ignore_patterns('__pycache__')); os.makedirs(d + '/vendor'); open(d + '/vendor/keep.py', 'w').write('')
    open(d + '/VERSION', 'w').write(v + '\n'); shutil.copy(R + '/THIRD-PARTY.txt', d)
    for f, t in (extra or {}).items(): open(d + '/' + f, 'w').write(t)
    return d
def raw_tar(members, v='1.0.1'):      # 형식을 벗어난 묶음을 직접 만든다
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode='w:gz') as t:
        for name, data, typ in [('manifest.json', json.dumps(dict(version=v, min_from='1.0.0')).encode(), None), ('VERSION', v.encode(), None), ('app/server.py', b'', None)] + members:
            i = tarfile.TarInfo(name)
            if typ: i.type = typ; i.linkname = '/etc/passwd'; t.addfile(i)
            else: i.size = len(data); t.addfile(i, io.BytesIO(data))
    return signed.wrap('upgrade', b.getvalue(), SK)
def rq(m, p, b=None, ck=''):
    c = http.client.HTTPConnection('127.0.0.1', int(PORT), timeout=120); c.request(m, p, json.dumps(b) if b is not None else None, {'X-Scan': '1', 'Content-Type': 'application/json', 'Cookie': 'sc=' + ck})
    r = c.getresponse(); t = r.read(); k = (r.getheader('Set-Cookie') or '').split(';')[0].replace('sc=', '')
    try: j = json.loads(t)
    except ValueError: j = {}
    return r.status, j, k
def ok(t, v): n[0 if v else 1] += 1; print(('PASS ' if v else 'FAIL ') + t)
P = subprocess.Popen([sys.executable, R + '/app/server.py'], env=dict(os.environ))
for _ in range(80):
    try: rq('GET', '/api/me'); break
    except OSError: time.sleep(0.2)
ROOT = T + '/opt/vmsec'; os.makedirs(T + '/opt'); shutil.copytree(tree('1.0.0'), ROOT); open(ROOT + '/packages.txt', 'w').write('pkg')
AENV = dict(os.environ, VMSEC_ROOT=ROOT, VMSEC_DATA=D, VMSEC_RUN=T + '/run', VMSEC_HOOK=HOOK)
def apply(f=None): return subprocess.run([sys.executable, R + '/deploy/vmsec-upgrade'] + ([f] if f else []), env=AENV, capture_output=True, text=True).returncode
res = lambda: json.load(open(T + '/run/result.json')); ver = lambda: open(ROOT + '/VERSION').read().strip(); PEND = D + '/upgrade/pending.vup'
try:
    a = rq('POST', '/api/login', dict(id='admin', pw=PW))[2]; u = rq('POST', '/api/login', dict(id='kim', pw='First-only-2026!'))[2]; up = lambda b, ck: rq('POST', '/api/upgrade', dict(file=b.decode()), ck)
    g = upgrade.pack(tree('1.0.1'), SK, '시험'); s, j, _ = rq('GET', '/api/upgrade', ck=a)
    ok('상태 조회는 관리자만', s == 200 and j['ver'] == '1.0.0' and j['can'] and not j['pending'] and rq('GET', '/api/upgrade', ck=u)[0] == 403)
    ok('아무 파일이나 거부', rq('POST', '/api/upgrade', dict(file='hello'), a)[0] == 400)
    ok('다른 키로 서명한 파일 거부', up(upgrade.pack(tree('1.0.1'), secrets.token_bytes(32)), a)[0] == 400)
    ok('같은 버전과 낮은 버전 거부', up(upgrade.pack(tree('1.0.0'), SK), a)[0] == 400 and up(upgrade.pack(tree('0.9.0'), SK), a)[0] == 400)
    ok('점검 기준 파일을 업그레이드로 쓰지 못함', up(signed.wrap('baseline', b'x', SK), a)[0] == 400)
    ok('폴더 밖 경로와 링크가 든 묶음 거부', up(raw_tar([('app/../../etc/x', b'1', None)]), a)[0] == 400 and up(raw_tar([('app/l', b'', tarfile.SYMTYPE)]), a)[0] == 400 and up(raw_tar([('deploy/x', b'1', None)]), a)[0] == 400)
    ok('일반 사용자는 못 함', up(g, u)[0] == 403 and not os.path.exists(PEND))
    s, j, _ = up(g, a); ok('올바른 파일을 맡김', s == 200 and j['version'] == '1.0.1' and os.path.exists(PEND) and stat.S_IMODE(os.stat(PEND).st_mode) == 0o600 and rq('GET', '/api/upgrade', ck=a)[1]['pending'])
    ok('감사 기록', '제품 업그레이드 시작: 1.0.0 → 1.0.1' in open(D + '/audit.log', encoding='utf-8').read() and '제품 업그레이드 거부' in open(D + '/audit.log', encoding='utf-8').read())
    ok('적용: 새 버전으로 교체', apply() == 0 and ver() == '1.0.1' and open(ROOT + '.prev/VERSION').read().strip() == '1.0.0' and res()['ok'] is True and not os.path.exists(PEND) and open(ROOT + '/packages.txt').read() == 'pkg')
    ok('적용 결과가 화면 조회에 보임', (lambda j: j['last']['ok'] is True and j['last']['to'] == '1.0.1' and not j['pending'])(rq('GET', '/api/upgrade', ck=a)[1]))
    os.makedirs(D + '/upgrade', exist_ok=True); open(PEND, 'wb').write(g); ok('적용기도 같은 버전을 거부', apply() == 1 and ver() == '1.0.1' and res()['ok'] is False and not os.path.exists(PEND))
    open(PEND, 'wb').write(upgrade.pack(tree('1.0.3'), secrets.token_bytes(32))); ok('적용기도 서명을 다시 확인', apply() == 1 and ver() == '1.0.1' and not os.path.exists(PEND))
    open(PEND, 'wb').write(upgrade.pack(tree('1.0.3', {'app/broken.py': 'def (:\n'}), SK)); ok('읽히지 않는 프로그램은 교체하지 않음', apply() == 1 and ver() == '1.0.1' and 'does not load' in res()['msg'] and not os.path.exists(ROOT + '.new'))
    open(PEND, 'wb').write(upgrade.pack(tree('1.0.2'), SK)); ok('새 버전이 시작되지 않으면 이전 버전으로 되돌림', apply() == 1 and ver() == '1.0.1' and 'rolled back' in res()['msg'] and os.path.exists(ROOT + '/app/server.py') and not os.path.exists(PEND))
    os.symlink(T + '/hook.sh', PEND); ok('링크로 바꿔 놓은 파일은 읽지 않음', apply() == 1 and ver() == '1.0.1')
    f = T + '/manual.vup'; open(f, 'wb').write(upgrade.pack(tree('1.0.4'), SK)); ok('콘솔에서 파일을 지정해 적용', apply(f) == 0 and ver() == '1.0.4' and os.path.exists(f))
finally: P.terminate()
print('PASS %d FAIL %d' % tuple(n)); sys.exit(1 if n[1] else 0)
