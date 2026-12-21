"""영문 화면에 한글이 남는지, 한글 이름은 그대로 두는지 확인한다. 사용: python tests/lang.py 수집결과.json"""
import json, os, re, sys, io, collections
R = os.path.dirname(os.path.abspath(__file__)) + '/../'; sys.path[:0] = [R + 'app', R + 'vendor']; sys.dont_write_bytecode = True
import i18n, rules, report
d = json.load(open(sys.argv[1], encoding='utf-8')); r = rules.evaluate(d, {}); keep = i18n.names(d); T = i18n.T(keep); H = i18n.H; bad = collections.OrderedDict(); n = [0, 0]
def ok(t, c, x=''): n[0 if c else 1] += 1; print('PASS' if c else 'FAIL', t, '' if c else x)
def scan(o, p=''):
    if isinstance(o, dict): [scan(v, p + '.' + str(k)) for k, v in o.items()]
    elif isinstance(o, (list, tuple)): [scan(v, p) for v in o]
    elif isinstance(o, str) and H.search(T.r.sub('', o) if T.r else o): bad.setdefault(o, p)
e = T.walk(r); scan(e); ok('결과에 한글 없음', not bad, '%d개 %s' % (len(bad), list(bad.items())[:int((sys.argv[2:] + [12])[0])]))
for f in ('app.js', 'index.html'):
    s = i18n.source(open(R + 'app/' + f, encoding='utf-8').read()).replace('한국어로 보기', '').replace('한국어', ''); z = set(re.findall(r'[^\n]{0,30}[가-힣]+[^\n]{0,20}', s)); ok(f + '에 한글 없음', not z, list(z)[:10])
h = T.html(report.page(r, dict(customer='고객 A', target='T', org='O', date='2026-12-21')).replace('고객 A', 'A')); z = set(re.findall(r'[^\n]{0,40}[가-힣]+[^\n]{0,20}', h)); ok('PDF에 한글 없음', not z, list(z)[:10])
m = dict(customer='A', target='T', org='O', date='2026-12-21'); h = T.html(report.site([('E1', 'G', r), ('E2', '', r)], m)); z = set(re.findall(r'[^\n]{0,40}[가-힣]+[^\n]{0,20}', h)); ok('통합 보고서에 한글 없음', not z, list(z)[:10])
from openpyxl import load_workbook
W = load_workbook(io.BytesIO(report.xlsx(r, dict(customer='A', target='T', org='O', date='2026-12-21'), T))); z = {c.value for s in W for q in s.iter_rows() for c in q if isinstance(c.value, str) and H.search(c.value)} | {s.title for s in W if H.search(s.title)} | {v.formula1 for s in W for v in s.data_validations.dataValidation if H.search(v.formula1)}; ok('Excel에 한글 없음', not z, list(z)[:10])
k = i18n.T(['백업서버-01', '운영 클러스터']); ok('장비 이름은 그대로', k('백업서버-01: 켜짐') == '백업서버-01: On' and '운영 클러스터' in k('운영 클러스터 · 중지'), k('백업서버-01: 켜짐'))
F = re.compile(r'%[ds]'); ok('서식 개수 일치', all(len(F.findall(a)) == len(re.findall(r'%(?:\d\$)?[ds]', b)) for a, b in i18n.EN.items()))
print('PASS %d FAIL %d' % tuple(n)); sys.exit(n[1] > 0)
