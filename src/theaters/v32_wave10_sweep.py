"""CHTHONOS v3.2 ("Operation Meridian") — Wave 10 High-Yield Discovery Sweep.

Executes Wave 10 across the 4 highest-yielding theaters using 700-series IDs:
  1. MENA_ARID         (28 fresh crisp tiles, ~22.7 km², CHT-MENA-701.., cap top 18 Tier-1)
     - 20 fresh Jordan z=18 basalt harraat tiles (Ruwayshid, Qasr Burqu, Wisad Pools,
       Wadi Qattafi, Jabal Qurma, Azraq East)
     - 8 fresh Saudi z=17/18 Harrat Khaybar / Uwayrid / AlUla tiles
     - placeholder_frac == 0.0, slope <= 6.5 deg, ExG <= 0.008, S1 RTC SAR + COP-DEM
  2. SCOTLAND_LIDAR_1M (22 fresh 1m AWS Open Data COG tiles, ~14.1 km², CHT-SC-701.., cap top 12 Tier-1)
     - Scottish Borders, Dumfries & Galloway, East Lothian, Perthshire/Strathmore
       (Gask Ridge & Roman camps), Aberdeenshire, Fife (avoiding coal-mining districts)
     - --flat-isolated --barrow-strict + deep-forest/open-plateau rect_v2
  3. FRANCE_LIDAR_HD   (16 fresh dead-flat 0.5m IGN LiDAR HD tiles, ~5.8 km², CHT-FR-701.., cap top 8 Tier-1)
     - STRICTLY dead-flat (slope <= 5.5 deg, tile_mad <= 10.0 cm) Burgundy Chatillonais/Langres
       & Alsace Haguenau interior plateaus (NO WWI Compiegne craters, NO steep ravines)
  4. NETHERLANDS_AHN4  (16 fresh dead-flat 0.5m PDOK AHN4 tiles, ~5.3 km², CHT-NL-701.., cap top 8 Tier-1)
     - Veluwe, Drenthe, Utrechtse Heuvelrug, Noord-Brabant (--flat-isolated --barrow-strict, slope <= 5.5 deg)

Strict Safeguards:
  - >= 500 m spatial clearance from ALL prior v1.0-v3.1 tiles & candidates (>= 1000 m tile centers).
  - Locked data/validation/frozen_gates.json strict Tier-1 Ironclad pre-filter:
      raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5,
      radial_or_ortho_score >= 0.51, osm_modern_kill == False, UNCHARTED_CANDIDATE.
  - Strict ownership: src/theaters/v32_wave10_sweep.py, data/processed/v32_wave10_*,
    data/processed/patches/CHT-*-7*.npz.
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
    _esri_placeholder_fraction,
    fetch_cop_dem,
    fetch_esri_imagery,
    fetch_fr_lidarhd_dtm,
    fetch_nl_ahn4_dtm,
    fetch_scotland_dtm,
    fetch_sentinel1_sar,
    fetch_sentinel2_cropmark,
)
from src.core.detectors import (
    detect_arid_optical_structures,
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
)
from src.core.lidar_viz import compute_slrm
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters.global_sweep import (
    _clean_registry_block,
    _crop_centered_2d,
    _estimate_cop_dem_slope_deg,
    _estimate_green_crop_fraction,
    _is_esri_placeholder,
)
from src.theaters.v2_expansion_sweep import get_mena_wave4_zones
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
)
from src.theaters.v31_mena_sweep import (
    get_mena_wave9_jordan_pool,
    get_mena_wave9_saudi_pool,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "patches"
RUNS_DIR = DATA_DIR / "v32_wave10_runs"
OUT_CANDS_JSON = DATA_DIR / "v32_wave10_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v32_wave10_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v32_wave10_stats.json"

WAVE_TAG = "v3.2_meridian_wave10"
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0

ALL_THEATERS = (
    "MENA_ARID",
    "SCOTLAND_LIDAR_1M",
    "FRANCE_LIDAR_HD",
    "NETHERLANDS_AHN4",
)

THEATER_PREFIX = {
    "MENA_ARID": "CHT-MENA",
    "SCOTLAND_LIDAR_1M": "CHT-SC",
    "FRANCE_LIDAR_HD": "CHT-FR",
    "NETHERLANDS_AHN4": "CHT-NL",
}

THEATER_CAP = {
    "MENA_ARID": 18,
    "SCOTLAND_LIDAR_1M": 12,
    "FRANCE_LIDAR_HD": 8,
    "NETHERLANDS_AHN4": 8,
}

THEATER_TARGET_TILES = {
    "MENA_ARID": 28,
    "SCOTLAND_LIDAR_1M": 22,
    "FRANCE_LIDAR_HD": 16,
    "NETHERLANDS_AHN4": 16,
}

THEATER_LIDAR_SOURCE = {
    "SCOTLAND_LIDAR_1M": "SCOTLAND_LIDAR_1m",
    "FRANCE_LIDAR_HD": "FR_IGN_LIDAR_HD_05m",
    "NETHERLANDS_AHN4": "PDOK_AHN4_0.5m_DTM",
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Comprehensive Prior Exclusion Index (>= 500 m Hard Guard across v1.0-v3.1)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all prior v1.0-v3.1 JSON files & hardcoded pools."""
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
        if fp.name.startswith("v32_wave10") or "v32_wave10_runs" in fp.parts:
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass

    # Include hardcoded prior MENA pools as extra defense-in-depth
    for z in (
        get_mena_wave4_zones()
        + get_mena_jordan_pool()
        + get_mena_saudi_pool()
        + get_mena_wave9_jordan_pool()
        + get_mena_wave9_saudi_pool()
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
# 1. MENA_ARID Pools (20 Jordan z=18 + 8 Saudi z=17/18 -> 28 tiles, ~22.7 km2)
# ---------------------------------------------------------------------------

def build_mena_jordan_pool() -> List[Dict[str, Any]]:
    """38 fresh Jordanian Black Desert (Harrat al-Sham) basalt sectors across 6 hot corridors."""
    raw = [
        # Round 1: Interleaved across the 6 highest-yield Jordan harraat corridors
        ("W10-JO-01", "Jordan", "Harrat al-Sham - Ruwayshid South-East Basalt Kite Plain", 32.362, 38.078),
        ("W10-JO-02", "Jordan", "Harrat al-Sham - Qasr Burqu West-Central Kite Field", 32.648, 37.785),
        ("W10-JO-03", "Jordan", "Harrat al-Sham - Wisad Pools Far-North-East Wheel Shelf", 32.068, 37.642),
        ("W10-JO-04", "Jordan", "Harrat al-Sham - Wadi Qattafi South-East Basalt Mesa", 31.838, 37.432),
        ("W10-JO-05", "Jordan", "Harrat al-Sham - Jabal Qurma South-West Cairn & Wheel Field", 31.718, 37.235),
        ("W10-JO-06", "Jordan", "Harrat al-Sham - Azraq East Central-West Harra Shelf", 31.845, 37.088),
        # Round 2
        ("W10-JO-07", "Jordan", "Harrat al-Sham - Ruwayshid West-Central Harra Fringe", 32.425, 37.988),
        ("W10-JO-08", "Jordan", "Harrat al-Sham - Qasr Burqu North-West Basalt Kite Corridor", 32.748, 37.875),
        ("W10-JO-09", "Jordan", "Harrat al-Sham - Wisad Pools Central-West Wheel Plateau", 31.995, 37.482),
        ("W10-JO-10", "Jordan", "Harrat al-Sham - Wadi Qattafi North-East Lava Shelf", 31.958, 37.358),
        ("W10-JO-11", "Jordan", "Harrat al-Sham - Jabal Qurma North-West Basalt Enclosure", 31.825, 37.212),
        ("W10-JO-12", "Jordan", "Harrat al-Sham - Azraq East North-West Basalt Plain", 31.925, 37.125),
        # Round 3
        ("W10-JO-13", "Jordan", "Harrat al-Sham - Ruwayshid South-West Basalt Wheel Field", 32.305, 37.965),
        ("W10-JO-14", "Jordan", "Harrat al-Sham - Qasr Burqu Far-West Basalt Harra", 32.612, 37.762),
        ("W10-JO-15", "Jordan", "Harrat al-Sham - Wisad Pools South-Central Basalt Terrace", 31.892, 37.542),
        ("W10-JO-16", "Jordan", "Harrat al-Sham - Wadi Qattafi West-Central Basalt Plain", 31.895, 37.292),
        ("W10-JO-17", "Jordan", "Harrat al-Sham - Jabal Qurma Far-South-East Harra", 31.702, 37.328),
        ("W10-JO-18", "Jordan", "Harrat al-Sham - Azraq East Far-North-East Basalt Plain", 31.982, 37.185),
        # Round 4
        ("W10-JO-19", "Jordan", "Harrat al-Sham - Ruwayshid Central-West Kite Corridor", 32.488, 37.992),
        ("W10-JO-20", "Jordan", "Harrat al-Sham - Qasr Burqu South-East Basalt Kite Plain", 32.518, 37.982),
        ("W10-JO-21", "Jordan", "Harrat al-Sham - Wisad Pools East-Southeast Basalt Shelf", 31.918, 37.658),
        ("W10-JO-22", "Jordan", "Harrat al-Sham - Wadi Qattafi Far-South Basalt Mesa", 31.785, 37.392),
        ("W10-JO-23", "Jordan", "Harrat al-Sham - Jabal Qurma East-Central Wheel Field", 31.762, 37.358),
        ("W10-JO-24", "Jordan", "Harrat al-Sham - Azraq East South-Central Lava Shelf", 31.792, 37.158),
        # Round 5 (Reserves to guarantee 20 crisp z=18 tiles)
        ("W10-JO-25", "Jordan", "Harrat al-Sham - Ruwayshid North-Central Basalt Shelf", 32.558, 38.072),
        ("W10-JO-26", "Jordan", "Harrat al-Sham - Qasr Burqu Far-North Basalt Kite Plain", 32.768, 37.945),
        ("W10-JO-27", "Jordan", "Harrat al-Sham - Wisad Pools Far-East-Northeast Plateau", 32.022, 37.688),
        ("W10-JO-28", "Jordan", "Harrat al-Sham - Wadi Qattafi North-Central Wheel Field", 31.948, 37.425),
        ("W10-JO-29", "Jordan", "Harrat al-Sham - Ruwayshid South-Southeast Harra Plain", 32.288, 38.055),
        ("W10-JO-30", "Jordan", "Harrat al-Sham - Qasr Burqu South-Central Kite Corridor", 32.558, 37.872),
        ("W10-JO-31", "Jordan", "Harrat al-Sham - Wisad Pools West-Southwest Basalt Shelf", 31.935, 37.458),
        ("W10-JO-32", "Jordan", "Harrat al-Sham - Ruwayshid East-Southeast Kite Plain", 32.415, 38.095),
        ("W10-JO-33", "Jordan", "Harrat al-Sham - Qasr Burqu East-Northeast Basalt Plain", 32.685, 38.045),
        ("W10-JO-34", "Jordan", "Harrat al-Sham - Wisad Pools North-Central Wheel Field", 32.085, 37.558),
        ("W10-JO-35", "Jordan", "Harrat al-Sham - Jabal Qurma Central-South Basalt Plain", 31.742, 37.248),
        ("W10-JO-36", "Jordan", "Harrat al-Sham - Azraq East Far-West Harra Fringe", 31.888, 37.075),
        ("W10-JO-37", "Jordan", "Harrat al-Sham - Ruwayshid Far-West Basalt Kite Plain", 32.368, 37.925),
        ("W10-JO-38", "Jordan", "Harrat al-Sham - Qasr Burqu Central-North Wheel Shelf", 32.705, 37.895),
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
    """20 fresh Saudi Arabia basalt harraat sectors (Harrat Khaybar, Uwayrid, AlUla)."""
    raw = [
        ("W10-SA-01", "Saudi Arabia", "Harrat Khaybar - Central-East Kite & Mustatil Plain", 25.835, 40.155),
        ("W10-SA-02", "Saudi Arabia", "Harrat Uwayrid - North-East Mustatil & Avenue Shelf", 26.815, 37.725),
        ("W10-SA-03", "Saudi Arabia", "AlUla North-West - Basalt Funerary & Kite Terrace", 26.965, 38.115),
        ("W10-SA-04", "Saudi Arabia", "Harrat Khaybar - North-Central Basalt Pendant Field", 26.045, 40.045),
        ("W10-SA-05", "Saudi Arabia", "Harrat Uwayrid - Central-East Basalt Enclosure Plain", 26.675, 37.695),
        ("W10-SA-06", "Saudi Arabia", "AlUla East-Central - Mustatil & Cairn Corridor", 26.815, 38.265),
        ("W10-SA-07", "Saudi Arabia", "Harrat Khaybar - South-Central Lava Kite Shelf", 25.715, 40.025),
        ("W10-SA-08", "Saudi Arabia", "Harrat Uwayrid - West-Northwest Basalt Plateau", 26.765, 37.535),
        ("W10-SA-09", "Saudi Arabia", "AlUla South-Central - Basalt Kite & Pendant Plain", 26.695, 38.195),
        ("W10-SA-10", "Saudi Arabia", "Harrat Khaybar - West-Southwest Basalt Harra", 25.745, 39.915),
        ("W10-SA-11", "Saudi Arabia", "Harrat Uwayrid - South-West Mustatil Terrace", 26.555, 37.585),
        ("W10-SA-12", "Saudi Arabia", "AlUla Far-North-East - Basalt Kite Plain", 27.035, 38.245),
        ("W10-SA-13", "Saudi Arabia", "Harrat Khaybar - Far-East Basalt Kite Corridor", 25.895, 40.235),
        ("W10-SA-14", "Saudi Arabia", "Harrat Uwayrid - Far-North-East Basalt Shelf", 26.895, 37.685),
        ("W10-SA-15", "Saudi Arabia", "AlUla East-Southeast - Basalt Enclosure Shelf", 26.725, 38.395),
        ("W10-SA-16", "Saudi Arabia", "Harrat Khaybar - South-East Lava Mustatil Field", 25.605, 40.095),
        ("W10-SA-17", "Saudi Arabia", "Harrat Uwayrid - Central-South Pendant Corridor", 26.625, 37.625),
        ("W10-SA-18", "Saudi Arabia", "AlUla North-Central - Basalt Cairn Field", 26.885, 38.195),
        ("W10-SA-19", "Saudi Arabia", "Harrat Khaybar - North-West Fringe Basalt Plain", 25.965, 39.895),
        ("W10-SA-20", "Saudi Arabia", "Harrat Khaybar - Far-South-East Basalt Shelf", 25.565, 40.185),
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
            "require_z18": False,
        }
        for zid, country, reg, lat, lon in raw
    ]


# ---------------------------------------------------------------------------
# 2. SCOTLAND_LIDAR_1M Pool (22 fresh 1m tiles, ~14.1 km2, avoiding coal districts)
# ---------------------------------------------------------------------------

def build_scotland_wave10_pool() -> List[Dict[str, Any]]:
    """34 fresh Scottish LiDAR zones across 6 archaeologically rich corridors (avoiding coalfields)."""
    # (zone_id, region, corridor, lat, lon, deep_woodland_interior, open_plateau, landcover)
    specs = [
        # 1. Scottish Borders (Dere Street, Teviotdale, Tweed, Cheviot foothills)
        ("W10-SC01", "Scottish Borders", "Dere Street - Ancrum / Peniel Heugh ridge", 55.522, -2.592, True, True, "woodland_plateau"),
        ("W10-SC02", "Scottish Borders", "Dere Street - Hounam / Oxnam upland plateau", 55.492, -2.442, False, True, "pastoral_plateau"),
        ("W10-SC03", "Scottish Borders", "Tweed Valley - Melrose / Newstead Roman hinterland", 55.598, -2.685, False, True, "fluvial_terrace"),
        ("W10-SC04", "Scottish Borders", "Teviotdale - Denholm / Minto estate woodland", 55.468, -2.675, True, True, "estate_woodland"),
        ("W10-SC05", "Scottish Borders", "Tweed Valley - Coldstream / Swinton coastal plain", 55.682, -2.285, False, True, "pastoral_plateau"),
        # 2. Perthshire / Strathmore (Gask Ridge & Roman marching camps)
        ("W10-SC06", "Perthshire / Strathmore", "Gask Ridge - Ardoch / Braco Roman camp terrace", 56.268, -3.868, False, True, "roman_camp_terrace"),
        ("W10-SC07", "Perthshire / Strathmore", "Gask Ridge - Trinity Gask / Madderty woodland", 56.352, -3.668, True, True, "roman_ridge_woodland"),
        ("W10-SC08", "Perthshire / Strathmore", "Strathmore - Inchtuthil / Caputh Tay terrace", 56.542, -3.448, True, True, "roman_woodland_terrace"),
        ("W10-SC09", "Perthshire / Strathmore", "Strathmore - Meigle / Alyth Isla plain", 56.592, -3.175, False, True, "strath_plain"),
        ("W10-SC10", "Perthshire / Strathmore", "Strathearn - Crieff / Muthill Drummond woods", 56.332, -3.845, True, True, "estate_woodland"),
        # 3. East Lothian (Tyne Valley / Lammermuir foothills / coastal plain — away from west coalfield)
        ("W10-SC11", "East Lothian", "Tyne Valley - Haddington / Samuelston terrace", 55.948, -2.815, False, True, "pastoral_terrace"),
        ("W10-SC12", "East Lothian", "Coastal Plain - Gullane / Dirleton plateau", 56.038, -2.795, False, True, "coastal_plateau"),
        ("W10-SC13", "East Lothian", "Tyne Valley - Tyninghame / Whitekirk woodland", 56.015, -2.635, True, True, "coastal_woodland"),
        ("W10-SC14", "East Lothian", "Lammermuir Foothills - Stenton / Spott plateau", 55.955, -2.585, True, True, "foothill_woodland"),
        # 4. Dumfries & Galloway (Annandale Roman corridor, Nithsdale, Galloway)
        ("W10-SC15", "Dumfries & Galloway", "Annandale - Moffat / Beattock Roman corridor", 55.312, -3.435, False, True, "roman_corridor_pasture"),
        ("W10-SC16", "Dumfries & Galloway", "Annandale - Lochmaben / Hightae terrace", 55.118, -3.435, False, True, "fluvial_terrace"),
        ("W10-SC17", "Dumfries & Galloway", "Nithsdale - Dalswinton / Auldgirth Roman terrace", 55.145, -3.665, False, True, "roman_camp_terrace"),
        ("W10-SC18", "Dumfries & Galloway", "Galloway - Kirkcudbright / Borgue coastal terrace", 54.825, -4.115, False, True, "coastal_pasture"),
        # 5. Aberdeenshire (Donside Roman camp corridor, Deeside, Ythan Valley)
        ("W10-SC19", "Aberdeenshire", "Donside - Alford / Keig gentle terrace", 57.242, -2.675, True, True, "foothill_woodland"),
        ("W10-SC20", "Aberdeenshire", "Donside - Oldmeldrum / Daviot rolling plateau", 57.345, -2.355, False, True, "rolling_plateau"),
        ("W10-SC21", "Aberdeenshire", "Deeside - Kincardine O'Neil / Torphins woods", 57.105, -2.635, True, True, "deeside_woodland"),
        ("W10-SC22", "Aberdeenshire", "Ythan Valley - Turriff / Fyvie pastoral plateau", 57.465, -2.385, False, True, "rolling_plateau"),
        # 6. Fife (North & East Fife ONLY — strictly avoiding West Fife coal districts!)
        ("W10-SC23", "Fife", "Howe of Fife - Ladybank / Kettlebridge terrace", 56.275, -3.115, True, True, "fluvial_terrace"),
        ("W10-SC24", "Fife", "Eden Valley - Ceres / Peat Inn gentle plateau", 56.288, -2.935, False, True, "pastoral_plateau"),
        ("W10-SC25", "Fife", "North Fife - Newburgh / Lindores Tay terrace", 56.345, -3.215, True, True, "fluvial_woodland"),
        ("W10-SC26", "Fife", "East Neuk - St Andrews / Cameron upland plain", 56.305, -2.815, False, True, "coastal_plateau"),
        # Backups across all 6 corridors
        ("W10-SC27", "Scottish Borders", "Leader Water - Earlston / Cowdenknowes terrace", 55.635, -2.685, True, True, "woodland_plateau"),
        ("W10-SC28", "Perthshire / Strathmore", "Strathmore - Forfar / Glamis Roman camp plain", 56.625, -2.965, False, True, "strath_plain"),
        ("W10-SC29", "East Lothian", "East Lothian - Dunbar / Innerwick coastal plain", 55.975, -2.475, False, True, "coastal_plateau"),
        ("W10-SC30", "Dumfries & Galloway", "Annandale - Gretna / Kirkpatrick Fleming plain", 55.025, -3.145, False, True, "pastoral_terrace"),
        ("W10-SC31", "Aberdeenshire", "Deeside - Aboyne / Birse woodland terrace", 57.065, -2.765, True, True, "deeside_woodland"),
        ("W10-SC32", "Fife", "North Fife - Tayport / Morton Lochs inland woods", 56.425, -2.885, True, True, "coastal_woodland"),
        ("W10-SC33", "Scottish Borders", "Tweed Valley - Peebles / Lyne Roman fort terrace", 55.652, -3.255, False, True, "roman_camp_terrace"),
        ("W10-SC34", "Perthshire / Strathmore", "Strathearn - Auchterarder / Blackford plain", 56.285, -3.725, False, True, "pastoral_plateau"),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "SCOTLAND_LIDAR_1M",
            "country": "Scotland (UK)",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 400.0,
            "res_m": 1.0,
            "deep_woodland_interior": wood,
            "open_plateau": plat,
            "landcover": lc,
        }
        for zid, reg, corr, lat, lon, wood, plat, lc in specs
    ]


# ---------------------------------------------------------------------------
# 3. FRANCE_LIDAR_HD Pool (16 dead-flat 0.5m tiles, ~5.8 km2)
#    STRICTLY Burgundy Chatillonais/Langres & Alsace Haguenau interior plateaus
#    (NO WWI Compiegne craters, NO steep ravines; slope <= 5.5 deg, tile_mad <= 10 cm)
# ---------------------------------------------------------------------------

def build_france_wave10_pool() -> List[Dict[str, Any]]:
    """34 dead-flat interior plateau zones in Burgundy Chatillonais/Langres & Alsace Haguenau."""
    specs = [
        # Alsace — Foret de Haguenau (dead-flat Rhine alluvial terrace, Hallstatt tumulus goldmine)
        ("W10-FR01", "Alsace — Foret de Haguenau North-Central", "Haguenau Alluvial Terrace", 48.875, 7.825),
        ("W10-FR02", "Alsace — Foret de Haguenau North-East", "Haguenau Alluvial Terrace", 48.882, 7.878),
        ("W10-FR03", "Alsace — Foret de Haguenau Far-East (Soufflenheim)", "Haguenau Alluvial Terrace", 48.855, 7.955),
        ("W10-FR04", "Alsace — Foret de Haguenau East-Southeast (Schirrhein)", "Haguenau Alluvial Terrace", 48.828, 7.935),
        ("W10-FR05", "Alsace — Foret de Haguenau West-Central (Mertzwiller)", "Haguenau Alluvial Terrace", 48.852, 7.735),
        ("W10-FR06", "Alsace — Foret de Haguenau Far-North (Surbourg)", "Haguenau Alluvial Terrace", 48.898, 7.848),
        ("W10-FR07", "Alsace — Foret de Haguenau North-West (Gundershoffen)", "Haguenau Alluvial Terrace", 48.888, 7.758),
        ("W10-FR08", "Alsace — Foret de Haguenau South-Central (Marienthal)", "Haguenau Alluvial Terrace", 48.802, 7.835),
        ("W10-FR09", "Alsace — Foret de Haguenau Far-Northeast (Betschdorf)", "Haguenau Alluvial Terrace", 48.885, 7.925),
        ("W10-FR10", "Alsace — Foret de Haguenau Far-West (Neubourg)", "Haguenau Alluvial Terrace", 48.832, 7.715),
        # Burgundy — Chatillonais / Foret de Chatillon & Langres Interior Plateaus (dead-flat limestone)
        ("W10-FR11", "Burgundy — Chatillonais Plateau (Villiers-le-Duc N)", "Chatillonais Limestone Plateau", 47.858, 4.695),
        ("W10-FR12", "Burgundy — Chatillonais Plateau (Maisey-le-Duc E)", "Chatillonais Limestone Plateau", 47.848, 4.745),
        ("W10-FR13", "Burgundy — Chatillonais Plateau (Essarois Woods)", "Chatillonais Limestone Plateau", 47.748, 4.765),
        ("W10-FR14", "Burgundy — Chatillonais Plateau (Montmoyen)", "Chatillonais Limestone Plateau", 47.732, 4.812),
        ("W10-FR15", "Burgundy — Chatillonais Plateau (Vanvey / Maisey)", "Chatillonais Limestone Plateau", 47.825, 4.768),
        ("W10-FR16", "Burgundy — Chatillonais Plateau (Voulaines-les-Templiers)", "Chatillonais Limestone Plateau", 47.812, 4.805),
        ("W10-FR17", "Burgundy — Chatillonais Plateau (Leuglay Woods)", "Chatillonais Limestone Plateau", 47.805, 4.845),
        ("W10-FR18", "Burgundy — Chatillonais Plateau (Bure-les-Templiers)", "Chatillonais Limestone Plateau", 47.742, 4.892),
        ("W10-FR19", "Burgundy — Langres Plateau (Auberive West Forest)", "Langres Limestone Plateau", 47.792, 4.985),
        ("W10-FR20", "Burgundy — Langres Plateau (Auberive Central Forest)", "Langres Limestone Plateau", 47.785, 5.045),
        ("W10-FR21", "Burgundy — Langres Plateau (Auberive East Forest)", "Langres Limestone Plateau", 47.775, 5.105),
        ("W10-FR22", "Burgundy — Langres Plateau (Arc-en-Barrois West)", "Langres Limestone Plateau", 47.925, 4.945),
        ("W10-FR23", "Burgundy — Langres Plateau (Arc-en-Barrois Central)", "Langres Limestone Plateau", 47.935, 5.015),
        ("W10-FR24", "Burgundy — Langres Plateau (Arc-en-Barrois South)", "Langres Limestone Plateau", 47.885, 5.025),
        # Extra dead-flat reserves (interleaved Alsace + Burgundy)
        ("W10-FR25", "Alsace — Foret de Haguenau East-Central (Kaltenhouse)", "Haguenau Alluvial Terrace", 48.818, 7.872),
        ("W10-FR26", "Alsace — Foret de Haguenau North-Central-West", "Haguenau Alluvial Terrace", 48.868, 7.792),
        ("W10-FR27", "Burgundy — Chatillonais Plateau (Foret de Champceaux)", "Chatillonais Limestone Plateau", 47.872, 4.645),
        ("W10-FR28", "Burgundy — Chatillonais Plateau (Foret de Nesle)", "Chatillonais Limestone Plateau", 47.775, 4.565),
        ("W10-FR29", "Alsace — Foret de Haguenau Far-East-South (Rountzenheim)", "Haguenau Alluvial Terrace", 48.838, 7.975),
        ("W10-FR30", "Burgundy — Langres Plateau (Foret de Montigny)", "Langres Limestone Plateau", 47.865, 4.885),
        ("W10-FR31", "Alsace — Foret de Haguenau North-East-Central", "Haguenau Alluvial Terrace", 48.868, 7.898),
        ("W10-FR32", "Burgundy — Chatillonais Plateau (Foret de Saint-Broing)", "Chatillonais Limestone Plateau", 47.715, 4.715),
        ("W10-FR33", "Alsace — Foret de Haguenau Central-West (Harthouse)", "Haguenau Alluvial Terrace", 48.822, 7.768),
        ("W10-FR34", "Burgundy — Langres Plateau (Foret de Chateauvillain)", "Langres Limestone Plateau", 47.985, 4.925),
    ]
    # Interleave Alsace & Burgundy in primary selection so both regions are strongly represented
    alsace = [s for s in specs if s[1].startswith("Alsace")]
    burgundy = [s for s in specs if s[1].startswith("Burgundy")]
    interleaved = []
    for i in range(max(len(alsace), len(burgundy))):
        if i < len(alsace):
            interleaved.append(alsace[i])
        if i < len(burgundy):
            interleaved.append(burgundy[i])

    return [
        {
            "zone_id": zid,
            "theater": "FRANCE_LIDAR_HD",
            "country": "France",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300.0,
            "res_m": 0.5,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_oak_forest",
        }
        for zid, reg, corr, lat, lon in interleaved
    ]


# ---------------------------------------------------------------------------
# 4. NETHERLANDS_AHN4 Pool (16 dead-flat 0.5m tiles, ~5.3 km2, slope <= 5.5 deg)
#    Veluwe, Drenthe, Utrechtse Heuvelrug, Noord-Brabant
# ---------------------------------------------------------------------------

def build_nl_wave10_pool() -> List[Dict[str, Any]]:
    """32 fresh dead-flat 0.5m PDOK AHN4 zones across Veluwe, Drenthe, Utrechtse Heuvelrug, Noord-Brabant."""
    specs = [
        # Round 1 (4 corridors interleaved)
        ("W10-NL01", "Gelderland — Veluwe (Speulderbos / Drie)", "Veluwe Deep Beech & Pine", 52.255, 5.695),
        ("W10-NL02", "Drenthe — Boswachterij Hooghalen / Westerbork", "Drenthe Glacial Plateau", 52.915, 6.575),
        ("W10-NL03", "Utrecht — Utrechtse Heuvelrug (Amerongse Bos)", "Utrechtse Heuvelrug Pine", 52.012, 5.475),
        ("W10-NL04", "Noord-Brabant — Chaamse Bossen / Alphen", "Noord-Brabant Coversand Woods", 51.495, 4.915),
        # Round 2
        ("W10-NL05", "Gelderland — Veluwe (Ugchelen / Hoog Soeren)", "Veluwe Deep Beech & Pine", 52.195, 5.875),
        ("W10-NL06", "Drenthe — Boswachterij Odoorn / Exloo", "Drenthe Glacial Plateau", 52.875, 6.845),
        ("W10-NL07", "Utrecht — Utrechtse Heuvelrug (Austerlitz / Zeist)", "Utrechtse Heuvelrug Pine", 52.088, 5.315),
        ("W10-NL08", "Noord-Brabant — Someren / Keelven Woods", "Noord-Brabant Coversand Woods", 51.375, 5.665),
        # Round 3
        ("W10-NL09", "Gelderland — Veluwe (Planken Wambuis / Otterlo)", "Veluwe Deep Beech & Pine", 52.075, 5.795),
        ("W10-NL10", "Drenthe — Boswachterij Appelscha / Diever", "Drenthe Glacial Plateau", 52.895, 6.325),
        ("W10-NL11", "Utrecht — Utrechtse Heuvelrug (Leersum / Maarn)", "Utrechtse Heuvelrug Pine", 52.045, 5.415),
        ("W10-NL12", "Noord-Brabant — Mastbos / Ulvenhout Woods", "Noord-Brabant Coversand Woods", 51.545, 4.765),
        # Round 4
        ("W10-NL13", "Gelderland — Veluwe (Epe / Wisselse Veen Woods)", "Veluwe Deep Beech & Pine", 52.345, 5.935),
        ("W10-NL14", "Drenthe — Boswachterij Smilde / Leggeloo", "Drenthe Glacial Plateau", 52.865, 6.395),
        ("W10-NL15", "Utrecht — Utrechtse Heuvelrug (Lage Vuursche)", "Utrechtse Heuvelrug Pine", 52.175, 5.235),
        ("W10-NL16", "Noord-Brabant — Leenderbos / Valkenswaard", "Noord-Brabant Coversand Woods", 51.325, 5.525),
        # Round 5 (Reserves)
        ("W10-NL17", "Gelderland — Veluwe (Elspeet / Stakenberg)", "Veluwe Deep Beech & Pine", 52.312, 5.785),
        ("W10-NL18", "Drenthe — Boswachterij Sleenerzand", "Drenthe Glacial Plateau", 52.815, 6.765),
        ("W10-NL19", "Utrecht — Utrechtse Heuvelrug (Doorn / Kaapse Bossen)", "Utrechtse Heuvelrug Pine", 52.035, 5.365),
        ("W10-NL20", "Noord-Brabant — De Pan / Maarheeze Woods", "Noord-Brabant Coversand Woods", 51.345, 5.625),
        ("W10-NL21", "Gelderland — Veluwe (Hoenderloo / Beekbergen)", "Veluwe Deep Beech & Pine", 52.145, 5.935),
        ("W10-NL22", "Drenthe — Boswachterij Emmen / Valthe", "Drenthe Glacial Plateau", 52.825, 6.895),
        ("W10-NL23", "Utrecht — Utrechtse Heuvelrug (Soesterduinen / Den Dolder)", "Utrechtse Heuvelrug Pine", 52.145, 5.275),
        ("W10-NL24", "Noord-Brabant — Cartierheide / Eersel Woods", "Noord-Brabant Coversand Woods", 51.335, 5.275),
        ("W10-NL25", "Gelderland — Veluwe (Heerde / Wapenveld Woods)", "Veluwe Deep Beech & Pine", 52.405, 5.995),
        ("W10-NL26", "Drenthe — Boswachterij Ruinen / Anholt", "Drenthe Glacial Plateau", 52.765, 6.415),
        ("W10-NL27", "Utrecht — Utrechtse Heuvelrug (Elst / Rhenen Woods)", "Utrechtse Heuvelrug Pine", 51.995, 5.535),
        ("W10-NL28", "Noord-Brabant — Boswachterij Dorst / Oosterhout", "Noord-Brabant Coversand Woods", 51.595, 4.865),
        ("W10-NL29", "Gelderland — Veluwe (Hattem / Wezep Woods)", "Veluwe Deep Beech & Pine", 52.445, 6.025),
        ("W10-NL30", "Drenthe — Boswachterij Gees / Meppen", "Drenthe Glacial Plateau", 52.755, 6.665),
        ("W10-NL31", "Noord-Brabant — De Utrecht / Esbeek Woods", "Noord-Brabant Coversand Woods", 51.445, 5.135),
        ("W10-NL32", "Gelderland — Veluwe (Kootwijk / Stroe Woods)", "Veluwe Deep Beech & Pine", 52.185, 5.735),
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
            "half_size_m": 288.0,  # ~0.332 km2/tile -> 16 tiles = ~5.31 km2
            "res_m": 0.5,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_pine_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# Theater Runner 1: MENA_ARID
# ---------------------------------------------------------------------------

def run_mena_wave10(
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
        _log(f"\n=== [W10 MENA PROBE: {label}] Probing {len(pool)} tiles (target={target_n}) ===")

        def _one(z: Dict[str, Any]) -> Optional[Dict[str, Any]]:
            lat, lon = float(z["lat"]), float(z["lon"])
            if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
                return None
            req_z18 = bool(z.get("require_z18", False))
            zoom_used, rgb = None, None
            for zm in ([18] if req_z18 else [18, 17]):
                try:
                    img, _m = fetch_esri_imagery(lat, lon, half_size_m=180.0, zoom=zm, min_zoom=zm, use_cache=True)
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
        sel = verified[:target_n]
        _log(f"=== [W10 MENA PROBE: {label}] Verified {len(verified)}/{len(pool)}, selected {len(sel)} ===")
        return sel

    jo_zones = _probe(build_mena_jordan_pool(), 20, "Jordan Black Desert z=18")
    sa_zones = _probe(build_mena_saudi_pool(), 8, "Saudi Harraat z=17/18")
    zones = jo_zones + sa_zones

    stats: Dict[str, Any] = {
        "theater": "MENA_ARID",
        "wave": WAVE_TAG,
        "tiles_requested": len(zones),
        "tiles_ok": 0,
        "jordan_tiles": len(jo_zones),
        "saudi_tiles": len(sa_zones),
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

        _log(f"  [MENA-W10] {zid:10s} z={zm} raw={len(raw_cands):2d} geom={len(promising)} tier1={len(out)} (mod={mk} known={kk} lowBF={below_gate})")
        return out, True, float(z.get("area_km2", 0.81)), len(raw_cands), len(promising), mk, kk, below_gate, z

    pool_cands: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for out, ok, area, raw_n, geom_n, mk, kk, below_g, z in ex.map(_run_one, zones):
            if ok:
                stats["tiles_ok"] += 1
                stats["area_km2"] = round(stats["area_km2"] + area, 3)
            stats["raw_detections"] += raw_n
            stats["passed_geom_slope_filter"] += geom_n
            stats["auto_killed_modern"] += mk
            stats["auto_killed_known"] += kk
            stats["below_ironclad_gate"] += below_g
            stats["zones"].append(
                {
                    "zone_id": z["zone_id"],
                    "country": z["country"],
                    "region": z["region"],
                    "lat": z["lat"],
                    "lon": z["lon"],
                    "ok": ok,
                    "area_km2": area if ok else 0.0,
                    "verified_zoom": z.get("verified_zoom"),
                    "slope_deg": z.get("slope_deg"),
                    "exg_mean": z.get("exg_mean"),
                }
            )
            pool_cands.extend(out)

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
        cid = f"CHT-MENA-{701 + len(final_cands):03d}"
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
    return final_cands, stats


# ---------------------------------------------------------------------------
# Theater Runner 2-4: Bare-Earth LiDAR Theaters (Scotland, France, Netherlands)
# ---------------------------------------------------------------------------

def _fetch_lidar_dtm(theater: str, zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone["half_size_m"])
    res_m = float(zone["res_m"])
    if theater == "SCOTLAND_LIDAR_1M":
        return fetch_scotland_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "FRANCE_LIDAR_HD":
        return fetch_fr_lidarhd_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "NETHERLANDS_AHN4":
        return fetch_nl_ahn4_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    raise ValueError(f"Unknown LiDAR theater: {theater}")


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


def run_lidar_theater_wave10(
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

    # Strict per-theater terrain pre-gates
    if theater == "FRANCE_LIDAR_HD":
        max_cand_slope = 5.5
        max_tile_slope = 5.5
        max_tile_mad_cm = 10.0
    elif theater == "NETHERLANDS_AHN4":
        max_cand_slope = 5.5
        max_tile_slope = 5.5
        max_tile_mad_cm = 14.0
    else:  # SCOTLAND_LIDAR_1M
        max_cand_slope = 12.0
        max_tile_slope = 14.0
        max_tile_mad_cm = 22.0

    # Pre-filter pool for >= MIN_TILE_CLEARANCE_M from all prior points & >= 900m mutual spacing
    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 900.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    _log(
        f"\n=== [W10 {theater}] {len(fresh_pool)} fresh pool zones (target={target_tiles}, cap={cap}, "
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
            dtm, meta = _fetch_lidar_dtm(theater, zone)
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
            f"  [S1 {theater[:2]}] {zid:8s} | {area_km2:.2f} km2 | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | "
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

    # Fetch Sentinel-2 per needed zone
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
        cid = f"{prefix}-{701 + idx:03d}"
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
        f"=== [W10 {theater} DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{len(enriched)} in {stats['elapsed_s']:.1f}s ==="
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
                "campaign": "CHTHONOS v3.2 Operation Meridian - Wave 10 High-Yield Sweep",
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
        "campaign": "CHTHONOS v3.2 Operation Meridian - Wave 10 High-Yield Sweep",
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
        f"\n[MERGED WAVE 10] {total_tiles} tiles ({total_area:.2f} km²), "
        f"{len(all_cands)} Tier-1 Ironclad candidates -> {stats['by_theater_counts']}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.2 Wave 10 High-Yield Discovery Sweep")
    parser.add_argument("--theater", choices=list(ALL_THEATERS) + ["ALL"], default="ALL")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--merge-only", action="store_true")
    args = parser.parse_args()

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if args.merge_only:
        merge_and_export()
        return

    cal = load_frozen_gates()
    prior_pts = load_all_prior_points()
    _log(f"[v3.2 Wave 10] Loaded {len(prior_pts)} prior exclusion points (clearance >= {MIN_CLEARANCE_M}m) | frozen={cal.get('frozen')}")

    theaters = list(ALL_THEATERS) if args.theater == "ALL" else [args.theater]
    for th in theaters:
        if th == "MENA_ARID":
            cands, stats = run_mena_wave10(cal, prior_pts, workers=args.workers)
        elif th == "SCOTLAND_LIDAR_1M":
            cands, stats = run_lidar_theater_wave10(th, build_scotland_wave10_pool(), cal, prior_pts, workers=args.workers)
        elif th == "FRANCE_LIDAR_HD":
            cands, stats = run_lidar_theater_wave10(th, build_france_wave10_pool(), cal, prior_pts, workers=args.workers)
        elif th == "NETHERLANDS_AHN4":
            cands, stats = run_lidar_theater_wave10(th, build_nl_wave10_pool(), cal, prior_pts, workers=args.workers)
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
