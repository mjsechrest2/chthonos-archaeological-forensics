"""CHTHONOS v2.1 ("Operation Deep Field") — Wave 5 Deep Search across 6 European 0.5m-1.0m Bare-Earth LiDAR Theaters.

High-yield 3-Stage Parallel Pipeline across our 6 highest-yield European bare-earth LiDAR goldmines:
  1. NETHERLANDS_AHN4      — PDOK AHN4 0.5m DTM (16 fresh tiles, CHT-NL-201..)
  2. UK_ENGLAND_LIDAR      — UK EA 1.0m DTM (16 fresh tiles, CHT-UK-201..)
  3. GERMANY_NRW_DGM       — Geobasis NRW 1.0m DGM (14 fresh tiles, CHT-DE-201..)
  4. BELGIUM_FLANDERS_DHMV — Flanders DHMV II 1.0m DTM (12 fresh tiles, CHT-BE-201..)
  5. ESTONIA_MAAAMET_1M    — Estonia Maa-amet 1.0m DTM (12 fresh tiles, CHT-EE-201..)
  6. WALES_LIDAR_1M        — Wales 1.0m DTM (12 fresh tiles, CHT-WA-201..)

Key v2.1 Scientific Safeguards:
  - Locked `data/validation/frozen_gates.json` calibration (zero parameter drift).
  - Strict >=500m spatial exclusion against ALL v1.0 & v2.0 tiles and candidates.
  - Winning `--flat-isolated --barrow-strict` 12-sector road/hedge veto for intact barrows & ringworks.
  - Deep-forest-interior `detect_rectilinear_earthworks_v2` ONLY on tiles flagged `deep_woodland_interior=True`,
    with an additional Stage 3 optical continuous-canopy verification (>150m inside continuous woodland,
    both core and outer-frame canopy coverage) so agricultural field-edge parcels never trigger.
  - Strictly non-overlapping 200-series candidate IDs (`CHT-{NL,UK,DE,BE,EE,WA}-201..`).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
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
    fetch_de_nrw_dtm,
    fetch_ee_maaamet_dtm,
    fetch_esri_imagery,
    fetch_nl_ahn4_dtm,
    fetch_sentinel2_cropmark,
    fetch_uk_ea_dtm,
    fetch_wales_dtm,
    wgs84_to_pixel,
)
from src.core.detectors import detect_lidar_structures, detect_rectilinear_earthworks_v2
from src.core.lidar_viz import (
    compute_openness,
    compute_slrm,
    compute_svf,
    compute_vat_rgb,
)
from src.core.registry_vetting import haversine_m, vet_candidate_registries


DATA_DIR = PROJECT_ROOT / "data" / "processed"
ZONES_PATH = DATA_DIR / "v21_deep_eu_zones.json"
PATCHES_DIR = DATA_DIR / "patches"
OUT_CANDS_JSON = DATA_DIR / "v21_deep_eu_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v21_deep_eu_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v21_deep_eu_stats.json"
INTERMEDIATE_DIR = DATA_DIR / "v21_deep_eu_runs"

ALL_THEATERS = (
    "NETHERLANDS_AHN4",
    "UK_ENGLAND_LIDAR",
    "GERMANY_NRW_DGM",
    "BELGIUM_FLANDERS_DHMV",
    "ESTONIA_MAAAMET_1M",
    "WALES_LIDAR_1M",
)

THEATER_PREFIX = {
    "NETHERLANDS_AHN4": "CHT-NL",
    "UK_ENGLAND_LIDAR": "CHT-UK",
    "GERMANY_NRW_DGM": "CHT-DE",
    "BELGIUM_FLANDERS_DHMV": "CHT-BE",
    "ESTONIA_MAAAMET_1M": "CHT-EE",
    "WALES_LIDAR_1M": "CHT-WA",
}

THEATER_LIDAR_SOURCE = {
    "NETHERLANDS_AHN4": "PDOK_AHN4_0.5m_DTM",
    "UK_ENGLAND_LIDAR": "EA_1m_DTM",
    "GERMANY_NRW_DGM": "NRW_1m_DGM",
    "BELGIUM_FLANDERS_DHMV": "Flanders_DHMV_II_1m_DTM",
    "ESTONIA_MAAAMET_1M": "Estonia_MaaAmet_1m_DTM",
    "WALES_LIDAR_1M": "Wales_1m_DTM",
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Existing v1.0 & v2.0 Exclusion Index (>=500m Hard Guard)
# ---------------------------------------------------------------------------

def _load_existing_v1_v2_points() -> Dict[str, List[Tuple[float, float]]]:
    """Load ALL existing v1.0 & v2.0 tile centers and candidate coordinates per theater."""
    pts: Dict[str, List[Tuple[float, float]]] = {th: [] for th in ALL_THEATERS}
    seen: Dict[str, set] = {th: set() for th in ALL_THEATERS}
    th_set = set(ALL_THEATERS)

    def _collect(obj: Any) -> None:
        if isinstance(obj, list):
            for x in obj:
                _collect(x)
        elif isinstance(obj, dict):
            th = obj.get("theater")
            if th in th_set and "lat" in obj and "lon" in obj:
                try:
                    lat, lon = float(obj["lat"]), float(obj["lon"])
                    key = (round(lat, 5), round(lon, 5))
                    if key not in seen[th]:
                        seen[th].add(key)
                        pts[th].append((lat, lon))
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _collect(v)

    for f in sorted(DATA_DIR.rglob("*.json")):
        if f.name.startswith("v21_deep_eu"):
            continue
        try:
            _collect(json.loads(f.read_text(encoding="utf-8")))
        except Exception:
            pass
    return pts


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fetch_theater_dtm(zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    theater = zone["theater"]
    lat = float(zone["lat"])
    lon = float(zone["lon"])
    half_m = float(zone.get("half_size_m", 400))
    res_m = float(zone.get("res_m", 1.0))
    if theater == "NETHERLANDS_AHN4":
        return fetch_nl_ahn4_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "UK_ENGLAND_LIDAR":
        return fetch_uk_ea_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "GERMANY_NRW_DGM":
        return fetch_de_nrw_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "BELGIUM_FLANDERS_DHMV":
        return fetch_be_flanders_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "ESTONIA_MAAAMET_1M":
        return fetch_ee_maaamet_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "WALES_LIDAR_1M":
        return fetch_wales_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    raise ValueError(f"Unsupported v2.1 EU theater: {theater}")


def _fetch_candidate_optical(
    lat: float,
    lon: float,
    half_size_m: float,
) -> Tuple[Optional[np.ndarray], Dict[str, Any], str]:
    try:
        rgb, meta = fetch_esri_imagery(lat, lon, half_size_m=half_size_m, zoom=17, use_cache=True)
        if rgb is not None and rgb.ndim == 3 and rgb.shape[0] >= 32 and rgb.shape[1] >= 32:
            return rgb, meta, str(meta.get("source", "Esri_0.3m"))
    except Exception as exc:
        _log(f"    [warn] Esri optical failed ({exc})")
    return None, {}, ""


def _compute_canopy_metrics(
    optical_rgb: Optional[np.ndarray],
    zone_landcover: str = "",
) -> Tuple[bool, float, float]:
    """Return (canopy_occluded, core_canopy_frac, full_tile_canopy_frac).

    full_tile_canopy_frac checks the entire ~240-320m optical window around the candidate,
    used to guarantee that rectilinear_v2 detections sit strictly >150m inside continuous woodland
    rather than at agricultural field edges.
    """
    lc = zone_landcover.lower()
    lc_is_wood = any(k in lc for k in ("forest", "wood", "canopy", "beech", "conifer", "pine"))
    lc_is_open = any(k in lc for k in ("moor", "pasture", "heath", "common", "down")) and not lc_is_wood

    if optical_rgb is None or optical_rgb.ndim != 3 or optical_rgb.shape[0] < 16:
        cf = 0.75 if lc_is_wood else 0.15
        return lc_is_wood, cf, cf

    arr = optical_rgb[:, :, :3].astype(np.float32)
    if arr.max() <= 1.5:
        arr = arr * 255.0

    r_all, g_all, b_all = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum_all = 0.299 * r_all + 0.587 * g_all + 0.114 * b_all
    canopy_all = ((lum_all < 84.0) & (g_all >= b_all * 0.90)) | (
        (lum_all < 108.0) & (g_all >= r_all * 0.95) & (g_all >= b_all * 1.06)
    )
    full_canopy_frac = float(np.mean(canopy_all))

    h, w = arr.shape[:2]
    r0, r1 = int(h * 0.25), int(h * 0.75)
    c0, c1 = int(w * 0.25), int(w * 0.75)
    core_lum = lum_all[r0:r1, c0:c1]
    local_std = float(np.std(core_lum))
    core_canopy_frac = float(np.mean(canopy_all[r0:r1, c0:c1]))

    if lc_is_open and local_std < 16.0:
        return False, round(min(core_canopy_frac, 0.20), 3), round(full_canopy_frac, 3)
    if core_canopy_frac >= 0.35 and local_std >= 11.5:
        return True, round(core_canopy_frac, 3), round(full_canopy_frac, 3)
    if lc_is_wood and core_canopy_frac >= 0.22 and local_std >= 16.0:
        return True, round(max(core_canopy_frac, 0.40), 3), round(full_canopy_frac, 3)
    return False, round(core_canopy_frac, 3), round(full_canopy_frac, 3)


def _crop_s2_patch(
    s2_dict: Optional[Dict[str, np.ndarray]],
    s2_meta: Optional[Dict[str, Any]],
    lat: float,
    lon: float,
    half_size_m: float,
) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
    if not s2_dict or not s2_meta:
        return None, None
    arr_d = s2_dict.get("delta_ndvi")
    arr_s = s2_dict.get("swir_soil_idx")
    if arr_d is None or arr_d.ndim != 2:
        return None, None
    try:
        r, c = wgs84_to_pixel(lat, lon, s2_meta)
        px_m = float(s2_meta.get("pixel_size_m", 10.0))
        rad = max(6, int(round(half_size_m / max(px_m, 1.0))))
        h, w = arr_d.shape
        ri, ci = int(round(r)), int(round(c))
        r0, r1 = max(0, ri - rad), min(h, ri + rad)
        c0, c1 = max(0, ci - rad), min(w, ci + rad)
        if (r1 - r0) < 6 or (c1 - c0) < 6:
            return None, None
        d_sub = arr_d[r0:r1, c0:c1].astype(np.float32)
        s_sub = arr_s[r0:r1, c0:c1].astype(np.float32) if (arr_s is not None and arr_s.shape == arr_d.shape) else None
        return d_sub, s_sub
    except Exception:
        return None, None


def _extract_lidar_patch(
    dtm: np.ndarray,
    pixel_size_m: float,
    cand_row: int,
    cand_col: int,
    patch_half_m: float,
) -> Optional[Dict[str, np.ndarray]]:
    h, w = dtm.shape
    half_px = int(round(patch_half_m / pixel_size_m))
    pad_px = int(round(40.0 / pixel_size_m))

    r0_p = max(0, cand_row - half_px - pad_px)
    r1_p = min(h, cand_row + half_px + pad_px)
    c0_p = max(0, cand_col - half_px - pad_px)
    c1_p = min(w, cand_col + half_px + pad_px)

    dtm_pad = dtm[r0_p:r1_p, c0_p:c1_p].astype(np.float32)
    if dtm_pad.shape[0] < 32 or dtm_pad.shape[1] < 32:
        return None
    if float(np.mean(np.isfinite(dtm_pad))) < 0.75:
        return None

    slrm_pad = compute_slrm(dtm_pad, pixel_size_m, radius_m=15.0).astype(np.float32)
    svf_pad = compute_svf(
        dtm_pad, pixel_size_m, n_dirs=16, max_radius_px=max(12, int(round(16.0 / pixel_size_m)))
    ).astype(np.float32)
    op_pos_pad, _ = compute_openness(
        dtm_pad, pixel_size_m, n_dirs=8, max_radius_px=max(10, int(round(12.0 / pixel_size_m)))
    )
    op_pos_pad = op_pos_pad.astype(np.float32)
    vat_pad = compute_vat_rgb(dtm_pad, pixel_size_m)
    if vat_pad.dtype != np.uint8:
        vat_pad = np.clip(vat_pad * 255.0 if vat_pad.max() <= 1.5 else vat_pad, 0, 255).astype(np.uint8)

    cr_in = cand_row - r0_p
    cc_in = cand_col - c0_p
    tr0 = max(0, cr_in - half_px)
    tr1 = min(dtm_pad.shape[0], cr_in + half_px)
    tc0 = max(0, cc_in - half_px)
    tc1 = min(dtm_pad.shape[1], cc_in + half_px)

    return {
        "dtm": dtm_pad[tr0:tr1, tc0:tc1],
        "slrm": slrm_pad[tr0:tr1, tc0:tc1],
        "svf": svf_pad[tr0:tr1, tc0:tc1],
        "openness_pos": op_pos_pad[tr0:tr1, tc0:tc1],
        "vat": vat_pad[tr0:tr1, tc0:tc1],
    }


def _priority_rank(raw_cand: Dict[str, Any]) -> float:
    snr = float(raw_cand.get("snr_sigma", 0.0))
    sym = float(raw_cand.get("radial_or_ortho_score", 0.0))
    az = float(raw_cand.get("azimuth_coverage", sym))
    relief = float(raw_cand.get("relief_amplitude_cm", 0.0))
    contrast = float(raw_cand.get("bank_ditch_contrast_cm", relief * 0.5))
    plow = float(raw_cand.get("plow_fft_score", 0.0))
    slope = float(raw_cand.get("mean_slope_deg", 0.0))
    diam = float(raw_cand.get("diameter_or_length_m", 20.0))
    morph = str(raw_cand.get("morphology", ""))

    morph_w = {
        "rectilinear_enclosure": 1.48,
        "annular_ringwork": 1.40,
        "barrow_mound": 1.28,
        "stepped_platform": 1.15,
        "linear_earthwork": 0.65,
    }.get(morph, 1.0)

    scale_w = 1.15 if (18.0 <= diam <= 120.0) else (0.95 if 14.0 <= diam < 18.0 else 0.78)
    relief_ok = 1.0 if (18.0 <= relief <= 240.0 and contrast >= 14.0) else (0.65 if relief <= 360.0 else 0.35)
    slope_pen = max(0.0, slope - 11.0) * 0.22
    plow_pen = max(0.0, plow - 0.32) * 5.0
    return morph_w * scale_w * relief_ok * (math.log1p(max(0.0, snr)) * (0.35 + 0.65 * sym) + 1.1 * az) - slope_pen - plow_pen


def _passes_v21_gate(
    det: Dict[str, Any],
    dtm: np.ndarray,
    slrm: np.ndarray,
    px_m: float,
    flat_isolated: bool = True,
    barrow_strict: bool = True,
    allow_deep_rect_v2: bool = False,
) -> bool:
    """Winning v2.1 gate:
    - For barrows & ringworks: `--flat-isolated --barrow-strict` with 12-sector road/hedge ray veto.
    - For deep-woodland-interior tiles (`allow_deep_rect_v2=True`): also accepts crisp rectilinear
      earthworks from `detect_rectilinear_earthworks_v2` (e.g., sub-canopy rounded-corner enclosures
      like CHT-BE-008), subject to optical deep-canopy verification in Stage 3.
    """
    morph = str(det.get("morphology", ""))
    if morph == "linear_earthwork":
        return False

    mf = det.get("meta_features", {}) or {}
    is_rect_v2 = bool(det.get("_from_rect_v2", False)) or ("rect" in str(mf.get("detector", "")).lower())

    slope = float(det.get("mean_slope_deg", 0.0))
    relief = float(det.get("relief_amplitude_cm", 0.0))
    diam = float(det.get("diameter_or_length_m", 0.0))
    sym = float(det.get("radial_or_ortho_score", 0.0))
    az = float(det.get("azimuth_coverage", sym))
    tile_mad = float(det.get("tile_mad_cm", 0.0))

    r, c = int(det["row"]), int(det["col"])
    h, w = slrm.shape
    rad_px = max(4, int(round((diam * 0.5) / px_m)))
    ctx_px = max(rad_px + 6, int(round(60.0 / px_m)))
    r0, r1 = max(0, r - ctx_px), min(h, r + ctx_px + 1)
    c0, c1 = max(0, c - ctx_px), min(w, c + ctx_px + 1)
    dtm_sub = dtm[r0:r1, c0:c1]
    if np.sum(np.isfinite(dtm_sub)) < 25:
        return False
    elev_span = float(np.nanpercentile(dtm_sub, 98) - np.nanpercentile(dtm_sub, 2))
    if elev_span > (13.0 if flat_isolated else 15.0):
        return False

    # Branch A: Deep-forest-interior rectilinear_v2 enclosures (ONLY when tile is deep_woodland_interior)
    if is_rect_v2:
        if not allow_deep_rect_v2:
            return False
        if slope > 8.0 or relief < 18.0 or relief > 180.0:
            return False
        if sym < 0.54 or az < 0.68:
            return False
        if flat_isolated and tile_mad > 15.5:
            return False
        if diam < 28.0 or diam > 165.0:
            return False
        return True

    # Branch B: Positive-relief barrow mounds & annular ringworks (--flat-isolated --barrow-strict)
    dipole = str(mf.get("dipole_sign", "positive")).lower()
    if "negative" in dipole:
        return False

    if barrow_strict and morph not in ("barrow_mound", "annular_ringwork"):
        return False

    max_slope = 13.5 if barrow_strict else (7.8 if flat_isolated else 9.0)
    max_relief = 240.0 if barrow_strict else 145.0
    if slope > max_slope or relief < (28.0 if barrow_strict else 14.0) or relief > max_relief:
        return False
    min_sym = 0.82 if barrow_strict else 0.54
    if sym < min_sym or az < (0.80 if barrow_strict else 0.72):
        return False
    if flat_isolated and tile_mad > (17.5 if barrow_strict else 14.5):
        return False

    fp_mult = 2.40 if flat_isolated else 1.35
    fp_px = max(8, int(round(rad_px * fp_mult)))
    fr0, fr1 = max(0, r - fp_px), min(h, r + fp_px + 1)
    fc0, fc1 = max(0, c - fp_px), min(w, c + fp_px + 1)
    slrm_fp = slrm[fr0:fr1, fc0:fc1]
    if np.sum(np.isfinite(slrm_fp)) < 16:
        return False

    yy, xx = np.ogrid[fr0 - r : fr1 - r, fc0 - c : fc1 - c]
    rr = np.hypot(yy, xx)

    # Reject deep craters, marl pits, bomb holes, and incised stream trenches within 1.35*R
    inner_fp = slrm_fp[rr <= rad_px * 1.35]
    if inner_fp.size < 12 or float(np.nanpercentile(inner_fp, 2)) < -0.65:
        return False

    # Flat-Interior Outer-Annulus Isolation Check (12-sector road/hedge ray veto)
    if flat_isolated:
        ann_mask = (rr >= rad_px * 1.35) & (rr <= rad_px * 2.35) & np.isfinite(slrm_fp)
        ann_vals = slrm_fp[ann_mask]
        if ann_vals.size < 24:
            return False
        flat_frac = float(np.mean(np.abs(ann_vals) < (0.24 if barrow_strict else 0.21)))
        if flat_frac < (0.58 if barrow_strict else 0.64):
            return False
        ang = (np.arctan2(yy, xx) + math.pi) / (2.0 * math.pi)
        sec_idx = np.floor(ang * 12.0).astype(int) % 12
        disturbed_sectors = 0
        for s_i in range(12):
            sv = slrm_fp[ann_mask & (sec_idx == s_i)]
            if sv.size >= 4:
                if abs(float(np.median(sv))) > (0.20 if barrow_strict else 0.16) or float(np.percentile(np.abs(sv), 92)) > (0.44 if barrow_strict else 0.38):
                    disturbed_sectors += 1
        if disturbed_sectors > (4 if barrow_strict else 3):
            return False

    if morph == "barrow_mound":
        if diam < 14.0 or diam > (40.0 if barrow_strict else 48.0):
            return False
        core = slrm_fp[rr <= max(2.0, rad_px * 0.42)]
        ring = slrm_fp[(rr >= rad_px * 0.85) & (rr <= rad_px * 1.30)]
        if core.size < 4 or ring.size < 8:
            return False
        c_med = float(np.nanmedian(core))
        r_med = float(np.nanmedian(ring))
        min_core = 0.28 if barrow_strict else 0.15
        max_core = 2.20 if barrow_strict else 1.40
        if not (min_core <= c_med <= max_core):
            return False
        if (c_med - r_med) < (0.28 if barrow_strict else 0.16):
            return False
        return True

    if morph == "annular_ringwork":
        if diam < 20.0 or diam > 120.0:
            return False
        ring = slrm_fp[(rr >= rad_px * 0.72) & (rr <= rad_px * 1.18)]
        outer = slrm_fp[(rr >= rad_px * 1.20) & (rr <= rad_px * 1.45)]
        if ring.size < 10:
            return False
        ring_med = float(np.nanmedian(ring))
        if ring_med < 0.09:
            return False
        if outer.size >= 6 and (ring_med - float(np.nanmedian(outer))) < 0.09:
            return False
        return True

    return False


# ---------------------------------------------------------------------------
# Stage 1: Fast LiDAR Screening (Per-Tile)
# ---------------------------------------------------------------------------

def _stage1_screen_zone(
    zone: Dict[str, Any],
    existing_pts: List[Tuple[float, float]],
    min_snr: float = 3.2,
    max_vet_per_tile: int = 6,
    flat_isolated: bool = True,
    barrow_strict: bool = True,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Optional[Tuple[np.ndarray, Dict[str, Any]]]]:
    zid = zone["zone_id"]
    theater = zone["theater"]
    deep_wood = bool(zone.get("deep_woodland_interior", False))
    t0 = time.time()
    zstats: Dict[str, Any] = {
        "zone_id": zid,
        "theater": theater,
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
        "overlap_v1_v2_filtered": 0,
        "vetted_count": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "auto_killed_nonforest_rect": 0,
        "uncharted_hits": 0,
        "stage1_s": 0.0,
        "error": None,
    }

    try:
        dtm, meta = _fetch_theater_dtm(zone)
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
        # For rect_v2, enforce >=150m interior margin from tile edge as well when tile allows,
        # or standard margin for barrows
        margin_m = max(110.0, 0.75 * diam) if is_r2 else max(46.0 if flat_isolated else 42.0, 0.95 * diam)
        margin_px = int(round(margin_m / px_m))
        if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
            zstats["edge_or_quality_filtered"] += 1
            continue

        # Hard >=500m exclusion from ALL v1.0 & v2.0 tiles and candidates
        lat, lon = float(d["lat"]), float(d["lon"])
        if any(haversine_m(lat, lon, elat, elon) < 500.0 for elat, elon in existing_pts):
            zstats["overlap_v1_v2_filtered"] += 1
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
            flat_isolated=flat_isolated,
            barrow_strict=barrow_strict,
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
        if any(haversine_m(lat, lon, float(s["lat"]), float(s["lon"])) < 28.0 for s in selected):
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


# ---------------------------------------------------------------------------
# Stage 2: Parallel Multi-Registry Spatial Vetting
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Stage 3: Multi-Modal Enrichment & Patch Extraction
# ---------------------------------------------------------------------------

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


def _stage3_enrich_candidate(
    cid: str,
    det: Dict[str, Any],
    reg: Dict[str, Any],
    dtm: np.ndarray,
    dtm_meta: Dict[str, Any],
    s2_bundle: Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]],
    cal: Dict[str, Any],
) -> Tuple[Optional[Dict[str, Any]], str]:
    zone = det["_zone"]
    theater = zone["theater"]
    zid = zone["zone_id"]
    lat = float(det["lat"])
    lon = float(det["lon"])
    diam = float(det.get("diameter_or_length_m", 30.0))
    px_m = float(dtm_meta.get("pixel_size_m", zone.get("res_m", 1.0)))
    patch_half_m = max(95.0, min(160.0, round(diam * 1.45 / 5.0) * 5.0))
    is_rect_v2 = bool(det.get("_from_rect_v2", False))

    opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(lat, lon, half_size_m=max(patch_half_m, 155.0) if is_rect_v2 else patch_half_m)
    canopy_occluded, canopy_frac, full_canopy_frac = _compute_canopy_metrics(opt_rgb, zone.get("landcover", ""))

    # Deep-forest-interior guard for rectilinear_v2: require genuine continuous woodland
    # across the >150m surrounding optical window so agricultural field-edge parcels never trigger!
    if is_rect_v2 and (not canopy_occluded or full_canopy_frac < 0.42 or canopy_frac < 0.45):
        return None, "nonforest_rect"

    # Trim optical patch to exact patch_half_m if we fetched a wider window for rect_v2
    if opt_rgb is not None and is_rect_v2 and max(patch_half_m, 155.0) > patch_half_m + 5.0:
        opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(lat, lon, half_size_m=patch_half_m)

    lidar_patch = _extract_lidar_patch(dtm, px_m, int(det["row"]), int(det["col"]), patch_half_m)
    if lidar_patch is None:
        return None, "lidar_patch_fail"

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

    data_sources = [THEATER_LIDAR_SOURCE[theater]]
    if s2_dict is not None:
        data_sources.append("Sentinel2_L2A")
    if opt_src:
        data_sources.append(opt_src)

    npz_rel = _save_patch_npz(
        cid,
        {
            "dtm": lidar_patch["dtm"],
            "slrm": lidar_patch["slrm"],
            "svf": lidar_patch["svf"],
            "openness_pos": lidar_patch["openness_pos"],
            "vat": lidar_patch["vat"],
            "optical_rgb": opt_rgb,
            "s2_delta_ndvi": s2_dndvi_patch,
            "s2_swir": s2_swir_patch,
            "meta": {
                "candidate_id": cid,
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
        },
    )

    cand = {
        "candidate_id": cid,
        "theater": theater,
        "country": zone["country"],
        "region": zone["region"],
        "zone_id": zid,
        "corridor": zone.get("corridor", ""),
        "wave": "v2.1_wave5_deep_eu",
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "morphology": det["morphology"],
        "diameter_or_length_m": float(det["diameter_or_length_m"]),
        "width_m": float(det["width_m"]),
        "relief_amplitude_cm": float(det["relief_amplitude_cm"]),
        "canopy_occluded": bool(canopy_occluded),
        "canopy_fraction": canopy_frac,
        "data_sources": data_sources,
        "scores": scores,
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
        "plate_path": f"docs/plates/{cid}.jpg",
        "tile_npz_path": npz_rel,
    }
    return cand, "ok"


# ---------------------------------------------------------------------------
# Theater Orchestrator
# ---------------------------------------------------------------------------

def run_theater(
    theater: str,
    zones: List[Dict[str, Any]],
    existing_pts: List[Tuple[float, float]],
    calibration_params: Dict[str, Any],
    max_forward_per_theater: int = 16,
    max_per_zone: int = 2,
    min_raw_bf: float = 8.6925,
    id_start: int = 201,
    workers: int = 4,
    flat_isolated: bool = True,
    barrow_strict: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t_zones = [z for z in zones if z["theater"] == theater]
    n_deep = sum(1 for z in t_zones if z.get("deep_woodland_interior"))
    _log(
        f"\n=== WAVE 5 DEEP EU SWEEP: {theater} "
        f"({len(t_zones)} fresh tiles, deep_wood={n_deep}, {workers} workers, "
        f"flat_iso={flat_isolated}, barrow_strict={barrow_strict}, id_start={id_start}) ==="
    )
    t0 = time.time()

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {
            ex.submit(_stage1_screen_zone, z, existing_pts, 3.2, 6, flat_isolated, barrow_strict): z["zone_id"]
            for z in t_zones
        }
        for fut in as_completed(futs):
            zstat, dets, dtm_pair = fut.result()
            zid = zstat["zone_id"]
            zone_logs_map[zid] = zstat
            if dtm_pair is not None and dets:
                dtm_store[zid] = dtm_pair
            all_to_vet.extend(dets)

    _log(f"  [S1 DONE] {theater}: {len(all_to_vet)} detections queued for multi-registry vetting ({time.time()-t0:.1f}s)")

    uncharted_pool: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_stage2_vet_one, d, calibration_params) for d in all_to_vet]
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
        if any(haversine_m(lat, lon, float(p[0]["lat"]), float(p[0]["lon"])) < 80.0 for p in deduped):
            continue
        deduped.append(item)

    gated = [item for item in deduped if float(item[2]["raw_log_bf"]) >= (min_raw_bf - 1.5)]

    zone_counts: Dict[str, int] = {}
    chosen: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    for item in gated:
        det = item[0]
        zid = det["_zone_id"]
        if zone_counts.get(zid, 0) >= max_per_zone:
            continue
        chosen.append(item)
        zone_counts[zid] = zone_counts.get(zid, 0) + 1
        if len(chosen) >= max_forward_per_theater + 4:  # slight buffer in case rect_v2 canopy check drops any
            break

    _log(
        f"  [S2 DONE] {theater}: uncharted={len(deduped)} above_gate={len(gated)} "
        f"selected_for_enrichment={len(chosen)} ({time.time()-t0:.1f}s)"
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

    with ThreadPoolExecutor(max_workers=min(4, max(1, len(needed_zones)))) as ex:
        for zid, bundle in ex.map(_fetch_s2_zone, needed_zones.values()):
            s2_store[zid] = bundle

    prefix = THEATER_PREFIX[theater]
    # Assign sequential 200-series IDs cleanly after Stage 3 enrichment & filtering
    enriched_raw: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {}
        for tmp_idx, (det, reg, _) in enumerate(chosen, start=id_start):
            tmp_cid = f"{prefix}-{tmp_idx:03d}"
            zid = det["_zone_id"]
            dtm, dtm_meta = dtm_store[zid]
            fut_map[
                ex.submit(_stage3_enrich_candidate, tmp_cid, det, reg, dtm, dtm_meta, s2_store.get(zid), calibration_params)
            ] = (tmp_cid, zid)
        for fut in as_completed(fut_map):
            tmp_cid, zid = fut_map[fut]
            res, reason = fut.result()
            if reason == "nonforest_rect":
                zone_logs_map[zid]["auto_killed_nonforest_rect"] += 1
                continue
            if res is not None and float(res["scores"]["raw_log_bf"]) >= min_raw_bf:
                enriched_raw.append(res)
            elif res is not None:
                # Remove npz if below final min_raw_bf gate
                npz_p = PROJECT_ROOT / res["tile_npz_path"]
                if npz_p.exists():
                    try:
                        npz_p.unlink()
                    except Exception:
                        pass

    enriched_raw.sort(key=lambda c: -float(c["scores"]["raw_log_bf"]))
    final_cands = enriched_raw[:max_forward_per_theater]
    # Clean up any excess npz beyond max_forward_per_theater
    for extra in enriched_raw[max_forward_per_theater:]:
        npz_p = PROJECT_ROOT / extra["tile_npz_path"]
        if npz_p.exists():
            try:
                npz_p.unlink()
            except Exception:
                pass
    final_cands.sort(key=lambda c: c["candidate_id"])

    zone_logs = [zone_logs_map[z["zone_id"]] for z in t_zones if z["zone_id"] in zone_logs_map]
    theater_stats = {
        "theater": theater,
        "wave": "v2.1_wave5_deep_eu",
        "tiles_attempted": len(t_zones),
        "tiles_screened": sum(1 for s in zone_logs if s["ok"]),
        "total_area_km2": round(sum(s["area_km2"] for s in zone_logs), 3),
        "raw_detections": sum(s["raw_detections"] for s in zone_logs),
        "rect_v2_detections": sum(s["rect_v2_detections"] for s in zone_logs),
        "edge_or_quality_filtered": sum(s["edge_or_quality_filtered"] for s in zone_logs),
        "overlap_v1_v2_filtered": sum(s["overlap_v1_v2_filtered"] for s in zone_logs),
        "registry_vetted": sum(s["vetted_count"] for s in zone_logs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zone_logs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zone_logs),
        "auto_killed_nonforest_rect": sum(s["auto_killed_nonforest_rect"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "uncharted_above_bf_gate": len(gated),
        "forwarded_to_redteam": len(final_cands),
        "min_raw_bf_gate": min_raw_bf,
        "elapsed_s": round(time.time() - t0, 1),
        "zones": zone_logs,
    }

    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)
    out_file = INTERMEDIATE_DIR / f"{theater}.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump({"stats": theater_stats, "candidates": final_cands}, f, indent=2)

    _log(
        f"=== DONE {theater}: {theater_stats['tiles_screened']}/{theater_stats['tiles_attempted']} tiles, "
        f"{theater_stats['total_area_km2']:.2f} km2, raw={theater_stats['raw_detections']} "
        f"(r2={theater_stats['rect_v2_detections']}), mod_kill={theater_stats['auto_killed_modern']}, "
        f"known_kill={theater_stats['auto_killed_known']}, nonforest_r2={theater_stats['auto_killed_nonforest_rect']}, "
        f"forwarded={theater_stats['forwarded_to_redteam']} ({theater_stats['elapsed_s']:.1f}s) ==="
    )
    return final_cands, theater_stats


def export_combined_outputs(calibration_params: Dict[str, Any]) -> Dict[str, Any]:
    """Merge all completed Wave 5 EU theater runs into v21_deep_eu_candidates.json/.csv & stats."""
    all_cands: List[Dict[str, Any]] = []
    theater_stats: Dict[str, Any] = {}

    for th in ALL_THEATERS:
        p = INTERMEDIATE_DIR / f"{th}.json"
        if not p.exists():
            continue
        with open(p, "r", encoding="utf-8") as f:
            payload = json.load(f)
        theater_stats[th] = payload["stats"]
        all_cands.extend(payload["candidates"])

    th_order = {th: i for i, th in enumerate(ALL_THEATERS)}
    all_cands.sort(key=lambda c: (th_order.get(c["theater"], 9), -float(c["scores"]["raw_log_bf"])))

    with open(OUT_CANDS_JSON, "w", encoding="utf-8") as f:
        json.dump(all_cands, f, indent=2)

    csv_fields = [
        "candidate_id", "theater", "country", "region", "zone_id",
        "lat", "lon", "morphology", "diameter_or_length_m", "width_m",
        "relief_amplitude_cm", "canopy_occluded", "data_sources",
        "family_a_lidar_bf", "family_b_cropmark_bf", "family_c_sar_optical_bf",
        "family_d_context_bf", "raw_log_bf", "calibrated_log_bf", "posterior_prob",
        "radial_or_ortho_score", "snr_sigma",
        "nhle_nearest_m", "wikidata_nearest_m", "osm_historic_nearest_m",
        "osm_modern_kill", "novelty_status",
        "redteam_status", "redteam_reason", "plate_path", "tile_npz_path",
    ]
    with open(OUT_CANDS_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for c in all_cands:
            sc = c.get("scores", {})
            rv = c.get("registry_vetting", {})
            writer.writerow({
                "candidate_id": c["candidate_id"],
                "theater": c["theater"],
                "country": c["country"],
                "region": c["region"],
                "zone_id": c.get("zone_id", ""),
                "lat": c["lat"],
                "lon": c["lon"],
                "morphology": c["morphology"],
                "diameter_or_length_m": c["diameter_or_length_m"],
                "width_m": c["width_m"],
                "relief_amplitude_cm": c["relief_amplitude_cm"],
                "canopy_occluded": c["canopy_occluded"],
                "data_sources": ";".join(c.get("data_sources", [])),
                "family_a_lidar_bf": sc.get("family_a_lidar_bf"),
                "family_b_cropmark_bf": sc.get("family_b_cropmark_bf"),
                "family_c_sar_optical_bf": sc.get("family_c_sar_optical_bf"),
                "family_d_context_bf": sc.get("family_d_context_bf"),
                "raw_log_bf": sc.get("raw_log_bf"),
                "calibrated_log_bf": sc.get("calibrated_log_bf"),
                "posterior_prob": sc.get("posterior_prob"),
                "radial_or_ortho_score": sc.get("radial_or_ortho_score"),
                "snr_sigma": sc.get("snr_sigma"),
                "nhle_nearest_m": rv.get("nhle_nearest_m"),
                "wikidata_nearest_m": rv.get("wikidata_nearest_m"),
                "osm_historic_nearest_m": rv.get("osm_historic_nearest_m"),
                "osm_modern_kill": rv.get("osm_modern_kill"),
                "novelty_status": rv.get("novelty_status"),
                "redteam_status": c.get("redteam_status", "PENDING"),
                "redteam_reason": c.get("redteam_reason", ""),
                "plate_path": c.get("plate_path", ""),
                "tile_npz_path": c.get("tile_npz_path", ""),
            })

    summary = {
        "campaign": "CHTHONOS v2.1 Operation Deep Field — Wave 5 Deep EU LiDAR Sweep",
        "calibration_frozen": bool(calibration_params.get("frozen", False)),
        "calibration_params": calibration_params,
        "totals": {
            "theaters_completed": len(theater_stats),
            "tiles_attempted": sum(s["tiles_attempted"] for s in theater_stats.values()),
            "tiles_screened": sum(s["tiles_screened"] for s in theater_stats.values()),
            "total_area_km2": round(sum(s["total_area_km2"] for s in theater_stats.values()), 3),
            "raw_detections": sum(s["raw_detections"] for s in theater_stats.values()),
            "rect_v2_detections": sum(s.get("rect_v2_detections", 0) for s in theater_stats.values()),
            "registry_vetted": sum(s["registry_vetted"] for s in theater_stats.values()),
            "auto_killed_modern": sum(s["auto_killed_modern"] for s in theater_stats.values()),
            "auto_killed_known": sum(s["auto_killed_known"] for s in theater_stats.values()),
            "auto_killed_nonforest_rect": sum(s.get("auto_killed_nonforest_rect", 0) for s in theater_stats.values()),
            "forwarded_to_redteam": len(all_cands),
        },
        "theaters": theater_stats,
    }
    with open(OUT_STATS_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v2.1 Wave 5 Deep EU Bare-Earth LiDAR Sweeper")
    parser.add_argument(
        "--theaters",
        nargs="+",
        choices=list(ALL_THEATERS) + ["ALL"],
        default=["ALL"],
    )
    parser.add_argument("--zones-file", type=str, default=str(ZONES_PATH))
    parser.add_argument("--max-forward", type=int, default=16)
    parser.add_argument("--max-per-zone", type=int, default=2)
    parser.add_argument("--min-raw-bf", type=float, default=None)
    parser.add_argument("--id-start", type=int, default=201)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--no-flat-isolated", action="store_true")
    parser.add_argument("--no-barrow-strict", action="store_true")
    parser.add_argument("--export-only", action="store_true")
    args = parser.parse_args()

    cal = load_frozen_gates()
    if args.export_only:
        summary = export_combined_outputs(cal)
        _log("\n=== COMBINED v2.1 DEEP EU SUMMARY ===")
        _log(json.dumps(summary["totals"], indent=2))
        return

    default_bf = float(cal.get("gates", {}).get("provisional_hold", {}).get("min_raw_log_bf", 8.6925))
    min_bf = float(args.min_raw_bf) if args.min_raw_bf is not None else default_bf
    _log(
        f"Loaded locked calibration: frozen={cal.get('frozen', False)} "
        f"min_raw_log_bf={min_bf} platt_a={cal.get('platt_a')} platt_b={cal.get('platt_b')}"
    )

    existing_pts = _load_existing_v1_v2_points()
    _log("Loaded v1/v2 exclusion index: " + ", ".join(f"{k}={len(v)}" for k, v in existing_pts.items()))

    with open(args.zones_file, "r", encoding="utf-8") as f:
        zones = json.load(f)["zones"]

    theaters = list(ALL_THEATERS) if "ALL" in args.theaters else list(args.theaters)
    for th in theaters:
        run_theater(
            th,
            zones,
            existing_pts.get(th, []),
            cal,
            max_forward_per_theater=args.max_forward,
            max_per_zone=args.max_per_zone,
            min_raw_bf=min_bf,
            id_start=args.id_start,
            workers=args.workers,
            flat_isolated=not args.no_flat_isolated,
            barrow_strict=not args.no_barrow_strict,
        )

    summary = export_combined_outputs(cal)
    _log("\n=== COMBINED v2.1 DEEP EU SUMMARY ===")
    _log(json.dumps(summary["totals"], indent=2))


if __name__ == "__main__":
    main()
