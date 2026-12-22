"""로그인 · 2단계 인증 · 로컬 사용자 시험. 임시 폴더에 서버를 띄워 실제 요청으로 확인한다. 사용: python tests/auth.py"""
import http.client, json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(prefix='vmsec-auth-'); PORT = '8931'
ENV = dict(os.environ, SC_DATA=D, SC_PORT=PORT, SC_MFA='1'); sys.path[:0] = [HERE + '/../app', HERE + '/../vendor']
P = subprocess.Popen([sys.executable, HERE + '/../app/server.py'], env=ENV); os.environ['SC_DATA'] = D
import server as S
PW, PW2, UPW, UPW2 = 'Test-only-2026!', 'Test-only-2027!', 'First-only-2026!', 'Mine-only-2026!'; n = [0, 0]
def rq(m, p, b=None, ck=''):
    c = http.client.HTTPConnection('127.0.0.1', int(PORT), timeout=20); c.request(m, p, json.dumps(b) if b is not None else None, {'X-Scan': '1', 'Content-Type': 'application/json', 'Cookie': 'sc=' + ck})
    r = c.getresponse(); t = r.read(); k = (r.getheader('Set-Cookie') or '').split(';')[0].replace('sc=', '')
    try: j = json.loads(t)
    except ValueError: j = {}
    return r.status, j, k
def ok(t, v): n[0 if v else 1] += 1; print(('PASS ' if v else 'FAIL ') + t)
def code(sec, d=0): return S.totp(sec, int(time.time() // 30) + d)
def fresh(sec):      # 방금 쓴 코드는 다시 못 쓰므로 다음 30초 칸의 코드를 쓴다(서버는 앞뒤 한 칸을 받는다)
    return code(sec, 1)
for _ in range(50):
    try: rq('GET', '/api/me'); break
    except OSError: time.sleep(0.2)
try:
    ok('처음 상태: 설정 필요', rq('GET', '/api/me')[1].get('setup') is True)
    ok('약한 암호 거부', rq('POST', '/api/setup', dict(pw='short'))[0] == 400)
    s, j, a = rq('POST', '/api/setup', dict(pw=PW)); ok('관리자 암호 설정 뒤 로그인', s == 200 and a)
    ok('두 번째 설정 거부', rq('POST', '/api/setup', dict(pw=PW))[0] == 403)
    m = rq('GET', '/api/me', ck=a)[1]; ok('2단계 인증 등록 필요', m.get('need') == 'mfa' and m.get('name') == 'admin' and m.get('admin'))
    ok('등록 전에는 다른 화면 거부(GET)', rq('GET', '/api/envs', ck=a)[0] == 403 and rq('GET', '/api/users', ck=a)[0] == 403)
    ok('등록 전에는 다른 화면 거부(POST)', rq('POST', '/api/users', dict(do='add', name='kim', pw=UPW), a)[0] == 403)
    s, k, _ = rq('POST', '/api/mfa', dict(do='begin'), a); sec = k.get('secret', ''); ok('키 발급', s == 200 and len(sec) == 32 and k['uri'].startswith('otpauth://totp/') and sec in k['uri'])
    ok('틀린 코드로 등록 거부', rq('POST', '/api/mfa', dict(do='confirm', code='000000' if code(sec) != '000000' else '111111'), a)[0] == 400)
    ok('맞는 코드로 등록', rq('POST', '/api/mfa', dict(do='confirm', code=code(sec)), a)[0] == 200)
    ok('등록 뒤 사용 가능', rq('GET', '/api/me', ck=a)[1].get('need') == '' and rq('GET', '/api/envs', ck=a)[0] == 200)
    ok('비밀 값은 응답에 없음', 'totp' not in json.dumps(rq('GET', '/api/users', ck=a)[1]) and sec not in json.dumps(rq('GET', '/api/me', ck=a)[1]))
    s, j, _ = rq('POST', '/api/login', dict(id='admin', pw=PW)); ok('암호만으로는 로그인 안 됨', s == 401 and j.get('mfa') == 1)
    ok('틀린 암호', rq('POST', '/api/login', dict(id='admin', pw='x' * 12, otp=code(sec)))[1].get('mfa') is None)
    ok('이미 쓴 코드 거부', rq('POST', '/api/login', dict(id='admin', pw=PW, otp=code(sec)))[0] == 401)
    s, j, a2 = rq('POST', '/api/login', dict(id='Admin', pw=PW, otp=fresh(sec))); ok('암호와 코드로 로그인', s == 200 and a2)
    with S.LK: pass
    S_ = lambda b: rq('POST', '/api/users', b, a2)
    ok('사용자 아이디 형식 검사', S_(dict(do='add', name='A b', pw=UPW))[0] == 400 and S_(dict(do='add', name='admin', pw=UPW))[0] == 400)
    ok('사용자 추가', S_(dict(do='add', name='kim', pw=UPW))[0] == 200 and S_(dict(do='add', name='kim', pw=UPW))[0] == 400)
    s, j, u = rq('POST', '/api/login', dict(id='kim', pw=UPW)); ok('사용자 첫 로그인: 암호 변경 필요', s == 200 and rq('GET', '/api/me', ck=u)[1].get('need') == 'pw')
    ok('암호 변경 전 사용 거부', rq('GET', '/api/envs', ck=u)[0] == 403 and rq('POST', '/api/mfa', dict(do='begin'), u)[0] == 200)
    ok('같은 암호로 변경 거부', rq('POST', '/api/password', dict(old=UPW, pw=UPW), u)[0] == 400)
    ok('암호 변경', rq('POST', '/api/password', dict(old=UPW, pw=UPW2), u)[0] == 200 and rq('GET', '/api/me', ck=u)[1].get('ok') is False)
    s, j, u = rq('POST', '/api/login', dict(id='kim', pw=UPW2)); ok('사용자: 2단계 인증 등록 필요', rq('GET', '/api/me', ck=u)[1].get('need') == 'mfa')
    us = rq('POST', '/api/mfa', dict(do='begin'), u)[1]['secret']; ok('사용자 등록', rq('POST', '/api/mfa', dict(do='confirm', code=code(us)), u)[0] == 200)
    ok('점검 담당자: 업무 화면 가능, 사용자 관리 거부', rq('GET', '/api/envs', ck=u)[0] == 200 and rq('GET', '/api/users', ck=u)[0] == 403 and rq('POST', '/api/users', dict(do='add', name='lee', pw=UPW), u)[0] == 403)
    ok('관리자 세션은 그대로', rq('GET', '/api/me', ck=a2)[1].get('name') == 'admin')
    L = rq('GET', '/api/users', ck=a2)[1]; ok('사용자 목록', [x['name'] for x in L] == ['admin', 'kim'] and L[1]['mfa'] and not L[1]['must'])
    ok('2단계 인증 초기화: 접속 끊김, 다시 등록', S_(dict(do='mfa', name='kim'))[0] == 200 and rq('GET', '/api/me', ck=u)[1].get('ok') is False and rq('POST', '/api/login', dict(id='kim', pw=UPW2))[0] == 200)
    ok('사용 중지: 로그인 거부', S_(dict(do='off', name='kim'))[0] == 200 and rq('POST', '/api/login', dict(id='kim', pw=UPW2))[0] == 401)
    ok('사용 재개와 삭제', S_(dict(do='on', name='kim'))[0] == 200 and S_(dict(do='del', name='kim'))[0] == 200 and rq('POST', '/api/login', dict(id='kim', pw=UPW2))[0] == 401)
    ok('관리자 계정은 사용자 관리로 못 바꿈', S_(dict(do='del', name='admin'))[0] == 400 and S_(dict(do='mfa', name='admin'))[0] == 400)
    ok('재등록은 현재 코드 필요', rq('POST', '/api/mfa', dict(do='begin'), a2)[0] == 400)
    r = subprocess.run([sys.executable, HERE + '/../app/server.py', 'reset-2fa'], env=ENV, capture_output=True, text=True); ok('콘솔 초기화 명령', r.returncode == 0 and rq('GET', '/api/me', ck=a2)[1].get('need') == 'mfa')
    s, j, a3 = rq('POST', '/api/login', dict(id='admin', pw=PW)); ok('초기화 뒤: 암호 로그인 후 다시 등록', s == 200 and rq('GET', '/api/me', ck=a3)[1].get('need') == 'mfa')
    ok('관리자 암호 변경', rq('POST', '/api/password', dict(old=PW, pw=PW2), a3)[0] == 200 and rq('POST', '/api/login', dict(id='admin', pw=PW))[0] == 401 and rq('POST', '/api/login', dict(id='admin', pw=PW2))[0] == 200)
    for _ in range(6): s = rq('POST', '/api/login', dict(id='admin', pw='wrong-wrong-1!'))[0]
    ok('5번 실패 뒤 잠금', s == 429)
    lg = open(D + '/audit.log', encoding='utf-8').read(); ok('감사 기록에 계정 이름', 'kim@127.0.0.1' in lg and '사용자 추가: kim' in lg and '2단계 인증 등록' in lg and PW not in lg and sec not in lg)
    ok('계정 파일 권한 600', oct(os.stat(D + '/auth.json').st_mode)[-3:] == '600')
finally: P.terminate()
print('PASS %d FAIL %d' % tuple(n)); sys.exit(1 if n[1] else 0)
