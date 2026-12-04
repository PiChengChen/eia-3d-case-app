import math,json
J=json.load(open('/home/claude/kh/osm/z15.json'))
Z,X0,Y0=J['z'],J['X0'],J['Y0']
def px2ll(px,py):
    n=2**Z; x=(X0*256+px)/256/n; y=(Y0*256+py)/256/n
    lon=x*360-180; lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*y)))); return lat,lon
A_px,B_px=(604,1393),(1049,1987)   # 洲際二期 西北角、南角（OSM z15 像素）
LAT0,LON0=px2ll(*A_px)
KX=111320*math.cos(math.radians(LAT0)); KY=110574
def ll2en(lat,lon): return ((lon-LON0)*KX,(lat-LAT0)*KY)
def en2ll(e,n): return (LAT0+n/KY, LON0+e/KX)
def px2en(px,py): return ll2en(*px2ll(px,py))
A=px2en(*A_px); B=px2en(*B_px)
MA,MB=(0.0,0.0),(3167.0,-70.0)  # 模型中西海堤兩端（西端、東南角；含 1.3° 傾斜修正後的 y）
