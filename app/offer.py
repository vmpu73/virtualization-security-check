# -*- coding: utf-8 -*-
"""제품별 제안. 별도 라이선스 제품마다 이 환경에서 확인된 근거, 도입하면 달라지는 것(공격 단계별 방어의 도입 전과 후),
도입 과정(검증 → 구축 → 적용 확대 → 결과 확인), 결과를 확인하는 화면과 지표를 한 묶음으로 만든다.
도입 전과 후의 수치는 보안 기능 목록(adopt)과 공격 시나리오(path)의 판정에서 계산한다. 판정 개수와 보안 점수에는 넣지 않는다.
제품 기능, 구성요소, 화면 이름은 Broadcom 공개 문서(SRC)에 적힌 것만 쓴다."""
TD = 'https://techdocs.broadcom.com/us/en/'
SRC = {'ha': TD + 'vmware-cis/vcf/hyperarmor/1-0.html',
       'vd': TD + 'vmware-security-load-balancing/vdefend/vdefend-firewall/9-1.html',
       'ssp': TD + 'vmware-security-load-balancing/vdefend/security-services-platform/5-2.html',
       'avi': TD + 'vmware-security-load-balancing/avi-load-balancer/avi-load-balancer/31-2.html',
       'pnr': TD + 'vmware-cis/vcf/protection-and-recovery/9-1.html',
       'zt': TD + 'vmware-cis/vcf/vcf-9-0-and-later/9-1/design/design-blueprints-for/security-modernization.html'}
ON = ('on', 'part')
SOL = [      # 기호, 이름, 제품, 기능 id, 검증 계획 기호, 금융위 구분, 왜 필요한가, 달라지는 것(지금, 도입 뒤), 구축, 적용 확대, 결과 확인(위치, 지표), 성과 지표, 전제, 유의, 재점검, 문서
 dict(k='ha', t='하이퍼바이저 실행 통제', prod='VMware HyperArmor', caps=('a3', 'a5', 'a6'), plan='hyp', fsc=('2', '4'),
  why='ESX 호스트에는 백신이나 EDR을 설치하기 어려워, 공격자가 호스트에 닿으면 막을 수단이 적습니다. HyperArmor는 호스트 안에서 실행을 통제해 패치 전의 취약점 악용, 탈취한 계정의 SSH 접속, 암호화 프로그램 실행을 차단합니다.',
  gain=[('보안 패치를 적용하기 전에는 알려진 취약점이 그대로 노출됨', 'Exploit Prevention 규칙이 악용 동작을 실행 단계에서 차단. 패치는 정기 작업 일정에 맞춰 적용'),
        ('계정과 암호를 알면 SSH로 호스트에 접속할 수 있음', 'SSH 로그인에 일회용 번호(TOTP)를 추가로 요구'),
        ('호스트에 올린 프로그램과 스크립트가 실행되었는지 알기 어려움', '허용하지 않은 파일, 명령, VIB의 실행을 차단하고 이벤트로 기록')],
  build=['vCenter에 서비스 계정을 만들고 전용 역할을 부여', 'Management Console(OVA, 16 vCPU, 32 GB, 256 GB)을 배포하고 vCenter를 연결', '호스트에 에이전트를 설치(vLCM 또는 esxcli, 유지보수 모드 필요, 재부팅 없음)하고 등록', '라이선스 등록, Syslog 전달, 콘솔 백업 구성'],
  roll=['보안 그룹을 Monitor 모드로 운영해 정상 작업에서 생기는 이벤트를 확인', '백업 에이전트 같은 정상 프로그램을 파일 승인과 규칙으로 정리', 'SSH를 쓰는 관리자 계정을 다중 인증에 등록', '시험 클러스터부터 Enforce 모드로 바꾸고 핵심 클러스터로 확대'],
  see=[('HyperArmor 콘솔의 Home 대시보드', 'Hypervisors(연결, 오프라인), Groups in Enforce mode, Active Security Alerts, Most Matched Rules'),
       ('HyperArmor 콘솔의 Reports', 'Protection coverage, Policy effectiveness, SSH MFA, File approvals 보고서와 CSV 내보내기'),
       ('HyperArmor 콘솔의 Events, Alerts, Audit Logs', '차단하거나 관찰한 실행, 보안 알림, 관리자 작업 기록'), ('로그 서버', 'Settings의 Syslog로 전달한 이벤트, 알림, 감사 로그')],
  kpi=['에이전트를 등록한 호스트의 비율', 'Enforce 모드인 보안 그룹의 수', '다중 인증에 등록한 SSH 관리자 계정의 비율', '차단한 실행 시도 건수'],
  need=['ESX와 vCenter 8.0 Update 3 ~ 9.1.x', 'Management Console용 자원과 고정 IP(IPv4)', '별도 라이선스(Advanced Service)'],
  note='Host Profiles, stateless ESX, nested ESX, vSAN Witness Appliance는 지원하지 않습니다. 정기 패치를 대신하지 않습니다.',
  re='이 점검은 HyperArmor의 설정을 직접 읽지 않습니다. 고객 확인 항목의 답변으로 사용 중 상태를 반영하고, SSH와 실행 통제 항목은 다시 판정합니다.', src='ha'),
 dict(k='dfw', t='내부 확산 차단', prod='VMware vDefend Distributed Firewall', caps=('c2', 'c3', 'c4', 'c9', 'c1', 'c8', 'b4'), plan='dfw', fsc=('1',),
  why='경계 방화벽은 같은 망 안에서 서버끼리 주고받는 통신을 보지 못합니다. 서버 한 대가 감염되면 같은 망의 다른 서버와 관리 시스템으로 번집니다. 분산 방화벽은 VM의 가상 NIC마다 적용되어 필요한 통신만 허용합니다.',
  gain=[('같은 망 안의 VM은 서로 제한 없이 통신함', 'VM마다 허용한 통신만 통과. 한 서버가 감염되어도 다른 서버로 번지기 어려움'),
        ('감염된 VM을 분리하려면 네트워크 작업이 필요함', '태그를 붙이면 해당 VM의 통신을 바로 차단'),
        ('vCenter, NSX Manager 같은 관리 VM 사이의 통신에 통제가 없음', '관리 영역에도 구역별 정책을 적용')],
  build=['클러스터를 NSX로 준비. VLAN 포트 그룹을 그대로 쓰는 경우 Distributed Security for VDS를 활성화', '방화벽에서 제외할 VM(부하 분산기, 방화벽 VM)을 제외 목록에 등록', 'Security Services Platform을 배포해 Security Intelligence로 통신 흐름을 수집', '정책 계층(Infrastructure, Environment, Application)과 그룹 기준을 설계'],
  roll=['기본 규칙을 허용과 로그 기록으로 두고 실제 통신 흐름을 확인', 'DNS, NTP, 백업 같은 공통 서비스와 구역 분리 정책부터 적용', '업무별 허용 규칙을 적용한 뒤 마지막에 기본 규칙을 차단으로 변경', '격리 태그 정책을 사고 대응 절차에 연결'],
  see=[('Security Services Platform의 Security Assessment Report', 'Security Segmentation Score(Calculate Score로 계산)'), ('Security Intelligence의 Security Explorer, Policy Recommendations', '통신 흐름 그림과 규칙 추천'), ('Security Intelligence의 Policy Monitoring', '정책에서 벗어난 통신의 알림'),
       ('분산 방화벽 규칙의 통계와 로그', '규칙별 적중 횟수와 차단 기록'), ('로그 서버', '방화벽 규칙 로그와 규칙 변경 이력')],
  kpi=['분산 방화벽 정책을 적용한 VM의 비율', '정책이 적용되지 않은 통신의 수', '기본 규칙이 차단인 구역의 수', '격리 태그를 붙인 뒤 통신 차단까지 걸린 시간'],
  need=['NSX로 준비한 클러스터', 'vDefend Firewall 라이선스', 'Security Intelligence를 쓰려면 Security Services Platform용 자원(작업 노드 2개 이상)'],
  note='기본 규칙을 차단으로 바꾸는 작업은 통신 흐름을 충분히 확인한 뒤 마지막에 진행합니다. Security Segmentation Score는 평가를 돕는 값이며 보안 구조가 유효하다는 증명이 아닙니다.',
  re='다시 점검하면 분산 방화벽 기본 규칙, 감염 VM 격리 정책, Malicious IP 차단 항목의 결과와 4단계(다른 서버로 확산)의 방어 상태가 바뀝니다.', src='vd'),
 dict(k='atp', t='내부 침입 탐지와 차단', prod='VMware vDefend Advanced Threat Prevention', caps=('c5', 'c6', 'c7'), plan='atp', fsc=('5',),
  why='허용한 통신 안에도 공격이 숨어 있습니다. 정상 포트로 들어오는 취약점 공격, 악성 파일 전송, 평소와 다른 통신은 방화벽 규칙만으로 구분할 수 없습니다. 가상화 계층에서 VM 가까이의 통신을 검사해 탐지하고 차단합니다.',
  gain=[('같은 호스트와 같은 세그먼트 안의 통신은 물리 보안 장비가 볼 수 없음', 'Distributed IDS/IPS가 VM 사이의 통신을 검사해 알려진 공격을 탐지하고 차단'),
        ('VM 사이로 옮겨지는 악성 파일을 확인할 수단이 없음', 'Malware Prevention이 전송되는 파일을 검사'),
        ('평소와 다른 통신과 흩어진 탐지 결과를 사람이 직접 연결해야 함', 'NTA가 이상 통신을 찾고, NDR이 관련 이벤트를 하나의 공격 흐름(campaign)으로 묶어 표시')],
  build=['Security Services Platform을 배포(NTA는 작업 노드 5개 이상 필요)', 'IDS/IPS 시그니처 갱신 경로를 구성', '보호할 서버 그룹에 IDS/IPS 프로파일과 규칙을 작성', 'NTA와 탐지기를 활성화하고 이벤트의 로그 서버 전달을 구성'],
  roll=['규칙 동작을 Detect로 두고 2~4주 운영해 오탐 예외를 정리', '인터넷에 가까운 서버와 중요 서버부터 Detect and Prevent로 전환', 'NTA 탐지기의 학습 기간이 지난 뒤 이상 통신 알림을 검토', '위험도가 높은 이벤트를 감염 VM 격리 절차에 연결'],
  see=[('NSX Manager의 Threat Event Monitoring', 'IDS/IPS 탐지와 차단 이벤트, 영향도, 공격 대상 VM'), ('Security Services Platform의 Security Assessment Report', 'Advanced Threat Prevention Score'), ('Security Services Platform의 NDR', '관련 이벤트를 묶은 campaign과 MITRE ATT&CK 단계'),
       ('로그 서버', 'Syslog로 전달한 IDS/IPS 이벤트')],
  kpi=['IDS/IPS를 적용한 VM의 수', '차단으로 운영하는 규칙의 비율', '영향도 Critical, High 이벤트의 처리 건수', '탐지부터 격리까지 걸린 시간'],
  need=['NSX와 Security Services Platform의 호환 버전(도입 전 확인)', 'vDefend Firewall과 Advanced Threat Prevention 라이선스', 'NTA, NDR, Malware Prevention에는 Security Services Platform용 자원'],
  note='성능 영향은 검증에서 CPU 사용률과 지연을 측정해 적용 범위를 정합니다. DNS 기반 탐지기는 DNS context profile을 쓰는 분산 방화벽 규칙이 있어야 동작합니다.',
  re='다시 점검하면 Distributed IDS/IPS 적용 상태와 4단계(다른 서버로 확산), 7단계(흔적 삭제)의 방어 상태가 바뀝니다.', src='ssp'),
 dict(k='avi', t='공개 웹과 API 보호', prod='VMware Avi Load Balancer WAF', caps=('d4', 'd3', 'd2', 'd5', 'd1'), plan='avi', fsc=('1', '3', '5'),
  why='인터넷에 공개한 웹과 API는 공격이 가장 먼저 닿는 곳입니다. 요청 값을 조작한 공격과 자동화 도구를 이용한 대량 시도는 서버 설정만으로 막기 어렵습니다. 서비스 앞에서 요청을 검사해 공격을 걸러 냅니다.',
  gain=[('조작된 요청이 웹 서버와 애플리케이션까지 도달함', 'WAF가 SQL Injection 같은 웹 공격과 알려진 취약점 공격을 요청 단계에서 차단'),
        ('계정 대입, 대량 조회 같은 자동화 시도를 구분하지 못함', 'Bot Management와 접속 횟수 제한으로 자동화 도구와 과도한 요청을 구분해 제한'),
        ('서비스마다 TLS 설정과 인증서를 따로 관리함', '서비스 앞에서 TLS를 종단하고 인증서를 한곳에서 관리')],
  build=['Avi Controller와 Service Engine을 배포하거나 기존 구성을 사용', '대상 서비스의 Virtual Service를 만들고 인증서를 등록', 'WAF Policy를 만들어 Virtual Service에 연결', '애플리케이션 로그와 WAF 로그의 로그 서버 전달을 구성'],
  roll=['WAF Policy를 Detection 모드로 운영해 정상 요청이 걸리는 규칙을 확인', '예외를 정리한 뒤 Enforcement 모드로 전환', '접속 횟수 제한, Bot Management, API 보호를 서비스 특성에 맞춰 추가', '공개 서비스 전체로 적용 범위를 확대'],
  see=[('Avi Controller의 Virtual Service Logs', 'WAF로 걸러 본 요청별 판정과 걸린 규칙'), ('Virtual Service의 WAF Analytics', '탐지와 차단 추이, 많이 걸린 규칙'),
       ('Operations의 Reports(Application Security Report)', '상위 공격 유형, 상위 공격 IP, 전체 요청과 탐지 요청의 추이(PDF)'), ('로그 서버', '전달한 WAF 로그')],
  kpi=['WAF를 적용한 공개 서비스의 비율', 'Enforcement 모드로 운영하는 서비스의 수', '차단한 공격 요청 건수와 정상 요청 차단 건수', '응답 시간의 변화'],
  need=['Avi Load Balancer와 WAF를 포함하는 라이선스', '대상 서비스의 인증서와 시험용 주소', 'Service Engine을 둘 네트워크와 자원', 'Bot Management는 Pulse 서비스 등록 필요'],
  note='WAF는 HTTP와 HTTPS 통신만 검사합니다. 정상 요청이 차단되지 않도록 Detection 모드 운영을 먼저 거칩니다.',
  re='Avi Controller를 환경에 등록하면 다시 점검할 때 WAF, 접속 횟수 제한, TLS 종단 기능의 사용 상태와 1단계의 방어 상태가 바뀝니다.', src='avi'),
 dict(k='rec', t='랜섬웨어 복구 체계', prod='VCF Protection and Recovery(VMware Live Recovery)', caps=('e8', 'e7', 'e6'), plan='rec', fsc=('추가',),
  why='공격자는 암호화하기 전에 백업과 스냅샷부터 지웁니다. 사본이 남아 있어도 그 안에 악성코드가 들어 있으면 복구한 시스템이 다시 감염됩니다. 지울 수 없는 사본과 격리된 공간의 검증 절차가 있어야 복구를 확신할 수 있습니다.',
  gain=[('관리자 권한을 빼앗기면 스냅샷과 사본이 함께 삭제될 수 있음', '변경 불가(immutable) 스냅샷은 관리자 계정으로도 보존 기간 안에 지울 수 없음'),
        ('복구한 VM이 깨끗한지 확인하지 못한 채 운영망에 연결함', '격리된 Clean Room에서 사본을 켜고 검사한 뒤 운영으로 복구'),
        ('복구 순서와 소요 시간을 사고가 난 뒤에 처음 확인함', '복구 계획을 미리 만들고 정기 훈련으로 소요 시간을 측정')],
  build=['복구 사이트(VCF 9.1, vSAN ESA)와 Protection and Recovery 어플라이언스를 준비', 'Cyber Recovery용 클러스터와 격리 전용 VPC를 구성', '보호 그룹을 만들고 Immutability mode를 켬', '복구 계획을 만들고 지속 점검 옵션(Monitor immutability, Monitor minimum retention)을 설정'],
  roll=['중요 업무 1개로 Validate, 격리 실행, Stage, Recover 순서의 복구를 수행', '보호 그룹을 태그 기준으로 넓혀 중요 업무 전체를 포함', '보존 기간과 복구 시점 목표를 업무별로 확정', '6개월마다 감염을 가정한 복구 훈련을 실시'],
  see=[('Protection and Recovery의 복구 계획 화면', 'Cyber Recovery 단계별 진행 상태와 복구 결과'), ('복구 계획의 지속 점검', 'Monitor immutability, Monitor minimum retention의 위반 여부'),
       ('vSAN의 보호 그룹 화면', '스냅샷 일정, 보존 수, Immutability mode 상태'), ('훈련 결과 보고서', '복구에 걸린 시간과 목표 시간의 차이')],
  kpi=['변경 불가 스냅샷으로 보호하는 중요 VM의 비율', '복구 훈련에서 측정한 복구 시간', '검증을 통과한 복구 시점의 수', '복구 훈련 실시 횟수'],
  need=['복구 사이트 VCF 9.1.x와 vSAN ESA', '보호 대상 사이트 vSphere 8.0 U3 이상과 Protection and Recovery 9.1 이상', 'VM 네트워크 격리용 vDefend', '라이선스 포함 범위는 계약 확인(Advanced Cyber Compliance)'],
  note='암호화한 VM과 linked clone은 보호 그룹에 넣을 수 없습니다. 격리 VPC를 올바르게 매핑했는지는 Validate를 실행해 확인합니다.',
  re='다시 점검하면 변경 불가 스냅샷, 백업 관련 항목과 고객 확인 항목(복구 훈련)의 결과, 5단계(백업 제거)의 방어 상태가 바뀝니다.', src='pnr')]
def build(d, r):
    C = {c['id']: c for c in r['boost']['caps']}; P = {p['k']: p for p in r['engage']['plans']}; path = r['path']; FS = {f['no']: f for f in r['score']['fsc']}; o = []
    now = [sum(i + 1 in c['step'] and c['s'] in ON for c in C.values()) for i in range(len(path))]
    for s in SOL:
        L = [C[i] for i in s['caps'] if i in C]
        if not L: continue
        new = [c for c in L if c['s'] not in ON]; p = P.get(s['plan']); st = []
        for i, q in enumerate(path):
            add = [c['t'] for c in new if i + 1 in c['step']]; st.append(dict(no=i + 1, s=q['s'], now=now[i], add=add, after=now[i] + len(add)))
        fs = [FS[k] for k in s['fsc'] if k in FS]; cov = [x for x in st if x['add']]
        o.append(dict(k=s['k'], t=s['t'], prod=s['prod'], why=s['why'], gain=[dict(a=a, b=b) for a, b in s['gain']], build=s['build'], roll=s['roll'], see=[dict(w=a, m=b) for a, b in s['see']], kpi=s['kpi'], need=s['need'], note=s['note'], re=s['re'],
            src=SRC[s['src']], caps=[dict(id=c['id'], t=c['t'], s=c['s'], st=c['st'], ev=c['ev']) for c in L], n=len(L), on=len(L) - len(new), stage=st, open=sum(x['s'] == 'fail' for x in cov), part=sum(x['s'] == 'review' for x in cov), cov=[x['no'] for x in cov],
            plan=s['plan'] if p else '', wk=p['wk'] if p else 0, crit=p['crit'] if p else [], scope=p['scope'] if p else '', ev=p['ev'] if p else [], nev=p['nev'] if p else 0, pri=bool(p and p['pri']),
            fsc=[dict(no=f['no'], t=f['t'], score=f['score'], fail=f['fail'], n=f['n']) for f in fs], use=not new))
    o.sort(key=lambda x: (x['use'], -x['nev'], -(x['open'] * 2 + x['part'])))
    for i, x in enumerate(o, 1): x['no'] = i
    return o
