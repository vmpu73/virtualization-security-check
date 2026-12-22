"""점검 기준서(docs/점검기준서.md)를 제품이 쓰는 기준 데이터에서 만든다. 표의 수치와 목록을 손으로 고치지 않는다. 사용: python tools/build_basis.py"""
import collections, json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/app', R + '/vendor']
import rules
dm = json.load(open(R + '/demo/demo.json', encoding='utf-8')); dm['mg'] = [dict(k='sddc', host='sddc.example.com', ip='', ver='9.1.1.0200', err='', v=dict(domains=[], backup=dict(on=True, to=[], plan=0), ntp=[], dns=[], ceip='DISABLED', certs=[]))]      # 8.0 기준이라 두 판의 통제가 모두 나온다
dm['mg'].append(dict(k='avi', host='avi.example.com', ip='', ver='30.2.2', err='', v=dict(basic=True, http=False, ntp=['192.0.2.10', '192.0.2.11'], lock=5, backup=dict(on=True, remote=[]), syslog=[])))
r = rules.evaluate(dm); N8 = len(json.load(open(R + '/app/data/scg8.json', encoding='utf-8'))); I, A, K = r['items'], r['advs'], r['kisa']; C = collections.Counter
E = lambda s: str(s if s not in (None, '') else '-').replace(' — ', ': ').replace('|', '\\|').replace('\n', ' '); PR = {'P0': '최우선', 'P1': '권장', 'P2': '선택'}
def tab(h, rows): return '| %s |\n|%s\n%s\n' % (' | '.join(h), '---|' * len(h), '\n'.join('| %s |' % ' | '.join(map(E, x)) for x in rows))
TY = [('인증 우회', '인증|서명 우회', '암호 없이 관리 화면이나 API에 들어감', 'VMSA-2024-0013'), ('원격 코드 실행', '코드 실행|명령 실행|명령 삽입|OpenSLP', '네트워크 접근만으로 장비에서 명령을 실행', 'VMSA-2024-0019'), ('호스트 탈출과 메모리 공격', '탈출|가상 장치|메모리|정수 넘침|3D', 'VM 안의 공격자가 ESX 호스트로 빠져나감', 'VMSA-2025-0004'),
      ('권한 상승', '권한 상승|권한 검사|관리자 권한을 얻는 문제|접근 통제', '일반 계정이 관리자 권한을 얻음', 'VMSA-2025-0015'), ('정보 노출', '정보 노출|암호 노출|파일 읽기|추측 실행|이름 추측', '암호, 메모리, 파일의 내용이 노출됨', 'VMSA-2021-0010'), ('웹 화면 공격', '스크립트|XSS|SSRF|SQL|HTML|CSV|위조|XML|내부 접근', '관리 화면의 입력 처리 문제를 이용', 'VMSA-2021-0004'), ('서비스 거부', '서비스 거부|멈춤', '관리 서비스나 호스트를 멈추게 함', 'VMSA-2025-0014'), ('파일과 네트워크 조작', '파일 조작|파일 처리|주소 바꿔치기|경로 우회', '파일을 바꾸거나 다른 VM의 주소를 가로챔', '')]
W = {a['id']: a for a in A}
def ex(p):
    l = sorted([a for a in A if re.search(p, a['what'])], key=lambda a: (not a['kev']['ransom'], not a['kev']['on'], a['date'])); return len(l), sum(a['kev']['on'] for a in l), ', '.join(a['id'] for a in sorted(l, key=lambda a: (a['kev']['on'], a['date']), reverse=True)[:2])
AR = {'관리 접근 차단': '공격자가 vCenter와 ESX에 로그인하거나 명령을 실행하지 못하게 함. Lockdown Mode, SSH, 방화벽 허용 대역, 암호 정책, 세션 종료 시간, 암호화 통신', '무단 실행 차단': '호스트에서 서명되지 않은 프로그램이 실행되지 않게 함. execInstalledOnly, Secure Boot, 설치 패키지 허용 수준, TPM', '흔적 보존 · 탐지': '침해가 발생했을 때 원인을 찾을 기록을 남김. 원격 로그, 감사 기록, 시간 동기화', '위협 흔적 조사': '이미 침해되었을 가능성을 보여 주는 흔적. 목록에 없는 실행 VM, 오래된 스냅샷, 복제 후 삭제 기록', '네트워크 · 저장소': '가상 스위치 위조와 도청, 저장소 통신 노출을 막음', '권한 · 가용성': '불필요한 관리자 권한을 줄이고 장애와 패치에 대비', 'VM 보호': 'VM의 부팅 보호, 콘솔 제한, 불필요한 장치 제거, vMotion 암호화', '백업': 'vCenter와 NSX 구성을 복구할 수 있게 함', '확산 차단(NSX)': '감염된 VM에서 다른 서버로 번지지 않게 함. 분산 방화벽, 격리 정책, 침입 탐지, NSX 관리 보안', 'VCF 관리 제품': 'VCF Operations, SDDC Manager, Automation 등 관리 제품의 계정, 로그, 인증서', '서버 하드웨어': 'TPM, 서버 관리 보드(BMC), 부팅 장치, CPU 보안 기능', 'VM 안의 VMware Tools': 'VMware Tools의 버전과 게스트 작업 허용 범위', 'vSAN': '저장 데이터와 통신 암호화, 파일 서비스 접근 제한'}
CP = ['ESX', 'vCenter', 'VM', 'NSX', 'VMware Tools', 'vSAN', 'VCF Operations', 'Operations for Networks', '복제 · 복구', 'SDDC Manager', 'VCF Automation', 'VCF 통합 관리', 'VCF Installer', '전체 환경', '자체 점검']; assert set(CP) == {i['comp'] for i in I} and set(AR) == {i['area'] for i in I}
NM = {'VM': '가상 머신', '전체 환경': '전체 환경 공통'}; own = [i for i in I if i['origin'] != '공식']; kv = [a for a in A if a['kev']['on']]; t = '''# VMware 가상화 보안점검 점검 기준서
어떤 취약점과 설정을 어떤 근거로 점검하는지 정리한 문서

## 1. 점검 기준의 구성
공개된 원문과 비교하여 판정합니다. 공식 기준값이 없는 %d개 항목은 자체 점검으로 구분합니다.

![점검 기준과 판정 방식](img/fig-judge.png)

''' % len(own)
assert r.get('base') == '8.0'; O8 = [i for i in I if i.get('base') == '8.0' and i['id'].startswith(('esx-8.', 'vcenter-8.'))]; N9 = r['official'] - len(O8)
t += tab(['기준', '발행', '확인하는 내용', '수', '사용한 판'], [['보안 권고(VMSA)', 'Broadcom', '설치된 버전에 남아 있는 보안 취약점', '%d건' % len(A), r['vmsadate'] + ' 수집'], ['실제 악용 목록(KEV)', '미국 CISA', '실제 공격과 랜섬웨어에 쓰인 취약점인지', '%d건 해당' % len(kv), r['kevdate'] + '판'], ['VCF Security Configuration Guide', 'Broadcom', '공식 권장 보안 설정. vSphere 9.x, NSX, vSAN, 관리 제품에 적용', '%d개' % N9, '9.1'], ['vSphere Security Configuration Guide 8', 'Broadcom', 'vSphere 8.x의 공식 권장 보안 설정', '%d개' % N8, '803-20260612-01'], ['주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드', '한국인터넷진흥원(KISA)', '국내 기준의 가상화 장비 항목(HV-01~HV-25)', '%d개' % len(K), '2026판'], ['자체 점검', '점검 도구', '침해 흔적, 백업, 분산 방화벽 등 공식 기준값이 없는 항목', '%d개' % len(own), r['ver']]])
t += '''
### 1-1. 버전에 따라 적용하는 기준
환경에서 읽은 vCenter 버전에 따라 공식 기준을 자동으로 선택합니다.

''' + tab(['환경', '적용하는 공식 통제', '수'], [['vCenter 8.x (VCF 5.x 포함)', '8.0 기준과, 9.1 기준에 새로 들어간 통제. 이 버전에 없는 설정은 해당 없음으로 표시', '%d개' % r['official']], ['vCenter 9.x (VCF 9.x 포함)', '9.1 기준', '%d개' % N9], ['NSX, vSAN, 관리 제품', '버전에 관계없이 9.1 기준. 위의 수에 포함', '-']]) + '''
8.0 기준에만 있는 통제는 %d개입니다. 두 기준에 모두 있는 통제는 한 번만 판정하고 환경에 맞는 통제 번호와 권장값을 표시합니다. 자체 점검 가운데 VCF 항목 %d개는 SDDC Manager를 등록한 환경에만 표시합니다.
''' % (len(O8), sum(i['id'].startswith('RW.vcf') for i in own))
t += '''
## 2. 보안 취약점
### 2-1. 대상
Broadcom이 2020년 이후 발표한 VMware 보안 권고 %d건을 대조합니다. 이 가운데 %d건은 미국 CISA가 실제 공격에 쓰였다고 확인했고, %d건은 랜섬웨어 공격에 쓰였습니다. Tanzu 제품에만 해당하는 권고 3건은 점검 대상이 아니어서 제외했습니다.

### 2-2. 취약점 유형
권고 한 건에 여러 유형이 함께 있으면 유형마다 셉니다. 실제 악용은 그 유형이 포함된 권고 가운데 공격에 쓰인 권고의 수입니다.

''' % (len(A), len(kv), sum(a['kev']['ransom'] for a in A))
t += tab(['유형', '뜻', '권고 수', '실제 악용', '최근 사례'], [[n, d, '%d건' % ex(p)[0], '%d건' % ex(p)[1], ex(p)[2]] for n, p, d, _ in TY])
t += '\n### 2-3. 실제 공격에 쓰인 취약점\n가장 먼저 확인해야 하는 권고입니다. 버전이 해당하면 결과 화면의 맨 위에 표시됩니다.\n\n' + tab(['권고 번호', '발표일', '제품', '내용', '악용'], [[a['id'], a['date'], ', '.join(a['prods']), a['what'], '랜섬웨어' if a['kev']['ransom'] else '실제 공격'] for a in kv])
t += '''
### 2-4. 판정 방법
1. 설치된 제품의 버전과 빌드를 읽습니다. 관리 제품은 등록했으면 제품에서 직접 읽고, 등록하지 않았으면 vCenter에 기록된 배포 버전을 읽습니다. VMware Tools는 VM마다 버전을 읽습니다.
2. 권고 원문의 수정 버전 표에서 설치 버전에 해당하는 행을 찾습니다.
3. 설치 버전이 수정 버전보다 낮으면 미적용, 같거나 높으면 적용됨으로 판정합니다.
4. 권고가 수정 버전 대신 문서로 안내하거나 버전만으로 알 수 없으면 확인 필요로 표시합니다.
5. 해당 제품이 없으면 해당 없음으로 표시하고 이유를 남깁니다.

실제로 취약점을 공격해 보지 않으며, 우회 조치를 적용했는지는 판정에 반영하지 않습니다.

## 3. 보안 설정
### 3-1. 영역별 구성
두 공식 기준을 합친 통제 %d개와 자체 점검 %d개를 공격을 막는 목적에 따라 %d개 영역으로 나눴습니다.

''' % (r['official'], len(own), len(AR))
t += tab(['영역', '막으려는 위협과 주요 항목', '수'], [[a['area'], AR[a['area']], '%d개' % a['n']] for a in r['areas']])
t += '\n### 3-2. 중요도\n공식 가이드의 우선순위를 그대로 사용합니다.\n\n' + tab(['표시', '공식 표기', '수'], [[PR[p], p, '%d개' % n] for p, n in sorted(C(i['prio'] for i in I if i['prio']).items())])
t += '''
### 3-3. 자체 점검
공식 기준값은 없지만 침해 사례에서 피해를 키운 항목입니다. 결과 화면과 보고서에서 공식 통제와 구분합니다.

''' + tab(['점검 항목', '확인하는 이유', '조치할 때 확인할 점'], [[i['title'], i['why'], i['how']] for i in own])
t += '''
## 4. 국내 기준(KISA)
가상화 장비 %d개 항목을 모두 판정합니다. Broadcom 공식 기준과 권장값이 다른 항목은 두 결과를 따로 표시합니다.

''' % len(K) + tab(['코드', '분류', '점검 항목', '중요도', '양호 기준', '참고'], [[k['code'], k['group'], k['title'], k['sev'], k['want'], k['note']] for k in K])
t += '\n## 5. 공격 시나리오\n가상화 환경을 노린 랜섬웨어 공격의 대표적인 흐름을 7단계로 나누고, 단계마다 막는 설정을 연결했습니다. 막는 설정이 모두 충족이면 막음, 하나도 충족하지 않으면 막지 못함, 섞여 있으면 일부만 막음으로 표시합니다.\n\n' + tab(['단계', '공격 내용', '막는 설정'], [['%d. %s' % (n, p['t']), p['d'], ', '.join(c['t'] for c in p['checks'])] for n, p in enumerate(r['path'], 1)])
t += '\n## 6. 운영 절차 자가 점검\n장비의 설정으로는 알 수 없는 절차를 담당자에게 확인하는 %d개 항목입니다. 관련 설정을 읽을 수 있는 항목은 그 결과를 먼저 표시합니다.\n\n' % len(r['checklist']) + tab(['구분', '확인할 내용'], [[c['area'], c['t']] for c in r['checklist']])
t += '\n## 7. 결과 구분\n' + tab(['결과', '뜻'], [[b, c] for a, b, c in r['basis']['rule']])
t += '''
## 8. 점검하지 않는 것과 한계
- 모의 해킹, 악성코드 검사, 로그 분석은 하지 않습니다. 결과가 모두 충족이어도 침해가 없다는 뜻은 아닙니다.
- VM 안의 운영체제와 업무 프로그램, 서버 펌웨어, 스토리지, 네트워크 장비의 취약점은 범위가 아닙니다.
- 2020년 이전에 발표된 보안 권고는 포함하지 않았습니다. 2020~2024년 권고 가운데 Broadcom 목록에 없는 번호 26개는 대조하지 못합니다.
- Tanzu 제품에만 해당하는 권고 3건(VMSA-2021-0026, VMSA-2022-0010, VMSA-2023-0016)은 포함하지 않았습니다.
- 보안 권고로 발표되지 않고 KB나 릴리스 노트에만 있는 취약점은 확인하지 않습니다.
- 관리 제품은 API로 읽을 수 있는 설정만 직접 판정합니다. API가 값을 제공하지 않는 항목은 고객 확인으로 표시합니다.
- Avi Load Balancer는 공식 보안 구성 가이드에 통제가 없습니다. 보안 권고를 대조하고, Controller를 관리 제품으로 등록하면 자체 기준 6개(정기 백업, 원격 로그, 시간 서버, API 기본 인증, 관리 화면 암호화, 계정 잠금)를 함께 판정합니다.
- 등록하지 않은 관리 제품의 버전은 배포할 때 vCenter에 기록된 값입니다. 이후 올렸다면 실제 버전과 다를 수 있습니다.
- 수집한 날짜 이후에 발표된 권고는 결과에 나오지 않습니다. 점검 기준 메뉴에서 날짜를 확인하고, 점검 기준 갱신 파일(.vsb)을 올려 최신 권고를 반영합니다.
- 일부 호스트나 일부 API를 읽지 못한 경우, 읽은 대상이 모두 충족이어도 충족으로 세지 않고 확인 필요 또는 미수집으로 표시합니다.
- 숫자 기준은 방향으로 판정합니다. 시간 제한과 실패 횟수는 0이 아니면서 권장값 이하이면, 잠금 시간, 암호 이력, 저장 용량은 권장값 이상이면 충족입니다.
- NSX의 감염 VM 격리 정책은 정책 이름으로 찾습니다. 정책의 규칙 내용은 확인하지 않습니다.

## 9. 보안 강화 제안
점검 결과와 별도로, 공격을 더 어렵게 만드는 VMware 보안 기능을 권장 구성 6가지로 묶어 제안합니다. 이 내용은 충족, 미충족 개수에 포함하지 않습니다. 지원 버전과 라이선스 구분은 2026년 12월 기준 Broadcom 공개 문서를 따랐으며, 도입 전에 계약 내용과 버전을 다시 확인합니다.

| 적용 상태 | 판정 방법 |
|---|---|
| 사용 중, 일부 사용 | 관련 점검 항목이 충족이거나 일부 대상만 충족 |
| 바로 사용 가능 | 현재 버전에서 지원하고 추가 제품이 필요 없음 |
| 준비 필요 | 버전 업그레이드나 하드웨어 조건이 먼저 필요 |
| 별도 라이선스 | 추가 제품이나 서비스가 필요 |
| 확인 필요 | 점검에서 읽을 수 없어 담당자 확인이 필요 |

'''
for b in r['boost']['bps']: t += '### 권장 구성 %s. %s (%d개)\n%s\n\n' % (b['id'], b['t'], b['n'], b['lead']) + tab(['번호', '기능', '하는 일', '지원 버전', '라이선스', '공식 문서'], [['%s-%d' % (c['bp'], c['n']), c['t'], c['what'], c['ver'], c['lt'], '[문서](%s)' % c['src']] for c in r['boost']['caps'] if c['bp'] == b['id']]) + '\n'
t += '''## 부록 A. 보안 설정 전체 목록
'''
for c in CP:
    l = [i for i in I if i['comp'] == c]; t += '### %s (%d개)\n' % (NM.get(c, c), len(l)) + tab(['점검 항목', '확인하는 이유', '권장값', '중요도', '통제 번호(9.1)', '통제 번호(8.0)'], [[i['title'], i['why'], i['want'] or '자체 기준', PR.get(i['prio'], '-'), '자체' if i['origin'] != '공식' else '-' if i in O8 else i['id'], i.get('id8') or '-'] for i in l]) + '\n'
t += '## 부록 B. 보안 권고 전체 목록\n발표일이 늦은 순서입니다.\n\n'
for y in sorted({a['date'][:4] for a in A}, reverse=True): l = sorted([a for a in A if a['date'][:4] == y], key=lambda a: a['date'], reverse=True); t += '### %s년 (%d건)\n' % (y, len(l)) + tab(['권고 번호', '발표일', '제품', '내용', '실제 악용'], [['[%s](%s)' % (a['id'], a['url']), a['date'], ', '.join(a['prods']), a['what'], '랜섬웨어' if a['kev']['ransom'] else '있음' if a['kev']['on'] else '-'] for a in l]) + '\n'
t += '## 부록 C. 원문\n' + '\n'.join('- [%s](%s)' % (s['name'], s['url']) for s in r['basis']['src'] if s['url']) + '\n'
open(R + '/docs/점검기준서.md', 'w', encoding='utf-8').write(t); print(len(t), t.count('\n| '), '유형 없는 권고', [a['what'] for a in A if not any(re.search(p, a['what']) for _, p, _, _ in TY)])
