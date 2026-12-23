# -*- coding: utf-8 -*-
"""진단 규칙. 출처 '공식' = SCG 9.1 통제 ID · 권장값 그대로, '자체' = 공식 기준이 없어 설계한 점검."""
import csv, datetime as dt, os, re
import advisories, kisa, mgmt, more, rest, scg8, propose, summary, ko, adopt, score, engage, offer, sim, pqc
HERE = os.path.dirname(os.path.abspath(__file__))
SCG = {r['id']: r for r in csv.DictReader(open(os.path.join(HERE, 'data/controls.csv'), encoding='utf-8-sig'))}
P, F, N, R, U = 'pass', 'fail', 'na', 'review', 'unread'

def adv(key, ok, show=lambda v: v or '(비어 있음)'):
    def f(h):
        v = h['adv'].get(key)
        if v is None: return N, '이 버전에 없는 설정'
        return (P if ok(v.strip()) else F), show(v)
    return f
def eq(x): return lambda v: v.lower() == str(x).lower()
def num(v):
    try: return int(v)
    except ValueError: return -1
def svc(key):
    def f(h):
        s = h['svc'].get(key)
        if not s: return N, '서비스 없음'
        run, pol = s
        return (P if run == 'False' and pol == 'off' else F), ('실행 중' if run == 'True' else '중지') + ' · 시작 정책 ' + pol
    return f
def flag(key, want, names):
    def f(h):
        v = str(h.get(key, ''))
        if not v: return N, '값을 읽지 못함'
        return (P if v.lower() == want.lower() else F), names.get(v.lower(), v)
    return f
YN = {'true': '켜짐', 'false': '꺼짐'}
def admgrp(h):
    v = h['adv'].get('Config.HostAgent.plugins.hostsvc.esxAdminsGroup')
    if v is None: return N, '이 버전에 없는 설정'
    s = v or '(비어 있음)'
    return (F if v.strip().lower() == 'esx admins' else P), s + (' · AD 가입: ' + h['adDomain'] if h.get('adDomain') else ' · AD 미가입')
def scratch(h):
    v = h['adv'].get('ScratchConfig.CurrentScratchLocation')
    if v is None: return N, '값을 읽지 못함'
    return (F if v.startswith('/tmp') or not v else P), v or '(비어 있음)'
def lockdown(h):
    v = h.get('lockdown', '')
    if not v: return N, '값을 읽지 못함'
    return (F if v == 'lockdownDisabled' else P), {'lockdownDisabled': '꺼짐', 'lockdownNormal': 'Normal', 'lockdownStrict': 'Strict'}.get(v, v)
def accept(h):
    v = h.get('acceptance', '')
    if not v: return N, '값을 읽지 못함'
    return (F if v == 'CommunitySupported' else P), v
def fwopen(h):
    e = set(h.get('enabledRulesets') or []); o = [x for x in (h.get('openRulesets') or []) if x in e]
    if not e or h.get('openRulesets') is None: return N, '값을 읽지 못함'      # 허용 주소 목록을 못 읽었으면 충족으로 세지 않는다
    k = [x for x in o if x in ('sshServer', 'webAccess', 'vSphereClient', 'CIMSLP', 'NFC')]
    return (F if k else R if o else P), '모든 IP 허용 %d개%s' % (len(o), ' (' + ', '.join(k if k else o[:6]) + (' 포함' if k else '') + ')' if o else '')
def ntp(h):
    n = h.get('ntp') or []
    return (P if len(n) >= 2 else R if n else F), ', '.join(n) or '(없음)'
def ghost(h):
    g = [x for x in (h.get('ghost') or []) if '/var/run/crx/' not in x]
    if h.get('procCount') is None: return N, '값을 읽지 못함'
    return (R if g else P), ('; '.join(g)) if g else '목록에 없는 실행 VM 0대'

# (영역, SCG ID 또는 자체 ID, 제목, 왜, 조치 유형, 영향 · 순서, 검사)
A, B, C, D, E_, G, NS, BK = '관리 접근 차단', '무단 실행 차단', '흔적 보존 · 탐지', 'VM 보호', '위협 흔적 조사', '권한 · 가용성', '확산 차단(NSX)', '백업'
AUTO, PART, MAN = '자동', '부분 자동', '수동'
HOST = [
 (A,'esx-9.lockdown-mode','Lockdown Mode','꺼져 있으면 root 암호 하나로 vCenter를 거치지 않고 호스트에 직접 들어갈 수 있습니다.',PART,'예외 사용자를 먼저 확인하고 1대에서 시험한 뒤 넓힙니다.',lockdown),
 (A,'esx-9.ssh','SSH 서비스','랜섬웨어가 ESX에서 암호화 파일을 실행할 때 가장 많이 쓰는 통로입니다.',AUTO,'업무 영향이 없습니다. 필요할 때만 활성화합니다.',svc('TSM-SSH')),
 (A,'esx-9.deactivate-shell','ESX Shell 서비스','켜져 있으면 콘솔에서 바로 명령을 실행할 수 있습니다.',AUTO,'업무 영향이 없습니다.',svc('TSM')),
 (A,'esx-9.shell-interactive-timeout','방치된 Shell 세션 종료 시간','0이면 열린 세션이 끊기지 않고 계속 남습니다.',AUTO,'업무 영향이 없습니다.',adv('UserVars.ESXiShellInteractiveTimeOut',lambda v:0<num(v)<=900,lambda v:v+'초')),
 (A,'esx-9.shell-timeout','Shell 서비스 자동 종료 시간','0이면 한 번 켠 SSH · Shell이 저절로 꺼지지 않습니다.',AUTO,'업무 영향이 없습니다.',adv('UserVars.ESXiShellTimeOut',lambda v:0<num(v)<=600,lambda v:v+'초')),
 (A,'esx-9.account-lockout-max-attempts','로그인 실패 잠금 횟수','암호를 무한히 대입하는 공격을 막습니다.',AUTO,'업무 영향이 없습니다.',adv('Security.AccountLockFailures',lambda v:0<num(v)<=5,lambda v:v+'회')),
 (A,'esx-9.ad-admin-group-name','AD 관리자 그룹 이름','기본 이름 ESX Admins를 그대로 두면 AD를 장악한 공격자가 같은 이름의 그룹을 만들어 ESX 관리자가 될 수 있습니다.',PART,'AD 연동 여부와 쓰는 그룹을 먼저 확인합니다.',admgrp),
 (A,'esx-9.firewall-restrict-access','ESX 방화벽 허용 대역','관리 포트를 모든 IP에 열어 두면 업무망 PC 한 대로도 공격이 시작됩니다.',PART,'관리 대역을 먼저 넣고 접속을 확인한 뒤 좁힙니다. 순서가 틀리면 관리가 끊깁니다.',fwopen),
 (A,'esx-9.snmp','SNMP 서비스','쓰지 않는 관리 서비스를 줄입니다.',PART,'감시 시스템이 쓰는지 먼저 확인합니다.',svc('snmpd')),
 (B,'esx-9.vib-trusted-binaries','설치된 프로그램만 실행(execInstalledOnly)','공격자가 복사해 온 암호화 프로그램의 실행을 막는 핵심 설정입니다.',PART,'재부팅 뒤 완전히 반영됩니다.',adv('VMkernel.Boot.execInstalledOnly',eq('true'),lambda v:YN.get(v.lower(),v))),
 (B,'esx-9.secureboot-enforcement','Secure Boot 강제','변조된 부팅 파일로 켜지는 것을 막습니다.',MAN,'서버 BIOS와 TPM이 필요하고 재부팅합니다. 중첩 가상화 환경에서는 해당 기능이 없을 수 있습니다.',flag('requireSecureBoot','true',YN)),
 (B,'esx-9.vib-acceptance-level-supported','설치 패키지 허용 수준','CommunitySupported는 서명을 검증하지 않은 패키지도 설치됩니다.',PART,'낮은 수준의 패키지가 이미 설치돼 있으면 먼저 정리해야 합니다.',accept),
 (C,'esx-9.log-forwarding','원격 로그 서버','공격자는 호스트의 로그부터 지웁니다. 원격에 남아 있어야 원인을 찾습니다.',AUTO,'업무 영향이 없습니다. 로그 서버 주소가 필요합니다.',adv('Syslog.global.logHost',lambda v:bool(v))),
 (C,'esx-9.log-audit-local','감사 기록 남기기','누가 로그인해 무엇을 바꿨는지 남기는 기록입니다.',PART,'저장 용량은 한 번 정하면 줄일 수 없습니다.',adv('Syslog.global.auditRecord.storageEnable',eq('true'),lambda v:YN.get(v.lower(),v))),
 (C,'esx-9.log-audit-forwarding','감사 기록 원격 전송','감사 기록도 호스트 밖에 있어야 지워지지 않습니다.',PART,'원격 로그 서버와 로컬 저장을 먼저 설정합니다.',adv('Syslog.global.auditRecord.remoteEnable',eq('true'),lambda v:YN.get(v.lower(),v))),
 (C,'esx-9.log-persistent','로그 저장 위치','임시 영역이면 재부팅할 때 로그가 사라집니다.',PART,'영구 저장소 경로가 필요합니다.',scratch),
 (C,'esx-9.time','시간 동기화 서버','시간이 어긋나면 침해 시점을 맞춰 볼 수 없습니다. 2대 이상이 아니면 확인 필요로 표시합니다(대수는 자체 기준).',AUTO,'업무 영향이 없습니다.',ntp),
 (E_,'RW.ghost-vm','목록에 없는 실행 VM','호스트에서는 실행 중인데 vCenter 목록에는 없는 VM입니다. BRICKSTORM 침해 사례에서 쓰인 은닉 방법입니다.',MAN,'나오면 끄지 말고 보존한 채 조사합니다.',ghost),
]
SIMPLE = [  # (영역, SCG ID, 한글 제목, 왜, 조치 유형, 조치할 때)
 (A,'esx-9.account-lockout-duration','계정 잠금 유지 시간','잠금이 너무 짧으면 암호 대입 공격이 이어집니다.',AUTO,'업무 영향이 없습니다.'),
 (A,'esx-9.account-password-history','이전 암호 재사용 제한','유출된 옛 암호를 다시 쓰지 못하게 합니다.',AUTO,'업무 영향이 없습니다.'),
 (A,'esx-9.ad-admin-group-autoadd','AD 관리자 그룹 자동 추가','AD에 그룹만 만들면 ESX 관리자가 되는 경로를 막습니다.',PART,'AD로 ESX에 로그인하는 사람이 있는지 확인합니다.'),
 (A,'esx-9.ad-admin-validate-interval','AD 권한 재확인 주기','AD에서 뺀 권한이 ESX에 반영되는 시간입니다.',AUTO,'업무 영향이 없습니다.'),
 (A,'esx-9.api-soap-timeout','API 세션 종료 시간','쓰지 않는 관리 세션이 오래 남으면 가로채일 수 있습니다.',PART,'오래 도는 자동화 도구가 있는지 확인합니다.'),
 (A,'esx-9.dcui-timeout','콘솔 화면 세션 종료 시간','콘솔에 로그인한 채 자리를 비운 경우를 막습니다.',AUTO,'업무 영향이 없습니다.'),
 (A,'esx-9.session-timeout','호스트 웹 화면 세션 종료 시간','로그인한 브라우저가 방치된 경우를 막습니다.',AUTO,'업무 영향이 없습니다.'),
 (A,'esx-9.password-complexity','ESX 암호 복잡도','짧고 단순한 root 암호를 막습니다.',PART,'다음 암호 변경부터 적용됩니다.'),
 (A,'esx-9.lockdown-dcui-access','Lockdown 예외 콘솔 계정','Lockdown 중에도 콘솔에 들어갈 수 있는 계정입니다.',PART,'비상 계정 목록을 먼저 확인합니다.'),
 (A,'esx-9.shell-warning','SSH · Shell 켜짐 경고','경고를 숨기면 SSH가 켜진 것을 알아채지 못합니다.',AUTO,'업무 영향이 없습니다.'),
 (A,'esx-9.hardware-virtual-nic','서버 관리 보드(BMC) 가상 네트워크','BMC를 장악한 공격자가 호스트로 넘어오는 내부 통로입니다.',PART,'제조사 관리 도구가 쓰는지 확인합니다.'),
 (B,'esx-9.deactivate-mob','관리 객체 브라우저(MOB)','호스트 내부 정보를 웹으로 보여 주는 개발자용 기능입니다.',AUTO,'업무 영향이 없습니다.'),
 (B,'esx-9.memeagerzero','VM 메모리 초기화','VM이 쓰던 메모리 내용이 남아 새는 것을 막습니다.',PART,'ESX Advanced System Settings에서 Mem.MemEagerZero를 1로 설정합니다. VM과 프로세스의 종료 시간이 할당했던 메모리 크기에 비례해 늘어납니다.'),
 (B,'esx-9.transparent-page-sharing','VM 사이 메모리 공유 제한','다른 VM의 메모리를 추측하는 공격을 막습니다.',AUTO,'업무 영향이 없습니다.'),
 (B,'esx-9.network-bpdu','VM이 보내는 BPDU 차단','VM이 물리 스위치 경로를 흔드는 것을 막습니다.',AUTO,'업무 영향이 없습니다.'),
 (C,'esx-9.log-audit-local-capacity','감사 기록 저장 용량','작으면 공격자가 기록을 밀어내 지울 수 있습니다.',PART,'한 번 늘리면 줄일 수 없습니다.'),
 (C,'esx-9.log-forwarding-tls-ciphers','원격 로그 서버 인증서 확인','가짜 로그 서버로 기록이 새는 것을 막습니다.',PART,'로그 서버 인증서를 먼저 준비합니다.'),
 (C,'esx-9.log-forwarding-tls-x509','원격 로그 인증서 엄격 검사','공식 문서끼리 권고가 다릅니다. 보안 가이드는 켜라고 하고, 제품 문서는 인증 목적 외에는 켜지 말라고 합니다.',MAN,'로그가 끊길 수 있으니 시험 뒤 결정합니다.'),
 (C,'esx-9.log-level','로그 상세 수준','너무 낮으면 침해 흔적이 남지 않습니다.',AUTO,'업무 영향이 없습니다.'),
]
# 숫자 기준의 방향. le: 0이 아니면서 기준 이하(시간 제한, 실패 횟수), ge: 기준 이상(잠금 시간, 암호 이력, 저장 용량)
DIR = {'esx-9.shell-interactive-timeout': 'le', 'esx-9.shell-timeout': 'le', 'esx-9.account-lockout-max-attempts': 'le', 'esx-9.ad-admin-validate-interval': 'le', 'esx-9.api-soap-timeout': 'le', 'esx-9.dcui-timeout': 'le', 'esx-9.session-timeout': 'le',
       'esx-9.account-lockout-duration': 'ge', 'esx-9.account-password-history': 'ge', 'esx-9.log-audit-local-capacity': 'ge'}
def simple(rid):
    want = SCG[rid]['suggested_value'].strip()
    def f(h):
        v = h['adv'].get(SCG[rid]['config_parameter'])
        if v is None: return N, '이 버전에 없는 설정'
        ok = v.strip().lower() == want.lower(); dr = DIR.get(rid)
        if dr and num(v) >= 0: ok = 0 < num(v) <= int(want) if dr == 'le' else num(v) >= int(want)      # 기준보다 더 엄격한 값도 충족
        return (P if ok else R if rid == 'esx-9.log-forwarding-tls-x509' else F), YN.get(v.lower(), v) or '(비어 있음)'
    return f
HOST += [(a, i, t, w, k, how, simple(i)) for a, i, t, w, k, how in SIMPLE]
_m = more.host_rules(SCG, num); HOST += _m; MORE = {x[1] for x in _m}
def one(items, bad, good, s=R): return (s, bad % len(items)) if items else (P, good)
def vc_rules(d):
    vms = d['vms']; V = [v for v in vms if not v['name'].startswith('vCLS')]; o = []
    def add(area, rid, t, why, tier, how, res, det): o.append((area, rid, t, why, tier, how, res, det))
    ns = [v['name'] for v in V if v['secureBoot'] != 'True']
    add(D,'vm-9.secure-boot','VM Secure Boot','부팅 단계 악성코드를 막습니다.',PART,'VM을 끄고 바꿉니다. BIOS 방식 VM은 재구축이 필요할 수 있습니다.',one(ns,'%d대 꺼짐','모두 켜짐',F),ns)
    dv = [v['name']+' — '+', '.join(v['devs']) for v in V if v['devs']]
    add(D,'vm-9.remove-unnecessary-devices','불필요한 가상 장치','플로피 · 직렬 · 병렬 · USB 장치는 쓰지 않으면 없앱니다.',PART,'장치를 쓰는지 확인하고 VM을 끈 뒤 제거합니다.',one(dv,'%d대에 남아 있음','없음',F),dv)
    mc = [v['name']+' — '+(v['maxConsole'] or '설정 없음') for v in V if v['maxConsole'] != '1']
    add(D,'vm-9.limit-console-connections','콘솔 동시 접속 제한','관리자가 연 VM 화면을 다른 사람이 함께 보는 것을 막습니다.',PART,'원격 지원으로 화면을 함께 보는지 확인합니다.',one(mc,'%d대 제한 없음','모두 1명',F),mc)
    me = [v['name'] for v in V if v['vmotionEnc'] != 'required']
    add(D,'vm-9.vmotion-encrypted','vMotion 암호화 필수','VM 메모리가 옮겨 갈 때 엿보는 것을 막습니다.',AUTO,'업무 영향이 거의 없습니다.',one(me,'%d대 필수 아님','모두 필수',F),me)
    pg = [p['name'] for p in d['pgs'] if p['promisc'] == 'True' or ('learn' not in p and 'True' in (p['mac'],p['forged']))]
    add(more.ST,'vcenter-9.network-reject-promiscuous-mode-dvportgroup','분산 스위치 도청 차단','VM이 다른 VM의 통신을 엿보는 것을 막습니다. MAC 변경 · 위조 전송은 따로 봅니다.',PART,'중첩 가상화 · 방화벽 VM처럼 필요한 곳은 예외로 기록합니다.',one(pg,'포트 그룹 %d개 허용','모두 거부',F) if d['pgs'] else (N,'분산 포트 그룹 없음'),pg)
    sn = ['%s — %s (%d일 전, %s GB)' % (s['vm'],s['name'],s['hours']//24,s['gb']) for s in d['snaps'] if s['hours'] > 72]
    add(E_,'RW.old-snapshot','72시간 넘은 스냅샷','성능을 떨어뜨리고, 공격자가 데이터를 빼내려고 만든 것일 수도 있습니다. 72시간은 자체 판정선입니다.',MAN,'만든 사람과 용도를 확인한 뒤 정리합니다.',one(sn,'%d개','없음'),sn)
    rm = {x['vm']: x for x in d['removeEvents']}
    cd = ['%s — %s 복제(%s) → 삭제(%s, %s)' % (c['vm'],c['at'][:16],c['src'],rm[c['vm']]['at'][:16],rm[c['vm']]['user']) for c in d['cloneEvents'] if c['vm'] in rm and rm[c['vm']]['at'] > c['at']]
    add(E_,'RW.clone-delete','복제한 뒤 삭제한 VM (30일)','도메인 컨트롤러를 복제해 암호 정보를 빼내고 지우는 수법의 흔적입니다.',MAN,'작업 이력과 대조합니다. 정상 작업이어도 나올 수 있습니다.',one(cd,'%d건','없음'),cd)
    ad = ['%s (%s, 위치 %s)' % (a['who'],'그룹' if a['group'] else '계정',a['on']) for a in d['admins']]
    us = [a for a in d['admins'] if not a['group']]
    add(G,'RW.admin-count','vCenter 관리자 권한 보유자','관리자 권한이 직접 부여된 대상이 많을수록 뚫릴 곳이 많습니다. 서비스 계정도 포함됩니다.',MAN,'쓰지 않는 계정을 회수합니다. 제품이 만든 서비스 계정은 두고 확인만 합니다.',(R,'%d건 (개별 계정 %d건)' % (len(ad),len(us))),ad)
    try: ex = int(d['vc'].get('VirtualCenter.VimPasswordExpirationInDays') or -1)
    except ValueError: ex = -1
    add(G,'vcenter-9.vpxuser-rotation','호스트 관리 계정(vpxuser) 암호 교체 주기','vCenter가 호스트를 관리할 때 쓰는 계정입니다.',AUTO,'업무 영향이 없습니다.',(U,'값을 읽지 못함') if ex < 0 else ((P if ex <= 30 else F),'%d일' % ex),[])
    for k, rid, t in (('ha','vcenter-9.service-resilience-ha','클러스터 HA'),('drs','vcenter-9.drs','클러스터 DRS')):
        b = [c['name'] for c in d['clusters'] if c[k] != 'True']
        add(G,rid,t,'장애가 나거나 호스트를 비워 패치할 때 필요합니다.',AUTO if k=='ha' else PART,'설정 전에 여유 자원을 확인합니다.',one(b,'%d개 클러스터 꺼짐','모두 켜짐',F) if d['clusters'] else (N,'클러스터 없음'),b)
    r = d.get('rest') or {}
    if r:
        add(A,'vcenter-9.ssh','vCenter SSH','공격자는 vCenter에 SSH로 들어와 원격 제어 도구를 설치합니다.',AUTO,'업무 영향이 없습니다. 필요할 때만 활성화합니다.',(U,'값을 읽지 못함') if r.get('ssh') is None else (F,'켜짐') if r['ssh'] else (P,'꺼짐'),[])
        add(A,'vcenter-9.vami-firewall-restrict-access','vCenter 관리 접근 제한','허용 규칙이 없으면 vCenter에 닿는 모든 PC에서 인증 우회 취약점을 노릴 수 있습니다.',PART,'관리 PC 대역을 먼저 허용하고 접속을 확인합니다.',vamifw(r.get('fw')),[])
        sl = r.get('syslog')
        add(C,'vcenter-9.log-forwarding','vCenter 원격 로그','vCenter가 장악되면 안의 기록은 믿을 수 없습니다.',AUTO,'로그 서버 주소가 필요합니다.',(U,'값을 읽지 못함') if sl is None else (P,', '.join(x['hostname']+' '+x['protocol'] for x in sl)) if sl else (F,'없음'),[])
        nt = r.get('ntp')
        add(C,'vcenter-9.time','vCenter 시간 서버','시간이 어긋나면 사건 순서를 맞출 수 없습니다. 2대 이상은 자체 기준입니다.',AUTO,'업무 영향이 없습니다.',(U,'값을 읽지 못함') if nt is None else ((P if len(nt)>1 else R if nt else F), ', '.join(nt) or '없음'),[])
        bk = r.get('backup')
        add(BK,'RW.vc-backup','vCenter 정기 백업','vCenter가 파괴되면 이 백업이 없을 때 전체 구성을 다시 만들어야 합니다.',AUTO,'백업 서버가 필요합니다. 쓰기 권한은 백업 계정에만 줍니다(VMSA-2026-0012 권고).',(U,'값을 읽지 못함') if bk is None else (P,'일정 %d개' % len(bk)) if bk else (F,'일정 없음'),[])
    n = d.get('nsx') or {}
    if n:
        df = [x for x in n['defrules'] if x['name'] not in ('Default Rule NDP','Default Rule DHCP')]
        op = [x for x in df if x['action'] == 'ALLOW' and not x['disabled']]
        add(NS,'RW.dfw-default','분산 방화벽 기본 규칙','모두 허용이면 감염된 VM 한 대가 옆 VM으로 바로 번집니다. 차단이 목표입니다.',MAN,'허용할 통신을 먼저 파악한 뒤 바꿉니다. 바로 차단하면 업무가 멈춥니다.',(U,'값을 읽지 못함') if not df else (F,'모두 허용') if op else (P,'차단'),[])
        qs = [p['name'] for p in n.get('policies') or [] if re.search('quarantine|isolat|격리',p['name'],re.I)]
        add(NS,'RW.quarantine','감염 VM 격리 정책','감염된 VM에 태그 하나를 붙여 바로 끊을 수 있어야 합니다. 정책 이름으로 찾은 결과입니다.',AUTO,'태그를 붙이기 전에는 영향이 없습니다.',(U,'값을 읽지 못함') if n.get('policies') is None else (P,', '.join(qs)) if qs else (F,'없음'),[])
        ex = n.get('exclude')
        add(NS,'RW.dfw-exclude','방화벽 제외 목록','이 목록의 VM은 분산 방화벽이 보호하지 않습니다.',PART,'꼭 필요한 대상만 남깁니다.',(U,'값을 읽지 못함') if ex is None else one([e.rsplit('/',1)[-1] for e in ex],'%d개 그룹','없음'),[e.rsplit('/',1)[-1] for e in ex or []])
        ml = n.get('malicious')
        add(NS,'RW.malicious-ip','알려진 악성 IP 차단','공격자 서버와의 통신을 막는 기본 제공 규칙입니다.',PART,'NSX Manager의 Security > Distributed Firewall > Settings > Malicious IP Feeds에서 Auto Update를 On으로 설정합니다(NSX 4.1 문서 기준 경로이며 버전에 따라 메뉴 위치가 다를 수 있습니다). vDefend Firewall 라이선스가 필요합니다.',(U,'값을 읽지 못함') if n.get('policies') is None else (N,'규칙 없음') if ml is None else (P,'켜짐') if any(not x['disabled'] and x['action'] != 'ALLOW' for x in ml) else (F,'꺼짐'),[])
        ip = (n.get('idps') or {}).get('result_count')
        add(NS,'RW.idps','침입 탐지 · 차단(IDS/IPS)','패치가 늦은 서버로 들어오는 공격을 잡습니다. 별도 라이선스가 필요합니다.',PART,'탐지로 먼저 돌려 False Positive를 확인한 뒤 차단으로 바꿉니다.',(U,'값을 읽지 못함') if ip is None else (P,'정책 %d개' % ip) if ip else (F,'정책 없음'),[])
        nb = n.get('backup')
        add(BK,'nsx-9.backup','NSX 정기 백업','방화벽 정책과 네트워크 구성을 되살릴 유일한 수단입니다.',AUTO,'SFTP 서버가 필요합니다.',(U,'값을 읽지 못함') if not nb else (P,'켜짐') if nb['enabled'] else (F,'꺼짐'),[])
        if n.get('ssh'): add(A,'nsx-9.ssh','NSX Manager SSH · root 로그인','네트워크 보안을 관리하는 장비에 직접 들어가는 통로입니다.',AUTO,'NSX Manager Shell에서 stop service ssh, clear service ssh start-on-boot, clear ssh root-login 명령을 실행합니다. 진단할 때만 임시로 시작합니다.',(P if n['ssh'].get('start_on_boot') is False and not n['ssh'].get('root_login') and n.get('sshstate') != 'running' else F,'서비스 %s · 부팅 시 시작 %s · root 로그인 %s' % ('실행 중' if n.get('sshstate') == 'running' else '중지' if n.get('sshstate') else '확인 불가','켜짐' if n['ssh'].get('start_on_boot') else '꺼짐','허용' if n['ssh'].get('root_login') else '차단')),[])
        add(C,'RW.nsx-syslog','NSX 원격 로그','방화벽 변경 기록을 장비 밖에 남깁니다.',AUTO,'로그 서버 주소가 필요합니다.',(U,'값을 읽지 못함') if n.get('syslog') is None else (P,', '.join(n['syslog'])) if n['syslog'] else (F,'없음'),[])
    if any('e3d' in v for v in V):
        g3 = [v['name'] for v in V if v['e3d']]
        add(D,'vm-9.deactivate-non-essential-3d-features','VM 3D 그래픽','켜진 VM은 호스트 탈출 취약점(CVE-2026-149556)의 통로가 됩니다.',PART,'화면이 필요 없는 서버 VM은 끕니다. VM을 꺼야 합니다.',one(g3,'%d대 켜짐','모두 꺼짐',F),g3)
    for m in mgmt.ok(d, 'sddc'):
        v = m['v']; b = v.get('backup'); c = v.get('certs'); nt = v.get('ntp'); lim = (dt.date.fromisoformat(d['at'][:10]) + dt.timedelta(days=60)).isoformat()
        add(BK,'RW.vcf-backup','SDDC Manager 백업','VCF 구성 정보와 관리 계정을 되살릴 수단입니다. 없으면 장애 뒤 VCF를 다시 구성해야 합니다.',AUTO,'외부 SFTP 서버를 등록하고 정기 일정을 만듭니다.',(U,'값을 읽지 못함') if b is None else (F,'백업 서버 없음') if not b['on'] else (P,'일정 %d개' % b['plan']) if b['plan'] else (F,'백업 서버는 있지만 정기 일정 없음'),b['to'] if b else [])
        x = ['%s — %s' % (q['name'], q['end']) for q in c or [] if q['end'] and q['end'] < lim]
        add(rest.MG,'RW.vcf-certs','VCF 인증서 만료일','인증서가 만료되면 제품 사이 연결과 로그인이 끊깁니다. 60일은 자체 판정선입니다.',PART,'만료 전에 교체 일정을 잡습니다.',(U,'값을 읽지 못함') if c is None else (F,'60일 안에 만료 %d개' % len(x)) if x else (P,'인증서 %d개 모두 60일 넘게 남음' % len(c)),x)
        add(rest.MG,'RW.vcf-time','SDDC Manager 시간 서버','시간이 어긋나면 인증과 작업이 실패하고 사건 순서를 맞출 수 없습니다. 2대 이상은 자체 기준입니다.',AUTO,'업무 영향이 없습니다.',(U,'값을 읽지 못함') if nt is None else ((P if len(nt) > 1 else R if nt else F), ', '.join(nt) or '없음'),[])
        break
    W = (d.get('rest') or {}).get('wcp') or {}      # vSphere Supervisor(VKS). 공식 보안 구성 가이드에 통제가 없어 자체 기준으로 본다
    if W.get('sup'):
        SP = W['sup']; NSP = W.get('ns') or []; lim = (dt.date.fromisoformat(d['at'][:10]) + dt.timedelta(days=60)).isoformat(); rd = [x for x in SP if x.get('read')]
        x = ['%s — 구성 %s, Kubernetes %s' % (q['name'], q['cfg'], q['k8s']) for q in SP if q['cfg'] != 'RUNNING' or q['k8s'] != 'READY']
        add(G,'RW.k8s-health','Supervisor 상태','Supervisor의 제어 영역이 비정상이면 그 위의 Kubernetes 클러스터와 서비스를 관리할 수 없고, 업데이트와 인증서 갱신도 멈춥니다.',MAN,'vSphere Client의 Workload Management에서 해당 Supervisor의 상태 메시지를 확인하고 원인을 해결합니다.',(F,'Supervisor %d개 중 %d개 비정상' % (len(SP), len(x))) if x else (P,'Supervisor %d개 모두 정상' % len(SP)),x)
        x = ['%s — 현재 %s, 적용할 수 있는 버전 %d개' % (q['name'], q['ver'] or '확인 불가', len(q['avail'])) for q in SP if q['avail']]
        add(rest.MG,'RW.k8s-update','Supervisor 업데이트','Supervisor의 Kubernetes 버전에는 지원 기간이 있습니다. 새 버전을 적용하지 않으면 보안 수정이 빠지고, 지원 범위를 벗어나면 한 번에 업데이트할 수 없습니다.',PART,'vSphere Client의 Workload Management에서 Updates를 열어 Supervisor를 업데이트합니다. 업데이트 전에 VKS 클러스터의 Kubernetes 버전 호환성을 확인합니다.',(R,'적용할 수 있는 새 버전이 있는 Supervisor %d개' % len(x)) if x else (P,'적용할 새 버전 없음 (%s)' % ', '.join(sorted({q['ver'] for q in SP if q['ver']})) if any(q['ver'] for q in SP) else '적용할 새 버전 없음'),x)
        cs = [(q['name'], t, e) for q in rd for t, e in (('API 인증서', q['cert']), ('관리 인증서', q['mcert'])) if e]; x = ['%s %s — %s' % c for c in cs if c[2] < lim]
        add(rest.MG,'RW.k8s-certs','Supervisor API 인증서 만료일','인증서가 만료되면 kubectl 로그인과 클러스터 관리가 끊깁니다. 60일은 자체 판정선입니다.',PART,'만료 전에 Supervisor의 인증서를 교체합니다. 교체 절차는 vSphere Supervisor 문서의 인증서 교체 절을 따릅니다.',(U,'값을 읽지 못함') if not cs else (F,'60일 안에 만료 %d개' % len(x)) if x else (P,'인증서 %d개 모두 60일 넘게 남음' % len(cs)),x)
        x = ['%s — %s' % (q['name'], ', '.join(q['ntp']) or '없음') for q in rd if len(q['ntp']) < 2]
        add(rest.MG,'RW.k8s-time','Supervisor 시간 서버','시간이 어긋나면 인증서와 토큰 검증이 실패하고 사건 순서를 맞출 수 없습니다. 2대 이상은 자체 기준입니다.',PART,'Supervisor의 관리 네트워크 설정에서 NTP 서버를 2대 이상 지정합니다.',(U,'값을 읽지 못함') if not rd else ((F if any(not q['ntp'] for q in rd) else R), 'NTP 서버가 2대 미만인 Supervisor %d개' % len(x)) if x else (P,'모두 2대 이상'),x)
        if NSP:
            nr = [q for q in NSP if q.get('read')]; ed = [(q['name'], a) for q in nr for a in q['acc'] if a['r'] in ('OWNER', 'EDIT')]; us = ['%s — %s %s@%s (%s)' % (n, '개인 계정' if a['t'] == 'USER' else '그룹', a['s'], a['d'], '소유자' if a['r'] == 'OWNER' else '편집') for n, a in ed]
            add(A,'RW.k8s-ns-admin','vSphere Namespace 편집 권한 보유자','vSphere Namespace의 편집 권한은 그 Namespace에 만든 모든 Kubernetes 클러스터의 최고 관리자 권한(cluster-admin)과 같습니다. 필요한 사람에게만 주어야 합니다.',MAN,'vSphere Client의 Workload Management에서 Namespace를 선택하고 Permissions에서 필요하지 않은 계정을 빼거나 보기 권한으로 낮춥니다. 개인 계정 대신 관리되는 그룹에 권한을 줍니다.',(U,'값을 읽지 못함') if not nr else (R,'편집 · 소유 권한 %d건 (개인 계정 %d건)' % (len(ed), sum(a['t'] == 'USER' for _, a in ed))) if ed else (P,'편집 권한 보유자 없음'),us)
            x = ['%s — CPU %s, 메모리 %s' % (q['name'], '한도 있음' if q['cpu'] else '한도 없음', '한도 있음' if q['mem'] else '한도 없음') for q in nr if not (q['cpu'] and q['mem'])]
            add(G,'RW.k8s-ns-limit','vSphere Namespace 자원 한도','한도가 없으면 한 Namespace의 워크로드가 CPU와 메모리를 모두 차지해 같은 클러스터의 다른 업무를 멈출 수 있습니다.',PART,'Namespace의 Capacity and Usage에서 Edit Limits를 눌러 CPU와 메모리 한도를 정합니다. 현재 사용량을 확인한 뒤 여유를 두고 정합니다.',(U,'값을 읽지 못함') if not nr else (F,'Namespace %d개 중 %d개 한도 없음' % (len(nr), len(x))) if x else (P,'Namespace %d개 모두 한도 있음' % len(nr)),x)
            x = ['%s — 저장소 정책 %d개 중 %d개 한도 없음' % (q['name'], len(q['sto']), sum(not y['lim'] for y in q['sto'])) for q in nr if any(not y['lim'] for y in q['sto'])]
            add(G,'RW.k8s-ns-storage','vSphere Namespace 저장 공간 한도','한도가 없으면 한 Namespace가 데이터스토어를 가득 채워 같은 저장소를 쓰는 VM이 멈출 수 있습니다.',PART,'Namespace의 Capacity and Usage에서 Edit Limits를 눌러 저장소 정책마다 한도를 정합니다.',(U,'값을 읽지 못함') if not nr else (F,'Namespace %d개 한도 없음' % len(x)) if x else (P,'모두 한도 있음'),x)
    for m in mgmt.ok(d, 'avi'):      # Avi Load Balancer는 공식 보안 구성 가이드에 통제가 없어 자체 기준으로 본다
        v = m['v']; b = v.get('backup'); nt = v.get('ntp'); sy = v.get('syslog'); lk = v.get('lock'); h = [m['host']]; un = (U, '값을 읽지 못함')
        add(BK,'RW.avi-backup','Avi Controller 정기 백업','가상 서비스, 인증서, 정책을 되살릴 수단입니다. 컨트롤러 안에만 두면 컨트롤러와 함께 잃습니다.',AUTO,'원격 백업 서버(SCP 또는 SFTP)를 등록하고 정기 일정을 켭니다.',un if b is None else (F,'정기 백업 꺼짐') if not b['on'] else (P,'정기 백업 켜짐, 원격 저장 ' + ', '.join(b['remote'])) if b['remote'] else (R,'정기 백업 켜짐, 컨트롤러 안에만 저장'),h)
        add(C,'RW.avi-syslog','Avi Controller 원격 로그','설정 변경과 로그인 기록을 장비 밖에 남깁니다.',AUTO,'로그 서버 주소가 필요합니다.',un if sy is None else (P,', '.join(sy)) if sy else (F,'없음'),h)
        add(rest.MG,'RW.avi-time','Avi Controller 시간 서버','시간이 어긋나면 인증이 실패하고 사건 순서를 맞출 수 없습니다. 2대 이상은 자체 기준입니다.',AUTO,'업무 영향이 없습니다.',un if nt is None else ((P if len(nt) > 1 else R if nt else F), ', '.join(nt) or '없음'),h)
        add(A,'RW.avi-basic-auth','Avi Controller API 기본 인증','기본 인증을 켜면 요청마다 암호가 실려 가고 세션 제한을 받지 않습니다.',AUTO,'기본 인증을 쓰는 자동화가 있으면 세션 인증으로 바꿉니다.',un if v.get('basic') is None else (F,'허용') if v['basic'] else (P,'차단'),h)
        add(A,'RW.avi-https','Avi Controller 관리 화면 암호화','암호화하지 않은 접속으로 관리자 암호가 노출될 수 있습니다.',AUTO,'업무 영향이 없습니다.',un if v.get('http') is None else (F,'HTTP 접속 허용') if v['http'] else (P,'HTTPS만 사용'),h)
        add(A,'RW.avi-lockout','Avi Controller 계정 잠금','암호를 계속 대입하는 공격을 막습니다. 5회 이하는 자체 기준입니다.',AUTO,'업무 영향이 없습니다.',un if lk is None else (P,'%d회 실패 시 잠금' % lk) if 0 < lk <= 5 else (F,'%d회' % lk if lk else '잠금 없음'),h)
        tl = v.get('tls')
        if tl is not None:
            SV = [q for q in tl['vs'] if q['ssl'] and q['on']]; PR_ = tl['prof']; pf = lambda q: PR_.get(q['prof']) or {}; lim2 = (dt.date.fromisoformat(d['at'][:10]) + dt.timedelta(days=60)).isoformat()
            x = ['%s — %s (%s)' % (q['name'], ', '.join(pf(q).get('ver') or []) or '확인 불가', pf(q).get('name') or '-') for q in SV if any(z in ('TLS 1.0', 'TLS 1.1', 'SSL3.0') for z in pf(q).get('ver') or [])]
            add(A,'RW.avi-tls-old','가상 서비스의 옛 TLS 버전','TLS 1.0과 1.1은 알려진 약점이 있어 통신 내용이 노출될 수 있습니다. TLS 1.2 이상만 허용하는 것은 자체 기준입니다.',PART,'Avi Controller의 Templates에서 Security의 SSL/TLS Profile을 열어 Accepted Versions에서 TLS 1.0과 1.1을 뺍니다. 먼저 Application Log에서 옛 버전으로 접속하는 클라이언트가 있는지 확인합니다.',(N,'TLS를 쓰는 가상 서비스 없음') if not SV else (F,'가상 서비스 %d개 중 %d개가 TLS 1.0 또는 1.1 허용' % (len(SV), len(x))) if x else (P,'가상 서비스 %d개 모두 TLS 1.2 이상' % len(SV)),x)
            ok31 = advisories.tup(m['ver'].split('-')[0]) >= advisories.tup('31.2.1') if m.get('ver') else None
            pq = [q for q in SV if 'TLS 1.3' in (pf(q).get('ver') or []) and 'MLKEM' in (pf(q).get('curve') or '').upper()]; x = ['%s — %s, 키 교환 그룹 %s' % (q['name'], 'TLS 1.3 사용' if 'TLS 1.3' in (pf(q).get('ver') or []) else 'TLS 1.3 꺼짐', pf(q).get('curve') or '기본값') for q in SV if q not in pq]
            add(A,'RW.avi-pqc','가상 서비스의 양자내성 키 교환','지금 가로챈 암호화 통신을 보관했다가 양자컴퓨터가 나온 뒤에 해독하는 공격에 대비합니다. 기존 방식과 ML-KEM을 함께 쓰는 하이브리드 키 교환을 적용하면 오래 보호해야 하는 데이터의 통신이 보호됩니다. 공식 기준에 없는 권장 사항입니다.',PART,'Avi Load Balancer 31.2.1 이상에서 SSL/TLS Profile의 Accepted Versions에 TLS 1.3을 켜고 EC Named Curve에 X25519MLKEM768:SecP256r1MLKEM768:X25519:P-256:P-384를 지정합니다. 기존 방식 그룹을 함께 두어 ML-KEM을 지원하지 않는 클라이언트의 접속을 유지합니다. FIPS 모드와 Intel QAT를 쓰는 환경에서는 지원하지 않습니다.',(N,'TLS를 쓰는 가상 서비스 없음') if not SV else (R,'현재 버전 %s, 31.2.1 이상에서 지원' % m['ver']) if ok31 is False else (P,'가상 서비스 %d개 모두 적용' % len(SV)) if len(pq) == len(SV) else (R,'가상 서비스 %d개 중 %d개 적용' % (len(SV), len(pq))),x)
            HV = [q for q in tl['vs'] if q['on']]; x = [q['name'] for q in HV if not q['waf']]
            add(NS,'RW.avi-waf','가상 서비스의 WAF 적용','WAF Policy를 연결하지 않은 가상 서비스는 조작된 웹 요청을 걸러 내지 못합니다. 인터넷에 공개한 웹과 API가 대상입니다.',MAN,'공개 서비스의 가상 서비스에 WAF Policy를 연결합니다. Detection 모드로 운영해 정상 요청이 걸리는 규칙을 정리한 뒤 Enforcement 모드로 바꿉니다. WAF를 포함하는 라이선스가 필요합니다.',(N,'가상 서비스 없음') if not HV else (R,'가상 서비스 %d개 중 %d개에 WAF 연결' % (len(HV), len(HV) - len(x))) if x else (P,'가상 서비스 %d개 모두 WAF 연결' % len(HV)),x)
            used = {u for q in tl['vs'] for u in q['cert']}; x = ['%s — %s' % (q['name'], q['end']) for q in tl['cert'] if q['end'] and q['end'] < lim2 and (q['id'] in used or 'SYSTEM' in q['kind'])]
            add(rest.MG,'RW.avi-certs','Avi 인증서 만료일','인증서가 만료되면 서비스 접속이 끊기거나 브라우저 경고가 나타납니다. 60일은 자체 판정선입니다.',PART,'만료 전에 새 인증서를 등록하고 가상 서비스의 인증서를 바꿉니다.',(U,'값을 읽지 못함') if not tl['cert'] else (F,'60일 안에 만료 %d개' % len(x)) if x else (P,'사용 중인 인증서 모두 60일 넘게 남음'),x)
    return o

def vamifw(fw):
    """vCenter 관리 방화벽. 규칙이 있다는 것만으로는 제한이 아니다: 전체 주소를 막는 규칙이 있고, 전체 주소를 허용하는 규칙이 없어야 충족"""
    if fw is None: return U, '값을 읽지 못함'
    if not fw: return F, '규칙 없음 (모두 허용)'
    pol = lambda x: str(x.get('policy', '')).upper(); every = lambda x: str(x.get('prefix', '')) == '0' or str(x.get('address', '')) in ('0.0.0.0', '::')
    if any('policy' not in x for x in fw): return R, '규칙 %d개. 내용을 읽지 못해 확인 필요' % len(fw)
    if any(pol(x) == 'ACCEPT' and every(x) for x in fw): return F, '모든 주소를 허용하는 규칙 있음'
    if not any(pol(x) in ('REJECT', 'IGNORE') and every(x) for x in fw): return F, '규칙 %d개. 나머지 주소를 막는 규칙 없음' % len(fw)
    return P, '허용 %d개, 나머지 차단' % sum(pol(x) == 'ACCEPT' for x in fw)
def safe(fn, h):      # 호스트 한 대의 예상 못 한 값 때문에 전체 판정이 멈추지 않게 한다
    try: return fn(h)
    except Exception: return N, '값을 판정하지 못함'
def evaluate(d, ans=None):
    ans = ans or {}
    hosts = [h for h in d['hosts'] if 'adv' in h]; out = []; skipped = len(d['hosts']) - len(hosts)
    def rec(area, rid, t, why, tier, how, st, val, rows, scope):
        s = SCG.get(rid)
        out.append(dict(area=area, id=rid, title=t, why=why, tier=tier, how=how, status=st, value=val, rows=rows, scope=scope,
            origin='공식' if s else '자체', prio=s['priority_base'] if s else '', want=ko.want(rid, s['suggested_value']) if s else '', want_en=s['suggested_value'] if s else '', url=s['source_url'] if s else '',
            otitle=s['title'] if s else '', where=(s['setting_location'] if s else ''), impact=(s['functional_impact'] if s else ''), feature=(s['component'] + ' · ' + s['feature'] if s else ''), cmd=(s['remediate_cmd'] if s and s['remediate_cmd'] != 'N/A' and 'No public API' not in s['remediate_cmd'] else s['config_parameter'] if s and rid in CFGCMD else '')))
    for area, rid, t, why, tier, how, fn in HOST:
        rs = [(h['name'],) + safe(fn, h) for h in hosts]
        c = {k: sum(1 for x in rs if x[1] == k) for k in (P, F, N, R)}
        if c[N] == len(rs) and rid in MORE: continue   # 이 환경에서 읽지 않은 추가 항목은 빼고 센다
        st = F if c[F] else R if c[R] else P if c[P] else N
        val = ('호스트 %d대 중 %d대 미충족' % (len(rs), c[F])) if c[F] else ('%d대 — %s' % (c[R], '; '.join(sorted({str(x[2]) for x in rs if x[1] == R})[:3]))) if c[R] else ('%d대 모두 충족' % c[P]) if c[P] else '해당 없음'
        if not rs: st, val = U, '읽은 호스트 없음'
        elif skipped and st == P: st, val = R, '읽은 %d대는 충족, %d대는 읽지 못해 확인 필요' % (c[P], skipped)      # 일부만 읽고 전체 충족이라고 하지 않는다
        elif skipped and st == F: val += ', %d대는 읽지 못함' % skipped
        rec(area, rid, t, why, tier, how, st, val, [list(x) for x in rs], '호스트')
    for area, rid, t, why, tier, how, (st, val), det in vc_rules(d) + more.global_rules(d, SCG):
        rec(area, rid, t, why, tier, how, st, val, [[x, st, ''] for x in det], 'vCenter · VM')
    bv = {}
    for h in hosts: bv[h['version'] + ' (' + h['build'] + ')'] = bv.get(h['version'] + ' (' + h['build'] + ')', 0) + 1
    vuln = advisories.check(d); S = {i['id']: i for i in out}
    for area, rid, t, why, tier, how, st, val, rows in rest.complete(d, SCG, S, vuln): rec(area, rid, t, why, tier, how, st, val, [[x, st, ''] for x in rows], '기타')
    if scg8.on(d): scg8.apply(d, out, hosts)
    # 고객 답변 반영: 자동으로 판정하지 못한 항목만 바꾼다. 미충족은 바꾸지 않고 예외 사유만 붙인다
    for i in out:
        a = ans.get(i['id'])
        if not a: continue
        i['ans'] = a
        if i['status'] in ('ask', 'unread', R) and a.get('s') in (P, F, N): i['auto'] = i['status']; i['seen'] = i['value']; i['status'] = a['s']; i['value'] = '고객 답변' + (' — ' + a['note'] if a.get('note') else '')
    for i in out:      # 8.0 기준 통제를 포함해 호스트 범위 전체: 못 읽은 호스트가 있으면 충족으로 세지 않는다
        if i['scope'] == '호스트' and i['status'] == P and (skipped or not hosts) and '읽지 못' not in i['value']: i['status'], i['value'] = (U, '읽은 호스트 없음') if not hosts else (R, '읽은 %d대는 충족, %d대는 읽지 못해 확인 필요' % (len(hosts), skipped))
    S = {i['id']: i for i in out}; res = dict(advs=advisories.coverage(vuln), kevdate=advisories.KEVDATE, vmsadate=advisories.DB['made'], bridge=more.bridge(d), vuln=vuln, path=path(S, vuln), checklist=checklist(S, vuln, d, ans), nsx=bool(d.get('nsx')), scgtotal=len(SCG), base='8.0' if scg8.on(d) else '9.1', server=d['server'], version=d['version'], build=d['build'], at=d['at'], hosts=len(d['hosts']), read=len(hosts), vms=len(d['vms']), hostver=bv, items=out)
    res['kisa'] = kisa.evaluate(d, S, vuln, ans)
    res.update(summary.build(d, res)); res['propose'] = propose.build(d, res); res['boost'] = adopt.build(d, res); res['score'] = score.build(d, res); res['engage'] = engage.build(d, res); res['offer'] = offer.build(d, res); res['sim'] = sim.build(res); res['pqc'] = pqc.build(d, res); return res

# 전략 문서 7.1절 시나리오 1(헬프데스크 사칭 → vCenter 장악 → 전체 암호화)의 단계별로, 막는 설정이 있는지 본다
STEPS = [
 ('직원을 사칭해 관리자 계정을 얻음','헬프데스크에 전화해 암호를 재설정하고 가상화 관리자 AD 그룹에 들어갑니다.',['RW.admin-count'],'헬프데스크 재설정 절차와 다중 인증은 설문으로 확인해야 합니다.'),
 ('vCenter를 장악','취약점으로 인증을 우회하거나, 콘솔에서 root 암호를 바꿉니다.',['@vCenter','vcenter-9.vami-firewall-restrict-access','vcenter-9.ssh'],''),
 ('ESX 호스트로 이동','vCenter에서 호스트의 SSH를 켜고 root로 들어갑니다.',['@ESX','esx-9.lockdown-mode','esx-9.ssh','esx-9.firewall-restrict-access'],''),
 ('다른 서버로 확산','감염된 VM에서 옆 서버와 백업 서버로 옮겨 갑니다.',['RW.dfw-default','RW.quarantine','RW.idps'],''),
 ('관리 구성 백업을 없앰','되살릴 수단부터 없앤 뒤 암호화합니다.',['RW.vc-backup','nsx-9.backup'],'업무 VM의 백업과 변경 불가 사본은 이 화면에서 아직 확인하지 못합니다.'),
 ('호스트에서 암호화 프로그램 실행','VM을 모두 끄고 디스크 파일을 암호화합니다.',['esx-9.vib-trusted-binaries','esx-9.secureboot-enforcement'],''),
 ('흔적을 지움','기록을 지워 원인을 찾지 못하게 합니다.',['esx-9.log-forwarding','esx-9.log-audit-local','esx-9.log-audit-forwarding','vcenter-9.log-forwarding'],''),
]
def path(S, vuln):
    o = []
    for t, d, ids, note in STEPS:
        c = []
        for i in ids:
            if i[0] == '@':
                x = [v for v in vuln if v['comp'] == i[1:]]; b = [v for v in x if v['status'] == 'fail']; k = [v for v in b if v['kev']['on']]
                if x: c.append(dict(id=i, t=i[1:] + ' 보안 패치', s=F if b else R if any(v['status'] == R for v in x) else P, v=('미적용 권고 %d건, 실제 악용 %d건' % (len({v['id'] for v in b}), len({v['id'] for v in k}))) if b else '확인 필요' if any(v['status'] == R for v in x) else '적용됨'))
            elif i in S: c.append(dict(id=i, t=S[i]['title'], s=S[i]['status'], v=S[i]['value']))
        f = sum(x['s'] == F for x in c); p = sum(x['s'] == P for x in c)
        w = sum(x['s'] == R for x in c); o.append(dict(t=t, d=d, note=note, checks=c, s=N if not (f or p or w) else F if f and not (p or w) else P if p and not (f or w) else R))      # 확인 필요가 섞이면 막음으로 세지 않는다
    return o
# 전략 문서 10장 자가 점검표. 규칙이 있으면 자동, 없으면 고객 답변
CL = [
 ('Hardening','모든 ESX 호스트에 Normal Lockdown Mode가 적용되어 있다',['esx-9.lockdown-mode']),
 ('복구','백업 · 소산 사본이 운영 AD · 전산망에서 논리적으로 분리되어 있다',[]),
 ('Hardening','SSH/ESXi Shell은 평시 비활성이며 활성 시 Alert가 발생한다',['esx-9.ssh','esx-9.deactivate-shell','esx-9.shell-warning']),
 ('Hardening','execInstalledOnly가 Secure Boot · TPM과 함께 강제되어 있다',['esx-9.vib-trusted-binaries','esx-9.secureboot-enforcement']),
 ('Hardening','ESX 호스트가 AD에 직접 가입되어 있지 않다','ad'),
 ('Hardening','관리 인터페이스가 인터넷 · 일반 업무망에 노출되지 않는다',['esx-9.firewall-restrict-access','vcenter-9.vami-firewall-restrict-access']),
 ('버전','모든 클러스터가 지원 중인 버전이며, vSphere 8 지원 종료(2027.10.11) 전 VCF 9.1 업그레이드 계획이 있다',[]),
 ('패치','ESX · vCenter 보안 패치를 정해진 기한 안에 적용한다','patch'),
 ('Hardening','ESX 호스트에 HyperArmor를 검토 · 적용했다',[]),
 ('복구','DR 계획과 별도로 Cyber Recovery 절차가 정의되어 있다',[]),
 ('Identity','vCenter · 특권 계정에 피싱에 강한 다중 인증이 적용되어 있다',[]),
 ('Identity','백업 · AD · 계정 관리 시스템이 별도 클러스터 · 인증 도메인으로 분리되어 있다',[]),
 ('Lateral Security','vDefend로 관리망과 Tier 0 자산이 분리되어 있다',['RW.dfw-default']),
 ('Lateral Security','감염 VM을 태그 하나로 즉시 격리하는 정책이 준비되어 있다',['RW.quarantine']),
 ('Lateral Security','서버의 인터넷 아웃바운드가 허용 목록으로 제한되고 SMB · RDP가 차단되어 있다',[]),
 ('웹 · API','인터넷에 노출된 웹 · API 앞에 WAF가 적용되어 있다',[]),
 ('탐지','vCenter 이벤트 · ESX 감사 로그가 수집되고 핵심 룰이 동작한다',['vcenter-9.log-forwarding','esx-9.log-audit-forwarding']),
 ('데이터 보호','핵심 VM에 Immutable Snapshot과 분리된 2차 사본이 있다',[]),
 ('복구','Isolated Clean Room에서 검증 복구를 최근 6개월 안에 훈련했다',[]),
 ('복구','복구 우선순위와 목표 RTO/RPO가 문서화되어 있다',[]),
 ('거버넌스','Configuration Drift를 자동으로 탐지 · 교정한다',[]),
 ('Hardening','SCG 9.1 audit 스크립트로 정기 점검하고 증적을 보관한다',[]),
 ('Hardening','VIB Acceptance Level이 PartnerSupported 이상이며, BMC가 분리되고 BMC 가상 NIC가 비활성이다',['esx-9.vib-acceptance-level-supported','esx-9.hardware-virtual-nic']),
 ('탐지','ESX 감사 로그가 영구 경로에 저장되고 원격 수집기로 전송된다',['esx-9.log-persistent','esx-9.log-audit-local','esx-9.log-audit-forwarding']),
 ('탐지','인프라 로그를 2년 이상 보존하며 상관분석할 수 있다',[]),
 ('Lateral Security','관리 인프라의 아웃바운드가 허용 목록으로 제한되고 공용 DoH가 차단된다',[]),
 ('Identity','관리자에게서 불필요한 암호화(Cryptographer) 권한을 제거했다',[]),
 ('복구','전체 중단 시나리오와 복구 계획이 있으며, 연락처 · 역할 문서를 시스템 밖에 보관한다',[]),
]
def checklist(S, vuln, d, ans):
    o = []
    for no, (a, t, k) in enumerate(CL, 1):
        if k == 'ad':
            j = [h['name'] for h in d['hosts'] if h.get('adDomain')]; z = sum('adv' not in h for h in d['hosts']); s, v = (F, 'AD 가입 호스트 %d대' % len(j)) if j else (R, '읽은 호스트에는 AD 가입 없음, %d대는 읽지 못함' % z) if z else (P, 'AD 가입 호스트 없음')
        elif k == 'patch':
            n = len({x['id'] for x in vuln if x['status'] == F and x['comp'] in ('ESX', 'vCenter')}); s, v = (F, '미적용 권고 %d건' % n) if n else (R, '미적용 권고 없음. 적용 기한은 고객 확인')
        else:
            x = [S[i] for i in k if i in S and S[i]['status'] != N]
            if not x: s, v = 'ask', '고객 답변 필요' if not k else '이 환경에서 읽지 못함'
            else: s = F if any(i['status'] == F for i in x) else R if any(i['status'] != P for i in x) else P; v = ' · '.join(i['title'] + ' ' + {'fail': '미충족', 'pass': '충족', 'review': '확인 필요', 'ask': '고객 확인', 'unread': '미수집'}[i['status']] for i in x)
        q = ans.get('CL-%02d' % no)
        if q and s in ('ask', R) and q.get('s') in (P, F, N): s, v = q['s'], '고객 답변' + (' — ' + q['note'] if q.get('note') else '')
        o.append(dict(id='CL-%02d' % no, area=a, t=t, s=s, v=v, ans=q, open=s in ('ask', R) or bool(q)))
    return o

CFGCMD = {'nsx-9.account-lockout-max-attempts', 'nsx-9.api-rate-limits', 'nsx-9.backup', 'nsx-9.load-balancer-fips', 'nsx-9.log-level', 'nsx-9.password-complexity', 'nsx-9.session-timeout', 'nsx-9.snmp', 'nsx-9.ssh', 'nsx-9.timezone-utc', 'nsx-9.tls-ciphers', 'sddc-9.api-admin', 'sddc-9.basic-auth-disable', 'vcenter-9.snmp3'}      # 공식 조치 절차가 설정 이름 칸에 적힌 통제
IDS = {'HV-%02d' % i for i in kisa.T} | set(SCG) | scg8.IDS | {h[1] for h in HOST} | {'RW.old-snapshot', 'RW.clone-delete', 'RW.admin-count', 'RW.vc-backup', 'RW.dfw-default', 'RW.quarantine', 'RW.dfw-exclude', 'RW.malicious-ip', 'RW.idps', 'RW.nsx-syslog', 'RW.vcf-backup', 'RW.vcf-certs', 'RW.vcf-time', 'RW.k8s-health', 'RW.k8s-update', 'RW.k8s-certs', 'RW.k8s-time', 'RW.k8s-ns-admin', 'RW.k8s-ns-limit', 'RW.k8s-ns-storage', 'RW.avi-tls-old', 'RW.avi-pqc', 'RW.avi-waf', 'RW.avi-certs'}
