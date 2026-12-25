"""把細部（生物、車種、建築、剖面）加到各案 case.json。來源是 build/base/ 的原始版，重跑不會重複。"""
import json,math,sys,os,cv2,numpy as np
R='/home/claude/eia/'; SH='體型放大，位置與動作為示意。'
def rot(r,x,z): a=math.radians(r); return (x*math.cos(a)+z*math.sin(a), -(-x*math.sin(a)+z*math.cos(a)))
def at(c,r,x,z): d=rot(r,x,z); return [round(c[0]+d[0],1),round(c[1]+d[1],1)]
def cam(c,r,w,h,k=1.5,side=.25,up=.5): return dict(p=[*at(c,r,w*side,w*k),round(w*up+h*.3,1)],t=[*c,round(h*.42,1)])
F=lambda **k: dict(k='fish',**k)
SP=dict( # 外形參數：依各類群一般特徵設定
 吳郭魚=F(d=.42,w=.17,back='#6b7470',belly='#c9cdbf',bars=[9,'#4f5753'],dor=.13,tail='round'), 翼甲鯰=F(d=.2,w=.26,back='#4a4336',belly='#8a7a5e',spots='#26211a',dor=.2,low=.45,fin='#4a4336'), 食蚊魚=F(d=.24,w=.14,back='#8f9682',belly='#e4e6d8',tail='round',dor=.08), 彈塗=dict(k='mudskipper'), 海鯰=F(d=.23,w=.22,back='#59636b',belly='#e6e6e0',barb=1), 鯔=F(d=.22,w=.17,back='#66737a',belly='#eef0ec',dor=.1), 塘鱧=F(d=.21,w=.18,back='#4f3f2c',belly='#8f7a5a',tail='round',dor=.09), 鯽=F(d=.38,w=.16,back='#6f6a4a',belly='#d9d2b0',dor=.11), 石𩼧=F(d=.27,w=.14,back='#6d6a45',belly='#ded6b4',bars=[8,'#2f2f22'],dor=.12), 馬口鱲=F(d=.25,w=.13,back='#4f6f6a',belly='#f0dcc8',bars=[12,'#5fa3a8'],dor=.13,fin='#d98a5a'), 鬚鱲=F(d=.26,w=.14,back='#4a5f55',belly='#eadfc4',bars=[2.2,'#2f4660'],dor=.12,fin='#d9a05a'), 小鰾鮈=F(d=.18,w=.15,back='#8a7f5c',belly='#e6dfc4',spots='#4a432e',dor=.1), 吻鰕虎=F(d=.19,w=.18,back='#8a7350',belly='#d9c9a0',spots='#b0523a',tail='round',dor=.12), 鱨=F(d=.2,w=.19,back='#6a5a36',belly='#d9c890',barb=1), 棘魞=F(d=.24,w=.17,back='#6a7350',belly='#e0dcc0',spots='#3a4030',dor=.13), 鏟頷=F(d=.23,w=.15,back='#5f6f6a',belly='#e6e6d8',dor=.12), 高鬚魚=F(d=.33,w=.15,back='#7a7a52',belly='#e4dfbf',dor=.14,fin='#c96a4a'), 餐條=F(d=.2,w=.1,back='#7a8f94',belly='#f4f6f4',dor=.09), 線鱧=F(d=.17,w=.16,back='#4a4a30',belly='#a89f78',bars=[10,'#2a2a1c'],tail='round',dor=.08), 花鰍=F(d=.11,w=.1,back='#a8976a',belly='#e6dcb8',spots='#5a4c2c',tail='round',dor=.07), 鮀=F(d=.17,w=.16,back='#9a8a60',belly='#e4dcc0',spots='#5a5034',barb=1,dor=.1), 爬岩鰍=F(d=.13,w=.22,back='#6a6340',belly='#cfc49a',spots='#33301c',low=.3,dor=.09), 盤鳚=F(d=.16,w=.16,back='#5a4c3a',belly='#a8987a',bars=[9,'#3a3024'],tail='round',dor=.12,low=.5),
 沼蝦=dict(k='shrimp',back='#8f9a78',claw=1),米蝦=dict(k='shrimp',back='#a8b08a'),對蝦=dict(k='shrimp',back='#5f7a72'),
 弧邊=dict(k='crab',back='#4a4f3a',claw='#d9603a',w=.55,sq=1,fid=1),清白=dict(k='crab',back='#e9e6da',claw='#f4efe0',w=.5,sq=1,fid=1),厚蟹=dict(k='crab',back='#6f7a4a',claw='#c9b06a',w=.55,sq=1),大眼蟹=dict(k='crab',back='#7a6a50',claw='#8fb0c9',w=.75,sq=1),梭子蟹=dict(k='crab',back='#8a9a6a',claw='#7f8f8a',w=.9,pts=1,swim=1,dots='#b3261e'),拳蟹=dict(k='crab',back='#9aa3a0',claw='#c9c4b0',w=.42),方蟹=dict(k='crab',back='#3f4f42',claw='#b98a6a',w=.55,sq=1),管鬚蟹=dict(k='crab',back='#c9b08a',claw='#d9c4a0',w=.34),
 福壽螺=dict(k='snail',back='#7a5f38',c2='#4f3c22',tall=.25,turn=4),田螺=dict(k='snail',back='#5f5a3a',tall=.45),瘤蜷=dict(k='snail',back='#4a3f2c',c2='#6f6044',tall=.95,turn=8),椎實螺=dict(k='snail',back='#b09a62',tall=.35,turn=4),筍螺=dict(k='snail',back='#d9b98a',c2='#a8794a',tall=1.3,turn=10),玉黍螺=dict(k='snail',back='#5f6f7a',c2='#b0b8b4',tall=.4),蜑螺=dict(k='snail',back='#d9d4c0',c2='#3a3a3a',tall=.12,turn=3),芋螺=dict(k='snail',back='#c98a5a',c2='#f0dcc0',tall=.7,turn=6),笠螺=dict(k='limpet'),簾蛤=dict(k='clam'),馬珂蛤=dict(k='clam',back='#e6dcc0',c2='#c9b48a'),海筆=dict(k='seapen'),綠藻=dict(k='weed'),滸苔=dict(k='weed',back='#8fc04a',c2='#5f9a34'),珊瑚=dict(k='coral'),茗荷=dict(k='goose'))
def it(t,sp,L,n,rows,src,note='',**k):
    d=dict(SP[sp]); y=k.pop('y',None) or ('swim' if d['k']=='fish' else 'bed'); return dict(d,t=t,L=L,n=n,y=y,card=dict(t=t,rows=rows,note=(note+' ' if note else '')+SH,src=src),**k)
def tank(c,r,items,card,**k): return dict(k='aqua',ty='tank',c=c,r=r,items=items,card=card,**k)
def cut(m,c,r,s,card,**k): return dict(k='cut',ty='cut',m=m,c=c,r=r,s=s,card=card,**k)
def hero(m,c,r=0,s=1,card=None,a=None,**k): return dict(ty='hero',m=m,c=c,r=r,s=s,a=a or {},**({'card':card} if card else {}),**k)
Q=lambda **k: dict(k='quad',**k)
AN=dict(山羌=Q(back='#8a5a34',belly='#c9a77a',leg=.4,th=.15,neck=.2,head=.08,tail=.08,ear=.06,horn=.1),食蟹獴=Q(back='#6f675a',leg=.17,th=.11,neck=.12,na=.35,head=.075,sn=.09,tail=.42,ta=-.1,ear=.025),白鼻心=Q(back='#7a6a58',leg=.17,th=.12,neck=.12,na=.4,head=.08,face='#3a322c',tail=.45,ta=-.2,ear=.035),羊駝=Q(back='#e6d9c0',leg=.42,th=.21,neck=.5,na=1.35,head=.1,sn=.07,tail=.1,ta=.3,ear=.07,fl=1.1),獼猴=dict(k='macaque'),穿山甲=dict(k='pangolin'),食蛇龜=dict(k='turtle'),
 琵鷺=dict(k='wader',spoon=1,face='#15181a',leg=.4),小白鷺=dict(k='wader',leg=.45,neck=.36),鸚鵡=dict(k='perch',back='#2f8f4f',belly='#7fc24f',head='#c9352b',wing='#2b5fa8',tail='#c9352b',bill='#e6dcc8'),鸚鵡2=dict(k='perch',back='#e0b22a',belly='#f0d060',head='#e0b22a',wing='#2f7f4f',tail='#2b5fa8'),陸禽=dict(k='perch',back='#6a4a30',belly='#a8794a',head='#3a5f7a',tail='#4a3424',crest='#c9352b'),蜥蜴=dict(k='lizard'),蛇=dict(k='snake'))
def ani(t,sp,c,r,n,ln,rows,src,note='',h=0,**k): return dict(kind='beast',fa=AN[sp],t=t,c=c,r=r,h=h,n=n,len=ln,card=dict(t=t.replace('（示意）',''),rows=rows,note=(note+' ' if note else '')+'位置、數量與大小為示意。',src=src),**k)
class Case:
    def __init__(s,i): s.i=i; s.c=json.load(open(f'{R}build/base/{i}.json')); s.O=s.c['objs']; s.b=json.load(open(f'{R}build/base/{i}.bldg.json')); s.x=s.c['xf']
    def th(s,n,on,cm,ph=None,after=None,**k):
        t=dict(n=n,on=on,**cm,**k)
        if ph: t['ph']=ph
        T=s.c['themes']; T.insert(next((j+1 for j,q in enumerate(T) if q['n']==after),len(T)),t)
    def on(s,n,*ks):
        for t in s.c['themes']:
            if t['n'] in (n if isinstance(n,(list,tuple)) else [n]): t['on']+= [k for k in ks if k not in t['on']]
    def find(s,t): return next(o for o in s.O if o.get('t')==t)
    def drop(s,p,r): s.b=[b for b in s.b if math.dist([sum(q[j] for q in b['p'])/len(b['p']) for j in(0,1)],p)>r]
    def mov(self,**k): self.c['movers'].append(k)
    def moto(s,idx,f=.8,**k):
        for j in idx:
            m=s.c['movers'][j]; a=dict(m,kind='moto',n=max(2,round(m['n']*f)),lane=m.get('lane',3)+2.2,v=m.get('v',12)*.8,**k); a.pop('card',None); s.c['movers'].append(a)
    def water(s,c,rad,n=1,edge=10,road=0):
        rp=[q for r in json.load(open(f'{R}app/cases/{s.i}/roads.json')) for q in r['p']] if road else []
        m=cv2.imread(f'{R}app/cases/{s.i}/mask.png',0); h,w=m.shape; x=s.x; px=lambda e,n_:(int((e-x['mapE0'])/(x['mapE1']-x['mapE0'])*w),int((x['mapN0']-n_)/(x['mapN0']-x['mapN1'])*h)); D=cv2.distanceTransform((m>127).astype('uint8'),cv2.DIST_L2,5)*(x['mapE1']-x['mapE0'])/w
        o=[]
        for q in sorted(((c[0]+a,c[1]+b) for a in range(-rad,rad+1,6) for b in range(-rad,rad+1,6)),key=lambda q:math.dist(q,c)):
            u,v=px(*q)
            if 0<=u<w and 0<=v<h and D[v,u]>edge and all(math.dist(q,z)>edge*2.4 for z in o) and not any(math.dist(q,z)<road for z in rp): o.append([round(q[0],1),round(q[1],1)])
            if len(o)>=n: break
        return o
    def save(s): json.dump(s.c,open(f'{R}app/cases/{s.i}/case.json','w'),ensure_ascii=False,separators=(',',':')); json.dump(s.b,open(f'{R}app/cases/{s.i}/buildings.json','w'),separators=(',',':')); print('enrich',s.i,len(s.O),os.path.getsize(f'{R}app/cases/{s.i}/case.json')//1024,'KB')
C={}
def case(i):
    def d(f): C[i]=f
    return d

@case('0910462A')
def _(s):
    src='0980263A 2.7 節、表 2.7-7～2.7-9'; sh=[1290,60]
    def sea(c): # 往海側推到水面上
        w=s.water(c,420,1,45); return w[0] if w else c
    a=sea([1500,330]); b=sea([1640,-3550]); d=sea([1700,-1500]); r=65
    G1=tank(a,r,[it('顆粒玉黍螺','玉黍螺',2.1,26,[['觀音鼻頁岩潮間帶','優勢種'],['聚集密度','底棲生物合計可達 40 個體/m² 以上']],src,y='rock',at=[.55,.95]),it('四指唇盤鳚','盤鳚',5.2,7,[['紀錄','潮間帶唯一觀察到的魚類，集中在大型頁岩處']],src,y='rock',at=[.45,.8]),it('白紋方蟹','方蟹',4.2,8,[['紀錄','觀音鼻頁岩潮間帶聚集']],src,y='rock',at=[.3,.85]),it('花笠螺','笠螺',2.4,14,[['紀錄','觀音鼻與測站 A4 都有']],src,y='rock',at=[.35,.8]),it('蜑螺','蜑螺',2,14,[['名錄','白肋蜑螺、玉女蜑螺、石蜑螺、花斑蜑螺']],src,y='rock',at=[.4,.85])],dict(t='觀音鼻頁岩潮間帶',rows=[['底質','大型頁岩岩塊'],['密度','可達 40 個體/m² 以上'],['優勢種','顆粒玉黍螺']],note='書件說明此區不在測站範圍內。放大示意。',src=src),bed='shale',rocks=5,wl=.42,s=2.6,t='觀音鼻頁岩潮間帶（放大）',lh=92)
    G2=tank(b,r,[it('條石髮','綠藻',3.4,26,[['測站 A4 覆蓋率','35.96%'],['說明','石蓴科，覆蓋率最高']],src,y='rock',at=[.2,.95]),it('滸苔','滸苔',2.8,18,[['測站 A4 覆蓋率','20.00%']],src,y='rock',at=[.2,.95]),it('絨毛近方蟹','方蟹',4,4,[['測站 A4','1 隻／1.25 m²']],src,y='rock',at=[.2,.7]),it('花笠螺','笠螺',2.4,6,[['測站 A4','1 個／1.25 m²']],src,y='rock',at=[.3,.8]),it('白肋蜑螺','蜑螺',2.1,6,[['測站 A4','1 個／1.25 m²']],src,y='rock',at=[.3,.8]),it('隆起珊瑚礁','珊瑚',5,9,[['位置','牡丹鼻海岸少量，低潮時露出']],'0980263A 2.1 節')],dict(t='牡丹鼻珊瑚礁岩（測站 A4）',rows=[['藻類覆蓋率','60.93%'],['底棲密度','2.4 個體/m²'],['歧異度','1.58，四個潮間帶測站最高']],note='放大示意，數量比實際採樣多。',src=src),bed='reef',rocks=4,wl=.62,s=2.6,t='牡丹鼻礁岩 A4（放大）',lh=92)
    G3=tank(d,r,[it('赫氏管鬚蟹','管鬚蟹',4.6,2,[['測站 B3（水深 15 m）','1 隻']],src),it('花錦芋螺','芋螺',4,2,[['測站 B3（水深 15 m）','1 個']],src),it('鵝茗荷','茗荷',5,4,[['測站 A2','4 個，附著在漂流物上']],src)],dict(t='近海沙質海底（測站 B3）',rows=[['水深','15 m'],['底棲生物','很少，為典型淺海沙質種類'],['魚類','海域測站沒有捕獲']],note='放大示意。',src=src),bed='sand',s=2.6,t='近海沙底 B3（放大）',lh=92)
    s.O+=[G1,G2,G3]
    s.O.append(cut('tunnel',[1560,-3860],35,5,dict(t='隧道剖面（示意）',rows=[['路面淨寬','10.1 m（原方案 10.5 m）'],['一號隧道','1,200 m'],['二號隧道','750 m'],['三號隧道','1,728 m']],note='岩栓、通風機與照明為一般做法示意。',src='0980263A 1.2.1、1.2.2 節'),t='隧道剖面（放大示意）',lh=100))
    s.c['ani']=[a for a in s.c['ani'] if a['kind']=='bird']; S='0980263A 2.7 節'
    s.c['ani']+=[ani('山羌','山羌',[790,-1790],16,4,9,[['保育等級','第三級'],['紀錄','目擊或聽到叫聲']],S),ani('食蟹獴','食蟹獴',[850,-1840],13,4,7.5,[['保育等級','第二級'],['紀錄','目擊或聽到叫聲']],S),ani('白鼻心','白鼻心',[760,-1840],12,3,7.5,[['保育等級','第三級'],['紀錄','目擊或聽到叫聲']],S),ani('台灣獼猴','獼猴',[835,-1760],15,7,5,[['保育等級','第三級'],['紀錄','目擊或聽到叫聲']],S,still=1),ani('穿山甲','穿山甲',[800,-1865],10,2,7,[['保育等級','第二級']],S),ani('食蛇龜','食蛇龜',[875,-1880],9,3,4.5,[['保育等級','第二級']],S)]
    s.th('潮間帶與近海',['aqua','mov'],cam(a,r,60*2.6,26*2.6),['op'],'生態與古道'); s.th('牡丹鼻礁岩',['aqua'],cam(b,r,60*2.6,26*2.6),['op'],'潮間帶與近海'); s.th('隧道剖面',['cut','dev','mov'],cam([1560,-3860],35,32*5,16*5,1.7),['op'],'牡丹鼻礁岩')
    for t in s.c['themes']:
        if t['n']=='生態與古道': t.update(p=[905,-1965,62],t=[815,-1815,2])
    s.moto([0,1],.5)

@case('1010121A')
def _(s):
    src='1010121A 6.3 節（大林電廠近海，民國 100 年兩次調查）'; w=s.water([-250,-1950],500,1,50)[0]
    s.O.append(tank(w,15,[it('海仙人掌海筆','海筆',5,22,[['第二次調查','328 隻，數量最多'],['其中測站 B','309 隻']],src,sink=.05),it('海星小簾蛤','簾蛤',2.4,14,[['第二次調查','44 隻'],['其中測站 A','21 隻，優勢種']],src,sink=.1),it('紅星梭子蟹','梭子蟹',5,5,[['第二次測站 A','13 隻'],['說明','經濟漁獲']],src,walk=1),it('花筍螺','筍螺',2.8,8,[['第一次測站 A','18 隻，優勢種']],src),it('長螯拳蟹','拳蟹',4,6,[['第二次測站 A','13 隻']],src,walk=.6),it('日本馬珂蛤','馬珂蛤',2.4,8,[['第二次測站 A','13 隻']],src,sink=.1),it('草對蝦','對蝦',5,5,[['說明','經濟漁獲，數量列在附錄']],src,walk=1)],dict(t='大林近海海底',rows=[['第一次','底棲動物 4 門'],['第二次','6 門 25 科 31 種'],['優勢種','海仙人掌海筆、海星小簾蛤']],note='測站位置沒有座標，放在園區外海面示意。',src=src),bed='sand',s=2.4,t='近海海底生物（放大）',lh=85))
    s.th('海底生物',['aqua','dev','mov'],cam(w,15,60*2.4,26*2.4),['op','pi'],'候鳥與綠帶'); P=['op','pi']; note='貨櫃、堆高機與停靠車輛為示意。'; cd=dict(t='貨櫃與裝卸（示意）',rows=[['事業內容','貿易、倉儲、物流、貨櫃（物）']],note=note,src='1010121A 第四章')
    sheds=[o for o in s.O if o.get('st')=='shed']
    for j,o in enumerate(sheds):
        n=max(2,int(o['w']//9)); D=o['d']/2
        for q in range(n):
            if (q*7+j*3)%3==0: s.O.append(dict(k='mov',ty='veh',m='semi',c=at(o['c'],o['r'],-o['w']/2+(q+.5)*o['w']/n,D+11.5),r=o['r'],ph=P,card=cd))
    for c,r,nx,nz in[([-470,-1330],-38,4,6),([-330,-1290],36,5,5),([120,-1600],43,5,6),([-720,-1260],33,3,8)]: s.O.append(dict(ty='stacks',c=c,r=r,nx=nx,nz=nz,hi=4,ph=P,card=cd))
    for c,r in[([-395,-1330],-38),([-250,-1330],36),([185,-1640],43),([-690,-1300],33)]:
        p=[at(c,r,*q) for q in[(-26,-9),(26,-9),(26,9),(-26,9),(-26,-9)]]; s.mov(kind='forklift',p=p,n=4,v=3,s=1.4,lane=0,two=0,ph=P,card=cd)
    s.th('倉庫與裝卸',['dev','line','mov','veg'],dict(p=[*at([-473.6,-1393.4],-38,-60,175),75],t=[*at([-473.6,-1393.4],-38,10,60),4]),P,'廠區')
    o=s.find('服務中心'); s.O+=[dict(k='mov',ty='parked',c=at(o['c'],o['r'],0,34),r=o['r'],nx=18,ny=2,gap=5.4,f=.7,ph=P),dict(k='mov',ty='crowd',c=at(o['c'],o['r'],0,20),r=o['r'],n=14,w=40,d=10,ph=P)]
    s.moto([1],1.1); s.mov(kind='bus',p=s.c['movers'][1]['p'],n=2,v=10,s=2.4,lane=5)

@case('1100102A')
def _(s):
    src='1100102A 表 6.4-26（108.09～110.7 四季合計）'; w=s.find('澐水溪攔河堰'); c,r=[6724.6,2577.5],-58
    from kit import Case as K,hzf; zz=hzf(K('1100102A'))(*c)+1.2
    w.update(ty='hero',c=c,r=r,m='weir',s=1,a={},y=round(zz,1),lh=22,card=dict(t='澐水溪攔河堰',rows=[['堰軸長','約 35 m'],['堰頂高程','EL.143.75 m'],['下游護坦','階梯式格框，四階 EL.143.25～141.75 m'],['排砂道閘門','3.5 × 3 m'],['進水口閘門','4.5 × 2 m 共 5 門'],['取水深度','0.75 m']],note='依圖 5.3-3 比例建模。書件說明設計階段會再調整；魚道型式還沒有圖說，所以沒有畫。',src='1100102A 5.3.2 節、圖 5.3-3'))
    f='1100102A 6.4 節'; W='攔河堰測站'
    t1=at(c,r,0,110); X=[it('粗首馬口鱲','馬口鱲',6.5,9,[[W,'27 隻次'],['特有性','台灣特有種']],src),it('明潭吻鰕虎','吻鰕虎',4.6,7,[[W,'19 隻次'],['特有性','台灣特有種']],src,y='bed',walk=1.2),it('臺灣石魚賓','石𩼧',6.5,7,[[W,'18 隻次'],['特有性','台灣特有種']],src),it('臺灣鬚鱲','鬚鱲',6,5,[[W,'11 隻次'],['特有性','台灣特有種']],src),it('高身小鰾鮈','小鰾鮈',4.6,5,[[W,'11 隻次'],['特有性','台灣特有種']],src,lv=.15),it('短臀擬鱨','鱨',6,3,[[W,'6 隻次'],['特有性','台灣特有種']],src,lv=.1),it('鯽','鯽',6,3,[[W,'5 隻次']],src),it('瘤蜷','瘤蜷',2,16,[[W,'55 個']],f),it('臺灣椎實螺','椎實螺',2,14,[[W,'51 個']],f),it('粗糙沼蝦','沼蝦',4.6,8,[[W,'48 隻次']],f,walk=1),it('假鋸齒米蝦','米蝦',3,6,[[W,'15 隻次'],['特有性','台灣特有種']],f,walk=1)]
    s.O.append(tank(t1,r,X,dict(t='澐水溪攔河堰測站的水生生物',rows=[['魚類','7 種 97 隻次'],['蝦蟹螺貝','4 種 169 個次'],['保育類','無']],note='依書件四季數量的相對多寡擺放。',src=src),w=84,d=34,h=30,bed='gravel',s=.9,t='攔河堰測站水生生物（放大）',lh=42))
    s.th('溪流生物',['aqua','dev'],cam(t1,r,84*.9,30*.9),['op'],'攔河堰')
    for t in s.c['themes']:
        if t['n']=='攔河堰': q=cam(c,r,70,16,1.5,.6,.72); t.update(p=q['p'],t=q['t']); t['on']=[k for k in t['on'] if k!='flow']
    m=dict(t='水庫清淤（示意）',rows=[['方式','水力排砂與陸挖'],['清淤量','約 740 萬 m³'],['期程','預計 7 年']],src='1100102A 第五章')
    for q,a in[([2050,-30],20),([2150,-90],150),([1980,-140],250),([2230,20],80)]: s.O.append(dict(k='mach',ty='veh',m='excav',c=q,r=a,s=6,ph=['con','cr'],card=m))
    s.moto([1],.6)

@case('0980101A')
def _(s):
    src='0980101A 6.4 節（兩季調查，隻數未列在本文）'; g=s.find('集水廊道（一階段）') if any(o.get('t')=='集水廊道（一階段）' for o in s.O) else None
    a=[1010,4350]; b=[-250,4700]; st=lambda n:[['紀錄測站',n]]; E=lambda t,sp,L,n,q,**k:it(t,sp,L,n,q,src,**k); sp1=['台灣特有種']
    T1=tank(a,-25,[E('粗首鱲','馬口鱲',6.2,6,st('集水工場址、高樹大橋')+[['特有性','台灣特有種']]),E('高體高鬚魚','高鬚魚',5.4,5,st('集水工場址')+[['分布','局部普遍']]),E('鯽魚','鯽',6,4,st('集水工場址')),E('餐條','餐條',5,6,st('集水工場址')),E('雜交尼羅魚','吳郭魚',7,5,st('集水工場址、高樹大橋、里港大橋')),E('琵琶鼠','翼甲鯰',6.8,3,st('集水工場址'),y='bed',walk=.5),E('線鱧','線鱧',8,2,st('集水工場址'),lv=.12),E('大肚魚','食蚊魚',2.8,8,st('集水工場址'),lv=.8),E('福壽螺','福壽螺',3,6,st('集水工場址、南華大橋')),E('台灣椎實螺','椎實螺',2.2,8,st('集水工場址'))],dict(t='集水工場址測站',rows=[['魚類','5 科 8 種'],['底棲','2 科 2 種']],note='每種畫的數量是示意。',src=src),w=84,d=34,h=30,s=4,t='集水工場址水生生物（放大）',lh=170)
    T2=tank(b,-25,[E('高身鏟頷魚','鏟頷',7.4,5,st('高樹大橋')+[['特有性','台灣特有種'],['分布','局部普遍']]),E('台灣鏟頷魚','鏟頷',6.6,5,st('高樹大橋')),E('粗首鱲','馬口鱲',6.2,5,st('高樹大橋')),E('花鰍','花鰍',4.8,5,st('高樹大橋'),y='bed',walk=.8),E('何氏棘魞','棘魞',7,3,st('南華大橋、里港大橋')+[['特有性','台灣特有種']]),E('日本沼蝦','沼蝦',5,6,st('高樹大橋、里港大橋'),walk=1)],dict(t='高樹大橋測站',rows=[['魚類','3 科 5 種'],['訪查','居民表示魚類數量稀少']],note='何氏棘魞記錄在南華大橋與里港大橋，一併放在這裡。',src=src),s=4,t='高樹大橋水生生物（放大）',lh=150)
    gc=[560,3950]; pc=[330,3480]
    s.O+=[T1,T2,cut('gallery',gc,-25,10,dict(t='集水廊道剖面',rows=[['廊道','淨寬 1.2 m、淨高 2.4 m'],['壁孔','直徑 25 mm'],['濾料由外到內','粗砂細礫 1.0 m、中礫 0.7 m、粗礫 0.7 m'],['覆土','原河床料回填，約河床下 9 m']],note='依圖 5.3.1-2、5.3.1-3 建模，覆土厚度縮短。水滴示意河水滲入廊道。',src='0980101A 5.3.1 節'),t='集水廊道剖面（放大）',lh=190),cut('pump',pc,-25,8,dict(t='分水設施內部（示意）',rows=[['構造','地上控制室、地下三層'],['抽水泵','400 HP，第一階段 2 台（含備用），第二階段加 1 台'],['導水管','1.2 × 1.8 m，長約 45 m']],note='內部配置為示意。',src='0980101A 5.3.1 節'),t='分水設施剖面（示意）',lh=170)]
    s.th('水下怎麼取水',['cut','dev'],cam(gc,-25,24*10,16*10,2),['o2'],'集水工'); s.th('溪流生物',['aqua'],cam(a,-25,84*4,30*4),['o2'],'生態'); s.th('分水設施',['cut','dev'],cam(pc,-25,20*8,14*8,2),['o2'],'水下怎麼取水')
    s.moto([0],1); s.mov(kind='bus',p=s.c['movers'][0]['p'],n=3,v=11,s=5,lane=5)

@case('1010011N')
def _(s):
    y0=176.7; s.O[:]=[o for o in s.O if not(o.get('y') and o['ty'] in('box','cyl'))]; r=-38
    h=hero('hotel',[434,-229],r,.86,dict(t='遊客服務中心（旅店）',rows=[['樓層','5 層'],['1 樓','遊客休憩、餐飲、旅遊諮詢'],['2 樓','辦公廳，景觀窗與紋路彩繪'],['3 樓','套房，外有陽台、躺椅與綠色遮陽傘'],['4 樓','套房與用餐區，配合屋頂造型'],['5 樓','景觀天台']],note='依書件的文字說明與現場照片做外形。立柱與紋帶是自行設計的幾何圖樣，沒有複製原有的圖騰彩繪。',src='1010011N 5.2.5 節'),y=y0,t='遊客服務中心（3～4 樓為旅店）',hot=1,lh=32); s.O.insert(0,h)
    src='1010011N 6.3 節（兩季調查，隻數列在附錄）'; w=(s.water([420,40],420,1,26,48) or [[150,150]])[0]
    e=[['特有性','台灣特有種']]; s.O.append(tank(w,-150,[it('粗首鱲','馬口鱲',6.5,9,[['紀錄','第一季優勢種']]+e,src),it('台灣馬口魚','鬚鱲',6.2,5,e,src),it('何氏棘魞','棘魞',7,4,e,src),it('中間鰍鮀','鮀',4.8,4,e,src,y='bed',walk=.8),it('台灣間爬岩鰍','爬岩鰍',4.6,5,e,src,y='bed',walk=.5),it('大和沼蝦','沼蝦',5,5,[['紀錄','兩季有發現']],src,walk=1),it('粗糙沼蝦','沼蝦',4.6,5,[['紀錄','兩季有發現']],src,walk=1)],dict(t='隘寮溪水生生物',rows=[['魚類','3 科 6 種，其中特有種 5 種'],['蝦類','2 種'],['保育類','無']],note='第 6 種魚的名稱只列在附錄，沒有畫。',src=src),s=.9,t='隘寮溪水生生物（放大）',lh=34))
    s.th('溪流生物',['aqua','dev'],cam(w,-150,54,24),None,'生態與邊坡')
    f=lambda x,z:at([434,-229],r,x,z); s.O+=[dict(k='mov',ty='crowd',c=f(4,17),r=r,n=16,w=48,d=9),dict(k='mov',ty='veh',m='bus',c=f(20,29),r=r+90),dict(k='mov',ty='veh',m='bus',c=f(-4,29),r=r+90),dict(k='mov',ty='parked',c=f(44,27),r=r,nx=7,ny=1,f=.8)]
    for t in s.c['themes']:
        if t['n']=='旅店': q=cam(at([434,-229],r,-7,0),r,78,20,1.15,-.42,.3); t.update(p=q['p'],t=q['t'])
    s.moto([0,2],.8)

@case('1130601A')
def _(s):
    src='1130601A 表 6.3.2-1、6.3.2-2（112 年 3、6 月，三站合計）'; w=(s.water([-1500,1450],600,1,30) or [[-1500,1450]])[0]; m=(s.water([-2100,1150],700,1,30) or [[-2100,1150]])[0]
    n=lambda k,u='隻次':[['兩季合計',f'{k} {u}']]
    s.O+=[tank(w,150,[it('雜交吳郭魚','吳郭魚',7,13,n(32)+[['說明','魚類中最多']],src),it('豹紋翼甲鯰','翼甲鯰',7,5,n(10),src,y='bed',walk=.5),it('食蚊魚','食蚊魚',2.8,9,n(9),src,lv=.85),it('斑海鯰','海鯰',7,3,n(5),src,lv=.12),it('鯔','鯔',7,4,n(4),src),it('褐塘鱧','塘鱧',5.4,3,n(5),src,y='bed',walk=.5),it('日本沼蝦','沼蝦',4.8,7,n(14),src,walk=1),it('福壽螺','福壽螺',3,6,n(11),src)],dict(t='魚寮溪水生生物',rows=[['魚類','15 科 19 種 104 隻次'],['蝦蟹螺貝','9 科 16 種 148 隻次'],['保育類、特有種','無']],note='測站為魚寮溪中游、下游與公館排水。',src=src),w=74,bed='mud',s=1.7,t='魚寮溪水生生物（放大）',lh=62),
     tank(m,150,[it('清白招潮蟹','清白',4.2,16,n(35)+[['說明','蝦蟹螺貝中最多']],src,walk=1),it('弧邊管招潮蟹','弧邊',4.4,11,n(23),src,walk=1),it('臺灣厚蟹','厚蟹',4.8,8,n(16),src,walk=.7),it('萬歲大眼蟹','大眼蟹',4.4,5,n(9),src,walk=1),it('大彈塗魚','彈塗',10,6,n(7),src,y='bed',walk=1.6)],dict(t='泥灘地的蟹類與彈塗魚',rows=[['招潮蟹','兩種合計 58 隻次'],['大彈塗魚','7 隻次']],note='退潮後的泥灘示意。',src=src),bed='mud',wl=.03,h=22,s=1.7,slope=3,t='泥灘地生物（放大）',lh=52)]
    t0=s.find('1 號')['c']; nc=[t0[0]+190,t0[1]-60]; s.O.append(cut('nacelle',nc,140,3.2,dict(t='機艙剖面（示意）',rows=[['單機容量','4.26 MW'],['葉片直徑','138.3 m'],['輪轂高度','81～99 m'],['耐風','IEC Class 1A，每秒 70 m']],note='機艙內部是一般風機的構造示意，書件沒有內部圖。',src='1130601A 表 5.2-2'),t='機艙剖面（放大示意）',lh=62))
    s.th('溪流與泥灘生物',['aqua','dev','ani'],cam(w,150,74*1.7,26*1.7),['op'],'鳥類'); s.th('泥灘蟹類',['aqua','dev','ani'],cam(m,150,60*1.7,20*1.7,1.3),['op'],'溪流與泥灘生物'); s.th('大彈塗魚',['aqua','dev','ani'],dict(p=[*at(m,150,30,50),32],t=[*at(m,150,27,0),9]),['op'],'泥灘蟹類'); s.th('機艙剖面',['cut','dev'],dict(p=[*at(nc,140,95,40),52],t=[*nc,30]),['op'],'風機近景')
    b=(s.water([-1700,250],600,1,14) or [[-1700,250]])[0]; s.c['ani'].append(ani('黑面琵鷺','琵鷺',b,28,6,6.5,[['名錄','審查附件的鳥類名錄列有，瀕臨絕種（I）'],['居留狀態','冬候鳥、過境鳥']],'1130601A 審查意見附表',still=1)); s.c['ani'].append(ani('小白鷺','小白鷺',[b[0]+60,b[1]+30],30,5,5.5,[['名錄','審查附件的鳥類名錄列有']],'1130601A 審查意見附表',still=1))
    pw=s.water([-1450,350],900,14,16); s.th('魚塭水車',['boat','dev','ani'],dict(p=[*at(pw[0],(pw[0][0]*7)%180,5,15),7],t=[*pw[0],1]),None,'鳥類')
    for q in pw: s.O.append(hero('paddle',q,(q[0]*7)%180,1.6,dict(t='魚塭水車（示意）',rows=[],note='魚塭位置取自地圖水域，水車為示意。'),k='boat'))
    s.on(['總覽','風機近景','鳥類'],'boat')
    for t in s.c['themes']:
        if t['n']=='鳥類': t.update(p=[b[0]-70,b[1]-150,48],t=[b[0]+25,b[1]+20,6]); t['on']=[k for k in t['on'] if k!='shad']; s.moto([1,2],.7)

@case('1050171X')
def _(s):
    P=['op','fe']; src='1050171X 表 5.3-1～5.3-3'; r=-52; mc=s.find('多功能服務中心')['c']; i=next(j for j,o in enumerate(s.O) if o.get('st')=='gable' and o['w']==44); s.O.pop(i)
    rc=[278.1,-623.3]; y=64.9
    s.O+=[hero('resto',[272.1,-569.8],r-180,1,dict(t='特色餐廳',rows=[['特色','用餐時可以看到動物活動'],['位置','緊鄰熱帶雨林區']],note='依圖 5.3-3 的示意剖面做外形。',src=src),y=y,ph=P,t='特色餐廳',lh=20,far=900),hero('rain',rc,20,.92,dict(t='熱帶雨林區',rows=[['上層','鸚鵡等禽鳥'],['中層','羌等草食獸'],['底層','爬蟲類、陸棲禽鳥']],note='複層混養的示意。',src=src),y=y-1,ph=P),
      hero('gate',at(mc,r,-6,30),r,1,dict(t='入口、售票亭及商店',rows=[['功能','買票、選購周邊商品']],note='外形為示意。',src=src),ph=P,t='入口與售票亭',lh=12,far=700),hero('aviary',[205,-880],0,.9,dict(t='鳥園',rows=[['步道','利用凹谷地形設斜坡步道'],['鳥類','溫和鳥群']],note='依圖 5.3-4 的示意做外形，位置依中區範圍推定。',src=src),ph=P,t='鳥園',lh=34,far=1200),dict(ty='aviary',c=[205,-880],w=52,d=52,h=26,r=0,ph=P,card=dict(t='鳥園網籠（示意）',rows=[],src=src))]
    for q in[[292,-770],[262,-735]]: s.O.append(hero('cart',q,40,1.3,dict(t='移動式餐車',rows=[['販售','飲料、熱食及紀念品']],src=src),ph=P))
    s.O+=[dict(k='mov',ty='crowd',c=at(mc,r,-4,24),r=r,n=22,w=40,d=14,ph=P),dict(k='mov',ty='crowd',c=[205,-850],n=14,w=26,d=12,ph=P),dict(k='mov',ty='crowd',c=[285,-762],n=10,w=22,d=12,ph=P)]
    for a in s.c['ani']:
        if '羊駝' in (a.get('t') or ''): a.update(kind='beast',fa=AN['羊駝'],len=4.6)
        elif '原生動物' in (a.get('t') or ''): a.update(kind='beast',fa=AN['山羌'],len=4)
    R=lambda t,sp,c,rd,n,l,row,h=0,**k:dict(ani(t,sp,c,rd,n,l,[row],src,h=h,ph=P,**k),far=260)
    s.c['ani']+=[R('鸚鵡（上層）','鸚鵡',rc,14,6,2.4,['分層','上層'],10,still=1),R('','鸚鵡2',rc,13,5,2.2,['分層','上層'],8,still=1),R('羌（中層）','山羌',rc,13,5,3.4,['分層','中層']),R('陸棲禽鳥（底層）','陸禽',rc,12,6,1.7,['分層','底層']),R('爬蟲類（底層）','蜥蜴',rc,11,5,2.4,['分層','底層'],still=1),R('','蛇',rc,10,3,2.6,['分層','底層'],still=1),R('鳥園鳥類','鸚鵡2',[205,-880],15,8,2.4,['說明','種類為示意'],9,still=1)]
    s.th('熱帶雨林三層',['dev','ani','veg'],dict(p=[*at(rc,-20,6,44),17],t=[*rc,6]),P,'服務中心'); s.th('鳥園',['dev','ani','veg','mov','line'],dict(p=[250,-955,46],t=[205,-880,10]),P,'熱帶雨林三層'); s.moto([0],.8,ph=None); s.c['movers'][-1].pop('ph',None)
    s.on('服務中心','cut')

@case('1060091N')
def _(s):
    P=['op']; r=-137.5; T=s.find('醫療大樓'); c0=[490.5,486.4]; W=[z for z in s.O if z['ty']=='rib' and z.get('w')==9]
    n=0
    for z in W:
        a,b=z['p']; L=math.dist(a,b); k=int(L//2.6); n+=k; s.O.append(dict(k='mov',ty='parked',c=[(a[0]+b[0])/2,(a[1]+b[1])/2],r=round(math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])),1),nx=k,ny=1,f=.82,ph=P,card=dict(t='露天停車場',rows=[['露天汽車位','785 席'],['室內汽車位','2,164 席'],['機車位','2,250 席']],note='畫出的車位數與排列為示意。',src='1060091N 5.3.2 節')))
    print('  畫出車位',n)
    e=[597.0,391.3]; ec=at(e,47.5,0,33+6); s.O+=[hero('er',ec,47.5,1,dict(t='急診入口（示意）',rows=[['病床','急性一般及特殊病床 800 床（污水量估算表）']],note='書件沒有急診位置圖，入口位置與外形為示意。',src='1060091N 5.3.2 節'),ph=P,t='急診入口（示意）',lh=16,far=900)]+[dict(k='mov',ty='veh',m='ambulance',c=at(ec,47.5,x,z),r=47.5+a,ph=P,card=dict(t='救護車（示意）',rows=[])) for x,z,a in[(-4,1,90),(5,1,90),(14,9,20)]]
    for a,b,y in[([396.4,460.9],[446.4,406.4],17),([446.4,406.4],[496.4,351.8],17),([352.4,420.6],[402.4,366.0],17),([402.4,366.0],[452.4,311.5],17)]:
        L=math.dist(a,b); s.O.append(hero('skybr',[(a[0]+b[0])/2,(a[1]+b[1])/2],round(math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])),1),1,dict(t='連通空橋（示意）',rows=[],note='書件提到無障礙步道與上下車平台，空橋是示意。'),dict(L=round(L-28)),up=y,ph=P))
    q=s.c['movers'][3]['p']; s.O+=[hero('platform',[q[1][0]-14,q[1][1]-14],45,1,dict(t='接駁上下車平台',rows=[['目的','停車場到醫療園區的步行安全']],src='1060091N 5.3.2 節'),ph=P,t='上下車平台',lh=10,far=700)]
    s.O+=[dict(k='mov',ty='crowd',c=z,r=r,n=18,w=50,d=16,ph=P) for z in(at(c0,47.5,0,80),[640,470],[425,385])]
    s.mov(kind='ambulance',p=q,n=1,v=16,s=2,lane=2.4,ph=P); s.moto([0,1,4],.8)
    s.th('急診與停車場',['dev','line','zone','veg','mov'],dict(p=[*at(ec,47.5,30,95),42],t=[*at(ec,47.5,0,-10),8]),P,'醫療大樓')

@case('0980921A')
def _(s):
    P=['op']; import kit_rect as kr
    L='外形依公開地圖位置與地標的一般印象簡化，不是測量模型。'
    s.drop([-1324,-1123],30); s.drop([-298,-2107],10)
    st=[o for o in s.O if o['ty']=='station']; hd={o['t'].split()[0]:o['r'] for o in st}; ps={o['t'].split()[0]:o['c'] for o in st}
    s.O+=[hero('music',[-1335,-1150],-28,.95,dict(t='高雄流行音樂中心（簡化外形）',rows=[],note=L),t='流行音樂中心',lh=92,far=2600),hero('expo',[-205,-2165],hd['C8'],1,dict(t='高雄展覽館（簡化外形）',rows=[],note=L),t='高雄展覽館',lh=44,far=2600),hero('wheel',[512,-3710],20,1,dict(t='夢時代摩天輪（簡化外形）',rows=[],note=L),up=30,t='夢時代摩天輪',lh=68,far=2600)]
    for b in kr.rects(s.b,(-1770,-900),150):
        s.O.append(hero('brick',b['c'],b['r'],1,dict(t='駁二倉庫群（簡化外形）',rows=[],note='輪廓取自 OSM，山牆與磚色為示意。'),dict(n=1,w=b['w'],d=b['d'],col=['#a8553d','#b9ab98','#9c6a52'][len(s.O)%3]))); s.drop(b['c'],3)
    for k in ps: s.b=[b for b in s.b if not(math.dist([sum(q[j] for q in b['p'])/len(b['p']) for j in(0,1)],ps[k])<24 and max(max(q[j] for q in b['p'])-min(q[j] for q in b['p']) for j in(0,1))<75)]
    for k in ps:
        if k!='C11': s.O.append(dict(k='mov',ty='crowd',c=ps[k],r=hd[k],n=12,w=34,d=15,ph=P))
    tr=[m for m in s.c['movers'] if m['kind']=='tram'][0]; tr['s']=1.35; pth=[q[:2] for q in tr['p']]
    def near(a,b):
        i=min(range(len(pth)),key=lambda j:math.dist(pth[j],a)); j=min(range(len(pth)),key=lambda j:math.dist(pth[j],b)); return pth[min(i,j):max(i,j)+1]
    wt=near(ps['C8'],ps['C10'])+[]; s.mov(kind='bike',p=wt,n=14,v=4,s=1.5,lane=12); s.mov(kind='ped',p=wt,n=16,v=1.4,s=1.4,lane=15); q=near(ps['C12'],ps['C14']); s.mov(kind='bike',p=q,n=14,v=4,s=1.5,lane=11); s.mov(kind='ped2',p=q,n=18,v=1.4,s=1.4,lane=14)
    a=near(ps['C24'],ps['C30']); d=[0]
    for u,v in zip(a,a[1:]): d.append(d[-1]+math.dist(u,v))
    for z in(-1,1):
        off=[]
        for j,u in enumerate(a):
            g,h=a[max(0,j-1)],a[min(len(a)-1,j+1)]; l=math.dist(g,h) or 1; off.append([round(u[0]+(h[1]-g[1])/l*7*z,1),round(u[1]-(h[0]-g[0])/l*7*z,1)])
        s.O.append(dict(k='dev',ty='trees',path=off,gap=round(d[-1]/103,1),s=1.7,card=dict(t='大順路雨豆樹',rows=[['分隔島現有','約 206 棵'],['需移植','約 9 株']],note='依總數平均排列，位置為示意。',src='1100023A 6.4 節')))
    cars=[j for j,m in enumerate(s.c['movers']) if m['kind']=='car']; s.moto(cars,1.4)
    for j in cars[::3]: s.mov(kind='bus',p=s.c['movers'][j]['p'],n=1,v=8,s=2.2,lane=10)
    s.th('月台近看',['line','dev','mov'],dict(p=[*at(ps['C12'],hd['C12'],16,46),17],t=[*ps['C12'],3]),P,'愛河與水岸'); s.th('駁二',['line','dev','mov'],dict(p=[-1640,-1090,95],t=[-1790,-915,5]),P,'月台近看'); s.th('夢時代',['line','dev','mov'],dict(p=[230,-3990,130],t=[430,-3720,25]),P,'月台近看')
if __name__=='__main__':
    for i in (sys.argv[1:] or C): s=Case(i); C[i](s); s.save()
