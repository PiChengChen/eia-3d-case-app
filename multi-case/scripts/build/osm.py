import xml.etree.ElementTree as ET,glob,json,math
from pyproj import Transformer
def load(d):
    xf=json.load(open(d+'/xf.json')); N={};W={};P=[]
    for f in sorted(glob.glob(d+'/osm_xml/*.xml')):
        try:r=ET.parse(f).getroot()
        except ET.ParseError: continue
        for n in r.iter('node'):
            N[n.get('id')]=((float(n.get('lon'))-xf['lon0'])*xf['kx'],(float(n.get('lat'))-xf['lat0'])*xf['ky'])
            t={x.get('k'):x.get('v') for x in n.iter('tag')}
            if t.get('name'): P.append((t,N[n.get('id')],n.get('id')))
        for w in r.iter('way'):
            W[w.get('id')]=({x.get('k'):x.get('v') for x in w.iter('tag')},[x.get('ref') for x in w.iter('nd')])
    P=list({p[2]:p for p in P}.values())
    return xf,N,W,P
def conv(xf,epsg):
    t=Transformer.from_crs(epsg,4326,always_xy=True)
    def f(x,y):
        lo,la=t.transform(x,y); return (lo-xf['lon0'])*xf['kx'],(la-xf['lat0'])*xf['ky']
    return f
