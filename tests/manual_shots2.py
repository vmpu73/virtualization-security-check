"""설명서 그림(시스템, 보고서 스타일, Assistant, Avi 등록). 예시 서버(tests/demo_server.py 8910)가 떠 있어야 한다. 갱신 파일 확인 창까지 찍으려면 VSB에 기준일이 더 새로운 .vsb 경로를 준다. 사용: python tests/manual_shots2.py ko en"""
import io, os, sys
from PIL import Image
from playwright.sync_api import sync_playwright
H = os.path.dirname(os.path.abspath(__file__)); U = 'http://127.0.0.1:8910'
Q = dict(ko=['VMSA-2026-0006이 뭐야? 우리 환경에 해당돼?', '무엇부터 조치해야 해?'], en=['Does VMSA-2026-0006 affect this environment?', 'What should I fix first?'])
with sync_playwright() as p:
    b = p.chromium.launch()
    for lg in sys.argv[1:]:
        out = H + '/../docs/img/m-' + lg; errs = []
        c = b.new_context(viewport=dict(width=1280, height=800), device_scale_factor=2); c.add_cookies([dict(name='lang', value=lg, url=U)]); g = c.new_page(); g.add_init_script("localStorage.setItem('theme','light')")
        g.on('console', lambda m: m.type == 'error' and errs.append(m.text)); g.on('pageerror', lambda e: errs.append(str(e)))
        def shot(n, h=800):
            g.set_viewport_size(dict(width=1280, height=h)); g.wait_for_timeout(500); g.evaluate("()=>{const t=document.getElementById('toast');if(t)t.hidden=true}")
            im = Image.open(io.BytesIO(g.screenshot())).convert('RGB'); im.resize((1700, im.height * 1700 // im.width), Image.LANCZOS).quantize(128, dither=0).save('%s/%s.png' % (out, n), optimize=True)
        g.goto(U + '/'); g.fill('#l0', 'admin'); g.fill('#l1', 'Demo-only-2026!'); g.press('#l1', 'Enter'); g.wait_for_selector('#nav button'); g.wait_for_timeout(800)
        g.click('#nav button[data-t=system]'); g.wait_for_selector('[data-up]'); shot('system', 640)
        AI = g.evaluate("fetch('/api/model',{method:'POST',headers:{'X-Scan':'1','Content-Type':'application/json'},body:JSON.stringify({do:'on'})}).then(r=>r.ok)")      # 모델 팩이 설치된 예시 서버면 내장 AI를 켜고 찍는다
        if os.environ.get('VSB'):
            with g.expect_file_chooser() as fc: g.click('[data-bs=put]')
            fc.value.set_files(os.environ['VSB']); g.wait_for_selector('#dc'); shot('base-dlg', 640); g.click('#dc')
        g.click('#nav button[data-t=report]'); g.wait_for_selector('.stp'); g.click('[data-sty=f-style][data-v=teal]'); shot('style', 760)
        g.click('#ask'); g.wait_for_selector('#asq'); g.fill('#asq', Q[lg][0]); g.press('#asq', 'Enter'); g.wait_for_selector('#asq:not([disabled])'); g.wait_for_timeout(900); AI and g.wait_for_selector('.ai:not(.w)', timeout=180000); g.evaluate("document.getElementById('asl').scrollTop=0"); shot('assist', 900)
        g.fill('#asq', Q[lg][1]); g.press('#asq', 'Enter'); g.wait_for_selector('#asq:not([disabled])'); g.wait_for_timeout(900); AI and g.locator('.ai:not(.w)').nth(1).wait_for(timeout=180000); g.set_viewport_size(dict(width=1280, height=900)); g.evaluate("(a=>a[a.length-1].scrollIntoView())(document.querySelectorAll('.aq'))"); shot('assist-2', 900)
        g.click('[data-asx]'); g.click('#nav button[data-t=system]'); g.wait_for_selector('[data-as=cfg]'); g.set_viewport_size(dict(width=1280, height=760)); g.evaluate("document.querySelector('[data-as=cfg]').closest('section').scrollIntoView({block:'end'})"); shot('ai-pack', 760); g.click('[data-as=cfg]'); g.wait_for_selector('#a-url'); shot('assist-cfg', 640); g.click('#dc')
        g.goto(U + '/'); g.wait_for_selector('#nav button'); g.click('#nav button[data-t=env]'); g.wait_for_timeout(600); g.click('[data-ev]'); g.wait_for_selector('#mga'); g.click('#mga'); g.locator('#dg select').last.select_option('avi'); g.click('#dt'); shot('env-avi', 760)
        print(lg, 'console errors', errs); c.close()
    b.close()
