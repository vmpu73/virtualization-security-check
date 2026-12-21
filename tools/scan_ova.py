"""OVA 디스크 전체(지운 영역 포함)에서 빌드 흔적을 찾는다. 사용: python tools/scan_ova.py 파일.ova '정규식'. 찾은 것이 있으면 1로 끝난다."""
import struct,zlib,re,sys,collections,tarfile
t=tarfile.open(sys.argv[1]); f=t.extractfile(next(m for m in t if m.name.endswith('.vmdk'))); h=f.read(512); assert h[:4]==b'KDMV'
ov=struct.unpack('<Q',h[64:72])[0]; f.seek(ov*512)
P=re.compile(sys.argv[2].encode(),re.I)
c=collections.Counter(); ex={}; n=tot=0; tail=b''; last=None
while True:
    m=f.read(512)
    if len(m)<512: break
    lba,sz=struct.unpack('<QI',m[:12])
    if sz==0:
        y=struct.unpack('<I',m[12:16])[0]
        if y==0: break
        f.seek(lba*512,1); continue
    b=m[12:]+(f.read(((sz+12+511)//512-1)*512) if sz+12>512 else b''); d=zlib.decompress(b[:sz]); n+=1; tot+=len(d)
    if last is None or lba!=last: tail=b''
    x=tail+d
    for q in P.finditer(x):
        k=q[0][:40]; c[k]+=1; ex.setdefault(k,[]); 
        if len(ex[k])<3: ex[k].append((lba,x[max(0,q.start()-60):q.end()+50]))
    tail=d[-80:]; last=lba+len(d)//512
print('grains',n,'bytes',tot)
for k,v in c.most_common(): print(v,k); [print('   ',e) for e in ex[k]]
sys.exit(1 if c else 0)
