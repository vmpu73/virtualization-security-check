"""예시 서버 화면을 모두 열어 캡처하고 오류 · 가로 넘침을 검사한다. 사용: python tests/shots.py 출력폴더 [dark|light] [너비] [en|ko]"""
import sys
from playwright.sync_api import sync_playwright
out, th, w = sys.argv[1], (sys.argv[2:] + ['dark'])[0], int((sys.argv[3:] + ['1440'])[0]); bad = []; lg = (sys.argv[4:] + ['en'])[0]
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); c = b.new_context(viewport=dict(width=w, height=900), device_scale_factor=1.5 if w > 1200 else 1, locale='ko-KR'); c.add_cookies([dict(name='lang', value=lg, url='http://127.0.0.1:8910')]); g = c.new_page()
    g.on('pageerror', lambda e: bad.append('오류 ' + str(e))); g.on('console', lambda m: bad.append('콘솔 ' + m.text) if m.type == 'error' and '401' not in m.text else None)
    g.goto('http://127.0.0.1:8910/'); g.evaluate("t=>localStorage.setItem('theme',t)", th); g.reload(); g.wait_for_selector('#l1'); g.wait_for_timeout(400); g.screenshot(path=out + '/login.png')
    g.fill('#l0', 'admin'); g.fill('#l1', 'Demo-only-2026!'); g.click('#lf .bt'); g.wait_for_selector('.kc')
    def shot(n, full=True):
        g.wait_for_timeout(250); o = g.evaluate("()=>[document.documentElement.scrollWidth-innerWidth,document.body.innerText.match(/undefined|NaN|\\[object/g)]")
        if lg == 'en' and g.evaluate("()=>/[가-힣]/.test(document.getElementById('app').innerText.replace(/한국어|운영 환경\\(예시\\)/g,''))"): bad.append(n + ' 한글 남음')
        if o[0] > 0 or o[1]: bad.append('%s %s' % (n, o))
        cl = g.evaluate("()=>[...document.querySelectorAll('#body *,#dr *')].filter(e=>e.children.length==0&&e.className!='vh'&&e.offsetWidth&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).overflow!='visible').map(e=>e.className+':'+e.textContent.slice(0,30)).slice(0,5)")
        if cl: bad.append(n + ' 잘림 ' + str(cl))
        g.screenshot(path=out + '/%s.png' % n, full_page=full)
    for t in ('home', 'hist', 'vuln', 'items', 'kisa', 'path', 'asset', 'plan', 'boost', 'ask', 'report', 'basis', 'env', 'audit'):
        g.click('#nav [data-t=%s]' % t); shot(t, t in ('home', 'hist', 'path', 'report', 'env', 'plan', 'boost'))
        if t in ('vuln', 'items', 'kisa', 'asset'): g.click('#body tr.x >> nth=0'); shot(t + '-d', False); g.keyboard.press('Escape')
        if t == 'basis':
            for s in ('ctl', 'adv', 'rule'): g.click('[data-sub=%s]' % s); shot('basis-' + s, False)
        if t == 'asset': g.click('[data-sub=VM]'); shot('asset-vm', False)
        if t == 'plan': g.click('[data-s="2"]'); shot('plan-2', False)
        if t == 'boost':
            g.click('[data-sub="cfg:C"]'); shot('boost-cfg'); g.click('#body tr.x >> nth=0'); shot('boost-cap-d', False); g.keyboard.press('Escape')
            g.click('.tabs [data-sub=cap]'); shot('boost-cap', False); g.click('.tabs [data-sub=road]'); shot('boost-road'); g.click('#body tr.x >> nth=0'); shot('boost-m-d', False); g.keyboard.press('Escape')
        if t == 'env': g.click('#body [data-ev=""]'); shot('env-new', False); g.click('#dc'); g.click('#go'); shot('scan', False); g.click('#dc'); g.click('#envb'); shot('envs', False); g.click('#envb')
    b.close()
print('문제', len(bad)); print('\n'.join(bad))
