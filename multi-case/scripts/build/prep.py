"""每案底圖包：xf、OSM 地圖、正射影像、水域遮罩、民國82年圖、DEM、道路、建物。用法 prep(id, E0,N0,E1,N1, z, dem=格距或0)（TWD97）"""
import json,os,math,urllib.request,time,sys
import numpy as np, cv2
from PIL import Image,ImageEnhance
sys.path.insert(0,'/home/claude/eia/build'); import tiles,osm
from pyproj import Transformer
T=Transformer.from_crs(3826,4326,always_xy=True); UA=tiles.UA
def bright(im,g=.78): return ImageEnhance.Contrast(ImageEnhance.Color(im.point([min(255,int(255*(i/255)**g)) for i in range(256)]*3)).enhance(1.3)).enhance(1.06)
def osmxml(d,b,k=0):
    f=f'{d}/osm_xml/{b[0]:.4f}_{b[1]:.4f}_{b[2]:.4f}_{b[3]:.4f}.xml'
    if os.path.exists(f): return
    for i in range(4):
        try:
            r=urllib.request.urlopen(urllib.request.Request('https://api.openstreetmap.org/api/0.6/map?bbox=%.5f,%.5f,%.5f,%.5f'%b,headers=UA),timeout=90).read(); open(f,'wb').write(r); return
        except Exception as e:
            c=getattr(e,'code',0)
            if c==400:
                x=(b[0]+b[2])/2;y=(b[1]+b[3])/2
                for q in [(b[0],b[1],x,y),(x,b[1],b[2],y),(b[0],y,x,b[3]),(x,y,b[2],b[3])]: osmxml(d,q,k+1)
                return
            time.sleep(4*(i+1))
    print('OSM FAIL',b)
def prep(id,E0,N0,E1,N1,z,dem=0,mask=True,hist=True,maxpx=4096,minarea=300):
    d=f'/home/claude/eia/build/{id}'; os.makedirs(d+'/osm_xml',exist_ok=True)
    lo0,la0=T.transform((E0+E1)/2,(N0+N1)/2); ky=110574+1.2*(la0-23); kx=111320*math.cos(math.radians(la0))
    c=[T.transform(x,y) for x,y in((E0,N0),(E1,N0),(E0,N1),(E1,N1))]
    w=min(q[0] for q in c);e=max(q[0] for q in c);s=min(q[1] for q in c);n=max(q[1] for q in c)
    xf=dict(lat0=la0,lon0=lo0,kx=kx,ky=ky,mapE0=round((w-lo0)*kx),mapE1=round((e-lo0)*kx),mapN0=round((n-la0)*ky),mapN1=round((s-la0)*ky)); json.dump(xf,open(d+'/xf.json','w'))
    def fit(im):
        k=maxpx/max(im.size); return im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS) if k<1 else im
    m=tiles.mosaic('osm',xf,z); fit(m).save(d+'/osm.jpg',quality=80); fit(bright(tiles.mosaic('sat',xf,z))).save(d+'/sat.jpg',quality=76)
    if hist: fit(tiles.mosaic('h1993',xf,min(z,15))).save(d+'/hist1993.jpg',quality=66)
    if mask:
        a=np.asarray(m).astype(int); w0=((abs(a-np.array([170,211,223])).sum(2))<26).astype('uint8'); w0=cv2.morphologyEx(w0,cv2.MORPH_CLOSE,np.ones((13,13),'uint8')); w0=cv2.morphologyEx(w0,cv2.MORPH_OPEN,np.ones((3,3),'uint8'))
        k,l,st,_=cv2.connectedComponentsWithStats(w0); mp=(xf['mapE1']-xf['mapE0'])/m.width; keep=[i for i in range(1,k) if st[i,4]*mp*mp>minarea]; q=np.isin(l,keep).astype('uint8')*255
        q=cv2.GaussianBlur(q,(5,5),0); r=min(1,2048/max(q.shape)); cv2.imwrite(d+'/mask.png',cv2.resize(q,None,fx=r,fy=r,interpolation=cv2.INTER_AREA))
    if dem:
        t=np.asarray(tiles.mosaic('dem',xf,14)).astype(float); h=t[...,0]*256+t[...,1]+t[...,2]/256-32768
        gw=round((xf['mapE1']-xf['mapE0'])/dem)+1; gh=round((xf['mapN0']-xf['mapN1'])/dem)+1; h=cv2.GaussianBlur(h.astype('float32'),(3,3),0); h=cv2.resize(h,(gw,gh),interpolation=cv2.INTER_AREA)
        json.dump(dict(w=gw,h=gh,d=[int(round(v*10)) for v in h.ravel()]),open(d+'/dem.json','w'),separators=(',',':')); print('dem',gw,gh,h.min(),h.max())
    nx=max(1,math.ceil((e-w)/.03)); ny=max(1,math.ceil((n-s)/.03))
    for i in range(nx):
        for j in range(ny): osmxml(d,(w+(e-w)*i/nx,s+(n-s)*j/ny,w+(e-w)*(i+1)/nx,s+(n-s)*(j+1)/ny))
    xf,N,W,P=osm.load(d); R=[];Bd=[]
    def clip(p): return any(xf['mapE0']<x<xf['mapE1'] and xf['mapN1']<y<xf['mapN0'] for x,y in p)
    def ins(q): return xf['mapE0']<=q[0]<=xf['mapE1'] and xf['mapN1']<=q[1]<=xf['mapN0']
    KEEP={'motorway','motorway_link','trunk','trunk_link','primary','primary_link','secondary','secondary_link','tertiary','tertiary_link','unclassified','residential','service'}
    for t,ns in W.values():
        p=[N[q] for q in ns if q in N]
        if len(p)<2 or not clip(p): continue
        if t.get('highway') in KEEP:
            run=[]
            for q in p:
                if ins(q): run.append([round(q[0],1),round(q[1],1)])
                else:
                    if len(run)>1: R.append(dict(c=t['highway'],n=t.get('name'),r=t.get('ref'),p=run)); 
                    run=[]
            if len(run)>1: R.append(dict(c=t['highway'],n=t.get('name'),r=t.get('ref'),p=run))
        elif t.get('building') and len(p)>3 and all(ins(q) for q in p):
            try: hh=float(t.get('height','').split()[0])
            except Exception: hh=None
            lv=t.get('building:levels'); 
            try: hh=hh or float(lv)*3.3
            except Exception: pass
            A=abs(sum(p[i][0]*p[i-1][1]-p[i-1][0]*p[i][1] for i in range(len(p))))/2
            if A<25: continue
            hh=hh or {'industrial':9,'warehouse':9,'apartments':22,'school':13,'hospital':25}.get(t['building'],7 if A<250 else 10); Bd.append(dict(p=[[round(a,1),round(b,1)] for a,b in p[:-1]],h=round(hh,1),A=A))
    Bd.sort(key=lambda b:-b['A']); Bd=Bd[:9000]; [b.pop('A') for b in Bd]
    json.dump(R,open(d+'/roads.json','w'),ensure_ascii=False,separators=(',',':')); json.dump(Bd,open(d+'/buildings.json','w'),separators=(',',':'))
    print(id,xf,'roads',len(R),'bldg',len(Bd),{f:os.path.getsize(f'{d}/{f}')//1024 for f in os.listdir(d) if os.path.isfile(f'{d}/{f}')})
