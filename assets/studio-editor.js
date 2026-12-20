/**
 * Option 11 Live 3D Furniture Studio (/studio)
 * - Live-connected to /vault/catalog.json (every model Claude adds shows up immediately!)
 * - 1-Tap Smart Slot Replace (Sofa / Bed / Coffee Table / Lounge / Desk / Chair / Balcony)
 * - 1-Tap Free Add Anywhere + Click-to-Select + Floor Drag + Rotate + Scale + Elevation + Duplicate + Delete
 * - Toggle Option 11 built-in furniture visibility per slot
 * - Server-synced Save/Load layouts across Mac & iPad (/api/studio/layouts)
 * - Full 1:1 RTX 4070 Cycles AgX ray-trace sync via window.__studioCyclesHook!
 */
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const ctx = window.__cathayStudioCtx;
if (!ctx) throw new Error('Studio context missing');
const { THREE, scene, camera, controls, renderer, aptGroup, opt10Suite, opt11Suite, AREA_SCALE, getActiveLuxMode, applyDesignStyle, triggerRt4070Render, jumpCam, setWalkMode, getWalkMode } = ctx;
const isEmbedded = !!ctx.embedded;
const activeOptLabel = () => (getActiveLuxMode() === 'aman' ? '方案10' : '方案11');

// Inject Studio CSS
const linkCss = document.createElement('link');
linkCss.rel = 'stylesheet';
linkCss.href = './assets/studio-editor.css?v=st5';
document.head.appendChild(linkCss);

// Only hide main topbar in standalone /studio mode; in unified embedded mode keep main topbar!
if (!isEmbedded) {
  const oldTopbar = document.querySelector('.topbar');
  if (oldTopbar) oldTopbar.style.display = 'none';
}

// Dedicated Draco + WebP-safe GLTF Loader for the 3D Asset Vault
const vaultLoader = new GLTFLoader();
const draco = new DRACOLoader();
draco.setDecoderPath('/assets/vendor/three/draco/');
vaultLoader.setDRACOLoader(draco);
vaultLoader.register(parser => ({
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

// Option 10 / 11 Room Slot Presets (in aptGroup local coordinates, BEFORE AREA_SCALE!)
const SLOT_PRESETS = {
  sofa:      { label: '客廳沙發',   pos: [3.26, 0.034, 9.90],  rotY: 0.0,  maxDims: [1.55, 0.96, 3.05], longAxis: 'z', cam: 'living' },
  table:     { label: '客廳茶几',   pos: [1.94, 0.034, 9.76],  rotY: 0.0,  maxDims: [1.05, 0.48, 1.28], longAxis: 'z', cam: 'living' },
  lounge:    { label: '客廳單椅',   pos: [1.34, 0.034, 8.34],  rotY: 0.72, maxDims: [0.95, 1.00, 0.95], longAxis: null, cam: 'living' },
  desk:      { label: '書房書桌',   pos: [4.64, 0.023, 9.83],  rotY: 0.0,  maxDims: [0.76, 0.78, 1.90], longAxis: 'z', cam: 'flex9' },
  chair:     { label: '書房書椅',   pos: [5.32, 0.023, 9.89],  rotY: 0.0,  maxDims: [0.74, 1.15, 0.74], longAxis: null, cam: 'flex9' },
  masterbed: { label: '主臥大床',   pos: [7.96, 0.020, 10.20], rotY: 0.0,  maxDims: [2.26, 1.30, 2.15], longAxis: 'x', cam: 'master' },
  balcony:   { label: '景觀陽台',   pos: [2.10, 0.020, 12.90], rotY: 0.0,  maxDims: [2.35, 0.95, 0.96], longAxis: 'x', cam: 'living' },
};

const CAT_TO_SLOT = {
  '01_Sofa_沙發': 'sofa',
  '02_Bed_床組': 'masterbed',
  '04_Table_茶几與餐桌': 'table',
  '03_Chair_單椅與餐椅': 'lounge',
  '05_Desk_書桌與工作站': 'desk',
  '12_Outdoor_戶外與陽台': 'balcony',
};
const SLOT_TO_CAT = {
  sofa: '01_Sofa_沙發',
  masterbed: '02_Bed_床組',
  table: '04_Table_茶几與餐桌',
  lounge: '03_Chair_單椅與餐椅',
  chair: '03_Chair_單椅與餐椅',
  desk: '05_Desk_書桌與工作站',
  balcony: '12_Outdoor_戶外與陽台',
};

// Studio State
const customRoot = new THREE.Group();
customRoot.name = 'STUDIO_CUSTOM_VAULT_ROOT';
aptGroup.add(customRoot);

let vaultCatalog = [];
let placedItems = [];     // [{ uid, meta, slot|null, group, baseScale, userScale, pos:[x,y,z], rotY, baseDims:[w,h,d] }]
let hiddenSlots = new Set();
let selectedItem = null;
let selectedBuiltinSlot = null;
let boxHelper = null;
let dragMode = true;
let isDragging = false;
let drawerTab = 'vault';  // 'vault' | 'placed' | 'builtin' | 'saves'
let vaultPageLimit = 36;
let savedLayouts = {};    // { name: { style, hiddenSlots, items } }
const glbCache = new Map();

// Build Studio UI DOM
function mountUI() {
  if (!isEmbedded) {
    const top = document.createElement('div');
    top.id = 'st-topbar';
    top.innerHTML = `
      <div class="st-group">
        <span class="st-badge" id="st-opt-badge">🏛️ ${activeOptLabel()} 自由換家具工作坊</span>
        <button class="st-btn" data-st-cam="flex9">客廳書房</button>
        <button class="st-btn" data-st-cam="flex9Bar">吧檯餐廚</button>
        <button class="st-btn" data-st-cam="master">主臥</button>
        <button class="st-btn" data-st-cam="living">客廳廣角</button>
        <button class="st-btn" data-st-cam="overview">全屋俯視</button>
        <button class="st-btn" id="st-toggle-style" title="切換方案十一 / 方案十硬裝底材">🏛️ 切方案10/11</button>
      </div>
      <div class="st-group">
        <button class="st-btn st-btn-em" id="st-walk-toggle">🚶 進屋散步</button>
        <button class="st-btn st-btn-gold" id="st-rt4070">✨ 4070 光追實拍</button>
        <button class="st-btn st-btn-em active" id="st-toggle-drawer">🛋️ 家具總庫面板</button>
        <button class="st-btn" id="st-save-quick">💾 儲存配置</button>
        <a class="st-btn" href="/vault/" target="_blank">🔍 開完整總庫</a>
        <a class="st-btn" href="/?style=italian_luxury&cam=flex9">↩ 全螢幕賞屋</a>
      </div>
    `;
    document.body.appendChild(top);
  }

  const drawer = document.createElement('div');
  drawer.id = 'st-drawer';
  if (isEmbedded) drawer.classList.add('st-embedded');
  if (ctx.startClosed) drawer.classList.add('closed');
  drawer.innerHTML = `
    <div class="st-drawer-head">
      <div class="st-drawer-title" id="st-vault-title">🏛️ 載入總庫中…</div>
      <div style="display:flex;gap:5px">
        <button class="st-btn" id="st-refresh-vault" style="padding:4px 8px;font-size:11px" title="重新讀取硬碟最新抓下來的模型">↻ 同步</button>
        <button class="st-btn" id="st-close-drawer" style="padding:4px 8px;font-size:11px">✕</button>
      </div>
    </div>
    ${isEmbedded ? `
    <div class="st-tabs">
      <button class="st-btn" id="st-toggle-style" title="快速切換方案十 / 方案十一">🏛️ 切方案10/11</button>
      <button class="st-btn" id="st-save-quick">💾 儲存配置</button>
      <a class="st-btn" href="/vault/" target="_blank">🔍 360°總庫</a>
    </div>` : ''}
    <div class="st-tabs">
      <button class="st-btn active" data-st-tab="vault">🛍️ 總庫挑家具</button>
      <button class="st-btn" data-st-tab="placed" id="st-tab-placed">📦 已擺放 (0)</button>
      <button class="st-btn" data-st-tab="builtin">🧹 原屋家具</button>
      <button class="st-btn" data-st-tab="saves">💾 存檔</button>
    </div>
    <div class="st-filters" id="st-filters">
      <select id="st-cat"><option value="">全部分類</option></select>
      <select id="st-subcat"><option value="">全部子分類</option></select>
      <select id="st-brand" style="grid-column:1/-1"><option value="">全部品牌</option></select>
      <input id="st-q" placeholder="搜尋模型、子分類或品牌（如 冰箱 / 咖啡 / 吊燈 / Poliform / Flos）…"/>
    </div>
    <div class="st-list" id="st-list"></div>
    <div class="st-placed-list" id="st-subpanel" style="display:none"></div>
  `;
  document.body.appendChild(drawer);

  const insp = document.createElement('div');
  insp.id = 'st-inspector';
  insp.innerHTML = `
    <div class="st-insp-row">
      <span class="st-insp-name" id="st-insp-name">已選取家具</span>
      <span class="st-insp-dims" id="st-insp-dims"></span>
      <button class="st-btn st-btn-em active" id="st-drag-toggle">✋ 拖曳移動：開</button>
      <button class="st-btn" id="st-dup">📋 複製</button>
      <button class="st-btn st-btn-danger" id="st-del">🗑️ 刪除</button>
      <button class="st-btn st-btn-danger" id="st-hide-builtin" style="display:none">👁️ 隱藏這件原屋家具</button>
      <button class="st-btn" id="st-deselect">✕</button>
    </div>
    <div class="st-insp-row" id="st-transform-row">
      <button class="st-btn" data-st-rot="-90">↺ -90°</button>
      <button class="st-btn" data-st-rot="-15">-15°</button>
      <button class="st-btn" data-st-rot="15">+15°</button>
      <button class="st-btn" data-st-rot="90">↻ +90°</button>
      <button class="st-btn" data-st-rot="180">⇄ 翻面180°</button>
      <button class="st-btn" data-st-scale="-0.08">縮 -8%</button>
      <button class="st-btn" data-st-scale="0">100%</button>
      <button class="st-btn" data-st-scale="0.08">放 +8%</button>
      <button class="st-btn" data-st-elev="-0.05">↓降5cm</button>
      <button class="st-btn" data-st-elev="0">貼地</button>
      <button class="st-btn" data-st-elev="0.05">↑升5cm</button>
    </div>
  `;
  document.body.appendChild(insp);

  const toast = document.createElement('div');
  toast.id = 'st-toast';
  document.body.appendChild(toast);
}

let toastTimer = 0;
function showToast(msg, ms = 2400) {
  const el = document.getElementById('st-toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), ms);
}

// Hide / restore Option 11 (and Option 10) built-in furniture slots
function syncBuiltinVisibility() {
  for (const suite of [opt10Suite, opt11Suite]) {
    if (!suite?.furnitureCatalog) continue;
    for (const [slot, variants] of Object.entries(suite.furnitureCatalog)) {
      if (hiddenSlots.has(slot)) {
        for (const grp of Object.values(variants)) grp.visible = false;
      } else {
        const mode = suite === opt10Suite ? 'aman' : 'italian';
        const chosen = ctx.luxFurnitureState[mode][slot];
        for (const [k, grp] of Object.entries(variants)) grp.visible = (k === chosen);
      }
    }
  }
}

// Load Lightweight Gzipped Vault Catalog LIVE from /api/vault/lite + prepend 25 verified 4070-normalized studio gems!
async function loadVaultCatalog(notify = false) {
  try {
    const [liteRes, curRes] = await Promise.all([
      fetch(`/api/vault/lite?t=${Date.now()}`).catch(() => null),
      fetch(`./assets/furniture_library/manifest.json?t=${Date.now()}`).catch(() => null),
    ]);
    let all = [];
    if (liteRes && liteRes.ok) all = await liteRes.json();
    else {
      const fb = await fetch(`/vault/catalog.json?t=${Date.now()}`);
      if (fb.ok) all = await fb.json();
    }
    const verified = [];
    if (curRes && curRes.ok) {
      const m = await curRes.json();
      const slotToCat = { sofa: '01_Sofa_沙發', masterbed: '02_Bed_床組', table: '04_Table_茶几與餐桌', lounge: '03_Chair_單椅與餐椅', desk: '05_Desk_書桌與工作站', chair: '03_Chair_單椅與餐椅', balcony: '12_Outdoor_戶外與陽台' };
      for (const [slot, items] of Object.entries(m.categories || {})) {
        if (!slotToCat[slot]) continue;
        for (const it of items) {
          verified.push({
            id: `curated_${slot}_${it.key}`,
            category_folder: slotToCat[slot],
            category_zh: SLOT_PRESETS[slot]?.label || slot,
            subcategory_zh: SLOT_PRESETS[slot]?.label || '精選推薦',
            brand: '⭐ 4070精雕認證（無破圖）',
            name: it.label.replace(/^精選庫・/, ''),
            score: 9999,
            size_kb: it.glb_kb || 4000,
            downloaded_file: `${it.key}.glb`,
            abs_model_url: it.glb,
            abs_thumb_url: it.thumb,
            curated_slot: slot,
            curated_key: it.key,
            preAligned: true,
            tags: ['verified', slot, it.orig_name || ''],
          });
        }
      }
    }
    const rawVault = all.filter(x => x.category_folder !== '13_Textures_4K材質庫' && /\.(glb|gltf)$/i.test(x.downloaded_file || ''));
    vaultCatalog = [...verified, ...rawVault];
    vaultPageLimit = 36;
    populateFilters();
    renderDrawer();
    document.getElementById('st-vault-title').textContent = `🏛️ 總庫 (${vaultCatalog.length} 件 3D 模型)`;
    if (notify) showToast(`✅ 已同步最新總庫：共 ${vaultCatalog.length} 件 3D 模型！`);
  } catch (err) {
    document.getElementById('st-vault-title').textContent = '⚠️ 無法讀取總庫清單';
    console.error(err);
  }
}

function populateFilters(rebuildCats = true, rebuildSubcats = true) {
  const catSel = document.getElementById('st-cat');
  const subSel = document.getElementById('st-subcat');
  const brandSel = document.getElementById('st-brand');
  const prevCat = catSel.value, prevSub = subSel.value, prevBrand = brandSel.value;

  if (rebuildCats) {
    const cats = [...new Set(vaultCatalog.map(x => x.category_folder))].sort();
    catSel.innerHTML = '';
    const optAllC = document.createElement('option');
    optAllC.value = '';
    optAllC.textContent = `全部分類 (${vaultCatalog.length})`;
    catSel.appendChild(optAllC);
    for (const c of cats) {
      const o = document.createElement('option');
      o.value = c;
      o.textContent = `${c.replace(/^\d+_[^_]+_/, '')} (${vaultCatalog.filter(x => x.category_folder === c).length})`;
      catSel.appendChild(o);
    }
    if (cats.includes(prevCat)) catSel.value = prevCat;
  }

  // Cascade Subcategory dropdown to ONLY count models in the currently selected Category!
  const activeCat = catSel.value;
  const catPool = activeCat ? vaultCatalog.filter(x => x.category_folder === activeCat) : vaultCatalog;
  if (rebuildSubcats) {
    const sc = {};
    catPool.forEach(x => { const s = (x.subcategory_zh || '').trim(); if (s) sc[s] = (sc[s] || 0) + 1; });
    subSel.innerHTML = '';
    const optAllS = document.createElement('option');
    optAllS.value = '';
    optAllS.textContent = activeCat ? `全部子分類 (${Object.keys(sc).length})` : `細項子分類 (${Object.keys(sc).length})`;
    subSel.appendChild(optAllS);
    for (const [s, n] of Object.entries(sc).sort((a, b2) => b2[1] - a[1])) {
      const o = document.createElement('option');
      o.value = s;
      o.textContent = `${s} (${n})`;
      subSel.appendChild(o);
    }
    subSel.value = sc[prevSub] ? prevSub : '';
  }

  // Cascade Brand dropdown to ONLY count models in the currently selected Category + Subcategory!
  const activeSub = subSel.value;
  const pool = activeSub ? catPool.filter(x => (x.subcategory_zh || '') === activeSub) : catPool;
  const bc = {};
  pool.forEach(x => { const b = x.brand || 'Studio_Unbranded_無品牌精選'; bc[b] = (bc[b] || 0) + 1; });

  brandSel.innerHTML = '';
  const optAllB = document.createElement('option');
  optAllB.value = '';
  optAllB.textContent = (activeCat || activeSub) ? `篩選內品牌 (${Object.keys(bc).length})` : `全部品牌 (${Object.keys(bc).length})`;
  brandSel.appendChild(optAllB);
  for (const [b, n] of Object.entries(bc).sort((a, b2) => b2[1] - a[1])) {
    const o = document.createElement('option');
    o.value = b;
    o.textContent = `${b} (${n})`;
    brandSel.appendChild(o);
  }
  brandSel.value = bc[prevBrand] ? prevBrand : '';
}

function esc(s) {
  return String(s || '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}

function renderDrawer() {
  const listEl = document.getElementById('st-list');
  const subEl = document.getElementById('st-subpanel');
  const filtEl = document.getElementById('st-filters');
  document.getElementById('st-tab-placed').textContent = `📦 已擺放 (${placedItems.length})`;

  document.querySelectorAll('[data-st-tab]').forEach(b => b.classList.toggle('active', b.dataset.stTab === drawerTab));

  if (drawerTab === 'vault') {
    filtEl.style.display = 'grid';
    listEl.style.display = 'grid';
    subEl.style.display = 'none';
    const c = document.getElementById('st-cat').value;
    const sc = document.getElementById('st-subcat').value;
    const b = document.getElementById('st-brand').value;
    const q = document.getElementById('st-q').value.trim().toLowerCase();
    const matchQuery = x => !q || (x.name + ' ' + x.brand + ' ' + x.category_folder + ' ' + (x.subcategory_zh || '') + ' ' + (x.tags || []).join(' ')).toLowerCase().includes(q);
    let filtered = vaultCatalog.filter(x => (!c || x.category_folder === c) && (!sc || (x.subcategory_zh || '') === sc) && (!b || x.brand === b) && matchQuery(x));
    // Smart fallback: if typing a search term returns 0 in current category/subcat/brand, search across the whole vault!
    if (q && filtered.length === 0 && (c || sc || b)) {
      filtered = vaultCatalog.filter(matchQuery);
    }
    filtered.sort((a, b) => (b.preAligned ? 1 : 0) - (a.preAligned ? 1 : 0) || (b.score || 0) - (a.score || 0));

    const shown = filtered.slice(0, vaultPageLimit);
    if (!shown.length) {
      listEl.innerHTML = `<div style="grid-column:1/-1;text-align:center;padding:24px 12px;color:#94a3b8;font-size:12px;display:flex;flex-direction:column;gap:10px;align-items:center">
        <div>目前篩選條件下沒有符合的模型</div>
        <button class="st-btn st-btn-em" id="st-reset-filters">🔄 清除分類／品牌／搜尋條件</button>
      </div>`;
      return;
    }
    listEl.innerHTML = shown.map(x => {
      const mb = (x.size_kb || 0) / 1024;
      const slot = CAT_TO_SLOT[x.category_folder] || null;
      const thumbUrl = x.abs_thumb_url || ('/vault/' + (x.rel_thumb || '').replace(/^\.\//, ''));
      return `<div class="st-card" data-id="${esc(x.id)}">
        <div class="st-card-img-wrap">
          <img src="${thumbUrl}" loading="lazy" decoding="async" alt="${esc(x.name)}"/>
          <span class="st-size-pill ${mb > 40 ? 'heavy' : ''}">${mb.toFixed(1)}MB</span>
        </div>
        <div class="st-card-body">
          <div class="st-card-brand">${esc(x.brand)}${x.subcategory_zh ? `・${esc(x.subcategory_zh)}` : ''}</div>
          <div class="st-card-name" title="${esc(x.name)}">${esc(x.name)}</div>
          <div class="st-card-acts">
            ${slot ? `<button class="st-act-rep" data-action="replace" data-slot="${slot}" title="替換原屋${SLOT_PRESETS[slot].label}">🔄 替換</button>` : ''}
            <button class="st-act-add" data-action="add" title="自由加進屋內並可拖曳擺放">➕ 加進屋</button>
          </div>
        </div>
      </div>`;
    }).join('') + (filtered.length > vaultPageLimit ? `<button class="st-btn st-btn-em" id="st-load-more" style="grid-column:1/-1;justify-content:center;padding:8px">⬇ 顯示更多（已顯示 ${shown.length} / 共 ${filtered.length} 件）</button>` : '');
  } else if (drawerTab === 'placed') {
    filtEl.style.display = 'none';
    listEl.style.display = 'none';
    subEl.style.display = 'flex';
    if (!placedItems.length) {
      subEl.innerHTML = '<div style="padding:18px;text-align:center;font-size:12px;color:#94a3b8">尚未從總庫擺放家具。<br>請切回「🛍️ 總庫挑家具」，按 🔄 替換 或 ➕ 加進屋！</div>';
      return;
    }
    subEl.innerHTML = placedItems.map(it => {
      const thumbUrl = it.meta.abs_thumb_url || ('/vault/' + (it.meta.rel_thumb || '').replace(/^\.\//, ''));
      const slotTag = it.slot ? `替換：${SLOT_PRESETS[it.slot]?.label}` : '自由擺放';
      return `<div class="st-placed-row ${selectedItem === it ? 'active' : ''}" data-pick-uid="${it.uid}">
        <img src="${thumbUrl}" alt=""/>
        <div class="st-placed-info">
          <div class="st-placed-title">${esc(it.meta.name)}</div>
          <div class="st-placed-sub">${esc(it.meta.brand)}・${slotTag}</div>
        </div>
        <button class="st-btn st-btn-danger" data-rm-uid="${it.uid}" style="padding:4px 7px;font-size:11px">🗑️</button>
      </div>`;
    }).join('') + `<button class="st-btn st-btn-danger" id="st-clear-all" style="justify-content:center;margin-top:6px">🧹 清空全部自訂家具並恢復原方案10</button>`;
  } else if (drawerTab === 'builtin') {
    filtEl.style.display = 'none';
    listEl.style.display = 'none';
    subEl.style.display = 'flex';
    subEl.innerHTML = '<div style="font-size:11px;color:#94a3b8;padding:2px 4px">點一下可隱藏／恢復原方案10的內建家具，騰出空間自由擺設：</div>' +
      Object.entries(SLOT_PRESETS).map(([slot, p]) => {
        const isHidden = hiddenSlots.has(slot);
        return `<div class="st-placed-row" data-toggle-builtin="${slot}">
          <div class="st-placed-info">
            <div class="st-placed-title">${p.label}</div>
            <div class="st-placed-sub">${isHidden ? '已隱藏（空出位置）' : '顯示中（原屋內建）'}</div>
          </div>
          <span class="st-btn ${isHidden ? 'st-btn-danger' : 'st-btn-em'}" style="pointer-events:none;padding:4px 8px;font-size:11px">${isHidden ? '已隱藏' : '顯示中'}</span>
        </div>`;
      }).join('');
  } else if (drawerTab === 'saves') {
    filtEl.style.display = 'none';
    listEl.style.display = 'none';
    subEl.style.display = 'flex';
    const names = Object.keys(savedLayouts);
    subEl.innerHTML = `
      <div style="display:flex;gap:6px">
        <input id="st-save-name" placeholder="輸入方案名稱（如：Poliform客廳）" style="flex:1;background:#182334;color:#fff;border:1px solid rgba(255,255,255,.16);border-radius:9px;padding:7px 9px;font-size:12px"/>
        <button class="st-btn st-btn-em" id="st-save-btn">💾 存檔</button>
      </div>
      <div style="font-size:11px;color:#94a3b8;padding:2px 2px">存檔會存在 4070 硬碟，Mac 與 iPad 打開 /studio 都會自動同步！</div>
      ${names.length ? names.map(n => `
        <div class="st-placed-row">
          <div class="st-placed-info" data-load-layout="${esc(n)}">
            <div class="st-placed-title">📁 ${esc(n)}</div>
            <div class="st-placed-sub">${savedLayouts[n].items?.length || 0} 件自訂家具・${savedLayouts[n].savedAt || ''}</div>
          </div>
          <button class="st-btn st-btn-em" data-load-layout="${esc(n)}" style="padding:4px 8px;font-size:11px">載入</button>
          <button class="st-btn st-btn-danger" data-del-layout="${esc(n)}" style="padding:4px 7px;font-size:11px">✕</button>
        </div>`).join('') : '<div style="padding:14px;text-align:center;font-size:12px;color:#64748b">尚無已儲存的配置方案</div>'}
    `;
  }
}

// Fetch & Normalize a Vault GLB (Draco + WebP + alphaMode=BLEND solid-mesh fix + bottom-grounded at local Y=0!)
async function loadNormalizedVaultGLB(meta) {
  const url = meta.abs_model_url || ('/vault/' + (meta.rel_model || '').replace(/^\.\//, ''));
  if (!glbCache.has(url)) {
    const p = vaultLoader.loadAsync(url).then(gltf => {
      const src = gltf.scene;
      // Fix BlenderKit solid meshes wrongly tagged alphaMode=BLEND + damp harsh normal-map specular noise + prevent Draco culling!
      src.traverse(o => {
        if (!o.isMesh) return;
        o.castShadow = true;
        o.receiveShadow = false;
        o.frustumCulled = false;
        const ms = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of ms) {
          if (!m) continue;
          const mn = (m.name || '').toLowerCase();
          const isGlassLike = /glass|crystal|water|window|lens|acrylic|transparent|transluc|sheer|veil/.test(mn) || (m.opacity !== undefined && m.opacity < 0.88) || (m.transmission && m.transmission > 0.1);
          const isFoliage = /leaf|leaves|foliage|plant|petal|branch|fern|grass|moss/.test(mn);
          if (m.transparent && isFoliage) {
            m.transparent = false; m.alphaTest = 0.38; m.depthWrite = true; m.side = THREE.DoubleSide; m.needsUpdate = true;
          } else if (m.transparent && !isGlassLike) {
            m.transparent = false; m.alphaTest = 0.0; m.depthWrite = true; m.side = THREE.DoubleSide; m.needsUpdate = true;
          } else if (!isGlassLike) {
            m.side = THREE.DoubleSide;
          }
          // Dampen noisy high-frequency fabric normal maps & glossy fireflies on non-metallic upholstery!
          if (!isGlassLike && (m.metalness ?? 0) < 0.25) {
            if (m.normalMap && m.normalScale) m.normalScale.set(Math.min(0.45, Math.abs(m.normalScale.x)), Math.min(0.45, Math.abs(m.normalScale.y)));
            if ('envMapIntensity' in m) m.envMapIntensity = 0.78;
            if ('roughness' in m && !m.roughnessMap && m.roughness < 0.45) m.roughness = 0.65;
          } else if ('envMapIntensity' in m) {
            m.envMapIntensity = 1.25;
          }
        }
      });
      return src;
    });
    glbCache.set(url, p);
  }
  const master = await glbCache.get(url);
  const clone = master.clone(true);
  clone.updateMatrixWorld(true);

  // Measure ONLY real visible meshes, center XZ & ground bottom flush at Y=0 without clobbering existing offsets!
  const box = new THREE.Box3().setFromObject(clone);
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  clone.position.x -= center.x;
  clone.position.y -= box.min.y;
  clone.position.z -= center.z;
  clone.traverse(o => { if (o.isMesh) o.frustumCulled = false; });

  const holder = new THREE.Group();
  holder.add(clone);
  return { holder, rawDims: [Math.max(0.05, size.x), Math.max(0.05, size.y), Math.max(0.05, size.z)] };
}

// Place or Replace a Vault Model into Option 11!
async function placeVaultModel(meta, mode = 'add', slot = null, restoreSpec = null) {
  if (!restoreSpec?.silent) showToast(`⏳ 載入中：${meta.name} (${((meta.size_kb || 0) / 1024).toFixed(1)} MB)…`, 15000);
  try {
    const { holder, rawDims } = await loadNormalizedVaultGLB(meta);
    let [rx, ry, rz] = rawDims;
    let initRotY = 0;
    let baseScale = 1.0;
    let pos = [2.2, 0.034, 9.6];

    if (restoreSpec) {
      pos = [...restoreSpec.pos];
      initRotY = restoreSpec.rotY || 0;
      baseScale = restoreSpec.baseScale || 1.0;
    } else if (mode === 'replace' && slot && SLOT_PRESETS[slot]) {
      const p = SLOT_PRESETS[slot];
      // Remove any previous custom replacement occupying this exact slot
      const prev = placedItems.find(it => it.slot === slot);
      if (prev) removePlacedItem(prev, false);
      hiddenSlots.add(slot);
      syncBuiltinVisibility();

      if (!meta.preAligned) {
        // Auto-align long horizontal axis to match room slot
        if (p.longAxis === 'z' && rx > rz * 1.12) {
          initRotY = -Math.PI / 2;
          [rx, rz] = [rz, rx];
        } else if (p.longAxis === 'x' && rz > rx * 1.12) {
          initRotY = Math.PI / 2;
          [rx, rz] = [rz, rx];
        }
        initRotY += p.rotY;

        // Smart backrest/headboard auto-facing via vertex top-height asymmetry!
        if (slot === 'sofa' || slot === 'masterbed' || slot === 'chair') {
          holder.rotation.y = initRotY;
          holder.updateMatrixWorld(true);
          const vTmp = new THREE.Vector3();
          const xmY = [], xpY = [];
          holder.traverse(o => {
            if (!o.isMesh || !o.geometry?.attributes?.position) return;
            const posAttr = o.geometry.attributes.position;
            const step = Math.max(1, Math.floor(posAttr.count / 300));
            for (let i = 0; i < posAttr.count; i += step) {
              vTmp.fromBufferAttribute(posAttr, i).applyMatrix4(o.matrixWorld);
              if (vTmp.x < 0) xmY.push(vTmp.y); else xpY.push(vTmp.y);
            }
          });
          const topAvg = arr => {
            if (!arr.length) return 0;
            arr.sort((a, b) => b - a);
            const k = Math.max(4, Math.floor(arr.length * 0.12));
            let sum = 0; for (let i = 0; i < k; i++) sum += arr[i];
            return sum / k;
          };
          const hNegX = topAvg(xmY), hPosX = topAvg(xpY);
          if ((slot === 'sofa' || slot === 'chair') && hNegX > hPosX + 0.03) initRotY += Math.PI;
          if (slot === 'masterbed' && hPosX > hNegX + 0.03) initRotY += Math.PI;
        }
      } else {
        initRotY = p.rotY;
      }

      // Respect TRUE 1:1 real-world meter scale! Only gently shrink oversized >3.3m sets (never crush L-sofas into 36cm dollhouse toys!)
      const [mx, my, mz] = p.maxDims;
      if (Math.max(rx, ry, rz) > 8.0) {
        // Guard rare models exported in centimeters/millimeters
        baseScale = Math.min(mx / rx, my / ry, mz / rz);
      } else if (slot === 'sofa') {
        // Keep real sofa height & proportions! Only gently cap length <= 3.15m and depth <= 2.35m (so L-sectionals stay full real height!)
        baseScale = Math.min(1.0, 3.15 / Math.max(rx, rz), 2.35 / Math.min(rx, rz));
        baseScale = Math.max(0.78, baseScale);
      } else if (slot === 'masterbed') {
        baseScale = Math.max(0.84, Math.min(1.0, 2.35 / rx, 2.25 / rz));
      } else {
        baseScale = Math.max(0.75, Math.min(1.0, mx / rx, my / ry, mz / rz));
      }
      pos = [...p.pos];
      // Wall-clearance clamping so deep sofas / wide beds NEVER bury their back half into walls!
      if (slot === 'sofa') {
        const halfDepthX = (rx * baseScale) * 0.5;
        pos[0] = Math.max(1.85, Math.min(p.pos[0], 3.78 - halfDepthX));
      } else if (slot === 'masterbed') {
        const halfLenX = (rx * baseScale) * 0.5;
        pos[0] = Math.max(p.pos[0], 6.90 + halfLenX);
      }
    } else {
      // Free Add: place on a clear open floor spot near camera view (never buried inside existing sofa/desk!)
      const freeCount = placedItems.filter(it => !it.slot).length;
      const openSpots = [
        [1.95, 0.034, 8.75], [2.25, 0.034, 7.85], [1.20, 0.034, 10.65],
        [4.85, 0.023, 8.20], [8.35, 0.020, 8.65], [2.60, 0.023, 6.20],
      ];
      const camX = camera.position.x / AREA_SCALE;
      const camZ = camera.position.z / AREA_SCALE;
      if (camX > 6.5 && camZ > 7.5) {
        pos = [8.40 + (freeCount % 3) * 0.45, 0.020, 8.85];
      } else if (camZ < 6.8) {
        pos = [2.60 + (freeCount % 3) * 0.45, 0.023, 5.60];
      } else {
        const sp = openSpots[freeCount % openSpots.length];
        pos = [sp[0], sp[1], sp[2]];
      }
      // Guard absurdly huge raw scans (> 3.2m) so they don't engulf the room
      const maxDim = Math.max(rx, ry, rz);
      if (maxDim > 3.0) baseScale = 2.2 / maxDim;
    }

    const uid = restoreSpec?.uid || ('st_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 6));
    const userScale = restoreSpec?.userScale || 1.0;
    const item = {
      uid, meta, slot: mode === 'replace' ? slot : null,
      group: holder, baseScale, userScale,
      pos, rotY: initRotY, rawDims,
    };
    holder.userData.studioUid = uid;
    applyItemTransform(item);
    customRoot.add(holder);
    placedItems.push(item);

    if (!restoreSpec) {
      selectItem(item);
      if (mode === 'replace' && slot && SLOT_PRESETS[slot]?.cam) jumpCam(SLOT_PRESETS[slot].cam);
      showToast(`✅ 已${mode === 'replace' ? '替換' : '加入'}：${meta.name}（點選可拖曳／旋轉／縮放）`);
    }
    renderDrawer();
    return item;
  } catch (err) {
    console.error('載入總庫模型失敗:', err);
    showToast(`❌ 載入失敗：${meta.name}`, 3500);
    return null;
  }
}

function applyItemTransform(it) {
  const s = it.baseScale * it.userScale;
  it.group.position.set(it.pos[0], it.pos[1], it.pos[2]);
  it.group.rotation.y = it.rotY;
  it.group.scale.setScalar(s);
  if (selectedItem === it && boxHelper) boxHelper.update();
  if (selectedItem === it) updateInspectorUI();
}

function selectItem(it) {
  selectedItem = it;
  selectedBuiltinSlot = null;
  if (boxHelper) { scene.remove(boxHelper); boxHelper.dispose?.(); boxHelper = null; }
  const insp = document.getElementById('st-inspector');
  if (!it) {
    insp.classList.remove('open');
    renderDrawer();
    return;
  }
  document.getElementById('st-drag-toggle').style.display = '';
  document.getElementById('st-dup').style.display = '';
  document.getElementById('st-del').style.display = '';
  document.getElementById('st-transform-row').style.display = '';
  document.getElementById('st-hide-builtin').style.display = 'none';
  boxHelper = new THREE.BoxHelper(it.group, 0xfbbf24);
  scene.add(boxHelper);
  insp.classList.add('open');
  updateInspectorUI();
  renderDrawer();
}

function selectBuiltinSlot(slot, grp) {
  selectedItem = null;
  selectedBuiltinSlot = slot;
  if (boxHelper) { scene.remove(boxHelper); boxHelper.dispose?.(); boxHelper = null; }
  boxHelper = new THREE.BoxHelper(grp, 0x38bdf8);
  scene.add(boxHelper);
  const insp = document.getElementById('st-inspector');
  document.getElementById('st-insp-name').textContent = `🏛️ 原屋家具：${SLOT_PRESETS[slot]?.label || slot}`;
  document.getElementById('st-insp-dims').textContent = '請直接從右側總庫按「🔄 替換」，或點右側按鈕隱藏';
  document.getElementById('st-drag-toggle').style.display = 'none';
  document.getElementById('st-dup').style.display = 'none';
  document.getElementById('st-del').style.display = 'none';
  document.getElementById('st-transform-row').style.display = 'none';
  document.getElementById('st-hide-builtin').style.display = '';
  insp.classList.add('open');
  // Automatically jump the right vault drawer straight to that furniture category!
  const cat = SLOT_TO_CAT[slot];
  if (cat) {
    drawerTab = 'vault';
    vaultPageLimit = 36;
    document.getElementById('st-cat').value = cat;
    document.getElementById('st-q').value = '';
    document.getElementById('st-drawer').classList.remove('closed');
    document.getElementById('st-toggle-drawer').classList.add('active');
    renderDrawer();
  }
}

function updateInspectorUI() {
  if (!selectedItem) return;
  const s = selectedItem.baseScale * selectedItem.userScale;
  const [dx, dy, dz] = selectedItem.rawDims.map(v => (v * s).toFixed(2));
  document.getElementById('st-insp-name').textContent = selectedItem.meta.name;
  document.getElementById('st-insp-dims').textContent = `${dx}×${dz}×高${dy}m（${Math.round(selectedItem.userScale * 100)}%）`;
}

function removePlacedItem(it, restoreBuiltin = true) {
  const idx = placedItems.indexOf(it);
  if (idx >= 0) placedItems.splice(idx, 1);
  customRoot.remove(it.group);
  if (selectedItem === it) selectItem(null);
  if (restoreBuiltin && it.slot && !placedItems.some(p => p.slot === it.slot)) {
    hiddenSlots.delete(it.slot);
    syncBuiltinVisibility();
  }
  renderDrawer();
}

// 3D Raycast Click-to-Select & Smooth Floor Dragging (Works on Mouse + iPad Touch!)
const raycaster = new THREE.Raycaster();
const ptrNdc = new THREE.Vector2();
const dragPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
const dragHit = new THREE.Vector3();
const dragOffset = new THREE.Vector3();
let downPos = null;

function setNdcFromEvent(ev) {
  const rect = renderer.domElement.getBoundingClientRect();
  ptrNdc.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
  ptrNdc.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
}

function findItemFromObject(obj) {
  let cur = obj;
  while (cur) {
    if (cur.userData?.studioUid) return placedItems.find(it => it.uid === cur.userData.studioUid) || null;
    cur = cur.parent;
  }
  return null;
}

renderer.domElement.addEventListener('pointerdown', ev => {
  if (ev.button && ev.button !== 0) return;
  if (getWalkMode()) return;
  if (isEmbedded && document.getElementById('st-drawer')?.classList.contains('closed') && !selectedItem) return;
  downPos = { x: ev.clientX, y: ev.clientY };
  if (!placedItems.length) return;
  setNdcFromEvent(ev);
  raycaster.setFromCamera(ptrNdc, camera);
  const hits = raycaster.intersectObjects(customRoot.children, true);
  if (hits.length) {
    const hitItem = findItemFromObject(hits[0].object);
    if (hitItem && dragMode && selectedItem === hitItem) {
      isDragging = true;
      controls.enabled = false;
      dragPlane.constant = -hitItem.pos[1];
      if (raycaster.ray.intersectPlane(dragPlane, dragHit)) {
        dragOffset.set(hitItem.pos[0] * AREA_SCALE - dragHit.x, 0, hitItem.pos[2] * AREA_SCALE - dragHit.z);
      }
    }
  }
}, true);

renderer.domElement.addEventListener('pointermove', ev => {
  if (!isDragging || !selectedItem) return;
  setNdcFromEvent(ev);
  raycaster.setFromCamera(ptrNdc, camera);
  if (raycaster.ray.intersectPlane(dragPlane, dragHit)) {
    const nx = THREE.MathUtils.clamp((dragHit.x + dragOffset.x) / AREA_SCALE, 0.3, 12.2);
    const nz = THREE.MathUtils.clamp((dragHit.z + dragOffset.z) / AREA_SCALE, 0.4, 13.4);
    selectedItem.pos[0] = nx;
    selectedItem.pos[2] = nz;
    applyItemTransform(selectedItem);
  }
});

renderer.domElement.addEventListener('pointerup', ev => {
  if (isDragging) {
    isDragging = false;
    controls.enabled = true;
    return;
  }
  if (!downPos) return;
  const dist = Math.hypot(ev.clientX - downPos.x, ev.clientY - downPos.y);
  downPos = null;
  if (dist > 6 || getWalkMode()) return;
  if (isEmbedded && document.getElementById('st-drawer')?.classList.contains('closed') && !selectedItem) return;
  setNdcFromEvent(ev);
  raycaster.setFromCamera(ptrNdc, camera);
  // 1. Check custom placed/replaced vault models first
  if (placedItems.length) {
    const hits = raycaster.intersectObjects(customRoot.children, true);
    if (hits.length) {
      const hitItem = findItemFromObject(hits[0].object);
      if (hitItem) { selectItem(hitItem); return; }
    }
  }
  // 2. Also allow clicking Option 10 / 11 built-in furniture directly in 3D to jump to its Vault category or hide it!
  const activeSuite = getActiveLuxMode() === 'italian' ? opt11Suite : opt10Suite;
  if (activeSuite?.furnitureCatalog) {
    const candidates = [];
    for (const [slot, variants] of Object.entries(activeSuite.furnitureCatalog)) {
      if (hiddenSlots.has(slot)) continue;
      for (const grp of Object.values(variants)) {
        if (grp.visible) candidates.push({ slot, grp });
      }
    }
    const meshes = candidates.map(c => c.grp);
    const bhits = raycaster.intersectObjects(meshes, true);
    if (bhits.length) {
      let cur = bhits[0].object;
      while (cur) {
        const found = candidates.find(c => c.grp === cur);
        if (found) { selectBuiltinSlot(found.slot, found.grp); return; }
        cur = cur.parent;
      }
    }
  }
});

// Server-Synced Layouts (Mac <-> iPad <-> 4070 PC!)
async function fetchSavedLayouts() {
  try {
    const res = await fetch('/api/studio/layouts');
    if (res.ok) {
      const data = await res.json();
      savedLayouts = data.layouts || {};
    }
  } catch {}
}

async function persistSavedLayouts() {
  try {
    await fetch('/api/studio/layouts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ layouts: savedLayouts })
    });
  } catch {}
}

function serializeCurrentState() {
  return {
    style: getActiveLuxMode() || 'aman',
    hiddenSlots: [...hiddenSlots],
    savedAt: new Date().toLocaleString('zh-TW', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }),
    items: placedItems.map(it => ({
      uid: it.uid,
      id: it.meta.id,
      slot: it.slot,
      pos: it.pos.map(v => +v.toFixed(3)),
      rotY: +it.rotY.toFixed(4),
      baseScale: +it.baseScale.toFixed(4),
      userScale: +it.userScale.toFixed(4),
      meta: it.meta,
    }))
  };
}

async function applySavedLayout(name, opts = {}) {
  const lay = savedLayouts[name];
  if (!lay) return;
  selectItem(null);
  for (const it of [...placedItems]) removePlacedItem(it, false);
  hiddenSlots = new Set(lay.hiddenSlots || []);
  if (!opts.keepStyle) applyDesignStyle(lay.style === 'aman' ? 'aman_luxury' : 'italian_luxury');
  syncBuiltinVisibility();
  await Promise.all((lay.items || []).map(spec =>
    placeVaultModel(spec.meta, spec.slot ? 'replace' : 'add', spec.slot, { ...spec, silent: !!opts.silent }).catch(err => console.warn('模型載入略過:', spec.id, err))
  ));
  renderer.domElement.dataset.nordicPreset = 'ready';
  if (!opts.silent) showToast(`✅ 已套用「${name}」(${placedItems.length} 件北歐名品)`, 2800);
  renderDrawer();
}
window.__cathayApplyLayout = (name, opts) => applySavedLayout(name, opts);

// Expose Exact 1:1 Hook for RTX 4070 Cycles AgX Path-Tracing!
window.__studioCyclesHook = () => ({
  hidden_slots: [...hiddenSlots],
  items: placedItems.map(it => ({
    rel_model: (it.meta.rel_model || '').replace(/^\.\//, ''),
    curated_slot: it.meta.curated_slot || null,
    curated_key: it.meta.curated_key || null,
    pos: it.pos,
    rot_y: it.rotY,
    scale: it.baseScale * it.userScale,
  }))
});

// Wire All Event Listeners
function bindEvents() {
  document.querySelectorAll('[data-st-cam]').forEach(b => b.addEventListener('click', () => jumpCam(b.dataset.stCam)));
  document.getElementById('st-walk-toggle')?.addEventListener('click', () => {
    setWalkMode(!getWalkMode());
  });
  const drawer = document.getElementById('st-drawer');
  const toggleBtn = document.getElementById('st-toggle-drawer');
  const toggleDrawer = (open) => {
    const willOpen = typeof open === 'boolean' ? open : drawer.classList.contains('closed');
    drawer.classList.toggle('closed', !willOpen);
    toggleBtn?.classList.toggle('active', willOpen);
    if (!willOpen) selectItem(null);
    ctx.onDrawerChange?.(willOpen);
  };
  window.__cathayStudioToggle = toggleDrawer;
  window.__studioOnWalkChange = (on) => {
    const wb = document.getElementById('st-walk-toggle');
    if (wb) {
      wb.textContent = on ? '✕ 結束散步' : '🚶 進屋散步';
      wb.classList.toggle('active', on);
    }
    if (on) toggleDrawer(false);
  };
  document.getElementById('st-rt4070')?.addEventListener('click', () => triggerRt4070Render(false));
  document.getElementById('st-toggle-style')?.addEventListener('click', () => {
    const next = getActiveLuxMode() === 'italian' ? 'aman_luxury' : 'italian_luxury';
    applyDesignStyle(next);
    setTimeout(syncBuiltinVisibility, 60);
    const badge = document.getElementById('st-opt-badge');
    if (badge) badge.textContent = `🏛️ ${activeOptLabel()} 自由換家具工作坊`;
    showToast(next === 'italian_luxury' ? '🖤 已切換：方案十一（冷奢黑白灰）' : '🏛️ 已切換：方案十（安縵暖木洞石）');
  });
  toggleBtn?.addEventListener('click', () => toggleDrawer());
  document.getElementById('st-close-drawer').addEventListener('click', () => toggleDrawer(false));
  document.getElementById('st-refresh-vault').addEventListener('click', () => loadVaultCatalog(true));
  document.getElementById('st-save-quick')?.addEventListener('click', async () => {
    const name = prompt('請輸入配置方案名稱（會同步到 4070 主機，Mac / iPad 通用）：', `${activeOptLabel()}自訂_${new Date().toLocaleTimeString('zh-TW', { hour12: false, hour: '2-digit', minute: '2-digit' })}`);
    if (!name) return;
    savedLayouts[name.trim()] = serializeCurrentState();
    await persistSavedLayouts();
    showToast(`💾 已儲存「${name.trim()}」（Mac 與 iPad 皆可讀取！）`);
    if (drawerTab === 'saves') renderDrawer();
  });

  document.querySelectorAll('[data-st-tab]').forEach(b => b.addEventListener('click', () => {
    drawerTab = b.dataset.stTab;
    renderDrawer();
  }));
  document.getElementById('st-cat').addEventListener('change', () => {
    vaultPageLimit = 36;
    populateFilters(false, true);
    renderDrawer();
  });
  document.getElementById('st-subcat').addEventListener('change', () => {
    vaultPageLimit = 36;
    populateFilters(false, false);
    renderDrawer();
  });
  document.getElementById('st-brand').addEventListener('change', () => {
    vaultPageLimit = 36;
    renderDrawer();
  });
  document.getElementById('st-q').addEventListener('input', () => { vaultPageLimit = 36; renderDrawer(); });

  document.getElementById('st-list').addEventListener('click', e => {
    if (e.target.closest('#st-reset-filters')) {
      document.getElementById('st-cat').value = '';
      document.getElementById('st-subcat').value = '';
      document.getElementById('st-q').value = '';
      populateFilters(false, true);
      document.getElementById('st-brand').value = '';
      vaultPageLimit = 36;
      renderDrawer();
      return;
    }
    if (e.target.closest('#st-load-more')) {
      vaultPageLimit += 36;
      renderDrawer();
      return;
    }
    const btn = e.target.closest('button[data-action]');
    if (!btn) return;
    const card = btn.closest('.st-card');
    const meta = vaultCatalog.find(x => x.id === card?.dataset.id);
    if (!meta) return;
    placeVaultModel(meta, btn.dataset.action, btn.dataset.slot || null);
  });

  document.getElementById('st-subpanel').addEventListener('click', async e => {
    const rmBtn = e.target.closest('[data-rm-uid]');
    if (rmBtn) {
      const it = placedItems.find(x => x.uid === rmBtn.dataset.rmUid);
      if (it) removePlacedItem(it, true);
      return;
    }
    const pick = e.target.closest('[data-pick-uid]');
    if (pick) {
      const it = placedItems.find(x => x.uid === pick.dataset.pickUid);
      if (it) selectItem(it);
      return;
    }
    if (e.target.closest('#st-clear-all')) {
      selectItem(null);
      for (const it of [...placedItems]) removePlacedItem(it, false);
      hiddenSlots.clear();
      syncBuiltinVisibility();
      renderDrawer();
      showToast(`🧹 已清空自訂家具並恢復原${activeOptLabel()}`);
      return;
    }
    const bi = e.target.closest('[data-toggle-builtin]');
    if (bi) {
      const slot = bi.dataset.toggleBuiltin;
      if (hiddenSlots.has(slot)) hiddenSlots.delete(slot);
      else hiddenSlots.add(slot);
      syncBuiltinVisibility();
      renderDrawer();
      return;
    }
    if (e.target.closest('#st-save-btn')) {
      const inp = document.getElementById('st-save-name');
      const name = (inp?.value || '').trim() || `${activeOptLabel()}_${Object.keys(savedLayouts).length + 1}`;
      savedLayouts[name] = serializeCurrentState();
      await persistSavedLayouts();
      showToast(`💾 已儲存「${name}」`);
      renderDrawer();
      return;
    }
    const loadEl = e.target.closest('[data-load-layout]');
    if (loadEl) { applySavedLayout(loadEl.dataset.loadLayout); return; }
    const delEl = e.target.closest('[data-del-layout]');
    if (delEl) {
      delete savedLayouts[delEl.dataset.delLayout];
      await persistSavedLayouts();
      renderDrawer();
    }
  });

  // Transform Inspector Controls
  document.getElementById('st-drag-toggle').addEventListener('click', e => {
    dragMode = !dragMode;
    e.currentTarget.classList.toggle('active', dragMode);
    e.currentTarget.textContent = dragMode ? '✋ 拖曳移動：開' : '✋ 拖曳移動：關';
  });
  document.getElementById('st-deselect').addEventListener('click', () => selectItem(null));
  document.getElementById('st-hide-builtin').addEventListener('click', () => {
    if (!selectedBuiltinSlot) return;
    hiddenSlots.add(selectedBuiltinSlot);
    syncBuiltinVisibility();
    showToast(`👁️ 已隱藏原屋${SLOT_PRESETS[selectedBuiltinSlot]?.label || ''}（可隨時在「🧹 原屋家具」恢復）`);
    selectItem(null);
  });
  document.getElementById('st-del').addEventListener('click', () => { if (selectedItem) removePlacedItem(selectedItem, true); });
  document.getElementById('st-dup').addEventListener('click', () => {
    if (!selectedItem) return;
    const spec = {
      pos: [Math.min(11.8, selectedItem.pos[0] + 0.45), selectedItem.pos[1], selectedItem.pos[2]],
      rotY: selectedItem.rotY, baseScale: selectedItem.baseScale, userScale: selectedItem.userScale,
    };
    placeVaultModel(selectedItem.meta, 'add', null, spec).then(ni => { if (ni) selectItem(ni); });
  });
  document.querySelectorAll('[data-st-rot]').forEach(b => b.addEventListener('click', () => {
    if (!selectedItem) return;
    selectedItem.rotY += Number(b.dataset.stRot) * Math.PI / 180;
    applyItemTransform(selectedItem);
  }));
  document.querySelectorAll('[data-st-scale]').forEach(b => b.addEventListener('click', () => {
    if (!selectedItem) return;
    const d = Number(b.dataset.stScale);
    selectedItem.userScale = d === 0 ? 1.0 : THREE.MathUtils.clamp(selectedItem.userScale + d, 0.35, 2.2);
    applyItemTransform(selectedItem);
  }));
  document.querySelectorAll('[data-st-elev]').forEach(b => b.addEventListener('click', () => {
    if (!selectedItem) return;
    const d = Number(b.dataset.stElev);
    selectedItem.pos[1] = d === 0 ? 0.030 : THREE.MathUtils.clamp(selectedItem.pos[1] + d, 0.0, 2.4);
    applyItemTransform(selectedItem);
  }));
}

// Boot Studio!
mountUI();
bindEvents();
window.__cathayStudioReady = true;
ctx.onDrawerChange?.(!ctx.startClosed);
fetchSavedLayouts().then(() => {
  if (ctx.autoPreset && savedLayouts[ctx.autoPreset]) {
    applySavedLayout(ctx.autoPreset, { keepStyle: true, silent: !!ctx.startClosed });
  }
});
loadVaultCatalog(false);
if (!ctx.startClosed) {
  showToast(`🏛️ ${activeOptLabel()} 自由換家具工作坊已就緒！點右側總庫即可替換或自由加家具`, 3200);
}
