r"""Build the interactive 3D-turntable Visual Asset Browser for C:\Users\user\APP\3D_Asset_Vault\index.html
Features:
  - Filter by Category (13 categories), Brand (250+ brands), Source, Sort (Score / Faces / Brand / Size), Live Search!
  - Click ANY card -> Full Interactive Detail Modal with:
      * Live 360° Interactive Three.js 3D Viewer (OrbitControls + Draco GLB + GLTF + RoomEnvironment Studio Lighting!)
      * Toggle between Live 3D Turntable & High-Res Photo Preview
      * For 4K PBR Textures: Live 3D Material Sphere Preview + All Texture Maps Gallery!
      * Full Spec Sheet (Brand, Category, Dimensions W×D×H, Face Count, File Size, Tags, Local Path)
      * 1-Tap Copy Path, Direct Download Model, and Prev / Next buttons for effortless iPad browsing!
"""
import json
from pathlib import Path

VAULT_ROOT = Path(r"C:\Users\user\APP\3D_Asset_Vault")


def load_all_records():
    by_id = {}
    for mp in VAULT_ROOT.rglob("meta.json"):
        try:
            rec = json.loads(mp.read_text(encoding="utf-8"))
            if rec.get("id") and rec.get("downloaded_file") and (mp.parent / rec["downloaded_file"]).exists():
                by_id[rec["id"]] = rec
        except Exception:
            pass
    return sorted(by_id.values(), key=lambda x: (x.get("category_folder", ""), x.get("brand", ""), -float(x.get("score") or 0)))


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"/>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🏛️</text></svg>"/>
<title>🏛️ 3D 豪宅軟裝與建築資產總庫（互動 3D 檢視 × 分類 × 品牌）</title>
<script type="importmap">
{
  "imports": {
    "three": "/assets/vendor/three/build/three.module.js",
    "three/addons/": "/assets/vendor/three/examples/jsm/"
  }
}
</script>
<style>
  *{box-sizing:border-box}
  body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Noto Sans TC",sans-serif;background:#0b111c;color:#f1f5f9;-webkit-tap-highlight-color:transparent}
  header{position:sticky;top:0;z-index:20;background:rgba(11,17,28,.94);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid rgba(251,191,36,.28);padding:12px 16px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
  h1{margin:0;font-size:17px;color:#fde68a}
  .stats{font-size:12px;color:#94a3b8;margin-top:2px}
  .home-link{color:#93c5fd;text-decoration:none;font-size:12px;font-weight:700;padding:6px 11px;border-radius:10px;background:rgba(59,130,246,.16);border:1px solid rgba(96,165,250,.35)}
  .controls{display:flex;flex-wrap:wrap;gap:8px;padding:11px 16px;background:#101827;border-bottom:1px solid rgba(255,255,255,.08)}
  select,input{background:#1e293b;color:#f8fafc;border:1px solid rgba(255,255,255,.16);border-radius:10px;padding:8px 11px;font-size:13px}
  input{min-width:200px;flex:1}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(196px,1fr));gap:13px;padding:16px}
  .card{background:#131d2e;border:1px solid rgba(255,255,255,.1);border-radius:14px;overflow:hidden;display:flex;flex-direction:column;transition:.15s;cursor:pointer;text-align:left;padding:0;color:inherit;font:inherit}
  .card:hover,.card:active{border-color:rgba(251,191,36,.8);transform:translateY(-2px);box-shadow:0 10px 26px rgba(0,0,0,.45)}
  .thumb-wrap{position:relative;width:100%;aspect-ratio:4/3;background:#0f172a;overflow:hidden}
  .thumb-wrap img{width:100%;height:100%;object-fit:cover;display:block}
  .badge-3d{position:absolute;top:7px;right:7px;font-size:10px;font-weight:700;padding:2px 7px;border-radius:99px;background:rgba(11,17,28,.78);color:#fde68a;border:1px solid rgba(251,191,36,.45)}
  .body{padding:9px 11px;display:flex;flex-direction:column;gap:4px;flex:1}
  .brand{display:inline-block;align-self:flex-start;font-size:10px;font-weight:700;padding:2px 8px;border-radius:99px;background:rgba(251,191,36,.18);color:#fde68a;border:1px solid rgba(251,191,36,.4);max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .brand.unb{background:rgba(148,163,184,.16);color:#cbd5e1;border-color:rgba(148,163,184,.3)}
  .brand.ph{background:rgba(52,211,153,.18);color:#a7f3d0;border-color:rgba(52,211,153,.4)}
  .title{font-size:13px;font-weight:700;color:#f8fafc;line-height:1.3}
  .meta{font-size:11px;color:#94a3b8}

  /* Interactive Detail & 3D Turntable Modal */
  #modal{position:fixed;inset:0;z-index:100;display:none;align-items:center;justify-content:center;background:rgba(6,10,18,.88);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);padding:max(12px,env(safe-area-inset-top)) 14px max(14px,env(safe-area-inset-bottom))}
  #modal.open{display:flex}
  .m-box{width:min(1140px,100%);height:min(760px,92vh);background:#101827;border:1px solid rgba(251,191,36,.38);border-radius:18px;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 24px 64px rgba(0,0,0,.68)}
  .m-top{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:11px 14px;border-bottom:1px solid rgba(255,255,255,.09);background:rgba(15,23,42,.85)}
  .m-title{font-size:15px;font-weight:700;color:#fde68a;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .m-top-btns{display:flex;gap:6px;flex-shrink:0}
  .btn{background:#1e293b;color:#f8fafc;border:1px solid rgba(255,255,255,.16);border-radius:9px;padding:6px 11px;font-size:12px;font-weight:600;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:5px}
  .btn:hover,.btn.active{background:rgba(251,191,36,.22);border-color:rgba(251,191,36,.75);color:#fef3c7}
  .btn-em{background:rgba(16,185,129,.22);border-color:rgba(52,211,153,.55);color:#d1fae5}
  .m-content{flex:1;min-height:0;display:grid;grid-template-columns:1.45fr 1fr}
  .stage{position:relative;background:radial-gradient(circle at 50% 42%,#243248 0%,#0f172a 72%);min-height:280px;overflow:hidden;display:flex;align-items:center;justify-content:center}
  #viewer-canvas{width:100%;height:100%;display:block;touch-action:none}
  #preview-img{max-width:94%;max-height:94%;object-fit:contain;border-radius:12px;display:none}
  .stage-hud{position:absolute;left:10px;bottom:10px;display:flex;gap:6px;z-index:5}
  .stage-tip{position:absolute;top:10px;left:10px;font-size:11px;color:#cbd5e1;background:rgba(11,17,28,.72);padding:4px 9px;border-radius:8px;border:1px solid rgba(255,255,255,.12);pointer-events:none}
  .stage-loading{position:absolute;inset:0;display:none;flex-direction:column;align-items:center;justify-content:center;gap:10px;background:rgba(11,17,28,.65);color:#fde68a;font-size:13px;font-weight:600;z-index:6}
  .spin{width:32px;height:32px;border-radius:50%;border:3px solid rgba(251,191,36,.25);border-top-color:#fbbf24;animation:sp .8s linear infinite}
  @keyframes sp{to{transform:rotate(360deg)}}
  .info{padding:14px 16px;overflow-y:auto;display:flex;flex-direction:column;gap:12px;border-left:1px solid rgba(255,255,255,.08)}
  .kv-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
  .kv{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:10px;padding:8px 10px}
  .kv .k{font-size:10px;color:#94a3b8;margin-bottom:2px}
  .kv .v{font-size:13px;font-weight:700;color:#f8fafc}
  .tags{display:flex;flex-wrap:wrap;gap:5px}
  .tag{font-size:11px;padding:3px 8px;border-radius:8px;background:rgba(255,255,255,.07);color:#cbd5e1}
  .path-box{font-family:ui-monospace,Consolas,monospace;font-size:11px;color:#93c5fd;background:rgba(15,23,42,.9);border:1px solid rgba(59,130,246,.3);border-radius:10px;padding:8px 10px;word-break:break-all}
  .actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:auto}
  .maps-row{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:6px}
  .map-chip{background:#0f172a;border:1px solid rgba(255,255,255,.12);border-radius:8px;overflow:hidden;text-align:center;font-size:10px;color:#cbd5e1;text-decoration:none}
  .map-chip img{width:100%;aspect-ratio:1/1;object-fit:cover;display:block}
  @media (max-width:860px){
    .m-content{grid-template-columns:1fr;grid-template-rows:1.15fr 1fr}
    .info{border-left:none;border-top:1px solid rgba(255,255,255,.08)}
  }
</style>
</head>
<body>
<header>
  <div>
    <h1>🏛️ 本地硬碟 3D 高品質資產＆材質總庫（點擊任意物件可 360° 旋轉細看）</h1>
    <div class="stats" id="stats">載入中...</div>
  </div>
  <a class="home-link" href="/">🏠 返回國泰平實 3D 實景</a>
</header>
<div class="controls">
  <select id="catSel"><option value="">全部分類</option></select>
  <select id="brandSel"><option value="">全部品牌</option></select>
  <select id="sortSel">
    <option value="score">排序：綜合評分最高</option>
    <option value="faces">排序：面數最高精細度</option>
    <option value="brand">排序：依品牌字母</option>
    <option value="size">排序：檔案容量大到小</option>
  </select>
  <input id="q" placeholder="搜尋關鍵字（例如 Poliform / Cassina / Minotti / Flos / IKEA / Kohler / marble / sofa）..."/>
</div>
<div class="grid" id="grid"></div>

<!-- Interactive 3D & Spec Detail Modal -->
<div id="modal">
  <div class="m-box">
    <div class="m-top">
      <div class="m-title" id="m-title">模型詳情</div>
      <div class="m-top-btns">
        <button class="btn" id="btn-prev">◀ 上一件</button>
        <button class="btn" id="btn-next">下一件 ▶</button>
        <button class="btn" id="btn-close">✕ 關閉</button>
      </div>
    </div>
    <div class="m-content">
      <div class="stage" id="stage">
        <canvas id="viewer-canvas"></canvas>
        <img id="preview-img" alt="模型預覽圖"/>
        <div class="stage-tip" id="stage-tip">單指拖曳 360° 旋轉・雙指/滾輪縮放</div>
        <div class="stage-loading" id="stage-loading"><div class="spin"></div><div id="stage-load-txt">載入 3D 高模中…</div></div>
        <div class="stage-hud">
          <button class="btn active" id="btn-mode-3d">🧊 3D 旋轉檢視</button>
          <button class="btn" id="btn-mode-img">🖼️ 靜態縮圖</button>
          <button class="btn" id="btn-wire">🕸️ 線框</button>
        </div>
      </div>
      <div class="info">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
          <span class="brand" id="m-brand"></span>
          <span class="tag" id="m-cat"></span>
          <span class="tag" id="m-src"></span>
        </div>
        <div style="font-size:17px;font-weight:800;color:#fff;line-height:1.3" id="m-name"></div>
        <div class="kv-grid" id="m-kvs"></div>
        <div class="tags" id="m-tags"></div>
        <div id="m-maps-wrap" style="display:none">
          <div style="font-size:11px;color:#94a3b8;margin-bottom:6px">包含貼圖檔（點擊可開原圖）：</div>
          <div class="maps-row" id="m-maps"></div>
        </div>
        <div>
          <div style="font-size:11px;color:#94a3b8;margin-bottom:4px">本機硬碟完整路徑：</div>
          <div class="path-box" id="m-path"></div>
        </div>
        <div class="actions">
          <button class="btn btn-em" id="btn-copy-path">📋 複製路徑（貼給 AI 裝進房子）</button>
          <a class="btn" id="btn-download" download>⬇ 下載原始模型檔</a>
        </div>
      </div>
    </div>
  </div>
</div>

<script type="module">
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const DATA = __CATALOG_JSON__;
const catSel = document.getElementById('catSel');
const brandSel = document.getElementById('brandSel');
const sortSel = document.getElementById('sortSel');
const qEl = document.getElementById('q');
const grid = document.getElementById('grid');
const stats = document.getElementById('stats');

const cats = [...new Set(DATA.map(x => x.category_folder))].sort();
cats.forEach(c => {
  const o = document.createElement('option');
  o.value = c;
  o.textContent = `${c} (${DATA.filter(x => x.category_folder === c).length})`;
  catSel.appendChild(o);
});
const brandCounts = {};
DATA.forEach(x => brandCounts[x.brand] = (brandCounts[x.brand] || 0) + 1);
function syncBrandDropdown() {
  const prev = brandSel.value;
  const c = catSel.value;
  const pool = c ? DATA.filter(x => x.category_folder === c) : DATA;
  const bc = {};
  pool.forEach(x => bc[x.brand] = (bc[x.brand] || 0) + 1);
  brandSel.innerHTML = '';
  const allO = document.createElement('option');
  allO.value = '';
  allO.textContent = c ? `此分類全部品牌 (${Object.keys(bc).length})` : `全部品牌 (${Object.keys(bc).length})`;
  brandSel.appendChild(allO);
  Object.entries(bc).sort((a, b) => b[1] - a[1]).forEach(([b, n]) => {
    const o = document.createElement('option');
    o.value = b;
    o.textContent = `${b} (${n})`;
    brandSel.appendChild(o);
  });
  brandSel.value = bc[prev] ? prev : '';
}
syncBrandDropdown();
catSel.addEventListener('change', syncBrandDropdown);

let currentList = [];
let currentIdx = -1;

function render() {
  const c = catSel.value, b = brandSel.value, q = qEl.value.trim().toLowerCase(), s = sortSel.value;
  let list = DATA.filter(x =>
    (!c || x.category_folder === c) &&
    (!b || x.brand === b) &&
    (!q || (x.name + ' ' + x.brand + ' ' + x.category_folder + ' ' + (x.tags || []).join(' ')).toLowerCase().includes(q))
  );
  if (s === 'faces') list.sort((a, b) => (b.faces || 0) - (a.faces || 0));
  else if (s === 'brand') list.sort((a, b) => a.brand.localeCompare(b.brand));
  else if (s === 'size') list.sort((a, b) => (b.size_kb || 0) - (a.size_kb || 0));
  else list.sort((a, b) => (b.score || 0) - (a.score || 0));

  currentList = list;
  const totalGB = (list.reduce((acc, x) => acc + (x.size_kb || 0), 0) / 1048576).toFixed(2);
  stats.textContent = `顯示 ${list.length} / 總計 ${DATA.length} 件高品質資產・共 ${Object.keys(brandCounts).length} 個品牌分類・約 ${totalGB} GB`;

  const shown = list.slice(0, 500);
  grid.innerHTML = shown.map((x, i) => {
    const cls = x.brand.startsWith('Studio_Unbranded') ? 'unb' : x.brand.startsWith('Poly Haven') ? 'ph' : '';
    const isPbr = /_PBR$/.test(x.source || '');
    const isHdri = x.source === 'PolyHaven_HDRI';
    const is3d = /\.(glb|gltf)$/i.test(x.downloaded_file || '');
    const safeName = String(x.name || '').replace(/[&<>"]/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]));
    const safeBrand = String(x.brand || '').replace(/[&<>"]/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]));
    const sub = isPbr
      ? `PBR 材質・${(x.maps || []).length}張貼圖・${(x.size_kb / 1024).toFixed(1)}MB`
      : isHdri
      ? `HDRI 環境光・${x.category_zh}・${(x.size_kb / 1024).toFixed(1)}MB`
      : `${x.category_zh}・${x.dims_m && x.dims_m[0] ? x.dims_m.join('×') + 'm・' : ''}${Math.round((x.faces || 0) / 1000)}K面・${(x.size_kb / 1024).toFixed(1)}MB`;
    return `<button type="button" class="card" data-idx="${i}">
      <div class="thumb-wrap">
        <img src="${x.rel_thumb}" loading="lazy" alt="${safeName}"/>
        <span class="badge-3d">${isPbr ? '🎨 PBR球體' : isHdri ? '🌅 HDRI' : is3d ? '🧊 3D可轉' : '📦 Blend'}</span>
      </div>
      <div class="body">
        <span class="brand ${cls}">${safeBrand}</span>
        <div class="title">${safeName}</div>
        <div class="meta">${sub}</div>
      </div>
    </button>`;
  }).join('') + (list.length > 500 ? `<div style="grid-column:1/-1;text-align:center;color:#94a3b8;padding:16px;">已顯示前 500 筆（共 ${list.length} 筆），請用上方「分類 / 品牌 / 搜尋」進一步篩選</div>` : '');
}
grid.addEventListener('click', e => {
  const card = e.target.closest('.card');
  if (!card) return;
  openModal(Number(card.dataset.idx));
});
[catSel, brandSel, sortSel].forEach(el => el.addEventListener('change', render));
qEl.addEventListener('input', render);
render();

// === Lazy Three.js 360° Studio Turntable Viewer ===
let renderer = null, scene = null, camera = null, controls = null, currentRoot = null, animId = 0, wireOn = false;
const gltfLoader = new GLTFLoader();
const draco = new DRACOLoader();
draco.setDecoderPath('/assets/vendor/three/draco/');
gltfLoader.setDRACOLoader(draco);
// Guarantee synchronous EXT_texture_webp support AND safely skip orphan empty texture slots in BlenderKit GLBs!
gltfLoader.register(parser => ({
  name: 'EXT_texture_webp',
  loadTexture(textureIndex) {
    const texDef = parser.json.textures?.[textureIndex];
    const ext = texDef?.extensions?.EXT_texture_webp;
    if (ext && ext.source !== undefined && parser.json.images?.[ext.source]) {
      return parser.loadTextureImage(textureIndex, ext.source, parser.textureLoader);
    }
    if (texDef?.source === undefined || !parser.json.images?.[texDef.source]) {
      return Promise.resolve(null);
    }
    return null;
  }
}));
const texLoader = new THREE.TextureLoader();

function initThree() {
  if (renderer) return;
  const canvas = document.getElementById('viewer-canvas');
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

  camera = new THREE.PerspectiveCamera(42, 1.4, 0.02, 200);
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.autoRotate = true;
  controls.autoRotateSpeed = 1.2;

  const key = new THREE.DirectionalLight(0xfff4e4, 2.2);
  key.position.set(4, 7, 5);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.bias = -0.0005;
  key.shadow.normalBias = 0.025;
  scene.add(key);
  scene.add(new THREE.HemisphereLight(0xf8fafc, 0x334155, 0.9));

  const floor = new THREE.Mesh(
    new THREE.CircleGeometry(6, 48),
    new THREE.ShadowMaterial({ opacity: 0.28 })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  const gridHelper = new THREE.GridHelper(4, 16, 0x334155, 0x1e293b);
  gridHelper.position.y = -0.002;
  scene.add(gridHelper);

  window.addEventListener('resize', resizeThree);
}

function resizeThree() {
  if (!renderer) return;
  const stage = document.getElementById('stage');
  const w = Math.max(200, stage.clientWidth);
  const h = Math.max(200, stage.clientHeight);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}

function startLoop() {
  if (animId) return;
  const tick = () => {
    animId = requestAnimationFrame(tick);
    controls?.update();
    if (renderer && scene && camera) renderer.render(scene, camera);
  };
  tick();
}
function stopLoop() {
  if (animId) { cancelAnimationFrame(animId); animId = 0; }
}

function clearCurrent3D() {
  if (!currentRoot || !scene) return;
  scene.remove(currentRoot);
  currentRoot.traverse(o => {
    if (o.geometry) o.geometry.dispose();
    if (o.material) {
      const ms = Array.isArray(o.material) ? o.material : [o.material];
      ms.forEach(m => m.dispose?.());
    }
  });
  currentRoot = null;
}

function frameObject(obj) {
  const box = new THREE.Box3().setFromObject(obj);
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  const maxDim = Math.max(size.x, size.y, size.z, 0.2);
  const scale = 2.0 / maxDim;
  obj.scale.multiplyScalar(scale);
  const box2 = new THREE.Box3().setFromObject(obj);
  const c2 = box2.getCenter(new THREE.Vector3());
  obj.position.x -= c2.x;
  obj.position.z -= c2.z;
  obj.position.y -= box2.min.y;

  const s2 = box2.getSize(new THREE.Vector3());
  controls.target.set(0, s2.y * 0.48, 0);
  camera.position.set(2.35, Math.max(1.15, s2.y * 0.95), 2.55);
  controls.update();
}

let loadSeq = 0;
let activeBlobUrl = null;
function setViewMode(mode) {
  const canvas = document.getElementById('viewer-canvas');
  const img = document.getElementById('preview-img');
  const tip = document.getElementById('stage-tip');
  const b3d = document.getElementById('btn-mode-3d');
  const bimg = document.getElementById('btn-mode-img');
  if (mode === '3d') {
    canvas.style.display = 'block';
    img.style.display = 'none';
    tip.style.display = 'block';
    b3d.classList.add('active');
    bimg.classList.remove('active');
    resizeThree();
    startLoop();
  } else {
    canvas.style.display = 'none';
    img.style.display = 'block';
    tip.style.display = 'none';
    bimg.classList.add('active');
    b3d.classList.remove('active');
    stopLoop();
  }
}

async function openModal(idx) {
  if (idx < 0 || idx >= currentList.length) return;
  currentIdx = idx;
  const x = currentList[idx];
  const modal = document.getElementById('modal');
  modal.classList.add('open');

  document.getElementById('m-title').textContent = `${x.name}（${idx + 1} / ${currentList.length}）`;
  document.getElementById('m-name').textContent = x.name;
  const bEl = document.getElementById('m-brand');
  bEl.textContent = x.brand;
  bEl.className = 'brand ' + (x.brand.startsWith('Studio_Unbranded') ? 'unb' : x.brand.startsWith('Poly Haven') ? 'ph' : '');
  document.getElementById('m-cat').textContent = x.category_folder;
  document.getElementById('m-src').textContent = x.source || '';

  const isPbr = /_PBR$/.test(x.source || '');
  const isHdri = x.source === 'PolyHaven_HDRI';
  const kvs = isPbr ? [
    ['類型', '無縫建築 PBR 材質組'],
    ['貼圖張數', `${(x.maps || []).length} 張（2K/4K）`],
    ['檔案總容量', `${(x.size_kb / 1024).toFixed(1)} MB`],
    ['來源授權', x.source === 'AmbientCG_PBR' ? 'ambientCG CC0 免費商用' : 'Poly Haven CC0 免費商用'],
  ] : isHdri ? [
    ['類型', `HDRI 環境光（${x.category_zh}）`],
    ['檔案格式與大小', `${x.downloaded_file}（${(x.size_kb / 1024).toFixed(1)} MB，2K .hdr）`],
    ['用途', 'Blender Cycles / Eevee 世界光源'],
    ['來源授權', 'Poly Haven CC0 免費商用'],
  ] : [
    ['模型尺寸 (m)', x.dims_m && x.dims_m[0] ? `${x.dims_m[0]} × ${x.dims_m[1]} × ${x.dims_m[2]} m` : '標準實物比例'],
    ['精細面數', x.faces ? `${x.faces.toLocaleString()} 面` : '高精細掃描'],
    ['檔案格式與大小', `${x.downloaded_file}（${(x.size_kb / 1024).toFixed(1)} MB）`],
    ['設計師 / 原廠', x.manufacturer || x.designer || x.brand],
  ];
  document.getElementById('m-kvs').innerHTML = kvs.map(([k, v]) => `<div class="kv"><div class="k">${k}</div><div class="v">${v}</div></div>`).join('');
  document.getElementById('m-tags').innerHTML = (x.tags || []).slice(0, 12).map(t => `<span class="tag">#${t}</span>`).join('');

  const relClean = x.rel_model.replace(/^\.\//, '');
  const fullWinPath = `C:\\Users\\user\\APP\\3D_Asset_Vault\\${relClean.replace(/\//g, '\\')}`;
  document.getElementById('m-path').textContent = fullWinPath;
  const dlBtn = document.getElementById('btn-download');
  dlBtn.href = x.rel_model;
  dlBtn.download = `${x.slug}_${x.downloaded_file}`;
  document.getElementById('preview-img').src = x.rel_thumb;

  // PBR texture map gallery
  const mapsWrap = document.getElementById('m-maps-wrap');
  const mapsGrid = document.getElementById('m-maps');
  const folderUrl = x.rel_model.slice(0, x.rel_model.lastIndexOf('/') + 1);
  if (isPbr && x.maps?.length) {
    mapsWrap.style.display = 'block';
    mapsGrid.innerHTML = x.maps.map(m => `<a class="map-chip" href="${folderUrl}${m}" target="_blank"><img src="${folderUrl}${m}" loading="lazy"/><div>${m.replace(/^.*_/, '')}</div></a>`).join('');
  } else {
    mapsWrap.style.display = 'none';
  }

  // Load 3D Viewer
  const mySeq = ++loadSeq;
  const loaderEl = document.getElementById('stage-loading');
  const loadTxt = document.getElementById('stage-load-txt');
  const isGlb = /\.(glb|gltf)$/i.test(x.downloaded_file || '');

  initThree();
  clearCurrent3D();
  wireOn = false;
  document.getElementById('btn-wire').classList.remove('active');

  if (isPbr) {
    setViewMode('3d');
    loaderEl.style.display = 'flex';
    loadTxt.textContent = '套用 4K PBR 材質球體中…';
    try {
      const diff = x.maps.find(m => /diff|_color\./i.test(m));
      const nor = x.maps.find(m => /nor/i.test(m));
      const rough = x.maps.find(m => /rough|arm/i.test(m));
      const loadT = (f, col) => f ? texLoader.loadAsync(folderUrl + f).then(t => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(2, 2); t.colorSpace = col ? THREE.SRGBColorSpace : THREE.NoColorSpace; return t; }) : Promise.resolve(null);
      const [tDiff, tNor, tRough] = await Promise.all([loadT(diff, true), loadT(nor, false), loadT(rough, false)]);
      if (mySeq !== loadSeq) return;
      const mat = new THREE.MeshStandardMaterial({ map: tDiff, normalMap: tNor, roughnessMap: tRough, roughness: tRough ? 1.0 : 0.65 });
      const sphere = new THREE.Mesh(new THREE.SphereGeometry(0.85, 64, 48), mat);
      sphere.position.y = 0.9;
      sphere.castShadow = true;
      currentRoot = new THREE.Group();
      currentRoot.add(sphere);
      scene.add(currentRoot);
      controls.target.set(0, 0.9, 0);
      camera.position.set(0, 1.35, 2.75);
      controls.update();
    } catch (err) {
      setViewMode('img');
    } finally {
      if (mySeq === loadSeq) loaderEl.style.display = 'none';
    }
  } else if (isGlb) {
    setViewMode('3d');
    loaderEl.style.display = 'flex';
    loadTxt.textContent = `載入 3D 模型中（${(x.size_kb / 1024).toFixed(1)} MB）…`;
    try {
      let loadTarget = x.rel_model;
      // For self-contained .glb files, fetch once as Blob so clicking "下載原始模型檔" saves INSTANTLY (0s re-download!)
      if (/\.glb$/i.test(x.downloaded_file || '')) {
        const res = await fetch(x.rel_model);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const blob = await res.blob();
        if (mySeq !== loadSeq) return;
        if (activeBlobUrl) URL.revokeObjectURL(activeBlobUrl);
        activeBlobUrl = URL.createObjectURL(blob);
        loadTarget = activeBlobUrl;
        dlBtn.href = activeBlobUrl;
      }
      const gltf = await gltfLoader.loadAsync(loadTarget);
      if (mySeq !== loadSeq) return;
      const root = gltf.scene;
      root.traverse(o => {
        if (!o.isMesh) return;
        o.castShadow = true;
        o.receiveShadow = true;
        const ms = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of ms) {
          if (!m) continue;
          const mn = (m.name || '').toLowerCase();
          const isGlassLike = /glass|crystal|water|window|lens|acrylic|transparent|transluc|sheer|veil/.test(mn) || (m.opacity !== undefined && m.opacity < 0.88) || (m.transmission && m.transmission > 0.1);
          const isFoliage = /leaf|leaves|foliage|plant|petal|branch|fern|grass|moss/.test(mn);
          if (m.transparent && isFoliage) {
            m.transparent = false;
            m.alphaTest = 0.38;
            m.depthWrite = true;
            m.side = THREE.DoubleSide;
            m.needsUpdate = true;
          } else if (m.transparent && !isGlassLike) {
            // Fix BlenderKit auto-exported solid meshes wrongly tagged alphaMode=BLEND (which disables depthWrite and makes solid furniture look hollow/incomplete!)
            m.transparent = false;
            m.alphaTest = 0.0;
            m.depthWrite = true;
            m.needsUpdate = true;
          }
        }
      });
      currentRoot = root;
      scene.add(root);
      frameObject(root);
    } catch (err) {
      console.error('3D 預覽失敗，切回縮圖:', err);
      if (mySeq === loadSeq) setViewMode('img');
    } finally {
      if (mySeq === loadSeq) loaderEl.style.display = 'none';
    }
  } else {
    loaderEl.style.display = 'none';
    setViewMode('img');
  }
}

document.getElementById('btn-mode-3d').addEventListener('click', () => setViewMode('3d'));
document.getElementById('btn-mode-img').addEventListener('click', () => setViewMode('img'));
document.getElementById('btn-wire').addEventListener('click', e => {
  wireOn = !wireOn;
  e.currentTarget.classList.toggle('active', wireOn);
  currentRoot?.traverse(o => {
    if (!o.isMesh) return;
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    ms.forEach(m => { if ('wireframe' in m) m.wireframe = wireOn; });
  });
});
document.getElementById('btn-prev').addEventListener('click', () => openModal((currentIdx - 1 + currentList.length) % currentList.length));
document.getElementById('btn-next').addEventListener('click', () => openModal((currentIdx + 1) % currentList.length));
document.getElementById('btn-close').addEventListener('click', () => {
  document.getElementById('modal').classList.remove('open');
  stopLoop();
});
document.getElementById('modal').addEventListener('click', e => {
  if (e.target === e.currentTarget) {
    document.getElementById('modal').classList.remove('open');
    stopLoop();
  }
});
document.getElementById('btn-copy-path').addEventListener('click', async e => {
  const txt = document.getElementById('m-path').textContent;
  try { await navigator.clipboard.writeText(txt); } catch {}
  e.currentTarget.textContent = '✅ 已複製路徑！';
  setTimeout(() => e.currentTarget.textContent = '📋 複製路徑（貼給 AI 裝進房子）', 1800);
});
window.addEventListener('keydown', e => {
  if (!document.getElementById('modal').classList.contains('open')) return;
  if (e.key === 'Escape') { document.getElementById('modal').classList.remove('open'); stopLoop(); }
  else if (e.key === 'ArrowLeft') openModal((currentIdx - 1 + currentList.length) % currentList.length);
  else if (e.key === 'ArrowRight') openModal((currentIdx + 1) % currentList.length);
});
</script>
</body>
</html>
"""


def build():
    records = load_all_records()
    (VAULT_ROOT / "catalog.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    # Escape </ and HTML comments & JS line separators so inline JSON can NEVER terminate <script>!
    safe_json = (
        json.dumps(records, ensure_ascii=False)
        .replace("</", "<\\/")
        .replace("<!--", "<\\!--")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    html = HTML_TEMPLATE.replace("__CATALOG_JSON__", safe_json)
    (VAULT_ROOT / "index.html").write_text(html, encoding="utf-8")
    total_gb = sum(x.get("size_kb", 0) for x in records) / 1048576.0
    brands = len({x.get("brand") for x in records})
    print(f"INTERACTIVE_BROWSER_BUILT: {len(records)} assets ({total_gb:.2f} GB, {brands} brands) -> {VAULT_ROOT / 'index.html'}", flush=True)


if __name__ == "__main__":
    build()
