from kit import *; import cv2, numpy as np, shutil
c=Case('0910462A'); x=c.xf; o=c.d+'/dem0.json'
if not os.path.exists(o): shutil.copy(c.d+'/dem.json',o)
d=json.load(open(o)); a=np.array(d['d'],float).reshape(d['h'],d['w']); a=np.maximum(a,0); a=np.where(a<600,cv2.GaussianBlur(a.astype('float32'),(3,3),0),a); a[a<4]=0
json.dump(dict(w=d['w'],h=d['h'],d=[int(v) for v in a.ravel()]),open(c.d+'/dem.json','w'),separators=(',',':')); H=hzf(c)
A=lambda q:[round(v,1) for v in c.tw(238000+(q[0]-248)/.3113,2458000-(q[1]-216.5)/.335)]
B=lambda q:[round(v,1) for v in c.tw(238000+(q[0]-248)/.288,2459500-(q[1]-1287-818.5)/.3035)]
R1=[A(q) for q in[(383,1155),(405,1130),(420,1105),(425,1080),(440,1060),(470,1047),(505,1040),(530,1025),(555,990),(576,950),(578,932)]]
ORG1=[A(q) for q in[(578,932),(600,920),(615,890),(627,850),(630,790),(622,740),(629,680),(620,630),(598,585),(570,540),(563,527)]]
T1=[A(q) for q in[(578,932),(578,915),(560,870),(545,820),(543,765),(555,700),(568,645),(573,600),(568,550),(563,527)]]
R2=[A(q) for q in[(563,527),(556,505),(535,455),(519,400),(525,350),(537,290),(546,240),(544,205)]]
ORG2=[A(q) for q in[(544,205),(555,195),(570,175),(582,118)]]+[B(q) for q in[(565,2448),(575,2410),(581,2370),(576,2320),(562,2302)]]
T2=[A(q) for q in[(544,205),(541,180),(533,155),(529,120)]]+[B(q) for q in[(512,2430),(530,2390),(550,2340),(562,2302)]]
R3=[B(q) for q in[(562,2302),(566,2285),(566,2268)]]
T3=[B(q) for q in[(566,2268),(545,2130),(525,2025),(505,1925),(490,1860),(492,1835),(510,1790),(524,1762)]]
R4=[B(q) for q in[(524,1762),(550,1725),(573,1695),(577,1640),(573,1600),(560,1545),(541,1490)]]
sm=lambda p,l=25:(lambda q:q)(chaikin(chaikin(p)))
def chaikin(p):
    r=[p[0]]
    for s,t in zip(p,p[1:]): r+=[[.75*s[0]+.25*t[0],.75*s[1]+.25*t[1]],[.25*s[0]+.75*t[0],.25*s[1]+.75*t[1]]]
    return [[round(v,1) for v in q] for q in r+[p[-1]]]
R1,ORG1,T1,R2,ORG2,T2,R3,T3,R4=[sm(p) for p in(R1,ORG1,T1,R2,ORG2,T2,R3,T3,R4)]
for n,p,w in[('T1',T1,1200),('T2',T2,750),('T3',T3,1728),('原1',ORG1,0),('原2',ORG2,0),('全線',R1+T1+R2+T2+R3+T3+R4,6930)]: print(n,round(plen(p)),w)
def z(p):
    q=[]; d=[0]
    for s,t in zip(p,p[1:]): d.append(d[-1]+math.dist(s,t))
    h=np.array([max(H(*s),6) for s in p]); return p,d,h
def tun(p,h0,h1):
    d=[0]
    for s,t in zip(p,p[1:]): d.append(d[-1]+math.dist(s,t))
    return [[*s,round(h0+(h1-h0)*u/d[-1],1)] for s,u in zip(p,d)]
def sur(p): 
    h=[max(H(*s),6) for s in p]; h=[sum(h[max(0,i-2):i+3])/len(h[max(0,i-2):i+3]) for i in range(len(h))]; return [[*s,round(v+2,1)] for s,v in zip(p,h)]
S1,S2,S4,O1,O2=[sur(p) for p in(R1,R2,R4,ORG1,ORG2)]
S2[0][2]=S2[0][2]; lo=lambda q,r=90:min(H(q[0]+i*15,q[1]+j*15) for i in range(-6,7) for j in range(-6,7) if (i*i+j*j)*225<r*r); h3=max(lo(T2[-1]),lo(R3[-1]),12)+5; S3=[[*q,round(h3,1)] for q in R3]
t1=tun(T1,S1[-1][2],S2[0][2]); t2=tun(T2,S2[-1][2],h3); t3=tun(T3,h3,S4[0][2]); NEW=S1+t1+S2+t2+S3+t3+S4; OLD=S1+O1+S2+O2+S3+t3+S4
print('洞口高程',[round(v[2],1) for v in(S1[-1],S2[0],S2[-1],t2[-1],S4[0])], '覆蓋', [round(max(H(*q[:2])-q[2] for q in t)) for t in(t1,t2,t3)])
NT=c.find('南田活動中心')['南田活動中心'][0]; XH=[-250,-5150]; XM=[-30,-4960]; GX=A((519,400)); TW=B((573,1695)); f=sim2((337,982),(383,480),(0,0),(1,1))
f=(lambda k:(lambda u,v:[round(R1[0][0]+(u-337)*k[0],1),round(R1[0][1]+(982-v)*k[1],1)]))(((R4[-1][0]-R1[0][0])/46,(R4[-1][1]-R1[0][1])/502)); print('調查圖比例',R4[-1],R1[0])
kk=(R4[-1][1]-R1[0][1])/502; f=lambda u,v:[round(R1[0][0]+(u-337)*kk,1),round(R1[0][1]+(982-v)*kk,1)]
con,op=CON,OP; al=['org']; new=['con','op']
def bear(p,i): s,t=(p[0],p[1]) if i==0 else (p[-1],p[-2]); return round(math.degrees(math.atan2(t[1]-s[1],t[0]-s[0]))+90,1)
cd=dict(r=dict(t='台26線 旭海─安朔段（1～4 標）',rows=[['變更路段','6.93 km'],['路堤寬度','原 12 m，變更後 9 m'],['橋梁寬度','維持 12 m'],['行車時間','約 64 分縮短為 14 分（全段 11.8 km）']],note=f'線形由圖 1.2-1 座標格線判讀，圖上全長 {plen(NEW)/1000:.2f} km，誤差約 20～50 m。路面高程依 DEM 推定。',src='0980263A 第一章'),
 t1=dict(t='一號隧道（牡丹鼻）',rows=[['長度','1,200 m'],['里程','約 1K～2K+200'],['目的','避開牡丹鼻岬角海岸'],['隧道淨寬','10.1 m']],note=f'圖上長 {plen(T1):.0f} m。',src='0980263A 1.2.1、1.2.2 節'),t2=dict(t='二號隧道（觀音鼻南側）',rows=[['長度','750 m'],['目的','避開觀音鼻岬角海岸']],note=f'圖上長 {plen(T2):.0f} m。',src='0980263A 1.2.1 節'),t3=dict(t='三號隧道（觀音鼻）',rows=[['長度','1,728 m'],['說明','原方案已有，變更後不變']],note=f'圖上長 {plen(T3):.0f} m。',src='0980263A 1.2.1 節'),
 o=dict(t='原方案：濱海平面路段',rows=[['寬度','路基有效寬 12 m'],['位置','沿牡丹鼻、觀音鼻岬角海岸新闢'],['變更理由','保留原始海岸景觀與生態']],note=f'兩段圖上共 {(plen(ORG1)+plen(ORG2))/1000:.2f} km。',src='0980263A 1.2.1 節、圖 1.2-1'),
 g=dict(t='阿朗壹古道',rows=[['與計畫關係','部分路段與計畫路線重疊'],['施工期對策','重疊段與隧道洞口開挖期間每日監看']],note='線形採 OpenStreetMap。',src='0980263A 表 3.2-2'),m=dict(t='施工機具（示意）',rows=[['棄土','35 萬 m³，三座隧道合計每日單向 34 車次'],['工期','全面施工約 39～44 個月'],['施工便道','旭海至乾溪右岸，沿既有產業道路，約 4 m 寬']],src='0980263A 2.4、2.6 節'),
 b=dict(t='海岸稀有鳥類（示意）',rows=[['第一級保育類','遊隼、黃鸝等'],['第二級保育類','唐白鷺、大冠鷲、黑鳶、烏頭翁等']],note='數量與軌跡為示意。',src='0980263A 2.7 節'),dr=dict(t='陸域哺乳類（示意）',rows=[['第二級保育類','穿山甲、食蟹獴、麝香貓、台灣山羊'],['第三級保育類','山羌、白鼻心、台灣獼猴'],['對策','設置生態廊道並監測路殺']],note='位置與數量為示意。',src='0980263A 2.7 節、表 3.2-3'))
def rd(p,ph,w=9,col=0x5b6166,card='r',**k): return dict(k='line',ty='rib',p=[q[:2] for q in p],w=w,col=col,card=card,ph=ph,**k)
AL=['con','op','org']
objs=[rd(S1,AL),rd(S2,AL),rd(S4,AL),dict(k='line',ty='under',p=t1,rad=9,col=0x2b5fd0,card='t1',ph=new,t='一號隧道 1,200 m',lp=T1[len(T1)//2],lh=60,far=9000),dict(k='line',ty='under',p=t2,rad=9,col=0x2b5fd0,card='t2',ph=new,t='二號隧道 750 m',lp=T2[len(T2)//2],lh=60,far=9000),dict(k='line',ty='under',p=t3,rad=9,col=0xc0392b,card='t3',ph=AL,t='三號隧道 1,728 m',lp=T3[len(T3)//2],lh=60,far=9000),
 dict(k='zone',ty='rib',p=ORG1,w=14,col=0xd9480f,op=.8,card='o',t='原方案濱海平面路',lp=ORG1[len(ORG1)//2],lh=35,far=7000),dict(k='zone',ty='rib',p=ORG2,w=14,col=0xd9480f,op=.8,card='o'),
]
for p,ph in[(t1,new),(t2,new),(t3,AL)]:
    for i in(0,1): e=p[0] if i==0 else p[-1]; objs.append(dict(ty='portal',c=e[:2],y=e[2]-1.5,r=bear(p,i),ph=ph,card='t1' if p is t1 else 't2' if p is t2 else 't3',s=1.6))
def bdg(ctr,L,road,t):
    P=[q for q in road]; i=min(range(len(P)),key=lambda j:math.dist(P[j][:2],ctr)); d=[0]
    for s,u in zip(P,P[1:]): d.append(d[-1]+math.dist(s[:2],u[:2]))
    q=[[*s[:2],max(s[2],11)] for s,v in zip(P,d) if abs(v-d[i])<L/2]; return dict(ty='bridge',p=q,w=12,span=35,ph=AL,t=t,lp=ctr,lh=35,far=6000,card=dict(t=t,rows=[['橋寬','12 m']],note='位置依圖 1.2-1，橋長與墩距為示意。',src='0980263A 圖 1.2-1、表 1.2-1'))
objs+=[dict(ty='bridge',p=S3,w=12,span=45,ph=AL,t='里仁橋',lp=R3[2],lh=30,far=5000,card=dict(t='里仁橋',rows=[['位置','二、三號隧道之間']],note='橋面高程依 DEM 推估，示意。',src='0980263A 圖 1.2-1')),bdg(GX,170,S2,'乾溪橋'),bdg(TW,260,S4,'塔瓦溪橋')]
gt=[]
import glob,xml.etree.ElementTree as ET
sn=set()
for fn in glob.glob(c.d+'/osm_xml/*'):
    rt=ET.parse(fn).getroot(); nn={n.get('id'):n for n in rt.iter('node')}
    for wy in rt.iter('way'):
        if wy.get('id') in sn or not any(k.get('k')=='name' and '阿朗壹古道' in k.get('v') for k in wy.findall('tag')): continue
        sn.add(wy.get('id')); gt.append([[round(v,1) for v in c.ll(float(nn[q.get('ref')].get('lat')),float(nn[q.get('ref')].get('lon')))] for q in wy.findall('nd') if q.get('ref') in nn])
gt=[p for p in gt if len(p)>1]; print('古道',len(gt),sum(plen(p) for p in gt))
for p in gt: objs.append(dict(k='veg',ty='rib',p=simp(p,2),w=5,col=0x8a5a2b,card='g'))
if gt: g=max(gt,key=plen); objs[-1].update(t='阿朗壹古道',lp=g[len(g)//2],lh=30,far=6000)
objs+=[dict(k='mach',ty='mach',s=2.4,c=q,ph=con,card='m',t=t,nl=1) for q,t in[(T1[0],''),(T1[-1],'crane'),(T2[0],''),(T2[-1],'crane'),(T3[-1],''),(GX,'pile'),(TW,'pile')]]
S26=[r for r in c.roads if r['r']=='26']; N26=route(c,[R4[-1],NT],allow=lambda r:r['r']=='26' or '南田' in (r['n'] or '')); K9=route(c,[[-1118,-5586],[-3294,-5890]],allow=lambda r:r['r']=='199甲')
los=[dict(n='台26線聯絡道（旭海─南田）',c=N26[len(N26)//2],d=[dict(t='假日',p=N26,side=1,v=[[.06,'A'],[.21,'B']]),dict(t='非假日',p=N26,side=-1,v=[[.09,'A'],[.25,'B']])]),dict(n='縣道199甲（旭海─上牡丹）',c=K9[len(K9)//2],d=[dict(t='假日',p=K9,side=1,v=[[.05,'A'],[.10,'A']]),dict(t='非假日',p=K9,side=-1,v=[[.05,'A'],[.11,'A']])])]
RR=[('旭海國小',XH),('南田社區活動中心',NT)]; PM=[T1[0],T2[0]]; tp=lambda i:[('一號隧道最大著地點',[PM[0][0]+280,PM[0][1]+300],i[0]),('二號隧道最大著地點',[PM[1][0]-60,PM[1][1]-250],i[1])]
mets=[met('nc','噪音','施工機具噪音（日間）','dB(A)',['背景','營建','合成'],[('旭海國小',XH,[48.6,None,48.7],60),('南田社區活動中心',NT,[54.3,None,54.4],71)],'0980263A 表 2.5-3',note='營建噪音小於 40，空格表示。'),met('nt','噪音','施工車輛噪音（日間）','dB(A)',['背景','施工車輛','合成'],[('旭海國小',XH,[48.6,None,48.7],60),('南田社區活動中心',NT,[54.3,52.5,56.5],71)],'0980263A 表 2.5-4',note='旭海國小的施工車輛噪音小於 40。')]
for i,n,u,s,v,g in[('no2','NO₂ 最大小時值','ppm',.25,[(.0225,.0035,.0260),(.0382,.0035,.0417)],4),('tsp','TSP 24 小時值','μg/m³',250,[(21.93,44,65.93),(33.38,44,77.4)],1),('so2','SO₂ 最大小時值','ppm',.25,[(.0156,.0015,.0171),(.0266,.0015,.0281)],4),('co','CO 最大小時值','ppm',35,[(.1853,.25,.4353),(.3143,.25,.5643)],3)]: mets.append(met(i,'施工空氣品質',n,u,['增量','背景','合成'],tp([list(q) for q in v]),'0980263A 表 2.3-8、2.3-9',std=s,dg=g,note='最大著地點位置依表列方位與距離標示。'))
for i,n,v,s in[(0,'日間 L日',[(49.3,45.6),(54.7,54.5)],(60,71)),(1,'晚間 L晚',[(42.1,41.6),(55.0,56.1)],(55,69)),(2,'夜間 L夜',[(42.2,45.1),(50.9,50.9)],(50,63))]: mets.append(met(f'b{i}','背景噪音',n,'dB(A)',['96.11 假日','96.11 非假日'],[(a,p,list(q),t) for (a,p),q,t in zip(RR,v,s)],'0980263A 表 2.5-1',tab=2))
RV=[('乾溪',GX),('塔瓦溪',TW)]
for i,n,u,s,ty,v,g in[('bod','生化需氧量','mg/L',1,'max',(.6,.7),1),('do','溶氧','mg/L',6,'min',(7.4,7.4),1),('ss','懸浮固體','mg/L',25,'max',(4.5,2.2),1),('nh','氨氮','mg/L',.1,'max',(.02,.02),2)]: mets.append(met(i,'河川水質',n,u,['96.11.13'],[(a,p,[q]) for (a,p),q in zip(RV,v)],'0980263A 表 2.2-1',tab=2,std=s,ty=ty,dg=g,note='標準採甲類水體。RPI 兩處都是 1。'))
SEA=[[n,*f(u,v)] for n,u,v in[('A1',417,533),('B1',433,533),('A2',421,682),('B2',440,684),('A3',398,816),('B3',418,816),('A4',397,932),('B4',416,932)]]
sc=lambda a:[a,'n']; pl=lambda L:[[a,*p] for a,p in L]
case=dict(name='台26線安朔至港口段公路整體改善（安朔─旭海段）',docs='環境影響評估報告書 0910462A、環境影響差異分析報告 0980263A',loc='屏東縣牡丹鄉、臺東縣達仁鄉',verdict='環評報告書 91 年、差異分析 98 年提送',
 warn='書件記載部分路段位於 100 年 2 月公告的「旭海觀音鼻暫定自然保留區」內。本模型只呈現書件方案，不代表實際興建情形。',
 places=[['旭海',-100,-5000,12000],['牡丹鼻山',995,-3400,9000],['觀音鼻',1079,27,9000],['乾溪',200,-2250,8000],['塔瓦溪',100,800,8000],['南田',950,4400,12000],['太平洋',2700,-900,16000]],
 phases=[dict(k='now',n='現況',t='旭海到南田約 7 km 沒有公路貫通，往來須繞行縣道199甲、199 與台9線，約 32 km、64 分鐘。'),dict(k='org',n='原方案',los=0,t='91 年環評方案：沿牡丹鼻、觀音鼻兩處岬角新闢 12 m 寬濱海平面路，只有三號隧道。'),dict(k='con',n='施工期（變更後）',los=1,t='增設一、二號隧道，產生約 35 萬 m³ 剩餘土方，尖峰每小時衍生 82 PCU 工程車流。'),dict(k='op',n='營運期（變更後）',los=0,t='全線改 9 m 寬雙車道，岬角以隧道通過。安朔到旭海約 14 分鐘。')],ph0='op',
 themes=[dict(n='總覽',on=['dev','line','zone','lbl'],p=[7200,-6500,4800],t=[600,-900,0],ph=op),dict(n='牡丹鼻：隧道與原方案',on=['dev','line','zone','mov'],p=[3400,-3700,1150],t=[1000,-3250,40],ph=op),dict(n='觀音鼻',on=['dev','line','zone','mov'],p=[3900,-900,1500],t=[850,-250,60],ph=op),dict(n='原方案',on=['dev','line','zone','mov'],p=[3400,-3900,900],t=[1100,-3000,30],ph=al),dict(n='乾溪橋',on=['dev','line','mov','flow'],p=[1450,-2550,230],t=[GX[0],GX[1],10],ph=op),dict(n='塔瓦溪橋',on=['dev','line','mov','flow'],p=[1500,250,300],t=[TW[0],TW[1],10],ph=op),dict(n='施工期',on=['dev','line','mach','mov'],p=[1700,-4350,330],t=[T1[0][0],T1[0][1],20],ph=con),dict(n='施工空品',on=['line','imp','air'],p=[4200,-4800,2600],t=[900,-2600,0],im='tsp',ph=con),dict(n='噪音',on=['line','imp','nz'],p=[8600,-6500,6200],t=[300,0,0],im='nt',ph=con),dict(n='交通',on=['los','line'],p=[8200,-7500,6500],t=[0,-300,0],ph=con),dict(n='生態與古道',on=['ani','veg','line','lbl'],p=[2900,-2700,600],t=[1150,-1750,20],ph=op),dict(n='海岸水質與測站',on=['svy','line'],p=[7600,-6500,5200],t=[600,-900,0]),dict(n='監測計畫',on=['plan','line'],p=[7600,-6500,5200],t=[600,-900,0]),dict(n='開發前',on=['lbl'],p=[6500,-6000,4200],t=[600,-900,0],era=1)],
 cards=cd,objs=objs,los=los,losSrc='0980263A 表 2.4-2、2.4-3、2.4-7',losN='書件把全部工程車流同時指派到兩條路，屬最不利情境。差異分析沒有重做營運期服務水準，圖上營運期顯示現況值。',losT=None,losW=9,mets=mets,
 nzs=[dict(ph=op+al,l=[q[:2] for q in S1+S2],L10=65),dict(ph=op+al,l=[q[:2] for q in S4],L10=65),dict(ph=al,l=ORG1,L10=65),dict(ph=al,l=ORG2,L10=65),dict(ph=con,pts=[T1[0],T1[-1],T2[0],T2[-1],T3[-1]],Lw=112)],nzN='示意。營運期依書件「中心線外 30 m 日間約 60 dB(A)」換算 10 m 約 65 dB(A)，只算距離衰減，不含地形遮蔽。',
 air=dict(ph=con,src=[T1[0],T1[-1],T2[0],T2[-1]],note='示意。用高斯煙流畫此風向的相對濃度，不含地形影響，不是書件 ISCST3 結果。'),wd=20,
 movers=[dict(kind='car',p=NEW,n=14,v=14,s=2.2,lane=2.2,ph=op),dict(kind='car',p=OLD,n=14,v=14,s=2.2,lane=2.2,ph=al),dict(kind='truck',p=S1,n=3,v=8,s=2.2,lane=1.8,ph=con),dict(kind='truck',p=S2,n=3,v=8,s=2.2,lane=1.8,ph=con)],
 flows=[dict(p=c_.get('乾溪') ,n=14,v=.6,rad=5,col=0x9fe6ff,off=2) for c_ in []],
 ani=[dict(kind='bird',t='海岸鳥類（示意）',c=[1500,-1700],r=300,h=60,n=10,s=1,col=0xe9e4d8,card='b'),dict(kind='deer',t='陸域哺乳類（示意）',c=[560,-1500],r=130,h=0,n=5,s=2,col=0x8a5a3a,card='dr')],eco=[],
 facts=[dict(h='變更前後差異',tb=[['項目','原方案','變更後'],['隧道',['1 座','n'],['3 座','n']],['路堤寬',['12 m','n'],['9 m','n']],['隧道淨寬',['10.5 m','n'],['10.1 m','n']],['土方',['填 11,244 m³','n'],['挖約 35 萬 m³','n']],['預拌混凝土設備',['無','n'],['工地型','n']]],src='0980263A 表 1.2-1'),dict(h='觀景點美質評分',tb=[['觀景點','現況','施工','營運'],['乾溪出海口',sc('+4.3'),sc('+0.2'),sc('+4.0')],['塔瓦溪出海口',sc('+3.8'),sc('−0.7'),sc('+3.3')]],src='0980263A 表 2.8-3'),dict(h='保育類動物',bars=[['第一級',4],['第二級',26],['第三級',19]],u='種（環說紀錄與 4 季調查，含文獻紀錄）',t='第一級為遊隼、黃鸝、綠蠵龜、金龜。書件指出隧道開挖仍會造成森林片斷化，屬不可逆影響。',src='0980263A 2.7 節'),dict(h='施工排放量',bars=[['NOx',1.681],['CO',.842],['TSP',.517],['SOx',.163]],u='g/s',src='0980263A 2.3 節'),dict(h='隧道開挖與運輸',tb=[['工程','每日單向車次'],['棄運土方（半聯結車）',sc('34')],['噴凝土原料（卡車）',sc('17')],['其他路工建材（卡車）',sc('43')]],src='0980263A 表 2.4-4')],
 planP=P3[1:],planSrc='0980263A 表 3.2-2、3.2-3、圖 2.1-5',plan=[dict(k='空氣品質',i='TSP、PM10、CO、SO₂、NOx、氣象',f='每季 1 次',ph=['con','op'],pts=pl(RR)),dict(k='噪音振動',i='Lx、Lmax、Leq、L日、L晚、L夜、Lv10',f='每半年 1 次，含假日與非假日',ph=['con','op'],pts=[['南田社區活動中心',*NT],['旭海民宅',*XM]]),dict(k='河川水質',i='流量、溫度、pH、DO、BOD、COD、SS、氨氮、總油脂',f='施工每月、營運每季',ph=['con','op'],pts=[['乾溪橋址',*GX],['塔瓦溪橋址',*TW]]),dict(k='海域生態與水質',i='水溫、pH、鹽度、濁度、SS、浮游生物、魚類、底棲生物',f='每季 1 次',ph=['con','op'],pts=[['乾溪出海口',*SEA[4][1:]],['塔瓦溪出海口',*SEA[0][1:]]]),dict(k='文化資產',i='現場跟隨監看、地表採集',f='開挖期間每日',ph=con,pts=[['一號隧道南洞口',*T1[0]],['二號隧道南洞口',*T2[0]],['三號隧道北洞口',*T3[-1]]]),dict(k='隧道地質',i='收斂岩釘、沉陷觀測釘、洞口傾斜管與水位',f='由每日 1 次漸減到每月 1 次',ph=['con','op'],pts=[['一號隧道',*T1[len(T1)//2]],['二號隧道',*T2[len(T2)//2]],['三號隧道',*T3[len(T3)//2]]]),dict(k='路殺與生態廊道',i='路死動物物種與數量、廊道利用',f='第 1 年每月、之後每季',ph=op,pts=[['1～4 標平面路段',*R2[len(R2)//2]]]),dict(k='黃裳鳳蝶保育',i='幼蟲與馬兜鈴科食草普查、復育成效',f='每 2 個月 1 次',ph=['con','op'],pts=[['道路兩側 200 m',*R4[-3]]])],planN='水域生態 5 溪口與人工養灘（台東海岸）測站在圖幅外或位置不明，沒有標出。',
 eras=ERA,ln=dict(zone='原方案濱海平面路',veg='阿朗壹古道'),sea=[-.02,1,1,1],colH=620,colR=45,k=3,vs=2.2,far=30000)
print(SEA[:3]); case['flows']=[]
save(c,case)
