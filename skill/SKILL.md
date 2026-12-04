---
name: eia-case-3d-app
description: 為一個環評開發案從書件到互動 3D App 一次建好：下載書件、整理影響面向、依工程圖建模、疊 OSM 與歷史地形圖、加入影響與監測圖層並發布。
---

# 環評開發案 3D 互動 App（從書件到發布）

## 這個技能做什麼
指定一個環評開發案（案名或案號），依序完成：
1. 從環評書件查詢系統下載書件，整理重要影響面向。
2. 從書件工程圖建立開發量體 3D 模型（Blender）。
3. 疊合到 OSM 現況底圖、道路與建物，並可切換開發前的歷史地形圖。
4. 依影響面向加入可調控的 3D 圖層（交通、噪音、振動、空品、溫排水、生態、景觀、碳排、季監測），再加上動態物件、水下生物與背景音效。
5. 發布成可分享的網頁，並把資料、程式和網頁存回使用者 EIA 資料夾與 GitHub repo。

範本與程式：GitHub `PiChengChen/eia-3d-case-app`（`viewer/` 是高雄港洲際貨櫃中心的完整範例，`scripts/` 是可重複使用的處理程式）。新案件一律複製範本修改，不要從零寫。

## 開始前一次問完（使用者不在時用預設並在開頭註明）
- 案件：案名或案號；要用哪些書件（說明書／評估書／環差，預設全部最新定稿本＋原評估書）。
- 地圖範圍：預設以開發範圍外擴到涵蓋最近的敏感受體與主要聯外道路（約 8–12 km）。
- 要做的階段：預設全部（下面 0–8）。
- 發布：預設發布成 Artifact（私人連結），同步到 `EIA/models/<案件>/viewer/` 與 repo 的 `cases/<案件>/`。

## 階段與做法

### 0. 書件下載與影響面向
- 使用 **eia-past-report-impact-scan** 技能：Claude in Chrome 操作 https://eiadoc.moenv.gov.tw/public/documentSearch ，下載前列出清單請使用者確認。
- 章節 PDF 名稱是 C0x.pdf，存到 `EIA/past_reports/<開發類型>/<案號>_<簡稱>/`；會議紀錄的 blob 分頁要攔截 window.open 再下載。
- 輸出影響面向比較表（Excel）與「AI 可取得／需人工／需協作」的現況資料分工表。

### 1. 工程圖建模
- 找配置圖、斷面圖、浚深與等深線圖；掃描頁用 `pdftoppm` 轉圖後判讀像素座標。
- 依比例尺換算公尺，在 Blender（pip `bpy`）建陸域、海堤、碼頭、航道、浚深區與自然海床（範例 `scripts/build_blender_model.py`）。輸出 glb，再轉成 glTF JSON（內嵌 base64）給網頁使用（Artifact 不接受 .glb）。
- 回報模型面積與書件數字的差異（例：503.5 ha vs 512.7 ha）。

### 2. 座標框與底圖
- 以兩個與 OSM 都看得到的控制點（例如堤端）求模型旋轉＋平移，寫入 `xf.json`（lat0、lon0、kx、ky、theta、tx、ty、mapE0/N0/E1/N1）。
- `scripts/fetch_basemaps.py` 抓 OSM z15 底圖；`--hist TM25K_1993 TM25K_2001` 抓中研院經建版地形圖並把海域改成 OSM 水色，供開發前比較。
- `scripts/fetch_osm_vectors.py` 從 OSM API 抓道路與建物（Overpass 常不通），建物依類型給一般範圍內的隨機高度。
- 範圍擴大時：只改 xf.json 的 mapE1／mapN1，重跑底圖、向量、路網與影響資料，再改 viewer 的 XF 常數與全區視角。

### 3. 路網與動態物件
- `scripts/roads_parse.py`：建 networkx 路網，起點取地圖邊界的主要道路（排除巷道），終點為港區或廠區，輸出 roads.json。
- 貨櫃車：細部車頭＋板車＋貨櫃，雙節鉸接轉向、靠右行駛，數量滑桿 5–30。另加漁船、貨櫃輪、岸邊起重機。

### 4. 影響圖層（依報告數值；書件表號寫在每張說明卡）
| 面向 | 呈現 | 連動 |
|---|---|---|
| 交通 | 道路兩側色帶＝雙向服務水準 | 車數→PCU（滑桿上限＝報告衍生量） |
| 噪音／振動 | 測站合成值、路旁 55/60/65 dB(A) 帶 | 衍生量 10log；振動依報告值對數內插 |
| 空品 | 高斯煙流地面熱圖、風向粒子、最大值標記 | 風向、風速、穩定度、污染物 |
| 溫排水 | 排放口羽流＋500 m 檢核環，隨潮流擺動 | 書件版本 |
| 生態 | 測站浮標、BACI 衝擊區／對照區、陸域調查範圍與植栽、水下生物（書件記錄物種） | — |
| 開發與碳排 | 廠房分期、屋頂光電、年排放／減量與累計 | 分期、模擬速度 |
| 景觀 | 人眼高度視點、隱藏新增物件比較 | — |
| 季監測 | 柱高＝測值／標準、季別播放、趨勢圖、超標清單 | 季別、類別、測項 |
| 開發前 | 歷史地形圖與現況疊合比例 | 年代、疊合比例 |
- 監測點位：書件圖面用 `scripts/georef_figure.py`（3–4 個控制點，殘差 < 50 m）。
- 季監測表：`scripts/monitoring_parse.py`（季別列、`a~b` 取上限、`<x` 標低於偵測極限）。
- 路段車流比例與服務水準走廊：`scripts/impact_prep.py`。

### 5. 介面
- 側欄四個頁籤：1 圖層（分類可收合，類別可整批勾選）、2 調控（各區可收合）、3 檢視（視點、透明度、開發前比較、水下生物、背景音效）、4 其他。
- 背景音效用 Web Audio 即時合成：海浪白噪音持續播放，偶爾出現汽笛、海鳥、卡車（頻率隨車數）、工廠機具；須使用者點按後才播放。

### 6. 測試
- 本機 http.server＋Playwright（chromium、`--use-gl=swiftshader`），插入與 Artifact 相同的 CSP meta 再測（`scripts/test_viewer.py`）。
- 每個新圖層截一張專屬視角圖並看過；console 不能有 error；把滑桿調到報告情境，測站數值要等於報告表格。

### 7. 發布與保存
- Artifact：首次用 publish_files 建立；之後先 list_files 再只上傳變更檔。已公開的 Artifact 重新發布要帶 `shared_live: "public"` 與 `artifact_title`。
- 同步到使用者電腦 `EIA/models/<案件>/viewer/`（device_commit_files，大檔分批）。
- Repo：新案件放在 `cases/<案件>/`，commit 訊息寫清楚新增了哪些圖層與資料來源。
- GitHub Pages：以 `git subtree split --prefix <viewer 目錄>` 推到 `gh-pages` 分支，Pages 來源設為該分支根目錄（免費方案需公開 repo）。

## 踩過的坑
- Artifact CSP 擋 data: fetch 與外部圖片；.glb 不能上傳。
- 海面是透明 ShaderMaterial：放在海面上的透明物件（depthWrite:false）要設 renderOrder ≥ 2。
- CSS2D 標籤不會跟著上層群組隱藏：每格依祖先可見性設 `o.visible`；移除時要 `label.element.remove()`。
- 圖層群組要跟著底圖抬升（baseY）一起移動；與模型共用座標的物件掛在 `rotation.y = theta`、`position = (tx, 0, −ty)` 的群組。
- InstancedMesh 動態更新要設 `frustumCulled = false`。
- OSM API 單次 5 萬節點上限，遇 400 切塊重試；Nominatim 會限流。

## 原則
- 示意模式（擴散、羽流、噪音帶、水下生物放大、廠房配置）一律在說明卡標「示意」，並列出書件原值、表號與自行假設（煙囪高、NO₂/NOx 比、排放口溫升、建物高度等）。
- 不編造數據；缺資料時畫位置並寫「需要的資料」。
- 書件文字只做短引用。
- 歷史地形圖與 OSM 都要在畫面註明出處。
