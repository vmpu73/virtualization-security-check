# -*- coding: utf-8 -*-
"""공격 시뮬레이션. 실제 공격은 하지 않는다. 점검에서 읽은 설정값과 보안 권고 판정으로 시나리오마다 공격이 어느 단계까지 진행되는지 계산한다.
단계마다 그 단계를 막는 설정(점검 항목, 보안 패치, 자가 점검)을 대응시키고, 막는 설정이 모두 충족이면 그 단계에서 차단된 것으로 본다.
조치 단계(1 보안 패치, 2~4 설정)를 적용했다고 가정한 결과도 함께 계산해 조치 전과 후를 비교한다.
공격 기법 번호는 MITRE ATT&CK Enterprise의 기법 번호다."""
P, F, R, N = 'pass', 'fail', 'review', 'na'
# 장면의 위치: ext 외부, user 업무망 단말과 계정, web 공개 서비스, vm 업무 VM, vc vCenter, nsx 네트워크(NSX), esx ESX 호스트, data VM 디스크, bak 백업과 사본, log 로그 서버
SC = [
 dict(k='ransom', t='관리자 계정 탈취 후 전체 암호화', who='외부 공격 조직', goal='모든 VM의 디스크를 암호화하고 복구 수단을 없앰',
  d='직원을 사칭해 관리자 계정을 얻은 뒤 vCenter와 ESX 호스트를 차례로 장악하고 모든 VM을 암호화하는 공격입니다. 가상화 환경을 노린 랜섬웨어 사고의 대표적인 진행 방식입니다.',
  steps=[('ext', 'user', '관리자 계정 탈취', '헬프데스크에 직원을 사칭해 암호를 재설정하고 가상화 관리자 그룹의 계정을 얻습니다.', 'T1078', 'Valid Accounts', ['RW.admin-count', 'CL-11', 'vcf-9.mfa']),
         ('user', 'vc', 'vCenter 장악', '얻은 계정으로 로그인하거나 패치되지 않은 취약점으로 인증을 우회합니다.', 'T1190', 'Exploit Public-Facing Application', ['@vCenter', 'vcenter-9.vami-firewall-restrict-access', 'vcenter-9.ssh']),
         ('vc', 'esx', 'ESX 호스트로 이동', 'vCenter에서 호스트의 SSH를 켜고 root로 접속합니다.', 'T1021.004', 'Remote Services: SSH', ['@ESX', 'esx-9.lockdown-mode', 'esx-9.ssh', 'esx-9.firewall-restrict-access']),
         ('esx', 'bak', '복구 수단 제거', '암호화하기 전에 관리 구성 백업과 스냅샷을 지웁니다.', 'T1490', 'Inhibit System Recovery', ['RW.vc-backup', 'nsx-9.backup', 'CL-18']),
         ('esx', 'data', '암호화 프로그램 실행', 'VM을 모두 끄고 호스트에서 암호화 프로그램을 실행해 디스크 파일을 암호화합니다.', 'T1486', 'Data Encrypted for Impact', ['esx-9.vib-trusted-binaries', 'esx-9.secureboot-enforcement']),
         ('esx', 'log', '흔적 삭제', '호스트의 기록을 지워 원인과 경로를 찾지 못하게 합니다.', 'T1070', 'Indicator Removal', ['esx-9.log-forwarding', 'esx-9.log-audit-local', 'esx-9.log-audit-forwarding', 'vcenter-9.log-forwarding'])]),
 dict(k='exploit', t='패치되지 않은 vCenter 취약점 악용', who='외부 공격 조직', goal='계정 없이 vCenter의 관리 권한을 얻음',
  d='계정을 훔치지 않고, 관리망에서 닿는 vCenter의 알려진 취약점을 이용해 바로 관리 권한을 얻는 공격입니다. 보안 권고가 나온 뒤 패치가 늦은 환경을 노립니다.',
  steps=[('ext', 'user', '관리망 도달', '업무망의 단말을 거쳐 vCenter 관리 주소에 접근합니다.', 'T1133', 'External Remote Services', ['vcenter-9.vami-firewall-restrict-access', 'CL-06', 'vcf-9.perimeter-firewall']),
         ('user', 'vc', '취약점 악용', '공개된 취약점으로 vCenter에서 명령을 실행합니다.', 'T1190', 'Exploit Public-Facing Application', ['@vCenter']),
         ('vc', 'esx', '호스트 제어', 'vCenter가 가진 권한으로 모든 호스트의 설정을 바꿉니다.', 'T1078', 'Valid Accounts', ['esx-9.lockdown-mode', 'esx-9.ssh', 'esx-9.shell-warning']),
         ('esx', 'data', '암호화 프로그램 실행', '호스트에서 암호화 프로그램을 실행합니다.', 'T1486', 'Data Encrypted for Impact', ['esx-9.vib-trusted-binaries', 'esx-9.secureboot-enforcement'])]),
 dict(k='escape', t='업무 VM에서 호스트로 탈출', who='VM 한 대를 장악한 공격자', goal='VM의 경계를 넘어 호스트와 다른 VM에 접근',
  d='침투한 VM 안에서 가상 장치의 취약점을 이용해 ESX 호스트로 빠져나오는 공격입니다. 성공하면 같은 호스트의 모든 VM이 영향을 받습니다.',
  steps=[('ext', 'vm', '업무 VM 장악', '업무 서버의 취약점이나 탈취한 계정으로 VM 한 대의 관리자 권한을 얻습니다.', 'T1068', 'Exploitation for Privilege Escalation', ['@VMware Tools', 'guest-9.tools-updates']),
         ('vm', 'esx', '호스트로 탈출', '가상 장치의 취약점으로 VM 밖 호스트에서 코드를 실행합니다.', 'T1611', 'Escape to Host', ['@ESX', 'vm-9.remove-unnecessary-devices', 'vm-9.virtual-hardware']),
         ('esx', 'esx', '호스트에서 실행 유지', '호스트에 올린 프로그램을 실행합니다.', 'T1059', 'Command and Scripting Interpreter', ['esx-9.vib-trusted-binaries', 'esx-9.tpm-trusted-binaries']),
         ('esx', 'data', '다른 VM의 디스크 접근', '같은 호스트의 다른 VM 디스크를 읽거나 암호화합니다.', 'T1486', 'Data Encrypted for Impact', ['esx-9.secureboot-enforcement', 'vm-9.secure-boot'])]),
 dict(k='lateral', t='감염된 VM의 내부 확산', who='VM 한 대를 장악한 공격자', goal='같은 망의 다른 서버와 관리 시스템으로 확산',
  d='감염된 서버 한 대에서 시작해 같은 망의 다른 서버와 관리 영역으로 번지는 공격입니다. 내부 통신을 제한하지 않은 환경에서 피해가 커집니다.',
  steps=[('ext', 'vm', '내부 정찰', '감염된 VM에서 주변 서버와 네트워크 장비 정보를 수집합니다.', 'T1046', 'Network Service Discovery', ['vcenter-9.network-restrict-discovery-protocol', 'RW.dfw-default']),
         ('vm', 'nsx', '옆 서버로 이동', '같은 망의 다른 서버에 원격 접속하거나 취약점을 공격합니다.', 'T1210', 'Exploitation of Remote Services', ['RW.dfw-default', 'RW.idps']),
         ('nsx', 'vc', '관리 영역 접근', '업무 서버에서 vCenter와 호스트의 관리 주소에 접속합니다.', 'T1021', 'Remote Services', ['vcenter-9.vami-firewall-restrict-access', 'esx-9.firewall-restrict-access', 'CL-13']),
         ('vm', 'vm', '격리 실패', '감염을 발견한 뒤에도 해당 VM의 통신을 바로 끊지 못합니다.', 'T1570', 'Lateral Tool Transfer', ['RW.quarantine'])]),
 dict(k='brute', t='ESX 호스트 직접 침입', who='관리망에 들어온 공격자', goal='vCenter를 거치지 않고 호스트의 root 권한을 얻음',
  d='vCenter를 거치지 않고 ESX 호스트의 SSH에 직접 접속을 시도하는 공격입니다. 호스트에 직접 들어오면 vCenter의 권한 관리와 기록을 피할 수 있습니다.',
  steps=[('ext', 'user', '관리망 도달', '업무망의 단말을 거쳐 호스트의 관리 주소에 접근합니다.', 'T1133', 'External Remote Services', ['esx-9.firewall-restrict-access', 'esx-9.firewall-incoming-default', 'CL-06']),
         ('user', 'esx', 'SSH 접속 시도', '켜져 있는 SSH 서비스에 접속합니다.', 'T1021.004', 'Remote Services: SSH', ['esx-9.ssh', 'esx-9.lockdown-mode']),
         ('esx', 'esx', '암호 대입', 'root 계정에 암호를 반복해서 시도합니다.', 'T1110', 'Brute Force', ['esx-9.account-lockout-max-attempts', 'esx-9.account-lockout-duration', 'esx-9.password-complexity']),
         ('esx', 'esx', 'Shell 세션 유지', '접속한 Shell을 닫지 않고 계속 사용합니다.', 'T1059', 'Command and Scripting Interpreter', ['esx-9.shell-interactive-timeout', 'esx-9.shell-timeout', 'esx-9.shell-warning']),
         ('esx', 'data', '암호화 프로그램 실행', '호스트에서 암호화 프로그램을 실행합니다.', 'T1486', 'Data Encrypted for Impact', ['esx-9.vib-trusted-binaries', 'esx-9.secureboot-enforcement'])]),
 dict(k='persist', t='악성 패키지 설치와 은닉', who='호스트 권한을 얻은 공격자', goal='재부팅과 패치 뒤에도 남는 통로를 설치',
  d='호스트에 서명되지 않은 패키지(VIB)를 설치해 재부팅 뒤에도 남는 통로를 만드는 공격입니다. 암호화하지 않고 오래 머물며 정보를 빼내는 공격에 쓰입니다.',
  steps=[('ext', 'esx', '서명 없는 패키지 설치', '허용 수준을 낮추고 서명되지 않은 VIB를 설치합니다.', 'T1505.006', 'Server Software Component: vSphere Installation Bundles', ['esx-9.vib-acceptance-level-supported']),
         ('esx', 'esx', '재부팅 뒤 유지', '호스트를 다시 켜도 설치한 패키지가 함께 실행됩니다.', 'T1542', 'Pre-OS Boot', ['esx-9.secureboot-enforcement', 'esx-9.hardware-secureboot', 'esx-9.tpm-configuration']),
         ('esx', 'vm', 'VM 명령 실행', '호스트에서 VM 안으로 명령을 보내고 파일을 가져옵니다.', 'T1059', 'Command and Scripting Interpreter', ['esx-9.vib-trusted-binaries', 'guest-9.tools-deactivate-guestoperations']),
         ('esx', 'log', '기록 회피', '호스트의 기록을 지우거나 남기지 않습니다.', 'T1562', 'Impair Defenses', ['esx-9.log-forwarding', 'esx-9.log-audit-local', 'esx-9.log-audit-forwarding', 'esx-9.log-persistent'])]),
 dict(k='destroy', t='복구 수단 파괴', who='관리 권한을 얻은 공격자', goal='백업과 스냅샷을 없애 복구를 막음',
  d='암호화보다 먼저 백업과 스냅샷을 지워 복구를 막는 공격입니다. 이 단계가 성공하면 몸값을 내지 않고 복구할 방법이 사라집니다.',
  steps=[('ext', 'vc', '관리 구성 백업 삭제', 'vCenter와 NSX의 구성 백업을 지우거나 백업이 없는 상태를 이용합니다.', 'T1490', 'Inhibit System Recovery', ['RW.vc-backup', 'nsx-9.backup']),
         ('vc', 'data', '스냅샷 삭제', 'vCenter 권한으로 VM의 스냅샷을 모두 삭제합니다.', 'T1485', 'Data Destruction', ['CL-18', 'RW.old-snapshot']),
         ('vc', 'bak', '백업 시스템 접근', '운영 계정과 같은 계정으로 백업 서버에 접속해 사본을 지웁니다.', 'T1078', 'Valid Accounts', ['CL-02', 'CL-12']),
         ('bak', 'bak', '복구 지연', '복구 순서와 검증 절차가 없어 복구에 시간이 걸립니다.', 'T1490', 'Inhibit System Recovery', ['CL-10', 'CL-19', 'CL-20'])]),
 dict(k='web', t='공개 웹 서비스 침투', who='외부 공격자', goal='공개한 웹 서비스를 거쳐 내부 서버에 도달',
  d='인터넷에 공개한 웹이나 API의 취약점으로 들어와 내부 서버로 이동하는 공격입니다. 외부에서 직접 닿는 유일한 지점이어서 가장 자주 시도됩니다.',
  steps=[('ext', 'web', '웹 취약점 공격', '요청 값을 조작해 웹 서버에서 명령을 실행합니다.', 'T1190', 'Exploit Public-Facing Application', ['CL-16', '@Avi']),
         ('web', 'ext', '외부 명령 서버 연결', '장악한 서버에서 외부의 명령 서버로 통신을 엽니다.', 'T1071', 'Application Layer Protocol', ['RW.malicious-ip', 'CL-15']),
         ('web', 'vm', '내부 서버로 이동', '웹 서버에서 데이터베이스와 내부 서버로 접속합니다.', 'T1210', 'Exploitation of Remote Services', ['RW.dfw-default', 'RW.idps']),
         ('vm', 'vm', '격리 실패', '감염을 발견한 뒤에도 해당 VM의 통신을 바로 끊지 못합니다.', 'T1570', 'Lateral Tool Transfer', ['RW.quarantine'])]),
 dict(k='sniff', t='내부 통신 도청과 위조', who='VM 한 대를 장악한 공격자', goal='다른 VM의 통신과 이동 중인 메모리를 가로챔',
  d='감염된 VM이나 내부자가 가상 스위치의 설정을 이용해 다른 VM의 통신을 엿보거나 위조하는 공격입니다. 암호와 업무 데이터가 유출됩니다.',
  steps=[('ext', 'vm', '통신 엿보기', '가상 스위치에서 다른 VM의 통신을 받아 봅니다.', 'T1040', 'Network Sniffing', ['vcenter-9.network-reject-promiscuous-mode-dvportgroup', 'esx-9.network-standard-reject-promiscuous-mode', 'vcenter-9.network-restrict-port-mirroring']),
         ('vm', 'nsx', '주소 위조', '다른 서버의 주소로 가장해 통신을 가로챕니다.', 'T1557', 'Adversary-in-the-Middle', ['vcenter-9.network-reject-forged-transmit-dvportgroup', 'vcenter-9.network-reject-mac-changes-dvportgroup', 'nsx-9.reverse-path-forwarding']),
         ('nsx', 'esx', '이동 중인 VM 메모리 가로채기', '호스트 사이를 옮겨 가는 VM의 메모리 내용을 읽습니다.', 'T1040', 'Network Sniffing', ['vm-9.vmotion-encrypted', 'esx-9.vmk-vmotion']),
         ('esx', 'vc', '관리 통신 해독', '약한 암호화 방식으로 주고받는 관리 통신을 해독합니다.', 'T1557', 'Adversary-in-the-Middle', ['esx-9.tls-ciphers', 'vcenter-9.tls-ciphers', 'esx-9.vmk-management'])])]
MODE = [(0, '현재'), (1, '1단계 조치 뒤'), (2, '2단계 조치 뒤'), (3, '3단계 조치 뒤'), (4, '4단계 조치 뒤')]
def _checks(ids, S, vuln, CL):
    c = []
    for i in ids:
        if i[0] == '@':
            x = [v for v in vuln if v['comp'] == i[1:]]; b = [v for v in x if v['status'] == F]; k = [v for v in b if v['kev']['on']]
            if x: c.append(dict(id=i, kind='patch', t=i[1:] + ' 보안 패치', s=F if b else R if any(v['status'] == R for v in x) else P, st=1, v=('미적용 권고 %d건, 실제 악용 %d건' % (len({v['id'] for v in b}), len({v['id'] for v in k}))) if b else '확인 필요' if any(v['status'] == R for v in x) else '적용됨'))
        elif i in S and S[i]['status'] != N: q = S[i]; c.append(dict(id=i, kind='item', t=q['title'], s=R if q['status'] == 'ask' else q['status'], st=q.get('stage') or 0, v=q['value'] or ('고객 확인 필요' if q['status'] == 'ask' else '')))
        elif i in CL: q = CL[i]; c.append(dict(id=i, kind='ask', t=q['t'], s=R if q['s'] == 'ask' else q['s'], st=0, v=q['v'] or ('고객 확인 필요' if q['s'] == 'ask' else '')))
    return c
def _judge(c, n=0):
    """막는 설정이 모두 충족이면 차단(pass), 모두 미충족이면 열림(fail), 섞이면 일부 막음(review), 읽은 값이 없으면 판정 없음(na). n단계까지 조치했다고 가정하면 그 단계의 미충족을 충족으로 본다"""
    s = [P if x['s'] == F and x['st'] and x['st'] <= n else x['s'] for x in c]
    return N if not s else P if all(x == P for x in s) else F if all(x == F for x in s) else R
def _run(st, n):
    o = []; stop = None
    for i, x in enumerate(st):
        j = _judge(x['checks'], n); o.append(j)
        if j == P and stop is None: stop = i
    reach = len(st) if stop is None else stop
    return dict(s=o, stop=stop, reach=reach, v='block' if stop is not None else 'open' if all(x in (F, N) for x in o) and any(x == F for x in o) else 'part')
def build(r):
    S = {i['id']: i for i in r['items']}; CL = {c['id']: c for c in r['checklist']}; o = []
    for sc in SC:
        st = [dict(no=n, a=a, b=b, t=t, d=d, tid=tid, tn=tn, checks=_checks(ids, S, r['vuln'], CL)) for n, (a, b, t, d, tid, tn, ids) in enumerate(sc['steps'], 1)]
        if sum(bool(x['checks']) for x in st) < 2: continue
        runs = [dict(_run(st, n), n=n, t=t) for n, t in MODE]; fix = next((x['n'] for x in runs if x['v'] == 'block'), None)
        o.append(dict(k=sc['k'], t=sc['t'], who=sc['who'], goal=sc['goal'], d=sc['d'], steps=st, runs=runs, v=runs[0]['v'], reach=runs[0]['reach'], n=len(st), fix=fix))
    o.sort(key=lambda x: ({'open': 0, 'part': 1, 'block': 2}[x['v']], -x['reach'] / x['n']))
    for i, x in enumerate(o, 1): x['no'] = i
    return dict(list=o, cnt={k: sum(x['v'] == k for x in o) for k in ('open', 'part', 'block')}, n=len(o))
