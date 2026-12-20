"""CHTHONOS v3.6 ("Operation Fifty & Beyond") — Norway & Canada Deep-Forest LiDAR Sweep.

Lessons learned from v3.5:
  - Norway v3.5 hits were cultivated åkerholme outcrops, farm pads, and field tracks.
  - Canada v3.5 hits were farm hedgerows, field corners, roadside hummocks, and utility cuts.

v3.6 Strategy:
  - Strictly >= 500 m from ALL prior tiles & candidates (including v3.5!).
  - 100-series IDs: CHT-NO-101.., CHT-CA-101..
  - Locked `data/validation/frozen_gates.json` strict Tier-1 Ironclad pre-filter:
      raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5,
      radial_or_ortho_score >= 0.51, osm_modern_kill == False, UNCHARTED_CANDIDATE.
  - `--flat-isolated --barrow-strict` enabled by default.
  - Dead-flat deep-forest-interior tiles only:
      * NORWAY_HOYDEDATA_1M: 16 fresh tiles, slope <= 5.5°, cap top 8 Tier-1.
      * CANADA_HRDEM_1M:     16 fresh tiles, slope <= 5.0°, cap top 8 Tier-1.
  - Stage 3 optical forest-interior check rejects open cultivated fields and farm edges.

Strict ownership:
  - src/theaters/v36_no_ca_sweep.py
  - data/processed/v36_no_ca_*
  - data/processed/v36_no_ca_triage_sheets/*
  - data/processed/v36_no_ca_verdicts.json
  - data/processed/patches/CHT-{NO,CA}-1*.npz
  - docs/plates/CHT-{NO,CA}-1*.jpg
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
from src.core.connectors import fetch_sentinel2_cropmark
from src.core.connectors_v34 import fetch_ca_hrdem_dtm, fetch_no_hoydedata_dtm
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
RUNS_DIR = DATA_DIR / "v36_no_ca_runs"
TRIAGE_DIR = DATA_DIR / "v36_no_ca_triage_sheets"
OUT_CANDS_JSON = DATA_DIR / "v36_no_ca_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v36_no_ca_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v36_no_ca_stats.json"

WAVE_TAG = "v3.6_operation_fifty_no_ca"
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0

ALL_THEATERS = (
    "NORWAY_HOYDEDATA_1M",
    "CANADA_HRDEM_1M",
)

THEATER_PREFIX = {
    "NORWAY_HOYDEDATA_1M": "CHT-NO",
    "CANADA_HRDEM_1M": "CHT-CA",
}

THEATER_ID_START = {
    "NORWAY_HOYDEDATA_1M": 101,
    "CANADA_HRDEM_1M": 101,
}

THEATER_CAP = {
    "NORWAY_HOYDEDATA_1M": 8,
    "CANADA_HRDEM_1M": 8,
}

THEATER_TARGET_TILES = {
    "NORWAY_HOYDEDATA_1M": 16,
    "CANADA_HRDEM_1M": 16,
}

THEATER_LIDAR_SOURCE = {
    "NORWAY_HOYDEDATA_1M": "Kartverket_Hoydedata_NHM_1.0m_DTM",
    "CANADA_HRDEM_1M": "NRCan_HRDEM_1m_DTM_COG",
}

# Known iconic Norwegian monument centers to stay well clear of (>= 2.5 km)
NO_ICONIC_EXCLUSIONS = [
    (59.3831, 10.4712),  # Borre mound cemetery core
    (59.3652, 10.4368),  # Borre / Horten fringe
    (60.1450, 11.2450),  # Raknehaugen
    (59.3600, 5.2910),   # Avaldsnes core
]


def _log(msg: str) -> None:
    print(msg, flush=True)


def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect prior lat/lon coordinates from ALL existing JSON files (v1.0-v3.5) + iconic exclusions."""
    pts: List[Tuple[float, float]] = list(NO_ICONIC_EXCLUSIONS)
    seen = {(round(a, 5), round(b, 5)) for a, b in pts}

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
        if fp.name.startswith("v36_no_ca_") or any(p.startswith("v36_no_ca_") for p in fp.parts):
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
# Theater 1: NORWAY_HOYDEDATA_1M — Dead-flat deep-forest-interior 1.0 m tiles
# Vestfold, Telemark, Akershus, Hedmark, Østfold (unbroken canopy gravhauger!)
# ---------------------------------------------------------------------------

def build_no_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: Interleaved across 5 target counties (deep continuous boreal pine/spruce interiors)
        ("V36-NO01", "Hedmark — Elverum / Sørskogbygda Pine Flat", "Glomma Pine Terrace", 60.902, 11.795),
        ("V36-NO02", "Akershus — Ullensaker / Hauerseter Pine Forest", "Romerike Glacial Plateau", 60.168, 11.202),
        ("V36-NO03", "Vestfold — Larvik / Hedrum Beech-Spruce Woods", "Lågen Fluvial Terrace", 59.142, 10.025),
        ("V36-NO04", "Østfold — Rakkestad / Degernes Deep Spruce", "Indre Østfold Forest", 59.355, 11.462),
        ("V36-NO05", "Telemark — Bamble / Rugtvedt Inland Pine", "Bamble Coastal Ridge", 59.038, 9.545),

        # Round 2
        ("V36-NO06", "Hedmark — Våler / Braskereidfoss Pine Heath", "Glomma Pine Terrace", 60.728, 11.835),
        ("V36-NO07", "Akershus — Nes / Fenstad Glomma Terrace Woods", "Glomma Terrace Woods", 60.195, 11.448),
        ("V36-NO08", "Vestfold — Andebu / Kodal Deep Pine Woods", "Vestfold Moraine Woods", 59.295, 10.095),
        ("V36-NO09", "Østfold — Halden / Tistedalen Interior Woods", "Halden Forest Bench", 59.112, 11.535),
        ("V36-NO10", "Telemark — Nome / Lunde Fluvial Pine Woods", "Telemark Canal Terrace", 59.308, 9.135),

        # Round 3
        ("V36-NO11", "Hedmark — Åsnes / Flisa West Pine Terrace", "Solør Pine Terrace", 60.598, 11.985),
        ("V36-NO12", "Akershus — Aurskog-Høland / Bjørkelangen Woods", "Romerike East Forest", 59.895, 11.615),
        ("V36-NO13", "Vestfold — Lardal / Svarstad Lågen Woods", "Lågen Fluvial Terrace", 59.388, 9.935),
        ("V36-NO14", "Østfold — Aremark / Bøensætre Forest Flat", "Halden-Aremark Woods", 59.242, 11.665),
        ("V36-NO15", "Telemark — Drangedal / Prestestranda Woods", "Telemark Forest Bench", 59.118, 9.055),

        # Round 4
        ("V36-NO16", "Hedmark — Grue / Kirkenær East Pine Woods", "Solør Pine Terrace", 60.455, 12.115),
        ("V36-NO17", "Akershus — Eidsvoll / Minnesund South Pine", "Romerike Glacial Plateau", 60.312, 11.258),
        ("V36-NO18", "Vestfold — Sandefjord / Arnadal Interior Woods", "Vestfold Moraine Woods", 59.218, 10.175),
        ("V36-NO19", "Østfold — Marker / Ørje South Spruce Woods", "Indre Østfold Forest", 59.442, 11.655),
        ("V36-NO20", "Telemark — Siljan / Grorud Lower Pine Woods", "Grenland Valley Bench", 59.288, 9.725),

        # Reserves (Round 5-7: dead-flat Glomma/Solør/Romerike/Vestfold/Østfold deep-forest flats)
        ("V36-NO21", "Hedmark — Løten / Osen Pine Heath", "Hedmarken Woods", 60.835, 11.425),
        ("V36-NO22", "Hedmark — Stange / Vallset Deep Pine", "Mjøsa Eastern Bench", 60.608, 11.355),
        ("V36-NO23", "Hedmark — Elverum / Jømna River Terrace Woods", "Glomma Pine Terrace", 60.812, 11.685),
        ("V36-NO24", "Akershus — Sørum / Fetsund East Forest", "Glomma Terrace Woods", 59.938, 11.245),
        ("V36-NO25", "Akershus — Ullensaker / Sessvollmoen Pine", "Romerike Glacial Plateau", 60.222, 11.148),
        ("V36-NO26", "Akershus — Enebakk / Ytre Enebakk Woods", "Follo Forested Moraine", 59.722, 11.095),
        ("V36-NO27", "Vestfold — Holmestrand / Sande West Woods", "Vestfold Moraine Woods", 59.568, 10.165),
        ("V36-NO28", "Vestfold — Re / Linnestad Interior Forest", "Vestfold Moraine Woods", 59.352, 10.282),
        ("V36-NO29", "Østfold — Trøgstad / Skjønhaug East Woods", "Indre Østfold Forest", 59.648, 11.365),
        ("V36-NO30", "Østfold — Sarpsborg / Varteig Pine Woods", "Østfold Forest Bench", 59.355, 11.215),
        ("V36-NO31", "Telemark — Skien / Kilebygda Pine Terrace", "Grenland Valley Bench", 59.135, 9.485),
        ("V36-NO32", "Telemark — Porsgrunn / Langangen Inland Woods", "Grenland Valley Bench", 59.092, 9.815),
        ("V36-NO33", "Hedmark — Kongsvinger / Roverud Pine Terrace", "Solør Pine Terrace", 60.268, 12.065),
        ("V36-NO34", "Hedmark — Våler / Haslemoen Pine Flat", "Glomma Pine Terrace", 60.665, 11.865),
        ("V36-NO35", "Akershus — Nannestad / Maura Pine Forest", "Romerike Glacial Plateau", 60.252, 11.055),
        ("V36-NO36", "Østfold — Råde / Missingmyr Interior Woods", "Østfold Ra Moraine", 59.358, 10.945),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "NORWAY_HOYDEDATA_1M",
            "country": "Norway",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300.0,
            "res_m": 1.0,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "boreal_conifer_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# Theater 2: CANADA_HRDEM_1M — Dead-flat deep-forest-interior 1.0 m tiles
# Southern Ontario, Ottawa Valley, St. Lawrence, Maritimes (NO farm edges!)
# ---------------------------------------------------------------------------

def build_ca_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: Large named contiguous forests / research forests / county forest tracts
        ("V36-CA01", "Ontario — Larose Forest (Bourget Deep Interior)", "Ottawa Valley Forest", 45.388, -75.158),
        ("V36-CA02", "Ontario — Simcoe County Forest (Hendrie Tract)", "Huronia Glacial Forest", 44.442, -79.742),
        ("V36-CA03", "Quebec — Mauricie (St-Étienne-des-Grès Pine Flat)", "St. Lawrence Pine Terrace", 46.468, -72.735),
        ("V36-CA04", "New Brunswick — Acadia Research Forest Interior", "Maritimes Boreal Terrace", 45.995, -66.335),

        # Round 2
        ("V36-CA05", "Ontario — Marlborough Forest (Richmond South Interior)", "Ottawa Valley Forest", 45.095, -75.815),
        ("V36-CA06", "Ontario — Ganaraska Forest (Central Pine Interior)", "Oak Ridges Moraine Forest", 44.088, -78.515),
        ("V36-CA07", "Quebec — St. Lawrence (Lourdes-de-Joliette Woods)", "St. Lawrence Lowland Forest", 46.088, -73.385),
        ("V36-CA08", "New Brunswick — Oromocto / Rusagonis Deep Woods", "Maritimes Fluvial Forest", 45.788, -66.595),

        # Round 3
        ("V36-CA09", "Ontario — Limerick Forest (Oxford-on-Rideau Woods)", "St. Lawrence-Rideau Forest", 44.888, -75.615),
        ("V36-CA10", "Ontario — Simcoe County Forest (Orr Lake Tract)", "Huronia Glacial Forest", 44.602, -79.805),
        ("V36-CA11", "Quebec — St. Lawrence (Sainte-Anne-de-la-Pérade)", "St. Lawrence Lowland Forest", 46.595, -72.245),
        ("V36-CA12", "Nova Scotia — Shubenacadie / Enfield Deep Woods", "Maritimes Forest Terrace", 44.965, -63.545),

        # Round 4
        ("V36-CA13", "Ontario — Petawawa / Laurentian Hills Deep Pine", "Ottawa River Pine Terrace", 45.985, -77.415),
        ("V36-CA14", "Ontario — St. Williams Forest (Turkey Point Woods)", "Lake Erie Sandplain Forest", 42.702, -80.445),
        ("V36-CA15", "Quebec — St. Lawrence (Bécancour / Wôlinak Woods)", "St. Lawrence Lowland Forest", 46.305, -72.425),
        ("V36-CA16", "New Brunswick — Kouchibouguac Inland Pine Forest", "Maritimes Boreal Terrace", 46.785, -65.015),

        # Reserves (Round 5-8: additional huge continuous interior tracts)
        ("V36-CA17", "Ontario — Larose Forest (Clarence Creek South)", "Ottawa Valley Forest", 45.412, -75.225),
        ("V36-CA18", "Ontario — Larose Forest (Limoges East Interior)", "Ottawa Valley Forest", 45.345, -75.185),
        ("V36-CA19", "Ontario — Marlborough Forest (Burritts Rapids W.)", "Ottawa Valley Forest", 45.058, -75.855),
        ("V36-CA20", "Ontario — York Regional Forest (Hollidge Tract)", "Oak Ridges Moraine Forest", 44.032, -79.318),
        ("V36-CA21", "Ontario — Northumberland Forest (Centreton Pine)", "Oak Ridges Moraine Forest", 44.128, -78.085),
        ("V36-CA22", "Ontario — Durham Regional Forest (Uxbridge Woods)", "Oak Ridges Moraine Forest", 44.052, -79.095),
        ("V36-CA23", "Ontario — Pinery / Grand Bend Inland Oak-Pine", "Lake Huron Sandplain Forest", 43.248, -81.825),
        ("V36-CA24", "Ontario — Skunk's Misery (Mosa Interior Woods)", "Thames Valley Forest", 42.635, -81.805),
        ("V36-CA25", "Ontario — Backus Woods (Walsingham Deep Interior)", "Lake Erie Sandplain Forest", 42.668, -80.495),
        ("V36-CA26", "Ontario — Simcoe County Forest (Museum Tract)", "Huronia Glacial Forest", 44.482, -79.718),
        ("V36-CA27", "Ontario — Simcoe County Forest (Tosorontio Pine)", "Huronia Glacial Forest", 44.205, -79.925),
        ("V36-CA28", "Ontario — Prescott-Russell / Plantagenet Woods", "Ottawa Valley Forest", 45.485, -74.995),
        ("V36-CA29", "Quebec — St. Lawrence (Maskinongé / St-Justin)", "St. Lawrence Lowland Forest", 46.275, -73.065),
        ("V36-CA30", "Quebec — St. Lawrence (Contrecoeur Interior)", "St. Lawrence Lowland Forest", 45.815, -73.175),
        ("V36-CA31", "Quebec — St. Lawrence (Villeroy / Lotbinière)", "St. Lawrence Lowland Forest", 46.415, -71.885),
        ("V36-CA32", "Nova Scotia — Waverley-Salmon River Deep Woods", "Maritimes Forest Terrace", 44.825, -63.485),
        ("V36-CA33", "Nova Scotia — Musquodoboit Valley Pine Interior", "Maritimes Forest Terrace", 44.955, -63.125),
        ("V36-CA34", "New Brunswick — Noonan / Maugerville Woods", "Maritimes Fluvial Forest", 45.955, -66.445),
        ("V36-CA35", "PEI — Dromore Woodland / Pisquid Interior", "Maritimes Forest Terrace", 46.265, -62.835),
        ("V36-CA36", "Ontario — Renfrew / White Lake Deep Interior", "Ottawa River Pine Terrace", 45.325, -76.545),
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


def _fetch_lidar_dtm(theater: str, zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    if theater == "NORWAY_HOYDEDATA_1M":
        return fetch_no_hoydedata_dtm(
            float(zone["lat"]),
            float(zone["lon"]),
            half_size_m=float(zone["half_size_m"]),
            target_res_m=float(zone["res_m"]),
            use_cache=True,
        )
    if theater == "CANADA_HRDEM_1M":
        return fetch_ca_hrdem_dtm(
            float(zone["lat"]),
            float(zone["lon"]),
            half_size_m=float(zone["half_size_m"]),
            target_res_m=float(zone["res_m"]),
            use_cache=True,
        )
    raise ValueError(f"Unknown theater: {theater}")


def run_theater_v36(
    theater: str,
    pool: List[Dict[str, Any]],
    cal: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    workers: int = 4,
    flat_isolated: bool = True,
    barrow_strict: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    prefix = THEATER_PREFIX[theater]
    id_start = THEATER_ID_START[theater]
    cap = THEATER_CAP[theater]
    target_tiles = THEATER_TARGET_TILES[theater]
    lidar_src = THEATER_LIDAR_SOURCE[theater]

    if theater == "NORWAY_HOYDEDATA_1M":
        max_tile_slope = 5.5
        max_cand_slope = 5.5
        max_tile_mad_cm = 16.0
    else:  # CANADA_HRDEM_1M
        max_tile_slope = 5.0
        max_cand_slope = 5.0
        max_tile_mad_cm = 15.0

    # Ensure tiles are >= MIN_TILE_CLEARANCE_M from ALL prior points and from each other
    fresh_pool: List[Dict[str, Any]] = []
    skipped_prior = 0
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            skipped_prior += 1
            continue
        if any(haversine_m(lat, lon, float(p["lat"]), float(p["lon"])) < 900.0 for p in fresh_pool):
            continue
        fresh_pool.append(z)

    _log(
        f"\n=== [v3.6 {theater}] pool={len(fresh_pool)} (skipped_prior={skipped_prior}) "
        f"target_tiles={target_tiles} cap={cap} max_slope={max_tile_slope}° "
        f"max_mad={max_tile_mad_cm}cm flat_isolated={flat_isolated} barrow_strict={barrow_strict} ==="
    )

    # Stage 1: Fetch DTM + Strict Dead-Flat Terrain Gate + Multi-scale Detection
    def _stage1_one(zone: Dict[str, Any]):
        ts = time.time()
        zid = zone["zone_id"]
        zstat: Dict[str, Any] = {
            "zone_id": zid,
            "region": zone["region"],
            "corridor": zone.get("corridor", ""),
            "lat": zone["lat"],
            "lon": zone["lon"],
            "ok": False,
            "valid_frac": 0.0,
            "area_km2": 0.0,
            "tile_median_slope_deg": 0.0,
            "tile_mad_cm": 0.0,
            "raw_detections": 0,
            "rect_v2_detections": 0,
            "edge_or_quality_filtered": 0,
            "overlap_prior_filtered": 0,
            "vetted_count": 0,
            "auto_killed_modern": 0,
            "auto_killed_known": 0,
            "auto_killed_nonforest": 0,
            "auto_killed_nonqual_rect": 0,
            "error": "",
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
        if valid_frac < 0.70:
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
            margin_m = max(100.0, 0.72 * diam) if is_r2 else max(42.0, 0.90 * diam)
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
                or plow > 0.52
                or relief < 14.0
                or relief > 350.0
                or sym < 0.50
                or snr < 3.4
            ):
                zstat["edge_or_quality_filtered"] += 1
                continue
            if is_r2 and (plow > 0.48 or sym < IRONCLAD_MIN_SYM):
                zstat["edge_or_quality_filtered"] += 1
                continue

            if not _passes_v21_gate(
                d,
                dtm,
                tile_slrm,
                px_m,
                flat_isolated=flat_isolated,
                barrow_strict=barrow_strict,
                allow_deep_rect_v2=True,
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
            if any(haversine_m(lat, lon, float(s["lat"]), float(s["lon"])) < 45.0 for s in selected):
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

    # Stage 2: Parallel Registry Vetting (Wikidata + OSM)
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
        if len(chosen) >= cap + 16:
            break

    _log(f"  [S2 {theater[:2]}] uncharted={len(deduped)} pregate={len(gated)} enriching={len(chosen)} ({time.time()-t0:.1f}s)")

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

    # Stage 3: Enrich with Optical + S2 + Deep-Forest-Interior Gate + Strict Frozen Ironclad Gate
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

        # Enforce deep-forest-interior lesson from v3.5 (avoid farm hedgerows & åkerholme outcrops)
        if opt_rgb is not None:
            if not canopy_occ or canopy_frac < 0.45 or full_canopy_frac < 0.40:
                return None, None, zid, "nonforest"

        if is_r2:
            is_deep = canopy_occ and full_canopy_frac >= 0.50 and canopy_frac >= 0.50
            if not is_deep:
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
            if reason == "nonforest":
                zone_logs_map[zid]["auto_killed_nonforest"] += 1
            elif reason == "nonqual_rect":
                zone_logs_map[zid]["auto_killed_nonqual_rect"] += 1
            elif cand is not None and parrays is not None:
                enriched.append((cand, parrays))

    enriched.sort(key=lambda t: (-float(t[0]["raw_log_bf"]), -float(t[0]["posterior_prob"])))
    top_pairs = enriched[:cap]

    final_cands: List[Dict[str, Any]] = []
    for idx, (cand, parrays) in enumerate(top_pairs):
        cid = f"{prefix}-{id_start + idx:03d}"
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
        "auto_killed_nonforest": sum(s["auto_killed_nonforest"] for s in zone_logs),
        "auto_killed_nonqual_rect": sum(s["auto_killed_nonqual_rect"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "stage3_enriched_chosen": len(chosen),
        "stage3_ironclad_pass": len(enriched),
        "final_ironclad_candidates": len(final_cands),
        "elapsed_s": round(time.time() - t0, 1),
        "zones": zone_logs,
    }
    _log(
        f"=== [v3.6 {theater} DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), nonforest_kill={stats['auto_killed_nonforest']}, "
        f"ironclad={len(final_cands)}/{len(enriched)} in {stats['elapsed_s']:.1f}s ==="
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
                "campaign": "CHTHONOS v3.6 Operation Fifty & Beyond - Norway & Canada Deep-Forest LiDAR Sweep",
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
        "canopy_fraction",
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
        "campaign": "CHTHONOS v3.6 Operation Fifty & Beyond - Norway & Canada Deep-Forest LiDAR Sweep",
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
        f"\n[MERGED v3.6 NO+CA] {total_tiles} tiles ({total_area:.2f} km²), "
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
        out_sheet = TRIAGE_DIR / f"no_ca_triage_sheet_{sheet_idx:02d}.jpg"
        canvas.save(out_sheet, quality=88)
        _log(f"  [SHEET] {out_sheet.name} ({len(chunk)} candidates)")
        sheet_idx += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.6 Norway & Canada Deep-Forest LiDAR Sweep")
    parser.add_argument("--theater", choices=list(ALL_THEATERS) + ["ALL"], default="ALL")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--flat-isolated", action="store_true", default=True)
    parser.add_argument("--barrow-strict", action="store_true", default=True)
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
        f"[v3.6 NO+CA] Loaded {len(prior_pts)} prior exclusion points "
        f"(clearance >= {MIN_CLEARANCE_M}m) | frozen={cal.get('frozen')}"
    )

    pools = {
        "NORWAY_HOYDEDATA_1M": build_no_pool,
        "CANADA_HRDEM_1M": build_ca_pool,
    }

    theaters = list(ALL_THEATERS) if args.theater == "ALL" else [args.theater]
    for th in theaters:
        cands, stats = run_theater_v36(
            th,
            pools[th](),
            cal,
            prior_pts,
            workers=args.workers,
            flat_isolated=args.flat_isolated,
            barrow_strict=args.barrow_strict,
        )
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
