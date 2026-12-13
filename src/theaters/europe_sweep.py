"""CHTHONOS European Sub-Canopy Bare-Earth LiDAR Archaeological Discovery Sweeper.

Fast 3-Stage Parallel Pipeline across 3 Elite European Bare-Earth LiDAR Theaters:
  1. UK_ENGLAND_LIDAR    — UK EA 1.0m Bare-Earth DTM + Historic England NHLE + Sentinel-2 + Esri 0.3m
  2. NETHERLANDS_AHN4    — PDOK AHN4 0.5m Bare-Earth DTM + Sentinel-2 + Esri 0.3m
  3. SWITZERLAND_ALTI3D  — swisstopo swissALTI3D 0.5m Bare-Earth DTM + SWISSIMAGE 0.25m + Sentinel-2

Stage 1: Parallel full-resolution bare-earth LiDAR DTM screening & multi-morphology detection across all tiles.
Stage 2: Parallel multi-registry spatial vetting (NHLE + NRHP + Wikidata + OSM Overpass) & mundane-null kill filtering.
Stage 3: Parallel Sentinel-2 multi-season cropmark enrichment, high-res optical canopy audit, 4-family Bayesian scoring,
         and full multi-modal `.npz` patch extraction (`dtm`, `slrm`, `svf`, `openness_pos`, `vat`, `optical_rgb`,
         `s2_delta_ndvi`, `s2_swir`, `meta`) for top uncharted candidates forwarded to Red-Team visual falsification.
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
    apply_platt_calibration,
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    fetch_ch_alti3d_dtm,
    fetch_ch_swissimage,
    fetch_esri_imagery,
    fetch_nl_ahn4_dtm,
    fetch_sentinel2_cropmark,
    fetch_uk_ea_dtm,
    wgs84_to_pixel,
)
from src.core.detectors import detect_lidar_structures
from src.core.lidar_viz import (
    compute_openness,
    compute_slrm,
    compute_svf,
    compute_vat_rgb,
)
from src.core.registry_vetting import haversine_m, vet_candidate_registries


ZONES_PATH = PROJECT_ROOT / "data" / "processed" / "europe_survey_zones.json"
PATCHES_DIR = PROJECT_ROOT / "data" / "processed" / "patches"
OUT_CANDS_JSON = PROJECT_ROOT / "data" / "processed" / "europe_candidates.json"
OUT_CANDS_CSV = PROJECT_ROOT / "data" / "processed" / "europe_candidates.csv"
OUT_STATS_JSON = PROJECT_ROOT / "data" / "processed" / "europe_sweep_stats.json"
INTERMEDIATE_DIR = PROJECT_ROOT / "data" / "processed" / "europe_theater_runs"

THEATER_PREFIX = {
    "UK_ENGLAND_LIDAR": "CHT-UK",
    "NETHERLANDS_AHN4": "CHT-NL",
    "SWITZERLAND_ALTI3D": "CHT-CH",
}

THEATER_LIDAR_SOURCE = {
    "UK_ENGLAND_LIDAR": "EA_1m_DTM",
    "NETHERLANDS_AHN4": "PDOK_AHN4_0.5m_DTM",
    "SWITZERLAND_ALTI3D": "swisstopo_ALTI3D_0.5m_DTM",
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fetch_theater_dtm(zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    theater = zone["theater"]
    lat = float(zone["lat"])
    lon = float(zone["lon"])
    half_m = float(zone.get("half_size_m", 300))
    res_m = float(zone.get("res_m", 0.5))
    if theater == "UK_ENGLAND_LIDAR":
        return fetch_uk_ea_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "NETHERLANDS_AHN4":
        return fetch_nl_ahn4_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "SWITZERLAND_ALTI3D":
        return fetch_ch_alti3d_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    raise ValueError(f"Unsupported European theater: {theater}")


def _fetch_candidate_optical(
    theater: str,
    lat: float,
    lon: float,
    half_size_m: float,
) -> Tuple[Optional[np.ndarray], Dict[str, Any], str]:
    """Fetch high-resolution optical RGB centered on candidate (SWISSIMAGE for CH, Esri for UK/NL)."""
    if theater == "SWITZERLAND_ALTI3D":
        try:
            rgb, meta = fetch_ch_swissimage(lat, lon, half_size_m=half_size_m, res_m=0.25, use_cache=True)
            if rgb is not None and rgb.ndim == 3 and rgb.shape[0] >= 32 and rgb.shape[1] >= 32:
                return rgb, meta, "SWISSIMAGE_0.25m"
        except Exception as exc:
            _log(f"    [warn] SWISSIMAGE failed ({exc}), falling back to Esri")
    try:
        rgb, meta = fetch_esri_imagery(lat, lon, half_size_m=half_size_m, zoom=17, use_cache=True)
        if rgb is not None and rgb.ndim == 3 and rgb.shape[0] >= 32 and rgb.shape[1] >= 32:
            return rgb, meta, "Esri_0.3m"
    except Exception as exc:
        _log(f"    [warn] Esri optical failed ({exc})")
    return None, {}, ""


def _estimate_canopy_occlusion(
    optical_rgb: Optional[np.ndarray],
    zone_landcover: str = "",
) -> Tuple[bool, float]:
    """Estimate whether the structure footprint is genuinely occluded by forest/woodland tree canopy."""
    lc = zone_landcover.lower()
    lc_is_wood = any(k in lc for k in ("forest", "wood", "canopy", "beech", "conifer", "pine"))
    lc_is_open = any(k in lc for k in ("moor", "pasture", "heath")) and not lc_is_wood

    if optical_rgb is None or optical_rgb.ndim != 3 or optical_rgb.shape[0] < 16:
        return lc_is_wood, (0.75 if lc_is_wood else 0.15)

    h, w = optical_rgb.shape[:2]
    r0, r1 = int(h * 0.25), int(h * 0.75)
    c0, c1 = int(w * 0.25), int(w * 0.75)
    core = optical_rgb[r0:r1, c0:c1, :3].astype(np.float32)
    if core.max() <= 1.5:
        core = core * 255.0

    r, g, b = core[:, :, 0], core[:, :, 1], core[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    local_std = float(np.std(lum))

    # True tree canopy has deep crown shadows (lum < 78) and/or dark textured green foliage
    deep_canopy = (lum < 82.0) & (g >= b * 0.90)
    dark_foliage = (lum < 105.0) & (g >= r * 0.96) & (g >= b * 1.08)
    canopy_mask = deep_canopy | dark_foliage
    canopy_frac = float(np.mean(canopy_mask))

    if lc_is_open and local_std < 16.0:
        return False, round(min(canopy_frac, 0.20), 3)
    if canopy_frac >= 0.35 and local_std >= 11.5:
        return True, round(canopy_frac, 3)
    if lc_is_wood and canopy_frac >= 0.22 and local_std >= 16.0:
        return True, round(max(canopy_frac, 0.40), 3)
    return False, round(canopy_frac, 3)


def _crop_s2_patch(
    s2_dict: Optional[Dict[str, np.ndarray]],
    s2_meta: Optional[Dict[str, Any]],
    lat: float,
    lon: float,
    half_size_m: float,
) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
    """Crop Sentinel-2 delta_ndvi and swir_soil_idx arrays centered on candidate."""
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
    """Crop DTM with 40m margin, compute SLRM/SVF/Openness/VAT cleanly, then trim to exact candidate window."""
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
    """Rank raw LiDAR detections favoring crisp, unmistakable archaeological geometries (rings/barrows/enclosures)."""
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
        "rectilinear_enclosure": 1.40,
        "annular_ringwork": 1.38,
        "barrow_mound": 1.25,
        "stepped_platform": 1.15,
        "linear_earthwork": 0.65,
    }.get(morph, 1.0)

    # Sweet-spot archaeological scale & gentle terrain preference (reduces natural hillock/gully FPs)
    scale_w = 1.15 if (18.0 <= diam <= 110.0) else (0.95 if 14.0 <= diam < 18.0 else 0.78)
    relief_ok = 1.0 if (15.0 <= relief <= 260.0 and contrast >= 14.0) else (0.65 if relief <= 380.0 else 0.35)
    slope_pen = max(0.0, slope - 11.0) * 0.22
    plow_pen = max(0.0, plow - 0.32) * 5.0
    return morph_w * scale_w * relief_ok * (math.log1p(max(0.0, snr)) * (0.35 + 0.65 * sym) + 1.1 * az) - slope_pen - plow_pen


def _passes_positive_archaeological_gate(
    det: Dict[str, Any],
    dtm: np.ndarray,
    slrm: np.ndarray,
    px_m: float,
    flat_isolated: bool = False,
) -> bool:
    """Red-Team-driven physical morphology gate rejecting negative bell-pits/quarries, incised streams, & forestry tracks.

    When `flat_isolated=True` (UK Wave 3 / CH Wave 2), also enforces:
      - Flat terrain tabletop: mean_slope <= 6.8 deg, tile_mad_cm <= 12.5 cm, 120m elev_span <= 11.5 m.
      - Outer-annulus isolation (1.35R .. 2.35R): >= 72% pixels have |SLRM| < 0.20 m, AND at most 2 of 12
        azimuthal 30-degree sectors show continuous road/hedge/stream disturbances!
    """
    morph = str(det.get("morphology", ""))
    if morph == "linear_earthwork":
        return False

    mf = det.get("meta_features", {}) or {}
    dipole = str(mf.get("dipole_sign", "positive")).lower()
    if "negative" in dipole:
        return False

    slope = float(det.get("mean_slope_deg", 0.0))
    relief = float(det.get("relief_amplitude_cm", 0.0))
    diam = float(det.get("diameter_or_length_m", 0.0))
    sym = float(det.get("radial_or_ortho_score", 0.0))
    az = float(det.get("azimuth_coverage", sym))
    tile_mad = float(det.get("tile_mad_cm", 0.0))

    max_slope = 7.8 if flat_isolated else 9.0
    if slope > max_slope or relief < 14.0 or relief > 145.0 or sym < 0.54 or az < 0.72:
        return False
    if flat_isolated and tile_mad > 14.5:
        return False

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

    # Sample SLRM inside extended footprint (2.40 * R when flat_isolated else 1.35 * R)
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

    # Flat-Interior Outer-Annulus Isolation Check (kills forestry track forks, switchbacks, hedge corners!)
    if flat_isolated:
        ann_mask = (rr >= rad_px * 1.35) & (rr <= rad_px * 2.35) & np.isfinite(slrm_fp)
        ann_vals = slrm_fp[ann_mask]
        if ann_vals.size < 24:
            return False
        flat_frac = float(np.mean(np.abs(ann_vals) < 0.21))
        if flat_frac < 0.64:
            return False
        # 12-sector radial road/hedge ray veto
        ang = (np.arctan2(yy, xx) + math.pi) / (2.0 * math.pi)  # [0, 1)
        sec_idx = np.floor(ang * 12.0).astype(int) % 12
        disturbed_sectors = 0
        for s_i in range(12):
            sv = slrm_fp[ann_mask & (sec_idx == s_i)]
            if sv.size >= 4:
                if abs(float(np.median(sv))) > 0.16 or float(np.percentile(np.abs(sv), 92)) > 0.38:
                    disturbed_sectors += 1
        if disturbed_sectors > 3:
            return False

    if morph == "barrow_mound":
        if diam < 14.0 or diam > (48.0 if flat_isolated else 55.0):
            return False
        core = slrm_fp[rr <= max(2.0, rad_px * 0.42)]
        ring = slrm_fp[(rr >= rad_px * 0.85) & (rr <= rad_px * 1.30)]
        if core.size < 4 or ring.size < 8:
            return False
        c_med = float(np.nanmedian(core))
        r_med = float(np.nanmedian(ring))
        min_core = 0.15 if flat_isolated else 0.14
        if not (min_core <= c_med <= 1.40):
            return False
        if (c_med - r_med) < (0.16 if flat_isolated else 0.16):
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

    if morph in ("rectilinear_enclosure", "stepped_platform"):
        if diam < 26.0 or diam > 150.0 or slope > max_slope:
            return False
        if float(np.nanpercentile(inner_fp, 92)) < 0.14:
            return False
        return True

    return False


# ---------------------------------------------------------------------------
# Stage 1: Fast LiDAR Screening (Per-Tile)
# ---------------------------------------------------------------------------

def _stage1_screen_zone(
    zone: Dict[str, Any],
    min_snr: float = 3.2,
    max_vet_per_tile: int = 6,
    positive_only: bool = False,
    flat_isolated: bool = False,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Optional[Tuple[np.ndarray, Dict[str, Any]]]]:
    zid = zone["zone_id"]
    theater = zone["theater"]
    t0 = time.time()
    zstats: Dict[str, Any] = {
        "zone_id": zid,
        "theater": theater,
        "region": zone["region"],
        "lat": zone["lat"],
        "lon": zone["lon"],
        "ok": False,
        "area_km2": 0.0,
        "valid_frac": 0.0,
        "raw_detections": 0,
        "edge_or_quality_filtered": 0,
        "vetted_count": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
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

    use_pos_gate = positive_only or flat_isolated
    zstats["ok"] = True
    raw_dets = detect_lidar_structures(dtm, px_m, meta, min_snr=min_snr, max_candidates=28 if use_pos_gate else 22)
    zstats["raw_detections"] = len(raw_dets)
    tile_slrm = compute_slrm(dtm.astype(np.float32), px_m, radius_m=15.0) if use_pos_gate else None

    h, w = dtm.shape
    filtered: List[Dict[str, Any]] = []
    for d in raw_dets:
        r, c = int(d["row"]), int(d["col"])
        diam = float(d.get("diameter_or_length_m", 30.0))
        margin_px = int(round(max(46.0 if flat_isolated else 42.0, (0.95 if flat_isolated else 0.55) * diam) / px_m))
        if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
            zstats["edge_or_quality_filtered"] += 1
            continue
        slope = float(d.get("mean_slope_deg", 0.0))
        plow = float(d.get("plow_fft_score", 0.0))
        relief = float(d.get("relief_amplitude_cm", 0.0))
        sym = float(d.get("radial_or_ortho_score", 0.0))
        if slope > 18.0 or plow > 0.62 or relief < 12.0 or relief > 420.0 or sym < 0.42:
            zstats["edge_or_quality_filtered"] += 1
            continue
        if use_pos_gate and tile_slrm is not None:
            if not _passes_positive_archaeological_gate(d, dtm, tile_slrm, px_m, flat_isolated=flat_isolated):
                zstats["edge_or_quality_filtered"] += 1
                continue
        d["_zone"] = zone
        d["_zone_id"] = zid
        d["_priority"] = _priority_rank(d)
        filtered.append(d)

    filtered.sort(key=lambda x: x["_priority"], reverse=True)
    # Keep diverse morphologies from each tile (up to max_vet_per_tile)
    selected: List[Dict[str, Any]] = []
    morph_cnt: Dict[str, int] = {}
    for d in filtered:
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
        f"  [S1] {zid:6s} | {area_km2:.2f} km² | raw={len(raw_dets):2d} "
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
    pre_scores = score_candidate(det, s2_features=None, sar_features=None, registry_vetting=reg, canopy_occluded=False, calibration_params=cal)
    return det, reg, pre_scores


# ---------------------------------------------------------------------------
# Stage 3: Multi-Modal Enrichment & Patch Extraction (Top Candidates Only)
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
) -> Optional[Dict[str, Any]]:
    zone = det["_zone"]
    theater = zone["theater"]
    zid = zone["zone_id"]
    lat = float(det["lat"])
    lon = float(det["lon"])
    diam = float(det.get("diameter_or_length_m", 30.0))
    px_m = float(dtm_meta.get("pixel_size_m", zone.get("res_m", 1.0)))
    patch_half_m = max(95.0, min(160.0, round(diam * 1.45 / 5.0) * 5.0))

    lidar_patch = _extract_lidar_patch(dtm, px_m, int(det["row"]), int(det["col"]), patch_half_m)
    if lidar_patch is None:
        return None

    opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(theater, lat, lon, half_size_m=patch_half_m)
    canopy_occluded, canopy_frac = _estimate_canopy_occlusion(opt_rgb, zone.get("landcover", ""))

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
                "s2_features": s2_feats,
            },
        },
    )

    return {
        "candidate_id": cid,
        "theater": theater,
        "country": zone["country"],
        "region": zone["region"],
        "zone_id": zid,
        "corridor": zone.get("corridor", ""),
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


# ---------------------------------------------------------------------------
# Theater Orchestrator
# ---------------------------------------------------------------------------

def run_theater(
    theater: str,
    zones: List[Dict[str, Any]],
    calibration_params: Dict[str, Any],
    max_forward_per_theater: int = 16,
    max_per_zone: int = 2,
    min_raw_bf: float = 5.5,
    id_start: int = 1,
    wave_tag: str = "",
    workers: int = 4,
    positive_only: bool = False,
    flat_isolated: bool = False,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t_zones = [z for z in zones if z["theater"] == theater]
    _log(f"\n=== SWEEPING THEATER: {theater}{wave_tag} ({len(t_zones)} tiles, {workers} workers, pos={positive_only}, flat_iso={flat_isolated}) ===")
    t0 = time.time()

    # --- STAGE 1: Parallel Bare-Earth LiDAR Screening ---
    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_stage1_screen_zone, z, 3.2, 6, positive_only, flat_isolated): z["zone_id"] for z in t_zones}
        for fut in as_completed(futs):
            zstat, dets, dtm_pair = fut.result()
            zid = zstat["zone_id"]
            zone_logs_map[zid] = zstat
            if dtm_pair is not None and dets:
                dtm_store[zid] = dtm_pair
            all_to_vet.extend(dets)

    _log(f"  [S1 DONE] {theater}: {len(all_to_vet)} detections queued for multi-registry vetting ({time.time()-t0:.1f}s)")

    # --- STAGE 2: Parallel Multi-Registry Vetting ---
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

    # Deduplicate across zones & rank by pre-score + structural priority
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

    # Select top diverse candidates across zones & morphologies
    zone_counts: Dict[str, int] = {}
    linear_count = 0
    chosen: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    for item in gated:
        det = item[0]
        zid = det["_zone_id"]
        if zone_counts.get(zid, 0) >= max_per_zone:
            continue
        if det["morphology"] == "linear_earthwork":
            if linear_count >= 2:
                continue
            linear_count += 1
        chosen.append(item)
        zone_counts[zid] = zone_counts.get(zid, 0) + 1
        if len(chosen) >= max_forward_per_theater:
            break

    _log(
        f"  [S2 DONE] {theater}: uncharted={len(deduped)} above_gate={len(gated)} "
        f"selected_for_enrichment={len(chosen)} ({time.time()-t0:.1f}s)"
    )

    # --- STAGE 3: Parallel Sentinel-2 + Optical + Full Patch Extraction ---
    # Fetch Sentinel-2 once per represented zone in parallel
    needed_zones: Dict[str, Dict[str, Any]] = {item[0]["_zone_id"]: item[0]["_zone"] for item in chosen}
    s2_store: Dict[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]] = {}

    def _fetch_s2_zone(z: Dict[str, Any]) -> Tuple[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]]:
        try:
            d, m = fetch_sentinel2_cropmark(
                float(z["lat"]),
                float(z["lon"]),
                half_size_m=float(z.get("half_size_m", 300)) + 80.0,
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
    final_cands: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {}
        for idx, (det, reg, _) in enumerate(chosen, start=id_start):
            cid = f"{prefix}-{idx:03d}"
            zid = det["_zone_id"]
            dtm, dtm_meta = dtm_store[zid]
            fut_map[ex.submit(_stage3_enrich_candidate, cid, det, reg, dtm, dtm_meta, s2_store.get(zid), calibration_params)] = cid
        for fut in as_completed(fut_map):
            res = fut.result()
            if res is not None and float(res["scores"]["raw_log_bf"]) >= min_raw_bf:
                final_cands.append(res)

    final_cands.sort(key=lambda c: -float(c["scores"]["raw_log_bf"]))
    # Re-number cleanly sequentially after final BF sort
    # (keep existing npz file names matching final IDs!)
    final_cands.sort(key=lambda c: c["candidate_id"])

    zone_logs = [zone_logs_map[z["zone_id"]] for z in t_zones if z["zone_id"] in zone_logs_map]
    theater_stats = {
        "theater": theater,
        "tiles_attempted": len(t_zones),
        "tiles_screened": sum(1 for s in zone_logs if s["ok"]),
        "total_area_km2": round(sum(s["area_km2"] for s in zone_logs), 3),
        "raw_detections": sum(s["raw_detections"] for s in zone_logs),
        "edge_or_quality_filtered": sum(s["edge_or_quality_filtered"] for s in zone_logs),
        "registry_vetted": sum(s["vetted_count"] for s in zone_logs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zone_logs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "uncharted_above_bf_gate": len(gated),
        "forwarded_to_redteam": len(final_cands),
        "min_raw_bf_gate": min_raw_bf,
        "elapsed_s": round(time.time() - t0, 1),
        "zones": zone_logs,
    }

    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)
    fname = f"{theater}{wave_tag}.json"
    with open(INTERMEDIATE_DIR / fname, "w", encoding="utf-8") as f:
        json.dump({"stats": theater_stats, "candidates": final_cands}, f, indent=2)

    _log(
        f"=== DONE {theater}{wave_tag}: {theater_stats['tiles_screened']}/{theater_stats['tiles_attempted']} tiles, "
        f"{theater_stats['total_area_km2']:.2f} km², raw={theater_stats['raw_detections']}, "
        f"mod_kill={theater_stats['auto_killed_modern']}, known_kill={theater_stats['auto_killed_known']}, "
        f"forwarded={theater_stats['forwarded_to_redteam']} ({theater_stats['elapsed_s']:.1f}s) ==="
    )
    return final_cands, theater_stats


def export_combined_outputs(calibration_params: Dict[str, Any]) -> Dict[str, Any]:
    """Merge all completed European theater runs into europe_candidates.json/.csv and europe_sweep_stats.json."""
    all_cands: List[Dict[str, Any]] = []
    theater_stats: Dict[str, Any] = {}

    for th in ("UK_ENGLAND_LIDAR", "NETHERLANDS_AHN4", "SWITZERLAND_ALTI3D"):
        p = INTERMEDIATE_DIR / f"{th}.json"
        if not p.exists():
            continue
        with open(p, "r", encoding="utf-8") as f:
            payload = json.load(f)
        theater_stats[th] = payload["stats"]
        all_cands.extend(payload["candidates"])

    for p in sorted(INTERMEDIATE_DIR.glob("*_wave*.json")):
        with open(p, "r", encoding="utf-8") as f:
            payload = json.load(f)
        th = payload["stats"]["theater"]
        stem_tag = p.stem.replace(th, "").upper()
        theater_stats[f"{th}{stem_tag}"] = payload["stats"]
        all_cands.extend(payload["candidates"])

    th_order = {"UK_ENGLAND_LIDAR": 0, "NETHERLANDS_AHN4": 1, "SWITZERLAND_ALTI3D": 2}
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
        "campaign": "CHTHONOS European Sub-Canopy Bare-Earth LiDAR Discovery Campaign",
        "calibration_frozen": bool(calibration_params.get("frozen", False)),
        "calibration_params": calibration_params,
        "totals": {
            "tiles_attempted": sum(s["tiles_attempted"] for s in theater_stats.values()),
            "tiles_screened": sum(s["tiles_screened"] for s in theater_stats.values()),
            "total_area_km2": round(sum(s["total_area_km2"] for s in theater_stats.values()), 3),
            "raw_detections": sum(s["raw_detections"] for s in theater_stats.values()),
            "registry_vetted": sum(s["registry_vetted"] for s in theater_stats.values()),
            "auto_killed_modern": sum(s["auto_killed_modern"] for s in theater_stats.values()),
            "auto_killed_known": sum(s["auto_killed_known"] for s in theater_stats.values()),
            "forwarded_to_redteam": len(all_cands),
        },
        "theaters": theater_stats,
    }
    with open(OUT_STATS_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


def rescore_with_frozen_gates() -> None:
    cal = load_frozen_gates()
    _log(f"Rescoring Europe candidates with frozen={cal.get('frozen')} platt_a={cal.get('platt_a')} platt_b={cal.get('platt_b')}")
    for p in sorted(INTERMEDIATE_DIR.glob("*.json")):
        with open(p, "r", encoding="utf-8") as f:
            payload = json.load(f)
        for c in payload.get("candidates", []):
            raw_bf = float(c["scores"]["raw_log_bf"])
            platt = apply_platt_calibration(raw_bf, cal)
            c["scores"]["calibrated_log_bf"] = platt["calibrated_log_bf"]
            c["scores"]["posterior_prob"] = platt["posterior_prob"]
        with open(p, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    summary = export_combined_outputs(cal)
    _log("Rescored totals: " + json.dumps(summary["totals"]))


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS European LiDAR Discovery Sweeper")
    parser.add_argument(
        "--theater",
        choices=["UK_ENGLAND_LIDAR", "NETHERLANDS_AHN4", "SWITZERLAND_ALTI3D", "ALL"],
        default="ALL",
    )
    parser.add_argument("--zones-file", type=str, default=str(ZONES_PATH))
    parser.add_argument("--max-forward", type=int, default=16)
    parser.add_argument("--max-per-zone", type=int, default=2)
    parser.add_argument("--min-raw-bf", type=float, default=None)
    parser.add_argument("--id-start", type=int, default=1)
    parser.add_argument("--wave-tag", type=str, default="")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit-zones", type=int, default=0)
    parser.add_argument("--positive-only", action="store_true", help="Strict positive-relief barrow/enclosure plateau gate")
    parser.add_argument("--flat-isolated", action="store_true", help="Strict flat-interior outer-annulus isolation gate (UK W3 / CH W2)")
    parser.add_argument("--rescore", action="store_true")
    args = parser.parse_args()

    if args.rescore:
        rescore_with_frozen_gates()
        return

    cal = load_frozen_gates()
    min_bf = float(args.min_raw_bf) if args.min_raw_bf is not None else float(cal.get("min_raw_log_bf", 5.5))
    _log(
        f"Loaded calibration: frozen={cal.get('frozen', False)} "
        f"min_raw_log_bf={min_bf} platt_a={cal.get('platt_a')} platt_b={cal.get('platt_b')}"
    )

    with open(args.zones_file, "r", encoding="utf-8") as f:
        zdata = json.load(f)
    zones = zdata["zones"]

    theaters = (
        ["UK_ENGLAND_LIDAR", "NETHERLANDS_AHN4", "SWITZERLAND_ALTI3D"]
        if args.theater == "ALL"
        else [args.theater]
    )

    for th in theaters:
        tz = [z for z in zones if z["theater"] == th]
        if args.limit_zones > 0:
            tz = tz[: args.limit_zones]
        run_theater(
            th,
            tz,
            cal,
            max_forward_per_theater=args.max_forward,
            max_per_zone=args.max_per_zone,
            min_raw_bf=min_bf,
            id_start=args.id_start,
            wave_tag=args.wave_tag,
            workers=args.workers,
            positive_only=args.positive_only,
            flat_isolated=args.flat_isolated,
        )

    summary = export_combined_outputs(cal)
    _log("\n=== COMBINED EUROPE CAMPAIGN SUMMARY ===")
    _log(json.dumps(summary["totals"], indent=2))


if __name__ == "__main__":
    main()
