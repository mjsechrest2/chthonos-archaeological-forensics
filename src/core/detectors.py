"""Automated multi-morphology archaeological structure detectors for CHTHONOS.

Supports:
1. `detect_lidar_structures(...)`:
   - Annular / Ringwork / Barrow / Henge / Kiva matched filters (12m–130m) with
     8-sector azimuthal radial symmetry verification (rejects linear ridges/ditches).
   - Rectilinear / Orthogonal Enclosure / Roman Camp / Villa / Platform detector
     with rotated hollow-perimeter templates, 4-wall coherence, interior flatness,
     and explicit 2D FFT plow-stripe periodicity rejection.
   - Linear Earthwork / Ancient Causeway / Rampart detector via Hough line
     segments verified for archaeological bank-ditch cross-section dipoles.
2. `detect_arid_optical_structures(...)`:
   - Arid-zone stone wheel enclosures, rectilinear walled compounds, and desert
     kites on 0.3m–0.6m Esri/SWISSIMAGE RGB + optional Sentinel-1 SAR backscatter.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.fft import next_fast_len, irfft2, rfft2
from scipy.ndimage import gaussian_filter, maximum_filter, zoom as nd_zoom
from scipy.signal import fftconvolve
from skimage.transform import probabilistic_hough_line

from .connectors import pixel_to_wgs84, wgs84_to_pixel
from .lidar_viz import compute_multi_slrm, compute_slrm, compute_svf


# ---------------------------------------------------------------------------
# Shared Signal-Processing Helpers
# ---------------------------------------------------------------------------

def _robust_normalize(arr: np.ndarray, clip_sigma: float = 4.5) -> Tuple[np.ndarray, float]:
    """Return zero-mean MAD-normalized array (clipped) and the MAD scale."""
    valid = np.isfinite(arr)
    if np.mean(valid) < 0.1:
        return np.zeros_like(arr, dtype=np.float32), 1.0
    vals = arr[valid]
    med = float(np.median(vals))
    mad = float(np.median(np.abs(vals - med))) * 1.4826
    scale = max(mad, 0.015)  # floor at 1.5 cm so ultra-flat tiles don't explode noise
    norm = np.where(valid, (arr - med) / scale, 0.0).astype(np.float32)
    norm = np.clip(norm, -clip_sigma, clip_sigma)
    return norm, scale


def _compute_plow_fft_score(patch: np.ndarray) -> float:
    """Measure directional narrow-band periodic agricultural plowing / forestry furrow energy in [0, 1].

    Plowed fields concentrate mid-high spatial frequency power into a sharp conjugate pair of
    directional peaks (high azimuthal anisotropy at a specific furrow wavelength); isolated mounds,
    barrows, and enclosures distribute spectral power smoothly across orientations.
    """
    h, w = patch.shape
    if h < 24 or w < 24:
        return 0.0
    p = np.nan_to_num(patch, nan=0.0).astype(np.float32)
    p = p - float(np.mean(p))
    if float(np.std(p)) < 1e-5:
        return 0.0
    win = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32)
    spec = np.abs(np.fft.fftshift(np.fft.fft2(p * win))) ** 2
    cy, cx = h // 2, w // 2
    yy, xx = np.mgrid[:h, :w]
    dy = (yy - cy).astype(np.float32)
    dx = (xx - cx).astype(np.float32)
    rr = np.hypot(dy, dx)
    # Furrow wavelength band: ~3px to ~12px (spatial frequencies min(h,w)/12 .. min(h,w)/3)
    r_min = max(4.0, min(h, w) / 12.0)
    r_max = min(h, w) / 2.8
    ann = (rr >= r_min) & (rr <= r_max)
    if np.sum(ann) < 30:
        return 0.0
    # Compute orientation-binned power across 18 half-circle bins (0..180 deg) in the furrow band
    ang = (np.arctan2(dy[ann], dx[ann]) % math.pi) / math.pi  # [0, 1)
    bins = np.floor(ang * 18.0).astype(int) % 18
    vals = spec[ann]
    # Use top-quartile energy per orientation bin to detect sharp directional harmonics
    bin_e = np.zeros(18, dtype=np.float64)
    for b in range(18):
        bv = vals[bins == b]
        if bv.size > 0:
            bin_e[b] = float(np.percentile(bv, 95))
    med_b = float(np.median(bin_e)) + 1e-12
    anisotropy = float(np.max(bin_e)) / med_b
    # Isotropic mounds/rings: anisotropy ~ 1.2–3.5; rectilinear boxes: ~ 3–6; parallel plow stripes: > 12–80
    score = float(np.clip((math.log10(max(anisotropy, 1.0)) - 0.85) / 0.85, 0.0, 1.0))
    return score


def _mean_local_slope_deg(dtm: np.ndarray, r: int, c: int, rad_px: int, pixel_size_m: float) -> float:
    h, w = dtm.shape
    r0, r1 = max(0, r - rad_px), min(h, r + rad_px + 1)
    c0, c1 = max(0, c - rad_px), min(w, c + rad_px + 1)
    sub = dtm[r0:r1, c0:c1]
    if np.mean(np.isfinite(sub)) < 0.5:
        return 0.0
    med = float(np.nanmedian(sub))
    sub_f = np.where(np.isfinite(sub), sub, med)
    gy, gx = np.gradient(sub_f, max(float(pixel_size_m), 0.1))
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    return float(np.nanmean(slope))


def _nms_candidates(cands: List[Dict[str, Any]], min_dist_m: float = 24.0) -> List[Dict[str, Any]]:
    """Non-maximum suppression keeping highest-scoring candidate within adaptive separation."""
    cands_sorted = sorted(
        cands,
        key=lambda d: float(d["snr_sigma"]) * (0.5 + 0.5 * float(d["radial_or_ortho_score"])),
        reverse=True,
    )
    kept: List[Dict[str, Any]] = []
    for cand in cands_sorted:
        r, c = cand["_work_r"], cand["_work_c"]
        pix = cand["_work_pix"]
        rad_a = max(min_dist_m, 0.55 * float(cand["diameter_or_length_m"]))
        too_close = False
        for prev in kept:
            dist_m = math.hypot(r - prev["_work_r"], c - prev["_work_c"]) * pix
            rad_b = max(min_dist_m, 0.55 * float(prev["diameter_or_length_m"]))
            if dist_m < max(rad_a, rad_b) * 0.75:
                too_close = True
                break
        if not too_close:
            kept.append(cand)
    return kept


# ---------------------------------------------------------------------------
# Template Builders (Zero-Mean Unit-Energy Matched Filters)
# ---------------------------------------------------------------------------

def _make_ring_kernel(radius_px: float, bank_width_px: float) -> np.ndarray:
    """Annular bank-ditch matched filter: positive ring at r=R, negative inner/outer flanking moats."""
    half = int(math.ceil(radius_px + 2.2 * bank_width_px))
    yy, xx = np.mgrid[-half : half + 1, -half : half + 1].astype(np.float32)
    rr = np.hypot(yy, xx)
    w = max(1.4, float(bank_width_px))
    pos = np.exp(-0.5 * ((rr - radius_px) / w) ** 2)
    neg_out = np.exp(-0.5 * ((rr - (radius_px + 1.7 * w)) / (1.1 * w)) ** 2)
    neg_in = np.exp(-0.5 * ((rr - max(0.0, radius_px - 1.7 * w)) / (1.1 * w)) ** 2)
    k = pos - 0.55 * neg_out - 0.45 * neg_in
    k[rr > radius_px + 2.6 * w] = 0.0
    mask = rr <= radius_px + 2.6 * w
    k[mask] -= float(np.mean(k[mask]))
    norm = float(np.sqrt(np.sum(k ** 2))) + 1e-8
    return (k / norm).astype(np.float32)


def _make_barrow_kernel(radius_px: float) -> np.ndarray:
    """Barrow/mound + surrounding ring-ditch Mexican-hat dipole template."""
    half = int(math.ceil(radius_px * 1.9))
    yy, xx = np.mgrid[-half : half + 1, -half : half + 1].astype(np.float32)
    rr = np.hypot(yy, xx)
    sig_m = max(1.5, radius_px * 0.48)
    mound = np.exp(-0.5 * (rr / sig_m) ** 2)
    ditch = np.exp(-0.5 * ((rr - radius_px * 1.15) / max(1.3, radius_px * 0.25)) ** 2)
    k = mound - 0.75 * ditch
    mask = rr <= radius_px * 1.75
    k[~mask] = 0.0
    k[mask] -= float(np.mean(k[mask]))
    norm = float(np.sqrt(np.sum(k ** 2))) + 1e-8
    return (k / norm).astype(np.float32)


def _make_platform_mound_kernel(radius_px: float) -> np.ndarray:
    """Flat-topped platform / large earthen mound matched filter (positive core plateau vs surrounding apron)."""
    half = int(math.ceil(radius_px * 1.65))
    yy, xx = np.mgrid[-half : half + 1, -half : half + 1].astype(np.float32)
    rr = np.hypot(yy, xx)
    # Smooth super-Gaussian plateau inside radius_px, negative ring apron from 1.1R to 1.6R
    plateau = np.exp(-0.5 * (rr / max(2.0, radius_px * 0.85)) ** 4)
    mask = rr <= radius_px * 1.60
    k = np.where(mask, plateau, 0.0).astype(np.float32)
    k[mask] -= float(np.mean(k[mask]))
    norm = float(np.sqrt(np.sum(k ** 2))) + 1e-8
    return (k / norm).astype(np.float32)


def _make_rect_kernel(length_px: float, width_px: float, angle_deg: float, wall_w_px: float = 2.5) -> np.ndarray:
    """Oriented rectangular enclosure perimeter bank-ditch template."""
    diag = math.hypot(length_px, width_px) * 0.5 + 2.5 * wall_w_px
    half = int(math.ceil(diag))
    yy, xx = np.mgrid[-half : half + 1, -half : half + 1].astype(np.float32)
    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)
    xr = xx * ct + yy * st
    yr = -xx * st + yy * ct
    hl, hw = length_px * 0.5, width_px * 0.5

    # Signed Chebyshev-like distance to rectangle boundary
    dx = np.abs(xr) - hl
    dy = np.abs(yr) - hw
    # Distance to perimeter edge
    outside = np.hypot(np.maximum(dx, 0.0), np.maximum(dy, 0.0))
    inside = np.minimum(np.maximum(dx, dy), 0.0)
    sdf = outside + inside  # 0 on perimeter, >0 outside, <0 inside

    w = max(1.5, float(wall_w_px))
    wall = np.exp(-0.5 * (sdf / w) ** 2)
    flank_out = np.exp(-0.5 * ((sdf - 1.8 * w) / (1.1 * w)) ** 2)
    flank_in = np.exp(-0.5 * ((sdf + 1.8 * w) / (1.1 * w)) ** 2)
    k = wall - 0.5 * flank_out - 0.5 * flank_in
    mask = (np.abs(xr) <= hl + 2.8 * w) & (np.abs(yr) <= hw + 2.8 * w)
    k[~mask] = 0.0
    k[mask] -= float(np.mean(k[mask]))
    norm = float(np.sqrt(np.sum(k ** 2))) + 1e-8
    return (k / norm).astype(np.float32)


# ---------------------------------------------------------------------------
# Azimuthal / Wall Symmetry Verifiers
# ---------------------------------------------------------------------------

def _measure_annular_symmetry(
    slrm: np.ndarray,
    r: int,
    c: int,
    radius_px: float,
    is_barrow: bool,
    sign: float,
) -> Tuple[float, float, float, float]:
    """Evaluate 8-sector azimuthal coherence around (r, c).

    Returns (radial_sym_score [0..1], azimuth_coverage [0..1], bank_ditch_contrast_m, relief_amp_m).
    Ensures linear ridges/ditches cannot masquerade as rings or barrows.
    """
    h, w = slrm.shape
    rad_out = int(math.ceil(radius_px * 1.65)) + 2
    r0, r1 = max(0, r - rad_out), min(h, r + rad_out + 1)
    c0, c1 = max(0, c - rad_out), min(w, c + rad_out + 1)
    patch = slrm[r0:r1, c0:c1]
    if patch.size < 49 or np.mean(np.isfinite(patch)) < 0.7:
        return 0.0, 0.0, 0.0, 0.0

    yy, xx = np.mgrid[r0:r1, c0:c1]
    dy = (yy - r).astype(np.float32)
    dx = (xx - c).astype(np.float32)
    rr = np.hypot(dy, dx)
    ang = (np.arctan2(dy, dx) + math.pi) / (2.0 * math.pi)  # [0, 1)
    sectors = np.floor(ang * 8.0).astype(int) % 8

    valid = np.isfinite(patch)
    bw = max(2.0, radius_px * 0.25)

    if is_barrow:
        core_mask = (rr <= max(2.0, radius_px * 0.55)) & valid
        ring_mask = (rr >= radius_px * 0.85) & (rr <= radius_px * 1.45) & valid
        if np.sum(core_mask) < 5 or np.sum(ring_mask) < 12:
            return 0.0, 0.0, 0.0, 0.0
        core_val = float(np.median(patch[core_mask]))
        # Measure contrast from central mound to each of the 8 surrounding ditch/exterior sectors
        sec_contrasts = []
        for s in range(8):
            sm = ring_mask & (sectors == s)
            if np.sum(sm) >= 2:
                sec_contrasts.append(sign * (core_val - float(np.median(patch[sm]))))
        if len(sec_contrasts) < 6:
            return 0.0, 0.0, 0.0, 0.0
        sc = np.asarray(sec_contrasts, dtype=np.float32)
        pos_frac = float(np.mean(sc > 0.04))  # > 4cm positive mound-to-ring drop
        mean_c = float(np.mean(sc))
        std_c = float(np.std(sc))
        # High symmetry when mean contrast is positive and azimuthal variation is small
        cv = std_c / (abs(mean_c) + 0.05)
        r_sym = float(np.clip(pos_frac * (1.0 - 0.55 * min(cv, 1.5)), 0.0, 1.0))
        contrast = abs(mean_c)
        # Relief amplitude within bounding box
        p_vals = patch[valid & (rr <= radius_px * 1.45)]
        amp = float(np.percentile(p_vals, 98) - np.percentile(p_vals, 2)) if p_vals.size > 8 else contrast
        return r_sym, pos_frac, contrast, amp
    else:
        ring_mask = (np.abs(rr - radius_px) <= bw) & valid
        out_mask = (rr >= radius_px + 1.1 * bw) & (rr <= radius_px + 2.4 * bw) & valid
        in_mask = (rr <= max(1.5, radius_px - 1.1 * bw)) & valid
        if np.sum(ring_mask) < 12 or (np.sum(out_mask) < 10 and np.sum(in_mask) < 6):
            return 0.0, 0.0, 0.0, 0.0
        sec_contrasts = []
        for s in range(8):
            rm = ring_mask & (sectors == s)
            om = (out_mask | in_mask) & (sectors == s)
            if np.sum(rm) >= 2 and np.sum(om) >= 2:
                diff = sign * (float(np.median(patch[rm])) - float(np.median(patch[om])))
                sec_contrasts.append(diff)
        if len(sec_contrasts) < 6:
            return 0.0, 0.0, 0.0, 0.0
        sc = np.asarray(sec_contrasts, dtype=np.float32)
        pos_frac = float(np.mean(sc > 0.03))
        mean_c = float(np.mean(sc))
        std_c = float(np.std(sc))
        cv = std_c / (abs(mean_c) + 0.05)
        r_sym = float(np.clip(pos_frac * (1.0 - 0.55 * min(cv, 1.5)), 0.0, 1.0))
        contrast = abs(mean_c)
        p_vals = patch[valid & (rr <= radius_px + 2.0 * bw)]
        amp = float(np.percentile(p_vals, 98) - np.percentile(p_vals, 2)) if p_vals.size > 8 else contrast
        return r_sym, pos_frac, contrast, amp


def _measure_rect_coherence(
    slrm: np.ndarray,
    r: int,
    c: int,
    length_px: float,
    width_px: float,
    angle_deg: float,
    sign: float,
) -> Tuple[float, float, float, float, float]:
    """Evaluate 4-wall continuity & interior flatness of an oriented rectangular enclosure.

    Returns (ortho_score [0..1], wall_coverage [0..1], wall_contrast_m, relief_amp_m, interior_elev_m).
    """
    h, w = slrm.shape
    rad = int(math.ceil(math.hypot(length_px, width_px) * 0.6)) + 4
    r0, r1 = max(0, r - rad), min(h, r + rad + 1)
    c0, c1 = max(0, c - rad), min(w, c + rad + 1)
    patch = slrm[r0:r1, c0:c1]
    if patch.size < 100 or np.mean(np.isfinite(patch)) < 0.7:
        return 0.0, 0.0, 0.0, 0.0, 0.0

    yy, xx = np.mgrid[r0:r1, c0:c1]
    dy = (yy - r).astype(np.float32)
    dx = (xx - c).astype(np.float32)
    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)
    xr = dx * ct + dy * st
    yr = -dx * st + dy * ct
    hl, hw = length_px * 0.5, width_px * 0.5
    bw = max(2.2, min(hl, hw) * 0.16)
    valid = np.isfinite(patch)

    # 4 sides: +x, -x, +y, -y
    side_masks = [
        (np.abs(xr - hl) <= bw) & (np.abs(yr) <= hw * 0.88) & valid,
        (np.abs(xr + hl) <= bw) & (np.abs(yr) <= hw * 0.88) & valid,
        (np.abs(yr - hw) <= bw) & (np.abs(xr) <= hl * 0.88) & valid,
        (np.abs(yr + hw) <= bw) & (np.abs(xr) <= hl * 0.88) & valid,
    ]
    flank_masks = [
        (np.abs(xr - (hl + 2.0 * bw)) <= bw) & (np.abs(yr) <= hw * 0.9) & valid,
        (np.abs(xr + (hl + 2.0 * bw)) <= bw) & (np.abs(yr) <= hw * 0.9) & valid,
        (np.abs(yr - (hw + 2.0 * bw)) <= bw) & (np.abs(xr) <= hl * 0.9) & valid,
        (np.abs(yr + (hw + 2.0 * bw)) <= bw) & (np.abs(xr) <= hl * 0.9) & valid,
    ]
    interior_mask = (np.abs(xr) <= max(2.0, hl - 1.6 * bw)) & (np.abs(yr) <= max(2.0, hw - 1.6 * bw)) & valid
    exterior_mask = (
        (np.abs(xr) <= hl + 2.8 * bw)
        & (np.abs(yr) <= hw + 2.8 * bw)
        & ((np.abs(xr) >= hl + 1.2 * bw) | (np.abs(yr) >= hw + 1.2 * bw))
        & valid
    )
    if np.sum(interior_mask) < 12 or np.sum(exterior_mask) < 12:
        return 0.0, 0.0, 0.0, 0.0, 0.0

    side_contrasts = []
    for sm, fm in zip(side_masks, flank_masks):
        if np.sum(sm) >= 4 and np.sum(fm) >= 4:
            side_contrasts.append(sign * (float(np.median(patch[sm])) - float(np.median(patch[fm]))))
    if len(side_contrasts) < 4:
        return 0.0, 0.0, 0.0, 0.0, 0.0

    sc = np.asarray(side_contrasts, dtype=np.float32)
    wall_cov = float(np.mean(sc > 0.03))
    mean_c = float(np.mean(sc))
    std_c = float(np.std(sc))
    cv = std_c / (abs(mean_c) + 0.05)

    # Interior flatness bonus: real enclosures / Roman camps / platforms have calmer interior than perimeter
    int_std = float(np.std(patch[interior_mask]))
    all_std = float(np.std(patch[valid])) + 1e-5
    flatness = float(np.clip(1.0 - 0.5 * (int_std / all_std), 0.2, 1.0))

    ortho_score = float(np.clip(wall_cov * (1.0 - 0.45 * min(cv, 1.5)) * (0.65 + 0.35 * flatness), 0.0, 1.0))
    interior_elev = float(np.median(patch[interior_mask]) - np.median(patch[exterior_mask]))
    p_vals = patch[valid]
    amp = float(np.percentile(p_vals, 98) - np.percentile(p_vals, 2))
    return ortho_score, wall_cov, abs(mean_c), amp, interior_elev


# ---------------------------------------------------------------------------
# 1. LiDAR Multi-Morphology Structure Detector
# ---------------------------------------------------------------------------

def detect_lidar_structures(
    dtm: np.ndarray,
    pixel_size_m: float,
    meta: Dict[str, Any],
    min_snr: float = 3.2,
    max_candidates: int = 25,
    include_rectilinear_v2: bool = False,
) -> List[Dict[str, Any]]:
    """Detect archaeological earthworks in a bare-earth LiDAR DTM.

    Combines:
      (a) Annular / Ringwork / Barrow / Henge / Kiva matched filters (12m–130m)
      (b) Rectilinear / Orthogonal Enclosure / Roman Camp / Villa / Platform (24m–150m)
      (c) Linear Earthwork / Ancient Causeway / Rampart (60m–220m)

    Returns list of candidate dicts sorted by descending composite score.
    """
    if dtm.ndim != 2 or min(dtm.shape) < 40:
        return []
    valid_frac = float(np.mean(np.isfinite(dtm)))
    if valid_frac < 0.25:
        return []

    pix_orig = float(pixel_size_m)
    h_orig, w_orig = dtm.shape

    # Work at ~1.0m resolution for matched filtering if input is dense 0.5m over large tile (speedup 4-8x)
    scale_factor = 1.0
    if pix_orig < 0.8 and max(h_orig, w_orig) > 650:
        scale_factor = pix_orig / 1.0  # e.g. 0.5 -> downsample by 2x
        med = float(np.nanmedian(dtm))
        filled = np.where(np.isfinite(dtm), dtm, med).astype(np.float32)
        work_dtm = nd_zoom(filled, scale_factor, order=1).astype(np.float32)
        valid_ds = nd_zoom(np.isfinite(dtm).astype(np.float32), scale_factor, order=0) > 0.5
        work_dtm[~valid_ds] = np.nan
        work_pix = pix_orig / scale_factor
    else:
        work_dtm = dtm.astype(np.float32, copy=False)
        work_pix = pix_orig

    wh, ww = work_dtm.shape
    slrms = compute_multi_slrm(work_dtm, work_pix, scales_m=(8.0, 18.0, 35.0))
    slrm_small = slrms["slrm_8m"]
    slrm_med = slrms["slrm_18m"]
    slrm_large = slrms["slrm_35m"]

    norm_small, _ = _robust_normalize(slrm_small)
    norm_med, mad_med_m = _robust_normalize(slrm_med)
    norm_large, _ = _robust_normalize(slrm_large)
    valid_work = np.isfinite(work_dtm)
    tile_mad_cm = round(float(mad_med_m * 100.0), 2)

    def _center_slrm_cm(slrm_arr: np.ndarray, cr: int, cc: int, core_r_px: float) -> float:
        rc = max(2, int(round(core_r_px)))
        sub = slrm_arr[max(0, cr - rc) : min(wh, cr + rc + 1), max(0, cc - rc) : min(ww, cc + rc + 1)]
        vals = sub[np.isfinite(sub)]
        return float(np.median(vals) * 100.0) if vals.size > 0 else 0.0

    # Full-res SLRM for exact cm relief cross-check when downsampled
    slrm_full_med = slrm_med if scale_factor == 1.0 else compute_slrm(dtm, pix_orig, radius_m=18.0)

    raw_cands: List[Dict[str, Any]] = []
    border_m = 16.0

    # --- (A) Annular / Ringwork / Barrow / Henge / Kiva Detector ---
    ring_diameters_m = [16.0, 24.0, 36.0, 52.0, 76.0, 110.0]
    barrow_diameters_m = [14.0, 22.0, 34.0, 52.0]

    for is_barrow, diams in ((False, ring_diameters_m), (True, barrow_diameters_m)):
        for diam_m in diams:
            rad_px = (diam_m * 0.5) / work_pix
            if rad_px < 3.5 or rad_px * 2.8 > min(wh, ww):
                continue
            if diam_m <= 26.0:
                norm_img, slrm_ref = norm_small, slrm_small
            elif diam_m <= 64.0:
                norm_img, slrm_ref = norm_med, slrm_med
            else:
                norm_img, slrm_ref = norm_large, slrm_large

            if is_barrow:
                kern = _make_barrow_kernel(rad_px)
            else:
                bw = max(1.6, rad_px * 0.24)
                kern = _make_ring_kernel(rad_px, bw)

            resp = fftconvolve(norm_img, kern, mode="same").astype(np.float32)
            # Zero border to avoid wrap/edge artifacts
            b_px = max(int(math.ceil(border_m / work_pix)), int(math.ceil(rad_px * 1.1)))
            if b_px * 2 >= min(wh, ww):
                continue
            resp[:b_px, :] = 0.0
            resp[-b_px:, :] = 0.0
            resp[:, :b_px] = 0.0
            resp[:, -b_px:] = 0.0
            resp[~valid_work] = 0.0

            inner = resp[b_px:-b_px, b_px:-b_px]
            mad_r = float(np.median(np.abs(inner - float(np.median(inner))))) * 1.4826 + 1e-6
            snr_map = resp / mad_r

            # Check positive peaks (raised bank/mound) AND negative peaks (ring-ditch/sunken henge) for rings
            signs = (1.0,) if is_barrow else (1.0, -1.0)
            nms_sz = max(9, int(round(rad_px * 1.4)) | 1)
            for sgn in signs:
                signed_snr = sgn * snr_map
                loc_max = (signed_snr == maximum_filter(signed_snr, size=nms_sz)) & (signed_snr >= float(min_snr))
                ys, xs = np.where(loc_max)
                if ys.size == 0:
                    continue
                # Sort top 12 peaks at this scale
                order = np.argsort(signed_snr[ys, xs])[::-1][:12]
                for idx in order:
                    r, c = int(ys[idx]), int(xs[idx])
                    snr_val = float(signed_snr[r, c])
                    r_sym, az_cov, contrast_m, amp_m = _measure_annular_symmetry(
                        slrm_ref, r, c, rad_px, is_barrow=is_barrow, sign=sgn
                    )
                    if az_cov < 0.62 or r_sym < 0.38 or contrast_m < 0.05:
                        continue

                    # Reject deep negative karst sinkholes, bell-pits, marl pits & incised stream gullies
                    center_cm = _center_slrm_cm(slrm_ref, r, c, max(2.0, rad_px * 0.38))
                    if is_barrow and center_cm < 6.0:
                        continue
                    if (not is_barrow) and center_cm < -55.0:
                        continue

                    # Check 2D FFT plow striping in local patch
                    pr = max(24, int(round(rad_px * 1.8)))
                    p0, p1 = max(0, r - pr), min(wh, r + pr)
                    q0, q1 = max(0, c - pr), min(ww, c + pr)
                    plow_score = _compute_plow_fft_score(slrm_ref[p0:p1, q0:q1])
                    if plow_score > 0.72:
                        continue

                    slope_deg = _mean_local_slope_deg(work_dtm, r, c, max(4, int(rad_px)), work_pix)
                    # Measure full-res relief amplitude
                    orig_r = int(round(r / scale_factor))
                    orig_c = int(round(c / scale_factor))
                    fr = max(4, int(round((diam_m * 0.75) / pix_orig)))
                    fpatch = slrm_full_med[
                        max(0, orig_r - fr) : min(h_orig, orig_r + fr + 1),
                        max(0, orig_c - fr) : min(w_orig, orig_c + fr + 1),
                    ]
                    fvals = fpatch[np.isfinite(fpatch)]
                    relief_cm = float((np.percentile(fvals, 98) - np.percentile(fvals, 2)) * 100.0) if fvals.size > 10 else amp_m * 100.0
                    if relief_cm < 8.0:
                        continue

                    lat, lon = pixel_to_wgs84(orig_r, orig_c, meta)
                    morph = "barrow_mound" if is_barrow else "annular_ringwork"
                    raw_cands.append({
                        "lat": round(lat, 6),
                        "lon": round(lon, 6),
                        "row": orig_r,
                        "col": orig_c,
                        "morphology": morph,
                        "diameter_or_length_m": round(float(diam_m), 1),
                        "width_m": round(float(diam_m), 1),
                        "relief_amplitude_cm": round(relief_cm, 1),
                        "bank_ditch_contrast_cm": round(contrast_m * 100.0, 1),
                        "center_slrm_cm": round(center_cm, 1),
                        "tile_mad_cm": tile_mad_cm,
                        "snr_sigma": round(snr_val, 2),
                        "radial_or_ortho_score": round(r_sym, 3),
                        "azimuth_coverage": round(az_cov, 3),
                        "compactness": round(float(np.clip(0.75 + 0.25 * r_sym, 0.0, 1.0)), 3),
                        "plow_fft_score": round(plow_score, 3),
                        "mean_slope_deg": round(slope_deg, 2),
                        "detector_family": "lidar",
                        "meta_features": {
                            "scale_m": diam_m,
                            "dipole_sign": "positive" if sgn > 0 else "negative_ditch",
                            "center_slrm_cm": round(center_cm, 1),
                            "tile_mad_cm": tile_mad_cm,
                        },
                        "_work_r": r,
                        "_work_c": c,
                        "_work_pix": work_pix,
                    })

    # --- (A2) Large Platform Mound / Truncated Pyramid / Motte Detector (44m–150m) ---
    # Crucial for Mississippian platform mounds (Cahokia, Moundville, Toltec, Emerald) & large mottes
    slrm_macro = compute_slrm(work_dtm, work_pix, radius_m=70.0)
    norm_macro, _ = _robust_normalize(slrm_macro, clip_sigma=6.0)
    for diam_m in (46.0, 72.0, 108.0, 150.0):
        rad_px = (diam_m * 0.5) / work_pix
        if rad_px < 10.0 or rad_px * 2.5 > min(wh, ww):
            continue
        kern = _make_platform_mound_kernel(rad_px)
        resp = fftconvolve(norm_macro, kern, mode="same").astype(np.float32)
        b_px = max(int(math.ceil(border_m / work_pix)), int(math.ceil(rad_px * 0.85)))
        if b_px * 2 >= min(wh, ww):
            continue
        resp[:b_px, :] = 0.0
        resp[-b_px:, :] = 0.0
        resp[:, :b_px] = 0.0
        resp[:, -b_px:] = 0.0
        resp[~valid_work] = 0.0
        inner = resp[b_px:-b_px, b_px:-b_px]
        mad_r = float(np.median(np.abs(inner - float(np.median(inner))))) * 1.4826 + 1e-6
        snr_map = resp / mad_r
        nms_sz = max(15, int(round(rad_px * 1.2)) | 1)
        loc_max = (snr_map == maximum_filter(snr_map, size=nms_sz)) & (snr_map >= float(min_snr) + 0.5)
        ys, xs = np.where(loc_max)
        if ys.size == 0:
            continue
        order = np.argsort(snr_map[ys, xs])[::-1][:8]
        for idx in order:
            r, c = int(ys[idx]), int(xs[idx])
            snr_val = float(snr_map[r, c])
            r_sym, az_cov, contrast_m, amp_m = _measure_annular_symmetry(
                slrm_macro, r, c, rad_px, is_barrow=True, sign=1.0
            )
            # Platform mounds stand prominently above a flat surrounding apron across >= 6/8 sectors
            if az_cov < 0.74 or r_sym < 0.45 or contrast_m < 0.45:
                continue
            center_cm = _center_slrm_cm(slrm_macro, r, c, max(3.0, rad_px * 0.45))
            if center_cm < 25.0:
                continue
            pr = max(28, int(round(rad_px * 1.5)))
            p0, p1 = max(0, r - pr), min(wh, r + pr)
            q0, q1 = max(0, c - pr), min(ww, c + pr)
            plow_score = _compute_plow_fft_score(slrm_med[p0:p1, q0:q1])
            if plow_score > 0.68:
                continue
            slope_deg = _mean_local_slope_deg(work_dtm, r, c, max(6, int(rad_px)), work_pix)
            orig_r = int(round(r / scale_factor))
            orig_c = int(round(c / scale_factor))
            lat, lon = pixel_to_wgs84(orig_r, orig_c, meta)
            raw_cands.append({
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "row": orig_r,
                "col": orig_c,
                "morphology": "stepped_platform" if diam_m >= 60.0 else "barrow_mound",
                "diameter_or_length_m": round(float(diam_m), 1),
                "width_m": round(float(diam_m), 1),
                "relief_amplitude_cm": round(max(amp_m, contrast_m) * 100.0, 1),
                "bank_ditch_contrast_cm": round(contrast_m * 100.0, 1),
                "center_slrm_cm": round(center_cm, 1),
                "tile_mad_cm": tile_mad_cm,
                "snr_sigma": round(snr_val, 2),
                "radial_or_ortho_score": round(r_sym, 3),
                "azimuth_coverage": round(az_cov, 3),
                "compactness": round(float(np.clip(0.75 + 0.25 * r_sym, 0.0, 1.0)), 3),
                "plow_fft_score": round(plow_score, 3),
                "mean_slope_deg": round(slope_deg, 2),
                "detector_family": "lidar",
                "meta_features": {
                    "scale_m": diam_m,
                    "dipole_sign": "platform_plateau",
                    "center_slrm_cm": round(center_cm, 1),
                    "tile_mad_cm": tile_mad_cm,
                },
                "_work_r": r,
                "_work_c": c,
                "_work_pix": work_pix,
            })

    # --- (B) Rectilinear / Orthogonal Enclosure / Roman Camp / Platform Detector ---
    rect_configs = [
        (32.0, 32.0),
        (52.0, 44.0),
        (78.0, 62.0),
        (115.0, 90.0),
    ]
    angles_deg = (0.0, 22.5, 45.0, 67.5)

    for length_m, width_m in rect_configs:
        len_px = length_m / work_pix
        wid_px = width_m / work_pix
        if wid_px < 12.0 or len_px * 1.45 > min(wh, ww):
            continue
        norm_img = norm_med if length_m <= 65.0 else norm_large
        slrm_ref = slrm_med if length_m <= 65.0 else slrm_large
        wall_w_px = max(2.0, wid_px * 0.09)

        best_snr = np.zeros((wh, ww), dtype=np.float32)
        best_ang = np.zeros((wh, ww), dtype=np.float32)
        best_sgn = np.ones((wh, ww), dtype=np.float32)

        b_px = max(int(math.ceil(border_m / work_pix)), int(math.ceil(len_px * 0.65)))
        if b_px * 2 >= min(wh, ww):
            continue

        for ang in angles_deg:
            kern = _make_rect_kernel(len_px, wid_px, ang, wall_w_px=wall_w_px)
            resp = fftconvolve(norm_img, kern, mode="same").astype(np.float32)
            resp[:b_px, :] = 0.0
            resp[-b_px:, :] = 0.0
            resp[:, :b_px] = 0.0
            resp[:, -b_px:] = 0.0
            resp[~valid_work] = 0.0
            inner = resp[b_px:-b_px, b_px:-b_px]
            mad_r = float(np.median(np.abs(inner - float(np.median(inner))))) * 1.4826 + 1e-6
            snr_a = resp / mad_r
            abs_snr = np.abs(snr_a)
            better = abs_snr > best_snr
            best_snr[better] = abs_snr[better]
            best_ang[better] = ang
            best_sgn[better] = np.where(snr_a[better] >= 0, 1.0, -1.0)

        nms_sz = max(15, int(round(wid_px * 0.9)) | 1)
        loc_max = (best_snr == maximum_filter(best_snr, size=nms_sz)) & (best_snr >= float(min_snr) + 0.2)
        ys, xs = np.where(loc_max)
        if ys.size > 0:
            order = np.argsort(best_snr[ys, xs])[::-1][:8]
            for idx in order:
                r, c = int(ys[idx]), int(xs[idx])
                snr_val = float(best_snr[r, c])
                ang = float(best_ang[r, c])
                sgn = float(best_sgn[r, c])
                ortho, wcov, contrast_m, amp_m, int_elev = _measure_rect_coherence(
                    slrm_ref, r, c, len_px, wid_px, ang, sign=sgn
                )
                if wcov < 0.74 or ortho < 0.40 or contrast_m < 0.05:
                    continue
                center_cm = _center_slrm_cm(slrm_ref, r, c, max(3.0, wid_px * 0.28))
                if center_cm < -60.0:
                    continue

                pr = max(28, int(round(len_px * 0.75)))
                p0, p1 = max(0, r - pr), min(wh, r + pr)
                q0, q1 = max(0, c - pr), min(ww, c + pr)
                plow_score = _compute_plow_fft_score(slrm_ref[p0:p1, q0:q1])
                if plow_score > 0.65:
                    continue

                slope_deg = _mean_local_slope_deg(work_dtm, r, c, max(6, int(wid_px * 0.5)), work_pix)
                orig_r = int(round(r / scale_factor))
                orig_c = int(round(c / scale_factor))
                relief_cm = max(amp_m * 100.0, contrast_m * 100.0)
                if relief_cm < 10.0:
                    continue

                lat, lon = pixel_to_wgs84(orig_r, orig_c, meta)
                morph = "stepped_platform" if int_elev > 0.35 else "rectilinear_enclosure"
                raw_cands.append({
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "row": orig_r,
                    "col": orig_c,
                    "morphology": morph,
                    "diameter_or_length_m": round(float(length_m), 1),
                    "width_m": round(float(width_m), 1),
                    "relief_amplitude_cm": round(relief_cm, 1),
                    "bank_ditch_contrast_cm": round(contrast_m * 100.0, 1),
                    "center_slrm_cm": round(center_cm, 1),
                    "tile_mad_cm": tile_mad_cm,
                    "snr_sigma": round(snr_val, 2),
                    "radial_or_ortho_score": round(ortho, 3),
                    "azimuth_coverage": round(wcov, 3),
                    "compactness": round(float(width_m / length_m), 3),
                    "plow_fft_score": round(plow_score, 3),
                    "mean_slope_deg": round(slope_deg, 2),
                    "detector_family": "lidar",
                    "meta_features": {
                        "orientation_deg": ang,
                        "interior_elevation_cm": round(int_elev * 100.0, 1),
                        "dipole_sign": "positive_bank" if sgn > 0 else "negative_ditch",
                        "center_slrm_cm": round(center_cm, 1),
                        "tile_mad_cm": tile_mad_cm,
                    },
                    "_work_r": r,
                    "_work_c": c,
                    "_work_pix": work_pix,
                })

    # --- (C) Linear Earthwork / Ancient Causeway / Rampart Detector ---
    # Identify strong bank ridges paired with flanking ditch depressions
    ridge_mask = (norm_med > 2.2) & valid_work
    min_line_px = max(35, int(round(55.0 / work_pix)))
    if int(np.sum(ridge_mask)) >= min_line_px and min(wh, ww) > min_line_px + 20:
        lines = probabilistic_hough_line(
            ridge_mask,
            threshold=max(25, int(min_line_px * 0.55)),
            line_length=min_line_px,
            line_gap=max(4, int(round(6.0 / work_pix))),
            rng=42,
        )
        # Keep up to 5 strongest distinct linear earthworks
        scored_lines = []
        for (x0, y0), (x1, y1) in lines[:40]:
            seg_len_px = math.hypot(x1 - x0, y1 - y0)
            seg_len_m = seg_len_px * work_pix
            if seg_len_m < 55.0 or seg_len_m > 300.0:
                continue
            # Sample along centerline & perpendicular flanks (+/- 6m) to verify bank-ditch cross-section
            n_s = max(12, int(seg_len_px // 2))
            xs_l = np.linspace(x0, x1, n_s)
            ys_l = np.linspace(y0, y1, n_s)
            nx = -(y1 - y0) / (seg_len_px + 1e-6)
            ny = (x1 - x0) / (seg_len_px + 1e-6)
            flank_px = max(3.0, 7.0 / work_pix)

            def _sample(xx_a: np.ndarray, yy_a: np.ndarray) -> np.ndarray:
                ri = np.clip(np.round(yy_a).astype(int), 0, wh - 1)
                ci = np.clip(np.round(xx_a).astype(int), 0, ww - 1)
                return slrm_med[ri, ci]

            center_v = _sample(xs_l, ys_l)
            left_v = _sample(xs_l + nx * flank_px, ys_l + ny * flank_px)
            right_v = _sample(xs_l - nx * flank_px, ys_l - ny * flank_px)
            ok = np.isfinite(center_v) & np.isfinite(left_v) & np.isfinite(right_v)
            if np.mean(ok) < 0.7:
                continue
            flank_min = np.minimum(left_v[ok], right_v[ok])
            contrast_m = float(np.median(center_v[ok] - flank_min))
            # Exclude steep natural escarpments (where one side is vastly higher than the other)
            asym = float(abs(np.median(left_v[ok]) - np.median(right_v[ok])))
            if contrast_m < 0.14 or asym > contrast_m * 1.4:
                continue
            # Require coherent positive ridge along >=70% of segment
            coherence = float(np.mean((center_v[ok] - 0.5 * (left_v[ok] + right_v[ok])) > 0.06))
            if coherence < 0.65:
                continue
            # Estimate SNR relative to local SLRM MAD
            mad_s = float(np.nanmedian(np.abs(slrm_med[valid_work]))) * 1.4826 + 0.02
            snr_l = float(contrast_m / mad_s)
            if snr_l < float(min_snr) + 0.4:
                continue
            mr, mc = int(round(0.5 * (y0 + y1))), int(round(0.5 * (x0 + x1)))
            scored_lines.append((snr_l * coherence, mr, mc, seg_len_m, contrast_m, coherence, snr_l, math.degrees(math.atan2(y1 - y0, x1 - x0))))

        scored_lines.sort(reverse=True)
        for _, mr, mc, seg_len_m, contrast_m, coh, snr_l, ang in scored_lines[:4]:
            pr = max(24, int(round(min(seg_len_m * 0.4, 50.0) / work_pix)))
            p0, p1 = max(0, mr - pr), min(wh, mr + pr)
            q0, q1 = max(0, mc - pr), min(ww, mc + pr)
            plow_score = _compute_plow_fft_score(slrm_med[p0:p1, q0:q1])
            if plow_score > 0.65:
                continue
            slope_deg = _mean_local_slope_deg(work_dtm, mr, mc, 8, work_pix)
            center_cm = _center_slrm_cm(slrm_med, mr, mc, 3.0)
            orig_r = int(round(mr / scale_factor))
            orig_c = int(round(mc / scale_factor))
            lat, lon = pixel_to_wgs84(orig_r, orig_c, meta)
            raw_cands.append({
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "row": orig_r,
                "col": orig_c,
                "morphology": "linear_earthwork",
                "diameter_or_length_m": round(float(seg_len_m), 1),
                "width_m": round(12.0, 1),
                "relief_amplitude_cm": round(contrast_m * 100.0, 1),
                "bank_ditch_contrast_cm": round(contrast_m * 100.0, 1),
                "center_slrm_cm": round(center_cm, 1),
                "tile_mad_cm": tile_mad_cm,
                "snr_sigma": round(snr_l, 2),
                "radial_or_ortho_score": round(coh, 3),
                "azimuth_coverage": round(coh, 3),
                "compactness": round(float(12.0 / max(seg_len_m, 12.0)), 3),
                "plow_fft_score": round(plow_score, 3),
                "mean_slope_deg": round(slope_deg, 2),
                "detector_family": "lidar",
                "meta_features": {
                    "orientation_deg": round(ang, 1),
                    "center_slrm_cm": round(center_cm, 1),
                    "tile_mad_cm": tile_mad_cm,
                },
                "_work_r": mr,
                "_work_c": mc,
                "_work_pix": work_pix,
            })

    if include_rectilinear_v2:
        rect_v2_cands = detect_rectilinear_earthworks_v2(
            dtm,
            pixel_size_m=pixel_size_m,
            meta=meta,
            min_snr=min_snr,
            max_candidates=max(10, int(max_candidates)),
        )
        for rc in rect_v2_cands:
            rc_copy = dict(rc)
            rc_copy["_work_r"] = int(round(float(rc_copy["row"]) * scale_factor))
            rc_copy["_work_c"] = int(round(float(rc_copy["col"]) * scale_factor))
            rc_copy["_work_pix"] = work_pix
            raw_cands.append(rc_copy)

    kept = _nms_candidates(raw_cands, min_dist_m=24.0)[: int(max_candidates)]
    for d in kept:
        d.pop("_work_r", None)
        d.pop("_work_c", None)
        d.pop("_work_pix", None)
    return kept


# ---------------------------------------------------------------------------
# 1b. CHTHONOS v2.0 Specialized Rectilinear Earthwork Detector
#     (Roman Marching Camps, Medieval Moated Manors, Prehistoric Enclosures)
# ---------------------------------------------------------------------------

def _make_rect_v2_kernel(
    length_px: float,
    width_px: float,
    angle_deg: float,
    wall_w_px: float = 2.6,
    corner_round_frac: float = 0.12,
) -> np.ndarray:
    """Oriented rounded-corner ("playing-card") rectilinear bank-ditch perimeter kernel."""
    diag = math.hypot(length_px, width_px) * 0.5 + 2.6 * wall_w_px
    half = int(math.ceil(diag))
    yy, xx = np.mgrid[-half : half + 1, -half : half + 1].astype(np.float32)
    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)
    xr = xx * ct + yy * st
    yr = -xx * st + yy * ct
    hl, hw = length_px * 0.5, width_px * 0.5
    rc = min(hl, hw) * float(corner_round_frac)

    # Signed distance to rounded rectangle perimeter (0 on wall, >0 outside, <0 inside)
    qx = np.abs(xr) - max(1.0, hl - rc)
    qy = np.abs(yr) - max(1.0, hw - rc)
    sdf = np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0) - rc

    w = max(1.5, float(wall_w_px))
    wall = np.exp(-0.5 * (sdf / w) ** 2)
    flank_out = np.exp(-0.5 * ((sdf - 1.9 * w) / (1.15 * w)) ** 2)
    flank_in = np.exp(-0.5 * ((sdf + 1.9 * w) / (1.15 * w)) ** 2)
    k = wall - 0.52 * flank_out - 0.48 * flank_in
    mask = (np.abs(xr) <= hl + 3.0 * w) & (np.abs(yr) <= hw + 3.0 * w)
    k[~mask] = 0.0
    k[mask] -= float(np.mean(k[mask]))
    norm = float(np.sqrt(np.sum(k ** 2))) + 1e-8
    return (k / norm).astype(np.float32)


def _verify_rect_v2_candidate(
    slrm: np.ndarray,
    svf_local: np.ndarray,
    r: int,
    c: int,
    length_px: float,
    width_px: float,
    angle_deg: float,
    sign: float,
) -> Dict[str, float]:
    """Verify >=3/4 continuous bank/moat sides, interior coherence, and outer-perimeter isolation."""
    zero = {
        "valid": 0.0,
        "sides_verified": 0.0,
        "wall_coverage": 0.0,
        "ortho_score": 0.0,
        "wall_contrast_m": 0.0,
        "svf_contrast": 0.0,
        "relief_amp_m": 0.0,
        "interior_elev_m": 0.0,
        "interior_flatness": 0.0,
        "isolation_score": 0.0,
        "corner_coherence": 0.0,
    }
    h, w = slrm.shape
    hl, hw = length_px * 0.5, width_px * 0.5
    # Need extra margin to inspect collinear outer-perimeter extensions past corners
    ext_len = max(6.0, 0.35 * min(length_px, width_px))
    rad = int(math.ceil(math.hypot(hl + ext_len, hw + ext_len))) + 4
    r0, r1 = max(0, r - rad), min(h, r + rad + 1)
    c0, c1 = max(0, c - rad), min(w, c + rad + 1)
    patch = slrm[r0:r1, c0:c1]
    svf_p = svf_local[r0:r1, c0:c1]
    if patch.size < 144 or np.mean(np.isfinite(patch)) < 0.72:
        return zero

    yy, xx = np.mgrid[r0:r1, c0:c1]
    dy = (yy - r).astype(np.float32)
    dx = (xx - c).astype(np.float32)
    th = math.radians(angle_deg)
    ct, st = math.cos(th), math.sin(th)
    xr = dx * ct + dy * st
    yr = -dx * st + dy * ct
    bw = max(2.2, min(hl, hw) * 0.14)
    valid = np.isfinite(patch) & np.isfinite(svf_p)

    # 4 sides: +x, -x, +y, -y (trimmed slightly from corners for straight wall runs)
    side_specs = [
        (xr - hl, yr, hw),
        (xr + hl, yr, hw),
        (yr - hw, xr, hl),
        (yr + hw, xr, hl),
    ]
    interior_mask = (np.abs(xr) <= max(2.0, hl - 1.65 * bw)) & (np.abs(yr) <= max(2.0, hw - 1.65 * bw)) & valid
    exterior_mask = (
        (np.abs(xr) <= hl + 2.8 * bw)
        & (np.abs(yr) <= hw + 2.8 * bw)
        & ((np.abs(xr) >= hl + 1.25 * bw) | (np.abs(yr) >= hw + 1.25 * bw))
        & valid
    )
    if np.sum(interior_mask) < 16 or np.sum(exterior_mask) < 16:
        return zero

    side_contrasts: List[float] = []
    side_svf_contrasts: List[float] = []
    side_continuities: List[float] = []
    ext_contrasts: List[float] = []

    for perp, para, half_span in side_specs:
        # Wall band and symmetric inner/outer flanks
        wall_m = (np.abs(perp) <= bw) & (np.abs(para) <= half_span * 0.85) & valid
        flank_out_m = (np.abs(np.abs(perp) - 2.1 * bw) <= bw) & (np.abs(para) <= half_span * 0.88) & valid
        if np.sum(wall_m) < 6 or np.sum(flank_out_m) < 6:
            continue
        f_med = float(np.median(patch[flank_out_m]))
        w_med = float(np.median(patch[wall_m]))
        c_slrm = sign * (w_med - f_med)
        c_svf = sign * (float(np.median(svf_p[wall_m])) - float(np.median(svf_p[flank_out_m])))

        # Sub-segment continuity along 3 thirds of the wall (ensures continuous rampart/moat, not isolated bump)
        seg_ok = 0
        seg_cnt = 0
        edges = np.linspace(-half_span * 0.82, half_span * 0.82, 4)
        for s_idx in range(3):
            sm = wall_m & (para >= edges[s_idx]) & (para <= edges[s_idx + 1])
            if np.sum(sm) >= 2:
                seg_cnt += 1
                if sign * (float(np.median(patch[sm])) - f_med) > 0.025:
                    seg_ok += 1
        cont = (seg_ok / seg_cnt) if seg_cnt > 0 else 0.0
        side_contrasts.append(c_slrm)
        side_svf_contrasts.append(c_svf)
        side_continuities.append(cont)

        # Collinear outer extensions past BOTH corners: detects modern field boundaries / road grids!
        ext_wall_m = (
            (np.abs(perp) <= bw)
            & (np.abs(para) >= half_span + 1.4 * bw)
            & (np.abs(para) <= half_span + 1.4 * bw + ext_len)
            & valid
        )
        ext_flank_m = (
            (np.abs(np.abs(perp) - 2.1 * bw) <= bw)
            & (np.abs(para) >= half_span + 1.4 * bw)
            & (np.abs(para) <= half_span + 1.4 * bw + ext_len)
            & valid
        )
        if np.sum(ext_wall_m) >= 5 and np.sum(ext_flank_m) >= 5:
            ext_c = sign * (float(np.median(patch[ext_wall_m])) - float(np.median(patch[ext_flank_m])))
            ext_contrasts.append(max(0.0, ext_c))

    if len(side_contrasts) < 4:
        return zero

    sc = np.asarray(side_contrasts, dtype=np.float32)
    svfc = np.asarray(side_svf_contrasts, dtype=np.float32)
    cont_a = np.asarray(side_continuities, dtype=np.float32)

    # A side is verified if it shows >=3.5cm SLRM bank/moat relief (or >=2.5cm + reinforcing SVF) AND >=2/3 sub-segments continuous
    side_pass = ((sc > 0.035) | ((sc > 0.025) & (svfc > 0.004))) & (cont_a >= 0.65)
    sides_verified = int(np.sum(side_pass))
    wall_cov = float(sides_verified / 4.0)

    # Corner turn coherence: check the 4 corners (±hl, ±hw)
    corner_ok = 0
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cdist = np.hypot(xr - sx * hl * 0.92, yr - sy * hw * 0.92)
            cm = (cdist <= 1.6 * bw) & valid
            cf = (cdist > 1.8 * bw) & (cdist <= 3.4 * bw) & valid
            if np.sum(cm) >= 3 and np.sum(cf) >= 4:
                if sign * (float(np.median(patch[cm])) - float(np.median(patch[cf]))) > 0.025:
                    corner_ok += 1
    corner_coh = float(corner_ok / 4.0)

    # Mean contrast over verified sides (or top 3 sides)
    top3 = np.sort(sc)[1:]
    mean_c = float(np.mean(top3))
    std_c = float(np.std(top3))
    cv = std_c / (abs(mean_c) + 0.05)

    # Outer-perimeter isolation: finite enclosure walls STOP at corners, whereas modern field-grid ditches keep going!
    mean_ext = float(np.mean(ext_contrasts)) if ext_contrasts else 0.0
    iso_ratio = 1.0 - (mean_ext / (max(mean_c, 0.04)))
    isolation_score = float(np.clip(iso_ratio, 0.0, 1.0))

    # Interior flatness / coherence vs perimeter relief
    int_std = float(np.std(patch[interior_mask]))
    perim_mask = (
        (np.abs(xr) <= hl + 1.2 * bw)
        & (np.abs(yr) <= hw + 1.2 * bw)
        & ((np.abs(xr) >= max(1.0, hl - 1.2 * bw)) | (np.abs(yr) >= max(1.0, hw - 1.2 * bw)))
        & valid
    )
    perim_std = float(np.std(patch[perim_mask])) if np.sum(perim_mask) >= 12 else float(np.std(patch[valid]))
    flatness = float(np.clip(1.0 - 0.55 * (int_std / (perim_std + 0.02)), 0.15, 1.0))

    mean_svf_c = float(np.mean(np.sort(svfc)[1:]))
    svf_bonus = float(np.clip(mean_svf_c / 0.02, 0.0, 0.15))
    ortho_score = float(
        np.clip(
            wall_cov
            * (1.0 - 0.38 * min(cv, 1.4))
            * (0.55 + 0.25 * flatness + 0.20 * isolation_score)
            + svf_bonus,
            0.0,
            1.0,
        )
    )
    interior_elev = float(np.median(patch[interior_mask]) - np.median(patch[exterior_mask]))
    box_vals = patch[valid & (np.abs(xr) <= hl + 2.2 * bw) & (np.abs(yr) <= hw + 2.2 * bw)]
    amp = float(np.percentile(box_vals, 98) - np.percentile(box_vals, 2)) if box_vals.size > 16 else abs(mean_c)

    return {
        "valid": 1.0,
        "sides_verified": float(sides_verified),
        "wall_coverage": wall_cov,
        "ortho_score": ortho_score,
        "wall_contrast_m": abs(mean_c),
        "svf_contrast": mean_svf_c,
        "relief_amp_m": amp,
        "interior_elev_m": interior_elev,
        "interior_flatness": flatness,
        "isolation_score": isolation_score,
        "corner_coherence": corner_coh,
    }


def detect_rectilinear_earthworks_v2(
    dtm: np.ndarray,
    pixel_size_m: float,
    meta: Dict[str, Any],
    min_snr: float = 3.2,
    max_candidates: int = 15,
) -> List[Dict[str, Any]]:
    """CHTHONOS v2.0 specialized rectilinear earthwork detector (side lengths 28m–180m).

    Targets uncharted rectilinear ancient enclosures, Roman temporary marching camps
    ("playing-card" rounded corners), medieval moated manors (sites met walgracht),
    and prehistoric rectilinear platforms.

    Combines multi-scale SLRM + Sky-View Factor (SVF) positive-bank / negative-moat
    templates across orientations 0°..85° (15° steps) and aspect ratios (1.0, 1.4),
    enforcing:
      (a) >= 3 of 4 distinct sides show continuous bank or moat relief,
      (b) flat/coherent interior vs perimeter rampart/ditch contrast,
      (c) outer-perimeter collinear isolation & 2D FFT plow-line rejection.
    """
    if dtm.ndim != 2 or min(dtm.shape) < 48:
        return []
    if float(np.mean(np.isfinite(dtm))) < 0.25:
        return []

    pix_orig = float(pixel_size_m)
    h_orig, w_orig = dtm.shape

    # Standardize working grid to ~1.0m/px for fine/medium scales and ~2.0m/px for large camps (90m–180m)
    scale_1m = 1.0
    if pix_orig < 0.8 and max(h_orig, w_orig) > 650:
        scale_1m = pix_orig / 1.0
        med = float(np.nanmedian(dtm))
        filled = np.where(np.isfinite(dtm), dtm, med).astype(np.float32)
        dtm_1m = nd_zoom(filled, scale_1m, order=1).astype(np.float32)
        valid_ds = nd_zoom(np.isfinite(dtm).astype(np.float32), scale_1m, order=0) > 0.5
        dtm_1m[~valid_ds] = np.nan
        pix_1m = pix_orig / scale_1m
    else:
        dtm_1m = dtm.astype(np.float32, copy=False)
        pix_1m = pix_orig

    h1, w1 = dtm_1m.shape
    valid_1m = np.isfinite(dtm_1m)
    slrms_1m = compute_multi_slrm(dtm_1m, pix_1m, scales_m=(10.0, 22.0, 42.0))
    slrm_med_1m = slrms_1m["slrm_22m"]
    slrm_lrg_1m = slrms_1m["slrm_42m"]
    norm_med_1m, mad_med_m = _robust_normalize(slrm_med_1m)
    norm_lrg_1m, _ = _robust_normalize(slrm_lrg_1m)
    tile_mad_cm = round(float(mad_med_m * 100.0), 2)

    # Local high-pass SVF reinforces crisp rampart crests (+) and moat trenches (-)
    svf_1m = compute_svf(dtm_1m, pix_1m, n_dirs=12, max_radius_px=max(8, int(round(14.0 / pix_1m))))
    svf_bg_1m = gaussian_filter(np.nan_to_num(svf_1m, nan=float(np.nanmedian(svf_1m))), sigma=max(4.0, 18.0 / pix_1m))
    svf_loc_1m = np.where(valid_1m, svf_1m - svf_bg_1m, np.nan).astype(np.float32)
    norm_svf_1m, _ = _robust_normalize(svf_loc_1m)

    feat_med_1m = (0.72 * norm_med_1m + 0.28 * norm_svf_1m).astype(np.float32)
    feat_lrg_1m = (0.76 * norm_lrg_1m + 0.24 * norm_svf_1m).astype(np.float32)

    # Coarse 2.0m working grid for medium-large rectilinear enclosures / Roman marching camps (>= 58m)
    scale_2m = 0.5 * scale_1m if pix_1m < 1.5 and min(h1, w1) >= 180 else scale_1m
    if scale_2m < scale_1m:
        med1 = float(np.nanmedian(dtm_1m))
        dtm_2m = nd_zoom(np.where(valid_1m, dtm_1m, med1), 0.5, order=1).astype(np.float32)
        valid_2m = nd_zoom(valid_1m.astype(np.float32), 0.5, order=0) > 0.5
        dtm_2m[~valid_2m] = np.nan
        pix_2m = pix_1m * 2.0
        slrm_med_2m = nd_zoom(np.nan_to_num(slrm_med_1m, nan=0.0), 0.5, order=1).astype(np.float32)
        slrm_med_2m[~valid_2m] = np.nan
        slrm_2m = nd_zoom(np.nan_to_num(slrm_lrg_1m, nan=0.0), 0.5, order=1).astype(np.float32)
        slrm_2m[~valid_2m] = np.nan
        svf_loc_2m = nd_zoom(np.nan_to_num(svf_loc_1m, nan=0.0), 0.5, order=1).astype(np.float32)
        svf_loc_2m[~valid_2m] = np.nan
        feat_med_2m = nd_zoom(feat_med_1m, 0.5, order=1).astype(np.float32)
        feat_med_2m[~valid_2m] = 0.0
        feat_2m = nd_zoom(feat_lrg_1m, 0.5, order=1).astype(np.float32)
        feat_2m[~valid_2m] = 0.0
    else:
        dtm_2m, valid_2m, pix_2m = dtm_1m, valid_1m, pix_1m
        slrm_med_2m, slrm_2m, svf_loc_2m = slrm_med_1m, slrm_lrg_1m, svf_loc_1m
        feat_med_2m, feat_2m = feat_med_1m, feat_lrg_1m

    # Precomputed FFT cache per (grid_key, fft_shape) so each image FFT is computed only once!
    _fft_cache: Dict[Tuple[str, int, int], np.ndarray] = {}

    def _fast_correlate_same(img: np.ndarray, grid_key: str, kern: np.ndarray) -> np.ndarray:
        ih, iw = img.shape
        kh, kw = kern.shape
        fh = next_fast_len(ih + kh - 1)
        fw = next_fast_len(iw + kw - 1)
        ckey = (grid_key, fh, fw)
        f_img = _fft_cache.get(ckey)
        if f_img is None:
            f_img = rfft2(img, s=(fh, fw))
            _fft_cache[ckey] = f_img
        f_k = rfft2(kern, s=(fh, fw))
        full = irfft2(f_img * f_k, s=(fh, fw))
        r0 = (kh - 1) // 2
        c0 = (kw - 1) // 2
        return full[r0 : r0 + ih, c0 : c0 + iw].astype(np.float32, copy=False)

    # Side lengths spanning 28m–180m across aspect ratios 1.0 and 1.4
    # Orientations 0°..75° in 15° steps; for aspect=1.4 we test both (L, W) and (W, L) -> full 0°..165° coverage!
    orientations_deg = (0.0, 15.0, 30.0, 45.0, 60.0, 75.0)
    template_specs: List[Tuple[float, float, float]] = [
        # (length_m, width_m, aspect_ratio)
        (32.0, 32.0, 1.0),
        (44.0, 31.0, 1.4),
        (31.0, 44.0, 1.4),
        (48.0, 48.0, 1.0),
        (66.0, 47.0, 1.4),
        (47.0, 66.0, 1.4),
        (68.0, 68.0, 1.0),
        (94.0, 67.0, 1.4),
        (67.0, 94.0, 1.4),
        (96.0, 96.0, 1.0),
        (132.0, 94.0, 1.4),
        (94.0, 132.0, 1.4),
        (132.0, 132.0, 1.0),
        (174.0, 124.0, 1.4),
        (124.0, 174.0, 1.4),
        (172.0, 172.0, 1.0),
    ]

    raw_cands: List[Dict[str, Any]] = []
    border_m = 14.0

    for len_m, wid_m, aspect in template_specs:
        max_side = max(len_m, wid_m)
        min_side = min(len_m, wid_m)
        use_coarse = max_side >= 58.0 and scale_2m < scale_1m
        if use_coarse:
            w_dtm, w_valid, w_pix, w_scale = dtm_2m, valid_2m, pix_2m, scale_2m
            w_slrm = slrm_med_2m if max_side <= 72.0 else slrm_2m
            w_svf = svf_loc_2m
            w_feat = feat_med_2m if max_side <= 72.0 else feat_2m
            gkey = "2m_med" if max_side <= 72.0 else "2m_lrg"
        else:
            w_dtm, w_valid, w_pix, w_scale = dtm_1m, valid_1m, pix_1m, scale_1m
            w_slrm = slrm_med_1m if max_side <= 72.0 else slrm_lrg_1m
            w_svf = svf_loc_1m
            w_feat = feat_med_1m if max_side <= 72.0 else feat_lrg_1m
            gkey = "1m_med" if max_side <= 72.0 else "1m_lrg"

        wh, ww = w_dtm.shape
        len_px = len_m / w_pix
        wid_px = wid_m / w_pix
        if min(len_px, wid_px) < 10.0 or max(len_px, wid_px) * 1.32 > min(wh, ww):
            continue

        b_px = max(int(math.ceil(border_m / w_pix)), int(math.ceil(max(len_px, wid_px) * 0.54)))
        if b_px * 2 + 12 >= min(wh, ww):
            continue

        wall_w_px = max(1.8, min(len_px, wid_px) * 0.085)
        best_snr = np.zeros((wh, ww), dtype=np.float32)
        best_ang = np.zeros((wh, ww), dtype=np.float32)
        best_sgn = np.ones((wh, ww), dtype=np.float32)

        for ang in orientations_deg:
            kern = _make_rect_v2_kernel(len_px, wid_px, ang, wall_w_px=wall_w_px, corner_round_frac=0.12)
            resp = _fast_correlate_same(w_feat, gkey, kern)
            resp[:b_px, :] = 0.0
            resp[-b_px:, :] = 0.0
            resp[:, :b_px] = 0.0
            resp[:, -b_px:] = 0.0
            resp[~w_valid] = 0.0
            inner = resp[b_px:-b_px, b_px:-b_px]
            mad_r = float(np.median(np.abs(inner - float(np.median(inner))))) * 1.4826 + 1e-6
            snr_a = resp / mad_r
            abs_snr = np.abs(snr_a)
            better = abs_snr > best_snr
            best_snr[better] = abs_snr[better]
            best_ang[better] = ang
            best_sgn[better] = np.where(snr_a[better] >= 0, 1.0, -1.0)

        nms_sz = max(13, int(round(min(len_px, wid_px) * 0.8)) | 1)
        loc_max = (best_snr == maximum_filter(best_snr, size=nms_sz)) & (best_snr >= float(min_snr))
        ys, xs = np.where(loc_max)
        if ys.size == 0:
            continue

        order = np.argsort(best_snr[ys, xs])[::-1][:8]
        for idx in order:
            r, c = int(ys[idx]), int(xs[idx])
            snr_val = float(best_snr[r, c])
            ang = float(best_ang[r, c])
            sgn = float(best_sgn[r, c])

            ver = _verify_rect_v2_candidate(w_slrm, w_svf, r, c, len_px, wid_px, ang, sign=sgn)
            if ver["valid"] < 0.5:
                continue
            # (a) Require >= 3 of 4 distinct continuous sides + >= 2 corner turns
            if ver["sides_verified"] < 3.0 or ver["corner_coherence"] < 0.49:
                continue
            if ver["ortho_score"] < 0.42 or ver["wall_contrast_m"] < 0.045:
                continue
            # (c) Reject infinitely extending modern field boundaries / road grids
            if ver["isolation_score"] < 0.32:
                continue

            # Reject deep karst/quarry pits
            rc_core = max(2, int(round(min(len_px, wid_px) * 0.25)))
            core_sub = w_slrm[max(0, r - rc_core) : min(wh, r + rc_core + 1), max(0, c - rc_core) : min(ww, c + rc_core + 1)]
            core_vals = core_sub[np.isfinite(core_sub)]
            center_cm = float(np.median(core_vals) * 100.0) if core_vals.size > 0 else 0.0
            if center_cm < -65.0:
                continue

            # (c2) 2D FFT plow-line rejection (computed on 1m SLRM for furrow wavelength accuracy)
            r1m = int(round(r * (pix_2m / pix_1m))) if use_coarse else r
            c1m = int(round(c * (pix_2m / pix_1m))) if use_coarse else c
            pr1 = max(28, int(round(max_side * 0.65 / pix_1m)))
            p0, p1 = max(0, r1m - pr1), min(h1, r1m + pr1)
            q0, q1 = max(0, c1m - pr1), min(w1, c1m + pr1)
            plow_score = _compute_plow_fft_score(slrm_med_1m[p0:p1, q0:q1])
            if plow_score > 0.62:
                continue

            relief_cm = max(ver["relief_amp_m"] * 100.0, ver["wall_contrast_m"] * 100.0)
            if relief_cm < 10.0:
                continue

            slope_deg = _mean_local_slope_deg(w_dtm, r, c, max(6, int(round(min(len_px, wid_px) * 0.5))), w_pix)
            orig_r = int(round(r / w_scale))
            orig_c = int(round(c / w_scale))
            lat, lon = pixel_to_wgs84(orig_r, orig_c, meta)

            # Normalize orientation to major axis in [0, 180)
            eff_ang = (ang + 90.0) % 180.0 if wid_m > len_m else ang
            morph = "stepped_platform" if (ver["interior_elev_m"] > 0.35 and sgn > 0) else "rectilinear_enclosure"
            raw_cands.append({
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "row": orig_r,
                "col": orig_c,
                "morphology": morph,
                "diameter_or_length_m": round(float(max_side), 1),
                "width_m": round(float(min_side), 1),
                "relief_amplitude_cm": round(relief_cm, 1),
                "bank_ditch_contrast_cm": round(ver["wall_contrast_m"] * 100.0, 1),
                "center_slrm_cm": round(center_cm, 1),
                "tile_mad_cm": tile_mad_cm,
                "snr_sigma": round(snr_val, 2),
                "radial_or_ortho_score": round(ver["ortho_score"], 3),
                "azimuth_coverage": round(ver["wall_coverage"], 3),
                "compactness": round(float(min_side / max_side), 3),
                "plow_fft_score": round(plow_score, 3),
                "mean_slope_deg": round(slope_deg, 2),
                "detector_family": "lidar",
                "meta_features": {
                    "detector_version": "rectilinear_v2",
                    "orientation_deg": round(float(eff_ang), 1),
                    "aspect_ratio": round(float(aspect), 2),
                    "sides_verified": int(ver["sides_verified"]),
                    "corner_coherence": round(ver["corner_coherence"], 3),
                    "isolation_score": round(ver["isolation_score"], 3),
                    "interior_flatness": round(ver["interior_flatness"], 3),
                    "svf_contrast": round(ver["svf_contrast"], 4),
                    "interior_elevation_cm": round(ver["interior_elev_m"] * 100.0, 1),
                    "dipole_sign": "positive_bank" if sgn > 0 else "negative_moat",
                    "center_slrm_cm": round(center_cm, 1),
                    "tile_mad_cm": tile_mad_cm,
                },
                "_work_r": r1m,
                "_work_c": c1m,
                "_work_pix": pix_1m,
            })

    kept = _nms_candidates(raw_cands, min_dist_m=36.0)[: int(max_candidates)]
    for d in kept:
        d.pop("_work_r", None)
        d.pop("_work_c", None)
        d.pop("_work_pix", None)
    return kept


# ---------------------------------------------------------------------------
# 2. Arid Optical + Sentinel-1 SAR Structure Detector (MENA / Andean)
# ---------------------------------------------------------------------------

def _sample_sar_anomaly(
    lat: float,
    lon: float,
    sar_dict: Optional[Dict[str, np.ndarray]],
    sar_meta: Optional[Dict[str, Any]],
) -> Dict[str, float]:
    """Sample local Sentinel-1 VV/VH dB anomaly around (lat, lon) if SAR arrays & meta are provided."""
    if not sar_dict or not sar_meta or "vv" not in sar_dict:
        return {"sar_vv_z": 0.0, "sar_vh_z": 0.0, "sar_contrast_db": 0.0}
    try:
        r, c = wgs84_to_pixel(lat, lon, sar_meta)
        vv = sar_dict["vv"]
        vh = sar_dict.get("vh", vv)
        h, w = vv.shape
        ri, ci = int(round(r)), int(round(c))
        if not (2 <= ri < h - 2 and 2 <= ci < w - 2):
            return {"sar_vv_z": 0.0, "sar_vh_z": 0.0, "sar_contrast_db": 0.0}
        # Compare inner 3x3 (30m) against surrounding annulus (60m–150m)
        inner_vv = vv[ri - 1 : ri + 2, ci - 1 : ci + 2]
        bg_r0, bg_r1 = max(0, ri - 12), min(h, ri + 13)
        bg_c0, bg_c1 = max(0, ci - 12), min(w, ci + 13)
        bg_vv = vv[bg_r0:bg_r1, bg_c0:bg_c1]
        bg_vh = vh[bg_r0:bg_r1, bg_c0:bg_c1]
        inner_vh = vh[ri - 1 : ri + 2, ci - 1 : ci + 2]
        if not (np.any(np.isfinite(inner_vv)) and np.sum(np.isfinite(bg_vv)) > 20):
            return {"sar_vv_z": 0.0, "sar_vh_z": 0.0, "sar_contrast_db": 0.0}
        vv_bg_med = float(np.nanmedian(bg_vv))
        vv_bg_mad = float(np.nanmedian(np.abs(bg_vv[np.isfinite(bg_vv)] - vv_bg_med))) * 1.4826 + 0.35
        vv_diff = float(np.nanmedian(inner_vv) - vv_bg_med)
        vv_z = vv_diff / vv_bg_mad

        vh_bg_med = float(np.nanmedian(bg_vh))
        vh_bg_mad = float(np.nanmedian(np.abs(bg_vh[np.isfinite(bg_vh)] - vh_bg_med))) * 1.4826 + 0.35
        vh_diff = float(np.nanmedian(inner_vh) - vh_bg_med)
        vh_z = vh_diff / vh_bg_mad
        return {
            "sar_vv_z": round(float(vv_z), 2),
            "sar_vh_z": round(float(vh_z), 2),
            "sar_contrast_db": round(float(max(abs(vv_diff), abs(vh_diff))), 2),
        }
    except Exception:
        return {"sar_vv_z": 0.0, "sar_vh_z": 0.0, "sar_contrast_db": 0.0}


def detect_arid_optical_structures(
    rgb: np.ndarray,
    pixel_size_m: float,
    meta: Dict[str, Any],
    sar_dict: Optional[Dict[str, np.ndarray]] = None,
    sar_meta: Optional[Dict[str, Any]] = None,
    min_snr: float = 3.2,
    max_candidates: int = 20,
) -> List[Dict[str, Any]]:
    """Detect arid-zone prehistoric stone wheel enclosures, rectilinear compounds, and desert kites.

    Works on 0.3m–1.2m georeferenced RGB optical imagery (Esri World Imagery / SWISSIMAGE)
    optionally fused with Sentinel-1 RTC SAR backscatter anomaly (`sar_dict`, `sar_meta`).
    """
    if rgb.ndim != 3 or rgb.shape[2] < 3 or min(rgb.shape[:2]) < 64:
        return []

    pix_orig = float(pixel_size_m)
    h_orig, w_orig = rgb.shape[:2]

    # Luminance grayscale
    gray = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]).astype(np.float32) / 255.0
    # Downsample to ~1.0m/px if very high-res so 15m–110m enclosures run fast
    scale_factor = 1.0
    if pix_orig < 0.85 and max(h_orig, w_orig) > 700:
        scale_factor = pix_orig / 1.0
        work_gray = nd_zoom(gray, scale_factor, order=1).astype(np.float32)
        work_pix = pix_orig / scale_factor
    else:
        work_gray = gray
        work_pix = pix_orig

    wh, ww = work_gray.shape
    # Band-pass Difference-of-Gaussians to isolate 1m–5m stone/basalt walls against desert background
    sig_fine = max(0.8, 1.4 / work_pix)
    sig_bg = max(4.0, 12.0 / work_pix)
    wall_resp = gaussian_filter(work_gray, sigma=sig_fine) - gaussian_filter(work_gray, sigma=sig_bg)
    # Stone walls can be darker than sand (basalt harraat) OR brighter than soil (limestone/adobe)
    # Keep signed wall contrast AND magnitude-normalized field
    norm_wall, _ = _robust_normalize(wall_resp, clip_sigma=4.0)
    # True green-dominance index (G - max(R,B))/(R+G+B): warm ochre desert sand has R > G > B (<= 0),
    # whereas green irrigated center-pivot crops strictly satisfy G > max(R, B) (> 0).
    r_ch = rgb[:, :, 0].astype(np.float32)
    g_ch = rgb[:, :, 1].astype(np.float32)
    b_ch = rgb[:, :, 2].astype(np.float32)
    exg = (g_ch - np.maximum(r_ch, b_ch)) / (r_ch + g_ch + b_ch + 1.0)
    if scale_factor != 1.0:
        exg = nd_zoom(exg, scale_factor, order=1)

    raw_cands: List[Dict[str, Any]] = []
    border_m = 18.0

    # --- (1) Circular Stone Wheel / Enclosure & Desert Kite Head Detector ---
    for diam_m in (18.0, 28.0, 42.0, 62.0, 88.0):
        rad_px = (diam_m * 0.5) / work_pix
        if rad_px < 4.0 or rad_px * 2.8 > min(wh, ww):
            continue
        bw = max(1.6, rad_px * 0.20)
        kern = _make_ring_kernel(rad_px, bw)
        resp = fftconvolve(norm_wall, kern, mode="same").astype(np.float32)
        b_px = max(int(math.ceil(border_m / work_pix)), int(math.ceil(rad_px * 1.15)))
        if b_px * 2 >= min(wh, ww):
            continue
        resp[:b_px, :] = 0.0
        resp[-b_px:, :] = 0.0
        resp[:, :b_px] = 0.0
        resp[:, -b_px:] = 0.0

        inner = resp[b_px:-b_px, b_px:-b_px]
        mad_r = float(np.median(np.abs(inner - float(np.median(inner))))) * 1.4826 + 1e-6
        snr_map = resp / mad_r
        nms_sz = max(11, int(round(rad_px * 1.4)) | 1)

        # Check both bright walls (sign=+1) and dark basalt walls (sign=-1)
        for sgn in (-1.0, 1.0):
            signed_snr = sgn * snr_map
            loc_max = (signed_snr == maximum_filter(signed_snr, size=nms_sz)) & (signed_snr >= float(min_snr))
            ys, xs = np.where(loc_max)
            if ys.size == 0:
                continue
            order = np.argsort(signed_snr[ys, xs])[::-1][:10]
            for idx in order:
                r, c = int(ys[idx]), int(xs[idx])
                # Skip green modern vegetation / center-pivot irrigation circles (true green dominance G > max(R, B))
                pr = max(12, int(round(rad_px * 1.3)))
                veg_patch = exg[max(0, r - pr) : min(wh, r + pr), max(0, c - pr) : min(ww, c + pr)]
                mean_exg = float(np.mean(veg_patch)) if veg_patch.size > 0 else 0.0
                if float(np.mean(veg_patch > 0.02)) > 0.14 or mean_exg > 0.015:
                    continue

                # 8-sector wall continuity around the stone ring
                r_sym, az_cov, contrast_u, _ = _measure_annular_symmetry(
                    wall_resp * 10.0, r, c, rad_px, is_barrow=False, sign=sgn
                )
                if az_cov < 0.62 or r_sym < 0.40 or contrast_u < 0.12:
                    continue

                # Check for converging kite tail walls radiating outward (radius 1.4R .. 3.2R)
                is_kite = False
                tail_rad = int(round(rad_px * 3.0))
                if r - tail_rad >= 0 and r + tail_rad < wh and c - tail_rad >= 0 and c + tail_rad < ww:
                    sub_w = (sgn * norm_wall[r - tail_rad : r + tail_rad + 1, c - tail_rad : c + tail_rad + 1]) > 1.8
                    yy, xx = np.mgrid[-tail_rad : tail_rad + 1, -tail_rad : tail_rad + 1]
                    rr_t = np.hypot(yy, xx)
                    ann_t = (rr_t >= rad_px * 1.4) & (rr_t <= rad_px * 2.9)
                    if np.any(sub_w & ann_t):
                        angs = np.floor(((np.arctan2(yy, xx) + math.pi) / (2.0 * math.pi)) * 24.0).astype(int) % 24
                        bin_counts = np.bincount(angs[sub_w & ann_t], minlength=24)
                        # A desert kite has 2 strong narrow directional tail peaks separated by 20–90 degrees
                        top2 = np.argsort(bin_counts)[::-1][:2]
                        ang_sep = min(abs(int(top2[0]) - int(top2[1])), 24 - abs(int(top2[0]) - int(top2[1])))
                        med_b = float(np.median(bin_counts)) + 1.0
                        if 2 <= ang_sep <= 6 and bin_counts[top2[0]] > 3.2 * med_b and bin_counts[top2[1]] > 2.6 * med_b:
                            is_kite = True

                orig_r = int(round(r / scale_factor))
                orig_c = int(round(c / scale_factor))
                lat, lon = pixel_to_wgs84(orig_r, orig_c, meta)
                sar_info = _sample_sar_anomaly(lat, lon, sar_dict, sar_meta)
                morph = "desert_kite" if is_kite else "arid_stone_enclosure"
                raw_cands.append({
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "row": orig_r,
                    "col": orig_c,
                    "morphology": morph,
                    "diameter_or_length_m": round(float(diam_m), 1),
                    "width_m": round(float(diam_m), 1),
                    "relief_amplitude_cm": round(float(contrast_u * 25.0), 1),  # optical wall-contrast proxy cm-equiv
                    "bank_ditch_contrast_cm": round(float(contrast_u * 25.0), 1),
                    "snr_sigma": round(float(signed_snr[r, c]), 2),
                    "radial_or_ortho_score": round(r_sym, 3),
                    "azimuth_coverage": round(az_cov, 3),
                    "compactness": round(float(np.clip(0.75 + 0.25 * r_sym, 0.0, 1.0)), 3),
                    "plow_fft_score": round(_compute_plow_fft_score(wall_resp[max(0, r - pr) : min(wh, r + pr), max(0, c - pr) : min(ww, c + pr)]), 3),
                    "mean_slope_deg": 0.0,
                    "detector_family": "arid_optical",
                    "meta_features": {
                        "wall_polarity": "dark_basalt" if sgn < 0 else "bright_stone",
                        "optical_contrast": round(contrast_u / 10.0, 4),
                        "mean_exg": round(mean_exg, 4),
                        **sar_info,
                    },
                    "_work_r": r,
                    "_work_c": c,
                    "_work_pix": work_pix,
                })

    # --- (2) Rectilinear Stone Compound / Plaza Detector ---
    for length_m, width_m in ((28.0, 24.0), (48.0, 38.0), (76.0, 58.0)):
        len_px = length_m / work_pix
        wid_px = width_m / work_pix
        if wid_px < 12.0 or len_px * 1.5 > min(wh, ww):
            continue
        b_px = max(int(math.ceil(border_m / work_pix)), int(math.ceil(len_px * 0.65)))
        if b_px * 2 >= min(wh, ww):
            continue
        best_snr = np.zeros((wh, ww), dtype=np.float32)
        best_ang = np.zeros((wh, ww), dtype=np.float32)
        best_sgn = np.ones((wh, ww), dtype=np.float32)
        for ang in (0.0, 22.5, 45.0, 67.5):
            kern = _make_rect_kernel(len_px, wid_px, ang, wall_w_px=max(1.8, wid_px * 0.08))
            resp = fftconvolve(norm_wall, kern, mode="same").astype(np.float32)
            resp[:b_px, :] = 0.0
            resp[-b_px:, :] = 0.0
            resp[:, :b_px] = 0.0
            resp[:, -b_px:] = 0.0
            inner = resp[b_px:-b_px, b_px:-b_px]
            mad_r = float(np.median(np.abs(inner - float(np.median(inner))))) * 1.4826 + 1e-6
            snr_a = resp / mad_r
            abs_snr = np.abs(snr_a)
            better = abs_snr > best_snr
            best_snr[better] = abs_snr[better]
            best_ang[better] = ang
            best_sgn[better] = np.where(snr_a[better] >= 0, 1.0, -1.0)

        nms_sz = max(15, int(round(wid_px * 0.9)) | 1)
        loc_max = (best_snr == maximum_filter(best_snr, size=nms_sz)) & (best_snr >= float(min_snr) + 0.3)
        ys, xs = np.where(loc_max)
        if ys.size > 0:
            order = np.argsort(best_snr[ys, xs])[::-1][:6]
            for idx in order:
                r, c = int(ys[idx]), int(xs[idx])
                pr = max(16, int(round(len_px * 0.7)))
                veg_patch = exg[max(0, r - pr) : min(wh, r + pr), max(0, c - pr) : min(ww, c + pr)]
                mean_exg = float(np.mean(veg_patch)) if veg_patch.size > 0 else 0.0
                if float(np.mean(veg_patch > 0.02)) > 0.14 or mean_exg > 0.015:
                    continue
                ang = float(best_ang[r, c])
                sgn = float(best_sgn[r, c])
                ortho, wcov, contrast_u, _, _ = _measure_rect_coherence(
                    wall_resp * 10.0, r, c, len_px, wid_px, ang, sign=sgn
                )
                if wcov < 0.74 or ortho < 0.42 or contrast_u < 0.12:
                    continue
                orig_r = int(round(r / scale_factor))
                orig_c = int(round(c / scale_factor))
                lat, lon = pixel_to_wgs84(orig_r, orig_c, meta)
                sar_info = _sample_sar_anomaly(lat, lon, sar_dict, sar_meta)
                raw_cands.append({
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "row": orig_r,
                    "col": orig_c,
                    "morphology": "arid_stone_enclosure",
                    "diameter_or_length_m": round(float(length_m), 1),
                    "width_m": round(float(width_m), 1),
                    "relief_amplitude_cm": round(float(contrast_u * 25.0), 1),
                    "bank_ditch_contrast_cm": round(float(contrast_u * 25.0), 1),
                    "snr_sigma": round(float(best_snr[r, c]), 2),
                    "radial_or_ortho_score": round(ortho, 3),
                    "azimuth_coverage": round(wcov, 3),
                    "compactness": round(float(width_m / length_m), 3),
                    "plow_fft_score": round(_compute_plow_fft_score(wall_resp[max(0, r - pr) : min(wh, r + pr), max(0, c - pr) : min(ww, c + pr)]), 3),
                    "mean_slope_deg": 0.0,
                    "detector_family": "arid_optical",
                    "meta_features": {
                        "orientation_deg": ang,
                        "wall_polarity": "dark_basalt" if sgn < 0 else "bright_stone",
                        "optical_contrast": round(contrast_u / 10.0, 4),
                        **sar_info,
                    },
                    "_work_r": r,
                    "_work_c": c,
                    "_work_pix": work_pix,
                })

    kept = _nms_candidates(raw_cands, min_dist_m=24.0)[: int(max_candidates)]
    for d in kept:
        d.pop("_work_r", None)
        d.pop("_work_c", None)
        d.pop("_work_pix", None)
    return kept
