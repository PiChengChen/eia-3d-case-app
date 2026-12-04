"""從 OSM API 下載範圍內的道路與建物（Overpass 常連不到時使用），並產生 buildings.json。

用法：
  python fetch_osm_vectors.py --xf xf.json --dir osm_xml            # 依地圖範圍切塊下載 osm_*.xml
  python fetch_osm_vectors.py --xf xf.json --dir osm_xml --buildings ../viewer/buildings.json

OSM API 單次 bbox 上限 0.25 平方度、5 萬個節點；遇到 HTTP 400 會自動切成四塊重試。
建物高度：有 building:levels 用 3.3 m／層，否則依建物類型在一般高度範圍內隨機（固定亂數種子）。
"""
import argparse, glob, json, os, random, time, urllib.error, urllib.request
import xml.etree.ElementTree as ET

UA = {'User-Agent': 'EIA-3D-case-app/1.0 (research)'}
HR = {'industrial': (6, 20), 'storage_tank': (12, 22), 'residential': (9, 30), 'yes': (6, 24), 'apartments': (20, 60), 'house': (6, 12),
      'detached': (6, 12), 'service': (4, 8), 'gasometer': (15, 30), 'dormitory': (12, 30), 'transportation': (6, 15), 'warehouse': (8, 15),
      'school': (12, 24), 'commercial': (20, 38), 'retail': (5, 10), 'university': (12, 27), 'tower': (40, 60), 'office': (18, 33),
      'roof': (5, 10), 'hospital': (15, 30), 'temple': (8, 16), 'church': (8, 18)}


def fetch(w, s, e, n, name, depth=0):
    url = f'https://api.openstreetmap.org/api/0.6/map?bbox={w:.5f},{s:.5f},{e:.5f},{n:.5f}'
    try:
        d = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        open(name + '.xml', 'wb').write(d); print(name, len(d) // 1024, 'KB')
    except urllib.error.HTTPError as ex:
        print(name, 'HTTP', ex.code)
        if ex.code == 400 and depth < 3:
            mx, my = (w + e) / 2, (s + n) / 2
            for k, bb in enumerate([(w, s, mx, my), (mx, s, e, my), (w, my, mx, n), (mx, my, e, n)]):
                fetch(*bb, f'{name}{k}', depth + 1)
    time.sleep(1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--xf', default='xf.json'); ap.add_argument('--dir', default='osm_xml')
    ap.add_argument('--step', type=float, default=0.02); ap.add_argument('--buildings'); ap.add_argument('--skip-download', action='store_true')
    a = ap.parse_args(); xf = json.load(open(a.xf)); os.makedirs(a.dir, exist_ok=True)
    W = xf['lon0'] + xf['mapE0'] / xf['kx']; E = xf['lon0'] + xf['mapE1'] / xf['kx']
    N = xf['lat0'] + xf['mapN0'] / xf['ky']; S = xf['lat0'] + xf['mapN1'] / xf['ky']
    if not a.skip_download:
        i = 0; x = W
        while x < E:
            j = 0; y = S
            while y < N:
                fetch(x, y, min(x + a.step, E), min(y + a.step, N), f'{a.dir}/osm_{i}_{j}'); y += a.step; j += 1
            x += a.step; i += 1
    if a.buildings:
        en = lambda lat, lon: ((lon - xf['lon0']) * xf['kx'], (lat - xf['lat0']) * xf['ky'])
        nodes, ways = {}, {}
        for f in sorted(glob.glob(f'{a.dir}/osm_*.xml')):
            try: r = ET.parse(f).getroot()
            except ET.ParseError: continue
            for nd in r.iter('node'): nodes[nd.get('id')] = (float(nd.get('lat')), float(nd.get('lon')))
            for w in r.iter('way'):
                t = {x.get('k'): x.get('v') for x in w.iter('tag')}
                if 'building' in t: ways[w.get('id')] = (t, [x.get('ref') for x in w.iter('nd')])
        random.seed(42); out = []
        for wid, (t, nd) in ways.items():
            pts = [en(*nodes[x]) for x in nd if x in nodes]
            if len(pts) < 4: continue
            lo, hi = HR.get(t['building'], (6, 24))
            try: h = float(t['building:levels']) * 3.3
            except (KeyError, ValueError): h = random.uniform(lo, hi)
            out.append({'t': t['building'], 'h': round(h, 1), 'p': [[round(x, 1), round(y, 1)] for x, y in pts[:-1]]})
        json.dump(out, open(a.buildings, 'w'), separators=(',', ':')); print('buildings', len(out))


if __name__ == '__main__':
    main()
