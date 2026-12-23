# -*- coding: utf-8 -*-
"""공식 통제(SCG 9.1) 추가 점검. 수집되지 않은 값은 결과에서 빼고, 추측으로 채우지 않는다."""
import ipaddress
P, F, N, R = 'pass', 'fail', 'na', 'review'
A, B, C, D, G, NS, ST = '관리 접근 차단', '무단 실행 차단', '흔적 보존 · 탐지', 'VM 보호', '권한 · 가용성', '확산 차단(NSX)', '네트워크 · 저장소'
AUTO, PART, MAN = '자동', '부분 자동', '수동'
OK = '업무 영향이 없습니다.'
SKIP = object()
# --- 호스트 고급 설정: 값이 권장값과 같은지 (영역, ID, 제목, 왜, 조치, 조치할 때)
ADV = [
 (A,'esx-9.ceip-disable','호스트 사용 정보 전송(CEIP)','호스트 정보가 외부로 나가는 통로를 줄입니다.',AUTO,OK),
 (B,'esx-9.cpu-hyperthread-warning','CPU 취약점 경고','경고를 숨기면 조치되지 않은 CPU 취약점을 알아채지 못합니다.',AUTO,OK),
 (A,'esx-9.password-max-age','ESX 암호 만료 기간','강제 만료는 쉬운 암호를 만들게 하므로 공식 기준은 만료를 두지 않습니다.',PART,'고객 암호 정책과 다를 수 있으니 먼저 확인합니다.'),
 (B,'esx-9.memory-tiering-encryption','확장 메모리(NVMe) 암호화','메모리 내용이 디스크 장치에 그대로 남는 것을 막습니다.',PART,'메모리 계층화를 쓰는 호스트에만 해당합니다.'),
 (ST,'esx-9.network-dvfilter','네트워크 필터 연결 주소','VM 통신을 가로채는 기능에 주소가 지정돼 있는지 확인합니다.',PART,'보안 제품이 쓰는 값이면 예외로 기록합니다.'),
 (ST,'esx-9.network-rpf-promisc','도청 허용 포트의 Source 검사','같은 통신이 겹쳐 들어오거나 위조되는 것을 줄입니다.',PART,'중첩 가상화처럼 도청 허용 포트를 쓰는 곳에서 먼저 시험합니다.'),
 (B,'esx-9.vmotion-encryption-offload','vMotion 암호화 가속','암호화 부담을 하드웨어로 넘깁니다.',AUTO,OK),
 (B,'esx-9.forensic-snapshots','메모리 분석용 스냅샷','평소에 켜 두면 VM 메모리 내용이 파일로 빠져나갈 수 있습니다.',AUTO,OK),
]
VMEC = [  # (ID, 키, 제목, 왜, 방식) T=미설정이면 충족, X=값이 반드시 있어야 충족
 ('vm-9.deactivate-console-copy','콘솔 복사','VM 화면에서 관리자 PC로 내용이 복사되는 것을 막습니다.','T'),
 ('vm-9.deactivate-console-paste','콘솔 붙여넣기','관리자 PC의 내용이 VM으로 넘어가는 것을 막습니다.','T'),
 ('vm-9.isolation-tools-dnd-deactivate','콘솔 끌어 놓기','콘솔을 통한 파일 이동을 막습니다.','T'),
 ('vm-9.deactivate-disk-shrinking-shrink','가상 디스크 축소','VM 안의 일반 사용자가 디스크를 망가뜨릴 수 있는 기능입니다.','T'),
 ('vm-9.deactivate-disk-shrinking-wiper','가상 디스크 정리','디스크 축소와 같은 이유로 막습니다.','T'),
 ('vm-9.isolation-device-connectable-deactivate','VM 안에서 장치 연결 변경','VM 안에서 네트워크 카드나 CD를 떼고 붙이지 못하게 합니다.','T'),
 ('vm-9.restrict-host-info','VM에 호스트 정보 제공','공격자가 VM 안에서 호스트 정보를 알아내지 못하게 합니다.','T'),
 ('vm-9.limit-setinfo-size','VM 정보 파일 크기 제한','VM이 설정 파일을 키워 저장소를 채우는 것을 막습니다.','T'),
 ('vm-9.log-retention','VM 로그 보관 개수','로그가 저장소를 채우거나 너무 빨리 지워지는 것을 막습니다.','T'),
 ('vm-9.log-rotation-size','VM 로그 파일 크기','로그가 저장소를 채우는 것을 막습니다.','T'),
 ('vm-9.efi-boot-types','부팅 장치 제한','CD나 네트워크로 부팅해 디스크 내용을 빼내는 것을 막습니다.','X'),
 ('vm-9.vmrc-lock','콘솔 종료 때 화면 잠금','관리자가 콘솔을 닫은 뒤 열린 화면을 다른 사람이 쓰는 것을 막습니다.','X'),
]
def cnt(bad, total, good, unit='대'): return (F, '%d%s 중 %d%s 미충족' % (total, unit, len(bad), unit)) if bad else (P, good)

DIR = {'esx-9.shell-interactive-timeout': 'le', 'esx-9.shell-timeout': 'le', 'esx-9.account-lockout-max-attempts': 'le', 'esx-9.ad-admin-validate-interval': 'le', 'esx-9.api-soap-timeout': 'le', 'esx-9.dcui-timeout': 'le', 'esx-9.session-timeout': 'le', 'esx-9.account-lockout-duration': 'ge', 'esx-9.account-password-history': 'ge'}
VDIR = {'log.keepOld': 'ge', 'log.rotateSize': 'le', 'tools.setInfo.sizeLimit': 'le'}      # VM 고급 설정의 숫자 기준 방향
def host_rules(SCG, num):
    """rules.HOST 와 같은 형식. 값이 없으면 (N, …) 를 주고, 전 호스트가 N 이면 evaluate 가 뺀다."""
    def adv(rid):
        k, w = SCG[rid]['config_parameter'], SCG[rid]['suggested_value'].strip().strip('"')
        def f(h):
            v = h['adv'].get(k)
            if v is None: return N, '이 버전에 없거나 읽지 못한 설정'
            ok = v.strip().lower() == w.lower(); dr = DIR.get(rid)
            if dr and num(v) >= 0 and w.isdigit(): ok = 0 < num(v) <= int(w) if dr == 'le' else num(v) >= int(w)
            return (P if ok else F), v or '(비어 있음)'
        return f
    def val(key, ok, show=str, none='값을 읽지 못함'):
        def f(h):
            v = h.get(key)
            if v in (None, '', []): return N, none
            r = ok(v); return (r if isinstance(r, str) else P if r else F), show(v)
        return f
    yn = lambda a, b: (lambda v: a if str(v).lower() == 'true' else b)
    def exc(h):
        if 'exceptions' not in h: return N, '값을 읽지 못함'
        e = h['exceptions']; return (R, ', '.join(e)) if e else (P, '없음')
    def ban(h):
        v = h['adv'].get('Annotations.WelcomeMessage')
        return (N, '값을 읽지 못함') if v is None else (P, '설정됨') if v.strip() else (F, '없음')
    def sec(k, name):
        def f(h):
            if 'sw' not in h: return N, '값을 읽지 못함'
            b = [x['name'] for x in h['sw'] if x[k] == 'True']; return (F, ', '.join(b)) if b else (P, '모두 거부' if h['sw'] else '표준 스위치 없음')
        return f
    def vgt(h):
        if 'sw' not in h: return N, '값을 읽지 못함'
        b = [x['name'] for x in h['sw'] if x.get('vlan') == 4095]; return (F, ', '.join(b)) if b else (P, '없음')
    def chap(h):
        i = [x for x in h.get('iscsi') or [] if x['targets']]
        if not i: return N, 'iSCSI 저장소 없음'
        b = [x['dev'] for x in i if not x['mutual']]; return (F, '양방향 인증 없음: ' + ', '.join(b)) if b else (P, '양방향 인증')
    def mgmt(h):
        v = h.get('vmk')
        if not v: return N, '값을 읽지 못함'
        def net(x):
            try: return ipaddress.ip_interface('%s/%s' % (x['ip'], x['mask'])).network if x.get('ip') and x.get('mask') else None
            except ValueError: return None
        m = [x for x in v if x['mgmt']]; o = [x for x in v if not x['mgmt'] and x['ip'] and net(x) is not None and net(x) in [net(y) for y in m]]; mix = [x['name'] for x in m if x['vmotion'] or x['vsan']]
        if mix: return F, '관리와 다른 용도를 함께 씀: ' + ', '.join(mix)
        return (R, '관리망과 같은 대역: ' + ', '.join(x['name'] for x in o)) if o else (P, ', '.join('%s %s' % (x['name'], x['ip']) for x in m))
    def vmo(h):
        v = h.get('vmk')
        if not v: return N, '값을 읽지 못함'
        x = [i['name'] for i in v if i['vmotion']]; return (P, ', '.join(x)) if x else (F, '없음')
    o = [(a, i, t, w, k, how, adv(i)) for a, i, t, w, k, how in ADV]
    return o + [
     (A,'esx-9.disable-accounts-dcui','dcui 계정 Shell 사용','콘솔 전용 계정으로 명령창에 들어갈 수 있는 숨은 통로입니다.',AUTO,'8.0 이상에서 바꿀 수 있습니다. 콘솔 화면 사용에는 영향이 없습니다.',val('dcuiShell',lambda v:v.lower()=='false',yn('허용','차단'))),
     (A,'esx-9.lockdown-exception-users','Lockdown 예외 사용자','Lockdown을 켜도 이 계정은 호스트에 직접 들어갈 수 있습니다.',MAN,'계정마다 필요한 이유를 확인합니다.',exc),
     (A,'esx-9.firewall-incoming-default','ESX 방화벽 기본 차단','허용하지 않은 통신을 기본으로 막는지 확인합니다.',AUTO,OK,val('fwIncoming',lambda v:v.lower()=='false',yn('기본 허용','기본 차단'))),
     (A,'esx-9.tls-ciphers','ESX 암호화 통신 수준','오래된 암호 방식을 허용하면 관리 통신이 엿보일 수 있습니다.',PART,'TLS 1.3을 지원하지 않는 관리 · 백업 도구가 있으면 접속이 끊깁니다. 재부팅이 필요합니다.',val('tls',lambda v:v=='NIST_2024_TLS_13_ONLY')),
     (A,'esx-9.login-message','ESX 로그인 안내문','무단 접속을 금지한다는 고지입니다. 사고 때 법적 근거가 됩니다.',AUTO,'문구는 고객 법무 검토를 거칩니다.',ban),
     (A,'esx-9.vmk-management','관리 통신 분리','관리 통신이 다른 통신과 섞이면 엿보거나 넘어올 수 있습니다.',MAN,'네트워크 설계를 바꿔야 합니다.',mgmt),
     (B,'esx-9.entropy','암호화 난수 원본','난수가 약하면 암호화 키를 추측당할 수 있습니다.',PART,'재부팅이 필요합니다.',val('entropy',lambda v:'disablehwrng=false' in [x.lower() for x in v] and 'entropysources=0' in [x.lower() for x in v],', '.join)),
     (B,'esx-9.key-persistence','암호화 키 호스트 저장','서버를 도난당하면 저장된 키로 VM을 풀 수 있습니다.',PART,'물리 출입이 통제되는 곳에서만 예외로 씁니다.',val('keyPersist',lambda v:v.lower()=='false',yn('켜짐','꺼짐'))),
     (B,'esx-9.tpm-configuration','호스트 설정 TPM 암호화','부팅 디스크를 빼내도 설정을 읽지 못하게 합니다.',MAN,'서버에 TPM 2.0이 필요합니다.',val('encMode',lambda v:v.upper()=='TPM')),
     (B,'esx-9.tpm-trusted-binaries','설치된 프로그램만 실행을 TPM으로 강제','공격자가 실행 차단 설정을 끄고 재부팅하는 것을 막습니다.',MAN,'TPM 2.0과 Secure Boot가 먼저 필요합니다.',val('execOnlyTpm',lambda v:v.lower()=='true',yn('켜짐','꺼짐'))),
     (C,'esx-9.log-filter','로그 걸러 내기','공격자가 특정 로그만 남지 않게 숨길 수 있는 기능입니다.',AUTO,OK,val('logFilter',lambda v:v.lower()=='false',yn('켜짐','꺼짐'))),
     (ST,'esx-9.network-standard-reject-promiscuous-mode','표준 스위치 도청 차단','VM이 다른 VM의 통신을 엿보는 것을 막습니다.',PART,'필요한 곳은 예외로 기록합니다.',sec('promisc','')),
     (ST,'esx-9.network-standard-reject-mac-changes','표준 스위치 MAC 변경 차단','VM이 다른 장비로 위장하는 것을 막습니다.',PART,'이중화 제품이 쓰는지 확인합니다.',sec('mac','')),
     (ST,'esx-9.network-standard-reject-forged-transmit','표준 스위치 위조 전송 차단','Source 주소를 속인 통신을 막습니다.',PART,'이중화 제품이 쓰는지 확인합니다.',sec('forged','')),
     (ST,'esx-9.network-vgt','표준 스위치 전체 VLAN 전달','VM 한 대가 모든 VLAN에 접근하는 설정(VLAN 4095)입니다.',PART,'쓰는 VM이 있는지 확인합니다.',vgt),
     (ST,'esx-9.iscsi-mutual-chap','iSCSI 양방향 인증','가짜 저장소나 가짜 호스트가 붙는 것을 막습니다.',PART,'저장 장비와 동시에 바꿔야 합니다. 순서가 틀리면 저장소가 끊깁니다.',chap),
     (G,'vcenter-9.service-resilience-vmotion','호스트별 vMotion 네트워크','vMotion이 없으면 VM을 끄지 않고 패치할 수 없습니다.',PART,'전용 네트워크가 필요합니다.',vmo),
    ]

def global_rules(d, SCG):
    o = []; V = [v for v in d['vms'] if not v['name'].startswith('vCLS') and 'ec' in v]
    def add(area, rid, t, why, tier, how, res, det=()):
        if res is not SKIP: o.append((area, rid, t, why, tier, how, res, list(det)))
    if V:
        for rid, t, why, m in VMEC:
            k, w = SCG[rid]['config_parameter'], SCG[rid]['suggested_value'].split(' or ')[0].strip()
            dr = VDIR.get(k); good = lambda x: x.lower() == w.lower() or bool(dr and x.isdigit() and w.isdigit() and (int(x) >= int(w) if dr == 'ge' else 0 < int(x) <= int(w)))
            b = [v['name'] + ' — ' + (v['ec'].get(k) or '설정 없음') for v in V if not good(v['ec'].get(k, w) if m == 'T' else v['ec'].get(k, ''))]
            add(D, rid, t, why, PART, 'VM 고급 설정을 바꾸고 VM을 껐다 켜야 반영됩니다.', cnt(b, len(V), '모두 충족'), b)
        for rid, t, why, f, how in [
         ('vm-9.dvfilter','VM 통신 가로채기 필터','VM의 통신을 중간에서 보는 필터가 붙어 있는지 확인합니다.',lambda v:any('.filter' in k for k in v['ec']),'보안 제품이 붙인 것이면 예외로 기록합니다.'),
         ('vm-9.transparentpagesharing-inter-vm-enabled','VM 메모리 공유 예외','VM끼리 메모리를 나눠 쓰도록 따로 푼 VM을 찾습니다.',lambda v:'sched.mem.pshare.salt' in v['ec'],'푼 이유를 확인합니다.'),
         ('vm-9.log-enable','VM 로그 기록','VM에서 일어난 일을 남깁니다.',lambda v:v['logging']!='True','VM을 끄고 바꿉니다.'),
         ('vm-9.persistent-disk','끄면 지워지는 디스크','재부팅하면 변경이 사라져 침해 흔적도 함께 없어집니다.',lambda v:v['nonpers']>0,'VM을 끄고 바꿉니다.')]:
            b = [v['name'] for v in V if f(v)]; add(D, rid, t, why, PART, how, cnt(b, len(V), '모두 켜짐' if rid == 'vm-9.log-enable' else '해당 VM 없음'), b)
        b = [v['name'] for v in V if v['pci']]; add(D,'vm-9.pci-passthrough','물리 장치 직접 연결','VM이 하드웨어에 바로 닿아 보호 기능 일부를 건너뜁니다.',MAN,'GPU처럼 필요한 VM은 예외로 기록합니다.',(R,'%d대'%len(b)) if b else (P,'해당 VM 없음'),b)
        ft = [v for v in V if v['ft'] not in ('', 'notConfigured')]; b = [v['name'] for v in ft if v['ftEnc'] != 'ftEncryptionRequired']
        if ft: add(D,'vm-9.ft-encrypted','Fault Tolerance 통신 암호화','VM 메모리가 다른 호스트로 계속 복사됩니다.',AUTO,'성능 영향을 확인합니다.',cnt(b,len(ft),'모두 필수'),b)
    if any('learn' in p for p in d['pgs']):
        G_ = [p for p in d['pgs'] if 'learn' in p]
        for rid, t, why, f, how in [
         ('vcenter-9.network-reject-mac-changes-dvportgroup','분산 스위치 MAC 변경 차단','VM이 다른 장비로 위장하는 것을 막습니다.',lambda p:p['mac']=='True','중첩 가상화 · 이중화 제품은 예외로 기록합니다.'),
         ('vcenter-9.network-reject-forged-transmit-dvportgroup','분산 스위치 위조 전송 차단','Source 주소를 속인 통신을 막습니다.',lambda p:p['forged']=='True','중첩 가상화 · 이중화 제품은 예외로 기록합니다.'),
         ('vcenter-9.network-mac-learning','분산 스위치 MAC 학습','포트 하나에 여러 장비가 숨어들 수 있습니다.',lambda p:p['learn']=='True','중첩 가상화는 예외로 기록합니다.'),
         ('vcenter-9.network-reset-port','연결 해제 때 포트 초기화','앞서 쓰던 VM의 포트 설정이 다음 VM에 남는 것을 막습니다.',lambda p:p['reset']!='True',OK),
         ('vcenter-9.network-vgt','분산 스위치 여러 VLAN 전달','VM 한 대가 여러 VLAN에 접근할 수 있는 포트 그룹입니다.',lambda p:p['trunk'],'방화벽 · 중첩 가상화 VM은 예외로 기록합니다.'),
         ('vcenter-9.network-restrict-port-level-overrides','포트별 정책 예외','포트 하나만 보안 정책을 풀 수 있는 설정입니다.',lambda p:bool(p['over']),OK)]:
            b = [p['name'] for p in G_ if f(p)]; add(ST, rid, t, why, PART, how, cnt(b,len(G_),'모두 충족','개'), b)
    if d.get('vds'):
        W = d['vds']
        for rid, t, why, f, how in [
         ('vcenter-9.network-nioc','네트워크 대역 조절(NIOC)','한 통신이 회선을 다 쓰면 관리 접속이 끊깁니다.',lambda w:not w['nioc'],'대역 비율은 기본값으로 시작합니다.'),
         ('vcenter-9.network-restrict-discovery-protocol','스위치 정보 교환(CDP · LLDP)','장비 이름과 버전이 주변에 드러납니다.',lambda w:w['ldp']!='none','네트워크팀이 배선 확인에 쓰는지 먼저 묻습니다.'),
         ('vcenter-9.vds-health-check-disable','분산 스위치 상태 점검','평소에 켜 두면 불필요한 통신이 계속 나갑니다.',lambda w:w['health']>0,OK)]:
            b = [w['name'] for w in W if f(w)]; add(ST, rid, t, why, PART, how, cnt(b,len(W),'모두 충족','개'), b)
        b = ['%s → %s' % (w['name'],w['netflow']) for w in W if w['netflow']]; add(ST,'vcenter-9.network-restrict-netflow-usage','통신 기록 전송 대상(NetFlow)','통신 내역이 승인되지 않은 곳으로 가는지 확인합니다.',MAN,'받는 주소가 승인된 장비인지 확인합니다.',(R,'%d개 전송 중'%len(b)) if b else (P,'없음'),b)
        b = ['%s — %s' % (w['name'],m) for w in W for m in w['mirror']]; add(ST,'vcenter-9.network-restrict-port-mirroring','통신 복제(포트 미러링)','VM 통신이 통째로 복제되는 설정입니다.',MAN,'만든 사람과 용도를 확인합니다.',(R,'%d개'%len(b)) if b else (P,'없음'),b)
    cl = [c for c in d['clusters'] if 'evc' in c]
    if cl:
        b = [c['name'] for c in cl if not c['evc']]; add(G,'vcenter-9.service-resilience-evc','클러스터 CPU 호환 모드(EVC)','세대가 다른 서버로 VM을 옮길 수 있어야 복구와 패치가 쉽습니다.',PART,'켜진 VM의 재시작이 필요할 수 있습니다.',cnt(b,len(cl),'모두 켜짐','개'),b)
    vc = d['vc']
    q = vc.get('vpxd.event.syslog.enabled'); 
    if q: add(C,'vcenter-9.events-remote-logging','vCenter 이벤트 원격 전송','로그인과 설정 변경 이벤트를 밖에 남깁니다.',AUTO,OK,(P,'켜짐') if q.lower()=='true' else (F,'꺼짐'))
    q = vc.get('config.log.level')
    if q: add(C,'vcenter-9.logs-level-global','vCenter 로그 상세 수준','너무 낮으면 침해 흔적이 남지 않습니다.',AUTO,OK,(P if q.lower() in ('info','verbose','trivia') else F,q))
    if 'snmpRecv' in d: add(A,'vcenter-9.snmp','vCenter SNMP v1 · v2c 수신자','암호화하지 않는 옛 감시 방식입니다.',PART,'감시 시스템을 SNMPv3로 바꾼 뒤 끕니다.',(F,'%d개 켜짐'%len(d['snmpRecv'])) if d['snmpRecv'] else (P,'꺼짐'),d['snmpRecv'])
    r = d.get('rest') or {}
    t = (r.get('tls') or {}).get('profile')
    if t: add(A,'vcenter-9.tls-ciphers','vCenter 암호화 통신 수준','오래된 암호 방식을 허용하면 관리 통신이 엿보일 수 있습니다.',PART,'TLS 1.3을 지원하지 않는 연동 제품이 있으면 접속이 끊깁니다. 서비스가 재시작됩니다.',(P if t=='NIST_2024_TLS_13_ONLY' else F,t))
    t = r.get('root')
    if t:
        m = t.get('max_days_between_password_change'); on = m is not None and 0 < m < 9999
        add(A,'vcenter-9.vami-password-max-age','vCenter root 암호 만료','만료되면 사고 때 관리자가 들어가지 못합니다. 공식 기준은 만료를 두지 않습니다.',PART,'고객 암호 정책과 다를 수 있으니 먼저 확인합니다.',(F,'%d일마다 만료 (다음 만료 %s)'%(m,(t.get('password_expires_at') or '')[:10])) if on else (P,'만료 없음'))
    L = r.get('libs')
    if L is not None:
        pu = [x for x in L if x['published']]; b = [x['name'] for x in pu if x['auth'] in (None,'NONE')]
        if pu: add(D,'vcenter-9.content-library-authentication','콘텐츠 라이브러리 접근 인증','VM 원본 이미지가 누구에게나 공개되는지 확인합니다.',AUTO,'구독하는 vCenter에도 암호를 넣어야 합니다.',cnt(b,len(pu),'모두 인증','개'),b)
        b = [x['name'] for x in L if not x['ovf']]
        if L: add(D,'vcenter-9.content-library-ovf','콘텐츠 라이브러리 서명 확인','변조된 VM 이미지가 올라오는 것을 막습니다.',PART,'서명이 없는 이미지는 쓸 수 없게 됩니다.',cnt(b,len(L),'모두 적용','개'),b)
    n = d.get('nsx') or {}
    if n.get('authall'):
        a = n['authall']; ok = all(0 < a.get(k,0) <= 5 for k in ('api_max_auth_failures','cli_max_auth_failures')) and all(a.get(k,0) >= 900 for k in ('api_failed_auth_lockout_period','cli_failed_auth_lockout_period'))
        add(NS,'nsx-9.account-lockout-max-attempts','NSX 로그인 실패 잠금','암호를 무한히 대입하는 공격을 막습니다.',AUTO,OK,(P if ok else F,'%s회 실패 · %s초 잠금'%(a.get('api_max_auth_failures'),a.get('api_failed_auth_lockout_period'))))
        m = a.get('minimum_password_length',0); add(NS,'nsx-9.password-complexity','NSX 암호 최소 길이','짧은 관리자 암호를 막습니다. 길이만 자동으로 확인합니다.',AUTO,'다음 암호 변경부터 적용됩니다.',(P if m >= 15 else F,'%d자'%m))
    a = n.get('api')
    if a:
        s_ = a['session_timeout']; add(NS,'nsx-9.session-timeout','NSX 화면 세션 종료 시간','로그인한 브라우저가 방치된 경우를 막습니다. 웹 · API 값만 확인합니다.',AUTO,OK,(P if s_ and 0 < s_ <= 900 else F,'%s초'%s_))
        ok = all(a.get(k) for k in ('client_api_rate_limit','client_api_concurrency_limit','global_api_concurrency_limit')); add(NS,'nsx-9.api-rate-limits','NSX API 호출 제한','대량 호출로 관리 기능을 멈추게 하는 것을 막습니다.',AUTO,OK,(P if ok else F,'초당 %s회 · 동시 %s'%(a.get('client_api_rate_limit'),a.get('client_api_concurrency_limit'))))
        old = [x['name'] for x in a['protocol_versions'] or [] if x['enabled'] and x['name'] in ('TLSv1','TLSv1.0','TLSv1.1')]; add(NS,'nsx-9.tls-ciphers','NSX 암호화 통신 수준','오래된 TLS 1.1 이하를 막습니다.',AUTO,'옛 연동 도구가 있는지 확인합니다.',(F,', '.join(old)+' 허용') if old else (P,'TLS 1.2 이상'))
    if n.get('snmp'): add(NS,'nsx-9.snmp','NSX SNMP v2c','암호화하지 않는 옛 감시 방식입니다.',PART,'감시 시스템을 SNMPv3로 바꾼 뒤 끕니다.',(F,'켜짐') if n['snmp'].get('v2_configured') else (P,'꺼짐'))
    if n.get('tz'): add(NS,'nsx-9.timezone-utc','NSX 시간대','장비마다 시간대가 다르면 사건 순서를 맞추기 어렵습니다.',AUTO,OK,(P if n['tz'] in ('UTC','Etc/UTC') else F,n['tz']))
    if n.get('ceip'): c = n['ceip']; add(NS,'nsx-9.ceip-disable','NSX 사용 정보 전송(CEIP)','장비 정보가 외부로 나가는 통로를 줄입니다.',AUTO,OK,(P,'꺼짐') if not c['on'] and not c['sched'] else (F,'전송 %s · 예약 %s'%('켜짐' if c['on'] else '꺼짐','켜짐' if c['sched'] else '꺼짐')))
    if n.get('lbfips') is not None: add(NS,'nsx-9.load-balancer-fips','NSX 로드밸런서 검증 암호 모듈','검증된 암호 모듈만 쓰게 합니다.',PART,'기존 로드밸런서에는 자동으로 적용되지 않습니다.',(P,'켜짐') if n['lbfips'] else (F,'꺼짐'))
    if n.get('users'):
        u = [x['name'] for x in n['users'] if x['status']=='ACTIVE' and x['name'] not in ('admin','root')]; add(NS,'nsx-9.disable-accounts','NSX 로컬 계정','쓰지 않는 계정은 공격자의 입구가 됩니다.',MAN,'연동 제품이 쓰는 계정인지 확인합니다.',(R,'추가 계정 %d개 활성'%len(u)) if u else (P,'기본 계정만 활성'),u)
    T = n.get('t0')
    if T:
        i = [(x['name'],a_,m) for x in T for a_, m in x['rpf']]; b = ['%s — %s'%(x,y) for x,y,m in i if m!='STRICT']
        if i: add(NS,'nsx-9.reverse-path-forwarding','외부 연결 Source 위조 검사','Source 주소를 속인 통신이 외부에서 들어오는 것을 막습니다.',PART,'경로가 비대칭이면 정상 통신이 끊기므로 먼저 확인합니다.',cnt(b,len(i),'모두 STRICT','개'),b)
        i = [(x['name'],a_,m) for x in T for a_, m in x['maxr']]; b = ['%s — 이웃 %s'%(x,y) for x,y,m in i if not m]
        if i: add(NS,'nsx-9.bgp-max-prefixes','BGP 수신 경로 수 제한','상대 장비가 경로를 쏟아 내 라우터가 멈추는 것을 막습니다.',PART,'평소 경로 수보다 조금 크게 잡습니다.',cnt(b,len(i),'모두 설정','개'),b)
    return o

def bridge(d):
    """패치 전까지 버티는 수단을 쓸 수 있는 상태인지. 조건은 2026-12 제품 소개 자료(HyperArmor · vSphere Live Patch · Virtual Patching) 기준."""
    ver = lambda h: tuple(int(x) for x in h['version'].split('.')[:3]); H = [h for h in d['hosts'] if 'version' in h]
    okv = [h for h in H if ver(h) >= (8,0,3)]; allv = bool(H) and len(okv) == len(H); o = []
    im = (d.get('rest') or {}).get('image'); names = {c['name']: c for c in d['clusters'] if 'drsLevel' in c}
    o.append(dict(t='HyperArmor — 허용된 프로그램만 실행, SSH 2차 인증', need=[['ESX 8.0 U3 이상', P if allv else R if all(ver(h)[0] >= 8 for h in H) else F, '%d대 중 %d대 충족' % (len(H), len(okv)) + ('' if allv or not all(ver(h)[0] >= 8 for h in H) else '. 8.0 U2 이하는 지원 여부 확인 필요')]],
        note='이미 침해된 vCenter 자체는 보호하지 못합니다. 별도 라이선스와 관리 콘솔(16 vCPU · 32 GB)이 필요합니다. 처음에는 기록만 하는 모드로 시작합니다.'))
    lp = [['ESX 8.0 U3 이상', P if allv else F, '%d대 중 %d대 충족' % (len(H), len(okv))]]
    tp = [h['name'] for h in H if h.get('tpm') == 'True' and ver(h) < (9,1,0)]
    if tp: lp.append(['TPM 장착 호스트', F, '%d대 — TPM 장착 호스트의 Live Patch는 vSphere 9.1부터 지원' % len(tp)])
    if im is not None: k = [x['name'] for x in im if x['image'] is False]; lp.append(['클러스터 단일 이미지 관리', F if k else R if any(x['image'] is None for x in im) else P, ('전환 필요: ' + ', '.join(k)) if k else '모두 전환됨' if all(x['image'] for x in im) else '일부 값을 읽지 못함'])
    if names: k = [n for n, c in names.items() if c['drs'] != 'True' or c['drsLevel'] != 'FullyAutomated']; lp.append(['DRS 완전 자동', F if k else P, '아님: ' + ', '.join(k) if k else '모두 충족'])
    V = [v for v in d['vms'] if 'ft' in v]
    if V: k = [v['name'] for v in V if v['ft'] not in ('', 'notConfigured') or v['pci']]; lp.append(['적용할 수 없는 VM(FT · 물리 장치 직접 연결)', R if k else P, ', '.join(k) if k else '없음. 공유 디스크 VM은 확인하지 않음'])
    o.append(dict(t='vSphere Live Patch — 재부팅 없는 ESX 패치', need=lp, note='모든 패치에 쓸 수 있는 것은 아닙니다. 패치마다 지원 여부를 릴리스 노트에서 확인합니다.'))
    n = d.get('nsx') or {}; ip = (n.get('idps') or {}).get('result_count')
    if n: o.append(dict(t='네트워크 가상 패치(vDefend IDPS) — 공격 통신 차단', need=[['침입 탐지 · 차단 정책', P if ip else F if ip == 0 else N, '정책 %s개' % ip if ip is not None else '값을 읽지 못함']], note='별도 라이선스가 필요합니다. 취약한 서버에만 탐지로 먼저 적용하고, False Positive를 확인한 뒤 차단으로 바꿉니다. 패치를 대신하지는 못합니다.'))
    return o
