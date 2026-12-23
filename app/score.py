# -*- coding: utf-8 -*-
"""보안 점수와 영역별 준수율. 자동으로 판정한 항목(충족, 미충족)만 센다. 확인 필요, 고객 확인, 미수집, 해당 없음은 점수에 넣지 않는다.
점수 = 충족한 항목의 가중치 합 ÷ 판정한 항목의 가중치 합 × 100. 가중치는 중요도 P0 5, P1 3, P2 1.
금융위원회 「AI 시대 침해위협에 대응하기 위한 全금융권 보안체계 혁신방안」(2026. 11. 5.)의 취약점 점검 및 보완 주요내용(예시) 5개 구분에 점검 결과를 대응시킨다."""
import re
P, F = 'pass', 'fail'
W = {'P0': 5, 'P1': 3, 'P2': 1}; TARGET = 90
GRADE = [(90, 'A', '우수'), (80, 'B', '양호'), (60, 'C', '보통'), (40, 'D', '미흡'), (0, 'E', '취약')]
DOM = [      # 기호, 이름, 설명. 분류는 RULE의 순서대로 처음 맞는 것
 ('expose', '노출 최소화', '서비스, 관리 접속 경로, 방화벽'),
 ('l2', '네트워크 구간 보안', '가상 스위치, VLAN, 라우팅'),
 ('auth', '인증 · 권한', 'Lockdown Mode, 암호, 세션, 권한'),
 ('guest', 'VM에서 호스트로 가는 경로 통제', 'VM 설정, VMware Tools'),
 ('patch', '패치 · 무결성', '보안 권고, 지원 기간, Secure Boot'),
 ('log', '로깅 · 탐지', '원격 로그, 감사 기록, 시간 동기화'),
 ('crypto', '암호화 · 데이터 보호', 'TLS, 암호화, 키 관리, 백업')]
RULE = [
 ('crypto', r'^esx:ssh-fips'), ('expose', r':ssh|RW\.dfw|RW\.quarantine'),
 ('log', r'log|audit|[:-]time$|timezone|events|activity|action-history|idps|malicious|ghost|old-snapshot|clone-delete|forensic'),
 ('crypto', r'tls|cipher|fips|encrypt|ssl|key-provider|key-persistence|recovery-key|backup|certificate|checksum|rekey|traffic-protection'),
 ('patch', r'updates|upgrade|supported|secure-?boot|vib-|tpm|hardware-(boot|firmware|cpu|ports)|unsigned|efi-boot|entropy|virtual-hardware|secure-baseline|installer:|resilience|:drs$|vsan:(auto|force|operations-reserve|managed|object)|^@'),
 ('auth', r'lockdown|account|password|lockout|timeout|session|:ad-|admin|sso|bashshell|vpxuser|mfa|permissions|token|oidc|all-users|jit|credential|authentication|chap|basic-auth|identity|vidm|rhosts|host-based|vmrc-lock|limit-console'),
 ('l2', r'network|vds|bpdu|vgt|reverse-path|bgp|ospf|multicast|dhcp|ipv6|inactive-interfaces|routing|vmk-|nioc'),
 ('guest', r'^(vm|guest):|memeagerzero|page-sharing')]
RULE = [(k, re.compile(p)) for k, p in RULE]
FSC = [      # 번호, 구분, 혁신방안 원문의 주요 내용, 대응시킨 가상화 점검 영역, 영역 기호
 ('1', '노출 최소화', '불필요한 서비스 · 포트 · 관리자 페이지 및 내부망 연결 제거', '쓰지 않는 서비스와 관리 접속 경로, 방화벽 접근 제한, 가상 스위치 보안 정책, 관리망 분리', ('expose', 'l2')),
 ('2', '인증 · 권한', '로그인 우회, 타 이용자 정보 조회 여부, 중요 서비스 인증 강화(MFA 등)', 'Lockdown Mode, 암호와 계정 잠금 정책, 세션 시간 제한, 관리자 권한 부여', ('auth',)),
 ('3', '입력값 검증', '요청 값 조작을 통한 비정상 접근 · 명령 실행 차단', 'VM이 호스트로 보내는 비정상 요청과 데이터 통로 차단(VM 설정, VMware Tools)', ('guest',)),
 ('4', '보안 패치', '최신 보안패치 적용, 기술지원 종료 장비 식별 · 통제', '보안 권고 적용, 지원 기간, Secure Boot, 서명된 프로그램 실행', ('patch',)),
 ('5', '탐지 · 차단', '대량 조회 등 자동화 공격의 탐지 · 차단', '원격 로그 전송, 감사 기록, 시간 동기화, 위협 흔적 조사, 침입 탐지', ('log',)),
 ('추가', '데이터 보호', '혁신방안의 구분에는 없고 이 점검에서 함께 확인하는 영역', 'TLS 설정, 저장과 전송 암호화, 키 관리, 백업', ('crypto',))]
FSC_SRC = ('AI 시대 침해위협에 대응하기 위한 全금융권 보안체계 혁신방안', '금융위원회', '2026. 11. 5.', '취약점 점검 및 보완 주요내용(예시)', 'https://www.fsc.go.kr/no010101/88086')
def dom(i):
    k = re.sub(r'^(\w+)-[89]\.', r'\1:', i)
    return next((d for d, p in RULE if p.search(k)), 'expose')
def grade(s): return next((g, t) for m, g, t in GRADE if s >= m)
def calc(L):
    a = sum(W[x['prio']] for x in L); return round(100.0 * sum(W[x['prio']] for x in L if x['s'] == P) / a, 1) if a else None
def build(d, r):
    L = [dict(id=i['id'], t=i['title'], prio=i['prio'] if i['prio'] in W else 'P1', s=i['status'], dom=dom(i['id']), stage=i.get('stage', 3)) for i in r['items'] if i['status'] in (P, F) and i['id'] not in ('esx-9.updates', 'vcenter-9.vami-updates', 'esx-9.supported', 'vcenter-9.supported')]
    day = r['at'][:10]; eol, soon = [], []
    for p in r['products']:      # 제품마다 보안 권고 적용과 지원 기간을 최우선 항목으로 센다
        if p['comp'] == 'VMware Tools': continue
        L.append(dict(id='@adv:' + p['comp'], t='%s 보안 권고 적용' % p['comp'], prio='P0', s=F if p['fail'] else P, dom='patch', stage=1))
        if p['end']:
            over = p['end'] <= day; L.append(dict(id='@end:' + p['comp'], t='%s 지원 기간' % p['comp'], prio='P0', s=F if over else P, dom='patch', stage=4))
            if over: eol.append(dict(comp=p['comp'], ver=p['ver'], n=p['n'], end=p['end']))
            elif p['end'] <= '%04d%s' % (int(day[:4]) + 1, day[4:]): soon.append(dict(comp=p['comp'], ver=p['ver'], n=p['n'], end=p['end']))
    s = calc(L) or 0.0; g, gt = grade(s); pc = {k: dict(fail=sum(x['prio'] == k and x['s'] == F for x in L), n=sum(x['prio'] == k for x in L)) for k in W}
    D = []
    for k, t, what in DOM:
        x = [q for q in L if q['dom'] == k]; bad = sorted((q for q in x if q['s'] == F), key=lambda q: q['prio'])
        D.append(dict(k=k, t=t, what=what, n=len(x), fail=len(bad), p0=sum(q['prio'] == 'P0' for q in bad), score=calc(x), bad=[q['t'] for q in bad[:5]], ids=[q['id'] for q in bad if q['id'][0] != '@']))
    X = []
    for no, t, src, m, ks in FSC:
        x = [q for q in L if q['dom'] in ks]; X.append(dict(no=no, t=t, src=src, map=m, ks=list(ks), ids=[q['id'] for q in sorted((q for q in x if q['s'] == F), key=lambda q: q['prio']) if q['id'][0] != '@'], n=len(x), fail=sum(q['s'] == F for q in x), p0=sum(q['s'] == F and q['prio'] == 'P0' for q in x), score=calc(x)))
    proj = [dict(t='현재', s=s, g=g)]
    for n, t in ((1, '1단계 보안 패치 뒤'), (2, '2단계 설정 조치 뒤'), (3, '3단계 설정 조치 뒤')):
        v = calc([dict(q, s=P) if q['s'] == F and q['stage'] <= n else q for q in L]) or 0.0; proj.append(dict(t=t, s=v, g=grade(v)[0]))
    kc = r['kcnt']; kn = kc[P] + kc[F]
    return dict(score=s, grade=g, gt=gt, target=TARGET, gap=round(max(0, TARGET - s), 1), n=len(L), np=sum(x['s'] == P for x in L), pc=pc, dom=D, fsc=X, eol=eol, soon=soon, proj=proj,
        kisa=round(100.0 * kc[P] / kn, 1) if kn else None, out=sum(r['cnt'][k] for k in ('review', 'ask', 'unread')),
        fscsrc=dict(zip(('name', 'org', 'date', 'part', 'url'), FSC_SRC)))
