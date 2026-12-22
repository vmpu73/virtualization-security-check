# -*- coding: utf-8 -*-
"""읽기 전용 수집기. vCenter · ESX · VM · NSX의 설정값을 읽어 하나의 사전으로 돌려준다. 설정을 바꾸는 호출을 넣지 않는다."""
import concurrent.futures as cf, datetime as dt, os, re, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../vendor'))
from pyVim import connect
from pyVmomi import vim, vmodl
import extra, mgmt, net
from esxcli import EsxCli
class Stop(Exception): pass
S = lambda v: '' if v is None else str(v)
low = lambda v: S(v).lower()
def T(f, d=None):
    """한 값을 읽지 못해도 전체 수집은 계속한다"""
    try: return f()
    except (net.CertChanged, Stop): raise
    except Exception: return d
def local(t): return t.astimezone().replace(tzinfo=None, microsecond=0).isoformat() if t else ''
def retrieve(si, typ, paths):
    """속성 모음을 한 번에 읽는다(객체마다 묻지 않는다)"""
    c = si.content; v = c.viewManager.CreateContainerView(c.rootFolder, [typ], True)
    try:
        P = vmodl.query.PropertyCollector; pc = c.propertyCollector
        fs = P.FilterSpec(objectSet=[P.ObjectSpec(obj=v, skip=True, selectSet=[P.TraversalSpec(name='v', path='view', skip=False, type=vim.view.ContainerView)])], propSet=[P.PropertySpec(type=typ, all=False, pathSet=paths)])
        r = pc.RetrievePropertiesEx([fs], P.RetrieveOptions(maxObjects=200)); o = []
        while r:
            o += [(x.obj, {p.name: p.val for p in x.propSet}) for x in r.objects]
            r = pc.ContinueRetrievePropertiesEx(r.token) if r.token else None
        return o
    finally: T(v.Destroy)
KEEP = re.compile(r'^(Security\.|UserVars\.|Syslog\.|Config\.HostAgent\.|DCUI\.|ScratchConfig\.|Mem\.|Net\.|Migrate\.VMotionEncryptionOffload|VMkernel\.Boot\.execInstalledOnly|Annotations\.WelcomeMessage)')
ECK = re.compile(r'^(isolation\.|tools\.setInfo\.sizeLimit|tools\.guestlib\.enableHostInfo|tools\.guest\.desktop\.autolock|log\.(keepOld|rotateSize)|bios\.bootDeviceClasses|sched\.mem\.pshare\.salt|ethernet\d+\.filter\d+\.name)', re.I)
def sec(p): return dict(promisc=S(p.allowPromiscuous), mac=S(p.macChanges), forged=S(p.forgedTransmits)) if p else dict(promisc='', mac='', forged='')
def host(mo, name, vc, pin, ck, reg):
    state = S(T(lambda: mo.runtime.connectionState)); mm = T(lambda: mo.runtime.inMaintenanceMode)
    if state != 'connected': return dict(name=name, skip=state or '연결 안 됨')
    cfg = T(lambda: mo.config); cap = T(lambda: mo.capability)
    if cfg is None or cap is None: return dict(name=name, skip='설정을 읽을 권한 없음')
    e = EsxCli(vc, pin, ck, mo._moId); cli = lambda c: T(lambda: e.run(c)); one = lambda c, k: S((lambda r: r.get(k) if isinstance(r, dict) else None)(cli(c)))
    adv = T(lambda: {a.key: S(a.value) for a in mo.configManager.advancedOption.setting}) or {}
    ham = T(lambda: mo.configManager.hostAccessManager); enc = cli('system settings encryption get') or {}
    acc = cli('system account list'); proc = cli('vm process list'); fw = cli('network firewall ruleset list'); aip = cli('network firewall ruleset allowedip list')
    def ghosts():
        o = []
        for p in proc or []:
            u = re.sub('[ -]', '', p.get('UUID', '')).lower(); f = re.sub(r'^/vmfs/volumes/[^/]+/', '', p.get('ConfigFile', ''))
            if f not in reg and u not in reg: o.append('%s | %s' % (p.get('DisplayName'), p.get('ConfigFile')))
        return o
    def hw():
        b = [x for x in cli('storage core device list') or [] if low(x.get('IsBootDevice')) == 'true'][:1]; h = mo.hardware
        return dict(tpmVer=S(cap.tpmVersion), txt=S(getattr(cap, 'txtEnabled', None)), vendor=h.systemInfo.vendor, model=h.systemInfo.model, cpu=h.cpuPkg[0].description if h.cpuPkg else '',
            boot=dict(model=b[0].get('Model'), ssd=S(b[0].get('IsSSD')), usb=S(b[0].get('IsUSB'))) if b else None)
    def iscsi(): return [dict(dev=a.device, mutual=S(getattr(a.authenticationProperties, 'mutualChapAuthenticationType', '')) == 'chapRequired', targets=len(a.configuredSendTarget or []) + len(a.configuredStaticTarget or [])) for a in cfg.storageDevice.hostBusAdapter if isinstance(a, vim.host.InternetScsiHba)]
    def nics():
        use = {}
        for n in cfg.virtualNicManagerInfo.netConfig or []:
            for d in n.selectedVnic or []: use.setdefault(d.rsplit('-', 1)[-1], set()).add(n.nicType)
        return [dict(name=v.device, ip=v.spec.ip.ipAddress, mask=v.spec.ip.subnetMask, mgmt='management' in use.get(v.device, ()), vmotion='vmotion' in use.get(v.device, ()), vsan='vsan' in use.get(v.device, ())) for v in cfg.network.vnic]
    ad = T(lambda: [x.joinedDomain for x in cfg.authenticationManagerInfo.authConfig if isinstance(x, vim.host.ActiveDirectoryInfo)][0], '')
    snmp = cli('system snmp get')
    return dict(name=name, version=cfg.product.version, build=cfg.product.build, mm=bool(mm), adv={k: v for k, v in adv.items() if KEEP.match(k)}, svc={s.key: [S(s.running), S(s.policy)] for s in (cfg.service.service if cfg.service else [])},
        lockdown=S(T(lambda: ham.lockdownMode)), exceptions=T(lambda: list(ham.QueryLockdownExceptions() or [])), ntp=T(lambda: list(cfg.dateTimeInfo.ntpConfig.server or []), []), fwIncoming=S(T(lambda: not cfg.firewall.defaultPolicy.incomingBlocked)),
        secureBootCap=S(getattr(cap, 'uefiSecureBoot', None)), tpm=S(cap.tpmSupported), acceptance=S(cli('software acceptance get')), requireSecureBoot=S(enc.get('RequireSecureBoot')), encMode=S(enc.get('Mode')), execOnlyTpm=S(enc.get('RequireExecutablesOnlyFromInstalledVIBs')),
        openRulesets=None if aip is None else [x['Ruleset'] for x in aip if x.get('AllowedIPAddresses') in ('All', ['All'])], enabledRulesets=[x['Name'] for x in fw or [] if low(x.get('Enabled')) == 'true'],
        accounts=[x.get('UserID') for x in acc or []] if acc is not None else None, adDomain=S(ad), ghost=ghosts(), procCount=None if proc is None else len(proc), ssh8={x['Key'].lower(): S(x.get('Value')) for x in cli('system ssh server config list') or [] if x.get('Key')} if cfg.product.version.startswith('8') else None, sshFips=one('system security fips140 ssh get', 'Enabled') if cfg.product.version.startswith('8') else None,
        vpxShell=next((S(x.get('Shellaccess', x.get('ShellAccess'))) for x in acc or [] if x.get('UserID') == 'vpxuser'), None), dcuiShell=next((x.get('Shellaccess', '') for x in acc or [] if x.get('UserID') == 'dcui'), ''),
        entropy=['%s=%s' % (x['Name'], x.get('Configured')) for x in cli('system settings kernel list') or [] if x.get('Name') in ('disableHwrng', 'entropySources')], logFilter=one('system syslog config logfilter get', 'LogFilteringEnabled'), logPersistent=one('system syslog config get', 'LocalLogOutputIsPersistent'),
        keyPersist=one('system security keypersistence get', 'Enabled'), hw=T(hw), etcIssue=adv.get('Config.Etc.issue', ''), tls=one('system tls server get', 'Profile'), iscsi=T(iscsi, []),
        dumpFile=one('system coredump file get', 'Active'), dumpNet=low(one('system coredump network get', 'EnabledVMs') or one('system coredump network get', 'Enabled')), dumpPart=one('system coredump partition get', 'Active'),
        snmpOn=low((snmp or {}).get('enable')) if isinstance(snmp, dict) else '', snmpWeak=weak((snmp or {}).get('communities')) if isinstance(snmp, dict) else None,
        sw=T(lambda: [dict(name=q.name, **sec(q.spec.policy.security)) for q in cfg.network.vswitch] + [dict(name=q.spec.name, vlan=q.spec.vlanId, **sec(q.computedPolicy.security)) for q in cfg.network.portgroup], []), vmk=T(nics, []))
def weak(c):
    """SNMP 문자열은 저장하지 않고 약한지만 남긴다. 없으면 None"""
    v = [x for x in (c if isinstance(c, list) else re.split(r'[,\s]+', c or '')) if x]
    if not v: return None
    return sum(1 for x in v if x.lower() in ('public', 'private') or not ((len(x) >= 10 and kinds(x) >= 2) or (len(x) >= 8 and kinds(x) >= 3)))
def kinds(x): return sum(bool(re.search(r, x)) for r in ('[A-Za-z]', r'\d', r'[^A-Za-z0-9]'))
def vm(name, c, rt):
    D = c.hardware.device; ec = {k.key: S(k.value) for k in c.extraConfig}; H = vim.vm.device; LEG = (H.VirtualFloppy, H.VirtualParallelPort, H.VirtualSerialPort, H.VirtualUSB)
    return dict(name=name, power={'poweredOn': 'PoweredOn', 'poweredOff': 'PoweredOff', 'suspended': 'Suspended'}.get(S(rt), S(rt)), hw=c.version, firmware=c.firmware, secureBoot=S(c.bootOptions.efiSecureBootEnabled if c.bootOptions else None), vmotionEnc=S(c.migrateEncryption), encrypted=bool(c.keyId), maxConsole=ec.get('RemoteDisplay.maxConnections', ''), created=local(c.createDate),
        tools=S(c.tools.toolsVersion if c.tools else ''), guest=c.guestFullName, ec={k: v for k, v in ec.items() if ECK.match(k)}, logging=S(c.flags.enableLogging), ftEnc=S(c.ftEncryptionMode), ft='', template=bool(c.template),
        pci=sum(isinstance(x, (H.VirtualPCIPassthrough, H.VirtualSriovEthernetCard)) for x in D), nonpers=sum(isinstance(x, H.VirtualDisk) and 'nonpersistent' in S(getattr(x.backing, 'diskMode', '')) for x in D), e3d=ec.get('mks.enable3d', '').upper() == 'TRUE' or any(isinstance(x, H.VirtualVideoCard) and x.enable3DSupport for x in D),
        devs=[x.deviceInfo.label for x in D if isinstance(x, LEG)], cd=[x.deviceInfo.label for x in D if isinstance(x, H.VirtualCdrom) and x.connectable and (x.connectable.connected or x.connectable.startConnected)])
def snaps(name, info, lay, now):
    F = {f.key: (f.uniqueSize if f.uniqueSize is not None else f.size) or 0 for f in lay.file} if lay else {}; L = {s.key._moId: s for s in lay.snapshot} if lay else {}
    ch = lambda disks: {k for d in disks for x in d.chain for k in x.fileKey}; o = []
    def walk(ts):
        for t in ts:
            s = L.get(t.snapshot._moId); b = 0
            if s:
                nx = [ch(L[c.snapshot._moId].disk) for c in t.childSnapshotList if c.snapshot._moId in L] or [ch(lay.disk)]; me = ch(s.disk)
                b = sum(F.get(k, 0) for k in set().union(*nx) - me) + F.get(s.dataKey, 0) + (F.get(s.memoryKey, 0) if (s.memoryKey or -1) >= 0 else 0)
            o.append(dict(vm=name, name=t.name, created=local(t.createTime), gb=round(b / 2**30, 1), hours=int((now - t.createTime).total_seconds() // 3600))); walk(t.childSnapshotList)
    walk(info.rootSnapshotList); return o
def events(em, since):
    f = vim.event.EventFilterSpec(time=vim.event.EventFilterSpec.ByTime(beginTime=since), eventTypeId=['VmClonedEvent', 'VmRemovedEvent']); c = em.CreateCollectorForEvents(f); o = []
    try:
        c.ResetCollector()
        while len(o) < 20000:
            p = c.ReadPreviousEvents(500)
            if not p: break
            o += p
        o += [e for e in c.latestPage if e.key not in {x.key for x in o}]
    finally: T(c.DestroyCollector)
    return sorted(o, key=lambda e: e.createdTime)
def vsan(si, pin, cl):
    """vSAN 클러스터 설정. 읽지 못한 값은 빈 문자열로 남긴다"""
    import vsanapiutils
    from pyVmomi import VmomiSupport as V
    x = net.Client(si._stub.host.rsplit(':', 1)[0].strip('[]'), pin).raw('/sdk/vsanServiceVersions.xml')[1].decode('utf-8', 'replace')
    ver = next((V.versionMap['vsan/' + n] for n in re.findall(r'<version>([^<]+)</version>', x) if 'vsan/' + n in V.versionMap), vsanapiutils.VSAN_VMODL_VERSION)      # 장비가 아는 가장 새 형식으로 읽어야 새 설정이 빠지지 않는다
    s = vsanapiutils.GetVsanVcMos(si._stub, context=net.ctx(pin), version=ver)['vsan-cluster-config-system']; o = []
    for mo, name in cl:
        w = T(lambda: s.VsanClusterGetConfig(mo)); g = lambda *p: S(T(lambda: __import__('functools').reduce(getattr, p, w)))
        o.append(dict(name=name, esa=g('vsanEsaEnabled'), rest=g('dataEncryptionConfig', 'encryptionEnabled'), transit=g('dataInTransitEncryptionConfig', 'enabled') or ('false' if T(lambda: w.dataInTransitEncryptionConfig) else ''), rebalance=g('extendedConfig', 'proactiveRebalanceInfo', 'enabled'), reserve=g('extendedConfig', 'capacityReservationInfo', 'vsanOpSpaceThreshold'),
            autopolicy=g('datastoreDefaultPolicySelectionConfig', 'enabled'), autoraid=g('vsanEsaConfigInfo', 'autoRAIDConfig', 'assumeAutoManagement'), claim=g('vsanEsaConfigInfo', 'hclDiskClaimEnabled'), iscsi=g('iscsiConfig', 'enabled'), file=g('fileServiceConfig', 'enabled')))
    return o
def run(e, prog=lambda m: None, stop=lambda: False):
    """e: vc, user, pw, pin, nsx, nsxuser, nsxpw, nsxpin"""
    def step(m):
        if stop(): raise Stop('점검을 중지했습니다.')
        prog(m)
    step('vCenter에 접속하는 중')
    if not e.get('pin'): raise net.CertChanged('vCenter의 인증서 지문이 등록되지 않았습니다.')
    try: si = connect.SmartConnect(host=e['vc'], user=e['user'], pwd=e['pw'], sslContext=net.ctx(e['pin']))
    except net.CertChanged: raise
    except vim.fault.InvalidLogin: raise Stop('vCenter 사용자 이름 또는 암호가 맞지 않습니다.')
    except vim.fault.NoPermission: raise Stop('이 계정에는 vCenter 접속 권한이 없습니다.')
    c = si.content; A = c.about; now = dt.datetime.now(dt.timezone.utc)
    if A.apiType != 'VirtualCenter': connect.Disconnect(si); raise Stop('vCenter 주소가 아닙니다. ESX 호스트가 아닌 vCenter를 등록하십시오.')
    r = dict(server=e['vc'], version=A.version, build=A.build, hosts=[], vms=[], at=dt.datetime.now().replace(microsecond=0).isoformat())
    try:
        raw = re.search(r'vmware_soap_session="?([^";]+)', si._stub.cookie)[1]; ck = 'vmware_soap_session="%s"' % raw
        step('가상 머신 목록을 읽는 중')
        V = retrieve(si, vim.VirtualMachine, ['name', 'config', 'runtime.powerState', 'runtime.faultToleranceState', 'snapshot', 'layoutEx', 'guest.ipAddress']); reg = set()
        for _, p in V:
            k = p.get('config')
            if k: reg |= {re.sub(r'^\[[^\]]*\] ', '', k.files.vmPathName), re.sub('[ -]', '', k.uuid or '').lower()}
        r['snaps'] = []; r['apps'] = []; r['vmskip'] = 0
        for _, p in V:
            k = p.get('config'); n = p.get('name', '')
            if not k: r['vmskip'] += 1; continue
            x = vm(n, k, p.get('runtime.powerState')); x['ft'] = S(p.get('runtime.faultToleranceState')); r['vms'].append(x)
            if p.get('snapshot'): r['snaps'] += T(lambda: snaps(n, p['snapshot'], p.get('layoutEx'), now), [])
            q = T(lambda: k.vAppConfig.product[0])
            if q and q.name: r['apps'].append(dict(vm=n, product=q.name, version=q.version, vendor=q.vendor, power=x['power'], ip=p.get('guest.ipAddress') or ''))
        NM = {o._moId: p.get('name', '') for o, p in V}; del V
        HS = [(o, p['name']) for o, p in retrieve(si, vim.HostSystem, ['name'])]; done = [0]; lk = threading.Lock()
        def one(z):
            if stop(): return dict(name=z[1], skip='중지')
            try: x = host(z[0], z[1], e['vc'], e['pin'], ck, reg)
            except net.CertChanged: raise
            except Exception as q: x = dict(name=z[1], skip='읽기 실패: ' + type(q).__name__)
            with lk: done[0] += 1; prog('ESX 호스트 %d / %d' % (done[0], len(HS)))
            return x
        step('ESX 호스트 %d대를 읽는 중' % len(HS))
        with cf.ThreadPoolExecutor(6) as ex: r['hosts'] = list(ex.map(one, HS))
        step('권한과 이벤트를 읽는 중'); am = c.authorizationManager; ent = {}
        def en(m):
            if m._moId not in ent: ent[m._moId] = T(lambda: m.name, m._moId)
            return ent[m._moId]
        r['admins'] = T(lambda: [dict(who=p.principal, group=bool(p.group), on=en(p.entity)) for p in am.RetrieveAllPermissions() if p.roleId == -1], [])
        ev = T(lambda: events(c.eventManager, now - dt.timedelta(days=30)), [])
        r['cloneEvents'] = [dict(at=local(x.createdTime), user=x.userName, vm=x.vm.name, src=x.sourceVm.name) for x in ev if isinstance(x, vim.event.VmClonedEvent)]
        r['removeEvents'] = [dict(at=local(x.createdTime), user=x.userName, vm=x.vm.name) for x in ev if isinstance(x, vim.event.VmRemovedEvent)]
        step('vCenter 설정을 읽는 중')
        O = T(lambda: {o.key: S(o.value) for o in c.setting.setting}, {})
        r['vc'] = {k: O.get(k, '') for k in ('config.vpxd.hostPasswordLength', 'VirtualCenter.VimPasswordExpirationInDays', 'vpxd.event.syslog.enabled', 'config.log.level', 'etc.issue', 'mail.smtp.server', 'mail.smtp.port')}; r['vc'].update({k: v for k, v in O.items() if re.match(r'(event|task)\.max', k)})
        r['mob'] = O.get('config.vpxd.enableDebugBrowse', '')
        r['snmpRecv'] = [k for k, v in O.items() if re.fullmatch(r'snmp\.receiver\.\d+\.enabled', k) and v.lower() == 'true']
        CL = retrieve(si, vim.ClusterComputeResource, ['name', 'configurationEx', 'summary']); cap1 = lambda v: v[:1].upper() + v[1:]
        r['clusters'] = [dict(name=p['name'], ha=S(p['configurationEx'].dasConfig.enabled), drs=S(p['configurationEx'].drsConfig.enabled), vsan=S(T(lambda: p['configurationEx'].vsanConfigInfo.enabled) or False), evc=S(p['summary'].currentEVCModeKey), anti=[[NM.get(x._moId, x._moId) for x in q.vm] for q in p['configurationEx'].rule or [] if isinstance(q, vim.cluster.AntiAffinityRuleSpec) and q.enabled], drsLevel=cap1(S(p['configurationEx'].drsConfig.defaultVmBehavior))) for _, p in CL if 'configurationEx' in p]
        OV = [('securityPolicyOverrideAllowed', 'SecurityPolicy'), ('vlanOverrideAllowed', 'Vlan'), ('uplinkTeamingOverrideAllowed', 'UplinkTeaming'), ('shapingOverrideAllowed', 'Shaping'), ('vendorConfigOverrideAllowed', 'VendorConfig'), ('ipfixOverrideAllowed', 'Ipfix'), ('trafficFilterOverrideAllowed', 'TrafficFilter')]
        def pg(p):
            k = p['config']; s = k.defaultPortConfig; m = T(lambda: s.macManagementPolicy); q = m if m is not None else T(lambda: s.securityPolicy); bv = lambda x: S(getattr(x, 'value', x))
            return dict(name=p['name'], promisc=bv(getattr(q, 'allowPromiscuous', None)), mac=bv(getattr(q, 'macChanges', None)), forged=bv(getattr(q, 'forgedTransmits', None)), learn=S(T(lambda: m.macLearningPolicy.enabled)), reset=S(k.policy.portConfigResetAtDisconnect), trunk=isinstance(getattr(s, 'vlan', None), vim.dvs.VmwareDistributedVirtualSwitch.TrunkVlanSpec), over=[n for a, n in OV if getattr(k.policy, a, False)])
        r['pgs'] = [pg(p) for _, p in retrieve(si, vim.dvs.DistributedVirtualPortgroup, ['name', 'config']) if 'config' in p and not p['config'].uplink]
        r['vds'] = [dict(name=p['name'], nioc=bool(p['config'].networkResourceManagementEnabled), ldp=S(T(lambda: p['config'].linkDiscoveryProtocolConfig.operation)), netflow=S(T(lambda: p['config'].ipfixConfig.collectorIpAddress)), mirror=[x.name for x in getattr(p['config'], 'vspanSession', None) or []], health=sum(bool(x.enable) for x in getattr(p['config'], 'healthCheckConfig', None) or [])) for _, p in retrieve(si, vim.DistributedVirtualSwitch, ['name', 'config']) if 'config' in p]
        r['ext'] = T(lambda: [dict(key=x.key, company=x.company, version=x.version) for x in c.extensionManager.extensionList])
        r['nfs'] = [dict(name=p['name'], type=p['summary'].type, sec=S(T(lambda: p['info'].nas.securityType))) for _, p in retrieve(si, vim.Datastore, ['name', 'summary', 'info']) if 'summary' in p and 'NFS' in p['summary'].type.upper()]
        vs = [(o, p['name']) for o, p in CL if any(x['name'] == p['name'] and x['vsan'] == 'True' for x in r['clusters'])]
        try: r['vsan'] = vsan(si, e['pin'], vs) if vs else []
        except (net.CertChanged, Stop): raise
        except Exception as x: r['vsan'] = None; r['vsanerr'] = 'vSAN 설정을 읽지 못했습니다(%s)' % type(x).__name__
        step('vCenter 관리 화면(5480) 설정과 로그인 정책을 읽는 중'); r['rest'] = extra.vcenter(e['vc'], e['pin'], e['user'], e['pw']); r['sso'] = T(lambda: extra.sso(e['vc'], e['user'], e['pw'], e.get('ldappin')), {})
        r['nsxerr'] = ''
        if e.get('nsx'): step('NSX 설정을 읽는 중'); r['nsx'] = extra.nsx(e['nsx'], e['nsxpin'], e['nsxuser'], e['nsxpw']); r['nsxerr'] = r['nsx'].pop('err', '')
        else: r['nsx'] = {}
        r['mg'] = []
        for i, m in enumerate(e.get('mg') or []):
            if stop(): break
            step('관리 제품을 읽는 중: ' + mgmt.name(m['k'])); r['mg'].append(mgmt.read(m, (e.get('mgpw') or {}).get(str(i), '')))
        return r
    finally: T(lambda: connect.Disconnect(si))
