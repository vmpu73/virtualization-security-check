# -*- coding: utf-8 -*-
"""장비 접속 공통. 등록할 때 사용자가 확인한 인증서 지문과 다르면 암호를 보내기 전에 끊는다."""
import base64, hashlib, http.client, json, socket, ssl, time
class CertChanged(Exception): pass
class Pinned(ssl.SSLContext):
    """TLS 연결을 맺는 자리에서 지문을 비교한다. 라이브러리의 지문 옵션은 CA 검증이 실패한 때만 비교하므로 쓰지 않는다."""
    pin = None
    def wrap_socket(self, *a, **k):
        t = super().wrap_socket(*a, **k)
        if self.pin is not None and fp(t.getpeercert(True)) != self.pin: t.close(); raise CertChanged('%s의 인증서가 등록할 때와 다릅니다. 바뀐 이유를 확인하고 환경을 다시 등록하십시오.' % (k.get('server_hostname') or '장비'))
        return t
def ctx(pin=None):
    """pin을 주면 지문이 다른 장비와는 연결하지 않는다. pin 없는 연결은 지문을 읽을 때만 쓴다."""
    c = Pinned(ssl.PROTOCOL_TLS_CLIENT); c.check_hostname = False; c.verify_mode = ssl.CERT_NONE; c.pin = pin   # 자체 서명 인증서가 많아 CA 대신 지문으로 확인한다
    try: c.set_ciphers('DEFAULT:@SECLEVEL=1')      # 오래된 장비의 1024비트 인증서도 점검 대상이다
    except ssl.SSLError: pass
    return c
def fp(der): return hashlib.sha256(der).hexdigest()
def peer(host, port=443, timeout=10):
    with socket.create_connection((host, port), timeout) as s, ctx().wrap_socket(s, server_hostname=host) as t: return fp(t.getpeercert(True))
class Conn(http.client.HTTPSConnection):
    def __init__(self, host, pin, timeout=30, port=443):
        if not pin: raise CertChanged('%s의 인증서 지문이 등록되지 않았습니다.' % host)
        super().__init__(host, port, timeout=timeout, context=ctx(pin))
class Client:
    """JSON API 한 장비. 읽기 요청만 쓴다(로그인 · 로그아웃 제외)."""
    def __init__(self, host, pin, headers=None): self.host, self.pin, self.h, self.last, self.port = host, pin, dict(headers or {}), None, 443
    def raw(self, path, m='GET', body=None, headers=None):
        c = Conn(self.host, self.pin, port=self.port)
        try:
            c.request(m, path, body, {**self.h, **(headers or {})}); r = c.getresponse(); b = r.read(); self.last = r.status; self.hd = r.getheaders(); return r.status, b
        finally: c.close()
    def get(self, path, m='GET'):
        """장비가 바쁘면 잠시 뒤 다시 읽는다. 세 번 안 되면 None"""
        for n in range(3):
            if n: time.sleep(n)
            try: s, b = self.raw(path, m)
            except CertChanged: raise
            except (OSError, http.client.HTTPException): self.last = 0; continue
            if s in (429, 502, 503): continue
            if s >= 300: return None
            try: v = json.loads(b or b'null')
            except ValueError: return None
            return v
        return None
def basic(u, p): return {'Authorization': 'Basic ' + base64.b64encode((u + ':' + p).encode()).decode()}
