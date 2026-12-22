"""내장 AI 시험. 모델 팩 올리기와 거부, 켜기와 끄기, 가짜 실행기로 답 받기, 권한을 확인한다. 사용: python tests/model.py"""
import hashlib, http.client, io, json, os, subprocess, sys, tarfile, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(prefix='vmsec-md-'); PORT = '8937'; sys.path[:0] = [HERE + '/../app', HERE + '/../vendor']
W = os.path.join(D, 'run-llm'); open(W, 'w').write('#!/bin/sh\nexec "%s" "%s/fake_llm.py" "$@"\n' % (sys.executable, HERE)); os.chmod(W, 0o755)
os.environ.update(SC_DATA=D, SC_PORT=PORT, SC_MFA='0', SC_LLM_BIN=W, SC_LLM_PORT='8938')
import server as S
PW = 'Test-only-2026!'; n = [0, 0]; K = 'emdl000000001'
S.setpw(PW); S.setpw('First-only-2026!', 'kim', must=0, totp='', off=0, made='', last='')
S.wr('envs.json', {K: dict(name='Example', vc='vcenter.example.com', user='a', nsx='', nsxuser='', pin='ab' * 32, nsxpin='', ldappin='')}); S.wr(K + '.json', json.load(open(HERE + '/../demo/demo.json', encoding='utf-8')))
def rq(m, p, b=None, ck='', lang='', raw=None, hdr=None):
    c = http.client.HTTPConnection('127.0.0.1', int(PORT), timeout=60); h = {'X-Scan': '1', 'Content-Type': 'application/json', 'Cookie': 'sc=' + ck + ('; lang=' + lang if lang else '')}; h.update(hdr or {})
    c.request(m, p, raw if raw is not None else (json.dumps(b) if b is not None else None), h); r = c.getresponse(); t = r.read(); k = (r.getheader('Set-Cookie') or '').split(';')[0].replace('sc=', '')
    try: j = json.loads(t)
    except ValueError: j = {}
    return r.status, j, k
def ok(t, v): n[0 if v else 1] += 1; print(('PASS ' if v else 'FAIL ') + t)
G = b'GGUF' + b'\x03\x00\x00\x00' + os.urandom(2 << 20)
def pack(g=G, meta=True, sha=None, lic=True, extra=None):
    f = io.BytesIO()
    with tarfile.open(fileobj=f, mode='w') as z:
        def add(nm, b): i = tarfile.TarInfo(nm); i.size = len(b); z.addfile(i, io.BytesIO(b))
        add('test-model.gguf', g)
        if extra: add('second.gguf', extra)
        if meta: add('model.json', json.dumps(dict(name='Test Model', version='Q4', license='Apache-2.0', source_url='https://example.com/model', sha256=sha or hashlib.sha256(g).hexdigest())).encode())
        if lic: add('LICENSE.txt', b'Apache License 2.0 text')
    return f.getvalue()
P = subprocess.Popen([sys.executable, HERE + '/../app/server.py'], env=dict(os.environ))
for _ in range(80):
    try: rq('GET', '/api/me'); break
    except OSError: time.sleep(0.2)
def wait(ck, jid):
    for _ in range(60):
        s, j, _k = rq('GET', '/api/askjob/' + jid, ck=ck)
        if s != 200 or j['done']: return s, j
        time.sleep(0.5)
    return 0, {}
try:
    a = rq('POST', '/api/login', dict(id='admin', pw=PW))[2]; u = rq('POST', '/api/login', dict(id='kim', pw='First-only-2026!'))[2]; put = lambda b, ck=a, **k: rq('PUT', '/api/model', ck=ck, raw=b, **k)
    s, j, _ = rq('GET', '/api/model', ck=a); ok('처음에는 모델 없음, 실행기 있음', s == 200 and not j['installed'] and j['can'] and not j['on'])
    ok('일반 사용자는 모델 정보를 못 봄', rq('GET', '/api/model', ck=u)[0] == 403)
    ok('로그인 없이는 못 올림', put(pack(), ck='')[0] == 401)
    ok('일반 사용자는 못 올림', put(pack(), ck=u)[0] == 403)
    ok('X-Scan 머리글 없으면 거부', put(pack(), hdr={'X-Scan': '0'})[0] == 403)
    ok('다른 사이트에서 온 요청 거부', put(pack(), hdr={'Origin': 'https://evil.example'})[0] == 403)
    ok('모델 없이는 켤 수 없음', rq('POST', '/api/model', dict(do='on'), a)[0] == 400)
    s, j, _ = put(pack(sha='0' * 64)); ok('SHA-256이 다르면 거부', s == 400 and 'SHA-256' in j['msg'])
    s, j, _ = put(pack(g=b'NOPE' + G[4:])); ok('GGUF가 아니면 거부', s == 400)
    s, j, _ = put(pack(extra=G)); ok('.gguf가 둘이면 거부', s == 400)
    s, j, _ = put(b'this is not a tar file' * 1000); ok('tar가 아니면 거부', s == 400)
    s, j, _ = put(pack(sha='0' * 64), lang='en'); ok('거부 사유 영문', s == 400 and 'differs' in j['msg'])
    ok('거부 뒤 설치된 것 없음, 임시 파일 없음', not rq('GET', '/api/model', ck=a)[1]['installed'] and not [x for x in os.listdir(os.path.join(D, 'models')) if x.endswith('.new')])
    s, j, _ = put(pack()); ok('모델 팩 설치', s == 200 and j['installed'] and j['name'] == 'Test Model' and j['license'] == 'Apache-2.0' and j['licfile'] and j['sha256'] == hashlib.sha256(G).hexdigest() and j['size'] == len(G))
    ok('모델 파일 권한 0640', oct(os.stat(os.path.join(D, 'models', 'current.gguf')).st_mode & 0o777) == '0o640')
    s0, j0, _ = rq('POST', '/api/ask/' + K, dict(q='무엇부터 조치해야 해?'), a); ok('켜기 전에는 내장 자료로만 답', j0['mode'] == 'basic' and 'job' not in j0)
    ok('일반 사용자는 켤 수 없음', rq('POST', '/api/model', dict(do='on'), u)[0] == 403)
    S.wr('assist.json', dict(on=True, url='http://127.0.0.1:1/v1', model='x', verify=True, key='k'))
    s, j, _ = rq('POST', '/api/model', dict(do='on'), a); c = S.rd('assist.json'); ok('켜면 외부 AI 서버 연결은 꺼짐', s == 200 and j['on'] and c['local'] and not c['on'] and c['key'] == 'k')
    ok('일반 사용자에게도 내장 AI 사용 표시', rq('GET', '/api/assist', ck=u)[1].get('local') is True)
    s, j, _ = rq('POST', '/api/ask/' + K, dict(q='무엇부터 조치해야 해?'), u); ok('질문하면 내장 자료의 답을 바로 주고 작업 번호를 줌', s == 200 and j['mode'] == 'local' and j['blocks'] and j['job'])
    ok('다른 사용자는 남의 답을 못 봄', rq('GET', '/api/askjob/' + j['job'], ck=a)[0] == 404)
    s, w = wait(u, j['job']); ok('AI가 정리한 답을 받음', s == 200 and w['ai'] == '근거를 정리한 답입니다.' and not w['note'])
    ok('실행기 상태 ready', rq('GET', '/api/model', ck=a)[1]['state'] == 'ready')
    s, j, _ = rq('POST', '/api/ask/' + K, dict(q='VMSA-2026-0006이 뭐야?'), a); s, w = wait(a, j['job']); ok('근거에 없는 버전이 든 문장은 뺌', s == 200 and '99.99.99' not in w['ai'] and '근거를 정리한 답' in w['ai'])
    s, j, _ = rq('POST', '/api/model', dict(do='off'), a); ok('끄면 실행기가 멈춤', s == 200 and not j['on'] and j['state'] == 'stopped' and j['installed'])
    time.sleep(0.5); ok('멈춘 뒤 실행기 포트 닫힘', not S.model._alive())
    ok('끈 뒤에는 내장 자료로만 답', rq('POST', '/api/ask/' + K, dict(q='무엇부터 조치해야 해?'), a)[1]['mode'] == 'basic')
    rq('POST', '/api/model', dict(do='on'), a); s, j, _ = put(pack(g=b'GGUF' + b'BROKEN' + os.urandom(1 << 20), meta=False, lic=False)); ok('model.json 없는 팩도 설치(라이선스 원문 없음 표시)', s == 200 and not j['licfile'] and j['name'] == 'GGUF model')
    s, j, _ = rq('POST', '/api/ask/' + K, dict(q='무엇부터 조치해야 해?'), a, 'en'); s, w = wait(a, j['job']); ok('실행기가 뜨지 않으면 내장 자료의 답만, 사유 영문', s == 200 and not w['ai'] and 'built-in AI' in w['note'])
    s, j, _ = put(G); ok('.gguf 파일만 올려도 설치', s == 200 and j['installed'] and j['sha256'] == hashlib.sha256(G).hexdigest())
    s, j, _ = rq('POST', '/api/model', dict(do='drop'), a); ok('삭제하면 파일이 없어지고 꺼짐', s == 200 and not j['installed'] and not j['on'] and not os.path.exists(os.path.join(D, 'models', 'current.gguf')))
    S.wr('assist.json', dict(S.rd('assist.json'), local=True)); ok('모델이 없으면 켜진 설정이 남아도 내장 자료로 답', rq('POST', '/api/ask/' + K, dict(q='요약'), a)[1]['mode'] == 'basic')
    t = open(os.path.join(D, 'audit.log'), encoding='utf-8').read(); ok('감사 기록: 설치(SHA-256, 라이선스), 거부, 켜기, 끄기, 삭제, 질문 내용 없음', all(x in t for x in ('모델 팩 설치: Test Model', hashlib.sha256(G).hexdigest(), 'Apache-2.0', '모델 팩 거부', '내장 AI 사용: Test Model', '내장 AI 사용 안 함', '모델 팩 삭제', 'Assistant 질문(내장 AI)')) and '무엇부터' not in t)
finally:
    P.terminate(); P.wait(); subprocess.run(['pkill', '-f', 'fake_llm.py.*--port 8938'])
print('PASS %d FAIL %d' % tuple(n)); sys.exit(1 if n[1] else 0)
