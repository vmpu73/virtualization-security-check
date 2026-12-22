# -*- coding: utf-8 -*-
"""서명된 파일(점검 기준 갱신 .vsb, 제품 업그레이드 .vup)의 겉 형식. 서명은 종류 이름을 앞에 붙인 내용 전체에 한다(한 종류의 파일을 다른 종류로 쓸 수 없다)."""
import base64, json, os
import ed25519
PUB = bytes.fromhex(os.environ.get('SC_BASEPUB') or 'b5c4122842fb4df4040810fdae741eabd644e07ed48c3900d8a556a5a9fb2881') if os.geteuid() else bytes.fromhex('b5c4122842fb4df4040810fdae741eabd644e07ed48c3900d8a556a5a9fb2881')      # 시험용 키는 root가 아닐 때만 받는다
class Bad(Exception): pass
def _msg(kind, p): return b'vmsec:' + kind.encode() + b':1\n' + p
def wrap(kind, p, sk, **meta):
    return json.dumps(dict(product='VMware Virtualization Security Assessment', kind=kind, fmt=1, **meta, payload=base64.b64encode(p).decode(), sig=ed25519.sign(sk, _msg(kind, p)).hex())).encode()
def unwrap(raw, kind, what):
    try:
        o = json.loads(raw); p = base64.b64decode(o['payload'], validate=True); sig = bytes.fromhex(o['sig'])
        if o.get('kind') != kind: raise ValueError
    except Exception: raise Bad('%s 파일이 아닙니다.' % what)
    if not ed25519.verify(PUB, _msg(kind, p), sig): raise Bad('서명이 맞지 않습니다. 파일이 손상되었거나 배포자가 만든 파일이 아닙니다.')
    if o.get('fmt') != 1: raise Bad('이 버전에서 쓸 수 없는 형식입니다. 제품을 새 버전으로 올린 뒤 다시 시도하십시오.')
    return p
