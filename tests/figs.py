"""보안 강화 그림을 한국어와 영문으로 만들어 글자 넘침을 검사하고, 눈으로 볼 HTML을 남긴다. 사용: python tests/figs.py 출력폴더 [예시 자료]"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../app')
import figs, i18n, rules
out = sys.argv[1]; d = json.load(open((sys.argv[2:] + [H + '/../demo/demo.json'])[0], encoding='utf-8')); r = rules.evaluate(d); bad = 0
for lg in ('ko', 'en'):
    F = figs.build(r, None if lg == 'ko' else i18n.T(i18n.names(d))); h = []
    for k, c in F['cv'].items():
        for b in c.bad: bad += 1; print(lg, k, b)
        if lg == 'en' and i18n.H.search(F['svg'][k]): bad += 1; print('en', k, '한글 남음', sorted(set(i18n.H.findall(F['svg'][k])))[:20])
        h.append('<h3>%s</h3>%s' % (k, F['svg'][k]))
    open('%s/figs-%s.html' % (out, lg), 'w', encoding='utf-8').write('<!doctype html><meta charset="utf-8"><body style="margin:20px;background:#fff;width:1000px">' + ''.join(h))
print('문제', bad)
