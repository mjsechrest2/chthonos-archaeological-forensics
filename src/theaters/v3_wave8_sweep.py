"""CHTHONOS v3.0 ("Operation Full-Spectrum") — Wave 8 Multi-Nation Bare-Earth LiDAR Discovery Sweep.

Unlocks Theater 12 (Germany Brandenburg 1m DGM, EPSG:25833) and executes a strict Tier-1 Ironclad
pre-filtered discovery sweep across 6 European bare-earth LiDAR theaters:
  1. GERMANY_BRANDENBURG_DGM (16 fresh 1.0m tiles, ~10.2 km², CHT-BB-501..)
  2. NETHERLANDS_AHN4        (16 fresh 0.5m tiles, ~5.8 km²,  CHT-NL-501..)
  3. BELGIUM_FLANDERS_DHMV   (12 fresh 1.0m tiles, ~7.7 km²,  CHT-BE-501..)
  4. ESTONIA_MAAAMET_1M      (12 fresh 1.0m tiles, ~7.7 km²,  CHT-EE-501..)
  5. WALES_LIDAR_1M          (12 fresh 1.0m tiles, ~7.7 km²,  CHT-WA-501..)
  6. UK_ENGLAND_LIDAR        (14 fresh 1.0m tiles, ~9.0 km²,  CHT-UK-501..)

Safeguards:
  - Strict >=500m spatial clearance from ALL prior tiles & candidates across data/processed/.
  - Locked `data/validation/frozen_gates.json` Tier-1 Ironclad pre-filter:
      `raw_log_bf >= 12.0855` AND `posterior_prob >= 0.7646`.
  - Winning `--flat-isolated --barrow-strict` 12-sector road/hedge veto + deep-forest-interior
    `detect_rectilinear_earthworks_v2` strictly >150m inside continuous woodland.
  - Capped at top 9 Tier-1 candidates per theater (max ~54 total) with clean 500-series IDs.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    fetch_be_flanders_dtm,
    fetch_de_brandenburg_dtm,
    fetch_ee_maaamet_dtm,
    fetch_nl_ahn4_dtm,
    fetch_sentinel2_cropmark,
    fetch_uk_ea_dtm,
    fetch_wales_dtm,
)
from src.core.detectors import detect_lidar_structures, detect_rectilinear_earthworks_v2
from src.core.lidar_viz import compute_slrm
from src.core.registry_vetting import haversine_m, vet_candidate_registries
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
OUT_CANDS_JSON = DATA_DIR / "v3_wave8_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v3_wave8_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v3_wave8_stats.json"
INTERMEDIATE_DIR = DATA_DIR / "v3_wave8_runs"

IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
MIN_CLEARANCE_M = 500.0
WAVE_TAG = "v3.0_wave8_full_spectrum"

ALL_THEATERS = (
    "GERMANY_BRANDENBURG_DGM",
    "NETHERLANDS_AHN4",
    "BELGIUM_FLANDERS_DHMV",
    "ESTONIA_MAAAMET_1M",
    "WALES_LIDAR_1M",
    "UK_ENGLAND_LIDAR",
)

THEATER_PREFIX = {
    "GERMANY_BRANDENBURG_DGM": "CHT-BB",
    "NETHERLANDS_AHN4": "CHT-NL",
    "BELGIUM_FLANDERS_DHMV": "CHT-BE",
    "ESTONIA_MAAAMET_1M": "CHT-EE",
    "WALES_LIDAR_1M": "CHT-WA",
    "UK_ENGLAND_LIDAR": "CHT-UK",
}

THEATER_LIDAR_SOURCE = {
    "GERMANY_BRANDENBURG_DGM": "DE_BRANDENBURG_DGM_1m",
    "NETHERLANDS_AHN4": "PDOK_AHN4_0.5m_DTM",
    "BELGIUM_FLANDERS_DHMV": "Flanders_DHMV_II_1m_DTM",
    "ESTONIA_MAAAMET_1M": "Estonia_MaaAmet_1m_DTM",
    "WALES_LIDAR_1M": "Wales_1m_DTM",
    "UK_ENGLAND_LIDAR": "EA_1m_DTM",
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Comprehensive Prior Exclusion Index (>=500m Hard Guard)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all prior JSON files under data/processed (excluding v3_wave8_*)."""
    pts: List[Tuple[float, float]] = []
    seen = set()

    def _walk(obj: Any) -> None:
        if isinstance(obj, list):
            for item in obj:
                _walk(item)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    lat, lon = float(obj["lat"]), float(obj["lon"])
                    if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
                        k = (round(lat, 5), round(lon, 5))
                        if k not in seen:
                            seen.add(k)
                            pts.append((lat, lon))
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v)

    for fp in sorted(DATA_DIR.rglob("*.json")):
        if fp.name.startswith("v3_wave8") or "v3_wave8_runs" in fp.parts:
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass
    return pts


def min_dist_m(lat: float, lon: float, pts: List[Tuple[float, float]]) -> float:
    best = 1e9
    for plat, plon in pts:
        if abs(lat - plat) > 0.08 or abs(lon - plon) > 0.14:
            continue
        d = haversine_m(lat, lon, plat, plon)
        if d < best:
            best = d
    return best


def filter_fresh_zones(
    pool: List[Dict[str, Any]],
    prior_pts: List[Tuple[float, float]],
    target_n: int,
    min_prior_m: float = MIN_CLEARANCE_M,
    min_self_m: float = 900.0,
) -> List[Dict[str, Any]]:
    """Select up to target_n zones guaranteed >= min_prior_m from all prior points and >= min_self_m apart."""
    selected: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        d_prior = min_dist_m(lat, lon, prior_pts)
        if d_prior < min_prior_m:
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < min_self_m:
            continue
        zc = dict(z)
        zc["min_dist_to_prior_m"] = round(d_prior, 1)
        selected.append(zc)
        sel_pts.append((lat, lon))
        if len(selected) >= target_n:
            break
    return selected


# ---------------------------------------------------------------------------
# Fresh Wave 8 Zone Pools
# ---------------------------------------------------------------------------

def _grid_zones(
    centers: List[Tuple[str, str, float, float, bool]],
    offsets: List[Tuple[float, float]],
    theater: str,
    country: str,
    prefix: str,
    half_size_m: int,
    res_m: float,
    landcover_wood: str,
    landcover_open: str,
) -> List[Dict[str, Any]]:
    zones: List[Dict[str, Any]] = []
    idx = 1
    for corridor, region, clat, clon, deep_wood in centers:
        for dlat, dlon in offsets:
            zones.append({
                "zone_id": f"{prefix}{500 + idx}",
                "theater": theater,
                "country": country,
                "region": region,
                "corridor": corridor,
                "lat": round(clat + dlat, 5),
                "lon": round(clon + dlon, 5),
                "half_size_m": half_size_m,
                "res_m": res_m,
                "landcover": landcover_wood if deep_wood else landcover_open,
                "deep_woodland_interior": deep_wood,
            })
            idx += 1
    return zones


def build_brandenburg_pool() -> List[Dict[str, Any]]:
    # Theater 12: Brandenburg 1m DGM — Uckermark, Barnim (Schorfheide), Havelland, Fläming, Spreewald-fringe
    # Hunting Slavic ringforts (Slawische Burgwälle) & Lusatian Bronze Age barrows under pine canopy!
    centers = [
        ("Uckermark — Boitzenburg/Templin", "Brandenburg — Uckermark Pine Forest", 53.175, 13.565, True),
        ("Uckermark — Lychen/Feldberg", "Brandenburg — Uckermark Lychen Woods", 53.215, 13.345, True),
        ("Barnim — Schorfheide Core", "Brandenburg — Barnim Schorfheide", 52.955, 13.665, True),
        ("Barnim — Chorin/Grumsin", "Brandenburg — Barnim Chorin Forest", 52.915, 13.865, True),
        ("Havelland — Döberitz/Krämer", "Brandenburg — Havelland Krämer Forst", 52.695, 13.095, True),
        ("Havelland — Rathenow/Nennhausen", "Brandenburg — Havelland West Pine", 52.605, 12.485, True),
        ("Fläming — Hoher Fläming", "Brandenburg — Hoher Fläming Forest", 52.125, 12.495, True),
        ("Fläming — Belzig/Wiesenburg", "Brandenburg — Fläming Dippmannsdorf", 52.175, 12.615, True),
        ("Spreewald-Fringe — Lieberoser Heide", "Brandenburg — Spreewald-Fringe Lieberose", 51.965, 14.345, True),
        ("Spreewald-Fringe — Dahme-Heideseen", "Brandenburg — Spreewald-Fringe Dahme", 52.155, 13.795, True),
    ]
    offsets = [
        (0.000, 0.000),
        (0.012, 0.018),
        (-0.012, -0.018),
    ]
    return _grid_zones(
        centers, offsets, "GERMANY_BRANDENBURG_DGM", "Germany", "BB", 400, 1.0,
        "deep_pine_beech_forest", "sandy_heath",
    )


def build_nl_pool() -> List[Dict[str, Any]]:
    # Fresh Veluwe, Drenthe, Sallandse Heuvelrug, Noord-Brabant sectors
    centers = [
        ("Sallandse Heuvelrug", "Overijssel — Sallandse Heuvelrug North", 52.365, 6.445, True),
        ("Sallandse Heuvelrug South", "Overijssel — Holterberg Pine", 52.315, 6.425, True),
        ("Drenthe — Borger/Gieten", "Drenthe — Boswachterij Gieten-Borger", 52.965, 6.755, True),
        ("Drenthe — Schoonloo/Grolloo", "Drenthe — Boswachterij Schoonloo", 52.905, 6.695, True),
        ("Drenthe — Dwingelderveld", "Drenthe — Dwingelderveld Fringe", 52.815, 6.385, True),
        ("Noord-Brabant — Loonse Duinen", "Noord-Brabant — Loonse en Drunense Duinen", 51.645, 5.105, True),
        ("Noord-Brabant — Oisterwijk", "Noord-Brabant — Kampina/Oisterwijk Woods", 51.575, 5.245, True),
        ("Noord-Brabant — Strabrecht", "Noord-Brabant — Strabrechtse Heide Woods", 51.405, 5.615, True),
        ("Veluwe — Nunspeet/Hulshorst", "Gelderland — Veluwe Nunspeet North", 52.355, 5.765, True),
        ("Veluwe — Garderen/Putten", "Gelderland — Veluwe Putterbos", 52.235, 5.655, True),
    ]
    offsets = [
        (0.000, 0.000),
        (0.011, 0.017),
        (-0.011, -0.017),
    ]
    return _grid_zones(
        centers, offsets, "NETHERLANDS_AHN4", "Netherlands", "NL", 300, 0.5,
        "deep_beech_pine_forest", "dry_heath",
    )


def build_be_pool() -> List[Dict[str, Any]]:
    # Deep Campine (Kempen) & Brabant ancient forests
    centers = [
        ("Campine — Bosland/Pijnven", "Limburg — Bosland Pijnven Pine", 51.165, 5.345, True),
        ("Campine — Hechtel-Eksel", "Limburg — Hechtel-Eksel Deep Pine", 51.135, 5.395, True),
        ("Campine — Hoge Kempen", "Limburg — Nationaal Park Hoge Kempen", 50.985, 5.615, True),
        ("Campine — Postel/Mol", "Antwerp — Postel Abbey Woods", 51.285, 5.215, True),
        ("Campine — Kasterlee/Lille", "Antwerp — Kasterlee Kempense Heuvelrug", 51.235, 4.945, True),
        ("Brabant — Meerdaalwoud", "Flemish Brabant — Meerdaalwoud Interior", 50.805, 4.695, True),
        ("Brabant — Zoniënwoud", "Flemish Brabant — Zoniënwoud Beech", 50.775, 4.465, True),
        ("Brabant — Hallerbos", "Flemish Brabant — Hallerbos Interior", 50.705, 4.285, True),
    ]
    offsets = [
        (0.000, 0.000),
        (0.011, 0.016),
        (-0.011, -0.016),
    ]
    return _grid_zones(
        centers, offsets, "BELGIUM_FLANDERS_DHMV", "Belgium", "BE", 400, 1.0,
        "deep_pine_beech_forest", "heathland",
    )


def build_ee_pool() -> List[Dict[str, Any]]:
    # Saaremaa, Muhu, Hiiumaa, Harjumaa alvar & pine-forest tiles
    centers = [
        ("Saaremaa — Kihelkonna/Lümanda", "Saaremaa — West Pine & Alvar", 58.335, 22.055, True),
        ("Saaremaa — Karja/Leisi", "Saaremaa — North Karja Forest", 58.535, 22.715, True),
        ("Saaremaa — Valjala/Pöide", "Saaremaa — East Valjala Alvar", 58.425, 22.845, False),
        ("Saaremaa — Sõrve Peninsula", "Saaremaa — Sõrve Pine Forest", 58.085, 22.145, True),
        ("Muhu Island", "Saaremaa — Muhu Alvar & Pine", 58.615, 23.245, False),
        ("Hiiumaa — Kõpu Peninsula", "Hiiumaa — Kõpu Ancient Pine Ridge", 58.915, 22.245, True),
        ("Hiiumaa — Tahkuna/Kärdla", "Hiiumaa — Tahkuna Pine Forest", 59.035, 22.615, True),
        ("Harjumaa — Kuusalu/Kahala", "Harjumaa — Kuusalu Alvar & Pine", 59.475, 25.515, True),
        ("Harjumaa — Padise/Vihterpalu", "Harjumaa — Padise Pine Woods", 59.225, 24.085, True),
    ]
    offsets = [
        (0.000, 0.000),
        (0.013, 0.022),
        (-0.013, -0.022),
    ]
    return _grid_zones(
        centers, offsets, "ESTONIA_MAAAMET_1M", "Estonia", "EE", 400, 1.0,
        "deep_pine_forest", "alvar_heath",
    )


def build_wales_pool() -> List[Dict[str, Any]]:
    # Anglesey, Gower, Preseli, Eppynt dry ridge-top & coastal heath tiles
    centers = [
        ("Anglesey — Holyhead/South Stack", "Wales — Anglesey West Heath", 53.305, -4.645, False),
        ("Anglesey — Newborough/Malltraeth", "Wales — Anglesey South Ridge", 53.175, -4.355, False),
        ("Anglesey — Mynydd Bodafon", "Wales — Anglesey Central Ridge", 53.335, -4.325, False),
        ("Gower — Cefn Bryn", "Wales — Gower Cefn Bryn Ridge", 51.595, -4.165, False),
        ("Gower — Rhossili Down", "Wales — Gower Rhossili Down", 51.585, -4.275, False),
        ("Preseli — Mynydd Preseli West", "Wales — Preseli Hills Ridge", 51.945, -4.775, False),
        ("Preseli — Carn Ingli/Newport", "Wales — Preseli Carn Ingli Moor", 52.005, -4.825, False),
        ("Eppynt — Mynydd Epynt Central", "Wales — Mynydd Epynt Dry Ridge", 52.055, -3.575, False),
        ("Eppynt — Mynydd Epynt East", "Wales — Mynydd Epynt East Plateau", 52.075, -3.485, False),
    ]
    offsets = [
        (0.000, 0.000),
        (0.011, 0.016),
        (-0.011, -0.016),
    ]
    return _grid_zones(
        centers, offsets, "WALES_LIDAR_1M", "Wales", "WA", 400, 1.0,
        "upland_woodland", "dry_ridge_heath_moor",
    )


def build_uk_pool() -> List[Dict[str, Any]]:
    # New Forest, Dorset, Salisbury Plain, North York Moors flat heath/downland tiles
    centers = [
        ("New Forest — Fritham/Eyeworth", "England — New Forest North Heath", 50.925, -1.675, True),
        ("New Forest — Burley/Wilverley", "England — New Forest West Heath", 50.815, -1.685, False),
        ("New Forest — Beaulieu Heath", "England — New Forest Beaulieu Heath", 50.815, -1.495, False),
        ("Dorset — Cranborne Chase", "England — Dorset Cranborne Downland", 50.945, -2.015, False),
        ("Dorset — Purbeck Heath", "England — Dorset Purbeck Heath", 50.655, -2.055, False),
        ("Salisbury Plain — Imber/Tilshead", "England — Salisbury Plain West Down", 51.235, -2.015, False),
        ("Salisbury Plain — Everleigh/Tidworth", "England — Salisbury Plain East Down", 51.265, -1.735, False),
        ("North York Moors — Fylingdales", "England — North York Moors Fylingdales", 54.375, -0.615, False),
        ("North York Moors — Spaunton/Hutton", "England — North York Moors Spaunton", 54.335, -0.895, False),
        ("North York Moors — Danby/Castleton", "England — North York Moors Danby", 54.445, -0.925, False),
    ]
    offsets = [
        (0.000, 0.000),
        (0.012, 0.018),
        (-0.012, -0.018),
    ]
    return _grid_zones(
        centers, offsets, "UK_ENGLAND_LIDAR", "United Kingdom", "UK", 400, 1.0,
        "ancient_forest_canopy", "flat_heath_downland",
    )


# ---------------------------------------------------------------------------
# DTM Dispatcher & 3-Stage Parallel Pipeline
# ---------------------------------------------------------------------------

def _fetch_dtm(zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    th = zone["theater"]
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone.get("half_size_m", 400.0))
    res_m = float(zone.get("res_m", 1.0))
    if th == "GERMANY_BRANDENBURG_DGM":
        return fetch_de_brandenburg_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if th == "NETHERLANDS_AHN4":
        return fetch_nl_ahn4_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if th == "BELGIUM_FLANDERS_DHMV":
        return fetch_be_flanders_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if th == "ESTONIA_MAAAMET_1M":
        return fetch_ee_maaamet_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if th == "WALES_LIDAR_1M":
        return fetch_wales_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if th == "UK_ENGLAND_LIDAR":
        return fetch_uk_ea_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    raise ValueError(f"Unsupported Wave 8 theater: {th}")


def _save_patch_npz(cid: str, bundle: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = PATCHES_DIR / f"{cid}.npz"
    save_dict: Dict[str, Any] = {
        "dtm": bundle["dtm"],
        "slrm": bundle["slrm"],
        "svf": bundle["svf"],
        "openness_pos": bundle["openness_pos"],
        "vat": bundle["vat"],
        "meta": json.dumps(bundle["meta"]),
    }
    if bundle.get("optical_rgb") is not None:
        save_dict["optical_rgb"] = bundle["optical_rgb"]
    if bundle.get("s2_delta_ndvi") is not None:
        save_dict["s2_delta_ndvi"] = bundle["s2_delta_ndvi"]
    if bundle.get("s2_swir") is not None:
        save_dict["s2_swir"] = bundle["s2_swir"]
    np.savez_compressed(out_path, **save_dict)
    return f"data/processed/patches/{cid}.npz"


def _stage1_screen_zone(
    zone: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    min_snr: float = 3.2,
    max_vet_per_tile: int = 6,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Optional[Tuple[np.ndarray, Dict[str, Any]]]]:
    t0 = time.time()
    zid = zone["zone_id"]
    deep_wood = bool(zone.get("deep_woodland_interior", False))
    zstats: Dict[str, Any] = {
        "zone_id": zid,
        "theater": zone["theater"],
        "region": zone["region"],
        "lat": zone["lat"],
        "lon": zone["lon"],
        "deep_woodland_interior": deep_wood,
        "ok": False,
        "area_km2": 0.0,
        "valid_frac": 0.0,
        "raw_detections": 0,
        "rect_v2_detections": 0,
        "edge_or_quality_filtered": 0,
        "overlap_prior_filtered": 0,
        "vetted_count": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "auto_killed_nonforest_rect": 0,
        "uncharted_hits": 0,
        "stage1_s": 0.0,
        "error": None,
    }

    try:
        dtm, meta = _fetch_dtm(zone)
    except Exception as exc:
        zstats["error"] = f"DTM fetch failed: {exc}"
        zstats["stage1_s"] = round(time.time() - t0, 2)
        _log(f"  [ERR] {zid}: {zstats['error']}")
        return zstats, [], None

    px_m = float(meta.get("pixel_size_m", zone.get("res_m", 1.0)))
    valid_mask = np.isfinite(dtm)
    valid_frac = float(np.mean(valid_mask))
    area_km2 = float(np.sum(valid_mask) * (px_m ** 2) / 1e6)
    zstats["valid_frac"] = round(valid_frac, 4)
    zstats["area_km2"] = round(area_km2, 4)

    if valid_frac < 0.50:
        zstats["error"] = f"Low valid DTM coverage ({valid_frac:.1%})"
        zstats["stage1_s"] = round(time.time() - t0, 2)
        _log(f"  [SKIP] {zid}: {zstats['error']}")
        return zstats, [], None

    zstats["ok"] = True
    raw_dets = detect_lidar_structures(dtm, px_m, meta, min_snr=min_snr, max_candidates=28)

    rect_dets: List[Dict[str, Any]] = []
    if deep_wood:
        try:
            rect_dets = detect_rectilinear_earthworks_v2(dtm, px_m, meta, min_snr=min_snr, max_candidates=10)
            for rd in rect_dets:
                rd["_from_rect_v2"] = True
        except Exception as exc:
            _log(f"    [warn] rect_v2 failed on {zid}: {exc}")

    zstats["rect_v2_detections"] = len(rect_dets)
    combined_raw = list(raw_dets) + list(rect_dets)
    zstats["raw_detections"] = len(combined_raw)

    tile_slrm = compute_slrm(dtm.astype(np.float32), px_m, radius_m=15.0)
    h, w = dtm.shape
    filtered: List[Dict[str, Any]] = []

    for d in combined_raw:
        r, c = int(d["row"]), int(d["col"])
        diam = float(d.get("diameter_or_length_m", 30.0))
        is_r2 = bool(d.get("_from_rect_v2", False))
        # Strict >150m interior margin for rect_v2 when tile allows, standard flat-isolated margin for barrows
        margin_m = max(150.0, 0.75 * diam) if (is_r2 and min(h, w) * px_m >= 500.0) else (
            max(110.0, 0.75 * diam) if is_r2 else max(46.0, 0.95 * diam)
        )
        margin_px = int(round(margin_m / px_m))
        if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
            zstats["edge_or_quality_filtered"] += 1
            continue

        lat, lon = float(d["lat"]), float(d["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_CLEARANCE_M:
            zstats["overlap_prior_filtered"] += 1
            continue

        slope = float(d.get("mean_slope_deg", 0.0))
        plow = float(d.get("plow_fft_score", 0.0))
        relief = float(d.get("relief_amplitude_cm", 0.0))
        sym = float(d.get("radial_or_ortho_score", 0.0))
        if slope > 18.0 or plow > 0.62 or relief < 14.0 or relief > 420.0 or sym < 0.42:
            zstats["edge_or_quality_filtered"] += 1
            continue
        if not _passes_v21_gate(
            d,
            dtm,
            tile_slrm,
            px_m,
            flat_isolated=True,
            barrow_strict=True,
            allow_deep_rect_v2=deep_wood,
        ):
            zstats["edge_or_quality_filtered"] += 1
            continue
        d["_zone"] = zone
        d["_zone_id"] = zid
        d["_priority"] = _priority_rank(d)
        filtered.append(d)

    filtered.sort(key=lambda x: x["_priority"], reverse=True)
    selected: List[Dict[str, Any]] = []
    morph_cnt: Dict[str, int] = {}
    for d in filtered:
        lat, lon = float(d["lat"]), float(d["lon"])
        if any(haversine_m(lat, lon, float(s["lat"]), float(s["lon"])) < 30.0 for s in selected):
            continue
        m = d["morphology"]
        if morph_cnt.get(m, 0) >= 3:
            continue
        selected.append(d)
        morph_cnt[m] = morph_cnt.get(m, 0) + 1
        if len(selected) >= max_vet_per_tile:
            break

    zstats["vetted_count"] = len(selected)
    zstats["stage1_s"] = round(time.time() - t0, 2)
    _log(
        f"  [S1] {zid:6s} | {area_km2:.2f} km2 | raw={len(raw_dets):2d}+r2={len(rect_dets):2d} "
        f"pass_qc={len(filtered):2d} to_vet={len(selected)} ({zstats['stage1_s']:.1f}s)"
    )
    return zstats, selected, (dtm, meta)


def _stage2_vet_one(det: Dict[str, Any], cal: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]:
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
    except Exception as exc:
        _log(f"    [warn] registry vetting err ({det['_zone_id']}): {exc}")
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
    pre_scores = score_candidate(
        det, s2_features=None, sar_features=None, registry_vetting=reg, canopy_occluded=False, calibration_params=cal
    )
    return det, reg, pre_scores


def _stage3_enrich_one(
    det: Dict[str, Any],
    reg: Dict[str, Any],
    dtm: np.ndarray,
    dtm_meta: Dict[str, Any],
    s2_bundle: Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]],
    cal: Dict[str, Any],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], str]:
    """Enrich candidate with optical + LiDAR patch + S2 + locked Bayesian scoring (before final ID assignment)."""
    zone = det["_zone"]
    theater = zone["theater"]
    zid = zone["zone_id"]
    lat = float(det["lat"])
    lon = float(det["lon"])
    diam = float(det.get("diameter_or_length_m", 30.0))
    px_m = float(dtm_meta.get("pixel_size_m", zone.get("res_m", 1.0)))
    patch_half_m = max(95.0, min(160.0, round(diam * 1.45 / 5.0) * 5.0))
    is_rect_v2 = bool(det.get("_from_rect_v2", False))

    opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(
        lat, lon, half_size_m=max(patch_half_m, 160.0) if is_rect_v2 else patch_half_m
    )
    canopy_occluded, canopy_frac, full_canopy_frac = _compute_canopy_metrics(opt_rgb, zone.get("landcover", ""))

    # Strict >150m continuous woodland guard for rectilinear_v2
    if is_rect_v2 and (not canopy_occluded or full_canopy_frac < 0.45 or canopy_frac < 0.48):
        return None, None, "nonforest_rect"

    if opt_rgb is not None and is_rect_v2 and max(patch_half_m, 160.0) > patch_half_m + 5.0:
        opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(lat, lon, half_size_m=patch_half_m)

    lidar_patch = _extract_lidar_patch(dtm, px_m, int(det["row"]), int(det["col"]), patch_half_m)
    if lidar_patch is None:
        return None, None, "lidar_patch_fail"

    s2_dict, s2_meta = s2_bundle if s2_bundle is not None else (None, None)
    s2_feats = extract_s2_features_at_point(lat, lon, s2_dict, s2_meta)
    s2_dndvi_patch, s2_swir_patch = _crop_s2_patch(s2_dict, s2_meta, lat, lon, patch_half_m)

    scores = score_candidate(
        det,
        s2_features=s2_feats,
        sar_features=None,
        registry_vetting=reg,
        canopy_occluded=canopy_occluded,
        calibration_params=cal,
    )
    raw_bf = float(scores.get("raw_log_bf", 0.0))
    post_prob = float(scores.get("posterior_prob", 0.0))
    if raw_bf < IRONCLAD_MIN_BF or post_prob < IRONCLAD_MIN_PROB:
        return None, None, "below_ironclad"

    data_sources = [THEATER_LIDAR_SOURCE[theater]]
    if s2_dict is not None:
        data_sources.append("Sentinel2_L2A")
    if opt_src:
        data_sources.append(opt_src)

    patch_bundle = {
        "dtm": lidar_patch["dtm"],
        "slrm": lidar_patch["slrm"],
        "svf": lidar_patch["svf"],
        "openness_pos": lidar_patch["openness_pos"],
        "vat": lidar_patch["vat"],
        "optical_rgb": opt_rgb,
        "s2_delta_ndvi": s2_dndvi_patch,
        "s2_swir": s2_swir_patch,
        "meta": {
            "pixel_size_m": px_m,
            "optical_pixel_size_m": float(opt_meta.get("pixel_size_m", 0.35)) if opt_meta else 0.35,
            "patch_half_m": patch_half_m,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "zone_id": zid,
            "theater": theater,
            "source": dtm_meta.get("source", THEATER_LIDAR_SOURCE[theater]),
            "optical_source": opt_src,
            "canopy_fraction": canopy_frac,
            "full_window_canopy_fraction": full_canopy_frac,
            "s2_features": s2_feats,
        },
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
        "diameter_or_length_m": round(float(det["diameter_or_length_m"]), 1),
        "diameter_m": round(float(det["diameter_or_length_m"]), 1),
        "width_m": round(float(det["width_m"]), 1),
        "relief_amplitude_cm": round(float(det["relief_amplitude_cm"]), 1),
        "snr_sigma": round(float(det.get("snr_sigma", 0.0)), 2),
        "radial_or_ortho_score": round(float(det.get("radial_or_ortho_score", 0.0)), 3),
        "canopy_occluded": bool(canopy_occluded),
        "canopy_fraction": canopy_frac,
        "data_sources": data_sources,
        "scores": scores,
        "raw_log_bf": round(raw_bf, 4),
        "posterior_prob": round(post_prob, 4),
        "detector_metrics": {
            "bank_ditch_contrast_cm": float(det.get("bank_ditch_contrast_cm", 0.0)),
            "azimuth_coverage": float(det.get("azimuth_coverage", 0.0)),
            "compactness": float(det.get("compactness", 0.0)),
            "plow_fft_score": float(det.get("plow_fft_score", 0.0)),
            "mean_slope_deg": float(det.get("mean_slope_deg", 0.0)),
            "from_rect_v2": is_rect_v2,
            "full_window_canopy_fraction": full_canopy_frac,
            "s2_features": s2_feats,
            "meta_features": det.get("meta_features", {}),
        },
        "registry_vetting": {
            "nhle_nearest_m": reg.get("nhle_nearest_m"),
            "nrhp_nearest_m": reg.get("nrhp_nearest_m"),
            "wikidata_nearest_m": reg.get("wikidata_nearest_m"),
            "osm_historic_nearest_m": reg.get("osm_historic_nearest_m"),
            "osm_modern_kill": bool(reg.get("osm_modern_kill", False)),
            "osm_modern_tags": list(reg.get("osm_modern_tags", [])),
            "novelty_status": reg.get("novelty_status", "UNCHARTED_CANDIDATE"),
        },
        "redteam_status": "PENDING",
        "redteam_reason": "",
        "plate_path": "",
        "tile_npz_path": "",
        "patch_path": "",
    }
    return cand, patch_bundle, "ok"


def run_theater(
    theater: str,
    zones: List[Dict[str, Any]],
    prior_pts: List[Tuple[float, float]],
    cal: Dict[str, Any],
    max_forward: int = 9,
    max_per_zone: int = 2,
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    n_deep = sum(1 for z in zones if z.get("deep_woodland_interior"))
    _log(
        f"\n=== WAVE 8 SWEEP: {theater} "
        f"({len(zones)} fresh tiles, deep_wood={n_deep}, {workers} workers, "
        f"Ironclad BF>={IRONCLAD_MIN_BF}, P>={IRONCLAD_MIN_PROB}) ==="
    )

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {
            ex.submit(_stage1_screen_zone, z, prior_pts, 3.2, 6): z["zone_id"]
            for z in zones
        }
        for fut in as_completed(futs):
            zstat, dets, dtm_pair = fut.result()
            zid = zstat["zone_id"]
            zone_logs_map[zid] = zstat
            if dtm_pair is not None and dets:
                dtm_store[zid] = dtm_pair
            all_to_vet.extend(dets)

    _log(f"  [S1 DONE] {theater}: {len(all_to_vet)} screened dets queued for vetting ({time.time()-t0:.1f}s)")

    uncharted_pool: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_stage2_vet_one, d, cal) for d in all_to_vet]
        for fut in as_completed(futs):
            det, reg, pre_sc = fut.result()
            zid = det["_zone_id"]
            status = reg.get("novelty_status", "UNCHARTED_CANDIDATE")
            if reg.get("osm_modern_kill", False) or status == "MUNDANE_MODERN_KILL":
                zone_logs_map[zid]["auto_killed_modern"] += 1
                continue
            if status == "KNOWN_REGISTRY_MATCH":
                zone_logs_map[zid]["auto_killed_known"] += 1
                continue
            zone_logs_map[zid]["uncharted_hits"] += 1
            uncharted_pool.append((det, reg, pre_sc))

    uncharted_pool.sort(
        key=lambda tup: (
            float(tup[2]["raw_log_bf"]) * 0.7 + float(tup[0]["_priority"]) * 0.3,
            float(tup[0]["radial_or_ortho_score"]),
        ),
        reverse=True,
    )
    deduped: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    for item in uncharted_pool:
        lat, lon = float(item[0]["lat"]), float(item[0]["lon"])
        if any(haversine_m(lat, lon, float(p[0]["lat"]), float(p[0]["lon"])) < 85.0 for p in deduped):
            continue
        deduped.append(item)

    # Slight pre-S2 margin (IRONCLAD_MIN_BF - 1.5) so S2/canopy boosts can still clear 12.0855
    gated = [item for item in deduped if float(item[2]["raw_log_bf"]) >= (IRONCLAD_MIN_BF - 1.5)]

    zone_counts: Dict[str, int] = {}
    chosen: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    for item in gated:
        zid = item[0]["_zone_id"]
        if zone_counts.get(zid, 0) >= max_per_zone:
            continue
        chosen.append(item)
        zone_counts[zid] = zone_counts.get(zid, 0) + 1
        if len(chosen) >= max_forward + 6:
            break

    _log(
        f"  [S2 DONE] {theater}: uncharted={len(deduped)} above_pregate={len(gated)} "
        f"enriching={len(chosen)} ({time.time()-t0:.1f}s)"
    )

    needed_zones: Dict[str, Dict[str, Any]] = {item[0]["_zone_id"]: item[0]["_zone"] for item in chosen}
    s2_store: Dict[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]] = {}

    def _fetch_s2_zone(z: Dict[str, Any]) -> Tuple[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]]:
        try:
            d, m = fetch_sentinel2_cropmark(
                float(z["lat"]),
                float(z["lon"]),
                half_size_m=float(z.get("half_size_m", 400)) + 80.0,
                res_m=10.0,
                use_cache=True,
            )
            return z["zone_id"], (d, m)
        except Exception as exc:
            _log(f"    [warn] S2 failed for {z['zone_id']}: {exc}")
            return z["zone_id"], None

    if needed_zones:
        with ThreadPoolExecutor(max_workers=min(4, len(needed_zones))) as ex:
            for zid, bundle in ex.map(_fetch_s2_zone, needed_zones.values()):
                s2_store[zid] = bundle

    enriched: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {}
        for det, reg, _ in chosen:
            zid = det["_zone_id"]
            dtm, dtm_meta = dtm_store[zid]
            fut_map[
                ex.submit(_stage3_enrich_one, det, reg, dtm, dtm_meta, s2_store.get(zid), cal)
            ] = zid
        for fut in as_completed(fut_map):
            zid = fut_map[fut]
            try:
                cand, patch_bundle, reason = fut.result()
                if reason == "nonforest_rect":
                    zone_logs_map[zid]["auto_killed_nonforest_rect"] += 1
                    continue
                if cand is not None and patch_bundle is not None:
                    enriched.append((cand, patch_bundle))
            except Exception as exc:
                _log(f"    [warn] Stage 3 err ({zid}): {exc}")

    # Rank strictly by final raw_log_bf descending, cap at max_forward, assign clean 501.. IDs & save .npz
    enriched.sort(key=lambda tup: (-float(tup[0]["raw_log_bf"]), -float(tup[0]["posterior_prob"])))
    top_pairs = enriched[:max_forward]

    prefix = THEATER_PREFIX[theater]
    # Remove any stale 500-series patches for this theater before writing fresh ones
    if PATCHES_DIR.exists():
        for old_p in PATCHES_DIR.glob(f"{prefix}-5*.npz"):
            try:
                old_p.unlink()
            except Exception:
                pass

    final_cands: List[Dict[str, Any]] = []
    for idx, (cand, patch_bundle) in enumerate(top_pairs, start=501):
        cid = f"{prefix}-{idx:03d}"
        cand["candidate_id"] = cid
        cand["plate_path"] = f"docs/plates/{cid}.jpg"
        patch_bundle["meta"]["candidate_id"] = cid
        npz_rel = _save_patch_npz(cid, patch_bundle)
        cand["tile_npz_path"] = npz_rel
        cand["patch_path"] = npz_rel
        final_cands.append(cand)

    zone_logs = [zone_logs_map[z["zone_id"]] for z in zones if z["zone_id"] in zone_logs_map]
    stats = {
        "theater": theater,
        "wave": WAVE_TAG,
        "tiles_requested": len(zones),
        "tiles_ok": sum(1 for s in zone_logs if s["ok"]),
        "area_km2": round(sum(s["area_km2"] for s in zone_logs), 3),
        "raw_detections": sum(s["raw_detections"] for s in zone_logs),
        "rect_v2_detections": sum(s["rect_v2_detections"] for s in zone_logs),
        "edge_or_quality_filtered": sum(s["edge_or_quality_filtered"] for s in zone_logs),
        "overlap_prior_filtered": sum(s["overlap_prior_filtered"] for s in zone_logs),
        "registry_vetted": sum(s["vetted_count"] for s in zone_logs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zone_logs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zone_logs),
        "auto_killed_nonforest_rect": sum(s["auto_killed_nonforest_rect"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "uncharted_above_pregate": len(gated),
        "stage3_ironclad_pass": len(enriched),
        "final_ironclad_candidates": len(final_cands),
        "elapsed_s": round(time.time() - t0, 1),
        "zones": zone_logs,
    }

    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)
    (INTERMEDIATE_DIR / f"{theater}.json").write_text(
        json.dumps({"stats": stats, "candidates": final_cands}, indent=2),
        encoding="utf-8",
    )
    _log(
        f"=== DONE {theater}: {stats['tiles_ok']}/{stats['tiles_requested']} tiles, "
        f"{stats['area_km2']:.2f} km2, raw={stats['raw_detections']} (r2={stats['rect_v2_detections']}), "
        f"ironclad={stats['stage3_ironclad_pass']}, final={stats['final_ironclad_candidates']} ({stats['elapsed_s']:.1f}s) ==="
    )
    return final_cands, stats


def export_outputs(all_cands: List[Dict[str, Any]], theater_stats: Dict[str, Any], elapsed_s: float) -> None:
    OUT_CANDS_JSON.parent.mkdir(parents=True, exist_ok=True)
    th_order = {th: i for i, th in enumerate(ALL_THEATERS)}
    all_cands.sort(key=lambda c: (th_order.get(c["theater"], 9), -float(c.get("raw_log_bf", 0.0))))

    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ironclad_gate": {
                    "min_raw_log_bf": IRONCLAD_MIN_BF,
                    "min_posterior_prob": IRONCLAD_MIN_PROB,
                },
                "total_candidates": len(all_cands),
                "candidates": all_cands,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    csv_fields = [
        "candidate_id", "theater", "country", "region", "zone_id",
        "lat", "lon", "morphology", "diameter_or_length_m", "width_m",
        "relief_amplitude_cm", "snr_sigma", "radial_or_ortho_score",
        "canopy_occluded", "raw_log_bf", "posterior_prob",
        "novelty_status", "osm_modern_kill", "plate_path", "tile_npz_path",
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

    total_tiles = sum(int(s.get("tiles_ok", 0)) for s in theater_stats.values())
    total_area = round(sum(float(s.get("area_km2", 0.0)) for s in theater_stats.values()), 2)
    OUT_STATS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ironclad_gate": {
                    "min_raw_log_bf": IRONCLAD_MIN_BF,
                    "min_posterior_prob": IRONCLAD_MIN_PROB,
                },
                "total_tiles_ok": total_tiles,
                "total_area_km2": total_area,
                "total_ironclad_candidates": len(all_cands),
                "elapsed_s": round(elapsed_s, 1),
                "theaters": theater_stats,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    _log(
        f"\n[EXPORT] Wrote {len(all_cands)} Tier-1 Ironclad candidates across {total_tiles} tiles "
        f"({total_area:.2f} km²) -> {OUT_CANDS_JSON.name}, {OUT_CANDS_CSV.name}, {OUT_STATS_JSON.name}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.0 Wave 8 Multi-Nation Bare-Earth LiDAR Sweep")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--max-per-theater", type=int, default=9)
    parser.add_argument("--only", type=str, default="", help="Comma-separated theaters to run (merges with existing)")
    args = parser.parse_args()

    only_set = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else set()
    t_start = time.time()
    cal = load_frozen_gates()
    prior_pts = load_all_prior_points()
    _log(f"[v3.0 Wave 8] Loaded {len(prior_pts)} prior exclusion points (min clearance >= {MIN_CLEARANCE_M}m)")

    pools_and_targets = [
        ("GERMANY_BRANDENBURG_DGM", build_brandenburg_pool(), 16),
        ("NETHERLANDS_AHN4", build_nl_pool(), 16),
        ("BELGIUM_FLANDERS_DHMV", build_be_pool(), 12),
        ("ESTONIA_MAAAMET_1M", build_ee_pool(), 12),
        ("WALES_LIDAR_1M", build_wales_pool(), 12),
        ("UK_ENGLAND_LIDAR", build_uk_pool(), 14),
    ]

    selected_by_th: Dict[str, List[Dict[str, Any]]] = {}
    for th, pool, target_n in pools_and_targets:
        sel = filter_fresh_zones(pool, prior_pts, target_n=target_n, min_prior_m=MIN_CLEARANCE_M, min_self_m=900.0)
        selected_by_th[th] = sel
        _log(f"  [Zones] {th:25s}: {len(sel)}/{target_n} fresh tiles selected")

    all_cands: List[Dict[str, Any]] = []
    theater_stats: Dict[str, Any] = {}
    if only_set and OUT_CANDS_JSON.exists() and OUT_STATS_JSON.exists():
        prev_c = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8")).get("candidates", [])
        prev_s = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8")).get("theaters", {})
        all_cands = [c for c in prev_c if c.get("theater") not in only_set]
        theater_stats = {k: v for k, v in prev_s.items() if k not in only_set}

    for th, _, _ in pools_and_targets:
        if only_set and th not in only_set:
            continue
        cands, stats = run_theater(
            theater=th,
            zones=selected_by_th[th],
            prior_pts=prior_pts,
            cal=cal,
            max_forward=args.max_per_theater,
            max_per_zone=2,
            workers=args.workers,
        )
        all_cands.extend(cands)
        theater_stats[th] = stats

    export_outputs(all_cands, theater_stats, time.time() - t_start)


if __name__ == "__main__":
    main()
