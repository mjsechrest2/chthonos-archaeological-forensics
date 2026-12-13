"""4-Family Sub-Additive Covariance-Discounted Bayesian Fusion & Platt Calibration for CHTHONOS.

Evidence Families:
  - Family A: Bare-Earth LiDAR Micro-Topography (SLRM SNR, radial/ortho symmetry, dipole relief, plow-FFT & slope penalties)
  - Family B: Multi-Temporal Multispectral Cropmark / Soilmark Forensics (Sentinel-2 delta-NDVI, NDRE, SWIR, persistence)
  - Family C: C-Band SAR & High-Res Optical Structural Forensics (Sentinel-1 VV/VH + arid optical geometry / canopy occlusion)
  - Family D: Landscape Context & Mundane-Null Competition (OSM modern kill rejection + non-modern terrain context)
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from .connectors import wgs84_to_pixel

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FROZEN_GATES_PATH = PROJECT_ROOT / "data" / "validation" / "frozen_gates.json"

DEFAULT_CALIBRATION: Dict[str, Any] = {
    "frozen": False,
    "platt_a": 0.48,
    "platt_b": -3.10,
    "min_raw_log_bf": 5.5,
    "min_posterior_prob": 0.50,
    "min_snr_sigma": 3.2,
    "covariance_rho": 0.18,
}


def load_frozen_gates(path: Optional[Path | str] = None) -> Dict[str, Any]:
    """Load frozen validation gates & Platt calibration parameters if present, else defaults."""
    p = Path(path) if path is not None else DEFAULT_FROZEN_GATES_PATH
    params = dict(DEFAULT_CALIBRATION)
    if p.exists():
        try:
            with open(p, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                params.update(loaded)
                # Support nested 'platt' dict if validator writes {"platt": {"a": ..., "b": ...}}
                if isinstance(loaded.get("platt"), dict):
                    if "a" in loaded["platt"]:
                        params["platt_a"] = float(loaded["platt"]["a"])
                    if "b" in loaded["platt"]:
                        params["platt_b"] = float(loaded["platt"]["b"])
                if "platt_coef" in loaded:
                    params["platt_a"] = float(loaded["platt_coef"])
                if "platt_intercept" in loaded:
                    params["platt_b"] = float(loaded["platt_intercept"])
        except Exception:
            pass
    return params


def apply_platt_calibration(
    raw_bf: float,
    params: Optional[Dict[str, Any]] = None,
) -> Dict[str, float]:
    """Map raw log-Bayes-Factor to calibrated log-odds and posterior probability via Platt scaling."""
    cfg = params if params is not None else load_frozen_gates()
    a = float(cfg.get("platt_a", DEFAULT_CALIBRATION["platt_a"]))
    b = float(cfg.get("platt_b", DEFAULT_CALIBRATION["platt_b"]))
    cal_log_bf = a * float(raw_bf) + b
    # Numerically stable logistic sigmoid
    if cal_log_bf >= 0:
        z = math.exp(-min(cal_log_bf, 60.0))
        prob = 1.0 / (1.0 + z)
    else:
        z = math.exp(max(cal_log_bf, -60.0))
        prob = z / (1.0 + z)
    return {
        "calibrated_log_bf": round(float(cal_log_bf), 4),
        "posterior_prob": round(float(prob), 4),
    }


def extract_s2_features_at_point(
    lat: float,
    lon: float,
    s2_dict: Optional[Dict[str, np.ndarray]],
    s2_meta: Optional[Dict[str, Any]],
) -> Dict[str, float]:
    """Sample local Sentinel-2 cropmark/soilmark z-scores and persistence at (lat, lon)."""
    zeros = {
        "delta_ndvi_z": 0.0,
        "ndre_z": 0.0,
        "swir_soil_z": 0.0,
        "persistence": 0.0,
        "ndvi_dry_local": 0.0,
        "ndvi_dry_tile_p90": 0.0,
    }
    if not s2_dict or not s2_meta or "delta_ndvi" not in s2_dict:
        return zeros
    try:
        r, c = wgs84_to_pixel(lat, lon, s2_meta)
        arr_d = s2_dict["delta_ndvi"]
        h, w = arr_d.shape
        ri, ci = int(round(r)), int(round(c))
        if not (2 <= ri < h - 2 and 2 <= ci < w - 2):
            return zeros

        def _local_z(arr: Optional[np.ndarray]) -> float:
            if arr is None:
                return 0.0
            inner = arr[ri - 1 : ri + 2, ci - 1 : ci + 2]
            bg = arr[max(0, ri - 12) : min(h, ri + 13), max(0, ci - 12) : min(w, ci + 13)]
            if not (np.any(np.isfinite(inner)) and np.sum(np.isfinite(bg)) > 16):
                return 0.0
            med = float(np.nanmedian(bg))
            mad = float(np.nanmedian(np.abs(bg[np.isfinite(bg)] - med))) * 1.4826 + 0.015
            return float((float(np.nanmedian(inner)) - med) / mad)

        pers = s2_dict.get("persistence_map")
        pers_val = 0.0
        if pers is not None:
            p_sub = pers[ri - 1 : ri + 2, ci - 1 : ci + 2]
            if np.any(np.isfinite(p_sub)):
                pers_val = float(np.nanmax(p_sub))

        ndvi_dry = s2_dict.get("ndvi_dry")
        ndvi_loc = 0.0
        ndvi_p90 = 0.0
        if ndvi_dry is not None:
            if np.any(np.isfinite(ndvi_dry[ri - 1 : ri + 2, ci - 1 : ci + 2])):
                ndvi_loc = float(np.nanmedian(ndvi_dry[ri - 1 : ri + 2, ci - 1 : ci + 2]))
            valid_nd = ndvi_dry[np.isfinite(ndvi_dry)]
            if valid_nd.size >= 16:
                ndvi_p90 = float(np.percentile(valid_nd, 90.0))

        return {
            "delta_ndvi_z": round(_local_z(s2_dict.get("delta_ndvi")), 3),
            "ndre_z": round(_local_z(s2_dict.get("ndre")), 3),
            "swir_soil_z": round(_local_z(s2_dict.get("swir_soil_idx")), 3),
            "persistence": round(pers_val, 3),
            "ndvi_dry_local": round(ndvi_loc, 3),
            "ndvi_dry_tile_p90": round(ndvi_p90, 3),
        }
    except Exception:
        return zeros


def score_candidate(
    candidate: Dict[str, Any],
    s2_features: Optional[Dict[str, float]] = None,
    sar_features: Optional[Dict[str, float]] = None,
    registry_vetting: Optional[Dict[str, Any]] = None,
    canopy_occluded: bool = False,
    calibration_params: Optional[Dict[str, Any]] = None,
) -> Dict[str, float]:
    """Compute 4-Family Sub-Additive Covariance-Discounted Log-Bayes-Factor & Platt posterior.

    Returns dict matching the `scores` block in `ARCHITECTURE.md`:
      `family_a_lidar_bf`, `family_b_cropmark_bf`, `family_c_sar_optical_bf`,
      `family_d_context_bf`, `raw_log_bf`, `calibrated_log_bf`, `posterior_prob`,
      `radial_or_ortho_score`, `snr_sigma`.
    """
    cfg = calibration_params if calibration_params is not None else load_frozen_gates()
    rho = float(cfg.get("covariance_rho", 0.18))

    det_fam = str(candidate.get("detector_family", "lidar"))
    snr = float(candidate.get("snr_sigma", 0.0))
    sym = float(candidate.get("radial_or_ortho_score", 0.0))
    az_cov = float(candidate.get("azimuth_coverage", sym))
    relief_cm = float(candidate.get("relief_amplitude_cm", 0.0))
    contrast_cm = float(candidate.get("bank_ditch_contrast_cm", relief_cm * 0.5))
    plow_fft = float(candidate.get("plow_fft_score", 0.0))
    slope_deg = float(candidate.get("mean_slope_deg", 0.0))
    morph = str(candidate.get("morphology", "annular_ringwork"))
    meta_feat = candidate.get("meta_features", {}) or {}
    center_slrm_cm = candidate.get("center_slrm_cm", meta_feat.get("center_slrm_cm"))
    tile_mad_cm = candidate.get("tile_mad_cm", meta_feat.get("tile_mad_cm"))

    # --- Family A: Bare-Earth LiDAR Micro-Topography ---
    if det_fam == "lidar":
        # Sub-additive log-SNR evidence (softened curve so calm-terrain monuments separate cleanly from hills)
        snr_term = 2.8 * math.log1p(max(0.0, snr - 2.0))
        # Geometric coherence (strong reward for high radial/orthogonal symmetry + azimuthal closure)
        sym_term = 5.2 * max(0.0, sym - 0.30) + 2.0 * max(0.0, az_cov - 0.50)
        # Archaeological bank-ditch relief sweet spot (12cm .. 400cm)
        if contrast_cm >= 8.0:
            relief_term = 1.5 * math.log1p(min(contrast_cm, 250.0) / 15.0)
        else:
            relief_term = -1.5
        # Penalties for modern agricultural plowing stripes, steep natural cliffs/valleys, deep pits & chaotic dunes/hills
        plow_pen = 5.5 * max(0.0, plow_fft - 0.38)
        slope_pen = 0.36 * max(0.0, slope_deg - 15.0)
        pit_pen = 0.0
        if center_slrm_cm is not None and float(center_slrm_cm) < -40.0:
            pit_pen = min(10.0, 0.08 * abs(float(center_slrm_cm) + 40.0))
        chaos_pen = 0.0
        if tile_mad_cm is not None and float(tile_mad_cm) > 16.0:
            chaos_pen = min(8.0, 0.24 * (float(tile_mad_cm) - 16.0))
        # Linear earthworks carry slightly higher natural/modern false-positive prior than closed enclosures
        morph_adj = -1.2 if morph == "linear_earthwork" else (0.5 if morph in ("rectilinear_enclosure", "annular_ringwork", "barrow_mound") else 0.0)
        fam_a = snr_term + sym_term + relief_term + morph_adj - plow_pen - slope_pen - pit_pen - chaos_pen
        fam_a = float(np.clip(fam_a, -10.0, 18.0))
    else:
        fam_a = 0.0

    # --- Family B: Multi-Temporal Sentinel-2 Cropmark / Soilmark ---
    fam_b = 0.0
    if s2_features:
        dz = abs(float(s2_features.get("delta_ndvi_z", 0.0)))
        nz = abs(float(s2_features.get("ndre_z", 0.0)))
        sz = abs(float(s2_features.get("swir_soil_z", 0.0)))
        pers = float(s2_features.get("persistence", 0.0))
        # Sub-additive combination of spectral z-scores + multi-year persistence
        spec_peak = max(dz, 0.85 * nz, 0.80 * sz)
        spec_sec = sorted([dz, nz, sz], reverse=True)[1]
        if spec_peak > 1.2:
            fam_b += 1.4 * math.log1p(spec_peak - 1.2) + 0.55 * math.log1p(max(0.0, spec_sec - 1.0))
        if pers >= 0.45:
            fam_b += 1.8 * (pers - 0.35)
        fam_b = float(np.clip(fam_b, 0.0, 5.5))

    # --- Family C: C-Band SAR & High-Res Optical Structural Forensics ---
    fam_c = 0.0
    sar_src = sar_features if sar_features is not None else meta_feat
    sar_vv_z = abs(float(sar_src.get("sar_vv_z", 0.0)))
    sar_vh_z = abs(float(sar_src.get("sar_vh_z", 0.0)))
    sar_db = abs(float(sar_src.get("sar_contrast_db", 0.0)))

    if det_fam == "arid_optical":
        # Primary structural evidence lives in Family C for arid-zone optical + SAR theaters
        opt_snr = 3.0 * math.log1p(max(0.0, snr - 2.0))
        opt_sym = 4.6 * max(0.0, sym - 0.30) + 1.6 * max(0.0, az_cov - 0.50)
        kite_bonus = 1.6 if morph == "desert_kite" else 0.0
        plow_pen = 4.0 * max(0.0, plow_fft - 0.42)
        sar_bonus = 0.0
        if max(sar_vv_z, sar_vh_z) > 1.2 or sar_db > 1.0:
            sar_bonus = 1.3 * math.log1p(max(0.0, max(sar_vv_z, sar_vh_z) - 1.0)) + 0.5 * min(sar_db, 4.0)
        # Irrigated desert agriculture / center-pivot veto (modern pivots show high dry-summer NDVI or true green dominance)
        irrig_pen = 0.0
        ndvi_loc = float((s2_features or {}).get("ndvi_dry_local", 0.0))
        ndvi_p90 = float((s2_features or {}).get("ndvi_dry_tile_p90", 0.0))
        mean_exg = float(meta_feat.get("mean_exg", 0.0))
        if ndvi_loc > 0.18 or ndvi_p90 > 0.25 or mean_exg > 0.025:
            irrig_pen = 12.5
        fam_c = float(np.clip(1.5 + opt_snr + opt_sym + kite_bonus + sar_bonus - plow_pen - irrig_pen, -12.0, 17.5))
    else:
        # Corroborative SAR + canopy concealment evidence for LiDAR theaters
        if max(sar_vv_z, sar_vh_z) > 1.3 or sar_db > 1.0:
            fam_c += 1.2 * math.log1p(max(0.0, max(sar_vv_z, sar_vh_z) - 1.1)) + 0.35 * min(sar_db, 3.0)
        if canopy_occluded:
            # Sub-canopy earthworks under mature forest have strong prior against recent modern construction
            fam_c += 1.1
        fam_c = float(np.clip(fam_c, 0.0, 4.5))

    # --- Family D: Landscape Context & Mundane-Null Competition ---
    # NOTE: Never leaks known-heritage status into raw_log_bf so blind validation on known monuments is unbiased!
    fam_d = 0.0
    if registry_vetting is not None:
        if bool(registry_vetting.get("osm_modern_kill", False)):
            # Severe mundane-null kill penalty (modern building/quarry/road/roundabout/pond/golf)
            # Strong enough to push even a razor-sharp 20-sigma modern roundabout/tank below P < 0.04
            n_tags = len(registry_vetting.get("osm_modern_tags", []))
            fam_d = -18.0 - min(4.0, 0.8 * max(0, n_tags - 1))
        else:
            # Clean non-modern rural/woodland/desert setting
            fam_d = 1.2
            # Mild penalty if an unflagged modern infrastructure tag sits nearby (within 60–120m)
            near_mod = registry_vetting.get("details", {}).get("osm_modern_nearest_m")
            if near_mod is not None and float(near_mod) < 90.0:
                fam_d -= 1.8 * (1.0 - float(near_mod) / 90.0)
    else:
        fam_d = 0.3

    # --- Sub-Additive Covariance-Discounted Fusion ---
    fams = [fam_a, fam_b, fam_c, fam_d]
    pos_fams = sorted([v for v in fams if v > 0.0], reverse=True)
    neg_sum = sum(v for v in fams if v < 0.0)
    pos_fused = 0.0
    for idx, val in enumerate(pos_fams):
        # Covariance discount grows sub-additively with each additional positive family
        weight = 1.0 / (1.0 + rho * idx)
        pos_fused += weight * val
    raw_log_bf = float(pos_fused + neg_sum)

    platt = apply_platt_calibration(raw_log_bf, cfg)
    return {
        "family_a_lidar_bf": round(float(fam_a), 3),
        "family_b_cropmark_bf": round(float(fam_b), 3),
        "family_c_sar_optical_bf": round(float(fam_c), 3),
        "family_d_context_bf": round(float(fam_d), 3),
        "raw_log_bf": round(raw_log_bf, 3),
        "calibrated_log_bf": platt["calibrated_log_bf"],
        "posterior_prob": platt["posterior_prob"],
        "radial_or_ortho_score": round(sym, 3),
        "snr_sigma": round(snr, 2),
    }
