"""사용 설명서용 화면을 단계마다 캡처한다. 누를 곳과 채울 곳에 번호를 붙인다. 예시 서버(tests/demo_server.py)가 필요하다. 사용: python tests/manual_shots.py [ko|en] …"""
import io, os, sys
from PIL import Image
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); U = 'http://127.0.0.1:8910/'; PW = 'Demo-only-2026!'
MARK = """(L)=>{document.querySelectorAll('.mk0').forEach(e=>e.remove());const root=document.querySelector('dialog[open]')||document.body;L.forEach(([s,n],k)=>{const e=typeof s==='string'?document.querySelector(s):s;if(!e){throw 'no '+s}const r=e.getBoundingClientRect(),b=document.createElement('div');b.className='mk0';
b.style.cssText=`position:fixed;z-index:99999;left:${r.left-4}px;top:${r.top-4}px;width:${r.width+8}px;height:${r.height+8}px;border:2.5px solid #d0312d;border-radius:4px;pointer-events:none;box-sizing:border-box`;const c=document.createElement('div');c.textContent=k+1;
c.style.cssText='position:absolute;left:-13px;top:-13px;width:24px;height:24px;border-radius:50%;background:#d0312d;color:#fff;font:700 14px/24px sans-serif;text-align:center';b.append(c);root.append(b)})}"""
def dm(n, t, x): return dict(name=n, type=t, status='ACTIVE', sso='vsphere.local', vc=[dict(host=x + '-vc01.example.com', ver='9.1.1.0100.25784172')], nsx=x + '-nsx.example.com', nsxver='9.1.1.0100.25762940')
def run(p, lg):
    ko = lg == 'ko'; out = R + '/docs/img/m-' + lg; os.makedirs(out, exist_ok=True); b = p.chromium.launch(channel='chrome'); bad = []
    c = b.new_context(viewport=dict(width=1280, height=800), device_scale_factor=2, accept_downloads=True); c.add_cookies([dict(name='lang', value=lg, url=U)]); g = c.new_page(); g.add_init_script("localStorage.setItem('theme','light')")
    g.on('pageerror', lambda e: bad.append(str(e))); st = dict(empty=True, job=None)
    def shot(n, marks=(), clip=None, h=800):
        g.set_viewport_size(dict(width=1280, height=h)); g.wait_for_timeout(350); g.evaluate("()=>{const t=document.getElementById('toast');if(t)t.hidden=true}"); g.evaluate(MARK, [[m, i] for i, m in enumerate(marks)])
        box = None
        if clip: r = g.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left,r.top,r.width,r.height]}", clip); m = 26; x, y = max(0, r[0] - m), max(0, r[1] - m); box = dict(x=x, y=y, width=min(1280 - x, r[2] + 2 * m), height=min(h - y, r[3] + 2 * m))
        im = Image.open(io.BytesIO(g.screenshot(clip=box))).convert('RGB'); w = min(im.width, 1700); im.resize((w, im.height * w // im.width), Image.LANCZOS).quantize(128, dither=0).save('%s/%s.png' % (out, n), optimize=True); g.evaluate(MARK, [])
    def nav(t): g.click('#nav [data-t=%s]' % t); g.wait_for_timeout(300)
    # 실제 장비가 필요한 응답만 예시로 바꾼다. 화면과 동작은 제품 그대로이다
    g.route('**/api/envs', lambda r: r.fulfill(json=[]) if st['empty'] else r.continue_())
    g.route('**/api/discover', lambda r: r.fulfill(json=dict(ver='9.1.1.0200.25801071', domains=[dm('mgmt', 'MANAGEMENT', 'm01'), dm('wld01', 'VI', 'w01')]) if r.request.post_data_json.get('pw') else dict(pin='9f3c61d2a7be4805' * 4)))
    g.route('**/api/peer', lambda r: r.fulfill(json={**r.request.post_data_json, 'pin': 'a1b27f0c93de5846' * 4, 'nsxpin': 'c3d4180fe6a25b97' * 4 if r.request.post_data_json.get('nsx') else '', 'ldappin': '1' * 64, 'mg': [{**m, 'pin': 'e5f60a1b2c3d4798' * 4} for m in r.request.post_data_json['mg']]}))
    g.route('**/api/scan/*', lambda r: r.fulfill(json={})); g.route('**/api/job/*', lambda r: r.fulfill(json=st['job']) if st['job'] else r.continue_())
    g.goto(U); g.wait_for_selector('#l1'); g.fill('#l0', 'admin'); g.fill('#l1', PW); shot('login', ['#lang', '#l0', '#l1', '#lf .bt'])
    g.click('#lf .bt'); g.wait_for_selector('.st3'); shot('first', ['#body [data-vcf]', '#body [data-ev=""]'], h=720)
    g.click('#me'); shot('menu', ['#pop [data-p=pw]', '#pop [data-p=lg]'], h=420); g.click('#pop [data-p=pw]'); g.wait_for_selector('#dk'); shot('pw', ['#dg .form', '#dk'], '#dg'); g.click('#dc')
    g.click('#body [data-ev=""]'); g.wait_for_selector('#e-name'); F = {'e-name': '운영 환경' if ko else 'Production', 'e-vc': 'vcenter.example.com', 'e-user': 'administrator@vsphere.local', 'e-nsx': 'nsx.example.com', 'e-nsxuser': 'audit'}
    g.evaluate("()=>[...document.querySelectorAll('#dg input')].map(e=>e.id)"); ids = g.evaluate("()=>[...document.querySelectorAll('#dg .form input')].map(e=>e.id)")
    for i, v in zip(ids, F.values()): g.fill('#' + i, v)
    for k, h, u in (('ops', 'operations.example.com', 'admin'), ('logs', 'logs.example.com', 'admin')):
        g.click('#mga'); r = g.locator('#mgl .mg').last; r.locator('select').select_option(k); r.locator('input').nth(0).fill(h); r.locator('input').nth(1).fill(u)
    shot('env-1', ['#dg .form', '#mgl', '#mga', '#dk'], '#dg', 900); g.click('#dk'); g.wait_for_selector('#dg .fpr'); shot('env-2', ['#dg .fpr', '#dk'], '#dg', 900); g.click('#dc')
    g.click('#body [data-vcf]'); g.fill('#v-name', '서울 VCF' if ko else 'Seoul VCF'); g.fill('#v-host', 'sddc.example.com'); g.fill('#v-user', 'admin@local'); shot('vcf-1', ['#dg .form', '#dk'], '#dg'); g.click('#dk')
    g.wait_for_selector('#v-pw'); g.fill('#v-pw', 'x' * 12); shot('vcf-2', ['#dg .fpr', '#v-pw', '#dk'], '#dg'); g.click('#dk'); g.wait_for_selector('.mg.d'); shot('vcf-3', ['.mg.d label', '.mg.d input:not([type=checkbox])', '#dk'], '#dg', 860); g.click('#dk'); g.wait_for_selector('.dm .fpr'); shot('vcf-4', ['.dm .fpr', '#dk'], '#dg', 860); g.click('#dc')
    st['empty'] = False; g.reload(); g.wait_for_selector('.kc'); nav('env'); shot('env-list', ['#body tbody tr:nth-child(1)', '#body tbody [data-ev]', '#body tbody [data-del]'], h=560)
    g.click('#envb'); shot('pick', ['#pop', '#go'], h=420); g.keyboard.press('Escape'); g.mouse.click(700, 780) if g.locator('#pop').is_visible() else None
    g.click('#go'); g.wait_for_selector('#s-pw'); g.fill('#s-pw', 'x' * 12); g.fill('#s-nsx', 'x' * 12); g.fill('#s-m0', 'x' * 12); shot('scan-1', ['#s-pw', '#s-nsx', '#s-m0', '#s-m1', '#dk'], '#dg')
    S = ['vCenter에 접속', '가상 머신 목록', 'ESX 호스트', '권한과 이벤트', 'vCenter 설정', 'vCenter 관리 화면(5480)', 'NSX 설정', '관리 제품']; sys.path.insert(0, R + '/app'); import i18n; tr = (lambda x: x) if ko else i18n.tr
    st['job'] = dict(run=True, msg=tr('ESX 호스트 10대를 읽는 중'), warn='', no=2, steps=[tr(x) for x in S]); g.click('#dk'); g.wait_for_selector('.steps'); g.wait_for_timeout(1200); shot('scan-2', ['.steps', '[data-stop]'], h=440); st['job'] = None; g.reload(); g.wait_for_selector('#nav [data-t=home]'); g.wait_for_timeout(800)
    nav('home'); shot('home', ['#body .bd > *:first-child', '#body .scv'], h=900); shot('score', ['#body .sdm', '#body table.fsc', '#body .spj'], h=1320); g.click('.sdm button >> nth=2'); g.wait_for_timeout(300); shot('score-d', ['#dr'], h=760); g.keyboard.press('Escape')
    nav('boost'); g.click('.tabs [data-sub=sol]'); g.wait_for_timeout(400); shot('boost-sol', ['#body .card'], h=1500); g.click('.tabs [data-sub=pqc]'); g.wait_for_timeout(300); shot('boost-pqc', ['#body .card'], h=1000)
    nav('boost'); g.click('.tabs [data-sub=poc]'); g.wait_for_timeout(300); shot('boost-poc', ['#body .stp', '#body tr.x'], h=1100); g.click('#body tr.x >> nth=0'); g.wait_for_timeout(300); shot('boost-poc-d', ['#dr'], h=900); g.keyboard.press('Escape')
    nav('vuln'); shot('vuln', ['#body .fl', '#body tr.x'], h=640); g.click('#body tr.x >> nth=0'); shot('vuln-d', ['#dr'], h=760); g.keyboard.press('Escape')
    nav('items'); shot('items', ['#body .fl', '#body tr.x'], h=640); g.click('#body tr.x >> nth=0'); g.wait_for_timeout(300); shot('items-d', ['#dr .ex'], h=1100); g.keyboard.press('Escape')
    nav('kisa'); shot('kisa', ['#body tr.x'], h=640); nav('path'); g.wait_for_timeout(5200); shot('sim', ['#body .smk', '#smv'], h=1250); g.click('[role=tab][data-sub=chain]'); shot('path', ['#body .card'], h=640); nav('asset'); g.click('#body tr.x >> nth=0'); shot('asset', ['#dr'], h=700); g.keyboard.press('Escape')
    nav('ask'); shot('ask', ['#body .fl', '#body .q button', '#body .q textarea'], h=640); nav('plan'); g.click('[data-s="2"]'); shot('plan', ['#body [data-s="2"]'], h=700)
    nav('report'); V = dict(customer='예시 고객사' if ko else 'Example Corp', target='운영 환경' if ko else 'Production', org='점검 담당' if ko else 'Assessment team')
    for k, v in V.items(): g.fill('#f-' + k, v)
    shot('report', ['#f-customer', '#f-lang', '[data-rp=pdf]', '[data-rp=xlsx]'], h=960)
    for k in ('pdf', 'xlsx'):
        with g.expect_download(timeout=120000) as d: g.click('[data-rp=%s]' % k)
        d.value.save_as('%s/../../../dist/_m-%s.%s' % (out, lg, k))
    nav('hist'); shot('hist', ['#base', '#body .card:nth-of-type(1)'], h=760); nav('site'); shot('site', ['#body tbody', '#body [data-open]', '#body [data-site]'], h=560); g.click('#body [data-site]')
    for k, v in dict(V, target='전체 가상화 환경' if ko else 'All environments').items(): g.fill('#g-' + k, v)
    shot('site-1', ['#dg .form', '#dk'], '#dg')
    with g.expect_download(timeout=120000) as d: g.click('#dk')
    d.value.save_as('%s/../../../dist/_m-%s-site.pdf' % (out, lg)); nav('basis'); g.click('[data-sub=rule]'); shot('basis', ['#body [data-sub=ctl]', '#body [data-sub=rule]'], h=760); nav('audit'); shot('audit', [], h=480)
    nav('env'); g.click('#body tbody [data-del]'); g.wait_for_selector('#dk'); shot('del', ['#dk'], '#dg'); g.click('#dc'); b.close(); print(lg, len(os.listdir(out)), '오류', bad)
    import pymupdf
    def sheet(src, pages, n):      # 만든 보고서의 쪽을 나란히 둔다
        d = pymupdf.open(src); P = [Image.open(io.BytesIO(d[i].get_pixmap(dpi=110).tobytes())).convert('RGB') for i in pages if i < len(d)]; w, h = P[0].size; im = Image.new('RGB', (len(P) * (w + 24) + 24, h + 48), '#d9dee3')
        for i, q in enumerate(P): im.paste(q, (24 + i * (w + 24), 24))
        im.resize((1700, im.height * 1700 // im.width), Image.LANCZOS).quantize(128, dither=0).save('%s/%s.png' % (out, n), optimize=True)
    sheet(R + '/dist/_m-%s.pdf' % lg, (0, 2, 3), 'pdf'); k = next(i for i, q in enumerate(pymupdf.open(R + '/dist/_m-%s.pdf' % lg)) if ('제안 실행 계획' if ko else 'Action plan for the proposals') in q.get_text()); sheet(R + '/dist/_m-%s.pdf' % lg, (k, k + 1, k + 2), 'pdf-plan'); sheet(R + '/dist/_m-%s-site.pdf' % lg, (0, 1, 3), 'site-2')
with sync_playwright() as p:
    for lg in sys.argv[1:] or ('ko', 'en'): run(p, lg)
