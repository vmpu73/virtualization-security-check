"""배포 스크립트 시험(장비 접속 없음): 배포 값 검사, OVF 고치기"""
import importlib.machinery,importlib.util,os,re,sys,tarfile,subprocess,tempfile,xml.dom.minidom
from xml.sax.saxutils import quoteattr
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/deploy'; sys.dont_write_bytecode=True; n=[0,0]
def ok(t,c): n[0 if c else 1]+=1; print('PASS' if c else 'FAIL',t)
l=importlib.machinery.SourceFileLoader('fb',D+'/vmsec-firstboot'); fb=importlib.util.module_from_spec(importlib.util.spec_from_loader('fb',l)); l.exec_module(fb)
env=lambda **k:'<Environment xmlns="http://schemas.dmtf.org/ovf/environment/1" xmlns:oe="http://schemas.dmtf.org/ovf/environment/1"><PropertySection>%s</PropertySection></Environment>'%''.join('<Property oe:key="%s" oe:value=%s/>'%(a,quoteattr(b)) for a,b in k.items())
G=dict(ip='10.0.0.10/24',gateway='10.0.0.1',dns='10.0.0.2, 10.0.0.3',ntp='ntp.example.com',hostname='sec01',web_password='Abcdef-1234',os_password='Abcdef-1234'); p=lambda **k:fb.parse(env(**{**G,**k}))
c=p(); ok('정상 값',isinstance(c,dict) and c['ip']=='10.0.0.10' and '"10.0.0.10/24"' in c['netplan'] and not fb.badpw(c)); ok('DHCP','dhcp4: true' in p(ip='',gateway='')['netplan'])
for t,k in (('프리픽스 없음',dict(ip='10.0.0.10')),('게이트웨이 대역 다름',dict(gateway='10.1.0.1')),('게이트웨이 없음',dict(gateway='')),('DNS 이름',dict(dns='dns.lab')),('호스트 이름 명령 삽입',dict(hostname='a;reboot')),('NTP 명령 삽입',dict(ntp='$(id)'))): ok(t+' 거부',isinstance(p(**k),str))
ok('짧은 암호 거부',fb.badpw(p(web_password='x'))); ok('콜론 암호 거부',fb.badpw(p(os_password='abc:def-12345')))
import importlib; sys.path.insert(0,D); import ovf_props
O='''<Envelope xmlns="a" xmlns:ovf="b" xmlns:rasd="c" xmlns:vssd="d" xmlns:vmw="e"><References><File ovf:href="b1-disk-0.vmdk" ovf:id="f" ovf:size="1"/><File ovf:href="b1.nvram" ovf:id="n" ovf:size="9"/></References><VirtualSystem ovf:id="b1"><Name>b1</Name><ProductSection><Info>x</Info></ProductSection><VirtualHardwareSection ovf:transport="iso"><vssd:VirtualSystemType>vmx-10</vssd:VirtualSystemType><Item><rasd:ResourceType>15</rasd:ResourceType></Item><Item><rasd:ResourceType>3</rasd:ResourceType></Item></VirtualHardwareSection></VirtualSystem></Envelope>'''
t=tempfile.mkdtemp(); open(t+'/b1.ovf','w').write(O); open(t+'/b1-disk-0.vmdk','wb').write(b'z'*777); subprocess.run([sys.executable,D+'/ovf_props.py',t,t+'/o.ova','1.0.0'],check=True,capture_output=True)
T=tarfile.open(t+'/o.ova'); N=T.getnames(); s=T.extractfile(N[0]).read().decode(); xml.dom.minidom.parseString(s)
ok('OVA 순서와 이름',N==['vmware-security-assessment.ovf','vmware-security-assessment.mf','vmware-security-assessment-disk-0.vmdk']); ok('속성 7개',s.count('<Property ')==7 and s.count('MinLen(10)')==2); ok('디스크 크기 · nvram · CD 제거','ovf:size="777"' in s and 'nvram' not in s and '>15<' not in s and '>3<' in s); ok('빌드 VM 이름 흔적 없음','b1' not in s)
print('PASS %d FAIL %d'%tuple(n)); sys.exit(n[1]>0)
