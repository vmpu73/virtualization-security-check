"""점검 기준 갱신 파일을 만든다. app/data 의 보안 권고(vmsa.json)와 CISA 악용 목록(kev.json), 새 권고 설명의 영문을 묶어 서명한다.
사용: python tools/build_baseline.py 서명키파일 [출력폴더] [이전판.vsb]      서명 키는 저장소와 OVA에 넣지 않는다.
이전 판을 주면 새로 추가된 권고와 악용 취약점을 적은 변경 내용 문서(.md)를 함께 만든다."""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R + '/app', R + '/vendor', R + '/tools']
import baseline, ed25519, i18n
sk = bytes.fromhex(open(sys.argv[1]).read().strip()); out = sys.argv[2] if len(sys.argv) > 2 else R + '/dist'
import signed
if ed25519.public(sk) != signed.PUB: sys.exit('서명 키가 제품에 들어 있는 공개 키와 짝이 아닙니다.')
L = lambda f: json.load(open(R + '/app/data/' + f, encoding='utf-8')); v, k = L('vmsa.json'), L('kev.json')
ko = {a['what'] for a in v['adv']} | {p for a in v['adv'] for p in a['prods']} | {str(r.get(x) or '') for a in v['adv'] for r in a['rows'] for x in ('f', 'on', 'fix', 'ver')}
en = {s: i18n.BASE[s] for s in ko if s in i18n.BASE}; miss = [s for s in ko if re.search('[가-힣]', s) and i18n.tr(s) == s]
if miss: sys.exit('영문이 없는 문장이 있습니다. app/data/en.json에 추가하십시오:\n' + '\n'.join(sorted(miss)))
b = baseline.pack(dict(vmsa=v, kev=k, en=en), sk); baseline.parse(b)
f = '%s/VMware-Security-Assessment-Baseline-%s.vsb' % (out, v['made'].replace('-', '')); open(f, 'wb').write(b)
import baseline_notes
old = baseline.parse(open(sys.argv[3], 'rb').read()) if len(sys.argv) > 3 else None
if old and old['vmsa']['made'] >= v['made']: sys.exit('이전 판(%s)이 새 판(%s)보다 오래되지 않았습니다.' % (old['vmsa']['made'], v['made']))
n = f[:-4] + '.md'; open(n, 'w', encoding='utf-8').write(baseline_notes.write(dict(vmsa=v, kev=k), old, b, os.path.basename(f), i18n.tr)); print(n)
print(f, len(b) // 1024, 'KB', '권고 %d건' % v['n'], 'KEV ' + k['catalogVersion'], '영문 %d문장' % len(en))
