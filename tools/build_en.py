"""번역 묶음(in-N.json 원문, out-N.json 영문)을 app/data/en.json으로 합친다. 사용: python tools/build_en.py 폴더"""
import json, os, sys, re
S = sys.argv[1]; R = os.path.dirname(os.path.abspath(__file__)) + '/../app/data/en.json'; o = json.load(open(R, encoding='utf-8')) if os.path.exists(R) else dict(text={}, js=[])
for n in '1234':
    a, b = (json.load(open('%s/%s-%s.json' % (S, x, n), encoding='utf-8')) for x in ('in', 'out')); assert a.keys() == b.keys()
    for k in a: o['text'][a[k]] = b[k]
json.dump(o, open(R, 'w', encoding='utf-8'), ensure_ascii=False, indent=0); print(len(o['text']))
