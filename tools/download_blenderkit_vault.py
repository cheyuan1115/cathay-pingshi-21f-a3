"""Download our 25 hand-curated, highest-quality free BlenderKit designer furniture models
into neatly categorized local hard-drive vaults:
  - tools/blenderkit_vault/<slot>/<key>.blend  (Lossless native Cycles master)
  - assets/furniture_library/<slot>/<key>.jpg  (Thumbnail preview)
  - tools/blenderkit_vault/selection.json      (Curated metadata for packing)
"""
import concurrent.futures
import json
import urllib.request
import uuid
from pathlib import Path

REPO = Path(r"C:\Users\user\APP\cathay-pingshi-21f-a3")
VAULT = REPO / "tools" / "blenderkit_vault"
LIB = REPO / "assets" / "furniture_library"
SCRATCH = Path(r"C:\Users\user\.gemini\antigravity-cli\brain\98d0da51-3fc8-41bf-bb67-6affa9293658\scratch\bk_curate")

cat1 = json.loads((SCRATCH / "vetted_catalog.json").read_text(encoding="utf-8"))
cat2 = json.loads((SCRATCH / "vetted_catalog_2.json").read_text(encoding="utf-8"))

# (slot, key, zh_label, source_catalog, source_slot, source_idx)
CURATED = [
    # --- 1. SOFAS (+6 magazine-grade luxury sofas) ---
    ("sofa", "bk_velvet_leather", "精選庫・焦糖真皮米絨沙發(附蓋毯)", cat2, "sofa_more", 0),
    ("sofa", "bk_teddy_l",        "精選庫・奶油泰迪 L 型大沙發",      cat2, "sofa_more", 2),
    ("sofa", "bk_black_leather",  "精選庫・義式極黑真皮貴妃沙發",     cat2, "sofa_more", 7),
    ("sofa", "bk_taipei",         "精選庫・Taipei 奶油實木沙發",      cat2, "sofa_more", 8),
    ("sofa", "bk_boucle_modular", "精選庫・燕麥粗織方格模組沙發",     cat2, "sofa_more", 11),
    ("sofa", "bk_unwind_cream",   "精選庫・RH 亞麻垂墜奶油沙發",      cat1, "sofa",      0),
    # --- 2. MASTER BEDS (+4 architectural King beds) ---
    ("masterbed", "bk_ultima_king",    "精選庫・燕麥亞麻翼背大床",    cat2, "bed", 0),
    ("masterbed", "bk_floss_bed",      "精選庫・義式圓弧低床台大床",  cat2, "bed", 1),
    ("masterbed", "bk_modern_king",    "精選庫・褶皺灰亞麻抽屜大床",  cat2, "bed", 2),
    ("masterbed", "bk_gray_boxspring", "精選庫・飯店炭灰布藝大床",    cat2, "bed", 3),
    # --- 3. COFFEE TABLES (+4 designer coffee tables) ---
    ("table", "bk_scandi_oak",  "精選庫・北歐雙層白橡橢圓几",    cat2, "table", 5),
    ("table", "bk_glass_wood",  "精選庫・胡桃實木燻黑玻璃圓几",  cat2, "table", 6),
    ("table", "bk_stone_glass", "精選庫・枯山水鵝卵石玻璃茶几",  cat2, "table", 7),
    ("table", "bk_bent_walnut", "精選庫・曲木建築感矮几",        cat2, "table", 8),
    # --- 4. LOUNGE CHAIRS (+4 luxury accent chairs) ---
    ("lounge", "bk_velvet_throw",  "精選庫・真皮米絨蓋毯單椅",          cat1, "lounge", 1),
    ("lounge", "bk_cloud_ribbed",  "精選庫・雲朵褶皺奶油單椅",          cat1, "lounge", 2),
    ("lounge", "bk_bilbao_orange", "精選庫・焦糖橘圓弧旋轉單椅",        cat1, "lounge", 9),
    ("lounge", "bk_grantorino",    "精選庫・Poltrona Frau 鞍革單椅",    cat1, "chair",  10),
    # --- 5. DESKS (+2 sculpted solid-wood desks) ---
    ("desk", "bk_organic_walnut", "精選庫・手工雕塑胡桃木書桌", cat2, "desk", 4),
    ("desk", "bk_oak_desk",       "精選庫・煙燻橡木極簡書桌",   cat2, "desk", 2),
    # --- 6. STUDY CHAIRS (+2 iconic executive chairs) ---
    ("chair", "bk_eames_alu",     "精選庫・Eames 鍍鉻黑皮主管椅", cat2, "chair_off", 7),
    ("chair", "bk_taupe_leather", "精選庫・灰褐雕塑真皮旋轉椅",   cat2, "chair_off", 8),
    # --- 7. PULLOUT STOOLS (+2 boutique stools) ---
    ("stool", "bk_boucle_black", "精選庫・炭黑實木羊羔絨圓凳", cat2, "stool", 0),
    ("stool", "bk_burl_velvet",  "精選庫・樹瘤木絲絨精品矮凳", cat2, "stool", 1),
    # --- 8. 21F BALCONY (+1 complete resort teak lounge set) ---
    ("balcony", "bk_teak_lounge", "精選庫・度假風柚木沙發茶几組", cat1, "balcony", 0),
]


def download_one(item):
    slot, key, zh_label, cat, src_slot, idx = item
    meta = cat[src_slot][idx]
    vdir = VAULT / slot
    ldir = LIB / slot
    vdir.mkdir(parents=True, exist_ok=True)
    ldir.mkdir(parents=True, exist_ok=True)

    blend_out = vdir / f"{key}.blend"
    thumb_out = ldir / f"{key}.jpg"

    # 1. Thumbnail
    if not thumb_out.exists() and meta.get("thumb"):
        req = urllib.request.Request(meta["thumb"], headers={"User-Agent": "Mozilla/5.0"})
        thumb_out.write_bytes(urllib.request.urlopen(req, timeout=20).read())

    # 2. Native .blend via official BlenderKit free API
    if not blend_out.exists():
        dl_api = meta["blend_url"] + "?scene_uuid=" + str(uuid.uuid4())
        req = urllib.request.Request(dl_api, headers={"User-Agent": "Mozilla/5.0"})
        dl_info = json.loads(urllib.request.urlopen(req, timeout=20).read())
        fp = dl_info.get("filePath")
        assert fp, f"No filePath for {key}: {dl_info}"
        req2 = urllib.request.Request(fp, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req2, timeout=90) as r:
            blend_out.write_bytes(r.read())

    kb = blend_out.stat().st_size // 1024
    print(f"OK [{slot:9s}] {key:20s} ({kb:6d} KB) | {meta['name']}", flush=True)
    return {
        "slot": slot,
        "key": key,
        "label": zh_label,
        "orig_name": meta["name"],
        "orig_dims": meta["dims"],
        "orig_faces": meta["faces"],
        "blend": str(blend_out),
        "thumb_rel": f"./assets/furniture_library/{slot}/{key}.jpg",
        "glb_rel": f"./assets/furniture_library/{slot}/{key}.glb",
    }


def main():
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(download_one, it) for it in CURATED]
        for f in futs:
            results.append(f.result())
    VAULT.mkdir(parents=True, exist_ok=True)
    (VAULT / "selection.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nALL {len(results)} CURATED BLENDERKIT MODELS DOWNLOADED TO LOCAL VAULT!", flush=True)


if __name__ == "__main__":
    main()
