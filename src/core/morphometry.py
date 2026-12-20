"""Morphometric footprint measurement for bare-earth LiDAR SLRM and optical RGB patches.

Uses only ``numpy``, ``scipy``, and ``scikit-image`` (zero external bloat).
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import ndimage
from skimage.measure import label, regionprops


_MAD_TO_SIGMA = 1.4826


def _robust_center_and_sigma(arr: np.ndarray) -> tuple[float, float]:
    """Return robust (median, 1.4826 * MAD) over finite entries, with safe fallbacks."""
    finite = arr[np.isfinite(arr)]
    if finite.size == 0:
        return 0.0, 0.0
    med = float(np.median(finite))
    mad = float(np.median(np.abs(finite - med)))
    sigma = _MAD_TO_SIGMA * mad
    if sigma < 1e-6:
        std = float(np.std(finite))
        if std >= 1e-6:
            sigma = std
        else:
            span = float(np.max(np.abs(finite - med)))
            sigma = 0.25 * span if span >= 1e-6 else 0.0
    return med, sigma


def _resolve_center(shape: tuple[int, int], center_rc: tuple[float, float] | None) -> tuple[int, int]:
    """Clamp or default ``center_rc`` to valid integer pixel indices."""
    h, w = shape
    if center_rc is None:
        return h // 2, w // 2
    r = int(np.clip(round(float(center_rc[0])), 0, h - 1))
    c = int(np.clip(round(float(center_rc[1])), 0, w - 1))
    return r, c


def _select_central_component(
    binary: np.ndarray,
    cr: int,
    cc: int,
    search_radius_px: int = 8,
) -> tuple[np.ndarray, int]:
    """Select the connected component containing ``(cr, cc)``, or the nearest within ``search_radius_px``."""
    labeled = label(binary, connectivity=2)
    lbl = int(labeled[cr, cc])
    if lbl == 0:
        h, w = binary.shape
        r0 = max(0, cr - search_radius_px)
        r1 = min(h, cr + search_radius_px + 1)
        c0 = max(0, cc - search_radius_px)
        c1 = min(w, cc + search_radius_px + 1)
        sub = labeled[r0:r1, c0:c1]
        rr, ccc = np.nonzero(sub > 0)
        if rr.size == 0:
            return np.zeros_like(binary, dtype=bool), 0
        dists2 = (rr + r0 - cr) ** 2 + (ccc + c0 - cc) ** 2
        best = int(np.argmin(dists2))
        lbl = int(sub[rr[best], ccc[best]])
    return (labeled == lbl), lbl


def _pca_axes_and_orientation(comp_mask: np.ndarray, pixel_size_m: float) -> tuple[float, float, float]:
    """Compute equivalent-ellipse (length_m, width_m, orientation_deg) via PCA covariance."""
    rr, cc = np.nonzero(comp_mask)
    if rr.size == 0:
        return 0.0, 0.0, 0.0
    if rr.size == 1:
        px = float(pixel_size_m)
        return px, px, 0.0

    # Coordinates in meters: x = col, y = row
    pts = np.column_stack((cc.astype(np.float64), rr.astype(np.float64))) * float(pixel_size_m)
    pts -= pts.mean(axis=0, keepdims=True)
    cov = np.cov(pts, rowvar=False, ddof=0)
    eigvals, eigvecs = np.linalg.eigh(cov)
    # Sort descending so index 0 is major axis
    order = np.argsort(eigvals)[::-1]
    eigvals = np.maximum(eigvals[order], 0.0)
    major_vec = eigvecs[:, order[0]]

    # For a uniform ellipse of semi-axes (a, b), variance along axis is a^2 / 4 => diameter = 4 * sqrt(var).
    length_m = float(4.0 * np.sqrt(eigvals[0]))
    width_m = float(4.0 * np.sqrt(eigvals[1]))
    # Ensure minimum 1-pixel width for degenerate linear ridges
    px = float(pixel_size_m)
    length_m = max(length_m, px)
    width_m = max(width_m, px)

    angle_deg = float(np.degrees(np.arctan2(major_vec[1], major_vec[0])))
    # Fold into [-90, 90]
    while angle_deg > 90.0:
        angle_deg -= 180.0
    while angle_deg <= -90.0:
        angle_deg += 180.0
    return length_m, width_m, angle_deg


def _region_metrics(comp_mask: np.ndarray, pixel_size_m: float) -> dict[str, float]:
    """Compute unified morphometric metrics for a single binary connected component."""
    px = float(pixel_size_m)
    n_px = int(np.count_nonzero(comp_mask))
    if n_px == 0:
        return {
            "length_m": 0.0,
            "width_m": 0.0,
            "aspect_ratio": 0.0,
            "equivalent_diameter_m": 0.0,
            "area_m2": 0.0,
            "solidity": 0.0,
            "orientation_deg": 0.0,
            "n_pixels": 0,
        }

    area_m2 = float(n_px * (px ** 2))
    eq_diam_m = float(2.0 * np.sqrt(area_m2 / np.pi))

    props = regionprops(comp_mask.astype(np.uint8))[0]
    rp_len = float(props.axis_major_length * px)
    rp_wid = float(props.axis_minor_length * px)
    solidity = float(props.solidity) if props.solidity is not None and np.isfinite(props.solidity) else 1.0

    # Cross-check with PCA axes (identical for filled ellipses, well-behaved for hollow rings)
    pca_len, pca_wid, pca_angle = _pca_axes_and_orientation(comp_mask, px)
    length_m = max(rp_len, pca_len, px)
    width_m = max(min(rp_wid, length_m), px) if rp_wid > 0 else max(min(pca_wid, length_m), px)
    aspect_ratio = float(length_m / width_m) if width_m > 0 else 1.0

    return {
        "length_m": round(length_m, 3),
        "width_m": round(width_m, 3),
        "aspect_ratio": round(aspect_ratio, 3),
        "equivalent_diameter_m": round(eq_diam_m, 3),
        "area_m2": round(area_m2, 3),
        "solidity": round(float(np.clip(solidity, 0.0, 1.0)), 4),
        "orientation_deg": round(pca_angle, 2),
        "n_pixels": n_px,
    }


def measure_lidar_footprint(
    slrm: np.ndarray,
    pixel_size_m: float,
    center_rc: tuple[float, float] | None = None,
    polarity: str = "positive",
    z_thresh: float = 1.5,
) -> dict[str, Any]:
    """Extract the central LiDAR SLRM anomaly footprint and compute metric morphometry.

    Parameters
    ----------
    slrm:
        2-D Simple Local Relief Model array (meters). NaNs are ignored.
    pixel_size_m:
        Ground sampling distance in meters per pixel.
    center_rc:
        Optional ``(row, col)`` seed center. Defaults to patch center.
    polarity:
        ``"positive"`` (mounds/banks/cairns), ``"negative"`` (ditches/pits),
        or ``"auto"`` (selects stronger local polarity around ``center_rc``).
    z_thresh:
        Threshold in robust standard deviations (``1.4826 * MAD``) above/below median.
    """
    arr = np.asarray(slrm, dtype=np.float64)
    if arr.ndim != 2:
        raise ValueError(f"Expected 2-D SLRM array, got shape {arr.shape}")
    if pixel_size_m <= 0:
        raise ValueError(f"pixel_size_m must be positive, got {pixel_size_m}")

    pol = polarity.lower().strip()
    if pol not in {"positive", "negative", "auto"}:
        raise ValueError(f"polarity must be 'positive', 'negative', or 'auto'; got {polarity!r}")

    cr, cc = _resolve_center(arr.shape, center_rc)
    med, sigma = _robust_center_and_sigma(arr)
    if sigma <= 0.0:
        out = _region_metrics(np.zeros(arr.shape, dtype=bool), pixel_size_m)
        out.update({"peak_relief_cm": 0.0, "polarity_used": pol, "threshold_m": 0.0, "found": False})
        return out

    delta = arr - med
    finite = np.isfinite(delta)

    if pol == "auto":
        r0, r1 = max(0, cr - 6), min(arr.shape[0], cr + 7)
        c0, c1 = max(0, cc - 6), min(arr.shape[1], cc + 7)
        core = delta[r0:r1, c0:c1]
        core_f = core[np.isfinite(core)]
        if core_f.size == 0:
            pol = "positive"
        else:
            pos_peak = float(np.max(core_f))
            neg_peak = float(-np.min(core_f))
            pol = "positive" if pos_peak >= neg_peak else "negative"

    thresh_m = float(z_thresh) * sigma
    if pol == "positive":
        binary = finite & (delta >= thresh_m)
    else:
        binary = finite & (delta <= -thresh_m)

    if np.any(binary):
        cleaned = ndimage.binary_opening(binary, iterations=1)
        if np.any(cleaned):
            binary = ndimage.binary_fill_holes(cleaned)

    search_r = max(4, int(round(10.0 / float(pixel_size_m))))
    comp_mask, lbl = _select_central_component(binary, cr, cc, search_radius_px=search_r)

    if lbl == 0:
        out = _region_metrics(comp_mask, pixel_size_m)
        out.update({"peak_relief_cm": 0.0, "polarity_used": pol, "threshold_m": round(thresh_m, 5), "found": False})
        return out

    vals = delta[comp_mask]
    peak_m = float(np.max(vals)) if pol == "positive" else float(np.min(vals))
    peak_relief_cm = round(abs(peak_m) * 100.0, 2)

    out = _region_metrics(comp_mask, pixel_size_m)
    out.update(
        {
            "peak_relief_cm": peak_relief_cm,
            "polarity_used": pol,
            "threshold_m": round(thresh_m, 5),
            "found": True,
        }
    )
    return out


def measure_optical_footprint(
    rgb: np.ndarray,
    pixel_size_m: float,
    center_rc: tuple[float, float] | None = None,
    mode: str = "auto",
    z_thresh: float = 1.5,
) -> dict[str, Any]:
    """Compute local luminance contrast z-map around ``center_rc`` and measure optical footprint.

    Parameters
    ----------
    rgb:
        2-D grayscale or 3-D RGB/RGBA image array.
    pixel_size_m:
        Ground sampling distance in meters per pixel.
    center_rc:
        Optional ``(row, col)`` seed center. Defaults to patch center.
    mode:
        ``"auto"``, ``"bright"``/``"positive"``, ``"dark"``/``"negative"``, or ``"abs"``/``"both"``.
    z_thresh:
        Threshold in robust standard deviations (``1.4826 * MAD``) on smoothed luminance.
    """
    img = np.asarray(rgb, dtype=np.float64)
    if img.ndim == 3 and img.shape[2] >= 3:
        lum = 0.2126 * img[..., 0] + 0.7152 * img[..., 1] + 0.0722 * img[..., 2]
    elif img.ndim == 2:
        lum = img
    else:
        raise ValueError(f"Expected 2-D grayscale or 3-D RGB array, got shape {img.shape}")

    if pixel_size_m <= 0:
        raise ValueError(f"pixel_size_m must be positive, got {pixel_size_m}")

    m = mode.lower().strip()
    if m not in {"auto", "bright", "positive", "dark", "negative", "abs", "both"}:
        raise ValueError(f"mode must be 'auto', 'bright', 'dark', or 'abs'; got {mode!r}")

    # Replace NaNs with median before Gaussian smoothing
    finite_mask = np.isfinite(lum)
    if not np.any(finite_mask):
        out = _region_metrics(np.zeros(lum.shape, dtype=bool), pixel_size_m)
        out.update({"mode_used": m, "peak_z": 0.0, "found": False})
        return out

    lum_clean = lum.copy()
    if not np.all(finite_mask):
        lum_clean[~finite_mask] = float(np.median(lum[finite_mask]))

    smooth_sigma_px = float(np.clip(0.45 / float(pixel_size_m), 0.5, 1.25))
    lum_smooth = ndimage.gaussian_filter(lum_clean, sigma=smooth_sigma_px)

    med, sigma = _robust_center_and_sigma(lum_smooth)
    if sigma <= 0.0:
        out = _region_metrics(np.zeros(lum.shape, dtype=bool), pixel_size_m)
        out.update({"mode_used": m, "peak_z": 0.0, "found": False})
        return out

    z_map = (lum_smooth - med) / sigma
    cr, cc = _resolve_center(lum.shape, center_rc)

    if m == "auto":
        r0, r1 = max(0, cr - 10), min(lum.shape[0], cr + 11)
        c0, c1 = max(0, cc - 10), min(lum.shape[1], cc + 11)
        core = z_map[r0:r1, c0:c1]
        pos_max = float(np.max(core))
        neg_max = float(-np.min(core))
        mode_used = "bright" if pos_max >= neg_max else "dark"
    elif m in {"bright", "positive"}:
        mode_used = "bright"
    elif m in {"dark", "negative"}:
        mode_used = "dark"
    else:
        mode_used = "abs"

    if mode_used == "bright":
        binary = finite_mask & (z_map >= float(z_thresh))
    elif mode_used == "dark":
        binary = finite_mask & (z_map <= -float(z_thresh))
    else:
        binary = finite_mask & (np.abs(z_map) >= float(z_thresh))

    # Mild morphological closing to stitch single-pixel gaps inside optical walls/features
    if np.any(binary):
        binary = ndimage.binary_closing(binary, iterations=1)

    search_r = max(6, int(round(12.0 / float(pixel_size_m))))
    comp_mask, lbl = _select_central_component(binary, cr, cc, search_radius_px=search_r)

    if lbl == 0:
        out = _region_metrics(comp_mask, pixel_size_m)
        out.update({"mode_used": mode_used, "peak_z": 0.0, "found": False})
        return out

    z_vals = z_map[comp_mask]
    if mode_used == "bright":
        peak_z = float(np.max(z_vals))
    elif mode_used == "dark":
        peak_z = float(np.min(z_vals))
    else:
        idx = int(np.argmax(np.abs(z_vals)))
        peak_z = float(z_vals[idx])

    out = _region_metrics(comp_mask, pixel_size_m)
    out.update({"mode_used": mode_used, "peak_z": round(peak_z, 3), "found": True})
    return out


_LINEAR_MORPHOLOGY_KEYWORDS = ("kite", "wall", "avenue", "linear", "alignment")


def check_elongation_flag(
    aspect_ratio: float,
    morphology: str = "",
    max_aspect_ratio: float = 3.5,
) -> dict[str, Any]:
    """Pre-vet overly elongated anomalies as likely natural streams, ditches, or roads.

    Explicitly linear archaeological morphologies (containing ``"kite"``, ``"wall"``,
    ``"avenue"``, ``"linear"``, or ``"alignment"``) are exempted from flagging.
    """
    ar = float(aspect_ratio)
    max_ar = float(max_aspect_ratio)
    morph_l = (morphology or "").lower().strip()
    import re
    morph_tokens = set(re.split(r"[^a-z0-9]+", morph_l))
    exempt = any(kw in morph_tokens for kw in _LINEAR_MORPHOLOGY_KEYWORDS)
    flagged = (ar > max_ar) and not exempt

    if exempt and ar > max_ar:
        reason = f"Exempt linear morphology ({morphology!r}) despite aspect_ratio={ar:.2f} > {max_ar:.2f}"
    elif flagged:
        reason = (
            f"Elongated anomaly (aspect_ratio={ar:.2f} > {max_ar:.2f}); "
            "likely natural stream, modern ditch, or road"
        )
    else:
        reason = f"Within elongation threshold (aspect_ratio={ar:.2f} <= {max_ar:.2f})"

    return {
        "flagged": flagged,
        "exempt": exempt,
        "aspect_ratio": round(ar, 3),
        "max_aspect_ratio": round(max_ar, 3),
        "morphology": morphology,
        "reason": reason,
    }
