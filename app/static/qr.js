/* QR 코드 생성(ISO/IEC 18004) — 2단계 인증 등록 화면의 otpauth 주소를 휴대폰 인증 앱으로 스캔하게 한다.
   외부 라이브러리 · 네트워크 없이 이 파일 하나로 그린다(오프라인 어플라이언스). 바이트 모드, 오류 정정 M, 버전 1~20(바이트 최대 666자).
   LQR.matrix(text[, mask]) → 칸 배열(true = 검은 칸), LQR.svg(text, px) → SVG 요소. mask 를 주지 않으면 규격의 벌점이 가장 낮은 마스크를 고른다 */
(function(){
  // 버전별 오류 정정 M: [블록당 EC 코드워드, 그룹1 블록 수, 그룹1 데이터, 그룹2 블록 수, 그룹2 데이터]
  const ECM=[null,[10,1,16,0,0],[16,1,28,0,0],[26,1,44,0,0],[18,2,32,0,0],[24,2,43,0,0],[16,4,27,0,0],[18,4,31,0,0],[22,2,38,2,39],[22,3,36,2,37],[26,4,43,1,44],
    [30,1,50,4,51],[22,6,36,2,37],[22,8,37,1,38],[24,4,40,5,41],[24,5,41,5,42],[28,7,45,3,46],[28,10,46,1,47],[26,9,43,4,44],[26,3,44,11,45],[26,3,41,13,42]];
  const ALIGN=[null,[],[6,18],[6,22],[6,26],[6,30],[6,34],[6,22,38],[6,24,42],[6,26,46],[6,28,50],[6,30,54],[6,32,58],[6,34,62],[6,26,46,66],[6,26,48,70],[6,26,50,74],[6,30,54,78],[6,30,56,82],[6,30,58,86],[6,34,62,90]];
  // GF(256), 원시 다항식 0x11d
  const EXP=new Array(512),LOG=new Array(256);
  for(let i=0,x=1;i<255;i++){EXP[i]=x;LOG[x]=i;x<<=1;if(x&256)x^=0x11d}
  for(let i=255;i<512;i++)EXP[i]=EXP[i-255];
  const mul=(a,b)=>a&&b?EXP[LOG[a]+LOG[b]]:0;
  function rsGen(n){let g=[1];for(let i=0;i<n;i++){const r=new Array(g.length+1).fill(0);for(let j=0;j<g.length;j++){r[j]^=g[j];r[j+1]^=mul(g[j],EXP[i])}g=r}return g}
  function rsEc(data,n){const g=rsGen(n),r=data.concat(new Array(n).fill(0));for(let i=0;i<data.length;i++){const c=r[i];if(c)for(let j=0;j<g.length;j++)r[i+j]^=mul(g[j],c)}return r.slice(data.length)}
  const utf8=s=>Array.from(new TextEncoder().encode(s));
  const dataCap=v=>{const e=ECM[v];return e[1]*e[2]+e[3]*e[4]};
  function pickVersion(n){for(let v=1;v<=20;v++){const cc=v<10?8:16;if(4+cc+8*n<=8*dataCap(v))return v}throw Error('Too long for a QR code')}
  function codewords(bytes,v){
    const cc=v<10?8:16,cap=dataCap(v),bits=[];const put=(x,n)=>{for(let i=n-1;i>=0;i--)bits.push((x>>>i)&1)};
    put(4,4);put(bytes.length,cc);bytes.forEach(b=>put(b,8));
    const room=cap*8;put(0,Math.min(4,room-bits.length));while(bits.length%8)bits.push(0);
    const out=[];for(let i=0;i<bits.length;i+=8)out.push(parseInt(bits.slice(i,i+8).join(''),2));
    for(let p=0;out.length<cap;p++)out.push(p%2?0x11:0xEC);
    const e=ECM[v],blocks=[];let k=0;
    for(let g=0;g<2;g++)for(let b=0;b<e[1+g*2];b++){const d=out.slice(k,k+e[2+g*2]);k+=d.length;blocks.push({d,c:rsEc(d,e[0])})}
    const res=[],mx=Math.max(...blocks.map(b=>b.d.length));
    for(let i=0;i<mx;i++)blocks.forEach(b=>{if(i<b.d.length)res.push(b.d[i])});
    for(let i=0;i<e[0];i++)blocks.forEach(b=>res.push(b.c[i]));
    return res}
  function bch(val,poly,deg){let v=val<<deg;const top=n=>31-Math.clz32(n);while(v&&top(v)>=deg)v^=poly<<(top(v)-deg);return (val<<deg)|v}
  const MASKS=[(r,c)=>(r+c)%2==0,(r,c)=>r%2==0,(r,c)=>c%3==0,(r,c)=>(r+c)%3==0,(r,c)=>(Math.floor(r/2)+Math.floor(c/3))%2==0,(r,c)=>(r*c)%2+(r*c)%3==0,(r,c)=>((r*c)%2+(r*c)%3)%2==0,(r,c)=>((r+c)%2+(r*c)%3)%2==0];
  function build(v,cw,mask){
    const N=17+4*v,M=[...Array(N)].map(()=>new Array(N).fill(null)),F=[...Array(N)].map(()=>new Array(N).fill(false));
    const set=(r,c,b)=>{M[r][c]=b;F[r][c]=true};
    const finder=(r,c)=>{for(let i=-1;i<=7;i++)for(let j=-1;j<=7;j++){const y=r+i,x=c+j;if(y<0||x<0||y>=N||x>=N)continue;const on=i>=0&&i<=6&&j>=0&&j<=6&&(i==0||i==6||j==0||j==6||(i>=2&&i<=4&&j>=2&&j<=4));set(y,x,on)}};
    finder(0,0);finder(0,N-7);finder(N-7,0);
    for(let i=8;i<N-8;i++){set(6,i,i%2==0);set(i,6,i%2==0)}
    const A=ALIGN[v],L=A[A.length-1];for(const r of A)for(const c of A){if((r==6&&c==6)||(r==6&&c==L)||(r==L&&c==6))continue;      // 세 모서리의 찾기 패턴과 겹치는 자리만 건너뛴다(타이밍 줄 위 자리는 그린다)
    for(let i=-2;i<=2;i++)for(let j=-2;j<=2;j++)set(r+i,c+j,Math.max(Math.abs(i),Math.abs(j))!=1)}
    set(N-8,8,true);      // 어두운 칸
    // 형식 · 버전 정보 자리 예약
    for(let i=0;i<9;i++){if(!F[8][i])set(8,i,false);if(!F[i][8])set(i,8,false)}
    for(let i=0;i<8;i++){if(!F[8][N-1-i])set(8,N-1-i,false);if(!F[N-1-i][8])set(N-1-i,8,false)}
    if(v>=7)for(let i=0;i<6;i++)for(let j=0;j<3;j++){set(i,N-11+j,false);set(N-11+j,i,false)}
    // 데이터 배치(오른쪽 아래부터 두 칸 폭으로 지그재그)
    const bits=[];cw.forEach(b=>{for(let i=7;i>=0;i--)bits.push((b>>i)&1)});let k=0,up=true;
    for(let c=N-1;c>0;c-=2){if(c==6)c--;for(let t=0;t<N;t++){const r=up?N-1-t:t;for(let d=0;d<2;d++){const x=c-d;if(F[r][x])continue;const b=k<bits.length?bits[k++]:0;M[r][x]=!!(b^(MASKS[mask](r,x)?1:0))}}up=!up}
    // 형식 정보: 오류 정정 M(00) + 마스크, BCH(15,5), 0x5412
    const fmt=bch((0<<3)|mask,0x537,10)^0x5412;
    const fb=i=>!!((fmt>>i)&1);
    for(let i=0;i<6;i++)M[i][8]=fb(i);
    M[7][8]=fb(6);M[8][8]=fb(7);M[8][7]=fb(8);
    for(let i=9;i<15;i++)M[8][14-i]=fb(i);
    for(let i=0;i<8;i++)M[8][N-1-i]=fb(i);
    for(let i=8;i<15;i++)M[N-15+i][8]=fb(i);
    if(v>=7){const vi=bch(v,0x1f25,12);for(let i=0;i<18;i++){const b=!!((vi>>i)&1),a=Math.floor(i/3),c=i%3+N-11;M[a][c]=b;M[c][a]=b}}
    return M}
  function penalty(M){
    const N=M.length;let p=0;
    for(let pass=0;pass<2;pass++)for(let r=0;r<N;r++){let run=1;for(let c=1;c<N;c++){const a=pass?M[c][r]:M[r][c],b=pass?M[c-1][r]:M[r][c-1];if(a===b){run++;if(run==5)p+=3;else if(run>5)p++}else run=1}}
    for(let r=0;r<N-1;r++)for(let c=0;c<N-1;c++){const x=M[r][c];if(x===M[r][c+1]&&x===M[r+1][c]&&x===M[r+1][c+1])p+=3}
    const pat=[true,false,true,true,true,false,true,false,false,false,false],rev=pat.slice().reverse();
    for(let r=0;r<N;r++)for(let c=0;c<=N-11;c++){let h1=true,h2=true,v1=true,v2=true;for(let k=0;k<11;k++){if(M[r][c+k]!==pat[k])h1=false;if(M[r][c+k]!==rev[k])h2=false;if(M[c+k][r]!==pat[k])v1=false;if(M[c+k][r]!==rev[k])v2=false}p+=40*(h1+h2+v1+v2)}
    let dark=0;M.forEach(row=>row.forEach(x=>{if(x)dark++}));p+=10*Math.floor(Math.abs(dark*20/(N*N)-10));
    return p}
  function matrix(text,mask){
    const bytes=utf8(text),v=pickVersion(bytes.length),cw=codewords(bytes,v);
    if(mask!=null)return build(v,cw,mask);
    let best=null,bp=Infinity;for(let m=0;m<8;m++){const M=build(v,cw,m),p=penalty(M);if(p<bp){bp=p;best=M}}return best}
  function svg(text,px){
    const M=matrix(text),N=M.length,q=4,S=N+2*q,ns='http://www.w3.org/2000/svg',el=document.createElementNS(ns,'svg');
    el.setAttribute('viewBox','0 0 '+S+' '+S);el.setAttribute('width',px||220);el.setAttribute('height',px||220);el.setAttribute('shape-rendering','crispEdges');el.setAttribute('role','img');
    let d='';for(let r=0;r<N;r++)for(let c=0;c<N;c++)if(M[r][c])d+='M'+(c+q)+' '+(r+q)+'h1v1h-1z';
    const bg=document.createElementNS(ns,'rect');bg.setAttribute('width',S);bg.setAttribute('height',S);bg.setAttribute('fill','#fff');
    const pa=document.createElementNS(ns,'path');pa.setAttribute('d',d);pa.setAttribute('fill','#000');el.append(bg,pa);return el}
  const api={matrix,svg};
  if(typeof window!=='undefined')window.LQR=api;
  if(typeof module!=='undefined')module.exports=api;
})();
