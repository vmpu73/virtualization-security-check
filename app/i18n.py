# -*- coding: utf-8 -*-
"""화면, 결과, 보고서의 언어. 판정은 한국어 원문으로 하고 내보낼 때만 data/en.json(원문 → 영문)으로 바꾼다.
장비에서 읽은 이름과 사용자가 입력한 글은 바꾸지 않는다."""
import functools, html, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); H = re.compile('[가-힣]'); LANGS = ('en', 'ko'); DEFAULT = 'en'
_d = json.load(open(os.path.join(HERE, 'data/en.json'), encoding='utf-8')); EN, JS = _d['text'], _d['js']
EN.update({k.replace(' — ', ': '): v for k, v in EN.items() if ' — ' in k})      # 보고서는 줄표를 콜론으로 바꿔 쓴다
PH = re.compile(r'%[ds%]')
def _tpl():
    o = []
    for k in EN:
        if not re.search('%[ds]', k): continue
        p, i = '', 0
        for m in PH.finditer(k): p += re.escape(k[i:m.start()]) + {'%d': r'(-?[\d,]+)', '%s': '((?!— )(?:(?! — |: ).)+?)', '%%': '%'}[m[0]]; i = m.end()
        o.append((-len(H.findall(k)), re.compile(p + re.escape(k[i:]), re.S), k))
    return [(r, k) for _, r, k in sorted(o, key=lambda x: x[0])]
TPL = _tpl(); BASE = dict(EN); SEP = re.compile(r' — |; |\n| · |\. |, |: | \(|(?<=[)\d%])(?= )'); SEG = re.compile('|'.join(re.escape(k) for k in sorted((k for k in EN if '%' not in k and len(k) > 1), key=len, reverse=True)))
def _seg(): return re.compile('|'.join(re.escape(k) for k in sorted((k for k in EN if '%' not in k and len(k) > 1), key=len, reverse=True)))
def extend(d=None):
    """점검 기준 갱신 파일에 든 영문(원문 → 영문)을 더한다. 제품에 포함된 문장은 바꾸지 않는다. 값을 주지 않으면 처음 상태로 되돌린다."""
    global TPL, SEG
    EN.clear(); EN.update(BASE); EN.update({k: v for k, v in (d or {}).items() if k not in BASE and '%' not in k}); TPL = _tpl(); SEG = _seg(); tr.cache_clear()
def _fill(en, a):
    if re.search(r'%\d\$', en): return re.sub(r'%(\d)\$[ds]', lambda m: a[int(m[1]) - 1], en).replace('%%', '%')
    it = iter(a); return PH.sub(lambda m: '%' if m[0] == '%%' else next(it), en)
@functools.lru_cache(maxsize=60000)
def tr(s, deep=True):
    """원문 → 영문. deep=False면 서식에 끼운 값(사용자가 정한 이름 등)과 모르는 글은 그대로 둔다"""
    if not H.search(s): return s
    t = s.strip()
    if t != s: i = s.index(t); return s[:i] + tr(t, deep) + s[i + len(t):]
    if t in EN: return EN[t]
    if '\n' in t and deep: return '\n'.join(tr(x) for x in t.split('\n'))      # 여러 줄은 줄마다 옮긴다
    g = re.fullmatch(r'(\d+\) )(.+)', t) if deep else None
    if g: return g[1] + tr(g[2])      # '1) 문장'처럼 번호를 붙인 줄
    for r, k in TPL:
        m = r.fullmatch(t)
        if m and (deep or not any(H.search(x) and '%' not in k for x in m.groups())): return _fill(EN[k], [tr(x, deep) if deep else EN.get(x, x) for x in m.groups()])
    if not deep:      # 감사 기록: '환경 저장: 이름'처럼 앞부분만 바꾼다
        a, q, b = t.partition(': '); return EN.get(a, a) + q + b if q else s
    g = re.fullmatch(r'(.*?)(\s*)\(([^()]*)\)', t, re.S)
    if g:
        x, y = tr(g[1]) if g[1] else '', tr(g[3])
        if not H.search(x + y): return x + g[2] + '(' + y + ')'
    g = re.fullmatch(r'([^()]*?)(\s*)\((.*\(.*\).*)\)', t, re.S)      # 괄호 안에 괄호가 있는 값
    if g:
        x, y = tr(g[1]) if g[1] else '', tr(g[3])
        if not H.search(x + y): return x + g[2] + '(' + y + ')'
    c = [m.start() for m in SEP.finditer(t)]
    for i in reversed(c):      # 앞쪽이 가장 길게 맞는 자리에서 나눈다
        m = SEP.match(t, i); a = t[:i] + ('.' if m[0] == '. ' else '')
        x = tr(a) if a in EN or not H.search(a) or any(r.fullmatch(a) for r, _ in TPL) else None
        if x is not None and not H.search(x):
            y = tr(t[m.end():])
            if x.endswith(':') and m[0] in (' — ', ': '): x = x[:-1]
            if not H.search(y): return x + ' ' + y if m[0] == '. ' else x + m[0] + y
    y = re.sub(r'  +', ' ', SEG.sub(lambda m: EN[m[0]], t))
    if not H.search(y): return y
    for i in c:
        m = SEP.match(t, i); x, z = tr(t[:i]), tr(t[m.end():])
        if not H.search(x + z): return x + m[0] + z
    return y
def names(o, out=None):
    """수집한 값에 들어 있는 한글 이름(VM, 클러스터, 계정 등)"""
    out = set() if out is None else out
    if isinstance(o, dict):
        for k, v in o.items(): names(k, out); names(v, out)
    elif isinstance(o, (list, tuple, set)):
        for v in o: names(v, out)
    elif isinstance(o, str) and H.search(o) and o not in EN: out.add(o)
    return out
class T:
    """keep에 있는 이름은 바꾸지 않는 번역기"""
    def __init__(s, keep=()): s.k = sorted((x for x in keep if x and H.search(x) and x not in EN), key=len, reverse=True); s.r = re.compile('|'.join(map(re.escape, s.k))) if s.k else None
    def __call__(s, x):
        if not isinstance(x, str) or not H.search(x): return x
        if not s.r or not s.r.search(x): return tr(x)
        a = []; m = s.r.sub(lambda q: a.append(q[0]) or '%d' % (len(a) - 1), x); return re.sub('(\\d+)', lambda q: a[int(q[1])], tr(m))
    def walk(s, o, skip=()):
        if isinstance(o, dict): return {k: v if k in skip else s.walk(v, skip) for k, v in o.items()}
        if isinstance(o, (list, tuple)): return [s.walk(v, skip) for v in o]
        return s(o)
    def html(s, t):
        """HTML의 글과 CSS의 따옴표 안 글만 바꾼다"""
        def f(m):
            if m[1]: return re.sub(r'"([^"]*[가-힣][^"]*)"', lambda q: '"%s"' % s(q[1]), m[1])
            if m[2]: return m[2]
            return html.escape(s(html.unescape(m[3])), quote=False)
        return re.sub(r'(<style.*?</style>)|(<[^>]+>)|([^<]+)', f, t, flags=re.S).replace('lang="ko"', 'lang="en"')
def source(t):
    """app.js: 문장 조각을 바꾼 화면 코드를 만든다"""
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    for a, b in JS: t = t.replace(a, b)
    esc = lambda s: s.replace('\\', '\\\\').replace("'", "\\'").replace('`', '\\`').replace('${', '\\${')
    return re.sub(r"[^'`<>{}$\"\n]*[가-힣][^'`<>{}$\"\n]*", lambda m: (lambda s: s if s.strip() not in EN else s[:len(s) - len(s.lstrip())] + esc(EN[s.strip()]) + s[len(s.rstrip()):])(m[0]), t)
