"""Build & save the curated '🌟 高級北歐風・客餐廳＋廚房' Studio Layout preset into 3D_Asset_Vault/studio_layouts.json."""
import json
from datetime import datetime
from pathlib import Path

VAULT_DIR = Path(r"C:\Users\user\APP\3D_Asset_Vault")
REPO_DIR = Path(r"C:\Users\user\APP\cathay-pingshi-21f-a3")
CATALOG = {x["id"]: x for x in json.loads((VAULT_DIR / "catalog.json").read_text(encoding="utf-8"))}
CURATED_M = json.loads((REPO_DIR / "assets" / "furniture_library" / "manifest.json").read_text(encoding="utf-8"))
LAYOUTS_PATH = VAULT_DIR / "studio_layouts.json"

PRESET_NAME = "🌟 高級北歐風・客餐廳＋廚房"


def curated_meta(slot, key, subcat_zh):
    for it in CURATED_M["categories"][slot]:
        if it["key"] == key:
            slot_to_cat = {
                "sofa": "01_Sofa_沙發",
                "masterbed": "02_Bed_床組",
                "table": "04_Table_茶几與餐桌",
                "lounge": "03_Chair_單椅與餐椅",
                "desk": "05_Desk_書桌與工作站",
                "chair": "03_Chair_單椅與餐椅",
                "balcony": "12_Outdoor_戶外與陽台",
            }
            return {
                "id": f"curated_{slot}_{key}",
                "category_folder": slot_to_cat[slot],
                "category_zh": subcat_zh,
                "subcategory_zh": subcat_zh,
                "brand": "⭐ 4070精雕認證（無破圖）",
                "name": it["label"].replace("精選庫・", ""),
                "score": 9999,
                "size_kb": it.get("glb_kb", 4000),
                "downloaded_file": f"{key}.glb",
                "abs_model_url": it["glb"],
                "abs_thumb_url": it["thumb"],
                "curated_slot": slot,
                "curated_key": key,
                "preAligned": True,
                "tags": ["verified", slot],
            }
    raise KeyError(f"Curated item not found: {slot}/{key}")


def vault_meta(item_id):
    x = CATALOG[item_id]
    return {
        "id": x["id"],
        "category_folder": x.get("category_folder", ""),
        "category_zh": x.get("category_zh", ""),
        "subcategory_zh": x.get("subcategory_zh", ""),
        "brand": x.get("brand", ""),
        "name": x.get("name", ""),
        "score": x.get("score", 0),
        "size_kb": x.get("size_kb", 0),
        "downloaded_file": x.get("downloaded_file", ""),
        "rel_model": x.get("rel_model", ""),
        "rel_thumb": x.get("rel_thumb", ""),
        "tags": (x.get("tags") or [])[:5],
    }


def main():
    items = [
        # === 1. 客廳 LIVING ROOM (Warm Caramel Walnut + Oatmeal Velvet + White Oak + Greenery) ===
        {
            "uid": "nordic_sofa",
            "id": "curated_sofa_bk_taipei",
            "slot": "sofa",
            "pos": [3.22, 0.034, 9.90],
            "rotY": 0.0,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": curated_meta("sofa", "bk_taipei", "客廳沙發"),
        },
        {
            "uid": "nordic_coffee_table",
            "id": "curated_table_bk_scandi_oak",
            "slot": "table",
            "pos": [1.94, 0.034, 9.78],
            "rotY": 0.0,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": curated_meta("table", "bk_scandi_oak", "客廳茶几"),
        },
        {
            "uid": "nordic_lounge_chair",
            "id": "curated_lounge_bk_cloud_ribbed",
            "slot": "lounge",
            "pos": [1.36, 0.034, 8.28],
            "rotY": 0.72,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": curated_meta("lounge", "bk_cloud_ribbed", "客廳單椅"),
        },
        {
            "uid": "nordic_table_vases",
            "id": "744c3e8d-03a0-4978-949c-1291146cf95e",
            "slot": None,
            "pos": [1.94, 0.434, 9.72],
            "rotY": 0.35,
            "baseScale": 0.78,
            "userScale": 1.0,
            "meta": vault_meta("744c3e8d-03a0-4978-949c-1291146cf95e"),
        },
        {
            "uid": "nordic_living_monstera",
            "id": "a085a84e-7ea1-44fd-ad6b-8a9b9846e570",
            "slot": None,
            "pos": [0.78, 0.034, 11.42],
            "rotY": 0.45,
            "baseScale": 1.05,
            "userScale": 1.0,
            "meta": vault_meta("a085a84e-7ea1-44fd-ad6b-8a9b9846e570"),
        },

        # === 2. 餐廳 DINING ROOM (Audo Copenhagen Stone & Walnut Round Table + 4 Rattan Chairs + Tom Dixon Pendant) ===
        {
            "uid": "nordic_dining_set",
            "id": "e948b16a-75dd-4d70-998f-9ac464fcd120",
            "slot": None,
            "pos": [1.88, 0.034, 5.15],
            "rotY": 0.40,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": vault_meta("e948b16a-75dd-4d70-998f-9ac464fcd120"),
        },
        {
            "uid": "nordic_dining_pendant",
            "id": "b4ec6869-e7d3-490a-9472-926dba446f1d",
            "slot": None,
            "pos": [1.88, 2.08, 5.15],
            "rotY": 0.0,
            "baseScale": 1.40,
            "userScale": 1.0,
            "meta": vault_meta("b4ec6869-e7d3-490a-9472-926dba446f1d"),
        },
        {
            "uid": "nordic_dining_cotton_vase",
            "id": "62d4c92d-d203-4c85-874f-85b7cfc6f178",
            "slot": None,
            "pos": [1.88, 0.79, 5.15],
            "rotY": 0.2,
            "baseScale": 0.85,
            "userScale": 1.0,
            "meta": vault_meta("62d4c92d-d203-4c85-874f-85b7cfc6f178"),
        },

        # === 3. 輕食咖啡吧檯 WET BAR COUNTERTOP (Y = 0.902, Z = 4.85..6.35) ===
        {
            "uid": "nordic_bar_delonghi",
            "id": "c0c8afa0-1a7a-47e0-be0b-fb7a1dbc3bc6",
            "slot": None,
            "pos": [4.08, 0.902, 5.15],
            "rotY": -1.5708,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": vault_meta("c0c8afa0-1a7a-47e0-be0b-fb7a1dbc3bc6"),
        },
        {
            "uid": "nordic_bar_fellow",
            "id": "20488b7b-5294-466f-8538-32721cfa8b54",
            "slot": None,
            "pos": [3.98, 0.902, 5.66],
            "rotY": -1.5708,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": vault_meta("20488b7b-5294-466f-8538-32721cfa8b54"),
        },

        # === 4. 廚房 LEICHT COUNTERTOP (Y = 0.902, Z = 0.96, clear of sink 3.58..4.26 & stove 4.92..5.68) ===
        {
            "uid": "nordic_kitchen_smeg_coffee",
            "id": "c3a975f0-ea67-48e6-b6fd-1836e3f3d5b1",
            "slot": None,
            "pos": [4.50, 0.902, 0.96],
            "rotY": 0.0,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": vault_meta("c3a975f0-ea67-48e6-b6fd-1836e3f3d5b1"),
        },
        {
            "uid": "nordic_kitchen_smeg_blender",
            "id": "485b7bb2-c588-407f-a6e7-0891014bf6c4",
            "slot": None,
            "pos": [3.32, 0.902, 0.96],
            "rotY": 0.25,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": vault_meta("485b7bb2-c588-407f-a6e7-0891014bf6c4"),
        },
        {
            "uid": "nordic_kitchen_board",
            "id": "ph_model_wooden_cutting_board",
            "slot": None,
            "pos": [4.80, 0.902, 1.08],
            "rotY": 0.20,
            "baseScale": 0.90,
            "userScale": 1.0,
            "meta": vault_meta("ph_model_wooden_cutting_board"),
        },
        {
            "uid": "nordic_kitchen_jars",
            "id": "5cae5d5e-89e7-45d0-ba06-a0c5e97f47cf",
            "slot": None,
            "pos": [5.92, 0.902, 0.96],
            "rotY": 0.0,
            "baseScale": 1.0,
            "userScale": 1.0,
            "meta": vault_meta("5cae5d5e-89e7-45d0-ba06-a0c5e97f47cf"),
        },
    ]

    existing = {}
    if LAYOUTS_PATH.exists():
        try:
            raw = json.loads(LAYOUTS_PATH.read_text(encoding="utf-8"))
            existing = raw.get("layouts", {}) if isinstance(raw, dict) and "layouts" in raw else {}
        except Exception:
            existing = {}

    existing[PRESET_NAME] = {
        "style": "italian",
        "hiddenSlots": ["sofa", "table", "lounge"],
        "savedAt": datetime.now().strftime("%m/%d %H:%M"),
        "items": items,
    }
    LAYOUTS_PATH.write_text(json.dumps({"layouts": existing}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SAVED_PRESET: {PRESET_NAME} ({len(items)} curated Nordic items) -> {LAYOUTS_PATH}", flush=True)


if __name__ == "__main__":
    main()
