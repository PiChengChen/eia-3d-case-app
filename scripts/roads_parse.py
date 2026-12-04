import xml.etree.ElementTree as ET, glob, json, math, collections, sys
sys.path.insert(0,'/home/claude/kh/osm')
xf=json.load(open('/home/claude/kh/osm/xf.json'))
def en(lat,lon): return ((lon-xf['lon0'])*xf['kx'], (lat-xf['lat0'])*xf['ky'])
nodes={}; ways={}; named=[]
for f in sorted(glob.glob('osm_*.xml')):
    r=ET.parse(f).getroot()
    for n in r.iter('node'): nodes[n.get('id')]=(float(n.get('lat')),float(n.get('lon')))
    for w in r.iter('way'):
        t={x.get('k'):x.get('v') for x in w.iter('tag')}
        nd=[x.get('ref') for x in w.iter('nd')]
        ways[w.get('id')]=(t,nd)
hw=collections.Counter(); 
for t,nd in ways.values():
    if 'highway' in t: hw[t['highway']]+=1
    nm=t.get('name','')
    if ('貨櫃' in nm or '洲際' in nm or t.get('landuse')=='port') and 'highway' not in t: named.append((nm,t.get('landuse'),t.get('industrial'),len(nd)))
print(hw.most_common()); print(named[:30])

import networkx as nx, random
from shapely.geometry import Polygon, Point, LineString
sys.path.insert(0,'/home/claude/kh/osm'); from geo import px2ll
DRIVE={'motorway':0.55,'motorway_link':0.7,'trunk':0.6,'trunk_link':0.75,'primary':0.7,'primary_link':0.8,'secondary':0.8,'secondary_link':0.85,
       'tertiary':0.9,'tertiary_link':0.95,'unclassified':1.1,'service':3.0,'residential':4.0,'living_street':4}
W={'motorway':16,'motorway_link':8,'trunk':14,'primary':14,'primary_link':8,'secondary':12,'tertiary':10,'tertiary_link':7,'unclassified':8,'service':6,'residential':6,'living_street':5}
E={k:en(*v) for k,v in nodes.items()}
G=nx.Graph(); roads=[]
for wid,(t,nd) in ways.items():
    h=t.get('highway')
    if h not in DRIVE: continue
    nd=[x for x in nd if x in E]
    if len(nd)<2: continue
    roads.append({'c':h,'n':t.get('name',''),'p':[[round(E[x][0],1),round(E[x][1],1)] for x in nd]})
    for a,b in zip(nd,nd[1:]):
        L=math.dist(E[a],E[b]); G.add_edge(a,b,w=L*DRIVE[h],L=L,h=h,name=t.get('name',''))
sys.path.insert(0,'/home/claude/kh/osm')
from geo import px2ll
from shapely.geometry import Point
comp=max(nx.connected_components(G),key=len); G=G.subgraph(comp).copy()
TZ=Point(en(*px2ll(1215,1450))).buffer(900).union(Point(en(*px2ll(900,1648))).buffer(1300))
for a,b,dd in G.edges(data=True):
    if dd['h']=='service' and (TZ.contains(Point(E[a])) or TZ.contains(Point(E[b]))): dd['w']=dd['L']*1.2
print('graph',G.number_of_nodes(),G.number_of_edges(),'roads',len(roads))
# terminals
sev=None
for t,nd in ways.values():
    if t.get('name')=='第七貨櫃中心' and t.get('landuse'): sev=Polygon([E[x] for x in nd if x in E])
p2=Point(en(*px2ll(900,1648)))
def inside_nodes(geom):
    return [n for n in G.nodes if geom.contains(Point(E[n]))]
d7=inside_nodes(Point(en(*px2ll(1215,1450))).buffer(650)); d2=inside_nodes(p2.buffer(900))
print('dest nodes',len(d7),len(d2))
# origins: nodes on major roads near north/east edges of map extent
E0,E1,N0,N1=xf['mapE0'],xf['mapE1'],xf['mapN1'],xf['mapN0']
maj={'motorway','primary','trunk','secondary','tertiary'}
cand=[]
for n in G.nodes:
    hs={G.edges[n,m]['h'] for m in G[n]}
    if not hs & maj: continue
    e,nn=E[n]
    if not (E0<e<E1 and N0<nn<N1): continue
    if nn>N1-500 or e>E1-500:
        cand.append(n)
# cluster candidates by road name, keep extreme one per road
byname={}
for n in cand:
    nm=[G.edges[n,m]['name'] for m in G[n] if G.edges[n,m]['h'] in maj][0] or 'unnamed'
    e,nn=E[n]; score=max(nn-(N1-400), e-(E1-400))
    if nm not in byname or score>byname[nm][1]: byname[nm]=(n,score)
origins=[(nm,n) for nm,(n,s) in byname.items() if nm not in ('旗津一路','unnamed','過港隧道') and '巷' not in nm and not nm.startswith('高坪')]
print('origins',[(nm,[round(v) for v in E[n]]) for nm,n in origins])
random.seed(7)
routes=[]
for nm,o in origins:
    for dn,ds in (('第七貨櫃中心',d7),('洲際二期',d2)):
        for k in range(3):
            d=random.choice(ds)
            try: path=nx.shortest_path(G,o,d,weight='w')
            except nx.NetworkXNoPath: continue
            pts=[E[x] for x in path]; L=sum(math.dist(a,b) for a,b in zip(pts,pts[1:]))
            routes.append({'o':nm,'d':dn,'len':round(L),'p':[[round(x,1),round(y,1)] for x,y in pts]})
print('routes',len(routes),[ (r['o'],r['d'],r['len']) for r in routes[:12]])
from shapely.geometry import box
MAPBOX=box(E0,N0,E1,N1)
# simplify roads for render
out=[]
for r in roads:
    ls=LineString(r['p']).simplify(1.5).intersection(MAPBOX)
    for g in getattr(ls,'geoms',[ls]):
      if g.is_empty or g.geom_type!='LineString': continue
      out.append({'c':r['c'],'n':r['n'],'p':[[round(x,1),round(y,1)] for x,y in g.coords]})
    continue
    out.append({'c':r['c'],'n':r['n'],'p':[[round(x,1),round(y,1)] for x,y in ls.coords]})
json.dump({'roads':out,'routes':routes,'widths':W},open('/home/claude/kh/web/roads.json','w'),ensure_ascii=False,separators=(',',':'))
import os;print('json KB',os.path.getsize('/home/claude/kh/web/roads.json')//1024)
