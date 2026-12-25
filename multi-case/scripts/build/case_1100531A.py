import json,math,re,collections,sys
sys.path.insert(0,'.')
from osm import *
import networkx as nx
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union
D='1100531A'; xf,N,W,P=load(D); tw=conv(xf,3826); R=lambda p:[round(p[0],1),round(p[1],1)]
# --- 圖 5.2-2 平面配置（130 dpi 像素；控制點：台61×南26 路口；比例尺 122 px=100 m）
pl=lambda x,y:(170+(x-887)/1.22,-134-(y-1141)/1.22)
site=[pl(*p) for p in[(229,564),(853,564),(856,1108),(487,1098),(489,935),(483,900),(465,866),(440,838),(410,822),(365,812),(300,817),(258,818)]]
fac=[pl(*p) for p in[(478,577),(842,577),(839,1097),(500,1087),(502,930),(497,895),(478,862)]]
S=Polygon(site);F=Polygon(fac); cons=S.intersection(Polygon([pl(*p) for p in[(200,540),(478,540),(478,900),(200,900)]]))
print('面積 ha 基地 %.2f (書件17/16.61) 設施用地 %.2f (書件11.9) 西側保育區 %.2f (書件5.1)'%(S.area/1e4,F.area/1e4,cons.area/1e4))
strip=[pl(*p) for p in[(456,566),(476,566),(476,855),(456,843)]]
# --- 路網
HW={'trunk':1,'trunk_link':1,'secondary':1.05,'secondary_link':1.05,'tertiary':1.1,'unclassified':1.2,'residential':1.5,'service':1.6,'track':1.8,'primary':1,'path':2}
G=nx.Graph(); roads=[]
for t,nd in W.values():
    h=t.get('highway'); nd=[x for x in nd if x in N]
    if h not in HW or len(nd)<2: continue
    roads.append({'c':h,'n':t.get('ref') or t.get('name') or '','b':1 if t.get('bridge') else 0,'p':[R(N[x]) for x in nd]})
    for a,b in zip(nd,nd[1:]): G.add_edge(a,b,w=math.dist(N[a],N[b])*HW[h],h=h,ref=t.get('ref',''))
near=lambda p,ok=None:min((n for n in G if ok is None or ok(n)),key=lambda n:math.dist(N[n],p))
# --- 取排水管陸域段：沿既有道路
bend=(-2560,-930); q=near(bend); g0=near(pl(440,838))
pp=nx.shortest_path(G,g0,q,weight='w'); land=[pl(478,800),pl(440,838)]+[N[x] for x in pp]
print('管線陸域段 %.0f m (書件 2,940)'%LineString(land).length, 'end',N[q])
o1=[tw(*c) for c in[(153231.651,2565526.295),(153246.361,2565522.105),(153260.671,2565517.915),(153275.081,2565513.835)]]
o2=[tw(*c) for c in[(152750.433,2565662.584),(152763.713,2565658.614),(152778.023,2565654.644),(152792.433,2565650.564)]]
intake=tw(154089.57,2565272.74); c1=[sum(a)/4 for a in zip(*o1)];c2=[sum(a)/4 for a in zip(*o2)]
coast=LineString(json.load(open(D+'/coast.json'))); shore=(-2674,-932)
for n,p in(('取水口',intake),('排放1',c1),('排放2',c2)): print(n,R(p),'離岸線 %.0f m'%math.dist(p,shore))
json.dump({'roads':roads},open(D+'/roads.json','w'),separators=(',',':'),ensure_ascii=False)
# --- 車輛路線：北（台61 往北）與東（台17 往南 26）
gate=pl(709,1108); g=min((n for n in G if any(G.edges[n,m]['ref']=='南26' for m in G[n])),key=lambda n:math.dist(N[n],gate))
nn=min((n for n in G if any(G.edges[n,m]['ref'].startswith('61') for m in G[n]) and 3900<N[n][1]<4300),key=lambda n:abs(N[n][1]-4100))
ee=min((n for n in G if any(G.edges[n,m]['ref']=='17' for m in G[n]) and N[n][1]<-2500),key=lambda n:N[n][1],default=None)
rt=[]
for nm,o in(('台61線（白河水庫清淤土方向）',nn),('台17線（曾文溪疏濬土方向）',ee)):
    p=[N[x] for x in nx.shortest_path(G,o,g,weight='w')]; rt.append({'n':nm,'p':[R(x) for x in p]+[R(gate),R(pl(709,1040))]}); print(nm,round(LineString(p).length))
# --- 服務水準色帶：四站各方向
def arm(ref,c,rad,axis):
    L=[]
    for t,nd in W.values():
        if t.get('highway') in HW and (t.get('ref') or '')==ref:
            q=[N[x] for x in nd if x in N]
            l=LineString(q).intersection(Point(c).buffer(rad)) if len(q)>1 else None
            if l is None or l.is_empty: continue
            for s in (l.geoms if hasattr(l,'geoms') else [l]):
                if s.geom_type=='LineString' and s.length>8: L.append([R(x) for x in s.coords])
    return L
T=[ # 站名, 座標, 路A(北,南), 路B(西,東), 平日/假日[容量,背景,LOS背景,LOS施工,LOS營運]
 ('台61將軍交流道處',(300,2100),'173甲','南312|南25',
  [[2635,232,'B','B','B'],[2695,310,'B','B','B'],[3239,381.5,'A','A','A'],[3240,193,'A','A','A']],[[2618,211.5,'B','B','B'],[2701,232.5,'B','B','B'],[3240,307,'A','A','A'],[3239,165,'A','A','A']]),
 ('台61及南26路口',(172,-134),'173甲','南26',
  [[2793,221.5,'B','B','B'],[2789,114,'B','B','B'],[3239,280.5,'A','A','A'],[3441,233.5,'A','A','A']],[[2855,142,'B','B','B'],[2686,95.5,'A','B','B'],[3239,241,'A','A','A'],[3441,190.5,'A','A','A']]),
 ('台61西寮段橋下',(-190,-1760),'173甲','南25-1|南25',
  [[2738,116,'B','B','B'],[2827,69.5,'A','B','A'],[3441,122,'A','A','A'],[3441,98,'A','A','A']],[[2996,100,'A','B','A'],[2877,55,'A','B','A'],[3441,98,'A','A','A'],[3441,75,'A','A','A']]),
 ('台17及南26路口',(3845,-536),'17','南26',
  [[3571,256,'A','A','A'],[3571,221.5,'A','A','A'],[3110,158.5,'B','B','B'],[3242,199,'B','B','B']],[[3572,336.5,'A','A','A'],[3572,423,'A','A','A'],[2911,210.5,'B','B','B'],[2953,207.5,'B','B','B']])]
tr=[]
for n,c,a,b,wd,hd in T:
    A=arm(a,c,650,0); B=sum((arm(r,c,650,1) for r in b.split('|')),[]); print(n,len(A),len(B))
    tr.append({'n':n,'c':c,'A':A,'B':B,'wd':wd,'hd':hd,'ra':a,'rb':b.split('|')[0]})
# --- 監測與調查點位。圖 8.2-4（px）、圖 8.1-1（px）、圖 7.3-1（TWD97）
m1=lambda x,y:R((172+(x-722)/.0905,-134-(y-1046)/.0905)); b1=lambda x,y:R((185+(x-628)/.0913,-125-(y-702)/.0913))
sq=lambda s:None
C6=open('../txt/1100531A/C06.txt').read().split('\n')
# 海域水質 109~110 五次
dates=['109.04.10','109.05.20','109.06.17','109.11.17','110.01.14']; wq=collections.defaultdict(lambda:collections.defaultdict(dict))
KEY={'pH':'ph','溫度':'t','溶氧':'do','溶氧量':'do','鹽度':'sal','懸浮固體':'ss','大腸桿菌群':'ec'}
cur=None;cols=None
for l in C6:
    m=re.search(r'表 6\.2\.4-(1[5-9])\s.*採樣日：(\d+) 年 (\d+) 月 (\d+)',l)
    if m: cur=f'{m[2]}.{int(m[3]):02d}.{int(m[4]):02d}'; cols=None; continue
    if re.search(r'表 6\.2\.4-20',l): cur=None
    if not cur: continue
    h=re.findall(r'([A-H]) (上|中|下)層',l)
    if h: cols=h; continue
    if cols:
        f=l.split()
        if f and f[0] in KEY:
            v=[x for x in f[1:]]
            unit=1; md=2; vals=v[2:2+len(cols)]
            for (s,ly),x in zip(cols,vals):
                y=x.replace('x10','e') if 'x10' in x else x
                try: y=float(y)
                except: y=None
                wq[cur][s].setdefault(KEY[f[0]],{})[ly]=y
print({d:{s:len(v) for s,v in x.items()} for d,x in wq.items()})
print('抽查 A 109.04.10',wq['109.04.10']['A'])
air=[]
rows=[l for l in C6 if re.match(r'.*1\d\d\.\d\d\.\d\d~\d\d\.\d\d',l) and len(l.split())>=16]
ST=['代天府']*6+['正德廟附近民宅']*6+['青鯤鯓社區發展協會']*6+['鯤鯓國小']*6+['同心會']*6
for s,l in zip(ST,rows):
    f=l.split(); i=next(k for k,x in enumerate(f) if re.match(r'1\d\d\.\d',x)); v=f[i+1:]
    air.append({'s':s,'d':f[i],'no2':float(v[2]),'o3':float(v[8]),'tsp':float(v[10]),'pm10':float(v[11]),'pm25':float(v[12])})
print(len(rows),air[0],air[-1])
json.dump({'site':[R(p) for p in site],'fac':[R(p) for p in fac],'cons':[R(p) for p in cons.exterior.coords],'strip':[R(p) for p in strip],'land':[R(p) for p in land],'o1':[R(p) for p in o1],'o2':[R(p) for p in o2],'c1':R(c1),'c2':R(c2),'intake':R(intake),'shore':shore,'routes':rt,'traffic':tr,
 'sea':{k:m1(*v) for k,v in dict(D=(250,987),H=(330,1019),G=(363,1042),B=(372,959),A=(435,1044),C=(420,1088),E=(391,1109),F=(298,1087)).items()},
 'bed':[m1(*v) for v in[(419,991),(367,1051),(428,1076),(367,1152)]],
 'eco':{k:b1(*v) for k,v in dict(S1=(329,716),S2=(301,783),S3=(265,724),S4=(270,643),S5=(223,702),S6=(202,778),B1=(399,695),B2=(341,764),B3=(344,859)).items()},
 'airp':{k:R(tw(*v)) for k,v in {'同心會':(157560,2568470),'鯤鯓國小':(156700,2565450),'正德廟附近民宅':(156880,2565280),'代天府':(159050,2564530)}.items()},
 'airmax':R(tw(155000,2564000)),'pipework':R(tw(154790,2564980)),'gw':[m1(813,766),m1(843,1149),m1(721,1263)],'sw':[m1(675,844),m1(726,969),m1(674,1017),m1(573,1083)],'soil':[m1(697,1022),m1(720,1040),m1(697,1040),m1(616,1043)],
 'buf50':[R(p) for p in unary_union([S,LineString(land)]).buffer(50).simplify(4).exterior.coords],'buf1k':[R(p) for p in unary_union([S,LineString(land)]).buffer(1000).simplify(15).exterior.coords],
 'wq':wq,'air':air},open(D+'/raw.json','w'),ensure_ascii=False)
