# -*- coding: utf-8 -*-
"""점검 기준 갱신 파일에 함께 올리는 변경 내용 문서를 만든다. 이전 판과 비교해 새 권고, 바뀐 권고, 악용 목록에 새로 오른 취약점을 적는다.
받는 사람이 이 문서를 읽고 갱신할지 판단한다. 이전 판이 없으면 전체 건수만 적는다."""
import hashlib
def _cves(v): return {c for a in v['adv'] for r in a['rows'] for c in r['cves']}
def _top(a): return max([r.get('cvss') or 0 for r in a['rows']] or [0])
def _prods(a, t): return ', '.join(t(p) for p in a['prods'] if not p.startswith('범위 밖'))
def diff(new, old):
    """new, old = dict(vmsa, kev). 돌려주는 값: 새 권고, 바뀐 권고, 악용 목록에 새로 오른 관련 취약점"""
    o = {a['id']: a for a in old['vmsa']['adv']} if old else {}
    add = [a for a in new['vmsa']['adv'] if a['id'] not in o] if old else []
    chg = [a for a in new['vmsa']['adv'] if a['id'] in o and (a['rows'] != o[a['id']]['rows'] or a['what'] != o[a['id']]['what'])]
    ours = _cves(new['vmsa']); was = {x['cveID'] for x in old['kev']['vulnerabilities']} if old else set()
    kev = [x for x in new['kev']['vulnerabilities'] if x['cveID'] in ours and x['cveID'] not in was] if old else []
    return add, chg, kev
def write(new, old, raw, name, t):
    """한글과 영문을 한 문서에 적는다. t = 영문 번역 함수"""
    add, chg, kev = diff(new, old); v, k = new['vmsa'], new['kev']; own = {c: a['id'] for a in v['adv'] for r in a['rows'] for c in r['cves']}
    def part(en):
        T = t if en else (lambda s: s); W = (lambda a, b: b) if en else (lambda a, b: a); o = []
        o += ['## ' + W('점검 기준 갱신 %s', 'Baseline update %s') % v['made'], '']
        o += ['| %s | %s |' % (W('항목', 'Item'), W('값', 'Value')), '|---|---|',
              '| %s | %s |' % (W('보안 권고 기준일', 'Advisory baseline date'), v['made']),
              '| %s | %d |' % (W('보안 권고 수', 'Security advisories'), v['n']),
              '| %s | %s |' % (W('CISA 악용 목록', 'CISA Known Exploited Vulnerabilities catalog'), k['catalogVersion']),
              '| %s | %s |' % (W('이전 판 기준일', 'Previous baseline date'), old['vmsa']['made'] if old else W('없음(첫 판)', 'None (first edition)')),
              '| %s | `%s` |' % (W('파일', 'File'), name), '| SHA-256 | `%s` |' % hashlib.sha256(raw).hexdigest(), '']
        if not old: o += [W('첫 판이므로 이전 판과 비교한 내용은 없습니다.', 'This is the first edition, so there is no comparison with an earlier one.'), '']
        else:
            o += ['### ' + W('새로 추가된 보안 권고 %d건', 'New security advisories: %d') % len(add), '']
            if add:
                o += ['| %s | %s | %s | %s | %s |' % (W('권고', 'Advisory'), W('발표일', 'Published'), W('대상 제품', 'Products'), W('내용', 'Summary'), W('최고 CVSS', 'Highest CVSS')), '|---|---|---|---|---|']
                o += ['| %s | %s | %s | %s | %s |' % (a['id'], a['date'], _prods(a, T), T(a['what']), _top(a) or '-') for a in sorted(add, key=lambda a: a['date'], reverse=True)]
            else: o += [W('없음', 'None')]
            o += ['', '### ' + W('내용이 바뀐 보안 권고 %d건', 'Revised security advisories: %d') % len(chg), '']
            o += ['| %s | %s | %s |' % (W('권고', 'Advisory'), W('대상 제품', 'Products'), W('내용', 'Summary')), '|---|---|---|'] + ['| %s | %s | %s |' % (a['id'], _prods(a, T), T(a['what'])) for a in chg] if chg else [W('없음', 'None')]
            if chg: o += ['', W('해당 버전이나 해결 버전 정보가 바뀐 권고입니다. 이미 조치한 환경도 다시 판정됩니다.', 'The affected or fixed versions of these advisories changed. Environments that were already patched are evaluated again.')]
            o += ['', '### ' + W('실제 공격에 쓰인 것으로 새로 확인된 취약점 %d건', 'Vulnerabilities newly confirmed as exploited: %d') % len(kev), '']
            if kev:
                o += ['| CVE | %s | %s | %s |' % (W('권고', 'Advisory'), W('목록 등재일', 'Added to catalog'), W('랜섬웨어 사용', 'Used in ransomware')), '|---|---|---|---|']
                o += ['| %s | %s | %s | %s |' % (x['cveID'], own[x['cveID']], x['dateAdded'], W('확인됨', 'Known') if x['knownRansomwareCampaignUse'] == 'Known' else W('확인 안 됨', 'Unknown')) for x in kev]
            else: o += [W('없음', 'None')]
            o += ['']
        o += ['### ' + W('적용 방법', 'How to apply'), '',
              W('1. 관리자 계정으로 로그인해 시스템 화면을 엽니다.', '1. Sign in as the administrator and open the System page.'),
              W('2. 점검 기준 갱신의 "갱신 파일 올리기"로 이 파일을 올립니다.', '2. Under Baseline update, select "Upload update file" and choose this file.'),
              W('3. 저장된 점검 결과가 새 기준으로 다시 판정됩니다. 필요하면 점검을 다시 실행합니다.', '3. Stored assessment results are evaluated again against the new baseline. Run the assessment again if needed.'), '',
              W('보안 설정 통제(Security Configuration Guide, KISA)는 이 파일에 들어 있지 않으며 제품 업그레이드로 바뀝니다.', 'Security configuration controls (Security Configuration Guide, KISA) are not part of this file; they change with a product upgrade.'), '']
        return o
    return '\n'.join(['# VMware Security Assessment Baseline ' + v['made'], ''] + part(True) + ['---', ''] + part(False))
