"""예시 보고서와 조치 목록을 dist/sample 에 만든다. 사용: python tools/build_samples.py"""
import json, os, sys
R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path[:0] = [R + '/app', R + '/vendor']
import report, rules
r = rules.evaluate(json.load(open(R + '/demo/demo.json', encoding='utf-8')), {}); r['env'] = '운영 환경(예시)'
m = dict(customer='고객사(예시)', target='운영 환경(예시)', org='점검 기관(예시)', date='2026-12-21'); O = R + '/dist/sample/VMware-Security-Assessment-Sample-'; os.makedirs(R + '/dist/sample', exist_ok=True)
for n, f in (('Report.pdf', report.pdf), ('Action-List.xlsx', report.xlsx)): b = f(r, m); open(O + n, 'wb').write(b); print(n, len(b))
