"""점검 기준 갱신 시험. 임시 폴더에 서버를 띄우고 시험용 키로 서명한 파일을 올려 본다. 사용: python tests/baseline.py"""
import base64, copy, http.client, json, os, secrets, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(prefix='vmsec-base-'); PORT = '8933'; sys.path[:0] = [HERE + '/../app', HERE + '/../vendor']
import ed25519
SK = secrets.token_bytes(32); os.environ.update(SC_DATA=D, SC_PORT=PORT, SC_MFA='0', SC_BASEPUB=ed25519.public(SK).hex())
import advisories, baseline, rules, server as S
PW = 'Test-only-2026!'; n = [0, 0]; K = 'ebase00000001'
S.setpw(PW); S.setpw('First-only-2026!', 'kim', must=0, totp='', off=0, made='', last='')
S.wr('envs.json', {K: dict(name='Example', vc='vcenter.example.com', user='a', nsx='', nsxuser='', pin='ab' * 32, nsxpin='', ldappin='')}); S.wr(K + '.json', json.load(open(HERE + '/../demo/demo.json', encoding='utf-8')))
def start(): 
    p = subprocess.Popen([sys.executable, HERE + '/../app/server.py'], env=dict(os.environ))
    for _ in range(80):
        try: rq('GET', '/api/me'); break
        except OSError: time.sleep(0.2)
    return p
def rq(m, p, b=None, ck=''):
    c = http.client.HTTPConnection('127.0.0.1', int(PORT), timeout=60); c.request(m, p, json.dumps(b) if b is not None else None, {'X-Scan': '1', 'Content-Type': 'application/json', 'Cookie': 'sc=' + ck})
    r = c.getresponse(); t = r.read(); k = (r.getheader('Set-Cookie') or '').split(';')[0].replace('sc=', '')
    try: j = json.loads(t)
    except ValueError: j = {}
    return r.status, j, k
def ok(t, v): n[0 if v else 1] += 1; print(('PASS ' if v else 'FAIL ') + t)
L = lambda f: json.load(open(HERE + '/../app/data/' + f, encoding='utf-8')); V0, KV = L('vmsa.json'), L('kev.json')
def make(made, extra=True, sk=SK, mut=None):
    v = copy.deepcopy(V0); v['made'] = made
    if extra:      # 예시 환경의 vCenter 8.0.3 에 해당하는 새 권고 한 건. 실제 악용 목록에도 넣는다
        v['adv'].insert(0, dict(id='VMSA-2027-0001', nid=1, date=made, what='시험용 새 권고입니다', prods=['vCenter'], rows=[dict(f='vCenter', ver='8.0', on='Any', cves=['CVE-2027-00001'], cvss=9.8, fix='8.0 U9')])); v['n'] = len(v['adv'])
    k = copy.deepcopy(KV); k['catalogVersion'] = made.replace('-', '.'); k['vulnerabilities'].append(dict(cveID='CVE-2027-00001', dateAdded=made, knownRansomwareCampaignUse='Known'))
    d = dict(vmsa=v, kev=k, en={'시험용 새 권고입니다': 'A new advisory for the test', '점검 기준': 'HIJACKED'})
    if mut: mut(d)
    return baseline.pack(d, sk).decode()
P = start()
try:
    a = rq('POST', '/api/login', dict(id='admin', pw=PW))[2]; u = rq('POST', '/api/login', dict(id='kim', pw='First-only-2026!'))[2]; up = lambda f, ck=a: rq('POST', '/api/baseline', dict(do='put', file=f), ck)
    b = rq('GET', '/api/me', ck=a)[1]['base']; ok('처음에는 제품에 포함된 판', b['made'] == V0['made'] and not b['updated'] and b['n'] == V0['n'])
    ok('로그인 전에는 기준 정보를 주지 않음', rq('GET', '/api/me')[1].get('base') is None and rq('POST', '/api/baseline', dict(do='drop'))[0] == 401)
    r0 = rq('GET', '/api/result/' + K, ck=a)[1]; f0 = r0['vcnt']['fail']; ok('예시 결과 판정', r0['vcnt']['total'] == V0['n'])
    ok('아무 파일이나 거부', up('hello')[0] == 400 and up(json.dumps(dict(kind='baseline', payload='AAAA', sig='00' * 64)))[0] == 400)
    import signed; ok('다른 종류로 서명한 파일 거부', up(signed.wrap('upgrade', base64.b64decode(json.loads(make('2027-01-15'))['payload']), SK).decode().replace('"upgrade"', '"baseline"'))[0] == 400)
    ok('다른 키로 서명한 파일 거부', up(make('2027-01-15', sk=secrets.token_bytes(32)))[0] == 400)
    t = json.loads(make('2027-01-15')); p = bytearray(base64.b64decode(t['payload'])); p[40] ^= 1; t['payload'] = base64.b64encode(bytes(p)).decode(); ok('내용을 바꾼 파일 거부', up(json.dumps(t))[0] == 400)
    ok('기준일이 같은 파일 거부', up(make(V0['made']))[0] == 400 and up(make('2025-01-01'))[0] == 400)
    ok('형식이 틀린 내용 거부', up(make('2027-01-15', mut=lambda d: d['vmsa'].pop('vc')))[0] == 400 and up(make('2027-01-15', mut=lambda d: d['vmsa']['adv'][0].update(id='<script>')))[0] == 400)
    ok('일반 사용자는 갱신 못 함', up(make('2027-01-15'), u)[0] == 403)
    ok('바뀐 것 없음', rq('GET', '/api/me', ck=a)[1]['base']['made'] == V0['made'] and not os.path.exists(D + '/baseline.vsb'))
    s, j, _ = up(make('2027-01-15')); ok('올바른 파일 적용', s == 200 and j['made'] == '2027-01-15' and j['updated'] and j['n'] == V0['n'] + 1 and j['builtin'] == V0['made'])
    r1 = rq('GET', '/api/result/' + K, ck=a)[1]; x = [v for v in r1['vuln'] if v['id'] == 'VMSA-2027-0001']
    ok('저장된 결과를 새 기준으로 다시 판정', r1['vcnt']['total'] == V0['n'] + 1 and r1['vcnt']['fail'] == f0 + 1 and x and x[0]['status'] == 'fail' and x[0]['kev']['ransom'] and r1['vmsadate'] == '2027-01-15')
    c = http.client.HTTPConnection('127.0.0.1', int(PORT), timeout=60); c.request('GET', '/api/result/' + K, headers={'Cookie': 'sc=' + a + '; lang=en'}); e = c.getresponse().read().decode()
    ok('새 권고의 영문 표시, 제품 문장은 바꾸지 못함', 'A new advisory for the test' in e and 'HIJACKED' not in e and '시험용' not in e)
    ok('더 오래된 파일로 내리지 못함', up(make('2027-01-10'))[0] == 400)
    ok('감사 기록', '점검 기준 갱신: %s → 2027-01-15' % V0['made'] in open(D + '/audit.log', encoding='utf-8').read() and '점검 기준 갱신 거부' in open(D + '/audit.log', encoding='utf-8').read())
    try: big = rq('POST', '/api/baseline', dict(do='put', file='x' * (3 << 20)), a)[0]
    except OSError: big = 413      # 서버가 본문을 읽지 않고 끊는다
    ok('큰 요청 거부', big == 413)
    P.terminate(); P.wait(); P = start(); a = rq('POST', '/api/login', dict(id='admin', pw=PW))[2]
    ok('다시 시작해도 유지', rq('GET', '/api/me', ck=a)[1]['base']['made'] == '2027-01-15')
    s, j, _ = rq('POST', '/api/baseline', dict(do='drop'), a); ok('제품에 포함된 판으로 되돌리기', s == 200 and j['made'] == V0['made'] and not j['updated'] and rq('GET', '/api/result/' + K, ck=a)[1]['vcnt']['fail'] == f0)
    up(make('2027-01-15'), a); P.terminate(); P.wait(); raw = bytearray(open(D + '/baseline.vsb', 'rb').read()); i = raw.index(b'"payload"') + 60; raw[i] = raw[i] ^ 1 if chr(raw[i] ^ 1).isalnum() else ord('A'); open(D + '/baseline.vsb', 'wb').write(bytes(raw)); P = start(); a = rq('POST', '/api/login', dict(id='admin', pw=PW))[2]
    ok('저장된 파일이 바뀌면 쓰지 않음', rq('GET', '/api/me', ck=a)[1]['base']['made'] == V0['made'] and '점검 기준 갱신 파일을 쓰지 않음' in open(D + '/audit.log', encoding='utf-8').read())
    import datetime as dt
    i = baseline.info(dt.date.fromisoformat(V0['made']) + dt.timedelta(days=61)); ok('61일 지나면 갱신 권고', i['old'] and i['age'] == 61 and not baseline.info(dt.date.fromisoformat(V0['made']) + dt.timedelta(days=60))['old'])
finally: P.terminate()
print('PASS %d FAIL %d' % tuple(n)); sys.exit(1 if n[1] else 0)
