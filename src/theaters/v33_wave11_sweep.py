"""CHTHONOS v3.3 ("Operation Half-Thousand") — Wave 11 High-Yield Multi-Continent Discovery Sweep.

Pushes CHTHONOS past the 500+ km² milestone across 4 proven goldmine theaters using 800-series IDs:
  1. MENA_ARID        (32 fresh crisp basalt harraat tiles, ~25.9 km², CHT-MENA-801.., cap top 20 Tier-1)
     - 16 fresh Saudi Arabia tiles (z=17/18): Harrat Khaybar, Harrat Ithnayn, Harrat Uwayrid, AlUla
       (hunting monumental basalt keyhole funerary pendants like CHT-MENA-711, desert kites, Mustatils)
     - 16 fresh Jordan z=18 tiles: Ruwayshid, Qasr Burqu, Wisad Pools, Wadi Qattafi, Jabal Qurma
     - placeholder_frac == 0.0, slope <= 6.5 deg, ExG <= 0.008, S1 RTC SAR + COP-DEM
  2. NETHERLANDS_AHN4 (20 fresh dead-flat 0.5m PDOK AHN4 tiles, ~6.6 km², CHT-NL-801.., cap top 10 Tier-1)
     - Veluwe (Speulderbos, Vierhouten, Planken Wambuis, Deelerwoud, Kootwijk), Drenthe,
       Utrechtse Heuvelrug, Noord-Brabant (--flat-isolated --barrow-strict, slope <= 5.5 deg)
  3. UK_ENGLAND_LIDAR (16 fresh flat 1m EA DTM tiles, ~10.2 km², CHT-UK-801.., cap top 8 Tier-1)
     - New Forest open heaths, Dorset Purbeck/Wareham heaths, Salisbury Plain / Cranborne Chase,
       North York Moors (--flat-isolated --barrow-strict, slope <= 6.5 deg, avoiding quarries/WWII airfields)
  4. US_3DEP_LIDAR    (16 fresh live-verified PC 3dep-lidar-dtm flat terrace & mesa tiles, ~15.8 km²,
                       CHT-US-801.., cap top 8 Tier-1)
     - Alabama Black Warrior/Tombigbee, Indiana White/Wabash, Illinois Cahokia/Kincaid,
       Tennessee Pinson/Shiloh, Wisconsin Aztalan, New Mexico Chaco/San Juan flat mesa tops
     - --flat-isolated --barrow-strict, slope <= 7.5 deg, zero water bodies, zero AR Mima-mounds

Strict Safeguards:
  - >= 500 m spatial clearance from ALL prior v1.0-v3.2 tiles & candidates (>= 1050 m tile centers).
  - Locked data/validation/frozen_gates.json strict Tier-1 Ironclad pre-filter:
      raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5,
      radial_or_ortho_score >= 0.51, osm_modern_kill == False, UNCHARTED_CANDIDATE.
  - Strict ownership: src/theaters/v33_wave11_sweep.py, data/processed/v33_wave11_*,
    data/processed/patches/CHT-*-8*.npz.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import src.core.detectors as detectors_mod
from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    _esri_placeholder_fraction,
    fetch_cop_dem,
    fetch_esri_imagery,
    fetch_nl_ahn4_dtm,
    fetch_sentinel1_sar,
    fetch_sentinel2_cropmark,
    fetch_uk_ea_dtm,
    fetch_us_3dep_dtm,
)
from src.core.detectors import (
    detect_arid_optical_structures,
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
)
from src.core.lidar_viz import compute_openness, compute_slrm, compute_svf, compute_vat_rgb
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters.global_sweep import (
    _clean_registry_block,
    _crop_centered_2d,
    _estimate_canopy_fraction,
    _estimate_cop_dem_slope_deg,
    _estimate_green_crop_fraction,
    _fetch_valid_optical,
    _has_water_body,
    _is_esri_placeholder,
)
from src.theaters.v2_expansion_sweep import get_mena_wave4_zones, get_us_wave4_zones
from src.theaters.v21_deep_eu_sweep import (
    _compute_canopy_metrics,
    _crop_s2_patch,
    _extract_lidar_patch,
    _fetch_candidate_optical,
    _passes_v21_gate,
    _priority_rank,
)
from src.theaters.v21_deep_mena_us_sweep import (
    _veg_exg_metric,
    get_mena_jordan_pool,
    get_mena_saudi_pool,
    get_us_wave5_pool,
)
from src.theaters.v31_mena_sweep import (
    get_mena_wave9_jordan_pool,
    get_mena_wave9_saudi_pool,
)
from src.theaters.v32_wave10_sweep import (
    build_mena_jordan_pool as get_mena_wave10_jordan_pool,
    build_mena_saudi_pool as get_mena_wave10_saudi_pool,
    build_nl_wave10_pool,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "patches"
RUNS_DIR = DATA_DIR / "v33_wave11_runs"
OUT_CANDS_JSON = DATA_DIR / "v33_wave11_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v33_wave11_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v33_wave11_stats.json"

WAVE_TAG = "v3.3_half_thousand_wave11"
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0

ALL_THEATERS = (
    "MENA_ARID",
    "NETHERLANDS_AHN4",
    "UK_ENGLAND_LIDAR",
    "US_3DEP_LIDAR",
)

THEATER_PREFIX = {
    "MENA_ARID": "CHT-MENA",
    "NETHERLANDS_AHN4": "CHT-NL",
    "UK_ENGLAND_LIDAR": "CHT-UK",
    "US_3DEP_LIDAR": "CHT-US",
}

THEATER_CAP = {
    "MENA_ARID": 20,
    "NETHERLANDS_AHN4": 10,
    "UK_ENGLAND_LIDAR": 8,
    "US_3DEP_LIDAR": 8,
}

THEATER_TARGET_TILES = {
    "MENA_ARID": 32,
    "NETHERLANDS_AHN4": 20,
    "UK_ENGLAND_LIDAR": 16,
    "US_3DEP_LIDAR": 16,
}

THEATER_LIDAR_SOURCE = {
    "NETHERLANDS_AHN4": "PDOK_AHN4_0.5m_DTM",
    "UK_ENGLAND_LIDAR": "EA_1m_DTM",
    "US_3DEP_LIDAR": "USGS_3DEP_1m_DTM",
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Comprehensive Prior Exclusion Index (>= 500 m Hard Guard across v1.0-v3.2)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all prior v1.0-v3.2 JSON files & hardcoded pools."""
    pts: List[Tuple[float, float]] = []
    seen = set()

    def _add(lat: float, lon: float) -> None:
        if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
            k = (round(lat, 5), round(lon, 5))
            if k not in seen:
                seen.add(k)
                pts.append((lat, lon))

    def _walk(obj: Any) -> None:
        if isinstance(obj, list):
            for item in obj:
                _walk(item)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    _add(float(obj["lat"]), float(obj["lon"]))
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v)

    for fp in sorted(DATA_DIR.rglob("*.json")):
        if fp.name.startswith("v33_wave11") or "v33_wave11_runs" in fp.parts:
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass

    # Include hardcoded prior pools as extra defense-in-depth
    for z in (
        get_mena_wave4_zones()
        + get_us_wave4_zones()
        + get_mena_jordan_pool()
        + get_mena_saudi_pool()
        + get_us_wave5_pool()
        + get_mena_wave9_jordan_pool()
        + get_mena_wave9_saudi_pool()
        + get_mena_wave10_jordan_pool()
        + get_mena_wave10_saudi_pool()
        + build_nl_wave10_pool()
    ):
        _add(float(z["lat"]), float(z["lon"]))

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


def _save_patch_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


# ---------------------------------------------------------------------------
# 1. MENA_ARID Pools (16 Saudi z=17/18 + 16 Jordan z=18 -> 32 tiles, ~25.9 km²)
# ---------------------------------------------------------------------------

def build_mena_saudi_pool() -> List[Dict[str, Any]]:
    """38 fresh Saudi Arabia basalt harraat sectors across Harrat Khaybar, Harrat Ithnayn, Harrat Uwayrid, AlUla."""
    raw = [
        # Round 1: Interleaved across 4 high-yield Saudi basalt harraat corridors
        ("W11-SA-01", "Saudi Arabia", "Harrat Ithnayn - South-Central Keyhole Pendant & Kite Plain", 26.245, 40.165),
        ("W11-SA-02", "Saudi Arabia", "Harrat Khaybar - East-Central Keyhole Pendant Shelf", 25.812, 40.218),
        ("W11-SA-03", "Saudi Arabia", "Harrat Uwayrid - North-Central Mustatil & Avenue Plateau", 26.865, 37.625),
        ("W11-SA-04", "Saudi Arabia", "AlUla East - Basalt Pendant & Kite Corridor", 26.765, 38.435),
        # Round 2
        ("W11-SA-05", "Saudi Arabia", "Harrat Ithnayn - Central-West Basalt Mustatil Field", 26.325, 40.085),
        ("W11-SA-06", "Saudi Arabia", "Harrat Khaybar - North-East Basalt Kite & Pendant Terrace", 25.985, 40.185),
        ("W11-SA-07", "Saudi Arabia", "Harrat Uwayrid - Central-West Basalt Funerary Shelf", 26.715, 37.555),
        ("W11-SA-08", "Saudi Arabia", "AlUla North-East - Basalt Mustatil & Cairn Plain", 27.015, 38.315),
        # Round 3
        ("W11-SA-09", "Saudi Arabia", "Harrat Ithnayn - North-Central Basalt Kite Corridor", 26.415, 40.195),
        ("W11-SA-10", "Saudi Arabia", "Harrat Khaybar - South-Central-East Keyhole Plain", 25.645, 40.155),
        ("W11-SA-11", "Saudi Arabia", "Harrat Uwayrid - South-East Basalt Enclosure Terrace", 26.585, 37.735),
        ("W11-SA-12", "Saudi Arabia", "AlUla South-East - Basalt Kite & Pendant Shelf", 26.645, 38.345),
        # Round 4
        ("W11-SA-13", "Saudi Arabia", "Harrat Ithnayn - East Rim Lava Mustatil & Pendant Field", 26.285, 40.295),
        ("W11-SA-14", "Saudi Arabia", "Harrat Khaybar - Central-West Basalt Kite Plateau", 25.885, 39.965),
        ("W11-SA-15", "Saudi Arabia", "Harrat Uwayrid - Far-North-West Basalt Harra Shelf", 26.915, 37.565),
        ("W11-SA-16", "Saudi Arabia", "AlUla Central-East - Basalt Funerary Avenue Plain", 26.855, 38.365),
        # Round 5
        ("W11-SA-17", "Saudi Arabia", "Harrat Ithnayn - South-West Basalt Pendant Shelf", 26.185, 40.065),
        ("W11-SA-18", "Saudi Arabia", "Harrat Khaybar - North-Central-East Lava Kite Plain", 26.075, 40.145),
        ("W11-SA-19", "Saudi Arabia", "Harrat Uwayrid - East Rim Mustatil & Kite Plain", 26.745, 37.765),
        ("W11-SA-20", "Saudi Arabia", "AlUla North-West - Basalt Stone Enclosure Terrace", 27.055, 38.145),
        # Round 6 (Reserves)
        ("W11-SA-21", "Saudi Arabia", "Harrat Ithnayn - Central-East Basalt Kite Plain", 26.365, 40.255),
        ("W11-SA-22", "Saudi Arabia", "Harrat Khaybar - East-Southeast Keyhole Pendant Field", 25.755, 40.285),
        ("W11-SA-23", "Saudi Arabia", "Harrat Uwayrid - South-Central Basalt Harra", 26.525, 37.675),
        ("W11-SA-24", "Saudi Arabia", "AlUla Far-East - Basalt Kite & Mustatil Corridor", 26.795, 38.495),
        ("W11-SA-25", "Saudi Arabia", "Harrat Ithnayn - North-West Basalt Funerary Plain", 26.465, 40.115),
        ("W11-SA-26", "Saudi Arabia", "Harrat Khaybar - South-West Basalt Pendant Terrace", 25.635, 39.945),
        ("W11-SA-27", "Saudi Arabia", "Harrat Uwayrid - West Rim Lava Enclosure Shelf", 26.665, 37.495),
        ("W11-SA-28", "Saudi Arabia", "AlUla North-Central-East - Basalt Pendant Plain", 26.925, 38.325),
        ("W11-SA-29", "Saudi Arabia", "Harrat Ithnayn - Far-North-East Basalt Kite Field", 26.525, 40.225),
        ("W11-SA-30", "Saudi Arabia", "Harrat Khaybar - Far-North-West Lava Shelf", 26.095, 39.965),
        ("W11-SA-31", "Saudi Arabia", "Harrat Uwayrid - Far-North-East Mustatil Plain", 26.945, 37.735),
        ("W11-SA-32", "Saudi Arabia", "AlUla South-Central-East - Basalt Enclosure Plain", 26.675, 38.455),
        ("W11-SA-33", "Saudi Arabia", "Harrat Ithnayn - South-East Lava Pendant Corridor", 26.155, 40.235),
        ("W11-SA-34", "Saudi Arabia", "Harrat Khaybar - Central-South-East Basalt Shelf", 25.685, 40.245),
        ("W11-SA-35", "Saudi Arabia", "Harrat Uwayrid - Central-North Basalt Kite Plain", 26.825, 37.665),
        ("W11-SA-36", "Saudi Arabia", "AlUla East-Northeast - Basalt Mustatil Field", 26.885, 38.445),
        ("W11-SA-37", "Saudi Arabia", "Harrat Khaybar - Far-East-Northeast Lava Plain", 25.935, 40.295),
        ("W11-SA-38", "Saudi Arabia", "Harrat Ithnayn - Central Basalt Keyhole Corridor", 26.295, 40.145),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "MENA_ARID",
            "country": country,
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 450,
            "area_km2": 0.81,
            "require_z18": False,  # z=18 preferred, z=17 allowed if placeholder_frac == 0.0
        }
        for zid, country, reg, lat, lon in raw
    ]


def build_mena_jordan_pool() -> List[Dict[str, Any]]:
    """38 fresh Jordanian Black Desert (Harrat al-Sham) basalt sectors across 5 goldmine corridors."""
    raw = [
        # Round 1: Interleaved across Ruwayshid, Qasr Burqu, Wisad Pools, Wadi Qattafi, Jabal Qurma
        ("W11-JO-01", "Jordan", "Harrat al-Sham - Ruwayshid Far-East Basalt Kite Plain", 32.445, 38.145),
        ("W11-JO-02", "Jordan", "Harrat al-Sham - Qasr Burqu North-East Basalt Kite Shelf", 32.725, 38.015),
        ("W11-JO-03", "Jordan", "Harrat al-Sham - Wisad Pools Far-South-East Wheel Field", 31.865, 37.645),
        ("W11-JO-04", "Jordan", "Harrat al-Sham - Wadi Qattafi South-West Basalt Mesa", 31.815, 37.345),
        ("W11-JO-05", "Jordan", "Harrat al-Sham - Jabal Qurma North-East Wheel & Cairn Plain", 31.815, 37.275),
        # Round 2
        ("W11-JO-06", "Jordan", "Harrat al-Sham - Ruwayshid South-Central-East Harra", 32.335, 38.125),
        ("W11-JO-07", "Jordan", "Harrat al-Sham - Qasr Burqu Far-West-North Kite Corridor", 32.695, 37.755),
        ("W11-JO-08", "Jordan", "Harrat al-Sham - Wisad Pools North-West Lava Plateau", 32.045, 37.455),
        ("W11-JO-09", "Jordan", "Harrat al-Sham - Wadi Qattafi East-Central Basalt Plain", 31.885, 37.455),
        ("W11-JO-10", "Jordan", "Harrat al-Sham - Jabal Qurma Far-South-West Basalt Shelf", 31.685, 37.205),
        # Round 3
        ("W11-JO-11", "Jordan", "Harrat al-Sham - Ruwayshid North-East Basalt Kite Field", 32.525, 38.135),
        ("W11-JO-12", "Jordan", "Harrat al-Sham - Qasr Burqu South-West Basalt Wheel Shelf", 32.545, 37.795),
        ("W11-JO-13", "Jordan", "Harrat al-Sham - Wisad Pools Far-East Basalt Wheel Plain", 31.975, 37.715),
        ("W11-JO-14", "Jordan", "Harrat al-Sham - Wadi Qattafi North-West Basalt Harra", 31.935, 37.265),
        ("W11-JO-15", "Jordan", "Harrat al-Sham - Jabal Qurma South-Central-East Cairn Field", 31.725, 37.385),
        # Round 4
        ("W11-JO-16", "Jordan", "Harrat al-Sham - Ruwayshid Central-South Basalt Shelf", 32.275, 37.995),
        ("W11-JO-17", "Jordan", "Harrat al-Sham - Qasr Burqu Far-North-West Kite Plain", 32.785, 37.845),
        ("W11-JO-18", "Jordan", "Harrat al-Sham - Wisad Pools Far-North Basalt Terrace", 32.115, 37.595),
        ("W11-JO-19", "Jordan", "Harrat al-Sham - Wadi Qattafi Far-South-East Basalt Plain", 31.765, 37.455),
        ("W11-JO-20", "Jordan", "Harrat al-Sham - Jabal Qurma West-Central Basalt Enclosure", 31.785, 37.185),
        # Round 5 (Reserves)
        ("W11-JO-21", "Jordan", "Harrat al-Sham - Ruwayshid West-Northwest Harra Plain", 32.465, 37.925),
        ("W11-JO-22", "Jordan", "Harrat al-Sham - Qasr Burqu East-Southeast Kite Corridor", 32.575, 38.075),
        ("W11-JO-23", "Jordan", "Harrat al-Sham - Wisad Pools South-West Basalt Wheel Shelf", 31.865, 37.485),
        ("W11-JO-24", "Jordan", "Harrat al-Sham - Wadi Qattafi Central-North Lava Plain", 31.985, 37.395),
        ("W11-JO-25", "Jordan", "Harrat al-Sham - Jabal Qurma Far-South Basalt Harra", 31.665, 37.285),
        ("W11-JO-26", "Jordan", "Harrat al-Sham - Ruwayshid Far-South-East Basalt Plain", 32.255, 38.115),
        ("W11-JO-27", "Jordan", "Harrat al-Sham - Qasr Burqu North-Central-West Harra", 32.735, 37.815),
        ("W11-JO-28", "Jordan", "Harrat al-Sham - Wisad Pools East-Northeast Wheel Plain", 32.045, 37.735),
        ("W11-JO-29", "Jordan", "Harrat al-Sham - Wadi Qattafi West-Southwest Lava Shelf", 31.855, 37.255),
        ("W11-JO-30", "Jordan", "Harrat al-Sham - Jabal Qurma East-Southeast Wheel Field", 31.745, 37.415),
        ("W11-JO-31", "Jordan", "Harrat al-Sham - Ruwayshid North-Central-West Kite Plain", 32.545, 37.995),
        ("W11-JO-32", "Jordan", "Harrat al-Sham - Qasr Burqu Far-East-Northeast Harra", 32.645, 38.095),
        ("W11-JO-33", "Jordan", "Harrat al-Sham - Wisad Pools Central-South Basalt Shelf", 31.835, 37.575),
        ("W11-JO-34", "Jordan", "Harrat al-Sham - Wadi Qattafi Far-North-East Lava Plain", 32.015, 37.345),
        ("W11-JO-35", "Jordan", "Harrat al-Sham - Jabal Qurma North-West-Central Harra", 31.855, 37.215),
        ("W11-JO-36", "Jordan", "Harrat al-Sham - Ruwayshid South-West-Central Kite Field", 32.325, 37.905),
        ("W11-JO-37", "Jordan", "Harrat al-Sham - Qasr Burqu Far-South-West Basalt Plain", 32.495, 37.815),
        ("W11-JO-38", "Jordan", "Harrat al-Sham - Wisad Pools Far-West-Northwest Shelf", 32.025, 37.425),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "MENA_ARID",
            "country": country,
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 450,
            "area_km2": 0.81,
            "require_z18": True,
        }
        for zid, country, reg, lat, lon in raw
    ]


# ---------------------------------------------------------------------------
# 2. NETHERLANDS_AHN4 Pool (20 dead-flat 0.5m tiles, ~6.6 km², slope <= 5.5°)
#    Veluwe (Speulderbos, Vierhouten, Planken Wambuis, Deelerwoud, Kootwijk),
#    Drenthe, Utrechtse Heuvelrug, Noord-Brabant
# ---------------------------------------------------------------------------

def build_nl_wave11_pool() -> List[Dict[str, Any]]:
    """44 fresh dead-flat 0.5m PDOK AHN4 zones across Veluwe, Drenthe, Utrechtse Heuvelrug, Noord-Brabant."""
    specs = [
        # Round 1: Interleaved across Veluwe (5 sub-forests), Drenthe, Utrechtse Heuvelrug, Noord-Brabant
        ("W11-NL01", "Gelderland — Veluwe (Speulderbos North-West)", "Veluwe Deep Beech & Pine", 52.278, 5.662),
        ("W11-NL02", "Gelderland — Veluwe (Deelerwoud Central)", "Veluwe Deep Beech & Pine", 52.088, 5.915),
        ("W11-NL03", "Drenthe — Boswachterij Gieten-Borger West", "Drenthe Glacial Plateau", 52.955, 6.725),
        ("W11-NL04", "Utrecht — Utrechtse Heuvelrug (Bornia / Driebergen)", "Utrechtse Heuvelrug Pine", 52.072, 5.265),
        ("W11-NL05", "Noord-Brabant — Stippelberg / Bakel Woods", "Noord-Brabant Coversand Woods", 51.515, 5.795),
        # Round 2
        ("W11-NL06", "Gelderland — Veluwe (Vierhouten East-Southeast)", "Veluwe Deep Beech & Pine", 52.318, 5.885),
        ("W11-NL07", "Gelderland — Veluwe (Planken Wambuis South-West)", "Veluwe Deep Beech & Pine", 52.048, 5.755),
        ("W11-NL08", "Drenthe — Boswachterij Schoonloo North", "Drenthe Glacial Plateau", 52.912, 6.685),
        ("W11-NL09", "Utrecht — Utrechtse Heuvelrug (Woudenberg / Henschoten)", "Utrechtse Heuvelrug Pine", 52.078, 5.375),
        ("W11-NL10", "Noord-Brabant — Strabrechtse Heide / Heeze Woods", "Noord-Brabant Coversand Woods", 51.395, 5.595),
        # Round 3
        ("W11-NL11", "Gelderland — Veluwe (Kootwijk South-West Woods)", "Veluwe Deep Beech & Pine", 52.162, 5.725),
        ("W11-NL12", "Gelderland — Veluwe (Deelerwoud North-West)", "Veluwe Deep Beech & Pine", 52.112, 5.885),
        ("W11-NL13", "Drenthe — Dwingelderveld North-East Woods", "Drenthe Glacial Plateau", 52.825, 6.455),
        ("W11-NL14", "Utrecht — Utrechtse Heuvelrug (Kwintelooijen / Veenendaal)", "Utrechtse Heuvelrug Pine", 51.998, 5.505),
        ("W11-NL15", "Noord-Brabant — Oisterwijkse Bossen / Kampina", "Noord-Brabant Coversand Woods", 51.568, 5.225),
        # Round 4
        ("W11-NL16", "Gelderland — Veluwe (Speulderbos South-West / Garderen)", "Veluwe Deep Beech & Pine", 52.232, 5.655),
        ("W11-NL17", "Gelderland — Veluwe (Vierhouten North-West / Nunspeet)", "Veluwe Deep Beech & Pine", 52.358, 5.805),
        ("W11-NL18", "Drenthe — Boswachterij Anloo / Schipborg", "Drenthe Glacial Plateau", 53.045, 6.685),
        ("W11-NL19", "Utrecht — Utrechtse Heuvelrug (Den Treek / Leusden)", "Utrechtse Heuvelrug Pine", 52.115, 5.345),
        ("W11-NL20", "Noord-Brabant — Loonse en Drunense Duinen East Woods", "Noord-Brabant Coversand Woods", 51.648, 5.145),
        # Round 5
        ("W11-NL21", "Gelderland — Veluwe (Planken Wambuis North-West / Ede)", "Veluwe Deep Beech & Pine", 52.082, 5.735),
        ("W11-NL22", "Gelderland — Veluwe (Kootwijk East / Radio Kootwijk)", "Veluwe Deep Beech & Pine", 52.172, 5.835),
        ("W11-NL23", "Drenthe — Boswachterij Exloo North", "Drenthe Glacial Plateau", 52.905, 6.845),
        ("W11-NL24", "Utrecht — Utrechtse Heuvelrug (Bilthoven / Ridderoord)", "Utrechtse Heuvelrug Pine", 52.155, 5.195),
        ("W11-NL25", "Noord-Brabant — Herperduin / Maashorst Woods", "Noord-Brabant Coversand Woods", 51.745, 5.615),
        # Round 6 (Reserves)
        ("W11-NL26", "Gelderland — Veluwe (Deelerwoud South-East / Schaarsbergen)", "Veluwe Deep Beech & Pine", 52.055, 5.915),
        ("W11-NL27", "Gelderland — Veluwe (Speulderbos East / Solsche Gat)", "Veluwe Deep Beech & Pine", 52.265, 5.735),
        ("W11-NL28", "Drenthe — Boswachterij Norg / Langelo", "Drenthe Glacial Plateau", 53.075, 6.445),
        ("W11-NL29", "Utrecht — Utrechtse Heuvelrug (Prattenburg / Elst)", "Utrechtse Heuvelrug Pine", 51.992, 5.565),
        ("W11-NL30", "Noord-Brabant — Wouwse Plantage / Bergen op Zoom", "Noord-Brabant Coversand Woods", 51.475, 4.375),
        ("W11-NL31", "Gelderland — Veluwe (Vierhouten South-West / Leuvenum)", "Veluwe Deep Beech & Pine", 52.312, 5.735),
        ("W11-NL32", "Gelderland — Veluwe (Kootwijk North / Uddelermeer)", "Veluwe Deep Beech & Pine", 52.225, 5.755),
        ("W11-NL33", "Drenthe — Boswachterij Oosterhesselen / Klencke", "Drenthe Glacial Plateau", 52.765, 6.725),
        ("W11-NL34", "Utrecht — Utrechtse Heuvelrug (Maartensdijk / Hollandsche Rading)", "Utrechtse Heuvelrug Pine", 52.185, 5.195),
        ("W11-NL35", "Noord-Brabant — Rucphense Bossen", "Noord-Brabant Coversand Woods", 51.495, 4.565),
        ("W11-NL36", "Gelderland — Veluwe (Planken Wambuis East / Harskamp)", "Veluwe Deep Beech & Pine", 52.115, 5.775),
        ("W11-NL37", "Drenthe — Boswachterij Berkenheuvel / Diever", "Drenthe Glacial Plateau", 52.865, 6.295),
        ("W11-NL38", "Noord-Brabant — Vresselse Bos / Sint-Oedenrode", "Noord-Brabant Coversand Woods", 51.545, 5.495),
        ("W11-NL39", "Gelderland — Veluwe (Deelerwoud East / Loenen)", "Veluwe Deep Beech & Pine", 52.115, 5.965),
        ("W11-NL40", "Drenthe — Boswachterij Hooghalen East", "Drenthe Glacial Plateau", 52.925, 6.625),
        ("W11-NL41", "Noord-Brabant — Bedafse Bergen / Uden Woods", "Noord-Brabant Coversand Woods", 51.675, 5.565),
        ("W11-NL42", "Gelderland — Veluwe (Epe / Tongeren Woods)", "Veluwe Deep Beech & Pine", 52.355, 5.905),
        ("W11-NL43", "Drenthe — Boswachterij Ruinen West", "Drenthe Glacial Plateau", 52.775, 6.345),
        ("W11-NL44", "Noord-Brabant — Geelders / Boxtel Woods", "Noord-Brabant Coversand Woods", 51.595, 5.385),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "NETHERLANDS_AHN4",
            "country": "Netherlands",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 288.0,  # ~0.332 km²/tile -> 20 tiles = ~6.64 km²
            "res_m": 0.5,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_pine_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# 3. UK_ENGLAND_LIDAR Pool (16 flat 1m EA DTM tiles, ~10.2 km², slope <= 6.5°)
#    New Forest open heaths, Dorset Purbeck/Wareham heaths,
#    Salisbury Plain / Cranborne Chase, North York Moors
#    (strictly avoiding quarries, gravel pits, and WWII airfields!)
# ---------------------------------------------------------------------------

def build_uk_wave11_pool() -> List[Dict[str, Any]]:
    """38 fresh flat 1m EA DTM zones across New Forest, Dorset Heaths, Salisbury Plain / Cranborne Chase, North York Moors."""
    # (zone_id, region, corridor, lat, lon, deep_wood, open_plat, landcover)
    specs = [
        # Round 1: Interleaved across 4 goldmine English heath/downland corridors
        ("W11-UK01", "Hampshire — New Forest (Bratley / Ridley Plain Heath)", "New Forest Open Heath", 50.875, -1.675, False, True, "flat_heath_downland"),
        ("W11-UK02", "Dorset — Wareham / Morden Bog Heath", "Dorset Purbeck/Wareham Heath", 50.735, -2.145, False, True, "flat_heath_downland"),
        ("W11-UK03", "Wiltshire — Salisbury Plain (Shrewton / Orcheston Down)", "Salisbury Plain Chalk Down", 51.215, -1.915, False, True, "flat_heath_downland"),
        ("W11-UK04", "North Yorkshire — North York Moors (Wheeldale / Goathland Moor)", "North York Moors Plateau", 54.385, -0.745, False, True, "flat_heath_downland"),
        # Round 2
        ("W11-UK05", "Hampshire — New Forest (Matley / Denny Heath)", "New Forest Open Heath", 50.865, -1.525, False, True, "flat_heath_downland"),
        ("W11-UK06", "Dorset — Purbeck (Stoborough / Hartland Moor Heath)", "Dorset Purbeck/Wareham Heath", 50.665, -2.075, False, True, "flat_heath_downland"),
        ("W11-UK07", "Dorset/Wilts — Cranborne Chase (Gussage / Handley Down)", "Cranborne Chase Chalk Down", 50.935, -2.015, False, True, "flat_heath_downland"),
        ("W11-UK08", "North Yorkshire — North York Moors (Levisham / Lockton Moor)", "North York Moors Plateau", 54.315, -0.715, False, True, "flat_heath_downland"),
        # Round 3
        ("W11-UK09", "Hampshire — New Forest (Setley / Sway Open Heath)", "New Forest Open Heath", 50.795, -1.585, False, True, "flat_heath_downland"),
        ("W11-UK10", "Dorset — Wareham Forest (Decoy Heath / Gore Heath)", "Dorset Purbeck/Wareham Heath", 50.725, -2.105, True, True, "ancient_forest_canopy"),
        ("W11-UK11", "Wiltshire — Salisbury Plain (Chitterne / Codford Down)", "Salisbury Plain Chalk Down", 51.185, -2.025, False, True, "flat_heath_downland"),
        ("W11-UK12", "North Yorkshire — North York Moors (Glaisdale / Egton High Moor)", "North York Moors Plateau", 54.415, -0.825, False, True, "flat_heath_downland"),
        # Round 4
        ("W11-UK13", "Hampshire — New Forest (Rockford / Ibsley Common Heath)", "New Forest Open Heath", 50.885, -1.755, False, True, "flat_heath_downland"),
        ("W11-UK14", "Dorset — Purbeck (Arne / Slepe Heath)", "Dorset Purbeck/Wareham Heath", 50.695, -2.045, False, True, "flat_heath_downland"),
        ("W11-UK15", "Dorset/Wilts — Cranborne Chase (Pentridge / Martin Down)", "Cranborne Chase Chalk Down", 50.965, -1.935, False, True, "flat_heath_downland"),
        ("W11-UK16", "North Yorkshire — North York Moors (Rosedale / Rudland Rigg)", "North York Moors Plateau", 54.355, -0.965, False, True, "flat_heath_downland"),
        # Round 5
        ("W11-UK17", "Hampshire — New Forest (Cadnam / Nomansland Heath)", "New Forest Open Heath", 50.945, -1.625, False, True, "flat_heath_downland"),
        ("W11-UK18", "Dorset — Winfrith / Tadnoll Heath", "Dorset Purbeck/Wareham Heath", 50.675, -2.275, False, True, "flat_heath_downland"),
        ("W11-UK19", "Wiltshire — Salisbury Plain (Netheravon / Enford Down)", "Salisbury Plain Chalk Down", 51.245, -1.825, False, True, "flat_heath_downland"),
        ("W11-UK20", "North Yorkshire — North York Moors (Sneaton / Hawsker High Moor)", "North York Moors Plateau", 54.425, -0.635, False, True, "flat_heath_downland"),
        # Round 6 (Reserves)
        ("W11-UK21", "Hampshire — New Forest (Longcross / Janesmoor Plain)", "New Forest Open Heath", 50.905, -1.635, False, True, "flat_heath_downland"),
        ("W11-UK22", "Dorset — Studland / Godlingston Heath", "Dorset Purbeck/Wareham Heath", 50.645, -1.965, False, True, "flat_heath_downland"),
        ("W11-UK23", "Wiltshire — Salisbury Plain (Collingbourne / Tidworth Down)", "Salisbury Plain Chalk Down", 51.275, -1.695, False, True, "flat_heath_downland"),
        ("W11-UK24", "North Yorkshire — North York Moors (Westerdale / Commondale Moor)", "North York Moors Plateau", 54.465, -0.985, False, True, "flat_heath_downland"),
        ("W11-UK25", "Hampshire — New Forest (Bramshaw / Brook Wooded Heath)", "New Forest Open Heath", 50.935, -1.635, True, True, "ancient_forest_canopy"),
        ("W11-UK26", "Dorset — Holt Heath / Verwood Common", "Dorset Purbeck/Wareham Heath", 50.835, -1.915, False, True, "flat_heath_downland"),
        ("W11-UK27", "Dorset/Wilts — Cranborne Chase (Bowerchalke / Ebbesbourne Down)", "Cranborne Chase Chalk Down", 51.005, -1.975, False, True, "flat_heath_downland"),
        ("W11-UK28", "North Yorkshire — North York Moors (Allerston / Wykeham High Moor)", "North York Moors Plateau", 54.295, -0.625, False, True, "flat_heath_downland"),
        ("W11-UK29", "Hampshire — New Forest (Blackfield / Dibden Heath)", "New Forest Open Heath", 50.845, -1.435, False, True, "flat_heath_downland"),
        ("W11-UK30", "Dorset — Parley Common / Hurn Heath", "Dorset Purbeck/Wareham Heath", 50.795, -1.865, False, True, "flat_heath_downland"),
        ("W11-UK31", "Wiltshire — Salisbury Plain (West Lavington / Gore Cross Down)", "Salisbury Plain Chalk Down", 51.255, -1.985, False, True, "flat_heath_downland"),
        ("W11-UK32", "North Yorkshire — North York Moors (Bransdale / Farndale Moor)", "North York Moors Plateau", 54.385, -1.035, False, True, "flat_heath_downland"),
        ("W11-UK33", "Hampshire — New Forest (Linwood / High Corner Heath)", "New Forest Open Heath", 50.875, -1.725, False, True, "flat_heath_downland"),
        ("W11-UK34", "Dorset — Black Heath / Bere Regis Woods", "Dorset Purbeck/Wareham Heath", 50.745, -2.205, True, True, "ancient_forest_canopy"),
        ("W11-UK35", "Wiltshire — Salisbury Plain (Upavon / Pewsey Down)", "Salisbury Plain Chalk Down", 51.295, -1.795, False, True, "flat_heath_downland"),
        ("W11-UK36", "North Yorkshire — North York Moors (Kildale / Baysdale Moor)", "North York Moors Plateau", 54.465, -1.045, False, True, "flat_heath_downland"),
        ("W11-UK37", "Dorset/Wilts — Cranborne Chase (Tollard Royal / Ashmore Down)", "Cranborne Chase Chalk Down", 50.955, -2.115, False, True, "flat_heath_downland"),
        ("W11-UK38", "Hampshire — New Forest (Ocknell / Stoney Cross Plain)", "New Forest Open Heath", 50.905, -1.665, False, True, "flat_heath_downland"),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "UK_ENGLAND_LIDAR",
            "country": "United Kingdom",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 400.0,  # ~0.64 km²/tile -> 16 tiles = ~10.24 km²
            "res_m": 1.0,
            "deep_woodland_interior": wood,
            "open_plateau": plat,
            "landcover": lc,
        }
        for zid, reg, corr, lat, lon, wood, plat, lc in specs
    ]


# ---------------------------------------------------------------------------
# 4. US_3DEP_LIDAR Pool (16 live-verified PC 3dep-lidar-dtm flat terrace & mesa tiles,
#    ~15.8 km², slope <= 7.5°, zero water bodies, zero AR Mima-mound plantations!)
# ---------------------------------------------------------------------------

def build_us_wave11_pool() -> List[Dict[str, Any]]:
    """42 fresh US 3DEP flat wooded river-terrace & mesa tiles across AL, IN, IL, TN, WI, NM (zero AR!)."""
    raw = [
        # Round 1: Interleaved across all 6 proven US corridors
        ("W11-US-01", "Alabama — Black Warrior River / Fosters South Wooded Terrace", "Alabama Black Warrior/Tombigbee", 33.085, -87.665),
        ("W11-US-02", "Indiana — White River / Noblesville North Wooded Terrace", "Indiana White/Wabash", 40.085, -86.015),
        ("W11-US-03", "Illinois — American Bottom / Edwardsville West Terrace", "Illinois Cahokia/Kincaid", 38.795, -90.025),
        ("W11-US-04", "Tennessee — Forked Deer / Pinson South-West Wooded Terrace", "Tennessee Pinson/Shiloh", 35.425, -88.725),
        ("W11-US-05", "Wisconsin — Crawfish River / Waterloo East Wooded Terrace", "Wisconsin Aztalan", 43.185, -88.945),
        ("W11-US-06", "New Mexico — Chaco / Pueblo Pintado West Flat Mesa Top", "New Mexico Chaco/San Juan", 35.975, -107.685),
        # Round 2
        ("W11-US-07", "Alabama — Black Warrior River / Moundville South-East Terrace", "Alabama Black Warrior/Tombigbee", 32.945, -87.585),
        ("W11-US-08", "Indiana — Wabash River / Mount Vernon West Wooded Terrace", "Indiana White/Wabash", 37.945, -87.985),
        ("W11-US-09", "Illinois — Kincaid / Golconda South Wooded Terrace", "Illinois Cahokia/Kincaid", 37.245, -88.495),
        ("W11-US-10", "Tennessee — Tennessee River / Crump North Wooded Terrace", "Tennessee Pinson/Shiloh", 35.245, -88.335),
        ("W11-US-11", "Wisconsin — Rock River / Fort Atkinson West Terrace", "Wisconsin Aztalan", 42.915, -88.915),
        ("W11-US-12", "New Mexico — San Juan / Aztec South Flat Mesa Bench", "New Mexico Chaco/San Juan", 36.755, -107.985),
        # Round 3
        ("W11-US-13", "Alabama — Tombigbee River / Demopolis North-West Terrace", "Alabama Black Warrior/Tombigbee", 32.565, -87.915),
        ("W11-US-14", "Indiana — White River / Anderson West Wooded Terrace", "Indiana White/Wabash", 40.105, -85.755),
        ("W11-US-15", "Illinois — American Bottom / Troy West Loess Terrace", "Illinois Cahokia/Kincaid", 38.725, -89.945),
        ("W11-US-16", "Tennessee — Forked Deer / Jackson South-East Wooded Terrace", "Tennessee Pinson/Shiloh", 35.555, -88.715),
        ("W11-US-17", "Wisconsin — Crawfish River / Lake Mills East Terrace", "Wisconsin Aztalan", 43.095, -88.855),
        ("W11-US-18", "New Mexico — Chaco / Crownpoint North Flat Mesa Top", "New Mexico Chaco/San Juan", 35.845, -108.115),
        # Round 4
        ("W11-US-19", "Alabama — Black Warrior River / Sawyerville Wooded Terrace", "Alabama Black Warrior/Tombigbee", 32.745, -87.765),
        ("W11-US-20", "Indiana — Wabash River / Poseyville South Terrace", "Indiana White/Wabash", 38.125, -87.845),
        ("W11-US-21", "Illinois — Kincaid / New Liberty East Wooded Terrace", "Illinois Cahokia/Kincaid", 37.165, -88.445),
        ("W11-US-22", "Tennessee — Tennessee River / Adamsville East Terrace", "Tennessee Pinson/Shiloh", 35.225, -88.365),
        ("W11-US-23", "Wisconsin — Rock River / Johnson Creek North Terrace", "Wisconsin Aztalan", 43.115, -88.765),
        ("W11-US-24", "New Mexico — San Juan / Farmington South Flat Mesa Top", "New Mexico Chaco/San Juan", 36.645, -108.195),
        # Round 5 (Reserves)
        ("W11-US-25", "Alabama — Tombigbee River / Aliceville South Terrace", "Alabama Black Warrior/Tombigbee", 33.065, -88.165),
        ("W11-US-26", "Indiana — White River / Perkinsville Wooded Terrace", "Indiana White/Wabash", 40.135, -85.865),
        ("W11-US-27", "Illinois — American Bottom / Waterloo North Loess Terrace", "Illinois Cahokia/Kincaid", 38.395, -90.165),
        ("W11-US-28", "Tennessee — Forked Deer / Henderson West Wooded Terrace", "Tennessee Pinson/Shiloh", 35.435, -88.685),
        ("W11-US-29", "Wisconsin — Crawfish River / Reeseville South Terrace", "Wisconsin Aztalan", 43.255, -88.855),
        ("W11-US-30", "New Mexico — Chaco / Nageezi South Flat Mesa Bench", "New Mexico Chaco/San Juan", 36.195, -107.765),
        ("W11-US-31", "Alabama — Black Warrior River / Greensboro West Terrace", "Alabama Black Warrior/Tombigbee", 32.705, -87.715),
        ("W11-US-32", "Indiana — Wabash River / Vincennes South Wooded Terrace", "Indiana White/Wabash", 38.615, -87.545),
        ("W11-US-33", "Illinois — Kincaid / Hamletsburg North Wooded Terrace", "Illinois Cahokia/Kincaid", 37.145, -88.415),
        ("W11-US-34", "Tennessee — Tennessee River / Pickwick North Terrace", "Tennessee Pinson/Shiloh", 35.095, -88.245),
        ("W11-US-35", "Wisconsin — Rock River / Watertown South Wooded Terrace", "Wisconsin Aztalan", 43.145, -88.725),
        ("W11-US-36", "New Mexico — Chaco / Lybrook West Flat Mesa Top", "New Mexico Chaco/San Juan", 36.165, -107.615),
        ("W11-US-37", "Alabama — Tombigbee River / Boligee North Wooded Terrace", "Alabama Black Warrior/Tombigbee", 32.795, -88.025),
        ("W11-US-38", "Indiana — White River / Martinsville West Wooded Terrace", "Indiana White/Wabash", 39.425, -86.495),
        ("W11-US-39", "Illinois — American Bottom / Columbia South Loess Terrace", "Illinois Cahokia/Kincaid", 38.415, -90.215),
        ("W11-US-40", "Tennessee — Forked Deer / Medon East Wooded Terrace", "Tennessee Pinson/Shiloh", 35.445, -88.815),
        ("W11-US-41", "Wisconsin — Rock River / Edgerton East Wooded Terrace", "Wisconsin Aztalan", 42.835, -89.015),
        ("W11-US-42", "New Mexico — San Juan / Blanco South Flat Mesa Top", "New Mexico Chaco/San Juan", 36.665, -107.825),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "US_3DEP_LIDAR",
            "country": "United States",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 500.0,  # ~1.0 km²/tile -> 16 tiles = ~15.8-16.0 km²
            "res_m": 1.0,
            "area_km2": 1.0,
        }
        for zid, reg, corr, lat, lon in raw
    ]


# ---------------------------------------------------------------------------
# Strict US Wave 11 Flat-Isolated + Barrow-Strict Positive-Relief Gate (slope <= 7.5°)
# ---------------------------------------------------------------------------

def _passes_us_wave11_gate(
    det: Dict[str, Any],
    dtm: np.ndarray,
    slrm: np.ndarray,
    px_m: float,
) -> bool:
    """Strict --flat-isolated --barrow-strict positive-relief convex mound/platform gate (slope <= 7.5°)."""
    morph = str(det.get("morphology", ""))
    if morph == "linear_earthwork":
        return False

    mf = det.get("meta_features", {}) or {}
    is_rect_v2 = bool(det.get("_from_rect_v2", False)) or ("rect" in str(mf.get("detector", "")).lower())
    dipole = str(mf.get("dipole_sign", "positive")).lower()
    if (not is_rect_v2) and ("negative" in dipole):
        return False

    slope = float(det.get("mean_slope_deg", 0.0))
    relief = float(det.get("relief_amplitude_cm", 0.0))
    diam = float(det.get("diameter_or_length_m", 0.0))
    sym = float(det.get("radial_or_ortho_score", 0.0))
    az = float(det.get("azimuth_coverage", sym))
    tile_mad = float(det.get("tile_mad_cm", 0.0))

    if slope > 7.5 or tile_mad > 14.5:
        return False
    if relief < 18.0 or relief > 200.0:
        return False

    r, c = int(det["row"]), int(det["col"])
    h, w = slrm.shape
    rad_px = max(4, int(round((diam * 0.5) / px_m)))
    margin_px = max(46, int(round(0.95 * diam / px_m)))
    if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
        return False

    ctx_px = max(rad_px + 6, int(round(60.0 / px_m)))
    r0, r1 = max(0, r - ctx_px), min(h, r + ctx_px + 1)
    c0, c1 = max(0, c - ctx_px), min(w, c + ctx_px + 1)
    dtm_sub = dtm[r0:r1, c0:c1]
    if np.sum(np.isfinite(dtm_sub)) < 25:
        return False
    elev_span = float(np.nanpercentile(dtm_sub, 98) - np.nanpercentile(dtm_sub, 2))
    if elev_span > 12.0:
        return False

    fp_px = max(8, int(round(rad_px * 2.40)))
    fr0, fr1 = max(0, r - fp_px), min(h, r + fp_px + 1)
    fc0, fc1 = max(0, c - fp_px), min(w, c + fp_px + 1)
    slrm_fp = slrm[fr0:fr1, fc0:fc1]
    if np.sum(np.isfinite(slrm_fp)) < 20:
        return False

    yy, xx = np.ogrid[fr0 - r : fr1 - r, fc0 - c : fc1 - c]
    rr = np.hypot(yy, xx)

    inner_fp = slrm_fp[rr <= rad_px * 1.35]
    if inner_fp.size < 12 or float(np.nanpercentile(inner_fp, 2)) < -0.60:
        return False

    # Outer-annulus isolation (1.35R .. 2.35R)
    ann_mask = (rr >= rad_px * 1.35) & (rr <= rad_px * 2.35) & np.isfinite(slrm_fp)
    ann_vals = slrm_fp[ann_mask]
    if ann_vals.size < 24:
        return False
    if float(np.mean(np.abs(ann_vals) < 0.21)) < 0.64:
        return False

    # 12-sector radial road/hedge/stream ray veto
    ang = (np.arctan2(yy, xx) + math.pi) / (2.0 * math.pi)
    sec_idx = np.floor(ang * 12.0).astype(int) % 12
    disturbed = 0
    for s_i in range(12):
        sv = slrm_fp[ann_mask & (sec_idx == s_i)]
        if sv.size >= 4:
            if abs(float(np.median(sv))) > 0.16 or float(np.percentile(np.abs(sv), 92)) > 0.38:
                disturbed += 1
    if disturbed > 3:
        return False

    if morph == "barrow_mound":
        if diam < 18.0 or diam > 46.0:
            return False
        if sym < 0.72 or az < 0.80 or relief < 24.0:
            return False
        core = slrm_fp[rr <= max(2.0, rad_px * 0.42)]
        ring = slrm_fp[(rr >= rad_px * 0.85) & (rr <= rad_px * 1.30)]
        if core.size < 4 or ring.size < 8:
            return False
        c_med = float(np.nanmedian(core))
        r_med = float(np.nanmedian(ring))
        if not (0.22 <= c_med <= 2.00):
            return False
        if (c_med - r_med) < 0.22:
            return False
        return True

    if morph == "annular_ringwork":
        if diam < 22.0 or diam > 120.0 or sym < 0.60 or az < 0.76:
            return False
        ring = slrm_fp[(rr >= rad_px * 0.72) & (rr <= rad_px * 1.18)]
        outer = slrm_fp[(rr >= rad_px * 1.20) & (rr <= rad_px * 1.45)]
        if ring.size < 10:
            return False
        ring_med = float(np.nanmedian(ring))
        if ring_med < 0.10:
            return False
        if outer.size >= 6 and (ring_med - float(np.nanmedian(outer))) < 0.10:
            return False
        return True

    if morph in ("rectilinear_enclosure", "stepped_platform"):
        if diam < 24.0 or diam > 140.0 or sym < 0.56 or az < 0.72:
            return False
        if float(np.nanpercentile(inner_fp, 92)) < 0.16:
            return False
        return True

    return False


# ---------------------------------------------------------------------------
# Theater Runner 1: MENA_ARID (16 Saudi z=17/18 + 16 Jordan z=18 = 32 tiles)
# ---------------------------------------------------------------------------

def run_mena_wave11(
    cal: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    max_slope = 6.5
    max_exg = 0.008
    max_grn = 0.10
    min_sym = max(0.53, IRONCLAD_MIN_SYM)

    def _probe(pool: List[Dict[str, Any]], target_n: int, label: str) -> List[Dict[str, Any]]:
        _log(f"\n=== [W11 MENA PROBE: {label}] Probing {len(pool)} tiles (target={target_n}) ===")

        def _one(z: Dict[str, Any]) -> Optional[Dict[str, Any]]:
            lat, lon = float(z["lat"]), float(z["lon"])
            if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
                return None
            req_z18 = bool(z.get("require_z18", False))
            zoom_used, rgb = None, None
            for zm in ([18] if req_z18 else [18, 17]):
                try:
                    img, _m = fetch_esri_imagery(lat, lon, half_size_m=220.0, zoom=zm, min_zoom=zm, use_cache=True)
                    if float(_esri_placeholder_fraction(img)) == 0.0 and not _is_esri_placeholder(img):
                        rgb, zoom_used = img, zm
                        break
                except Exception:
                    continue
            if rgb is None or zoom_used is None:
                return None
            exg = _veg_exg_metric(rgb)
            grn = _estimate_green_crop_fraction(rgb)
            if exg > max_exg or grn > max_grn:
                return None
            slope = 0.0
            try:
                dem, dm = fetch_cop_dem(lat, lon, half_size_m=300.0, res_m=30.0, use_cache=True)
                slope = _estimate_cop_dem_slope_deg(dem, dm, lat, lon)
            except Exception:
                pass
            if slope > max_slope:
                return None
            zo = dict(z)
            zo["verified_zoom"] = zoom_used
            zo["placeholder_frac"] = 0.0
            zo["exg_mean"] = round(exg, 4)
            zo["slope_deg"] = round(slope, 2)
            _log(f"  [OK] {z['zone_id']:10s} z={zoom_used} slp={slope:.2f} ExG={exg:.4f} | {z['region']}")
            return zo

        verified: List[Dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=6) as ex:
            for res in ex.map(_one, pool):
                if res is not None:
                    if all(haversine_m(res["lat"], res["lon"], v["lat"], v["lon"]) >= 1000.0 for v in verified):
                        verified.append(res)
        # Keep up to target_n + 4 reserves in case any full 450m tile has an edge placeholder
        sel = verified[: target_n + 4]
        _log(f"=== [W11 MENA PROBE: {label}] Verified {len(verified)}/{len(pool)}, queued {len(sel)} (goal={target_n}) ===")
        return sel

    sa_queue = _probe(build_mena_saudi_pool(), 16, "Saudi Harraat z=17/18")
    jo_queue = _probe(build_mena_jordan_pool(), 16, "Jordan Black Desert z=18")

    stats: Dict[str, Any] = {
        "theater": "MENA_ARID",
        "wave": WAVE_TAG,
        "tiles_requested": 0,
        "tiles_ok": 0,
        "saudi_tiles": 0,
        "jordan_tiles": 0,
        "area_km2": 0.0,
        "raw_detections": 0,
        "passed_geom_slope_filter": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "below_ironclad_gate": 0,
        "tier1_ironclad_pool": 0,
        "final_ironclad_candidates": 0,
        "elapsed_s": 0.0,
        "zones": [],
    }

    def _run_one(z: Dict[str, Any]):
        zid = z["zone_id"]
        lat, lon = float(z["lat"]), float(z["lon"])
        half_m = float(z.get("half_size_m", 450))
        zm = int(z.get("verified_zoom", 18))
        try:
            rgb, rgb_meta = fetch_esri_imagery(lat, lon, half_size_m=half_m, zoom=zm, min_zoom=zm, use_cache=True)
            if float(_esri_placeholder_fraction(rgb)) > 0.0 or _is_esri_placeholder(rgb):
                return [], False, 0.0, 0, 0, 0, 0, 0, z
        except Exception as exc:
            _log(f"  [ERR] {zid}: {exc}")
            return [], False, 0.0, 0, 0, 0, 0, 0, z

        sar_d, sar_m = None, None
        try:
            sar_d, sar_m = fetch_sentinel1_sar(lat, lon, half_size_m=half_m, res_m=10.0, n_scenes=2, use_cache=True)
        except Exception:
            pass

        cop_dem, cop_m = None, None
        try:
            cop_dem, cop_m = fetch_cop_dem(lat, lon, half_size_m=half_m + 180.0, res_m=30.0, use_cache=True)
        except Exception:
            pass

        pix_m = float(rgb_meta.get("pixel_size_m", 0.6))
        raw_cands = detect_arid_optical_structures(
            rgb, pix_m, rgb_meta, sar_dict=sar_d, sar_meta=sar_m, min_snr=3.4, max_candidates=16
        )

        promising = []
        for c in raw_cands:
            clat, clon = float(c["lat"]), float(c["lon"])
            if min_dist_m(clat, clon, prior_pts) < MIN_CLEARANCE_M:
                continue
            slp = _estimate_cop_dem_slope_deg(cop_dem, cop_m, clat, clon)
            c["mean_slope_deg"] = slp
            if slp > max_slope:
                continue
            if float(c.get("radial_or_ortho_score", 0.0)) < min_sym:
                continue
            if float(c.get("diameter_or_length_m", 0.0)) < 18.0:
                continue
            if float(c.get("plow_fft_score", 0.0)) > 0.48:
                continue
            if float(c.get("snr_sigma", 0.0)) < IRONCLAD_MIN_SNR:
                continue
            promising.append(c)

        promising.sort(
            key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.45 + 0.55 * float(c.get("radial_or_ortho_score", 0.0))),
            reverse=True,
        )
        promising = promising[:4]

        out = []
        mk = kk = below_gate = 0
        for cand in promising:
            clat, clon = float(cand["lat"]), float(cand["lon"])
            diam_m = float(cand.get("diameter_or_length_m", 35.0))
            reg = vet_candidate_registries(
                clat,
                clon,
                radius_m=500.0,
                footprint_radius_m=max(42.0, min(75.0, diam_m * 0.65)),
                known_match_threshold_m=150.0,
                use_cache=True,
            )
            if reg.get("osm_modern_kill"):
                mk += 1
                continue
            if reg.get("novelty_status") in ("KNOWN_MONUMENT", "KNOWN_REGISTRY_MATCH"):
                kk += 1
                continue

            patch_half_m = max(130.0, min(200.0, diam_m * 2.2))
            try:
                opt_rgb, opt_meta = fetch_esri_imagery(
                    clat, clon, half_size_m=patch_half_m, zoom=zm, min_zoom=zm, use_cache=True
                )
                if float(_esri_placeholder_fraction(opt_rgb)) > 0.0 or _is_esri_placeholder(opt_rgb):
                    continue
            except Exception:
                continue

            patch_exg = _veg_exg_metric(opt_rgb)
            patch_grn = _estimate_green_crop_fraction(opt_rgb)
            if patch_exg > max_exg or patch_grn > max_grn:
                continue

            scores = score_candidate(
                cand,
                s2_features=None,
                sar_features=cand.get("meta_features", {}),
                registry_vetting=reg,
                canopy_occluded=False,
                calibration_params=cal,
            )
            raw_bf = float(scores["raw_log_bf"])
            post_p = float(scores["posterior_prob"])
            snr_v = float(scores.get("snr_sigma", cand.get("snr_sigma", 0.0)))
            sym_v = float(scores.get("radial_or_ortho_score", cand.get("radial_or_ortho_score", 0.0)))

            if raw_bf < IRONCLAD_MIN_BF or post_p < IRONCLAD_MIN_PROB or snr_v < IRONCLAD_MIN_SNR or sym_v < IRONCLAD_MIN_SYM:
                below_gate += 1
                continue

            opt_px = float(opt_meta.get("pixel_size_m", 0.6))
            opt_z = opt_meta.get("zoom", zm)
            sar_vv = _crop_centered_2d(sar_d.get("vv") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            sar_vh = _crop_centered_2d(sar_d.get("vh") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            sar_rat = _crop_centered_2d(sar_d.get("vv_vh_ratio") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            dem_c = _crop_centered_2d(cop_dem, cop_m, clat, clon, max(patch_half_m, 240.0), min_px=6)

            sources = [f"Esri_z{opt_z}_{opt_px:.2f}m_Optical"]
            if sar_d is not None:
                sources.append("Sentinel1_RTC_SAR")
            if cop_dem is not None:
                sources.append("COP_DEM_GLO30")

            out.append(
                {
                    "theater": "MENA_ARID",
                    "country": z["country"],
                    "region": z["region"],
                    "zone_id": zid,
                    "corridor": z["region"],
                    "wave": WAVE_TAG,
                    "lat": round(clat, 6),
                    "lon": round(clon, 6),
                    "morphology": str(cand["morphology"]),
                    "archetype": str(cand["morphology"]),
                    "diameter_or_length_m": round(diam_m, 1),
                    "diameter_m": round(diam_m, 1),
                    "width_m": round(float(cand.get("width_m", diam_m)), 1),
                    "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                    "snr_sigma": round(snr_v, 2),
                    "radial_or_ortho_score": round(sym_v, 3),
                    "mean_slope_deg": round(float(cand.get("mean_slope_deg", 0.0)), 2),
                    "patch_exg": round(float(patch_exg), 4),
                    "canopy_occluded": False,
                    "data_sources": sources,
                    "scores": scores,
                    "raw_log_bf": round(raw_bf, 4),
                    "posterior_prob": round(post_p, 4),
                    "registry_vetting": _clean_registry_block(reg),
                    "redteam_status": "PENDING",
                    "redteam_reason": "",
                    "_patch_arrays": {
                        "optical_rgb": opt_rgb.astype(np.uint8),
                        "sar_vv": sar_vv if sar_vv is not None else np.zeros((1, 1), dtype=np.float32),
                        "sar_vh": sar_vh if sar_vh is not None else np.zeros((1, 1), dtype=np.float32),
                        "sar_ratio": sar_rat if sar_rat is not None else np.zeros((1, 1), dtype=np.float32),
                        "cop_dem": dem_c if dem_c is not None else np.zeros((1, 1), dtype=np.float32),
                        "pixel_size_m": np.float32(opt_px),
                        "optical_pixel_size_m": np.float32(opt_px),
                        "meta": json.dumps(
                            {
                                "zone_id": zid,
                                "theater": "MENA_ARID",
                                "country": z["country"],
                                "lat": round(clat, 6),
                                "lon": round(clon, 6),
                                "pixel_size_m": round(opt_px, 3),
                                "esri_zoom": opt_z,
                                "wave": WAVE_TAG,
                            }
                        ),
                    },
                }
            )

        _log(f"  [MENA-W11] {zid:10s} z={zm} raw={len(raw_cands):2d} geom={len(promising)} tier1={len(out)} (mod={mk} known={kk} lowBF={below_gate})")
        return out, True, float(z.get("area_km2", 0.81)), len(raw_cands), len(promising), mk, kk, below_gate, z

    pool_cands: List[Dict[str, Any]] = []

    def _drain_subqueue(queue: List[Dict[str, Any]], goal_n: int, country_key: str) -> None:
        ok_cnt = 0
        cursor = 0
        while ok_cnt < goal_n and cursor < len(queue):
            need = goal_n - ok_cnt
            batch = queue[cursor : cursor + min(len(queue) - cursor, max(need, workers))]
            cursor += len(batch)
            with ThreadPoolExecutor(max_workers=workers) as ex:
                for out, ok, area, raw_n, geom_n, mk, kk, below_g, z in ex.map(_run_one, batch):
                    stats["tiles_requested"] += 1
                    stats["raw_detections"] += raw_n
                    stats["passed_geom_slope_filter"] += geom_n
                    stats["auto_killed_modern"] += mk
                    stats["auto_killed_known"] += kk
                    stats["below_ironclad_gate"] += below_g
                    if ok and ok_cnt < goal_n:
                        ok_cnt += 1
                        stats["tiles_ok"] += 1
                        stats[country_key] += 1
                        stats["area_km2"] = round(stats["area_km2"] + area, 3)
                        stats["zones"].append(
                            {
                                "zone_id": z["zone_id"],
                                "country": z["country"],
                                "region": z["region"],
                                "lat": z["lat"],
                                "lon": z["lon"],
                                "ok": True,
                                "area_km2": area,
                                "verified_zoom": z.get("verified_zoom"),
                                "slope_deg": z.get("slope_deg"),
                                "exg_mean": z.get("exg_mean"),
                            }
                        )
                        pool_cands.extend(out)
                    elif not ok:
                        stats["zones"].append(
                            {
                                "zone_id": z["zone_id"],
                                "country": z["country"],
                                "region": z["region"],
                                "lat": z["lat"],
                                "lon": z["lon"],
                                "ok": False,
                                "area_km2": 0.0,
                                "verified_zoom": z.get("verified_zoom"),
                                "slope_deg": z.get("slope_deg"),
                                "exg_mean": z.get("exg_mean"),
                            }
                        )

    _drain_subqueue(sa_queue, 16, "saudi_tiles")
    _drain_subqueue(jo_queue, 16, "jordan_tiles")

    stats["tier1_ironclad_pool"] = len(pool_cands)
    pool_cands.sort(
        key=lambda x: (float(x["raw_log_bf"]), float(x["posterior_prob"]), float(x["snr_sigma"])),
        reverse=True,
    )

    final_cands: List[Dict[str, Any]] = []
    zcnt: Dict[str, int] = {}
    cap = THEATER_CAP["MENA_ARID"]
    for item in pool_cands:
        if any(haversine_m(item["lat"], item["lon"], p["lat"], p["lon"]) < 80.0 for p in final_cands):
            continue
        if zcnt.get(item["zone_id"], 0) >= 2:
            continue
        cid = f"CHT-MENA-{801 + len(final_cands):03d}"
        arrays = item.pop("_patch_arrays")
        item["candidate_id"] = cid
        item["plate_path"] = f"docs/plates/{cid}.jpg"
        npz_rel = _save_patch_npz(cid, arrays)
        item["tile_npz_path"] = npz_rel
        item["patch_path"] = npz_rel
        final_cands.append(item)
        zcnt[item["zone_id"]] = zcnt.get(item["zone_id"], 0) + 1
        if len(final_cands) >= cap:
            break

    stats["final_ironclad_candidates"] = len(final_cands)
    stats["saudi_forwarded"] = sum(1 for c in final_cands if c["country"] == "Saudi Arabia")
    stats["jordan_forwarded"] = sum(1 for c in final_cands if c["country"] == "Jordan")
    stats["elapsed_s"] = round(time.time() - t0, 1)
    _log(
        f"=== [W11 MENA_ARID DONE] {stats['tiles_ok']} tiles (SA={stats['saudi_tiles']}, JO={stats['jordan_tiles']}, "
        f"{stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{stats['tier1_ironclad_pool']} "
        f"(SA={stats['saudi_forwarded']}, JO={stats['jordan_forwarded']}) in {stats['elapsed_s']:.1f}s ==="
    )
    return final_cands, stats


# ---------------------------------------------------------------------------
# Theater Runners 2 & 3: Bare-Earth EU LiDAR (NETHERLANDS_AHN4, UK_ENGLAND_LIDAR)
# ---------------------------------------------------------------------------

def _fetch_eu_lidar_dtm(theater: str, zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone["half_size_m"])
    res_m = float(zone["res_m"])
    if theater == "NETHERLANDS_AHN4":
        return fetch_nl_ahn4_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "UK_ENGLAND_LIDAR":
        return fetch_uk_ea_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    raise ValueError(f"Unknown EU LiDAR theater: {theater}")


def _compute_tile_flatness(dtm: np.ndarray, slrm: np.ndarray, px_m: float) -> Tuple[float, float]:
    """Return (median_slope_deg, tile_slrm_mad_cm)."""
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


def run_eu_lidar_wave11(
    theater: str,
    pool: List[Dict[str, Any]],
    cal: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    target_tiles = THEATER_TARGET_TILES[theater]
    cap = THEATER_CAP[theater]
    prefix = THEATER_PREFIX[theater]
    lidar_src = THEATER_LIDAR_SOURCE[theater]

    if theater == "NETHERLANDS_AHN4":
        max_cand_slope = 5.5
        max_tile_slope = 5.5
        max_tile_mad_cm = 14.0
    else:  # UK_ENGLAND_LIDAR
        max_cand_slope = 6.5
        max_tile_slope = 6.5
        max_tile_mad_cm = 16.0

    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 950.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    _log(
        f"\n=== [W11 {theater}] {len(fresh_pool)} fresh pool zones (target={target_tiles}, cap={cap}, "
        f"max_slope={max_cand_slope}°, max_mad={max_tile_mad_cm}cm) ==="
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
            "overlap_prior_filtered": 0,
            "vetted_count": 0,
            "auto_killed_modern": 0,
            "auto_killed_known": 0,
            "auto_killed_nonqual_rect": 0,
            "error": None,
        }

        try:
            dtm, meta = _fetch_eu_lidar_dtm(theater, zone)
        except Exception as exc:
            zstat["error"] = f"DTM fetch failed: {exc}"
            _log(f"  [ERR]  {zid}: {zstat['error']}")
            return zstat, [], None

        px_m = float(meta.get("pixel_size_m", zone["res_m"]))
        valid_mask = np.isfinite(dtm)
        valid_frac = float(np.mean(valid_mask))
        area_km2 = float(np.sum(valid_mask) * (px_m ** 2) / 1e6)
        zstat["valid_frac"] = round(valid_frac, 4)
        zstat["area_km2"] = round(area_km2, 4)
        if valid_frac < 0.65:
            zstat["error"] = f"Low valid coverage ({valid_frac:.1%})"
            _log(f"  [SKIP] {zid}: {zstat['error']}")
            return zstat, [], None

        tile_slrm = compute_slrm(dtm.astype(np.float32), px_m, radius_m=15.0)
        med_slope, tile_mad_cm = _compute_tile_flatness(dtm, tile_slrm, px_m)
        zstat["tile_median_slope_deg"] = med_slope
        zstat["tile_mad_cm"] = tile_mad_cm

        if med_slope > max_tile_slope or tile_mad_cm > max_tile_mad_cm:
            zstat["error"] = f"Terrain gate reject (med_slope={med_slope}°>{max_tile_slope}° or tile_mad={tile_mad_cm}cm>{max_tile_mad_cm}cm)"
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
            margin_m = max(120.0, 0.72 * diam) if is_r2 else max(44.0, 0.92 * diam)
            margin_px = int(round(margin_m / px_m))
            if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
                zstat["edge_or_quality_filtered"] += 1
                continue

            lat, lon = float(d["lat"]), float(d["lon"])
            if min_dist_m(lat, lon, prior_pts) < MIN_CLEARANCE_M:
                zstat["overlap_prior_filtered"] += 1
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
                or relief > 350.0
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
                flat_isolated=True,
                barrow_strict=True,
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
            f"  [S1 {theater[:2]}] {zid:8s} | {area_km2:.2f} km² | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | "
            f"raw={len(raw_dets):2d}+r2={len(rect_dets):2d} pass={len(filtered):2d} vet={len(selected)} ({time.time()-ts:.1f}s)"
        )
        return zstat, selected, (dtm, meta)

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    cursor = 0
    while sum(1 for s in zone_logs_map.values() if s["ok"]) < target_tiles and cursor < len(fresh_pool):
        need = target_tiles - sum(1 for s in zone_logs_map.values() if s["ok"])
        batch = fresh_pool[cursor : cursor + max(need, workers)]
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

    # Stage 2: Parallel Registry Vetting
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
        if len(chosen) >= cap + 10:
            break

    _log(f"  [S2 {theater[:2]}] uncharted={len(deduped)} pregate={len(gated)} enriching={len(chosen)} ({time.time()-t0:.1f}s)")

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
            is_deep = canopy_occ and full_canopy_frac >= 0.42 and canopy_frac >= 0.45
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
        cid = f"{prefix}-{801 + idx:03d}"
        cand["candidate_id"] = cid
        cand["plate_path"] = f"docs/plates/{cid}.jpg"
        npz_rel = _save_patch_npz(cid, parrays)
        cand["tile_npz_path"] = npz_rel
        cand["patch_path"] = npz_rel
        final_cands.append(cand)

    zone_logs = [zone_logs_map[z["zone_id"]] for z in fresh_pool if z["zone_id"] in zone_logs_map]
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
        f"=== [W11 {theater} DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{len(enriched)} in {stats['elapsed_s']:.1f}s ==="
    )
    return final_cands, stats


# ---------------------------------------------------------------------------
# Theater Runner 4: US_3DEP_LIDAR (16 live-verified flat wooded terrace & mesa tiles)
# ---------------------------------------------------------------------------

def _detect_lidar_with_v2(
    dtm: np.ndarray, px_m: float, meta: Dict[str, Any], min_snr: float = 3.3, max_candidates: int = 24
) -> List[Dict[str, Any]]:
    dets = detect_lidar_structures(dtm, px_m, meta, min_snr=min_snr, max_candidates=max_candidates)
    v2_fn = getattr(detectors_mod, "detect_rectilinear_earthworks_v2", None)
    if callable(v2_fn):
        try:
            v2_dets = v2_fn(dtm, px_m, meta)
            if isinstance(v2_dets, list):
                for rd in v2_dets:
                    rd["_from_rect_v2"] = True
                dets.extend(v2_dets)
        except Exception:
            pass
    return dets


def run_us_wave11(
    cal: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    workers: int = 3,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    target_tiles = THEATER_TARGET_TILES["US_3DEP_LIDAR"]
    cap = THEATER_CAP["US_3DEP_LIDAR"]

    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    for z in build_us_wave11_pool():
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 1000.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    _log(
        f"\n=== [W11 US_3DEP_LIDAR] {len(fresh_pool)} fresh pool tiles "
        f"(target={target_tiles} live-verified, cap={cap}, slope<=7.5°, zero water, zero AR) ==="
    )

    stats: Dict[str, Any] = {
        "theater": "US_3DEP_LIDAR",
        "wave": WAVE_TAG,
        "tiles_requested": 0,
        "tiles_ok": 0,
        "area_km2": 0.0,
        "raw_detections": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "auto_killed_water": 0,
        "below_ironclad_gate": 0,
        "tier1_ironclad_pool": 0,
        "final_ironclad_candidates": 0,
        "elapsed_s": 0.0,
        "zones": [],
    }

    def _run_one_us(z: Dict[str, Any]):
        zid = z["zone_id"]
        lat, lon = float(z["lat"]), float(z["lon"])
        half_m = float(z.get("half_size_m", 500.0))
        try:
            dtm, dtm_meta = fetch_us_3dep_dtm(lat, lon, half_size_m=half_m, res_m=1.0, use_cache=True)
        except Exception as exc:
            _log(f"  [US-MISS] {zid}: {exc}")
            return [], False, 0.0, 0, 0, 0, 0, 0, z, None, None

        valid_mask = np.isfinite(dtm)
        if float(np.mean(valid_mask)) < 0.65:
            _log(f"  [US-LOW]  {zid}: valid_frac={float(np.mean(valid_mask)):.2f}")
            return [], False, 0.0, 0, 0, 0, 0, 0, z, None, None

        pix_m = float(dtm_meta.get("pixel_size_m", 1.0))
        area_km2 = round(float(np.sum(valid_mask) * (pix_m ** 2) / 1e6), 4)
        tile_slrm = compute_slrm(dtm.astype(np.float32), pix_m, radius_m=15.0)
        med_slope, tile_mad_cm = _compute_tile_flatness(dtm, tile_slrm, pix_m)

        if med_slope > 7.5 or tile_mad_cm > 16.0:
            _log(f"  [US-SLP]  {zid}: med_slope={med_slope}° tile_mad={tile_mad_cm}cm")
            return [], False, 0.0, 0, 0, 0, 0, 0, z, med_slope, tile_mad_cm

        raw_cands = _detect_lidar_with_v2(dtm, pix_m, dtm_meta, min_snr=3.3, max_candidates=24)

        # Reject dense Mima-mound / pimple-mound clusters
        small_cnt = sum(
            1 for c in raw_cands
            if c.get("morphology") == "barrow_mound" and float(c.get("diameter_or_length_m", 0)) <= 20.0
        )

        promising = []
        for c in raw_cands:
            if min_dist_m(float(c["lat"]), float(c["lon"]), prior_pts) < MIN_CLEARANCE_M:
                continue
            morph = str(c.get("morphology", ""))
            if morph == "barrow_mound" and small_cnt >= 7 and float(c.get("diameter_or_length_m", 0)) <= 22.0:
                continue
            if float(c.get("snr_sigma", 0.0)) < IRONCLAD_MIN_SNR:
                continue
            if float(c.get("radial_or_ortho_score", 0.0)) < IRONCLAD_MIN_SYM:
                continue
            if not _passes_us_wave11_gate(c, dtm, tile_slrm, pix_m):
                continue
            promising.append(c)

        promising.sort(
            key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.4 + 0.6 * float(c.get("radial_or_ortho_score", 0.0))),
            reverse=True,
        )
        promising = promising[:4]
        _log(f"  [US-W11] {zid:10s} | {area_km2:.2f} km² | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | raw={len(raw_cands):2d} pass={len(promising)}")
        if not promising:
            return [], True, area_km2, len(raw_cands), 0, 0, 0, 0, z, med_slope, tile_mad_cm

        s2_d, s2_m = None, None
        try:
            s2_d, s2_m = fetch_sentinel2_cropmark(
                lat, lon, half_size_m=half_m, res_m=10.0, years=(2023, 2024), use_cache=True
            )
        except Exception:
            pass

        out = []
        mk = kk = wk = below_gate = 0
        for cand in promising:
            clat, clon = float(cand["lat"]), float(cand["lon"])
            diam_m = float(cand.get("diameter_or_length_m", 35.0))
            reg = vet_candidate_registries(
                clat,
                clon,
                radius_m=500.0,
                footprint_radius_m=max(42.0, min(75.0, diam_m * 0.65)),
                known_match_threshold_m=150.0,
                use_cache=True,
            )
            if reg.get("osm_modern_kill"):
                mk += 1
                continue
            if reg.get("novelty_status") in ("KNOWN_MONUMENT", "KNOWN_REGISTRY_MATCH"):
                kk += 1
                continue

            patch_half_m = max(135.0, min(200.0, diam_m * 2.2))
            dtm_crop = _crop_centered_2d(dtm, dtm_meta, clat, clon, half_size_m=patch_half_m, min_px=64)
            if dtm_crop is None or min(dtm_crop.shape) < 64:
                continue
            opt_rgb, opt_meta = _fetch_valid_optical(clat, clon, half_size_m=patch_half_m, prefer_z18=False)
            if _has_water_body(dtm_crop, opt_rgb, pixel_size_m=pix_m):
                wk += 1
                continue

            canopy_frac = _estimate_canopy_fraction(opt_rgb)
            canopy_occ = canopy_frac >= 0.32
            s2_feat = extract_s2_features_at_point(clat, clon, s2_d, s2_m) if s2_d else None
            scores = score_candidate(
                cand,
                s2_features=s2_feat,
                sar_features=None,
                registry_vetting=reg,
                canopy_occluded=canopy_occ,
                calibration_params=cal,
            )
            raw_bf = float(scores["raw_log_bf"])
            post_p = float(scores["posterior_prob"])
            snr_v = float(scores.get("snr_sigma", cand.get("snr_sigma", 0.0)))
            sym_v = float(scores.get("radial_or_ortho_score", cand.get("radial_or_ortho_score", 0.0)))

            if raw_bf < IRONCLAD_MIN_BF or post_p < IRONCLAD_MIN_PROB or snr_v < IRONCLAD_MIN_SNR or sym_v < IRONCLAD_MIN_SYM:
                below_gate += 1
                continue

            slrm = compute_slrm(dtm_crop, pix_m, radius_m=15.0)
            svf = compute_svf(dtm_crop, pix_m, n_dirs=16, max_radius_px=20)
            open_pos, _ = compute_openness(dtm_crop, pix_m, n_dirs=8, max_radius_px=15)
            vat = compute_vat_rgb(dtm_crop, pix_m)
            s2_dn = _crop_centered_2d(s2_d.get("delta_ndvi") if s2_d else None, s2_m, clat, clon, patch_half_m, min_px=8)
            s2_sw = _crop_centered_2d(s2_d.get("swir_soil_idx") if s2_d else None, s2_m, clat, clon, patch_half_m, min_px=8)

            sources = ["USGS_3DEP_1m_DTM"]
            if s2_d is not None:
                sources.append("Sentinel2_L2A")
            if opt_rgb is not None:
                sources.append(f"Esri_z{opt_meta.get('zoom', 17) if opt_meta else 17}_Optical")

            out.append(
                {
                    "candidate_id": "",
                    "theater": "US_3DEP_LIDAR",
                    "country": "United States",
                    "region": z["region"],
                    "zone_id": zid,
                    "corridor": z.get("corridor", ""),
                    "wave": WAVE_TAG,
                    "lat": round(clat, 6),
                    "lon": round(clon, 6),
                    "morphology": str(cand["morphology"]),
                    "archetype": str(cand["morphology"]),
                    "diameter_or_length_m": round(diam_m, 1),
                    "diameter_m": round(diam_m, 1),
                    "width_m": round(float(cand.get("width_m", diam_m)), 1),
                    "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                    "snr_sigma": round(snr_v, 2),
                    "radial_or_ortho_score": round(sym_v, 3),
                    "mean_slope_deg": round(float(cand.get("mean_slope_deg", 0.0)), 2),
                    "tile_mad_cm": round(float(tile_mad_cm), 2),
                    "canopy_occluded": bool(canopy_occ),
                    "canopy_fraction": round(float(canopy_frac), 3),
                    "data_sources": sources,
                    "scores": scores,
                    "raw_log_bf": round(raw_bf, 4),
                    "posterior_prob": round(post_p, 4),
                    "registry_vetting": _clean_registry_block(reg),
                    "redteam_status": "PENDING",
                    "redteam_reason": "",
                    "plate_path": "",
                    "tile_npz_path": "",
                    "patch_path": "",
                    "_patch_arrays": {
                        "dtm": dtm_crop.astype(np.float32),
                        "slrm": slrm.astype(np.float32),
                        "svf": svf.astype(np.float32),
                        "openness_pos": open_pos.astype(np.float32),
                        "vat": vat.astype(np.float32),
                        "optical_rgb": opt_rgb if opt_rgb is not None else np.zeros((1, 1, 3), dtype=np.uint8),
                        "s2_delta_ndvi": s2_dn if s2_dn is not None else np.zeros((1, 1), dtype=np.float32),
                        "s2_swir": s2_sw if s2_sw is not None else np.zeros((1, 1), dtype=np.float32),
                        "pixel_size_m": np.float32(pix_m),
                        "meta": json.dumps(
                            {
                                "zone_id": zid,
                                "theater": "US_3DEP_LIDAR",
                                "lat": round(clat, 6),
                                "lon": round(clon, 6),
                                "pixel_size_m": round(pix_m, 3),
                                "canopy_fraction": round(canopy_frac, 3),
                                "wave": WAVE_TAG,
                            }
                        ),
                    },
                }
            )
        return out, True, area_km2, len(raw_cands), mk, kk, wk, below_gate, z, med_slope, tile_mad_cm

    pool_cands: List[Dict[str, Any]] = []
    idx_cursor = 0
    while idx_cursor < len(fresh_pool) and stats["tiles_ok"] < target_tiles:
        remaining = target_tiles - stats["tiles_ok"]
        batch_sz = min(len(fresh_pool) - idx_cursor, max(workers, remaining))
        batch = fresh_pool[idx_cursor : idx_cursor + batch_sz]
        idx_cursor += batch_sz
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for out, ok, area, raw_n, mk, kk, wk, bg, z, mslp, tmad in ex.map(_run_one_us, batch):
                stats["tiles_requested"] += 1
                stats["raw_detections"] += raw_n
                stats["auto_killed_modern"] += mk
                stats["auto_killed_known"] += kk
                stats["auto_killed_water"] += wk
                stats["below_ironclad_gate"] += bg
                if ok and stats["tiles_ok"] < target_tiles:
                    stats["tiles_ok"] += 1
                    stats["area_km2"] = round(stats["area_km2"] + area, 3)
                    stats["zones"].append(
                        {
                            "zone_id": z["zone_id"],
                            "region": z["region"],
                            "corridor": z["corridor"],
                            "lat": z["lat"],
                            "lon": z["lon"],
                            "ok": True,
                            "area_km2": area,
                            "tile_median_slope_deg": mslp,
                            "tile_mad_cm": tmad,
                        }
                    )
                    pool_cands.extend(out)
                elif not ok:
                    stats["zones"].append(
                        {
                            "zone_id": z["zone_id"],
                            "region": z["region"],
                            "corridor": z["corridor"],
                            "lat": z["lat"],
                            "lon": z["lon"],
                            "ok": False,
                            "area_km2": 0.0,
                            "tile_median_slope_deg": mslp,
                            "tile_mad_cm": tmad,
                        }
                    )

    stats["tier1_ironclad_pool"] = len(pool_cands)
    pool_cands.sort(
        key=lambda x: (float(x["raw_log_bf"]), float(x["posterior_prob"]), float(x["snr_sigma"])),
        reverse=True,
    )

    final_cands: List[Dict[str, Any]] = []
    zcnt: Dict[str, int] = {}
    for item in pool_cands:
        if any(haversine_m(item["lat"], item["lon"], p["lat"], p["lon"]) < 80.0 for p in final_cands):
            continue
        if zcnt.get(item["zone_id"], 0) >= 2:
            continue
        cid = f"CHT-US-{801 + len(final_cands):03d}"
        arrays = item.pop("_patch_arrays")
        item["candidate_id"] = cid
        item["plate_path"] = f"docs/plates/{cid}.jpg"
        npz_rel = _save_patch_npz(cid, arrays)
        item["tile_npz_path"] = npz_rel
        item["patch_path"] = npz_rel
        final_cands.append(item)
        zcnt[item["zone_id"]] = zcnt.get(item["zone_id"], 0) + 1
        if len(final_cands) >= cap:
            break

    stats["final_ironclad_candidates"] = len(final_cands)
    stats["elapsed_s"] = round(time.time() - t0, 1)
    _log(
        f"=== [W11 US_3DEP_LIDAR DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{stats['tier1_ironclad_pool']} in {stats['elapsed_s']:.1f}s ==="
    )
    return final_cands, stats


# ---------------------------------------------------------------------------
# Export & Merge
# ---------------------------------------------------------------------------

def merge_and_export() -> None:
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
                "campaign": "CHTHONOS v3.3 Operation Half-Thousand - Wave 11 High-Yield Multi-Continent Sweep",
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
        "candidate_id",
        "theater",
        "country",
        "region",
        "zone_id",
        "lat",
        "lon",
        "morphology",
        "diameter_or_length_m",
        "width_m",
        "relief_amplitude_cm",
        "mean_slope_deg",
        "snr_sigma",
        "radial_or_ortho_score",
        "canopy_occluded",
        "raw_log_bf",
        "posterior_prob",
        "novelty_status",
        "osm_modern_kill",
        "plate_path",
        "tile_npz_path",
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
        "campaign": "CHTHONOS v3.3 Operation Half-Thousand - Wave 11 High-Yield Multi-Continent Sweep",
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
        f"\n[MERGED WAVE 11] {total_tiles} tiles ({total_area:.2f} km²), "
        f"{len(all_cands)} Tier-1 Ironclad candidates -> {stats['by_theater_counts']}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.3 Wave 11 High-Yield Multi-Continent Discovery Sweep")
    parser.add_argument("--theater", choices=list(ALL_THEATERS) + ["ALL"], default="ALL")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--merge-only", action="store_true")
    parser.add_argument("--check-pools", action="store_true")
    args = parser.parse_args()

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if args.merge_only:
        merge_and_export()
        return

    cal = load_frozen_gates()
    prior_pts = load_all_prior_points()
    _log(f"[v3.3 Wave 11] Loaded {len(prior_pts)} prior exclusion points (clearance >= {MIN_CLEARANCE_M}m) | frozen={cal.get('frozen')}")

    if args.check_pools:
        for name, pool in [
            ("MENA_SAUDI", build_mena_saudi_pool()),
            ("MENA_JORDAN", build_mena_jordan_pool()),
            ("NETHERLANDS_AHN4", build_nl_wave11_pool()),
            ("UK_ENGLAND_LIDAR", build_uk_wave11_pool()),
            ("US_3DEP_LIDAR", build_us_wave11_pool()),
        ]:
            fresh = []
            sel_pts: List[Tuple[float, float]] = []
            for z in pool:
                lat, lon = float(z["lat"]), float(z["lon"])
                if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
                    continue
                if sel_pts and min_dist_m(lat, lon, sel_pts) < 950.0:
                    continue
                fresh.append(z)
                sel_pts.append((lat, lon))
            _log(f"  [POOL CHECK] {name:18s}: {len(fresh):2d}/{len(pool):2d} fresh (>= {MIN_TILE_CLEARANCE_M}m from prior)")
        return

    theaters = list(ALL_THEATERS) if args.theater == "ALL" else [args.theater]
    for th in theaters:
        if th == "MENA_ARID":
            cands, stats = run_mena_wave11(cal, prior_pts, workers=args.workers)
        elif th == "NETHERLANDS_AHN4":
            cands, stats = run_eu_lidar_wave11(th, build_nl_wave11_pool(), cal, prior_pts, workers=args.workers)
        elif th == "UK_ENGLAND_LIDAR":
            cands, stats = run_eu_lidar_wave11(th, build_uk_wave11_pool(), cal, prior_pts, workers=args.workers)
        elif th == "US_3DEP_LIDAR":
            cands, stats = run_us_wave11(cal, prior_pts, workers=min(3, args.workers))
        else:
            continue

        (RUNS_DIR / f"{th}.json").write_text(
            json.dumps({"stats": stats, "candidates": cands}, indent=2),
            encoding="utf-8",
        )

    if args.theater == "ALL":
        merge_and_export()


if __name__ == "__main__":
    main()
