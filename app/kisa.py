# -*- coding: utf-8 -*-
"""KISA 「주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드」 2026판, 가상화 장비 HV-01~HV-25 판정.
판단 기준 칸의 문장을 따른다. 값이 공식(Broadcom) 권장값과 다른 항목은 note 에 적는다."""
import re
P, F, N, R, U = 'pass', 'fail', 'na', 'review', 'unread'
SRC = ('주요정보통신기반시설 기술적 취약점 분석·평가 방법 상세가이드', '한국인터넷진흥원(KISA)', '2026판', 'https://www.kisa.or.kr/2060204/form?page=1&postSeq=22')
G1, G2, G3, G4 = '계정 관리', '시스템 서비스 관리', '가상 머신 관리', '가상 네트워크 관리'
T = {  # 코드: (분류, 중요도, 항목, 양호 기준, 조치)
 1: (G1, '상', '계정 로그오프 · 세션 관리', '웹 콘솔과 Shell 세션을 600초 안에 종료', 'ESX Advanced System Settings에서 UserVars.HostClientSessionTimeout을 600 이하로 설정합니다. vSphere Client는 Administration > Deployment > Client Configuration에서 Session Timeout을 10분 이하로 설정합니다. ESX Shell 세션은 HV-13에서 다룹니다.'),
 2: (G1, '상', '가상화 장비 외부접속 차단', '허용한 IP에서만 관리 콘솔과 원격 접속 가능', 'ESX 방화벽과 vCenter 관리 화면에 관리 대역만 허용합니다. 관리 대역을 먼저 등록해야 접속이 끊기지 않습니다.'),
 3: (G1, '상', '가상화 장비 루트 계정 관리', '별도 관리자 계정을 만들어 관리', '관리자마다 계정을 만들고, 평소에는 root와 기본 관리자 계정을 쓰지 않습니다.'),
 4: (G1, '상', '가상화 장비 계정 관리', '불필요한 공용 계정과 퇴사자 계정이 없음', '쓰지 않는 계정을 제거합니다.'),
 5: (G1, '상', '계정별 권한 관리', '계정에 불필요한 권한이 없음', '관리자 역할을 업무에 필요한 역할로 바꿉니다.'),
 6: (G1, '상', '비밀번호 관리정책', '2종 조합 10자 이상 또는 3종 조합 8자 이상, 90일 이내 변경', 'ESX 8에서는 Security.PasswordQualityControl, ESX 9에서는 Security.PasswordQualityControlPwquality로 암호 복잡도를 설정하고, Security.PasswordMaxDays로 변경 주기를 설정합니다. vCenter는 SSO 구성의 Password Policy에서 설정합니다.'),
 7: (G1, '상', '계정 잠금 임계값', '5회 이하 실패 시 잠금, 600초 이상 유지', 'ESX의 Security.AccountLockFailures · AccountUnlockTime과 vCenter 잠금 정책을 맞춥니다.'),
 8: (G2, '중', '시스템 사용 주의사항 출력', '주의사항을 출력하고 버전 정보를 노출하지 않음', 'Annotations.WelcomeMessage와 vCenter 로그인 메시지를 설정합니다.'),
 9: (G2, '중', 'NTP와 시각 동기화', 'NTP 서버와 시간 동기화', 'NTP 서버를 등록하고 서비스를 시작합니다.'),
 10: (G2, '중', 'SNMP Community String 복잡성', '추측하기 어려운 문자열 사용', 'SNMP를 쓰지 않으면 끄고, 써야 하면 SNMPv3로 바꿉니다.'),
 11: (G2, '상', 'MOB 서비스 비활성화', 'ESX와 vCenter의 MOB 비활성화', 'ESX는 Advanced System Settings에서 Config.HostAgent.plugins.solo.enableMob을 false로 설정합니다. vCenter 7 · 8은 /etc/vmware-vpx/vpxd.cfg의 vpxd 구역에 enableDebugBrowse 값 false를 추가하고 vmware-vpxd 서비스를 다시 시작합니다(Broadcom KB 320012). VCF 9.0 이상의 vCenter는 기본값이 비활성입니다.'),
 12: (G2, '상', 'ESX Shell · SSH 비활성화', 'TSM · TSM-SSH 서비스 중지', '서비스를 중지하고 시작 정책을 수동으로 바꿉니다.'),
 13: (G2, '상', 'ESX Shell 세션 종료 시간', '1~600초', 'UserVars.ESXiShellInteractiveTimeOut을 600으로 설정합니다. 600은 공식 권장값(900초 이하)도 충족합니다.'),
 14: (G2, '중', '원격 로그 서버 이용', '원격 로그 서버로 전송', 'ESX와 vCenter의 원격 로그 서버를 설정합니다.'),
 15: (G2, '상', '시스템 주요 이벤트 로그', '내부 정책에 맞는 로그 수준', 'ESX는 Config.HostAgent.log.level, vCenter는 config.log.level을 info로 유지합니다.'),
 16: (G2, '상', '비휘발성 경로에 로그 저장', '재부팅해도 지워지지 않는 경로', 'ESX Advanced System Settings에서 Syslog.global.logDir을 [데이터스토어 이름] 경로 형식의 영구 저장소 경로로 지정합니다. 감사 기록은 Syslog.global.auditRecord.storageDirectory로 지정하며, 감사 기록 저장이 켜져 있는 동안에는 경로를 바꿀 수 없습니다.'),
 17: (G3, '상', '코어 덤프 수집', '코어 덤프 수집 활성화', '덤프 파일 또는 네트워크 덤프를 설정합니다.'),
 18: (G3, '상', '가상 머신 장치 변경 제한', '장치 변경 방지 설정이 TRUE', 'isolation.device.edit.disable과 isolation.device.connectable.disable을 TRUE로 추가합니다. VM을 끄고 적용합니다.'),
 19: (G3, '상', '가상 머신의 불필요한 장치 제거', 'USB · CD/DVD · 플로피 · 병렬 · 직렬 장치 미연결', '연결을 해제하거나 장치를 제거합니다.'),
 20: (G3, '상', '콘솔 복사 · 붙여넣기 비활성화', '복사 · 붙여넣기 비활성화 또는 제한', 'isolation.tools.copy.disable과 paste.disable을 TRUE로 설정합니다.'),
 21: (G3, '상', '콘솔 드래그 앤 드롭 비활성화', '드래그 앤 드롭 비활성화 또는 제한', 'isolation.tools.dnd.disable을 TRUE로 설정합니다.'),
 22: (G4, '상', '가상 스위치 MAC 주소 변경 거부', 'MAC 주소 변경 거부', '필요한 포트 그룹만 예외로 두고 거부로 바꿉니다.'),
 23: (G4, '상', '가상 스위치 무차별 모드 거부', '무차별 모드 거부', '필요한 포트 그룹만 예외로 두고 거부로 바꿉니다.'),
 24: (G4, '상', '가상 스위치 위조 전송 거부', '위조 전송 거부', '필요한 포트 그룹만 예외로 두고 거부로 바꿉니다.'),
 25: (G4, '상', '주기적 보안 패치와 권고 적용', '패치 절차를 세우고 주기적으로 적용', '보안 취약점 화면의 수정 버전으로 올리고, 점검 주기와 책임자를 정합니다.')}
def n(v):
    try: return int(v)
    except (TypeError, ValueError): return -1
def quality(s):
    """ESX 암호 복잡도 문자열이 KISA 길이 기준을 충족하는지. 해석하지 못하면 None"""
    m = re.search(r'min=([\w,]+)', s)
    if m:
        v = (m[1].split(',') + ['disabled'] * 5)[:5]; lim = [None if x == 'disabled' else n(x) for x in v]      # 1종, 2종, 문구, 3종, 4종
        return lim[0] is None and (lim[1] is None or lim[1] >= 10) and all(x is None or x >= 8 for x in lim[3:])
    m = re.search(r'minlen=(\d+)', s)
    if m: k = len(re.findall(r'[dulo]credit=-\d', s)); return (k >= 3 and int(m[1]) >= 8) or (k == 2 and int(m[1]) >= 10)
    return None
def evaluate(d, S, vuln, ans):
    H = [h for h in d['hosts'] if 'adv' in h]; V = [v for v in d['vms'] if not v['name'].startswith('vCLS')]; sso = d.get('sso') or {}; pol = sso.get('policy') or {}; rest = d.get('rest') or {}; vc = d['vc']; o = {}
    def each(f):
        """호스트마다 True(맞음) · False(틀림) · None(못 읽음)과 값을 받아 [이름, 판정, 값]으로"""
        r = []
        for h in H: k, v = f(h); r.append([h['name'], U if k is None else P if k else F, str(v)])
        return r
    def put(i, rows, extra=(), note=''):
        """extra: vCenter 쪽 [대상, 상태, 값]. 하나라도 미충족이면 미충족, 못 읽은 것이 있으면 충족으로 세지 않는다"""
        a = rows + [list(x) for x in extra]; c = {k: [x for x in a if x[1] == k] for k in (P, F, N, R, U)}
        s = F if c[F] else R if c[R] else U if c[U] else P if c[P] else N; x = c[s]; ri = {id(y) for y in rows}; hs = [y for y in x if id(y) in ri]; ot = [y for y in x if id(y) not in ri]
        t = ([('%s %d대 중 %d대%s' % (unit[i in (18, 19, 20, 21)], len(rows), len(hs), '' if len({y[2] for y in hs}) > 1 or not hs[0][2] else ' — ' + hs[0][2]))] if hs else []) + ['%s — %s' % (y[0], y[2]) for y in ot[:3]] + (['그 밖에 %d개' % (len(ot) - 3)] if len(ot) > 3 else [])
        o[i] = dict(s=s, v=', '.join(t) or '대상 없음', rows=a, note=note)
    unit = {False: '호스트', True: 'VM'}; adv = lambda h, k: h['adv'].get(k)
    def ref(i, *ids, **k): x = [S[q] for q in ids if q in S]; put(i, [], [[q['title'], P if q['status'] == P else q['status'] if q['status'] in (F, N, R, U) else R, q['value']] for q in x], **k)
    if H: put(1, each(lambda h: (None if adv(h, 'UserVars.HostClientSessionTimeout') is None else 0 < n(adv(h, 'UserVars.HostClientSessionTimeout')) <= 600, '%s초' % adv(h, 'UserVars.HostClientSessionTimeout'))), [['vCenter 화면', R, '세션 시간은 vSphere Client 화면에서 확인']], '공식 권장값은 900초입니다. 600초로 맞추면 두 기준을 모두 충족합니다.')
    ref(2, 'esx-9.firewall-restrict-access', 'vcenter-9.vami-firewall-restrict-access')
    own = lambda x: x in ('root', 'dcui', 'vpxuser', 'nsx-user', 'da-user', 'mux_user', 'lldpVim-user') or x.startswith('svc-vcf-')      # ESX 기본 계정과 NSX · SDDC Manager가 만든 계정
    ex = ['%s — %s' % (h['name'], ', '.join(a)) for h in H for a in [[x for x in h.get('accounts') or [] if not own(x)]] if a]
    put(3, [], [['ESX 로컬 계정', R, '기본 · 제품 계정만 있는 호스트 %d대, 다른 계정이 있는 호스트 %d대. 평소 root를 쓰는지 확인' % (len(H) - len(ex), len(ex))]])
    us = [u for u in sso.get('users') or [] if u.lower() != 'administrator']; put(4, [], [[x.split(' — ')[0], R, x.split(' — ', 1)[1]] for x in ex] + ([['vCenter 로컬 계정', R, ', '.join(us) or '기본 계정만 있음']] if 'users' in sso else [['vCenter 로컬 계정', U, '읽지 못함']]))
    ref(5, 'RW.admin-count')
    def pw(h):
        q, m = adv(h, 'Security.PasswordQualityControlPwquality') or adv(h, 'Security.PasswordQualityControl'), n(adv(h, 'Security.PasswordMaxDays')); k = None if q is None else quality(q)
        return None if k is None else k and 0 < m <= 90, '복잡도 %s, 변경 주기 %s' % ('충족' if k else '해석 못 함' if k is None else '미충족', '%d일' % m if 0 < m < 9999 else '제한 없음')
    kd = sum(n(pol.get('vmwPasswordMin%sCount' % x)) > 0 for x in ('UpperCase', 'LowerCase', 'Numeric', 'SpecialChar')); L, D = n(pol.get('vmwPasswordMinLength')), n(pol.get('vmwPasswordLifetimeDays'))
    put(6, each(pw), [['vCenter 암호 정책', (P if (L >= 8 and kd >= 3 or L >= 10 and kd >= 2) and 0 < D <= 90 else F) if pol else U, '최소 %d자 · %d종, 변경 주기 %s' % (L, kd, '%d일' % D if 0 < D < 9999 else '제한 없음') if pol else '읽지 못함']],
        'Broadcom 공식 가이드는 정기 변경을 강제하지 말라고 권고합니다. 국내 기준을 따를지 기관 정책으로 정하고, 한쪽은 예외로 기록합니다.')
    A, B = n(pol.get('vmwPasswordChangeMaxFailedAttempts')), n(pol.get('vmwPasswordChangeAutoUnlockIntervalSec'))
    put(7, each(lambda h: (0 < n(adv(h, 'Security.AccountLockFailures')) <= 5 and n(adv(h, 'Security.AccountUnlockTime')) >= 600, '%s회 · %s초' % (adv(h, 'Security.AccountLockFailures'), adv(h, 'Security.AccountUnlockTime')))), [['vCenter 잠금 정책', (P if 0 < A <= 5 and (B == 0 or B >= 600) else F) if pol else U, '%d회 · %d초' % (A, B) if pol else '읽지 못함']], '공식 권장값은 VCF 9.1 기준 vCenter 잠금 유지 300초, vSphere 8.0 기준 0(자동 해제 없음)입니다. KISA는 600초 이상을 예로 듭니다. 600초 이상 또는 0으로 설정하면 KISA 기준을 충족합니다.' if pol else '')
    iss = vc.get('etc.issue', ''); ver = lambda s: bool(re.search(r'\d+\.\d+\.\d+', s))
    put(8, each(lambda h: (lambda w: (bool(w.strip()) and not ver(w), '없음' if not w.strip() else '버전 정보 노출' if ver(w) else '설정됨'))(adv(h, 'Annotations.WelcomeMessage') or '')), [['vCenter 콘솔 문구', F if not iss.strip() or ver(iss) else P, '버전 정보 노출' if ver(iss) else '없음' if not iss.strip() else '설정됨'], ['vCenter 로그인 메시지', R, 'vSphere Client 화면에서 확인']])
    nt = rest.get('ntp'); put(9, each(lambda h: (bool(h.get('ntp')) and any((h['svc'].get(q) or ['False'])[0] == 'True' for q in ('ntpd', 'ptpd')), ', '.join(h.get('ntp') or []) or '서버 없음')), [['vCenter', U if nt is None else P if nt else F, ', '.join(nt or []) or ('읽지 못함' if nt is None else '없음')]])
    def snmp(h):
        if h.get('snmpOn') == 'false': return [h['name'], N, 'SNMP 사용 안 함']
        if not h.get('snmpOn'): return [h['name'], U, '읽지 못함']
        w = h.get('snmpWeak'); return [h['name'], N if w is None else F if w else P, 'v1 · v2c 문자열 없음' if w is None else '약한 문자열 %d개' % w if w else '복잡도 충족']
    put(10, [snmp(h) for h in H], [['vCenter SNMP 수신자', R, '%d개 켜짐, 문자열은 vSphere Client 화면에서 확인' % len(d['snmpRecv'])]] if d.get('snmpRecv') else [])
    mb = str(d.get('mob', '')).lower(); put(11, each(lambda h: (None if adv(h, 'Config.HostAgent.plugins.solo.enableMob') is None else adv(h, 'Config.HostAgent.plugins.solo.enableMob').lower() == 'false', '켜짐' if (adv(h, 'Config.HostAgent.plugins.solo.enableMob') or '').lower() == 'true' else '꺼짐')), [['vCenter', F if mb == 'true' else P if mb == 'false' else U, {'true': '켜짐', 'false': '꺼짐'}.get(mb, '읽지 못함')]])
    put(12, each(lambda h: (all((h['svc'].get(k) or ['False'])[0] == 'False' for k in ('TSM', 'TSM-SSH')), ' · '.join('%s %s' % (m, '실행 중' if (h['svc'].get(k) or ['False'])[0] == 'True' else '중지') for k, m in (('TSM', 'Shell'), ('TSM-SSH', 'SSH'))))))
    put(13, each(lambda h: (0 < n(adv(h, 'UserVars.ESXiShellInteractiveTimeOut')) <= 600, '%s초' % adv(h, 'UserVars.ESXiShellInteractiveTimeOut'))))
    ref(14, 'esx-9.log-forwarding', 'vcenter-9.log-forwarding')
    LV = ('info', 'verbose', 'trivia'); vl = vc.get('config.log.level', '').lower(); put(15, each(lambda h: ((adv(h, 'Config.HostAgent.log.level') or '').lower() in LV, adv(h, 'Config.HostAgent.log.level') or '없음')), [['vCenter', P if vl in LV else F if vl else U, vl or '읽지 못함']], '양호 여부는 기관의 내부 로그 정책으로 최종 판단합니다.')
    ref(16, 'esx-9.log-persistent', 'esx-9.log-audit-persistent')
    put(17, each(lambda h: (None if h.get('dumpNet') is None or 'dumpFile' not in h else bool(h['dumpFile'] or h['dumpPart']) or h['dumpNet'] == 'true', '덤프 파일' if h.get('dumpFile') else '덤프 파티션' if h.get('dumpPart') else '네트워크 덤프' if h.get('dumpNet') == 'true' else '설정 없음')), note='KISA는 네트워크 덤프를 예로 들지만, 덤프 파일과 파티션도 수집 기능으로 봤습니다.')
    def ecs(keys, missing):
        r = []
        for v in V:
            e = {k.lower(): x.lower() for k, x in (v.get('ec') or {}).items()}; g = [e.get(k) for k in keys]
            r.append([v['name'], F if 'false' in g else missing if None in g else P, '허용으로 설정됨' if 'false' in g else '설정값 없음' if None in g else 'TRUE'])
        return r
    if V:
        put(18, ecs(['isolation.device.edit.disable', 'isolation.device.connectable.disable'], F), note='값이 없어도 vSphere 기본값은 제한입니다. KISA는 설정이 없으면 취약으로 판정합니다. 그래서 공식 기준에서는 충족인 VM도 여기서는 미충족입니다.')
        put(19, [[v['name'], F if v['devs'] or v.get('cd') else P, ', '.join(v['devs'] + ['%s 연결' % c for c in v.get('cd') or []]) or '없음'] for v in V])
        nb = '값이 없으면 vSphere 기본값은 비활성화입니다. 기관이 값을 직접 넣도록 요구하는지 확인합니다.'
        put(20, ecs(['isolation.tools.copy.disable', 'isolation.tools.paste.disable'], R), note=nb); put(21, ecs(['isolation.tools.dnd.disable'], R), note=nb)
    for i, k in ((22, 'mac'), (23, 'promisc'), (24, 'forged')):
        q = [['%s / %s' % (h['name'], s['name']), F if s[k] == 'True' else P, '허용' if s[k] == 'True' else '거부'] for h in H for s in h.get('sw') or [] if s[k]] + [[p['name'], F if p[k] == 'True' else P, '허용' if p[k] == 'True' else '거부'] for p in d['pgs'] if p[k]]
        put(i, [], q); b = sum(x[1] == F for x in q)
        if q: o[i]['v'] = '스위치 · 포트 그룹 %d개 중 %d개 허용' % (len(q), b) if b else '%d개 모두 거부' % len(q)
    b = {v['id'] for v in vuln if v['status'] == F}; put(25, [], [['보안 권고', F if b else R, '미적용 %d건' % len(b) if b else '미적용 없음. 패치 절차와 주기는 담당자 확인']])
    out = []
    for i, (g, sev, t, want, how) in T.items():
        x = o.get(i) or dict(s=N, v='대상 없음', rows=[], note=''); c = 'HV-%02d' % i; a = ans.get(c); q = dict(code=c, group=g, sev=sev, title=t, want=want, how=how, **x); q['open'] = q['s'] in (R, U)
        if a:
            q['ans'] = a
            if q['open'] and a.get('s') in (P, F, N): q['seen'] = q['v']; q['s'] = a['s']; q['v'] = '고객 답변' + (' — ' + a['note'] if a.get('note') else '')
        out.append(q)
    return out
