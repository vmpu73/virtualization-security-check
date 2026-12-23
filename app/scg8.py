# -*- coding: utf-8 -*-
"""vSphere 8.x 환경에는 vSphere 8.0 공식 기준(SCG 8.0)을 적용한다. 판정은 9.1 통제로 한 번 하고, 8.0 기준과 권장값이 다른 항목만 다시 판정한다."""
import json, os, re
P, F, N, R, U = 'pass', 'fail', 'na', 'review', 'unread'
VER = '803-20260612-01'
URL = 'https://github.com/vmware/vcf-security-and-compliance-guidelines/tree/main/security-configuration-hardening-guide/vsphere/8.0'
ROW = [dict(zip(('id', 'k', 'want', 'prio', 'title', 'where', 'cmd', 'param'), r)) for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data/scg8.json'), encoding='utf-8'))]
MAP = {}
for r in ROW:
    r['prio'] = r['prio'][:2] if r['prio'][:1] == 'P' else 'P2'      # 'P0 Upon Feature Enablement' → P0, 'Advanced' → 선택
    for k in ([r['k'] + '-esa', r['k'] + '-osa'] if (r['k'] or '').endswith('transit') else [r['k']] if r['k'] else []): MAP.setdefault(k, []).append(r)
A, C = '관리 접근 차단', '흔적 보존 · 탐지'
PART = '부분 자동'
SSH = '권장값은 제품 기본값과 같습니다. 다르면 누가 왜 바꿨는지 먼저 확인합니다.'
NEW = {  # 8.0 기준에만 있는 통제: 영역, 이름, 이유, 읽는 곳, 우리말 권장값, 조치할 때 확인할 점
 'account-vpxuser': (A, 'vpxuser 계정 Shell 사용', 'vCenter가 호스트를 관리할 때 쓰는 계정이 명령 창까지 열 수 있으면 탈취됐을 때 피해가 커집니다.', 'vpxShell', '사용 안 함 (false)', '바꾼 뒤에는 vCenter에서 다른 계정의 Shell 사용 여부를 바꿀 수 없고 호스트마다 따로 바꿔야 합니다.'),
 'ad-auth-proxy': (A, 'AD 가입 때 Authentication Proxy 사용', 'AD 가입 계정의 암호를 호스트 설정에 남기지 않습니다.', None, 'AD에 가입했다면 사용', '호스트를 AD에 가입한 경우에만 해당합니다.'),
 'deactivate-cim': (A, 'CIM 서비스', '쓰지 않는 관리 서비스를 줄입니다.', 'svc:sfcbd-watchdog', '중지, 수동 시작', '하드웨어 감시 도구가 쓰는지 먼저 확인합니다.'),
 'deactivate-slp': (A, 'SLP 서비스', 'ESX를 노린 랜섬웨어가 이 서비스의 취약점을 이용했습니다.', 'svc:slpd', '중지, 수동 시작', '쓰는 도구가 없는지 확인하고 중지합니다.'),
 'logs-level-global': (C, 'syslog 상세 수준', '너무 낮으면 침해 흔적이 남지 않습니다.', 'adv:Syslog.global.logLevel', 'error', '상세 수준을 올리면 로그 저장 공간을 더 씁니다.'),
 'ssh-fips': (A, 'SSH 검증 암호 모듈', '검증된 암호 모듈만 쓰게 합니다.', 'sshFips', '사용 (true)', SSH),
 'ssh-fips-ciphers': (A, 'SSH 암호 방식', '오래된 암호 방식을 막습니다.', 'ssh:ciphers', '검증된 암호 방식만', SSH),
 'ssh-gateway-ports': (A, 'SSH 외부 포트 전달', '호스트를 다른 곳으로 가는 통로로 쓰지 못하게 합니다.', 'ssh:gatewayports', '사용 안 함 (no)', SSH),
 'ssh-host-based-auth': (A, 'SSH 호스트 기반 인증', '다른 서버를 믿고 암호 없이 들여보내는 방식을 막습니다.', 'ssh:hostbasedauthentication', '사용 안 함 (no)', SSH),
 'ssh-idle-timeout-count': (A, 'SSH 무응답 허용 횟수', '방치된 접속을 끊습니다.', 'ssh:clientalivecountmax', '3회', SSH),
 'ssh-idle-timeout-interval': (A, 'SSH 응답 확인 간격', '방치된 접속을 끊습니다.', 'ssh:clientaliveinterval', '200초', SSH),
 'ssh-login-banner': (A, 'SSH 안내문 파일', '접속 전에 무단 접속 금지 안내문을 보여 줍니다.', 'ssh:banner', '/etc/issue', SSH),
 'ssh-rhosts': (A, 'SSH rhosts 무시', '사용자 폴더의 신뢰 목록으로 로그인하는 옛 방식을 막습니다.', 'ssh:ignorerhosts', '사용 (yes)', SSH),
 'ssh-stream-local-forwarding': (A, 'SSH 소켓 전달', '호스트를 다른 곳으로 가는 통로로 쓰지 못하게 합니다.', 'ssh:allowstreamlocalforwarding', '사용 안 함 (no)', SSH),
 'ssh-tcp-forwarding': (A, 'SSH TCP 전달', '호스트를 다른 곳으로 가는 통로로 쓰지 못하게 합니다.', 'ssh:allowtcpforwarding', '사용 안 함 (no)', SSH),
 'ssh-tunnels': (A, 'SSH 터널', '호스트를 다른 곳으로 가는 통로로 쓰지 못하게 합니다.', 'ssh:permittunnel', '사용 안 함 (no)', SSH),
 'ssh-user-environment': (A, 'SSH 사용자 환경 변수', '접속한 사람이 실행 환경을 바꿔 제한을 피하지 못하게 합니다.', 'ssh:permituserenvironment', '사용 안 함 (no)', SSH),
 'tls-protocols': (A, '옛 TLS 버전 차단', '오래된 암호 통신을 막습니다.', 'adv:UserVars.ESXiVPsDisabledProtocols', 'SSLv3, TLS 1.0, TLS 1.1 차단', 'TLS 1.2를 지원하지 않는 옛 도구가 있는지 확인합니다.'),
 'fips-enable': (A, 'vCenter 검증 암호 모듈(FIPS)', '검증된 암호 모듈만 쓰게 합니다.', None, '사용 (true)', 'vCenter가 재부팅되고 일부 암호 방식을 쓸 수 없게 됩니다. 연동 제품이 지원하는지 먼저 확인합니다.')}
def nid(r): return r['id'].replace('esxi-', 'esx-')
IDS = {nid(r) for r in ROW if not r['k']}
def on(d): return d['version'].startswith('8')
def rejudge(i, hosts, d):
    """8.0 기준의 권장값이 9.1과 다른 세 가지"""
    k = i['id']
    def each(get, ok):
        rs = [[h['name'], N if get(h) in (None, '', 'None') else P if ok(get(h)) else F, str(get(h) or '')] for h in hosts]; b = sum(x[1] == F for x in rs)
        if all(x[1] == N for x in rs): return
        i.update(rows=rs, status=F if b else P, value='호스트 %d대 중 %d대 미충족' % (len(rs), b) if b else '%d대 모두 충족' % len(rs))
    if k == 'esx-9.api-soap-timeout': each(lambda h: h['adv'].get('Config.HostAgent.vmacore.soap.sessionTimeout'), lambda v: v.strip() == '10'); i['want'] = '10'
    if k == 'esx-9.password-max-age': each(lambda h: h['adv'].get('Security.PasswordMaxDays'), lambda v: v.isdigit() and int(v) >= 9999); i['want'] = '9999'
    if k == 'esx-9.tls-ciphers': each(lambda h: h.get('tls'), lambda v: v.startswith('NIST_2024')); i['want'] = 'NIST_2024 이상'
    if k == 'esx-9.api-soap-timeout': i['want'] = '10분'
    if k == 'esx-9.password-complexity':
        W8 = 'similar=deny retry=3 min=disabled,disabled,disabled,disabled,15 max=64'; each(lambda h: h['adv'].get('Security.PasswordQualityControl'), lambda v: set(v.strip('"').split()) == set(W8.split())); i['want'] = '8.0 기준 권장 문자열 (공식 조치 명령 참고)'
        i['how'] = 'ESXi Advanced System Settings에서 Security.PasswordQualityControl을 권장값으로 설정합니다. 다음 암호 변경부터 적용됩니다.'
    if k == 'vcenter-9.account-lockout-duration':
        i['want'] = '0 (자동 잠금 해제 없음)'; m = re.match(r'(\d+)초', i.get('value') or '')
        if m: i['status'] = P if int(m[1]) == 0 else F
        i['how'] = 'vCenter SSO 구성의 Lockout Policy에서 Unlock time을 0으로 설정합니다. 0으로 설정하면 잠긴 계정이 자동으로 풀리지 않으므로 administrator@vsphere.local 계정 정보가 유효한지 먼저 확인합니다. VCF 9.1 기준의 권장값은 300초입니다.'
    if k == 'vcenter-9.tls-ciphers':
        t = ((d.get('rest') or {}).get('tls') or {}).get('profile'); i['want'] = 'NIST_2024 이상'
        if t: i.update(status=P if t.startswith('NIST_2024') else F, value=t)
def read(h, src):
    if src[:4] == 'svc:': s = h['svc'].get(src[4:]); return None if s is None else s
    if src[:4] == 'adv:': return h['adv'].get(src[4:])
    if src[:4] == 'ssh:': return (h.get('ssh8') or {}).get(src[4:])
    return h.get(src)
def good(k, v, want):
    if k in ('deactivate-cim', 'deactivate-slp'): return v[0] == 'False' and v[1] != 'on'
    if k == 'ssh-fips-ciphers': return set(v.split(',')) <= set(want.split(','))
    if k == 'tls-protocols': return set(want.strip('"').split(',')) <= set(v.replace(' ', '').lower().split(','))
    if k == 'logs-level-global': return v.lower() in ('error', 'warning', 'notice', 'info', 'debug')
    if k == 'ssh-idle-timeout-count': return v.isdigit() and int(v) <= 3
    if k == 'ssh-idle-timeout-interval': return v.isdigit() and 0 < int(v) <= 200
    return v.strip().lower() == want.strip().lower()
def apply(d, out, hosts):
    for i in out:
        m = MAP.get(i['id'])
        if m:
            i.update(base='8.0', id8=', '.join(x['id'] for x in m), url8=URL)
            if i['id'][:2] != 'RW': i['otitle'] = m[0]['title']; i['prio'] = m[0]['prio']; i['want_en'] = m[0]['want']; i['where'] = m[0]['where'] if m[0]['where'] not in ('', 'N/A') else i['where']
            if i['id'][:2] != 'RW' and m[0]['cmd'] not in ('', 'N/A') : i['cmd'] = '\n'.join(x['cmd'] for x in m if x['cmd'] not in ('', 'N/A'))
            rejudge(i, hosts, d)
        elif i['origin'] == '공식' and i['id'].split('-9.')[0] in ('esx', 'vcenter', 'vm', 'guest', 'vsan'): i['base'] = '9.1+'
    H = [h for h in hosts if h['version'].startswith('8')]
    for r in ROW:
        if r['k']: continue
        k = r['id'].split('.', 1)[1]; area, t, why, src, want, how = NEW[k]; rows = []
        if k == 'ad-auth-proxy':
            j = [h['name'] for h in H if h.get('adDomain')]; st, v = ('ask', 'AD 가입 호스트 %d대' % len(j)) if j else (N, 'AD에 가입한 호스트 없음'); rows = [[x, st, ''] for x in j]
        elif k == 'fips-enable':
            x = ((d.get('rest') or {}).get('fips') or {}).get('enabled'); st, v = (U, '이번 수집에서 읽지 않음') if x is None else (P, '켜짐') if x else (F, '꺼짐')
        else:
            z = [(h['name'], read(h, src)) for h in H]; z = [(n, None if x in ('', 'None') else x) for n, x in z]
            rows = [[n, U if x is None else P if good(k, x, r['want']) else F, '' if x is None else ('실행 중' if x[0] == 'True' else '중지') + (' · 자동 시작' if x[1] == 'on' else '') if isinstance(x, list) else x] for n, x in z]; b = sum(x[1] == F for x in rows); u = sum(x[1] == U for x in rows)
            if src[:4] == 'svc:' and u == len(rows): st, v, rows = N, '이 버전에 없는 서비스', []
            else: st, v = (F, '호스트 %d대 중 %d대 미충족' % (len(rows), b)) if b else (U, '이번 수집에서 읽지 않음') if u else (P, '%d대 모두 충족' % len(rows))
        out.append(dict(area=area, id=nid(r), title=t, why=why, tier=PART, how=how, status=st, value=v, rows=rows, scope='호스트' if r['id'][:4] == 'esxi' else '기타', origin='공식', prio=r['prio'], want=want, want_en=r['want'], url=URL, otitle=r['title'], where=r['where'], impact='', feature='', cmd='' if r['cmd'] == 'N/A' else r['cmd'], base='8.0', id8=r['id'], url8=URL))
