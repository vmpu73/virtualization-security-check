"""영문과 한국어 예시 보고서와 조치 목록을 dist/sample 에 만든다. 사용: python tools/build_samples.py"""
import json, os, sys
R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path[:0] = [R + '/app', R + '/vendor']
import i18n, report, rules
r = rules.evaluate(json.load(open(R + '/demo/demo.json', encoding='utf-8')), {})
O = R + '/dist/sample/VMware-Security-Assessment-Sample-'; os.makedirs(R + '/dist/sample', exist_ok=True)
for x, m, t in (('', dict(customer='Customer (example)', target='Production (example)', org='Assessor (example)', date='2026-12-21'), i18n.T(i18n.names([json.load(open(R + '/demo/demo.json', encoding='utf-8'))]))),
                ('-Korean', dict(customer='고객사(예시)', target='운영 환경(예시)', org='점검 기관(예시)', date='2026-12-21'), None)):
    r['env'] = m['target']
    for n, f, e in (('Report', report.pdf, '.pdf'), ('Action-List', report.xlsx, '.xlsx')): b = f(r, m, t); open(O + n + x + e, 'wb').write(b); print(n + x, len(b))
