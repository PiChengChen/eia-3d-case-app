"""高雄港洲際貨櫃中心（原大林商港區）概念 3D 模型
依據：0920572A 環評報告書第5章 圖5.2-4 港埠設施平面規劃配置圖、圖5.2-5 水深地形規劃配置圖、p5-8 工程數量。
座標：以西海堤西端為原點，x 沿西海堤向東，y 向陸側（北）；單位公尺。比例 3169 m / 445 px。
"""
import bpy, bmesh, math, sys, json
import numpy as np
from mathutils import Vector
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/home/claude/kh/out'
SC = 3169 / 445.4
O = (537, 654)
TH = math.atan2(10, 445)  # 西海堤在圖上的傾斜

def P(px, py):
    u, v = px - O[0], O[1] - py
    c, s = math.cos(-TH), math.sin(-TH)
    return (round((u * c - v * s) * SC, 1), round((u * s + v * c) * SC, 1))

# ---- 圖面讀取座標（像素） ----
LAND_PX = [(537,654),(982,644),(981,355),(897,365),(880,280),(600,282),(580,330),(587,330),(587,367),(615,367),(625,370),(690,370),
           (752,452),(907,452),(907,535),(620,542)]
CTX_PX = [  # 既有陸域（脈絡）
    [(380,170),(520,170),(520,282),(380,288)],                     # 第四貨櫃中心
    [(600,150),(1010,150),(1010,232),(880,242),(880,280),(600,282),(585,300)],        # 台電大林電廠一帶
    [(880,242),(1010,232),(1010,350),(981,355),(897,365)],        # 南星計畫近程
]
SEAWALL_PX = {'西海堤': [(537,654),(982,644)], '南海堤': [(982,644),(981,355)],
              '防波堤': [(537,654),(422,661)], '防波堤245m': [(422,661),(400,687)],
              '防波堤100m': [(422,661),(412,637)]}
SBW_PX = [(427,452),(440,420),(470,392),(520,362),(560,342),(577,327)]  # 既有南防波堤
QUAY_PX = {'100,000DWT碼頭 1990m': [(620,542),(907,535)], '40,000DWT碼頭 1080m': [(752,452),(907,452)],
           '400m 碼頭': [(690,370),(752,452)], '480m 碼頭': [(625,370),(690,370)], '600m 碼頭': [(907,452),(907,535)]}
TURN_C, TURN_R = (640,455), 500.0
CH_DIR = np.array([-0.913, 0.409])  # 航道方向（像素，往西南）
CH_LEN, CH_W = 2357.0, 250.0

land = Polygon([P(*p) for p in LAND_PX]).buffer(0)
ctx = [Polygon([P(*p) for p in c]).buffer(0) for c in CTX_PX]
tc = Point(P(*TURN_C))
c_end_px = (TURN_C[0] + CH_DIR[0]*CH_LEN/SC, TURN_C[1] + CH_DIR[1]*CH_LEN/SC)
channel = LineString([P(*TURN_C), P(*c_end_px)]).buffer(CH_W/2, cap_style=2)
basin = Polygon([P(*p) for p in [(620,542),(907,535),(907,452),(752,452),(690,370),(587,370),(560,400),(540,470)]])
dredge = unary_union([tc.buffer(TURN_R), channel, basin]).difference(land)

LAND_Z, WALL_Z, DREDGE = 5.0, 7.0, -16.5   # 填地與海堤高程為假設值；港池水深依報告 -16.5 m

def natural_depth(x, y):
    # 依圖5.2-5 等深線：陸側淺、外海深
    ys = [-760, -330, 30, 670, 1450, 2300, 2700]
    zs = [-20, -19, -17, -15, -12, -5, -2]
    return float(np.interp(y, ys, zs))

# ---- Blender 場景 ----
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, rgb, rough=0.8, alpha=1.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    return m

M = {k: mat(k, *v) if isinstance(v, tuple) and isinstance(v[0], tuple) else None for k, v in {}.items()}
M = {'seabed': mat('海床', (0.55, 0.50, 0.38), 0.95), 'dredge': mat('浚深港池', (0.42, 0.40, 0.33), 0.95),
     'land': mat('新生地', (0.58, 0.56, 0.50), 0.9), 'ctx': mat('既有陸域', (0.36, 0.42, 0.33), 0.9),
     'wall': mat('海堤', (0.45, 0.45, 0.47), 0.9), 'quay': mat('碼頭岸肩', (0.82, 0.82, 0.80), 0.7),
     'road': mat('道路', (0.25, 0.25, 0.26), 0.8), 'water': mat('海面', (0.08, 0.30, 0.50), 0.55, 0.42),
     'mark': mat('標示線', (1.0, 0.85, 0.0), 0.5), 'ship': mat('船舶示意', (0.55, 0.15, 0.12), 0.6),
     'deck': mat('船艙', (0.92, 0.92, 0.92), 0.6), 'text': mat('文字', (0.05, 0.05, 0.05), 0.6)}

def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
C = {n: coll(n) for n in ['海床與水面', '新生地與既有陸域', '海堤與防波堤', '碼頭', '航道與迴船池', '船舶示意', '標示']}

def add_obj(name, me, m, col):
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(m); C[col].objects.link(ob); return ob

def prism(name, poly, z0, z1, m, col):
    poly = poly.simplify(0.5)
    coords = list(poly.exterior.coords)[:-1]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in coords]
    top = [bm.verts.new((x, y, z1)) for x, y in coords]
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    n = len(coords)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return add_obj(name, me, m, col)

# 海床（格網）
minx, miny, maxx, maxy = -2600, -1700, 4200, 3600
nx, ny = 170, 135
xs, ys = np.linspace(minx, maxx, nx), np.linspace(miny, maxy, ny)
bm = bmesh.new(); grid = []
for j, y in enumerate(ys):
    row = []
    for i, x in enumerate(xs):
        z = natural_depth(x, y)
        if dredge.contains(Point(x, y)): z = min(z, DREDGE)
        row.append(bm.verts.new((x, y, z)))
    grid.append(row)
for j in range(ny - 1):
    for i in range(nx - 1):
        bm.faces.new([grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]])
me = bpy.data.meshes.new('海床'); bm.to_mesh(me); bm.free()
sb = add_obj('海床（依圖5.2-5等深線；港池浚深至-16.5m）', me, M['seabed'], '海床與水面')
for p in sb.data.polygons: p.use_smooth = True

# 水面
bm = bmesh.new()
v = [bm.verts.new(c) for c in [(minx, miny, 0), (maxx, miny, 0), (maxx, maxy, 0), (minx, maxy, 0)]]
bm.faces.new(v); me = bpy.data.meshes.new('海面'); bm.to_mesh(me); bm.free()
add_obj('海面 (0 m)', me, M['water'], '海床與水面')

# 新生地、既有陸域
prism('新生地（原規劃，約 512.7 公頃填海造地）', land, -22, LAND_Z, M['land'], '新生地與既有陸域')
for k, c in enumerate(ctx):
    prism(f'既有陸域_{k+1}', c, -10, 4.0, M['ctx'], '新生地與既有陸域')

# 南側填地道路分區（圖5.2-4 細分：219m 帶、30m 道路、500m 區塊）
def strip(a, b, w):
    return LineString([a, b]).buffer(w / 2, cap_style=2)
roads = [strip(P(537, 624), P(985, 614), 30)]
for xp in (627, 735, 832):
    roads.append(strip(P(xp, 655), P(xp, 541), 30))
for k, r in enumerate(roads):
    rr = r.intersection(land.buffer(-35))
    if not rr.is_empty and rr.geom_type == 'Polygon':
        prism(f'區內道路_{k+1}', rr, LAND_Z, LAND_Z + 0.15, M['road'], '新生地與既有陸域')

# 海堤（梯形斷面：堤頂 10 m @ +7 m，坡度 1:2 至海床；斷面為假設）
def seawall(name, pts, crest=10, top=WALL_Z, slope=2.0, base=-18):
    bm = bmesh.new()
    pts = [Vector((*P(*p), 0)) for p in pts]
    half_b = crest / 2 + (top - base) * slope
    prof = [(-half_b, base), (-crest/2, top), (crest/2, top), (half_b, base)]
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        n = Vector((-d.y, d.x, 0))
        rings.append([bm.verts.new(p + n * o + Vector((0, 0, z))) for o, z in prof])
    for a, b in zip(rings, rings[1:]):
        for k in range(len(prof) - 1):
            bm.faces.new([a[k], a[k+1], b[k+1], b[k]])
    bm.faces.new(rings[0]); bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return add_obj(name, me, M['wall'], '海堤與防波堤')
for n, pts in SEAWALL_PX.items():
    seawall(n, pts, base=-19)
seawall('既有南防波堤', SBW_PX, crest=8, base=-12)

# 碼頭岸肩（40 m 寬，+5.3 m）
for n, (a, b) in QUAY_PX.items():
    A, B = np.array(P(*a)), np.array(P(*b))
    d = (B - A) / np.linalg.norm(B - A); nrm = np.array([-d[1], d[0]])
    poly = Polygon([A, B, B + nrm * 40, A + nrm * 40])
    if not land.buffer(1).contains(poly.centroid):
        poly = Polygon([A, B, B - nrm * 40, A - nrm * 40])
    prism(n, poly, LAND_Z, LAND_Z + 0.3, M['quay'], '碼頭')

# 迴船池與航道（水面上的標示線）
def line_prism(name, line, w, z0, z1, m, col):
    cs = list(line.coords)
    for k in range(len(cs) - 1):
        seg = LineString([cs[k], cs[k+1]]).buffer(w / 2, cap_style=2)
        prism(f'{name}_{k+1:03d}', seg, z0, z1, m, col)
circ = tc.buffer(TURN_R, 64).exterior
for g in getattr(circ.difference(land), 'geoms', [circ.difference(land)]):
    line_prism('迴船池 Ø1000m', g, 12, 0.3, 1.2, M['mark'], '航道與迴船池')
cl = LineString([P(*TURN_C), P(*c_end_px)])
for side in ('left', 'right'):
    e = cl.parallel_offset(CH_W / 2, side).difference(tc.buffer(TURN_R)).difference(land)
    for g in getattr(e, 'geoms', [e]):
        if g.length > 50: line_prism(f'航道邊線 2357m_{side}', g, 10, 0.3, 1.2, M['mark'], '航道與迴船池')

# 船舶示意（非報告內容，僅表示泊位尺度）
def ship(name, center, ang, L, B, H=22):
    hull = Polygon([(-L/2, -B/2), (L/2 - B, -B/2), (L/2, 0), (L/2 - B, B/2), (-L/2, B/2)])
    from shapely import affinity
    hull = affinity.translate(affinity.rotate(hull, ang, origin=(0, 0)), *center)
    prism(name + '_船殼', hull, -12, H - 12, M['ship'], '船舶示意')
    br = Polygon([(-L/2 + 5, -B/2 + 3), (-L/2 + 35, -B/2 + 3), (-L/2 + 35, B/2 - 3), (-L/2 + 5, B/2 - 3)])
    br = affinity.translate(affinity.rotate(br, ang, origin=(0, 0)), *center)
    prism(name + '_船艛', br, H - 12, H + 10, M['deck'], '船舶示意')

A, B = np.array(P(620, 542)), np.array(P(907, 535))
d = (B - A) / np.linalg.norm(B - A); nrm = np.array([d[1], -d[0]])
ang = math.degrees(math.atan2(d[1], d[0]))
for k, t in enumerate([0.12, 0.5, 0.88]):
    ship(f'100,000DWT 示意船_{k+1}', A + d * np.linalg.norm(B - A) * t - nrm * 30, ang, 260, 42)
A, B = np.array(P(752, 452)), np.array(P(907, 452))
d = (B - A) / np.linalg.norm(B - A); ang = math.degrees(math.atan2(d[1], d[0]))
for k, t in enumerate([0.3, 0.78]):
    ship(f'40,000DWT 示意船_{k+1}', A + d * np.linalg.norm(B - A) * t + np.array([-d[1], d[0]]) * -24, ang, 200, 32)

# 文字標示
font = None
try: font = bpy.data.fonts.load('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
except Exception as e: print('font', e)
def label(txt, xy, size=110, z=40, rot=0):
    size*=2.2; z=90
    cu = bpy.data.curves.new(txt, 'FONT'); cu.body = txt; cu.size = size; cu.extrude = 3
    cu.align_x = 'CENTER'
    if font: cu.font = font
    ob = bpy.data.objects.new('標示_' + txt, cu); ob.location = (*xy, z); ob.rotation_euler = (0, 0, math.radians(rot))
    ob.data.materials.append(M['text']); ob.visible_shadow = False; C['標示'].objects.link(ob)
label('大林商港區（北側新生地）', P(820, 335))
label('南側新生地', P(760, 600))
label('迴船池 Ø1000m', P(640, 455), 90)
label('航道 2357m', P(470, 540), 80, rot=-24)
label('西海堤 3169m', P(760, 700), 90)
label('南海堤 2078m', P(1035, 500), 90, rot=90)
label('防波堤 866m', P(470, 700), 80)
label('二港口', P(430, 330), 90, rot=60)

# 垂直放大：除文字外全部掛到 root，z 放大 VE 倍（設 1 即為真實比例）
VE = 6.0
root = bpy.data.objects.new('ROOT_垂直放大', None); sc.collection.objects.link(root)
root['說明'] = '把 Scale Z 設為 1 即為真實比例；渲染時放大 6 倍以看出水深與高程'
for ob in list(bpy.data.objects):
    if ob is not root and ob.type == 'MESH' and ob.name not in C['船舶示意'].objects: ob.parent = root
root.scale = (1, 1, VE)

# 燈光、世界、相機
world = bpy.data.worlds.new('World'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.78, 0.85, 0.93, 1); bg.inputs[1].default_value = 0.9
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 2.6; sun.angle = math.radians(2)
so = bpy.data.objects.new('Sun', sun); so.rotation_euler = (math.radians(50), math.radians(10), math.radians(140)); sc.collection.objects.link(so)

cx, cy = 1100, 900
def cam(name, loc, look, ortho=None, lens=35):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 50000
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cd); ob.location = loc; sc.collection.objects.link(ob)
    dvec = Vector(look) - Vector(loc); ob.rotation_euler = dvec.to_track_quat('-Z', 'Y').to_euler()
    return ob
cams = {'oblique': cam('鳥瞰_西南', (-1700, -2900, 2500), (1300, 1000, -80), lens=30),
        'plan': cam('平面', (cx, cy, 9000), (cx, cy + 0.01, 0), ortho=6400),
        'basin': cam('港池水下_隱藏海面', (-700, 100, 380), (1500, 1250, -110), lens=26)}

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'; sc.cycles.samples = int(sys.argv[sys.argv.index('--') + 2]) if len(sys.argv) > sys.argv.index('--') + 2 else 24
try: sc.cycles.use_denoising = True
except Exception: pass
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.view_settings.view_transform = 'Standard'

import os; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/洲際貨櫃中心_原規劃概念模型.blend')
for k, ob in cams.items():
    sc.camera = ob; sc.render.filepath = f'{OUT}/render_{k}.png'
    for o in C['海床與水面'].objects:
        if o.name.startswith('海面'): o.hide_render = (k == 'basin')
    bpy.ops.render.render(write_still=True)
for o in C['海床與水面'].objects: o.hide_render = False
# glTF（網頁或其他軟體檢視）
try:
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/洲際貨櫃中心_原規劃概念模型.glb', export_format='GLB')
except Exception as e: print('gltf', e)
json.dump({'land_area_ha': round(land.area / 1e4, 1), 'dredge_area_ha': round(dredge.area / 1e4, 1),
           'west_seawall_m': round(LineString([P(*p) for p in SEAWALL_PX['西海堤']]).length),
           'south_seawall_m': round(LineString([P(*p) for p in SEAWALL_PX['南海堤']]).length),
           'q100k_m': round(LineString([P(*p) for p in QUAY_PX['100,000DWT碼頭 1990m']]).length),
           'q40k_m': round(LineString([P(*p) for p in QUAY_PX['40,000DWT碼頭 1080m']]).length)},
          open(f'{OUT}/check.json', 'w'), ensure_ascii=False, indent=1)
print('done')
