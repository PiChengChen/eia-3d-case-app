import fs from 'fs'; // 執行：node tests/sim.test.mjs（直接從 viewer/index.html 取出計算核心）
const html=fs.readFileSync(new URL('../viewer/index.html',import.meta.url),'utf8');
const SIM=new Function(html.slice(html.indexOf('/*SIM-BEGIN'),html.indexOf('/*SIM-END*/'))+';return SIM')();
const ok=(n,c,x='')=>{console.log(c?'PASS':'FAIL',n,x);if(!c)process.exitCode=1};
// 1 質量守恆：單點源煙流在垂直面積分通量 = Q
for(const st of ['AB','C','D','EF']){const M={dir:270,u:3,st,zi:1000},R=SIM.rise(3,st),x=1500;const [sy,sz0]=SIM.sig(st,x);const b=R.at(x)/3.5,sz=Math.hypot(sz0,b),syy=Math.hypot(sy,b),he=R.hs+R.at(x);
 // 由地面濃度反推：cross-wind integral at ground = Q V/(sqrt(2pi) u sz)
 const f=SIM.plume([{e:0,n:0,q:1}],M);let I=0;for(let y=-3000;y<=3000;y+=5)I+=f(x,y)*5/1e6;const th=SIM.vert(he,sz,1000,st)/(Math.sqrt(2*Math.PI)*R.us*sz);ok('crosswind '+st,Math.abs(I/th-1)<.002,`Δh=${R.dh.toFixed(1)} he=${he.toFixed(0)}`)}
ok('Fb',Math.abs(SIM.rise(3,'D').F-5.08)<.02,SIM.rise(3,'D').F.toFixed(2));
ok('混合均勻極限',Math.abs(SIM.vert(50,1590,1000,'D')/(Math.sqrt(2*Math.PI)*1.59)-1)<.01);
ok('ARM2',SIM.arm2(50)===.9&&Math.abs(SIM.arm2(200)-0.7)<.15&&SIM.arm2(800)>=.5,[100,200,300,500].map(x=>SIM.arm2(x).toFixed(2)).join());
// 2 噪音：無限直線 15 m =0 dB, 每倍距離 3 / 4.5 dB
for(const al of [0,.5]){const P=SIM.noisePts([[-20000,0,20000,0,1]],1,5);const L=d=>10*Math.log10(P.reduce((a,p)=>a+SIM.unitE(p,0,d,al,0),0));ok('line α='+al,Math.abs(L(15))<.1&&Math.abs(L(100)-L(200)-3.01*(1+al))<.05,[15,30,100,200].map(d=>L(d).toFixed(2)).join())}
// 3 振動對報告值
for(const [n,Q1,Q2,inc] of [['南星鳳鳴',337,162,6.4],['鳳北路口',1641,100,6.9],['中林路口',613,261,5.8]]){const v=SIM.vibLL(SIM.qstar(Q1,Q2+2107/2))-SIM.vibLL(SIM.qstar(Q1,Q2));console.log('振動增量',n,v.toFixed(2),'書件',inc)}
// 4 溫排水：守恆（無衰減、K 小、未達邊界）、對照解析
{const N=121,w=new Uint8Array(N*N).fill(1);const t0=Date.now();const r=SIM.thermal({N,dx:60,water:w,src:[60*N+60],U0:.05,K:5,lam:0,cycles:1});const S=r.out.at(-1).reduce((a,b)=>a+b,0)*3600;ok('熱量守恆',Math.abs(S/(12.42*3600)-1)<.01,(S/(12.42*3600)).toFixed(4)+' '+(Date.now()-t0)+'ms steps'+r.steps);ok('非負',Math.min(...r.out.at(-1))>-1e-9)
 const w2=new Uint8Array(N*N).fill(1);for(let j=30;j<60;j++)for(let i=20;i<70;i++)w2[j*N+i]=0;const t1=Date.now();const r2=SIM.thermal({N,dx:60,water:w2,src:[61*N+60],U0:.27,K:5,lam:2e-6});console.log('障礙 um',r2.um.toFixed(2),Date.now()-t1,'ms',r2.steps, 'max',Math.max(...r2.out[0]).toFixed(4));ok('有限',r2.out.every(a=>a.every(Number.isFinite)))}
