"""문서 그림을 만든다. 결과는 docs/img/. 사용: python tools/figs.py"""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from figkit import *
OUT = os.path.join(H, '../docs/img'); BLU, GRN, ORG, GRY = '#1B4F82', '#2F7A5C', '#B5651D', '#8A99A8'
def lines(c, x, y, rs, w, fs=16, gap=30):
    for t in rs: b = t[0] == '*'; c.text(x, y, t.lstrip('*'), fs, 700 if b else 400, INK if b else '#2B4A66', maxw=w); y += gap
def arch():
    c = new(1600, 860)
    c.zone(20, 20, 330, 820, 'ext', '점검 담당자', '관리망의 PC', 'user')
    c.card(40, 130, 290, 300, '웹 브라우저', 'HTTPS'); lines(c, 56, 205, ['*환경 등록과 점검 실행', '결과 확인', '고객 확인 항목 답변', '*보고서 다운로드', '장비 암호는 점검할 때만 입력'], 262, gap=42)
    c.card(40, 520, 290, 250, '전달 파일'); lines(c, 56, 595, ['*PDF 보고서', '의사 결정자와 담당자용', '*조치 목록 Excel', '담당자, 목표일, 진행 상태 기록'], 262, gap=42)
    c.zone(480, 20, 560, 820, 'main', '보안점검 어플라이언스', 'OVA 1개. 인터넷 연결 없이 동작', 'shield')
    c.num(510, 150, 1); c.card(530, 130, 490, 130, '수집', '읽기 전용', hl=True); lines(c, 548, 205, ['*설정값과 버전만 읽음', '인증서 지문이 다르면 암호를 보내지 않고 중지'], 460)
    c.num(510, 310, 2); c.card(530, 290, 490, 160, '판정'); lines(c, 548, 365, ['*보안 권고 141건, 보안 통제 279개', 'KISA 가상화 장비 25개, 자체 점검 14개', '실제 악용 목록(미국 CISA)'], 460)
    c.num(510, 500, 3); c.card(530, 480, 490, 130, '결과와 보고서'); lines(c, 548, 555, ['*현황, 조치 계획, 점검 이력 비교', 'PDF 보고서와 Excel 생성'], 460)
    c.num(510, 660, 4); c.card(530, 640, 490, 130, '저장'); lines(c, 548, 715, ['*점검 결과, 고객 답변, 감사 기록', '장비 암호는 저장하지 않음'], 460)
    c.text(530, 812, '환경을 삭제하면 저장한 결과도 함께 삭제', 15.5, 400, SUB)
    c.zone(1180, 20, 400, 820, 'store', '점검 대상', '설정을 변경하지 않음', 'srv')
    c.card(1200, 130, 360, 180, 'vCenter Server'); lines(c, 1216, 205, ['*권한, 이벤트, 클러스터, 네트워크', 'VM 설정과 스냅샷', '로그인 정책'], 332)
    c.card(1200, 380, 360, 190, 'ESX 호스트', 'vCenter를 거쳐 조회'); lines(c, 1216, 455, ['*보안 설정, 서비스, 방화벽', '설치 패키지, 로그, 하드웨어'], 332); c.host(1216, 520, 6)
    c.card(1200, 610, 360, 185, 'NSX와 관리 제품', '선택'); lines(c, 1216, 685, ['*NSX Manager, SDDC Manager', '*VCF Operations, Logs, Networks', '*vSphere Replication, SRM', 'Logs는 TCP 9543 사용'], 332, gap=28)
    c.pill(415, 170, 'TCP 443', BLU); c.path('M 334 205 L 476 205', BLU, w=2.4)
    c.pill(415, 545, '파일', GRN); c.path('M 526 580 L 334 580', GRN, w=2.4)
    c.pill(1110, 170, 'TCP 443', BLU); c.path('M 1024 205 L 1196 205', BLU, w=2.4)
    c.pill(1110, 250, 'TCP 636', ORG); c.path('M 1024 222 C 1060 222 1060 285 1090 285 L 1196 285', ORG, dash=True)
    c.path('M 1380 312 L 1380 376', GRY, w=2)
    c.pill(1118, 735, 'TCP 443', BLU); c.path('M 1024 245 C 1070 245 1052 700 1090 700 L 1196 700', BLU, w=2.4)
    c.text(1200, 822, '점선: 로그인 정책을 읽을 때만 사용', 15.5, 400, SUB); return c
def flow():
    c = new(1600, 760); S = [('환경 등록', 'env', ['*장비 주소와 계정 이름 입력', 'VCF는 SDDC Manager만 입력', '암호는 묻지 않음']), ('인증서 확인', 'shield', ['*SHA-256 지문 대조', '장비 관리자가 제공한 값과', '같은지 확인']), ('점검 실행', 'play', ['*암호 입력 후 시작', '설정과 버전을 읽음', '진행 단계 표시, 중지 가능']), ('고객 확인', 'ask', ['*담당자와 답변 선택', '장비에서 읽을 수 없는 항목', '예외 사유 기록']), ('보고서', 'doc', ['*PDF와 Excel 생성', '답변이 남으면 중간본,', '모두 끝나면 최종본']), ('조치', 'plan', ['*4단계 계획에 따라 진행', '패치를 가장 먼저 적용', '명령은 담당자가 직접 실행'])]
    c.zone(20, 20, 1560, 330, 'main', '점검', '설정을 읽기만 하는 단계', 'find'); c.zone(20, 410, 1560, 330, 'ok' if 'ok' in ZONE else 'store', '확인과 조치', '담당자가 결정하고 실행하는 단계', 'plan')
    for i, (t, n, r) in enumerate(S):
        y, x = (110, 60) if i < 3 else (500, 60); x += (i % 3) * 510; c.num(x + 2, y + 20, i + 1); c.card(x + 24, y, 420, 210, t); c.icon(n, x + 404, y + 8, 26); lines(c, x + 42, y + 80, r, 385, 17, 38)
        if i % 3 < 2: c.path(f'M {x+448} {y+105} L {x+528} {y+105}', BLU, w=2.6)
    c.path('M 1290 324 L 1290 380 L 290 380 L 290 496', BLU, w=2.6)
    c.path('M 1534 605 L 1562 605 L 1562 215 L 1532 215', GRN, dash=True, w=2.4); c.pill(1470, 380, '조치 후 재점검', GRN); return c
def judge():
    c = new(1600, 860)
    c.zone(20, 20, 420, 820, 'store', '환경에서 읽은 값', '장비마다 하나씩 조회', 'srv')
    for i, (t, r) in enumerate([('제품 버전과 빌드', ['*vCenter 8.0.3 (24022515)', 'ESX, NSX, 관리 제품, VMware Tools']), ('보안 설정', ['*Lockdown Mode: 꺼짐', '계정, 서비스, 방화벽, 로그, VM 설정']), ('작업 흔적', ['*목록에 없는 실행 VM', '오래된 스냅샷, 복제 후 삭제 기록']), ('담당자 답변', ['*장비 밖의 절차', '콘솔 분리, 백업 분리, 복구 훈련'])]): c.card(40, 110 + i * 180, 380, 150, t); lines(c, 56, 187 + i * 180, r, 350, gap=34)
    c.zone(560, 20, 480, 820, 'main', '점검 기준', '공개된 원문과 같은 판으로 비교', 'book')
    for i, (t, q, r) in enumerate([('보안 권고(VMSA)', '141건', ['*수정 버전보다 낮으면 미적용', '실제 악용 여부는 미국 CISA 목록']), ('공식 보안 통제', '279개', ['*권장값과 다르면 미충족', '8.x 279개, 9.x 260개 적용']), ('자체 점검', '14개', ['*공식 기준값이 없는 항목', '침해 흔적, 백업, 방화벽, VCF']), ('국내 기준(KISA)', '25개', ['*양호 기준과 비교', '공식 기준과 합치지 않고 따로 판정'])]): c.card(580, 110 + i * 180, 440, 150, t, q, hl=i == 0); lines(c, 596, 187 + i * 180, r, 410, gap=34)
    c.zone(1160, 20, 420, 820, 'main', '결과', '충족으로 단정할 수 없으면 구분하여 표시', 'ok')
    for i, (t, r, k) in enumerate([('미적용 · 미충족', '조치 계획에 포함', 'no'), ('확인 필요', '용도나 예외를 확인한 뒤 판정', 'ex'), ('고객 확인', '담당자 답변으로 판정', 'q'), ('충족', '권장값과 같거나 더 안전', 'ok'), ('해당 없음', '없는 제품이거나 버전에 없는 설정', 'dash'), ('미수집', '권한이나 접속 문제로 읽지 못함', 'q')]): c.card(1180, 110 + i * 120, 380, 100, t); c.icon(k, 1522, 118 + i * 120, 24); lines(c, 1196, 187 + i * 120 - 5, [r], 350)
    for i in range(4): c.path(f'M 424 {185+i*180} L 576 {185+i*180}', BLU, w=2.4)
    c.path('M 1044 430 L 1156 430', BLU, w=3); return c
def scope():
    import collections, json; sys.path[:0] = [H + '/../app', H + '/../vendor']; import rules
    r = rules.evaluate(json.load(open(H + '/../demo/demo.json', encoding='utf-8'))); N = collections.Counter(i['comp'] for i in r['items'] if i['origin'] == '공식'); A = collections.Counter(p for a in r['advs'] for p in a['prods']); g = lambda n, v: '통제 %s · 권고 %s' % ('%d개' % n if n else '없음', '%d건' % v if v else '없음')
    c = new(1600, 900); W = 370
    def row(y, h, kind, t, s, ic, cs):
        c.zone(20, y, 1560, h, kind, t, s, ic)
        for i, (n, q, rs) in enumerate(cs): c.card(40 + i * (W + 13.3), y + 84, W, h - 104, n); c.text(56 + i * (W + 13.3), y + 148, q, 16, 700, BLU, maxw=W - 30); lines(c, 56 + i * (W + 13.3), y + 178, rs, W - 30, 15.5, 27)
    row(20, 260, 'ext', 'VCF 관리 제품', '등록하면 버전과 설정을 직접 조회, 읽을 수 없는 항목은 고객 확인', 'gear', [('VCF Operations · Logs · Networks', g(N['VCF Operations'] + N['Operations for Networks'], A['VCF Operations'] + A['Operations for Logs'] + A['Operations for Networks']), ['계정, 로그 보관, 인증서']), ('SDDC Manager · Automation', g(N['SDDC Manager'] + N['VCF Automation'] + N['VCF 통합 관리'] + N['VCF Installer'], A['SDDC Manager'] + A['Automation']), ['통합 관리, 설치 도구 포함']), ('복제 · 복구', g(N['복제 · 복구'], A['SRM · Replication']), ['Live Recovery, Replication']), ('Avi Load Balancer', g(0, A['Avi']), ['공식 통제가 없어 권고만 대조'])])
    row(310, 260, 'main', '가상화 관리와 네트워크', '설정값을 직접 읽어 판정', 'env', [('vCenter Server', g(N['vCenter'], A['vCenter']), ['접근 제한, 암호 정책, 권한', '네트워크, 백업, 원격 로그']), ('NSX', g(N['NSX'], A['NSX']), ['분산 방화벽, 침입 탐지', 'BGP 인증, 계정, 백업']), ('vSAN', g(N['vSAN'], 0), ['암호화, 파일 서비스', '구성한 환경에만 적용']), ('공통', g(N['전체 환경'], 0), ['지원 버전, 관리망 분리', '운영 절차'])])
    row(600, 280, 'store', '호스트와 가상 머신', '호스트와 VM마다 하나씩 판정', 'srv', [('ESX', g(N['ESX'], A['ESX']), ['Lockdown Mode, SSH, 방화벽', '무단 실행 차단, 감사 기록', 'Secure Boot, TPM']), ('가상 머신', g(N['VM'], 0), ['Secure Boot, vTPM, vMotion 암호화', '불필요한 장치, 콘솔 제한']), ('VMware Tools', g(N['VMware Tools'], A['VMware Tools']), ['VM별 버전 대조', '설정은 고객 확인']), ('침해 흔적과 확산 차단', '자체 점검 14개', ['숨은 VM, 스냅샷, 복제 기록', '격리 정책, VCF 인증서와 백업'])])
    return c
if __name__ == '__main__':
    from PIL import Image
    for f in (arch, flow, judge, scope):
        p = render(f(), 'fig-' + f.__name__, OUT); im = Image.open(p).convert('RGB'); im.resize((2000, im.height * 2000 // im.width), Image.LANCZOS).save(p, optimize=True); print(p)
        for e in ('svg', 'html'): os.remove(p[:-3] + e)
