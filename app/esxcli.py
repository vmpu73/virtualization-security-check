# -*- coding: utf-8 -*-
"""vCenter를 거쳐 ESX의 esxcli 조회 명령을 부른다. 아래 목록의 list · get 만 허용한다."""
import re, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
import net
ALLOW = {'system settings encryption get', 'software acceptance get', 'network firewall ruleset allowedip list', 'network firewall ruleset list', 'system account list', 'vm process list',
 'system settings kernel list', 'system syslog config logfilter get', 'system syslog config get', 'system security keypersistence get', 'storage core device list', 'system tls server get', 'system coredump file get', 'system coredump network get', 'system coredump partition get', 'system snmp get', 'system ssh server config list', 'system security fips140 ssh get'}
class EsxCli:
    def __init__(self, vc, pin, cookie, host_mo): self.vc, self.pin, self.ck, self.mo = vc, pin, cookie, host_mo; self.ex = None
    def soap(self, body):
        c = net.Conn(self.vc, self.pin, 60)
        try:
            c.request('POST', '/sdk', ('<?xml version="1.0" encoding="UTF-8"?><soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><soapenv:Body>%s</soapenv:Body></soapenv:Envelope>' % body).encode(),
                {'Content-Type': 'text/xml; charset=utf-8', 'SOAPAction': 'urn:vim25/5.0', 'Cookie': self.ck})
            r = c.getresponse(); return r.status, r.read().decode('utf-8', 'replace')
        finally: c.close()
    def run(self, cmd):
        """목록이면 dict 목록, 하나면 dict 또는 문자열. 실패하면 None"""
        if cmd not in ALLOW: raise ValueError('허용하지 않은 명령: ' + cmd)
        if not self.ex:
            s, t = self.soap('<RetrieveManagedMethodExecuter xmlns="urn:vim25"><_this type="HostSystem">%s</_this></RetrieveManagedMethodExecuter>' % self.mo)
            m = re.search(r'<returnval[^>]*>([^<]+)</returnval>', t)
            if not m: return None
            self.ex = m[1]
        p = cmd.split()
        s, t = self.soap('<ExecuteSoap xmlns="urn:vim25"><_this type="ReflectManagedMethodExecuter">%s</_this><moid>ha-cli-handler-%s</moid><version>urn:vim25/5.0</version><method>vim.EsxCLI.%s</method></ExecuteSoap>' % (escape(self.ex), '-'.join(p[:-1]), '.'.join(p)))
        if s != 200: return None
        r = ET.fromstring(t).find('.//{urn:vim25}returnval')
        if r is None: return None
        x = next((k for k in r if q(k.tag) == 'response'), None)
        if x is None or not (x.text or '').strip(): return None
        return parse(ET.fromstring(x.text))
def q(t): return t.rsplit('}', 1)[-1]
def val(e):
    """DataObject 하나 → dict. 같은 이름이 여러 번 나오거나 배열이면 목록"""
    o = {}
    for k in e:
        n = q(k.tag); v = [((c.text or '')) for c in k] if len(k) else (k.text or '')
        if n in o: o[n] = (o[n] if isinstance(o[n], list) else [o[n]]) + (v if isinstance(v, list) else [v])
        else: o[n] = v
    return o
def parse(e):
    ks = list(e)
    if not ks: return (e.text or '').strip() if not any('ArrayOf' in v for v in e.attrib.values()) else []
    if all(q(k.tag) == 'DataObject' for k in ks): return [val(k) for k in ks]
    return val(e)
