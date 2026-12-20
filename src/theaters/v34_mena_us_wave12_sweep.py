"""CHTHONOS v3.4 ("Operation Frontier Expansion") — Wave 12 Arid MENA & US 3DEP Discovery Sweep.

Strictly owns:
  - src/theaters/v34_mena_us_wave12_sweep.py
  - data/processed/v34_mena_us_wave12_*
  - data/processed/patches/CHT-{MENA,US}-9*.npz

Targets:
  1. MENA_ARID (36 fresh crisp basalt harraat tiles, ~29.16 km², CHT-MENA-901.., cap top 20 Tier-1):
     - 20 fresh Jordan z=18 tiles: Ruwayshid, Qasr Burqu, Wisad Pools, Wadi Qattafi,
       Jabal Qurma, Azraq East
     - 16 fresh Saudi Arabia z=17/18 tiles: Harrat Khaybar, Harrat Ithnayn,
       Harrat Uwayrid, AlUla, Harrat Rahat
     - placeholder_frac == 0.0, slope <= 6.5 deg, ExG <= 0.008, S1 RTC SAR + COP-DEM
  2. US_3DEP_LIDAR (14 fresh live-verified PC 3dep-lidar-dtm tiles, CHT-US-901.., cap top 8 Tier-1):
     - AL Black Warrior/Tombigbee, IN White/Wabash, IL Cahokia/Kincaid,
       TN Pinson/Shiloh, WI Aztalan, NM Chaco/San Juan mesas
     - --flat-isolated --barrow-strict, slope <= 7.0 deg, zero water bodies, zero AR Mima-mounds

Safeguards:
  - >= 500 m spatial clearance from ALL prior v1.0-v3.3 tiles & candidates (>= 1050 m tile centers).
  - Locked data/validation/frozen_gates.json strict Tier-1 Ironclad pre-filter:
      raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5,
      radial_or_ortho_score >= 0.51, osm_modern_kill == False, UNCHARTED_CANDIDATE.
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
    fetch_sentinel1_sar,
    fetch_sentinel2_cropmark,
    fetch_us_3dep_dtm,
)
from src.core.detectors import (
    detect_arid_optical_structures,
    detect_lidar_structures,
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
)
from src.theaters.v33_wave11_sweep import (
    _compute_tile_flatness,
    build_mena_jordan_pool as get_mena_wave11_jordan_pool,
    build_mena_saudi_pool as get_mena_wave11_saudi_pool,
    build_us_wave11_pool as get_us_wave11_pool,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "patches"
RUNS_DIR = DATA_DIR / "v34_mena_us_wave12_runs"
OUT_CANDS_JSON = DATA_DIR / "v34_mena_us_wave12_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v34_mena_us_wave12_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v34_mena_us_wave12_stats.json"

WAVE_TAG = "v3.4_frontier_wave12"
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0

ALL_THEATERS = ("MENA_ARID", "US_3DEP_LIDAR")

THEATER_CAP = {
    "MENA_ARID": 20,
    "US_3DEP_LIDAR": 8,
}

THEATER_TARGET_TILES = {
    "MENA_ARID": 36,  # 20 Jordan + 16 Saudi
    "US_3DEP_LIDAR": 14,
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Comprehensive Prior Exclusion Index (>= 500 m Hard Guard across v1.0-v3.3)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all prior v1.0-v3.3 JSON files & hardcoded pools."""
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
        if fp.name.startswith("v34_mena_us") or "v34_mena_us_wave12_runs" in fp.parts:
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass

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
        + get_mena_wave11_jordan_pool()
        + get_mena_wave11_saudi_pool()
        + get_us_wave11_pool()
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
# 1. MENA_ARID Pools (20 Jordan z=18 + 16 Saudi z=17/18 -> 36 tiles, ~29.16 km²)
# ---------------------------------------------------------------------------

def build_mena_jordan_pool() -> List[Dict[str, Any]]:
    """Fresh Jordan z=18 basalt harraat sectors across Ruwayshid, Qasr Burqu,
    Wisad Pools, Wadi Qattafi, Jabal Qurma, and Azraq East."""
    raw = [
        # Ruwayshid (broad eastern harraat, kites, multi-cellular basalt compounds)
        ("W12-JO-01", "Jordan", "Harrat al-Sham - Ruwayshid North Basalt Kite Plain", 32.575, 38.085),
        ("W12-JO-02", "Jordan", "Harrat al-Sham - Ruwayshid Northwest Wheel Shelf", 32.625, 38.145),
        ("W12-JO-03", "Jordan", "Harrat al-Sham - Ruwayshid East Harra Fringe", 32.495, 38.165),
        ("W12-JO-04", "Jordan", "Harrat al-Sham - Ruwayshid Southeast Basalt Plateau", 32.415, 38.185),
        ("W12-JO-05", "Jordan", "Harrat al-Sham - Ruwayshid South-Central Compound Field", 32.335, 38.115),
        ("W12-JO-06", "Jordan", "Harrat al-Sham - Ruwayshid Far-West Kite Terrace", 32.545, 38.025),
        ("W12-JO-07", "Jordan", "Harrat al-Sham - Ruwayshid Far-South Harra Plain", 32.265, 38.095),
        ("W12-JO-08", "Jordan", "Harrat al-Sham - Ruwayshid Northeast Lava Shelf", 32.655, 38.195),
        # Qasr Burqu (highest-yield basalt wheel, enclosure & compound corridor)
        ("W12-JO-09", "Jordan", "Harrat al-Sham - Qasr Burqu Far-North Basalt Plain", 32.735, 37.985),
        ("W12-JO-10", "Jordan", "Harrat al-Sham - Qasr Burqu Northeast Wheel Terrace", 32.705, 38.055),
        ("W12-JO-11", "Jordan", "Harrat al-Sham - Qasr Burqu East-Northeast Harra", 32.665, 38.095),
        ("W12-JO-12", "Jordan", "Harrat al-Sham - Qasr Burqu Northwest Basalt Shelf", 32.725, 37.895),
        ("W12-JO-13", "Jordan", "Harrat al-Sham - Qasr Burqu West-Northwest Kite Field", 32.685, 37.805),
        ("W12-JO-14", "Jordan", "Harrat al-Sham - Qasr Burqu Far-West Lava Plain", 32.615, 37.765),
        ("W12-JO-15", "Jordan", "Harrat al-Sham - Qasr Burqu Southwest Ring Enclosure Shelf", 32.535, 37.795),
        ("W12-JO-16", "Jordan", "Harrat al-Sham - Qasr Burqu Southeast Harra Plain", 32.565, 37.955),
        # Wisad Pools (prehistoric multi-cellular basalt compounds & spoked wheels)
        ("W12-JO-17", "Jordan", "Harrat al-Sham - Wisad Pools Far-Northeast Plain", 32.045, 37.655),
        ("W12-JO-18", "Jordan", "Harrat al-Sham - Wisad Pools East-Northeast Shelf", 31.985, 37.685),
        ("W12-JO-19", "Jordan", "Harrat al-Sham - Wisad Pools Far-East Basalt Terrace", 31.925, 37.695),
        ("W12-JO-20", "Jordan", "Harrat al-Sham - Wisad Pools Southeast Wheel Field", 31.855, 37.635),
        ("W12-JO-21", "Jordan", "Harrat al-Sham - Wisad Pools Far-South Lava Plateau", 31.815, 37.565),
        ("W12-JO-22", "Jordan", "Harrat al-Sham - Wisad Pools North-Central Plain", 32.065, 37.565),
        ("W12-JO-23", "Jordan", "Harrat al-Sham - Wisad Pools Far-Northwest Shelf", 32.045, 37.455),
        ("W12-JO-24", "Jordan", "Harrat al-Sham - Wisad Pools East Rim Compound Corridor", 31.965, 37.745),
        # Wadi Qattafi (basalt mesas, wheels, ring enclosures)
        ("W12-JO-25", "Jordan", "Harrat al-Sham - Wadi Qattafi Far-South Basalt Plain", 31.775, 37.425),
        ("W12-JO-26", "Jordan", "Harrat al-Sham - Wadi Qattafi Southeast Harra Shelf", 31.795, 37.495),
        ("W12-JO-27", "Jordan", "Harrat al-Sham - Wadi Qattafi Southwest Mesa Fringe", 31.825, 37.335),
        ("W12-JO-28", "Jordan", "Harrat al-Sham - Wadi Qattafi West Basalt Terrace", 31.875, 37.245),
        ("W12-JO-29", "Jordan", "Harrat al-Sham - Wadi Qattafi North-Northwest Plateau", 31.995, 37.315),
        ("W12-JO-30", "Jordan", "Harrat al-Sham - Wadi Qattafi Far-North Compound Plain", 32.035, 37.385),
        # Jabal Qurma (basalt plains, desert kites, cairns, compounds)
        ("W12-JO-31", "Jordan", "Harrat al-Sham - Jabal Qurma Far-East Basalt Plain", 31.735, 37.315),
        ("W12-JO-32", "Jordan", "Harrat al-Sham - Jabal Qurma Southeast Harra Shelf", 31.695, 37.275),
        ("W12-JO-33", "Jordan", "Harrat al-Sham - Jabal Qurma South Basalt Terrace", 31.675, 37.195),
        ("W12-JO-34", "Jordan", "Harrat al-Sham - Jabal Qurma Southwest Lava Fringe", 31.715, 37.135),
        ("W12-JO-35", "Jordan", "Harrat al-Sham - Jabal Qurma North-East Wheel Field", 31.805, 37.265),
        ("W12-JO-36", "Jordan", "Harrat al-Sham - Jabal Qurma West Basalt Plain", 31.775, 37.125),
        # Azraq East (eastern basalt margin, kites, enclosures)
        ("W12-JO-37", "Jordan", "Harrat al-Sham - Azraq East-Northeast Basalt Plain", 31.945, 37.125),
        ("W12-JO-38", "Jordan", "Harrat al-Sham - Azraq East-Central Harra Shelf", 31.885, 37.095),
        ("W12-JO-39", "Jordan", "Harrat al-Sham - Azraq Northeast Far Lava Terrace", 31.985, 37.175),
        ("W12-JO-40", "Jordan", "Harrat al-Sham - Azraq East-Southeast Kite Plain", 31.815, 37.085),
        ("W12-JO-41", "Jordan", "Harrat al-Sham - Azraq North-East Compound Shelf", 32.015, 37.225),
        ("W12-JO-42", "Jordan", "Harrat al-Sham - Azraq Far-Northeast Harra Fringe", 32.065, 37.275),
        # Extra high-yield Burqu/Wisad/Ruwayshid reserves
        ("W12-JO-43", "Jordan", "Harrat al-Sham - Burqu Far-East Basalt Plain", 32.595, 38.125),
        ("W12-JO-44", "Jordan", "Harrat al-Sham - Wisad East-Southeast Basalt Shelf", 31.895, 37.715),
        ("W12-JO-45", "Jordan", "Harrat al-Sham - Ruwayshid North-Central Kite Field", 32.535, 38.135),
        ("W12-JO-46", "Jordan", "Harrat al-Sham - Wadi Qattafi Far-West Lava Plain", 31.925, 37.265),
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


def build_mena_saudi_pool() -> List[Dict[str, Any]]:
    """Fresh Saudi Arabia basalt harraat sectors across Harrat Khaybar, Harrat Ithnayn,
    Harrat Uwayrid, AlUla, and Harrat Rahat."""
    raw = [
        # Harrat Khaybar (keyhole funerary pendants, kites, Mustatils)
        ("W12-SA-01", "Saudi Arabia", "Harrat Khaybar - Far-East Keyhole Pendant Plain", 25.865, 40.345),
        ("W12-SA-02", "Saudi Arabia", "Harrat Khaybar - Northeast Lava Kite Terrace", 26.025, 40.265),
        ("W12-SA-03", "Saudi Arabia", "Harrat Khaybar - East-Southeast Basalt Shelf", 25.715, 40.335),
        ("W12-SA-04", "Saudi Arabia", "Harrat Khaybar - Central-West Mustatil Plain", 25.825, 39.885),
        ("W12-SA-05", "Saudi Arabia", "Harrat Khaybar - Northwest Basalt Pendant Field", 25.965, 39.895),
        ("W12-SA-06", "Saudi Arabia", "Harrat Khaybar - Far-South Keyhole Terrace", 25.565, 40.065),
        ("W12-SA-07", "Saudi Arabia", "Harrat Khaybar - South-East Rim Kite Plain", 25.595, 40.225),
        ("W12-SA-08", "Saudi Arabia", "Harrat Khaybar - West-Southwest Basalt Shelf", 25.695, 39.875),
        # Harrat Ithnayn (pendants, kites, Mustatils)
        ("W12-SA-09", "Saudi Arabia", "Harrat Ithnayn - Far-East Pendant & Kite Plain", 26.345, 40.345),
        ("W12-SA-10", "Saudi Arabia", "Harrat Ithnayn - Northeast Lava Mustatil Field", 26.475, 40.295),
        ("W12-SA-11", "Saudi Arabia", "Harrat Ithnayn - Far-North Basalt Shelf", 26.575, 40.175),
        ("W12-SA-12", "Saudi Arabia", "Harrat Ithnayn - West-Northwest Keyhole Corridor", 26.385, 40.025),
        ("W12-SA-13", "Saudi Arabia", "Harrat Ithnayn - Southwest Basalt Kite Terrace", 26.225, 39.985),
        ("W12-SA-14", "Saudi Arabia", "Harrat Ithnayn - Far-South Pendant Plain", 26.115, 40.295),
        ("W12-SA-15", "Saudi Arabia", "Harrat Ithnayn - East-Southeast Lava Shelf", 26.215, 40.335),
        ("W12-SA-16", "Saudi Arabia", "Harrat Ithnayn - Far-Northwest Harra Plain", 26.495, 40.045),
        # Harrat Uwayrid (Mustatils, funerary avenues, kites)
        ("W12-SA-17", "Saudi Arabia", "Harrat Uwayrid - Far-North Mustatil Plateau", 26.985, 37.645),
        ("W12-SA-18", "Saudi Arabia", "Harrat Uwayrid - Far-East Basalt Kite Shelf", 26.825, 37.795),
        ("W12-SA-19", "Saudi Arabia", "Harrat Uwayrid - Southeast Lava Avenue Plain", 26.635, 37.795),
        ("W12-SA-20", "Saudi Arabia", "Harrat Uwayrid - South-Central Pendant Field", 26.475, 37.625),
        ("W12-SA-21", "Saudi Arabia", "Harrat Uwayrid - Far-West Basalt Rim", 26.755, 37.455),
        ("W12-SA-22", "Saudi Arabia", "Harrat Uwayrid - Northwest Enclosure Shelf", 26.875, 37.505),
        ("W12-SA-23", "Saudi Arabia", "Harrat Uwayrid - Southwest Lava Terrace", 26.585, 37.495),
        ("W12-SA-24", "Saudi Arabia", "Harrat Uwayrid - Central-East Harra Plain", 26.715, 37.835),
        # AlUla (Mustatils, funerary avenues, pendants, kites)
        ("W12-SA-25", "Saudi Arabia", "AlUla Far-Northeast Mustatil & Kite Plain", 27.085, 38.395),
        ("W12-SA-26", "Saudi Arabia", "AlUla Northeast Basalt Pendant Shelf", 26.975, 38.485),
        ("W12-SA-27", "Saudi Arabia", "AlUla East-Southeast Lava Corridor", 26.715, 38.545),
        ("W12-SA-28", "Saudi Arabia", "AlUla South-Southeast Basalt Kite Field", 26.585, 38.395),
        ("W12-SA-29", "Saudi Arabia", "AlUla Far-North Enclosure Terrace", 27.115, 38.245),
        ("W12-SA-30", "Saudi Arabia", "AlUla East-Central Pendant Plain", 26.845, 38.525),
        # Harrat Rahat (kites, keyhole pendants, stone enclosures)
        ("W12-SA-31", "Saudi Arabia", "Harrat Rahat North - Far-West Kite Plain", 24.195, 39.745),
        ("W12-SA-32", "Saudi Arabia", "Harrat Rahat North - East Lava Pendant Shelf", 24.145, 40.065),
        ("W12-SA-33", "Saudi Arabia", "Harrat Rahat Central-North Basalt Field", 23.985, 39.885),
        ("W12-SA-34", "Saudi Arabia", "Harrat Rahat Central-West Enclosure Terrace", 23.915, 39.785),
        ("W12-SA-35", "Saudi Arabia", "Harrat Rahat Central-East Mustatil Plain", 23.825, 40.095),
        ("W12-SA-36", "Saudi Arabia", "Harrat Rahat South-East Basalt Kite Shelf", 23.665, 39.965),
        ("W12-SA-37", "Saudi Arabia", "Harrat Rahat North-Central Lava Terrace", 24.245, 39.925),
        ("W12-SA-38", "Saudi Arabia", "Harrat Rahat Central-South Harra Plain", 23.725, 39.845),
        ("W12-SA-39", "Saudi Arabia", "Harrat Rahat East-Northeast Pendant Corridor", 24.025, 40.145),
        ("W12-SA-40", "Saudi Arabia", "Harrat Rahat Far-East Basalt Shelf", 23.895, 40.165),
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


# ---------------------------------------------------------------------------
# 2. US_3DEP_LIDAR Pool (14 live-verified flat wooded terraces & mesas, NO AR!)
# ---------------------------------------------------------------------------

def build_us_wave12_pool() -> List[Dict[str, Any]]:
    """Fresh US 3DEP flat wooded river-terrace & mesa tiles across AL, IN, IL, TN, WI, NM."""
    raw = [
        # Alabama — Black Warrior / Tombigbee River wooded terraces
        ("W12-US-AL01", "Alabama - Black Warrior River / Fosters Wooded Terrace", 33.085, -87.695, "AL Black Warrior"),
        ("W12-US-AL02", "Alabama - Black Warrior River / Moundville East Terrace", 32.985, -87.585, "AL Black Warrior"),
        ("W12-US-AL03", "Alabama - Black Warrior River / Stewart South Terrace", 32.895, -87.665, "AL Black Warrior"),
        ("W12-US-AL04", "Alabama - Tombigbee River / Demopolis North Terrace", 32.575, -87.845, "AL Tombigbee"),
        ("W12-US-AL05", "Alabama - Tombigbee River / Forkland East Terrace", 32.645, -87.895, "AL Tombigbee"),
        ("W12-US-AL06", "Alabama - Tombigbee River / Aliceville South Terrace", 33.065, -88.175, "AL Tombigbee"),
        # Indiana — White / Wabash River wooded terraces
        ("W12-US-IN01", "Indiana - White River / Anderson East Terrace", 40.105, -85.625, "IN White River"),
        ("W12-US-IN02", "Indiana - White River / Noblesville North Terrace", 40.085, -86.015, "IN White River"),
        ("W12-US-IN03", "Indiana - White River / Spencer South Terrace", 39.255, -86.785, "IN White River"),
        ("W12-US-IN04", "Indiana - Wabash River / Mt Vernon North Terrace", 37.985, -87.895, "IN Wabash River"),
        ("W12-US-IN05", "Indiana - Wabash River / Vincennes South Terrace", 38.625, -87.545, "IN Wabash River"),
        ("W12-US-IN06", "Indiana - Wabash River / Terre Haute South Terrace", 39.395, -87.435, "IN Wabash River"),
        # Illinois — Cahokia / American Bottom & Kincaid wooded terraces
        ("W12-US-IL01", "Illinois - American Bottom / Granite City East Terrace", 38.735, -90.085, "IL Cahokia"),
        ("W12-US-IL02", "Illinois - American Bottom / Caseyville Bluff Terrace", 38.645, -90.055, "IL Cahokia"),
        ("W12-US-IL03", "Illinois - American Bottom / East Carondelet Terrace", 38.555, -90.225, "IL Cahokia"),
        ("W12-US-IL04", "Illinois - Kincaid / Hamletsburg Wooded Terrace", 37.155, -88.435, "IL Kincaid"),
        ("W12-US-IL05", "Illinois - Kincaid / Golconda South Terrace", 37.335, -88.495, "IL Kincaid"),
        ("W12-US-IL06", "Illinois - Ohio River / Metropolis West Terrace", 37.175, -88.785, "IL Kincaid"),
        # Tennessee — Pinson / Shiloh wooded terraces
        ("W12-US-TN01", "Tennessee - Forked Deer / Pinson West Wooded Terrace", 35.465, -88.715, "TN Pinson"),
        ("W12-US-TN02", "Tennessee - Forked Deer / Beech Bluff East Terrace", 35.585, -88.645, "TN Pinson"),
        ("W12-US-TN03", "Tennessee - Forked Deer / Henderson North Terrace", 35.475, -88.665, "TN Pinson"),
        ("W12-US-TN04", "Tennessee - Tennessee River / Shiloh West Terrace", 35.145, -88.365, "TN Shiloh"),
        ("W12-US-TN05", "Tennessee - Tennessee River / Crump North Terrace", 35.245, -88.315, "TN Shiloh"),
        ("W12-US-TN06", "Tennessee - Tennessee River / Pickwick East Terrace", 35.065, -88.245, "TN Shiloh"),
        # Wisconsin — Aztalan / Crawfish & Rock River wooded terraces
        ("W12-US-WI01", "Wisconsin - Crawfish River / Aztalan North Terrace", 43.095, -88.865, "WI Aztalan"),
        ("W12-US-WI02", "Wisconsin - Crawfish River / Aztalan South Terrace", 43.035, -88.865, "WI Aztalan"),
        ("W12-US-WI03", "Wisconsin - Crawfish River / Milford East Terrace", 43.095, -88.815, "WI Aztalan"),
        ("W12-US-WI04", "Wisconsin - Rock River / Jefferson North Terrace", 43.025, -88.815, "WI Aztalan"),
        ("W12-US-WI05", "Wisconsin - Rock River / Fort Atkinson West Terrace", 42.935, -88.885, "WI Aztalan"),
        # New Mexico — Chaco / San Juan flat mesa tops
        ("W12-US-NM01", "New Mexico - Chaco Plateau / Chacra Mesa East Flat", 36.025, -107.885, "NM Chaco/San Juan"),
        ("W12-US-NM02", "New Mexico - Chaco Plateau / North Mesa Bench", 36.095, -107.945, "NM Chaco/San Juan"),
        ("W12-US-NM03", "New Mexico - Chaco Plateau / West Rim Flat Mesa", 36.075, -108.045, "NM Chaco/San Juan"),
        ("W12-US-NM04", "New Mexico - San Juan Basin / Aztec East Terrace", 36.825, -107.945, "NM Chaco/San Juan"),
        ("W12-US-NM05", "New Mexico - San Juan Basin / Bloomfield South Mesa", 36.685, -107.985, "NM Chaco/San Juan"),
        ("W12-US-NM06", "New Mexico - San Juan Basin / Gallegos Canyon Flat", 36.595, -108.085, "NM Chaco/San Juan"),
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
            "half_size_m": 500,
            "res_m": 1.0,
            "area_km2": 1.0,
        }
        for zid, reg, lat, lon, corr in raw
    ]


# ---------------------------------------------------------------------------
# Strict US 3DEP Flat-Isolated Barrow-Strict Gate (slope <= 7.0°)
# ---------------------------------------------------------------------------

def _passes_us_wave12_gate(
    det: Dict[str, Any],
    dtm: np.ndarray,
    slrm: np.ndarray,
    px_m: float,
) -> bool:
    morph = str(det.get("morphology", ""))
    if morph not in ("barrow_mound", "annular_ringwork", "rectilinear_enclosure", "stepped_platform"):
        return False

    slope = float(det.get("mean_slope_deg", 0.0))
    relief = float(det.get("relief_amplitude_cm", 0.0))
    diam = float(det.get("diameter_or_length_m", 0.0))
    sym = float(det.get("radial_or_ortho_score", 0.0))
    az = float(det.get("azimuth_coverage", sym))
    tile_mad = float(det.get("tile_mad_cm", 0.0))

    if slope > 7.0 or tile_mad > 14.5:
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

    ann_mask = (rr >= rad_px * 1.35) & (rr <= rad_px * 2.35) & np.isfinite(slrm_fp)
    ann_vals = slrm_fp[ann_mask]
    if ann_vals.size < 24:
        return False
    if float(np.mean(np.abs(ann_vals) < 0.21)) < 0.64:
        return False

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
# Theater Runner 1: MENA_ARID (20 Jordan z=18 + 16 Saudi z=17/18 = 36 tiles)
# ---------------------------------------------------------------------------

def run_mena_wave12(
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
        _log(f"\n=== [W12 MENA PROBE: {label}] Probing {len(pool)} tiles (target={target_n}) ===")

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
        sel = verified[: target_n + 6]
        _log(f"=== [W12 MENA PROBE: {label}] Verified {len(verified)}/{len(pool)}, queued {len(sel)} (goal={target_n}) ===")
        return sel

    jo_queue = _probe(build_mena_jordan_pool(), 20, "Jordan Black Desert z=18")
    sa_queue = _probe(build_mena_saudi_pool(), 16, "Saudi Harraat z=17/18")

    stats: Dict[str, Any] = {
        "theater": "MENA_ARID",
        "wave": WAVE_TAG,
        "tiles_requested": 0,
        "tiles_ok": 0,
        "jordan_tiles": 0,
        "saudi_tiles": 0,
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
                    "detector_template_m": round(diam_m, 1),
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

        _log(f"  [MENA-W12] {zid:10s} z={zm} raw={len(raw_cands):2d} geom={len(promising)} tier1={len(out)} (mod={mk} known={kk} lowBF={below_gate})")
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

    _drain_subqueue(jo_queue, 20, "jordan_tiles")
    _drain_subqueue(sa_queue, 16, "saudi_tiles")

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
        cid = f"CHT-MENA-{901 + len(final_cands):03d}"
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
    stats["jordan_forwarded"] = sum(1 for c in final_cands if c["country"] == "Jordan")
    stats["saudi_forwarded"] = sum(1 for c in final_cands if c["country"] == "Saudi Arabia")
    stats["elapsed_s"] = round(time.time() - t0, 1)
    _log(
        f"=== [W12 MENA_ARID DONE] {stats['tiles_ok']} tiles (JO={stats['jordan_tiles']}, SA={stats['saudi_tiles']}, "
        f"{stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{stats['tier1_ironclad_pool']} "
        f"(JO={stats['jordan_forwarded']}, SA={stats['saudi_forwarded']}) in {stats['elapsed_s']:.1f}s ==="
    )
    return final_cands, stats


# ---------------------------------------------------------------------------
# Theater Runner 2: US_3DEP_LIDAR (14 live-verified flat terrace & mesa tiles)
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


def run_us_wave12(
    cal: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    workers: int = 3,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    target_tiles = THEATER_TARGET_TILES["US_3DEP_LIDAR"]
    cap = THEATER_CAP["US_3DEP_LIDAR"]

    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    for z in build_us_wave12_pool():
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 1000.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    _log(
        f"\n=== [W12 US_3DEP_LIDAR] {len(fresh_pool)} fresh pool tiles "
        f"(target={target_tiles} live-verified, cap={cap}, slope<=7.0°, zero water, zero AR) ==="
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

        if med_slope > 7.0 or tile_mad_cm > 16.0:
            _log(f"  [US-SLP]  {zid}: med_slope={med_slope}° tile_mad={tile_mad_cm}cm")
            return [], False, 0.0, 0, 0, 0, 0, 0, z, med_slope, tile_mad_cm

        raw_cands = _detect_lidar_with_v2(dtm, pix_m, dtm_meta, min_snr=3.3, max_candidates=24)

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
            if not _passes_us_wave12_gate(c, dtm, tile_slrm, pix_m):
                continue
            promising.append(c)

        promising.sort(
            key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.4 + 0.6 * float(c.get("radial_or_ortho_score", 0.0))),
            reverse=True,
        )
        promising = promising[:4]
        _log(f"  [US-W12] {zid:11s} | {area_km2:.2f} km² | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | raw={len(raw_cands):2d} pass={len(promising)}")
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
                    "detector_template_m": round(diam_m, 1),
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
        cid = f"CHT-US-{901 + len(final_cands):03d}"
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
        f"=== [W12 US_3DEP_LIDAR DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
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
                "campaign": "CHTHONOS v3.4 Operation Frontier Expansion - Wave 12 MENA & US Sweep",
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
        "detector_template_m",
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
        "campaign": "CHTHONOS v3.4 Operation Frontier Expansion - Wave 12 MENA & US Sweep",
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
        f"\n[MERGED WAVE 12 MENA+US] {total_tiles} tiles ({total_area:.2f} km²), "
        f"{len(all_cands)} Tier-1 Ironclad candidates -> {stats['by_theater_counts']}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.4 Wave 12 Arid MENA & US 3DEP Discovery Sweep")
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
    _log(f"[v3.4 Wave 12] Loaded {len(prior_pts)} prior exclusion points (clearance >= {MIN_CLEARANCE_M}m) | frozen={cal.get('frozen')}")

    if args.check_pools:
        for name, pool in [
            ("MENA_JORDAN", build_mena_jordan_pool()),
            ("MENA_SAUDI", build_mena_saudi_pool()),
            ("US_3DEP_LIDAR", build_us_wave12_pool()),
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
            _log(f"  [POOL CHECK] {name:16s}: {len(fresh):2d}/{len(pool):2d} fresh (>= {MIN_TILE_CLEARANCE_M}m from prior)")
        return

    theaters = list(ALL_THEATERS) if args.theater == "ALL" else [args.theater]
    for th in theaters:
        if th == "MENA_ARID":
            cands, stats = run_mena_wave12(cal, prior_pts, workers=args.workers)
        elif th == "US_3DEP_LIDAR":
            cands, stats = run_us_wave12(cal, prior_pts, workers=min(3, args.workers))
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
