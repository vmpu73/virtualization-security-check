# -*- coding: utf-8 -*-
"""공식 통제 260개를 하나도 빼지 않기 위한 나머지 점검.
자동으로 읽히면 판정(pass/fail/review), 제품 · 기능이 없으면 na, 장비 밖이나 화면에서만 알 수 있으면 ask(고객 확인), 이번에 수집하지 않았으면 unread."""
import json, os, re
import mgmt
from advisories import tup
from ko import HOW
TITLES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'titles.json'), encoding='utf-8'))
P, F, N, R, Q, U = 'pass', 'fail', 'na', 'review', 'ask', 'unread'
A, B, C, D, G, NS, ST = '관리 접근 차단', '무단 실행 차단', '흔적 보존 · 탐지', 'VM 보호', '권한 · 가용성', '확산 차단(NSX)', '네트워크 · 저장소'
HW, GO, VS, MG = '서버 하드웨어', 'VM 안의 VMware Tools', 'vSAN', 'VCF 관리 제품'
AUTO, PART, MAN = '자동', '부분 자동', '수동'
# 통제 ID: (영역, 제목, 왜 보는가)
T = {
 'esx-9.etc-issue':(A,'ESX SSH 접속 안내문','무단 접속을 금지한다는 고지입니다.'),
 'esx-9.forensic-snapshots':(B,'메모리 분석용 스냅샷','평소에 켜 두면 VM 메모리 내용이 파일로 빠져나갈 수 있습니다.'),
 'esx-9.memory-tiering-encryption':(B,'확장 메모리(NVMe) 암호화','메모리 내용이 디스크 장치에 그대로 남는 것을 막습니다.'),
 'esx-9.vmotion-encryption-offload':(B,'vMotion 암호화 가속','암호화 부담을 하드웨어로 넘깁니다.'),
 'esx-9.hardware-boot':(HW,'부팅 장치 종류','SD 카드나 USB는 고장이 잦아 로그와 설정을 잃을 수 있습니다.'),
 'esx-9.hardware-boot-order':(HW,'서버 부팅 순서 제한','외부 장치로 부팅해 디스크 내용을 빼내는 것을 막습니다.'),
 'esx-9.hardware-cpu-amd-cc':(HW,'AMD CPU 메모리 암호화(SEV)','VM 메모리를 호스트에서도 읽지 못하게 하는 기능입니다.'),
 'esx-9.hardware-cpu-intel-cc':(HW,'Intel CPU 메모리 보호(SGX · TDX)','VM 메모리를 호스트에서도 읽지 못하게 하는 기능입니다.'),
 'esx-9.hardware-cpu-intel-txt':(HW,'Intel 신뢰 부팅(TXT)','부팅 과정이 변조되지 않았는지 CPU가 확인합니다.'),
 'esx-9.hardware-firmware-updates':(HW,'서버 펌웨어 최신 상태','서버 부품의 취약점은 ESX 패치로 막지 못합니다.'),
 'esx-9.hardware-management-authentication':(HW,'서버 관리 보드(BMC) 로그인','BMC를 장악하면 서버를 통째로 끄거나 다시 설치할 수 있습니다.'),
 'esx-9.hardware-management-config-lock':(HW,'BMC 설정 잠금','설치 뒤에 BMC 설정이 몰래 바뀌는 것을 막습니다.'),
 'esx-9.hardware-management-log-forwarding':(HW,'BMC 원격 로그','BMC 접속 흔적을 서버 밖에 남깁니다.'),
 'esx-9.hardware-management-security':(HW,'BMC 불필요 기능 차단','쓰지 않는 원격 콘솔 · 프로토콜이 공격 통로가 됩니다.'),
 'esx-9.hardware-management-time':(HW,'BMC 시간 동기화','시간이 어긋나면 사건 순서를 맞출 수 없습니다.'),
 'esx-9.hardware-ports':(HW,'서버 외부 포트 차단','USB 등으로 직접 접근하는 것을 막습니다.'),
 'esx-9.hardware-secureboot':(HW,'서버 Secure Boot 지원 · 사용','변조된 부팅 파일로 켜지는 것을 막는 하드웨어 기능입니다.'),
 'esx-9.hardware-tpm':(HW,'TPM 2.0 보안 칩','호스트가 변조되지 않았는지 증명하고 설정을 암호화하는 데 필요합니다.'),
 'esx-9.log-audit-persistent':(C,'감사 기록 저장 위치','임시 영역이면 재부팅할 때 감사 기록이 사라집니다.'),
 'esx-9.nfs-traffic-protection':(ST,'NFS 저장소 통신 보호','암호화하지 않은 NFS는 통신을 엿보거나 바꿀 수 있습니다.'),
 'esx-9.supported':(G,'ESX 지원 기간','지원이 끝난 버전은 보안 패치가 나오지 않습니다.'),
 'esx-9.updates':(G,'ESX 최신 패치','알려진 취약점이 그대로 남아 있는지 확인합니다.'),
 'esx-9.tpm-recovery-key-backup':(B,'호스트 암호화 복구 키 보관','복구 키가 없으면 서버 부품 교체 뒤 호스트가 켜지지 않습니다.'),
 'esx-9.vmk-storage':(ST,'저장소 통신 분리','저장소 통신이 다른 통신과 섞이면 엿볼 수 있습니다.'),
 'esx-9.vmk-vmotion':(ST,'vMotion 통신 분리','옮겨 가는 VM 메모리를 엿보는 것을 막습니다.'),
 'vcenter-9.account-lockout-duration':(A,'vCenter 계정 잠금 해제 시간','잠금이 너무 짧으면 암호 대입 공격이 이어집니다.'),
 'vcenter-9.account-lockout-max-attempts':(A,'vCenter 로그인 실패 잠금 횟수','암호를 무한히 대입하는 공격을 막습니다.'),
 'vcenter-9.account-lockout-reset':(A,'vCenter 로그인 실패 집계 시간','짧으면 천천히 대입하는 공격을 놓칩니다.'),
 'vcenter-9.administration-client-plugins':(A,'vCenter 외부 제품 플러그인','플러그인이 뚫리면 vCenter 권한이 넘어갑니다.'),
 'vcenter-9.administration-sso-groups':(A,'관리자 권한을 주는 방식','AD 그룹에 바로 관리자 권한을 주면 AD 장악이 곧 vCenter 장악입니다.'),
 'vcenter-9.bashshelladministrators':(A,'vCenter 명령창 사용 그룹','이 그룹에 들면 vCenter 운영체제의 root 명령을 쓸 수 있습니다.'),
 'vcenter-9.ceip-disable':(A,'vCenter 사용 정보 전송(CEIP)','환경 정보가 외부로 나가는 통로를 줄입니다.'),
 'vcenter-9.client-feedback':(A,'vSphere Client 의견 보내기','화면 정보가 외부로 나가는 통로를 줄입니다.'),
 'vcenter-9.client-telemetry':(A,'vSphere Client 사용 정보 수집','화면 사용 정보가 외부로 나가는 통로를 줄입니다.'),
 'vcenter-9.content-library-authentication':(D,'콘텐츠 라이브러리 접근 인증','VM 원본 이미지가 누구에게나 공개되는지 확인합니다.'),
 'vcenter-9.disable-accounts':(A,'vCenter 로컬 계정','쓰지 않는 계정은 공격자의 입구가 됩니다.'),
 'vcenter-9.etc-issue':(A,'vCenter SSH 접속 안내문','무단 접속을 금지한다는 고지입니다.'),
 'vcenter-9.events-database-retention':(C,'vCenter 이벤트 보관 기간','짧으면 침해를 알았을 때 기록이 이미 없습니다.'),
 'vcenter-9.login-message':(A,'vCenter 로그인 안내문','무단 접속을 금지한다는 고지입니다.'),
 'vcenter-9.native-key-provider-backup':(D,'암호화 키 백업 보관','키를 잃으면 암호화한 VM을 되살릴 수 없습니다.'),
 'vcenter-9.password-complexity':(A,'vCenter 암호 복잡도','짧은 관리자 암호를 막습니다.'),
 'vcenter-9.password-history':(A,'vCenter 이전 암호 재사용 제한','유출된 옛 암호를 다시 쓰지 못하게 합니다.'),
 'vcenter-9.password-max-age':(A,'vCenter 암호 만료 기간','공식 기준은 강제 만료를 두지 않습니다. 고객 정책과 다를 수 있습니다.'),
 'vcenter-9.session-timeout':(A,'vSphere Client 세션 종료 시간','로그인한 브라우저가 방치된 경우를 막습니다.'),
 'vcenter-9.smtp':(ST,'vCenter 알림 메일 보호','알림 메일이 암호화 없이 나가는 것을 막습니다.'),
 'vcenter-9.snmp3':(ST,'vCenter SNMPv3 인증 · 암호화','감시 통신을 엿보거나 속이는 것을 막습니다.'),
 'vcenter-9.supported':(G,'vCenter 지원 기간','지원이 끝난 버전은 보안 패치가 나오지 않습니다.'),
 'vcenter-9.vami-updates':(G,'vCenter 최신 패치','알려진 취약점이 그대로 남아 있는지 확인합니다.'),
 'vcenter-9.vpxuser-length':(A,'호스트 관리 계정(vpxuser) 암호 길이','vCenter가 호스트를 관리할 때 쓰는 암호의 길이입니다.'),
 'vm-9.ft-encrypted':(D,'Fault Tolerance 통신 암호화','VM 메모리가 다른 호스트로 계속 복사됩니다.'),
 'vm-9.virtual-hardware':(D,'VM 가상 하드웨어 버전','낮은 버전은 Secure Boot · vTPM 같은 보호 기능을 쓰지 못합니다.'),
 'nsx-9.bgp-encryption':(NS,'BGP 이웃 인증','가짜 라우터가 경로를 끼워 넣는 것을 막습니다.'),
 'nsx-9.dhcp-disable':(NS,'외부 게이트웨이 DHCP','쓰지 않는 기능은 꺼 둡니다.'),
 'nsx-9.ibgp-source-loopback':(NS,'iBGP 연결 주소','회선 하나가 끊겨도 라우팅이 유지되게 합니다.'),
 'nsx-9.inactive-interfaces':(NS,'외부 게이트웨이 미사용 연결','방치된 연결은 감시받지 않는 통로가 됩니다.'),
 'nsx-9.log-level':(NS,'NSX 로그 상세 수준','너무 낮으면 침해 흔적이 남지 않습니다.'),
 'nsx-9.login-message':(NS,'NSX 로그인 안내문','무단 접속을 금지한다는 고지입니다.'),
 'nsx-9.multicast-disable':(NS,'외부 게이트웨이 멀티캐스트','쓰지 않는 기능은 꺼 둡니다.'),
 'nsx-9.ospf-encryption':(NS,'OSPF 이웃 인증','가짜 라우터가 경로를 끼워 넣는 것을 막습니다.'),
 'nsx-9.routing-protocols-unused':(NS,'쓰지 않는 라우팅 기능','켜 두고 쓰지 않으면 공격 통로가 됩니다.'),
 'nsx-9.service-resilience':(NS,'NSX Manager 이중화 배치','한 호스트에 몰려 있으면 장애 하나로 모두 멈춥니다.'),
 'nsx-9.t0-ipv6-hop-limit':(NS,'외부 게이트웨이 IPv6 홉 제한','너무 작은 값을 알려 통신이 끊기는 것을 막습니다.'),
 'nsx-9.t1-dhcp-disable':(NS,'내부 게이트웨이 DHCP','쓰지 않는 기능은 꺼 둡니다.'),
 'nsx-9.t1-inactive-interfaces':(NS,'내부 게이트웨이 미사용 연결','방치된 연결은 감시받지 않는 통로가 됩니다.'),
 'nsx-9.t1-ipv6-hop-limit':(NS,'내부 게이트웨이 IPv6 홉 제한','너무 작은 값을 알려 통신이 끊기는 것을 막습니다.'),
 'nsx-9.t1-multicast-disable':(NS,'내부 게이트웨이 멀티캐스트','쓰지 않는 기능은 꺼 둡니다.'),
 'guest-9.tools-updates':(GO,'VMware Tools 최신 버전','오래된 Tools는 VM 안에서 권한을 빼앗기는 통로가 됩니다.'),
 'guest-9.tools-upgrade':(GO,'Tools 자동 업그레이드','최신 버전을 유지하는 방법이 있는지 확인합니다.'),
 'guest-9.tools-add-feature':(GO,'Tools 기능 자동 추가','업그레이드할 때 쓰지 않던 기능이 함께 설치되는 것을 막습니다.'),
 'guest-9.tools-remove-feature':(GO,'Tools 기능 자동 제거','보호 기능이 자동으로 빠지는 것을 막습니다.'),
 'guest-9.tools-allow-transforms':(GO,'Tools 설치 파일 변형 허용','설치 과정을 바꿔치기하는 것을 막습니다.'),
 'guest-9.tools-deactivate-appinfo':(GO,'설치 프로그램 정보 수집','VM 안의 프로그램 목록이 밖으로 나가는 것을 막습니다.'),
 'guest-9.tools-deactivate-containerinfo':(GO,'컨테이너 정보 수집','VM 안의 컨테이너 목록이 밖으로 나가는 것을 막습니다.'),
 'guest-9.tools-deactivate-guestoperations':(GO,'VM 안에서 원격 명령 실행','vCenter를 장악한 공격자가 모든 VM에서 명령을 실행하는 통로입니다.'),
 'guest-9.tools-deactivate-gueststoreupgrade':(GO,'GuestStore 자동 업그레이드','승인하지 않은 원본으로 Tools가 바뀌는 것을 막습니다.'),
 'guest-9.tools-deactivate-servicediscovery':(GO,'서비스 탐색','Tools가 VM 안에서 스크립트를 실행하는 기능입니다. 실제 악용된 CVE-2025-41244와 관련됩니다.'),
 'guest-9.tools-globalconf':(GO,'Tools 전역 설정 적용','외부에서 Tools 설정을 한꺼번에 바꾸는 것을 막습니다.'),
 'guest-9.tools-log-forwarding':(GO,'Tools 로그 전송','Tools의 동작 흔적을 운영체제 로그로 남깁니다.'),
 'guest-9.tools-logs':(GO,'Tools 로그 기록','Tools의 동작 흔적을 남깁니다.'),
 'guest-9.tools-prevent-recustomization':(GO,'배포한 VM의 재설정 차단','이미 쓰는 VM의 이름 · 암호를 다시 바꾸는 것을 막습니다.'),
 'vsan-9.auto-policy-management':(VS,'vSAN 자동 정책 관리','의도하지 않은 저장 정책으로 바뀌는 것을 막습니다.'),
 'vsan-9.auto-raid':(VS,'vSAN 자동 RAID','데이터 보호 수준이 유지되는지 확인합니다.'),
 'vsan-9.automatic-rebalance':(VS,'vSAN 자동 재배치','한쪽 디스크가 차서 서비스가 멈추는 것을 막습니다.'),
 'vsan-9.encryption-rest':(VS,'vSAN 저장 데이터 암호화','디스크를 빼내도 내용을 읽지 못하게 합니다.'),
 'vsan-9.encryption-transit-esa':(VS,'vSAN 전송 암호화(ESA)','호스트 사이 저장 통신을 엿보는 것을 막습니다.'),
 'vsan-9.encryption-transit-osa':(VS,'vSAN 전송 암호화(OSA)','호스트 사이 저장 통신을 엿보는 것을 막습니다.'),
 'vsan-9.file-services-access-control-nfs':(VS,'vSAN 파일 공유 접근 제한(NFS)','아무 서버나 공유 폴더에 붙는 것을 막습니다.'),
 'vsan-9.file-services-authentication-smb':(VS,'vSAN 파일 공유 암호화(SMB)','공유 폴더 통신을 엿보는 것을 막습니다.'),
 'vsan-9.force-provisioning':(VS,'vSAN 강제 할당','보호 조건을 못 지키는데도 VM이 만들어지는 것을 막습니다.'),
 'vsan-9.hcl-internet':(VS,'vSAN 호환 목록 인터넷 접속','vCenter가 인터넷에 직접 나가는 것을 막습니다.'),
 'vsan-9.iscsi-mutual-chap':(VS,'vSAN iSCSI 양방향 인증','허가하지 않은 서버가 저장소에 붙는 것을 막습니다.'),
 'vsan-9.managed-disk-claim':(VS,'vSAN 디스크 자동 등록','의도하지 않은 디스크가 저장소에 들어가는 것을 막습니다.'),
 'vsan-9.network-isolation-vsan-iscsi-target':(VS,'vSAN iSCSI 통신 분리','저장소 통신이 다른 통신과 섞이지 않게 합니다.'),
 'vsan-9.object-checksum':(VS,'vSAN 데이터 손상 검사(Checksum)','손상된 데이터를 찾아 되살립니다.'),
 'vsan-9.operations-reserve':(VS,'vSAN 운영 여유 공간','공간이 없으면 복구 작업이 멈춥니다.'),
 'vsan-9.rekey-interval':(VS,'vSAN 암호화 키 교체 주기','유출된 키를 오래 쓰지 못하게 합니다.'),
 'vsan-9.storage-cluster-traffic-protection':(VS,'vSAN 저장 클러스터 통신 보호','클러스터 사이 저장 통신을 엿보는 것을 막습니다.'),
 'vcf-9.mfa':(A,'다중 인증 연동','암호가 유출돼도 로그인하지 못하게 하는 가장 중요한 방어입니다.'),
 'vcf-9.perimeter-firewall':(A,'관리망 경계 방화벽','관리 화면에 닿을 수 있는 사람을 줄입니다.'),
 'vcf-9.permissions-roles':(G,'계정 · 권한 정기 검토','쓰지 않는 권한이 쌓이면 뚫릴 곳이 늘어납니다.'),
 'vcf-9.secure-baseline':(G,'보안 기준 문서화','기준과 다르게 둔 설정의 이유를 남깁니다.'),
}
NAME = {'automation':('VCF Automation',{'activity-log':'활동 기록 보관','oidc-settings':'로그인 토큰 유효 시간','operation-limits':'작업량 제한','timeouts':'API 토큰 유효 시간'}),
 'fleet':('VCF 통합 관리',{'access-token':'접근 토큰 유효 시간','all-users-group':'전체 사용자 자동 권한 부여','api-token':'API 토큰 유효 시간','dns':'DNS 설정','jit-inactivity':'미사용 임시 계정 만료','password-policy':'암호 정책','time':'시간 동기화'}),
 'operations':('VCF Operations',{'account-lockout':'로그인 실패 잠금','action-history-retention':'조치 이력 보관 기간','ceip-disable':'사용 정보 전송(CEIP)','certificates-validation':'연결 대상 인증서 확인','concurrent-sessions':'동시 로그인 제한','credential-ownership-enforcement':'저장 계정 소유자 제한','firewall-hardening':'어플라이언스 방화벽','in-page-feedback':'의견 보내기','log-collection':'로그 수집 범위','log-retention':'로그 보관 기간','login-message':'로그인 안내문','logs-authenticated-ingestion':'로그 수신 인증','logs-ssl-api':'로그 수신 암호화(API)','logs-ssl-syslog':'로그 수신 암호화(syslog)','non-imported-vidm':'등록하지 않은 외부 계정 접근','password-complexity':'암호 복잡도','service-resilience':'이중화 배치','session-timeout':'세션 종료 시간','unsigned-pak':'서명 없는 관리 팩 설치'}),
 'networks':('Operations for Networks',{'audit-identity':'감사 기록 사용자 표시','login-message':'로그인 안내문','session-timeout':'세션 종료 시간'}),
 'pnr':('복제 · 복구 어플라이언스',{'log-forwarding':'원격 로그','ssh':'SSH','time':'시간 동기화'}),
 'sddc':('SDDC Manager',{'api-admin':'API 관리 계정 암호','basic-auth-disable':'기본 인증(Basic) 차단'}),
 'installer':('VCF Installer',{'security':'설치 뒤 제거 · 종료'})}
WHY = {"automation-9.activity-log": "누가 무엇을 바꿨는지 감사 기간 동안 확인할 수 있어야 합니다.", "automation-9.oidc-settings": "유출된 로그인 토큰을 오래 쓰지 못하게 합니다.", "automation-9.operation-limits": "한 사용자가 작업을 몰아 넣어 서비스를 멈추는 것을 막습니다.", "automation-9.timeouts": "유출된 API 토큰을 계속 쓰지 못하게 합니다.", "fleet-9.access-token": "유출된 토큰을 오래 쓰지 못하게 합니다.", "fleet-9.all-users-group": "모든 사용자에게 권한이 저절로 부여되는 것을 막습니다.", "fleet-9.api-token": "유출된 API 토큰을 계속 쓰지 못하게 합니다.", "fleet-9.dns": "가짜 DNS로 다른 서버에 접속하는 것을 막습니다.", "fleet-9.jit-inactivity": "퇴사자나 쓰지 않는 계정이 남는 것을 막습니다.", "fleet-9.password-policy": "짧고 단순한 암호를 막습니다.", "operations-9.account-lockout": "암호를 무한히 대입하는 공격을 막습니다.", "operations-9.action-history-retention": "누가 어떤 조치를 실행했는지 확인할 수 있어야 합니다.", "operations-9.ceip-disable": "환경 정보가 외부로 나가는 통로를 줄입니다.", "operations-9.certificates-validation": "가짜 vCenter나 장비에 계정 정보를 넘기는 것을 막습니다.", "operations-9.concurrent-sessions": "도용된 계정이 정상 사용자와 동시에 로그인하는 것을 막습니다.", "operations-9.credential-ownership-enforcement": "저장된 관리 계정을 다른 사용자가 가져다 쓰는 것을 막습니다.", "operations-9.firewall-hardening": "쓰지 않는 포트로 들어오는 접근을 막습니다.", "operations-9.in-page-feedback": "화면 정보가 외부로 나가는 통로를 줄입니다.", "operations-9.log-collection": "로그를 모으지 않는 장비는 침해를 알아챌 수 없습니다.", "operations-9.log-retention": "침해를 늦게 발견해도 처음 시점의 로그가 남아 있어야 합니다.", "operations-9.logs-authenticated-ingestion": "가짜 로그를 넣어 흔적을 흐리는 것을 막습니다.", "operations-9.logs-ssl-api": "전송 중인 로그를 엿보거나 바꾸는 것을 막습니다.", "operations-9.logs-ssl-syslog": "전송 중인 로그를 엿보거나 바꾸는 것을 막습니다.", "operations-9.non-imported-vidm": "등록하지 않은 외부 계정으로 로그인하는 것을 막습니다.", "operations-9.password-complexity": "짧고 단순한 암호를 막습니다.", "operations-9.service-resilience": "한 대가 멈춰도 감시가 이어지게 합니다.", "operations-9.unsigned-pak": "변조된 관리 팩이 설치되는 것을 막습니다.", "networks-9.audit-identity": "감사 기록에서 실제 작업자를 확인할 수 있어야 합니다.", "sddc-9.api-admin": "전체 환경을 바꿀 수 있는 계정이므로 강한 암호가 필요합니다.", "sddc-9.basic-auth-disable": "암호를 매번 보내는 옛 로그인 방식을 막습니다.", "installer-9.security": "설치 뒤 방치된 장비가 공격의 입구가 되는 것을 막습니다."}
def title(i):
    if i in T: return T[i]
    if i in TITLES: return tuple(TITLES[i])
    c, k = i.split('-9.'); n, m = NAME[c]; w = WHY.get(i) or {'login-message':'무단 접속을 금지한다는 고지입니다.','session-timeout':'로그인한 브라우저가 방치된 경우를 막습니다.','time':'시간이 어긋나면 사건 순서를 맞출 수 없습니다.','ssh':'어플라이언스에 직접 들어가는 통로입니다.','log-forwarding':'장비가 장악되면 안의 기록은 믿을 수 없습니다.'}.get(k, '이 제품을 장악하면 관리하는 전체 환경에 영향이 갑니다.')
    return MG, n + ' ' + m[k], w
ENDLIFE = {'6.5':'2022-10-15','6.7':'2022-10-15','7.0':'2025-10-02','8.0':'2027-10-11'}   # 일반 지원 종료일. 근거: Broadcom KB 326984(6.5 · 6.7), 415405(7.0), 459135(8.0), 2026-12-21 검색 결과로 대조
def result(i, d, SCG, vuln, S):
    """(상태, 값, 대상 목록)"""
    ap = d.get('apps'); have = lambda r: any(re.search(r, a['product'], re.I) for a in ap or []); H = [h for h in d['hosts'] if 'adv' in h]; V = [v for v in d['vms'] if not v['name'].startswith('vCLS')]
    c, k = i.split('-9.'); n = d.get('nsx') or {}; so = d.get('sso') or {}; pol = so.get('policy') or {}; vc = d['vc']; r = d.get('rest') or {}
    miss = (U, '이번 수집에서 읽지 않음', []); ask = (Q, '고객 확인 필요', [])
    if i in ('esx-9.forensic-snapshots','esx-9.memory-tiering-encryption','esx-9.vmotion-encryption-offload'): return (N, '이 버전에 없는 설정', []) if any(x in d['version'] for x in ('8.0','7.0')) or H and SCG[i]['config_parameter'] not in H[0]['adv'] and 'dcuiShell' in H[0] else miss
    ended = lambda x: tup(x)[:2] < (6, 5) or (x in ENDLIFE and ENDLIFE[x] < d['at'][:10])      # 6.5보다 오래된 버전은 표에 없어도 지원 종료
    def patched(comp):      # 미적용이 없어도 확인이 필요한 권고가 남았거나 대조한 권고가 없으면 충족으로 세지 않는다
        x = [v for v in vuln if v['comp'] == comp]; b = sorted({v['id'] for v in x if v['status'] == F}); w = sorted({v['id'] for v in x if v['status'] == R})
        if b: return F, '미적용 보안 권고 %d건' % len(b), b
        if w: return R, '적용 여부 확인이 필요한 권고 %d건' % len(w), w
        return (P, '확인한 권고 모두 적용', []) if x else (R, '이 버전에 대조할 권고가 없음. 지원 버전인지 확인 필요', [])
    hosts = lambda f, bad, good, s=F: ((s, '호스트 %d대 중 %d대 %s' % (len(H), len(f), bad), f) if f else (P, good, []))
    if i not in T and c in ('esx','vcenter','vm','nsx'):   # 전용 규칙이 있는데 값이 없었던 항목
        if c == 'nsx' and (d.get('nsxerr') or n.get('err')): return miss
        if c == 'nsx' and ap is not None and not n and not have('nsx'): return N, 'NSX 없음', []
        if c == 'vcenter' and not r: return miss      # vCenter 관리 화면(5480) API를 읽지 못했으면 대상 없음이 아니라 미수집
        if c == 'esx' and not H: return miss
        return (N, '이 환경에 대상이 없거나 이 버전에 없는 설정', []) if H and 'dcuiShell' in H[0] else miss
    if c == 'esx':
        if not H: return miss
        if k == 'supported' or k == 'updates':
            if k == 'updates': return patched('ESX')
            e = {'.'.join(h['version'].split('.')[:2]) for h in H}; old = [x for x in e if ended(x)]
            return (F, ', '.join('%s 지원 종료%s' % (x, '(%s)' % ENDLIFE[x] if x in ENDLIFE else '') for x in sorted(old)), []) if old else (P, ' · '.join('%s%s' % (x, ' — %s 종료 예정' % ENDLIFE[x] if x in ENDLIFE else '') for x in sorted(e)), [])
        if k == 'hardware-tpm':
            f = [h['name'] for h in H if str(h.get('tpm')).lower() != 'true' or (h.get('hw') and not str(h['hw'].get('tpmVer')).startswith('2'))]; return hosts(f, 'TPM 2.0 없음', '모두 있음')
        if k == 'hardware-secureboot': return hosts([h['name'] for h in H if str(h.get('secureBootCap')).lower() != 'true'], '지원 · 사용 안 함', '모두 지원')
        if not all(h.get('hw') for h in H): return miss
        cpu = H[0]['hw']['cpu']
        if k == 'hardware-boot':
            f = ['%s — %s' % (h['name'], h['hw']['boot']['model']) for h in H if h['hw'].get('boot') and (h['hw']['boot']['usb'].lower() == 'true' or h['hw']['boot']['ssd'].lower() != 'true')]; z = [h for h in H if not h['hw'].get('boot')]
            return (R, '부팅 장치를 확인하지 못한 호스트 %d대' % len(z), []) if z and not f else hosts(f, 'SSD 아님 · USB', '모두 SSD · NVMe', R)
        if k == 'hardware-cpu-amd-cc' and 'AMD' not in cpu.upper(): return N, 'AMD CPU 없음', []
        if k in ('hardware-cpu-intel-cc', 'hardware-cpu-intel-txt') and 'INTEL' not in cpu.upper(): return N, 'Intel CPU 없음', []
        if k == 'hardware-cpu-intel-txt': return hosts([h['name'] for h in H if h['hw']['txt'].lower() != 'true'], '꺼짐 · 확인 안 됨', '모두 켜짐', R)
        if k.startswith('hardware-') and all('VMware' in h['hw']['vendor'] for h in H): return N, '중첩 가상화 호스트라 서버 하드웨어 없음', []
        if k == 'log-audit-persistent': return hosts([h['name'] for h in H if str(h.get('logPersistent')).lower() != 'true'], '임시 저장', '모두 영구 저장소')
        if k == 'etc-issue': return hosts([h['name'] for h in H if not (h.get('etcIssue') or '').strip()], '없음', '모두 설정됨')
        if k == 'tpm-recovery-key-backup': return ask if any(h.get('encMode') == 'TPM' for h in H) else (N, 'TPM 암호화를 쓰지 않음', [])
        if k == 'nfs-traffic-protection':
            x = d.get('nfs'); return miss if x is None else (N, 'NFS 저장소 없음', []) if not x else (R, 'NFS 저장소 %d개 · 통신 분리 확인 필요' % len(x), ['%s (%s%s)' % (y['name'], y['type'], ' · ' + y['sec'] if y['sec'] else ' · 암호화 없음') for y in x])
        if k in ('vmk-storage', 'vmk-vmotion'):
            key = 'vsan' if k == 'vmk-storage' else 'vmotion'; f = []; seen = False
            for h in H:
                for m in h.get('vmk') or []:
                    if m[key]:
                        seen = True
                        if m['mgmt'] or (m['vmotion'] and m['vsan']): f.append('%s — %s' % (h['name'], m['name']))
            return hosts(f, '다른 용도와 함께 씀', '전용 네트워크 사용') if seen else (N if key == 'vsan' else F, 'vSAN 통신 없음' if key == 'vsan' else 'vMotion 네트워크 없음', [])
        return ask
    if c == 'vcenter':
        num = lambda a: int(pol[a]) if (pol.get(a) or '').isdigit() else None
        if k in ('supported', 'vami-updates'):
            if k == 'vami-updates': return patched('vCenter')
            e = '.'.join(d['version'].split('.')[:2]); x = ENDLIFE.get(e); return (F, '%s 지원 종료%s' % (e, '(%s)' % x if x else ''), []) if ended(e) else (P, e + (' — %s 종료 예정' % x if x else ''), [])
        if k.startswith(('account-lockout', 'password-')) :
            if not pol or any(num(a) is None for a in {'account-lockout-duration': ['vmwPasswordChangeAutoUnlockIntervalSec'], 'account-lockout-max-attempts': ['vmwPasswordChangeMaxFailedAttempts'], 'account-lockout-reset': ['vmwPasswordChangeFailedAttemptIntervalSec'], 'password-history': ['vmwPasswordProhibitedPreviousCount'], 'password-max-age': ['vmwPasswordLifetimeDays']}.get(k, ['vmwPasswordMinLength'])): return miss
            if k == 'account-lockout-duration': v = num('vmwPasswordChangeAutoUnlockIntervalSec'); return P if v == 0 or v >= 300 else F, '%d초' % v, []
            if k == 'account-lockout-max-attempts': v = num('vmwPasswordChangeMaxFailedAttempts'); return P if 0 < v <= 5 else F, '%d회' % v, []
            if k == 'account-lockout-reset': v = num('vmwPasswordChangeFailedAttemptIntervalSec'); return P if v >= 900 else F, '%d초' % v, []
            if k == 'password-history': v = num('vmwPasswordProhibitedPreviousCount'); return P if v >= 5 else F, '%d개' % v, []
            if k == 'password-max-age': v = num('vmwPasswordLifetimeDays'); return P if v == 0 or v >= 9999 else F, '%d일' % v, []
            v = num('vmwPasswordMinLength'); mn = min(num(x) or 0 for x in ('vmwPasswordMinUpperCaseCount', 'vmwPasswordMinLowerCaseCount', 'vmwPasswordMinNumericCount', 'vmwPasswordMinSpecialCharCount')); return P if v >= 15 and mn >= 1 else F, '최소 %d자' % v, []
        if k == 'bashshelladministrators':
            if 'shell' not in so: return miss
            x = [u for u in so['shell'] if not u.startswith('vmware-')]; return (R, '%d개 계정' % len(x), x) if x else (P, '사람 계정 없음', [])
        if k == 'disable-accounts':
            if 'users' not in so: return miss
            x = [u for u in so['users'] if u.lower() != 'administrator']; return (R, '추가 로컬 계정 %d개' % len(x), x) if x else (P, '기본 관리자만 있음', [])
        if k == 'administration-client-plugins':
            if d.get('ext') is None: return miss
            x = ['%s — %s' % (e['key'], e['company'] or '제조사 표시 없음') for e in d['ext'] if 'vmware' not in e['key'].lower() and 'vmware' not in (e['company'] or '').lower() and e['key'] not in ('hostdiag', 'VirtualCenter')]; return (R, '외부 제품 플러그인 %d개' % len(x), x) if x else (P, 'VMware 제품 플러그인만 있음', [])
        if k == 'events-database-retention':
            v = [vc.get('event.maxAge'), vc.get('task.maxAge')]
            if not all((x or '').isdigit() for x in v): return miss
            on = all((vc.get(x) or '').lower() == 'true' for x in ('event.maxAgeEnabled', 'task.maxAgeEnabled')); return P if not on or min(map(int, v)) >= 30 else F, '이벤트 %s일 · 작업 %s일' % tuple(v), []
        if k == 'smtp': return miss if 'mail.smtp.server' not in vc else (N, '메일 서버 설정 없음', []) if not vc['mail.smtp.server'].strip() else (R, '%s:%s — 암호화 · 인증 확인 필요' % (vc['mail.smtp.server'], vc['mail.smtp.port']), [])
        if k == 'vpxuser-length': v = vc.get('config.vpxd.hostPasswordLength'); return (P if int(v) >= 32 else F, '%s자' % v, []) if (v or '').isdigit() else (P, '따로 바꾼 값 없음 (기본 32자)', [])
        if k == 'etc-issue': v = vc.get('etc.issue') or ''; return (F, '제품 기본 문구 그대로', []) if 'VMware vCenter Server' in v or not v.strip() else (P, '설정됨', [])
        if k == 'content-library-authentication': return miss if r.get('libs') is None else (N, '공개한 라이브러리 없음', [])
        if k == 'native-key-provider-backup':
            x = r.get('kms'); return miss if x is None else (N, '기본 키 제공자 없음', []) if not [y for y in x if y.get('type') == 'NATIVE'] else ask
        if k == 'snmp3': return ask if d.get('snmpRecv') else (N, 'SNMP를 쓰지 않음', []) if 'snmpRecv' in d else miss
        return ask
    if c == 'vm':
        if k == 'ft-encrypted': return (N, 'Fault Tolerance를 쓰는 VM 없음', []) if V and 'ft' in V[0] else miss
        b = ['%s — %s' % (v['name'], v['hw']) for v in V if tup(v['hw'])[:1] < (17,)]; return (F, 'VM %d대 중 %d대가 17 미만' % (len(V), len(b)), b) if b else (P, '모두 17 이상', [])
    if c == 'nsx':
        if d.get('nsxerr') or n.get('err'): return miss
        if ap is not None and not n and not have('nsx'): return N, 'NSX 없음', []
        T0, T1 = n.get('t0'), n.get('t1')
        if T0 is None or T1 is None: return miss
        if k == 'bgp-encryption': x = [(t['name'], b) for t in T0 for b in t.get('bgpnb') or []]; f = ['%s — %s' % (a, b['a']) for a, b in x if b['pw'] is False or b['pw'] == '']; w = ['%s — %s' % (a, b['a']) for a, b in x if b['pw'] is None]; return (N, 'BGP 이웃 없음', []) if not x else (F, '이웃 %d개 중 %d개 인증 없음' % (len(x), len(f)), f) if f else (R, '이웃 %d개의 인증 설정을 읽지 못함. NSX 화면에서 확인 필요' % len(w), w) if w else (P, '모두 인증', [])
        if k == 'ibgp-source-loopback': x = [t for t in T0 if any(b['ras'] == (t.get('bgp') or {}).get('local_as_num') for b in t.get('bgpnb') or [])]; f = [t['name'] for t in x if not t['loop']]; return (N, 'iBGP 이웃 없음', []) if not x else (F, 'Loopback 없음', f) if f else (R, 'Loopback 있음 · 연결 주소 확인 필요', [])
        if k == 'ospf-encryption': x = [t for t in T0 if t.get('ospf')]; f = [t['name'] for t in x if not t['ospfa'] or any(m in (None, 'NONE') for m in t['ospfa'])]; return (N, 'OSPF를 쓰지 않음', []) if not x else (F, '인증 없음', f) if f else (P, '인증 사용', [])
        if k == 'routing-protocols-unused': f = ['%s — BGP가 켜져 있지만 이웃 없음' % t['name'] for t in T0 if (t.get('bgp') or {}).get('enabled') and not t.get('bgpnb')]; return (R, '%d개 확인 필요' % len(f), f) if f else (P, '쓰는 것만 켜짐', [])
        if k in ('dhcp-disable', 't1-dhcp-disable'): x = [t['name'] for t in (T0 if k[0] == 'd' else T1) if t['dhcp']]; return (R, '%d개에서 사용 중' % len(x), x) if x else (P, '사용 안 함', [])
        if k == 't1-multicast-disable' and not T1: return N, 'Tier-1 게이트웨이 없음', []
        if k == 'multicast-disable' and not T0: return N, 'Tier-0 게이트웨이 없음', []
        if k == 'multicast-disable' and all(t.get('mcast') is None for t in T0): return miss
        if k == 'multicast-disable': x = [t['name'] for t in T0 if t.get('mcast')]; return (R, '%d개에서 사용 중' % len(x), x) if x else (P, '사용 안 함', [])
        if k in ('t0-ipv6-hop-limit', 't1-ipv6-hop-limit') and n.get('hop') is None or k == 'log-level' and not n.get('svc'): return miss
        if k in ('t0-ipv6-hop-limit', 't1-ipv6-hop-limit'): x = ['%s — %s' % (a.rsplit('/', 1)[-1], v) for a, v in (n.get('hop') or {}).items() if v is not None and v < 32]; return (F, '32 미만 프로필 %d개' % len(x), x) if x else (P, '모두 32 이상', [])
        if k == 'log-level': x = ['%s — %s' % z for z in (n.get('svc') or {}).items() if z[1] and z[1].upper() != 'INFO']; return (F, 'INFO가 아닌 서비스 %d개' % len(x), x) if x else (P, 'INFO', [])
        if k == 't1-inactive-interfaces': x = [t['name'] for t in T1 if not t['linked']]; return (R, '외부 게이트웨이에 연결되지 않은 T1 %d개' % len(x), x) if x else (P, '모두 연결됨', [])
        if k == 'service-resilience' and n.get('nodes') == 1: return N, '노드 1대 구성', []
        return ask
    if c == 'guest':
        if k == 'updates' or k == 'tools-updates':
            x = [v for v in vuln if v['comp'] == 'VMware Tools' and v['status'] != P]; w = max(x, key=lambda v: len(v['vms'])) if x else None
            return (R, 'VM %d대가 최신 수정 버전 미만' % len(w['vms']), w['vms']) if w else (P, '확인한 권고 모두 적용', [])
        return ask
    if c == 'vsan':
        x = d.get('vsan')
        if x is None: return miss
        if not x: return N, 'vSAN을 쓰지 않음', []
        def val(key, want, only=None):
            z = [y for y in x if only is None or (y['esa'].lower() == 'true') == only]
            if not z: return N, '해당 방식의 vSAN 없음', []
            if any(not str(y[key]) for y in z): return U, '값을 읽지 못함', []
            f = [y['name'] for y in z if str(y[key]).lower() not in want]; return (F, '클러스터 %d개 중 %d개 미충족' % (len(z), len(f)), f) if f else (P, '모두 충족', [])
        m = {'encryption-rest':('rest',('true',)),'automatic-rebalance':('rebalance',('true',)),'auto-policy-management':('autopolicy',('false',)),'auto-raid':('autoraid',('true',),True),'managed-disk-claim':('claim',('false',),True),'encryption-transit-esa':('transit',('true',),True),'encryption-transit-osa':('transit',('true',),False),'operations-reserve':('reserve',('true','enforced','enabled'))}
        if k == 'rekey-interval' and all(str(y['rest']).lower() == 'false' and str(y['transit']).lower() == 'false' for y in x): return N, 'vSAN 암호화를 쓰지 않음', []
        if k == 'operations-reserve' and all(y['reserve'] == 'Unsupported' for y in x): return N, '이 클러스터 구성에서 지원하지 않음', []
        if k in m: return val(*m[k])
        if 'iscsi' in k and all(y['iscsi'].lower() == 'false' for y in x): return N, 'vSAN iSCSI를 쓰지 않음', []
        if 'file-services' in k and all(y['file'].lower() == 'false' for y in x): return N, 'vSAN 파일 공유를 쓰지 않음', []
        return ask
    if c == 'vcf': return ask
    g = mgmt.judge(i, d)
    if g: return g
    if i == 'operations-9.service-resilience' and d.get('clusters') and 'anti' in d['clusters'][0]:
        w = [a['vm'] for a in d.get('apps') or [] if re.search(mgmt.KIND['ops'][3], a['product'], re.I)]
        if len(w) == 1: return N, '노드 1대 구성', []
        if w: return (P, '노드 %d대 분리 규칙 있음' % len(w), []) if any(len(set(w) & set(z)) > 1 for q in d['clusters'] for z in q['anti']) else (R, '노드 %d대가 같은 호스트에 놓이지 않게 하는 규칙을 찾지 못함' % len(w), w)
    if ap is None: return miss
    det = {'automation':r'(aria|vrealize|vcf) automation|cloud foundation automation','fleet':r'fleet|vcf services|cloud foundation operations','operations':r'(aria|vrealize|vcf|cloud foundation) operations(?! for)|log insight|operations for logs','networks':r'operations for networks|network insight','pnr':r'replication|site recovery|protection and recovery|live recovery','sddc':r'sddc manager','installer':r'installer|cloud builder'}[c]
    return ask if have(det) else (N, '이 환경에 없는 제품', [])
def complete(d, SCG, S, vuln):
    o = []
    for i, s in SCG.items():
        if i in S: continue
        a, t, w = title(i)
        try: st, v, rows = result(i, d, SCG, vuln, S)
        except Exception: st, v, rows = U, '값을 판정하지 못함', []      # 한 통제의 예상 못 한 값 때문에 전체가 멈추지 않게 한다
        o.append((a, i, t, w, MAN if st in (Q, U, N, R) or a == HW else PART, '확인 위치: ' + s['setting_location'] if st == Q and s['setting_location'] not in ('', 'N/A') else HOW.get(i, '적용하기 전에 쓰는 곳이 있는지 확인합니다.'), st, v, rows))
    return o
