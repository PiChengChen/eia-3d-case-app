from kit import *; import glob,json,heapq
import xml.etree.ElementTree as ET
c=Case('0980921A'); G={};S={};N={}
for f in glob.glob('0980921A/osm_xml/*'):
    r=ET.parse(f).getroot()
    for n in r.iter('node'):
        N[n.get('id')]=[round(v,1) for v in c.ll(float(n.get('lat')),float(n.get('lon')))]
        t={k.get('k'):k.get('v') for k in n.findall('tag')}
        if t.get('ref','').startswith('C') and t.get('railway')=='station': S[t['ref']]=[t['name'],N[n.get('id')]]
    for w in r.iter('way'):
        t={k.get('k'):k.get('v') for k in w.findall('tag')}
        if t.get('railway') in('light_rail','tram') and not t.get('service'):
            nd=[x.get('ref') for x in w.findall('nd')]
            for a,b in zip(nd,nd[1:]):
                if a in N and b in N: d=math.dist(N[a],N[b]);G.setdefault(a,{})[b]=d;G.setdefault(b,{})[a]=d
K={}
for n in G: K.setdefault((int(N[n][0]//9),int(N[n][1]//9)),[]).append(n)
for n in list(G):
    x,y=int(N[n][0]//9),int(N[n][1]//9)
    for i in(-1,0,1):
        for j in(-1,0,1):
            for m in K.get((x+i,y+j),[]):
                d=math.dist(N[n],N[m])
                if m!=n and d<9 and m not in G[n]: G[n][m]=d+25;G[m][n]=d+25
order=[f'C{i}' for i in range(1,22)]; order.insert(20,'C21A'); order+= [f'C{i}' for i in range(22,38)]
nr=lambda p:min(G,key=lambda n:math.dist(N[n],p)); full=[];leg={}
for a,b in zip(order,order[1:]+order[:1]):
    s,t=nr(S[a][1]),nr(S[b][1]);D={s:0};P={};H=[(0,s)]
    while H:
        d,u=heapq.heappop(H)
        if u==t:break
        for v,w in G[u].items():
            if d+w<D.get(v,1e9): D[v]=d+w;P[v]=u;heapq.heappush(H,(d+w,v))
    if t not in D: print('x',a,b,S[a],S[b]); full.append(N[t]);continue
    r=[t]
    while r[-1]!=s:r.append(P[r[-1]])
    r=[N[i] for i in r[::-1]]; leg[a+'-'+b]=round(D[t]); full+=r if not full else r[1:]
json.dump(dict(st={k:S[k] for k in order},p=simp(full,1.2)),open('lrt.json','w'),ensure_ascii=False)
print(round(plen(full)),len(full),len(simp(full,1.2)),leg)
