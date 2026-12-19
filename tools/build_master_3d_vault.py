r"""Master Multi-House High-Quality 3D Asset & 4K PBR Texture Vault (C:\Users\user\APP\3D_Asset_Vault)
Wave 2 Mega-Harvest Edition:
  - Multi-page BlenderKit high-quality free model scraping across ALL 12 categories (pages 1..5!)
  - Dedicated Famous Luxury Brand Hunt across 35+ real furniture, lighting, kitchen, bath & tech brands!
  - Full Poly Haven CC0 3D interior/furniture/decor/plant model harvest (under Brand = Poly_Haven_CC0!)
  - Poly Haven 2K/4K Architectural PBR Texture Library (Wood, Marble/Stone, Fabric/Leather, Plaster/Concrete, Tile, Metal)
    saved in C:\Users\user\APP\3D_Asset_Vault\13_Textures_4K材質庫\
  - Strict quality gate: filters out low-poly/cartoon/junk; resumable with 8 parallel workers; saves index.html live!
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

# (folder_name, zh_name, blenderkit_queries, target_total_per_cat, min_faces, max_pages)
CATEGORIES = [
    ("01_Sofa_沙發",          "沙發",       ["sofa category_subtree:interior order:_score is_free:true", "couch category_subtree:interior order:_score is_free:true", "sectional sofa order:_score is_free:true", "loveseat sofa order:_score is_free:true"], 140, 2500, 3),
    ("02_Bed_床組",           "床組",       ["bed category_subtree:interior order:_score is_free:true", "double bed order:_score is_free:true", "king bed order:_score is_free:true", "daybed order:_score is_free:true"], 95, 3000, 3),
    ("03_Chair_單椅與餐椅",   "單椅與餐椅", ["armchair category_subtree:interior order:_score is_free:true", "lounge chair category_subtree:interior order:_score is_free:true", "dining chair category_subtree:interior order:_score is_free:true", "office chair category_subtree:interior order:_score is_free:true", "bar stool category_subtree:interior order:_score is_free:true"], 170, 2500, 3),
    ("04_Table_茶几與餐桌",   "茶几與餐桌", ["coffee table category_subtree:interior order:_score is_free:true", "dining table category_subtree:interior order:_score is_free:true", "side table category_subtree:interior order:_score is_free:true", "console table category_subtree:interior order:_score is_free:true"], 130, 1200, 3),
    ("05_Desk_書桌與工作站",  "書桌",       ["desk category_subtree:interior order:_score is_free:true", "writing desk order:_score is_free:true", "workstation desk order:_score is_free:true"], 70, 1000, 2),
    ("06_Storage_櫃體與收納", "櫃體與收納", ["cabinet category_subtree:interior order:_score is_free:true", "sideboard category_subtree:interior order:_score is_free:true", "bookshelf category_subtree:interior order:_score is_free:true", "wardrobe category_subtree:interior order:_score is_free:true", "nightstand category_subtree:interior order:_score is_free:true", "dresser category_subtree:interior order:_score is_free:true", "tv stand category_subtree:interior order:_score is_free:true"], 140, 1500, 2),
    ("07_Lighting_燈具",      "燈具",       ["lamp category_subtree:interior order:_score is_free:true", "chandelier category_subtree:interior order:_score is_free:true", "pendant lamp order:_score is_free:true", "floor lamp order:_score is_free:true", "table lamp order:_score is_free:true", "wall sconce order:_score is_free:true"], 130, 1500, 2),
    ("08_Kitchen_廚房與家電", "廚房與家電", ["kitchen category_subtree:interior order:_score is_free:true", "coffee machine order:_score is_free:true", "refrigerator order:_score is_free:true", "oven stove order:_score is_free:true", "kitchen sink order:_score is_free:true", "kitchen island order:_score is_free:true"], 110, 2000, 2),
    ("09_Bathroom_衛浴",      "衛浴",       ["bathroom category_subtree:interior order:_score is_free:true", "bathtub order:_score is_free:true", "bathroom vanity order:_score is_free:true", "faucet tap order:_score is_free:true", "toilet sink order:_score is_free:true", "shower order:_score is_free:true"], 100, 2000, 2),
    ("10_Plant_植栽",         "植栽",       ["potted plant order:_score is_free:true", "houseplant order:_score is_free:true", "indoor tree pot order:_score is_free:true", "monstera ficus olive plant order:_score is_free:true"], 110, 3000, 2),
    ("11_Decor_軟裝擺件地毯", "軟裝與擺件", ["vase category_subtree:interior order:_score is_free:true", "rug carpet category_subtree:interior order:_score is_free:true", "mirror category_subtree:interior order:_score is_free:true", "sculpture statue category_subtree:interior order:_score is_free:true", "curtain category_subtree:interior order:_score is_free:true", "wall art painting category_subtree:interior order:_score is_free:true", "pillow cushion category_subtree:interior order:_score is_free:true"], 140, 1500, 2),
    ("12_Outdoor_戶外與陽台", "戶外與陽台", ["outdoor chair order:_score is_free:true", "patio furniture order:_score is_free:true", "garden bench order:_score is_free:true", "sun lounger order:_score is_free:true"], 80, 2000, 2),
]

# Dedicated Luxury Brand Hunt (grabs EVERY high-quality free model of real designer brands!)
LUXURY_BRAND_HUNTS = [
    "Poliform", "Minotti", "B&B Italia", "Poltrona Frau", "Cassina", "Vitra",
    "Herman Miller", "Fritz Hansen", "Carl Hansen", "Knoll", "HAY", "Muuto",
    "Flos", "Louis Poulsen", "Artemide", "Kartell", "Natuzzi", "BoConcept",
    "Molteni", "Ligne Roset", "Roche Bobois", "Eichholtz", "Meridiani", "DEDON",
    "West Elm", "CB2", "Article", "Restoration Hardware", "Blu Dot", "Wayfair",
    "IKEA", "Smeg", "Miele", "Bosch", "Dyson", "Kohler", "Grohe", "Hansgrohe",
    "TOTO", "Duravit", "Bang Olufsen", "Apple", "Sony", "GUBI", "Audo",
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
    ("Knoll", ["knoll", "barcelona chair", "wassily", "saarinen", "tulip table"]),
    ("HAY", [" hay ", "hay_"]),
    ("Muuto", ["muuto"]),
    ("GUBI", ["gubi"]),
    ("Audo Copenhagen", ["audo ", "menu space"]),
    ("Flos", ["flos", "arco lamp", "snoopy lamp"]),
    ("Louis Poulsen", ["louis poulsen", "ph5", "panthella", "artichoke lamp"]),
    ("Artemide", ["artemide", "tolomeo"]),
    ("Kartell", ["kartell"]),
    ("Natuzzi", ["natuzzi", "nattuzi"]),
    ("BoConcept", ["boconcept"]),
    ("Molteni", ["molteni"]),
    ("Ligne Roset", ["ligne roset", "togo sofa"]),
    ("Roche Bobois", ["roche bobois", "mah jong"]),
    ("Eichholtz", ["eichholtz"]),
    ("Meridiani", ["meridiani"]),
    ("DEDON", ["dedon"]),
    ("Article", ["article"]),
    ("IKEA", ["ikea", "malm", "strandmon", "dalfred", "poang", "kallax", "slattum", "nämmarö", "domsten", "billy ", "ekedalen"]),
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
    ("Apple", ["apple", "imac", "macbook", "studio display", "iphone", "ipad"]),
    ("Sony", ["sony"]),
    ("Bang & Olufsen", ["bang & olufsen", "bang olufsen", "b&o", "beolab", "beoplay"]),
    ("Grohe", ["grohe"]),
    ("Hansgrohe", ["hansgrohe"]),
    ("Kohler", ["kohler"]),
    ("TOTO", ["toto"]),
    ("Duravit", ["duravit"]),
    ("LG", [" lg "]),
    ("Samsung", ["samsung"]),
]

JUNK_WORDS = (
    "low poly", "lowpoly", "low-poly", "cartoon", "minecraft", "stylized", "toy ", "doll",
    "prison", "broken", "dirty", "bloody", "apocalypse", "zombie", "scifi", "sci-fi",
    "medieval", "dungeon", "pixel", "post-apocalyptic", "abandoned", "rusty", "trash",
    "garbage", "horror", "halloween", "christmas", "snowman", "minecraft", "voxel", "anime",
)

CAT_ZH_MAP = {c[0]: c[1] for c in CATEGORIES}


def slugify(s, max_len=48):
    s = re.sub(r"[^\w\s-]", "", s or "", flags=re.ASCII).strip()
    s = re.sub(r"[-\s]+", "_", s)
    return (s[:max_len].strip("_") or "asset")


def detect_brand(r):
    dp = r.get("dictParameters") or {}
    raw_mfr = (dp.get("manufacturer") or "").strip()
    raw_des = (dp.get("designer") or "").strip()
    haystack = f" {r.get('name', '')} {r.get('description', '')} {raw_mfr} {raw_des} ".lower()

    for canonical, pats in KNOWN_BRANDS:
        if any(p in haystack for p in pats):
            return canonical
    if raw_mfr and raw_mfr.lower() not in ("none", "n/a", "unknown", "no", "generic", "me", "self", "custom", "blenderkit", "original", "-"):
        clean = re.sub(r"[^\w\s&\-.]", "", raw_mfr).strip()
        if 2 <= len(clean) <= 32:
            return clean
    if raw_des and raw_des.lower() not in ("none", "n/a", "unknown", "me", "self", "-"):
        clean = re.sub(r"[^\w\s&\-.]", "", raw_des).strip()
        if 2 <= len(clean) <= 32:
            return f"Designer_{clean}"
    return "Studio_Unbranded_無品牌精選"


def classify_category(name, tags_list, default_cat="11_Decor_軟裝擺件地毯"):
    txt = f" {name} {' '.join(tags_list or [])} ".lower()
    rules = [
        ("01_Sofa_沙發",          ["sofa", "couch", "sectional", "loveseat", "chaise", "settee"]),
        ("02_Bed_床組",           [" bed", "bed ", "mattress", "headboard", "daybed", "bunk"]),
        ("12_Outdoor_戶外與陽台", ["outdoor", "patio", "garden", "lounger", "poolside", "terrace", "balcony"]),
        ("05_Desk_書桌與工作站",  ["desk", "workstation", "bureau"]),
        ("03_Chair_單椅與餐椅",   ["chair", "armchair", "stool", "ottoman", "pouf", "bench", "recliner", "rocker"]),
        ("04_Table_茶几與餐桌",   ["table", "nightstand", "endtable", "pedestal"]),
        ("06_Storage_櫃體與收納", ["cabinet", "sideboard", "credenza", "wardrobe", "closet", "bookshelf", "bookcase", "shelf", "dresser", "chest of drawers", "commode", "tv stand", "console"]),
        ("07_Lighting_燈具",      ["lamp", "chandelier", "pendant", "sconce", "lantern", "light fixture", "ceiling light", "floor light"]),
        ("08_Kitchen_廚房與家電", ["kitchen", "fridge", "refrigerator", "oven", "stove", "espresso", "coffee machine", "toaster", "kettle", "blender", "dishwasher", "microwave", "hood", "cooktop", "mixer"]),
        ("09_Bathroom_衛浴",      ["bath", "bathtub", "toilet", "faucet", "shower", "vanity", "basin", "bidet", "towel"]),
        ("10_Plant_植栽",         ["plant", "tree", "monstera", "ficus", "fern", "cactus", "succulent", "palm", "olive", "bonsai", "flower", "bouquet", "foliage"]),
        ("11_Decor_軟裝擺件地毯", ["vase", "rug", "carpet", "mirror", "sculpture", "statue", "curtain", "painting", "frame", "pillow", "cushion", "candle", "bowl", "clock", "book", "speaker", "tv ", "television"]),
    ]
    for cf, kws in rules:
        if any(k in txt for k in kws):
            return cf
    return default_cat


def fetch_json(url, timeout=18):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def load_existing_ids():
    existing = {}
    for mp in VAULT_ROOT.rglob("meta.json"):
        try:
            rec = json.loads(mp.read_text(encoding="utf-8"))
            if rec.get("id") and rec.get("downloaded_file") and (mp.parent / rec["downloaded_file"]).exists():
                existing[rec["id"]] = rec
        except Exception:
            pass
    return existing


def discover_blenderkit(existing_ids):
    seen_ids = set(existing_ids.keys())
    cat_counts = {}
    for rec in existing_ids.values():
        cf = rec.get("category_folder")
        if cf:
            cat_counts[cf] = cat_counts.get(cf, 0) + 1

    plan = []

    def add_result(r, cat_folder, min_faces):
        aid = r.get("id")
        if not aid or aid in seen_ids or r.get("assetType") != "model" or not r.get("isFree"):
            return False
        name = (r.get("name") or "").strip()
        nl = name.lower()
        if any(j in nl for j in JUNK_WORDS):
            return False
        dp = r.get("dictParameters") or {}
        faces = int(dp.get("faceCount") or 0)
        if faces < min_faces:
            return False
        files = {f["fileType"]: f["downloadUrl"] for f in r.get("files", [])}
        if "gltf" not in files and "blend" not in files:
            return False
        seen_ids.add(aid)
        brand = detect_brand(r)
        dims = [
            round(float(dp.get("dimensionX") or 0), 2),
            round(float(dp.get("dimensionY") or 0), 2),
            round(float(dp.get("dimensionZ") or 0), 2),
        ]
        # Skip absurd multi-building scenes (> 10m)
        if max(dims) > 10.0:
            return False
        plan.append({
            "id": aid,
            "category_folder": cat_folder,
            "category_zh": CAT_ZH_MAP.get(cat_folder, "其他"),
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
        cat_counts[cat_folder] = cat_counts.get(cat_folder, 0) + 1
        return True

    # 1. Dedicated Famous Luxury Brand Hunt FIRST (up to 15 top free models per famous brand!)
    print("=== PHASE 1: LUXURY BRAND HUNT (45 real design brands) ===", flush=True)
    for brand_q in LUXURY_BRAND_HUNTS:
        q = f"{brand_q} category_subtree:interior is_free:true order:_score"
        url = f"https://www.blenderkit.com/api/v1/search/?query={urllib.parse.quote(q)}&page_size=25"
        try:
            data = fetch_json(url)
        except Exception:
            continue
        got = 0
        for r in data.get("results", []):
            if got >= 15:
                break
            cf = classify_category(r.get("name", ""), r.get("tags"))
            if add_result(r, cf, 1200):
                got += 1
        if got:
            print(f"  Brand [{brand_q:20s}]: +{got} new models", flush=True)

    # 2. Multi-page Category Deep Harvest across all 12 categories!
    print("\n=== PHASE 2: 12-CATEGORY MULTI-PAGE DEEP HARVEST ===", flush=True)
    for cf, cz, qs, target_total, min_faces, max_pages in CATEGORIES:
        for q in qs:
            if cat_counts.get(cf, 0) >= target_total:
                break
            for page in range(1, max_pages + 1):
                if cat_counts.get(cf, 0) >= target_total:
                    break
                url = f"https://www.blenderkit.com/api/v1/search/?query={urllib.parse.quote(q)}&page_size=50&page={page}"
                try:
                    data = fetch_json(url)
                except Exception as e:
                    print(f"  WARN {cf} p{page}: {e}", flush=True)
                    break
                results = data.get("results", [])
                if not results:
                    break
                for r in results:
                    if cat_counts.get(cf, 0) >= target_total:
                        break
                    add_result(r, cf, min_faces)
        print(f"  {cf:28s}: planned total = {cat_counts.get(cf, 0)}", flush=True)

    print(f"\nNEW BLENDERKIT MODELS TO DOWNLOAD: {len(plan)} (on top of {len(existing_ids)} existing!)", flush=True)
    return plan


def download_bk_asset(item):
    adir = VAULT_ROOT / item["category_folder"] / item["brand_folder"] / item["slug"]
    adir.mkdir(parents=True, exist_ok=True)
    meta_path = adir / "meta.json"
    thumb_path = adir / "preview.jpg"

    if meta_path.exists():
        try:
            old = json.loads(meta_path.read_text(encoding="utf-8"))
            if old.get("downloaded_file") and (adir / old["downloaded_file"]).exists():
                return old
        except Exception:
            pass

    if item["thumb_url"] and not thumb_path.exists():
        try:
            req = urllib.request.Request(item["thumb_url"], headers={"User-Agent": "Mozilla/5.0"})
            thumb_path.write_bytes(urllib.request.urlopen(req, timeout=20).read())
        except Exception:
            pass

    dl_file = None
    size_kb = 0
    for url_key, ext in [("gltf_url", ".glb"), ("blend_url", ".blend")]:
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


def harvest_polyhaven_models(existing_ids):
    """Harvest ALL Poly Haven CC0 interior/furniture/plant/decor/lighting 2K GLTF models into the same Category x Brand vault!"""
    print("\n=== PHASE 3: POLY HAVEN CC0 STUDIO MODELS HARVEST ===", flush=True)
    try:
        all_models = fetch_json("https://api.polyhaven.com/assets?t=models", timeout=20)
    except Exception as e:
        print("WARN Poly Haven models API:", e, flush=True)
        return []

    WANTED_PH_CATS = {"furniture", "decor", "lighting", "appliances", "electronics", "food", "potted plant", "plants", "tableware", "clutter", "seating", "tables", "beds", "cabinets", "bathroom", "kitchen", "interior"}
    targets = []
    for mid, info in all_models.items():
        ph_id = f"ph_model_{mid}"
        if ph_id in existing_ids:
            continue
        cats = {c.lower() for c in (info.get("categories") or [])}
        tags = {t.lower() for t in (info.get("tags") or [])}
        if not (cats & WANTED_PH_CATS or tags & {"furniture", "interior", "decor", "lamp", "chair", "sofa", "table", "plant", "vase", "cabinet", "shelf", "bed", "kitchen", "bathroom"}):
            continue
        if any(w in mid.lower() for w in ("rock", "boulder", "barrel", "crate", "pallet", "dumpster", "trash", "fire_hydrant", "traffic", "barrier", "rubble", "log_", "stump")):
            continue
        cf = classify_category(info.get("name", mid), list(cats | tags))
        targets.append((mid, info, cf))

    print(f"Found {len(targets)} new Poly Haven CC0 interior/studio models!", flush=True)

    def dl_ph_model(t):
        mid, info, cf = t
        ph_id = f"ph_model_{mid}"
        adir = VAULT_ROOT / cf / "Poly_Haven_CC0" / slugify(mid, 44)
        adir.mkdir(parents=True, exist_ok=True)
        meta_path = adir / "meta.json"
        if meta_path.exists():
            try:
                return json.loads(meta_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        try:
            files = fetch_json(f"https://api.polyhaven.com/files/{mid}", timeout=20)
            gltf_node = files.get("gltf", {})
            res_key = "2k" if "2k" in gltf_node else ("1k" if "1k" in gltf_node else next(iter(gltf_node.keys()), None))
            if not res_key:
                return None
            ginfo = gltf_node[res_key]["gltf"]
            main_url = ginfo["url"]
            main_name = Path(urllib.parse.urlparse(main_url).path).name
            req = urllib.request.Request(main_url, headers={"User-Agent": "Mozilla/5.0"})
            (adir / main_name).write_bytes(urllib.request.urlopen(req, timeout=45).read())
            total_bytes = (adir / main_name).stat().st_size
            for rel_p, inc in (ginfo.get("include") or {}).items():
                out_p = adir / rel_p
                out_p.parent.mkdir(parents=True, exist_ok=True)
                req_i = urllib.request.Request(inc["url"], headers={"User-Agent": "Mozilla/5.0"})
                out_p.write_bytes(urllib.request.urlopen(req_i, timeout=45).read())
                total_bytes += out_p.stat().st_size
            # Thumbnail
            t_url = info.get("thumbnail_url") or f"https://cdn.polyhaven.com/asset_img/thumbs/{mid}.png?width=400"
            try:
                (adir / "preview.jpg").write_bytes(urllib.request.urlopen(urllib.request.Request(t_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())
            except Exception:
                pass
            rel_dir = adir.relative_to(VAULT_ROOT).as_posix()
            rec = {
                "id": ph_id,
                "category_folder": cf,
                "category_zh": CAT_ZH_MAP.get(cf, "軟裝與擺件"),
                "brand": "Poly Haven CC0",
                "brand_folder": "Poly_Haven_CC0",
                "name": info.get("name", mid),
                "slug": slugify(mid, 44),
                "dims_m": [0, 0, 0],
                "faces": int(info.get("polycount") or 10000),
                "score": 950.0,
                "style": "photogrammetry_cc0",
                "designer": "",
                "manufacturer": "Poly Haven",
                "tags": info.get("tags") or [],
                "source": "PolyHaven_CC0",
                "downloaded_file": main_name,
                "size_kb": total_bytes // 1024,
                "rel_model": f"./{rel_dir}/{main_name}",
                "rel_thumb": f"./{rel_dir}/preview.jpg",
            }
            meta_path.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
            return rec
        except Exception:
            return None

    done = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for i, rec in enumerate(ex.map(dl_ph_model, targets), 1):
            if rec:
                done.append(rec)
            if i % 25 == 0 or i == len(targets):
                print(f"  Poly Haven models progress: {len(done)}/{len(targets)}", flush=True)
    return done


def harvest_polyhaven_4k_textures():
    r"""Download curated 2K/4K architectural PBR materials (Wood, Marble/Stone, Fabric/Leather, Plaster, Tile, Metal)
    into C:\Users\user\APP\3D_Asset_Vault\13_Textures_4K材質庫\<SubCat>\<Name>\!"""
    print("\n=== PHASE 4: POLY HAVEN 4K ARCHITECTURAL PBR MATERIAL VAULT ===", flush=True)
    tex_root = VAULT_ROOT / "13_Textures_4K材質庫"
    tex_root.mkdir(parents=True, exist_ok=True)
    try:
        all_tex = fetch_json("https://api.polyhaven.com/assets?t=textures", timeout=20)
    except Exception as e:
        print("WARN Poly Haven textures API:", e, flush=True)
        return []

    SUBCAT_RULES = [
        ("01_Wood_木紋地板與實木",    {"wood", "wood floor", "planks", "parquet", "plywood", "veneer", "laminate"}),
        ("02_Stone_Marble_石材大理石", {"marble", "stone", "granite", "travertine", "terrazzo", "slate", "concrete", "rock"}),
        ("03_Fabric_Leather_布料皮革", {"fabric", "leather", "cloth", "carpet", "rug", "wool", "linen", "velvet", "denim"}),
        ("04_Plaster_Wall_塗料與牆面", {"plaster", "stucco", "paint", "wallpaper", "brick", "wall"}),
        ("05_Tile_磁磚與水磨石",      {"tile", "tiles", "ceramic", "porcelain", "mosaic"}),
        ("06_Metal_金屬與拉絲五金",    {"metal", "steel", "brass", "copper", "gold", "aluminum", "iron"}),
    ]
    PER_SUB_LIMIT = 24
    sub_counts = {s[0]: 0 for s in SUBCAT_RULES}
    # Sort by download count so we grab the highest-rated studio architectural materials!
    ranked = sorted(all_tex.items(), key=lambda kv: -(kv[1].get("download_count") or 0))
    picks = []
    for tid, info in ranked:
        if any(w in tid.lower() for w in ("mud", "dirt", "snow", "bark", "moss", "gravel", "asphalt", "rust", "rotten", "burned", "damaged", "cracked_asphalt", "cobble", "roof", "aerial", "cliff", "ground", "soil", "sand")):
            continue
        cats = {c.lower() for c in (info.get("categories") or [])}
        tags = {t.lower() for t in (info.get("tags") or [])}
        all_k = cats | tags | {tid.lower()}
        for sub_folder, kws in SUBCAT_RULES:
            if sub_counts[sub_folder] >= PER_SUB_LIMIT:
                continue
            if any(any(k in tok for tok in all_k) for k in kws):
                sub_counts[sub_folder] += 1
                picks.append((tid, info, sub_folder))
                break

    print(f"Downloading {len(picks)} studio architectural 2K/4K PBR texture sets across 6 material families...", flush=True)

    def dl_tex(t):
        tid, info, sub_folder = t
        tdir = tex_root / sub_folder / tid
        tdir.mkdir(parents=True, exist_ok=True)
        meta_p = tdir / "meta.json"
        if meta_p.exists():
            try:
                return json.loads(meta_p.read_text(encoding="utf-8"))
            except Exception:
                pass
        try:
            files = fetch_json(f"https://api.polyhaven.com/files/{tid}", timeout=20)
            total_bytes = 0
            got_maps = []
            # Grab 2K JPG/PNG diffuse, nor_gl, rough (crisp architectural quality, ~8-15MB per set instead of 150MB EXR!)
            for mkey in ("Diffuse", "nor_gl", "Rough", "arm", "Displacement"):
                mnode = files.get(mkey)
                if not mnode:
                    continue
                res = "2k" if "2k" in mnode else ("4k" if "4k" in mnode else next(iter(mnode.keys()), None))
                if not res:
                    continue
                fmt = "jpg" if "jpg" in mnode[res] else ("png" if "png" in mnode[res] else None)
                if not fmt:
                    continue
                u = mnode[res][fmt]["url"]
                fname = Path(urllib.parse.urlparse(u).path).name
                (tdir / fname).write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=45).read())
                total_bytes += (tdir / fname).stat().st_size
                got_maps.append(fname)
            if not got_maps:
                return None
            t_url = info.get("thumbnail_url") or f"https://cdn.polyhaven.com/asset_img/thumbs/{tid}.png?width=400"
            try:
                (tdir / "preview.jpg").write_bytes(urllib.request.urlopen(urllib.request.Request(t_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())
            except Exception:
                pass
            rel_dir = tdir.relative_to(VAULT_ROOT).as_posix()
            rec = {
                "id": f"ph_tex_{tid}",
                "category_folder": "13_Textures_4K材質庫",
                "category_zh": sub_folder.split("_")[-1],
                "brand": f"Poly Haven PBR・{sub_folder.split('_')[-1]}",
                "brand_folder": sub_folder,
                "name": info.get("name", tid),
                "slug": tid,
                "dims_m": [0, 0, 0],
                "faces": 0,
                "score": 999.0,
                "style": "PBR_2K_4K",
                "designer": "",
                "manufacturer": "Poly Haven",
                "tags": info.get("tags") or [],
                "source": "PolyHaven_PBR",
                "downloaded_file": got_maps[0],
                "maps": got_maps,
                "size_kb": total_bytes // 1024,
                "rel_model": f"./{rel_dir}/{got_maps[0]}",
                "rel_thumb": f"./{rel_dir}/preview.jpg",
            }
            meta_p.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
            return rec
        except Exception:
            return None

    done = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for i, rec in enumerate(ex.map(dl_tex, picks), 1):
            if rec:
                done.append(rec)
            if i % 25 == 0 or i == len(picks):
                print(f"  PBR textures progress: {len(done)}/{len(picks)}", flush=True)
    return done


def write_offline_browser():
    r"""Rebuild C:\Users\user\APP\3D_Asset_Vault\catalog.json + interactive 3D index.html from ALL assets on disk!"""
    import build_vault_browser
    build_vault_browser.build()
    records = build_vault_browser.load_all_records()
    total_gb = sum(x.get("size_kb", 0) for x in records) / 1048576.0
    brands = len({x.get("brand") for x in records})
    return len(records), total_gb, brands


def _legacy_write_offline_browser_unused():
    by_id = load_existing_ids()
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
  header{position:sticky;top:0;z-index:20;background:rgba(11,17,28,.94);backdrop-filter:blur(14px);border-bottom:1px solid rgba(251,191,36,.28);padding:14px 18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
  h1{margin:0;font-size:18px;color:#fde68a} .stats{font-size:12px;color:#94a3b8}
  .controls{display:flex;flex-wrap:wrap;gap:8px;padding:12px 18px;background:#101827;border-bottom:1px solid rgba(255,255,255,.08)}
  select,input{background:#1e293b;color:#f8fafc;border:1px solid rgba(255,255,255,.16);border-radius:10px;padding:8px 12px;font-size:13px}
  input{min-width:220px;flex:1}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(206px,1fr));gap:14px;padding:18px}
  .card{background:#131d2e;border:1px solid rgba(255,255,255,.1);border-radius:14px;overflow:hidden;display:flex;flex-direction:column;transition:.15s}
  .card:hover{border-color:rgba(251,191,36,.65);transform:translateY(-2px)}
  .card img{width:100%;aspect-ratio:4/3;object-fit:cover;background:#0f172a}
  .body{padding:10px 12px;display:flex;flex-direction:column;gap:4px;flex:1}
  .brand{display:inline-block;align-self:flex-start;font-size:11px;font-weight:700;padding:2px 8px;border-radius:99px;background:rgba(251,191,36,.18);color:#fde68a;border:1px solid rgba(251,191,36,.4)}
  .brand.unb{background:rgba(148,163,184,.16);color:#cbd5e1;border-color:rgba(148,163,184,.3)}
  .brand.ph{background:rgba(52,211,153,.18);color:#a7f3d0;border-color:rgba(52,211,153,.4)}
  .title{font-size:13px;font-weight:700;color:#f8fafc;line-height:1.3}
  .meta{font-size:11px;color:#94a3b8}
  .path{font-size:10px;color:#64748b;word-break:break-all;margin-top:auto;padding-top:6px;border-top:1px solid rgba(255,255,255,.06)}
</style>
</head>
<body>
<header>
  <div><h1>🏛️ 本地硬碟 3D 高品質資產＆材質總庫（分類 × 品牌）</h1><div class="stats" id="stats">載入中...</div></div>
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
  <input id="q" placeholder="搜尋關鍵字（例如 Poliform / Flos / IKEA / Kohler / marble / sofa / wood）..."/>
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
  else if(s==='size') list.sort((a,b)=>(b.size_kb||0)-(a.size_kb||0));
  else list.sort((a,b)=>(b.score||0)-(a.score||0));
  const totalGB = (list.reduce((acc,x)=>acc+(x.size_kb||0),0)/1048576).toFixed(2);
  stats.textContent = `顯示 ${list.length} / 總計 ${DATA.length} 件高品質資產・共 ${Object.keys(brandCounts).length} 個品牌分類・約 ${totalGB} GB`;
  grid.innerHTML = list.slice(0, 600).map(x => {
    const cls = x.brand.startsWith('Studio_Unbranded') ? 'unb' : x.brand.startsWith('Poly Haven') ? 'ph' : '';
    const sub = x.source === 'PolyHaven_PBR'
      ? `PBR 材質・${(x.maps||[]).length}張貼圖・${(x.size_kb/1024).toFixed(1)}MB`
      : `${x.category_zh}・${x.dims_m[0]?x.dims_m.join('×')+'m・':''}${Math.round((x.faces||0)/1000)}K面・${(x.size_kb/1024).toFixed(1)}MB`;
    return `<div class="card">
      <img src="${x.rel_thumb}" loading="lazy" alt="${x.name}"/>
      <div class="body">
        <span class="brand ${cls}">${x.brand}</span>
        <div class="title">${x.name}</div>
        <div class="meta">${sub}</div>
        <div class="path">${x.category_folder}/${x.brand_folder}/${x.slug}/${x.downloaded_file}</div>
      </div>
    </div>`;
  }).join('') + (list.length > 600 ? `<div style="grid-column:1/-1;text-align:center;color:#94a3b8;padding:16px;">已顯示前 600 筆（共 ${list.length} 筆），請用上方「分類 / 品牌 / 搜尋」進一步篩選</div>` : '');
}
[catSel,brandSel,sortSel].forEach(el=>el.addEventListener('change',render));
qEl.addEventListener('input',render);
render();
</script>
</body>
</html>"""
    html = html.replace("__CATALOG_JSON__", json.dumps(records, ensure_ascii=False))
    (VAULT_ROOT / "index.html").write_text(html, encoding="utf-8")
    total_gb = sum(x.get("size_kb", 0) for x in records) / 1048576.0
    brands = len({x.get("brand") for x in records})
    print(f"BROWSER_UPDATED: {len(records)} total assets ({total_gb:.2f} GB) across {brands} brands -> {VAULT_ROOT / 'index.html'}", flush=True)
    return len(records), total_gb, brands


def main():
    t0 = time.time()
    existing = load_existing_ids()
    print(f"Starting Wave 2 Mega-Harvest with {len(existing)} existing vaulted assets...", flush=True)

    # Phase 1 + 2: BlenderKit Luxury Brand Hunt + 12-Category Multi-Page Deep Harvest
    bk_plan = discover_blenderkit(existing)
    ok_bk = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(download_bk_asset, it) for it in bk_plan]
        for f in concurrent.futures.as_completed(futs):
            try:
                rec = f.result()
                if rec:
                    ok_bk += 1
                    if ok_bk % 50 == 0 or ok_bk == len(bk_plan):
                        print(f"BK_PROGRESS: +{ok_bk}/{len(bk_plan)} new BlenderKit models ({time.time()-t0:.0f}s)...", flush=True)
                    if ok_bk % 150 == 0:
                        write_offline_browser()
            except Exception:
                pass

    # Phase 3: Poly Haven CC0 Interior/Studio Models
    existing = load_existing_ids()
    harvest_polyhaven_models(existing)
    write_offline_browser()

    # Phase 4: Poly Haven 2K/4K Architectural PBR Material Library
    harvest_polyhaven_4k_textures()
    total_n, total_gb, total_brands = write_offline_browser()

    print(f"\nMEGA-HARVEST COMPLETE in {time.time()-t0:.0f}s: {total_n} total assets ({total_gb:.2f} GB, {total_brands} brands)!", flush=True)


if __name__ == "__main__":
    main()
