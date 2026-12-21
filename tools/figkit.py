# 문서 그림 도구: 구역, 카드, 번호, 흐름선. 넘침 · 겹침 · 글자 폭을 검사한다
import os, re, html
APPIC = dict(re.findall(r"(\w+): '(<[^']+)'", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../app/app.js'), encoding='utf-8').read().split('const ic')[0]))      # 제품 화면과 같은 아이콘
FONT = "Pretendard, 'Apple SD Gothic Neo', sans-serif"
MONO = "'SF Mono', Menlo, monospace"
ZONE = {'ext': ('#F3EEF9', '#D3C5E6', '#6C4B94'), 'main': ('#EEF3F8', '#A9BDD1', '#1B4F82'),
        'store': ('#EEF5F0', '#B6D2C1', '#24563F'), 'dom': ('#F4F6F8', '#B7C2CD', '#3A4A5A')}
NUM = {n: '#1B4F82' for n in range(1, 10)}
INK, SUB, LINE = '#1E2833', '#5B6F85', '#C3D4E5'

def esc(s): return html.escape(str(s), quote=True)
def tw(s, fs, mono=False):
    w = 0
    for ch in str(s):
        if mono: w += .61 * fs
        elif ord(ch) > 0x2E80: w += 1.0 * fs
        elif ch in ' ·.,:;|()[]/-': w += .33 * fs
        elif ch.isupper() or ch.isdigit(): w += .63 * fs
        else: w += .53 * fs
    return w

class Cv:
    def __init__(s, W, H): s.W, s.H, s.o, s.boxes = W, H, [], []
    def reg(s, x, y, w, h, what, cont=False):
        assert x >= 0 and x + w <= s.W + .5 and y >= 0 and y + h <= s.H + .5, f'넘침 {what} {x,y,w,h}'
        for (ox, oy, ow, oh, on, oc) in s.boxes:
            if x >= ox + ow or ox >= x + w or y >= oy + oh or oy >= y + h: continue
            if (cont and ox >= x and oy >= y and ox + ow <= x + w and oy + oh <= y + h) or \
               (oc and x >= ox and y >= oy and x + w <= ox + ow and y + h <= oy + oh): continue
            raise AssertionError(f'겹침 {what} ↔ {on}')
        s.boxes.append((x, y, w, h, what, cont))
    def add(s, t): s.o.append(t)
    def icon(s, name, x, y, sz, color='#1B4F82'):
        s.add(f'<g transform="translate({x} {y}) scale({sz/24})" fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{APPIC[name]}</g>')
    def text(s, x, y, t, fs=16, fw=400, fill=INK, mono=False, anchor='start', maxw=None, what=''):
        if maxw is not None: assert tw(t, fs, mono) <= maxw + 1, f'글자 넘침({tw(t,fs,mono):.0f}>{maxw}) {what or t}'
        fam = MONO if mono else FONT
        s.add(f'<text x="{x}" y="{y}" font-size="{fs}" font-weight="{fw}" fill="{fill}" font-family="{fam}" text-anchor="{anchor}">{esc(t)}</text>')
    def zone(s, x, y, w, h, kind, title, sub, icon=None):
        bg, bd, ink = ZONE[kind]
        s.reg(x, y, w, h, 'zone ' + title, cont=True)
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{bg}" stroke="{bd}" stroke-width="1.5"/>')
        tx = x + 18
        if icon: s.icon(icon, x + 16, y + 14, 34); tx = x + 60
        s.text(tx, y + 36, title, 21, 750, ink, maxw=w - (tx - x) - 12)
        if sub: s.text(tx, y + 60, sub, 15.5, 400, SUB, maxw=w - (tx - x) - 12)
    def card(s, x, y, w, h, title, right='', hl=False, icon=None):
        s.reg(x, y, w, h, 'card ' + title, cont=True)
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#fff" stroke="{"#7F9AB5" if hl else LINE}" stroke-width="{1.6 if hl else 1.2}" filter="url(#sh)"/>')
        hh = 40
        if hl: s.add(f'<path d="M{x+4} {y}h{w-8}a4 4 0 0 1 4 4v{hh-4}H{x}V{y+4}a4 4 0 0 1 4-4z" fill="#1B4F82"/>')
        tx = x + 14
        if icon and not hl: s.icon(icon, x + 12, y + 9, 24); tx = x + 44
        s.text(tx, y + 27, title, 18, 700, '#fff' if hl else INK, maxw=w - (tx - x) - 12 - (tw(right, 14.5) + 10 if right else 0), what=title)
        if right: s.text(x + w - 12, y + 27, right, 14.5, 400, '#CFE0F0' if hl else SUB, anchor='end')
        return y + hh + 8
    def num(s, cx, cy, n, r=13):
        s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{NUM[n]}" stroke="#fff" stroke-width="2"/>')
        s.add(f'<text x="{cx}" y="{cy+5.5}" font-size="15.5" font-weight="800" fill="#fff" text-anchor="middle" font-family="{FONT}">{n}</text>')
    def kv(s, x, y, k, v, w, kw=None, mono=False, fs=15.5):
        """굵은 항목 + 회색 설명 한 줄"""
        kw = kw or tw(k, fs) + 12
        s.text(x, y, k, fs, 700, INK)
        s.text(x + kw, y, v, fs - (1 if mono else 0), 400, SUB if not mono else '#2B4A66', mono=mono, maxw=w - kw, what=k)
    def path(s, d, color, dash=False, w=2.0, arrow=True):
        mk = f' marker-end="url(#a{color[1:]})"' if arrow else ''
        da = ' stroke-dasharray="7 5"' if dash else ''
        s.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}"{da}{mk} stroke-linejoin="round"/>')
        s.colors.add(color)
    def pill(s, cx, cy, t, color, fs=14.5):
        w = tw(t, fs) + 26; h = 28
        s.reg(cx - w / 2, cy - h / 2, w, h, 'pill ' + t)
        s.add(f'<rect x="{cx-w/2}" y="{cy-h/2}" width="{w}" height="{h}" rx="14" fill="#fff" stroke="{color}" stroke-width="1.2"/>')
        s.text(cx, cy + 5, t, fs, 650, color, anchor='middle')
    def host(s, x, y, n=4, label=''):
        for i in range(n):
            hx = x + i * 30
            s.add(f'<rect x="{hx}" y="{y}" width="24" height="30" rx="2" fill="#fff" stroke="#5B6F85" stroke-width="1.3"/>')
            for j in range(4): s.add(f'<line x1="{hx+5+j*4}" y1="{y+6}" x2="{hx+5+j*4}" y2="{y+20}" stroke="#5B6F85" stroke-width="1.2"/>')
            s.add(f'<circle cx="{hx+12}" cy="{y+25}" r="1.6" fill="#5B6F85"/>')
    def svg(s):
        mk = ''.join(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>' for c in sorted(s.colors))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.W} {s.H}" width="{s.W}" height="{s.H}">'
                f'<defs>{mk}<filter id="sh" x="-6%" y="-6%" width="112%" height="120%"><feDropShadow dx="0" dy="1.2" stdDeviation="1.6" flood-color="#10202f" flood-opacity=".10"/></filter></defs>'
                f'<rect width="{s.W}" height="{s.H}" fill="#fff"/>' + ''.join(s.o) + '</svg>')

def new(W, H):
    c = Cv(W, H); c.colors = set(); return c

def render(c, name, outdir):
    os.makedirs(outdir, exist_ok=True)
    sv = os.path.abspath(os.path.join(outdir, name + '.svg')); open(sv, 'w').write(c.svg())
    hp = os.path.abspath(os.path.join(outdir, name + '.html'))
    open(hp, 'w').write(f'<html><body style="margin:0">{c.svg()}</body></html>')
    png = os.path.abspath(os.path.join(outdir, name + '.png'))
    os.system(f'"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu --hide-scrollbars '
              f'--force-device-scale-factor=2 --window-size={c.W},{c.H} --screenshot="{png}" "file://{hp}" >/dev/null 2>&1')
    return png
