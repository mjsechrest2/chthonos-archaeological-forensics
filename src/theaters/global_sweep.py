"""CHTHONOS Global Multi-Modal Archaeological Discovery Sweep (Theaters 4, 5, 6).

Supports Wave 1 and Wave 2 (non-destructive append with Wave 2 strict Red-Team quality gates):
  - Theater 4 (`US_3DEP_LIDAR`): Planetary Computer USGS 3DEP Bare-Earth LiDAR DTM +
    Sentinel-2 L2A multi-season cropmarks + Esri Optical + NPS NRHP / Wikidata / OSM.
    Wave 2 enforces strict positive-relief / low-slope / smooth-terrace / water-exclusion /
    non-Mima-mound filters.
  - Theater 5 (`MENA_ARID`): Jordan Black Desert (Harrat al-Sham) & Northern Saudi
    (Harrat Khaybar / AlUla) — placeholder-safe Esri Optical + Sentinel-1 RTC SAR +
    COP-DEM-GLO-30 + Wikidata / OSM.
  - Theater 6 (`SOUTH_AMERICA_ANDEAN`): Peruvian Coastal Desert Terraces & Northern Chile
    Atacama — placeholder-safe Esri Optical + Sentinel-1 RTC SAR + COP-DEM-GLO-30 +
    Wikidata / OSM (strict flat-terrace slope <= 11.5 deg).

Outputs (strict ownership of global-sweeper):
  - `data/processed/global_candidates.json` (merged Wave 1 + Wave 2, scored with frozen gates)
  - `data/processed/global_candidates_wave2.json` (Wave 2 batch for incremental Red-Team audit)
  - `data/processed/global_candidates.csv`
  - `data/processed/global_sweep_stats.json`
  - `data/processed/patches/CHT-{US,MENA,SA}-*.npz`
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core import (
    apply_platt_calibration,
    compute_openness,
    compute_slrm,
    compute_svf,
    compute_vat_rgb,
    detect_arid_optical_structures,
    detect_lidar_structures,
    fetch_cop_dem,
    fetch_esri_imagery,
    fetch_sentinel1_sar,
    fetch_sentinel2_cropmark,
    fetch_us_3dep_dtm,
    load_frozen_gates,
    score_candidate,
    vet_candidate_registries,
    wgs84_to_pixel,
)
from src.core.bayesian_fusion import extract_s2_features_at_point

DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_PROCESSED / "patches"
DEFAULT_ZONES_PATH = DATA_PROCESSED / "global_survey_zones.json"
WAVE2_ZONES_PATH = DATA_PROCESSED / "global_survey_zones_wave2.json"

THEATER_PREFIX = {
    "US_3DEP_LIDAR": "CHT-US",
    "MENA_ARID": "CHT-MENA",
    "SOUTH_AMERICA_ANDEAN": "CHT-SA",
}


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _is_esri_placeholder(rgb: Optional[np.ndarray]) -> bool:
    """Detect Esri grey 'Map data not yet available' tiles."""
    if rgb is None or rgb.ndim != 3 or rgb.shape[2] < 3:
        return True
    r = rgb[..., 0].astype(np.int16)
    g = rgb[..., 1].astype(np.int16)
    b = rgb[..., 2].astype(np.int16)
    gray = (np.abs(r - g) <= 3) & (np.abs(g - b) <= 3) & (r >= 185) & (r <= 225)
    return float(np.mean(gray)) > 0.15 or float(np.std(rgb)) < 5.0


def _has_water_body(dtm_crop: Optional[np.ndarray], rgb: Optional[np.ndarray], pixel_size_m: float = 1.0) -> bool:
    """Reject lake/reservoir/pond/river channels (flat zero-gradient DTM or dark-blue optical water)."""
    if dtm_crop is not None and dtm_crop.ndim == 2 and np.mean(np.isfinite(dtm_crop)) > 0.5:
        med = float(np.nanmedian(dtm_crop))
        arr = np.where(np.isfinite(dtm_crop), dtm_crop, med).astype(np.float32)
        gy, gx = np.gradient(arr, max(pixel_size_m, 0.25))
        grad = np.hypot(gx, gy)
        # Hydro-flattened reservoirs/lakes/rivers in 3DEP have large ultra-flat zero-gradient areas
        flat_frac = float(np.mean(grad < 0.0012))
        if flat_frac > 0.14:
            return True
    if rgb is not None and rgb.ndim == 3 and rgb.shape[2] >= 3:
        r = rgb[..., 0].astype(np.float32)
        g = rgb[..., 1].astype(np.float32)
        b = rgb[..., 2].astype(np.float32)
        bright = (r + g + b) / 3.0
        water_px = (b > r + 7.0) & (b >= g - 3.0) & (bright < 115.0)
        if float(np.mean(water_px)) > 0.10:
            return True
    return False


def _crop_centered_2d(
    arr: Optional[np.ndarray],
    meta: Optional[Dict[str, Any]],
    lat: float,
    lon: float,
    half_size_m: float,
    min_px: int = 12,
) -> Optional[np.ndarray]:
    if arr is None or meta is None or arr.ndim != 2:
        return None
    try:
        r, c = wgs84_to_pixel(lat, lon, meta)
        pix = max(float(meta.get("pixel_size_m", 10.0)), 0.1)
        rad = max(min_px // 2, int(round(half_size_m / pix)))
        h, w = arr.shape
        ri, ci = int(round(r)), int(round(c))
        r0, r1 = max(0, ri - rad), min(h, ri + rad + 1)
        c0, c1 = max(0, ci - rad), min(w, ci + rad + 1)
        if (r1 - r0) < min_px or (c1 - c0) < min_px:
            return None
        return np.array(arr[r0:r1, c0:c1], dtype=np.float32)
    except Exception:
        return None


def _estimate_canopy_fraction(rgb: Optional[np.ndarray]) -> float:
    """Estimate sub-canopy woodland occlusion from centered Esri RGB."""
    if rgb is None or rgb.ndim != 3 or rgb.shape[2] < 3:
        return 0.0
    h, w = rgb.shape[:2]
    cy, cx = h // 2, w // 2
    rad = max(12, min(h, w) // 5)
    sub = rgb[max(0, cy - rad) : min(h, cy + rad), max(0, cx - rad) : min(w, cx + rad), :3].astype(np.float32)
    if sub.size == 0:
        return 0.0
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    brightness = (r + g + b) / 3.0
    green_dom = (g > r + 2.0) & (g > b + 3.0) & (brightness < 145.0)
    dark_canopy = (brightness < 78.0) & (g >= r - 6.0) & (g >= b - 4.0)
    return float(np.mean(green_dom | dark_canopy))


def _estimate_green_crop_fraction(rgb: Optional[np.ndarray]) -> float:
    """True green vegetation dominance fraction (G - max(R, B) > 6) to veto irrigated fields in arid zones."""
    if rgb is None or rgb.ndim != 3 or rgb.shape[2] < 3:
        return 0.0
    r = rgb[..., 0].astype(np.float32)
    g = rgb[..., 1].astype(np.float32)
    b = rgb[..., 2].astype(np.float32)
    return float(np.mean((g - np.maximum(r, b)) > 6.0))


def _estimate_cop_dem_slope_deg(
    dem: Optional[np.ndarray],
    dem_meta: Optional[Dict[str, Any]],
    lat: float,
    lon: float,
) -> float:
    if dem is None or dem_meta is None:
        return 0.0
    try:
        r, c = wgs84_to_pixel(lat, lon, dem_meta)
        pix = max(float(dem_meta.get("pixel_size_m", 30.0)), 1.0)
        h, w = dem.shape
        ri, ci = int(round(r)), int(round(c))
        r0, r1 = max(0, ri - 2), min(h, ri + 3)
        c0, c1 = max(0, ci - 2), min(w, ci + 3)
        sub = dem[r0:r1, c0:c1].astype(np.float32)
        if sub.size < 4 or np.mean(np.isfinite(sub)) < 0.5:
            return 0.0
        med = float(np.nanmedian(sub))
        sub_f = np.where(np.isfinite(sub), sub, med)
        gy, gx = np.gradient(sub_f, pix)
        slope = np.degrees(np.arctan(np.hypot(gx, gy)))
        return round(float(np.nanmean(slope)), 2)
    except Exception:
        return 0.0


def _fetch_valid_optical(
    lat: float,
    lon: float,
    half_size_m: float,
    prefer_z18: bool = True,
) -> Tuple[Optional[np.ndarray], Optional[Dict[str, Any]]]:
    """Fetch centered Esri optical imagery with strict placeholder guard (auto-fallback z18 -> z17 -> z16)."""
    zooms = (18, 17, 16) if prefer_z18 else (17, 16)
    for z in zooms:
        try:
            rgb, meta = fetch_esri_imagery(lat, lon, half_size_m=half_size_m, zoom=z, use_cache=True)
            if not _is_esri_placeholder(rgb):
                return rgb, meta
        except Exception:
            continue
    return None, None


def _clean_registry_block(reg: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "nhle_nearest_m": reg.get("nhle_nearest_m"),
        "nrhp_nearest_m": reg.get("nrhp_nearest_m"),
        "wikidata_nearest_m": reg.get("wikidata_nearest_m"),
        "osm_historic_nearest_m": reg.get("osm_historic_nearest_m"),
        "osm_modern_kill": bool(reg.get("osm_modern_kill", False)),
        "osm_modern_tags": list(reg.get("osm_modern_tags", [])),
        "novelty_status": str(reg.get("novelty_status", "UNCHARTED_CANDIDATE")),
    }


def _sweep_us_3dep_zone(
    zone: Dict[str, Any],
    gates: Dict[str, Any],
    stats: Dict[str, Any],
    strict_wave2: bool = True,
) -> List[Dict[str, Any]]:
    zid = zone["zone_id"]
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone.get("half_size_m", 500))
    print(f"\n[US 3DEP] {zid} | {zone['region']} ({lat:.4f}, {lon:.4f})", flush=True)

    try:
        dtm, dtm_meta = fetch_us_3dep_dtm(lat, lon, half_size_m=half_m, res_m=1.0, use_cache=True)
    except Exception as e:
        print(f"  [ERR] 3DEP fetch failed for {zid}: {e}", flush=True)
        stats["zone_errors"].append({"zone_id": zid, "error": str(e)})
        return []

    valid_frac = float(np.mean(np.isfinite(dtm)))
    if valid_frac < 0.45:
        print(f"  [SKIP] Insufficient valid DTM coverage ({valid_frac:.1%})", flush=True)
        stats["zone_errors"].append({"zone_id": zid, "error": f"valid_frac={valid_frac:.2f}"})
        return []

    stats["by_theater"]["US_3DEP_LIDAR"]["zones_succeeded"] += 1
    stats["by_theater"]["US_3DEP_LIDAR"]["area_screened_km2"] = round(
        stats["by_theater"]["US_3DEP_LIDAR"]["area_screened_km2"] + float(zone.get("area_km2", 1.0)), 3
    )

    pix_m = float(dtm_meta.get("pixel_size_m", 1.0))
    native_gsd = dtm_meta.get("native_gsd_m", pix_m)
    collection = dtm_meta.get("collection", "3dep-lidar-dtm")
    src_label = f"USGS_3DEP_{int(round(float(native_gsd or 2)))}m_DTM" if collection == "3dep-lidar-dtm" else f"USGS_{collection}"

    t0 = time.time()
    raw_cands = detect_lidar_structures(dtm, pix_m, dtm_meta, min_snr=3.3, max_candidates=16)
    print(f"  Detected {len(raw_cands)} raw LiDAR structures ({time.time() - t0:.1f}s, src={src_label})", flush=True)
    stats["raw_detections_total"] += len(raw_cands)
    stats["by_theater"]["US_3DEP_LIDAR"]["raw_detections"] += len(raw_cands)

    # Wave 2 strict Red-Team pre-filter: gentle terraces, smooth background MAD, positive convex relief
    small_mound_count = sum(1 for c in raw_cands if c.get("morphology") == "barrow_mound" and float(c.get("diameter_or_length_m", 0)) <= 16.0)
    promising = []
    for c in raw_cands:
        morph = str(c.get("morphology", ""))
        slp = float(c.get("mean_slope_deg", 0.0))
        mad_cm = float(c.get("tile_mad_cm", 8.0))
        ctr_cm = float(c.get("center_slrm_cm", 0.0))
        diam = float(c.get("diameter_or_length_m", 0.0))
        rel = float(c.get("relief_amplitude_cm", 0.0))
        sym = float(c.get("radial_or_ortho_score", 0.0))
        plow = float(c.get("plow_fft_score", 0.0))

        if strict_wave2:
            if slp > 9.5 or mad_cm > 15.0 or plow > 0.55 or sym < 0.50:
                continue
            if morph == "barrow_mound":
                if ctr_cm < 18.0 or rel < 22.0 or diam < 18.0:
                    continue
                if small_mound_count >= 8 and diam <= 20.0:
                    continue
            elif morph == "stepped_platform":
                if ctr_cm < 25.0 or rel < 30.0:
                    continue
            elif morph in ("annular_ringwork", "rectilinear_enclosure"):
                if ctr_cm < -40.0 or rel < 18.0 or diam < 22.0:
                    continue
            elif morph == "linear_earthwork":
                continue  # skip linear earthworks in US Wave 2 (prone to field ditches/roads)
        promising.append(c)

    promising = sorted(
        promising,
        key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.4 + 0.6 * float(c.get("radial_or_ortho_score", 0.0)))
        + (3.0 if c.get("morphology") in ("annular_ringwork", "rectilinear_enclosure", "stepped_platform") else 0.0),
        reverse=True,
    )[:6]

    if not promising:
        print(f"  -> 0 candidates passed Wave 2 positive-relief terrace gate in {zid}", flush=True)
        return []

    s2_dict, s2_meta = None, None
    try:
        s2_dict, s2_meta = fetch_sentinel2_cropmark(lat, lon, half_size_m=half_m, res_m=10.0, years=(2023, 2024), use_cache=True)
    except Exception as e:
        print(f"  [WARN] S2 fetch skipped for {zid}: {e}", flush=True)

    survivors: List[Dict[str, Any]] = []
    for cand in promising:
        clat, clon = float(cand["lat"]), float(cand["lon"])
        diam_m = float(cand.get("diameter_or_length_m", 40.0))

        reg = vet_candidate_registries(
            clat, clon,
            radius_m=500.0,
            footprint_radius_m=max(42.0, min(75.0, diam_m * 0.65)),
            known_match_threshold_m=150.0,
            use_cache=True,
        )
        if reg.get("osm_modern_kill"):
            stats["registry_modern_kills"] += 1
            stats["by_theater"]["US_3DEP_LIDAR"]["modern_kills"] += 1
            continue
        if reg.get("novelty_status") == "KNOWN_MONUMENT":
            stats["registry_known_kills"] += 1
            stats["by_theater"]["US_3DEP_LIDAR"]["known_kills"] += 1
            continue

        patch_half_m = max(135.0, min(220.0, diam_m * 2.3))
        dtm_crop = _crop_centered_2d(dtm, dtm_meta, clat, clon, half_size_m=patch_half_m, min_px=64)
        if dtm_crop is None or min(dtm_crop.shape) < 64:
            try:
                dtm_crop, crop_meta = fetch_us_3dep_dtm(clat, clon, half_size_m=patch_half_m, res_m=pix_m, use_cache=True)
                crop_pix = float(crop_meta.get("pixel_size_m", pix_m))
            except Exception:
                continue
        else:
            crop_pix = pix_m

        opt_rgb, opt_meta = _fetch_valid_optical(clat, clon, half_size_m=patch_half_m, prefer_z18=False)
        if strict_wave2 and _has_water_body(dtm_crop, opt_rgb, pixel_size_m=crop_pix):
            stats["registry_modern_kills"] += 1
            continue

        canopy_frac = _estimate_canopy_fraction(opt_rgb)
        canopy_occ = canopy_frac >= 0.32
        s2_feat = extract_s2_features_at_point(clat, clon, s2_dict, s2_meta) if s2_dict else None

        scores = score_candidate(
            cand,
            s2_features=s2_feat,
            sar_features=None,
            registry_vetting=reg,
            canopy_occluded=canopy_occ,
            calibration_params=gates,
        )
        if float(scores["raw_log_bf"]) < 8.5:
            continue

        slrm = compute_slrm(dtm_crop, crop_pix, radius_m=15.0)
        svf = compute_svf(dtm_crop, crop_pix, n_dirs=16, max_radius_px=20)
        open_pos, _ = compute_openness(dtm_crop, crop_pix, n_dirs=8, max_radius_px=15)
        vat = compute_vat_rgb(dtm_crop, crop_pix)

        s2_dndvi_crop = _crop_centered_2d(s2_dict.get("delta_ndvi") if s2_dict else None, s2_meta, clat, clon, patch_half_m, min_px=8)
        s2_swir_crop = _crop_centered_2d(s2_dict.get("swir_soil_idx") if s2_dict else None, s2_meta, clat, clon, patch_half_m, min_px=8)

        sources = [src_label]
        if s2_dict is not None:
            sources.append("Sentinel2_L2A")
        if opt_rgb is not None:
            opt_z = opt_meta.get("zoom", 17) if opt_meta else 17
            sources.append(f"Esri_z{opt_z}_Optical")

        survivors.append({
            "theater": "US_3DEP_LIDAR",
            "country": zone["country"],
            "region": zone["region"],
            "zone_id": zid,
            "lat": round(clat, 6),
            "lon": round(clon, 6),
            "morphology": str(cand["morphology"]),
            "diameter_or_length_m": round(float(cand["diameter_or_length_m"]), 1),
            "width_m": round(float(cand.get("width_m", cand["diameter_or_length_m"])), 1),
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
                "s2_delta_ndvi": s2_dndvi_crop if s2_dndvi_crop is not None else np.zeros((1, 1), dtype=np.float32),
                "s2_swir": s2_swir_crop if s2_swir_crop is not None else np.zeros((1, 1), dtype=np.float32),
                "pixel_size_m": np.float32(crop_pix),
                "optical_pixel_size_m": np.float32(float(opt_meta.get("pixel_size_m", 0.9)) if opt_meta else 0.9),
                "meta": json.dumps({
                    "zone_id": zid,
                    "theater": "US_3DEP_LIDAR",
                    "lat": round(clat, 6),
                    "lon": round(clon, 6),
                    "pixel_size_m": round(crop_pix, 3),
                    "optical_pixel_size_m": round(float(opt_meta.get("pixel_size_m", 0.9)), 3) if opt_meta else 0.9,
                    "canopy_fraction": round(canopy_frac, 3),
                    "center_slrm_cm": round(float(cand.get("center_slrm_cm", 0.0)), 1),
                    "tile_mad_cm": round(float(cand.get("tile_mad_cm", 0.0)), 1),
                    "mean_slope_deg": float(cand.get("mean_slope_deg", 0.0)),
                    "plow_fft_score": float(cand.get("plow_fft_score", 0.0)),
                    "data_sources": sources,
                    "collection": collection,
                }),
            },
        })

    print(f"  -> {len(survivors)} clean positive-relief US candidates in {zid}", flush=True)
    return survivors


def _sweep_arid_zone(
    zone: Dict[str, Any],
    gates: Dict[str, Any],
    stats: Dict[str, Any],
    strict_wave2: bool = True,
    wave: int = 2,
) -> List[Dict[str, Any]]:
    zid = zone["zone_id"]
    theater = zone["theater"]
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone.get("half_size_m", 450))
    print(f"\n[{theater}] {zid} | {zone['region']} ({lat:.4f}, {lon:.4f})", flush=True)

    rgb, rgb_meta = _fetch_valid_optical(lat, lon, half_size_m=half_m, prefer_z18=False)
    if rgb is None or rgb_meta is None:
        print(f"  [ERR] Valid Esri optical unavailable for {zid}", flush=True)
        stats["zone_errors"].append({"zone_id": zid, "error": "no valid esri optical"})
        return []

    stats["by_theater"][theater]["zones_succeeded"] += 1
    stats["by_theater"][theater]["area_screened_km2"] = round(
        stats["by_theater"][theater]["area_screened_km2"] + float(zone.get("area_km2", 0.81)), 3
    )

    sar_dict, sar_meta = None, None
    try:
        sar_dict, sar_meta = fetch_sentinel1_sar(lat, lon, half_size_m=half_m, res_m=10.0, n_scenes=2, use_cache=True)
    except Exception as e:
        print(f"  [WARN] S1 SAR fetch failed for {zid}: {e}", flush=True)

    cop_dem, cop_meta = None, None
    try:
        cop_dem, cop_meta = fetch_cop_dem(lat, lon, half_size_m=half_m + 180.0, res_m=30.0, use_cache=True)
    except Exception as e:
        print(f"  [WARN] COP-DEM fetch failed for {zid}: {e}", flush=True)

    t0 = time.time()
    pix_m = float(rgb_meta.get("pixel_size_m", 1.0))
    raw_cands = detect_arid_optical_structures(
        rgb, pix_m, rgb_meta,
        sar_dict=sar_dict,
        sar_meta=sar_meta,
        min_snr=3.4,
        max_candidates=14,
    )
    print(f"  Detected {len(raw_cands)} raw arid structures ({time.time() - t0:.1f}s, z={rgb_meta.get('zoom')}, S1={'OK' if sar_dict else 'NO'})", flush=True)
    stats["raw_detections_total"] += len(raw_cands)
    stats["by_theater"][theater]["raw_detections"] += len(raw_cands)

    if wave >= 3 and theater == "SOUTH_AMERICA_ANDEAN":
        max_slope = 6.0
        min_sym = 0.55
        min_diam = 24.0
        max_grn = 0.025
    else:
        max_slope = 10.5 if theater == "MENA_ARID" else 11.5
        min_sym = 0.52
        min_diam = 20.0
        max_grn = 0.14
    promising = []
    for c in raw_cands:
        slope_deg = _estimate_cop_dem_slope_deg(cop_dem, cop_meta, float(c["lat"]), float(c["lon"]))
        c["mean_slope_deg"] = slope_deg
        if strict_wave2:
            if slope_deg > max_slope:
                continue
            if float(c.get("radial_or_ortho_score", 0.0)) < min_sym:
                continue
            if float(c.get("diameter_or_length_m", 0.0)) < min_diam:
                continue
            if float(c.get("plow_fft_score", 0.0)) > 0.55:
                continue
        promising.append(c)

    promising = sorted(
        promising,
        key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.45 + 0.55 * float(c.get("radial_or_ortho_score", 0.0)))
        + (2.0 if (theater == "MENA_ARID" and c.get("morphology") == "desert_kite") else 0.0),
        reverse=True,
    )[:5]

    survivors: List[Dict[str, Any]] = []
    for cand in promising:
        clat, clon = float(cand["lat"]), float(cand["lon"])
        diam_m = float(cand.get("diameter_or_length_m", 40.0))

        reg = vet_candidate_registries(
            clat, clon,
            radius_m=500.0,
            footprint_radius_m=max(42.0, min(75.0, diam_m * 0.65)),
            known_match_threshold_m=150.0,
            use_cache=True,
        )
        if reg.get("osm_modern_kill"):
            stats["registry_modern_kills"] += 1
            stats["by_theater"][theater]["modern_kills"] += 1
            continue
        if reg.get("novelty_status") == "KNOWN_MONUMENT":
            stats["registry_known_kills"] += 1
            stats["by_theater"][theater]["known_kills"] += 1
            continue

        patch_half_m = max(130.0, min(210.0, diam_m * 2.3))
        opt_rgb, opt_meta = _fetch_valid_optical(clat, clon, half_size_m=patch_half_m, prefer_z18=True)
        if opt_rgb is None or opt_meta is None or _is_esri_placeholder(opt_rgb):
            continue
        if _estimate_green_crop_fraction(opt_rgb) > max_grn:
            continue

        scores = score_candidate(
            cand,
            s2_features=None,
            sar_features=cand.get("meta_features", {}),
            registry_vetting=reg,
            canopy_occluded=False,
            calibration_params=gates,
        )
        if float(scores["raw_log_bf"]) < 8.5:
            continue

        opt_px = float(opt_meta.get("pixel_size_m", 1.0))
        opt_z = opt_meta.get("zoom", 17)
        sar_vv_crop = _crop_centered_2d(sar_dict.get("vv") if sar_dict else None, sar_meta, clat, clon, patch_half_m, min_px=8)
        sar_vh_crop = _crop_centered_2d(sar_dict.get("vh") if sar_dict else None, sar_meta, clat, clon, patch_half_m, min_px=8)
        sar_rat_crop = _crop_centered_2d(sar_dict.get("vv_vh_ratio") if sar_dict else None, sar_meta, clat, clon, patch_half_m, min_px=8)
        dem_crop = _crop_centered_2d(cop_dem, cop_meta, clat, clon, max(patch_half_m, 240.0), min_px=6)

        sources = [f"Esri_z{opt_z}_{opt_px:.2f}m_Optical"]
        if sar_dict is not None:
            sources.append("Sentinel1_RTC_SAR")
        if cop_dem is not None:
            sources.append("COP_DEM_GLO30")

        morph = str(cand["morphology"])
        if theater == "SOUTH_AMERICA_ANDEAN" and morph == "desert_kite":
            morph = "arid_stone_enclosure"

        survivors.append({
            "theater": theater,
            "country": zone["country"],
            "region": zone["region"],
            "zone_id": zid,
            "lat": round(clat, 6),
            "lon": round(clon, 6),
            "morphology": morph,
            "diameter_or_length_m": round(float(cand["diameter_or_length_m"]), 1),
            "width_m": round(float(cand.get("width_m", cand["diameter_or_length_m"])), 1),
            "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
            "canopy_occluded": False,
            "data_sources": sources,
            "scores": scores,
            "registry_vetting": _clean_registry_block(reg),
            "redteam_status": "PENDING",
            "redteam_reason": "",
            "_patch_arrays": {
                "optical_rgb": opt_rgb.astype(np.uint8),
                "sar_vv": sar_vv_crop if sar_vv_crop is not None else np.zeros((1, 1), dtype=np.float32),
                "sar_vh": sar_vh_crop if sar_vh_crop is not None else np.zeros((1, 1), dtype=np.float32),
                "sar_ratio": sar_rat_crop if sar_rat_crop is not None else np.zeros((1, 1), dtype=np.float32),
                "cop_dem": dem_crop if dem_crop is not None else np.zeros((1, 1), dtype=np.float32),
                "pixel_size_m": np.float32(opt_px),
                "optical_pixel_size_m": np.float32(opt_px),
                "meta": json.dumps({
                    "zone_id": zid,
                    "theater": theater,
                    "lat": round(clat, 6),
                    "lon": round(clon, 6),
                    "pixel_size_m": round(opt_px, 3),
                    "optical_pixel_size_m": round(opt_px, 3),
                    "esri_zoom": opt_z,
                    "placeholder_fraction": float(opt_meta.get("placeholder_fraction", 0.0)),
                    "mean_slope_deg": float(cand.get("mean_slope_deg", 0.0)),
                    "plow_fft_score": float(cand.get("plow_fft_score", 0.0)),
                    "wall_polarity": cand.get("meta_features", {}).get("wall_polarity", ""),
                    "sar_vv_z": cand.get("meta_features", {}).get("sar_vv_z", 0.0),
                    "sar_vh_z": cand.get("meta_features", {}).get("sar_vh_z", 0.0),
                    "sar_contrast_db": cand.get("meta_features", {}).get("sar_contrast_db", 0.0),
                    "data_sources": sources,
                }),
            },
        })

    print(f"  -> {len(survivors)} crisp {theater} candidates in {zid}", flush=True)
    return survivors


def _dedup_and_rank(
    items: List[Dict[str, Any]],
    existing_items: List[Dict[str, Any]],
    max_per_theater: int = 18,
    min_sep_m: float = 80.0,
    start_id: int = 21,
) -> List[Dict[str, Any]]:
    by_theater: Dict[str, List[Dict[str, Any]]] = {}
    for item in items:
        by_theater.setdefault(item["theater"], []).append(item)

    final_list: List[Dict[str, Any]] = []
    for theater in ("US_3DEP_LIDAR", "MENA_ARID", "SOUTH_AMERICA_ANDEAN"):
        pool = by_theater.get(theater, [])
        pool.sort(key=lambda x: (float(x["scores"]["raw_log_bf"]), float(x["scores"]["snr_sigma"])), reverse=True)
        existing_th = [e for e in existing_items if e.get("theater") == theater]
        deduped: List[Dict[str, Any]] = []
        zone_counts: Dict[str, int] = {}
        for item in pool:
            if any(_haversine_m(item["lat"], item["lon"], prev["lat"], prev["lon"]) < min_sep_m for prev in deduped):
                continue
            if any(_haversine_m(item["lat"], item["lon"], prev["lat"], prev["lon"]) < min_sep_m for prev in existing_th):
                continue
            zid = item["zone_id"]
            if zone_counts.get(zid, 0) >= 3:
                continue
            deduped.append(item)
            zone_counts[zid] = zone_counts.get(zid, 0) + 1
            if len(deduped) >= max_per_theater:
                break

        prefix = THEATER_PREFIX[theater]
        for idx, item in enumerate(deduped, start=start_id):
            cid = f"{prefix}-{idx:03d}"
            item["candidate_id"] = cid
            item["plate_path"] = f"docs/plates/{cid}.jpg"
            item["tile_npz_path"] = f"data/processed/patches/{cid}.npz"
            final_list.append(item)
    return final_list


def _write_csv(records: List[Dict[str, Any]], csv_path: Path) -> None:
    fieldnames = [
        "candidate_id", "theater", "country", "region", "zone_id",
        "lat", "lon", "morphology", "diameter_or_length_m", "width_m",
        "relief_amplitude_cm", "canopy_occluded", "data_sources",
        "family_a_lidar_bf", "family_b_cropmark_bf", "family_c_sar_optical_bf",
        "family_d_context_bf", "raw_log_bf", "calibrated_log_bf", "posterior_prob",
        "radial_or_ortho_score", "snr_sigma",
        "nrhp_nearest_m", "wikidata_nearest_m", "osm_historic_nearest_m",
        "osm_modern_kill", "novelty_status", "redteam_status", "plate_path", "tile_npz_path",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            sc = rec["scores"]
            rv = rec["registry_vetting"]
            writer.writerow({
                "candidate_id": rec["candidate_id"],
                "theater": rec["theater"],
                "country": rec["country"],
                "region": rec["region"],
                "zone_id": rec.get("zone_id", ""),
                "lat": rec["lat"],
                "lon": rec["lon"],
                "morphology": rec["morphology"],
                "diameter_or_length_m": rec["diameter_or_length_m"],
                "width_m": rec["width_m"],
                "relief_amplitude_cm": rec["relief_amplitude_cm"],
                "canopy_occluded": rec["canopy_occluded"],
                "data_sources": ";".join(rec["data_sources"]),
                "family_a_lidar_bf": sc["family_a_lidar_bf"],
                "family_b_cropmark_bf": sc["family_b_cropmark_bf"],
                "family_c_sar_optical_bf": sc["family_c_sar_optical_bf"],
                "family_d_context_bf": sc["family_d_context_bf"],
                "raw_log_bf": sc["raw_log_bf"],
                "calibrated_log_bf": sc["calibrated_log_bf"],
                "posterior_prob": sc["posterior_prob"],
                "radial_or_ortho_score": sc["radial_or_ortho_score"],
                "snr_sigma": sc["snr_sigma"],
                "nrhp_nearest_m": rv["nrhp_nearest_m"],
                "wikidata_nearest_m": rv["wikidata_nearest_m"],
                "osm_historic_nearest_m": rv["osm_historic_nearest_m"],
                "osm_modern_kill": rv["osm_modern_kill"],
                "novelty_status": rv["novelty_status"],
                "redteam_status": rec["redteam_status"],
                "plate_path": rec["plate_path"],
                "tile_npz_path": rec["tile_npz_path"],
            })


def run_global_sweep(
    zones_path: Path = WAVE2_ZONES_PATH,
    wave: int = 2,
    start_id: int = 21,
    theater_filter: Optional[str] = None,
    max_per_theater: int = 18,
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    t_start = time.time()
    with open(zones_path, "r", encoding="utf-8") as f:
        zdoc = json.load(f)
    zones = zdoc["zones"]
    if theater_filter:
        zones = [z for z in zones if z["theater"] == theater_filter]
    if limit is not None:
        zones = zones[:limit]

    gates = load_frozen_gates()
    print(f"=== GLOBAL SWEEP WAVE {wave} ({len(zones)} zones) | frozen_gates={gates.get('frozen')} (a={gates.get('platt_a')}, b={gates.get('platt_b')}) ===", flush=True)

    # Load existing Wave 1 records if wave >= 2 so we NEVER overwrite Wave 1 IDs/patches
    existing_records: List[Dict[str, Any]] = []
    existing_stats: Dict[str, Any] = {}
    master_json = DATA_PROCESSED / "global_candidates.json"
    master_stats_path = DATA_PROCESSED / "global_sweep_stats.json"
    if wave >= 2 and master_json.exists():
        existing_records = json.loads(master_json.read_text(encoding="utf-8"))
        # Re-calibrate existing Wave 1 records with locked frozen_gates.json
        for rec in existing_records:
            pl = apply_platt_calibration(float(rec["scores"]["raw_log_bf"]), gates)
            rec["scores"]["calibrated_log_bf"] = pl["calibrated_log_bf"]
            rec["scores"]["posterior_prob"] = pl["posterior_prob"]
    if wave >= 2 and master_stats_path.exists():
        existing_stats = json.loads(master_stats_path.read_text(encoding="utf-8"))

    stats: Dict[str, Any] = {
        "wave": wave,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "zones_file": str(zones_path),
        "frozen_gates_used": gates,
        "zones_attempted": len(zones),
        "zones_succeeded": 0,
        "area_screened_km2": 0.0,
        "raw_detections_total": 0,
        "registry_modern_kills": 0,
        "registry_known_kills": 0,
        "saved_candidates_wave": 0,
        "zone_errors": [],
        "by_theater": {
            "US_3DEP_LIDAR": {"zones_attempted": 0, "zones_succeeded": 0, "area_screened_km2": 0.0, "raw_detections": 0, "modern_kills": 0, "known_kills": 0, "saved_candidates": 0},
            "MENA_ARID": {"zones_attempted": 0, "zones_succeeded": 0, "area_screened_km2": 0.0, "raw_detections": 0, "modern_kills": 0, "known_kills": 0, "saved_candidates": 0},
            "SOUTH_AMERICA_ANDEAN": {"zones_attempted": 0, "zones_succeeded": 0, "area_screened_km2": 0.0, "raw_detections": 0, "modern_kills": 0, "known_kills": 0, "saved_candidates": 0},
        },
    }

    zones_by_theater: Dict[str, List[Dict[str, Any]]] = {}
    for z in zones:
        zones_by_theater.setdefault(z["theater"], []).append(z)
        stats["by_theater"][z["theater"]]["zones_attempted"] += 1

    all_survivors: List[Dict[str, Any]] = []
    if len(zones_by_theater) == 1:
        # Single-theater wave: parallelize directly across disjoint zones (3 workers)
        def _run_one(zone: Dict[str, Any]) -> List[Dict[str, Any]]:
            if zone["theater"] == "US_3DEP_LIDAR":
                return _sweep_us_3dep_zone(zone, gates, stats, strict_wave2=(wave >= 2))
            return _sweep_arid_zone(zone, gates, stats, strict_wave2=(wave >= 2), wave=wave)
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            futs = [pool.submit(_run_one, z) for z in zones]
            for fut in concurrent.futures.as_completed(futs):
                all_survivors.extend(fut.result())
    else:
        def _run_theater_batch(th_name: str, th_zones: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            out: List[Dict[str, Any]] = []
            for zone in th_zones:
                if th_name == "US_3DEP_LIDAR":
                    out.extend(_sweep_us_3dep_zone(zone, gates, stats, strict_wave2=(wave >= 2)))
                else:
                    out.extend(_sweep_arid_zone(zone, gates, stats, strict_wave2=(wave >= 2), wave=wave))
            return out

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(3, max(1, len(zones_by_theater)))) as pool:
            futs = [pool.submit(_run_theater_batch, th, zs) for th, zs in zones_by_theater.items()]
            for fut in concurrent.futures.as_completed(futs):
                all_survivors.extend(fut.result())

    wave_items = _dedup_and_rank(
        all_survivors,
        existing_items=existing_records,
        max_per_theater=max_per_theater,
        min_sep_m=80.0,
        start_id=start_id,
    )

    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    clean_wave: List[Dict[str, Any]] = []
    for item in wave_items:
        cid = item["candidate_id"]
        patch_arrays = item.pop("_patch_arrays")
        np.savez_compressed(PATCHES_DIR / f"{cid}.npz", **patch_arrays)
        clean_wave.append(item)

    # Save Wave 2 batch standalone file so redteam-auditor can audit ONLY Wave 2 cleanly
    if wave >= 2:
        w2_path = DATA_PROCESSED / f"global_candidates_wave{wave}.json"
        w2_path.write_text(json.dumps(clean_wave, indent=2), encoding="utf-8")

    # Merge Wave 1 + Wave 2 into master global_candidates.json & .csv
    merged_records = existing_records + clean_wave if wave >= 2 else clean_wave
    master_json.write_text(json.dumps(merged_records, indent=2), encoding="utf-8")
    _write_csv(merged_records, DATA_PROCESSED / "global_candidates.csv")

    # Finalize Wave + Cumulative stats
    stats["zones_succeeded"] = sum(d["zones_succeeded"] for d in stats["by_theater"].values())
    stats["area_screened_km2"] = round(sum(d["area_screened_km2"] for d in stats["by_theater"].values()), 3)
    stats["saved_candidates_wave"] = len(clean_wave)
    stats["elapsed_s"] = round(time.time() - t_start, 2)
    stats["completed_utc"] = datetime.now(timezone.utc).isoformat()
    for th in ("US_3DEP_LIDAR", "MENA_ARID", "SOUTH_AMERICA_ANDEAN"):
        stats["by_theater"][th]["saved_candidates"] = sum(1 for r in clean_wave if r["theater"] == th)

    if wave >= 2 and existing_stats:
        combined_stats = {
            "campaign": "CHTHONOS Global Discovery Campaign (Wave 1 + Wave 2 Combined)",
            "completed_utc": stats["completed_utc"],
            "frozen_gates_used": gates,
            "zones_attempted": int(existing_stats.get("zones_attempted", 36)) + stats["zones_attempted"],
            "zones_succeeded": int(existing_stats.get("zones_succeeded", 33)) + stats["zones_succeeded"],
            "area_screened_km2": round(float(existing_stats.get("area_screened_km2", 28.44)) + stats["area_screened_km2"], 3),
            "raw_detections_total": int(existing_stats.get("raw_detections_total", 0)) + stats["raw_detections_total"],
            "registry_modern_kills": int(existing_stats.get("registry_modern_kills", 0)) + stats["registry_modern_kills"],
            "registry_known_kills": int(existing_stats.get("registry_known_kills", 0)) + stats["registry_known_kills"],
            "saved_candidates_total": len(merged_records),
            "by_theater": {},
            "wave2_stats": stats,
        }
        for th in ("US_3DEP_LIDAR", "MENA_ARID", "SOUTH_AMERICA_ANDEAN"):
            e_th = existing_stats.get("by_theater", {}).get(th, {})
            w_th = stats["by_theater"][th]
            combined_stats["by_theater"][th] = {
                "zones_attempted": int(e_th.get("zones_attempted", 12)) + w_th["zones_attempted"],
                "zones_succeeded": int(e_th.get("zones_succeeded", 0)) + w_th["zones_succeeded"],
                "area_screened_km2": round(float(e_th.get("area_screened_km2", 0.0)) + w_th["area_screened_km2"], 3),
                "raw_detections": int(e_th.get("raw_detections", 0)) + w_th["raw_detections"],
                "modern_kills": int(e_th.get("modern_kills", 0)) + w_th["modern_kills"],
                "known_kills": int(e_th.get("known_kills", 0)) + w_th["known_kills"],
                "saved_candidates": sum(1 for r in merged_records if r["theater"] == th),
                "wave2_candidates": w_th["saved_candidates"],
            }
        master_stats_path.write_text(json.dumps(combined_stats, indent=2), encoding="utf-8")
    else:
        master_stats_path.write_text(json.dumps(stats, indent=2), encoding="utf-8")

    print(f"\n=== GLOBAL SWEEP WAVE {wave} COMPLETE ({stats['elapsed_s']:.1f}s) ===", flush=True)
    for th in ("US_3DEP_LIDAR", "MENA_ARID", "SOUTH_AMERICA_ANDEAN"):
        st = stats["by_theater"][th]
        print(f"  {th:22s}: {st['zones_succeeded']:2d}/{st['zones_attempted']:2d} tiles ({st['area_screened_km2']:.2f} km²) | raw={st['raw_detections']:3d} | wave{wave}_saved={st['saved_candidates']:2d}", flush=True)
    return clean_wave


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS Global Multi-Modal Discovery Sweep (Theaters 4, 5, 6)")
    parser.add_argument("--zones", type=str, default=str(WAVE2_ZONES_PATH))
    parser.add_argument("--wave", type=int, default=2)
    parser.add_argument("--start-id", type=int, default=21)
    parser.add_argument("--theater", type=str, default=None, choices=["US_3DEP_LIDAR", "MENA_ARID", "SOUTH_AMERICA_ANDEAN"])
    parser.add_argument("--max-per-theater", type=int, default=18)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    run_global_sweep(
        zones_path=Path(args.zones),
        wave=args.wave,
        start_id=args.start_id,
        theater_filter=args.theater,
        max_per_theater=args.max_per_theater,
        limit=args.limit,
    )


if __name__ == "__main__":
    main()
