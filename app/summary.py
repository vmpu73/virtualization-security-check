# -*- coding: utf-8 -*-
"""종합 현황 · 조치 계획 · 점검 기준 — 화면과 보고서가 같은 값을 쓰도록 한곳에서 계산한다."""
import datetime, os, re
import advisories as A, kisa, rest, scg8
P, F, N, R = 'pass', 'fail', 'na', 'review'
TITLE, VERSION = 'VMware 가상화 보안점검', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../VERSION')).read().strip()
COMP = {'esx':'ESX','vcenter':'vCenter','vm':'VM','nsx':'NSX','guest':'VMware Tools','vsan':'vSAN','operations':'VCF Operations','networks':'Operations for Networks','pnr':'복제 · 복구','automation':'VCF Automation','fleet':'VCF 통합 관리','sddc':'SDDC Manager','installer':'VCF Installer','vcf':'전체 환경'}
def comp(i): return COMP.get(re.split(r'-[89]\.', i['id'])[0], '자체 점검')
STAGE = [
 ('1단계', '보안 패치', '즉시', '실제 공격에 쓰인 취약점이 있는 제품부터 적용합니다. 제품마다 가장 높은 수정 버전 하나를 적용하면 이전 권고까지 함께 해결됩니다.'),
 ('2단계', '업무 영향이 적은 설정', '1~2주', '서비스를 멈추지 않고 바꿀 수 있고 되돌릴 수 있는 설정입니다.'),
 ('3단계', '확인이 필요한 설정', '1~2개월', '쓰는 곳을 먼저 확인하고, 1대에서 시험한 뒤 넓힙니다. 일부는 VM이나 호스트를 재시작해야 합니다.'),
 ('4단계', '구조 변경', '별도 계획', '하드웨어, 네트워크 설계, 운영 방식의 결정이 필요합니다.')]
def build(d, r):
    V, I = r['vuln'], r['items']; ids = lambda x: len({v['id'] for v in x})
    for i in I: i['comp'] = comp(i); i['no'] = i['id8'].split(', ')[0] if i.get('id8') and i['id'][:2] != 'RW' else i['id']
    pt = []; seen = {}
    for f, n, v, b, how in A.targets(d): seen.setdefault((f, v, b), []).append(n)
    for (f, v, b), names in seen.items():
        x = [q for q in V if q['comp'] == f and q['cur'] == v + (' (%d)' % b if b else '')]; bad = [q for q in x if q['status'] == F]; c = [i for i in I if i['comp'] == ('VCF Operations' if f == 'Operations for Logs' else f)]
        m = max(bad, key=lambda q: A.fixkey(f, q['fix'])) if bad else None; e = '.'.join(v.split('.')[:2])
        pt.append(dict(comp=f, ver=v + (' (%d)' % b if b else ''), n=len(names), names=names, fail=ids(bad), kev=ids([q for q in bad if q['kev']['on']]), ransom=ids([q for q in bad if q['kev']['ransom']]), review=ids([q for q in x if q['status'] == R]),
            fix=m['fix'] if m else '', end=rest.ENDLIFE.get(e, '') if f in ('ESX', 'vCenter') else '', sf=sum(i['status'] == F for i in c), sn=sum(i['status'] in (P, F) for i in c)))
    t = [q for q in V if q['comp'] == 'VMware Tools' and q['status'] == R]
    if t:
        m = max(t, key=lambda q: len(q['vms'])); c = [i for i in I if i['comp'] == 'VMware Tools']
        pt.append(dict(comp='VMware Tools', ver=m['cur'], n=len(m['vms']), names=m['vms'], fail=0, kev=0, ransom=0, review=ids(t), fix=max(t, key=lambda q: A.fixkey('', q['fix']))['fix'], end='', sf=sum(i['status'] == F for i in c), sn=sum(i['status'] in (P, F) for i in c)))
    od = ['vCenter', 'ESX', 'NSX', 'VCF Operations', 'Operations for Logs', 'Operations for Networks', 'Avi', 'SRM · Replication', 'VMware Tools']
    pt.sort(key=lambda p: od.index(p['comp']) if p['comp'] in od else 99)
    patch = sorted([p for p in pt if p['fail'] or (p['comp'] == 'VMware Tools' and p['review'])], key=lambda p: (-p['ransom'], -p['kev'], -p['fail']))
    onpath = [c['id'] for s in r['path'] for c in s['checks']]
    bad = [i for i in I if i['status'] == F and i['id'] not in ('esx-9.updates', 'vcenter-9.vami-updates')]
    key = lambda i: (onpath.index(i['id']) if i['id'] in onpath else 99, i['prio'] or 'P1')
    bad.sort(key=key)
    for i in bad: i['stage'] = {'자동': 2, '부분 자동': 3, '수동': 4}[i['tier']]
    top = [dict(kind='패치', t='%s 보안 패치' % p['comp'], v='미적용 권고 %d건, 이 가운데 실제 공격에 쓰인 것 %d건' % (p['fail'], p['kev']), to=p['fix'] + ' 이상', tab='vuln') for p in patch if p['kev']]
    top += [dict(kind='설정', t=i['title'], v=i['value'], to=i['why'], tab='items', id=i['id']) for i in bad if i['id'] in onpath][:10 - len(top)]
    cnt = {k: sum(i['status'] == k for i in I) for k in (P, F, R, N, 'ask', 'unread')}
    off = [i for i in I if i['origin'] == '공식']; b = [v for v in V if v['status'] == F]
    qs = [i['id'] for i in I if i.get('auto') or i['status'] in ('ask', 'unread', R)]
    areas = []
    for a in dict.fromkeys(i['area'] for i in I):
        x = [i for i in I if i['area'] == a]; areas.append(dict(area=a, n=len(x), **{k: sum(i['status'] == k for i in x) for k in cnt}))
    r['products'] = pt; kq = [k for k in r['kisa'] if k['open']]
    return dict(title=TITLE, ver=VERSION, products=pt, patch=patch, top=top, cnt=cnt, areas=areas, stage=[dict(no=a, t=t, when=w, d=x) for a, t, w, x in STAGE],
        vcnt=dict(fail=ids(b), kev=ids([v for v in b if v['kev']['on']]), ransom=ids([v for v in b if v['kev']['ransom']]), review=len({v['id'] for v in V if v['status'] == R} - {v['id'] for v in b}), total=len(r['advs']), pas=sum(a['s'] == P for a in r['advs']), na=sum(a['s'] == N for a in r['advs'])),
        open=sum(1 for i in I if i['status'] in ('ask', 'unread', R)) + sum(1 for c in r['checklist'] if c['s'] in ('ask', R)) + sum(1 for k in kq if k['s'] in (R, 'unread')), kcnt={k: sum(x['s'] == k for x in r['kisa']) for k in cnt}, asked=len(qs) + sum(1 for c in r['checklist'] if c['open']) + len(kq), official=len(off), own=len(I) - len(off), basis=basis(d, r))
def basis(d, r):
    pre9 = not d['version'].startswith('9'); b8 = r['base'] == '8.0'
    src = [
     *([('vSphere Security Configuration Guide 8', 'Broadcom', '공식 보안 통제 %d개 전부' % len(scg8.ROW), scg8.VER, scg8.URL)] if b8 else []),
     ('VCF Security Configuration Guide 9.1', 'Broadcom', '공식 보안 통제 %d개 전부' % r['scgtotal'], '9.1', 'https://github.com/vmware/vcf-security-and-compliance-guidelines'),
     ('VMware Security Advisory(VMSA)', 'Broadcom', '2020년 이후 발표된 권고 %d건' % len(r['advs']), r['vmsadate'] + ' 수집', 'https://www.broadcom.com/support/vmware-security-advisories'),
     ('Known Exploited Vulnerabilities Catalog', '미국 CISA', '실제 공격 · 랜섬웨어 악용 여부', r['kevdate'] + '판', 'https://www.cisa.gov/known-exploited-vulnerabilities-catalog'),
     ('vCenter Server 릴리스 노트', 'Broadcom', '패치 이름과 빌드 번호 대조', r['vmsadate'] + ' 수집', 'https://techdocs.broadcom.com/'),
     (kisa.SRC[0], kisa.SRC[1], '가상화 장비 HV-01~HV-25 전부', kisa.SRC[2], kisa.SRC[3]),
     ('VCF 보안위협 대응 전략 v1.0', '대응 전략 문서', '공격 시나리오 7단계, 자가 점검표 %d항목' % len(r['checklist']), 'v1.0', ''),
     ('자체 점검', '점검 도구', '공식 기준값이 없는 %d개(정기 백업, 방화벽 기본 규칙, 위협 흔적 등)' % sum(i['origin'] != '공식' for i in r['items']), VERSION, '')]
    lim = ['설정값과 버전을 읽어 판정했습니다. 모의 해킹이나 악성코드 검사는 하지 않았습니다.',
     '2020년 이전의 보안 권고는 넣지 않았습니다. 2020~2024년 권고 가운데 번호가 비어 있는 것은 Broadcom 목록에 없어 대조하지 못했습니다.',
     'VM 안의 운영체제와 업무 프로그램, 서버 · 스토리지 · 네트워크 장비의 취약점은 이 점검의 범위가 아닙니다.',
     '등록하지 않은 관리 제품(Operations, Avi 등)의 버전은 배포할 때 기록된 값을 읽은 것입니다. 이후 올렸다면 실제와 다를 수 있습니다.',
     '권고가 수정 버전 대신 문서로 안내하는 취약점은 자동으로 판정하지 않고 확인 필요로 표시했습니다.']
    old = (datetime.date.fromisoformat(d['at'][:10]) - datetime.date.fromisoformat(r['vmsadate'][:10])).days
    if old > 30: lim.insert(0, '보안 권고 자료가 점검일보다 %d일 오래되었습니다. 그 뒤에 나온 권고는 대조하지 못했으므로 Broadcom 공지를 따로 확인해야 합니다.' % old)
    lim.append('KISA 기준과 Broadcom 공식 기준의 권장값이 다른 항목이 있습니다. 두 결과를 합치지 않고 따로 표시했습니다.')
    if any(p['comp'] == 'Avi' for p in r['products']): lim.append('Avi Load Balancer는 공식 보안 구성 가이드에 통제가 없습니다. 보안 권고를 대조했고, Controller를 관리 제품으로 등록한 경우에는 자체 기준 6개(백업, 원격 로그, 시간 서버, API 기본 인증, 관리 화면 암호화, 계정 잠금)를 함께 판정했습니다.')
    if b8: lim.insert(1, 'vSphere 8.0 공식 기준으로 판정했습니다. 8.0 기준에 없고 9.1 기준에 새로 들어간 통제도 함께 점검하며, 이 버전에 없는 설정은 해당 없음으로 표시했습니다.'); lim.insert(2, 'NSX와 관리 제품은 버전에 관계없이 9.1 기준으로 판정했습니다.')
    elif pre9: lim.insert(1, '이 환경은 %s 버전이지만 최신 공식 기준인 9.1로 판정했습니다. 이 버전에 없는 설정은 해당 없음으로 표시했습니다.' % '.'.join(d['version'].split('.')[:2]))
    if any(i['status'] == 'unread' for i in r['items']): lim.append('이번에 읽지 못한 항목 %d개는 충족으로 세지 않고 미수집으로 표시했습니다.' % sum(i['status'] == 'unread' for i in r['items']))
    return dict(src=[dict(zip(('name', 'org', 'what', 'ver', 'url'), s)) for s in src], limits=lim,
     rule=[(F, '미충족', '읽은 값이 권장값과 다르거나 수정 버전보다 낮습니다.'), (R, '확인 필요', '값은 읽었지만 맞는지는 용도나 예외를 알아야 판단할 수 있습니다.'), (P, '충족', '읽은 값이 권장값과 같거나 더 안전합니다.'), ('ask', '고객 확인', '장비 밖의 절차이거나 화면에서만 볼 수 있어 담당자에게 물어야 합니다.'), (N, '해당 없음', '쓰지 않는 제품 · 기능이거나 이 버전에 없는 설정입니다.'), ('unread', '미수집', '이번 점검에서 값을 읽지 못했습니다.')])
