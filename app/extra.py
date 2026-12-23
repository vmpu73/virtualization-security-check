# -*- coding: utf-8 -*-
"""vCenter 관리 API · NSX Policy API 읽기 수집. GET만 쓴다(vCenter 로그인 · 로그아웃 제외)."""
import re, ssl
import net
def certend(pem):
    """PEM 인증서의 만료일(YYYY-MM-DD). 읽지 못하면 빈 문자열"""
    try:
        der = ssl.PEM_cert_to_DER_cert(pem.strip().split('-----END CERTIFICATE-----')[0] + '-----END CERTIFICATE-----\n')
        def tlv(i):
            t, n = der[i], der[i + 1]; i += 2
            if n & 0x80: k = n & 0x7f; n = int.from_bytes(der[i:i + k], 'big'); i += k
            return t, i, i + n
        _, i, _ = tlv(0); _, i, _ = tlv(i); t, a, e = tlv(i)
        if t == 0xA0: t, a, e = tlv(e)          # 버전 다음이 일련번호
        _, _, e = tlv(e); _, _, e = tlv(e); _, a, _ = tlv(e); _, _, e = tlv(a); t, a, e = tlv(e)      # 서명 알고리즘, 발급자, 유효 기간의 끝 날짜
        x = der[a:e].decode(); x = ('20' if x[:2] < '50' else '19') + x if t == 0x17 else x
        return '%s-%s-%s' % (x[:4], x[4:6], x[6:8])
    except Exception: return ''
def wcp(call, b):
    """vSphere Supervisor와 vSphere Namespace 설정(조회만). Supervisor를 쓰지 않으면 빈 목록, 읽지 못하면 None"""
    cl = call(b + 'vcenter/namespace-management/clusters')
    if cl is None: return None
    sw = {x.get('cluster'): x for x in call(b + 'vcenter/namespace-management/software/clusters') or []}; S = []; NSL = []
    for x in cl:
        i = x.get('cluster'); q = call(b + 'vcenter/namespace-management/clusters/' + str(i)) or {}; w = sw.get(i) or {}
        S.append(dict(id=i, name=x.get('cluster_name') or str(i), cfg=x.get('config_status'), k8s=x.get('kubernetes_status'), ver=w.get('current_version') or '', avail=w.get('available_versions') or [], read=bool(q),
            ntp=q.get('master_NTP_servers') or [], banner=bool(q.get('login_banner')), cert=certend(q.get('tls_endpoint_certificate') or ''), mcert=certend(q.get('tls_management_endpoint_certificate') or ''), net=q.get('network_provider') or '', pods=q.get('vsphere_pods_enabled')))
    for x in (call(b + 'vcenter/namespaces/instances') or []) if cl else []:
        n = x.get('namespace'); q = call(b + 'vcenter/namespaces/instances/' + str(n)) or {}; rs = q.get('resource_spec') or {}
        NSL.append(dict(name=n, cluster=x.get('cluster'), st=x.get('config_status'), read=bool(q), acc=[dict(t=a.get('subject_type'), s=a.get('subject'), d=a.get('domain'), r=a.get('role')) for a in q.get('access_list') or []],
            cpu=rs.get('cpu_limit'), mem=rs.get('memory_limit'), sto=[dict(p=y.get('policy'), lim=y.get('limit')) for y in q.get('storage_specs') or []], self=bool(q.get('self_service_namespace'))))
    return dict(sup=S, ns=NSL)
def vcenter(host, pin, user, pw):
    cli = net.Client(host, pin, net.basic(user, pw)); b = '/api/'; t = cli.get(b + 'session', 'POST')
    if not t: return {}
    cli.h = {'vmware-api-session-id': t}; h = None; call = lambda p, h=None, m='GET': cli.get(p, m)
    try:
        o = {k: call(b + p, h) for k, p in dict(tls='appliance/tls/profiles/global', fips='appliance/system/global-fips', root='appliance/local-accounts/root',ssh='appliance/access/ssh', shell='appliance/access/shell', syslog='appliance/logging/forwarding', ntp='appliance/ntp',
            backup='appliance/recovery/backup/schedules', fw='appliance/networking/firewall/inbound', version='appliance/system/version',
            kms='vcenter/crypto-manager/kms/providers', idp='vcenter/identity/providers').items()}
        cl = call(b + 'vcenter/cluster', h)
        o['image'] = None if cl is None else [dict(name=x['name'], image=(call(b + 'esx/settings/clusters/%s/enablement/software' % x['cluster'], h) or {}).get('enabled')) for x in cl]
        li = call(b + 'content/library', h); o['libs'] = None if li is None else []
        for i in li or []:
            q = call(b + 'content/local-library/' + i, h) or {}; pi = q.get('publish_info') or {}
            if q: o['libs'].append(dict(name=q.get('name'), published=bool(pi.get('published')), auth=pi.get('authentication_method'), ovf=bool(q.get('security_policy_id'))))
        o['wcp'] = wcp(call, b)
        return o
    finally: call(b + 'session', h, 'DELETE')
def sso(host, user, pw, pin=None):
    """vCenter 로그인 정책 · 계정 · Shell 그룹을 LDAPS로 읽는다(조회만). vCenter 자체 도메인 계정일 때만 된다."""
    import ldap3
    from ldap3.core.exceptions import LDAPException
    if '@' not in user or not pin: return {}   # 지문을 확인하지 못한 636 포트에는 암호를 보내지 않는다
    who, dom = user.split('@', 1); dc = ','.join('dc=' + x for x in dom.split('.'))
    c = ldap3.Connection(ldap3.Server(host, 636, use_ssl=True, tls=ldap3.Tls(validate=ssl.CERT_NONE), get_info=ldap3.NONE, connect_timeout=10), 'cn=%s,cn=users,%s' % (who, dc), pw, receive_timeout=40)
    try:
        c.open()
        if net.fp(c.socket.getpeercert(True)) != pin: raise net.CertChanged('vCenter LDAPS의 인증서가 등록할 때와 다릅니다.')
        if not c.bind(): return {}
        def q(base, scope, flt, at='*'):
            c.search(base, flt, scope, attributes=[at]); return [{k: [x.decode('utf-8', 'replace') if isinstance(x, bytes) else str(x) for x in v] for k, v in r['raw_attributes'].items()} for r in c.response or [] if r.get('type') == 'searchResEntry'] if c.result['result'] == 0 else None
        t = q('cn=password and lockout policy,' + dc, ldap3.BASE, '(objectClass=*)')
        if not t: return {}
        o = {'policy': {k: v[0] for k, v in t[0].items() if v and (k.startswith('vmwPassword') or k == 'Enabled')}}
        t = q('cn=SystemConfiguration.BashShellAdministrators,' + dc, ldap3.BASE, '(objectClass=*)', 'member')
        if t: o['shell'] = [m.split(',')[0][3:] for m in t[0].get('member', [])]
        t = q('cn=users,' + dc, ldap3.LEVEL, '(objectClass=user)', 'sAMAccountName')
        if t is not None: o['users'] = [x for r in t for x in r.get('sAMAccountName', []) if '/' not in x]
        return o
    except LDAPException: return {}
    finally:
        try: c.unbind()
        except Exception: pass
def nsx(host, pin, user, pw):
    cli = net.Client(host, pin, net.basic(user, pw)); h = None; b = ''; P = '/policy/api/v1/infra'; call = lambda p, h=None, m='GET': cli.get(p, m)
    v = call(b + '/api/v1/node/version', h)
    if not v: return {'err': 'NSX 사용자 이름 또는 암호가 맞지 않습니다.' if cli.last in (401, 403) else 'NSX에 접속하지 못했습니다.'}
    d = dict(version=v.get('product_version'), node=v.get('node_version'))
    res = lambda p: (lambda x: x.get('results', []) if isinstance(x, dict) else None)(call(p, h))      # 호출이 실패하면 빈 목록이 아니라 None: 못 읽은 것을 없음으로 판정하지 않는다
    pol = res(b + P + '/domains/default/security-policies?page_size=1000')
    d['policies'] = None if pol is None else [dict(name=p['display_name'], cat=p.get('category'), id=p['id'], disabled=False) for p in pol]
    d['defrules'] = [dict(name=r['display_name'], action=r['action'], disabled=r.get('disabled', False), log=r.get('logged', False)) for r in (call(b + P + '/domains/default/security-policies/default-layer3-section/rules', h) or {}).get('results', [])]
    m = next((p['id'] for p in pol or [] if 'Malicious IP' in p['display_name']), None)
    d['malicious'] = [dict(action=r['action'], disabled=r.get('disabled', False)) for r in (call(b + P + '/domains/default/security-policies/%s/rules' % m, h) or {}).get('results', [])] if m else None
    d['exclude'] = (call(b + P + '/settings/firewall/security/exclude-list', h) or {}).get('members')
    d['idps'] = call(b + P + '/domains/default/intrusion-service-policies', h)
    d['backup'] = call(b + '/api/v1/cluster/backups/config', h); d['backup'] = d['backup'] and {'enabled': d['backup'].get('backup_enabled')}
    d['ssh'] = (call(b + '/api/v1/node/services/ssh', h) or {}).get('service_properties'); d['sshstate'] = (call(b + '/api/v1/node/services/ssh/status', h) or {}).get('runtime_state')
    sl = res(b + '/api/v1/node/services/syslog/exporters'); d['syslog'] = None if sl is None else [x.get('server') for x in sl]
    d['auth'] = {k: v for k, v in (call(b + '/api/v1/node/aaa/auth-policy', h) or {}).items() if k in ('api_max_auth_failures', 'cli_max_auth_failures', 'minimum_password_length')}
    d['authall'] = {k: v for k, v in (call(b + '/api/v1/node/aaa/auth-policy', h) or {}).items() if not k.startswith('_')}
    a = call(b + '/api/v1/cluster/api-service', h); d['api'] = a and {k: a.get(k) for k in ('session_timeout', 'client_api_rate_limit', 'global_api_concurrency_limit', 'client_api_concurrency_limit', 'protocol_versions')}
    q = (call(b + '/api/v1/node/services/snmp', h) or {}).get('service_properties'); d['snmp'] = q and {'v2_configured': q.get('v2_configured')}   # 접속 문자열은 저장하지 않는다
    nd = call(b + '/api/v1/node', h) or {}; d['tz'] = nd.get('timezone'); d['cli_timeout'] = nd.get('cli_timeout')
    t = call(b + '/api/v1/telemetry/config', h); d['ceip'] = t and dict(on=t.get('ceip_acceptance'), sched=t.get('schedule_enabled'))
    d['lbfips'] = ((call(b + P + '/global-config', h) or {}).get('fips') or {}).get('lb_fips_enabled')
    d['users'] = [dict(name=u['username'], status=u.get('status')) for u in (call(b + '/api/v1/node/users', h) or {}).get('results', [])]
    t0 = res(b + P + '/tier-0s?page_size=1000'); d['t0'] = None if t0 is None else []
    for t in t0 or []:
        for l in (call(b + P + '/tier-0s/%s/locale-services' % t['id'], h) or {}).get('results', []):
            q = b + P + '/tier-0s/%s/locale-services/%s' % (t['id'], l['id'])
            d['t0'].append(dict(name=t['display_name'], dhcp=bool(t.get('dhcp_config_paths')), rpf=[[i['display_name'], i.get('urpf_mode')] for i in (call(q + '/interfaces', h) or {}).get('results', [])],
                bgpnb=[dict(a=n.get('neighbor_address'), pw=n['password_set'] if 'password_set' in n else bool(n['password']) if 'password' in n else None, ras=str(n.get('remote_as_num'))) for n in (call(q + '/bgp/neighbors', h) or {}).get('results', [])], bgp={k: v for k, v in (call(q + '/bgp', h) or {}).items() if k in ('enabled', 'local_as_num')}, ospf=(call(q + '/ospf', h) or {}).get('enabled'), ospfa=[a.get('authentication', {}).get('mode') for a in (call(q + '/ospf/areas', h) or {}).get('results', [])],
                loop=any(i.get('type') == 'LOOPBACK' for i in (call(q + '/interfaces', h) or {}).get('results', [])), maxr=[[n['display_name'], all(f.get('maximum_routes') for f in n.get('route_filtering') or [{}])] for n in (call(q + '/bgp/neighbors', h) or {}).get('results', [])], mcast=(call(q + '/multicast', h) or ({'enabled': False} if cli.last == 404 else {})).get('enabled')))
    t1 = res(b + P + '/tier-1s?page_size=1000'); d['t1'] = None if t1 is None else [dict(name=t['display_name'], dhcp=bool(t.get('dhcp_config_paths')), linked=bool(t.get('tier0_path')), nd=t.get('ipv6_profile_paths') or []) for t in t1]
    hp = res(b + P + '/ipv6-ndra-profiles'); d['hop'] = None if hp is None else {p['path']: (p.get('ra_config') or {}).get('hop_limit') for p in hp}
    d['nodes'] = len((call(b + '/api/v1/cluster/nodes', h) or {}).get('results', [])); sv = res(b + '/api/v1/node/services'); d['svc'] = None if sv is None else {x['service_name']: (x.get('service_properties') or {}).get('logging_level') for x in sv}
    d['roles'] = [dict(name=r.get('display_name'), type=r.get('type'), roles=[q['role'] for q in r.get('roles', [])]) for r in (call(b + '/policy/api/v1/aaa/role-bindings', h) or {}).get('results', [])]
    return d
