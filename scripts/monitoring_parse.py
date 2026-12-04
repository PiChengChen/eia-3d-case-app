import re, json
L=open('/tmp/C06.txt',encoding='utf-8').read().split('\n')
Q=[f'{y}Q{q}' for y in range(106,112) for q in range(1,5)][:21]
def rows(start, end, pat=r'^\s*(?:\S+\s+)?(1\d\dQ[1-4])\s+(.*)$'):
    out={}
    for l in L[start:end]:
        m=re.match(r'^\s*(?:[^\dQ\s]+\s+)?(1\d\dQ[1-4])\s+(.+)$',l)
        if m: out[m.group(1)]=m.group(2).split()
    return out
def num(s):
    s=s.replace('<','')
    if s in ('N.D.','ND','—','-'): return None
    if '~' in s: s=s.split('~')[1]
    try: return float(s)
    except: return None
def cens(s): return s.startswith('<') or s=='N.D.'
D={'quarters':Q,'series':[]}
def add(st,key,name,unit,std,vals,stdtype='max',group=''):
    D['series'].append({'st':st,'k':key,'n':name,'u':unit,'std':std,'stdtype':stdtype,'g':group,'v':vals})
# air tables: line idx of 表 6.1-2 occurrences
idx=[i for i,l in enumerate(L) if '表 6.1-2' in l and '彙整表' in l]
print(idx)
blocks=[rows(i,i+40) for i in idx[:4]]
for b,st in [(0,'鳳林國小'),(2,'鳳北路路邊')]:
    A=blocks[b]; B=blocks[b+1]
    col=lambda T,j:[num(T[q][j]) if q in T else None for q in Q]
    add(st,'pm10','PM10 日平均最大','µg/m³',100,col(A,1),group='空氣品質')
    add(st,'pm25','PM2.5 24 小時最大','µg/m³',35,col(A,2),group='空氣品質')
    add(st,'tsp','TSP 24 小時最大','µg/m³',None,col(A,0),group='空氣品質')
    add(st,'so2','SO₂ 最大小時','ppm',0.075,col(A,3),group='空氣品質')
    add(st,'no2','NO₂ 最大小時','ppm',0.1,col(B,0),group='空氣品質')
    add(st,'o3','O₃ 最大小時','ppm',0.12,col(B,1),group='空氣品質')
    add(st,'o38','O₃ 最大 8 小時','ppm',0.06,col(B,2),group='空氣品質')
    add(st,'co','CO 最大小時','ppm',35,col(B,3),group='空氣品質')
# noise / vibration: lines "106 年第 1 季"
def rq(start,end):
    out={}
    for l in L[start:end]:
        m=re.match(r'^\s*(1\d\d) 年第 (\d) 季\s+(.+)$',l)
        if m: out[f'{m.group(1)}Q{m.group(2)}']=m.group(3).split()
    return out
ni=[i for i,l in enumerate(L) if '表 6.2-5 環境背景噪音彙整表' in l][0]
vi=[i for i,l in enumerate(L) if '表 6.2-6 環境背景振動彙整表' in l][0]
N=rq(ni,ni+40); V=rq(vi,vi+40)
for j,st in enumerate(['鳳北路與南星路口','中林路與南星路口','南星路（鳳鳴國小西南側）']):
    for k,(key,n,std) in enumerate([('nd','噪音 L日',76),('ne','噪音 L晚',75),('nn','噪音 L夜',72)]):
        add(st,key,n,'dB(A)',std,[num(N[q][j*3+k]) for q in Q],group='噪音')
    for k,(key,n,std) in enumerate([('vd','振動 Lv10 日',70),('vn','振動 Lv10 夜',65)]):
        add(st,key,n,'dB',std,[num(V[q][j*2+k]) for q in Q],group='振動')
# water quality 10m-1 surface/middle
wi=[i for i,l in enumerate(L) if re.search(r'表 6.3-[12]\s+歷次海域水質',l)]
print('wq',wi)
for (i0,i1),lay in [((wi[0],wi[1]),'表層'),((wi[2],wi[3] if len(wi)>3 else wi[2]+40),'中層')]:
    A=rows(i0,i0+40); B=rows(i1,i1+40)
    def c(T,j): return [num(T[q][j]) if q in T and j<len(T[q]) else None for q in Q]
    def cc(T,j): return [cens(T[q][j]) if q in T and j<len(T[q]) else False for q in Q]
    st=f'海域水質 10m-1（{lay}）'
    for j,(key,n,u,std,t) in enumerate([('wt','水溫','℃',None,'max'),('ph','pH','',[7.5,8.5],'range'),('do','溶氧 DO','mg/L',5.0,'min'),('bod','BOD','mg/L',3.0,'max'),('cod','COD','mg/L',None,'max'),('ss','懸浮固體 SS','mg/L',None,'max'),('nh3','氨氮','mg/L',None,'max')]):
        add(st,key,n,u,std,c(A,j),t,'海域水質'); D['series'][-1]['lt']=cc(A,j)
    for j,(key,n,u,std,t) in enumerate([('no3','硝酸鹽','mg/L',None,'max'),('no2w','亞硝酸鹽','mg/L',None,'max'),('ecoli','大腸桿菌群','CFU/100mL',None,'max'),('oil','礦物性油脂','mg/L',2.0,'max'),('tkn','總凱氏氮','mg/L',None,'max'),('toc','總有機碳','mg/L',None,'max')]):
        add(st,key,n,u,std,c(B,j),t,'海域水質'); D['series'][-1]['lt']=cc(B,j)
json.dump(D,open('/home/claude/kh/web/monitoring.json','w'),ensure_ascii=False,separators=(',',':'))
for s in D['series']:
    miss=sum(v is None for v in s['v']); print(s['st'][:10],s['k'],miss, s['v'][:3], s['v'][-1])
