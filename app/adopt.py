# -*- coding: utf-8 -*-
"""보안 강화 제안: VMware 보안 기능 목록과 이 환경의 적용 상태.
점검 판정(충족, 미충족)과 별개이며 개수에 넣지 않는다. 상태는 수집한 값과 고객 답변으로만 정하고, 읽지 못한 것은 '확인 필요'로 둔다.
버전과 라이선스는 2026-12 기준 Broadcom 공식 문서를 대조한 것이며, 문서끼리 다른 항목은 '계약 확인'으로 적는다."""
import re
P, F, N, R, A = 'pass', 'fail', 'na', 'review', 'ask'
STN = {'on': '사용 중', 'part': '일부 사용', 'ready': '바로 사용 가능', 'prep': '준비 필요', 'lic': '별도 라이선스', 'unk': '확인 필요', 'na': '해당 없음'}
LIC = {'base': '기본 포함', 'add': '별도 라이선스', 'ops': '운영 절차', 'chk': '계약 확인'}
SRC = {'sec8': 'https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/8-0/vsphere-security.html',
       'wn91': 'https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/release-notes/vmware-cloud-foundation-9-1-0-0-release-notes/what-s-new/whats-new-vsphere.html',
       'p91': 'https://blogs.vmware.com/cloud-foundation/2026/05/05/platform-security-vcf-9-1/', 'ha': 'https://blogs.vmware.com/cloud-foundation/2026/10/13/proactive-hypervisor-defense-introducing-vmware-hyperarmor/',
       'scg': 'https://github.com/vmware/vcf-security-and-compliance-guidelines', 'vd': 'https://techdocs.broadcom.com/us/en/vmware-security-load-balancing/vdefend/vdefend-firewall/9-1/release-notes/vmware-vdefend-91-release-notes.html',
       'avi': 'https://www.vmware.com/products/cloud-infrastructure/avi-load-balancer', 'pnr': 'https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/protection-and-recovery.html',
       'faq': 'https://www.vmware.com/docs/vmware-cloud-foundation-9-1-general-faqs', 'ops': 'https://techdocs.broadcom.com/us/en/vmware-cis/vcf/vcf-9-0-and-later/9-1/release-notes/vmware-cloud-foundation-9-1-0-0-release-notes/what-s-new/whats-new-vcf-ops.html',
       'lp': 'https://techdocs.broadcom.com/us/en/vmware-cis/vsphere/vsphere/9-0/managing-host-and-cluster-lifecycle.html'}
# 권장 구성 6가지: (기호, 이름, 한 줄 설명, 막는 공격 단계)
BP = [('A', '하이퍼바이저 보호', 'ESX 호스트에 닿은 공격자가 암호화 프로그램을 실행하지 못하게 여러 계층으로 막습니다.', [3, 6]),
      ('B', '관리 영역 보호', 'vCenter와 관리 제품에 닿는 경로를 줄이고, 계정이 탈취되어도 관리 권한으로 이어지지 않게 합니다.', [1, 2, 5]),
      ('C', '내부 확산 차단', 'VM 사이의 통신을 필요한 것만 허용하고, 감염된 VM을 바로 분리합니다.', [4]),
      ('D', '공개 서비스 보호', '인터넷에 공개한 웹과 API를 통한 침투를 서비스 앞에서 막습니다.', [1]),
      ('E', '데이터 보호와 복구', '데이터를 암호화하고, 지울 수 없는 사본과 검증한 복구 절차로 피해를 되돌립니다.', [5, 6]),
      ('F', '탐지와 상시 점검', '공격의 흔적을 바로 알리고, 기준에서 벗어난 설정이 남지 않게 반복 점검합니다.', [2, 7])]
def build(d, r):
    S = {i['id']: i for i in r['items']}; C = {c['id']: c for c in r['checklist']}; H = [h for h in d['hosts'] if 'version' in h]; n = len(H); V = [v for v in d['vms'] if not v.get('template')]
    ver = lambda s: tuple(int(x) for x in re.findall(r'\d+', s or '')[:3]); ge = lambda *v: bool(n) and all(ver(h['version']) >= v for h in H); nsx = d.get('nsx') or {}; nv = ver(nsx.get('version')); vc = ver(d.get('version'))
    prod = {p['comp']: p for p in r['products']}; rest = d.get('rest') or {}; cl = lambda k: (C.get(k) or {}).get('s')
    def by(*ids):
        """판정 항목으로 상태를 정한다. 모두 충족이면 사용 중, 일부 호스트나 일부 항목만 충족이면 일부 사용"""
        L = [S[i] for i in ids if i in S and S[i]['status'] != N]
        if not L: return ('na', ' · '.join(S[i]['value'] for i in ids[:1] if i in S) or '이 환경에 해당하지 않음')
        st = [i['status'] for i in L]; e = ' · '.join('%s: %s' % (i['title'], i['value']) for i in L[:2])
        if all(x == P for x in st): return ('on', e)
        if all(x in (A, 'unread') for x in st): return ('unk', e)
        m = [re.search(r'(\d+)대 중 (\d+)대 (미충족|없음)', str(i['value'])) for i in L]
        if any(x == P for x in st) or any(q and int(q[2]) < int(q[1]) for q in m): return ('part', e)
        return ('ready', e)
    hl = lambda v: '%d대 중 %d대' % (n, v)
    tpm = sum(h.get('tpm') == 'True' for h in H); h8 = ge(8, 0, 0); h83 = ge(8, 0, 3); h9 = ge(9, 0, 0); h91 = ge(9, 1, 0)
    def hyper():      # HyperArmor: 도입 여부는 장비에서 읽지 못한다
        if cl('CL-09') == P: return ('on', '고객 답변: 적용함')
        return ('lic', 'ESX에 추가하는 제품(Management Console과 호스트 에이전트). 도입 여부는 고객 확인') if h83 else ('prep', 'ESX 8.0 U3 이상이 필요')
    def tp(item, t):      # TPM이 있어야 하는 설정
        s, e = by(item)
        if s in ('on', 'part'): return (s, e)
        return ('ready', 'TPM 2.0 사용 호스트 ' + hl(tpm)) if tpm else ('prep', 'TPM 2.0이 있는 호스트가 없음. ' + t)
    def live():
        b = next((x['need'] for x in r['bridge'] if 'Live Patch' in x['t']), []); bad = [q for q in b if q[1] != P]
        if not h83: return ('prep', 'ESX 8.0 U3 이상이 필요')
        if tpm and not h91: return ('prep', 'TPM을 쓰는 호스트는 9.1부터 지원 (%s)' % hl(tpm))
        return ('prep', '%s: %s' % (bad[0][0], bad[0][2])) if bad else ('ready', '버전과 클러스터 조건 충족. 패치마다 지원 여부 확인')
    def idp():
        if cl('CL-11') == P: return ('on', '고객 답변: 다중 인증 적용')
        i = rest.get('idp')
        return ('part', '외부 Identity Provider 등록됨. 다중 인증은 고객 확인') if i else ('ready', '등록된 외부 Identity Provider 없음') if i == [] else ('unk', 'Identity Provider 설정을 읽지 못함')
    def nx(f):      # NSX가 있어야 판단할 수 있는 기능
        return f() if nv else ('unk', 'NSX를 등록하지 않아 확인하지 못함')
    def zone():
        L = [p for p in nsx.get('policies') or [] if p.get('cat') == 'Environment' and not p.get('disabled') and not str(p.get('id', '')).startswith('default')]
        return ('part', 'Environment 정책 %d개. 구역 구성은 정책 내용 확인' % len(L)) if L else ('ready', 'Environment 구역 정책이 없음')
    atp = lambda t: lambda: ('lic', t + ' 이 점검에서는 사용 여부를 읽지 않음')
    def avi(k):
        a = prod.get('Avi')
        if k == 'd4' and cl('CL-16') == P: return ('on', '고객 답변: 공개 웹과 API 앞에 WAF 적용')
        return ('unk', 'Avi %s 설치됨. 이 기능의 사용 여부와 라이선스는 고객 확인' % a['ver']) if a else ('lic', '이 vCenter에서 Avi를 찾지 못함')
    def kms():
        k = rest.get('kms'); return ('on', 'Key Provider 등록됨') if k else ('ready', '등록된 Key Provider 없음') if k == [] else ('unk', 'Key Provider 설정을 읽지 못함')
    def enc():
        e = sum(bool(v.get('encrypted')) for v in V)
        if e: return ('on' if e == len(V) else 'part', 'VM %d대 중 %d대 암호화' % (len(V), e))
        return ('ready', '암호화한 VM 없음. Key Provider는 등록됨') if rest.get('kms') else ('prep', '암호화한 VM 없음. Key Provider를 먼저 구성')
    def sboot():
        e = sum(str(v.get('secureBoot')) == 'True' for v in V); return ('on' if e == len(V) else 'part' if e else 'ready', 'VM %d대 중 %d대 사용' % (len(V), e)) if V else ('na', 'VM 없음')
    VS = d.get('vsan') or []; esa = [x for x in VS if str(x.get('esa', '')).lower() == 'true']
    def immut():
        if cl('CL-18') == P: return ('on', '고객 답변: 변경 불가 스냅샷과 분리된 사본 있음')
        if esa and h83: return ('ready', 'vSAN ESA 클러스터 %d개' % len(esa))
        return ('prep', 'vSAN ESA가 필요. 없으면 백업 제품의 삭제 방지 저장소로 구성')
    def repl():
        p = prod.get('SRM · Replication'); return ('part', '복제 · 복구 제품 %s 설치됨. 보호 범위는 고객 확인' % p['ver']) if p else ('unk', '복제 구성을 찾지 못함')
    def clean():
        return ('on', '고객 답변: 격리 복구 훈련 실시') if cl('CL-19') == P else ('lic', '별도 서비스. 복구 사이트는 VCF 9.1과 vSAN ESA 필요')
    def logs():
        p = prod.get('Operations for Logs')
        if cl('CL-17') == P: return ('on', '수집과 알림 규칙 동작')
        return ('part', 'Operations for Logs %s 설치됨. 알림 규칙은 확인 필요' % p['ver']) if p else ('unk', '이 vCenter에서 로그 제품을 찾지 못함')
    def drift():
        p = prod.get('VCF Operations')
        if cl('CL-21') == P: return ('on', '고객 답변: 설정 변경 감시 중')
        return ('ready', 'VCF Operations %s 설치됨' % p['ver']) if p else ('unk', '이 vCenter에서 VCF Operations를 찾지 못함')
    def flow():
        p = prod.get('Operations for Networks'); return ('on', 'Operations for Networks %s 설치됨' % p['ver']) if p else ('unk', '이 vCenter에서 찾지 못함')
    vo = lambda ok, t, e2: ('on', t) if ok else ('prep', e2)
    # (번호, 기호, 이름, 설명, 막는 단계, 지원 버전, 라이선스, 상태, 출처, 연결 방안)
    X = [
     ('a1', 1, 'A', 'Lockdown Mode', '호스트 관리를 vCenter를 거친 작업으로 제한합니다. 탈취한 호스트 계정으로 직접 접속할 수 없습니다.', [3], 'ESX 전 버전', 'base', by('esx-9.lockdown-mode'), 'sec8', 'base'),
     ('a2', 2, 'A', 'SSH와 Shell 평시 차단', 'SSH와 ESX Shell을 평소에 끄고, 켜면 정해진 시간 뒤 자동으로 종료합니다.', [3], 'ESX 전 버전', 'base', by('esx-9.ssh', 'esx-9.deactivate-shell', 'esx-9.shell-timeout'), 'sec8', 'base'),
     ('a3', 3, 'A', 'HyperArmor SSH 다중 인증', 'SSH 로그인에 일회용 번호(TOTP)를 한 번 더 요구합니다. 계정 암호만으로는 호스트에 들어올 수 없습니다.', [3], 'ESX 8.0 U3 ~ 9.1.x', 'add', hyper(), 'ha', 'hyper'),
     ('a4', 4, 'A', 'execInstalledOnly', '서명된 설치 패키지에서 온 프로그램만 실행합니다. 호스트에 올린 암호화 프로그램이 실행되지 않습니다.', [6], 'ESX 8.0부터 기본값', 'base', by('esx-9.vib-trusted-binaries'), 'sec8', 'base'),
     ('a5', 5, 'A', 'HyperArmor Allowlisting', '알려진 정상 프로세스만 실행을 허용하고, 허가되지 않은 실행 파일, 스크립트, 파일 쓰기를 차단합니다. 감시 모드(Monitor)로 먼저 관찰한 뒤 차단 모드(Enforce)로 바꿉니다.', [6], 'ESX 8.0 U3 ~ 9.1.x', 'add', hyper(), 'ha', 'hyper'),
     ('a6', 6, 'A', 'HyperArmor Virtual Patching', '패치를 적용하기 전에도 알려진 취약점의 악용을 호스트에서 차단합니다. 재부팅하지 않습니다.', [3, 6], 'ESX 8.0 U3 ~ 9.1.x', 'add', hyper(), 'ha', 'hyper'),
     ('a7', 7, 'A', 'User-Level Monitor', 'VM을 실행하는 코드를 커널 권한 밖에서 돌려, VM 탈출 취약점이 호스트 장악으로 이어지기 어렵게 합니다.', [3], 'VCF 9.1의 기본값', 'base', vo(h91, 'VCF 9.1의 기본 모니터', 'VCF 9.1에서 기본 적용'), 'wn91', 'up'),
     ('a8', 8, 'A', 'Secure Boot 강제', 'Secure Boot를 끄면 호스트 설정이 풀리지 않게 TPM에 묶습니다. 방어 설정을 꺼서 우회하는 공격을 막습니다.', [6], 'ESX 7.0 U2 이상', 'base', tp('esx-9.secureboot-enforcement', '서버 교체 때 반영'), 'sec8', 'base'),
     ('a9', 9, 'A', 'ESX 설정 암호화', '호스트 설정을 암호화하고 그 키를 TPM에 보관합니다. 디스크를 떼어 내도 설정을 읽거나 바꿀 수 없습니다.', [6], 'ESX 7.0 U2 이상', 'base', tp('esx-9.tpm-configuration', '서버 교체 때 반영'), 'sec8', 'base'),
     ('a10', 10, 'A', 'UEFI Secure Boot와 TPM 2.0', '서버가 서명된 소프트웨어만 부팅하고, 부팅 과정을 TPM에 기록해 vCenter가 검증합니다.', [6], 'ESX 6.7 이상', 'base', (lambda a, b: (a if a in ('on', 'part', 'unk', 'na') else 'prep', b))(*by('esx-9.hardware-secureboot', 'esx-9.hardware-tpm')), 'sec8', 'base'),
     ('a11', 11, 'A', 'Confidential Computing', 'AMD SEV-SNP, Intel TDX로 VM 메모리를 CPU가 암호화합니다. 호스트 관리자도 메모리 내용을 볼 수 없습니다.', [6], 'VCF 9.1에서 정식 지원', 'add', ('lic', '지원 CPU와 별도 서비스가 필요. Linux VM 대상') if h91 else ('prep', 'VCF 9.1에서 정식 지원. 지원 CPU와 별도 서비스 필요'), 'p91', 'up'),
     ('a12', 12, 'A', 'vSphere Live Patch', 'VM을 옮기거나 호스트를 재부팅하지 않고 ESX 보안 패치를 적용합니다.', [3], 'ESX 8.0 U3 이상. TPM 호스트는 9.1부터', 'base', live(), 'lp', 'patch'),
     ('b1', 1, 'B', '관리 화면 접근 허용 목록', 'vCenter와 ESX의 자체 방화벽에 관리 단말 주소만 등록합니다.', [2, 3], '전 버전', 'base', by('vcenter-9.vami-firewall-restrict-access', 'esx-9.firewall-restrict-access'), 'scg', 'mgmt'),
     ('b2', 2, 'B', 'Identity Federation과 다중 인증', 'vCenter 로그인을 외부 인증 서버(Entra ID, Okta, PingFederate, AD FS)로 넘겨 다중 인증을 적용합니다.', [1, 2], 'AD FS 7.0, Okta 8.0 U1, Entra ID 8.0 U2, PingFederate 8.0 U3. VCF 9는 VCF Single Sign-On', 'base', idp(), 'sec8', 'id'),
     ('b3', 3, 'B', '관리자 권한 분리', '관리자 수를 줄이고, 일상 관리 계정에서 암호화 권한(Cryptographer)을 뺍니다.', [1, 2], '전 버전', 'ops', ('on', '고객 답변: 암호화 권한 분리') if cl('CL-27') == P else (lambda i: ('ready', '%s: %s' % (i['title'], i['value'])) if i else ('unk', '권한 목록을 읽지 못함'))(S.get('RW.admin-count')), 'scg', 'id'),
     ('b4', 4, 'B', '관리 도메인 분산 방화벽', 'vCenter, NSX Manager 같은 관리 VM 사이에도 분산 방화벽을 적용합니다.', [2, 4], 'NSX 4.2 이상', 'add', ('on', '고객 답변: 관리망 분리 적용') if cl('CL-13') == P else nx(lambda: ('lic', 'NSX %s. vDefend Firewall 라이선스 확인' % '.'.join(map(str, nv))) if nv >= (4, 2) else ('prep', 'NSX 4.2 이상이 필요')), 'vd', 'mdfw'),
     ('b5', 5, 'B', '관리 구성 백업', 'vCenter, NSX, SDDC Manager의 구성을 운영과 분리된 저장소에 정기 백업합니다.', [5], '전 버전', 'base', by('RW.vc-backup', 'nsx-9.backup', 'RW.vcf-backup'), 'scg', 'immut'),
     ('b6', 6, 'B', 'vCenter 어플라이언스 강화', 'vCenter의 SSH를 끄고 계정, 암호 정책을 기준에 맞춥니다.', [2], '전 버전', 'base', by('vcenter-9.ssh', 'vcenter-9.password-complexity'), 'scg', 'mgmt'),
     ('b7', 7, 'B', 'vCenter 중단이 짧은 패치', 'vCenter 패치로 멈추는 시간을 줄여 보안 패치를 미루지 않게 합니다.', [2], 'Reduced Downtime Upgrade 8.0 U2 이상, Quick Patch 9.1', 'base', ('ready', 'Quick Patch 사용 가능 (중단 0~5분)') if vc >= (9, 1) else ('ready', 'Reduced Downtime Upgrade 사용 가능. Quick Patch는 9.1부터') if vc >= (8, 0, 2) else ('prep', 'vCenter 8.0 U2 이상이 필요'), 'wn91', 'patch'),
     ('b8', 8, 'B', 'vCenter 파일 변조 감시', 'vCenter가 설치한 파일이 바뀌었는지 4시간마다 검사합니다. 잠복형 악성코드의 흔적을 찾습니다.', [2, 7], 'vCenter 9.1의 기본값', 'base', vo(vc >= (9, 1), 'vCenter 9.1의 기본 기능', 'vCenter 9.1에서 기본 적용'), 'wn91', 'up'),
     ('b9', 9, 'B', 'TLS 프로필', '한 번의 설정으로 낡은 암호 방식과 오래된 TLS 버전을 끕니다.', [2], '8.0 U3 이상. 9.0부터 TLS 1.3 기본', 'base', by('esx-9.tls-ciphers', 'vcenter-9.tls-ciphers'), 'sec8', 'mgmt'),
     ('c1', 1, 'C', 'Gateway Firewall', '외부와 내부, 테넌트 사이의 경계에서 통신을 통제합니다.', [1, 4], 'NSX 4.x 이상', 'add', nx(lambda: ('unk', 'Gateway Firewall 정책은 이 점검에서 읽지 않음')), 'vd', 'dfw'),
     ('c2', 2, 'C', 'Distributed Firewall 기본 차단', 'VM의 vNIC마다 방화벽을 두고, 허용한 통신 외에는 모두 막습니다.', [4], 'NSX 4.x 이상', 'add', nx(lambda: by('RW.dfw-default')), 'vd', 'dfw'),
     ('c3', 3, 'C', '구역 분리', '운영, 개발, 관리, DMZ를 서로 분리하는 정책을 Environment 단계에 둡니다.', [4], 'NSX 4.x 이상', 'add', nx(zone), 'vd', 'dfw'),
     ('c4', 4, 'C', '감염 VM 격리', '태그를 붙이면 해당 VM의 모든 통신을 막는 정책을 미리 만들어 둡니다.', [4, 6], 'NSX 4.x 이상', 'add', nx(lambda: by('RW.quarantine')), 'vd', 'dfw'),
     ('c5', 5, 'C', 'Distributed IDS/IPS', '허용된 통신 안에 숨은 공격을 VM 가까이에서 탐지하고 차단합니다.', [4], 'NSX 4.x 이상. 9.1은 Turbo Mode 기본', 'add', nx(lambda: (lambda s, e: (s, e) if s in ('on', 'part') else ('lic', e + ' · Advanced Threat Prevention 라이선스 확인'))(*by('RW.idps'))), 'vd', 'atp'),
     ('c6', 6, 'C', 'Malware Prevention', 'VM 사이를 오가는 파일을 검사해 악성코드를 막습니다.', [4, 6], 'NSX 4.x 이상', 'add', nx(atp('Advanced Threat Prevention 라이선스와 Security Services Platform 필요.')), 'vd', 'atp'),
     ('c7', 7, 'C', 'NTA와 NDR', '평소와 다른 통신을 찾고, 여러 탐지 결과를 하나의 공격 흐름으로 묶어 보여 줍니다.', [4, 7], 'NSX 4.x 이상', 'add', nx(atp('Advanced Threat Prevention 라이선스와 Security Services Platform 필요.')), 'vd', 'atp'),
     ('c8', 8, 'C', 'Security Intelligence', '실제 통신을 그림으로 보여 주고 방화벽 규칙을 추천합니다. 세분화 정책을 만드는 출발점입니다.', [4], 'Security Services Platform', 'add', nx(atp('Security Services Platform 필요.')), 'vd', 'dfw'),
     ('c9', 9, 'C', 'Malicious IP 차단 목록', '알려진 악성 주소와의 통신을 자동으로 갱신되는 목록으로 막습니다.', [4, 6], 'NSX 4.x 이상', 'add', nx(lambda: by('RW.malicious-ip')), 'vd', 'dfw'),
     ('d1', 1, 'D', 'TLS 종단', '서비스 앞에서 최신 TLS만 받아들이고 인증서를 한곳에서 관리합니다.', [1], 'Avi 전 버전', 'add', avi('d1'), 'avi', 'avi'),
     ('d2', 2, 'D', '접속 횟수 제한', '한 출발지의 과도한 요청과 DDoS 공격을 서비스에 닿기 전에 줄입니다.', [1], 'Avi 전 버전', 'add', avi('d2'), 'avi', 'avi'),
     ('d3', 3, 'D', 'Bot Management', '사람과 자동화 도구를 구분해 계정 대입, 자동 수집을 막습니다.', [1], 'Avi 21.1 이상', 'add', avi('d3'), 'avi', 'avi'),
     ('d4', 4, 'D', 'WAF', 'SQL Injection 같은 웹 공격과 알려진 취약점 공격을 요청 단계에서 차단합니다.', [1], 'Avi 전 버전', 'add', avi('d4'), 'avi', 'avi'),
     ('d5', 5, 'D', 'API 보호', '정해 둔 API 규격에 맞는 호출만 통과시킵니다.', [1], 'Avi 22.1 이상', 'add', avi('d5'), 'avi', 'avi'),
     ('e1', 1, 'E', 'Key Provider', '암호화 키를 관리합니다. Native Key Provider는 외부 키 서버 없이 쓸 수 있습니다.', [5], 'Native Key Provider 7.0 U2 이상', 'base', kms(), 'sec8', 'dc'),
     ('e2', 2, 'E', 'VM 암호화와 vTPM', 'VM 파일을 암호화합니다. 가상 디스크를 복사해 가도 계정 정보를 꺼낼 수 없습니다.', [2, 5], 'vSphere 6.5 이상', 'base', enc(), 'sec8', 'dc'),
     ('e3', 3, 'E', 'vMotion 암호화', 'VM이 호스트 사이를 이동할 때 메모리 내용을 암호화합니다.', [4], 'vSphere 6.5 이상', 'base', by('vm-9.vmotion-encrypted'), 'sec8', 'dc'),
     ('e4', 4, 'E', 'VM Secure Boot', 'VM이 서명된 부트로더와 커널만 부팅하게 합니다.', [6], 'EFI 펌웨어 VM', 'base', sboot(), 'sec8', 'dc'),
     ('e5', 5, 'E', 'vSAN 암호화', '저장한 데이터와 호스트 사이의 vSAN 통신을 암호화합니다.', [5], 'vSAN ESA는 8.0 U2부터 운영 중 전환', 'base', by('vsan-9.encryption-rest', 'vsan-9.encryption-transit-esa', 'vsan-9.encryption-transit-osa') if VS else ('na', 'vSAN을 쓰지 않음. 저장 장치의 암호화 기능 확인'), 'sec8', 'dc'),
     ('e6', 6, 'E', '변경 불가 스냅샷', 'vSAN ESA 스냅샷을 관리자도 지우거나 바꿀 수 없게 지정합니다.', [5, 6], 'vSAN 8.0 U3 이상 (ESA)', 'base', immut(), 'pnr', 'immut'),
     ('e7', 7, 'E', '원격 복제와 복구 자동화', '다른 사이트에 사본을 두고 복구 순서를 자동화합니다.', [5, 6], 'vSphere Replication, Site Recovery. 9.1은 Protection and Recovery', 'chk', repl(), 'pnr', 'immut'),
     ('e8', 8, 'E', '격리 복구 환경', '운영과 끊긴 공간에서 사본을 켜 악성코드를 검사한 뒤 복구합니다.', [5, 6], '복구 사이트 VCF 9.1', 'add', clean(), 'pnr', 'clean'),
     ('f1', 1, 'F', '원격 로그 전송', 'ESX, vCenter, NSX의 로그를 장비 밖으로 보냅니다. 공격자가 장비의 기록을 지워도 남습니다.', [7], '전 버전', 'base', by('esx-9.log-forwarding', 'vcenter-9.log-forwarding', 'RW.nsx-syslog'), 'scg', 'log'),
     ('f2', 2, 'F', 'ESX 감사 기록', '호스트에서 누가 무엇을 했는지 따로 기록하고 원격으로 보냅니다.', [7], 'ESX 7.0 U3 이상', 'base', by('esx-9.log-audit-local', 'esx-9.log-audit-forwarding'), 'scg', 'log'),
     ('f3', 3, 'F', '로그 분석과 알림', '모은 로그에서 공격 징후를 찾아 바로 알립니다.', [2, 3, 7], 'Operations for Logs. 9.1은 Log Management', 'base', logs(), 'ops', 'log'),
     ('f4', 4, 'F', '규정 준수와 설정 변경 감시', 'VCF Operations가 보안 기준 대비 상태와 설정 변경을 계속 확인합니다.', [3, 7], 'VCF Operations. 9.1은 Security Posture Management', 'chk', drift(), 'ops', 'drift'),
     ('f5', 5, 'F', '통신 흐름 분석', '실제 통신 흐름을 수집해 세분화 정책 설계와 이상 통신 확인에 씁니다.', [4], 'Operations for Networks', 'chk', flow(), 'ops', 'dfw'),
     ('f6', 6, 'F', '인증서와 암호 일괄 관리', '관리 제품의 인증서와 계정 암호를 한곳에서 교체합니다.', [1, 2], 'VCF 9.0 이상', 'base', (('ready', 'VCF Operations에서 사용 가능') if vc >= (9, 0) and 'VCF Operations' in prod else ('prep', 'VCF 9.0 이상에서 통합 관리')), 'ops', 'drift'),
     ('f7', 7, 'F', '워크로드 기준 관리', 'VM 안 운영체제의 보안 기준(CIS 등)을 점검하고 고칩니다.', [6], 'Compliance and Configuration Management', 'add', ('lic', '별도 서비스. 도입 여부는 고객 확인'), 'faq', 'drift'),
     ('f8', 8, 'F', '정기 재점검', '이 보안점검을 분기마다, 그리고 큰 변경 뒤에 다시 실행해 이전 결과와 비교합니다.', [3, 6, 7], '이 점검 도구', 'ops', ('on', '고객 답변: 정기 점검과 증적 보관') if cl('CL-22') == P else ('ready', '이 점검의 이력 비교 기능 사용'), 'scg', 'drift')]
    caps = [dict(id=i, n=k, bp=b, t=t, what=w, step=st, ver=v, lic=l, lt=LIC[l], s=s[0], st=STN[s[0]], ev=s[1], src=SRC[u], m=m) for i, k, b, t, w, st, v, l, s, u, m in X]
    M = {x['id']: x for x in r.get('propose') or []}; bps = []
    for b, t, lead, st in BP:
        L = [c for c in caps if c['bp'] == b]; cnt = {k: sum(c['s'] == k for c in L) for k in STN}; ms = [x['id'] for x in r.get('propose') or [] if any(c['m'] == x['id'] for c in L)]
        bps.append(dict(id=b, t=t, lead=lead, step=st, n=len(L), cnt=cnt, m=ms))
    tot = {k: sum(c['s'] == k for c in caps) for k in STN}
    return dict(caps=caps, bps=bps, cnt=tot, n=len(caps))
