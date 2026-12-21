"""
CHTHONOS v3.1 ("Operation New Horizons") — Publication-Grade Forensic Evidence Plate Generator.

Renders:
1. Individual 6-panel Forensic Evidence Plates (`docs/plates/{candidate_id}.jpg`)
   supporting Bare-Earth LiDAR theaters (UK, NL, CH, US + v2.0 Germany NRW,
   Belgium Flanders, Wales, Estonia + v2.1 France IGN LiDAR HD 0.5m +
   v3.0 Germany Brandenburg DGM1 1m + v3.1 Scotland 1m Bare-Earth LiDAR) and
   Arid Optical+SAR theaters (MENA, South America, North Africa).
2. Per-theater Composite Master Plates (`docs/plates/theater_{slug}_plate.jpg`)
   showing the top Ironclad survivors side-by-side.
3. Global Multi-Theater Showcase Plate (`docs/plates/chthonos_global_master_plate.jpg`).

v1.0 compatibility: every v1.0 function signature is unchanged; v1.0 plates
re-render byte-for-byte identical layouts (only the version footer changes).
"""

from __future__ import annotations

import json
import math
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import numpy as np
from scipy import ndimage


# ---------------------------------------------------------------------------
# Color & Typography Theme (PELAGOS / OURANOS High-Contrast Forensic Palette)
# ---------------------------------------------------------------------------
BG_DARK = "#0c111b"
PANEL_BG = "#131b2b"
BORDER_CLR = "#26344d"
TEXT_PRIMARY = "#f1f5f9"
TEXT_MUTED = "#94a3b8"
ACCENT_CYAN = "#38bdf8"
ACCENT_AMBER = "#f59e0b"
ACCENT_EMERALD = "#10b981"
ACCENT_ROSE = "#f43f5e"
ACCENT_SLATE = "#64748b"

STATUS_STYLES: Dict[str, Tuple[str, str]] = {
    "IRONCLAD_SURVIVOR": (ACCENT_EMERALD, "IRONCLAD SURVIVOR"),
    "PROVISIONAL_HOLD": (ACCENT_AMBER, "PROVISIONAL HOLD"),
    "PENDING": (ACCENT_CYAN, "PENDING VISUAL AUDIT"),
    "KILLED_MODERN": (ACCENT_ROSE, "KILLED: MODERN"),
    "KILLED_NATURAL": (ACCENT_ROSE, "KILLED: NATURAL"),
    "KILLED_KNOWN": ("#a855f7", "KILLED: KNOWN SITE"),
    "KILLED_LOW_SNR": (ACCENT_SLATE, "KILLED: LOW SNR"),
}

PIPELINE_VERSION = "CHTHONOS v6.2 (Operation Quarter-Thousand Push)"

THEATER_SLUGS: Dict[str, str] = {
    # v1.0 theaters
    "UK_ENGLAND_LIDAR": "uk_england",
    "NETHERLANDS_AHN4": "netherlands_veluwe",
    "SWITZERLAND_ALTI3D": "switzerland_alpine",
    "US_3DEP_LIDAR": "us_3dep",
    "MENA_ARID": "mena_arid",
    "SOUTH_AMERICA_ANDEAN": "south_america",
    # v2.0 theaters
    "GERMANY_NRW_DGM": "germany_nrw",
    "BELGIUM_FLANDERS_DHMV": "belgium_flanders",
    "WALES_LIDAR_1M": "wales_lidar",
    "ESTONIA_MAAAMET_1M": "estonia_baltic",
    "NORTH_AFRICA_ARID": "north_africa_arid",
    # v2.1 theaters
    "FRANCE_LIDAR_HD": "france_lidarhd",
    # v3.0 theaters
    "GERMANY_BRANDENBURG_DGM": "germany_brandenburg",
    # v3.1 theaters
    "SCOTLAND_LIDAR_1M": "scotland_lidar",
    # v3.5 theaters (Operation Four New Nations)
    "NORWAY_HOYDEDATA_1M": "norway_hoydedata",
    "AUSTRIA_TIROL_DGM_0.5M": "austria_tirol",
    "CANADA_HRDEM_1M": "canada_hrdem",
    "NZ_LINZ_DEM_1M": "nz_linz",
    # v3.9 theaters (Operation Vistula & Levant)
    "POLAND_GUGIK_1M": "poland_gugik",
    "SPAIN_CNIG_MDT_2M": "spain_cnig",
    "ITALY_TINITALY_10M": "italy_tinitaly",
}

# Human-readable short names (plate titles / global showcase)
THEATER_LABELS: Dict[str, str] = {
    "UK_ENGLAND_LIDAR": "England (EA 1m LiDAR)",
    "NETHERLANDS_AHN4": "Netherlands (AHN4 0.5m)",
    "SWITZERLAND_ALTI3D": "Switzerland (swissALTI3D 0.5m)",
    "US_3DEP_LIDAR": "USA (USGS 3DEP 1m)",
    "MENA_ARID": "MENA Arid (Optical + S1 SAR)",
    "SOUTH_AMERICA_ANDEAN": "South America Andean (Optical + S1 SAR)",
    "GERMANY_NRW_DGM": "Germany NRW (DGM1 1m)",
    "BELGIUM_FLANDERS_DHMV": "Belgium Flanders (DHMV II 1m)",
    "WALES_LIDAR_1M": "Wales (NRW/WG 1m LiDAR)",
    "ESTONIA_MAAAMET_1M": "Estonia (Maa-amet 1m DTM)",
    "NORTH_AFRICA_ARID": "North Africa Arid (Optical + S1 SAR)",
    "FRANCE_LIDAR_HD": "France (IGN LiDAR HD 0.5m)",
    "GERMANY_BRANDENBURG_DGM": "Germany Brandenburg (LGB DGM1 1m)",
    "SCOTLAND_LIDAR_1M": "Scotland (SRSP 1m LiDAR)",
    "NORWAY_HOYDEDATA_1M": "Norway (Høydedata 1m DTM)",
    "AUSTRIA_TIROL_DGM_0.5M": "Austria Tirol (DGM 0.5m)",
    "CANADA_HRDEM_1M": "Canada (HRDEM 1m DTM)",
    "NZ_LINZ_DEM_1M": "New Zealand (LINZ 1m DTM)",
    "POLAND_GUGIK_1M": "Poland (GUGiK NMT 1m)",
    "SPAIN_CNIG_MDT_2M": "Spain (CNIG/IGN MDT 2m)",
    "ITALY_TINITALY_10M": "Italy (INGV Tinitaly 10m)",
}

# Arid optical+SAR theaters (no bare-earth LiDAR; Esri optical is primary)
ARID_THEATERS = frozenset({"MENA_ARID", "SOUTH_AMERICA_ANDEAN", "NORTH_AFRICA_ARID"})
# Native LiDAR DTM resolution fallbacks (used only if patch lacks pixel_size_m)
HALF_METER_THEATERS = frozenset({"NETHERLANDS_AHN4", "SWITZERLAND_ALTI3D", "FRANCE_LIDAR_HD", "AUSTRIA_TIROL_DGM_0.5M"})
LIDAR_SOURCE_LABELS: Dict[str, str] = {
    "UK_ENGLAND_LIDAR": "EA 1m DTM",
    "NETHERLANDS_AHN4": "AHN4 0.5m DTM",
    "SWITZERLAND_ALTI3D": "swissALTI3D 0.5m",
    "US_3DEP_LIDAR": "USGS 3DEP DTM",
    "GERMANY_NRW_DGM": "NRW DGM1",
    "BELGIUM_FLANDERS_DHMV": "DHMV II DTM",
    "WALES_LIDAR_1M": "Wales 1m DTM",
    "ESTONIA_MAAAMET_1M": "Maa-amet DTM",
    "FRANCE_LIDAR_HD": "IGN LiDAR HD 0.5m",
    "GERMANY_BRANDENBURG_DGM": "LGB BB DGM1",
    "SCOTLAND_LIDAR_1M": "SRSP 1m DTM",
    "NORWAY_HOYDEDATA_1M": "Kartverket 1m DTM",
    "AUSTRIA_TIROL_DGM_0.5M": "Tirol DGM 0.5m",
    "CANADA_HRDEM_1M": "NRCan HRDEM 1m",
    "NZ_LINZ_DEM_1M": "LINZ 1m DTM",
    "POLAND_GUGIK_1M": "GUGiK NMT 1m DTM",
    "SPAIN_CNIG_MDT_2M": "CNIG/IGN MDT 2m",
    "ITALY_TINITALY_10M": "INGV Tinitaly 10m",
}

# Registry distance keys -> short telemetry labels (generic: any `*_nearest_m` is shown)
REGISTRY_LABELS: Dict[str, str] = {
    "nhle_nearest_m": "NHLE",
    "nrhp_nearest_m": "NRHP",
    "wikidata_nearest_m": "Wiki",
    "osm_historic_nearest_m": "OSM",
    "cadw_nearest_m": "Cadw",
    "coflein_nearest_m": "Coflein",
    "canmore_nearest_m": "Canmore",
    "nrw_bodendenkmal_nearest_m": "NRW-BD",
    "onroerend_erfgoed_nearest_m": "OE",
    "muinsus_nearest_m": "Muinsus",
    "merimee_nearest_m": "Mérimée",
    "pleiades_nearest_m": "Pleiades",
}


def theater_slug(theater: str) -> str:
    return THEATER_SLUGS.get(theater, str(theater).lower())


def theater_label(theater: str) -> str:
    return THEATER_LABELS.get(theater, str(theater).replace("_", " ").title())


def registry_distance_items(reg: Dict[str, Any]) -> List[Tuple[str, Any]]:
    """Ordered (label, distance) pairs for every `*_nearest_m` registry key present."""
    items: List[Tuple[str, Any]] = []
    seen = set()
    for key, lbl in REGISTRY_LABELS.items():
        if key in reg:
            items.append((lbl, reg.get(key)))
            seen.add(key)
    for key in sorted(reg.keys()):
        if key.endswith("_nearest_m") and key not in seen:
            items.append((key[: -len("_nearest_m")].upper()[:8], reg.get(key)))
    return items


# ---------------------------------------------------------------------------
# Patch Loading & Array Helpers
# ---------------------------------------------------------------------------
def load_patch_npz(npz_path: str | Path) -> Dict[str, Any]:
    """Load a candidate `.npz` multi-modal patch robustly."""
    npz_path = Path(npz_path)
    out: Dict[str, Any] = {}
    if not npz_path.exists():
        return out

    with np.load(npz_path, allow_pickle=True) as data:
        for key in data.files:
            val = data[key]
            if key == "meta":
                try:
                    item = val.item() if val.ndim == 0 else val
                    if isinstance(item, (bytes, str)):
                        out["meta"] = json.loads(item)
                    elif isinstance(item, dict):
                        out["meta"] = item
                    else:
                        out["meta"] = {"raw": str(item)}
                except Exception:
                    out["meta"] = {}
            else:
                if val.ndim == 0 and val.dtype == object:
                    item = val.item()
                    out[key] = item
                else:
                    out[key] = np.array(val)
    return out


def _is_valid_2d(arr: Any) -> bool:
    if arr is None or not isinstance(arr, np.ndarray):
        return False
    if arr.ndim != 2 or arr.size < 16:
        return False
    finite = np.isfinite(arr)
    if finite.sum() < 10:
        return False
    return float(np.nanstd(arr[finite])) > 1e-8


def _is_valid_rgb(arr: Any) -> bool:
    if arr is None or not isinstance(arr, np.ndarray):
        return False
    if arr.ndim != 3 or arr.shape[2] < 3 or arr.shape[0] < 8 or arr.shape[1] < 8:
        return False
    finite = np.isfinite(arr[..., :3])
    return finite.sum() > 24


def _normalize_rgb(rgb: np.ndarray) -> np.ndarray:
    arr = rgb[..., :3].astype(np.float32)
    arr = np.nan_to_num(arr, nan=0.0)
    if arr.max() > 1.5:
        arr = arr / 255.0
    return np.clip(arr, 0.0, 1.0)


def _enhance_optical_rgb(rgb: np.ndarray) -> np.ndarray:
    """Percentile contrast stretch + subtle unsharp mask for desert stone visibility."""
    arr = _normalize_rgb(rgb)
    out = np.zeros_like(arr)
    for c in range(3):
        ch = arr[..., c]
        lo, hi = np.percentile(ch, [1.5, 98.5])
        if hi - lo < 1e-4:
            out[..., c] = ch
        else:
            out[..., c] = np.clip((ch - lo) / (hi - lo), 0.0, 1.0)
    blurred = ndimage.gaussian_filter(out, sigma=(1.2, 1.2, 0))
    sharp = np.clip(out + 0.55 * (out - blurred), 0.0, 1.0)
    return sharp


def _fallback_slrm(dtm: np.ndarray, pixel_size_m: float, radius_m: float = 15.0) -> np.ndarray:
    """Fallback Simple Local Relief Model if `slrm` not precomputed in npz."""
    arr = dtm.astype(np.float32)
    mask = np.isfinite(arr)
    if not mask.any():
        return np.zeros_like(arr)
    med = float(np.nanmedian(arr[mask]))
    filled = np.where(mask, arr, med)
    sigma = max(1.5, radius_m / max(pixel_size_m, 0.1) / 2.0)
    smooth = ndimage.gaussian_filter(filled, sigma=sigma)
    slrm = np.where(mask, arr - smooth, np.nan)
    return slrm


def _fallback_hillshade(dtm: np.ndarray, pixel_size_m: float, az_deg: float = 315.0, alt_deg: float = 35.0) -> np.ndarray:
    arr = dtm.astype(np.float32)
    med = float(np.nanmedian(arr)) if np.isfinite(arr).any() else 0.0
    filled = np.where(np.isfinite(arr), arr, med)
    gy, gx = np.gradient(filled, pixel_size_m)
    slope = np.pi / 2.0 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az = np.radians(az_deg)
    alt = np.radians(alt_deg)
    hs = np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - aspect)
    return np.clip((hs + 1.0) / 2.0, 0.0, 1.0)


def _fallback_vat_rgb(dtm: np.ndarray, slrm: Optional[np.ndarray], svf: Optional[np.ndarray], pixel_size_m: float) -> np.ndarray:
    """Synthesize a clean multi-azimuth VAT-like RGB composite when precomputed `vat` is absent."""
    hs1 = _fallback_hillshade(dtm, pixel_size_m, 315.0, 35.0)
    hs2 = _fallback_hillshade(dtm, pixel_size_m, 45.0, 35.0)
    hs3 = _fallback_hillshade(dtm, pixel_size_m, 135.0, 35.0)
    hs = 0.50 * hs1 + 0.30 * hs2 + 0.20 * hs3

    if _is_valid_2d(svf):
        s_lo, s_hi = np.nanpercentile(svf, [2, 98])
        svf_n = np.clip((np.nan_to_num(svf, nan=s_lo) - s_lo) / max(s_hi - s_lo, 1e-5), 0, 1)
    else:
        svf_n = hs

    if _is_valid_2d(slrm):
        lim = max(float(np.nanpercentile(np.abs(slrm), 97)), 0.15)
        slrm_n = np.clip(0.5 + np.nan_to_num(slrm, nan=0.0) / (2.0 * lim), 0, 1)
    else:
        slrm_n = np.full_like(hs, 0.5)

    r = np.clip(0.50 * hs + 0.30 * svf_n + 0.25 * slrm_n, 0, 1)
    g = np.clip(0.52 * hs + 0.33 * svf_n + 0.15 * slrm_n, 0, 1)
    b = np.clip(0.45 * hs + 0.40 * svf_n + 0.15 * (1.0 - slrm_n), 0, 1)
    return np.stack([r, g, b], axis=-1)


def _crop_center(arr: np.ndarray, zoom_factor: float = 2.0) -> np.ndarray:
    h, w = arr.shape[:2]
    nh = max(16, int(round(h / zoom_factor)))
    nw = max(16, int(round(w / zoom_factor)))
    y0 = max(0, (h - nh) // 2)
    x0 = max(0, (w - nw) // 2)
    return arr[y0 : y0 + nh, x0 : x0 + nw]


def _pick_scale_bar_m(span_m: float) -> float:
    """Choose a clean human-readable scale bar length (~20–30% of image width)."""
    target = span_m * 0.24
    for nice in [5, 10, 20, 25, 50, 100, 150, 200, 250, 500]:
        if nice >= target * 0.75:
            return float(nice)
    return float(max(10, round(target, -1)))


def _add_open_crosshair(ax: plt.Axes, h: int, w: int, color: str = ACCENT_CYAN, gap_frac: float = 0.20) -> None:
    """Subtle dashed crosshair with an open central window so the feature is unobstructed."""
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    gap_y = h * gap_frac
    gap_x = w * gap_frac
    kw = dict(color=color, linestyle="--", linewidth=0.85, alpha=0.72)
    ax.plot([cx, cx], [0, max(0, cy - gap_y)], **kw)
    ax.plot([cx, cx], [min(h - 1, cy + gap_y), h - 1], **kw)
    ax.plot([0, max(0, cx - gap_x)], [cy, cy], **kw)
    ax.plot([min(w - 1, cx + gap_x), w - 1], [cy, cy], **kw)


def _add_scale_bar(ax: plt.Axes, h: int, w: int, pixel_size_m: float) -> None:
    span_m = w * pixel_size_m
    bar_m = _pick_scale_bar_m(span_m)
    bar_px = bar_m / max(pixel_size_m, 1e-4)
    if bar_px > w * 0.65:
        bar_px = w * 0.30
        bar_m = bar_px * pixel_size_m

    x0 = w * 0.05
    y0 = h * 0.92
    # Dark pill backing for readability on any terrain
    pad_x = max(4.0, w * 0.025)
    pad_y = max(5.0, h * 0.045)
    rect = mpatches.FancyBboxPatch(
        (x0 - pad_x * 0.5, y0 - pad_y * 1.3),
        bar_px + pad_x,
        pad_y * 1.85,
        boxstyle="round,pad=0.3",
        facecolor=(0.05, 0.07, 0.11, 0.72),
        edgecolor="none",
        zorder=8,
    )
    ax.add_patch(rect)
    ax.plot([x0, x0 + bar_px], [y0, y0], color="#ffffff", linewidth=2.2, zorder=9)
    ax.plot([x0, x0], [y0 - h * 0.015, y0 + h * 0.015], color="#ffffff", linewidth=1.4, zorder=9)
    ax.plot([x0 + bar_px, x0 + bar_px], [y0 - h * 0.015, y0 + h * 0.015], color="#ffffff", linewidth=1.4, zorder=9)
    ax.text(
        x0 + bar_px / 2.0,
        y0 - h * 0.028,
        f"{int(round(bar_m))} m",
        color="#ffffff",
        fontsize=7.5,
        fontweight="bold",
        ha="center",
        va="bottom",
        zorder=10,
    )

    # Subtle North arrow in top-right
    nx, ny = w * 0.93, h * 0.14
    ax.annotate(
        "N",
        xy=(nx, ny - h * 0.07),
        xytext=(nx, ny + h * 0.02),
        ha="center",
        va="center",
        color="#ffffff",
        fontsize=7.2,
        fontweight="bold",
        arrowprops=dict(arrowstyle="-|>", color="#ffffff", lw=1.1, mutation_scale=8),
        bbox=dict(boxstyle="round,pad=0.18", fc=(0.05, 0.07, 0.11, 0.65), ec="none"),
        zorder=10,
    )


def _style_image_ax(ax: plt.Axes, title: str, subtitle: str = "") -> None:
    ax.set_facecolor(PANEL_BG)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor(BORDER_CLR)
        sp.set_linewidth(1.0)
    full_title = f"{title}" if not subtitle else f"{title}  [{subtitle}]"
    ax.set_title(full_title, color=TEXT_PRIMARY, fontsize=9.0, fontweight="bold", pad=5, loc="left")


def _extract_patch_pixel_sizes(patch: Dict[str, Any], candidate: Dict[str, Any]) -> Tuple[float, float]:
    """Return (primary_pixel_size_m, optical_pixel_size_m)."""
    meta = patch.get("meta", {}) if isinstance(patch.get("meta"), dict) else {}
    lidar_px = float(
        patch.get("pixel_size_m")
        or meta.get("pixel_size_m")
        or meta.get("lidar_pixel_size_m")
        or (0.5 if candidate.get("theater") in HALF_METER_THEATERS else 1.0)
    )
    opt_px = float(
        patch.get("optical_pixel_size_m")
        or meta.get("optical_pixel_size_m")
        or meta.get("esri_pixel_size_m")
        or (0.6 if candidate.get("theater") in ARID_THEATERS else 0.5)
    )
    # If optical array and primary array span the same geographic box, infer optical_pixel_size_m cleanly
    if "optical_pixel_size_m" not in patch and "optical_pixel_size_m" not in meta:
        dtm = patch.get("dtm")
        opt = patch.get("optical_rgb")
        if _is_valid_2d(dtm) and _is_valid_rgb(opt):
            span_m = dtm.shape[1] * lidar_px
            opt_px = span_m / max(opt.shape[1], 1)
        elif _is_valid_rgb(opt) and "pixel_size_m" in meta:
            opt_px = float(meta["pixel_size_m"])
    return lidar_px, opt_px


def _fmt_dist(val: Any) -> str:
    if val is None:
        return "None"
    try:
        f = float(val)
        if not math.isfinite(f):
            return "None"
        if f >= 1000.0:
            return f"{f/1000.0:.2f} km"
        return f"{f:.0f} m"
    except Exception:
        return str(val)


# ---------------------------------------------------------------------------
# 1. Individual 6-Panel Forensic Evidence Plate
# ---------------------------------------------------------------------------
def render_candidate_plate(
    candidate: Dict[str, Any],
    npz_path: str | Path,
    out_path: str | Path,
    dpi: int = 165,
) -> Path:
    """Render a crisp publication-grade 6-panel Forensic Evidence Plate."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    patch = load_patch_npz(npz_path)

    cid = candidate.get("candidate_id", "CHT-UNK-000")
    theater = candidate.get("theater", "UNKNOWN")
    country = candidate.get("country", "")
    region = candidate.get("region", "")
    lat = float(candidate.get("lat", 0.0))
    lon = float(candidate.get("lon", 0.0))
    morph = str(candidate.get("morphology", "unknown")).replace("_", " ").title()
    diam_m = float(candidate.get("diameter_or_length_m", 0.0) or 0.0)
    width_m = float(candidate.get("width_m", diam_m) or diam_m)
    relief_cm = float(candidate.get("relief_amplitude_cm", 0.0) or 0.0)
    canopy = bool(candidate.get("canopy_occluded", False))
    status = str(candidate.get("redteam_status", "PENDING")).upper()
    status_color, status_label = STATUS_STYLES.get(status, (ACCENT_CYAN, status))
    sources = candidate.get("data_sources", [])

    scores = candidate.get("scores", {}) or {}
    reg = candidate.get("registry_vetting", {}) or {}

    dtm = patch.get("dtm")
    slrm = patch.get("slrm")
    svf = patch.get("svf")
    openness = patch.get("openness_pos")
    vat = patch.get("vat")
    opt_rgb = patch.get("optical_rgb")
    s2_dndvi = patch.get("s2_delta_ndvi")
    s2_swir = patch.get("s2_swir")
    sar_vv = patch.get("sar_vv")
    sar_vh = patch.get("sar_vh")
    sar_ratio = patch.get("sar_ratio")

    has_lidar = _is_valid_2d(dtm) or _is_valid_2d(slrm)
    lidar_px, opt_px = _extract_patch_pixel_sizes(patch, candidate)

    if has_lidar and not _is_valid_2d(slrm) and _is_valid_2d(dtm):
        slrm = _fallback_slrm(dtm, lidar_px, radius_m=15.0)
    if has_lidar and not _is_valid_rgb(vat) and _is_valid_2d(dtm):
        vat = _fallback_vat_rgb(dtm, slrm, svf, lidar_px)

    fig = plt.figure(figsize=(17.2, 10.8), facecolor=BG_DARK)
    gs = gridspec.GridSpec(
        2, 3,
        figure=fig,
        left=0.030, right=0.975, top=0.875, bottom=0.062,
        wspace=0.23, hspace=0.20,
    )

    # ---- Header Banner ----
    fig.text(
        0.032, 0.962,
        f"CHTHONOS FORENSIC EVIDENCE PLATE  |  {cid}",
        color=TEXT_PRIMARY, fontsize=15.5, fontweight="bold", va="top",
    )
    sub_left = f"{theater}  •  {country} ({region})  •  WGS84 {lat:.6f}°, {lon:.6f}°  •  {morph} ({diam_m:.1f} m × {width_m:.1f} m)"
    if len(sub_left) > 108:
        short_reg = region[:28] + "…" if len(region) > 29 else region
        sub_left = f"{theater}  •  {country} ({short_reg})  •  {lat:.6f}°, {lon:.6f}°  •  {morph} ({diam_m:.0f}×{width_m:.0f}m)"
    fig.text(
        0.032, 0.927,
        sub_left,
        color=TEXT_MUTED, fontsize=9.6, va="top",
    )
    # Status pill in top-right
    fig.text(
        0.975, 0.955,
        f"  {status_label}  ",
        color="#0b0f17", fontsize=10.2, fontweight="bold", ha="right", va="top",
        bbox=dict(boxstyle="round,pad=0.38", fc=status_color, ec="none"),
    )
    canopy_txt = "SUB-CANOPY OCCLUDED" if canopy else ("ARID EXPOSED" if not has_lidar else "OPEN / PASTURE")
    fig.text(
        0.975, 0.916,
        f"Mode: {'Bare-Earth LiDAR + Multi-Modal' if has_lidar else 'High-Res Optical + SAR'}  |  {canopy_txt}",
        color=TEXT_MUTED, fontsize=8.8, ha="right", va="top",
    )

    # Horizontal divider line
    fig.add_artist(plt.Line2D([0.032, 0.975], [0.896, 0.896], color=BORDER_CLR, linewidth=1.2))

    # =========================================================================
    # PANEL 1: Primary Structural Discovery View (LiDAR VAT OR Enhanced Optical)
    # =========================================================================
    ax1 = fig.add_subplot(gs[0, 0])
    if has_lidar and _is_valid_rgb(vat):
        img1 = _normalize_rgb(vat)
        ax1.imshow(img1, interpolation="nearest")
        _add_open_crosshair(ax1, img1.shape[0], img1.shape[1], color=ACCENT_CYAN)
        _add_scale_bar(ax1, img1.shape[0], img1.shape[1], lidar_px)
        _lsrc = LIDAR_SOURCE_LABELS.get(theater, "Bare-Earth DTM")
        _style_image_ax(ax1, "1. Kokalj-Somrak VAT LiDAR", f"{_lsrc} {lidar_px:.2g} m/px")
    elif _is_valid_rgb(opt_rgb):
        img1 = _enhance_optical_rgb(opt_rgb)
        ax1.imshow(img1, interpolation="nearest")
        _add_open_crosshair(ax1, img1.shape[0], img1.shape[1], color=ACCENT_AMBER)
        _add_scale_bar(ax1, img1.shape[0], img1.shape[1], opt_px)
        _style_image_ax(ax1, "1. High-Res Optical (Contrast-Enhanced)", f"{opt_px:.2f} m/px")
    else:
        ax1.text(0.5, 0.5, "Primary raster unavailable", color=TEXT_MUTED, ha="center", va="center")
        _style_image_ax(ax1, "1. Primary Structural View")

    # =========================================================================
    # PANEL 2: SLRM cm-Scale Relief (LiDAR) OR 2x Structural Zoom (Arid)
    # =========================================================================
    ax2 = fig.add_subplot(gs[0, 1])
    if has_lidar and _is_valid_2d(slrm):
        slrm_cm = slrm * 100.0
        finite = slrm_cm[np.isfinite(slrm_cm)]
        vlim = max(20.0, float(np.percentile(np.abs(finite), 98))) if finite.size else 50.0
        vlim = min(vlim, 250.0)
        im2 = ax2.imshow(slrm_cm, cmap="RdBu_r", vmin=-vlim, vmax=vlim, interpolation="nearest")
        _add_open_crosshair(ax2, slrm_cm.shape[0], slrm_cm.shape[1], color="#111827")
        _add_scale_bar(ax2, slrm_cm.shape[0], slrm_cm.shape[1], lidar_px)
        cb2 = fig.colorbar(im2, ax=ax2, fraction=0.044, pad=0.02)
        cb2.set_label("Local Relief (cm)", color=TEXT_MUTED, fontsize=7.8)
        cb2.ax.tick_params(colors=TEXT_MUTED, labelsize=7.2)
        _style_image_ax(ax2, "2. Simple Local Relief Model (SLRM)", f"±{vlim:.0f} cm")
    elif _is_valid_rgb(opt_rgb):
        zoom2 = _crop_center(_enhance_optical_rgb(opt_rgb), zoom_factor=2.2)
        ax2.imshow(zoom2, interpolation="nearest")
        _add_open_crosshair(ax2, zoom2.shape[0], zoom2.shape[1], color=ACCENT_CYAN, gap_frac=0.25)
        _add_scale_bar(ax2, zoom2.shape[0], zoom2.shape[1], opt_px)
        _style_image_ax(ax2, "2. 2.2× Structural Close-Up", f"{opt_px:.2f} m/px")
    else:
        ax2.text(0.5, 0.5, "SLRM / Zoom unavailable", color=TEXT_MUTED, ha="center", va="center")
        _style_image_ax(ax2, "2. Local Relief / Structural Zoom")

    # =========================================================================
    # PANEL 3: SVF / Openness (LiDAR) OR Sentinel-1 C-Band SAR (Arid)
    # =========================================================================
    ax3 = fig.add_subplot(gs[0, 2])
    if has_lidar and (_is_valid_2d(svf) or _is_valid_2d(openness)):
        arr3 = svf if _is_valid_2d(svf) else openness
        lbl3 = "3. Sky-View Factor (SVF)" if _is_valid_2d(svf) else "3. Positive Openness"
        finite3 = arr3[np.isfinite(arr3)]
        lo3, hi3 = np.percentile(finite3, [2, 98]) if finite3.size else (0.0, 1.0)
        im3 = ax3.imshow(arr3, cmap="bone", vmin=lo3, vmax=hi3, interpolation="nearest")
        _add_open_crosshair(ax3, arr3.shape[0], arr3.shape[1], color=ACCENT_AMBER)
        _add_scale_bar(ax3, arr3.shape[0], arr3.shape[1], lidar_px)
        cb3 = fig.colorbar(im3, ax=ax3, fraction=0.044, pad=0.02)
        cb3.ax.tick_params(colors=TEXT_MUTED, labelsize=7.2)
        _style_image_ax(ax3, lbl3, "Isotropic Micro-Relief")
    elif _is_valid_2d(sar_vv):
        finite3 = sar_vv[np.isfinite(sar_vv)]
        lo3, hi3 = np.percentile(finite3, [3, 97]) if finite3.size else (-20.0, 0.0)
        im3 = ax3.imshow(sar_vv, cmap="magma", vmin=lo3, vmax=hi3, interpolation="nearest")
        _add_open_crosshair(ax3, sar_vv.shape[0], sar_vv.shape[1], color=ACCENT_CYAN)
        cb3 = fig.colorbar(im3, ax=ax3, fraction=0.044, pad=0.02)
        cb3.set_label("VV (dB)", color=TEXT_MUTED, fontsize=7.8)
        cb3.ax.tick_params(colors=TEXT_MUTED, labelsize=7.2)
        _style_image_ax(ax3, "3. Sentinel-1 C-Band SAR (VV)", "10 m RTC")
    elif has_lidar and _is_valid_2d(dtm):
        hs = _fallback_hillshade(dtm, lidar_px, 45.0, 25.0)
        ax3.imshow(hs, cmap="gray", interpolation="nearest")
        _add_open_crosshair(ax3, hs.shape[0], hs.shape[1], color=ACCENT_AMBER)
        _add_scale_bar(ax3, hs.shape[0], hs.shape[1], lidar_px)
        _style_image_ax(ax3, "3. Multi-Azimuth Hillshade", "Low-Sun 25°")
    elif _is_valid_rgb(opt_rgb):
        gray = _normalize_rgb(opt_rgb).mean(axis=2)
        gy, gx = np.gradient(ndimage.gaussian_filter(gray, sigma=1.0))
        grad = np.hypot(gx, gy)
        hi = np.percentile(grad, 98)
        ax3.imshow(np.clip(grad / max(hi, 1e-4), 0, 1), cmap="inferno", interpolation="nearest")
        _add_open_crosshair(ax3, grad.shape[0], grad.shape[1], color=ACCENT_CYAN)
        _add_scale_bar(ax3, grad.shape[0], grad.shape[1], opt_px)
        _style_image_ax(ax3, "3. Structural Edge Gradient", "Optical Wall Map")
    else:
        ax3.text(0.5, 0.5, "SVF / SAR unavailable", color=TEXT_MUTED, ha="center", va="center")
        _style_image_ax(ax3, "3. SVF / SAR Backscatter")

    # =========================================================================
    # PANEL 4: Current High-Res Optical Satellite (Red-Team Truth Panel!)
    # =========================================================================
    ax4 = fig.add_subplot(gs[1, 0])
    if _is_valid_rgb(opt_rgb):
        raw_opt = _normalize_rgb(opt_rgb)
        ax4.imshow(raw_opt, interpolation="nearest")
        _add_open_crosshair(ax4, raw_opt.shape[0], raw_opt.shape[1], color=ACCENT_ROSE)
        _add_scale_bar(ax4, raw_opt.shape[0], raw_opt.shape[1], opt_px)
        opt_src = "SWISSIMAGE 0.1m" if "SWISSIMAGE" in " ".join(sources) else "Esri World Imagery"
        _style_image_ax(ax4, "4. Current High-Res Optical", f"{opt_src} — Red-Team Check")
    else:
        ax4.text(0.5, 0.5, "High-Res Optical unavailable", color=TEXT_MUTED, ha="center", va="center")
        _style_image_ax(ax4, "4. Current High-Res Optical")

    # =========================================================================
    # PANEL 5: Multi-Season Sentinel-2 ΔNDVI / Soilmark OR 2x LiDAR Close-Up
    # =========================================================================
    ax5 = fig.add_subplot(gs[1, 1])
    if _is_valid_2d(s2_dndvi):
        finite5 = s2_dndvi[np.isfinite(s2_dndvi)]
        lim5 = max(0.08, float(np.percentile(np.abs(finite5), 97))) if finite5.size else 0.25
        im5 = ax5.imshow(s2_dndvi, cmap="BrBG", vmin=-lim5, vmax=lim5, interpolation="nearest")
        _add_open_crosshair(ax5, s2_dndvi.shape[0], s2_dndvi.shape[1], color="#111827")
        cb5 = fig.colorbar(im5, ax=ax5, fraction=0.044, pad=0.02)
        cb5.set_label("ΔNDVI (Dry - Wet)", color=TEXT_MUTED, fontsize=7.8)
        cb5.ax.tick_params(colors=TEXT_MUTED, labelsize=7.2)
        _style_image_ax(ax5, "5. Sentinel-2 Drought Cropmark", "Multi-Season ΔNDVI")
    elif _is_valid_2d(s2_swir):
        finite5 = s2_swir[np.isfinite(s2_swir)]
        lo5, hi5 = np.percentile(finite5, [3, 97]) if finite5.size else (0, 1)
        im5 = ax5.imshow(s2_swir, cmap="cividis", vmin=lo5, vmax=hi5, interpolation="nearest")
        _add_open_crosshair(ax5, s2_swir.shape[0], s2_swir.shape[1], color=ACCENT_CYAN)
        cb5 = fig.colorbar(im5, ax=ax5, fraction=0.044, pad=0.02)
        cb5.ax.tick_params(colors=TEXT_MUTED, labelsize=7.2)
        _style_image_ax(ax5, "5. Sentinel-2 SWIR Soilmark", "Mineral/Moisture Contrast")
    elif not has_lidar and _is_valid_2d(sar_ratio):
        finite5 = sar_ratio[np.isfinite(sar_ratio)]
        lo5, hi5 = np.percentile(finite5, [3, 97]) if finite5.size else (-10, 10)
        im5 = ax5.imshow(sar_ratio, cmap="viridis", vmin=lo5, vmax=hi5, interpolation="nearest")
        _add_open_crosshair(ax5, sar_ratio.shape[0], sar_ratio.shape[1], color=ACCENT_AMBER)
        cb5 = fig.colorbar(im5, ax=ax5, fraction=0.044, pad=0.02)
        cb5.set_label("VV/VH (dB)", color=TEXT_MUTED, fontsize=7.8)
        cb5.ax.tick_params(colors=TEXT_MUTED, labelsize=7.2)
        _style_image_ax(ax5, "5. Sentinel-1 SAR Pol-Ratio", "VV/VH Surface Roughness")
    elif has_lidar and _is_valid_2d(slrm):
        zoom5 = _crop_center(slrm * 100.0, zoom_factor=2.2)
        finite5 = zoom5[np.isfinite(zoom5)]
        vlim5 = max(20.0, float(np.percentile(np.abs(finite5), 98))) if finite5.size else 50.0
        im5 = ax5.imshow(zoom5, cmap="RdBu_r", vmin=-vlim5, vmax=vlim5, interpolation="nearest")
        _add_open_crosshair(ax5, zoom5.shape[0], zoom5.shape[1], color="#111827", gap_frac=0.25)
        _add_scale_bar(ax5, zoom5.shape[0], zoom5.shape[1], lidar_px)
        cb5 = fig.colorbar(im5, ax=ax5, fraction=0.044, pad=0.02)
        cb5.set_label("cm", color=TEXT_MUTED, fontsize=7.8)
        cb5.ax.tick_params(colors=TEXT_MUTED, labelsize=7.2)
        _style_image_ax(ax5, "5. 2.2× LiDAR Relief Close-Up", "SLRM Detail")
    elif _is_valid_2d(sar_vh):
        finite5 = sar_vh[np.isfinite(sar_vh)]
        lo5, hi5 = np.percentile(finite5, [3, 97]) if finite5.size else (-25, -5)
        im5 = ax5.imshow(sar_vh, cmap="plasma", vmin=lo5, vmax=hi5, interpolation="nearest")
        _add_open_crosshair(ax5, sar_vh.shape[0], sar_vh.shape[1], color=ACCENT_CYAN)
        cb5 = fig.colorbar(im5, ax=ax5, fraction=0.044, pad=0.02)
        cb5.set_label("VH (dB)", color=TEXT_MUTED, fontsize=7.8)
        cb5.ax.tick_params(colors=TEXT_MUTED, labelsize=7.2)
        _style_image_ax(ax5, "5. Sentinel-1 SAR Cross-Pol (VH)", "10 m RTC")
    elif not has_lidar and _is_valid_rgb(opt_rgb):
        gray5 = _normalize_rgb(opt_rgb).mean(axis=2)
        hp5 = gray5 - ndimage.gaussian_filter(gray5, sigma=3.5)
        gy5, gx5 = np.gradient(ndimage.gaussian_filter(gray5, sigma=0.9))
        edge5 = np.hypot(gx5, gy5)
        hi5 = max(float(np.percentile(edge5, 98.5)), 1e-4)
        im5 = ax5.imshow(np.clip(edge5 / hi5, 0.0, 1.0), cmap="inferno", interpolation="nearest")
        _add_open_crosshair(ax5, edge5.shape[0], edge5.shape[1], color=ACCENT_CYAN)
        _add_scale_bar(ax5, edge5.shape[0], edge5.shape[1], opt_px)
        _style_image_ax(ax5, "5. Optical Wall-Edge Gradient", "High-Pass Masonry Map")
    else:
        ax5.text(0.5, 0.5, "S2 / SAR secondary layer unavailable", color=TEXT_MUTED, ha="center", va="center")
        _style_image_ax(ax5, "5. Multi-Temporal / Secondary Layer")

    # =========================================================================
    # PANEL 6: Cross-Section Profiles (Upper) + Forensic Telemetry Card (Lower)
    # =========================================================================
    gs6 = gridspec.GridSpecFromSubplotSpec(2, 1, subplot_spec=gs[1, 2], height_ratios=[1.12, 1.0], hspace=0.28)
    ax6_prof = fig.add_subplot(gs6[0, 0])
    ax6_card = fig.add_subplot(gs6[1, 0])

    ax6_prof.set_facecolor(PANEL_BG)
    for sp in ax6_prof.spines.values():
        sp.set_edgecolor(BORDER_CLR)

    if has_lidar and _is_valid_2d(slrm):
        h, w = slrm.shape
        cy, cx = h // 2, w // 2
        # Average 3-pixel swath for cleaner archaeological profile
        ew = np.nanmean(slrm[max(0, cy - 1) : min(h, cy + 2), :], axis=0) * 100.0
        ns = np.nanmean(slrm[:, max(0, cx - 1) : min(w, cx + 2)], axis=1) * 100.0
        x_ew = (np.arange(w) - cx) * lidar_px
        x_ns = (np.arange(h) - cy) * lidar_px
        ax6_prof.axhline(0.0, color=BORDER_CLR, linestyle=":", linewidth=0.9)
        ax6_prof.axvline(0.0, color=BORDER_CLR, linestyle=":", linewidth=0.9)
        ax6_prof.plot(x_ew, ew, color=ACCENT_CYAN, linewidth=1.5, label="E–W Relief (cm)")
        ax6_prof.plot(x_ns, ns, color=ACCENT_AMBER, linewidth=1.35, alpha=0.9, label="N–S Relief (cm)")
        # Noise band
        bg_std = float(np.nanstd(slrm * 100.0))
        ax6_prof.axhspan(-bg_std, bg_std, color=TEXT_MUTED, alpha=0.10)
        ax6_prof.set_ylabel("SLRM (cm)", color=TEXT_MUTED, fontsize=8.0)
        ax6_prof.set_xlabel("Distance from Center (m)", color=TEXT_MUTED, fontsize=7.6)
        ax6_prof.set_title("6. Quantitative Elevation Cross-Sections & Telemetry", color=TEXT_PRIMARY, fontsize=8.8, fontweight="bold", loc="left", pad=4)
    elif _is_valid_rgb(opt_rgb):
        gray = _normalize_rgb(opt_rgb).mean(axis=2)
        h, w = gray.shape
        cy, cx = h // 2, w // 2
        ew = np.nanmean(gray[max(0, cy - 1) : min(h, cy + 2), :], axis=0)
        ns = np.nanmean(gray[:, max(0, cx - 1) : min(w, cx + 2)], axis=1)
        ew_z = (ew - np.nanmedian(ew)) / max(np.nanstd(ew), 1e-4)
        ns_z = (ns - np.nanmedian(ns)) / max(np.nanstd(ns), 1e-4)
        x_ew = (np.arange(w) - cx) * opt_px
        x_ns = (np.arange(h) - cy) * opt_px
        ax6_prof.axhline(0.0, color=BORDER_CLR, linestyle=":", linewidth=0.9)
        ax6_prof.axvline(0.0, color=BORDER_CLR, linestyle=":", linewidth=0.9)
        ax6_prof.plot(x_ew, ew_z, color=ACCENT_CYAN, linewidth=1.4, label="E–W Reflectance (z)")
        ax6_prof.plot(x_ns, ns_z, color=ACCENT_AMBER, linewidth=1.3, alpha=0.9, label="N–S Reflectance (z)")
        ax6_prof.set_ylabel("Norm. Luminance (σ)", color=TEXT_MUTED, fontsize=7.8)
        ax6_prof.set_xlabel("Distance from Center (m)", color=TEXT_MUTED, fontsize=7.6)
        ax6_prof.set_title("6. Optical Structural Profiles & Telemetry", color=TEXT_PRIMARY, fontsize=8.8, fontweight="bold", loc="left", pad=4)
    else:
        ax6_prof.text(0.5, 0.5, "Profile data unavailable", color=TEXT_MUTED, ha="center", va="center")
        ax6_prof.set_title("6. Profiles & Telemetry", color=TEXT_PRIMARY, fontsize=8.8, fontweight="bold", loc="left", pad=4)

    ax6_prof.tick_params(colors=TEXT_MUTED, labelsize=7.2)
    ax6_prof.legend(loc="upper right", fontsize=6.8, frameon=True, facecolor=BG_DARK, edgecolor=BORDER_CLR, labelcolor=TEXT_PRIMARY)

    # ---- Telemetry Card ----
    ax6_card.set_facecolor("#0f172a")
    ax6_card.set_xticks([])
    ax6_card.set_yticks([])
    for sp in ax6_card.spines.values():
        sp.set_edgecolor(status_color)
        sp.set_linewidth(1.1)

    fa = float(scores.get("family_a_lidar_bf", 0.0) or 0.0)
    fb = float(scores.get("family_b_cropmark_bf", 0.0) or 0.0)
    fc = float(scores.get("family_c_sar_optical_bf", 0.0) or 0.0)
    fd = float(scores.get("family_d_context_bf", 0.0) or 0.0)
    cal_bf = float(scores.get("calibrated_log_bf", scores.get("raw_log_bf", 0.0)) or 0.0)
    post_p = float(scores.get("posterior_prob", 0.0) or 0.0)
    snr = float(scores.get("snr_sigma", 0.0) or 0.0)
    sym = float(scores.get("radial_or_ortho_score", 0.0) or 0.0)

    reg_items = registry_distance_items(reg)
    if not reg_items:
        reg_items = [("NHLE", None), ("NRHP", None), ("Wiki", None), ("OSM", None)]
    reg_str = " | ".join(f"{lbl}={_fmt_dist(v)}" for lbl, v in reg_items[:6])
    mod_kill = "YES" if reg.get("osm_modern_kill") else "NO"
    nov = reg.get("novelty_status", "UNCHARTED")

    lines = [
        f"COORDS   : {lat:.6f}, {lon:.6f}   |   DIM: {diam_m:.1f}m × {width_m:.1f}m",
        f"RELIEF   : {relief_cm:.1f} cm   |   SNR: {snr:.2f}σ   |   SYM/ORTHO: {sym:.2f}",
        f"LOG-BF   : A={fa:.2f}  B={fb:.2f}  C={fc:.2f}  D={fd:.2f}  => Cal={cal_bf:.2f}",
        f"POSTERIOR: P = {post_p:.3f} (Platt)   |   NOVELTY: {nov}",
        f"REGISTRY : {reg_str}",
        f"RED-TEAM : OSM-Modern={mod_kill}  |  STATUS={status_label}",
    ]
    reason = str(candidate.get("redteam_reason", "") or "").strip()
    if reason:
        wrapped = textwrap.wrap(reason, width=47)
        if len(wrapped) > 3:
            wrapped = wrapped[:3]
            if len(wrapped[2]) > 44:
                wrapped[2] = wrapped[2][:44].rstrip(" ,.;:-") + "..."
            else:
                wrapped[2] = wrapped[2].rstrip(" ,.;:-") + "..."
        for idx, wline in enumerate(wrapped):
            prefix = "NOTE     : " if idx == 0 else "           "
            lines.append(f"{prefix}{wline}")

    ax6_card.text(
        0.025, 0.94,
        "\n".join(lines),
        color=TEXT_PRIMARY,
        fontsize=6.85,
        family="monospace",
        va="top",
        ha="left",
        linespacing=1.34,
        transform=ax6_card.transAxes,
    )

    # ---- Footer ----
    src_str = ", ".join(sources) if sources else "Open Remote Sensing Archives"
    fig.text(
        0.032, 0.022,
        f"Sources: {src_str}  |  {PIPELINE_VERSION} Multi-Modal Archaeological Forensics  —  Candidate Uncharted Structure Pending Field Ground-Truthing & Local HER Check",
        color=TEXT_MUTED, fontsize=7.8, va="bottom",
    )

    fig.savefig(out_path, dpi=dpi, facecolor=BG_DARK, bbox_inches=None)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 2. Composite Theater Master Plate (Side-by-Side Top Survivors)
# ---------------------------------------------------------------------------
def render_theater_master_plate(
    theater_name: str,
    candidates: List[Dict[str, Any]],
    out_path: str | Path,
    base_dir: Optional[Path] = None,
    max_items: int = 4,
    dpi: int = 160,
) -> Optional[Path]:
    """Render a side-by-side Theater Composite Master Plate of top survivors."""
    if not candidates:
        return None
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    selected = candidates[:max_items]
    n = len(selected)

    fig_h = max(4.6, 3.35 * n + 1.45)
    fig = plt.figure(figsize=(15.5, fig_h), facecolor=BG_DARK)
    gs = gridspec.GridSpec(
        n, 3,
        figure=fig,
        left=0.03, right=0.97, top=1.0 - (0.95 / fig_h), bottom=0.45 / fig_h,
        wspace=0.08, hspace=0.28,
    )

    fig.text(
        0.03, 1.0 - (0.18 / fig_h),
        f"CHTHONOS v3.5 THEATER MASTER PLATE  |  {theater_label(theater_name)}  ({len(candidates)} IRONCLAD {'SURVIVOR' if len(candidates) == 1 else 'SURVIVORS'}"
        + (f", TOP {n} SHOWN)" if len(candidates) > n else ")"),
        color=TEXT_PRIMARY, fontsize=14.0, fontweight="bold", va="top",
    )
    fig.text(
        0.03, 1.0 - (0.52 / fig_h),
        "Left: Primary Structure (LiDAR VAT / Enhanced Optical)   •   Center: Local Relief SLRM / 2.2× Zoom   •   Right: Current High-Res Optical Truth",
        color=TEXT_MUTED, fontsize=9.2, va="top",
    )

    for row, cand in enumerate(selected):
        npz_rel = cand.get("tile_npz_path", "")
        npz_p = Path(npz_rel)
        if not npz_p.is_absolute() and base_dir is not None:
            npz_p = base_dir / npz_p
        patch = load_patch_npz(npz_p)

        dtm = patch.get("dtm")
        slrm = patch.get("slrm")
        svf = patch.get("svf")
        vat = patch.get("vat")
        opt_rgb = patch.get("optical_rgb")
        has_lidar = _is_valid_2d(dtm) or _is_valid_2d(slrm)
        lidar_px, opt_px = _extract_patch_pixel_sizes(patch, cand)

        if has_lidar and not _is_valid_2d(slrm) and _is_valid_2d(dtm):
            slrm = _fallback_slrm(dtm, lidar_px)
        if has_lidar and not _is_valid_rgb(vat) and _is_valid_2d(dtm):
            vat = _fallback_vat_rgb(dtm, slrm, svf, lidar_px)

        cid = cand.get("candidate_id", "")
        lat = float(cand.get("lat", 0.0))
        lon = float(cand.get("lon", 0.0))
        morph = str(cand.get("morphology", "")).replace("_", " ").title()
        diam = float(cand.get("diameter_or_length_m", 0.0) or 0.0)
        relief = float(cand.get("relief_amplitude_cm", 0.0) or 0.0)
        scores = cand.get("scores", {}) or {}
        bf = float(scores.get("calibrated_log_bf", scores.get("raw_log_bf", 0.0)) or 0.0)
        prob = float(scores.get("posterior_prob", 0.0) or 0.0)

        # Col 0: VAT or Enhanced Optical
        ax0 = fig.add_subplot(gs[row, 0])
        if has_lidar and _is_valid_rgb(vat):
            img0 = _normalize_rgb(vat)
            ax0.imshow(img0, interpolation="nearest")
            _add_open_crosshair(ax0, img0.shape[0], img0.shape[1], color=ACCENT_CYAN)
            _add_scale_bar(ax0, img0.shape[0], img0.shape[1], lidar_px)
            lbl0 = f"{cid} — VAT LiDAR"
        elif _is_valid_rgb(opt_rgb):
            img0 = _enhance_optical_rgb(opt_rgb)
            ax0.imshow(img0, interpolation="nearest")
            _add_open_crosshair(ax0, img0.shape[0], img0.shape[1], color=ACCENT_AMBER)
            _add_scale_bar(ax0, img0.shape[0], img0.shape[1], opt_px)
            lbl0 = f"{cid} — Enhanced Optical"
        else:
            lbl0 = f"{cid} — Primary"
        _style_image_ax(ax0, lbl0, f"{morph}")

        # Col 1: SLRM or 2.2x Zoom
        ax1 = fig.add_subplot(gs[row, 1])
        if has_lidar and _is_valid_2d(slrm):
            slrm_cm = slrm * 100.0
            finite = slrm_cm[np.isfinite(slrm_cm)]
            vlim = min(250.0, max(20.0, float(np.percentile(np.abs(finite), 98)))) if finite.size else 50.0
            ax1.imshow(slrm_cm, cmap="RdBu_r", vmin=-vlim, vmax=vlim, interpolation="nearest")
            _add_open_crosshair(ax1, slrm_cm.shape[0], slrm_cm.shape[1], color="#111827")
            _style_image_ax(ax1, f"SLRM Relief (±{vlim:.0f} cm)", f"Ø {diam:.0f}m | Δz {relief:.0f}cm")
        elif _is_valid_rgb(opt_rgb):
            z1 = _crop_center(_enhance_optical_rgb(opt_rgb), zoom_factor=2.2)
            ax1.imshow(z1, interpolation="nearest")
            _add_open_crosshair(ax1, z1.shape[0], z1.shape[1], color=ACCENT_CYAN, gap_frac=0.25)
            _add_scale_bar(ax1, z1.shape[0], z1.shape[1], opt_px)
            _style_image_ax(ax1, "2.2× Structural Close-Up", f"Ø {diam:.0f}m")
        else:
            _style_image_ax(ax1, "Relief / Close-Up")

        # Col 2: Optical Truth
        ax2 = fig.add_subplot(gs[row, 2])
        if _is_valid_rgb(opt_rgb):
            raw_opt = _normalize_rgb(opt_rgb)
            ax2.imshow(raw_opt, interpolation="nearest")
            _add_open_crosshair(ax2, raw_opt.shape[0], raw_opt.shape[1], color=ACCENT_EMERALD)
            _add_scale_bar(ax2, raw_opt.shape[0], raw_opt.shape[1], opt_px)
        _style_image_ax(ax2, f"{lat:.5f}°, {lon:.5f}°", f"BF={bf:.1f} | P={prob:.2f}")

    fig.text(
        0.03, 0.08 / fig_h,
        f"{PIPELINE_VERSION}  •  All survivors passed Frozen Multi-Modal Gates, Multi-Registry Novelty Exclusion, and 100% Human-Grade Visual Red-Team Inspection.",
        color=TEXT_MUTED, fontsize=8.0, va="bottom",
    )
    fig.savefig(out_path, dpi=dpi, facecolor=BG_DARK)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 3. Global Multi-Theater Showcase Plate
# ---------------------------------------------------------------------------
def render_global_master_plate(
    top_by_theater: List[Dict[str, Any]],
    out_path: str | Path,
    base_dir: Optional[Path] = None,
    dpi: int = 160,
) -> Optional[Path]:
    """Render a multi-row Global Showcase Plate (one flagship per theater, up to 12)."""
    if not top_by_theater:
        return None
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    items = top_by_theater[:12]
    ncols = 3 if len(items) <= 9 else 4
    nrows = math.ceil(len(items) / ncols)

    fig_w = 17.0 if ncols == 3 else 21.0
    fig_h = 5.4 * nrows + 1.4
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor=BG_DARK)
    gs = gridspec.GridSpec(
        nrows, ncols,
        figure=fig,
        left=0.022, right=0.978, top=1.0 - 1.25 / fig_h, bottom=0.25 / fig_h,
        wspace=0.14, hspace=0.30,
    )

    lidar_c = sorted({str(c.get("country", "")) for c in items if c.get("theater") not in ARID_THEATERS} - {""})
    arid_c = sorted({str(c.get("country", "")) for c in items if c.get("theater") in ARID_THEATERS} - {""})
    n_th = len({c.get("theater") for c in items})
    sub = f"Flagship Visually Verified Ironclad Uncharted Candidates from {n_th} Theaters — Bare-Earth LiDAR ({', '.join(lidar_c) or '—'})"
    if arid_c:
        sub += f" & Arid Optical/SAR ({', '.join(arid_c)})"

    fig.text(
        0.022, 1.0 - 0.30 / fig_h,
        "CHTHONOS v3.5 \"OPERATION FOUR NEW NATIONS\" — GLOBAL MULTI-THEATER ARCHAEOLOGICAL DISCOVERY SHOWCASE",
        color=TEXT_PRIMARY, fontsize=15.0, fontweight="bold", va="top",
    )
    fig.text(
        0.022, 1.0 - 0.72 / fig_h,
        sub,
        color=TEXT_MUTED, fontsize=9.6, va="top",
    )

    for idx, cand in enumerate(items):
        r, c = divmod(idx, ncols)
        ax = fig.add_subplot(gs[r, c])
        npz_p = Path(cand.get("tile_npz_path", ""))
        if not npz_p.is_absolute() and base_dir is not None:
            npz_p = base_dir / npz_p
        patch = load_patch_npz(npz_p)
        dtm, slrm, svf, vat, opt_rgb = (
            patch.get("dtm"), patch.get("slrm"), patch.get("svf"), patch.get("vat"), patch.get("optical_rgb")
        )
        has_lidar = _is_valid_2d(dtm) or _is_valid_2d(slrm)
        lidar_px, opt_px = _extract_patch_pixel_sizes(patch, cand)

        if has_lidar:
            if not _is_valid_2d(slrm) and _is_valid_2d(dtm):
                slrm = _fallback_slrm(dtm, lidar_px)
            if not _is_valid_rgb(vat) and _is_valid_2d(dtm):
                vat = _fallback_vat_rgb(dtm, slrm, svf, lidar_px)
            if _is_valid_rgb(vat):
                img = _normalize_rgb(vat)
                ax.imshow(img, interpolation="nearest")
                _add_open_crosshair(ax, img.shape[0], img.shape[1], color=ACCENT_CYAN)
                _add_scale_bar(ax, img.shape[0], img.shape[1], lidar_px)
        elif _is_valid_rgb(opt_rgb):
            img = _enhance_optical_rgb(opt_rgb)
            ax.imshow(img, interpolation="nearest")
            _add_open_crosshair(ax, img.shape[0], img.shape[1], color=ACCENT_AMBER)
            _add_scale_bar(ax, img.shape[0], img.shape[1], opt_px)

        cid = cand.get("candidate_id", "")
        country = cand.get("country", "")
        morph = str(cand.get("morphology", "")).replace("_", " ").title()
        lat = float(cand.get("lat", 0.0))
        lon = float(cand.get("lon", 0.0))
        scores = cand.get("scores", {}) or {}
        p = float(scores.get("posterior_prob", 0.0) or 0.0)
        ax.set_facecolor(PANEL_BG)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor(BORDER_CLR)
            sp.set_linewidth(1.0)
        ax.set_title(
            f"{cid} ({country}) — {morph}\n{theater_label(cand.get('theater', ''))}  |  {lat:.4f}°, {lon:.4f}°  |  P = {p:.3f}",
            color=TEXT_PRIMARY, fontsize=8.8, fontweight="bold", pad=6, loc="left",
        )

    fig.savefig(out_path, dpi=dpi, facecolor=BG_DARK)
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# 4. High-Density Visual Audit Contact Sheet (4-panel rows x up to 4 candidates)
# ---------------------------------------------------------------------------
def render_audit_contact_sheet(
    candidates: List[Dict[str, Any]],
    out_path: str | Path,
    base_dir: Optional[Path] = None,
    title: str = "CHTHONOS v3.5 VISUAL RED-TEAM CONTACT SHEET",
    dpi: int = 140,
) -> Optional[Path]:
    """Render a crisp 4-column visual triage contact sheet (VAT/Opt | SLRM/Zoom | SVF/SAR | Optical Truth)."""
    if not candidates:
        return None
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n = len(candidates)
    fig_h = max(3.6, 3.05 * n + 0.85)
    fig = plt.figure(figsize=(16.8, fig_h), facecolor=BG_DARK)
    gs = gridspec.GridSpec(
        n, 4,
        figure=fig,
        left=0.015, right=0.985, top=1.0 - (0.55 / fig_h), bottom=0.12 / fig_h,
        wspace=0.06, hspace=0.26,
    )
    fig.text(0.015, 1.0 - (0.12 / fig_h), title, color=TEXT_PRIMARY, fontsize=12.5, fontweight="bold", va="top")

    for row, cand in enumerate(candidates):
        npz_p = Path(cand.get("tile_npz_path", ""))
        if not npz_p.is_absolute() and base_dir is not None:
            npz_p = base_dir / npz_p
        patch = load_patch_npz(npz_p)
        dtm, slrm, svf, vat, opt_rgb, sar_vv = (
            patch.get("dtm"), patch.get("slrm"), patch.get("svf"),
            patch.get("vat"), patch.get("optical_rgb"), patch.get("sar_vv"),
        )
        has_lidar = _is_valid_2d(dtm) or _is_valid_2d(slrm)
        lidar_px, opt_px = _extract_patch_pixel_sizes(patch, cand)
        if has_lidar and not _is_valid_2d(slrm) and _is_valid_2d(dtm):
            slrm = _fallback_slrm(dtm, lidar_px)
        if has_lidar and not _is_valid_rgb(vat) and _is_valid_2d(dtm):
            vat = _fallback_vat_rgb(dtm, slrm, svf, lidar_px)

        cid = cand.get("candidate_id", "")
        morph = str(cand.get("morphology", "")).replace("_", " ")
        diam = float(cand.get("diameter_or_length_m", 0) or 0)
        rel = float(cand.get("relief_amplitude_cm", 0) or 0)
        sc = cand.get("scores", {}) or {}
        bf = float(sc.get("calibrated_log_bf", sc.get("raw_log_bf", 0)) or 0)
        sym = float(sc.get("radial_or_ortho_score", 0) or 0)
        lat, lon = float(cand.get("lat", 0)), float(cand.get("lon", 0))
        reg = cand.get("registry_vetting", {}) or {}
        mk = "OSM-KILL!" if reg.get("osm_modern_kill") else "clean"

        # Col 0: VAT / Enhanced Optical
        ax0 = fig.add_subplot(gs[row, 0])
        if has_lidar and _is_valid_rgb(vat):
            im0 = _normalize_rgb(vat)
            ax0.imshow(im0, interpolation="nearest")
            _add_open_crosshair(ax0, im0.shape[0], im0.shape[1], color=ACCENT_CYAN)
            _add_scale_bar(ax0, im0.shape[0], im0.shape[1], lidar_px)
        elif _is_valid_rgb(opt_rgb):
            im0 = _enhance_optical_rgb(opt_rgb)
            ax0.imshow(im0, interpolation="nearest")
            _add_open_crosshair(ax0, im0.shape[0], im0.shape[1], color=ACCENT_AMBER)
            _add_scale_bar(ax0, im0.shape[0], im0.shape[1], opt_px)
        _style_image_ax(ax0, f"{cid} | {morph}", f"D={diam:.0f}m dz={rel:.0f}cm")

        # Col 1: SLRM / 2.2x Zoom
        ax1 = fig.add_subplot(gs[row, 1])
        if has_lidar and _is_valid_2d(slrm):
            s_cm = slrm * 100.0
            fin = s_cm[np.isfinite(s_cm)]
            vlim = min(250.0, max(20.0, float(np.percentile(np.abs(fin), 98)))) if fin.size else 50.0
            ax1.imshow(s_cm, cmap="RdBu_r", vmin=-vlim, vmax=vlim, interpolation="nearest")
            _add_open_crosshair(ax1, s_cm.shape[0], s_cm.shape[1], color="#111827")
            _style_image_ax(ax1, f"SLRM ±{vlim:.0f}cm", f"BF={bf:.1f} sym={sym:.2f}")
        elif _is_valid_rgb(opt_rgb):
            z1 = _crop_center(_enhance_optical_rgb(opt_rgb), zoom_factor=2.2)
            ax1.imshow(z1, interpolation="nearest")
            _add_open_crosshair(ax1, z1.shape[0], z1.shape[1], color=ACCENT_CYAN, gap_frac=0.25)
            _add_scale_bar(ax1, z1.shape[0], z1.shape[1], opt_px)
            _style_image_ax(ax1, "2.2x Optical Zoom", f"BF={bf:.1f} sym={sym:.2f}")
        else:
            _style_image_ax(ax1, "SLRM/Zoom N/A")

        # Col 2: SVF / SAR / Hillshade
        ax2 = fig.add_subplot(gs[row, 2])
        if has_lidar and _is_valid_2d(svf):
            fin2 = svf[np.isfinite(svf)]
            lo2, hi2 = np.percentile(fin2, [2, 98]) if fin2.size else (0, 1)
            ax2.imshow(svf, cmap="bone", vmin=lo2, vmax=hi2, interpolation="nearest")
            _add_open_crosshair(ax2, svf.shape[0], svf.shape[1], color=ACCENT_AMBER)
            _style_image_ax(ax2, "SVF", f"{lat:.4f}, {lon:.4f}")
        elif _is_valid_2d(sar_vv):
            fin2 = sar_vv[np.isfinite(sar_vv)]
            lo2, hi2 = np.percentile(fin2, [3, 97]) if fin2.size else (-20, 0)
            ax2.imshow(sar_vv, cmap="magma", vmin=lo2, vmax=hi2, interpolation="nearest")
            _add_open_crosshair(ax2, sar_vv.shape[0], sar_vv.shape[1], color=ACCENT_CYAN)
            _style_image_ax(ax2, "S1 SAR VV", f"{lat:.4f}, {lon:.4f}")
        else:
            _style_image_ax(ax2, "SVF/SAR N/A", f"{lat:.4f}, {lon:.4f}")

        # Col 3: Raw Optical Truth
        ax3 = fig.add_subplot(gs[row, 3])
        if _is_valid_rgb(opt_rgb):
            raw = _normalize_rgb(opt_rgb)
            ax3.imshow(raw, interpolation="nearest")
            _add_open_crosshair(ax3, raw.shape[0], raw.shape[1], color=ACCENT_ROSE)
            _add_scale_bar(ax3, raw.shape[0], raw.shape[1], opt_px)
        _style_image_ax(ax3, f"Optical Truth ({mk})", str(cand.get("region", ""))[:24])

    fig.savefig(out_path, dpi=dpi, facecolor=BG_DARK)
    plt.close(fig)
    return out_path
