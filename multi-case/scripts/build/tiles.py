"""圖磚拼接：與 OSM 底圖同一範圍、同一像素框。"""
import math,os,json,time,urllib.request,io,concurrent.futures as cf
from PIL import Image
UA={'User-Agent':'EIA-3D-case-app/1.0 (research; NCKU PURE Lab)'}
URL={'osm':'https://tile.openstreetmap.org/{z}/{x}/{y}.png','sat':'https://wmts.nlsc.gov.tw/wmts/PHOTO2/default/GoogleMapsCompatible/{z}/{y}/{x}',
 'h1993':'https://gis.sinica.edu.tw/tileserver/file-exists.php?img=TM25K_1993-jpg-{z}-{x}-{y}','h2001':'https://gis.sinica.edu.tw/tileserver/file-exists.php?img=TM25K_2001-jpg-{z}-{x}-{y}',
 'dem':'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'}
def px(lat,lon,z): n=2**z*256; return (lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
def ext(xf,z):
    a=px(xf['lat0']+xf['mapN0']/xf['ky'],xf['lon0']+xf['mapE0']/xf['kx'],z); b=px(xf['lat0']+xf['mapN1']/xf['ky'],xf['lon0']+xf['mapE1']/xf['kx'],z); return (*a,*b)
def mosaic(k,xf,z,cache='/home/claude/eia/build/_tiles',fmt='RGB'):
    x0,y0,x1,y1=ext(xf,z); X0,Y0,X1,Y1=int(x0//256),int(y0//256),int(x1//256),int(y1//256); im=Image.new(fmt,((X1-X0+1)*256,(Y1-Y0+1)*256),(255,255,255)); d=f'{cache}/{k}{z}'; os.makedirs(d,exist_ok=True)
    def get(t):
        f=f'{d}/{t[0]}_{t[1]}'
        if not os.path.exists(f):
            for i in range(4):
                try: b=urllib.request.urlopen(urllib.request.Request(URL[k].format(z=z,x=t[0],y=t[1]),headers=UA),timeout=40).read(); open(f,'wb').write(b); break
                except Exception as e:
                    if getattr(e,'code',0)==404: open(f,'wb').write(b''); break
                    time.sleep(1.5*(i+1))
            time.sleep(.12)
        return t
    T=[(x,y) for x in range(X0,X1+1) for y in range(Y0,Y1+1)]
    with cf.ThreadPoolExecutor(2 if k=='osm' else 4) as ex:
        for t in ex.map(get,T):
            try:
                g=Image.open(f'{d}/{t[0]}_{t[1]}')
                if k[0]=='h' and os.path.getsize(f'{d}/{t[0]}_{t[1]}')<2000: continue
                im.paste(g.convert(fmt),((t[0]-X0)*256,(t[1]-Y0)*256))
            except Exception: pass
    l,t=round(x0-X0*256),round(y0-Y0*256); return im.crop((l,t,l+round(x1-x0),t+round(y1-y0)))
