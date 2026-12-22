# -*- coding: utf-8 -*-
"""VMSA 대조. 권고 원문의 수정 버전 표(data/vmsa.json, 2020년 이후 전체)와 설치된 제품 버전을 비교한다. 악용 여부는 CISA KEV 원본.
단정할 수 없으면 '미적용'이 아니라 '확인 필요'로 둔다."""
import json, os, re
import mgmt
H = os.path.dirname(os.path.abspath(__file__)); L = lambda f: json.load(open(os.path.join(H, 'data', f), encoding='utf-8'))
def use(db=None, k=None):
    """판정에 쓸 권고와 악용 목록을 정한다. 값을 주지 않으면 제품에 포함된 판을 쓴다."""
    global KEV, KEVDATE, DB, VC
    k = k or L('kev.json'); db = db or L('vmsa.json')
    KEV, KEVDATE, DB, VC = {v['cveID']: v for v in k['vulnerabilities']}, k['catalogVersion'], db, db['vc']
use(); BUILTIN = DB['made']
U = 'https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/'
P, F, R = 'pass', 'fail', 'review'
NOFIX = re.compile(r'unaffect|unaffact|not impact|not affect', re.I)
PEND = re.compile(r'p[ae]t?ch pe|patch planned|no patch|contact broadcom', re.I)
def tup(v): return tuple(int(x) for x in re.findall(r'\d+', v))
def pad(a, n=6): return tuple(a[:n]) + (0,) * (n - len(a[:n]))
def kev(cves):
    k = [KEV[x] for x in cves if x in KEV]
    return dict(on=bool(k), ransom=any(x['knownRansomwareCampaignUse'] == 'Known' for x in k), cves=[x['cveID'] + ' (' + x['dateAdded'] + ')' for x in k])
def spec(ver, inst):
    """권고의 대상 버전 표기가 설치 버전에 맞으면 구체적인 정도(0보다 큼)를, 아니면 0을 준다."""
    if re.fullmatch(r'any|all', ver.strip(), re.I): return 1
    best = 0
    for p in re.split(r',|\band\b|(?<=[\dx])/(?=\d)', ver):
        p = re.sub(r'(?<=\d) U(\d)', r'.\1', p.strip())
        g = re.match(r'(\d[\d.]*)\s*[-–]\s*(\d[\d.]*)$', p)
        if g:
            a, b = tup(g[1]), tup(g[2])
            if pad(a) <= pad(inst) and inst[:len(b)] <= b: best = max(best, len(b))
            continue
        t = [x for x in re.findall(r'\d+', p)]; n = tuple(int(x) for x in t)
        if n and pad(inst, len(n)) == n: best = max(best, len(n))      # 9.0.0 과 9.0.0.0 은 같은 버전
        elif n and 'prior' in ver and pad(inst) < pad(n): best = max(best, 1)
    return best
def vckey(fix):
    """'8.0 U3m' → (빌드, (8,0,3))"""
    m = re.search(r'(\d)\.(\d)(?:\.0)?\s*[Uu]?(\d)?([a-z])?\b', fix)
    if not m: return None
    k = m[1] + m[2] + (('u' + m[3] + m[4]) if m[3] and m[4] else ('' if m[3] is None else m[3]) + (m[4] or ''))
    x = VC.get(k); return x and (x['build'], (int(m[1]), int(m[2]), int(m[3] or 0)))
def judge(f, ver, build, fixes):
    """(상태, 올릴 버전, 메모). fixes 는 같은 CVE 묶음의 수정 버전들."""
    real = [x for x in fixes if not NOFIX.search(x)]
    if not real: return P, '', '이 버전은 영향 없음'
    inst = tup(ver)
    if f == 'ESX':
        c = []
        for x in real:
            if re.search(r'ESXi\d{3}-20\d{7}', x): continue      # 6.5 · 6.7 패치 이름의 숫자는 빌드가 아니라 날짜
            m = re.search(r'(\d)(\d)U(\d)\w*-(\d{7,8})', x) or re.search(r'(\d)\.(\d)\.(\d)\.[\d.]*?-?(\d{7,8})$', x) or re.search(r'(\d)\.(\d)\.(\d)-[\d.]+?\.(\d{7,8})', x) or re.search(r'(\d)(\d)()\w*-(\d{7,8})', x)
            if m: c.append(((int(m[1]), int(m[2]), int(m[3] or 0)), int(m[4]), x))
        if not c: return R, real[0], ''
        if any(build >= b and t == pad(inst, 3) for t, b, _ in c): return P, '', ''
        same = [z for z in c if z[0] == pad(inst, 3)]; up = [z for z in c if z[0] > pad(inst, 3)]
        if same: return F, '빌드 %d' % min(same, key=lambda z: z[1])[1], ''
        lo = max(c)
        if not up: return (P if build >= lo[1] else R), '빌드 %d' % lo[1], ''
        return F, '빌드 %d' % min(up)[1], ''
    if f == 'vCenter' and inst[0] < 9:
        c = [(vckey(x), x) for x in real]; c = [(a[0], a[1], x) for a, x in c if a]
        if not c:
            if all(PEND.search(x) for x in real): return F, '공개된 수정 버전 없음 (8.0 이상으로 전환)', ''
            q = [(int(m[1]), int(m[2]), int(m[3] or 0), x) for x in real for m in [re.search(r'(\d)\.(\d)(?:\.0)?\s*[Uu]?(\d)?[a-z]?\b', x)] if m]; t = pad(inst, 3); q = sorted(z for z in q if z[:2] == t[:2])
            if q and t[2] < q[0][2]: return F, q[0][3], ''      # 빌드 표에 없는 오래된 수정판: Update 번호로 판정
            if q and t[2] > q[-1][2]: return P, '', ''
            return R, (q[0][3] if q else real[0]), '같은 Update 안의 패치 수준은 빌드 번호로 확인해야 합니다.' if q else ''
        t = pad(inst, 3); same = [z for z in c if z[1] == t]; up = [z for z in c if z[1] > t]
        if same: z = same[0]; return (P if build >= z[0] else F), z[2], ''
        if up: return F, min(up, key=lambda z: z[1])[2], ''
        z = max(c); return (P if build >= z[0] else R), z[2], ''
    c = []
    for x in real:
        if PEND.search(x): continue
        if 'KB' in x: continue
        for y in re.split(r',| or ', x):
            n = re.match(r'\D*(\d+(?:\.\d+)+)(.*)', y.strip())
            if n: c.append((tup(n[1]), n[2].strip(), y.strip()))
    if not c:
        pend = any(PEND.search(x) for x in real)
        return R, '수정판 준비 중' if pend else real[0], '권고에 수정판이 아직 없다고 적혀 있습니다. 원문을 다시 확인하십시오.' if pend else '권고가 버전 대신 문서로 안내합니다. 문서의 조치를 했는지 확인하십시오.'
    c.sort(key=lambda z: pad(z[0])); k = 3 if f in ('NSX', 'Avi') else 2
    near = [z for z in c if z[0][:k] == inst[:k]] or [z for z in c if pad(z[0]) > pad(inst)][:1] or c[-1:]
    z = near[-1]; base = pad(z[0]); me = pad(inst)
    if re.search(r'\d|HF|EP|patch|\+', z[1], re.I) and me[:len(z[0])] == z[0]: return R, z[2], '같은 버전 안의 추가 패치를 적용했는지 제품 화면에서 확인해야 합니다.'
    return (P if me >= base else F), z[2], ''
def targets(d):
    """설치된 제품. (제품군, 이름, 버전, 빌드, 확인 방법)"""
    o = []; ap = ((d.get('rest') or {}).get('version') or {}).get('version') or d['version']
    o.append(('vCenter', d['server'], ap, int(d['build']), 'vCenter가 알려 준 버전'))
    for h in d['hosts']:
        if h.get('build'): o.append(('ESX', h['name'], h['version'], int(h['build']), 'vCenter가 알려 준 버전'))
    n = d.get('nsx') or {}
    if n.get('version'): o.append(('NSX', 'NSX Manager', n['version'], 0, 'NSX가 알려 준 버전'))
    A = [('Avi', r'avi cloud controller|avi controller'), ('Operations for Networks', r'(operations for networks|network insight).*platform'), ('Operations for Logs', r'log insight|operations for logs'), ('VCF Operations', r'(vrealize|aria|vcf|cloud foundation) operations( appliance| manager|$)'),
         ('SRM · Replication', r'vsphere replication|site recovery manager'), ('SDDC Manager', r'sddc manager'), ('HCX', r'\bhcx\b'), ('Automation', r'(aria|vrealize) automation'), ('Identity Manager', r'identity manager|workspace one access'), ('Cloud Director', r'cloud director')]
    G = mgmt.ok(d, *mgmt.KIND)
    for m in G:
        if tup(m['ver'] or ''): o.append((mgmt.KIND[m['k']][4], m['host'], m['ver'], 0, '제품이 알려 준 버전'))
    for a in d.get('apps') or []:
        if a.get('ip') and any(m['ip'] == a['ip'] and m['ver'] for m in G): continue      # 직접 읽은 제품은 배포 기록을 쓰지 않는다
        for f, r in A:
            if re.search(r, a['product'], re.I) and tup(a['version'] or ''): o.append((f, a['vm'], a['version'], 0, '배포할 때 기록된 버전')); break
    return o
def check(d):
    T = {}; out = []
    for f, n, v, b, how in targets(d): T.setdefault((f, v, b, how), []).append(n)
    def emit(e, f, cves, cvss, cur, fix, st, names, total, note, extra=None):
        out.append(dict(id=e['id'], date=e['date'], url=U + str(e['nid']), comp=f, what=e['what'], cves=cves, cvss=cvss, cur=cur, fix=fix, status=st, n='%d대' % names if f != 'vCenter' else '1대', kev=kev(cves), note=note, vms=extra or []))
    for e in DB['adv']:
        for (f, v, b, how), names in T.items():
            G = {}
            for r in e['rows']:
                if r['f'] != f or (r['on'].lower() == 'windows' and f == 'vCenter'): continue
                s = spec(r['ver'], tup(v))
                if s: G.setdefault(tuple(r['cves']), []).append((s, r))
            for cv, rs in G.items():
                m = max(s for s, _ in rs); use = [r for s, r in rs if s == m]
                st, fix, note = judge(f, v, b, [r['fix'] for r in use])
                if how.startswith('배포') and st != P: note = (note + ' ' if note else '') + '버전은 배포할 때 기록된 값입니다. 이후 올렸다면 실제 버전을 확인하십시오.'
                if how.startswith('배포') and st == F: pass
                if 'CVE-2026-149556' in cv:
                    t = [x for x in d['vms'] if 'e3d' in x]
                    if t: note += '3D 그래픽을 켠 VM %d대' % sum(1 for x in t if x['e3d'])
                emit(e, f, list(cv), max(r['cvss'] for r in use), v + (' (%d)' % b if b else ''), fix, st, len(names), 0, note.strip(), names if f != 'vCenter' else [])
        # VMware Tools는 VM마다 버전이 다르다
        rows = [r for r in e['rows'] if r['f'] == 'VMware Tools' and not NOFIX.search(r['fix']) and 'mac' not in r['on'].lower() + r['ver'].lower()]
        if rows:
            G = {}
            for r in rows: G.setdefault(tuple(r['cves']), []).append(r)
            for cv, rs in G.items():
                bad = []; tot = 0
                for x in d['vms']:
                    t = int(x['tools']) if (x.get('tools') or '').isdigit() else 0
                    if not 9000 < t < 2147483647: continue
                    iv = (t >> 10, (t >> 5) & 31, t & 31); win = 'windows' in x.get('guest', '').lower()
                    q = [r for r in rs if spec(re.sub(r'\.[xy]\b', '', r['ver']), iv) and (win or 'windows' != r['on'].lower()) and not (win and r['on'].lower() == 'linux')]
                    if not q: continue
                    tot += 1; fx = [tup(re.match(r'\D*([\d.]+)', r['fix'])[1]) for r in q if re.match(r'\D*(\d+\.[\d.]+)', r['fix'])]
                    if fx and pad(iv) < pad(max(fx, key=pad)): bad.append((iv, x['name'], '.'.join(map(str, max(fx, key=pad)))))
                if tot:
                    bad.sort(); emit(e, 'VMware Tools', list(cv), max(r['cvss'] for r in rs), '가장 낮은 버전 ' + '.'.join(map(str, bad[0][0])) if bad else '모두 수정 버전 이상', ', '.join(sorted({b[2] for b in bad}, key=tup)) if bad else '', R if bad else P, len(bad) or tot, 0,
                        '리눅스 배포판이 제공하는 open-vm-tools는 배포판 업체 공지로 확인해야 합니다.' if bad else '', ['%s — %s' % (b[1], '.'.join(map(str, b[0]))) for b in bad])
    # 같은 권고 · 제품이면 한 줄로 합친다. 가장 나쁜 상태를 남기고, 그 상태인 취약점과 가장 높은 수정 버전만 적는다
    M = {}
    for r in out: M.setdefault((r['id'], r['comp'], r['cur'] if r['comp'] != 'VMware Tools' else ''), []).append(r)
    res = []
    for g in M.values():
        w = min((r['status'] for r in g), key=[F, R, P].index); g = [r for r in g if r['status'] == w]; m = dict(max(g, key=lambda r: fixkey(r['comp'], r['fix'])))
        m['cves'] = sorted({c for r in g for c in r['cves']}); m['cvss'] = max(r['cvss'] for r in g); m['kev'] = kev(m['cves']); m['note'] = ' '.join(dict.fromkeys(r['note'] for r in g if r['note']))
        if m['comp'] == 'VMware Tools': big = max(g, key=lambda r: len(r['vms'])); m['vms'], m['n'], m['cur'] = big['vms'], big['n'], min((r['cur'] for r in g), key=tup)
        if w == R and m['date'] < '2024' and m['comp'] != 'VMware Tools': m['note'] += ' 권고가 나온 뒤에 출시된 버전이면 이미 반영됐을 수 있습니다.'
        res.append(m)
    return sorted(res, key=lambda r: ({F: 0, R: 1, P: 2}[r['status']], not r['kev']['ransom'], not r['kev']['on'], -r['cvss'], r['date']))
def fixkey(comp, fix):
    """수정 버전의 높낮이 비교용"""
    if comp == 'ESX': return tup(fix)[-1:] if fix.startswith('빌드') else (0,)
    if comp == 'vCenter':
        k = vckey(fix); return (k[0],) if k else tup(fix) and (10**9,) + tup(fix) or (0,)
    v = re.findall(r'\d+(?:\.\d+)+', fix); return pad(tup(v[-1])) if v else (0,)
def coverage(vuln):
    """권고 전체 목록과 이 환경에서의 처리 결과(점검 기준 화면 · 보고서 부록용)"""
    o = []; W = {F: '미적용', R: '확인 필요', P: '적용됨 · 영향 없음'}
    for e in DB['adv']:
        v = [x for x in vuln if x['id'] == e['id']]; s = min((x['status'] for x in v), key=[F, R, P].index) if v else None
        own = [p for p in e['prods'] if not p.startswith('범위 밖')]
        o.append(dict(id=e['id'], date=e['date'], what=e['what'], url=U + str(e['nid']), prods=own or [p[6:] for p in e['prods']], kev=kev([c for r in e['rows'] for c in r['cves']]), s=s or 'na', r=W[s] if s else '해당 제품 · 버전 없음' if own else 'PC용 · 별도 제품이라 점검 대상 아님'))
    return o
