"""案件資料小工具：座標、OSM 地名與道路、交叉路口路段。"""
import json,math,sys,os,shutil,re
sys.path.insert(0,'/home/claude/eia/build'); import osm
from pyproj import Transformer
class Case:
    def __init__(s,id):
        s.id=id; s.d=f'/home/claude/eia/build/{id}'; s.xf,s.N,s.W,s.P=osm.load(s.d); f=osm.conv(s.xf,3826); s.tw=lambda x,y:[round(v,1) for v in f(x,y)]; s.roads=json.load(open(s.d+'/roads.json'))
    def ll(s,la,lo): return [round((lo-s.xf['lon0'])*s.xf['kx'],1),round((la-s.xf['lat0'])*s.xf['ky'],1)]
    def find(s,pat):
        o={}
        for t,p,i in s.P:
            if re.search(pat,t['name']): o.setdefault(t['name'],[]).append([round(v,1) for v in p])
        for t,ns in s.W.values():
            if t.get('name') and re.search(pat,t['name']):
                q=[s.N[n] for n in ns if n in s.N]
                if q: o.setdefault(t['name']+('~' if t.get('highway') or t.get('waterway') else ''),[]).append([round(sum(a[0] for a in q)/len(q),1),round(sum(a[1] for a in q)/len(q),1)])
        return o
    def seg(s,pat): # 名稱或路線編號符合的道路折線
        return [r['p'] for r in s.roads if any(r.get(k) and re.search(pat,r[k]) for k in('n','r')) and 'link' not in r['c']]
    def cross(s,a,b,nr=None,R=700):  # 兩路交點（nr＝預期位置）
        A,B=s.seg(a),s.seg(b); best=(1e9,None)
        for p in A:
            for q in p:
                if nr and math.dist(q,nr)>R: continue
                for r in B:
                    for t in r:
                        d=math.hypot(q[0]-t[0],q[1]-t[1])+(math.dist(q,nr)*.03 if nr else 0)
                        if d<best[0]: best=(d,q)
        return best
    def leg(s,c,pat,hd,L=350):
        for k in(0,25,-25,50,-50,75,-75):
            r=s._leg(c,pat,hd+k,L)
            if r and sum(math.dist(r[i],r[i-1]) for i in range(1,len(r)))>L*.4: return r
        return None
    def _leg(s,c,pat,hd,L=350):  # 從 c 沿道路往方位 hd（度，北=0）走 L 公尺
        segs=s.seg(pat); ux,uy=math.sin(math.radians(hd)),math.cos(math.radians(hd)); cur=list(c); out=[cur]; tot=0; used=set()
        for _ in range(60):
            best=None
            for i,p in enumerate(segs):
                if i in used: continue
                for j,q in enumerate(p):
                    d=math.hypot(q[0]-cur[0],q[1]-cur[1])
                    if d>(60 if not used else 14): continue
                    for st in(1,-1):
                        k=j+st
                        if not 0<=k<len(p): continue
                        k2=min(max(j+st*4,0),len(p)-1); v=(p[k2][0]-q[0],p[k2][1]-q[1]); l=math.hypot(*v) or 1; a=(v[0]*ux+v[1]*uy)/l
                        if a<.35: continue
                        sc=a-d/80
                        if best is None or sc>best[0]: best=(sc,i,j,st)
            if not best: break
            _,i,j,st=best; used.add(i); p=segs[i]; k=j if out[-1]!=p[j] else j+st
            while 0<=k<len(p) and tot<L:
                q=p[k]; tot+=math.hypot(q[0]-out[-1][0],q[1]-out[-1][1]); out.append(q); k+=st
            cur=out[-1]
            if len(out)>2: v=(out[-1][0]-out[-2][0],out[-1][1]-out[-2][1]); l=math.hypot(*v) or 1; ux,uy=v[0]/l,v[1]/l
            if tot>=L: break
        return out if len(out)>1 else None
def simp(p,t=1.5):
    if len(p)<3: return p
    a,b=p[0],p[-1]; dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy) or 1; m=0;k=0
    for i in range(1,len(p)-1):
        d=abs((p[i][0]-a[0])*dy-(p[i][1]-a[1])*dx)/l if l>1 else math.hypot(p[i][0]-a[0],p[i][1]-a[1])
        if d>m: m,k=d,i
    return simp(p[:k+1],t)[:-1]+simp(p[k:],t) if m>t else [a,b]
def area(p): return abs(sum(p[i][0]*p[i-1][1]-p[i-1][0]*p[i][1] for i in range(len(p))))/2
def save(c,case,files=('osm.jpg','sat.jpg','mask.png','hist1993.jpg','dem.json','roads.json','buildings.json')):
    a=f'/home/claude/eia/app/cases/{c.id}'; os.makedirs(a,exist_ok=True); fs={}
    for f,k in zip(files,('osm','sat','mask',None,'dem','roads','bldg')):
        if os.path.exists(f'{c.d}/{f}'):
            shutil.copy(f'{c.d}/{f}',a); 
            if k: fs[k]=f
    if case.get('eras')==[] and os.path.exists(a+'/hist1993.jpg'): os.remove(a+'/hist1993.jpg')
    case.update(engine='g',id=c.id,xf=c.xf,files=fs); json.dump(case,open(a+'/case.json','w'),ensure_ascii=False,separators=(',',':'))
    L=json.load(open('/home/claude/eia/app/cases.json'))
    for x in L:
        if x['id']==c.id: x['ready']=True; x.pop('page',None)
    json.dump(L,open('/home/claude/eia/app/cases.json','w'),ensure_ascii=False,indent=1); print('saved',c.id,os.path.getsize(a+'/case.json')//1024,'KB')
def pxmap(ctrl): # [(px,py,e,n)...] 最小平方仿射，回報殘差
    import numpy as np
    A=np.array([[x,y,1] for x,y,_,_ in ctrl],float); B=np.array([[e,n] for _,_,e,n in ctrl],float); M,_,_,_=np.linalg.lstsq(A,B,rcond=None); r=np.hypot(*(A@M-B).T); print('控制點殘差 m',r.round(1)); return lambda x,y:[round(float(v),1) for v in np.array([x,y,1])@M]

def near(p,q): return min(math.dist(a,q) for a in p)
def chain(segs,tol=15):
    """把零散路段接成一條線（從最長的一段往兩端延伸）"""
    S=[list(p) for p in segs]; S.sort(key=lambda p:-sum(math.dist(p[i],p[i-1]) for i in range(1,len(p)))); o=S.pop(0); go=True
    while go:
        go=False
        for p in S:
            for q in (p,p[::-1]):
                def ang(a,b,c,d):
                    v=(b[0]-a[0],b[1]-a[1]);w=(d[0]-c[0],d[1]-c[1]); return (v[0]*w[0]+v[1]*w[1])/((math.hypot(*v)*math.hypot(*w)) or 1)
                if math.dist(o[-1],q[0])<tol and ang(o[-2],o[-1],q[0],q[1])>.3: o+=q[1:]; go=True; break
                if math.dist(o[0],q[-1])<tol and ang(q[-2],q[-1],o[0],o[1])>.3: o=q[:-1]+o; go=True; break
            if go: S.remove(p); break
    return o
def plen(p): return sum(math.dist(p[i][:2],p[i-1][:2]) for i in range(1,len(p)))
def met(id,g,n,u,cols,rows,src,**k):
    """rows: (名稱,位置,[值...],標準或None)"""
    return dict(id=id,g=g,n=n,u=u,cols=cols,pts=[dict(n=r[0],p=r[1],v=r[2],**({'std':r[3]} if len(r)>3 and r[3] is not None else {})) for r in rows],src=src,**k)
def sim2(a,b,A,B):
    """兩點相似轉換（圖 y 向下）：圖點 a,b → 地面 A,B"""
    z=complex(b[0]-a[0],-(b[1]-a[1])); Z=complex(B[0]-A[0],B[1]-A[1]); k=Z/z
    def f(x,y): w=complex(x-a[0],-(y-a[1]))*k; return [round(A[0]+w.real,1),round(A[1]+w.imag,1)]
    f.scale=abs(k); f.rot=math.degrees(math.atan2(k.imag,k.real)); return f
def rot(c,w,d,deg):
    r=math.radians(deg); return [[round(c[0]+x*math.cos(r)-y*math.sin(r),1),round(c[1]+x*math.sin(r)+y*math.cos(r),1)] for x,y in((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
NOW,CON,OP=['now'],['con'],['op']
ERA=[dict(n='民國 82 年',f='hist1993.jpg',t='民國 82 年經建版地形圖。')]
P3=[['pre','施工前'],['con','施工'],['op','營運']]
def hzf(c):
    d=json.load(open(c.d+'/dem.json')); x=c.xf
    def f(e,n):
        i=min(max((e-x['mapE0'])/(x['mapE1']-x['mapE0'])*(d['w']-1),0),d['w']-1.001); j=min(max((x['mapN0']-n)/(x['mapN0']-x['mapN1'])*(d['h']-1),0),d['h']-1.001); a=int(i);b=int(j);u=i-a;v=j-b;D=d['d'];W=d['w']
        return ((D[b*W+a]*(1-u)+D[b*W+a+1]*u)*(1-v)+(D[(b+1)*W+a]*(1-u)+D[(b+1)*W+a+1]*u)*v)/10
    return f
def dropb(c,p,r):
    f=c.d+'/buildings.json'; B=json.load(open(f)); B=[b for b in B if min(math.dist(q,p) for q in b['p'])>r]; json.dump(B,open(f,'w'),separators=(',',':'))
def flat(c,poly,y,first=True):
    """把多邊形內的地形整平到 y（給配置平台用）"""
    import cv2,numpy as np
    o=c.d+'/dem0.json'
    if not os.path.exists(o): shutil.copy(c.d+'/dem.json',o)
    d=json.load(open(o if first else c.d+'/dem.json')); x=c.xf; a=np.array(d['d'],float).reshape(d['h'],d['w']); m=np.zeros(a.shape,'uint8'); P=np.array([[(e-x['mapE0'])/(x['mapE1']-x['mapE0'])*(d['w']-1),(x['mapN0']-n)/(x['mapN0']-x['mapN1'])*(d['h']-1)] for e,n in poly]); cv2.fillPoly(m,[np.round(P).astype('int32')],1); a[m>0]=y*10; json.dump(dict(w=d['w'],h=d['h'],d=[int(v) for v in a.ravel()]),open(c.d+'/dem.json','w'),separators=(',',':'))
def route(c,wps,allow=None,pen={'service':3,'residential':1.6,'unclassified':1.2}):
    """沿 OSM 道路經過各控制點的最短路徑"""
    import heapq
    G={}; k=lambda p:(p[0],p[1])
    for r in c.roads:
        if 'link' in r['c'] or r['c']=='motorway' or (allow and not allow(r)): continue
        for a,b in zip(r['p'],r['p'][1:]):
            d=math.dist(a,b)*pen.get(r['c'],1); G.setdefault(k(a),{})[k(b)]=d; G.setdefault(k(b),{})[k(a)]=d
    near_=lambda q:min(G,key=lambda n:math.dist(n,q)); out=[]
    ns=[near_(w) for w in wps]; print('控制點離路 m',[round(math.dist(a,b)) for a,b in zip(ns,wps)])
    for s,t in zip(ns,ns[1:]):
        D={s:0};P={};H=[(0,s)]
        while H:
            d,u=heapq.heappop(H)
            if u==t: break
            if d>D[u]: continue
            for v,w in G[u].items():
                if d+w<D.get(v,1e18): D[v]=d+w; P[v]=u; heapq.heappush(H,(d+w,v))
        if t not in D: print('不通',s,t); continue
        r=[t]
        while r[-1]!=s: r.append(P[r[-1]])
        r=[list(q) for q in r[::-1]]; out+= r if not out else r[1:]
    return out
