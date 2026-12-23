"""예시 데이터로 화면을 띄운다. 사용: python tests/demo_server.py [포트] — 관리자 암호는 README.md에 있는 예시 값"""
import copy, json, os, sys, tempfile
os.environ.setdefault('SC_MFA', '0')      # 예시 화면은 2단계 인증 없이 연다. 2단계 인증 시험은 tests/auth.py
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.environ.setdefault('SC_DATA', tempfile.mkdtemp(prefix='vmsec-demo-')); os.environ['SC_PORT'] = sys.argv[1] if len(sys.argv) > 1 else '8910'
sys.path[:0] = [HERE + '/../app', HERE + '/../vendor']
import rules, server as S
S.setpw('Demo-only-2026!'); d = json.load(open(HERE + '/../demo/demo.json', encoding='utf-8')); k = 'edemo00000001'
S.wr('envs.json', {k: dict(name='Production (example)', vc='vcenter.example.com', user='administrator@vsphere.local', nsx='nsx.example.com', nsxuser='audit', pin='ab' * 32, nsxpin='cd' * 32, ldappin='')})
M = lambda t, h, u, v, x: dict(k=t, host=h, ip='', ver=v, err='', v=x)
d['mg'] = [M('ops', 'operations.example.com', 'admin', '8.18.4.24871725', dict(SESSION_TIMEOUT_IN_MINUTES='30', ALLOW_CONCURRENT_LOGIN_SESSIONS='true', ENABLE_CERTIFICATE_VALIDATION_STANDARD_WAY='false', ACTIVATE_CREDENTIAL_OWNERSHIP='true', ALLOW_NON_IMPORTED_VIDM_USERS_ACCESS='true', ACTION_RETENTION_IN_DAYS='14', TELEMETRY_ENABLED='true')),
    M('srm', 'srm.example.com', 'admin', '9.0.2.8714', dict(time=dict(mode='NTP', ntp=['192.0.2.10']), syslog=[])),
    M('avi', 'avi.example.com', 'admin', '31.2.1', dict(basic=True, http=False, ntp=['192.0.2.10', '192.0.2.11'], lock=5, backup=dict(on=True, remote=[]), syslog=[], tls=dict(
        prof={'p1': dict(name='System-Standard', ver=['TLS 1.2'], curve='auto'), 'p2': dict(name='legacy-compat', ver=['TLS 1.0', 'TLS 1.1', 'TLS 1.2'], curve='auto'), 'p3': dict(name='pqc-hybrid', ver=['TLS 1.2', 'TLS 1.3'], curve='X25519MLKEM768:SecP256r1MLKEM768:X25519:P-256:P-384')},
        vs=[dict(name='vs-trading-web', on=True, ssl=True, prof='p3', waf=True, cert=['c1']), dict(name='vs-customer-portal', on=True, ssl=True, prof='p1', waf=False, cert=['c1']), dict(name='vs-partner-api', on=True, ssl=True, prof='p2', waf=False, cert=['c2']), dict(name='vs-internal-batch', on=True, ssl=False, prof='', waf=False, cert=[])],
        cert=[dict(id='c1', name='wildcard-example-com', kind='SSL_CERTIFICATE_TYPE_VIRTUALSERVICE', alg='RSA', end='2027-08-30'), dict(id='c2', name='partner-api', kind='SSL_CERTIFICATE_TYPE_VIRTUALSERVICE', alg='EC', end='2027-01-19')])))]
d['apps'] = [a for a in d['apps'] if a['vm'] not in ('operations01', 'srm01') and 'avi' not in (a.get('product') or a.get('name') or '').lower()]
def step(at, n):      # 조치 전 상태를 만들어 이력에 넣는다
    x = copy.deepcopy(d); x['at'] = at
    for i, h in enumerate(x['hosts']):
        if n > 1: h['lockdown'] = 'lockdownDisabled'; h['acceptance'] = 'CommunitySupported'
        h['fwIncoming'] = 'True'; h['adv'].update({'Security.AccountLockFailures': '0', 'Security.PasswordHistory': '0', 'UserVars.ESXiShellInteractiveTimeOut': '0', 'UserVars.SuppressShellWarning': '1'} if n else {}); h['ntp'] = [] if n > 1 else h['ntp']
        if n > 1: h['svc']['slpd'] = ['True', 'on']; h['svc']['ntpd'] = ['False', 'off']
    r = rules.evaluate(x, {}); return S.snap(r)
S.wr(k + '.json', d); S.wr(k + '-history.json', [step('2026-11-23T10:10:00', 2), step('2026-12-07T14:20:00', 1), S.snap(S.result(k))])
E = S.envs(); E[k]['mg'] = [dict(k=m['k'], host=m['host'], user='admin', pin='ef' * 32) for m in d['mg']]
def vcf(k2, name, vc, nsx, n, mg):      # VCF 9.1.1 도메인 예시
    x = copy.deepcopy(d); x.update(server=vc, version='9.1.1', build='25784172', mg=mg, apps=[], at='2026-12-21T09:4%d:00' % len(E)); x['hosts'] = x['hosts'][:n]; x['vms'] = [v for v in x['vms'] if 'vcenter' not in v['name']][:n * 5]; x['snaps'] = []; c = x['clusters'][0]; x['clusters'] = [dict(c, name=vc.split('-vc')[0] + '-cl01', vsan='True')]; x['vsan'] = [dict(name=vc.split('-vc')[0] + '-cl01', esa='True', rest='False', transit='false', rebalance='True', reserve='Reported', autopolicy='True', autoraid='True', claim='False', iscsi='False', file='False')]
    if x.get('rest', {}).get('version'): x['rest']['version']['version'] = '9.1.1.0100'
    for i, h in enumerate(x['hosts']): h.update(name='%s-esx%02d.example.com' % (vc.split('-vc')[0], i + 1), version='9.1.1', build='25782009')
    if x.get('nsx'): x['nsx']['version'] = '9.1.1.0100.25762940'
    S.wr(k2 + '.json', x); E[k2] = dict(name=name, grp='Seoul VCF', vc=vc, user='administrator@vsphere.local', nsx=nsx, nsxuser='audit', pin='ab' * 32, nsxpin='cd' * 32, ldappin='', mg=[dict(k=m['k'], host=m['host'], user='admin@local', pin='ef' * 32) for m in mg]); S.wr('envs.json', E); S.wr(k2 + '-history.json', [S.snap(S.result(k2))])
DM = lambda n, t, c: dict(name=n, type=t, status='ACTIVE', sso='vsphere.local', vc=[dict(host=c + '-vc01.example.com', ver='9.1.1.0100.25784172')], nsx=c + '-nsx.example.com', nsxver='9.1.1.0100.25762940')
vcf('edemo00000002', 'Seoul VCF mgmt', 'm01-vc01.example.com', 'm01-nsx.example.com', 4, [M('sddc', 'sddc.example.com', 'admin@local', '9.1.1.0200.25801071', dict(domains=[DM('mgmt', 'MANAGEMENT', 'm01'), DM('wld01', 'VI', 'w01')], backup=dict(on=True, to=['sftp.example.com (SFTP)'], plan=0), ntp=['192.0.2.10', '192.0.2.11'], dns=['192.0.2.10'], ceip='DISABLED', certs=[dict(name='m01-vc01.example.com', type='VCENTER', end='2028-12-10'), dict(name='sddc.example.com', type='SDDC_MANAGER', end='2027-01-30')]))])
vcf('edemo00000003', 'Seoul VCF wld01', 'w01-vc01.example.com', 'w01-nsx.example.com', 6, [])
print('http://127.0.0.1:%s' % os.environ['SC_PORT'], [x['cnt']['fail'] for x in S.rd(k + '-history.json')], flush=True); S.model.watch(); S.Server(('127.0.0.1', int(os.environ['SC_PORT'])), S.H).serve_forever()
