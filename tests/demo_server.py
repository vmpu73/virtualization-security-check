"""예시 데이터로 화면을 띄운다. 사용: python tests/demo_server.py [포트] — 관리자 암호는 README.md에 있는 예시 값"""
import copy, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.environ.setdefault('SC_DATA', tempfile.mkdtemp(prefix='vmsec-demo-')); os.environ['SC_PORT'] = sys.argv[1] if len(sys.argv) > 1 else '8910'
sys.path[:0] = [HERE + '/../app', HERE + '/../vendor']
import rules, server as S
S.setpw('Demo-only-2026!'); d = json.load(open(HERE + '/../demo/demo.json', encoding='utf-8')); k = 'edemo00000001'
S.wr('envs.json', {k: dict(name='Production (example)', vc='vcenter.example.com', user='administrator@vsphere.local', nsx='nsx.example.com', nsxuser='audit', pin='ab' * 32, nsxpin='cd' * 32, ldappin='')})
def step(at, n):      # 조치 전 상태를 만들어 이력에 넣는다
    x = copy.deepcopy(d); x['at'] = at
    for i, h in enumerate(x['hosts']):
        if n > 1: h['lockdown'] = 'lockdownDisabled'; h['acceptance'] = 'CommunitySupported'
        h['fwIncoming'] = 'True'; h['adv'].update({'Security.AccountLockFailures': '0', 'Security.PasswordHistory': '0', 'UserVars.ESXiShellInteractiveTimeOut': '0', 'UserVars.SuppressShellWarning': '1'} if n else {}); h['ntp'] = [] if n > 1 else h['ntp']
        if n > 1: h['svc']['slpd'] = ['True', 'on']; h['svc']['ntpd'] = ['False', 'off']
    r = rules.evaluate(x, {}); return S.snap(r)
S.wr(k + '.json', d); S.wr(k + '-history.json', [step('2026-11-23T10:10:00', 2), step('2026-12-07T14:20:00', 1), S.snap(S.result(k))])
print('http://127.0.0.1:%s' % os.environ['SC_PORT'], [x['cnt']['fail'] for x in S.rd(k + '-history.json')], flush=True); S.Server(('127.0.0.1', int(os.environ['SC_PORT'])), S.H).serve_forever()
