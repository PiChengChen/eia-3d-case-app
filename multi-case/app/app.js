// 環評開發案 3D App：共用引擎。每一案的資料在 cases/<案號>/case.json，選到才載入。
// 座標：ENU 公尺（東、北、高）→ three.js（x=東、y=高、z=-北）
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import * as D from './detail.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';

const $ = i => document.getElementById(i);
const el = (t, a = {}, ...c) => { const e = document.createElement(t); for (const k in a) k === 'class' ? e.className = a[k] : k.startsWith('on') ? e.addEventListener(k.slice(2), a[k]) : e.setAttribute(k, a[k]); e.append(...c.filter(x => x != null)); return e; };
const V = (e, n, y = 0) => new THREE.Vector3(e, y, -n);
const db = a => 10 * Math.log10(a.reduce((s, x) => s + 10 ** (x / 10), 0));
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const fmt = (x, d = 0) => x == null ? '–' : x.toLocaleString('zh-TW', { minimumFractionDigits: d, maximumFractionDigits: d });
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const LOSC = { A: '#5dbb63', B: '#b7dc6b', C: '#fee08b', D: '#fdae61', E: '#f46d43', F: '#d73027' };

// ---------- 場景 ----------
const stage = $('stage');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.NoToneMapping;
stage.prepend(renderer.domElement);
const css = new CSS2DRenderer({ element: $('labels') });
const scene = new THREE.Scene();
scene.background = new THREE.Color('#cfdde2'); scene.fog = new THREE.Fog('#cfdde2', 11000, 30000);
scene.add(new THREE.HemisphereLight('#f4fafc', '#8a8468', 2.1));
const sun = new THREE.DirectionalLight('#fff4e0', 2.4); sun.position.set(-3000, 5200, 2600); scene.add(sun);
const camera = new THREE.PerspectiveCamera(38, 1, 3, 60000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = !calm; controls.maxPolarAngle = Math.PI * .52; controls.minDistance = 25; controls.maxDistance = 22000;
new ResizeObserver(() => { const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return; renderer.setSize(w, h); css.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); }).observe(stage);

// ---------- 狀態 ----------
let C = null, root = null, L = {}, ON = {}, tick = [], gen = 0, tween = null, S = {};
let mapMat = null, bedG = null, GV = null;
const LAYERS = [
  ['底圖與現況', [['map', '底圖', '#e9e3d6'], ['road', '道路', '#8a8f92'], ['bldg', '現有建物（OSM）', '#d9d4c7'], ['lbl', '地名標籤', '#fff']]],
  ['開發內容', [['plant', '廠區與施工量體', '#5f8f9b'], ['pond', '保育區、綠帶與植栽', '#6f9a4d'], ['pipe', '取排水管線與水流', '#d9480f'], ['bed', '海床', '#b59d6c'], ['cut', '剖面模型（放大示意）', '#8b6b4a']]],
  ['動態物件', [['truck', '車輛', '#f2a900'], ['boat', '漁船', '#f4f1e8'], ['cur', '海流粒子', '#fff'], ['bird', '保育類鳥類', '#c2477f'], ['fish', '海域魚類', '#8fa1a8']]],
  ['環境影響', [['traf', '道路服務水準', '#b7dc6b'], ['nz', '施工交通噪音帶', '#f0a04b'], ['rcpt', '噪音受體', '#7b3fa0'], ['air', '施工揚塵與廢氣', '#e31a1c'], ['brine', '鹵水鹽度增量', '#9b2fae']]],
  ['生態與監測', [['aqua', '水下與水岸生物（放大示意）', '#2f8fa3'], ['eco', '生態衝擊區與對照區', '#d9480f'], ['svy', '現況調查測值', '#1a7f8e'], ['plan', '監測計畫點位', '#12262b']]],
];
const THEMES = [
  ['總覽', ['pond', 'pipe', 'truck', 'boat', 'brine', 'lbl', 'plant'], c => [[-2650, -5700, 3700], [-2300, -250, 0]]],
  ['漁港', ['boat', 'lbl', 'pipe'], c => [[-1900, 1150, 420], [-1000, 2060, 0]]],
  ['廠區', ['plant', 'pond', 'pipe', 'truck', 'boat', 'lbl'], c => [[-520, -640, 420], [-20, 90, 0]]],
  ['鹵水擴散', ['pipe', 'brine', 'bed', 'cur', 'boat', 'lbl'], c => [[-5900, -2700, 1750], [-4250, -320, 0]]],
  ['水下', ['pipe', 'brine', 'bed', 'fish'], c => [[-4330, -600, -20], [-4130, -390, -46]]],
  ['海底生物', ['aqua', 'boat'], c => D.cam(c.det.sub)],
  ['潮間帶', ['aqua', 'boat'], c => D.cam(c.det.tide)],
  ['蚵架與漁網', ['boat', 'lbl', 'pipe'], c => [[-2790, -1530, 70], [-2905, -1320, 0]]],
  ['逆滲透剖面', ['cut', 'plant', 'pond', 'truck'], c => D.cam(c.det.ro)],
  ['交通噪音', ['plant', 'truck', 'traf', 'nz', 'rcpt', 'lbl', 'boat'], c => [[-500, -2600, 1900], [200, -200, 0]]],
  ['空氣品質', ['plant', 'air', 'truck', 'lbl', 'boat'], c => [[-1200, -5600, 4600], [-600, -500, 0]]],
  ['生態', ['plant', 'pipe', 'eco', 'bird', 'pond', 'lbl', 'boat'], c => [[-3400, -5600, 3900], [-1700, -500, 0]]],
  ['調查測值', ['pipe', 'svy', 'lbl', 'boat'], c => [[-4300, -5400, 3400], [-2300, -100, 0]]],
  ['開發前', ['lbl', 'plant'], c => [[-1500, -4600, 4000], [-600, 0, 0]]],
];

// ---------- 建幾何的小工具 ----------
const mat = (c, o = {}) => new THREE.MeshLambertMaterial({ color: c, ...o });
const flat = (c, o = {}) => new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide, ...o });
const G = k => L[k];
function add(k, o, card) { if (card) o.userData.card = card; G(k).add(o); return o; }
function shape(p) { return new THREE.Shape(p.map(q => new THREE.Vector2(q[0], q[1]))); }
function slab(p, h, m, y = 0) { const g = h > .05 ? new THREE.ExtrudeGeometry(shape(p), { depth: h, bevelEnabled: false }) : new THREE.ShapeGeometry(shape(p)); const o = new THREE.Mesh(g, m); o.rotation.x = -Math.PI / 2; o.position.y = y; return o; }
function ribbon(list, y) {   // list: [{p,w}]；轉角用斜接，避免缺口
  const pos = [], idx = []; let v = 0;
  for (const { p: q, w } of list) {
    const p = q.filter((t, i) => !i || Math.hypot(t[0] - q[i - 1][0], t[1] - q[i - 1][1]) > .1), n = p.length; if (n < 2) continue;
    const N = []; for (let i = 0; i < n - 1; i++) { const dx = p[i + 1][0] - p[i][0], dy = p[i + 1][1] - p[i][1], l = Math.hypot(dx, dy) || 1; N.push([-dy / l, dx / l]); }
    const loop = n > 3 && Math.hypot(p[0][0] - p[n - 1][0], p[0][1] - p[n - 1][1]) < .2;
    const J = i => { const a = N[i - 1] || (loop ? N[n - 2] : N[0]), b = N[i] || (loop ? N[0] : N[n - 2]), c = 1 + a[0] * b[0] + a[1] * b[1]; return c < .35 ? null : [(a[0] + b[0]) / c, (a[1] + b[1]) / c]; };
    for (let i = 0; i < n - 1; i++) {
      const s = J(i) || N[i], e = J(i + 1) || N[i], [x1, y1] = p[i], [x2, y2] = p[i + 1], h = w / 2;
      pos.push(x1 + s[0] * h, y, -(y1 + s[1] * h), x1 - s[0] * h, y, -(y1 - s[1] * h), x2 + e[0] * h, y, -(y2 + e[1] * h), x2 - e[0] * h, y, -(y2 - e[1] * h)); idx.push(v, v + 2, v + 1, v + 1, v + 2, v + 3); v += 4;
    }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
function offset(p, d) { return p.map((q, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [q[0] + (b[1] - a[1]) / l * d, q[1] - (b[0] - a[0]) / l * d]; }); }
function label(k, t, e, n, y = 0, hot = false, far = 1e9) { const d = el('div', { class: 'lb' + (hot ? ' hot' : '') }); d.textContent = t; const o = new CSS2DObject(d); o.position.set(e, y, -n); o.userData.far = far; G(k).add(o); return o; }
function tube(pts, r, m) { return new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'catmullrom', .02), Math.max(24, pts.length * 5), r, 8), m); }
function path(p) { const c = [0]; for (let i = 1; i < p.length; i++) c.push(c[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1], (p[i][2] || 0) - (p[i - 1][2] || 0))); return { p, c, L: c.at(-1) }; }
function at(r, s) { s = clamp(s, 0, r.L); let a = 0, b = r.c.length - 1; while (b - a > 1) { const m = (a + b) >> 1; r.c[m] <= s ? a = m : b = m; } const A = r.p[a], B = r.p[b], g = r.c[b] - r.c[a] || 1, t = (s - r.c[a]) / g; return { x: A[0] + (B[0] - A[0]) * t, y: A[1] + (B[1] - A[1]) * t, z: (A[2] || 0) + ((B[2] || 0) - (A[2] || 0)) * t, hx: (B[0] - A[0]) / g, hy: (B[1] - A[1]) / g }; }
const interp = (T, x) => { if (x <= T[0][0]) return T[0][1]; for (let i = 1; i < T.length; i++) if (x <= T[i][0]) return T[i - 1][1] + (T[i][1] - T[i - 1][1]) * (x - T[i - 1][0]) / (T[i][0] - T[i - 1][0]); return T.at(-1)[1]; };
function depthAt(e, n) { let d = 1e9; const c = C.coast; for (let i = 1; i < c.length; i++) { const [x1, y1] = c[i - 1], [x2, y2] = c[i], dx = x2 - x1, dy = y2 - y1, t = clamp(((e - x1) * dx + (n - y1) * dy) / (dx * dx + dy * dy), 0, 1); d = Math.min(d, Math.hypot(e - x1 - dx * t, n - y1 - dy * t)); } return interp(C.depth, d); }

// ---------- 底圖＋海面 ----------
const VS = `varying vec3 vW;
#include <fog_pars_vertex>
void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vec4 mvPosition=viewMatrix*w;gl_Position=projectionMatrix*mvPosition;
#include <fog_vertex>
}`;
const FS = `uniform sampler2D tMap,tHist,tMask;uniform float uT,uMix,uSea;uniform vec4 uR;uniform vec2 uC;varying vec3 vW;
#include <common>
#include <fog_pars_fragment>
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p),u=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),u.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),u.x),u.y);}
void main(){vec2 en=vec2(vW.x,-vW.z),uv=(en-uR.xy)/(uR.zw-uR.xy);bool in_=all(greaterThan(uv,vec2(0.)))&&all(lessThan(uv,vec2(1.)));
 vec2 t=clamp(uv,.0005,.9995);vec3 c=mix(texture2D(tMap,t).rgb,texture2D(tHist,t).rgb,uMix);float w=texture2D(tMask,t).r;
 if(!in_){c=vec3(.80,.78,.70);w=(uv.x<=0.||(uv.y>=1.&&en.x<uC.x)||(uv.y<=0.&&en.x<uC.y))?1.:0.;}
 float d=length(cameraPosition-vW);vec3 V=(cameraPosition-vW)/d;vec2 g=vec2(0.);
 for(int i=0;i<6;i++){float f=float(i),l=130.*pow(.6,f),k=6.2832/l,a=.6+sin(f*2.3)*.9;vec2 D=vec2(cos(a),sin(a));g+=D*cos(k*dot(D,en+30.*n(en*.004))-sqrt(9.81*k)*uT+f*1.7)*.07*(1.-smoothstep(l*14.,l*55.,d));}
 vec3 N=normalize(vec3(-g.x,1.,g.y));float F=.03+.6*pow(1.-max(dot(N,V),0.),4.);
 vec3 s=mix(vec3(.055,.30,.36),vec3(.09,.38,.42),n(en*.002+uT*.004));s+=vec3(.55,.68,.72)*F+vec3(1.,.95,.85)*pow(max(dot(N,normalize(vec3(-.45,.8,.39)+V)),0.),260.)*.5;
 gl_FragColor=vec4(mix(c,s,w),mix(1.,min(1.,uSea+F*.5),w));
#include <fog_fragment>
}`;
const texL = new THREE.TextureLoader();
const tex = (u, srgb) => new Promise((r, j) => texL.load(u, t => { t.anisotropy = 8; t.generateMipmaps = true; r(t); }, undefined, j));

// ---------- 載入與切換 ----------
function dispose(o) { o.traverse(x => { if (x.isCSS2DObject) x.element.remove(); x.geometry?.dispose(); for (const m of [].concat(x.material || [])) { m.map?.dispose(); if (m.uniforms) for (const u of Object.values(m.uniforms)) u.value?.isTexture && u.value.dispose(); m.dispose(); } }); }
async function openCase(id) {
  const my = ++gen, meta = CASES.find(c => c.id === id && c.ready) || CASES[0];
  $('case').value = meta.id; if (location.hash.slice(1) !== meta.id) history.replaceState(null, '', '#' + meta.id);
  stopAudio(); hideCard(); tick = []; tween = null;
  if (root) { scene.remove(root); dispose(root); root = null; for (const t of [S.osm, S.sat, ...(S.hist || [])]) t?.dispose(); } $('labels').replaceChildren(); C = null; GV = null; sun.position.set(-3000, 5200, 2600);
  $('main').classList.toggle('page', !!meta.page);
  if (meta.page) { $('meta').textContent = '洲際貨櫃中心完整 App（新版）。拖船與領港船是另外加的示意。'; $('frame').src = meta.page; return; }
  $('frame').removeAttribute('src'); $('load').hidden = false; $('load').style.display = ''; $('load').textContent = '載入案件資料…';
  try {
    const b = `cases/${meta.id}/`, j = f => fetch(b + f).then(r => { if (!r.ok) throw Error(f); return r.json(); });
    const c = await j('case.json');
    if (c.engine === 'g') { const [g, r, bl, dm, tm, tk] = await Promise.all([import('./gen.js'), j(c.files.roads), j(c.files.bldg), c.files.dem ? j(c.files.dem) : null, tex(b + c.files.osm), c.files.mask ? tex(b + c.files.mask) : null]); if (my !== gen) return; C = c; mountGen(g, r, bl, tm, tk, dm, my); $('load').style.display = 'none'; return; }
    const [roads, bldg, tMap, tMask, ...hist] = await Promise.all([j(c.files.roads), j(c.files.bldg), tex(b + c.files.osm), tex(b + c.files.mask), ...c.eras.map(e => tex(b + e.f))]);
    if (my !== gen) return;
    C = c; build(roads, bldg, tMap, tMask, hist); $('load').style.display = 'none';
  } catch (e) { if (my === gen) $('load').textContent = '這個案件的資料沒有載入成功，請重新整理頁面。'; console.error(e); }
}

function mountGen(g, r, bl, tm, tk, dm, my) {
  root = new THREE.Group(); scene.add(root); L = {}; ON = {}; for (const k of g.KEYS) { L[k] = new THREE.Group(); root.add(L[k]); ON[k] = true; }
  S = { base: S.base || 'osm', id: C.id, ph: C.ph0, plP: C.planP?.[0][0], wd: C.wd ?? 45, ws: 3, stab: 'D', era: 0, speed: 20, f: 1, wsp: 9, wdir: 30, mon: 6, hr: 16.5 };
  $('meta').textContent = `${C.docs}｜${C.loc}｜${C.verdict}`;
  scene.fog.near = 11000;
  GV = g.mount({ $, el, scene, camera, controls, sun, C, S, ON, tick, add, label, slab, ribbon, offset, path, at, mat, flat, clamp, fmt, calm, table, showCard, hideCard, seg, range, sel, h3, note, det, leg, compass, tex, G, V, CSS2DObject, keys: g.KEYS, alive: () => my === gen, dispose: o => dispose(o), setMap: m => mapMat = m,
    fly: (p, t, jump) => { const P = V(...p), T = V(...t), nar = Math.max(1, 1.25 / camera.aspect); P.sub(T).multiplyScalar(nar).add(T); if (jump || calm) { camera.position.copy(P); controls.target.copy(T); tween = null; } else tween = { p: camera.position.clone(), t: controls.target.clone(), P, T, s: performance.now() }; },
    eye: (P, T) => { const D = T.sub(P).setLength(60).add(P); tween = null; camera.position.copy(P); controls.target.copy(D); controls.update(); } }, r, bl, tm, tk, dm);
}
function build(roads, bldg, tMap, tMask, hist) {
  root = new THREE.Group(); scene.add(root); L = {};
  for (const [, ks] of LAYERS) for (const [k] of ks) { L[k] = new THREE.Group(); root.add(L[k]); }
  bedG = new THREE.Group(); root.add(bedG);
  S = { base: S.base || 'osm', id: C.id, ph: 'op2', n: C.truck.max, month: 6, day: 'wd', wd: 45, ws: 3, stab: 'D', pol: 'pm10', era: 0, mix: 1, ve: 6, sea: .72, speed: 20, svG: null, svI: 0, svD: 0, hist };
  $('meta').textContent = `${C.docs}｜${C.loc}｜${C.verdict}`;
  S.osm = tMap;
  const x = C.xf;
  mapMat = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, transparent: true, fog: true, uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, { uT: { value: 0 }, uMix: { value: 0 }, uSea: { value: S.sea }, uR: { value: new THREE.Vector4(x.mapE0, x.mapN1, x.mapE1, x.mapN0) }, uC: { value: new THREE.Vector2(C.coast[0][0], C.coast.at(-1)[0]) } }]) });
  Object.assign(mapMat.uniforms, { tMap: { value: tMap }, tMask: { value: tMask }, tHist: { value: hist[0] || tMap } });
  const mp = new THREE.Mesh(new THREE.PlaneGeometry(70000, 70000), mapMat); mp.rotation.x = -Math.PI / 2; mp.renderOrder = 1; mp.userData.map = true; add('map', mp);
  // 道路、建物
  const RW = { trunk: 16, trunk_link: 8, primary: 13, secondary: 11, secondary_link: 7, tertiary: 9, unclassified: 6, residential: 5, service: 4 }, RC = { trunk: 0xb9742f, trunk_link: 0xb9742f, primary: 0x565c60, secondary: 0x565c60, secondary_link: 0x565c60 };
  const by = {}; for (const r of roads.roads) if (RW[r.c]) (by[r.c] ??= []).push({ p: r.p, w: RW[r.c] });
  Object.keys(RW).reverse().forEach((c, i) => { if (by[c]) { const m = new THREE.Mesh(ribbon(by[c], .5 + i * .12), flat(RC[c] || 0x8a8f92)); m.renderOrder = 2; add('road', m, { t: '道路', rows: [], note: '道路取自 OpenStreetMap，寬度依道路等級設定。', src: '© OpenStreetMap contributors' }); } });
  const bm = D.windowMat(0xe4dccb, 1100); for (const b of bldg) add('bldg', slab(b.p, b.h, bm, .3), { t: '現有建物', rows: [['模型高度', b.h + ' m']], note: '輪廓取自 OSM。沒有樓層資料的建物，高度是依類型給的一般值，不是實測。這一帶 OSM 只畫了少數建物，聚落內多數房屋沒有輪廓。', src: '© OpenStreetMap contributors' });
  for (const [t, e, n] of [['將軍漁港', -1000, 2110], ['馬沙溝', -60, 2640], ['青鯤鯓', -680, -330], ['青鯤鯓扇形鹽田', -1376, 300], ['青山漁港', -2850, -1080], ['頂山', 1644, -1330], ['西寮', 60, -2300], ['台61線', 172, 1050]]) label('lbl', t, e, n, 30, false, 9500);
  buildBed(); buildPlant(); buildPipe(); buildBrine(); buildTraffic(); buildNoise(); buildAir(); buildEco(); buildBoats(); buildCurrent(); buildDetail(); buildSurvey(); buildPlan();
  panels(); refresh(); theme(0, true); setBase(S.base);
}

// ---------- 海床（水深內插） ----------
function buildBed() {
  const W = 74, H = 66, e0 = -9500, e1 = -1100, n0 = -4200, n1 = 4600, pos = [], col = [], idx = [], a = new THREE.Color('#d8c48f'), b = new THREE.Color('#3f5b63'), t = new THREE.Color();
  const cx = n => { const c = C.coast; for (let i = 1; i < c.length; i++) if (n <= c[i - 1][1] && n >= c[i][1]) { return c[i - 1][0] + (c[i][0] - c[i - 1][0]) * (n - c[i - 1][1]) / (c[i][1] - c[i - 1][1] || 1); } return n > c[0][1] ? c[0][0] : c.at(-1)[0]; };
  for (let j = 0; j <= H; j++) for (let i = 0; i <= W; i++) { const n = n0 + (n1 - n0) * j / H, X = cx(n), e = e0 + (X - e0) * Math.pow(i / W, .8), d = depthAt(e, n); pos.push(e, d - .3, -n); t.copy(a).lerp(b, clamp(-d / 18, 0, 1)); col.push(t.r, t.g, t.b); }
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const q = j * (W + 1) + i; idx.push(q, q + 1, q + W + 1, q + 1, q + W + 2, q + W + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide })); m.renderOrder = -1; add('bed', m, C.cards.bed);
}

// ---------- 廠區 ----------
function buildPlant() {
  const op = new THREE.Group(), con = new THREE.Group(); S.op = op; S.con = con; G('plant').add(op, con);
  const cd = C.cards.plant, put = (o, g, c = cd) => { o.userData.card = c; g.add(o); return o; };
  const pad = slab(C.fac, 1.3, mat(0xc9ccc6), .2); put(pad, op); put(slab(C.fac, 1.3, mat(0xa98a5f), .2), con);
  const wall = mat(0xe9eceb), roof = mat(0x4f7f92), water = mat(0x3f9fb0), conc = mat(0xb8bdb9), pv = mat(0x1c2f4a), off = mat(0xf4f2ec), gls = mat(0x5d8794);
  S.u2 = [];
  for (const u of C.units) {
    const g = new THREE.Group(), [e, n] = u.c, y = 1.5, c = { t: u.t, rows: [['平面（假設）', `${u.w} × ${u.d} m`], ['高度（假設）', u.h + ' m'], ['期別', `第 ${u.ph} 期`]], note: '示意配置。書件只劃定設施用地範圍，實際廠房位置與高度要等設計階段決定。', src: '5.2.2 節、圖 5.2-3 處理流程' };
    const box = (w, h, d, x, yy, z, m) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(e + x, y + yy, -n + z); return put(o, g, c); };
    if (u.kind === 'pv') {
      const hs = u.w / 4, rise = 5, eave = u.h - rise, ang = Math.atan2(rise, hs), sl = Math.hypot(rise, hs);
      for (const s of [-1, 1]) { const cx = s * hs; box(u.w / 2 - 1, eave, u.d, cx, eave / 2, 0, wall);
        const g3 = new THREE.ExtrudeGeometry(new THREE.Shape([new THREE.Vector2(-hs + .5, 0), new THREE.Vector2(hs - .5, 0), new THREE.Vector2(0, rise)]), { depth: u.d, bevelEnabled: false }).translate(0, 0, -u.d / 2), r = new THREE.Mesh(g3, roof); r.position.set(e + cx, y + eave, -n); put(r, g, c);
        const pc = { t: '屋頂太陽光電（示意）', rows: [['設置容量', '約 3.66 MW（契約容量 10%）'], ['年發電', '約 471.6 萬度'], ['年減碳', '2,367 公噸']], note: '書件也容許以購買綠電憑證代替。面板位置與數量為示意。', src: '5.2.2 節三（四）' };
        for (let i = 0; i < 7; i++) for (const q of [-1, 1]) { const p = new THREE.Mesh(new THREE.BoxGeometry(sl - 5, .25, u.d / 7 - 3), pv); p.position.set(e + cx + q * hs / 2, y + eave + rise / 2 + .35, -n - u.d / 2 + (i + .5) * u.d / 7); p.rotation.z = -q * ang; put(p, g, pc); } }
    } else if (u.kind === 'pool') { box(u.w, u.h, u.d, 0, u.h / 2, 0, conc); const k = Math.max(2, Math.round(u.w / 25)); for (let i = 0; i < k; i++) box(u.w / k - 3, .3, u.d - 5, -u.w / 2 + (i + .5) * u.w / k, u.h + .1, 0, water); }
    else if (u.kind === 'tank') { const o = new THREE.Mesh(new THREE.CylinderGeometry(u.w / 2, u.w / 2, u.h, 36), conc); o.position.set(e, y + u.h / 2, -n); put(o, g, c); const w = new THREE.Mesh(new THREE.CylinderGeometry(u.w / 2 - 1.5, u.w / 2 - 1.5, .3, 36), water); w.position.set(e, y + u.h + .1, -n); put(w, g, c); }
    else if (u.kind === 'office') { box(u.w, u.h, u.d, 0, u.h / 2, 0, off); for (let f = 0; f < 3; f++) box(u.w + .4, 1.8, u.d + .4, 0, 2.4 + f * 4, 0, gls); }
    else { box(u.w, u.h, u.d, 0, u.h / 2, 0, wall); box(u.w + 1, .8, u.d + 1, 0, u.h + .4, 0, roof); }
    op.add(g); if (u.ph === 2) S.u2.push(g);
  }
  const ol = new THREE.Mesh(ribbon([{ p: [...C.site, C.site[0]], w: 9 }], 1.2), flat(0xd9480f)); ol.renderOrder = 3; add('plant', ol, C.cards.plant); S.ol = [ol, label('plant', '預定廠址', 0, 100, 30, true, 14000)];
  const lb = label('plant', '海水淡化廠（配置示意）', 0, 100, 46, true, 9000); S.plantLb = lb;
  // 施工：圍籬、挖土機、打樁機
  const fence = []; for (let i = 0; i < C.fac.length; i++) { const a = C.fac[i], b = C.fac[(i + 1) % C.fac.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); const o = new THREE.Mesh(new THREE.BoxGeometry(l, 3, .4), mat(0x2f7f4f)); o.position.set((a[0] + b[0]) / 2, 2.4, -(a[1] + b[1]) / 2); o.rotation.y = Math.atan2(b[1] - a[1], b[0] - a[0]); put(o, con); }
  const mach = { t: '施工機具（示意）', rows: [['整地工程', '挖土機 1、推土機 2、壓路機 1、打樁機 1、夯實機 2、灑水車 1、傾卸卡車 5'], ['聲功率位準', '106～113 dB(A)']], note: '機具種類與數量依書件，位置為示意。', src: '表 7.4-1' };
  const yel = mat(0xf2a900), drk = mat(0x2b2f31);
  for (const [e, n, p] of [[-60, 200, 0], [60, 120, 0], [-40, 20, 0], [80, 260, 1], [-90, 90, 1], [40, -40, 0]]) { const g = new THREE.Group(), b = (w, h, d, x, y, z, m, r = 0) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.rotation.z = r; put(o, g, mach); }; b(4, 1.4, 6, 0, .7, 0, drk); b(3.6, 2.6, 4, 0, 2.7, 0, yel); if (p) { b(1, 22, 1, 3, 11, 0, yel); b(1.6, 3, 1.6, 4.4, 15, 0, drk); } else { b(7, .8, .8, 4.5, 5, 0, yel, .5); b(5, .7, .7, 8.8, 4.2, 0, yel, -.9); } g.scale.setScalar(2.2); g.position.set(e, 1.5, -n); g.rotation.y = e; con.add(g); }
  // 保育區、綠帶、移植區、喬木
  add('pond', slab(C.site, .05, mat(0x7da35a), .32), C.cards.cons).renderOrder = 2;
  add('pond', slab(C.cons, .05, mat(0x6fa8a0), .5), C.cards.cons).renderOrder = 2;
  add('pond', slab(C.strip, .05, mat(0x4f7d3a), .7), C.cards.cons).renderOrder = 2;
  const T = [], s = path([...C.site, C.site[0]]), cen = [0, 100];
  for (let d = 0; d < s.L; d += 6) { const q = at(s, d), l = Math.hypot(q.x - cen[0], q.y - cen[1]), p = [q.x - (q.x - cen[0]) / l * 5, q.y - (q.y - cen[1]) / l * 5]; if (p[0] > -170) T.push(p); }
  for (let i = 0; i < 60; i++) { const f = i / 60; T.push([-179 + (i % 3) * 5, 330 - f * 225]); } for (let i = 0; i < 60; i++) T.push([-2 + (i % 2 ? 6 : -6) * .7, 330 - i * 7]);
  const cr = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), mat(0x3f7436), T.length), tr = new THREE.InstancedMesh(new THREE.CylinderGeometry(.18, .25, 1, 5), mat(0x6b4d33), T.length), M = new THREE.Matrix4();
  T.forEach(([e, n], i) => { const h = 4 + (i * 7 % 5) * .5; M.makeScale(2.1, 2.4, 2.1).setPosition(e, h + 1, -n); cr.setMatrixAt(i, M); M.makeScale(1.4, h, 1.4).setPosition(e, h / 2 + .3, -n); tr.setMatrixAt(i, M); });
  S.trees = [cr, tr]; add('pond', cr, C.cards.cons); add('pond', tr, C.cards.cons);
  label('pond', '保育區（維持鹽田水域）', -270, 230, 12, false, 2600);
}

// ---------- 管線與水流 ----------
function buildPipe() {
  const land = C.land.map(p => [p[0], p[1], 3]), end = [...C.shore, 1], OR = 0xe8590c, GR = 0x1f9d55;
  const sea = (q, k) => { const o = [], a = [C.shore[0], C.shore[1]]; for (let i = 0; i <= 14; i++) { const t = i / 14, e = a[0] + (q[0] - a[0]) * t, n = a[1] + (q[1] - a[1]) * t; o.push([e, n + k, Math.min(1, depthAt(e, n) + 2.4)]); } return o; };
  const A = offset(land.map(p => [p[0], p[1]]), 5).map(p => [...p, 3]), B = offset(land.map(p => [p[0], p[1]]), -5).map(p => [...p, 3]);
  const v = l => l.map(p => V(p[0], p[1], p[2])), mi = mat(OR, { emissive: OR, emissiveIntensity: .25 }), mo = mat(GR, { emissive: GR, emissiveIntensity: .25 });
  add('pipe', tube(v([...A, end]), 3.2, mi), C.cards.land); add('pipe', tube(v([...B, end]), 3.2, mo), C.cards.land);
  const sg = new THREE.Group(); S.seaPipe = sg; G('pipe').add(sg);
  const si = sea(C.intake, 6), so = sea(C.c2, -6), pg = new THREE.Group(); G('pipe').add(pg); S.pg = pg;
  S.seaTubes = () => { pg.children.slice().forEach(o => { o.geometry.dispose(); pg.remove(o); }); for (const [q, m, c] of [[si, mi, C.cards.intake], [so, mo, C.cards.out1]]) { const o = tube(q.map(p => V(p[0], p[1], p[2] * (p[2] < 0 ? S.ve : 1))), 3, m); o.userData.card = c; pg.add(o); } };
  const head = (p, m, card, h = 1.9) => { const d = depthAt(...p), o = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 2.4, h, 12), m); o.position.set(p[0], d + h / 2, -p[1]); o.scale.set(2.2, 1, 2.2); o.userData.card = card; sg.add(o); };
  const d = depthAt(...C.intake), ih = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 2.4, 24), mi); ih.position.set(C.intake[0], d + 3.1, -C.intake[1]); ih.userData.card = C.cards.intake; sg.add(ih);
  C.o1.forEach(p => head(p, mo, C.cards.out1)); C.o2.forEach(p => head(p, mo, C.cards.out2));
  label('pipe', '取水口', ...C.intake, 60, false, 11000); label('pipe', '排放位置 1', ...C.c1, 60, false, 11000); S.lb2 = label('pipe', '排放位置 2', ...C.c2, 60, false, 11000);
  // 水流：取水往陸、鹵水往海
  const fi = path([...si].reverse().concat([...A].reverse())), fo = path([...B, ...so]), N = 90, geo = new THREE.SphereGeometry(5, 8, 6);
  const mk = c => { const m = new THREE.InstancedMesh(geo, flat(c), N); m.frustumCulled = false; m.renderOrder = 3; return m; }, a = mk(0xffd9bf), b = mk(0xc9f5d8); S.flow = [a, b]; G('pipe').add(a, b);
  const M = new THREE.Matrix4(); let ph = 0;
  tick.push(dt => { if (!ON.pipe || !a.visible) return; ph += dt * 1.29 * S.speed; const lim = S.ph === 'op1' ? fo.L - Math.hypot(C.c2[0] - C.c1[0], C.c2[1] - C.c1[1]) : fo.L; for (const [m, r, l] of [[a, fi, fi.L], [b, fo, lim]]) { for (let i = 0; i < N; i++) { const q = at(r, (ph + i * l / N) % l); M.makeTranslation(q.x, q.z < 0 ? q.z * S.ve + 3 : q.z + 2, -q.y); m.setMatrixAt(i, M); } m.instanceMatrix.needsUpdate = true; } });
}

// ---------- 鹵水：包絡值校正到表 7.2.3-3，潮流往復 ----------
const RAMP = [[.1, [255, 236, 150, 90]], [.3, [254, 200, 90, 140]], [.6, [244, 130, 80, 175]], [.9, [214, 60, 100, 200]], [1.3, [150, 40, 150, 220]], [2, [90, 20, 130, 235]]];
const envAt = (E, r) => { if (r <= E[0][0]) return E[0][1]; for (let i = 1; i < E.length; i++) if (r <= E[i][0]) { const t = Math.log(r / E[i - 1][0]) / Math.log(E[i][0] / E[i - 1][0]); return E[i - 1][1] + (E[i][1] - E[i - 1][1]) * t; } return E.at(-1)[1] * (300 / r) ** .9 * Math.exp(-(r - 300) / 450); };
function salt(e, n, tide) { let s = 0; const a = 22 * Math.PI / 180, dx = Math.sin(a), dy = Math.cos(a), sg = tide >= 0 ? 1 : -1, k = Math.abs(tide); [C.c1, C.c2].forEach((c, i) => { if (C.brine.pos[i].ph > (S.ph === 'op2' ? 2 : S.ph === 'op1' ? 1 : 0)) return; const x = e - c[0], y = n - c[1], r = Math.hypot(x, y) || .1, cs = (x * dx + y * dy) * sg / r, dir = 1 - k + k * (.12 + .88 * ((1 + cs) / 2) ** 2.2); s = Math.max(s, envAt(C.brine.pos[i].env, r) * (r < 15 ? 1 : dir)); }); return s; }
function buildBrine() {
  const N = 180, R = 1500, cv = el('canvas'); cv.width = cv.height = N; const x = cv.getContext('2d'), im = x.createImageData(N, N), t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace;
  const c = [(C.c1[0] + C.c2[0]) / 2, (C.c1[1] + C.c2[1]) / 2], g = new THREE.PlaneGeometry(2 * R, 2 * R, 40, 40), P = g.attributes.position; g.rotateX(-Math.PI / 2);
  for (let i = 0; i < P.count; i++) P.setY(i, depthAt(c[0] + P.getX(i), c[1] - P.getZ(i)) + .9); 
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, side: THREE.DoubleSide })); m.position.set(c[0], 0, -c[1]); m.renderOrder = 0;
  m.userData.card = { t: '鹵水鹽度增量', rows: [['排放鹽度', '55 psu'], ['背景鹽度', '35.1 psu'], ['應變門檻', '非出水口測站超過 38 psu']], note: '示意。50～300 m 的最大增量等於書件三維模式結果；300 m 以外的衰減、方向分布與潮汐往復是自行假設，不是書件模式輸出。鹵水較重，沿海床移動。', src: '表 7.2.3-3、7.2.3 節、8.1.2 節' };
  S.brG = new THREE.Group(); S.brG.add(m); G('brine').add(S.brG);
  const rings = new THREE.Group(); for (const [i, q] of [C.c1, C.c2].entries()) for (const r of [100, 300]) { const pts = []; for (let k = 0; k <= 72; k++) { const e = q[0] + Math.cos(k / 36 * Math.PI) * r, n = q[1] + Math.sin(k / 36 * Math.PI) * r; pts.push(V(e, n, depthAt(e, n) + 1.3)); } const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0xffffff })); l.userData.two = i === 1; rings.add(l); } S.rings = rings; S.brG.add(rings);
  let acc = 1; S.tide = 0; S.tt = 0;
  const draw = () => { const d = im.data; for (let j = 0, k = 0; j < N; j++) for (let i = 0; i < N; i++, k += 4) { const v = salt(c[0] - R + (i + .5) * 2 * R / N, c[1] + R - (j + .5) * 2 * R / N, S.tide); let q = null; for (const [th, col] of RAMP) if (v >= th) q = col; if (q) { d[k] = q[0]; d[k + 1] = q[1]; d[k + 2] = q[2]; d[k + 3] = q[3]; } else d[k + 3] = 0; } x.putImageData(im, 0, 0); t.needsUpdate = true; };
  S.drawBrine = draw;
  tick.push(dt => { S.tt += dt * S.speed * 60; S.tide = Math.sin(S.tt / 44712 * 2 * Math.PI); acc += dt; if (acc > .25 && ON.brine) { acc = 0; draw(); const o = $('tide'); if (o) o.textContent = Math.abs(S.tide) < .15 ? '轉流' : S.tide > 0 ? '漲潮，往北北東' : '退潮，往南南西'; } });
}

// ---------- 交通 ----------
const isCon = () => S.ph === 'con', isOp = () => S.ph[0] === 'o';
const pauseFill = () => S.month >= 10 || S.month <= 4;
const nTruck = () => isCon() ? (pauseFill() ? Math.min(S.n, C.truck.max - C.truck.fill) : S.n) : 0;
const addPCU = () => isCon() ? nTruck() * C.truck.pce : isOp() ? 18 : 0;
const losOf = r => !addPCU() ? r[2] : isOp() ? r[4] : r[3];
function buildTraffic() {
  S.los = [];
  C.traffic.forEach((s, si) => { [s.A, s.B].forEach((seg, ax) => { [0, 1].forEach(dir => { // 0=北或西、1=南或東；靠右
      const list = seg.map(p => { let q = p; const a = p[0], b = p.at(-1), fw = ax === 0 ? b[1] >= a[1] : b[0] <= a[0]; if (!fw) q = [...p].reverse(); if (dir) q = [...q].reverse(); return { p: offset(q, 17), w: 13 }; });
      const m = new THREE.Mesh(ribbon(list, 2.6), flat(0xffffff)); m.renderOrder = 3; const d = ax * 2 + dir; m.userData.live = () => trafCard(s, d); add('traf', m); S.los.push([m, si, d]); }); }); label('traf', s.n, ...s.c, 60, false, 12000); });
  // 傾卸卡車
  const P = C.routes.map(r => path(r.p)), tk = [], paint = [0xd9480f, 0x2b6cb0, 0xe9ecef].map(c => mat(c)), dk = mat(0x23282b), soil = mat(0x8a6a43), bed = mat(0xf2a900);
  const BG = (w, h, l, x, y, z) => new THREE.BoxGeometry(w, h, l).translate(x, y, z), gm = { cab: BG(2.5, 2.4, 2.2, 0, 2, 3), ch: BG(2.2, .5, 8, 0, .9, 0), box: BG(2.5, 1.7, 5.4, 0, 2.1, -1.1), so: BG(2.2, .8, 5, 0, 3.1, -1.1), wh: BG(2.6, 1, 1, 0, .5, 0), gl: BG(2.3, .9, .1, 0, 2.6, 4.11) };
  const make = i => { const g = new THREE.Group(), a = (q, m, z = 0) => { const o = new THREE.Mesh(q, m); o.position.z = z; o.userData.live = truckCard; g.add(o); return o; }; a(gm.cab, paint[i % 3]); a(gm.ch, dk); a(gm.box, bed); a(gm.gl, dk); a(gm.wh, dk, 2.8); a(gm.wh, dk, -1.6); a(gm.wh, dk, -3); const so = a(gm.so, soil); G('truck').add(g); return { g, so, r: i % P.length, s: 0, id: i }; };
  S.trucks = tk; S.setTrucks = () => { const n = nTruck(), v = C.truck.v / 3.6, want = P.map(r => Math.round(n / P.length / 3600 * (2 * r.L / v + 600))); const N = want.reduce((a, b) => a + b, 0); while (tk.length < N) tk.push(make(tk.length)); while (tk.length > N) G('truck').remove(tk.pop().g); let k = 0; want.forEach((w, r) => { for (let i = 0; i < w; i++, k++) { const T = 2 * P[r].L + 600 * v; tk[k].r = r; tk[k].s = i * T / w; } }); };
  tick.push(dt => { if (!ON.truck) return; const v = C.truck.v / 3.6; for (const t of tk) { const r = P[t.r], T = 2 * r.L + 600 * v; t.s = (t.s + v * dt * Math.min(S.speed, 20)) % T; const back = t.s > r.L + 600 * v, d = back ? T - t.s : Math.min(t.s, r.L), q = at(r, d), sg = back ? -1 : 1, hx = q.hx * sg, hy = q.hy * sg; t.g.position.set(q.x + hy * 4, 1.8, -(q.y - hx * 4)); t.g.rotation.y = Math.atan2(hx, -hy); t.so.visible = !back; } });
  const k = 3.5; const mk0 = make; S.truckScale = k; const orig = S.setTrucks; S.setTrucks = () => { orig(); tk.forEach(t => t.g.scale.setScalar(k)); };
}
const DIR = [['ra', '往北'], ['ra', '往南'], ['rb', '往西'], ['rb', '往東']];
function trafCard(s, d) { const r = s[S.day][d], q = r[1] + addPCU(); return { t: s.n, rows: [['方向', `${s[DIR[d][0]]}　${DIR[d][1]}`], ['道路容量', fmt(r[0]) + ' PCU/hr'], ['背景流量', fmt(r[1], 1) + ' PCU/hr'], ['增加流量', fmt(addPCU()) + ' PCU/hr'], ['V/C', (q / r[0]).toFixed(2)], ['服務水準', losOf(r)]], note: '服務水準採書件預測等級。車次低於尖峰時，仍以書件尖峰等級表示（偏保守）。', src: '表 7.9-1、表 7.9-2' }; }
const truckCard = () => ({ t: '傾卸卡車', rows: [['尖峰單向', nTruck() + ' 車次/時'], ['換算', nTruck() * 2 + ' PCU/時（每車 2.0）'], ['畫面車數', S.trucks.length + ' 台，為全路線同時在途']], note: '路線依圖 7.5-1 的兩個方向：台61線與台17線轉南26線。車輛放大 3.5 倍。兩線各半為假設。', src: '表 7.4-4、圖 7.5-1' });

// ---------- 噪音 ----------
const nzL = d => { const [a, da, b, dbb] = C.noise.ref, k = (a - b) / Math.log10(dbb / da); return a - k * Math.log10(Math.max(d, da) / da) + 10 * Math.log10(Math.max(nTruck(), .01) / C.truck.max); };
function nzVal(r) { if (S.ph === 'now') return { p: [r.bg], s: r.bg }; if (isOp()) { return { p: [r.bg, r.otr, r.omc], s: db([r.bg, r.otr, r.omc]) }; } const t = nTruck() ? r.tr + 10 * Math.log10(nTruck() / C.truck.max) : -99; return { p: [r.bg, t, r.mc], s: db([r.bg, t, r.mc]) }; }
function buildNoise() {
  S.nzG = new THREE.Group(); G('nz').add(S.nzG); S.rc = [];
  for (const r of C.noise.rc) { const g = new THREE.Mesh(new THREE.CylinderGeometry(14, 14, 1, 20).translate(0, .5, 0), mat(0x7b3fa0)); g.position.set(r.p[0], 1, -r.p[1]); g.userData.live = () => nzCard(r); add('rcpt', g); S.rc.push([r, g, label('rcpt', r.n, ...r.p, 150, false, 14000)]); }
}
function nzCard(r) { const v = nzVal(r), nm = isOp() ? ['背景', '營運交通', '設備運轉'] : ['背景', '施工交通', '施工機具']; return { t: r.n, rows: [...v.p.map((x, i) => [nm[i], x === 29.9 ? '<30 dB(A)' : x < 0 ? '–' : x.toFixed(1) + ' dB(A)']), ['合成音量', v.s.toFixed(1) + ' dB(A)'], ['日間標準', r.std + ' dB(A)'], ['增量', '+' + (v.s - r.bg).toFixed(1)]], note: '管制區：' + r.cls + '。合成值由三項能量加總；車次 41 時等於書件 ' + r.sum + '，營運時等於 ' + r.osum + '。', src: '表 7.4-3、7.4-5、7.4-6、7.4-7' }; }
function drawNoise() {
  S.nzG.children.slice().forEach(o => { o.geometry.dispose(); o.material.dispose(); S.nzG.remove(o); }); const n = nTruck();
  if (n) [[55, 0xf7e08a], [60, 0xf0a04b], [65, 0xd9472b]].forEach(([lv, c], i) => { let d = 8; if (nzL(8) < lv) return; while (nzL(d) > lv && d < 900) d += 1; const list = C.routes.map(r => ({ p: r.p, w: 2 * d })); const m = new THREE.Mesh(ribbon(list, 1.7 + i * .25), flat(c, { transparent: true, opacity: .75, depthWrite: true })); m.renderOrder = 2; m.userData.card = { t: `施工交通噪音 ${lv} dB(A) 以上`, rows: [['離道路中心', d + ' m 以內']], note: '示意。以書件青鯤鯓橋 72.0 與鯤鯓國小 42.1 dB(A) 兩點求出距離衰減；兩條路線都套用同樣的車次，偏保守。', src: '表 7.4-5' }; S.nzG.add(m); });
  for (const [r, g, lb] of S.rc) { const v = nzVal(r).s; g.scale.y = v * 1.9; g.material.color.set(v > r.std ? '#b3261e' : '#7b3fa0'); lb.position.y = v * 1.9 + 14; lb.element.textContent = `${r.n} ${v.toFixed(1)} dB(A)`; }
}

// ---------- 空品：高斯擴散篩選 ----------
const STB = { B: [.16, .12, 0], C: [.11, .08, .0002], D: [.08, .06, .0015], E: [.06, .03, .0003] };
function conc(e, n) { const a = (S.wd + 180) * Math.PI / 180, ux = Math.sin(a), uy = Math.cos(a), [sy, sz, k] = STB[S.stab]; let q = 0; for (const s of C.air.src) { const x = e - s.p[0], y = n - s.p[1], dn = x * ux + y * uy, cr = x * uy - y * ux; if (dn < -s.s / 2) continue; const D = Math.max(dn, 0) + 1, Sy = Math.hypot(s.s / 4.3, sy * D / Math.sqrt(1 + 1e-4 * D)), Sz = Math.hypot(2, S.stab === 'E' ? sz * D / (1 + k * D) : S.stab === 'B' ? sz * D : sz * D / Math.sqrt(1 + k * D)); q += s.e[S.pol === 'no2' ? 'nox' : S.pol] * 1e6 / (Math.PI * S.ws * Sy * Sz) * Math.exp(-cr * cr / (2 * Sy * Sy)); } return S.pol === 'no2' ? q / 1.88 : q; }
const AR = [[.02, [255, 240, 170, 90]], [.05, [254, 205, 100, 130]], [.12, [253, 141, 60, 165]], [.3, [227, 60, 40, 190]], [.6, [150, 0, 50, 210]]];
function buildAir() {
  const N = 260, M = 200, B = [-4200, -3300, 3400, 3000], cv = el('canvas'); cv.width = N; cv.height = M; const x = cv.getContext('2d'), im = x.createImageData(N, M), t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(B[2] - B[0], B[3] - B[1]).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false })); m.position.set((B[0] + B[2]) / 2, 4, -(B[1] + B[3]) / 2); m.renderOrder = 4; m.userData.live = () => ({ t: '施工揚塵與機具廢氣', rows: [['網格最大增量', fmt(S.airMax, 1) + ' ' + aU()], ['書件計畫區外最大增量', C.air.mx[S.pol] + ' ' + aU()]], note: '示意／篩選估算。單一風向的小時濃度，不能和書件 ISCST3 全年模擬的 24 小時值直接相比。NO₂ 假設 NOx 全部轉換，偏高估。', src: '表 7.3-4（排放量）、表 7.3-6' }); S.airM = m; add('air', m);
  S.arc = C.air.rc.map(r => { const o = new THREE.Mesh(new THREE.CylinderGeometry(16, 16, 60, 18), mat(0x12262b)); o.position.set(r.p[0], 30, -r.p[1]); o.userData.live = () => airCard(r); add('air', o); return [r, label('air', r.n, ...r.p, 80, false, 14000)]; });
  C.air.src.forEach(s => label('air', s.n, ...s.p, 40, true, 14000));
  S.drawAir = () => { const mx = C.air.mx[S.pol], d = im.data; S.airMax = 0; const on = isCon(); m.visible = on; for (let j = 0, k = 0; j < M; j++) for (let i = 0; i < N; i++, k += 4) { const v = on ? conc(B[0] + (i + .5) * (B[2] - B[0]) / N, B[3] - (j + .5) * (B[3] - B[1]) / M) : 0; if (v > S.airMax) S.airMax = v; let q = null; for (const [f, c] of AR) if (v >= f * mx) q = c; if (q) { d[k] = q[0]; d[k + 1] = q[1]; d[k + 2] = q[2]; d[k + 3] = q[3]; } else d[k + 3] = 0; } x.putImageData(im, 0, 0); t.needsUpdate = true; for (const [r, l] of S.arc) l.element.textContent = on ? `${r.n} +${conc(...r.p).toFixed(2)}` : r.n; };
}
const aU = () => S.pol === 'no2' ? 'ppb' : 'μg/m³';
function airCard(r) { const v = isCon() ? conc(...r.p) : 0; return { t: r.n, rows: [['此風向小時增量（估算）', v.toFixed(2) + ' ' + aU()], ['書件最大增量', r.r[S.pol] + ' ' + aU()], ['書件背景值', C.air.bg[S.pol] + ' ' + aU()], ['標準', C.air.std[S.pol] ? C.air.std[S.pol] + ' ' + aU() : '現行無']], note: '背景值取 109 年臺南測站最大值，PM2.5 背景已超過標準。書件粒狀物為 24 小時值，NO₂ 為小時值。', src: '表 7.3-5' }; }

// ---------- 生態 ----------
function buildEco() {
  const ln = (p, w, c, y, card) => { const m = new THREE.Mesh(ribbon([{ p: [...p, p[0]], w }], y), flat(c)); m.renderOrder = 3; add('eco', m, card); };
  ln(C.buf1k, 14, 0x2b6cb0, 3, { t: '陸域生態對照區', rows: [['範圍', '廠區及管線周界外推 50 m 至 1 km']], note: '由模型的廠界與管線外推，和書件手繪範圍略有差異。', src: '表 8.2-2～8.2-4' });
  ln(C.buf50, 9, 0xd9480f, 3.4, { t: '陸域生態衝擊區', rows: [['範圍', '廠區及管線周界外推 50 m 內'], ['黑面琵鷺應變', '施工期間在此範圍發現，調查加密到每週 1 次；連續 4 次有紀錄就召開專家會議']], note: '', src: '8.1.7 節、表 8.2-3' });
  for (const [k, p] of Object.entries(C.eco)) { const hit = /S[123]|B2/.test(k), c = hit ? 0xd9480f : 0x2b6cb0, cd = { t: `海域生態測站 ${k}`, rows: [['類型', k[0] === 'B' ? '潮間帶' : '亞潮帶'], ['分組', hit ? '衝擊組（靠近取水口或管線）' : '對照組'], ['比對', '環評、施工、營運三個時期 × 衝擊與對照兩組']], note: '位置由圖 8.1-1 判讀，誤差約 100 m 以上。', src: '8.1.7 節、圖 8.1-1' }; const o = new THREE.Mesh(new THREE.CylinderGeometry(30, 30, 40, 20), mat(c)); o.position.set(p[0], 20, -p[1]); add('eco', o, cd); label('eco', `${k} ${hit ? '衝擊' : '對照'}`, ...p, 70, hit, 14000); }
  // 鳥類
  const wing = new THREE.BufferGeometry(); wing.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 1.6, 0, 0, -1.6, 4, .8, -.4, 0, 0, 1.6, -4, .8, -.4, 0, 0, -1.6], 3)); wing.computeVertexNormals();
  S.birds = C.birds.map(([n, p, t], i) => { const col = [0xffffff, 0x9aa7ad, 0xf4f4f4, 0xa86b3c][i], k = i ? 3 : 7, g = new THREE.InstancedMesh(wing, flat(col), k); g.frustumCulled = false; g.userData.card = { t: n, rows: [['書件紀錄', t]], note: (i ? '' : '每年 10 月至隔年 4 月在臺南海岸度冬；頂山主棲地距廠址約 1.5 km。書件承諾這段期間暫停基地填土。') + '飛行動作、數量與大小都是示意，體型放大。', src: '圖 6.3-5、7.6.1 節' }; add('bird', g); const l = label('bird', n, ...p, 110, false, 9000); return { g, p, k, l, i }; });
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(); let t = 0;
  tick.push(dt => { if (!ON.bird) return; t += dt; for (const b of S.birds) { for (let i = 0; i < b.k; i++) { const a = t * .25 + i * .5 + b.i, r = 90 + i * 14; E.set(0, -a + Math.PI, Math.sin(t * 7 + i) * .25); Q.setFromEuler(E); M.compose(V(b.p[0] + Math.cos(a) * r, b.p[1] + Math.sin(a) * r, 45 + 10 * Math.sin(a * 2 + i)), Q, new THREE.Vector3(5, 5, 5)); b.g.setMatrixAt(i, M); } b.g.instanceMatrix.needsUpdate = true; } });
  // 魚：每種用自己的外形
  S.fishG = new THREE.Group(); G('fish').add(S.fishG);
  const F = C.fish.map(([n, st, spec, qty], i) => { const g = new THREE.InstancedMesh(D.FAUNA.fish(spec), D.vmat(), 16), base = st === 'S5' ? C.c2 : C.c1; g.frustumCulled = false; g.userData.card = { t: n, rows: [['測站', st === '-' ? '六個亞潮帶測站合計' : st + '（靠近排放口）'], ['109 年紀錄', qty]], note: '魚群放在排放口附近，數量與泳動為示意，體型放大。', src: '6.3.2 節六' }; S.fishG.add(g); const p = [base[0] + Math.cos(i * 1.4) * 110, base[1] + Math.sin(i * 1.4) * 90], l = label('fish', n, ...p, 0, false, 900); return { g, c: p, i, l }; });
  tick.push(() => { if (!ON.fish) return; for (const f of F) { const d = depthAt(...f.c) * S.ve; f.l.position.y = d * .28; for (let i = 0; i < 16; i++) { const a = t * .12 * (f.i % 2 ? 1 : -1) + i * .39 + f.i, r = 35 + (i % 5) * 9; E.set(0, f.i % 2 ? -a + Math.PI : -a, 0); Q.setFromEuler(E); M.compose(V(f.c[0] + Math.cos(a) * r, f.c[1] + Math.sin(a) * r, d * (.45 + (i % 4) * .1)), Q, new THREE.Vector3(13, 13, 13)); f.g.setMatrixAt(i, M); } f.g.instanceMatrix.needsUpdate = true; } });
}
// 細部：放大箱、蚵架、刺網、剖面、停車與機車
function buildDetail() {
  const vm = D.vmat(), put = (k, m, c, r, s, card) => { const g = new THREE.Group(); g.add(m); g.position.set(c[0], 1.2, -c[1]); g.rotation.y = r * Math.PI / 180; g.scale.setScalar(s); if (card) g.traverse(x => { if (x.isMesh) x.userData.card ??= card; }); add(k, g); return g; };
  const loc = (o, x, z) => { const a = o.r * Math.PI / 180; return [o.c[0] + (x * Math.cos(a) + z * Math.sin(a)) * o.s, o.c[1] - (-x * Math.sin(a) + z * Math.cos(a)) * o.s]; };
  for (const o of [C.det.sub, C.det.tide]) { const T = D.tank(o); T.hot.forEach(q => q.boundingSphere = new THREE.Sphere(new THREE.Vector3(), o.w * 1.5)); const g = put('aqua', T.g, o.c, o.r, o.s, o.card); T.lbs.forEach(([t, x, y, z]) => label('aqua', t, ...loc(o, x, z), y * o.s + 1, false, o.w * o.s * 3.2)); label('aqua', o.t, ...o.c, (o.h + 6) * o.s); tick.push(dt => { if (ON.aqua && camera.position.distanceTo(g.position) < o.w * o.s * 14) T.step(dt); }); }
  const R = C.det.ro, T = D.CUT.ro(), rg = put('cut', new THREE.Mesh(T.g, vm), R.c, R.r, R.s, R.card); T.L.forEach(([t, x, y, z]) => label('cut', t, ...loc(R, x, z), y * R.s + 2, false, 700)); void rg;
  const rack = D.HERO.rack({}); for (const c of C.det.racks) put('boat', new THREE.Mesh(rack, vm), c, 28, 1.6, { t: '蚵架（示意）', rows: [['當地漁業', '牡蠣養殖與沿岸漁撈'], ['青山漁港', '99 年底船隻 109 艘、漁獲 1,246 噸']], note: '架子的位置與數量是示意，體型放大。', src: '第六章 青山漁港、養殖現況' });
  const net = D.HERO.net(); for (const [c, r] of C.det.nets) put('boat', new THREE.Mesh(net, vm), c, r, 1.6, { t: '底刺網（示意）', rows: [['用途', '當地漁民慣用漁法，也是 109 年魚類調查的方法'], ['109 年度結果', '10 目 28 科 43 種 528 尾']], note: '網具位置與大小為示意；實際底刺網放在海底，這裡把浮子畫在水面方便看。', src: '6.3.2 節六' });
  put('plant', D.parked({ c: [0, 0], nx: 14, ny: 1, f: .8 }), [-30, -78], 0, 1, { t: '停車場（示意）', rows: [], src: '5.1 節' });
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), sc = new THREE.Vector3();
  for (const [kd, n, v, ln, s] of [['car', 12, 16, 9, 3], ['car2', 10, 16, 9, 3], ['bus', 2, 12, 9, 3]]) for (const rt of C.routes) { const r = path(rt.p), I = new THREE.InstancedMesh(D.VEH[kd](), vm, n * 2); I.frustumCulled = false; add('truck', I, { t: '一般車流（示意）', rows: [['路線', rt.n]], note: '數量與間距為示意。' }); let t = n * 77; const f = dt => { t += dt * v * Math.min(S.speed, 20) / 5; let j = 0; for (const q of [1, -1]) for (let i = 0; i < n; i++) { let d = (t + i * r.L / n) % r.L; if (q < 0) d = r.L - d; const a = at(r, d); Q.setFromAxisAngle(Y, Math.atan2(a.hx * q, -a.hy * q)); I.setMatrixAt(j++, M.compose(V(a.x + a.hy * ln * q, a.y - a.hx * ln * q, 1.6), Q, sc.setScalar(s))); } I.instanceMatrix.needsUpdate = true; }; f(0); tick.push(dt => { if (ON.truck) f(dt); }); }
}
// 漁船：碼頭停泊依正射影像的實際岸線，航行船沿港口航道進出
function boatGeo(raft) {
  const col = (g, c) => { const k = new THREE.Color(c), n = g.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) k.toArray(a, i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g.index ? g.toNonIndexed() : g; };
  const bx = (w, h, l, x, y, z, c) => col(new THREE.BoxGeometry(w, h, l).translate(x, y, z), c), cy = (r, l, x, y, z, c, up) => { const g = new THREE.CylinderGeometry(r, r, l, 7); if (!up) g.rotateX(Math.PI / 2); return col(g.translate(x, y, z), c); };
  if (raft) return mergeGeometries([...[-1.2, -.6, 0, .6, 1.2].map(x => cy(.32, 9.5, x, .35, 0, 0xe8edf0)), bx(2.6, .12, 7.5, 0, .75, -.4, 0x9fb3a8), bx(1.6, 1.5, 1.6, 0, 1.5, -2.4, 0x3c8d5a), bx(.5, .8, .7, 0, .8, -4.8, 0x2b2f31), cy(.05, 2.4, 0, 2.8, -2.4, 0xd9480f, 1)]);
  const h = new THREE.Shape(); h.moveTo(-1.9, -7); h.lineTo(1.9, -7); h.lineTo(2.1, 2); h.quadraticCurveTo(1.7, 6, 0, 8.6); h.quadraticCurveTo(-1.7, 6, -2.1, 2); h.closePath();
  const ext = (d, sc) => new THREE.ExtrudeGeometry(h, { depth: d, bevelEnabled: false, curveSegments: 5 }).scale(sc, sc, 1).rotateX(-Math.PI / 2).rotateY(Math.PI);
  return mergeGeometries([col(ext(1.1, .94), 0x2b5f9e), col(ext(.55, 1).translate(0, 1.1, 0), 0xf3f1ea), bx(2.6, 2.1, 3.4, 0, 2.7, -2.6, 0xf7f7f3), bx(2.7, .6, 3.5, 0, 3.0, -2.6, 0x35505c), bx(3, .18, 4, 0, 3.85, -2.6, 0x2f7f6f), cy(.09, 4.2, 0, 5.6, -2.2, 0x8b8f92, 1), cy(.07, 3.6, 0, 3.4, 3, 0x8b8f92, 1), bx(3, .12, .12, 0, 5.4, 0, 0xf2d15a), bx(1.6, .5, 1.6, 0, 1.9, 1.4, 0xd9480f)]);
}
function buildBoats() {
  const card = { t: '漁船', rows: [['停泊', '沿正射影像（2023 年）看得到的碼頭岸線排列'], ['航行', '沿港口與航道進出、近岸作業']], note: '示意。船數、船型與航線不是書件資料，畫面放大 ' + C.boats.k + ' 倍。', src: '岸線：內政部國土測繪中心正射影像' };
  const m0 = new THREE.MeshLambertMaterial({ vertexColors: true }), k = C.boats.k, P = [[], []], rnd = i => { const v = Math.sin(i * 91.7) * 43758.5; return v - Math.floor(v); }; let c = 0;
  for (const q of C.boats.quay) { const r = path(q.p), st = q.raft ? 13 : 21; for (let d = st / 2; d < r.L; d += st) { if (rnd(++c) > q.f) continue; const a = at(r, d), h = Math.atan2(a.hx, -a.hy) + (q.x ? Math.PI / 2 : 0); P[q.raft ? 1 : 0].push([a.x, a.y, h]); } }
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), sc = new THREE.Vector3(k, k, k);
  const G0 = [boatGeo(false), boatGeo(true)], mv = C.boats.route.map((q, i) => ({ r: path(q.p), t: q.raft ? 1 : 0, n: q.n, i }));
  const work = C.boats.work.map((q, i) => ({ q, t: i % 3 === 2 ? 1 : 0, r: 90 + i * 17 % 120, s: i % 2 ? 1 : -1, i }));
  const cnt = [0, 1].map(t => P[t].length + mv.filter(m => m.t === t).reduce((a, m) => a + m.n, 0) + work.filter(w => w.t === t).length);
  const I = [0, 1].map(t => { const o = new THREE.InstancedMesh(G0[t], m0, cnt[t]); o.frustumCulled = false; add('boat', o, card); P[t].forEach(([e, n, h], i) => { Q.setFromAxisAngle(Y, h); M.compose(V(e, n, 1), Q, sc); o.setMatrixAt(i, M); }); return o; });
  const nW = mv.reduce((a, m) => a + m.n, 0) + work.length, wg = new THREE.BufferGeometry(); wg.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 2, 9, 0, -46, 6.5, 0, -46, 0, 0, 2, -6.5, 0, -46, -9, 0, -46], 3));
  const W = new THREE.InstancedMesh(wg, flat(0xffffff, { transparent: true, opacity: .55, depthWrite: false }), nW); W.frustumCulled = false; W.renderOrder = 3; G('boat').add(W);
  let t = 0; const step = dt => { t += dt * Math.min(S.speed, 20); const j = [P[0].length, P[1].length]; let w = 0; const put = (ty, e, n, h) => { Q.setFromAxisAngle(Y, h); M.compose(V(e, n, 1.1), Q, sc); I[ty].setMatrixAt(j[ty]++, M); W.setMatrixAt(w++, M); };
    for (const m of mv) for (let i = 0; i < m.n; i++) { const T = 2 * m.r.L, d = (t * 3.2 + i * T / m.n + m.i * 300) % T, b = d > m.r.L, q = at(m.r, b ? T - d : d), g = b ? -1 : 1; put(m.t, q.x + q.hy * 9 * g, q.y - q.hx * 9 * g, Math.atan2(q.hx * g, -q.hy * g)); }
    for (const x of work) { const a = x.i + x.s * t * 1.6 / x.r, dx = -Math.sin(a) * x.s, dy = Math.cos(a) * x.s; put(x.t, x.q[0] + Math.cos(a) * x.r, x.q[1] + Math.sin(a) * x.r, Math.atan2(dx, -dy)); }
    I.forEach(o => o.instanceMatrix.needsUpdate = true); W.instanceMatrix.needsUpdate = true; };
  tick.push(dt => { if (ON.boat) step(dt); }); step(0);
}
function buildCurrent() { const N = 420, m = new THREE.InstancedMesh(new THREE.BoxGeometry(4, 1, 46), flat(0xffffff, { transparent: true, opacity: .75 }), N), P = [], M = new THREE.Matrix4(), a = 22 * Math.PI / 180; m.frustumCulled = false; m.renderOrder = 3; for (let i = 0; i < N; i++) { const h = x => { const v = Math.sin(x * 127.1) * 43758.5; return v - Math.floor(v); }; P.push([-7200 + h(i + 1) * 4300, -2600 + h(i + 900.5) * 5600]); }; m.userData.card = { t: '海流（示意）', rows: [['主要流向', '漲潮北北東、退潮南南西'], ['平均流速', '0.31～0.61 m/s'], ['最大流速', '1.29 m/s']], note: '粒子以 0.5 m/s 振幅的半日潮往復。', src: '6.2.4 節（三）海流' }; add('cur', m); tick.push(dt => { if (!ON.cur) return; const d = S.tide * .5 * dt * S.speed * 6; for (let i = 0; i < N; i++) { const p = P[i]; p[0] += Math.sin(a) * d; p[1] += Math.cos(a) * d; if (p[1] > 3000) p[1] -= 5600; if (p[1] < -2600) p[1] += 5600; M.makeRotationY(-a).scale(new THREE.Vector3(1, 1, .25 + Math.abs(S.tide))).setPosition(p[0], 2, -p[1]); m.setMatrixAt(i, M); } m.instanceMatrix.needsUpdate = true; }); }

// ---------- 現況調查 ----------
function buildSurvey() { S.svO = new THREE.Group(); G('svy').add(S.svO); }
const svOf = () => C.surveys.filter(s => s.g === S.svG)[S.svI];
const over = (s, v, st) => { const q = st[3] ?? s.std; return v != null && q != null && (s.ty === 'min' ? v < q : v > q); };
function drawSurvey() {
  S.svO.children.slice().forEach(o => { o.element?.remove(); o.geometry?.dispose(); o.material?.dispose(); S.svO.remove(o); });
  const s = svOf(), all = s.st.flatMap(x => x[2]).filter(v => v != null), mx = Math.max(...all), mn = Math.min(...all), lo = s.std || s.st[0][3] || mn < mx * .5 ? 0 : mn - (mx - mn) * .6;
  for (const st of s.st) { const v = st[2][S.svD], bad = over(s, v, st), h = v == null ? 4 : 30 + 420 * (v - lo) / (mx - lo || 1), o = new THREE.Mesh(new THREE.CylinderGeometry(34, 34, h, 22), mat(v == null ? 0x9aa7ad : bad ? 0xb3261e : 0x1a7f8e)); o.position.set(st[1][0], h / 2 + 1, -st[1][1]); o.userData.card = { t: st[0], rows: [[s.n, v == null ? '無資料或低於偵測極限' : v + ' ' + s.u], ['日期', s.d[S.svD]], ['標準', st[3] ?? s.std ?? '無']], note: s.g === '海域水質' ? '測站位置由圖 8.2-4 判讀。圖上的示意管線與排放口表列座標相差數百公尺，所以 G、H 站看起來不在排放口正上方。' : '', src: s.src }; S.svO.add(o); const d = el('div', { class: 'lb' + (bad ? ' hot' : '') }); d.textContent = `${st[0].split('（')[0]} ${v ?? '–'}`; const l = new CSS2DObject(d); l.position.set(st[1][0], h + 24, -st[1][1]); l.userData.far = 14000; S.svO.add(l); }
  const t = $('svT'); if (!t) return; t.replaceChildren(table(['測站', ...s.d.map(x => x.replace(/^(\d+)\.(\d+)\.(\d+)/, '$1.$2.$3'))], s.st.map(st => [[st[0], 'nm'], ...st[2].map(v => [v ?? '–', over(s, v, st) ? 'bad' : ''])]), S.svD + 1));
  $('svS').textContent = `${s.src}。${s.std ? '標準 ' + (s.ty === 'min' ? '不低於 ' : '') + s.std + ' ' + s.u + '；' : ''}紅字為超過標準。`; $('svDo').textContent = s.d[S.svD]; $('svDate').max = s.d.length - 1;
}
const KC = { 空氣品質: 0x4a90d9, 噪音振動: 0x7b3fa0, 地面水質: 0x1a9fb0, 地下水質: 0x5b5b8c, 地下水質與土壤: 0x5b5b8c, 交通流量: 0xf2a900, 海域水質: 0x0b6e8a, 海域底質: 0x8a6a43, 海域生態: 0x2f8f4e };
function buildPlan() { S.planO = C.plan.map(p => { const g = new THREE.Group(), m = mat(KC[p.k]), o = new THREE.Mesh(new THREE.ConeGeometry(20, 56, 14).rotateX(Math.PI), m), b = new THREE.Mesh(new THREE.SphereGeometry(20, 14, 10), m); o.position.y = 28; b.position.y = 66; for (const x of [o, b]) x.userData.live = () => ({ t: `${p.k}：${p.n}`, rows: [['項目', p.i], ['頻率', p.f[S.plP] || '本階段不監測']], note: '尚無監測數據。書件只有監測計畫；施工與營運階段的季報要向開發單位取得。位置由圖面判讀。', src: { pre: '表 8.2-2、圖 8.2-4', con: '表 8.2-3、圖 8.2-5', op: '表 8.2-4、圖 8.2-6' }[S.plP] }); g.add(o, b); g.position.set(p.p[0], 1, -p.p[1]); G('plan').add(g); const l = new CSS2DObject(Object.assign(el('div', { class: 'lb' }), { textContent: p.n })); l.position.y = 100; l.userData.far = 5200; g.add(l); return [p, g]; }); S.plP = 'pre'; }
function drawPlan() { const by = {}; for (const [p, g] of S.planO) { g.visible = p.ph.includes(S.plP); if (g.visible) (by[p.k] ??= []).push(p); } $('plT')?.replaceChildren(table(['類別', '點數', '頻率'], Object.entries(by).map(([k, v]) => [k, [v.length, 'n'], v[0].f[S.plP]]))); }

// ---------- 介面 ----------
function table(h, rows, hi = -1) { const cell = (x, i) => { const [v, c] = Array.isArray(x) ? x : [x, '']; const e = el('td', { class: c }); e.append(v?.nodeType ? v : String(v)); if (i === hi) e.style.background = 'var(--sf)'; return e; }; return el('div', { class: 'scroll' }, el('table', {}, el('thead', {}, el('tr', {}, ...h.map(x => el('th', { scope: 'col' }, x)))), el('tbody', {}, ...rows.map(r => el('tr', {}, ...r.map(cell)))))); }
function showCard(c) { const k = $('card'); k.replaceChildren(el('button', { class: 'x', 'aria-label': '關閉說明', onclick: hideCard }, '×'), el('h2', {}, c.t)); if (c.rows?.length) k.append(table2(c.rows)); if (c.note) k.append(el('p', {}, c.note)); if (c.src) k.append(el('p', { class: 'note' }, '出處：' + c.src)); k.hidden = false; k.scrollTop = 0; }
const table2 = r => el('table', {}, el('tbody', {}, ...r.map(([a, b]) => el('tr', {}, el('th', { scope: 'row' }, a), el('td', {}, b)))));
function hideCard() { $('card').hidden = true; }
const seg = (id, opts, cur, fn, cls = '') => { const d = el('div', { class: 'seg ' + cls, id, role: 'group' }); d.append(...opts.map(([k, n]) => el('button', { type: 'button', 'aria-pressed': k === cur, onclick: e => { d.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b === e.currentTarget)); fn(k); } }, n))); return d; };
const range = (id, n, a, b, st, v, f, fn) => { const o = el('output', { for: id }, f(v)), i = el('input', { type: 'range', id, min: a, max: b, step: st, value: v, oninput: e => { o.textContent = f(+e.target.value); fn(+e.target.value); } }); return el('div', { class: 'r' }, el('label', { for: id }, n), i, o); };
const sel = (id, n, opts, fn, v) => { const s = el('select', { id, onchange: e => fn(e.target.value) }, ...opts.map(([k, t]) => el('option', { value: k }, t))); if (v != null) s.value = v; return el('div', { class: 'r' }, el('label', { for: id }, n), s); };
const h3 = t => el('h3', {}, t), note = t => el('p', { class: 'note' }, t), det = (t, ...c) => el('details', {}, el('summary', {}, t), ...c), box = id => el('div', { id });
const leg = a => el('div', { class: 'leg' }, ...a.map(([c, t]) => { const i = el('i'); i.style.background = c; return el('span', {}, i, t); }));
const rgba = c => `rgb(${c[0]},${c[1]},${c[2]})`;
const compass = d => ['北', '東北', '東', '東南', '南', '西南', '西', '西北'][Math.round(d / 45) % 8];
function panels() {
  $('p0').replaceChildren(h3('開發階段'), seg('ph', C.phases.map(p => [p.k, p.n]), S.ph, k => { S.ph = k; refresh(); }), box('phI'),
    range('month', '月份', 1, 12, 1, S.month, v => v + ' 月', v => { S.month = v; refresh(); }), box('monI'),
    h3('施工運輸'), range('n', '尖峰車次', 0, C.truck.max, 1, S.n, v => v + ' 車/時', v => { S.n = v; refresh(); }), note('單向每小時車次，只在施工期作用。41 車次是書件尖峰值：土方 33、混凝土 7、其他建材 1。'),
    h3('時間與高程'), range('speed', '模擬速度', 1, 60, 1, S.speed, v => v + '×', v => S.speed = v), range('ve', '水深放大', 1, 12, 1, S.ve, v => v + '×', v => { S.ve = v; vert(); }), range('sea', '海面不透明', 10, 100, 2, S.sea * 100, v => v + '%', v => { S.sea = v / 100; mapMat.uniforms.uSea.value = S.sea; }),
    h3('開發前地貌'), seg('era', [[0, '現況'], ...C.eras.map((e, i) => [i + 1, e.n])], 0, k => { S.era = k; era(); }, 's3'), range('mix', '疊合比例', 0, 100, 5, 100, v => v + '%', v => { S.mix = v / 100; era(); }), note('兩張都是經建版地形圖。場址在民國 82 年與 90 年都是七股鹽場的鹽田。'),
    el('button', { class: 'btn', type: 'button', id: 'snd', 'aria-pressed': 'false', style: 'width:100%;margin-top:14px', onclick: toggleAudio }, '開啟背景音效'));
  $('p1').replaceChildren(h3('鹵水擴散'), box('brI'), leg(RAMP.map(([v, c]) => [rgba(c), `≥${v} psu`])), note('增量，背景 35.1 psu。白圈為離排放口 100 m 與 300 m。300 m 內的最大值等於書件；形狀、方向與更遠處為示意。'),
    h3('道路服務水準'), seg('day', [['wd', '平日'], ['hd', '假日']], S.day, k => { S.day = k; refresh(); }), box('trI'), leg([[LOSC.A, 'A 級'], [LOSC.B, 'B 級']]),
    h3('噪音'), box('nzI'), leg([['#f7e08a', '55'], ['#f0a04b', '60'], ['#d9472b', '65 dB(A) 以上']]),
    h3('施工空氣品質'), sel('pol', '污染物', [['pm10', 'PM10'], ['pm25', 'PM2.5'], ['tsp', 'TSP'], ['no2', 'NO₂']], v => { S.pol = v; air(); }, S.pol), range('wd', '風向來自', 0, 315, 45, S.wd, compass, v => { S.wd = v; air(); }), range('ws', '風速', 1, 8, .5, S.ws, v => v + ' m/s', v => { S.ws = v; air(); }), sel('stab', '穩定度', [['B', '不穩定 B'], ['C', '略不穩定 C'], ['D', '中性 D'], ['E', '穩定 E']], v => { S.stab = v; air(); }, S.stab), box('aiI'),
    h3('用電與碳排'), box('coI'), h3('景觀美質'), box('laI'));
  const gs = [...new Set(C.surveys.map(s => s.g))]; S.svG = gs[0];
  const items = () => C.surveys.filter(s => s.g === S.svG).map((s, i) => [i, s.n]);
  const pick = box('svP'), redo = () => pick.replaceChildren(sel('svK', '測項', items(), v => { S.svI = +v; drawSurvey(); }, S.svI)); redo();
  $('p2').replaceChildren(h3('現況調查測值'), seg('svG', gs.map(g => [g, g]), S.svG, k => { S.svG = k; S.svI = 0; S.svD = 0; $('svDate').value = 0; redo(); drawSurvey(); }, 's3'), pick,
    el('div', { class: 'r' }, el('label', { for: 'svDate' }, '日期'), el('input', { type: 'range', id: 'svDate', min: 0, max: 4, step: 1, value: 0, oninput: e => { S.svD = +e.target.value; drawSurvey(); } }), el('output', { id: 'svDo', for: 'svDate' })), box('svT'), el('p', { class: 'note', id: 'svS' }),
    el('button', { class: 'btn', type: 'button', onclick: () => theme(THEMES.findIndex(t => t[0] === '調查測值')) }, '在地圖上看測值'),
    h3('環境監測計畫'), seg('plP', [['pre', '施工前'], ['con', '施工'], ['op', '營運']], S.plP, k => { S.plP = k; setL('plan', true); drawPlan(); }, 's3'), box('plT'), note('書件目前只有監測計畫，沒有施工或營運的季監測數據。取得季報後可以放進這裡播放。'));
  $('p3').replaceChildren(...LAYERS.map(([n, ks]) => el('section', {}, h3(n), ...ks.map(([k, t, c]) => { const i = el('i'); i.style.background = c; return el('label', { class: 'ck' }, el('input', { type: 'checkbox', id: 'L_' + k, onchange: e => setL(k, e.target.checked) }), i, t); }))), note(`${C.docs}。擴散、噪音帶、動物、船舶與廠房配置都是示意，數值請以書件為準。`));
  $('themes').replaceChildren(...THEMES.map(([n], i) => el('button', { type: 'button', 'aria-pressed': 'false', onclick: () => theme(i) }, n)));
}
function setL(k, on) { ON[k] = on; L[k].visible = on; const c = $('L_' + k); if (c) c.checked = on; }
function theme(i, jump) {
  if (GV) return GV.theme(i, jump);
  const [n, ks, v] = THEMES[i], keep = S.base === 'sat' ? ['map', 'bldg'] : ['map', 'road', 'bldg']; S.roadWas = S.base === 'sat' ? true : null; for (const [, a] of LAYERS) for (const [k] of a) setL(k, ks.includes(k) || keep.includes(k));
  const so = n === '鹵水擴散' ? 38 : 72; $('sea').value = so; $('sea').dispatchEvent(new Event('input'));
  if (n === '水下') setL('map', false), setL('road', false), setL('bldg', false);
  const need = { 交通噪音: 'con', 空氣品質: 'con', 鹵水擴散: 'op2', 水下: 'op2' }[n]; if (need && !(S.ph === need || (need === 'op2' && isOp()))) press('ph', C.phases.findIndex(p => p.k === need));
  if ((n === '交通噪音' || n === '空氣品質') && pauseFill()) { $('month').value = 6; $('month').dispatchEvent(new Event('input')); }
  if (n === '開發前') { if (S.ph !== 'now') press('ph', 0); if (!S.era) press('era', 1); } else if (S.era) press('era', 0);
  if (n === '調查測值') drawSurvey(); if (n === '生態' && !pauseFill()) { $('month').value = 11; $('month').dispatchEvent(new Event('input')); }
  document.querySelectorAll('#themes button').forEach((b, j) => b.setAttribute('aria-pressed', j === i)); hideCard();
  const [p, t] = v(C), P = V(p[0], p[1], p[2]), T = V(t[0], t[1], t[2] * S.ve / 6), nar = Math.max(1, 1.25 / camera.aspect); P.sub(T).multiplyScalar(nar).add(T); if (jump || calm) { camera.position.copy(P); controls.target.copy(T); tween = null; } else tween = { p: camera.position.clone(), t: controls.target.clone(), P, T, s: performance.now() };
}
const press = (id, i) => $(id).children[i].click();
function vert() { G('bed').scale.y = S.ve; S.seaPipe.scale.y = S.ve; S.seaTubes(); S.brG.scale.y = S.ve; }
async function setBase(b) {
  if (GV) return GV.setBase(b);
  S.base = b; $('base').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x.dataset.b === b)); const my = gen, u = mapMat.uniforms;
  if (b === 'sat' && C.files.sat && !S.sat) { $('satw').textContent = '影像載入中…'; try { const t = await tex(`cases/${C.id}/${C.files.sat}`); if (my !== gen) { t.dispose(); return; } S.sat = t; $('satw').textContent = ''; } catch { $('satw').textContent = '影像載入失敗'; S.base = 'osm'; } }
  if (S.base === 'sat' && S.sat) u.tMap.value = S.sat; else u.tMap.value = S.osm; attr();
  if (S.base === 'sat') { S.roadWas ??= ON.road; setL('road', false); } else if (S.roadWas != null) { setL('road', S.roadWas); S.roadWas = null; } if (S.era) era();
}
function attr() { $('attr').innerHTML = (S.base === 'sat' ? '正射影像：內政部國土測繪中心' : '地圖 © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> 貢獻者') + (S.era ? '；歷史地形圖：中央研究院臺灣百年歷史地圖' : ''); }
function era() { const u = mapMat.uniforms; u.uMix.value = S.era ? S.mix : 0; if (S.era) u.tHist.value = S.hist[S.era - 1]; attr(); const dev = !S.era; for (const k of ['road', 'bldg']) L[k].visible = dev && ON[k]; }
function air() { S.drawAir(); const b = $('aiI'); if (!isCon()) return b.replaceChildren(note('書件評估的空氣品質影響都在施工期。營運期只有通勤車輛，書件判定影響極微。')); b.replaceChildren(table(['受體', '此風向估算', '書件增量'], C.air.rc.map(r => [r.n, ['+' + conc(...r.p).toFixed(2), 'n'], ['+' + r.r[S.pol], 'n']])), note(`單位 ${aU()}。左欄是單一風向的小時濃度篩選估算，右欄是書件 ISCST3 結果${S.pol === 'no2' ? '（小時值）' : '（24 小時值）'}，兩者不能直接比較。書件計畫區外最大增量 ${C.air.mx[S.pol]}，出現在 TWD97 (155000, 2564000)。${S.pol === 'no2' ? '書件合成值 0.1400 ppm 高於標準 0.1 ppm。' : ''}`)); }
function refresh() {
  S.ol.forEach(o => o.visible = S.ph === 'now'); S.op.visible = isOp(); S.con.visible = isCon(); S.u2.forEach(g => g.visible = S.ph === 'op2'); S.trees.forEach(t => t.visible = isOp()); S.plantLb.visible = isOp();
  S.flow.forEach(f => f.visible = isOp()); S.brG.visible = isOp(); S.rings.children.forEach(r => r.visible = !r.userData.two || S.ph === 'op2'); G('pipe').children.forEach(o => { if (!S.flow.includes(o)) o.visible = S.ph !== 'now'; });
  S.birds[0].g.visible = S.birds[0].l.visible = pauseFill();
  S.setTrucks(); for (const [m, s, d] of S.los) m.material.color.set(LOSC[losOf(C.traffic[s][S.day][d])]);
  drawNoise(); vert(); air(); drawPlan(); drawSurvey(); S.drawBrine();
  const pr = C.carbon.prod[S.ph], low = S.month >= 6 && S.month <= 9;
  $('phI').replaceChildren(note({ now: '廢棄鹽田水域，高程約 −0.5 m。', con: '填土 24.2 萬 m³，基地由 −0.5 m 墊高到 +1.3 m；工期約 5 年（含前置作業 24 個月）。', op1: '每日最大產水 10 萬 m³，只用排放位置 1。', op2: '每日最大產水 20 萬 m³，取水 55.4 萬、排放 35.4 萬 m³。第 1 期營運 5 年後增設。' }[S.ph]));
  $('monI').replaceChildren(note(isCon() ? (pauseFill() ? `黑面琵鷺過境季節（10 月至隔年 4 月）暫停基地填土，土方車 33 車次停駛，實際 ${nTruck()} 車次/時。` : `非過境季節，可以填土；實際 ${nTruck()} 車次/時。`) : pr ? (low ? `6～9 月豐水期降載，單月產水不高於 ${pr[0]} 萬 m³。` : `10 月至隔年 5 月，單月產水不高於 ${pr[1]} 萬 m³。`) : '月份會影響候鳥、施工填土與營運產水量。'));
  const bp = C.brine.pos.filter(p => p.ph <= (S.ph === 'op2' ? 2 : S.ph === 'op1' ? 1 : 0));
  $('brI').replaceChildren(...(bp.length ? [el('p', { class: 'note' }, '潮流：', el('span', { id: 'tide' }, '–')), table(['最大增量（psu）', '50 m', '100 m', '200 m', '300 m'], bp.map(p => [p.n, ...p.env.slice(2).map(x => [x[1].toFixed(2), 'n'])])), note(`離排放口 14.9 m 處綜合增量 ${bp[0].env[1][1]} psu，合計 ${(35.1 + bp[0].env[1][1]).toFixed(1)} psu；書件的應變門檻是非出水口測站 38 psu。`)] : [note('營運後才會排放鹵水。')]));
  $('trI').replaceChildren(table(['路口', '北', '南', '西', '東'], C.traffic.map(s => [s.n, ...s[S.day].map(r => { const g = losOf(r), e = el('span', { class: 'g', title: 'V/C ' + ((r[1] + addPCU()) / r[0]).toFixed(2) }, g); e.style.background = LOSC[g]; return el('span', {}, e, ' ' + ((r[1] + addPCU()) / r[0]).toFixed(2)); })])), note(`數字為 V/C。每方向增加 ${addPCU()} PCU/時（書件：施工尖峰 82、營運 18）。`));
  $('nzI').replaceChildren(table(['受體', '背景', '合成', '增量', '標準'], C.noise.rc.map(r => { const v = nzVal(r).s; return [r.n, [r.bg.toFixed(1), 'n'], [v.toFixed(1), v > r.std ? 'n bad' : 'n'], ['+' + (v - r.bg).toFixed(1), 'n'], [r.std, 'n']]; })), note('日間 dB(A)。由背景、交通與機具（或設備）能量加總。'));
  const c = C.carbon, k = S.ph === 'op1' ? c.op1kwh : c.op2kwh, em = Math.round(k * 1e8 * c.ef / 1000), bars = (rows, mx) => el('div', {}, ...rows.map(([n, v, m]) => { const i = el('i', { class: m ? 'm' : '' }); i.style.width = Math.max(.6, Math.abs(v) / mx * 100) + '%'; return el('div', { class: 'bar' }, el('span', {}, n), el('span', {}, i), el('b', {}, fmt(v))); }));
  $('coI').replaceChildren(...(isCon() ? [el('div', { class: 'big' }, fmt(c.conSum), el('small', {}, ' 公噸 CO₂e，施工期總計')), bars(c.con, 12000), note('表 7.3-8、7.3-9。')] : isOp() ? [el('div', { class: 'big' }, fmt(em - c.pv), el('small', {}, ' 公噸 CO₂e／年，淨排放')), bars([['用電排放', em], ['太陽光電減量', -c.pv, 1]], 130000), note(`年用電 ${k} 億度 × 0.502 kg/度。每 m³ 產水用電 4.26 度。${S.ph === 'op1' ? '第 1 期的排放由書件用電量換算；光電仍以全廠 3.66 MW 計。' : '與書件表 5-1 的 126,145 公噸一致（用電排放書件列 128,512）。'}`)] : [note('現況沒有本計畫的用電。')]));
  $('laI').replaceChildren(table(['視點', '現況', '施工', '營運'], C.land_v.map(p => [p[0] + ' ' + p[1], ...[2, 3, 4].map(i => [p[i].toFixed(1), 'n'])])), el('div', { class: 'seg' }, el('button', { type: 'button', onclick: () => eye([-190, -165, 2.4], [20, 130, 10]) }, '站到 P1'), el('button', { type: 'button', onclick: () => eye([-2900, -1290, 5], [-3500, -700, 2]) }, '站到 P2')), note('表 7.7-1 景觀美質評分（−8 到 +8）。P1、P2 位置由圖 6.4-3、7.7-1 判讀。切換到「現況」可以比較開發前的視野。'));
}
function eye(p, t) { for (const k of ['traf', 'nz', 'rcpt', 'air', 'brine', 'svy', 'plan', 'eco', 'lbl', 'pipe']) setL(k, false); for (const k of ['plant', 'pond', 'map', 'road', 'bldg']) setL(k, true); hideCard(); document.querySelectorAll('#themes button').forEach(b => b.setAttribute('aria-pressed', false)); const P = V(...p), D = V(...t).sub(P).setLength(60).add(P); tween = null; camera.position.copy(P); controls.target.copy(D); controls.update(); S.plantLb.visible = false; }

// ---------- 點選 ----------
const ray = new THREE.Raycaster(); let dn = null;
renderer.domElement.addEventListener('pointerdown', e => dn = [e.clientX, e.clientY]);
renderer.domElement.addEventListener('pointerup', e => {
  if (!dn || !root || Math.hypot(e.clientX - dn[0], e.clientY - dn[1]) > 6) return; const r = renderer.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2), camera);
  const vis = o => { while (o) { if (!o.visible) return false; o = o.parent; } return true; }, hits = ray.intersectObject(root, true).filter(h => vis(h.object)); let sea = null;
  for (const h of hits) { const u = h.object.userData; if (u.map) { if (GV) return GV.click(h.point); sea ??= h; const e0 = h.point.x, n0 = -h.point.z; if (n0 && inSea(e0, n0)) continue; break; } if (u.live || u.card) return showCard(u.live ? u.live() : u.card); }
  if (sea) { const x = C.xf, e0 = sea.point.x, n0 = -sea.point.z; if (e0 > x.mapE0 && e0 < x.mapE1 && n0 > x.mapN1 && n0 < x.mapN0) { const s = inSea(e0, n0), rows = [['緯度、經度', `${(x.lat0 + n0 / x.ky).toFixed(5)}, ${(x.lon0 + e0 / x.kx).toFixed(5)}`]]; if (s) { rows.push(['內插水深', (-depthAt(e0, n0)).toFixed(1) + ' m']); if (isOp()) rows.push(['鹽度增量（此刻，示意）', salt(e0, n0, S.tide).toFixed(2) + ' psu']); } showCard({ t: s ? '海域' : '地圖位置', rows }); } }
});
function inSea(e, n) { const c = C.coast; for (let i = 1; i < c.length; i++) if (n <= c[i - 1][1] && n > c[i][1]) return e < c[i - 1][0] + (c[i][0] - c[i - 1][0]) * (n - c[i - 1][1]) / (c[i][1] - c[i - 1][1]); return false; }

// ---------- 背景音效（即時合成） ----------
let AC = null, au = null;
function toggleAudio() { au ? stopAudio() : startAudio(); const b = $('snd'); if (b) { b.setAttribute('aria-pressed', !!au); b.textContent = au ? '關閉背景音效' : '開啟背景音效'; } }
function startAudio() { AC ??= new AudioContext(); AC.resume(); const m = AC.createGain(); m.gain.value = .35; m.connect(AC.destination); const n = AC.createBuffer(1, AC.sampleRate * 4, AC.sampleRate), d = n.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; const s = AC.createBufferSource(); s.buffer = n; s.loop = true; const f = AC.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 480; const g = AC.createGain(); g.gain.value = .3; const o = AC.createOscillator(), og = AC.createGain(); o.frequency.value = .11; og.gain.value = .2; o.connect(og).connect(g.gain); s.connect(f).connect(g).connect(m); s.start(); o.start();
  const chirp = () => { const t = AC.currentTime, x = AC.createOscillator(), a = AC.createGain(); x.frequency.setValueAtTime(1900, t); x.frequency.exponentialRampToValueAtTime(1100, t + .25); a.gain.setValueAtTime(.0001, t); a.gain.exponentialRampToValueAtTime(.09, t + .04); a.gain.exponentialRampToValueAtTime(.0001, t + .3); x.connect(a).connect(m); x.start(); x.stop(t + .32); }, truck = () => { const t = AC.currentTime, x = AC.createOscillator(), a = AC.createGain(), q = AC.createBiquadFilter(); q.type = 'lowpass'; q.frequency.value = 170; x.type = 'sawtooth'; x.frequency.setValueAtTime(62, t); x.frequency.linearRampToValueAtTime(48, t + 3.5); a.gain.setValueAtTime(.0001, t); a.gain.linearRampToValueAtTime(.4, t + 1.6); a.gain.linearRampToValueAtTime(.0001, t + 3.6); x.connect(q).connect(a).connect(m); x.start(); x.stop(t + 3.7); };
  const id = setInterval(() => { if (Math.random() < .3) chirp(); if (Math.random() < nTruck() / 90) truck(); }, 1400); au = () => { clearInterval(id); s.stop(); o.stop(); m.disconnect(); }; }
function stopAudio() { au?.(); au = null; }

// ---------- 迴圈 ----------
const AIRC = new THREE.Color('#cfdde2'), SEAC = new THREE.Color('#1d5964');
function mood() { const u = !GV && camera.position.y < 0; if (u === mood.u) return; mood.u = u; scene.background = u ? SEAC : AIRC; scene.fog.color.copy(u ? SEAC : AIRC); scene.fog.near = u ? 250 : 11000; scene.fog.far = u ? 2600 : 30000; }
const clock = new THREE.Clock(), wp = new THREE.Vector3();
function frame(dt) {
  if (!root) return; if (tween) { const k = clamp((performance.now() - tween.s) / 1100, 0, 1), e = k * k * (3 - 2 * k); camera.position.lerpVectors(tween.p, tween.P, e); controls.target.lerpVectors(tween.t, tween.T, e); if (k === 1) tween = null; }
  controls.update(); mood(); mapMat.uniforms.uT.value += dt; for (const f of tick) f(dt); if (!GV) mapMat.depthWrite = false;
  root.traverse(o => { if (!o.isCSS2DObject) return; o.getWorldPosition(wp); let a = o.parent, v = true; while (a) { if (!a.visible) { v = false; break; } a = a.parent; } o.element.style.visibility = v && wp.distanceTo(camera.position) < o.userData.far ? '' : 'hidden'; });
  renderer.render(scene, camera); css.render(scene, camera);
}
renderer.setAnimationLoop(() => { if (window.__hold) return; frame(calm ? 0 : Math.min(clock.getDelta(), .1)); });
controls.addEventListener('start', () => tween = null);

// ---------- 啟動 ----------
const tabs = [0, 1, 2, 3]; tabs.forEach(i => { const go = j => { tabs.forEach(k => { $('t' + k).setAttribute('aria-selected', k === j); $('t' + k).tabIndex = k === j ? 0 : -1; $('p' + k).hidden = k !== j; }); $('t' + j).focus(); }; $('t' + i).addEventListener('click', () => go(i)); $('t' + i).addEventListener('keydown', e => { if (e.key === 'ArrowRight') go((i + 1) % 4); if (e.key === 'ArrowLeft') go((i + 3) % 4); }); });
$('base').addEventListener('click', e => { const b = e.target.dataset.b; if (b && C) setBase(b); });
const CASES = await fetch('cases.json').then(r => r.json());
$('case').append(...CASES.map(c => { const o = el('option', { value: c.id }, c.name + (c.ready ? '' : '（製作中）')); o.disabled = !c.ready; return o; }));
$('case').addEventListener('change', e => openCase(e.target.value));
addEventListener('hashchange', () => { const h = location.hash.slice(1); if (h && h !== $('case').value) openCase(h); });
window.__app = { cam: { p(a, b) { tween = null; camera.position.copy(V(...a)); controls.target.copy(V(...b)); } }, frame, theme, openCase, state: () => S, press, nzVal, get C() { return C; }, get L() { return L; }, info: () => renderer.info.memory };
openCase(location.hash.slice(1) || CASES[0].id);
