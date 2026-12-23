# -*- coding: utf-8 -*-
"""보안 강화 제안의 그림. 점검 결과(기능별 적용 상태)를 받아 SVG로 그린다. 화면과 PDF 보고서가 같은 그림을 쓴다.
글은 한국어 원문으로 쓰고, 번역기(T)를 받으면 영문으로 바꿔 글자 폭을 다시 잰 뒤 배치한다.
그림에서 글자가 칸을 넘치면 bad에 남긴다(tests/figs.py가 검사). 고객 화면에서는 멈추지 않고 글자를 조금 줄여 그린다."""
import html, math
FONT = "'Clarity City','Pretendard','Malgun Gothic','Apple SD Gothic Neo','NanumGothic','Noto Sans CJK KR',sans-serif"
INK, SUB, MUT, LINE, NAVY, BAND, ORG = '#1d2a35', '#52616e', '#7b8794', '#b9c3cc', '#1B3A5C', '#F3F5F7', '#D9822B'
# 적용 상태: (이름, 선, 바탕, 글자)
ST = {'on': ('사용 중', '#2F7A5C', '#2F7A5C', '#fff'), 'part': ('일부 사용', '#2F7A5C', '#E2F1EA', '#1f5c43'), 'ready': ('바로 사용 가능', '#1B6EA8', '#fff', '#1B6EA8'),
      'prep': ('준비 필요', '#B26A00', '#FDF0D5', '#7a4f00'), 'lic': ('별도 라이선스', '#6C4B94', '#F1ECF7', '#553a78'), 'unk': ('확인 필요', '#7b8794', '#fff', '#52616e'), 'na': ('해당 없음', '#b9c3cc', '#EDF0F2', '#7b8794')}
ORDER = ['on', 'part', 'ready', 'prep', 'lic', 'unk', 'na']
esc = lambda s: html.escape(str(s), quote=True)
def tw(s, fs, fw=400):
    w = 0
    for ch in str(s):
        o = ord(ch)
        if o > 0x2E80: w += 1.0
        elif ch == ' ': w += .3
        elif ch in '.,:;|!\'()[]/-·ilItfjr': w += .36
        elif ch in 'mwMW@%': w += .9
        elif ch.isupper() or ch.isdigit(): w += .66
        else: w += .56
    return w * fs * (1.05 if fw >= 600 else 1.0)
class Cv:
    def __init__(s, W, T=None): s.W, s.H, s.o, s.bad, s.T = W, 0, [], [], T
    def L(s, t): return s.T(t) if s.T and isinstance(t, str) else t
    def add(s, t, y=0): s.o.append(t); s.H = max(s.H, y)
    def rect(s, x, y, w, h, fill='#fff', stroke=LINE, sw=1.2, rx=3, dash=None, op=None):
        sh = ' filter="url(#fsh)"' if str(fill).lower() in ('#fff', '#ffffff') and not dash and not op and w >= 90 and h >= 30 and stroke not in ('none', None) else ''      # 흰 카드에는 옅은 그림자
        s.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%s" fill="%s" stroke="%s" stroke-width="%s"%s%s%s/>' % (x, y, w, h, rx, fill, stroke, sw, ' stroke-dasharray="%s"' % dash if dash else '', ' opacity="%s"' % op if op else '', sh), y + h)
    def line(s, x1, y1, x2, y2, c=MUT, w=1.4, dash=None):
        s.add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s"%s stroke-linecap="round"/>' % (x1, y1, x2, y2, c, w, ' stroke-dasharray="%s"' % dash if dash else ''), max(y1, y2))
    def circle(s, cx, cy, r, fill='#fff', stroke=LINE, sw=1.2, dash=None):
        s.add('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%s"%s/>' % (cx, cy, r, fill, stroke, sw, ' stroke-dasharray="%s"' % dash if dash else ''), cy + r)
    def path(s, d, fill='none', stroke=MUT, sw=1.4, dash=None, join='round'):
        s.add('<path d="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="%s" stroke-linecap="round"%s/>' % (d, fill, stroke, sw, join, ' stroke-dasharray="%s"' % dash if dash else ''))
    def text(s, x, y, t, fs=16, fw=400, fill=INK, anchor='start', maxw=None, tr=True, it=False):
        t = s.L(t) if tr else t
        if maxw:
            w = tw(t, fs, fw)
            if w > maxw:
                k = max(.86, maxw / w); fs = round(fs * k, 1)
                if tw(t, fs, fw) > maxw + 1: s.bad.append('넘침 %d>%d: %s' % (tw(t, fs, fw), maxw, t))
        s.add('<text x="%.1f" y="%.1f" font-size="%s" font-weight="%s" fill="%s" text-anchor="%s"%s>%s</text>' % (x, y, fs, fw, fill, anchor, ' font-style="italic"' if it else '', esc(t)), y + 4)
    def wrap(s, t, fs, maxw, fw=400, tr=True):
        t = s.L(t) if tr else t; out, cur = [], ''
        for w in str(t).split(' '):
            n = (cur + ' ' + w).strip()
            if cur and tw(n, fs, fw) > maxw: out.append(cur); cur = w
            else: cur = n
        if cur: out.append(cur)
        return out
    def para(s, x, y, t, fs=15, maxw=200, fw=400, fill=SUB, lh=1.42, anchor='start', maxl=None, tr=True):
        """여러 줄 글. 첫 줄의 기준선 y에서 시작하고 마지막 줄 다음 기준선을 돌려준다"""
        L = s.wrap(t, fs, maxw, fw, tr)
        if maxl and len(L) > maxl: s.bad.append('줄 넘침 %d>%d: %s' % (len(L), maxl, t))
        for i, q in enumerate(L): s.text(x, y + i * fs * lh, q, fs, fw, fill, anchor, maxw=maxw, tr=False)
        return y + len(L) * fs * lh
    def arrow(s, pts, c=MUT, w=1.6, dash=None, head=True, chev=False):
        d = 'M' + ' L'.join('%.1f %.1f' % p for p in pts); s.path(d, stroke=c, sw=w, dash=dash)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]; a = math.atan2(y2 - y1, x2 - x1); h = 5.5 + w * 2
        if head: s.add('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f Z" fill="%s"/>' % (x2, y2, x2 - h * math.cos(a - .42), y2 - h * math.sin(a - .42), x2 - h * math.cos(a + .42), y2 - h * math.sin(a + .42), c))
        if chev:
            for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                n = int(math.hypot(bx - ax, by - ay) // 150)
                for i in range(1, n + 1):
                    k = i / (n + 1); mx, my = ax + (bx - ax) * k, ay + (by - ay) * k; g = math.atan2(by - ay, bx - ax)
                    s.path('M%.1f %.1f L%.1f %.1f L%.1f %.1f' % (mx - 5 * math.cos(g - .6), my - 5 * math.sin(g - .6), mx, my, mx - 5 * math.cos(g + .6), my - 5 * math.sin(g + .6)), stroke=c, sw=w)
    # 부품
    def band(s, y, h, label, x0=0, lw=92):
        s.rect(x0, y, s.W - x0, h, BAND, 'none', 0, 0); s.rect(x0, y, lw, h, '#E7EBEF', 'none', 0, 0)
        L = s.wrap(label, 14.5, lw - 14, 700); yy = y + h / 2 - (len(L) - 1) * 10 + 5
        for i, q in enumerate(L): s.text(x0 + lw / 2, yy + i * 20, q, 14.5, 700, NAVY, 'middle', maxw=lw - 8, tr=False)
    def router(s, cx, cy, r, c=NAVY):
        sw = .086 * r; s.circle(cx, cy, r - sw / 2, '#fff', c, round(sw, 2))
        for (dx, dy), (t, h, tip) in (((-1, 0), (.76, .385, .16)), ((1, 0), (.76, .385, .16)), ((0, -1), (.18, .57, .77)), ((0, 1), (.18, .57, .77))):
            nx, ny = -dy, dx; P = lambda d, q: '%.1f %.1f' % (cx + dx * d * r + nx * q * r, cy + dy * d * r + ny * q * r)
            s.add('<path d="M%s Z" fill="%s"/>' % (' L'.join([P(t, .105), P(h, .105), P(h, .22), P(tip, 0), P(h, -.22), P(h, -.105), P(t, -.105)]), c))
    def brick(s, x, y, w, h, c='#B5362E'):
        """방화벽: 벽돌 3줄"""
        s.rect(x, y, w, h, '#fff', c, 1.3, 1); r = h / 3
        for i in (1, 2): s.line(x, y + r * i, x + w, y + r * i, c, 1.1)
        for i, xs in enumerate(((.5,), (.25, .75), (.5,))):
            for k in xs: s.line(x + w * k, y + r * i, x + w * k, y + r * (i + 1), c, 1.1)
    def host(s, x, y, w, h=26, c=NAVY):
        """ESX 호스트: 세로줄 4개와 점"""
        s.rect(x, y, w, h, '#fff', c, 2, 2); bx = x + w * .12
        for i in range(4): s.rect(bx + i * 6.5, y + h * .28, 3.2, h * .44, c, 'none', 0, 0)
        s.circle(x + w - w * .14, y + h / 2, 2.6, c, 'none', 0)
    def vm(s, x, y, w, h, label, c=NAVY, dash=None, fill='#fff', tr=True):
        s.rect(x, y, w, h, fill, c, 1.5, 2, dash); s.text(x + w / 2, y + h / 2 + 5, label, 14, 600, c if c != NAVY else INK, 'middle', maxw=w - 6, tr=tr)
    def cloud(s, cx, cy, w, label=None, c='#7b8794'):
        k = w / 100.0; x, y = cx - 50 * k, cy - 24 * k; P = lambda px, py: '%.1f %.1f' % (x + px * k, y + py * k); A = lambda r, px, py: 'A%.1f %.1f 0 0 1 %s' % (r * k, r * k, P(px, py))
        s.path('M%s %s %s %s %s Z' % (P(24, 44), A(13.5, 22, 17), A(17, 54, 11), A(14, 80, 19), A(12.6, 78, 44)), '#fff', c, 1.5)
        if label: s.text(cx, cy + 11 * k, label, 14, 600, SUB, 'middle', maxw=w * .78)
    def cyl(s, x, y, w, h, c=NAVY, fill='#fff'):
        e = min(8, h * .18); s.path('M%.1f %.1f v%.1f a%.1f %.1f 0 0 0 %.1f 0 v-%.1f' % (x, y + e, h - 2 * e, w / 2, e, w, h - 2 * e), fill, c, 1.5)
        s.add('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" stroke="%s" stroke-width="1.5"/>' % (x + w / 2, y + e, w / 2, e, fill, c), y + h)
    def lock(s, cx, cy, z=16, c=NAVY, fill='#fff'):
        s.path('M%.1f %.1f v%.1f a%.1f %.1f 0 0 1 %.1f 0 v%.1f' % (cx - z * .28, cy - z * .05, -z * .22, z * .28, z * .28, z * .56, z * .22), 'none', c, 1.6)
        s.rect(cx - z * .42, cy - z * .05, z * .84, z * .58, fill, c, 1.6, 2); s.circle(cx, cy + z * .22, z * .08, c, 'none', 0)
    def person(s, cx, cy, z=18, c=NAVY):
        s.circle(cx, cy - z * .28, z * .22, '#fff', c, 1.6); s.path('M%.1f %.1f a%.1f %.1f 0 0 1 %.1f 0' % (cx - z * .42, cy + z * .42, z * .42, z * .42, z * .84), '#fff', c, 1.6)
    def shield(s, cx, cy, z=18, c=NAVY, fill='#fff'):
        s.path('M%.1f %.1f l%.1f %.1f v%.1f c0 %.1f %.1f %.1f %.1f %.1f c%.1f %.1f %.1f %.1f %.1f %.1f v%.1f Z' % (cx, cy - z * .5, z * .42, z * .16, z * .3, z * .3, -z * .2, z * .46, -z * .42, z * .54, -z * .22, -z * .08, -z * .42, -z * .24, -z * .42, -z * .54, -z * .3), fill, c, 1.6)
    def hexa(s, cx, cy, r, c='#1B6EA8', fill='#fff'):
        s.path('M' + ' L'.join('%.1f %.1f' % (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(0, 360, 60)) + ' Z', fill, c, 1.6)
    def num(s, cx, cy, n, st, r=12.5):
        """번호 표식. 색과 테두리 모양이 적용 상태를 나타낸다"""
        _, bd, bg, fg = ST[st]; s.circle(cx, cy, r + 2, '#fff', 'none', 0); s.circle(cx, cy, r, bg, bd, 2, '3 2.4' if st in ('unk', 'na') else None)
        s.add('<text x="%.1f" y="%.1f" font-size="%s" font-weight="800" fill="%s" text-anchor="middle">%s</text>' % (cx, cy + r * .4, round(r * 1.12, 1), fg, n))
    def pill(s, x, y, t, st, fs=13.5, w=None):
        _, bd, bg, fg = ST[st]; t = s.L(t); w = w or tw(t, fs, 700) + 18; s.rect(x, y, w, fs + 10, bg, bd, 1.2, 2, '3 2.4' if st in ('unk', 'na') else None)
        s.text(x + w / 2, y + fs + 2.5, t, fs, 700, fg, 'middle', tr=False); return w
    def tagl(s, x, y, t, c=SUB, fs=13.5, bg='#fff', anchor='middle', bd=None):
        """선 위에 얹는 흰 바탕 꼬리표"""
        t = s.L(t); w = tw(t, fs, 600) + 14; x0 = x - w / 2 if anchor == 'middle' else x
        s.rect(x0, y - fs * .5 - 5, w, fs + 10, bg, bd or c, 1, 9); s.text(x0 + w / 2, y + fs * .36, t, fs, 600, c, 'middle', tr=False); return w
    def legend(s, x, y, sts, fs=13.5, gap=18):
        for k in sts:
            s.num(x + 9, y, '', k, 7.5); x += 22; t = s.L(ST[k][0]); s.text(x, y + 4.5, t, fs, 500, SUB, tr=False); x += tw(t, fs) + gap
        if x - gap > s.W: s.bad.append('범례 넘침 %d' % x)
        return x
    def svg(s, pad=6):
        h = math.ceil(s.H + pad)
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="%s" class="fig"><defs><filter id="fsh" x="-5%%" y="-10%%" width="110%%" height="130%%"><feDropShadow dx="0" dy="1.2" stdDeviation="1.6" flood-color="#1B3A5C" flood-opacity=".13"/></filter></defs>%s</svg>' % (s.W, h, s.W, h, FONT, ''.join(s.o))
GRN, RED, BLU, AMB = '#2F7A5C', '#B5362E', '#1B6EA8', '#B26A00'
def card(c, x, y, w, h, title, sub=None, hl=False):
    c.rect(x, y, w, h, '#fff', '#7F9AB5' if hl else LINE, 1.3, 3)
    if hl: c.rect(x, y, w, 30, NAVY, NAVY, 0, 3); c.rect(x, y + 20, w, 10, NAVY, 'none', 0, 0)
    c.text(x + 12, y + 21, title, 15.5, 700, '#fff' if hl else INK, maxw=w - 20)
    if sub: c.text(x + 12, y + (51 if hl else 41), sub, 13.5, 400, SUB, maxw=w - 20)
def lateral(S, T=None):
    """C. 내부 확산 차단: NSX 구성 위에 vDefend 기능의 위치와 적용 상태"""
    c = Cv(1000, T); g = lambda k: S.get(k, 'unk')
    c.band(8, 62, '외부'); c.band(74, 136, 'NSX Edge'); c.band(214, 256, 'ESX 호스트')
    c.cloud(330, 39, 104, '외부 네트워크'); c.line(330, 60, 330, 90); c.line(330, 134, 330, 158); c.router(330, 112, 22); c.router(330, 178, 20)
    c.text(362, 117, 'Tier-0 Gateway', 15, 700, tr=False); c.text(300, 183, 'Tier-1 Gateway', 15, 700, anchor='end', tr=False)
    c.brick(262, 100, 38, 24); c.text(254, 117, 'Gateway Firewall', 14.5, 600, anchor='end', tr=False); c.num(118, 112, 1, g('c1'))
    # 구역과 세그먼트
    c.line(330, 198, 330, 230); c.line(249, 230, 633, 230)
    Z = [(106, 286, '운영', [(160, 'Web'), (249, 'App'), (338, 'DB')], NAVY), (404, 162, '개발', [(446, 'Dev'), (524, 'Test')], NAVY), (578, 110, '격리', [(633, '감염 VM')], AMB)]
    for x, w, t, V, col in Z:
        c.rect(x, 244, w, 162, '#fff', col if col == AMB else '#8A99A8', 1.3, 3, '5 4'); c.text(x + 10, 264, t, 14.5, 700, col if col == AMB else NAVY, maxw=w - 44)
        mx = x + w / 2; c.line(mx, 230, mx, 288); c.line(x + 14, 288, x + w - 14, 288, NAVY, 2.2)
        for vx, n in V:
            c.line(vx, 288, vx, 302); c.brick(vx - 17, 302, 34, 18); c.line(vx, 320, vx, 328)
            c.vm(vx - 36, 328, 72, 30, n, col, '4 3' if col == AMB else None, '#FDF7EA' if col == AMB else '#fff', tr=col == AMB)
    for a, b in ((160, 249), (249, 338)): c.arrow([(a, 358), (a, 372), (b - 8, 372), (b - 8, 360)], GRN, 1.6)
    c.text(249, 392, '필요한 통신만 허용', 13.5, 600, GRN, 'middle', maxw=250)
    c.arrow([(410, 343), (378, 343)], RED, 1.6, '4 3'); c.circle(398, 343, 8, '#fff', RED, 1.6); c.line(394, 339, 402, 347, RED, 1.8); c.line(402, 339, 394, 347, RED, 1.8)
    c.text(485, 392, '운영 접근 차단', 13.5, 600, RED, 'middle', maxw=150); c.text(633, 392, '모든 통신 차단', 13.5, 600, AMB, 'middle', maxw=104)
    c.num(398, 312, 3, g('c3')); c.num(672, 262, 4, g('c4'))
    c.rect(106, 416, 582, 24, ORG, ORG, 0, 2); c.text(140, 433, 'vDefend Distributed Firewall: VM의 vNIC마다 정책 적용', 14, 700, '#fff', maxw=536); c.num(120, 428, 2, g('c2'))
    c.rect(106, 444, 582, 24, '#FBEBD8', ORG, 1, 2); c.text(166, 461, 'Distributed IDS/IPS와 Malware Prevention: 허용된 통신 안의 공격 검사', 13.5, 600, '#8A4B0F', maxw=514); c.num(120, 456, 5, g('c5')); c.num(148, 456, 6, g('c6'))
    # 관리와 분석
    card(c, 706, 140, 286, 72, 'NSX Manager', '정책, 그룹, 태그를 한곳에서 관리', True); c.num(978, 140, 9, g('c9'))
    card(c, 706, 262, 286, 144, 'Security Services Platform', hl=True)
    c.num(726, 314, 7, g('c7')); c.text(746, 311, 'NTA와 NDR', 14.5, 700, maxw=236); c.text(746, 329, '이상 통신과 공격 흐름 분석', 13.5, 400, SUB, maxw=240)
    c.num(726, 368, 8, g('c8')); c.text(746, 365, 'Security Intelligence', 14.5, 700, tr=False, maxw=236); c.text(746, 383, '통신 시각화와 규칙 추천', 13.5, 400, SUB, maxw=240)
    c.arrow([(706, 181), (352, 181)], NAVY, 1.5, '5 4'); c.tagl(540, 181, '정책 배포', NAVY)
    c.arrow([(849, 262), (849, 214)], NAVY, 1.5, '5 4'); c.tagl(849, 238, '규칙 추천', NAVY)
    c.arrow([(688, 456), (849, 456), (849, 408)], ORG, 1.5, '5 4'); c.tagl(770, 456, '통신 기록', '#8A4B0F')
    c.legend(106, 492, ORDER[:6]); return c
def chip(c, x, y, w, n, st, name, sub=None, tr=True, h=50, hl=None):
    """번호 표식이 붙은 기능 칸"""
    c.rect(x, y, w, h, '#fff', hl or LINE, 1.3 if not hl else 1.6, 3); c.num(x + 20, y + h / 2, n, st)
    c.text(x + 40, y + (h / 2 + 5 if not sub else 21), name, 14.5, 700, INK, maxw=w - 48, tr=tr)
    if sub: c.text(x + 40, y + 39, sub, 13, 500 if hl else 400, hl or SUB, maxw=w - 48)
def xmark(c, cx, cy, r=9):
    c.circle(cx, cy, r, '#fff', RED, 1.8); q = r * .42; c.line(cx - q, cy - q, cx + q, cy + q, RED, 2); c.line(cx + q, cy - q, cx - q, cy + q, RED, 2)
def zone(c, x, y, w, h, kind, title, sub=None):
    bg, bd, ink = {'main': ('#EEF3F8', '#A9BDD1', '#1B4F82'), 'store': ('#EEF5F0', '#B6D2C1', '#24563F'), 'ext': ('#F3EEF9', '#D3C5E6', '#6C4B94'), 'plain': ('#F6F7F9', '#C5CED6', NAVY)}[kind]
    c.rect(x, y, w, h, bg, bd, 1.5, 4); c.text(x + 14, y + 25, title, 16, 700, ink, maxw=w - 24)
    if sub: c.text(x + 14, y + 45, sub, 13.5, 400, SUB, maxw=w - 24)
HA = '#6C4B94'
def hypervisor(S, T=None):
    """A. 하이퍼바이저 보호: 공격 시도와 그것을 막는 ESX 호스트의 계층"""
    c = Cv(1000, T); g = lambda k: S.get(k, 'unk')
    c.rect(236, 8, 756, 396, '#fff', NAVY, 1.8, 4); c.host(250, 19, 46, 22); c.text(306, 36, 'ESX 호스트', 16, 700, NAVY, maxw=300)
    R = [('관리 접근', '탈취한 관리자 계정이나', 'SSH로 호스트에 접속', [(1, 'a1', 'Lockdown Mode', 'vCenter를 거친 관리만 허용', 0), (2, 'a2', 'SSH와 Shell 평시 차단', '필요할 때만 켜고 자동 종료', 0), (3, 'a3', 'SSH 다중 인증', 'HyperArmor · 일회용 번호', 1)]),
         ('가상 머신과 커널', '취약점을 악용해 VM에서', '호스트로 탈출', [(6, 'a6', 'Virtual Patching', 'HyperArmor · 패치 전 차단', 1), (7, 'a7', 'User-Level Monitor', 'VM 실행 코드를 커널 밖으로 분리', 0), (11, 'a11', 'Confidential Computing', 'VM 메모리를 CPU가 암호화', 0)]),
         ('실행 통제', '호스트에서 암호화', '프로그램 실행', [(4, 'a4', 'execInstalledOnly', '서명된 설치 패키지만 실행', 0), (5, 'a5', 'Allowlisting', 'HyperArmor · 허용 목록', 1)]),
         ('부팅과 하드웨어', '부팅 영역과 설정을', '바꿔 방어 설정 해제', [(8, 'a8', 'Secure Boot 강제', 'TPM에 묶어 해제를 막음', 0), (9, 'a9', '설정 암호화', '호스트 설정을 TPM으로 보호', 0), (10, 'a10', 'Secure Boot와 TPM 2.0', '서버 하드웨어의 신뢰 기반', 0)])]
    for i, (t, k1, k2, L) in enumerate(R):
        y = 50 + i * 88; c.rect(244, y, 740, 84, BAND, 'none', 0, 2); c.text(256, y + 20, t, 14, 700, NAVY, maxw=300)
        for j, (n, k, name, sub, ha) in enumerate(L): chip(c, 256 + j * 244, y + 28, 232, n, g(k), name, sub, hl=HA if ha else None)
        c.rect(8, y + 12, 186, 60, '#FBEDEB', '#E3B5B0', 1.2, 3); c.text(101, y + 36, k1, 13.5, 600, '#8E2A23', 'middle', maxw=176); c.text(101, y + 56, k2, 13.5, 600, '#8E2A23', 'middle', maxw=176)
        c.arrow([(194, y + 42), (226, y + 42)], RED, 1.8); xmark(c, 236, y + 42)
    # HyperArmor 설명: 실행 통제 줄의 빈 칸. 보라색 테두리 칸 세 개가 이 제품의 기능이라는 것을 알린다
    c.rect(744, 254, 232, 50, '#F3EEF9', HA, 1.6, 3); c.text(756, 275, 'VMware HyperArmor', 14.5, 700, '#553a78', maxw=212, tr=False); c.text(756, 293, 'ESX에 더하는 방어 제품 (3, 5, 6)', 13, 500, HA, maxw=212)
    # 노출 기간
    y = 428; c.text(8, y + 4, '보안 권고가 나온 뒤 호스트가 노출되는 기간', 15, 700, NAVY, maxw=600)
    for i, t in enumerate(('현재', '권장 구성')): c.text(8, y + 44 + i * 50, t, 14, 700, INK, maxw=120)
    x0, x1 = 150, 900
    c.rect(x0, y + 30, x1 - x0, 22, '#F3C9C5', 'none', 0, 2); c.text((x0 + x1) / 2, y + 46, '다음 정기 점검 시간까지 취약한 상태', 13.5, 600, '#8E2A23', 'middle', maxw=x1 - x0 - 20)
    c.rect(x0, y + 80, 70, 22, '#F3C9C5', 'none', 0, 2); c.rect(x0 + 72, y + 80, 300, 22, '#E7DDF2', 'none', 0, 2); c.rect(x0 + 374, y + 80, x1 - x0 - 374, 22, '#D5EBDF', 'none', 0, 2)
    c.num(x0 + 90, y + 91, 6, g('a6'), 10); c.text(x0 + 108, y + 96, 'Virtual Patching으로 악용 차단', 13.5, 600, '#553a78', maxw=256)
    c.num(x0 + 392, y + 91, 12, g('a12'), 10); c.text(x0 + 410, y + 96, 'Live Patch로 재부팅 없이 패치', 13.5, 600, '#1f5c43', maxw=330)
    for x, t, an in ((x0, '보안 권고 발표', 'start'), (x1, '패치 적용', 'end')):
        c.line(x, y + 24, x, y + 108, INK, 1.4, '3 3'); c.text(x, y + 126, t, 13.5, 600, INK, an, maxw=200)
    c.legend(236, y + 158, ORDER[:6]); return c
def manage(S, T=None):
    """B. 관리 영역 보호: 관리자가 관리 도메인에 닿는 경로와 통제 지점"""
    c = Cv(1000, T); g = lambda k: S.get(k, 'unk')
    zone(c, 8, 8, 244, 392, 'ext', '관리자와 인증'); c.person(40, 74, 26, '#6C4B94'); c.text(66, 70, '가상화 관리자', 14.5, 700, maxw=176); c.text(66, 88, '업무 계정과 분리한 전용 계정', 13, 400, SUB, maxw=178)
    card(c, 20, 112, 220, 84, 'Identity Federation', '외부 인증 서버로 로그인 통합'); c.text(32, 184, '피싱에 강한 다중 인증', 13, 600, '#6C4B94', maxw=200); c.num(226, 112, 2, g('b2'))
    card(c, 20, 208, 220, 66, '권한 분리', '일상 관리와 암호화 권한 구분'); c.num(226, 208, 3, g('b3'))
    card(c, 20, 286, 220, 66, '비상 계정', '따로 보관하고 사용 시 알림')
    card(c, 280, 76, 150, 74, '관리 전용', None); c.text(292, 117, '접속 서버', 15.5, 700, maxw=130); c.text(292, 138, 'Bastion', 13, 400, SUB, tr=False)
    c.arrow([(252, 113), (280, 113)], NAVY, 1.6); c.arrow([(430, 113), (500, 113)], NAVY, 1.6); c.brick(446, 101, 36, 24); c.num(464, 82, 1, g('b1')); c.text(465, 150, '허용 주소만', 13, 600, NAVY, 'middle', maxw=68)
    card(c, 280, 300, 150, 60, '일반 업무망', '사용자 PC와 서버'); c.arrow([(430, 330), (466, 330), (466, 214), (500, 214)], RED, 1.6, '4 3'); xmark(c, 466, 268); c.text(458, 384, '직접 접속 차단', 13, 600, RED, 'middle', maxw=150)
    zone(c, 500, 8, 492, 250, 'main', '관리 도메인')
    c.rect(514, 44, 250, 146, '#fff', '#7F9AB5', 1.3, 3); c.text(526, 66, 'vCenter', 15.5, 700, tr=False)
    for i, (n, k, t) in enumerate(((6, 'b6', '어플라이언스 강화'), (7, 'b7', '중단이 짧은 패치'), (8, 'b8', '파일 변조 감시'), (9, 'b9', 'TLS 프로필'))): c.num(532, 88 + i * 26, n, g(k), 10); c.text(550, 93 + i * 26, t, 13.5, 500, INK, maxw=206)
    for i, t in enumerate(('NSX Manager', 'SDDC Manager', 'VCF Operations')): c.rect(778, 44 + i * 34, 200, 28, '#fff', LINE, 1.2, 3); c.text(878, 63 + i * 34, t, 14, 600, INK, 'middle', tr=False)
    for i in range(3): c.host(778 + i * 54, 152, 44, 22)
    c.text(944, 168, 'ESX', 13.5, 600, SUB, tr=False)
    c.rect(514, 204, 464, 26, ORG, ORG, 0, 2); c.num(530, 217, 4, g('b4')); c.text(550, 222, 'vDefend Distributed Firewall: 관리 VM 사이 통신 제한', 13.5, 700, '#fff', maxw=420)
    zone(c, 640, 300, 352, 100, 'store', '분리된 백업 저장소', '별도 인증, 삭제 방지'); c.cyl(930, 318, 40, 44, '#24563F'); c.lock(950, 372, 16, '#24563F')
    c.text(654, 384, 'vCenter, NSX, SDDC Manager 구성', 13, 500, INK, maxw=260); c.arrow([(816, 258), (816, 300)], '#24563F', 1.6); c.tagl(816, 279, '정기 백업', '#24563F'); c.num(978, 300, 5, g('b5'))
    c.legend(8, 430, ORDER[:6]); return c
def edge(S, T=None):
    """D. 공개 서비스 보호: 인터넷 요청이 Avi의 검사 단계를 지나 업무 서버에 닿는 흐름"""
    c = Cv(1000, T); g = lambda k: S.get(k, 'unk')
    c.band(8, 86, '외부'); c.band(98, 196, '경계'); c.band(298, 112, '업무 네트워크')
    c.cloud(192, 50, 110, '인터넷'); c.person(330, 54, 22, GRN); c.text(350, 46, '정상 사용자', 13.5, 600, GRN, maxw=140); c.person(330 + 190, 54, 22, RED); c.text(540, 46, '자동화 공격 도구', 13.5, 600, RED, maxw=160); c.text(350, 66, '웹과 모바일 앱', 13, 400, SUB, maxw=150); c.text(540, 66, 'Bot, 취약점 탐색', 13, 400, SUB, maxw=170)
    c.rect(104, 106, 888, 24, '#1B6EA8', 'none', 0, 2); c.text(548, 123, 'Avi Load Balancer: Service Engine', 14, 700, '#fff', 'middle', tr=False)
    P = [(1, 'd1', 'TLS 종단', '최신 암호 방식 강제', '낡은 암호 방식', '접속 거부'), (2, 'd2', '접속 횟수 제한', 'DDoS 완화', '대량 요청', '차단'), (3, 'd3', 'Bot Management', '사람과 자동화 구분', '계정 대입과', '자동 수집 차단'), (4, 'd4', 'WAF', '웹 공격 패턴 검사', 'SQL Injection 등', '웹 공격 차단'), (5, 'd5', 'API 보호', '정해진 규격만 허용', '규격 밖', 'API 호출 차단')]
    for i, (n, k, t, s1, b1, b2) in enumerate(P):
        x = 104 + i * 179; chip(c, x, 142, 166, n, g(k), t, s1)
        if i < 4: c.arrow([(x + 166, 167), (x + 179, 167)], '#1B6EA8', 2)
        c.arrow([(x + 83, 192), (x + 83, 214)], RED, 1.5, '3 3'); xmark(c, x + 83, 224, 8); c.text(x + 83, 252, b1, 13, 600, '#8E2A23', 'middle', maxw=140); c.text(x + 83, 270, b2, 13, 600, '#8E2A23', 'middle', maxw=140)
    c.arrow([(192, 78), (192, 104)], '#1B6EA8', 2)
    c.line(300, 340, 640, 340, NAVY, 2.2)
    for i, t in enumerate(('Web', 'Web', 'API')): x = 360 + i * 110; c.line(x, 340, x, 356); c.vm(x - 38, 356, 76, 30, t, tr=False)
    c.arrow([(978, 192), (978, 322), (640, 322), (640, 334)], GRN, 2); c.tagl(790, 322, '검사를 통과한 요청만 전달', GRN)
    card(c, 700, 346, 286, 56, 'Avi Controller', '정책, 학습 모드, 접속 기록 분석'); c.text(112, 378, '공개 웹과 API 서버', 13.5, 600, NAVY, maxw=180); c.text(112, 396, '내부 확산은 vDefend로 차단', 13, 400, SUB, maxw=186)
    c.legend(104, 436, ORDER[:6]); return c
def recover(S, T=None):
    """E. 데이터 보호와 복구: 운영, 분리된 사본, 격리 복구 환경"""
    c = Cv(1000, T); g = lambda k: S.get(k, 'unk')
    zone(c, 8, 8, 404, 372, 'main', '운영 사이트')
    for i, t in enumerate(('AD', 'DB', 'App')): c.vm(22 + i * 74, 44, 66, 30, t, tr=False); c.lock(22 + i * 74 + 56, 48, 13, NAVY)
    chip(c, 250, 40, 150, 2, g('e2'), 'VM 암호화', 'vTPM 포함'); chip(c, 22, 86, 186, 4, g('e4'), 'VM Secure Boot', '부팅 변조 방지', tr=False)
    chip(c, 214, 98, 186, 3, g('e3'), 'vMotion 암호화', '이동 중 메모리 보호')
    chip(c, 22, 148, 186, 1, g('e1'), 'Key Provider', '키를 운영 환경 밖에 백업', tr=False)
    c.cyl(30, 222, 70, 62, NAVY); c.lock(65, 262, 16, NAVY); c.text(65, 306, '저장소', 13.5, 600, NAVY, 'middle', maxw=90); chip(c, 112, 214, 190, 5, g('e5'), 'vSAN 암호화', '저장과 전송 구간')
    for i in range(4): c.rect(126 + i * 10, 286 + i * 6, 64, 40, '#fff', GRN, 1.5, 2)
    c.lock(188, 328, 15, GRN); chip(c, 218, 290, 182, 6, g('e6'), '변경 불가 스냅샷', '관리자도 삭제 불가')
    c.rect(22, 398, 200, 44, '#FBEDEB', '#E3B5B0', 1.2, 3); c.text(122, 416, '공격자: 스냅샷과', 13, 600, '#8E2A23', 'middle', maxw=190); c.text(122, 433, '백업 삭제 시도', 13, 600, '#8E2A23', 'middle', maxw=190)
    c.arrow([(140, 398), (140, 356)], RED, 1.6, '4 3'); xmark(c, 140, 352, 8)
    zone(c, 436, 8, 216, 372, 'store', '분리된 사본', '다른 사이트, 다른 관리 계정')
    for i in range(3): c.cyl(500, 92 + i * 30, 88, 44, '#24563F', '#fff')
    c.lock(544, 200, 16, '#24563F'); chip(c, 446, 232, 196, 7, g('e7'), '원격 복제', '복구 순서 자동화')
    c.text(544, 312, '일, 주, 월 단위 보존', 13.5, 600, '#24563F', 'middle', maxw=196); c.text(544, 332, '침투 이전 시점 확보', 13, 400, SUB, 'middle', maxw=196)
    c.arrow([(412, 130), (436, 130)], '#24563F', 2); 
    zone(c, 676, 8, 316, 372, 'ext', '격리 복구 환경', 'Clean Room'); chip(c, 688, 62, 292, 8, g('e8'), 'Cyber Recovery', '운영과 끊긴 공간에서 검증', tr=False)
    for i, (a, b) in enumerate((('격리 네트워크에서 VM 기동', '운영 DNS, 계정과 분리'), ('악성코드와 이상 행위 검사', '감염 시점 이전 사본 선택'), ('깨끗한 VM만 운영으로 복귀', '복구 순서에 따라 진행'))):
        y = 126 + i * 80; c.rect(688, y, 292, 62, '#fff', '#D3C5E6', 1.2, 3); c.circle(708, y + 22, 11, '#6C4B94', 'none', 0); c.text(708, y + 27, str(i + 1), 13.5, 800, '#fff', 'middle', tr=False)
        c.text(728, y + 27, a, 14, 700, INK, maxw=244); c.text(728, y + 47, b, 13, 400, SUB, maxw=244)
        if i < 2: c.arrow([(834, y + 62), (834, y + 80)], '#6C4B94', 1.6)
    c.arrow([(652, 157), (676, 157)], '#6C4B94', 2); c.arrow([(834, 348), (834, 420), (300, 420), (300, 384)], '#6C4B94', 1.8, '6 4', chev=True); c.tagl(600, 420, '검증한 VM만 복귀', '#6C4B94')
    c.legend(8, 468, ORDER[:6]); return c
def operate(S, T=None):
    """F. 탐지와 상시 점검: 기록 수집과 알림, 기준 점검의 반복"""
    c = Cv(1000, T); g = lambda k: S.get(k, 'unk')
    zone(c, 8, 8, 250, 240, 'main', '기록이 생기는 곳')
    for i, (t, s) in enumerate((('ESX 호스트', '감사 기록, 인증, Shell'), ('vCenter', '이벤트, 작업, 로그인'), ('NSX', '방화벽, 관리 작업'))):
        y = 44 + i * 66; c.rect(20, y, 226, 56, '#fff', LINE, 1.2, 3); c.text(32, y + 23, t, 14.5, 700, INK, maxw=200); c.text(32, y + 43, s, 13, 400, SUB, maxw=200)
        c.arrow([(258, y + 28), (330, y + 28)], NAVY, 1.6)
    c.num(232, 44, 2, g('f2')); c.num(294, 60, 1, g('f1')); c.text(294, 232, '원격 전송', 13, 600, NAVY, 'middle', maxw=70)
    c.rect(330, 8, 330, 240, '#fff', '#7F9AB5', 1.4, 3); c.rect(330, 8, 330, 32, NAVY, NAVY, 0, 3); c.rect(330, 30, 330, 10, NAVY, 'none', 0, 0); c.text(344, 30, '로그 분석과 알림', 15.5, 700, '#fff', maxw=260); c.num(640, 24, 3, g('f3'))
    c.text(344, 62, '바로 알려야 하는 징후', 13.5, 700, NAVY, maxw=300)
    for i, t in enumerate(('관리자 그룹 변경', 'SSH, Lockdown Mode 해제', '한 호스트의 대량 VM 종료', '중요 VM 복제와 삭제', '설치 패키지(VIB) 추가')): c.circle(350, 82 + i * 24, 3, ORG, 'none', 0); c.text(362, 87 + i * 24, t, 13.5, 500, INK, maxw=286)
    c.text(344, 226, '2년 이상 보존, 관리자가 지울 수 없는 사본', 13, 500, SUB, maxw=306)
    zone(c, 732, 8, 260, 240, 'ext', '대응'); c.arrow([(660, 128), (732, 128)], '#6C4B94', 1.8); c.tagl(696, 108, '알림', '#6C4B94')
    for i, (t, s) in enumerate((('보안 관제', 'SIEM 연동'), ('담당자 알림', '메일, 메신저'), ('VM 격리', '태그로 즉시 분리'))): y = 44 + i * 66; c.rect(744, y, 236, 56, '#fff', '#D3C5E6', 1.2, 3); c.text(756, y + 23, t, 14.5, 700, INK, maxw=210); c.text(756, y + 43, s, 13, 400, SUB, maxw=210)
    # 상시 점검
    c.rect(8, 268, 984, 150, '#F6F7F9', '#C5CED6', 1.4, 4); c.text(22, 293, '상시 점검', 16, 700, NAVY, maxw=200); c.text(22, 313, '기준에서 벗어난 설정이 남지 않게 반복', 13.5, 400, SUB, maxw=400)
    L = [(4, 'f4', '규정 준수와 변경 감시', 'VCF Operations'), (5, 'f5', '통신 흐름 분석', 'Operations for Networks'), (6, 'f6', '인증서와 암호 관리', 'VCF 9 통합 관리'), (7, 'f7', '워크로드 기준 관리', 'VM 운영체제 기준 점검'), (8, 'f8', '정기 재점검', '이 보안점검을 분기마다')]
    for i, (n, k, t, s) in enumerate(L):
        x = 20 + i * 194; chip(c, x, 330, 184, n, g(k), t, s)
    c.arrow([(888, 380), (888, 402), (112, 402), (112, 382)], NAVY, 1.5, '5 4', chev=True); c.tagl(500, 402, '기준, 점검, 조치를 반복', NAVY)
    c.legend(8, 448, ORDER[:6]); return c

def meter(c, x, y, w, cnt, h=10):
    """적용 상태별 개수를 한 줄 막대로"""
    n = sum(cnt.get(k, 0) for k in ORDER) or 1; px = x
    for k in ORDER:
        v = cnt.get(k, 0)
        if not v: continue
        ww = (w - 2 * (sum(1 for q in ORDER if cnt.get(q)) - 1)) * v / n; _, bd, bg, _f = ST[k]; c.rect(px, y, ww, h, bg if k != 'ready' else '#CFE2F0', bd, 1, 1, '3 2.4' if k in ('unk', 'na') else None); px += ww + 2
def region(c, x, y, w, h, b, kind='plain'):
    """개요 그림의 권장 구성 칸: 기호, 이름, 상태 막대, 개수"""
    bg, bd = {'plain': ('#fff', '#8A99A8'), 'soft': ('#F6F7F9', '#C5CED6')}[kind]; c.rect(x, y, w, h, bg, bd, 1.4, 4)
    c.rect(x + 12, y + 12, 26, 26, NAVY, NAVY, 0, 3); c.add('<text x="%.1f" y="%.1f" font-size="17" font-weight="800" fill="#fff" text-anchor="middle">%s</text>' % (x + 25, y + 31, b['id']))
    c.text(x + 48, y + 31, b['t'], 16, 700, NAVY, maxw=w - 58); use = b['cnt']['on'] + b['cnt']['part']
    meter(c, x + 12, y + 50, w - 24, b['cnt']); t = c.L('기능 %d개 중 %d개 사용' % (b['n'], use)); c.text(x + 12, y + 80, t, 13.5, 500, SUB, maxw=w - 24, tr=False)
def overview(R, T=None):
    """전체 방어 구성: 권장 구성 6가지의 위치와 지금의 적용 수준"""
    c = Cv(1000, T); B = {b['id']: b for b in R['bps']}
    region(c, 8, 8, 984, 92, B['F'], 'soft'); c.text(984, 39, '모든 영역의 기록을 모으고 기준을 반복 점검', 13.5, 400, SUB, 'end', maxw=420)
    c.cloud(74, 182, 112, '인터넷'); c.arrow([(132, 182), (160, 182)], RED, 1.8)
    region(c, 160, 124, 232, 138, B['D']); c.arrow([(392, 182), (420, 182)], RED, 1.8, '4 3')
    region(c, 420, 124, 262, 138, B['C']); c.arrow([(682, 182), (710, 182)], RED, 1.8, '4 3')
    region(c, 710, 124, 282, 138, B['B'])
    c.text(74, 232, '공격 시도', 13.5, 600, RED, 'middle', maxw=120)
    for i, t in enumerate(('Web', 'App', 'DB')): c.vm(436 + i * 80, 224, 68, 26, t, tr=False)
    for i, t in enumerate(('vCenter', 'NSX', 'Ops')): c.vm(724 + i * 88, 224, 78, 26, t, tr=False)
    for i, t in enumerate(('WAF', 'API')): c.vm(176 + i * 104, 224, 92, 26, t, tr=False)
    region(c, 160, 286, 522, 100, B['A'])
    for i in range(4): c.host(456 + i * 54, 298, 44, 22)
    region(c, 710, 286, 282, 100, B['E'])
    for x in (276, 551): c.line(x, 262, x, 286, MUT, 1.4)
    c.arrow([(851, 262), (851, 286)], '#24563F', 1.6); c.arrow([(710, 336), (682, 336)], '#24563F', 1.6, '4 3')
    c.person(40, 322, 26, RED); c.text(74, 358, '탈취한 계정', 13.5, 600, RED, 'middle', maxw=130); c.arrow([(74, 318), (160, 318)], RED, 1.8, '4 3')
    c.legend(8, 414, ORDER); return c
KS = ['관리자 계정 탈취', 'vCenter 장악', 'ESX 호스트로 이동', '다른 서버로 확산', '백업 제거', '암호화 실행', '흔적 삭제']
SH = dict(A='하이퍼바이저', B='관리 영역', C='내부 확산', D='공개 서비스', E='데이터와 복구', F='탐지와 점검')
PS = {'pass': ('막음', GRN, '#E2F1EA'), 'fail': ('열려 있음', RED, '#FBEDEB'), 'review': ('일부 막음', AMB, '#FDF0D5'), 'na': ('확인 필요', MUT, '#F3F5F7'), 'ask': ('확인 필요', MUT, '#F3F5F7')}
def chain(R, T=None):
    """공격 단계별 방어: 지금의 상태와 권장 구성이 막는 단계"""
    c = Cv(1000, T); P = R['path']; B = R['bps']; n = len(P); w = (984 - (n - 1) * 8) / n
    c.text(8, 22, '공격 단계', 14, 700, NAVY, maxw=300)
    for i, p in enumerate(P):
        x = 8 + i * (w + 8); c.path(('M%.1f 34 h%.1f l12 45 l-12 45 h-%.1f l12 -45 z' if i else 'M%.1f 34 h%.1f l12 45 l-12 45 h-%.1f z') % (x, w - 6, w - 6), '#EEF1F4', '#8A99A8', 1.2)
        c.add('<text x="%.1f" y="54" font-size="14" font-weight="800" fill="%s" text-anchor="middle">%d</text>' % (x + w / 2 + 3, NAVY, i + 1))
        nm = KS[i] if len(P) == len(KS) else p['t']; L = c.wrap(nm, 13.5, w - 22, 700)[:4]
        for j, t in enumerate(L): c.text(x + w / 2 + 3, 70 + j * 14.5 + (4 - len(L)) * 7, t, 13.5, 700, INK, 'middle', maxw=w - 14, tr=False)
    c.text(8, 156, '현재', 14, 700, NAVY, maxw=200)
    for i, p in enumerate(P):
        x = 8 + i * (w + 8); t, fg, bg = PS.get(p['s'], PS['na']); c.rect(x, 166, w, 34, bg, fg, 1.3, 3, '3 2.4' if p['s'] in ('na', 'ask') else None); c.text(x + w / 2, 188, t, 14, 700, fg, 'middle', maxw=w - 10)
    c.text(8, 234, '권장 구성 적용 시 이 단계를 막는 구성', 14, 700, NAVY, maxw=500)
    for i, p in enumerate(P):
        x = 8 + i * (w + 8); L = [b for b in B if i + 1 in b['step']]; c.rect(x, 244, w, 16 + max(len(L), 1) * 30, '#fff', GRN, 1.3, 3)
        for j, b in enumerate(L):
            c.rect(x + 8, 252 + j * 30, 22, 22, NAVY, NAVY, 0, 3); c.add('<text x="%.1f" y="%.1f" font-size="14" font-weight="800" fill="#fff" text-anchor="middle">%s</text>' % (x + 19, 268 + j * 30, b['id']))
            c.text(x + 34, 268 + j * 30, SH[b['id']], 13, 600, INK, maxw=w - 36)
    c.H = max(c.H, 244 + 16 + 3 * 30)
    c.text(8, c.H + 26, '현재 상태는 이 점검의 항목 판정에서 온 것이며, 권장 구성은 여러 단계를 겹쳐 막도록 구성합니다.', 13, 400, SUB, maxw=984); return c
LC = {'base': ('기본 포함', BLU, '#E8F1F8'), 'add': ('별도 라이선스', '#6C4B94', '#F1ECF7'), 'ops': ('운영 절차', '#52616e', '#F3F5F7'), 'chk': ('계약 확인', AMB, '#FDF0D5')}
def roadmap(R, T=None):
    """단계별 진행 순서: 강화 방안을 시기별로"""
    c = Cv(1000, T); M = R['propose']; W = [('0~3개월', '기본 방어와 가시성'), ('3~6개월', '구조 개선'), ('6~12개월', '체계 정착')]; cw = 320; hmax = 0
    for i, (t, s) in enumerate(W):
        x = 8 + i * (cw + 12); L = [m for m in M if m['when'] == i + 1]
        c.path('M%.1f 8 h%d l14 21 l-14 21 h-%d %s z' % (x, cw - 14, cw - 14, 'l14 -21 l-14 -21' if i else ''), NAVY, NAVY, 0); c.text(x + 26, 28, t, 15.5, 700, '#fff', maxw=120); c.text(x + cw - 24, 28, s, 13.5, 500, '#dbe4ec', 'end', maxw=170)
        y = 62
        for m in L:
            _n, fg, bg = LC.get(m['lic'], LC['ops']); W2 = c.wrap(m['t'], 13.5, cw - 50, 600)[:2]; h = 34 if len(W2) < 2 else 48
            c.rect(x, y, cw, h, '#fff', LINE, 1.2, 3); c.rect(x, y, 6, h, fg, fg, 0, 1)
            c.add('<text x="%.1f" y="%.1f" font-size="13.5" font-weight="800" fill="%s" text-anchor="middle">%d</text>' % (x + 22, y + 22, NAVY, m['no']))
            for q, t in enumerate(W2): c.text(x + 38, y + 22 + q * 17, t, 13.5, 600, INK, maxw=cw - 44, tr=False)
            y += h + 6
        hmax = max(hmax, y)
    y = hmax + 6; x = 8
    for k in ('base', 'add', 'ops'):
        n_, fg, bg = LC[k]; c.rect(x, y, 14, 14, fg, fg, 0, 2); t = c.L(n_); c.text(x + 20, y + 12, t, 13.5, 500, SUB, tr=False); x += 20 + tw(t, 13.5) + 22
    return c
SK = dict(ha='1', dfw='2', atp='3', avi='4', rec='5')      # 제품별 제안의 그림 기호
def effect(R, T=None):
    """제품별 제안: 공격 단계마다 지금의 방어 상태와 이 제품을 도입한 뒤 더해지는 방어 기능"""
    c = Cv(1000, T); P = R['path']; S = R['sol']; n = len(P); w = (984 - (n - 1) * 8) / n
    c.text(8, 22, '공격 단계', 14, 700, NAVY, maxw=300)
    for i, p in enumerate(P):
        x = 8 + i * (w + 8); c.path(('M%.1f 34 h%.1f l12 45 l-12 45 h-%.1f l12 -45 z' if i else 'M%.1f 34 h%.1f l12 45 l-12 45 h-%.1f z') % (x, w - 6, w - 6), '#EEF1F4', '#8A99A8', 1.2)
        c.add('<text x="%.1f" y="54" font-size="14" font-weight="800" fill="%s" text-anchor="middle">%d</text>' % (x + w / 2 + 3, NAVY, i + 1))
        nm = KS[i] if len(P) == len(KS) else p['t']; L = c.wrap(nm, 13.5, w - 22, 700)[:4]
        for j, t in enumerate(L): c.text(x + w / 2 + 3, 70 + j * 14.5 + (4 - len(L)) * 7, t, 13.5, 700, INK, 'middle', maxw=w - 14, tr=False)
    c.text(8, 156, '도입 전', 14, 700, NAVY, maxw=200)
    for i, p in enumerate(P):
        x = 8 + i * (w + 8); t, fg, bg = PS.get(p['s'], PS['na']); c.rect(x, 166, w, 34, bg, fg, 1.3, 3, '3 2.4' if p['s'] in ('na', 'ask') else None); c.text(x + w / 2, 188, t, 14, 700, fg, 'middle', maxw=w - 10)
        c.text(x + w / 2, 220, c.L('사용 중인 방어 기능 %d개' % S['stage'][i]['now']), 12, 500, SUB, 'middle', maxw=w - 4, tr=False)
    c.text(8, 258, '도입 뒤 더해지는 방어 기능', 14, 700, NAVY, maxw=500); rows = max([min(len(q['add']), 4) for q in S['stage']] + [1]); h = 46 + rows * 34
    for i, q in enumerate(S['stage']):
        x = 8 + i * (w + 8)
        if not q['add']:
            c.rect(x, 268, w, h, '#F7F8FA', '#B8C2CC', 1.1, 3, '3 2.4'); c.text(x + w / 2, 268 + h / 2 + 5, '변화 없음', 13, 500, MUT, 'middle', maxw=w - 10); continue
        c.rect(x, 268, w, h, '#F6F2FA', HA, 1.6, 3); c.rect(x, 268, w, 30, HA, HA, 0, 3)
        c.text(x + w / 2, 288, c.L('방어 기능 %d개 → %d개' % (q['now'], q['after'])), 12.5, 700, '#fff', 'middle', maxw=w - 6, tr=False)
        A = q['add'][:4] if len(q['add']) <= 4 else q['add'][:3]; y = 318
        for t in A:
            W2 = c.wrap(t, 12, w - 14, 600)[:2]
            for k, u in enumerate(W2): c.text(x + 8, y + k * 14, u, 12, 600, INK, maxw=w - 12, tr=False)
            y += 34
        if len(q['add']) > len(A): c.text(x + 8, y, c.L('외 %d개' % (len(q['add']) - len(A))), 12, 500, SUB, maxw=w - 12, tr=False)
    c.H = max(c.H, 268 + h)
    c.text(8, c.H + 26, '도입 전 상태와 기능 수는 이 점검의 판정에서 온 것입니다. 도입 뒤의 수는 이 제품의 기능을 모두 적용했을 때의 값입니다.', 13, 400, SUB, maxw=984); return c
FIG = dict(A=hypervisor, B=manage, C=lateral, D=edge, E=recover, F=operate)
def build(r, T=None):
    """그림 전체. svg: 이름 → SVG, cv: 검사용. O 전체 구성, K 공격 단계, R 진행 순서, A~F 권장 구성"""
    bo = r.get('boost') or {}; S = {c['id']: c['s'] for c in bo.get('caps', [])}; cv = {k: f(S, T) for k, f in FIG.items()}
    if bo: cv['O'] = overview(dict(bps=bo['bps']), T); cv['K'] = chain(dict(path=r['path'], bps=bo['bps']), T); cv['R'] = roadmap(dict(propose=r['propose']), T)
    for x in r.get('offer') or []: cv[SK[x['k']]] = effect(dict(path=r['path'], sol=x), T)
    return dict(svg={k: v.svg() for k, v in cv.items()}, cv=cv)
