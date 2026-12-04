"""書件圖面（掃描或 PDF 轉圖）對位到地圖 ENU 座標。

在圖上挑 3–4 個 OSM 也有的控制點（路口、測站、學校），以最小平方仿射轉換 px→ENU，
回報殘差；只有 2 點時用相似轉換（旋轉＋等比縮放＋平移）。對位後再用已知面積或距離驗證。

用法（範例：第二次環差圖 7.2-2，70 dpi）：
  python georef_figure.py --ctrl "589,263:4686,-1144" "621,291:5445,-1892" "668,331:6385,-2829" "677,170:8020,420" \
                          --pts "出港處:421,169" "10米-2:597,385"
"""
import argparse
import numpy as np


def fit(P, Q):
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    if len(P) == 2:   # 相似轉換（影像 y 向下）
        p = P[:, 0] - 1j * P[:, 1]; q = Q[:, 0] + 1j * Q[:, 1]
        a = (q[1] - q[0]) / (p[1] - p[0]); b = q[0] - a * p[0]
        f = lambda x, y: (lambda z: (z.real, z.imag))(a * (x - 1j * y) + b)
        return f, np.zeros(2)
    A = np.c_[P, np.ones(len(P))]; M, *_ = np.linalg.lstsq(A, Q, rcond=None)
    return (lambda x, y: tuple(np.r_[x, y, 1] @ M)), A @ M - Q


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--ctrl', nargs='+', required=True); ap.add_argument('--pts', nargs='*', default=[])
    a = ap.parse_args()
    P, Q = zip(*[([float(v) for v in s.split(':')[0].split(',')], [float(v) for v in s.split(':')[1].split(',')]) for s in a.ctrl])
    f, res = fit(P, Q)
    print('殘差 (m):', np.round(res, 1).tolist())
    for s in a.pts:
        n, xy = s.split(':'); x, y = map(float, xy.split(','))
        print(n, [round(v) for v in f(x, y)])
