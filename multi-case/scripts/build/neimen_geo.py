from kit import *; import cv2,numpy as np
c=Case('1050171X'); site=[[c.N[n][0],c.N[n][1]] for t,ns in c.W.values() if t.get('name')=='內門觀光休閒園區' for n in ns]; print('OSM 面積',round(area(site)),'書件 114738',len(site))
im=cv2.imread('/tmp/n2c.png'); im=im[:,:730].astype(int)   # 去掉圖例
def msk(bgr,t=60): return (np.abs(im-np.array(bgr)).sum(2)<t).astype('uint8')
gr=msk((0,255,170),190); mg=msk((255,0,255),130); cy=msk((255,255,0),110)
allm=cv2.morphologyEx(((gr|mg|cy)*255).astype('uint8'),cv2.MORPH_CLOSE,np.ones((7,7),'uint8'))
def cont(m,eps,mn): 
    cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); return [cv2.approxPolyDP(q,eps,True)[:,0].astype(float) for q in cs if cv2.contourArea(q)>mn]
out=max(cont(allm,1.2,3000),key=lambda q:cv2.contourArea(q.astype('float32')))
# 比例 160 m = 232 px（圖內比例尺 1660→1892）→ 起始；再對 OSM 做 ICP
S=np.array(site); A=np.stack([out[:,0],-out[:,1]],1); k=math.sqrt(area(site)/area(out.tolist()))
B=(A-A.mean(0))*k+S.mean(0)
def dens(p,s=4):
    r=[]; p=np.vstack([p,p[:1]])
    for a,b in zip(p[:-1],p[1:]): n=max(1,int(np.hypot(*(b-a))/s)); r+= [a+(b-a)*i/n for i in range(n)]
    return np.array(r)
Sd=dens(S); src=dens(A); T=np.array([[k,0,0],[0,k,0]],float); T[:,2]=S.mean(0)-A.mean(0)*k
for it in range(80):
    q=src@T[:,:2].T+T[:,2]; d=((q[:,None]-Sd[None])**2).sum(2); j=d.argmin(1); r=np.sqrt(d.min(1)); w=r<max(8,np.percentile(r,85))
    x,y=src[w],Sd[j[w]]; n=w.sum(); M=np.zeros((2*n,4)); M[0::2]=np.c_[x[:,0],-x[:,1],np.ones(n),np.zeros(n)]; M[1::2]=np.c_[x[:,1],x[:,0],np.zeros(n),np.ones(n)]; p=np.linalg.lstsq(M,y.ravel(),rcond=None)[0]; T=np.array([[p[0],-p[1],p[2]],[p[1],p[0],p[3]]])
print('對位殘差 中位數/90% m',np.median(r).round(1),np.percentile(r,90).round(1),'比例 m/px',np.hypot(p[0],p[1]).round(4),'圖比例尺',160/232*1.0,'旋轉',math.degrees(math.atan2(p[1],p[0])))
f=lambda q:[[round(float(v),1) for v in (T[:,:2]@np.array([a,-b])+T[:,2])] for a,b in q]
G=dict(site=f(out),rec=[f(q) for q in cont(cv2.morphologyEx(mg*255,cv2.MORPH_CLOSE,np.ones((3,3),'uint8')),1.0,60)],wat=[f(q) for q in cont(cv2.morphologyEx(cy*255,cv2.MORPH_CLOSE,np.ones((3,3),'uint8')),1.0,60)])
print({k:[round(area(q)) for q in (v if k!='site' else [v])] for k,v in G.items()}); json.dump(G,open(c.d+'/zones.json','w'))
print([ (round(sum(p[0] for p in q)/len(q)),round(sum(p[1] for p in q)/len(q))) for q in G['rec']],[ (round(sum(p[0] for p in q)/len(q)),round(sum(p[1] for p in q)/len(q))) for q in G['wat']])
from PIL import Image,ImageDraw
s=Image.open(c.d+'/sat.jpg'); x=c.xf; F=s.width/(x['mapE1']-x['mapE0']); D=ImageDraw.Draw(s); P=lambda q:[((a-x['mapE0'])*F,(x['mapN0']-b)*F) for a,b in q+[q[0]]]
D.line(P(G['site']),fill='red',width=2); [D.line(P(q),fill='magenta',width=2) for q in G['rec']]; [D.line(P(q),fill='cyan',width=2) for q in G['wat']]; D.line(P(site),fill='yellow',width=1)
b=(-150,-1250,650,-450); s.crop(tuple(map(int,((b[0]-x['mapE0'])*F,(x['mapN0']-b[3])*F,(b[2]-x['mapE0'])*F,(x['mapN0']-b[1])*F)))).resize((1100,1100)).save('/tmp/ns.png')
