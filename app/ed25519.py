# -*- coding: utf-8 -*-
"""Ed25519 서명 확인(RFC 8032). 점검 기준 갱신 파일이 배포자가 만든 그대로인지 확인하는 데만 쓴다. 표준 라이브러리만 사용한다."""
import hashlib
p = 2**255 - 19; L = 2**252 + 27742317777372353535851937790883648493
d = -121665 * pow(121666, p - 2, p) % p; I = pow(2, (p - 1) // 4, p)
def _h(m): return int.from_bytes(hashlib.sha512(m).digest(), 'little')
def _add(P, Q):
    A = (P[1] - P[0]) * (Q[1] - Q[0]) % p; B = (P[1] + P[0]) * (Q[1] + Q[0]) % p; C = 2 * P[3] * Q[3] * d % p; D = 2 * P[2] * Q[2] % p
    E, F, G, H = B - A, D - C, D + C, B + A; return (E * F % p, G * H % p, F * G % p, E * H % p)
def _mul(s, P):
    Q = (0, 1, 1, 0)
    while s:
        if s & 1: Q = _add(Q, P)
        P = _add(P, P); s >>= 1
    return Q
def _x(y, sign):
    if y >= p: return None
    x2 = (y * y - 1) * pow(d * y * y + 1, p - 2, p) % p
    if x2 == 0: return None if sign else 0
    x = pow(x2, (p + 3) // 8, p)
    if (x * x - x2) % p: x = x * I % p
    if (x * x - x2) % p: return None
    return p - x if (x & 1) != sign else x
_gy = 4 * pow(5, p - 2, p) % p; _gx = _x(_gy, 0); G = (_gx, _gy, 1, _gx * _gy % p)
def _enc(P): zi = pow(P[2], p - 2, p); x, y = P[0] * zi % p, P[1] * zi % p; return (y | ((x & 1) << 255)).to_bytes(32, 'little')
def _dec(s):
    if len(s) != 32: return None
    y = int.from_bytes(s, 'little'); sign = y >> 255; y &= (1 << 255) - 1; x = _x(y, sign)
    return None if x is None else (x, y, 1, x * y % p)
def _eq(P, Q): return (P[0] * Q[2] - Q[0] * P[2]) % p == 0 and (P[1] * Q[2] - Q[1] * P[2]) % p == 0
def _exp(sk):
    h = hashlib.sha512(sk).digest(); a = int.from_bytes(h[:32], 'little'); a &= (1 << 254) - 8; a |= 1 << 254; return a, h[32:]
def public(sk): return _enc(_mul(_exp(sk)[0], G))
def sign(sk, m):
    a, pre = _exp(sk); A = _enc(_mul(a, G)); r = _h(pre + m) % L; R = _enc(_mul(r, G)); return R + ((r + _h(R + A + m) % L * a) % L).to_bytes(32, 'little')
def verify(pk, m, sig):
    if len(pk) != 32 or len(sig) != 64: return False
    A, R = _dec(pk), _dec(sig[:32]); s = int.from_bytes(sig[32:], 'little')
    if A is None or R is None or s >= L: return False
    return _eq(_mul(s, G), _add(R, _mul(_h(sig[:32] + pk + m) % L, A)))
