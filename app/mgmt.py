# -*- coding: utf-8 -*-
"""관리 제품 직접 점검. 읽기 요청만 보내고, 암호나 토큰이 들어 있는 응답(예: /v1/credentials, /v1/users)은 부르지 않는다.
수집 결과는 d['mg'] = [{k, host, ip, ver, v, err}] 이다. 값이 None이면 읽지 못한 것이다."""
import json, re, socket
import net
P, F, N, R, U = 'pass', 'fail', 'na', 'review', 'unread'
KIND = {  # 종류: (화면 이름, 포트, 계정 예, 배포 기록에서 같은 제품을 찾는 식, 보안 권고 제품군)
    'sddc': ('SDDC Manager', 443, 'admin@local', r'sddc manager', 'SDDC Manager'),
    'ops': ('VCF Operations(vROps)', 443, 'admin', r'(vrealize|aria|vcf|cloud foundation) operations( appliance| manager|$)', 'VCF Operations'),
    'logs': ('Operations for Logs(vRLI)', 9543, 'admin', r'log insight|operations for logs', 'Operations for Logs'),
    'networks': ('Operations for Networks(vRNI)', 443, 'admin@local', r'(operations for networks|network insight).*platform', 'Operations for Networks'),
    'vr': ('vSphere Replication', 443, 'admin', r'vsphere replication', 'SRM · Replication'),
    'srm': ('Site Recovery Manager', 443, 'admin', r'site recovery manager', 'SRM · Replication'),
    'avi': ('Avi Load Balancer Controller', 443, 'admin', r'avi cloud controller|avi controller', 'Avi')}
class Auth(Exception): pass
def _login(c, path, body=None, headers=None):
    s, b = c.raw(path, 'POST', None if body is None else json.dumps(body), {'Content-Type': 'application/json', 'Accept': 'application/json', **(headers or {})})
    if s in (400, 401, 403, 440): raise Auth('계정 또는 암호가 맞지 않습니다.')
    if s >= 300: raise Auth('로그인하지 못했습니다(응답 %d).' % s)
    return json.loads(b or b'{}')
def _bye(c, path, m, body=None):
    try: c.raw(path, m, body)
    except Exception: pass
def _ops(c, u, p):
    x = u.split('@', 1); b = dict(username=x[0], password=p)
    if len(x) == 2: b['authSource'] = x[1]
    c.h['Authorization'] = 'OpsToken ' + _login(c, '/suite-api/api/auth/token/acquire', b)['token']; c.h['Accept'] = 'application/json'
    try:
        a = c.get('/suite-api/api/versions/current') or {}; g = c.get('/suite-api/api/deployment/config/globalsettings'); m = re.search(r'\d+(\.\d+)+', a.get('releaseName') or '')
        KEEP = ('SESSION_TIMEOUT_IN_MINUTES', 'ALLOW_CONCURRENT_LOGIN_SESSIONS', 'ENABLE_CERTIFICATE_VALIDATION_STANDARD_WAY', 'ACTIVATE_CREDENTIAL_OWNERSHIP', 'ALLOW_NON_IMPORTED_VIDM_USERS_ACCESS', 'ACTION_RETENTION_IN_DAYS', 'TELEMETRY_ENABLED')
        return (m[0] + '.0' * max(0, 2 - m[0].count('.')) + ('.%s' % a['buildNumber'] if a.get('buildNumber') and m[0].count('.') < 3 else '')) if m else '', {k['key']: (k.get('values') or [None])[0] for k in (g or {}).get('keyValues', []) if k['key'] in KEEP}
    finally: _bye(c, '/suite-api/api/auth/token/release', 'POST')
def _logs(c, u, p):
    x = u.split('@', 1); r = _login(c, '/api/v2/sessions', dict(username=x[0], password=p, provider='Local' if len(x) == 1 else 'ActiveDirectory', **({'domain': x[1]} if len(x) == 2 else {}))); c.h['Authorization'] = 'Bearer ' + r['sessionId']
    a = c.get('/api/v2/version') or {}; t = c.get('/api/v2/time/config') or {}; e = c.get('/api/v2/ceip') or {}
    return (a.get('version') or '').split('-')[0], dict(ntp=(t.get('ntpConfig') or {}).get('ntpServers'), ceip=e.get('feedback'))
def _networks(c, u, p):
    x = u.split('@', 1); loc = len(x) == 1 or x[1] == 'local'
    c.h['Authorization'] = 'NetworkInsight ' + _login(c, '/api/ni/auth/token', dict(username=x[0] + '@local' if loc else u, password=p, domain=dict(domain_type='LOCAL') if loc else dict(domain_type='LDAP', value=x[1])))['token']
    try: return (c.get('/api/ni/info/version') or {}).get('api_version', ''), dict(syslog=(c.get('/api/ni/settings/syslog') or {}).get('data'))
    finally: _bye(c, '/api/ni/auth/token', 'DELETE')
def _dr(c, u, p):
    B = '/api/rest/configure/v2'; c.h['x-dr-session'] = _login(c, B + '/session', None, {**net.basic(u, p), 'Content-Length': '0'})['session_id']
    try:
        a = c.get(B + '/appliance') or {}; t = (c.get(B + '/appliance/settings/time') or {}).get('synchronization'); s = c.get(B + '/appliance/settings/syslog-servers'); m = re.match(r'[\d.]+', a.get('appliance_version') or '')
        return m[0] if m else '', dict(time=t and dict(mode=t.get('mode'), ntp=t.get('ntp_servers') or []), syslog=None if s is None else [str(x.get('address') or x.get('host') or x.get('hostname') or '등록됨') for x in s.get('list') or []])
    finally: _bye(c, B + '/session', 'DELETE')
def _sddc(c, u, p):
    c.h['Authorization'] = 'Bearer ' + _login(c, '/v1/tokens', dict(username=u, password=p))['accessToken']; el = lambda q: (c.get(q) or {}).get('elements')
    s = el('/v1/sddc-managers') or [{}]; dm = el('/v1/domains'); b = c.get('/v1/system/backup-configuration'); nt = c.get('/v1/system/ntp-configuration'); dn = c.get('/v1/system/dns-configuration'); ce = c.get('/v1/system/ceip'); vc = {x['fqdn']: x.get('version', '') for x in el('/v1/vcenters') or []}; nx = {x.get('vipFqdn'): x.get('version', '') for x in el('/v1/nsxt-clusters') or []}; ct = None
    for x in dm or []:
        for q in el('/v1/domains/%s/resource-certificates' % x['id']) or []: ct = (ct or []) + [dict(name=q.get('issuedTo') or '', type=q.get('resourceType') or '', end=(q.get('notAfter') or '')[:10])]
    return s[0].get('version', ''), dict(
        domains=None if dm is None else [dict(name=x['name'], type=x.get('type', ''), status=x.get('status', ''), sso=x.get('ssoName', ''), vc=[dict(host=v['fqdn'], ver=vc.get(v['fqdn'], '')) for v in x.get('vcenters') or []], nsx=(x.get('nsxtCluster') or {}).get('vipFqdn', ''), nsxver=nx.get((x.get('nsxtCluster') or {}).get('vipFqdn'), '')) for x in dm],
        backup=b and dict(on=bool(b.get('isConfigured')), to=['%s (%s)' % (z.get('server'), z.get('protocol')) for z in b.get('backupLocations') or []], plan=len(b.get('backupSchedules') or [])),
        ntp=nt and [z.get('ipAddress') for z in nt.get('ntpServers') or []], dns=dn and [z.get('ipAddress') for z in dn.get('dnsServers') or []], ceip=ce and ce.get('status'), certs=ct)
def _avi(c, u, p):
    r = _login(c, '/login', dict(username=u, password=p)); ck = dict(v.split(';')[0].split('=', 1) for k, v in c.hd if k.lower() == 'set-cookie' and '=' in v); ver = r.get('version') or {}
    c.h.update({'Cookie': '; '.join('%s=%s' % x for x in ck.items()), 'X-Avi-Version': ver.get('Version') or '20.1.1', 'Accept': 'application/json'})
    try:
        a = c.get('/api/cluster/version') or ver; s = c.get('/api/systemconfiguration'); po = (s or {}).get('portal_configuration'); L = lambda q: (lambda x: None if x is None else x.get('results') or [])(c.get(q))
        def LL(q, n=40):      # 여러 쪽에 걸친 목록(쪽당 200개)을 끝까지 읽는다. 읽지 못하면 None
            o, i = [], 1
            while i <= n:
                x = c.get('%s%spage_size=200&page=%d' % (q, '&' if '?' in q else '?', i))
                if x is None: return None if i == 1 else o
                o += x.get('results') or []
                if not x.get('next'): break
                i += 1
            return o
        uid = lambda u: str(u or '').split('#')[0].rstrip('/').rsplit('/', 1)[-1]
        sp = LL('/api/sslprofile'); vs = LL('/api/virtualservice?fields=name,enabled,ssl_profile_ref,waf_policy_ref,services,ssl_key_and_certificate_refs'); ce = LL('/api/sslkeyandcertificate?fields=name,type,key_params,certificate')
        tls = None if sp is None or vs is None else dict(
            prof={x.get('uuid'): dict(name=x.get('name'), ver=[str(v.get('type') or '').replace('SSL_VERSION_', '').replace('TLS1_', 'TLS 1.').replace('TLS1', 'TLS 1.0').replace('_', '.') for v in x.get('accepted_versions') or []], curve=x.get('ec_named_curve') or '') for x in sp},
            vs=[dict(name=x.get('name'), on=x.get('enabled') is not False, ssl=any(y.get('enable_ssl') for y in x.get('services') or []), prof=uid(x.get('ssl_profile_ref')), waf=bool(x.get('waf_policy_ref')), cert=[uid(y) for y in x.get('ssl_key_and_certificate_refs') or []]) for x in vs],
            cert=[dict(id=x.get('uuid'), name=x.get('name'), kind=str(x.get('type') or ''), alg=str((x.get('key_params') or {}).get('algorithm') or '').replace('SSL_KEY_ALGORITHM_', ''), end=str((x.get('certificate') or {}).get('not_after') or '')[:10]) for x in ce or []])
        up = L('/api/useraccountprofile'); bk = L('/api/backupconfiguration'); sc = L('/api/scheduler'); sy = L('/api/alertsyslogconfig'); d = next((x for x in up or [] if x.get('name') == 'Default-User-Account-Profile'), (up or [None])[0])
        return (a.get('Version') or '') + ('-' + a['Patch'] if a.get('Patch') else ''), dict(
            basic=po and bool(po.get('allow_basic_authentication')), http=po and bool(po.get('enable_http')) and not po.get('redirect_to_https'),
            ntp=None if s is None else [str(((x.get('server') or {}).get('addr')) or '') for x in (s.get('ntp_configuration') or {}).get('ntp_servers') or []],
            lock=None if up is None else ((d or {}).get('lockout_constraint') or {}).get('lockout_max_auth_failures', (d or {}).get('max_login_failure_count', 0)),
            backup=None if sc is None or bk is None else dict(on=any(x.get('enabled') and x.get('scheduler_action') == 'SCHEDULER_ACTION_BACKUP' for x in sc), remote=[str(x.get('remote_hostname') or '') for x in bk if x.get('upload_to_remote_host')]),
            tls=tls,
            syslog=None if sy is None else ['%s:%s' % (z.get('syslog_server'), z.get('syslog_server_port')) for x in sy for z in x.get('syslog_servers') or []])
    finally: _bye(c, '/logout', 'POST', '') if not ck.get('csrftoken') else _bye2(c, ck)
def _bye2(c, ck):
    try: c.raw('/logout', 'POST', '', {'X-CSRFToken': ck['csrftoken'], 'Referer': 'https://%s/' % c.host})
    except Exception: pass
RUN = dict(ops=_ops, logs=_logs, networks=_networks, vr=_dr, srm=_dr, sddc=_sddc, avi=_avi)
def read(m, pw):
    """제품 하나를 읽는다. 실패해도 예외를 올리지 않고 이유를 남겨 나머지 점검을 계속한다"""
    o = dict(k=m['k'], host=m['host'], ip='', ver='', v={}, err='')
    if not pw: return dict(o, err='암호를 넣지 않아 읽지 않았습니다.')
    try: o['ip'] = socket.gethostbyname(m['host'])
    except OSError: pass
    try:
        c = net.Client(m['host'], m['pin']); c.port = KIND[m['k']][1]; o['ver'], o['v'] = RUN[m['k']](c, m['user'], pw)
    except (Auth, net.CertChanged) as x: o['err'] = str(x)
    except OSError as x: o['err'] = '접속하지 못했습니다(%s).' % type(x).__name__
    except Exception as x: o['err'] = '응답을 해석하지 못했습니다(%s).' % type(x).__name__
    return o
def ok(d, *k): return [m for m in d.get('mg') or [] if m['k'] in k and not m['err']]
def name(k): return KIND[k][0]
def _all(ms, key, good, bad, fine, show=str):
    """같은 제품이 여러 대면 하나라도 미충족일 때 미충족"""
    z = [(m, m['v'].get(key)) for m in ms]
    if any(v is None for _, v in z): return U, '값을 읽지 못함', []
    f = [m for m, v in z if not good(v)]; return (F, bad, ['%s — %s' % (m['host'], show(m['v'][key])) for m in f]) if f else (P, fine, [])
def judge(i, d):
    """공식 통제 한 건의 판정. 직접 읽지 않은 항목은 None을 돌려주어 담당자 확인으로 남긴다"""
    c, k = i.split('-9.', 1); t = lambda v: str(v).lower() == 'true'; n = lambda v: int(v) if str(v).isdigit() else 0
    if c == 'operations' and ok(d, 'ops'):
        m = ok(d, 'ops'); one = m[0]['v']
        if k == 'session-timeout': return _all(m, 'SESSION_TIMEOUT_IN_MINUTES', lambda v: 0 < n(v) <= 15, '%s분' % one.get('SESSION_TIMEOUT_IN_MINUTES'), '15분 이하', lambda v: '%s분' % v)
        if k == 'concurrent-sessions': return _all(m, 'ALLOW_CONCURRENT_LOGIN_SESSIONS', lambda v: not t(v), '동시 로그인 허용', '동시 로그인 차단', lambda v: '허용')
        if k == 'certificates-validation': return _all(m, 'ENABLE_CERTIFICATE_VALIDATION_STANDARD_WAY', t, '인증서를 확인하지 않음', '인증서 확인', lambda v: '꺼짐')
        if k == 'credential-ownership-enforcement': return _all(m, 'ACTIVATE_CREDENTIAL_OWNERSHIP', t, '꺼짐', '켜짐', lambda v: '꺼짐')
        if k == 'non-imported-vidm': return _all(m, 'ALLOW_NON_IMPORTED_VIDM_USERS_ACCESS', lambda v: not t(v), '접근 허용', '접근 차단', lambda v: '허용')
        if k == 'action-history-retention': return _all(m, 'ACTION_RETENTION_IN_DAYS', lambda v: n(v) >= 365, '%s일' % one.get('ACTION_RETENTION_IN_DAYS'), '365일 이상', lambda v: '%s일' % v)
        if k == 'ceip-disable' and one.get('TELEMETRY_ENABLED') is not None: x = [q['host'] for q in m if t(q['v'].get('TELEMETRY_ENABLED'))]; return (R, '사용 정보 전송 값이 켜져 있음, 화면에서 CEIP 확인 필요', x) if x else (P, '꺼짐', [])
    if c == 'pnr' and ok(d, 'vr', 'srm'):
        m = ok(d, 'vr', 'srm')
        if k == 'time': return _all(m, 'time', lambda v: v['mode'] == 'NTP' and v['ntp'], 'NTP를 쓰지 않음', 'NTP 사용', lambda v: v['mode'] or '설정 없음')
        if k == 'log-forwarding': return _all(m, 'syslog', bool, '원격 로그 서버 없음', '원격 로그 서버 등록', lambda v: '없음')
    return None
