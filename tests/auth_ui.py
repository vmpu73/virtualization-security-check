"""2단계 인증 화면 시험. 임시 서버를 띄워 브라우저로 처음 설정부터 사용자 추가, 다시 로그인까지 한다. 사용: python tests/auth_ui.py 출력폴더 [en|ko]"""
import os, subprocess, sys, tempfile, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); D = tempfile.mkdtemp(prefix='vmsec-ui-'); PORT = '8932'; out = sys.argv[1]; lg = (sys.argv[2:] + ['en'])[0]
ENV = dict(os.environ, SC_DATA=D, SC_PORT=PORT, SC_MFA='1'); sys.path[:0] = [HERE + '/../app', HERE + '/../vendor']; os.environ['SC_DATA'] = D
P = subprocess.Popen([sys.executable, HERE + '/../app/server.py'], env=ENV); import server as S
PW, UPW, UPW2 = 'Test-only-2026!', 'First-only-2026!', 'Mine-only-2026!'; U = 'http://127.0.0.1:' + PORT; bad = []; time.sleep(1.5)
nxt = lambda sec: S.totp(sec, int(time.time() // 30) + 1)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome'); c = b.new_context(viewport=dict(width=1440, height=900), locale='ko-KR'); c.add_cookies([dict(name='lang', value=lg, url=U)]); g = c.new_page()
        g.on('pageerror', lambda e: bad.append('오류 ' + str(e))); g.on('console', lambda m: bad.append('콘솔 ' + m.text) if m.type == 'error' and '40' not in m.text else None)
        def shot(n):
            g.wait_for_timeout(300)
            if lg == 'en' and g.evaluate("()=>/[가-힣]/.test(document.body.innerText.replace(/한국어(로 보기)?/g,''))"): bad.append(n + ' 한글 남음')
            if g.evaluate("()=>document.documentElement.scrollWidth-innerWidth") > 0 or g.evaluate("()=>/undefined|NaN|\\[object/.test(document.body.innerText)"): bad.append(n + ' 넘침 또는 빈 값')
            g.screenshot(path='%s/%s.png' % (out, n))
        g.goto(U); g.wait_for_selector('#l1'); g.fill('#l1', PW); g.fill('#l2', PW); g.click('#lf .bt'); g.wait_for_selector('#m-q svg'); shot('mfa-enroll')
        sec = g.inner_text('#nf .key').replace(' ', ''); g.fill('#m-c', '000000'); g.click('#nf .bt'); g.wait_for_function("()=>document.getElementById('n-e').textContent"); shot('mfa-wrong')
        g.fill('#m-c', S.totp(sec, int(time.time() // 30))); g.click('#nf .bt'); g.wait_for_selector('#nav [data-t=users]'); g.click('#nav [data-t=users]'); g.wait_for_selector('#body table'); shot('users')
        g.click('[data-ua=add]'); g.fill('#u-n', 'kim'); g.fill('#u-p', UPW); g.fill('#u-c', UPW); shot('user-add'); g.click('#dk'); g.wait_for_selector('[data-un=kim]'); shot('users-2')
        g.click('[data-ua=mfa][data-un=kim]'); shot('user-mfa-reset'); g.click('#dc')
        g.click('#me'); shot('me-menu'); g.click('#pop [data-p=mf]'); g.fill('#m-o', nxt(sec)); g.click('#dk'); g.wait_for_selector('#dg #m-q svg'); shot('mfa-again'); sec = g.inner_text('#dg .key').replace(' ', ''); g.fill('#m-c', S.totp(sec, int(time.time() // 30))); g.click('#dk'); g.wait_for_timeout(500)
        g.click('#me'); g.click('#pop [data-p=out]'); g.wait_for_selector('#l0:visible'); g.fill('#l0', 'admin'); g.fill('#l1', PW); g.click('#lf .bt'); g.wait_for_selector('#l3:visible'); shot('login-code')
        g.fill('#l3', nxt(sec)); g.click('#lf .bt'); g.wait_for_selector('#nav'); g.click('#me'); g.click('#pop [data-p=out]'); g.wait_for_selector('#l0:visible')
        g.fill('#l0', 'kim'); g.fill('#l1', UPW); g.click('#lf .bt'); g.wait_for_selector('#n-o'); shot('first-pw'); g.fill('#n-o', UPW); g.fill('#n-p', UPW2); g.fill('#n-c', UPW2); g.click('#nf .bt'); g.wait_for_selector('#l0:visible')
        g.fill('#l0', 'kim'); g.fill('#l1', UPW2); g.click('#lf .bt'); g.wait_for_selector('#m-q svg'); us = g.inner_text('#nf .key').replace(' ', ''); g.fill('#m-c', S.totp(us, int(time.time() // 30))); g.click('#nf .bt'); g.wait_for_selector('#nav')
        if g.query_selector('#nav [data-t=users]'): bad.append('점검 담당자에게 사용자 메뉴가 보임')
        if g.inner_text('#me span') != 'kim': bad.append('계정 이름 표시')
        shot('operator'); b.close()
finally: P.terminate()
print('문제', len(bad)); print('\n'.join(bad))
