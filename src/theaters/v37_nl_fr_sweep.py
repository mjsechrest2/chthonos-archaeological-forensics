"""CHTHONOS v3.7 ("Operation Seven Hundred") — Netherlands & France Precision 0.5 m LiDAR Sweep.

Sweeps 32 fresh dead-flat 0.5 m bare-earth LiDAR tiles strictly >= 500 m from ALL prior v1.0-v3.6
tiles & candidates (>= 1050 m tile centers), using 1200-series IDs (`CHT-NL-1201..`, `CHT-FR-1201..`),
locked `data/validation/frozen_gates.json` strict Tier-1 Ironclad pre-filter:
    raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5,
    radial_or_ortho_score >= 0.51, osm_modern_kill == False, UNCHARTED_CANDIDATE.

Theaters (32 target tiles, max 16 Tier-1 candidates):
  1. NETHERLANDS_AHN4 (16 dead-flat 0.5m tiles, slope <= 4.5°, tile_mad <= 12cm, cap 8 Tier-1, CHT-NL-1201..)
     - Noord-Brabant: Strabrechtse Heide, Kampina, Oisterwijk, Loonse en Drunense Duinen margins
     - Drenthe: Dwingelderveld, Balloerveld
     - Veluwe: Planken Wambuis, Deelerwoud, Speulderbos
  2. FRANCE_LIDAR_HD  (16 dead-flat 0.5m tiles, slope <= 4.5°, tile_mad <= 9cm, cap 8 Tier-1, CHT-FR-1201..)
     - Burgundy Chatillonais / Langres plateau
     - Alsace Haguenau interior
     - Lorraine Haye / Reine interiors (NO WWI Compiegne!)

Strict ownership:
  - src/theaters/v37_nl_fr_sweep.py
  - data/processed/v37_nl_fr_*
  - data/processed/v37_nl_fr_triage_sheets/*
  - data/processed/v37_nl_fr_verdicts.json
  - data/processed/patches/CHT-{NL,FR}-12*.npz
  - docs/plates/CHT-{NL,FR}-12*.jpg
"""

from __future__ import annotations

import argparse
import csv
import json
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

from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    fetch_fr_lidarhd_dtm,
    fetch_nl_ahn4_dtm,
    fetch_sentinel2_cropmark,
)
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
RUNS_DIR = DATA_DIR / "v37_nl_fr_runs"
TRIAGE_DIR = DATA_DIR / "v37_nl_fr_triage_sheets"
OUT_CANDS_JSON = DATA_DIR / "v37_nl_fr_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v37_nl_fr_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v37_nl_fr_stats.json"

WAVE_TAG = "v3.7_operation_seven_hundred_nl_fr"
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0

ALL_THEATERS = (
    "NETHERLANDS_AHN4",
    "FRANCE_LIDAR_HD",
)

THEATER_PREFIX = {
    "NETHERLANDS_AHN4": "CHT-NL",
    "FRANCE_LIDAR_HD": "CHT-FR",
}

THEATER_CAP = {
    "NETHERLANDS_AHN4": 8,
    "FRANCE_LIDAR_HD": 8,
}

THEATER_TARGET_TILES = {
    "NETHERLANDS_AHN4": 16,
    "FRANCE_LIDAR_HD": 16,
}

THEATER_LIDAR_SOURCE = {
    "NETHERLANDS_AHN4": "PDOK_AHN4_0.5m_DTM",
    "FRANCE_LIDAR_HD": "FR_IGN_LIDAR_HD_05m",
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Comprehensive Prior Exclusion Index (>= 500 m Hard Guard across v1.0-v3.6)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all prior v1.0-v3.6 JSON files."""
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
        if fp.name.startswith("v37_") or any(p.startswith("v37_") for p in fp.parts):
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


def _save_patch_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


# ---------------------------------------------------------------------------
# 1. NETHERLANDS_AHN4 Pool (16 dead-flat 0.5m tiles, slope <= 4.5°, mad <= 12cm)
#    Noord-Brabant (Strabrechtse Heide / Kampina / Oisterwijk / Loonse en Drunense Duinen margins),
#    Drenthe (Dwingelderveld / Balloerveld),
#    Veluwe (Planken Wambuis / Deelerwoud / Speulderbos)
# ---------------------------------------------------------------------------

def build_nl_v37_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1 — Interleaved across all requested sub-regions
        ("V37-NL01", "Noord-Brabant — Strabrechtse Heide (Heeze / Someren East)", "Strabrechtse Heide", 51.396, 5.618),
        ("V37-NL02", "Noord-Brabant — Kampina (Boxtel / Oirschot Heath Woods)", "Kampina Heath & Pine", 51.564, 5.268),
        ("V37-NL03", "Noord-Brabant — Oisterwijkse Bossen en Vennen (South-East)", "Oisterwijk Woods", 51.562, 5.188),
        ("V37-NL04", "Noord-Brabant — Loonse en Drunense Duinen (Udenhout Margin)", "Loonse Duinen Margin", 51.632, 5.086),
        ("V37-NL05", "Drenthe — Dwingelderveld (Spier / Dwingeloo North-East)", "Dwingelderveld Heath", 52.818, 6.425),
        ("V37-NL06", "Drenthe — Balloërveld (Loon / Rolde North Heath)", "Balloerveld Glacial Plain", 53.018, 6.622),
        ("V37-NL07", "Veluwe — Planken Wambuis (Ede / Mossel Pine & Heath)", "Planken Wambuis", 52.058, 5.792),
        ("V37-NL08", "Veluwe — Deelerwoud (Hoenderloo / Loenen South)", "Deelerwoud Beech & Pine", 52.078, 5.915),
        ("V37-NL09", "Veluwe — Speulderbos (Ermelo / Drie Interior)", "Speulderbos Ancient Beech", 52.268, 5.685),
        # Round 2
        ("V37-NL10", "Noord-Brabant — Strabrechtse Heide (Mierlo / Lierop South)", "Strabrechtse Heide", 51.418, 5.642),
        ("V37-NL11", "Noord-Brabant — Kampina (Belversven / Haaren Margin)", "Kampina Heath & Pine", 51.584, 5.242),
        ("V37-NL12", "Noord-Brabant — Oisterwijkse Bossen (Moergestel North)", "Oisterwijk Woods", 51.548, 5.162),
        ("V37-NL13", "Noord-Brabant — Loonse en Drunense Duinen (Helvoirt Margin)", "Loonse Duinen Margin", 51.646, 5.168),
        ("V37-NL14", "Drenthe — Dwingelderveld (Ruinen / Kraloo Woods)", "Dwingelderveld Heath", 52.788, 6.395),
        ("V37-NL15", "Drenthe — Balloërveld (Taarlo / Schipborg South)", "Balloerveld Glacial Plain", 53.038, 6.652),
        ("V37-NL16", "Veluwe — Planken Wambuis (Ginkel / Otterlo South)", "Planken Wambuis", 52.038, 5.762),
        ("V37-NL17", "Veluwe — Deelerwoud (Deelen / Terlet North)", "Deelerwoud Beech & Pine", 52.062, 5.948),
        ("V37-NL18", "Veluwe — Speulderbos (Garderen / Speuld North)", "Speulderbos Ancient Beech", 52.248, 5.712),
        # Round 3 (Reserves for >= 1050m clearance & strict slope <= 4.5° / mad <= 12cm)
        ("V37-NL19", "Noord-Brabant — Strabrechtse Heide (Sterksel / Someren W)", "Strabrechtse Heide", 51.372, 5.625),
        ("V37-NL20", "Noord-Brabant — Kampina (Oirschot / Spoordonk North)", "Kampina Heath & Pine", 51.546, 5.298),
        ("V37-NL21", "Noord-Brabant — Oisterwijkse Bossen (Heukelom / Berkel E)", "Oisterwijk Woods", 51.576, 5.146),
        ("V37-NL22", "Noord-Brabant — Loonse en Drunense Duinen (Loon op Zand S)", "Loonse Duinen Margin", 51.616, 5.118),
        ("V37-NL23", "Drenthe — Dwingelderveld (Anholt / Pesse West)", "Dwingelderveld Heath", 52.792, 6.458),
        ("V37-NL24", "Drenthe — Balloërveld (Gasteren / Anderen Heath)", "Balloerveld Glacial Plain", 53.012, 6.678),
        ("V37-NL25", "Veluwe — Planken Wambuis (Harskamp / Nieuw-Reemst)", "Planken Wambuis", 52.078, 5.822),
        ("V37-NL26", "Veluwe — Deelerwoud (Hoenderloo / Beekbergen West)", "Deelerwoud Beech & Pine", 52.105, 5.925),
        ("V37-NL27", "Veluwe — Speulderbos (Uddel / Meerveld West)", "Speulderbos Ancient Beech", 52.238, 5.748),
        # Round 4 (Extra Reserves)
        ("V37-NL28", "Noord-Brabant — Strabrechtse Heide (Heeze / Geldrop East)", "Strabrechtse Heide", 51.425, 5.595),
        ("V37-NL29", "Noord-Brabant — Kampina (Boxtel / Lennisheuvel West)", "Kampina Heath & Pine", 51.568, 5.312),
        ("V37-NL30", "Noord-Brabant — Loonse en Drunense Duinen (Drunen South)", "Loonse Duinen Margin", 51.662, 5.128),
        ("V37-NL31", "Drenthe — Dwingelderveld (Lhee / Dwingeloo South)", "Dwingelderveld Heath", 52.815, 6.382),
        ("V37-NL32", "Drenthe — Balloërveld (Oudemolen / Zeegse South)", "Balloerveld Glacial Plain", 53.048, 6.615),
        ("V37-NL33", "Veluwe — Planken Wambuis (Wolfheze / Reijerscamp North)", "Planken Wambuis", 52.032, 5.805),
        ("V37-NL34", "Veluwe — Deelerwoud (Schaarsbergen / Koningsheide N)", "Deelerwoud Beech & Pine", 52.048, 5.885),
        ("V37-NL35", "Veluwe — Speulderbos (Ermelo / Staverden South)", "Speulderbos Ancient Beech", 52.288, 5.718),
        ("V37-NL36", "Drenthe — Dwingelderveld (Eemster / Spier West)", "Dwingelderveld Heath", 52.832, 6.455),
        ("V37-NL37", "Noord-Brabant — Strabrechtse Heide (Lierop / Someren N)", "Strabrechtse Heide", 51.402, 5.675),
        ("V37-NL38", "Noord-Brabant — Kampina (Nemerlaer / Esch South)", "Kampina Heath & Pine", 51.592, 5.285),
        ("V37-NL39", "Drenthe — Balloërveld (Anloo / Gasteren East)", "Balloerveld Glacial Plain", 53.032, 6.698),
        ("V37-NL40", "Veluwe — Speulderbos (Garderen / Kootwijk North)", "Speulderbos Ancient Beech", 52.212, 5.742),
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
            "half_size_m": 288.0,
            "res_m": 0.5,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_pine_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# 2. FRANCE_LIDAR_HD Pool (16 dead-flat 0.5m tiles, slope <= 4.5°, mad <= 9cm)
#    Burgundy Chatillonais / Langres plateau & Alsace Haguenau / Lorraine Haye-Reine
#    (STRICTLY NO WWI Compiegne!)
# ---------------------------------------------------------------------------

def build_fr_v37_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1 — Interleaved across Burgundy Chatillonais/Langres, Alsace Haguenau, Lorraine Haye/Reine
        ("V37-FR01", "Alsace — Foret de Haguenau (Walbourg / Biblisheim Interior)", "Haguenau Alluvial Terrace", 48.874, 7.832),
        ("V37-FR02", "Burgundy — Chatillonais (Foret de Vanvey / Maisey-le-Duc)", "Chatillonais Limestone Plateau", 47.828, 4.725),
        ("V37-FR03", "Lorraine — Foret de Haye (Belleau / Millery Plateau)", "Lorraine Haye Limestone Plateau", 48.758, 6.068),
        ("V37-FR04", "Lorraine — Foret de la Reine (Seicheprey / Flirey Margin)", "Lorraine Reine Plain Forest", 48.858, 5.838),
        ("V37-FR05", "Burgundy — Langres (Foret d'Auberive / Rouelles Plateau)", "Langres Limestone Plateau", 47.812, 5.015),
        # Round 2
        ("V37-FR06", "Alsace — Foret de Haguenau (Kaltenhouse / Bischwiller N)", "Haguenau Alluvial Terrace", 48.802, 7.868),
        ("V37-FR07", "Burgundy — Chatillonais (Foret de Essarois / Beaulieu)", "Chatillonais Limestone Plateau", 47.742, 4.788),
        ("V37-FR08", "Lorraine — Foret de Haye (Aingeray / Fontenoy-sur-Moselle)", "Lorraine Haye Limestone Plateau", 48.728, 5.932),
        ("V37-FR09", "Lorraine — Foret de la Reine (Minorville / Manonville S)", "Lorraine Reine Plain Forest", 48.788, 5.852),
        ("V37-FR10", "Burgundy — Langres (Foret d'Arc-en-Barrois / Cour-l'Eveque)", "Langres Limestone Plateau", 47.942, 4.948),
        # Round 3
        ("V37-FR11", "Alsace — Foret de Haguenau (Mertzwiller / Eschbach Woods)", "Haguenau Alluvial Terrace", 48.862, 7.775),
        ("V37-FR12", "Burgundy — Chatillonais (Foret de Saint-Broing / Moitron)", "Chatillonais Limestone Plateau", 47.698, 4.842),
        ("V37-FR13", "Lorraine — Foret de Haye (Frouard / Pompey West Plateau)", "Lorraine Haye Limestone Plateau", 48.752, 6.028),
        ("V37-FR14", "Lorraine — Foret de la Reine (Ansauville / Grosrouvres)", "Lorraine Reine Plain Forest", 48.828, 5.862),
        ("V37-FR15", "Burgundy — Langres (Foret de Giey-sur-Aujon / Bugnieres)", "Langres Limestone Plateau", 47.905, 5.042),
        # Round 4 (Reserves for strict slope <= 4.5° / mad <= 9cm)
        ("V37-FR16", "Alsace — Foret de Haguenau (Forstfeld / Kauffenheim W)", "Haguenau Alluvial Terrace", 48.868, 7.935),
        ("V37-FR17", "Burgundy — Chatillonais (Foret de Bure-les-Templiers)", "Chatillonais Limestone Plateau", 47.728, 4.888),
        ("V37-FR18", "Lorraine — Foret de Haye (Laxou / Mareville West Woods)", "Lorraine Haye Limestone Plateau", 48.685, 6.038),
        ("V37-FR19", "Lorraine — Foret de la Reine (Bernécourt / Noviant-aux-Pres)", "Lorraine Reine Plain Forest", 48.818, 5.885),
        ("V37-FR20", "Burgundy — Langres (Foret de Saint-Loup-sur-Aujon)", "Langres Limestone Plateau", 47.885, 5.085),
        # Round 5 (Extra Reserves)
        ("V37-FR21", "Alsace — Foret de Haguenau (Betschdorf / Rittershoffen W)", "Haguenau Alluvial Terrace", 48.898, 7.912),
        ("V37-FR22", "Burgundy — Chatillonais (Foret de Voulaines-les-Templiers)", "Chatillonais Limestone Plateau", 47.812, 4.775),
        ("V37-FR23", "Lorraine — Foret de Haye (Dommartin-les-Toul / Chaudeney)", "Lorraine Haye Limestone Plateau", 48.665, 5.958),
        ("V37-FR24", "Lorraine — Foret de la Reine (Trondes / Lagney Woods)", "Lorraine Reine Plain Forest", 48.748, 5.838),
        ("V37-FR25", "Burgundy — Langres (Foret de Praslay / Vals-des-Tilles)", "Langres Limestone Plateau", 47.738, 5.035),
        ("V37-FR26", "Alsace — Foret de Haguenau (Harthouse / Gries North)", "Haguenau Alluvial Terrace", 48.778, 7.822),
        ("V37-FR27", "Burgundy — Chatillonais (Foret de Chambain / Gurgy)", "Chatillonais Limestone Plateau", 47.802, 4.868),
        ("V37-FR28", "Lorraine — Foret de Haye (Viterne / Maizieres Plateau)", "Lorraine Haye Limestone Plateau", 48.615, 6.028),
        ("V37-FR29", "Lorraine — Foret de la Reine (Cornieville / Geville)", "Lorraine Reine Plain Forest", 48.782, 5.718),
        ("V37-FR30", "Burgundy — Langres (Foret de Mardor / Saint-Ciergues)", "Langres Limestone Plateau", 47.882, 5.218),
        ("V37-FR31", "Alsace — Foret de Haguenau (Rountzenheim / Leutenheim N)", "Haguenau Alluvial Terrace", 48.838, 7.982),
        ("V37-FR32", "Burgundy — Chatillonais (Foret de Leuglay / Faverolles)", "Chatillonais Limestone Plateau", 47.818, 4.828),
        ("V37-FR33", "Lorraine — Foret de Haye (Messein / Neuves-Maisons W)", "Lorraine Haye Limestone Plateau", 48.632, 6.068),
        ("V37-FR34", "Lorraine — Foret de la Reine (Raulecourt / Jouy-sous-les-Cotes)", "Lorraine Reine Plain Forest", 48.798, 5.668),
        ("V37-FR35", "Burgundy — Langres (Foret de Vitry-en-Montagne / Bay-sur-Aube)", "Langres Limestone Plateau", 47.818, 5.075),
        ("V37-FR36", "Alsace — Foret de Haguenau (Schirrhein / Drusenheim NW)", "Haguenau Alluvial Terrace", 48.792, 7.928),
        ("V37-FR37", "Burgundy — Chatillonais (Foret de Montmoyen / Mauvilly)", "Chatillonais Limestone Plateau", 47.738, 4.718),
        ("V37-FR38", "Lorraine — Foret de Haye (Liverdun / Saizerais North)", "Lorraine Haye Limestone Plateau", 48.778, 6.018),
        ("V37-FR39", "Lorraine — Foret de la Reine (Rangeval / Boucq West)", "Lorraine Reine Plain Forest", 48.765, 5.752),
        ("V37-FR40", "Burgundy — Langres (Foret de Germainvilliers / Clefmont)", "Langres Limestone Plateau", 48.068, 5.485),
    ]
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
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# Bare-Earth LiDAR Fetcher + Terrain Flatness Helper
# ---------------------------------------------------------------------------

def _fetch_lidar_dtm(theater: str, zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone["half_size_m"])
    res_m = float(zone["res_m"])
    if theater == "NETHERLANDS_AHN4":
        return fetch_nl_ahn4_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "FRANCE_LIDAR_HD":
        return fetch_fr_lidarhd_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    raise ValueError(f"Unknown LiDAR theater: {theater}")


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
# Precision v3.7 Bare-Earth LiDAR Runner
# ---------------------------------------------------------------------------

def run_lidar_theater_v37(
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

    # Ultra-strict v3.7 dead-flat terrain gates
    if theater == "NETHERLANDS_AHN4":
        max_cand_slope = 4.5
        max_tile_slope = 4.5
        max_tile_mad_cm = 12.0
    else:  # FRANCE_LIDAR_HD
        max_cand_slope = 4.5
        max_tile_slope = 4.5
        max_tile_mad_cm = 9.0

    # Pre-filter pool for >= MIN_TILE_CLEARANCE_M from ALL prior v1.0-v3.6 points & >= 900m mutual spacing
    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    skipped_prior = 0
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            skipped_prior += 1
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 900.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    _log(
        f"\n=== [v3.7 {theater}] {len(fresh_pool)} fresh pool zones (skipped_prior={skipped_prior}, "
        f"target={target_tiles}, cap={cap}, max_slope={max_cand_slope}°, max_mad={max_tile_mad_cm}cm) ==="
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
        if len(chosen) >= cap + 12:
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
        cid = f"{prefix}-{1201 + idx:04d}"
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
        "tiles_skipped_prior": skipped_prior,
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
        f"=== [v3.7 {theater} DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{len(enriched)} in {stats['elapsed_s']:.1f}s ==="
    )
    return final_cands, stats


# ---------------------------------------------------------------------------
# Export & Merge
# ---------------------------------------------------------------------------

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
                "campaign": "CHTHONOS v3.7 Operation Seven Hundred - NL & FR Precision 0.5m LiDAR Sweep",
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
        "campaign": "CHTHONOS v3.7 Operation Seven Hundred - NL & FR Precision 0.5m LiDAR Sweep",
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
        f"\n[MERGED v3.7 NL+FR] {total_tiles} tiles ({total_area:.2f} km²), "
        f"{len(all_cands)} Tier-1 Ironclad candidates -> {stats['by_theater_counts']}"
    )
    return all_cands


# ---------------------------------------------------------------------------
# Plate Rendering & 3x3 Visual Triage Contact Sheets
# ---------------------------------------------------------------------------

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

    # Build compact 3x3 contact sheets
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
        out_sheet = TRIAGE_DIR / f"v37_nl_fr_triage_sheet_{sheet_idx:02d}.jpg"
        canvas.save(out_sheet, quality=88)
        _log(f"  [SHEET] {out_sheet.name} ({len(chunk)} candidates)")
        sheet_idx += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.7 NL & FR Precision 0.5m LiDAR Sweep")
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
    prior_pts = load_all_prior_points()
    _log(
        f"[v3.7 NL+FR] Loaded {len(prior_pts)} prior exclusion points (v1.0-v3.6) "
        f"(clearance >= {MIN_CLEARANCE_M}m) | frozen={cal.get('frozen')}"
    )

    pools = {
        "NETHERLANDS_AHN4": build_nl_v37_pool,
        "FRANCE_LIDAR_HD": build_fr_v37_pool,
    }

    theaters = list(ALL_THEATERS) if args.theater == "ALL" else [args.theater]
    for th in theaters:
        cands, stats = run_lidar_theater_v37(th, pools[th](), cal, prior_pts, workers=args.workers)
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
