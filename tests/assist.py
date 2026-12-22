"""Assistant 시험. 내장 자료의 답, AI 모델 연결(가짜 OpenAI 호환 서버), 권한을 확인한다. 사용: python tests/assist.py"""
import http.client, http.server, json, os, re, subprocess, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(prefix='vmsec-as-'); PORT = '8935'; sys.path[:0] = [HERE + '/../app', HERE + '/../vendor']
os.environ.update(SC_DATA=D, SC_PORT=PORT, SC_MFA='0')
import server as S
PW = 'Test-only-2026!'; n = [0, 0]; K = 'eask000000001'; GOT = []
S.setpw(PW); S.setpw('First-only-2026!', 'kim', must=0, totp='', off=0, made='', last='')
S.wr('envs.json', {K: dict(name='Example', vc='vcenter.example.com', user='a', nsx='', nsxuser='', pin='ab' * 32, nsxpin='', ldappin='')}); S.wr(K + '.json', json.load(open(HERE + '/../demo/demo.json', encoding='utf-8')))
class Fake(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['Content-Length']))); GOT.append((self.path, self.headers.get('Authorization'), b))
        if b['model'] == 'broken': self.send_response(500); self.end_headers(); return
        t = json.dumps(dict(choices=[dict(message=dict(role='assistant', content='모델이 정리한 답입니다.'))])).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(t))); self.end_headers(); self.wfile.write(t)
F = http.server.ThreadingHTTPServer(('127.0.0.1', 8936), Fake); threading.Thread(target=F.serve_forever, daemon=True).start()
def rq(m, p, b=None, ck='', lang=''):
    c = http.client.HTTPConnection('127.0.0.1', int(PORT), timeout=60); c.request(m, p, json.dumps(b) if b is not None else None, {'X-Scan': '1', 'Content-Type': 'application/json', 'Cookie': 'sc=' + ck + ('; lang=' + lang if lang else '')})
    r = c.getresponse(); t = r.read(); k = (r.getheader('Set-Cookie') or '').split(';')[0].replace('sc=', '')
    try: j = json.loads(t)
    except ValueError: j = {}
    return r.status, j, k
def ok(t, v): n[0 if v else 1] += 1; print(('PASS ' if v else 'FAIL ') + t)
P = subprocess.Popen([sys.executable, HERE + '/../app/server.py'], env=dict(os.environ))
for _ in range(80):
    try: rq('GET', '/api/me'); break
    except OSError: time.sleep(0.2)
try:
    a = rq('POST', '/api/login', dict(id='admin', pw=PW))[2]; u = rq('POST', '/api/login', dict(id='kim', pw='First-only-2026!'))[2]; ask = lambda q, ck=a, k=K, lang='ko': rq('POST', '/api/ask/' + k, dict(q=q), ck, lang)
    ok('로그인 없이는 못 씀', rq('POST', '/api/ask/' + K, dict(q='요약'))[0] == 401)
    s, j, _ = ask('VMSA-2026-0006이 뭐야? 우리 환경에 해당돼?'); t = json.dumps(j, ensure_ascii=False)
    ok('권고 번호 질문: 내용, 이 환경의 상태, 올릴 버전', s == 200 and j['mode'] == 'basic' and 'VMSA-2026-0006 (2026-07-29)' in t and '이 환경의 상태' in t and '8.0 U3k' in t and '미적용' in t)
    ok('CVE 번호 질문', 'VMSA-2026-0006' in json.dumps(ask('CVE-2026-59310')[1]))
    ok('기준에 없는 번호는 없다고 답함', '없는 권고 번호' in json.dumps(ask('VMSA-2031-0001')[1], ensure_ascii=False) and '보안 권고에 없습니다' in json.dumps(ask('CVE-2031-99999')[1], ensure_ascii=False))
    j = ask('무엇부터 조치해야 해?')[1]; ok('우선순위 질문은 조치 계획의 값 그대로', j['blocks'][0]['rows'][0][1] == 'vCenter 보안 패치')
    j = ask('랜섬웨어에 쓰인 취약점 있어?')[1]; ok('실제 악용 질문', len(j['blocks'][0]['rows']) >= 6 and all(r[3] in ('랜섬웨어', '있음') for r in j['blocks'][0]['rows']))
    j = ask('esx01 문제 알려 줘')[1]; ok('호스트 이름 질문', 'esx01.example.com' in j['blocks'][0]['h'] and j['blocks'][0]['rows'])
    ok('설정 이름과 KISA 코드 질문', 'esx-9.lockdown-mode' in ask('Lockdown Mode 상태는?')[1]['blocks'][0]['h'] and ask('HV-01')[1]['blocks'][0]['h'].startswith('HV-01'))
    j = ask('What should I fix first?', lang='en')[1]; ok('영문 화면에서는 영문으로 답함', not re.search('[가-힣]', json.dumps(j, ensure_ascii=False)) and j['blocks'][0]['h'] == 'Fix first')
    j = ask('VMSA-2026-0006', k='none')[1]; ok('점검 결과가 없어도 권고 내용은 답함', 'VMSA-2026-0006 (2026-07-29)' in json.dumps(j) and '점검 결과가 없어' in json.dumps(j, ensure_ascii=False))
    ok('일반 사용자도 질문 가능, 설정은 관리자만', ask('요약', u)[0] == 200 and rq('POST', '/api/assist', dict(url='http://127.0.0.1:8936', on=True), u)[0] == 403 and 'url' not in rq('GET', '/api/assist', ck=u)[1])
    ok('주소 형식 검사', rq('POST', '/api/assist', dict(url='file:///etc/passwd', on=True), a)[0] == 400)
    ok('AI 모델 연결 저장', rq('POST', '/api/assist', dict(url='http://127.0.0.1:8936/v1', model='m1', key='sk-test-not-real', on=True), a)[0] == 200)
    c = rq('GET', '/api/assist', ck=a)[1]; ok('키는 다시 내보내지 않음', c['on'] and c['key'] is True and 'sk-test' not in json.dumps(c))
    s, j, _ = ask('vCenter 패치 알려 줘'); p, au, b = GOT[-1]
    ok('모델이 정리한 답 + 근거 블록', j['mode'] == 'ai' and j['blocks'][0]['ai'] == '모델이 정리한 답입니다.' and len(j['blocks']) > 1 and j['blocks'][1].get('rows'))
    ok('모델에는 근거와 질문만 보냄', p == '/v1/chat/completions' and au == 'Bearer sk-test-not-real' and b['model'] == 'm1' and 'Use ONLY the DATA' in b['messages'][0]['content'] and '<data>' in b['messages'][1]['content'] and 'vCenter 패치 알려 줘' in b['messages'][1]['content'] and 'tools' not in b)
    rq('POST', '/api/assist', dict(url='http://127.0.0.1:8936/v1', model='broken', keep=True, on=True), a); j = ask('요약')[1]
    ok('모델 서버가 실패하면 내장 자료의 답과 안내', j['mode'] == 'basic' and j['note'] and j['blocks'][0].get('h') == '점검 결과 요약' and GOT[-1][1] == 'Bearer sk-test-not-real')
    rq('POST', '/api/assist', dict(url='http://127.0.0.1:8936/v1', model='m1', keep=True, on=False), a); g = len(GOT); ask('요약'); ok('끄면 모델 서버로 보내지 않음', len(GOT) == g)
    L = open(D + '/audit.log', encoding='utf-8').read(); ok('감사 기록(질문 내용과 키는 남기지 않음)', 'Assistant 질문(AI 모델)' in L and 'AI 모델 연결 사용: http://127.0.0.1:8936/v1' in L and 'sk-test' not in L and '패치 알려' not in L)
    import assist as A
    b = A.answer('안녕?', None)[0]; ok('인사는 자료 없음 안내가 아니라 인사로 받음', b.get('talk') and b['p'][0].startswith('안녕하십니까'))
    b = A.answer('오늘 날씨 어때', None)[0]; ok('자료가 없는 질문은 대화로 표시', b.get('talk') == 1 and 'h' not in b)
    b = A.answer('VMSA-2026-0006', None)[0]; ok('보안 질문은 대화로 표시하지 않음', not b.get('talk'))
    ok('하이퍼아머는 인사로 보지 않고 용어 풀이를 찾음', not A.GREET.search('하이퍼아머가 뭐야?') and 'HyperArmor' in A.answer('하이퍼아머가 뭐야?', None)[0]['h'])
    ok('"여기" 질문은 보고 있는 화면의 설명을 찾음', '점검 기준' in A.answer('지금 여기 설명해줘', None, None, 'basis')[0]['h'] and '공격 시나리오' in A.answer('이 화면은 뭐야?', None, None, 'path')[0]['h'])
    ok('용어 질문(CVSS, 결과 구분)', 'CVSS' in A.answer('CVSS가 뭐야?', None)[0]['h'] and '결과 구분' in A.answer('확인 필요랑 미충족은 뭐가 달라?', None)[0]['h'])
    ok('영문 질문은 영문 설명서에서 찾음', 'HyperArmor' in A.answer('what is HyperArmor?', None, A.i18n.T())[0]['h'])
    ok('지시문: 일반 질문은 제품으로 끌고 가지 않고, 번호와 버전은 자료에 있을 때만', 'do NOT steer' in A.FREE and 'only if it appears in MANUAL' in A.TALK)
    ok('일반 질문에는 환경 요약을 붙이지 않음', not any(b.get('ctx') for b in A.answer('우리는 왜 사는 걸까', None)))
    ok('일반 답에서 근거 없는 권고 번호 문장만 뺌', A.ground_ids('CVSS는 0.0부터 10.0까지입니다. VMSA-2099-0001을 보십시오.', 'q') == 'CVSS는 0.0부터 10.0까지입니다.')
finally: P.terminate()
print('PASS %d FAIL %d' % tuple(n)); sys.exit(1 if n[1] else 0)
