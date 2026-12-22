# -*- coding: utf-8 -*-
"""Assistant가 제품 사용법과 점검 기준을 설명할 때 읽는 자료(app/data/guide.json)를 설명서에서 만든다.
설명서(docs/*.md)를 고치면 다시 실행한다: python tools/build_guide.py
절 하나 = dict(t=제목, x=본문). 그림은 빼고 표는 줄마다 "머리글: 값"으로 풀어 쓴다. 점검기준서의 부록(전체 목록)은 넣지 않는다(화면과 질문으로 찾는다)."""
import json, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = dict(ko=[('소개', '소개서.md'), ('점검 기준', '점검기준서.md'), ('사용법', '운영활용가이드.md'), ('설치', '설치구성가이드.md')], en=[('User guide', 'User-Guide.md'), ('Installation', 'Installation-Guide.md')])
def clean(L):
    o = []; head = None
    for s in L:
        s = s.rstrip()
        if s.startswith('!['): continue
        if s.startswith('|'):
            c = [x.strip() for x in s.strip('|').split('|')]
            if all(re.fullmatch(r':?-+:?', x) for x in c): continue
            if head is None: head = c; continue
            o.append('- ' + ', '.join('%s: %s' % (h, v) if h else v for h, v in zip(head, c) if v)); continue
        head = None; s = re.sub(r'\*\*|`', '', s); s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)
        if s.strip(): o.append(s)
    return '\n'.join(o)
def parts(doc, f):
    o = []; h2 = ''; t = ''; buf = []
    def flush():
        x = clean(buf)
        if t and len(x) > 40: o.append(dict(t='%s > %s' % (doc, t), x=x[:2400]))
    for s in open(os.path.join(R, 'docs', f), encoding='utf-8').read().split('\n'):
        m = re.match(r'(#{2,4}) (.+)', s)
        if m:
            flush(); buf = []; n = re.sub(r'^[\d-]+\.? ', '', m[2]).strip()
            if n.startswith(('부록', 'Appendix')): t = ''; h2 = ''; continue
            if len(m[1]) == 2: h2 = n; t = n
            else: t = ('%s > %s' % (h2, n)) if h2 else ''
        elif t: buf.append(s)
    flush(); return o
def gloss(k, doc):      # 용어 풀이(app/data/glossary.<언어>.md). 절 제목의 괄호 안은 같은 뜻으로 묻는 말
    o = []
    for b in open(os.path.join(R, 'app/data/glossary.%s.md' % k), encoding='utf-8').read().split('\n## ')[0:]:
        t, _, x = b.lstrip('# ').partition('\n')
        if x.strip(): o.append(dict(t='%s > %s' % (doc, t.strip()), x=x.strip()))
    return o
G = {k: gloss(k, '용어' if k == 'ko' else 'Glossary') + [p for doc, f in v for p in parts(doc, f)] for k, v in SRC.items()}
json.dump(G, open(os.path.join(R, 'app/data/guide.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print({k: (len(v), sum(len(p['x']) for p in v)) for k, v in G.items()})
