"""제품 업그레이드 파일(.vup)을 만든다. 지금 소스의 app, vendor, VERSION, THIRD-PARTY.txt 를 묶어 서명한다.
사용: python tools/build_upgrade.py 서명키파일 [출력폴더] [변경 내용 한 줄]      서명 키는 저장소와 OVA에 넣지 않는다."""
import os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/app', R + '/vendor']
import ed25519, signed, upgrade
sk = bytes.fromhex(open(sys.argv[1]).read().strip()); out = sys.argv[2] if len(sys.argv) > 2 else R + '/dist'
if ed25519.public(sk) != signed.PUB: sys.exit('서명 키가 제품에 들어 있는 공개 키와 짝이 아닙니다.')
b = upgrade.pack(R, sk, sys.argv[3] if len(sys.argv) > 3 else ''); v = open(R + '/VERSION').read().strip(); signed.unwrap(b, 'upgrade', '')
f = '%s/VMware-Security-Assessment-%s-Upgrade.vup' % (out, v); open(f, 'wb').write(b); print(f, len(b) // 1024, 'KB')
