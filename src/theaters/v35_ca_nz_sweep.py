"""CHTHONOS v3.5 ("Operation Four New Nations") — Canada & New Zealand Bare-Earth LiDAR Sweep.

Unlocks TWO brand-new global open-government bare-earth LiDAR theaters using
locked ``data/validation/frozen_gates.json`` strict Tier-1 Ironclad pre-filter:
    raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5,
    radial_or_ortho_score >= 0.51, osm_modern_kill == False, UNCHARTED_CANDIDATE.

Theaters:
  - Theater 16: CANADA_HRDEM_1M (CHT-CA-001..)
      14 fresh 1.0 m tiles (half_size_m=300, target_res_m=1.0, slope <= 6.5°)
      Southern Ontario, Ottawa Valley, St. Lawrence, Maritimes (cap top 8 Tier-1).
  - Theater 17: NZ_LINZ_DEM_1M (CHT-NZ-001..)
      14 fresh 1.0 m tiles (half_size_m=300, target_res_m=1.0, slope <= 11.0°)
      North Island: Northland, Waikato, Bay of Plenty, Hawke's Bay, Taranaki (cap top 8 Tier-1).

Strict ownership:
  - src/theaters/v35_ca_nz_sweep.py
  - data/processed/v35_ca_nz_*
  - data/processed/v35_ca_nz_triage_sheets/*
  - data/processed/v35_ca_nz_verdicts.json
  - data/processed/patches/CHT-{CA,NZ}-*.npz
  - docs/plates/CHT-{CA,NZ}-*.jpg
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.warp import reproject
from rasterio.windows import from_bounds as window_from_bounds

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    CACHE_DIR,
    GDAL_COG_ENV,
    _get_session,
    _get_transformer,
    _load_cache,
    _make_meta,
    _mask_nodata_float32,
    _save_cache,
    fetch_sentinel2_cropmark,
)
from src.core.connectors_v34 import fetch_ca_hrdem_dtm
from src.core.detectors import (
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
)
from src.core.lidar_viz import compute_slrm
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters.global_sweep import _clean_registry_block
from src.theaters.v21_deep_eu_sweep import (
    _compute_canopy_metrics,
    _crop_s2_patch,
    _extract_lidar_patch,
    _fetch_candidate_optical,
    _passes_v21_gate,
    _priority_rank,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "patches"
PLATES_DIR = PROJECT_ROOT / "docs" / "plates"
RUNS_DIR = DATA_DIR / "v35_ca_nz_runs"
TRIAGE_DIR = DATA_DIR / "v35_ca_nz_triage_sheets"
OUT_CANDS_JSON = DATA_DIR / "v35_ca_nz_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v35_ca_nz_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v35_ca_nz_stats.json"

WAVE_TAG = "v3.5_four_new_nations_ca_nz"
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51

ALL_THEATERS = ("CANADA_HRDEM_1M", "NZ_LINZ_DEM_1M")

THEATER_PREFIX = {
    "CANADA_HRDEM_1M": "CHT-CA",
    "NZ_LINZ_DEM_1M": "CHT-NZ",
}

THEATER_CAP = {
    "CANADA_HRDEM_1M": 8,
    "NZ_LINZ_DEM_1M": 8,
}

THEATER_TARGET_TILES = {
    "CANADA_HRDEM_1M": 14,
    "NZ_LINZ_DEM_1M": 14,
}

THEATER_LIDAR_SOURCE = {
    "CANADA_HRDEM_1M": "NRCan_HRDEM_1m_DTM_COG",
    "NZ_LINZ_DEM_1M": "LINZ_NZ_Elevation_1m_DEM_COG",
}

# Verified North Island LINZ regional 1m DEM collections (EPSG:2193, NZVD2016)
NZ_NI_COLLECTIONS = [
    ("northland_2018-2020", "https://nz-elevation.s3-ap-southeast-2.amazonaws.com/northland/northland_2018-2020/dem_1m/2193/collection.json"),
    ("waikato_2021", "https://nz-elevation.s3-ap-southeast-2.amazonaws.com/waikato/waikato_2021/dem_1m/2193/collection.json"),
    ("bay-of-plenty_2019-2022", "https://nz-elevation.s3-ap-southeast-2.amazonaws.com/bay-of-plenty/bay-of-plenty_2019-2022/dem_1m/2193/collection.json"),
    ("hawkes-bay_2020-2021", "https://nz-elevation.s3-ap-southeast-2.amazonaws.com/hawkes-bay/hawkes-bay_2020-2021/dem_1m/2193/collection.json"),
    ("taranaki_2021", "https://nz-elevation.s3-ap-southeast-2.amazonaws.com/taranaki/taranaki_2021/dem_1m/2193/collection.json"),
    ("new-zealand_national", "https://nz-elevation.s3-ap-southeast-2.amazonaws.com/new-zealand/new-zealand/dem_1m/2193/collection.json"),
]
NZ_FAST_INDEX_CACHE = CACHE_DIR / "nz_ni_fast_items_index.json"
_NZ_FAST_LOCK = threading.Lock()
_NZ_FAST_MEM: Optional[List[Dict[str, Any]]] = None


def _log(msg: str) -> None:
    print(msg, flush=True)


def _save_patch_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


# ---------------------------------------------------------------------------
# Fast Cached NZ LINZ North Island Item Index (Parallel Bbox Discovery)
# ---------------------------------------------------------------------------

def _load_nz_fast_index(target_points: List[Tuple[float, float]]) -> List[Dict[str, Any]]:
    """Build or load a cached item bbox index covering NZ North Island target zones."""
    global _NZ_FAST_MEM
    if _NZ_FAST_MEM is not None:
        return _NZ_FAST_MEM
    with _NZ_FAST_LOCK:
        if _NZ_FAST_MEM is not None:
            return _NZ_FAST_MEM
        if NZ_FAST_INDEX_CACHE.exists():
            try:
                data = json.loads(NZ_FAST_INDEX_CACHE.read_text(encoding="utf-8"))
                if data:
                    _NZ_FAST_MEM = data
                    return data
            except Exception:
                pass

        _log("[NZ-IDX] Building fast parallel STAC item index for North Island LINZ 1m DEM...")
        t0 = time.time()
        sess = _get_session()
        item_urls: List[Tuple[str, str]] = []
        for cname, col_url in NZ_NI_COLLECTIONS:
            try:
                col = sess.get(col_url, timeout=20).json()
                col_dir = col_url.rsplit("/", 1)[0]
                for lnk in col.get("links", []):
                    if lnk.get("rel") == "item":
                        href = lnk["href"]
                        it_url = href if href.startswith("http") else f"{col_dir}/{href.lstrip('./')}"
                        item_urls.append((cname, it_url))
            except Exception as exc:
                _log(f"  [NZ-IDX WARN] {cname}: {exc}")

        def _fetch_item_meta(pair: Tuple[str, str]) -> Optional[Dict[str, Any]]:
            cname, it_url = pair
            try:
                it = sess.get(it_url, timeout=12).json()
                b = it.get("bbox", [])
                if len(b) != 4:
                    return None
                # Keep only items within 0.08 deg of any target point to stay compact
                keep = False
                for tlat, tlon in target_points:
                    if b[0] - 0.02 <= tlon <= b[2] + 0.02 and b[1] - 0.02 <= tlat <= b[3] + 0.02:
                        keep = True
                        break
                if not keep:
                    return None
                asset = it.get("assets", {}).get("data") or it.get("assets", {}).get("visual") or next(iter(it.get("assets", {}).values()), None)
                if not asset or not asset.get("href"):
                    return None
                cog_href = asset["href"]
                if cog_href.startswith("./"):
                    cog_href = f"{it_url.rsplit('/', 1)[0]}/{cog_href[2:]}"
                return {
                    "id": it.get("id", cog_href.rsplit("/", 1)[-1]),
                    "collection": cname,
                    "bbox": b,
                    "href": cog_href,
                }
            except Exception:
                return None

        entries: List[Dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=20) as ex:
            for res in ex.map(_fetch_item_meta, item_urls):
                if res is not None:
                    entries.append(res)

        NZ_FAST_INDEX_CACHE.parent.mkdir(parents=True, exist_ok=True)
        NZ_FAST_INDEX_CACHE.write_text(json.dumps(entries), encoding="utf-8")
        _log(f"[NZ-IDX] Indexed {len(entries)} matching North Island COGs from {len(item_urls)} items in {time.time()-t0:.1f}s")
        _NZ_FAST_MEM = entries
        return entries


def fetch_nz_linz_dtm_fast(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    target_res_m: float = 1.0,
    target_points: Optional[List[Tuple[float, float]]] = None,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fast COG-window read of NZ LINZ 1.0 m bare-earth DEM (EPSG:2193, NZVD2016)."""
    params_key = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "target_res_m": float(target_res_m),
        "collection_url": "ni_fast_v35",
    }
    if use_cache:
        cached = _load_cache("nz_linz_dtm", params_key)
        if cached is not None:
            return cached

    idx = _load_nz_fast_index(target_points or [(lat, lon)])
    # Prefer regional surveys before national mosaic
    hits = [
        e for e in idx
        if e["bbox"][0] <= lon + 0.008 and e["bbox"][2] >= lon - 0.008
        and e["bbox"][1] <= lat + 0.008 and e["bbox"][3] >= lat - 0.008
    ]
    hits.sort(key=lambda e: 1 if e["collection"] == "new-zealand_national" else 0)
    if not hits:
        raise RuntimeError(f"No LINZ 1m DEM COG covers ({lat}, {lon})")

    dst_crs_str = "EPSG:2193"
    tr = _get_transformer("EPSG:4326", dst_crs_str)
    cx, cy = tr.transform(float(lon), float(lat))
    min_x, max_x = cx - half_size_m, cx + half_size_m
    min_y, max_y = cy - half_size_m, cy + half_size_m
    out_w = max(16, int(round((2.0 * half_size_m) / target_res_m)))
    out_h = max(16, int(round((2.0 * half_size_m) / target_res_m)))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, out_w, out_h)
    dst_arr = np.full((out_h, out_w), np.nan, dtype=np.float32)
    used_items: List[str] = []

    with rasterio.Env(**GDAL_COG_ENV):
        for e in hits:
            cog_href = e["href"]
            try:
                with rasterio.open(cog_href) as ds:
                    win = window_from_bounds(min_x, min_y, max_x, max_y, ds.transform)
                    win = win.round_offsets().round_lengths()
                    full_win = rasterio.windows.Window(0, 0, ds.width, ds.height)
                    try:
                        win = win.intersection(full_win)
                    except Exception:
                        continue
                    if win.width < 2 or win.height < 2:
                        continue
                    raw = ds.read(1, window=win)
                    src_arr = _mask_nodata_float32(raw, ds.nodata)
                    src_tf = ds.window_transform(win)
                    tmp = np.full((out_h, out_w), np.nan, dtype=np.float32)
                    reproject(
                        source=src_arr,
                        destination=tmp,
                        src_transform=src_tf,
                        src_crs=ds.crs,
                        src_nodata=np.nan,
                        dst_transform=dst_tf,
                        dst_crs=dst_crs_str,
                        dst_nodata=np.nan,
                        resampling=Resampling.bilinear,
                    )
                    mask = np.isnan(dst_arr) & np.isfinite(tmp)
                    if mask.any():
                        dst_arr[mask] = tmp[mask]
                        used_items.append(f"{e['collection']}:{e['id']}")
                if float(np.isfinite(dst_arr).mean()) > 0.99:
                    break
            except Exception:
                continue

    if int(np.isfinite(dst_arr).sum()) == 0:
        raise RuntimeError(f"LINZ 1m DEM COGs returned all-nodata at ({lat}, {lon})")

    meta = _make_meta(
        crs_str=dst_crs_str,
        transform=dst_tf,
        shape=dst_arr.shape,
        pixel_size_m=float(target_res_m),
        source="LINZ_NZ_Elevation_1m_DEM_COG",
        center_lat=lat,
        center_lon=lon,
        extra={
            "theater": "NZ_LINZ_DEM_1M",
            "country": "New Zealand",
            "vertical_datum": "NZVD2016",
            "stac_items": used_items,
            "license": "CC-BY-4.0 (Toitū Te Whenua LINZ)",
        },
    )
    if use_cache:
        _save_cache("nz_linz_dtm", params_key, dst_arr, meta)
    return dst_arr, meta


# ---------------------------------------------------------------------------
# 1. CANADA_HRDEM_1M Pool (14 fresh 1.0 m tiles, slope <= 6.5°, cap 8 Tier-1)
# ---------------------------------------------------------------------------

def build_ca_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: 4 corridors interleaved (wooded river terraces, non-urban)
        ("V35-CA01", "Ontario — Ottawa Valley (Clarence / Rockland Terrace)", "Ottawa River Wooded Terrace", 45.515, -75.285),
        ("V35-CA02", "Ontario — Trent Valley (Rice Lake South Shore Woods)", "Trent-Rice Lake Terrace", 44.185, -78.185),
        ("V35-CA03", "Quebec — St. Lawrence (Richelieu / Chambly Woods)", "St. Lawrence Lowland Terrace", 45.425, -73.265),
        ("V35-CA04", "New Brunswick — St. John River (Fredericton E. Terrace)", "Maritimes Fluvial Terrace", 45.925, -66.525),
        # Round 2
        ("V35-CA05", "Ontario — Ottawa Valley (Arnprior / Mississippi R.)", "Ottawa River Wooded Terrace", 45.415, -76.335),
        ("V35-CA06", "Ontario — Grand River (Ohsweken / Brantford Woods)", "Grand River Alluvial Terrace", 43.095, -80.245),
        ("V35-CA07", "Ontario — St. Lawrence (Cornwall / Charlottenburgh)", "St. Lawrence Lowland Terrace", 45.065, -74.665),
        ("V35-CA08", "Nova Scotia — Annapolis Valley (Wolfville/Kentville Woods)", "Maritimes Fluvial Terrace", 45.075, -64.485),
        # Round 3
        ("V35-CA09", "Ontario — Ottawa Valley (Petawawa / Pembroke Terrace)", "Ottawa River Wooded Terrace", 45.865, -77.185),
        ("V35-CA10", "Ontario — Thames Valley (Komoka / Delaware Woods)", "Thames River Terrace", 42.965, -81.415),
        ("V35-CA11", "Quebec — St. Lawrence (Deschambault / Portneuf Terrace)", "St. Lawrence Lowland Terrace", 46.665, -71.915),
        ("V35-CA12", "Nova Scotia — Shubenacadie Valley (Stewiacke Terrace)", "Maritimes Fluvial Terrace", 45.095, -63.415),
        # Round 4
        ("V35-CA13", "Ontario — Ganaraska Forest (Hope / Clarington Woods)", "Oak Ridges Moraine Forest", 44.085, -78.665),
        ("V35-CA14", "PEI — Hillsborough River (Pisquid / Mount Stewart Woods)", "Maritimes Fluvial Terrace", 46.305, -62.925),
        # Reserves (if any tile exceeds slope/MAD gate or lacks coverage)
        ("V35-CA15", "Ontario — Simcoe (Oro-Medonte / Bass Lake Woods)", "Huronia Glacial Terrace", 44.495, -79.565),
        ("V35-CA16", "Ontario — Saugeen Valley (Hanover / Walkerton Woods)", "Saugeen River Terrace", 44.155, -81.035),
        ("V35-CA17", "Ontario — Norfolk (Backus Woods / Walsingham Terrace)", "Lake Erie Sandplain Forest", 42.685, -80.385),
        ("V35-CA18", "Ontario — St. Clair (Chatham / Thames Lower Terrace)", "St. Clair Lowland Terrace", 42.425, -82.125),
        ("V35-CA19", "Ontario — Ottawa Valley (Vankleek Hill / Hawkesbury Woods)", "Ottawa River Wooded Terrace", 45.545, -74.685),
        ("V35-CA20", "Ontario — Trent Valley (Campbellford / Crowe R. Woods)", "Trent-Rice Lake Terrace", 44.335, -77.785),
        ("V35-CA21", "Quebec — St. Lawrence (Sorel / Contrecoeur Woods)", "St. Lawrence Lowland Terrace", 45.885, -73.225),
        ("V35-CA22", "Ontario — Ottawa Valley (Renfrew / Bonnechere Woods)", "Ottawa River Wooded Terrace", 45.485, -76.725),
        ("V35-CA23", "Ontario — Grand River (Cayuga / Haldimand Terrace)", "Grand River Alluvial Terrace", 42.965, -79.885),
        ("V35-CA24", "Nova Scotia — Truro / Salmon River Terrace Woods", "Maritimes Fluvial Terrace", 45.385, -63.185),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "CANADA_HRDEM_1M",
            "country": "Canada",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300.0,
            "res_m": 1.0,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "temperate_mixed_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# 2. NZ_LINZ_DEM_1M Pool (14 fresh 1.0 m tiles, slope <= 11.0°, cap 8 Tier-1)
# ---------------------------------------------------------------------------

def build_nz_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: 5 North Island corridors interleaved (pā ridges, headlands, knolls)
        ("V35-NZ01", "Northland — Bay of Islands (Kerikeri Inlet Ridge)", "Northland Pā Corridor", -35.225, 174.085),
        ("V35-NZ02", "Waikato — Raglan / Aotea Harbour Headland", "Waikato Coastal Pā Ridge", -37.825, 174.885),
        ("V35-NZ03", "Bay of Plenty — Papamoa / Te Puke Coastal Hills", "Bay of Plenty Pā Terrace", -37.735, 176.265),
        ("V35-NZ04", "Hawke's Bay — Eskdale / Napier Coastal Hills", "Hawke's Bay Ridge Corridor", -39.425, 176.825),
        ("V35-NZ05", "Taranaki — Oakura / Kaitake Coastal Spur", "Taranaki Ring-Ditch Pā Zone", -39.135, 173.965),
        # Round 2
        ("V35-NZ06", "Northland — Whangarei (Kamo / Hikurangi Ridge)", "Northland Pā Corridor", -35.695, 174.315),
        ("V35-NZ07", "Waikato — Cambridge / Maungatautari Foothills", "Waikato Inland Pā Corridor", -37.985, 175.565),
        ("V35-NZ08", "Bay of Plenty — Whakatane / Ohope Coastal Ridge", "Bay of Plenty Pā Terrace", -37.975, 177.055),
        ("V35-NZ09", "Hawke's Bay — Havelock North / Tuki Tuki Ridge", "Hawke's Bay Ridge Corridor", -39.685, 176.955),
        ("V35-NZ10", "Taranaki — Waitara / Urenui River Headland", "Taranaki Ring-Ditch Pā Zone", -38.995, 174.385),
        # Round 3
        ("V35-NZ11", "Northland — Mangawhai / Waipu Coastal Spur", "Northland Pā Corridor", -36.065, 174.545),
        ("V35-NZ12", "Waikato — Kawhia Harbour North Spur", "Waikato Coastal Pā Ridge", -38.045, 174.825),
        ("V35-NZ13", "Bay of Plenty — Maketu / Little Waihi Headland", "Bay of Plenty Pā Terrace", -37.765, 176.465),
        ("V35-NZ14", "Taranaki — Okato / Tataraimaka Coastal Terrace", "Taranaki Ring-Ditch Pā Zone", -39.165, 173.885),
        # Reserves
        ("V35-NZ15", "Hawke's Bay — Poukawa / Te Aute Ridge", "Hawke's Bay Ridge Corridor", -39.775, 176.735),
        ("V35-NZ16", "Northland — Dargaville / Kaipara Ridge", "Northland Pā Corridor", -35.945, 173.925),
        ("V35-NZ17", "Waikato — Taupiri / Huntly Ridge Fringe", "Waikato Inland Pā Corridor", -37.595, 175.185),
        ("V35-NZ18", "Bay of Plenty — Opotiki / Waiotahi Terrace", "Bay of Plenty Pā Terrace", -38.015, 177.225),
        ("V35-NZ19", "Taranaki — Patea / Waverley Coastal Terrace", "Taranaki Ring-Ditch Pā Zone", -39.755, 174.535),
        ("V35-NZ20", "Hawke's Bay — Wairoa River Coastal Terrace", "Hawke's Bay Ridge Corridor", -39.045, 177.415),
        ("V35-NZ21", "Northland — Paihia / Opua Inlet Spur", "Northland Pā Corridor", -35.315, 174.125),
        ("V35-NZ22", "Bay of Plenty — Katikati / Tauranga Harbour Ridge", "Bay of Plenty Pā Terrace", -37.565, 175.935),
        ("V35-NZ23", "Waikato — Te Awamutu / Pirongia Lower Spur", "Waikato Inland Pā Corridor", -37.985, 175.235),
        ("V35-NZ24", "Taranaki — Inglewood / Kaimata Terrace", "Taranaki Ring-Ditch Pā Zone", -39.155, 174.245),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "NZ_LINZ_DEM_1M",
            "country": "New Zealand",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300.0,
            "res_m": 1.0,
            "deep_woodland_interior": False,
            "open_plateau": True,
            "landcover": "coastal_ridge_pasture_bush",
        }
        for zid, reg, corr, lat, lon in specs
    ]


def _compute_tile_flatness(dtm: np.ndarray, slrm: np.ndarray, px_m: float) -> Tuple[float, float]:
    valid_slrm = slrm[np.isfinite(slrm)]
    if valid_slrm.size < 100:
        return 99.0, 999.0
    med_s = float(np.median(valid_slrm))
    tile_mad_cm = float(1.4826 * np.median(np.abs(valid_slrm - med_s)) * 100.0)
    dtm_fill = np.where(np.isfinite(dtm), dtm, np.nanmedian(dtm))
    gy, gx = np.gradient(dtm_fill.astype(np.float32), px_m)
    slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
    med_slope = float(np.nanmedian(slope_deg[np.isfinite(dtm)]))
    return round(med_slope, 2), round(tile_mad_cm, 2)


# ---------------------------------------------------------------------------
# Generic v3.5 Theater Runner
# ---------------------------------------------------------------------------

def run_theater_v35(
    theater: str,
    pool: List[Dict[str, Any]],
    cal: Dict[str, Any],
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    target_tiles = THEATER_TARGET_TILES[theater]
    cap = THEATER_CAP[theater]
    prefix = THEATER_PREFIX[theater]
    lidar_src = THEATER_LIDAR_SOURCE[theater]

    if theater == "CANADA_HRDEM_1M":
        max_cand_slope = 6.5
        max_tile_slope = 7.5
        max_tile_mad_cm = 16.0
        nz_pts = None
    else:  # NZ_LINZ_DEM_1M (Māori pā sit on gentle ridge crests & knolls)
        max_cand_slope = 11.0
        max_tile_slope = 13.0
        max_tile_mad_cm = 24.0
        nz_pts = [(float(z["lat"]), float(z["lon"])) for z in pool]
        # Warm the fast North Island item index once before threaded stage 1
        _load_nz_fast_index(nz_pts)

    _log(
        f"\n=== [v3.5 {theater}] {len(pool)} pool zones (target={target_tiles}, cap={cap}, "
        f"max_cand_slope={max_cand_slope}°, max_tile_slope={max_tile_slope}°, max_mad={max_tile_mad_cm}cm) ==="
    )

    def _stage1_one(zone: Dict[str, Any]):
        ts = time.time()
        zid = zone["zone_id"]
        deep_wood = bool(zone.get("deep_woodland_interior", False))
        open_plat = bool(zone.get("open_plateau", False))
        allow_rect_v2 = deep_wood or open_plat
        zstat: Dict[str, Any] = {
            "zone_id": zid,
            "theater": theater,
            "region": zone["region"],
            "corridor": zone.get("corridor", ""),
            "lat": zone["lat"],
            "lon": zone["lon"],
            "ok": False,
            "area_km2": 0.0,
            "valid_frac": 0.0,
            "tile_median_slope_deg": None,
            "tile_mad_cm": None,
            "raw_detections": 0,
            "rect_v2_detections": 0,
            "edge_or_quality_filtered": 0,
            "vetted_count": 0,
            "auto_killed_modern": 0,
            "auto_killed_known": 0,
            "auto_killed_nonqual_rect": 0,
            "error": None,
        }

        try:
            if theater == "CANADA_HRDEM_1M":
                dtm, meta = fetch_ca_hrdem_dtm(
                    float(zone["lat"]), float(zone["lon"]),
                    half_size_m=float(zone["half_size_m"]),
                    target_res_m=float(zone["res_m"]),
                    use_cache=True,
                )
            else:
                dtm, meta = fetch_nz_linz_dtm_fast(
                    float(zone["lat"]), float(zone["lon"]),
                    half_size_m=float(zone["half_size_m"]),
                    target_res_m=float(zone["res_m"]),
                    target_points=nz_pts,
                    use_cache=True,
                )
        except Exception as exc:
            zstat["error"] = f"DTM fetch failed: {exc}"
            _log(f"  [SKIP-COV] {zid}: {zstat['error']}")
            return zstat, [], None

        px_m = float(meta.get("pixel_size_m", zone["res_m"]))
        valid_mask = np.isfinite(dtm)
        valid_frac = float(np.mean(valid_mask))
        area_km2 = float(np.sum(valid_mask) * (px_m ** 2) / 1e6)
        zstat["valid_frac"] = round(valid_frac, 4)
        zstat["area_km2"] = round(area_km2, 4)
        if valid_frac < 0.65:
            zstat["error"] = f"Low valid coverage ({valid_frac:.1%})"
            _log(f"  [SKIP-COV] {zid}: {zstat['error']}")
            return zstat, [], None

        tile_slrm = compute_slrm(dtm.astype(np.float32), px_m, radius_m=15.0)
        med_slope, tile_mad_cm = _compute_tile_flatness(dtm, tile_slrm, px_m)
        zstat["tile_median_slope_deg"] = med_slope
        zstat["tile_mad_cm"] = tile_mad_cm

        if med_slope > max_tile_slope or tile_mad_cm > max_tile_mad_cm:
            zstat["error"] = (
                f"Terrain gate reject (med_slope={med_slope}°>{max_tile_slope}° "
                f"or tile_mad={tile_mad_cm}cm>{max_tile_mad_cm}cm)"
            )
            _log(f"  [SKIP-TERRAIN] {zid}: {zstat['error']}")
            return zstat, [], None

        zstat["ok"] = True
        raw_dets = detect_lidar_structures(dtm, px_m, meta, min_snr=3.3, max_candidates=28)
        rect_dets: List[Dict[str, Any]] = []
        if allow_rect_v2:
            try:
                rect_dets = detect_rectilinear_earthworks_v2(dtm, px_m, meta, min_snr=3.3, max_candidates=10)
                for rd in rect_dets:
                    rd["_from_rect_v2"] = True
            except Exception:
                pass
        zstat["rect_v2_detections"] = len(rect_dets)
        combined = list(raw_dets) + list(rect_dets)
        zstat["raw_detections"] = len(combined)

        h, w = dtm.shape
        filtered: List[Dict[str, Any]] = []
        for d in combined:
            r, c = int(d["row"]), int(d["col"])
            diam = float(d.get("diameter_or_length_m", 30.0))
            is_r2 = bool(d.get("_from_rect_v2", False))
            margin_m = max(110.0, 0.70 * diam) if is_r2 else max(42.0, 0.90 * diam)
            margin_px = int(round(margin_m / px_m))
            if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
                zstat["edge_or_quality_filtered"] += 1
                continue

            slope = float(d.get("mean_slope_deg", 0.0))
            plow = float(d.get("plow_fft_score", 0.0))
            relief = float(d.get("relief_amplitude_cm", 0.0))
            sym = float(d.get("radial_or_ortho_score", 0.0))
            snr = float(d.get("snr_sigma", 0.0))
            dmad = float(d.get("tile_mad_cm", tile_mad_cm))

            if (
                slope > max_cand_slope
                or dmad > max_tile_mad_cm
                or plow > 0.58
                or relief < 14.0
                or relief > 400.0
                or sym < 0.48
                or snr < 3.3
            ):
                zstat["edge_or_quality_filtered"] += 1
                continue
            if is_r2 and (plow > 0.50 or sym < IRONCLAD_MIN_SYM):
                zstat["edge_or_quality_filtered"] += 1
                continue

            if not _passes_v21_gate(
                d,
                dtm,
                tile_slrm,
                px_m,
                flat_isolated=(theater == "CANADA_HRDEM_1M"),
                barrow_strict=(theater == "CANADA_HRDEM_1M"),
                allow_deep_rect_v2=allow_rect_v2,
            ):
                zstat["edge_or_quality_filtered"] += 1
                continue

            d["_zone"] = zone
            d["_zone_id"] = zid
            d["_priority"] = _priority_rank(d)
            d["_tile_mad_cm"] = tile_mad_cm
            filtered.append(d)

        filtered.sort(key=lambda x: x["_priority"], reverse=True)
        selected: List[Dict[str, Any]] = []
        morph_cnt: Dict[str, int] = {}
        for d in filtered:
            lat, lon = float(d["lat"]), float(d["lon"])
            if any(haversine_m(lat, lon, float(s["lat"]), float(s["lon"])) < 40.0 for s in selected):
                continue
            m = d["morphology"]
            if morph_cnt.get(m, 0) >= 3:
                continue
            selected.append(d)
            morph_cnt[m] = morph_cnt.get(m, 0) + 1
            if len(selected) >= 6:
                break

        zstat["vetted_count"] = len(selected)
        _log(
            f"  [S1 {prefix[-2:]}] {zid:8s} | {area_km2:.2f} km2 | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | "
            f"raw={len(raw_dets):2d}+r2={len(rect_dets):2d} pass={len(filtered):2d} vet={len(selected)} ({time.time()-ts:.1f}s)"
        )
        return zstat, selected, (dtm, meta)

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    cursor = 0
    while sum(1 for s in zone_logs_map.values() if s["ok"]) < target_tiles and cursor < len(pool):
        need = target_tiles - sum(1 for s in zone_logs_map.values() if s["ok"])
        batch = pool[cursor : cursor + max(need, workers)]
        cursor += len(batch)
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for zstat, dets, dtm_pair in ex.map(_stage1_one, batch):
                zid = zstat["zone_id"]
                zone_logs_map[zid] = zstat
                if dtm_pair is not None and dets:
                    dtm_store[zid] = dtm_pair
                all_to_vet.extend(dets)
                if sum(1 for s in zone_logs_map.values() if s["ok"]) >= target_tiles:
                    break

    # Stage 2: Parallel Registry Vetting (Wikidata / OSM / NHLE / NRHP)
    def _stage2_one(det: Dict[str, Any]):
        diam = float(det.get("diameter_or_length_m", 30.0))
        fp_rad = max(32.0, min(62.0, 0.55 * diam))
        try:
            reg = vet_candidate_registries(
                float(det["lat"]),
                float(det["lon"]),
                radius_m=500.0,
                footprint_radius_m=fp_rad,
                known_match_threshold_m=150.0,
                use_cache=True,
            )
        except Exception:
            reg = {
                "nhle_nearest_m": None,
                "nrhp_nearest_m": None,
                "wikidata_nearest_m": None,
                "osm_historic_nearest_m": None,
                "osm_modern_kill": False,
                "osm_modern_tags": [],
                "novelty_status": "UNCHARTED_CANDIDATE",
                "details": {},
            }
        pre_sc = score_candidate(
            det, s2_features=None, sar_features=None, registry_vetting=reg, canopy_occluded=False, calibration_params=cal
        )
        return det, reg, pre_sc

    uncharted: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for det, reg, pre_sc in ex.map(_stage2_one, all_to_vet):
            zid = det["_zone_id"]
            st = reg.get("novelty_status", "UNCHARTED_CANDIDATE")
            if reg.get("osm_modern_kill", False) or st == "MUNDANE_MODERN_KILL":
                zone_logs_map[zid]["auto_killed_modern"] += 1
                continue
            if st in ("KNOWN_REGISTRY_MATCH", "KNOWN_MONUMENT"):
                zone_logs_map[zid]["auto_killed_known"] += 1
                continue
            uncharted.append((det, reg, pre_sc))

    uncharted.sort(
        key=lambda t: (float(t[2]["raw_log_bf"]) * 0.7 + float(t[0]["_priority"]) * 0.3, float(t[0]["radial_or_ortho_score"])),
        reverse=True,
    )
    deduped = []
    for item in uncharted:
        lat, lon = float(item[0]["lat"]), float(item[0]["lon"])
        if any(haversine_m(lat, lon, float(p[0]["lat"]), float(p[0]["lon"])) < 85.0 for p in deduped):
            continue
        deduped.append(item)

    gated = [it for it in deduped if float(it[2]["raw_log_bf"]) >= (IRONCLAD_MIN_BF - 1.8)]
    zcnt: Dict[str, int] = {}
    chosen = []
    for it in gated:
        zid = it[0]["_zone_id"]
        if zcnt.get(zid, 0) >= 2:
            continue
        chosen.append(it)
        zcnt[zid] = zcnt.get(zid, 0) + 1
        if len(chosen) >= cap + 12:
            break

    _log(f"  [S2 {prefix[-2:]}] uncharted={len(deduped)} pregate={len(gated)} enriching={len(chosen)} ({time.time()-t0:.1f}s)")

    # Fetch Sentinel-2 L2A per needed zone
    needed_zones = {it[0]["_zone_id"]: it[0]["_zone"] for it in chosen}
    s2_store: Dict[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]] = {}

    def _fetch_s2(z: Dict[str, Any]):
        try:
            d, m = fetch_sentinel2_cropmark(
                float(z["lat"]), float(z["lon"]), half_size_m=float(z["half_size_m"]) + 80.0, res_m=10.0, use_cache=True
            )
            return z["zone_id"], (d, m)
        except Exception:
            return z["zone_id"], None

    if needed_zones:
        with ThreadPoolExecutor(max_workers=min(4, len(needed_zones))) as ex:
            for zid, b in ex.map(_fetch_s2, needed_zones.values()):
                s2_store[zid] = b

    # Stage 3: Enrich + Strict Ironclad Gate
    def _stage3_one(item):
        det, reg, _ = item
        zone = det["_zone"]
        zid = zone["zone_id"]
        dtm, dtm_meta = dtm_store[zid]
        lat, lon = float(det["lat"]), float(det["lon"])
        diam = float(det.get("diameter_or_length_m", 30.0))
        px_m = float(dtm_meta.get("pixel_size_m", zone["res_m"]))
        patch_half_m = max(95.0, min(155.0, round(diam * 1.45 / 5.0) * 5.0))
        is_r2 = bool(det.get("_from_rect_v2", False))

        opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(
            lat, lon, half_size_m=max(patch_half_m, 155.0) if is_r2 else patch_half_m
        )
        canopy_occ, canopy_frac, full_canopy_frac = _compute_canopy_metrics(opt_rgb, zone.get("landcover", ""))

        if is_r2:
            is_deep = canopy_occ and full_canopy_frac >= 0.40 and canopy_frac >= 0.42
            is_open = bool(zone.get("open_plateau", False)) and float(det.get("plow_fft_score", 0.0)) <= 0.48
            if not (is_deep or is_open):
                return None, None, zid, "nonqual_rect"

        if opt_rgb is not None and is_r2 and max(patch_half_m, 155.0) > patch_half_m + 5.0:
            opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(lat, lon, half_size_m=patch_half_m)

        lpatch = _extract_lidar_patch(dtm, px_m, int(det["row"]), int(det["col"]), patch_half_m)
        if lpatch is None:
            return None, None, zid, "patch_fail"

        s2_b = s2_store.get(zid)
        s2_d, s2_m = s2_b if s2_b is not None else (None, None)
        s2_feats = extract_s2_features_at_point(lat, lon, s2_d, s2_m)
        s2_dndvi, s2_swir = _crop_s2_patch(s2_d, s2_m, lat, lon, patch_half_m)

        scores = score_candidate(
            det, s2_features=s2_feats, sar_features=None, registry_vetting=reg, canopy_occluded=canopy_occ, calibration_params=cal
        )
        raw_bf = float(scores.get("raw_log_bf", 0.0))
        post_p = float(scores.get("posterior_prob", 0.0))
        snr_v = float(det.get("snr_sigma", 0.0))
        sym_v = float(det.get("radial_or_ortho_score", 0.0))

        if raw_bf < IRONCLAD_MIN_BF or post_p < IRONCLAD_MIN_PROB or snr_v < IRONCLAD_MIN_SNR or sym_v < IRONCLAD_MIN_SYM:
            return None, None, zid, "below_ironclad"

        sources = [lidar_src]
        if s2_d is not None:
            sources.append("Sentinel2_L2A")
        if opt_src:
            sources.append(opt_src)

        patch_arrays = {
            "dtm": lpatch["dtm"],
            "slrm": lpatch["slrm"],
            "svf": lpatch["svf"],
            "openness_pos": lpatch["openness_pos"],
            "vat": lpatch["vat"],
            "optical_rgb": opt_rgb,
            "s2_delta_ndvi": s2_dndvi,
            "s2_swir": s2_swir,
            "meta": json.dumps(
                {
                    "pixel_size_m": px_m,
                    "optical_pixel_size_m": float(opt_meta.get("pixel_size_m", 0.35)) if opt_meta else 0.35,
                    "patch_half_m": patch_half_m,
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "zone_id": zid,
                    "theater": theater,
                    "source": dtm_meta.get("source", lidar_src),
                    "optical_source": opt_src,
                    "canopy_fraction": canopy_frac,
                    "full_window_canopy_fraction": full_canopy_frac,
                    "wave": WAVE_TAG,
                }
            ),
        }

        cand = {
            "candidate_id": "",
            "theater": theater,
            "country": zone["country"],
            "region": zone["region"],
            "zone_id": zid,
            "corridor": zone.get("corridor", ""),
            "wave": WAVE_TAG,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "morphology": det["morphology"],
            "archetype": det["morphology"],
            "diameter_or_length_m": round(diam, 1),
            "diameter_m": round(diam, 1),
            "width_m": round(float(det.get("width_m", diam)), 1),
            "detector_template_m": round(diam, 1),
            "relief_amplitude_cm": round(float(det.get("relief_amplitude_cm", 0.0)), 1),
            "snr_sigma": round(snr_v, 2),
            "radial_or_ortho_score": round(sym_v, 3),
            "mean_slope_deg": round(float(det.get("mean_slope_deg", 0.0)), 2),
            "tile_mad_cm": round(float(det.get("_tile_mad_cm", 0.0)), 2),
            "canopy_occluded": bool(canopy_occ),
            "canopy_fraction": canopy_frac,
            "data_sources": sources,
            "scores": scores,
            "raw_log_bf": round(raw_bf, 4),
            "posterior_prob": round(post_p, 4),
            "detector_metrics": {
                "bank_ditch_contrast_cm": float(det.get("bank_ditch_contrast_cm", 0.0)),
                "azimuth_coverage": float(det.get("azimuth_coverage", 0.0)),
                "compactness": float(det.get("compactness", 0.0)),
                "plow_fft_score": float(det.get("plow_fft_score", 0.0)),
                "mean_slope_deg": float(det.get("mean_slope_deg", 0.0)),
                "tile_mad_cm": float(det.get("_tile_mad_cm", 0.0)),
                "from_rect_v2": is_r2,
                "full_window_canopy_fraction": full_canopy_frac,
                "s2_features": s2_feats,
            },
            "registry_vetting": _clean_registry_block(reg),
            "redteam_status": "PENDING",
            "redteam_reason": "",
            "plate_path": "",
            "tile_npz_path": "",
            "patch_path": "",
        }
        return cand, patch_arrays, zid, "ok"

    enriched = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for cand, parrays, zid, reason in ex.map(_stage3_one, chosen):
            if reason == "nonqual_rect":
                zone_logs_map[zid]["auto_killed_nonqual_rect"] += 1
            elif cand is not None and parrays is not None:
                enriched.append((cand, parrays))

    enriched.sort(key=lambda t: (-float(t[0]["raw_log_bf"]), -float(t[0]["posterior_prob"])))
    top_pairs = enriched[:cap]

    final_cands: List[Dict[str, Any]] = []
    for idx, (cand, parrays) in enumerate(top_pairs):
        cid = f"{prefix}-{1 + idx:03d}"
        cand["candidate_id"] = cid
        cand["plate_path"] = f"docs/plates/{cid}.jpg"
        npz_rel = _save_patch_npz(cid, parrays)
        cand["tile_npz_path"] = npz_rel
        cand["patch_path"] = npz_rel
        final_cands.append(cand)

    zone_logs = [zone_logs_map[z["zone_id"]] for z in pool if z["zone_id"] in zone_logs_map]
    stats = {
        "theater": theater,
        "wave": WAVE_TAG,
        "tiles_requested": len(zone_logs),
        "tiles_ok": sum(1 for s in zone_logs if s["ok"]),
        "area_km2": round(sum(s["area_km2"] for s in zone_logs if s["ok"]), 3),
        "raw_detections": sum(s["raw_detections"] for s in zone_logs),
        "rect_v2_detections": sum(s["rect_v2_detections"] for s in zone_logs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zone_logs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zone_logs),
        "auto_killed_nonqual_rect": sum(s["auto_killed_nonqual_rect"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "stage3_ironclad_pass": len(enriched),
        "final_ironclad_candidates": len(final_cands),
        "elapsed_s": round(time.time() - t0, 1),
        "zones": zone_logs,
    }
    _log(
        f"=== [v3.5 {theater} DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{len(enriched)} in {stats['elapsed_s']:.1f}s ==="
    )
    return final_cands, stats


def merge_and_export() -> List[Dict[str, Any]]:
    all_cands: List[Dict[str, Any]] = []
    by_theater: Dict[str, Any] = {}
    for th in ALL_THEATERS:
        fp = RUNS_DIR / f"{th}.json"
        if not fp.exists():
            _log(f"[WARN] Missing theater run file: {fp}")
            continue
        doc = json.loads(fp.read_text(encoding="utf-8"))
        all_cands.extend(doc.get("candidates", []))
        by_theater[th] = doc.get("stats", {})

    all_cands.sort(key=lambda c: (ALL_THEATERS.index(c["theater"]), c["candidate_id"]))

    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "campaign": "CHTHONOS v3.5 Operation Four New Nations - Canada & New Zealand",
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ironclad_gate": {
                    "min_raw_log_bf": IRONCLAD_MIN_BF,
                    "min_posterior_prob": IRONCLAD_MIN_PROB,
                    "min_snr_sigma": IRONCLAD_MIN_SNR,
                    "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
                },
                "total_candidates": len(all_cands),
                "candidates": all_cands,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    csv_fields = [
        "candidate_id", "theater", "country", "region", "zone_id", "lat", "lon",
        "morphology", "diameter_or_length_m", "width_m", "relief_amplitude_cm",
        "mean_slope_deg", "snr_sigma", "radial_or_ortho_score", "canopy_occluded",
        "raw_log_bf", "posterior_prob", "novelty_status", "osm_modern_kill",
        "plate_path", "tile_npz_path",
    ]
    with OUT_CANDS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for c in all_cands:
            rv = c.get("registry_vetting", {})
            row = dict(c)
            row["novelty_status"] = rv.get("novelty_status", "UNCHARTED_CANDIDATE")
            row["osm_modern_kill"] = rv.get("osm_modern_kill", False)
            w.writerow(row)

    total_tiles = sum(int(s.get("tiles_ok", 0)) for s in by_theater.values())
    total_area = round(sum(float(s.get("area_km2", 0.0)) for s in by_theater.values()), 3)
    total_raw = sum(int(s.get("raw_detections", 0)) for s in by_theater.values())

    stats = {
        "version": WAVE_TAG,
        "campaign": "CHTHONOS v3.5 Operation Four New Nations - Canada & New Zealand",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ironclad_gate": {
            "min_raw_log_bf": IRONCLAD_MIN_BF,
            "min_posterior_prob": IRONCLAD_MIN_PROB,
            "min_snr_sigma": IRONCLAD_MIN_SNR,
            "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
        },
        "total_tiles_ok": total_tiles,
        "total_area_km2": total_area,
        "total_raw_detections": total_raw,
        "total_candidates": len(all_cands),
        "by_theater_counts": {th: sum(1 for c in all_cands if c["theater"] == th) for th in ALL_THEATERS},
        "theaters": by_theater,
    }
    OUT_STATS_JSON.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    _log(
        f"\n[MERGED v3.5 CA+NZ] {total_tiles} tiles ({total_area:.2f} km²), "
        f"{len(all_cands)} Tier-1 Ironclad candidates -> {stats['by_theater_counts']}"
    )
    return all_cands


def render_plates_and_sheets() -> None:
    from PIL import Image, ImageDraw
    from src.vetting.plate_generator import render_candidate_plate

    doc = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    cands = doc.get("candidates", [])
    if not cands:
        _log("[PLATES] No candidates to render.")
        return

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    TRIAGE_DIR.mkdir(parents=True, exist_ok=True)

    rendered_paths: List[Tuple[Dict[str, Any], Path]] = []
    for c in cands:
        cid = c["candidate_id"]
        npz_path = PROJECT_ROOT / c["tile_npz_path"]
        plate_path = PLATES_DIR / f"{cid}.jpg"
        try:
            render_candidate_plate(c, npz_path, plate_path)
            rendered_paths.append((c, plate_path))
            _log(f"  [PLATE] {cid} -> {plate_path.name}")
        except Exception as exc:
            _log(f"  [PLATE-ERR] {cid}: {exc}")

    cell_w, cell_h = 640, 420
    pad = 12
    sheet_idx = 1
    for i in range(0, len(rendered_paths), 9):
        chunk = rendered_paths[i : i + 9]
        cols, rows = 3, 3
        canvas = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * cell_h + (rows + 1) * pad), (18, 18, 22))
        draw = ImageDraw.Draw(canvas)
        for j, (c, ppath) in enumerate(chunk):
            r, col = divmod(j, cols)
            x0 = pad + col * (cell_w + pad)
            y0 = pad + r * (cell_h + pad)
            try:
                im = Image.open(ppath).convert("RGB")
                im.thumbnail((cell_w, cell_h - 26))
                canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + 24))
            except Exception:
                pass
            lbl = (
                f"{c['candidate_id']} | {c['morphology']} | {c['diameter_or_length_m']}m | "
                f"BF={c['raw_log_bf']:.1f} P={c['posterior_prob']:.2f} | {c['country']}"
            )
            draw.text((x0 + 6, y0 + 4), lbl, fill=(240, 230, 190))
        out_sheet = TRIAGE_DIR / f"ca_nz_triage_sheet_{sheet_idx:02d}.jpg"
        canvas.save(out_sheet, quality=88)
        _log(f"  [SHEET] {out_sheet.name} ({len(chunk)} candidates)")
        sheet_idx += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.5 Canada & New Zealand Bare-Earth LiDAR Sweep")
    parser.add_argument("--theater", choices=list(ALL_THEATERS) + ["ALL"], default="ALL")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--merge-only", action="store_true")
    parser.add_argument("--render-plates", action="store_true")
    args = parser.parse_args()

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if args.merge_only:
        merge_and_export()
        if args.render_plates:
            render_plates_and_sheets()
        return

    cal = load_frozen_gates()
    _log(
        f"[v3.5 CA+NZ] Locked frozen gates: frozen={cal.get('frozen')} | "
        f"BF>={IRONCLAD_MIN_BF}, P>={IRONCLAD_MIN_PROB}, SNR>={IRONCLAD_MIN_SNR}, SYM>={IRONCLAD_MIN_SYM}"
    )

    pools = {
        "CANADA_HRDEM_1M": build_ca_pool,
        "NZ_LINZ_DEM_1M": build_nz_pool,
    }

    theaters = list(ALL_THEATERS) if args.theater == "ALL" else [args.theater]
    for th in theaters:
        cands, stats = run_theater_v35(th, pools[th](), cal, workers=args.workers)
        (RUNS_DIR / f"{th}.json").write_text(
            json.dumps({"stats": stats, "candidates": cands}, indent=2),
            encoding="utf-8",
        )

    if args.theater == "ALL":
        merge_and_export()
        if args.render_plates:
            render_plates_and_sheets()


if __name__ == "__main__":
    main()
