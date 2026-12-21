"""지문이 다르면 암호가 한 글자도 나가지 않는지 가짜 TLS 서버로 확인한다. 장비에 접속하지 않는다."""
import os,ssl,socket,subprocess,sys,tempfile,threading
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[R+'/app',R+'/vendor']
import collect,net,extra,esxcli
t=tempfile.mkdtemp(); subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','2','-subj','/CN=x','-keyout',t+'/k','-out',t+'/c'],check=True,capture_output=True)
S=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); S.load_cert_chain(t+'/c',t+'/k'); L=socket.create_server(('127.0.0.1',0)); P=L.getsockname()[1]; got=[]
def one(c):
    try:
        with S.wrap_socket(c,server_side=True) as w:
            w.settimeout(3); got.append(w.recv(9999)); w.sendall(b'HTTP/1.1 500 x\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
    except OSError: pass
def srv():
    while 1: c,_=L.accept(); threading.Thread(target=one,args=(c,),daemon=True).start()
threading.Thread(target=srv,daemon=True).start()
o=socket.create_connection; socket.create_connection=lambda a,*k,**w:o(('127.0.0.1',P),*k,**w)   # 모든 접속을 가짜 서버로
import ldap3; os_=ldap3.Server; ldap3.Server=lambda h,p,**k:os_('127.0.0.1',P,**k)   # ldap3는 자체 소켓을 쓴다
good=net.peer('fake'); got.clear(); bad='0'*64; F=0
def ck(n,ok):
    global F; F+=not ok; print('PASS' if ok else 'FAIL',n)
def go(n,f,pin,want):
    got.clear(); r=None
    try: r=f(pin)
    except net.CertChanged: r='cert'
    except BaseException as x: r=type(x).__name__
    import time; time.sleep(.3); sent=b''.join(got); ck('%s (%s, 받은 바이트 %d)'%(n,r if isinstance(r,str) else '반환',len(sent)),(r=='cert' and sent in (b'', b'0\x05\x02\x01\x01B\x00')) if want==1 else (not sent if want==2 else bool(sent)))
run=lambda pin:collect.run(dict(vc='fake',user='u',pw='SECRET',pin=pin))
C=[('vCenter SOAP',run),('vCenter REST',lambda p:extra.vcenter('fake',p,'u','SECRET')),('NSX',lambda p:extra.nsx('fake',p,'u','SECRET')),('esxcli',lambda p:esxcli.EsxCli('fake',p,'ck','host-1').run('system snmp get')),('LDAPS',lambda p:extra.sso('fake','u@x.lab','SECRET',p))]
for n,f in C: go(n+' 지문 다름 → 전송 없음',f,bad,1); go(n+' 지문 없음 → 전송 없음',f,'',2); go(n+' 지문 같음 → 통신함',f,good,0)
print('FAIL',F); sys.exit(F>0)
