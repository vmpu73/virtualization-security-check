"""합성 대규모: 호스트 200, VM 5000. 판정 · 보고서 시간과 크기"""
import copy,json,os,sys,time,gzip
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../app',H+'/../vendor']
import rules,report
d=json.load(open(sys.argv[1])); h0=d['hosts']; v0=[v for v in d['vms'] if not v['name'].startswith('vCLS')]
d['hosts']=[dict(copy.copy(h0[i%len(h0)]),name='esx%03d.example.local'%i) for i in range(200)]; d['vms']=[dict(copy.copy(v0[i%len(v0)]),name='vm-%05d'%i) for i in range(5000)]
t=time.time(); r=rules.evaluate(d); print('판정 %.1f초'%(time.time()-t)); b=json.dumps(r,ensure_ascii=False).encode(); print('응답 %.1f MB, 압축 %.1f MB'%(len(b)/1e6,len(gzip.compress(b,4))/1e6))
m=dict(customer='고객사',target='시험',org='작성',date='2026-12-21')
for k in('xlsx','pdf'): t=time.time(); x=getattr(report,k)(r,m); print(k,'%.1f초 %.1f MB'%(time.time()-t,len(x)/1e6))
print('대상 행',sum(len(i['rows']) for i in r['items'])+sum(len(i['rows']) for i in r['kisa']))
