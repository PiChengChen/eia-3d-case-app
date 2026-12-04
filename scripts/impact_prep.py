import xml.etree.ElementTree as ET, glob, json, math, collections
xf=json.load(open('/home/claude/kh/osm/xf.json'))
def en(lat,lon): return ((lon-xf['lon0'])*xf['kx'], (lat-xf['lat0'])*xf['ky'])
R=json.load(open('/home/claude/kh/web/roads.json'))
routes=[r for r in R['routes'] if r.get('len',1e9)>300]
# route length check like JS
def L(p): return sum(math.dist(a,b) for a,b in zip(p,p[1:]))
routes=[r for r in R['routes'] if L(r['p'])>300]
cnt=collections.Counter(); geom={}
for r in routes:
    seen=set()
    for a,b in zip(r['p'],r['p'][1:]):
        if math.dist(a,b)<0.1: continue
        k=tuple(sorted([tuple(a),tuple(b)]))
        if k in seen: continue
        seen.add(k); cnt[k]+=1; geom[k]=(a,b)
seg=[[*geom[k][0],*geom[k][1],c] for k,c in cnt.items()]
print('routes',len(routes),'segments',len(seg),'max share',max(cnt.values())/len(routes))
# corridors
nodes={}; ways={}
for f in sorted(glob.glob('/home/claude/kh/roads/osm_*.xml'))+['east.xml']:
    r=ET.parse(f).getroot()
    for n in r.iter('node'): nodes[n.get('id')]=(float(n.get('lat')),float(n.get('lon')))
    for w in r.iter('way'):
        t={x.get('k'):x.get('v') for x in w.iter('tag')}
        ways[w.get('id')]=(t,[x.get('ref') for x in w.iter('nd')])
ST={0:(6385,-2829),1:(4686,-1144),2:(8020,420),3:(5445,-1892)}
ROADST={'南星路':[0,1,3],'沿海二路':[2]}
cor=[]
for wid,(t,nd) in ways.items():
    nm=t.get('name'); 
    if 'highway' not in t or nm not in ROADST: continue
    pts=[en(*nodes[x]) for x in nd if x in nodes]
    cur=None
    for a,b in zip(pts,pts[1:]):
        m=((a[0]+b[0])/2,(a[1]+b[1])/2)
        s=min(ROADST[nm],key=lambda i:math.dist(m,ST[i]))
        if math.dist(m,ST[s])>(1600 if nm=='南星路' else 1300): s=None
        if s is None: cur=None; continue
        if cur and cur['st']==s and cur['p'][-1]==[round(a[0],1),round(a[1],1)]: cur['p'].append([round(b[0],1),round(b[1],1)])
        else:
            cur={'st':s,'p':[[round(a[0],1),round(a[1],1)],[round(b[0],1),round(b[1],1)]]}; cor.append(cur)
print('corridor polylines',len(cor),collections.Counter(c['st'] for c in cor))
json.dump({'n':len(routes),'seg':[[round(v,1) for v in s[:4]]+[s[4]] for s in seg],'cor':cor},open('/home/claude/kh/web/impact.json','w'),separators=(',',':'),ensure_ascii=False)
import os;print(os.path.getsize('/home/claude/kh/web/impact.json'))
