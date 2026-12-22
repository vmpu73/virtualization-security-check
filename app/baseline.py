# -*- coding: utf-8 -*-
"""점검 기준 갱신. 보안 권고(VMSA)와 CISA 악용 목록을 새 판으로 바꾼다. 인터넷 없이 쓰므로 서명된 파일 하나를 관리자가 올린다.
서명이 맞지 않거나, 지금 쓰는 판보다 새롭지 않거나, 형식이 다르면 받지 않는다. 보안 설정 통제는 판정 코드와 묶여 있어 제품 버전으로만 바뀐다."""
import datetime as dt, json, os, re, zlib
import advisories, i18n, signed
FILE, FMT, LIMIT, OLD = 'baseline.vsb', 1, 64 << 20, 60      # OLD: 기준일에서 이 날수가 지나면 갱신을 권한다
Bad = signed.Bad
DATE = re.compile(r'\d{4}-\d\d-\d\d')
def pack(d, sk):
    """갱신 파일을 만든다(배포자용). d = dict(vmsa, kev, en)"""
    p = zlib.compress(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode(), 9)
    return signed.wrap('baseline', p, sk, made=d['vmsa']['made'])
def parse(raw):
    """파일을 확인하고 내용을 돌려준다. 문제가 있으면 Bad"""
    p = signed.unwrap(raw, 'baseline', '점검 기준 갱신')
    try:
        z = zlib.decompressobj(); b = z.decompress(p, LIMIT)
        if z.unconsumed_tail: raise ValueError
        d = json.loads(b); v, k, en = d['vmsa'], d['kev'], d.get('en') or {}
        ok = (DATE.fullmatch(v['made']) and isinstance(v['vc'], dict) and v['adv'] and v['n'] == len(v['adv'])
              and all(re.fullmatch(r'VMSA-\d{4}-\d{4}(\.\d+)?', a['id']) and DATE.fullmatch(a['date']) and isinstance(a['what'], str) and isinstance(a['prods'], list) and isinstance(a['rows'], list)
                      and all(isinstance(r['f'], str) and isinstance(r['ver'], str) and isinstance(r['cves'], list) for r in a['rows']) for a in v['adv'])
              and all(isinstance(x['build'], int) and isinstance(x['ver'], str) for x in v['vc'].values())
              and isinstance(k['catalogVersion'], str) and k['vulnerabilities'] and all(isinstance(x['cveID'], str) and isinstance(x['dateAdded'], str) and isinstance(x['knownRansomwareCampaignUse'], str) for x in k['vulnerabilities'])
              and isinstance(en, dict) and all(isinstance(a, str) and isinstance(b, str) for a, b in en.items()))
        if not ok: raise ValueError
    except Bad: raise
    except Exception: raise Bad('파일 내용의 형식이 맞지 않습니다.')
    return d
def use(d=None):
    if d: advisories.use(d['vmsa'], d['kev']); i18n.extend(d.get('en'))
    else: advisories.use(); i18n.extend()
def load(folder):
    """시작할 때 저장된 갱신 파일을 다시 확인해서 쓴다. 제품에 포함된 판이 더 새로우면 쓰지 않는다. 쓰지 못한 이유를 돌려준다."""
    try: raw = open(os.path.join(folder, FILE), 'rb').read()
    except FileNotFoundError: return ''
    try: d = parse(raw)
    except Bad as x: return str(x)
    if d['vmsa']['made'] <= advisories.BUILTIN: return '제품에 포함된 판이 더 새롭습니다.'
    use(d); return ''
def put(folder, raw):
    d = parse(raw)
    if d['vmsa']['made'] <= advisories.DB['made']: raise Bad('지금 쓰는 기준(%s)보다 새롭지 않은 파일(%s)입니다.' % (advisories.DB['made'], d['vmsa']['made']))
    t = os.path.join(folder, FILE + '.new'); h = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(h, 'wb') as q: q.write(raw); q.flush(); os.fsync(q.fileno())
    os.replace(t, os.path.join(folder, FILE)); use(d); return info()
def drop(folder):
    """갱신 파일을 치우고 제품에 포함된 판으로 되돌린다. 치운 파일은 이름을 바꿔 한 개만 남긴다."""
    f = os.path.join(folder, FILE)
    if os.path.exists(f): os.replace(f, f + '.removed')
    use(); return info()
def info(today=None):
    m = advisories.DB['made']; age = ((today or dt.date.today()) - dt.date.fromisoformat(m)).days
    return dict(made=m, n=advisories.DB['n'], kev=advisories.KEVDATE, builtin=advisories.BUILTIN, updated=m != advisories.BUILTIN, age=age, old=age > OLD, limit=OLD)
