"""CHTHONOS v2.1 ("Operation Deep Field") — Wave 5 Deep Search: MENA_ARID & US_3DEP_LIDAR.

Executes Wave 5 Deep Search across:
  1. MENA_ARID (CHT-MENA-201..): 24 fresh arid basalt harraat tiles
     - Jordanian Black Desert (Harrat al-Sham, 14 tiles at crisp z=18): Qasr Burqu, Wisad Pools,
       Wadi Qattafi, Azraq East, Safawi, Ruwayshid
     - Saudi Arabia (10 tiles at z=17/18): Harrat Khaybar, Harrat Uwayrid, AlUla, Harrat Rahat
     Pre-probed strictly for placeholder_frac == 0.0, slope <= 7.0 deg, ExG <= 0.01.
  2. US_3DEP_LIDAR (CHT-US-201..): 18 fresh live-verified Planetary Computer 3dep-lidar-dtm
     flat wooded river-terrace & mesa tiles across AL, IN, IL, TN, MS, WI, NM (zero AR Mima-mounds),
     strict --flat-isolated --barrow-strict positive-relief convex mounds/platforms + gentle slope <=7.8 deg
     + zero water bodies.

Strict >=500m clearance enforced against ALL v1.0 & v2.0 tiles and candidates.
Uses 200-series IDs (CHT-MENA-201.., CHT-US-201..) with zero collision.

Strict ownership:
  - src/theaters/v21_deep_mena_us_sweep.py
  - data/processed/v21_deep_mena_us_runs/{theater}.json
  - data/processed/v21_deep_mena_us_candidates.json / .csv
  - data/processed/v21_deep_mena_us_stats.json
  - data/processed/patches/CHT-{MENA,US}-2*.npz
"""

from __future__ import annotations

import argparse
import csv
import glob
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
from src.core.detectors import detect_arid_optical_structures, detect_lidar_structures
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
from src.theaters.v2_expansion_sweep import (
    _exg_mean,
    get_mena_wave4_zones,
    get_us_wave4_zones,
)

DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_PROCESSED / "patches"
RUNS_DIR = DATA_PROCESSED / "v21_deep_mena_us_runs"
OUT_CANDS_JSON = DATA_PROCESSED / "v21_deep_mena_us_candidates.json"
OUT_CANDS_CSV = DATA_PROCESSED / "v21_deep_mena_us_candidates.csv"
OUT_STATS_JSON = DATA_PROCESSED / "v21_deep_mena_us_stats.json"


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Load ALL v1.0 & v2.0 Exclusion Coordinates (>=500m non-overlap guarantee)
# ---------------------------------------------------------------------------

def load_all_v1_v2_exclusion_points() -> List[Tuple[float, float, str]]:
    pts: List[Tuple[float, float, str]] = []
    # 1. All survey zone JSON files (v1.0 & v2.0)
    for p in glob.glob(str(DATA_PROCESSED / "*survey_zones*.json")):
        if "v21_" in Path(p).name:
            continue
        try:
            doc = json.loads(Path(p).read_text(encoding="utf-8"))
            for z in doc.get("zones", []):
                pts.append((float(z["lat"]), float(z["lon"]), str(z.get("zone_id", ""))))
        except Exception:
            pass
    for p in glob.glob(str(DATA_PROCESSED / "v2_new_nations_zones*.json")):
        try:
            doc = json.loads(Path(p).read_text(encoding="utf-8"))
            for z in doc.get("zones", []):
                pts.append((float(z["lat"]), float(z["lon"]), str(z.get("zone_id", ""))))
        except Exception:
            pass

    # 2. Hardcoded v2.0 Wave 4 zones
    for z in get_mena_wave4_zones() + get_us_wave4_zones():
        pts.append((float(z["lat"]), float(z["lon"]), str(z.get("zone_id", ""))))

    # 3. All v1.0 & v2.0 candidate & audit JSONs
    cand_files = [
        "europe_candidates.json",
        "global_candidates.json",
        "global_candidates_wave2.json",
        "global_candidates_wave3.json",
        "v2_expansion_candidates.json",
        "v2_new_nations_candidates.json",
        "chthonos_final_survivors.json",
        "chthonos_redteam_audit.json",
    ]
    for fname in cand_files:
        fp = DATA_PROCESSED / fname
        if not fp.exists():
            continue
        try:
            doc = json.loads(fp.read_text(encoding="utf-8"))
            items = doc.get("candidates", doc) if isinstance(doc, dict) else doc
            if isinstance(items, list):
                for c in items:
                    if isinstance(c, dict) and "lat" in c and "lon" in c:
                        pts.append((float(c["lat"]), float(c["lon"]), str(c.get("candidate_id", ""))))
        except Exception:
            pass

    for p in glob.glob(str(DATA_PROCESSED / "v2_expansion_runs" / "*.json")):
        try:
            doc = json.loads(Path(p).read_text(encoding="utf-8"))
            for c in doc.get("candidates", []):
                pts.append((float(c["lat"]), float(c["lon"]), str(c.get("candidate_id", ""))))
        except Exception:
            pass

    return pts


def is_clear_of_prior(
    lat: float,
    lon: float,
    excl_pts: List[Tuple[float, float, str]],
    min_dist_m: float = 500.0,
) -> bool:
    for elat, elon, _ in excl_pts:
        if abs(lat - elat) > 0.02 or abs(lon - elon) > 0.03:
            continue
        if haversine_m(lat, lon, elat, elon) < min_dist_m:
            return False
    return True


def _save_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


# ---------------------------------------------------------------------------
# Wave 5 MENA_ARID Candidate Pools (Jordan 14 @ z=18 + Saudi 10 @ z=17/18)
# ---------------------------------------------------------------------------

def get_mena_jordan_pool() -> List[Dict[str, Any]]:
    """Fresh Jordanian Black Desert (Harrat al-Sham) basalt harraat sectors."""
    raw = [
        # Qasr Burqu fresh basalt plains (prime desert kites, spoked wheels, compounds)
        ("MENAW5-JO-01", "Jordan", "Harrat al-Sham - Burqu Northeast Basalt Plain", 32.658, 37.962),
        ("MENAW5-JO-02", "Jordan", "Harrat al-Sham - Burqu Far-North Wheel Field", 32.692, 37.925),
        ("MENAW5-JO-03", "Jordan", "Harrat al-Sham - Burqu Northwest Harra Shelf", 32.642, 37.848),
        ("MENAW5-JO-04", "Jordan", "Harrat al-Sham - Burqu South Basalt Kite Plain", 32.518, 37.882),
        ("MENAW5-JO-05", "Jordan", "Harrat al-Sham - Burqu Far-East Harra Fringe", 32.608, 38.042),
        # Wisad Pools fresh basalt plateaus (spoked stone wheels & multi-cellular compounds)
        ("MENAW5-JO-06", "Jordan", "Harrat al-Sham - Wisad Pools Far-East Basalt Plain", 31.958, 37.612),
        ("MENAW5-JO-07", "Jordan", "Harrat al-Sham - Wisad Pools North-East Lava Plateau", 32.012, 37.558),
        ("MENAW5-JO-08", "Jordan", "Harrat al-Sham - Wisad Pools South Basalt Shelf", 31.882, 37.542),
        ("MENAW5-JO-09", "Jordan", "Harrat al-Sham - Wisad Pools Northwest Wheel Plain", 31.988, 37.472),
        # Wadi Qattafi fresh basalt mesas & wheel corridors
        ("MENAW5-JO-10", "Jordan", "Harrat al-Sham - Wadi Qattafi South Basalt Mesas", 31.835, 37.415),
        ("MENAW5-JO-11", "Jordan", "Harrat al-Sham - Wadi Qattafi West Lava Plateau", 31.892, 37.318),
        ("MENAW5-JO-12", "Jordan", "Harrat al-Sham - Wadi Qattafi Far-North Harra", 31.952, 37.365),
        # Azraq East / Jabal Qurma fresh basalt plains
        ("MENAW5-JO-13", "Jordan", "Harrat al-Sham - Azraq East Basalt Wheel Plain", 31.842, 37.145),
        ("MENAW5-JO-14", "Jordan", "Harrat al-Sham - Azraq Northeast Harra Terrace", 31.915, 37.195),
        ("MENAW5-JO-15", "Jordan", "Harrat al-Sham - Jabal Qurma East Basalt Plain", 31.768, 37.248),
        # Safawi fresh basalt kite & wheel corridors
        ("MENAW5-JO-16", "Jordan", "Harrat al-Sham - Safawi North Basalt Kite Corridor", 32.315, 37.385),
        ("MENAW5-JO-17", "Jordan", "Harrat al-Sham - Safawi Southeast Lava Plain", 32.175, 37.425),
        ("MENAW5-JO-18", "Jordan", "Harrat al-Sham - Safawi Far-East Harra Plateau", 32.248, 37.495),
        ("MENAW5-JO-19", "Jordan", "Harrat al-Sham - Safawi West Basalt Margin", 32.195, 37.265),
        # Ruwayshid fresh eastern harraat fringe
        ("MENAW5-JO-20", "Jordan", "Harrat al-Sham - Ruwayshid Southwest Basalt Fringe", 32.425, 38.015),
        ("MENAW5-JO-21", "Jordan", "Harrat al-Sham - Ruwayshid West Kite Plain", 32.488, 37.982),
        ("MENAW5-JO-22", "Jordan", "Harrat al-Sham - Ruwayshid South Harra Shelf", 32.365, 38.065),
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


def get_mena_saudi_pool() -> List[Dict[str, Any]]:
    """Fresh Saudi Arabia basalt harraat sectors (Khaybar, Uwayrid, AlUla, Rahat)."""
    raw = [
        # Harrat Khaybar (dense desert kites, pendant tombs, rectangular Mustatils)
        ("MENAW5-SA-01", "Saudi Arabia", "Harrat Khaybar - North Mustatil & Kite Plateau", 25.965, 40.025),
        ("MENAW5-SA-02", "Saudi Arabia", "Harrat Khaybar - Central-East Lava Kite Field", 25.845, 40.135),
        ("MENAW5-SA-03", "Saudi Arabia", "Harrat Khaybar - West Basalt Pendant Corridor", 25.765, 39.945),
        ("MENAW5-SA-04", "Saudi Arabia", "Harrat Khaybar - South-Central Mustatil Plain", 25.675, 40.015),
        ("MENAW5-SA-05", "Saudi Arabia", "Harrat Khaybar - Far-North Basalt Shelf", 26.045, 40.085),
        ("MENAW5-SA-06", "Saudi Arabia", "Harrat Khaybar - East Rim Stone Enclosures", 25.725, 40.215),
        # Harrat Uwayrid (Mustatils, funerary avenues, stone enclosures)
        ("MENAW5-SA-07", "Saudi Arabia", "Harrat Uwayrid - North-West Basalt Plateau", 26.795, 37.585),
        ("MENAW5-SA-08", "Saudi Arabia", "Harrat Uwayrid - Central-East Mustatil Shelf", 26.645, 37.715),
        ("MENAW5-SA-09", "Saudi Arabia", "Harrat Uwayrid - South-West Lava Plain", 26.555, 37.625),
        # AlUla basalt & sandstone funerary plains
        ("MENAW5-SA-10", "Saudi Arabia", "AlUla North-East - Mustatil & Pendant Plain", 26.955, 38.225),
        ("MENAW5-SA-11", "Saudi Arabia", "AlUla East - Basalt Funerary Terrace", 26.785, 38.295),
        ("MENAW5-SA-12", "Saudi Arabia", "AlUla South-East - Desert Kite Corridor", 26.695, 38.185),
        # Harrat Rahat (North & Central basalt lava fields: kites, wheels, pendants)
        ("MENAW5-SA-13", "Saudi Arabia", "Harrat Rahat North - Basalt Kite & Wheel Plain", 24.165, 39.845),
        ("MENAW5-SA-14", "Saudi Arabia", "Harrat Rahat North-East - Lava Funerary Shelf", 24.085, 39.965),
        ("MENAW5-SA-15", "Saudi Arabia", "Harrat Rahat Central - Basalt Mustatil Field", 23.865, 39.915),
        ("MENAW5-SA-16", "Saudi Arabia", "Harrat Rahat East - Harra Stone Enclosure Plain", 23.745, 40.045),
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
            "require_z18": False,  # z=18 preferred, z=17 allowed if placeholder_frac == 0
        }
        for zid, country, reg, lat, lon in raw
    ]


# ---------------------------------------------------------------------------
# Wave 5 US_3DEP_LIDAR Pool (18 live-verified flat terrace/mesa tiles, NO AR!)
# ---------------------------------------------------------------------------

def get_us_wave5_pool() -> List[Dict[str, Any]]:
    """Fresh US 3DEP flat wooded river-terrace & mesa tiles across AL, IN, IL, TN, MS, WI, NM."""
    raw = [
        # Alabama — Black Warrior / Tombigbee River wooded terraces (near Moundville)
        ("USW5-AL-01", "Alabama - Black Warrior River / Moundville West Terrace", 32.995, -87.655),
        ("USW5-AL-02", "Alabama - Black Warrior River / Akron Wooded Terrace", 32.878, -87.735),
        ("USW5-AL-03", "Alabama - Black Warrior River / Eutaw North Terrace", 32.865, -87.845),
        ("USW5-AL-04", "Alabama - Tombigbee River / Gainesville Wooded Terrace", 32.818, -88.145),
        # Indiana — White River / Wabash River wooded terraces (Mounds SP / Angel Mounds)
        ("USW5-IN-01", "Indiana - White River / Chesterfield East Terrace", 40.118, -85.515),
        ("USW5-IN-02", "Indiana - White River / Strawtown Wooded Terrace", 40.115, -85.945),
        ("USW5-IN-03", "Indiana - Wabash River / New Harmony South Terrace", 38.085, -87.925),
        ("USW5-IN-04", "Indiana - Ohio River / Newburgh East Wooded Terrace", 37.925, -87.345),
        # Illinois — American Bottom / Kincaid wooded terraces
        ("USW5-IL-01", "Illinois - American Bottom / Collinsville Bluff Terrace", 38.685, -89.995),
        ("USW5-IL-02", "Illinois - American Bottom / Dupo South Loess Bluff", 38.505, -90.215),
        ("USW5-IL-03", "Illinois - Kincaid / Metropolis East Wooded Terrace", 37.135, -88.555),
        ("USW5-IL-04", "Illinois - Ohio River / Brookport Wooded Terrace", 37.115, -88.615),
        # Tennessee — Pinson / Shiloh wooded terraces
        ("USW5-TN-01", "Tennessee - South Fork Forked Deer / Pinson East Woods", 35.468, -88.575),
        ("USW5-TN-02", "Tennessee - Forked Deer / Malesus South Wooded Terrace", 35.535, -88.755),
        ("USW5-TN-03", "Tennessee - Tennessee River / Shiloh North Terrace", 35.165, -88.315),
        ("USW5-TN-04", "Tennessee - Tennessee River / Savannah South Terrace", 35.185, -88.245),
        # Mississippi — Emerald Mound / Natchez loess bluffs
        ("USW5-MS-01", "Mississippi - Coles Creek / Fayette West Loess Bluff", 31.715, -91.165),
        ("USW5-MS-02", "Mississippi - Natchez / Washington North Wooded Bluff", 31.615, -91.325),
        ("USW5-MS-03", "Mississippi - Homochitto / Kingston Wooded Terrace", 31.425, -91.295),
        # Wisconsin — Crawfish River / Aztalan wooded terraces
        ("USW5-WI-01", "Wisconsin - Crawfish River / Milford North Terrace", 43.145, -88.845),
        ("USW5-WI-02", "Wisconsin - Crawfish River / Hubbleton Wooded Terrace", 43.175, -88.885),
        ("USW5-WI-03", "Wisconsin - Rock River / Jefferson South Wooded Terrace", 42.965, -88.825),
        # New Mexico — Chaco / San Juan flat mesa tops
        ("USW5-NM-01", "New Mexico - Chaco East / Escavada Flat Mesa Bench", 35.985, -107.565),
        ("USW5-NM-02", "New Mexico - Chaco South / Kin Klizhin Mesa Top", 36.015, -108.055),
        ("USW5-NM-03", "New Mexico - San Juan / Bloomfield South Mesa Bench", 36.685, -107.965),
        ("USW5-NM-04", "New Mexico - Chaco East / Ojo Encino Flat Mesa", 35.955, -107.425),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "US_3DEP_LIDAR",
            "country": "United States",
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 500,
            "res_m": 1.0,
            "area_km2": 1.0,
        }
        for zid, reg, lat, lon in raw
    ]


# ---------------------------------------------------------------------------
# Strict US Flat-Isolated + Barrow-Strict Positive-Relief Gate
# ---------------------------------------------------------------------------

def _passes_us_wave5_gate(
    det: Dict[str, Any],
    dtm: np.ndarray,
    slrm: np.ndarray,
    px_m: float,
) -> bool:
    """Strict --flat-isolated --barrow-strict positive-relief convex mound/platform gate.

    Enforces:
      - Gentle terrain: mean_slope <= 7.8 deg, tile_mad <= 14.5 cm, 120m elev_span <= 12.5 m
      - Positive relief only (rejects pits, bomb craters, bell-pits, linear tracks)
      - Outer-annulus isolation (1.35R..2.35R): >= 64% pixels with |SLRM| < 0.21m, <= 3 disturbed 30-deg sectors
      - Strict convex barrow mounds (diam 18..46m, sym >= 0.72, az >= 0.80, core_med >= 0.22m, contrast >= 0.22m)
      - Clean flat-terrace platforms/ringworks/enclosures (diam 24..140m, sym >= 0.56, az >= 0.75, positive bank)
    """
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

    if slope > 7.8 or tile_mad > 14.5:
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
    if elev_span > 12.5:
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
# MENA_ARID Wave 5 Probe + Sweep Runner (24 Fresh Basalt Harraat Tiles)
# ---------------------------------------------------------------------------

def _veg_exg_metric(rgb: np.ndarray) -> float:
    """True vegetation greenness (mean(G - R) on normalized RGB): negative on warm desert basalt/sand, positive on green crops."""
    f = rgb[..., :3].astype(np.float32) / 255.0
    return float(np.mean(f[..., 1] - f[..., 0]))


def probe_mena_tiles(
    pool: List[Dict[str, Any]],
    target_n: int,
    excl_pts: List[Tuple[float, float, str]],
    label: str,
    workers: int = 6,
) -> List[Dict[str, Any]]:
    _log(f"\n=== [MENA PROBE: {label}] Probing {len(pool)} candidate tiles (target={target_n}) ===")

    def _probe_one(z: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        lat, lon = float(z["lat"]), float(z["lon"])
        if not is_clear_of_prior(lat, lon, excl_pts, 500.0):
            _log(f"  [SKIP-EXCL] {z['zone_id']} within 500m of v1/v2")
            return None
        req_z18 = bool(z.get("require_z18", False))
        zoom_used = None
        rgb = None
        for zm in ([18] if req_z18 else [18, 17]):
            try:
                img, _meta = fetch_esri_imagery(lat, lon, half_size_m=180.0, zoom=zm, min_zoom=zm, use_cache=True)
                pfrac = float(_esri_placeholder_fraction(img))
                if pfrac == 0.0 and not _is_esri_placeholder(img):
                    rgb = img
                    zoom_used = zm
                    break
            except Exception:
                continue
        if rgb is None or zoom_used is None:
            _log(f"  [FAIL-IMG] {z['zone_id']} (no placeholder-free z={18 if req_z18 else '18/17'})")
            return None
        exg = _veg_exg_metric(rgb)
        grn_frac = _estimate_green_crop_fraction(rgb)
        if exg > 0.01 or grn_frac > 0.12:
            _log(f"  [FAIL-VEG] {z['zone_id']} G-R={exg:.4f} grn={grn_frac:.3f}")
            return None
        slope = 0.0
        try:
            dem, dmeta = fetch_cop_dem(lat, lon, half_size_m=300.0, res_m=30.0, use_cache=True)
            slope = _estimate_cop_dem_slope_deg(dem, dmeta, lat, lon)
        except Exception:
            pass
        if slope > 7.0:
            _log(f"  [FAIL-SLP] {z['zone_id']} slope={slope:.1f}° > 7.0°")
            return None
        z_ok = dict(z)
        z_ok["verified_zoom"] = zoom_used
        z_ok["placeholder_frac"] = 0.0
        z_ok["exg_mean"] = round(exg, 4)
        z_ok["slope_deg"] = round(slope, 2)
        _log(f"  [OK] {z['zone_id']:12s} | z={zoom_used} | slope={slope:.1f}° ExG={exg:.4f} | {z['region']}")
        return z_ok

    verified: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(_probe_one, pool):
            if res is not None:
                verified.append(res)
    selected = verified[:target_n]
    _log(f"=== [MENA PROBE: {label}] Verified {len(verified)}/{len(pool)}, selected {len(selected)} ===")
    return selected


def run_mena_wave5(
    cal: Dict[str, Any],
    excl_pts: List[Tuple[float, float, str]],
    max_forward: int = 24,
    workers: int = 4,
    limit_zones: int = 0,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    jo_target = 14 if limit_zones == 0 else max(1, limit_zones // 2)
    sa_target = 10 if limit_zones == 0 else max(1, limit_zones - jo_target)

    jo_zones = probe_mena_tiles(get_mena_jordan_pool(), jo_target, excl_pts, "Jordan Black Desert z=18", workers=6)
    sa_zones = probe_mena_tiles(get_mena_saudi_pool(), sa_target, excl_pts, "Saudi Harraat z=17/18", workers=6)
    zones = jo_zones + sa_zones
    if limit_zones > 0:
        zones = zones[:limit_zones]

    _log(f"\n=== [V2.1 WAVE 5] MENA_ARID: running {len(zones)} verified basalt harraat tiles (JO={len(jo_zones)}, SA={len(sa_zones)}) ===")

    stats = {
        "theater": "MENA_ARID",
        "wave": "v21_deep_field_wave5",
        "tiles_attempted": len(zones),
        "tiles_screened": 0,
        "jordan_tiles": len(jo_zones),
        "saudi_tiles": len(sa_zones),
        "total_area_km2": 0.0,
        "raw_detections": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "forwarded_to_redteam": 0,
        "elapsed_s": 0.0,
    }

    def _run_one(z: Dict[str, Any]):
        zid = z["zone_id"]
        lat, lon = float(z["lat"]), float(z["lon"])
        half_m = float(z.get("half_size_m", 450))
        zm = int(z.get("verified_zoom", 18))
        try:
            rgb, rgb_meta = fetch_esri_imagery(lat, lon, half_size_m=half_m, zoom=zm, min_zoom=zm, use_cache=True)
            if float(_esri_placeholder_fraction(rgb)) > 0.0 or _is_esri_placeholder(rgb):
                return [], False, 0.0, 0, 0, 0
        except Exception as exc:
            _log(f"  [ERR] {zid}: {exc}")
            return [], False, 0.0, 0, 0, 0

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
            if not is_clear_of_prior(clat, clon, excl_pts, 500.0):
                continue
            slp = _estimate_cop_dem_slope_deg(cop_dem, cop_m, clat, clon)
            c["mean_slope_deg"] = slp
            if slp > 7.0:
                continue
            if float(c.get("radial_or_ortho_score", 0.0)) < 0.53:
                continue
            if float(c.get("diameter_or_length_m", 0.0)) < 18.0:
                continue
            if float(c.get("plow_fft_score", 0.0)) > 0.48:
                continue
            promising.append(c)

        promising.sort(
            key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.45 + 0.55 * float(c.get("radial_or_ortho_score", 0.0))),
            reverse=True,
        )
        promising = promising[:4]
        _log(f"  [MENA] {zid:12s} | z={zm} | raw={len(raw_cands):2d} pass={len(promising)}")

        out = []
        mk = kk = 0
        for cand in promising:
            clat, clon = float(cand["lat"]), float(cand["lon"])
            diam_m = float(cand.get("diameter_or_length_m", 35.0))
            reg = vet_candidate_registries(
                clat, clon,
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

            if _veg_exg_metric(opt_rgb) > 0.01 or _estimate_green_crop_fraction(opt_rgb) > 0.12:
                continue

            scores = score_candidate(
                cand, s2_features=None, sar_features=cand.get("meta_features", {}),
                registry_vetting=reg, canopy_occluded=False, calibration_params=cal,
            )
            if float(scores["raw_log_bf"]) < 10.0:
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

            out.append({
                "theater": "MENA_ARID",
                "country": z["country"],
                "region": z["region"],
                "zone_id": zid,
                "lat": round(clat, 6),
                "lon": round(clon, 6),
                "morphology": str(cand["morphology"]),
                "diameter_or_length_m": round(diam_m, 1),
                "width_m": round(float(cand.get("width_m", diam_m)), 1),
                "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                "canopy_occluded": False,
                "data_sources": sources,
                "scores": scores,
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
                    "meta": json.dumps({
                        "zone_id": zid, "theater": "MENA_ARID", "lat": round(clat, 6), "lon": round(clon, 6),
                        "pixel_size_m": round(opt_px, 3), "esri_zoom": opt_z, "wave": "v21_deep_field_wave5",
                    }),
                },
            })
        return out, True, float(z.get("area_km2", 0.81)), len(raw_cands), mk, kk

    pool_cands: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for out, ok, area, raw_n, mk, kk in ex.map(_run_one, zones):
            if ok:
                stats["tiles_screened"] += 1
                stats["total_area_km2"] = round(stats["total_area_km2"] + area, 3)
            stats["raw_detections"] += raw_n
            stats["auto_killed_modern"] += mk
            stats["auto_killed_known"] += kk
            pool_cands.extend(out)

    pool_cands.sort(key=lambda x: float(x["scores"]["raw_log_bf"]), reverse=True)
    final_cands: List[Dict[str, Any]] = []
    zcnt: Dict[str, int] = {}
    for item in pool_cands:
        if any(haversine_m(item["lat"], item["lon"], p["lat"], p["lon"]) < 80.0 for p in final_cands):
            continue
        if zcnt.get(item["zone_id"], 0) >= 2:
            continue
        idx = 201 + len(final_cands)
        cid = f"CHT-MENA-{idx:03d}"
        arrays = item.pop("_patch_arrays")
        item["candidate_id"] = cid
        item["plate_path"] = f"docs/plates/{cid}.jpg"
        item["tile_npz_path"] = _save_npz(cid, arrays)
        final_cands.append(item)
        zcnt[item["zone_id"]] = zcnt.get(item["zone_id"], 0) + 1
        if len(final_cands) >= max_forward:
            break

    stats["forwarded_to_redteam"] = len(final_cands)
    stats["elapsed_s"] = round(time.time() - t0, 1)
    _write_theater_run("MENA_ARID", final_cands, stats)
    return final_cands, stats


# ---------------------------------------------------------------------------
# US_3DEP_LIDAR Wave 5 Runner (18 Live-Verified Flat Terrace & Mesa Tiles)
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
                dets.extend(v2_dets)
        except Exception:
            pass
    return dets


def run_us_wave5(
    cal: Dict[str, Any],
    excl_pts: List[Tuple[float, float, str]],
    target_tiles: int = 18,
    max_forward: int = 18,
    workers: int = 3,
    limit_zones: int = 0,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    pool = [z for z in get_us_wave5_pool() if is_clear_of_prior(float(z["lat"]), float(z["lon"]), excl_pts, 500.0)]
    if limit_zones > 0:
        pool = pool[:limit_zones]
        target_tiles = min(target_tiles, limit_zones)

    _log(f"\n=== [V2.1 WAVE 5] US_3DEP_LIDAR: screening pool of {len(pool)} fresh tiles (target={target_tiles} live-verified) ===")

    stats = {
        "theater": "US_3DEP_LIDAR",
        "wave": "v21_deep_field_wave5",
        "tiles_attempted": 0,
        "tiles_screened": 0,
        "total_area_km2": 0.0,
        "raw_detections": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "forwarded_to_redteam": 0,
        "elapsed_s": 0.0,
    }

    def _run_one_us(z: Dict[str, Any]):
        zid = z["zone_id"]
        lat, lon = float(z["lat"]), float(z["lon"])
        half_m = float(z.get("half_size_m", 500))
        try:
            dtm, dtm_meta = fetch_us_3dep_dtm(lat, lon, half_size_m=half_m, res_m=1.0, use_cache=True)
        except Exception as exc:
            _log(f"  [US-MISS] {zid}: {exc}")
            return [], False, 0.0, 0, 0, 0
        valid_mask = np.isfinite(dtm)
        if float(np.mean(valid_mask)) < 0.50:
            _log(f"  [US-LOW]  {zid}: valid_frac={float(np.mean(valid_mask)):.2f}")
            return [], False, 0.0, 0, 0, 0

        pix_m = float(dtm_meta.get("pixel_size_m", 1.0))
        area_km2 = round(float(np.sum(valid_mask) * (pix_m ** 2) / 1e6), 4)
        raw_cands = _detect_lidar_with_v2(dtm, pix_m, dtm_meta, min_snr=3.3, max_candidates=24)
        tile_slrm = compute_slrm(dtm.astype(np.float32), pix_m, radius_m=15.0)

        # Reject dense Mima-mound / pimple-mound clusters
        small_cnt = sum(
            1 for c in raw_cands
            if c.get("morphology") == "barrow_mound" and float(c.get("diameter_or_length_m", 0)) <= 20.0
        )

        promising = []
        for c in raw_cands:
            if not is_clear_of_prior(float(c["lat"]), float(c["lon"]), excl_pts, 500.0):
                continue
            morph = str(c.get("morphology", ""))
            if morph == "barrow_mound" and small_cnt >= 7 and float(c.get("diameter_or_length_m", 0)) <= 22.0:
                continue
            if not _passes_us_wave5_gate(c, dtm, tile_slrm, pix_m):
                continue
            promising.append(c)

        promising.sort(
            key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.4 + 0.6 * float(c.get("radial_or_ortho_score", 0.0))),
            reverse=True,
        )
        promising = promising[:4]
        _log(f"  [US] {zid:10s} | {area_km2:.2f} km² | raw={len(raw_cands):2d} pass_strict={len(promising)}")
        if not promising:
            return [], True, area_km2, len(raw_cands), 0, 0

        s2_d, s2_m = None, None
        try:
            s2_d, s2_m = fetch_sentinel2_cropmark(
                lat, lon, half_size_m=half_m, res_m=10.0, years=(2023, 2024), use_cache=True
            )
        except Exception:
            pass

        out = []
        mk = kk = 0
        for cand in promising:
            clat, clon = float(cand["lat"]), float(cand["lon"])
            diam_m = float(cand.get("diameter_or_length_m", 35.0))
            reg = vet_candidate_registries(
                clat, clon,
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
                mk += 1
                continue

            canopy_frac = _estimate_canopy_fraction(opt_rgb)
            canopy_occ = canopy_frac >= 0.32
            s2_feat = extract_s2_features_at_point(clat, clon, s2_d, s2_m) if s2_d else None
            scores = score_candidate(
                cand, s2_features=s2_feat, sar_features=None, registry_vetting=reg,
                canopy_occluded=canopy_occ, calibration_params=cal,
            )
            if float(scores["raw_log_bf"]) < 10.5:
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

            out.append({
                "theater": "US_3DEP_LIDAR",
                "country": "United States",
                "region": z["region"],
                "zone_id": zid,
                "lat": round(clat, 6),
                "lon": round(clon, 6),
                "morphology": str(cand["morphology"]),
                "diameter_or_length_m": round(diam_m, 1),
                "width_m": round(float(cand.get("width_m", diam_m)), 1),
                "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                "canopy_occluded": bool(canopy_occ),
                "data_sources": sources,
                "scores": scores,
                "registry_vetting": _clean_registry_block(reg),
                "redteam_status": "PENDING",
                "redteam_reason": "",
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
                    "meta": json.dumps({
                        "zone_id": zid, "theater": "US_3DEP_LIDAR", "lat": round(clat, 6), "lon": round(clon, 6),
                        "pixel_size_m": round(pix_m, 3), "canopy_fraction": round(canopy_frac, 3),
                        "wave": "v21_deep_field_wave5",
                    }),
                },
            })
        return out, True, area_km2, len(raw_cands), mk, kk

    pool_cands: List[Dict[str, Any]] = []
    # Process in small waves until we hit target_tiles live-verified 3DEP tiles
    idx_cursor = 0
    while idx_cursor < len(pool) and stats["tiles_screened"] < target_tiles:
        remaining = target_tiles - stats["tiles_screened"]
        batch_sz = min(len(pool) - idx_cursor, max(workers, remaining))
        batch = pool[idx_cursor : idx_cursor + batch_sz]
        idx_cursor += batch_sz
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for out, ok, area, raw_n, mk, kk in ex.map(_run_one_us, batch):
                stats["tiles_attempted"] += 1
                if ok:
                    stats["tiles_screened"] += 1
                    stats["total_area_km2"] = round(stats["total_area_km2"] + area, 3)
                stats["raw_detections"] += raw_n
                stats["auto_killed_modern"] += mk
                stats["auto_killed_known"] += kk
                pool_cands.extend(out)

    pool_cands.sort(key=lambda x: float(x["scores"]["raw_log_bf"]), reverse=True)
    final_cands: List[Dict[str, Any]] = []
    zcnt: Dict[str, int] = {}
    for item in pool_cands:
        if any(haversine_m(item["lat"], item["lon"], p["lat"], p["lon"]) < 80.0 for p in final_cands):
            continue
        if zcnt.get(item["zone_id"], 0) >= 2:
            continue
        idx = 201 + len(final_cands)
        cid = f"CHT-US-{idx:03d}"
        arrays = item.pop("_patch_arrays")
        item["candidate_id"] = cid
        item["plate_path"] = f"docs/plates/{cid}.jpg"
        item["tile_npz_path"] = _save_npz(cid, arrays)
        final_cands.append(item)
        zcnt[item["zone_id"]] = zcnt.get(item["zone_id"], 0) + 1
        if len(final_cands) >= max_forward:
            break

    stats["forwarded_to_redteam"] = len(final_cands)
    stats["elapsed_s"] = round(time.time() - t0, 1)
    _write_theater_run("US_3DEP_LIDAR", final_cands, stats)
    return final_cands, stats


# ---------------------------------------------------------------------------
# Output Writers & Merger
# ---------------------------------------------------------------------------

def _write_theater_run(theater: str, cands: List[Dict[str, Any]], stats: Dict[str, Any]) -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    out = RUNS_DIR / f"{theater}.json"
    out.write_text(json.dumps({"stats": stats, "candidates": cands}, indent=2), encoding="utf-8")
    _log(
        f"=== SAVED {theater}: {stats['tiles_screened']}/{stats['tiles_attempted']} tiles, "
        f"{stats['total_area_km2']:.2f} km², raw={stats['raw_detections']}, "
        f"mod_kill={stats['auto_killed_modern']}, known_kill={stats['auto_killed_known']}, "
        f"forwarded={stats['forwarded_to_redteam']} ({stats['elapsed_s']:.1f}s) ==="
    )


def merge_all_outputs(cal: Dict[str, Any]) -> Dict[str, Any]:
    all_cands: List[Dict[str, Any]] = []
    by_theater: Dict[str, Any] = {}
    for th in ("MENA_ARID", "US_3DEP_LIDAR"):
        p = RUNS_DIR / f"{th}.json"
        if not p.exists():
            continue
        doc = json.loads(p.read_text(encoding="utf-8"))
        by_theater[th] = doc["stats"]
        all_cands.extend(doc["candidates"])

    OUT_CANDS_JSON.write_text(json.dumps(all_cands, indent=2), encoding="utf-8")

    fields = [
        "candidate_id", "theater", "country", "region", "zone_id",
        "lat", "lon", "morphology", "diameter_or_length_m", "width_m",
        "relief_amplitude_cm", "canopy_occluded", "data_sources",
        "family_a_lidar_bf", "family_b_cropmark_bf", "family_c_sar_optical_bf",
        "family_d_context_bf", "raw_log_bf", "calibrated_log_bf", "posterior_prob",
        "radial_or_ortho_score", "snr_sigma", "osm_modern_kill", "novelty_status",
        "redteam_status", "plate_path", "tile_npz_path",
    ]
    with open(OUT_CANDS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for c in all_cands:
            sc = c["scores"]
            rv = c["registry_vetting"]
            w.writerow({
                "candidate_id": c["candidate_id"], "theater": c["theater"], "country": c["country"],
                "region": c["region"], "zone_id": c.get("zone_id", ""),
                "lat": c["lat"], "lon": c["lon"], "morphology": c["morphology"],
                "diameter_or_length_m": c["diameter_or_length_m"], "width_m": c["width_m"],
                "relief_amplitude_cm": c["relief_amplitude_cm"], "canopy_occluded": c["canopy_occluded"],
                "data_sources": ";".join(c["data_sources"]),
                "family_a_lidar_bf": sc["family_a_lidar_bf"], "family_b_cropmark_bf": sc["family_b_cropmark_bf"],
                "family_c_sar_optical_bf": sc["family_c_sar_optical_bf"], "family_d_context_bf": sc["family_d_context_bf"],
                "raw_log_bf": sc["raw_log_bf"], "calibrated_log_bf": sc["calibrated_log_bf"],
                "posterior_prob": sc["posterior_prob"], "radial_or_ortho_score": sc["radial_or_ortho_score"],
                "snr_sigma": sc["snr_sigma"], "osm_modern_kill": rv["osm_modern_kill"],
                "novelty_status": rv["novelty_status"], "redteam_status": c["redteam_status"],
                "plate_path": c["plate_path"], "tile_npz_path": c["tile_npz_path"],
            })

    summary = {
        "campaign": "CHTHONOS v2.1 Wave 5 Deep Field (MENA + US)",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "calibration_frozen": bool(cal.get("frozen", False)),
        "totals": {
            "tiles_attempted": sum(s["tiles_attempted"] for s in by_theater.values()),
            "tiles_screened": sum(s["tiles_screened"] for s in by_theater.values()),
            "total_area_km2": round(sum(s["total_area_km2"] for s in by_theater.values()), 3),
            "raw_detections": sum(s["raw_detections"] for s in by_theater.values()),
            "auto_killed_modern": sum(s["auto_killed_modern"] for s in by_theater.values()),
            "auto_killed_known": sum(s["auto_killed_known"] for s in by_theater.values()),
            "forwarded_to_redteam": len(all_cands),
        },
        "theaters": by_theater,
    }
    OUT_STATS_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v2.1 Wave 5 Deep Field Sweeper (MENA + US)")
    parser.add_argument(
        "--theater",
        choices=["MENA_ARID", "US_3DEP_LIDAR", "ALL", "MERGE"],
        required=True,
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit-zones", type=int, default=0)
    parser.add_argument("--no-merge", action="store_true")
    args = parser.parse_args()

    cal = load_frozen_gates()
    if args.theater == "MERGE":
        summary = merge_all_outputs(cal)
        _log(json.dumps(summary["totals"], indent=2))
        return

    excl_pts = load_all_v1_v2_exclusion_points()
    _log(f"Loaded {len(excl_pts)} v1.0+v2.0 exclusion points (>=500m clearance enforced) | frozen={cal.get('frozen')}")

    if args.theater in ("MENA_ARID", "ALL"):
        run_mena_wave5(cal, excl_pts, max_forward=24, workers=args.workers, limit_zones=args.limit_zones)
    if args.theater in ("US_3DEP_LIDAR", "ALL"):
        run_us_wave5(cal, excl_pts, target_tiles=18, max_forward=18, workers=min(3, args.workers), limit_zones=args.limit_zones)

    if not args.no_merge:
        summary = merge_all_outputs(cal)
        _log("\n=== MERGED V2.1 MENA+US TOTALS ===")
        _log(json.dumps(summary["totals"], indent=2))


if __name__ == "__main__":
    main()
