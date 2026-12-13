"""Publication-grade archaeological LiDAR topography visualizations & cross-section extraction.

Implements NaN-safe:
- Simple Local Relief Model (SLRM, Hesse 2010) & multi-scale SLRM
- Sky-View Factor (SVF, Kokalj et al. 2011)
- Positive & Negative Topographic Openness (Yokoyama et al. 2002)
- Visualization for Archaeological Topography (VAT, Kokalj & Somrak 2019)
- N-S / E-W / diagonal centimeter-scale relief cross-section extraction
"""

from __future__ import annotations

import math
from typing import Dict, Tuple

import numpy as np
from scipy.ndimage import gaussian_filter


def _fill_nans_local(arr: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Return (filled_float32, valid_mask) using smooth local fill so convolutions never bleed NaN."""
    valid = np.isfinite(arr)
    if np.all(valid):
        return arr.astype(np.float32, copy=False), valid
    if not np.any(valid):
        return np.zeros_like(arr, dtype=np.float32), valid
    med = float(np.nanmedian(arr))
    filled = np.where(valid, arr, med).astype(np.float32)
    return filled, valid


def _normalized_gaussian(arr: np.ndarray, sigma: float) -> np.ndarray:
    """NaN-safe normalized Gaussian smoothing (zero edge bias over nodata masks)."""
    valid = np.isfinite(arr)
    if np.all(valid):
        return gaussian_filter(arr.astype(np.float32, copy=False), sigma=sigma, mode="nearest")
    if not np.any(valid):
        return np.full_like(arr, np.nan, dtype=np.float32)
    num = gaussian_filter(np.where(valid, arr, 0.0).astype(np.float32), sigma=sigma, mode="nearest")
    den = gaussian_filter(valid.astype(np.float32), sigma=sigma, mode="nearest")
    out = np.where(den > 1e-5, num / np.maximum(den, 1e-5), np.nan)
    out[~valid] = np.nan
    return out.astype(np.float32)


def compute_slrm(dtm: np.ndarray, pixel_size_m: float, radius_m: float = 15.0) -> np.ndarray:
    """Compute Simple Local Relief Model (SLRM) in meters via NaN-safe macro-trend removal.

    Args:
        dtm: 2D elevation array in meters (NaN for nodata).
        pixel_size_m: Ground pixel size in meters.
        radius_m: Characteristic archaeological feature radius in meters (default 15m).
    Returns:
        2D float32 SLRM array (meters; positive = raised bank/mound, negative = sunken ditch).
    """
    dtm_f = dtm.astype(np.float32, copy=False)
    valid = np.isfinite(dtm_f)
    if not np.any(valid):
        return np.full_like(dtm_f, np.nan, dtype=np.float32)
    # Mild micro-denoising only if sub-meter, then subtract macro-trend
    sigma_macro = max(1.2, (float(radius_m) / max(float(pixel_size_m), 0.05)) * 0.5)
    trend = _normalized_gaussian(dtm_f, sigma=sigma_macro)
    slrm = (dtm_f - trend).astype(np.float32)
    slrm[~valid] = np.nan
    return slrm


def compute_multi_slrm(
    dtm: np.ndarray,
    pixel_size_m: float,
    scales_m: Tuple[float, float, float] = (8.0, 18.0, 35.0),
) -> Dict[str, np.ndarray]:
    """Compute multi-scale SLRM across 3 archaeological feature scales (default 8m, 18m, 35m).

    Returns dict with keys `'slrm_8m'`, `'slrm_18m'`, `'slrm_35m'` (using actual scale ints),
    plus `'composite'` (weighted multi-scale combination emphasizing subtle micro-topography).
    """
    out: Dict[str, np.ndarray] = {}
    layers = []
    for r in scales_m:
        layer = compute_slrm(dtm, pixel_size_m, radius_m=float(r))
        key = f"slrm_{int(round(r))}m"
        out[key] = layer
        layers.append(layer)
    # Weighted sum: emphasize fine & medium archaeological relief while retaining large enclosures
    weights = (0.45, 0.35, 0.20) if len(layers) == 3 else tuple(1.0 / len(layers) for _ in layers)
    comp = np.zeros_like(layers[0], dtype=np.float32)
    valid = np.isfinite(dtm)
    for w, lay in zip(weights, layers):
        comp += float(w) * np.where(valid, np.nan_to_num(lay, nan=0.0), 0.0)
    comp[~valid] = np.nan
    out["composite"] = comp
    return out


def _directional_horizon_angles(
    dtm: np.ndarray,
    pixel_size_m: float,
    n_dirs: int,
    max_radius_px: int,
    compute_min: bool = False,
) -> Tuple[np.ndarray, np.ndarray]:
    """Fast vectorized computation of max (and optionally min) horizon elevation angles (radians)."""
    filled, valid = _fill_nans_local(dtm)
    h, w = filled.shape
    pix = max(float(pixel_size_m), 0.05)

    # Sample radii densely up to 8px, then slightly coarser for speed while retaining accuracy
    max_r = max(3, int(max_radius_px))
    radii = list(range(1, min(9, max_r + 1)))
    if max_r >= 9:
        r = 10
        while r <= max_r:
            radii.append(r)
            r += 2 if r < 20 else 3
        if radii[-1] != max_r:
            radii.append(max_r)

    angles = np.linspace(0.0, 2.0 * math.pi, int(n_dirs), endpoint=False)
    sum_max_tan = np.zeros((h, w), dtype=np.float32)
    sum_max_ang = np.zeros((h, w), dtype=np.float32)
    sum_min_ang = np.zeros((h, w), dtype=np.float32) if compute_min else np.empty((0, 0), dtype=np.float32)
    sum_sin_pos = np.zeros((h, w), dtype=np.float32)

    for theta in angles:
        dx_u = math.cos(theta)
        dy_u = math.sin(theta)
        max_slope = np.full((h, w), -1e9, dtype=np.float32)
        min_slope = np.full((h, w), 1e9, dtype=np.float32) if compute_min else None

        seen_offsets = set()
        for r in radii:
            dc = int(round(dx_u * r))
            dr = int(round(dy_u * r))
            if (dr == 0 and dc == 0) or (dr, dc) in seen_offsets:
                continue
            seen_offsets.add((dr, dc))
            dist_m = math.hypot(dr, dc) * pix

            # Slice overlap without wrap-around
            src_r0 = max(0, dr)
            src_r1 = min(h, h + dr)
            src_c0 = max(0, dc)
            src_c1 = min(w, w + dc)
            dst_r0 = max(0, -dr)
            dst_r1 = min(h, h - dr)
            dst_c0 = max(0, -dc)
            dst_c1 = min(w, w - dc)

            if src_r1 <= src_r0 or src_c1 <= src_c0:
                continue
            diff = filled[src_r0:src_r1, src_c0:src_c1] - filled[dst_r0:dst_r1, dst_c0:dst_c1]
            slope = diff / dist_m
            np.maximum(max_slope[dst_r0:dst_r1, dst_c0:dst_c1], slope, out=max_slope[dst_r0:dst_r1, dst_c0:dst_c1])
            if compute_min and min_slope is not None:
                np.minimum(min_slope[dst_r0:dst_r1, dst_c0:dst_c1], slope, out=min_slope[dst_r0:dst_r1, dst_c0:dst_c1])

        max_slope = np.where(max_slope < -1e8, 0.0, max_slope)
        elev_ang = np.arctan(max_slope)
        sum_max_ang += elev_ang
        sum_sin_pos += np.sin(np.maximum(elev_ang, 0.0))
        if compute_min and min_slope is not None:
            min_slope = np.where(min_slope > 1e8, 0.0, min_slope)
            sum_min_ang += np.arctan(min_slope)

    n = float(len(angles))
    if compute_min:
        return sum_max_ang / n, sum_min_ang / n
    return sum_sin_pos / n, sum_max_ang / n


def compute_svf(
    dtm: np.ndarray,
    pixel_size_m: float,
    n_dirs: int = 16,
    max_radius_px: int = 20,
) -> np.ndarray:
    """Compute Sky-View Factor (SVF in [0, 1]) via vectorized horizon elevation search."""
    valid = np.isfinite(dtm)
    if not np.any(valid):
        return np.full_like(dtm, np.nan, dtype=np.float32)
    mean_sin, _ = _directional_horizon_angles(
        dtm, pixel_size_m=pixel_size_m, n_dirs=n_dirs, max_radius_px=max_radius_px, compute_min=False
    )
    svf = np.clip(1.0 - mean_sin, 0.0, 1.0).astype(np.float32)
    svf[~valid] = np.nan
    return svf


def compute_openness(
    dtm: np.ndarray,
    pixel_size_m: float,
    n_dirs: int = 8,
    max_radius_px: int = 15,
) -> Tuple[np.ndarray, np.ndarray]:
    """Compute Positive and Negative Topographic Openness (degrees, Yokoyama et al. 2002).

    Positive Openness highlights convexities (banks, mounds, ridges) as bright;
    Negative Openness highlights concavities (ditches, trenches, moats) as dark.
    """
    valid = np.isfinite(dtm)
    if not np.any(valid):
        nan_arr = np.full_like(dtm, np.nan, dtype=np.float32)
        return nan_arr, nan_arr.copy()
    mean_max_ang, mean_min_ang = _directional_horizon_angles(
        dtm, pixel_size_m=pixel_size_m, n_dirs=n_dirs, max_radius_px=max_radius_px, compute_min=True
    )
    pos_open = (90.0 - np.degrees(mean_max_ang)).astype(np.float32)
    neg_open = (90.0 + np.degrees(mean_min_ang)).astype(np.float32)
    pos_open[~valid] = np.nan
    neg_open[~valid] = np.nan
    return pos_open, neg_open


def _hillshade_and_slope(
    dtm: np.ndarray,
    pixel_size_m: float,
    azimuth_deg: float = 315.0,
    altitude_deg: float = 35.0,
) -> Tuple[np.ndarray, np.ndarray]:
    filled, valid = _fill_nans_local(dtm)
    pix = max(float(pixel_size_m), 0.05)
    gy, gx = np.gradient(filled, pix)
    slope_rad = np.arctan(np.hypot(gx, gy))
    aspect_rad = np.arctan2(-gx, gy)
    az = math.radians(azimuth_deg)
    alt = math.radians(altitude_deg)
    hs = (
        math.sin(alt) * np.cos(slope_rad)
        + math.cos(alt) * np.sin(slope_rad) * np.cos(az - aspect_rad)
    )
    hs = np.clip(hs, 0.0, 1.0).astype(np.float32)
    slope_deg = np.degrees(slope_rad).astype(np.float32)
    hs[~valid] = np.nan
    slope_deg[~valid] = np.nan
    return hs, slope_deg


def _overlay_blend(base: np.ndarray, top: np.ndarray, opacity: float) -> np.ndarray:
    over = np.where(base < 0.5, 2.0 * base * top, 1.0 - 2.0 * (1.0 - base) * (1.0 - top))
    return np.clip((1.0 - opacity) * base + opacity * over, 0.0, 1.0)


def _multiply_blend(base: np.ndarray, top: np.ndarray, opacity: float) -> np.ndarray:
    mult = base * top
    return np.clip((1.0 - opacity) * base + opacity * mult, 0.0, 1.0)


def compute_vat_rgb(dtm: np.ndarray, pixel_size_m: float) -> np.ndarray:
    """Compute Kokalj-Somrak (2019) Visualization for Archaeological Topography (VAT) RGB image.

    Combines Analytical Hillshade + Inverted Slope (50% multiply) + Positive Openness (50% overlay)
    + Sky-View Factor (25% multiply) into a crisp uint8 (H, W, 3) RGB composite.
    """
    valid = np.isfinite(dtm)
    h, w = dtm.shape
    if not np.any(valid):
        return np.zeros((h, w, 3), dtype=np.uint8)

    # Adaptive horizon radius ~15m capped for speed
    rad_px = int(np.clip(round(15.0 / max(float(pixel_size_m), 0.25)), 10, 22))
    hs, slope_deg = _hillshade_and_slope(dtm, pixel_size_m, azimuth_deg=315.0, altitude_deg=35.0)
    svf = compute_svf(dtm, pixel_size_m, n_dirs=16, max_radius_px=rad_px)
    pos_open, _ = compute_openness(dtm, pixel_size_m, n_dirs=8, max_radius_px=max(8, int(rad_px * 0.75)))

    hs_n = np.nan_to_num(hs, nan=0.5)
    # Inverted slope: flat=1.0, >=45 deg=0.0
    slope_inv = np.clip(1.0 - np.nan_to_num(slope_deg, nan=0.0) / 45.0, 0.0, 1.0)
    # Positive openness stretched 68..94 deg
    po_n = np.clip((np.nan_to_num(pos_open, nan=85.0) - 68.0) / 26.0, 0.0, 1.0)
    # SVF stretched 0.70..1.00
    svf_n = np.clip((np.nan_to_num(svf, nan=0.95) - 0.70) / 0.30, 0.0, 1.0)

    # Kokalj & Somrak VAT blending stack
    v = _multiply_blend(hs_n, slope_inv, opacity=0.50)
    v = _overlay_blend(v, po_n, opacity=0.50)
    v = _multiply_blend(v, svf_n, opacity=0.25)

    # Mild percentile contrast stretch on valid pixels so subtle 15–50cm earthworks pop cleanly
    vals = v[valid]
    lo, hi = np.percentile(vals, [1.5, 98.5])
    if hi - lo > 1e-4:
        v = np.clip((v - lo) / (hi - lo), 0.0, 1.0)

    # Subtle neutral-warm parchment tint (preserves pure readability while distinguishing from raw grayscale)
    r = np.clip(v * 255.0, 0, 255)
    g = np.clip((v * 0.985) * 255.0, 0, 255)
    b = np.clip((v * 0.955) * 255.0, 0, 255)
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8)
    rgb[~valid] = 20
    return rgb


def extract_profiles(
    slrm: np.ndarray,
    cx: int,
    cy: int,
    half_len_px: int,
    pixel_size_m: float,
    strip_half_width_px: int = 1,
) -> Dict[str, object]:
    """Extract N-S, E-W, and diagonal centimeter-scale relief cross-sections centered at (cx=col, cy=row).

    Note: `cx` is column (x/East), `cy` is row (y/South), matching standard image coordinates.
    Returns dict with `dist_m`, `ns_cm`, `ew_cm`, `diag_ne_cm`, `diag_nw_cm`, `peak_to_trough_cm`.
    """
    h, w = slrm.shape
    cx = int(np.clip(round(cx), 0, w - 1))
    cy = int(np.clip(round(cy), 0, h - 1))
    hl = max(4, int(half_len_px))
    sw = max(0, int(strip_half_width_px))
    offsets = np.arange(-hl, hl + 1, dtype=int)
    dist_m = (offsets * float(pixel_size_m)).astype(np.float32)

    ns = np.full(len(offsets), np.nan, dtype=np.float32)
    ew = np.full(len(offsets), np.nan, dtype=np.float32)
    d_ne = np.full(len(offsets), np.nan, dtype=np.float32)
    d_nw = np.full(len(offsets), np.nan, dtype=np.float32)

    for i, off in enumerate(offsets):
        # N-S profile (North = negative row offset -> positive distance or standard -hl..+hl N->S)
        r = cy + off
        if 0 <= r < h:
            c0, c1 = max(0, cx - sw), min(w, cx + sw + 1)
            seg = slrm[r, c0:c1]
            if np.any(np.isfinite(seg)):
                ns[i] = float(np.nanmedian(seg)) * 100.0
        # E-W profile
        c = cx + off
        if 0 <= c < w:
            r0, r1 = max(0, cy - sw), min(h, cy + sw + 1)
            seg = slrm[r0:r1, c]
            if np.any(np.isfinite(seg)):
                ew[i] = float(np.nanmedian(seg)) * 100.0
        # Diagonals
        r_nw, c_nw = cy + off, cx + off
        if 0 <= r_nw < h and 0 <= c_nw < w and np.isfinite(slrm[r_nw, c_nw]):
            d_nw[i] = float(slrm[r_nw, c_nw]) * 100.0
        r_ne, c_ne = cy - off, cx + off
        if 0 <= r_ne < h and 0 <= c_ne < w and np.isfinite(slrm[r_ne, c_ne]):
            d_ne[i] = float(slrm[r_ne, c_ne]) * 100.0

    combined = np.concatenate([ns[np.isfinite(ns)], ew[np.isfinite(ew)]])
    if combined.size >= 4:
        p98, p02 = np.percentile(combined, [98.0, 2.0])
        peak_to_trough = float(max(0.0, p98 - p02))
    else:
        peak_to_trough = 0.0

    return {
        "dist_m": dist_m,
        "ns_cm": ns,
        "ew_cm": ew,
        "diag_ne_cm": d_ne,
        "diag_nw_cm": d_nw,
        "peak_to_trough_cm": peak_to_trough,
    }
