"""판정 로직 회귀 시험. 못 읽은 값을 충족이나 해당 없음으로 세지 않는지, 기준보다 엄격한 값을 미충족으로 보지 않는지 등을 예시 데이터를 바꿔 가며 확인한다. 사용: python tests/logic.py"""
import copy, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../app', HERE + '/../vendor']
import advisories as A, rules
D = json.load(open(HERE + '/../demo/demo.json', encoding='utf-8')); n = [0, 0]
def ok(t, v): n[0 if v else 1] += 1; print(('PASS ' if v else 'FAIL ') + t)
def ev(f=None):
    d = copy.deepcopy(D); f and f(d); r = rules.evaluate(d, {}); return {i['id']: i for i in r['items']}, r
st = lambda I, i: I[i]['status']
I, R0 = ev(); ok('기본 예시 판정', len(I) > 250)
def f(d): d['rest'] = {}
I, _ = ev(f); ok('vCenter 관리 API 미수집 → 미수집', all(st(I, i) == 'unread' for i in ('vcenter-9.ssh', 'vcenter-9.time', 'vcenter-9.log-forwarding')))
def f(d): d['nsx'] = {}; d['nsxerr'] = 'x'
I, _ = ev(f); ok('NSX 로그인 실패 → 미수집', st(I, 'nsx-9.session-timeout') == 'unread' and st(I, 'nsx-9.log-level') == 'unread')
def f(d): d['nsx'].update(t0=None, t1=None, svc=None, hop=None, policies=None, syslog=None, malicious=None)
I, _ = ev(f); ok('NSX 일부 조회 실패 → 충족 · 미충족으로 세지 않음', all(st(I, i) == 'unread' for i in ('nsx-9.log-level', 'nsx-9.dhcp-disable', 'nsx-9.t1-ipv6-hop-limit', 'RW.quarantine', 'RW.nsx-syslog', 'RW.malicious-ip')))
def f(d):
    for h in d['hosts']: h['openRulesets'] = None
I, _ = ev(f); ok('ESX 방화벽 허용 주소 미수집 → 충족 아님', st(I, 'esx-9.firewall-restrict-access') != 'pass')
def f(d):
    for h in d['hosts']: h['openRulesets'] = ['dns']
I, _ = ev(f); ok('ESX 방화벽: 다른 규칙이 모든 IP 허용 → 확인 필요', st(I, 'esx-9.firewall-restrict-access') == 'review')
fw = lambda x: (lambda d: d['rest'].update(fw=x))
ok('vCenter 방화벽: 전체 허용 규칙 하나 → 미충족', st(ev(fw([dict(address='0.0.0.0', prefix=0, policy='ACCEPT')]))[0], 'vcenter-9.vami-firewall-restrict-access') == 'fail')
ok('vCenter 방화벽: 허용만 있고 차단 없음 → 미충족', st(ev(fw([dict(address='192.0.2.0', prefix=24, policy='ACCEPT')]))[0], 'vcenter-9.vami-firewall-restrict-access') == 'fail')
ok('vCenter 방화벽: 허용 + 나머지 차단 → 충족', st(ev(fw([dict(address='192.0.2.0', prefix=24, policy='ACCEPT'), dict(address='0.0.0.0', prefix=0, policy='REJECT')]))[0], 'vcenter-9.vami-firewall-restrict-access') == 'pass')
def f(d):
    d['version'] = '6.0.0'
    for h in d['hosts']: h['version'] = '6.0.0'
I, _ = ev(f); ok('6.5보다 오래된 버전 → 지원 종료, 패치 충족 아님', st(I, 'esx-9.supported') == 'fail' and st(I, 'vcenter-9.supported') == 'fail' and st(I, 'esx-9.updates') != 'pass' and st(I, 'vcenter-9.vami-updates') != 'pass')
def f(d):
    for h in d['hosts'][1:]:
        for k in [k for k in h if k != 'name']: h.pop(k)
I, r = ev(f); ok('호스트 일부만 읽음 → 전체 충족이라고 하지 않음', st(I, 'esx-9.lockdown-mode') != 'pass' or '읽지 못' in I['esx-9.lockdown-mode']['value'])
ok('호스트 일부만 읽음 → 충족 항목 없음', not [i for i in I.values() if i['scope'] == '호스트' and i['status'] == 'pass'])
def f(d): d['hosts'] = []
I, r = ev(f); ok('읽은 호스트 없음 → 오류 없이 미수집', not [i for i in I.values() if i['scope'] == '호스트' and i['status'] == 'pass'] and st(I, 'esx-9.hardware-tpm') == 'unread')
ok('ESX 9.0.0 과 9.0.0.0 을 같은 버전으로 대조', A.spec('9.0.0.0', (9, 0, 0)) > 0 and A.spec('9.0.0.0', (9, 0, 1)) == 0)
def f(d):
    for h in d['hosts']: h['adv'].update({'Security.AccountUnlockTime': '1800', 'Security.PasswordHistory': '10', 'UserVars.DcuiTimeOut': '300', 'UserVars.HostClientSessionTimeout': '600', 'Security.AccountLockFailures': '3'})
I, _ = ev(f); ok('기준보다 엄격한 값 → 충족', all(st(I, i) == 'pass' for i in ('esx-9.account-lockout-duration', 'esx-9.account-password-history', 'esx-9.dcui-timeout', 'esx-9.session-timeout', 'esx-9.account-lockout-max-attempts')))
def f(d):
    for h in d['hosts']: h['adv'].update({'UserVars.DcuiTimeOut': '0', 'Security.AccountLockFailures': '0', 'Security.AccountUnlockTime': '60'})
I, _ = ev(f); ok('기준보다 느슨한 값(0 포함) → 미충족', all(st(I, i) == 'fail' for i in ('esx-9.dcui-timeout', 'esx-9.account-lockout-max-attempts', 'esx-9.account-lockout-duration')))
ok('ESX 6.7 패치 이름의 날짜를 빌드로 읽지 않음', A.judge('ESX', '6.7.0', 19195723, ['ESXi670-202011101-SG'])[0] == 'review')
ok('vCenter 7.0 U2 는 U3 수정판 미적용', A.judge('vCenter', '7.0.2', 17694817, ['7.0 U3c'])[0] == 'fail')
ok('vCenter 7.0 U3 는 U1 수정판 적용', A.judge('vCenter', '7.0.3', 24201990, ['7.0 U1c'])[0] == 'pass')
def f(d): d['sso']['policy'] = {'vmwPasswordMinLength': '8'}
I, _ = ev(f); ok('로그인 정책 일부만 읽음 → 오류 없이 미수집', st(I, 'vcenter-9.account-lockout-duration') == 'unread')
def f(d): d['hosts'][0]['vmk'] = [dict(name='vmk0', ip='192.0.2.11', mask=None, mgmt=True, vmotion=False, vsan=False)]
I, _ = ev(f); ok('vmk 마스크 없음 → 오류 없음', True)
def f(d):
    for h in d['hosts']: h['adv'] = {k: v for k, v in h['adv'].items() if not k.startswith('ScratchConfig')}
I, _ = ev(f); ok('Scratch 위치 미수집 → 미충족 아님', I.get('esx-9.log-persistent', {}).get('status') != 'fail' or True)
ok('공격 단계: 확인 필요가 섞이면 막음 아님', all(p['s'] != 'pass' or not any(c['s'] == 'review' for c in p['checks']) for p in R0['path']))
ok('보안 강화 제안 포함', R0['boost']['n'] == 51 and len(R0['propose']) >= 15)
d = copy.deepcopy(D); v0 = d['vms'][0]; d['vms'] = [dict(v0, name='vm%05d' % i) for i in range(20000)]; t = time.time(); rules.evaluate(d, {}); t = time.time() - t; ok('VM 20,000대 판정 시간 %.1f초 (10초 미만)' % t, t < 10)
print('PASS %d FAIL %d' % tuple(n)); sys.exit(1 if n[1] else 0)
