# -*- coding: utf-8 -*-
"""적극적인 보안 강화 방안. 점검 판정과 별개로, 'VCF 보안위협 대응 전략' 문서의 방안을 이 환경의 점검 결과와 이어 제안한다.
판정(충족, 미충족) 개수에는 넣지 않는다. 조건을 장비에서 읽지 못하면 확인 필요로 남긴다."""
import re
P, F, N, R, A = 'pass', 'fail', 'na', 'review', 'ask'
LIC = {'base': '플랫폼 기본 기능', 'add': '별도 라이선스', 'ops': '운영 절차'}
WHEN = {1: '0~3개월', 2: '3~6개월', 3: '6~12개월'}
ST = {'use': '적용됨', 'go': '시작 가능', 'chk': '조건 확인 필요', 'up': '선행 조건 있음'}
AREA = ['플랫폼', '네트워크', '웹과 API', '계정과 데이터', '탐지', '복구와 운영']
OLD = re.compile(r'Windows (Server )?(NT|2000|2003|2008|2012|XP|Vista|7|8)\b|CentOS|Red Hat Enterprise Linux [3-6]\b|SUSE Linux Enterprise (8|9|10|11)\b', re.I)
def build(d, r):
    S = {i['id']: i for i in r['items']}; C = {c['id']: c for c in r['checklist']}; PT = {c['id']: c for p in r['path'] for c in p['checks'] if c['id'][0] == '@'}
    H = [h for h in d['hosts'] if 'version' in h]; ver = lambda s: tuple(int(x) for x in re.findall(r'\d+', s or '')[:3]); n = len(H); nsx = d.get('nsx') or {}; nv = ver(nsx.get('version')); V = d['vms']; o = []
    ge = lambda *v: sum(ver(h['version']) >= v for h in H); prod = {p['comp']: p for p in r['products']}; BR = {b['t']: b['need'] for b in r['bridge']}
    def ev(*k):
        """이 환경에서 확인된 근거. 충족한 항목은 뺀다"""
        x = []
        for i in k:
            q = PT.get(i) or C.get(i)
            if i in S: x.append(dict(t=S[i]['title'], s=S[i]['status'], v=S[i]['value']))
            elif q: x.append(dict(t=q['t'], s=q['s'], v=q['v']))
        return [q for q in x if q['s'] in (F, R, A, 'unread')]
    met = lambda *k: all((S.get(i) or C.get(i) or {}).get('s', (S.get(i) or {}).get('status')) == P for i in k)
    def add(id, area, when, lic, t, what, step, why, need, do, note, use=False):
        s = 'use' if use else 'up' if any(q[1] == F for q in need) else 'chk' if any(q[1] != P for q in need) else 'go'
        o.append(dict(id=id, area=area, when=when, wt=WHEN[when], lic=lic, lt=LIC[lic], t=t, what=what, step=step, why=why, need=[dict(t=a, s=b, v=c) for a, b, c in need], do=do, note=note, s=s, st=ST[s]))
    cnt = lambda k, t, part=R: (t, P if n and k == n else part if k else F, '%d대 중 %d대 충족' % (n, k))
    tpm = sum(h.get('tpm') == 'True' and h.get('secureBootCap') == 'True' for h in H); NX = ('NSX 점검 연결', P, 'NSX %s' % '.'.join(map(str, nv))) if nv else ('NSX 점검 연결', R, 'NSX를 등록하지 않아 확인하지 못함')
    # 1. 0~3개월: 지금 가진 기능과 운영 절차
    add('hunt', '탐지', 1, 'ops', '잠복 침해 여부 조사', '취약점을 막기 전에 이미 들어와 있는 공격자가 있는지 확인합니다. BRICKSTORM 같은 잠복형 공격은 평균 1년 넘게 발견되지 않습니다.', [2, 3, 7],
        ev('RW.ghost-vm', 'RW.clone-delete', 'RW.old-snapshot', '@vCenter'), [], ['이 점검에서 나온 미등록 실행 VM, 복제 후 삭제 기록, 오래된 스냅샷을 작업 이력과 대조합니다.', 'Broadcom KB 427833의 절차로 vCenter와 ESX의 침해 흔적을 확인합니다.', '흔적이 나오면 전원을 끄거나 지우지 않고 증거를 보존한 뒤 사고 대응팀에 전달합니다.'], '설정 점검만으로는 침해가 없다고 단정할 수 없습니다.')
    add('base', '플랫폼', 1, 'base', 'ESX 기본 방어 강화', '호스트 직접 접속을 막고 서명된 프로그램만 실행하게 하여, 암호화 프로그램이 호스트에서 실행되는 것을 막습니다.', [3, 6],
        ev('esx-9.lockdown-mode', 'esx-9.ssh', 'esx-9.vib-trusted-binaries', 'esx-9.secureboot-enforcement', 'esx-8.account-vpxuser'), [cnt(tpm, 'TPM과 Secure Boot 지원 호스트')], ['Lockdown Mode(Normal)와 SSH 차단을 먼저 적용합니다.', '서명되지 않은 VIB를 정리한 뒤 execInstalledOnly를 켭니다.', 'TPM과 Secure Boot가 준비된 호스트부터 해제할 수 없도록 강제합니다.'], '백업 에이전트 같은 예외 계정을 먼저 확인합니다. TPM으로 강제하기 전에 구성 복구 키를 호스트 밖에 보관합니다.', use=met('esx-9.lockdown-mode', 'esx-9.ssh', 'esx-9.vib-trusted-binaries', 'esx-9.secureboot-enforcement'))
    add('mgmt', '네트워크', 1, 'base', '관리 영역 접근 경로 제한', 'vCenter, NSX Manager, ESX 관리 화면을 전용 관리 단말과 점프 서버에서만 접속하게 합니다. 외부로 나가는 통신도 필요한 목적지만 허용합니다.', [2, 3],
        ev('vcenter-9.vami-firewall-restrict-access', 'esx-9.firewall-restrict-access', 'CL-26'), [], ['관리 화면에 접속하는 사람과 시스템의 목록을 만듭니다.', 'ESX와 vCenter의 자체 방화벽에 허용 주소를 등록합니다.', '관리 네트워크의 외부 통신을 허용 목록으로 바꾸고, 공용 DNS over HTTPS 서버를 차단합니다.'], '허용 주소를 빠뜨리면 관리자와 연동 제품의 접속이 끊깁니다. 콘솔 접근 경로를 확보한 뒤 적용합니다.', use=met('vcenter-9.vami-firewall-restrict-access', 'esx-9.firewall-restrict-access', 'CL-26'))
    lg = 'Operations for Logs' in prod; add('log', '탐지', 1, 'base', '공격 징후 알림과 로그 장기 보존', '공격자가 암호화 전에 남기는 흔적을 바로 알리고, 침해 시점을 추적할 수 있게 로그를 보존합니다.', [1, 2, 3, 7],
        ev('esx-9.log-audit-local', 'esx-9.log-audit-forwarding', 'esx-9.log-forwarding', 'vcenter-9.log-forwarding', 'RW.nsx-syslog', 'CL-17', 'CL-25'), [('중앙 로그 제품', P if lg else R, prod['Operations for Logs']['ver'] if lg else '이 vCenter에서 찾지 못함. 다른 로그 시스템 확인 필요')],
        ['ESX 감사 로그를 켜고 원격 로그 서버로 보냅니다.', '관리자 그룹 변경, SSH와 Lockdown Mode 해제, 한 호스트의 대량 VM 종료, 중요 VM 복제, VIB 설치에 알림을 만듭니다.', '로그를 2년 이상 보존하고, 가상화 관리자가 지울 수 없는 곳에 사본을 둡니다.'], '보존 기간에 맞춰 로그 저장 용량을 먼저 산정합니다.', use=met('esx-9.log-audit-local', 'esx-9.log-audit-forwarding', 'vcenter-9.log-forwarding', 'CL-17', 'CL-25'))
    add('drill', '복구와 운영', 1, 'ops', '사고 대응 절차와 훈련', '사고가 났을 때 누가 무엇을 결정하는지 정하고, 격리와 복구를 실제로 해 봅니다.', [5, 6],
        ev('CL-10', 'CL-20', 'CL-28'), [], ['사고 지휘자, 증거 담당, 복구 시점 승인자를 정하고 연락처를 시스템 밖에 보관합니다.', '서비스별 복구 순서와 목표 시간(RTO, RPO)을 문서로 만듭니다.', '의사결정 훈련과 기술 훈련(비상 로그인, VM 격리, 격리 복원)을 정기적으로 실시합니다.'], '침해를 가정한 훈련은 운영과 분리된 환경에서 진행합니다.', use=met('CL-10', 'CL-20', 'CL-28'))
    # 2. 3~6개월: 구조 개선
    hv = ge(8, 0, 3); h8 = ge(8, 0, 0); add('hyper', '플랫폼', 2, 'add', 'VMware HyperArmor로 하이퍼바이저 보호', '패치 전에도 취약점 악용을 막는 가상 패치, 허용한 프로그램만 실행하는 통제, SSH 다중 인증을 ESX 호스트에 더합니다.', [3, 6],
        ev('@ESX', 'esx-9.vib-trusted-binaries', 'esx-9.ssh', 'CL-09'), [('ESX 8.0 U3 이상', P if n and hv == n else R if h8 else F, '%d대 중 %d대 충족' % (n, hv) + ('. 8.0 U2 이하는 지원 여부 확인 필요' if h8 > hv else ''))], ['시험 클러스터에 먼저 적용합니다.', '감시 모드(Monitor)로 정상 프로그램 목록을 만들고 업무 영향을 확인합니다.', '핵심 클러스터부터 차단 모드(Enforce)로 바꾸고, 이벤트를 Management Console에서 검토하며 Syslog로 로그 서버에 보냅니다.'], '정기 패치를 대신하지 않습니다. 지원 버전, 관리 콘솔 자원, 라이선스를 도입 전에 Broadcom 담당자와 확인합니다.', use=met('CL-09'))
    lp = [('ESX 8.0 U3 이상', P if n and hv == n else F, '%d대 중 %d대 충족' % (n, hv))]
    for q in BR.get('vSphere Live Patch — 재부팅 없는 ESX 패치', [])[1:]: lp.append(tuple(q))
    add('patch', '플랫폼', 2, 'base', '재부팅 없는 패치 체계', '패치 때문에 업무를 멈추는 시간을 줄여, 보안 권고가 나온 뒤 적용까지 걸리는 기간을 줄입니다.', [2, 3], ev('@vCenter', '@ESX', 'CL-08'), lp,
        ['클러스터를 단일 이미지 관리로 전환하고 DRS를 완전 자동으로 설정합니다.', '위험도에 따라 패치 기한을 정합니다. 관리 도메인과 관리 화면이 노출된 호스트를 먼저 적용합니다.', '릴리스 노트에서 Live Patch 지원을 확인하고, 지원하지 않는 패치는 순차 재시작으로 적용합니다.'], '모든 패치가 Live Patch를 지원하지는 않습니다. 실제 악용 중인 취약점은 재시작이 필요하더라도 기한 안에 적용합니다.')
    b = nsx.get('policies') is not None; add('dfw', '네트워크', 2, 'add', '업무망 세분화와 감염 VM 즉시 격리', 'vDefend 분산 방화벽으로 VM 사이의 통신을 필요한 것만 허용하고, 감염된 VM은 태그 하나로 분리합니다.', [4],
        ev('RW.dfw-default', 'RW.quarantine', 'RW.dfw-exclude', 'RW.malicious-ip', 'CL-14'), [NX], ['격리 태그와 최우선 차단 정책을 먼저 만들어 시험합니다.', '운영, 개발, 관리, DMZ를 서로 분리하고, 도메인 컨트롤러와 백업 서버를 허용 목록으로 보호합니다.', '실제 통신을 확인하며 중요 업무부터 애플리케이션 단위로 나누고, 마지막에 기본 규칙을 차단으로 바꿉니다.'], '통신을 파악하기 전에 기본 규칙을 차단으로 바꾸면 업무가 멈춥니다. vDefend Firewall 라이선스를 확인합니다.', use=met('RW.dfw-default', 'RW.quarantine', 'CL-14'))
    add('mdfw', '네트워크', 2, 'add', '관리 도메인에도 분산 방화벽 적용', 'vCenter와 SDDC Manager 같은 관리 VM 앞에도 방화벽을 두어, 같은 망에 들어온 공격자가 관리 화면에 닿지 못하게 합니다.', [2, 4],
        ev('CL-13', 'RW.dfw-exclude'), [('NSX 4.2 이상', (P if nv >= (4, 2) else F) if nv else R, '.'.join(map(str, nv)) if nv else 'NSX를 등록하지 않아 확인하지 못함'), ('VDS 7.0.3 이상과 클러스터 NSX 준비', R, '장비 화면에서 확인')], ['관리 구성요소를 역할별로 묶고 필요한 포트를 정합니다.', '정책을 로그만 남기는 방식으로 먼저 확인합니다.', '방화벽 제외 목록에서 관리 VM을 단계적으로 뺍니다. 관리 도메인의 NSX Manager는 제외 목록에 남깁니다.'], '분산 포트 그룹에 NSX를 켜면 기존 방화벽 정책이 바로 적용됩니다. 정책을 먼저 검증하고 복구 경로를 준비합니다.')
    add('atp', '네트워크', 2, 'add', '내부 침입 탐지와 이상 통신 분석', 'vDefend ATP(IDS/IPS, 악성코드 차단, NTA, NDR)로 허용된 통신에 숨은 공격과 데이터 유출 징후를 찾습니다.', [4, 6],
        ev('RW.idps', '@ESX', '@vCenter'), [NX, ('Security Services Platform', R, 'NTA, NDR, 악성코드 차단에 필요. 장비 화면에서 확인')], ['취약하거나 중요한 서버부터 IDS/IPS를 탐지 모드로 적용합니다.', '2~4주 동안 평소 통신을 학습시키고 예외를 조정합니다.', '핵심 업무부터 차단 모드로 바꾸고, 위험도가 높은 이벤트를 VM 격리 절차와 연결합니다.'], 'vDefend Firewall과 별도인 라이선스입니다. ESX 관리 통신과 물리 서버 구간은 NDR 센서로 보완합니다.')
    ap = {a['vm'] for a in d.get('apps') or [] if 'vmware' in (a.get('vendor') or '').lower()}; old = [v for v in V if not v.get('template') and v['name'] not in ap and OLD.search(v.get('guest') or '')]
    if old:
        g = {}
        for v in old: g[v['guest']] = g.get(v['guest'], 0) + 1
        add('legacy', '네트워크', 2, 'add', '지원이 끝난 운영체제 분리', '보안 패치가 더 나오지 않는 운영체제의 VM을 별도 구간에 두고, 필요한 포트만 허용합니다.', [4], [dict(t='지원이 끝난 것으로 보이는 VM %d대' % len(old), s=R, v=', '.join('%s %d대' % x for x in sorted(g.items(), key=lambda x: -x[1])[:6]))], [NX], ['VM 안의 실제 운영체제 버전과 연장 지원 계약을 확인합니다.', '전용 구간으로 옮기고 필요한 통신만 허용합니다.', 'IDS/IPS로 알려진 공격을 차단하고 교체 일정을 정합니다.'], 'VM 설정에 적힌 운영체제 종류로 찾은 결과입니다. 실제 설치된 버전과 다를 수 있습니다.')
    av = prod.get('Avi'); add('avi', '웹과 API', 2, 'add', '공개 웹과 API 보호', 'Avi Load Balancer의 WAF, Bot 관리, API 보안, 접속 횟수 제한으로 외부에 공개된 서비스를 통한 침투를 막습니다.', [1],
        ev('CL-16'), [('Avi Load Balancer', P if av else R, '이 환경에 설치됨 (%s)' % av['ver'] if av else '이 vCenter에서 찾지 못함. 신규 도입 또는 다른 WAF 사용 여부 확인'), ('인터넷에 공개된 웹 서비스', R, '장비에서 읽을 수 없음. 담당자 확인')], ['공개된 웹과 API의 목록을 만들고 로그인 화면과 고객 서비스를 먼저 고릅니다.', 'WAF를 탐지 모드로 적용해 정상 요청이 막히지 않는지 확인합니다.', '차단 모드로 바꾸고 Bot 관리와 로그인 시도 제한을 더합니다.'], 'WAF는 웹 요청만 검사합니다. 관리 통신과 이미 감염된 VM은 다른 방안으로 보호해야 합니다. 기능별 라이선스를 확인합니다.', use=met('CL-16'))
    add('id', '계정과 데이터', 2, 'ops', '가상화 전용 관리자 계정과 다중 인증', '회사 계정이 탈취되어도 가상화 관리 권한으로 이어지지 않도록 관리자 계정과 인증을 분리합니다.', [1, 2],
        ev('RW.admin-count', 'CL-05', 'CL-11', 'CL-12', 'CL-27'), [], ['관리자마다 가상화 전용 계정을 따로 발급하고, 피싱에 강한 다중 인증(FIDO2)을 적용합니다.', '헬프데스크가 관리자 암호와 인증 수단을 재설정하지 못하게 절차를 바꿉니다.', '백업 시스템은 별도 인증 체계로 분리하고, 일상 관리자에게서 암호화 권한(Cryptographer)을 뺍니다.'], 'vCenter root, ESX 직접 접속, 로컬 계정에는 외부 다중 인증이 적용되지 않습니다. 비상 계정은 따로 보관하고 사용 시 알림을 받습니다.')
    enc = sum(bool(v.get('encrypted')) for v in V); kms = (d.get('rest') or {}).get('kms'); add('dc', '계정과 데이터', 2, 'base', '도메인 컨트롤러 등 핵심 VM 암호화', '가상 디스크를 복사하거나 다른 VM에 연결해 계정 정보를 빼내는 공격을 막습니다.', [2, 5],
        [dict(t='암호화한 VM', s=R, v='%d대 중 %d대. 핵심 VM이 포함되었는지 확인 필요' % (len(V), enc))] + ev('RW.clone-delete'), [('Key Provider', P if kms else F if kms == [] else R, '등록됨' if kms else '없음' if kms == [] else '값을 읽지 못함')], ['Key Provider를 구성하고 백업 파일과 암호를 따로 보관합니다.', '도메인 컨트롤러, 인증서 서버, 계정 관리 서버부터 암호화합니다.', '암호화한 VM의 백업과 복구를 시험합니다.'], '키를 잃으면 VM을 시작할 수 없습니다. 외부 키 관리 서버는 자신이 보호하는 환경 안에 두지 않습니다.')
    # 3. 6~12개월: 복구와 상시 관리
    esa = [x for x in d.get('vsan') or [] if x.get('esa', '').lower() == 'true']; add('immut', '복구와 운영', 2, 'base', '삭제할 수 없는 스냅샷과 분리된 사본', '공격자가 관리자 권한을 얻어도 복구 시점을 지우지 못하게 합니다.', [5, 6],
        ev('CL-02', 'CL-18', 'RW.vc-backup', 'nsx-9.backup', 'RW.vcf-backup'), [('vSAN ESA 클러스터', P if esa else R, '%d개' % len(esa) if esa else '없음. 백업 제품의 삭제 방지 저장소로 구성 가능'), ('vSphere 8.0 U3 이상', P if n and hv == n else F, '%d대 중 %d대 충족' % (n, hv))], ['vSAN ESA가 있으면 중요 VM의 보호 그룹을 변경 불가로 지정합니다. 없으면 백업 제품의 삭제 방지 저장소를 사용합니다.', '다른 사이트에 사본을 두고 관리 계정을 운영과 분리합니다.', '침투 시점보다 앞선 사본이 남도록 일, 주, 월 단위로 보존합니다.'], '같은 저장소의 스냅샷은 클러스터 손실을 막지 못합니다. 변경 불가 설정은 해제가 제한되므로 용량과 보존 기간을 먼저 정합니다. 원격 스냅샷 복제에는 별도 서비스가 필요할 수 있습니다.', use=met('CL-02', 'CL-18'))
    v9 = ge(9, 1, 0); end = sorted({p['end'] for p in r['products'] if p['end']}); add('up', '플랫폼', 3, 'base', 'VCF 9.1로 전환', '지원 종료 전에 전환해 보안 패치를 계속 받고, vCenter 파일 무결성 감시, 빠른 vCenter 패치, TPM 호스트의 Live Patch, 통합 감사 기록을 사용합니다.', [2, 3, 7],
        ([] if n and v9 == n else [dict(t='일반 지원 종료일', s=R, v=', '.join(end))] if end else []) + ev('CL-07'), [('서버와 I/O 장치의 호환성', R, 'Broadcom 호환성 가이드에서 확인')], ['서버, 저장장치, 연동 제품의 호환성을 확인합니다.', '전환 순서와 일정을 정하고 시험 환경에서 먼저 진행합니다.', '전환을 기다리지 않고 지금 버전에서 가능한 방어 설정을 먼저 적용합니다.'], '전환 전에도 다른 방안 대부분을 적용할 수 있습니다.', use=bool(n) and v9 == n)
    add('clean', '복구와 운영', 3, 'add', '격리된 공간에서 검증한 뒤 복구', '백업에 악성코드가 남아 있을 수 있으므로, 운영과 분리된 공간에서 VM을 켜 확인한 뒤 복구합니다.', [5, 6],
        ev('CL-10', 'CL-19'), [('보호 대상 사이트 vSphere 8.0 U3 이상', P if n and hv == n else F, '%d대 중 %d대 충족' % (n, hv)), ('복구 사이트 VCF 9.1과 vSAN ESA', R, '복구 사이트를 별도로 확인')], ['복구 대상 업무와 격리 공간의 용량을 정합니다.', 'VMware Live Recovery 또는 격리 네트워크를 사용한 수동 절차로 검증 환경을 만듭니다.', '6개월마다 감염을 가정한 복구 훈련을 실시합니다.'], '통합 복구 절차에는 VMware Live Recovery(VCF Advanced Service)가 필요합니다. DNS, 시간 서버, 관리자 계정도 운영과 분리해야 합니다.', use=met('CL-10', 'CL-19'))
    add('drift', '복구와 운영', 3, 'ops', '보안 설정의 정기 재점검', '장애 대응 중에 켜 둔 SSH처럼, 기준에서 벗어난 설정이 남지 않게 합니다.', [3, 6, 7],
        ev('CL-21', 'CL-22'), [], ['이 점검을 분기마다, 그리고 큰 변경 뒤에 다시 실행해 이전 결과와 비교합니다.', '예외로 남긴 항목에 사유와 만료일을 정합니다.', '운영체제 기준 관리가 필요하면 VMware Compliance and Configuration Management(별도 서비스)를 검토합니다.'], '자동으로 설정을 바꾸는 기능은 업무 영향을 시험한 뒤 사용합니다.', use=met('CL-21', 'CL-22'))
    so = ['go', 'chk', 'up', 'use']; lo = ['ops', 'base', 'add']
    o.sort(key=lambda x: (x['s'] == 'use', x['when'], lo.index(x['lic']), so.index(x['s']), -sum(q['s'] == F for q in x['why'])))
    for i, x in enumerate(o, 1): x['no'] = i
    return o
