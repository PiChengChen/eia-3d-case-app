"""下載底圖圖磚並裁切成 viewer 用的 osm.jpg 與歷史地形圖 histYYYY.jpg。

用法：
  python fetch_basemaps.py --xf xf.json --out ../viewer [--hist TM25K_1993 TM25K_2001]

xf.json 需要：lat0, lon0, kx, ky（每經度／緯度的公尺數）、mapE0, mapN0, mapE1, mapN1（地圖範圍，ENU 公尺）。
底圖：OpenStreetMap 標準圖磚 z15（請遵守 OSM 圖磚使用政策，低速下載並註明出處）。
歷史圖：中央研究院臺灣百年歷史地圖 tileserver（內政部經建版地形圖），可用圖層見 https://gis.sinica.edu.tw/tileserver/
歷史圖的海域會被重新著色成 OSM 水域色 #aad3df，讓 viewer 的海面 shader 能辨識。
"""
import argparse, json, math, os, time, urllib.request
import numpy as np
from PIL import Image

UA = {'User-Agent': 'EIA-3D-case-app/1.0 (research; contact via GitHub)'}
Z = 15


def ll2px(lat, lon, z=Z):
    n = 2 ** z
    return (lon + 180) / 360 * n * 256, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n * 256


def extent(xf):
    lon_w = xf['lon0'] + xf['mapE0'] / xf['kx']; lon_e = xf['lon0'] + xf['mapE1'] / xf['kx']
    lat_n = xf['lat0'] + xf['mapN0'] / xf['ky']; lat_s = xf['lat0'] + xf['mapN1'] / xf['ky']
    x0, y0 = ll2px(lat_n, lon_w); x1, y1 = ll2px(lat_s, lon_e)
    return x0, y0, x1, y1


def mosaic(url_fmt, cache, x0, y0, x1, y1, placeholder_png=False):
    os.makedirs(cache, exist_ok=True)
    tx0, ty0, tx1, ty1 = int(x0 // 256), int(y0 // 256), int(x1 // 256), int(y1 // 256)
    big = Image.new('RGB', ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256), (255, 255, 255))
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            fn = f'{cache}/{tx}_{ty}.img'
            if not os.path.exists(fn):
                d = urllib.request.urlopen(urllib.request.Request(url_fmt.format(z=Z, x=tx, y=ty), headers=UA), timeout=30).read()
                open(fn, 'wb').write(d); time.sleep(0.15)
            try:
                im = Image.open(fn).convert('RGB')
                if placeholder_png and os.path.getsize(fn) < 2000:   # 中研院無資料時回傳小 PNG
                    continue
                big.paste(im, ((tx - tx0) * 256, (ty - ty0) * 256))
            except Exception:
                pass
    l, t = round(x0 - tx0 * 256), round(y0 - ty0 * 256)
    return big.crop((l, t, l + round(x1 - x0), t + round(y1 - y0)))


def recolor_water(im):
    a = np.asarray(im).astype(int)
    r, b = a[..., 0], a[..., 2]
    w = (b - r > 22) & (b > 110)                    # 經建版地形圖：海域、格線與藍色字都偏藍
    for _ in range(2):                              # 補 2–4 px 的細縫（圖幅接縫、格線）
        for d in (2, 3, 4):
            w |= (np.roll(w, d, 0) & np.roll(w, -d, 0)) | (np.roll(w, d, 1) & np.roll(w, -d, 1))
    a[w] = [170, 211, 223]
    return Image.fromarray(a.astype('uint8'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--xf', default='xf.json'); ap.add_argument('--out', default='../viewer'); ap.add_argument('--cache', default='tiles')
    ap.add_argument('--hist', nargs='*', default=[], help='例如 TM25K_1993 TM25K_2001')
    a = ap.parse_args()
    xf = json.load(open(a.xf)); x0, y0, x1, y1 = extent(xf)
    print('crop px', round(x1 - x0), '×', round(y1 - y0))
    osm = mosaic('https://tile.openstreetmap.org/{z}/{x}/{y}.png', f'{a.cache}/osm', x0, y0, x1, y1)
    osm.save(f'{a.out}/osm.jpg', quality=88)
    for L in a.hist:
        h = mosaic('https://gis.sinica.edu.tw/tileserver/file-exists.php?img=' + L + '-jpg-{z}-{x}-{y}', f'{a.cache}/{L}', x0, y0, x1, y1, placeholder_png=True)
        recolor_water(h).save(f'{a.out}/hist{L[-4:]}.jpg', quality=88)
        print('saved', L)
