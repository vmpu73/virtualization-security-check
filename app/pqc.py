"""양자내성암호 전환 준비 현황. 읽어 온 TLS 설정과 인증서로만 만든다. 제품 사실은 공개 문서에 있는 것만 적는다"""
import mgmt
from advisories import tup
SRC = [('NIST IR 8547 Transition to Post-Quantum Cryptography Standards', 'https://csrc.nist.gov/pubs/ir/8547/final'), ('NIST FIPS 203 ML-KEM', 'https://csrc.nist.gov/pubs/fips/203/final'), ('NIST FIPS 204 ML-DSA', 'https://csrc.nist.gov/pubs/fips/204/final')]
WHY = '지금 가로챈 암호화 통신을 보관했다가 양자컴퓨터가 나온 뒤에 해독하는 공격이 있어, 오래 보호해야 하는 데이터는 양자컴퓨터가 나오기 전에 전환해야 합니다. NIST IR 8547은 RSA, ECDSA, ECDH 같은 기존 공개키 알고리즘을 2030년 뒤에는 사용 자제(deprecated), 2035년 뒤에는 사용 금지(disallowed)로 분류합니다.'
READY, PART, TODO, WAIT, NA = 'ready', 'part', 'todo', 'wait', 'na'
NAME = {READY: '적용', PART: '일부 적용', TODO: '조치 가능', WAIT: '제품 지원 대기', NA: '해당 없음'}
def build(d, r):
    o = []; t3 = lambda p: 'TLS_13' in (p or '') or p == 'NIST_2024_TLS_13_ONLY'
    def row(area, what, now, st, todo, n=0, rows=None, link=''): o.append(dict(area=area, what=what, now=now, st=st, stn=NAME[st], todo=todo, n=n, rows=rows or [], link=link))
    for m in mgmt.ok(d, 'avi'):
        tl = m['v'].get('tls')
        if not tl: continue
        SV = [q for q in tl['vs'] if q['ssl'] and q['on']]; pf = lambda q: tl['prof'].get(q['prof']) or {}; ok31 = tup(m['ver'].split('-')[0]) >= tup('31.2.1') if m.get('ver') else None
        pq = [q for q in SV if 'TLS 1.3' in (pf(q).get('ver') or []) and 'MLKEM' in (pf(q).get('curve') or '').upper()]
        row('외부 공개 서비스', 'Avi 가상 서비스의 키 교환 (%s)' % m['host'], '가상 서비스 %d개 중 %d개가 하이브리드 ML-KEM 키 교환 사용' % (len(SV), len(pq)) if SV else 'TLS를 쓰는 가상 서비스 없음', NA if not SV else READY if len(pq) == len(SV) else PART if pq else TODO if ok31 else WAIT,
            'SSL/TLS Profile에서 TLS 1.3을 켜고 EC Named Curve에 X25519MLKEM768:SecP256r1MLKEM768:X25519:P-256:P-384를 지정합니다. Avi Load Balancer 31.2.1 이상이 필요하며 FIPS 모드와 Intel QAT 환경에서는 지원하지 않습니다.' if ok31 is not False else 'Avi Load Balancer를 31.2.1 이상으로 올린 뒤 SSL/TLS Profile에 ML-KEM 그룹을 지정합니다.', len(SV) - len(pq), ['%s — %s' % (q['name'], pf(q).get('curve') or '기본값') for q in SV if q not in pq], 'i:RW.avi-pqc')
        used = {u for q in tl['vs'] for u in q['cert']}; cs = [c for c in tl['cert'] if c['id'] in used]; old = [c for c in cs if 'MLDSA' not in c['alg'].upper()]
        if cs: row('외부 공개 서비스', 'Avi 가상 서비스의 인증서 서명 (%s)' % m['host'], '사용 중인 인증서 %d개 중 %d개가 RSA 또는 ECDSA' % (len(cs), len(old)), READY if not old else TODO if ok31 else WAIT,
            'Avi Load Balancer 31.2.1 이상은 ML-DSA 인증서를 지원합니다. 공인 인증 기관의 ML-DSA 인증서 발급 여부와 접속하는 클라이언트의 지원 여부를 확인한 뒤, 내부 서비스부터 적용합니다.', len(old), ['%s — %s, 만료 %s' % (c['name'], c['alg'] or '알고리즘 확인 불가', c['end'] or '확인 불가') for c in old])
    p = ((d.get('rest') or {}).get('tls') or {}).get('profile')
    if p: row('관리 영역', 'vCenter의 TLS 프로파일', p, PART if p.startswith('NIST_2024') else TODO, 'TLS 프로파일을 NIST_2024 이상으로 올립니다. vSphere 9.0 이상에서는 NIST_2024_TLS_13_ONLY를 선택할 수 있습니다. vCenter와 ESX의 양자내성 키 교환은 공개 문서에 지원이 명시되어 있지 않아, 지금은 TLS 1.3 전환까지 준비합니다.', 0 if p.startswith('NIST_2024') else 1, [], 'i:vcenter-9.tls-ciphers')
    H = [h for h in d.get('hosts') or [] if h.get('tls')]
    if H:
        lo = [h for h in H if not str(h['tls']).startswith('NIST_2024')]
        row('하이퍼바이저', 'ESX의 TLS 프로파일', '호스트 %d대 중 %d대가 NIST_2024 미만' % (len(H), len(lo)), TODO if lo else PART, 'TLS 프로파일을 NIST_2024 이상으로 올립니다. 프로파일을 바꾸면 호스트 재부팅이 필요하므로 정기 점검 시간에 클러스터 단위로 적용합니다. 양자내성 키 교환은 제품 지원 뒤에 적용합니다.', len(lo), ['%s — %s' % (h['name'], h['tls']) for h in lo][:200], 'i:esx-9.tls-ciphers')
    row('내부 통신 검사', 'vDefend Gateway Firewall의 TLS Inspection', '9.1.1부터 X25519MLKEM768 키 교환을 쓰는 통신의 검사를 지원', NA, '공개 서비스에 하이브리드 키 교환을 적용한 뒤에도 TLS Inspection을 유지하려면 NSX 9.1.1 이상이 필요합니다.')
    todo = [x for x in o if x['st'] in (TODO, PART)]
    return dict(rows=o, why=WHY, src=SRC, cnt={k: sum(x['st'] == k for x in o) for k in NAME}, todo=len(todo),
        steps=[('1. 현황 파악', '어느 서비스가 어떤 TLS 버전, 키 교환 그룹, 인증서 알고리즘을 쓰는지 목록으로 만듭니다. 이 화면의 표가 그 목록입니다.'), ('2. TLS 1.3 전환', '하이브리드 키 교환은 TLS 1.3에서만 동작합니다. 옛 TLS 버전을 쓰는 클라이언트를 먼저 정리합니다.'), ('3. 하이브리드 키 교환 적용', '기존 방식과 ML-KEM을 함께 쓰는 그룹을 지정합니다. ML-KEM을 지원하지 않는 클라이언트는 기존 방식으로 접속하므로 서비스가 끊기지 않습니다.'), ('4. 인증서 전환', '인증 기관과 클라이언트의 지원 범위를 확인하면서 ML-DSA 인증서로 바꿉니다. 키 교환보다 뒤에 진행합니다.')])
