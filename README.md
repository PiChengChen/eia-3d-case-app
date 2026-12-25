# EIA 3D Case App｜環評開發案 3D 互動 App

把臺灣環境影響評估書件（說明書、評估書、環境影響差異分析報告）轉成可互動的 3D 網頁：開發量體疊在 OpenStreetMap 現況與歷史地形圖上，並依書件的影響面向加入可調控的交通、噪音、振動、空品、溫排水、生態、景觀、碳排與季監測圖層。

範例案件：**高雄港洲際貨櫃中心計畫**（92 年評估書 0920572A、第一次環差 1000333A、第二次環差 1111083A）。

**線上 App：<https://kaohsiung-icc-eia-3d.netlify.app>（Netlify）／<https://pichengchen.github.io/eia-3d-case-app/>（GitHub Pages）**

案例展示說明：[docs/case-kaohsiung-intercontinental.md](docs/case-kaohsiung-intercontinental.md)

![鳥瞰總覽](docs/img/01_overview.jpg)

## 多案版本
[`multi-case/`](multi-case/) 是可在同一個 App 內切換 11 個環評開發案的版本，線上看：<https://claude.ai/artifact/28HNsEw1dhUhE2AxUKHUFb>。

## 目錄
| 路徑 | 內容 |
|---|---|
| `multi-case/` | 多案切換 App、資料與建置腳本 |
| `viewer/` | 範例 App（單一 `index.html`，three.js r160 由 CDN 載入）與資料檔 |
| `scripts/` | 建模、對位、底圖與向量下載、路網、影響資料、季監測解析、測試 |
| `skill/SKILL.md` | Claude 技能：依案件從書件一路做到發布的流程 |

### viewer 資料檔
| 檔案 | 說明 |
|---|---|
| `model.json` | 原規劃 3D 模型（glTF JSON，內嵌 buffer；頁面內組回 GLB） |
| `osm.jpg` | OSM z15 底圖（12.0 × 11.0 km） |
| `hist1993.jpg`、`hist2001.jpg` | 經建 2 版、3 版地形圖（海域已改成 OSM 水色） |
| `roads.json` | 道路、貨櫃車路線 |
| `buildings.json` | OSM 建物足跡與高度（無樓層資料者為類型範圍內隨機值） |
| `impact.json` | 路段車流比例、服務水準走廊 |
| `monitoring.json` | 106Q1–111Q1 季監測（空品、噪音、振動、海域水質） |

## 部署
`viewer/` 以 `git subtree split --prefix viewer -b gh-pages` 推到 `gh-pages` 分支，GitHub Pages 由該分支根目錄發布。更新 App 後：
```bash
git subtree split --prefix viewer -b gh-pages-new && git push -f origin gh-pages-new:gh-pages && git branch -D gh-pages-new
```

## 本機執行
```bash
cd viewer
python -m http.server 8000
# 開啟 http://localhost:8000
```

## 建立新案件（摘要，詳見 `skill/SKILL.md`）
1. 下載書件、整理影響面向。
2. 依工程圖在 Blender 建模（`scripts/build_blender_model.py`），輸出 glTF。
3. 決定地圖範圍，寫 `scripts/xf.json`。
4. `python scripts/fetch_basemaps.py --xf scripts/xf.json --out viewer --hist TM25K_1993 TM25K_2001`
5. `python scripts/fetch_osm_vectors.py --xf scripts/xf.json --dir osm_xml --buildings viewer/buildings.json`
6. `scripts/roads_parse.py` → `scripts/impact_prep.py` → `scripts/monitoring_parse.py`
7. 修改 `viewer/index.html` 的案件常數（測站、受體、排放量、監測點位、說明文字），用 `scripts/test_viewer.py` 測試。

`scripts/` 內的程式是從範例案件整理出來的，部分路徑與常數仍是範例值，新案件需要調整。

## 資料來源與授權
- 地圖：© OpenStreetMap contributors（ODbL）。
- 歷史地形圖：中央研究院臺灣百年歷史地圖 tileserver，內政部經建版地形圖。再散布前請確認其使用條款。
- 書件數值：環境部環評書件查詢系統之公開書件；數值與表號標註於 App 各說明卡。
- 擴散、羽流、噪音帶、水下生物放大等為示意或篩選估算，非書件法定模式結果。
