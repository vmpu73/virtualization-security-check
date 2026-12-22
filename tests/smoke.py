"""서버 시험: 별도 데이터 폴더와 포트로 띄워 로그인 · 잠금 · 접근 차단 · 환경 등록 · 답변 · 보고서를 확인한다.  smoke.py [수집결과.json]"""
import http.client,json,os,shutil,subprocess,sys,tempfile,time
H=os.path.dirname(os.path.abspath(__file__)); T=tempfile.mkdtemp(); PORT=18901; n=[0,0]
def ok(t,c,x=''): n[0 if c else 1]+=1; print('PASS' if c else 'FAIL',t,'' if c else x)
subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',T+'/k','-out',T+'/c','-days','2','-subj','/CN=t'],capture_output=True)
sys.path.insert(0,H+'/../app'); import net
sv=subprocess.Popen([sys.executable,H+'/../app/server.py'],env=dict(os.environ,SC_DATA=T+'/d',SC_PORT=str(PORT),SC_CERT=T+'/c',SC_KEY=T+'/k',SC_MFA='0'))
for _ in range(60):      # 서버가 뜰 때까지 기다린다. 새 VM의 첫 실행은 느리다
    try: http.client.HTTPSConnection('127.0.0.1',PORT,context=net.ctx(),timeout=5).request('GET','/'); break
    except OSError: time.sleep(.5)
ck=''
def rq(m,p,b=None,h=None,raw=False):
    c=http.client.HTTPSConnection('127.0.0.1',PORT,context=net.ctx(),timeout=200); hh={'X-Scan':'1','Cookie':'lang=ko; '+ck}; hh.update(h or {}); c.request(m,p,None if b is None else json.dumps(b),hh); r=c.getresponse(); d=r.read()
    return r.status,(d if raw else (json.loads(d) if d[:1] in b'{[' else d)),r
try:
    PW='Test-1234-abc'
    s,d,r=rq('GET','/'); ok('첫 화면',s==200 and b'app.js' in d); en=rq('GET','/app.js',h={'Cookie':'x=1'})[1]; ko=rq('GET','/app.js')[1]; ok('기본 언어 영문',b'Remediation plan' in en and '조치 계획'.encode() not in en and '조치 계획'.encode() in ko); ok('보안 헤더',all(r.getheader(x) for x in('Content-Security-Policy','X-Frame-Options','Strict-Transport-Security')))
    ok('설정 전 상태',rq('GET','/api/me')[1]['setup']); ok('로그인 전 차단',rq('GET','/api/envs')[0]==401 and rq('POST','/api/env',{})[0]==401)
    ok('약한 암호 거부',rq('POST','/api/setup',{'pw':'short'})[0]==400)
    s,d,r=rq('POST','/api/setup',{'pw':PW}); ck=r.getheader('Set-Cookie').split(';')[0]; ok('암호 설정과 쿠키 속성',s==200 and all(x in r.getheader('Set-Cookie') for x in('HttpOnly','Secure','SameSite=Strict')))
    ok('다시 설정 거부',rq('POST','/api/setup',{'pw':PW})[0]==403)
    ok('다른 출처 거부',rq('POST','/api/peer',{},{'Origin':'https://evil.example'})[0]==403); ok('요청 표식 없으면 거부',rq('POST','/api/peer',{},{'X-Scan':''})[0]==403)
    ok('깨진 요청',rq('POST','/api/peer',[1])[0]==400); ok('경로 탈출 거부',rq('GET','/api/result/../auth.json')[0]==404 and rq('GET','/../server.py')[0]==404)
    ok('주소 형식 거부',rq('POST','/api/peer',dict(name='a',vc='https://x/y',user='a@b'))[0]==400); ok('접속 불가 안내','접속하지 못했습니다' in rq('POST','/api/peer',dict(name='a',vc='127.0.0.1',user='a@b'))[1]['msg'])
    e=dict(name='시험 환경',vc='127.0.0.1',user='a@b',nsx='',nsxuser='',pin='0'*64); s,d,_=rq('POST','/api/env',e); k=d['key']; ok('환경 저장',s==200); ok('같은 이름 거부',rq('POST','/api/env',e)[0]==400)
    ok('암호 없이 점검 거부',rq('POST','/api/scan/'+k,{})[0]==400); rq('POST','/api/scan/'+k,{'pw':'SECRET-zzz-1'}); time.sleep(2); j=rq('GET','/api/job/'+k)[1]; ok('접속 실패 안내',not j['run'] and '접속하지 못했습니다' in j['msg'],j)
    ok('장비 암호가 디스크에 없음',subprocess.run(['grep','-r','SECRET-zzz-1',T+'/d'],capture_output=True).returncode==1); ok('파일 권한',all(os.stat(os.path.join(T,'d',f)).st_mode&0o77==0 for f in os.listdir(T+'/d')))
    g=dict(name='VCF 시험',vc='127.0.0.1',user='a@b',grp='서울 VCF',pin='0'*64,mg=[dict(k='ops',host='127.0.0.1',user='admin',pin='1'*64)]); s,d,_=rq('POST','/api/env',g); k3=d.get('key',''); L=rq('GET','/api/envs')[1]; q=[v for v in L if v['key']==k3]
    ok('관리 제품과 VCF 이름 저장',s==200 and q[0]['grp']=='서울 VCF' and q[0]['mg']==[dict(k='ops',host='127.0.0.1',user='admin')],q); ok('관리 제품 지문 없으면 거부',rq('POST','/api/env',dict(g,name='b',mg=[dict(k='ops',host='h',user='u')]))[0]==400)
    ok('모르는 제품 거부',rq('POST','/api/env',dict(g,name='c',mg=[dict(k='zz',host='h',user='u',pin='1'*64)]))[0]==400); ok('SDDC Manager 접속 불가 안내','접속하지 못했습니다' in rq('POST','/api/discover',dict(host='127.0.0.1',user='a'))[1]['msg'])
    ok('결과 없으면 통합 보고서 거부',rq('POST','/api/sitereport',dict(customer='a',target='b',org='c',date='2026-12-21'))[0]==400)
    if len(sys.argv)>1:
        shutil.copy(sys.argv[1],'%s/d/%s.json'%(T,k)); s,r0,_=rq('GET','/api/result/'+k); ok('중요도 값',all(i['prio'] in('','P0','P1','P2') for i in r0['items'])); ok('결과',s==200 and r0['official']==(279 if r0['base']=='8.0' else 260) and len(r0['kisa'])==25)
        q=next(i for i in r0['items'] if i['status']=='ask')['id']; s,r1,_=rq('POST','/api/answer/'+k,dict(id=q,s='pass',note='<b>시험</b>')); ok('답변 반영',r1['open']==r0['open']-1)
        hv=next(i for i in r0['kisa'] if i['open'])['code']; s,r2,_=rq('POST','/api/answer/'+k,dict(id=hv,s='pass',note='확인')); ok('KISA 답변 반영',r2['kcnt']['pass']==r0['kcnt']['pass']+1 and r2['open']==r1['open']-1)
        ok('잘못된 답변 거부',rq('POST','/api/answer/'+k,dict(id='zzz',s='pass'))[0]==400)
        m=dict(customer='고객사',target='시험',org='작성',date='2026-12-21')
        for kd,sg in(('xlsx',b'PK'),('pdf',b'%PDF')): s,b,_=rq('POST','/api/report/'+k,dict(m,kind=kd),raw=True); ok('보고서 '+kd,s==200 and b[:len(sg)]==sg,b[:200]); open(os.path.join(os.environ.get('OUT',T),'smoke.'+kd),'wb').write(b)
        for lg in('en','ko'): s,b,_=rq('POST','/api/sitereport',dict(m,lang=lg),raw=True); ok('통합 보고서 '+lg,s==200 and b[:4]==b'%PDF',b[:200])
        ok('점검 이력',rq('GET','/api/history/'+k)[0]==200)
    ok('정적 파일',rq('GET','/static/app.css')[0]==200 and rq('GET','/oss')[0]==200); ok('정적 경로 탈출 거부',all(rq('GET',p)[0]==404 for p in('/static/../server.py','/static/%2e%2e/server.py','/static/fonts/../../server.py','/VERSION')))
    ok('감사 기록 조회',any('환경 저장' in x[2] for x in rq('GET','/api/audit')[1])); z=ck; ck=''; ok('로그인 없이 조회 거부',rq('POST','/api/discover',{})[0]==401 and rq('POST','/api/sitereport',{})[0]==401 and all(rq('GET',p)[0]==401 for p in('/api/audit','/api/history/'+k,'/api/result/'+k,'/api/job/'+k))); ck=z
    ok('삭제',rq('POST','/api/delete/'+k,{})[0]==200 and not [f for f in os.listdir(T+'/d') if f.startswith(k)])
    s,_,_=rq('POST','/api/password',dict(old=PW,pw=PW+'x')); ok('암호 변경 뒤 로그아웃',s==200 and rq('GET','/api/envs')[0]==401)
    ok('없는 아이디 거부',rq('POST','/api/login',{'id':'root','pw':PW+'x'})[0]==401 and rq('POST','/api/login',{'pw':PW+'x'})[0]==401); s,_,r=rq('POST','/api/login',{'id':'Admin','pw':PW+'x'}); ok('아이디와 암호로 로그인',s==200)
    w=[rq('POST','/api/login',{'id':'admin','pw':'bad'})[0] for _ in range(6)]; ok('5회 실패 잠금',w==[401]*5+[429],w)
    a=open(T+'/d/audit.log').read(); ok('감사 기록',all(x in a for x in('환경 저장','점검 시작','로그인 실패','암호 변경')))
finally: sv.terminate(); shutil.rmtree(T,ignore_errors=True)
print('PASS %d FAIL %d'%tuple(n)); sys.exit(n[1]>0)
