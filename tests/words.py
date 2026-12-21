"""보고서 표에서 낱말이 중간에 끊기거나 결과 표시가 칸을 넘는 곳을 찾는다. 사용: python tests/words.py 수집결과.json"""
import json, os, re, sys
R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path[:0] = [R + '/app', R + '/vendor']
import i18n, report, rules
from playwright.sync_api import sync_playwright
d = json.load(open(sys.argv[1], encoding='utf-8')); r = rules.evaluate(d, {}); r['env'] = 'Production'; m = dict(customer='Customer', target='Production', org='Assessor', date='2026-12-21'); n = 0
css = open(R + '/app/report.py', encoding='utf-8').read(); g = [float(x) for x in re.findall(r'[\d.]+', re.search(r'@page\{[^}]*margin:([^;}]*)', css)[1])]; w = 210 - 2 * (g[1] if len(g) > 1 else g[0])
JS = """()=>{const o={};for(const e of document.querySelectorAll('td,th')){const k=document.createTreeWalker(e,4);let t;while(t=k.nextNode()){for(const m of t.data.matchAll(/[A-Za-z가-힣]+/g)){const q=document.createRange();q.setStart(t,m.index);q.setEnd(t,m.index+m[0].length);const y=new Set([...q.getClientRects()].map(x=>Math.round(x.top)));if(y.size>1)o[m[0]+' <'+e.closest('table').querySelector('tr').innerText.replace(/\\s+/g,' ').slice(0,60)+'>']=1}}}for(const e of document.querySelectorAll('td .t,th .t')){const c=e.closest('td,th'),z=c.getBoundingClientRect().right-parseFloat(getComputedStyle(c).paddingRight);if(e.getBoundingClientRect().right>z+1)o['칸 넘침 '+e.textContent+' <'+c.closest('table').querySelector('tr').innerText.replace(/\\s+/g,' ').slice(0,60)+'>']=1}return Object.keys(o)}"""
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); c = b.new_page(viewport=dict(width=round(w * 96 / 25.4), height=1000)); c.emulate_media(media='print')
    for lg, t in (('en', i18n.T(i18n.names([d]))), ('ko', None)):
        for h in (report.page(r, m), report.site([('Production', '', r), ('Seoul VCF mgmt', 'Seoul VCF', r), ('Seoul VCF wld01', 'Seoul VCF', r)], m)):
            c.set_content(t.html(h) if t else h); q = c.evaluate(JS); n += len(q); print(lg, len(q)); print('\n'.join(q[:40]))
    b.close()
print('FAIL', n)
