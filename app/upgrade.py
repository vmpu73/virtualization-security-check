# -*- coding: utf-8 -*-
"""제품 업그레이드 파일(.vup). OVA를 다시 배포하지 않고 프로그램(app, vendor)을 새 버전으로 바꾼다. 운영체제 패키지는 바꾸지 않는다.
웹 서비스(권한 없는 계정)는 파일을 확인해 맡겨 두기만 하고, 실제 교체는 root로 도는 deploy/vmsec-upgrade 가 서명부터 다시 확인한 뒤 한다."""
import io, json, os, re, tarfile
import signed
Bad = signed.Bad; LIMIT, FILES = 400 << 20, 20000
NAME = re.compile(r'(app|vendor)(/[A-Za-z0-9_@+\-][A-Za-z0-9_.@+\-]*)*|VERSION|THIRD-PARTY\.txt|manifest\.json'); VER = re.compile(r'\d+(\.\d+){2,3}')
def vt(v): return tuple(int(x) for x in v.split('.')) + (0,) * (4 - v.count('.') - 1)
def pack(tree, sk, notes=''):
    """배포자용. tree 폴더의 app, vendor, VERSION, THIRD-PARTY.txt 를 묶어 서명한다."""
    v = open(tree + '/VERSION').read().strip(); b = io.BytesIO()
    with tarfile.open(fileobj=b, mode='w:gz') as t:
        m = json.dumps(dict(version=v, min_from='1.0.0', notes=notes)).encode(); i = tarfile.TarInfo('manifest.json'); i.size = len(m); t.addfile(i, io.BytesIO(m))
        for top in ('VERSION', 'THIRD-PARTY.txt', 'app', 'vendor'):
            t.add(tree + '/' + top, top, filter=lambda x: None if '__pycache__' in x.name or x.name.endswith(('.pyc', '.DS_Store')) else (setattr(x, 'uid', 0), setattr(x, 'gid', 0), setattr(x, 'uname', ''), setattr(x, 'gname', ''), x)[-1])
    return signed.wrap('upgrade', b.getvalue(), sk, version=v)
def read(raw, cur):
    """서명과 내용을 확인한다. (설명, tar 내용)을 돌려준다. cur = 지금 설치된 버전"""
    p = signed.unwrap(raw, 'upgrade', '제품 업그레이드')
    try:
        t = tarfile.open(fileobj=io.BytesIO(p), mode='r:gz'); M = t.getmembers(); n = [m.name for m in M]
        if not M or M[0].name != 'manifest.json' or len(M) > FILES or len(set(n)) != len(n) or sum(m.size for m in M) > LIMIT: raise ValueError
        if not all(NAME.fullmatch(m.name) and '..' not in m.name and (m.isreg() or m.isdir()) for m in M): raise ValueError
        man = json.loads(t.extractfile(M[0]).read()); v = man['version']
        if not VER.fullmatch(v) or not VER.fullmatch(man['min_from']) or t.extractfile('VERSION').read().decode().strip() != v or 'app/server.py' not in n: raise ValueError
    except Bad: raise
    except Exception: raise Bad('파일 내용의 형식이 맞지 않습니다.')
    if vt(v) <= vt(cur): raise Bad('지금 버전(%s)보다 새롭지 않은 파일(%s)입니다.' % (cur, v))
    if vt(cur) < vt(man['min_from']): raise Bad('이 파일은 %s 이상에서만 올릴 수 있습니다. 지금 버전은 %s입니다.' % (man['min_from'], cur))
    return dict(version=v, notes=str(man.get('notes') or '')[:2000]), p
def extract(p, dst):
    """확인이 끝난 내용을 빈 폴더 dst 에 푼다. 권한은 소유자만 쓰기"""
    with tarfile.open(fileobj=io.BytesIO(p), mode='r:gz') as t:
        for m in t.getmembers():
            if m.name == 'manifest.json': continue
            f = os.path.join(dst, m.name)
            if m.isdir(): os.makedirs(f, 0o755, exist_ok=True); continue
            os.makedirs(os.path.dirname(f), 0o755, exist_ok=True)
            with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644), 'wb') as q: q.write(t.extractfile(m).read())
