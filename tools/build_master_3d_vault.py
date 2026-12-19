r"""Master Multi-House High-Quality 3D Asset Vault Downloader (C:\Users\user\APP\3D_Asset_Vault)
- Scrapes BlenderKit's official free API across ALL 12 interior/architectural categories + top real furniture brands!
- Strict quality gate: top-scored verified assets only, clean realistic geometry (filters out low-poly junk).
- Organizes neatly by:  Category / Brand / Model_Slug / {model.blend|model.glb, preview.jpg, meta.json}
- Builds a standalone offline visual browser: C:\Users\user\APP\3D_Asset_Vault\index.html (filter by Category, Brand, Search!)
- Resumable & multi-threaded (6 parallel downloads) so you can run it anytime to grow the vault!
"""
import concurrent.futures
import json
import re
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

VAULT_ROOT = Path(r"C:\Users\user\APP\3D_Asset_Vault")
VAULT_ROOT.mkdir(parents=True, exist_ok=True)

# (folder_name, zh_name, blenderkit_queries, max_items_per_cat, min_faces)
CATEGORIES = [
    ("01_Sofa_沙發",         "沙發",       ["sofa category_subtree:interior order:_score is_free:true", "couch sectional category_subtree:interior order:_score is_free:true"], 45, 2500),
    ("02_Bed_床組",          "床組",       ["bed category_subtree:interior order:_score is_free:true", "double bed modern category_subtree:interior order:_score is_free:true"], 30, 3000),
    ("03_Chair_單椅與餐椅",  "單椅與餐椅", ["armchair category_subtree:interior order:_score is_free:true", "lounge chair dining chair category_subtree:interior order:_score is_free:true", "office chair category_subtree:interior order:_score is_free:true"], 50, 2500),
    ("04_Table_茶几與餐桌",  "茶几與餐桌", ["coffee table category_subtree:interior order:_score is_free:true", "dining table side table category_subtree:interior order:_score is_free:true"], 40, 1200),
    ("05_Desk_書桌與工作站", "書桌",       ["desk category_subtree:interior order:_score is_free:true"], 25, 1000),
    ("06_Storage_櫃體與收納","櫃體與收納", ["cabinet sideboard bookshelf wardrobe category_subtree:interior order:_score is_free:true", "tv stand dresser nightstand category_subtree:interior order:_score is_free:true"], 40, 1500),
    ("07_Lighting_燈具",     "燈具",       ["lamp category_subtree:interior order:_score is_free:true", "chandelier category_subtree:interior order:_score is_free:true", "pendant light category_subtree:interior order:_score is_free:true"], 40, 1500),
    ("08_Kitchen_廚房與家電","廚房與家電", ["kitchen category_subtree:interior order:_score is_free:true", "coffee machine category_subtree:interior order:_score is_free:true", "fridge category_subtree:interior order:_score is_free:true"], 35, 2000),
    ("09_Bathroom_衛浴",     "衛浴",       ["bathroom category_subtree:interior order:_score is_free:true", "bathtub category_subtree:interior order:_score is_free:true", "faucet category_subtree:interior order:_score is_free:true"], 30, 2000),
    ("10_Plant_植栽",        "植栽",       ["potted plant order:_score is_free:true", "houseplant order:_score is_free:true"], 35, 3000),
    ("11_Decor_軟裝擺件地毯","軟裝與擺件", ["vase category_subtree:interior order:_score is_free:true", "rug category_subtree:interior order:_score is_free:true", "mirror category_subtree:interior order:_score is_free:true", "sculpture category_subtree:interior order:_score is_free:true"], 45, 1500),
    ("12_Outdoor_戶外與陽台","戶外與陽台", ["outdoor chair order:_score is_free:true", "patio table order:_score is_free:true"], 25, 2000),
]

KNOWN_BRANDS = [
    ("Poltrona Frau", ["poltrona frau", "grantorino"]),
    ("B&B Italia", ["b&b italia", "camaleonda", "serie up"]),
    ("Minotti", ["minotti"]),
    ("Poliform", ["poliform"]),
    ("Cassina", ["cassina", "lc2", "lc3", "lc4"]),
    ("Vitra", ["vitra", "eames", "panton", "noguchi"]),
    ("Herman Miller", ["herman miller", "aeron", "mirra"]),
    ("Fritz Hansen", ["fritz hansen", "egg chair", "swan chair", "series 7", "pk22", "pk61"]),
    ("Carl Hansen", ["carl hansen", "wishbone", "ch24", "ch25", "ch07"]),
    ("Knoll", ["knoll", "barcelona", "wassily", "saarinen", "tulip"]),
    ("HAY", [" hay ", "hay_"]),
    ("Muuto", ["muuto"]),
    ("Flos", ["flos", "arco lamp", "snoopy"]),
    ("Louis Poulsen", ["louis poulsen", "ph5", "panthella", "artichoke"]),
    ("Artemide", ["artemide", "tolomeo"]),
    ("Kartell", ["kartell"]),
    ("Natuzzi", ["natuzzi", "nattuzi"]),
    ("BoConcept", ["boconcept"]),
    ("Molteni", ["molteni"]),
    ("Ligne Roset", ["ligne roset", "togo"]),
    ("Roche Bobois", ["roche bobois", "mah jong"]),
    ("IKEA", ["ikea", "malm", "strandmon", "dalfred", "poang", "kallax", "slattum", "nämmarö", "domsten"]),
    ("West Elm", ["west elm"]),
    ("CB2", ["cb2"]),
    ("Restoration Hardware", ["restoration hardware", "unwind 2-piece"]),
    ("Wayfair", ["wayfair"]),
    ("Blu Dot", ["blu dot"]),
    ("TATO", ["tato", "trecento sessanta"]),
    ("Campeggi", ["campeggi"]),
    ("Smeg", ["smeg"]),
    ("Miele", ["miele"]),
    ("Bosch", ["bosch"]),
    ("Dyson", ["dyson"]),
    ("Apple", ["apple", "imac", "macbook", "studio display"]),
    ("Sony", ["sony"]),
    ("Bang & Olufsen", ["bang & olufsen", "b&o", "beolab", "beoplay"]),
    ("Grohe", ["grohe"]),
    ("Hansgrohe", ["hansgrohe"]),
    ("Kohler", ["kohler"]),
    ("TOTO", ["toto"]),
    ("Duravit", ["duravit"]),
    ("LG", [" lg "]),
    ("Samsung", ["samsung"]),
]

JUNK_WORDS = ("low poly", "lowpoly", "low-poly", "cartoon", "minecraft", "stylized", "toy ", "doll", "prison", "broken", "dirty", "bloody", "apocalypse", "zombie", "scifi", "sci-fi", "medieval", "dungeon", "pixel")


def slugify(s, max_len=48):
    s = re.sub(r"[^\w\s-]", "", s or "", flags=re.ASCII).strip()
    s = re.sub(r"[-\s]+", "_", s)
    return (s[:max_len].strip("_") or "asset")


def detect_brand(r):
    dp = r.get("dictParameters") or {}
    raw_mfr = (dp.get("manufacturer") or "").strip()
    raw_des = (dp.get("designer") or "").strip()
    haystack = f" {r.get('name', '')} {r.get('description', '')} {raw_mfr} {raw_des} ".lower()

    # 1. Check curated well-known brands first for clean consistent folder names!
    for canonical, pats in KNOWN_BRANDS:
        if any(p in haystack for p in pats):
            return canonical
    # 2. Use BlenderKit's explicit manufacturer field if clean & real
    if raw_mfr and raw_mfr.lower() not in ("none", "n/a", "unknown", "no", "generic", "me", "self", "custom", "blenderkit", "original", "-"):
        clean = re.sub(r"[^\w\s&\-.]", "", raw_mfr).strip()
        if 2 <= len(clean) <= 32:
            return clean
    # 3. Fallback to explicit designer if present
    if raw_des and raw_des.lower() not in ("none", "n/a", "unknown", "me", "self", "-"):
        clean = re.sub(r"[^\w\s&\-.]", "", raw_des).strip()
        if 2 <= len(clean) <= 32:
            return f"Designer_{clean}"
    return "Studio_Unbranded_無品牌精選"


def fetch_json(url, timeout=18):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def discover_all():
    seen_ids = set()
    plan = []
    # Also run dedicated brand-targeted queries so famous designer brands are heavily represented!
    brand_bonus_queries = [
        ("01_Sofa_沙發", "sofa manufacturer_exists:true is_free:true order:_score", 25, 2500),
        ("03_Chair_單椅與餐椅", "chair manufacturer_exists:true is_free:true order:_score", 30, 2000),
        ("04_Table_茶几與餐桌", "table manufacturer_exists:true is_free:true order:_score", 20, 1200),
        ("07_Lighting_燈具", "lamp manufacturer_exists:true is_free:true order:_score", 20, 1200),
        ("08_Kitchen_廚房與家電", "appliance manufacturer_exists:true is_free:true order:_score", 20, 1500),
    ]

    cat_counts = {}
    def collect(cat_folder, cat_zh, q, limit, min_faces):
        added = 0
        url = f"https://www.blenderkit.com/api/v1/search/?query={urllib.parse.quote(q)}&page_size=60"
        try:
            data = fetch_json(url)
        except Exception as e:
            print(f"WARN query failed {q[:40]}: {e}", flush=True)
            return
        for r in data.get("results", []):
            if added >= limit:
                break
            aid = r.get("id")
            if not aid or aid in seen_ids or r.get("assetType") != "model" or not r.get("isFree"):
                continue
            name = (r.get("name") or "").strip()
            nl = name.lower()
            if any(j in nl for j in JUNK_WORDS):
                continue
            dp = r.get("dictParameters") or {}
            faces = int(dp.get("faceCount") or 0)
            if faces < min_faces:
                continue
            files = {f["fileType"]: f["downloadUrl"] for f in r.get("files", [])}
            # Prefer gltf (universal across all Blender/Three.js versions!) + blend if available
            if "gltf" not in files and "blend" not in files:
                continue
            seen_ids.add(aid)
            brand = detect_brand(r)
            dims = [
                round(float(dp.get("dimensionX") or 0), 2),
                round(float(dp.get("dimensionY") or 0), 2),
                round(float(dp.get("dimensionZ") or 0), 2),
            ]
            plan.append({
                "id": aid,
                "category_folder": cat_folder,
                "category_zh": cat_zh,
                "brand": brand,
                "brand_folder": slugify(brand, 36),
                "name": name,
                "slug": f"{slugify(name, 38)}_{aid[:6]}",
                "dims_m": dims,
                "faces": faces,
                "score": round(float(r.get("score") or 0), 1),
                "style": dp.get("style") or "",
                "designer": dp.get("designer") or "",
                "manufacturer": dp.get("manufacturer") or "",
                "tags": r.get("tags") or [],
                "thumb_url": r.get("thumbnailMiddleUrl") or r.get("thumbnailSmallUrl") or "",
                "gltf_url": files.get("gltf"),
                "blend_url": files.get("blend"),
                "source": "BlenderKit_Free",
            })
            added += 1
            cat_counts[cat_folder] = cat_counts.get(cat_folder, 0) + 1

    # Branded gems FIRST so they never get skipped!
    cat_zh_map = {c[0]: c[1] for c in CATEGORIES}
    for cf, q, lim, mf in brand_bonus_queries:
        collect(cf, cat_zh_map[cf], q, lim, mf)

    for cf, cz, qs, total_lim, mf in CATEGORIES:
        per_q = max(12, total_lim // len(qs) + 5)
        for q in qs:
            rem = total_lim - cat_counts.get(cf, 0)
            if rem <= 0:
                break
            collect(cf, cz, q, min(per_q, rem), mf)

    print(f"\nDISCOVERED {len(plan)} HIGH-QUALITY FREE MODELS across {len(cat_counts)} categories!", flush=True)
    for k in sorted(cat_counts):
        print(f"  {k:28s}: {cat_counts[k]:3d} models", flush=True)
    brands = {}
    for p in plan:
        brands[p["brand"]] = brands.get(p["brand"], 0) + 1
    top_brands = sorted(brands.items(), key=lambda x: -x[1])[:20]
    print("Top Brands:", top_brands, flush=True)
    return plan


def download_asset(item):
    adir = VAULT_ROOT / item["category_folder"] / item["brand_folder"] / item["slug"]
    adir.mkdir(parents=True, exist_ok=True)
    meta_path = adir / "meta.json"
    thumb_path = adir / "preview.jpg"

    # Skip if already downloaded cleanly!
    if meta_path.exists():
        try:
            old = json.loads(meta_path.read_text(encoding="utf-8"))
            if old.get("downloaded_file") and (adir / old["downloaded_file"]).exists():
                return old
        except Exception:
            pass

    # 1. Thumbnail
    if item["thumb_url"] and not thumb_path.exists():
        try:
            req = urllib.request.Request(item["thumb_url"], headers={"User-Agent": "Mozilla/5.0"})
            thumb_path.write_bytes(urllib.request.urlopen(req, timeout=20).read())
        except Exception:
            pass

    # 2. Download universal GLB (gltf) first (100% compatible with Three.js + ALL Blender versions + compact!)
    #    Fall back to .blend if gltf missing!
    dl_file = None
    size_kb = 0
    for ftype, url_key, ext in [("gltf", "gltf_url", ".glb"), ("blend", "blend_url", ".blend")]:
        api_u = item.get(url_key)
        if not api_u:
            continue
        try:
            info = fetch_json(api_u + "?scene_uuid=" + str(uuid.uuid4()), timeout=20)
            fp = info.get("filePath")
            if not fp:
                continue
            req = urllib.request.Request(fp, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = resp.read()
            if ext == ".glb" and data[:2] == b"PK":
                ext = ".zip"
            out_file = adir / f"model{ext}"
            out_file.write_bytes(data)
            dl_file = out_file.name
            size_kb = len(data) // 1024
            break
        except Exception:
            continue

    if not dl_file:
        return None

    rel_dir = adir.relative_to(VAULT_ROOT).as_posix()
    record = {
        **{k: item[k] for k in ("id", "category_folder", "category_zh", "brand", "brand_folder", "name", "slug", "dims_m", "faces", "score", "style", "designer", "manufacturer", "tags", "source")},
        "downloaded_file": dl_file,
        "size_kb": size_kb,
        "rel_model": f"./{rel_dir}/{dl_file}",
        "rel_thumb": f"./{rel_dir}/preview.jpg",
    }
    meta_path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    return record


def write_offline_browser(records):
    r"""Generate a gorgeous standalone HTML catalog browser at C:\Users\user\APP\3D_Asset_Vault\index.html!"""
    # Merge with any previously downloaded assets already on disk so nothing is ever lost across runs!
    by_id = {}
    for mp in VAULT_ROOT.rglob("meta.json"):
        try:
            rec = json.loads(mp.read_text(encoding="utf-8"))
            if rec.get("id") and rec.get("downloaded_file") and (mp.parent / rec["downloaded_file"]).exists():
                by_id[rec["id"]] = rec
        except Exception:
            pass
    for rec in records:
        if rec and rec.get("id"):
            by_id[rec["id"]] = rec
    records = sorted(by_id.values(), key=lambda x: (x.get("category_folder", ""), x.get("brand", ""), -float(x.get("score") or 0)))
    (VAULT_ROOT / "catalog.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    html = """<!doctype html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>3D 豪宅軟裝與建築資產總庫（依分類・品牌）</title>
<style>
  *{box-sizing:border-box} body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Noto Sans TC",sans-serif;background:#0b111c;color:#f1f5f9}
  header{position:sticky;top:0;z-index:20;background:rgba(11,17,28,.92);backdrop-filter:blur(14px);border-bottom:1px solid rgba(251,191,36,.28);padding:14px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
  h1{margin:0;font-size:18px;color:#fde68a} .stats{font-size:12px;color:#94a3b8}
  .controls{display:flex;flex-wrap:wrap;gap:8px;padding:12px 18px;background:#101827;border-bottom:1px solid rgba(255,255,255,.08)}
  select,input{background:#1e293b;color:#f8fafc;border:1px solid rgba(255,255,255,.16);border-radius:10px;padding:8px 12px;font-size:13px}
  input{min-width:220px;flex:1}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:14px;padding:18px}
  .card{background:#131d2e;border:1px solid rgba(255,255,255,.1);border-radius:14px;overflow:hidden;display:flex;flex-direction:column;transition:.15s}
  .card:hover{border-color:rgba(251,191,36,.65);transform:translateY(-2px)}
  .card img{width:100%;aspect-ratio:4/3;object-fit:cover;background:#0f172a}
  .body{padding:10px 12px;display:flex;flex-direction:column;gap:4px;flex:1}
  .brand{display:inline-block;align-self:flex-start;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;background:rgba(251,191,36,.18);color:#fde68a;border:1px solid rgba(251,191,36,.4)}
  .brand.unb{background:rgba(148,163,184,.16);color:#cbd5e1;border-color:rgba(148,163,184,.3)}
  .title{font-size:13px;font-weight:700;color:#f8fafc;line-height:1.3}
  .meta{font-size:11px;color:#94a3b8}
  .path{font-size:10px;color:#64748b;word-break:break-all;margin-top:auto;padding-top:6px;border-top:1px solid rgba(255,255,255,.06)}
</style>
</head>
<body>
<header>
  <div><h1>🏛️ 本地硬碟 3D 高品質資產總庫（分類 × 品牌）</h1><div class="stats" id="stats">載入中...</div></div>
</header>
<div class="controls">
  <select id="catSel"><option value="">全部分類</option></select>
  <select id="brandSel"><option value="">全部品牌</option></select>
  <select id="sortSel">
    <option value="score">排序：綜合評分最高</option>
    <option value="faces">排序：面數最高精細度</option>
    <option value="brand">排序：依品牌字母</option>
  </select>
  <input id="q" placeholder="搜尋關鍵字（例如 sofa / IKEA / Poltrona / marble / bed）..."/>
</div>
<div class="grid" id="grid"></div>
<script>
const DATA = __CATALOG_JSON__;
const catSel = document.getElementById('catSel'), brandSel = document.getElementById('brandSel'), sortSel = document.getElementById('sortSel'), qEl = document.getElementById('q'), grid = document.getElementById('grid'), stats = document.getElementById('stats');
const cats = [...new Set(DATA.map(x => x.category_folder))].sort();
cats.forEach(c => { const o = document.createElement('option'); o.value = c; o.textContent = `${c} (${DATA.filter(x=>x.category_folder===c).length})`; catSel.appendChild(o); });
const brandCounts = {}; DATA.forEach(x => brandCounts[x.brand] = (brandCounts[x.brand]||0)+1);
Object.entries(brandCounts).sort((a,b)=>b[1]-a[1]).forEach(([b,n]) => { const o = document.createElement('option'); o.value = b; o.textContent = `${b} (${n})`; brandSel.appendChild(o); });
function render(){
  const c = catSel.value, b = brandSel.value, q = qEl.value.trim().toLowerCase(), s = sortSel.value;
  let list = DATA.filter(x => (!c || x.category_folder===c) && (!b || x.brand===b) && (!q || (x.name+' '+x.brand+' '+x.category_folder+' '+(x.tags||[]).join(' ')).toLowerCase().includes(q)));
  if(s==='faces') list.sort((a,b)=>(b.faces||0)-(a.faces||0));
  else if(s==='brand') list.sort((a,b)=>a.brand.localeCompare(b.brand));
  else list.sort((a,b)=>(b.score||0)-(a.score||0));
  const totalMB = Math.round(list.reduce((acc,x)=>acc+(x.size_kb||0),0)/1024);
  stats.textContent = `顯示 ${list.length} / 總計 ${DATA.length} 件高品質 3D 模型・共 ${Object.keys(brandCounts).length} 個品牌分類・約 ${totalMB} MB`;
  grid.innerHTML = list.map(x => `
    <div class="card">
      <img src="${x.rel_thumb}" loading="lazy" alt="${x.name}"/>
      <div class="body">
        <span class="brand ${x.brand.startsWith('Studio_Unbranded')?'unb':''}">${x.brand}</span>
        <div class="title">${x.name}</div>
        <div class="meta">${x.category_zh}・${x.dims_m.join('×')}m・${Math.round((x.faces||0)/1000)}K面・${(x.size_kb/1024).toFixed(1)}MB</div>
        <div class="path">${x.category_folder}/${x.brand_folder}/${x.slug}/${x.downloaded_file}</div>
      </div>
    </div>`).join('');
}
[catSel,brandSel,sortSel].forEach(el=>el.addEventListener('change',render));
qEl.addEventListener('input',render);
render();
</script>
</body>
</html>"""
    html = html.replace("__CATALOG_JSON__", json.dumps(records, ensure_ascii=False))
    (VAULT_ROOT / "index.html").write_text(html, encoding="utf-8")


def main():
    t0 = time.time()
    plan = discover_all()
    done = []
    ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(download_asset, it) for it in plan]
        for idx, f in enumerate(concurrent.futures.as_completed(futs), 1):
            try:
                rec = f.result()
                if rec:
                    done.append(rec)
                    ok += 1
                    if ok % 25 == 0 or ok == len(plan):
                        mb = sum(x["size_kb"] for x in done) // 1024
                        print(f"PROGRESS: {ok}/{len(plan)} downloaded ({mb} MB, {time.time()-t0:.0f}s)...", flush=True)
            except Exception as e:
                print("ERR:", e, flush=True)

    write_offline_browser(done)
    mb = sum(x["size_kb"] for x in done) // 1024
    print(f"\nMASTER VAULT COMPLETE: {len(done)} models ({mb} MB) organized by Category x Brand at {VAULT_ROOT}!", flush=True)


if __name__ == "__main__":
    main()
