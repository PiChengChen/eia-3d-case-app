import xml.etree.ElementTree as ET, glob, json, math, collections
xf=json.load(open('/home/claude/kh/osm/xf.json'))
def en(lat,lon): return ((lon-xf['lon0'])*xf['kx'], (lat-xf['lat0'])*xf['ky'])
nodes={}; ways={}
for f in sorted(glob.glob('/home/claude/kh/roads/osm_*.xml')):
    r=ET.parse(f).getroot()
    for n in r.iter('node'):
        nodes[n.get('id')]=(float(n.get('lat')),float(n.get('lon')))
        t={x.get('k'):x.get('v') for x in n.iter('tag')}
        if any(s in t.get('name','') for s in ['國小','國中']): print('NODE',t.get('name'),t.get('amenity'),t.get('highway'),en(*nodes[n.get('id')]))
    for w in r.iter('way'):
        t={x.get('k'):x.get('v') for x in w.iter('tag')}
        ways[w.get('id')]=(t,[x.get('ref') for x in w.iter('nd')])
for wid,(t,nd) in ways.items():
    nm=t.get('name','')
    if any(s in nm for s in ['國小','國中']) and 'highway' not in t:
        pts=[en(*nodes[x]) for x in nd if x in nodes]
        if pts: print('WAY',nm,t.get('amenity'),t.get('building'),round(sum(p[0] for p in pts)/len(pts)),round(sum(p[1] for p in pts)/len(pts)))
road=collections.defaultdict(set)
for wid,(t,nd) in ways.items():
    if 'highway' in t and t.get('name'): 
        for x in nd: road[t['name']].add(x)
for a,b in [('南星路','鳳北路'),('南星路','中林路'),('中林路','沿海四路'),('中林路','沿海一路'),('沿海四路','沿海一路'),('南星路','沿海四路')]:
    s=road[a]&road[b]
    print(a,b,[tuple(round(v) for v in en(*nodes[x])) for x in s if x in nodes][:4])
for nm in ['南星路','沿海四路','中林路','鳳北路','沿海一路']:
    P=[en(*nodes[x]) for x in road[nm] if x in nodes]
    print(nm,'e',round(min(p[0] for p in P)),round(max(p[0] for p in P)),'n',round(min(p[1] for p in P)),round(max(p[1] for p in P)))
print('鳳鳴國小',en(22.5149326,120.3569401))
