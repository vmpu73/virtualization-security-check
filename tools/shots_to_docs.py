"""tests/shots.py 결과를 문서 그림(docs/img/ui-*.png)으로 줄인다. 사용: python tools/shots_to_docs.py 캡처폴더"""
import os, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for n in 'home hist vuln vuln-d items items-d kisa path asset-d plan ask report basis env-new scan login'.split():
    im = Image.open('%s/%s.png' % (sys.argv[1], n)).convert('RGB'); im = im.crop((0, 0, im.width, min(im.height, int(im.width * .83)))); im.resize((1600, im.height * 1600 // im.width), Image.LANCZOS).quantize(200, dither=0).save(R + '/docs/img/ui-%s.png' % n, optimize=True)
