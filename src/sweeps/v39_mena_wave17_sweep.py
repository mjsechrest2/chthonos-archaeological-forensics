"""CHTHONOS v3.9 ("Operation Vistula & Levant") — MENA Wave 17 Jordan Harrat al-Sham Sweep.

Strictly owns:
  - src/sweeps/v39_mena_wave17_sweep.py
  - data/processed/v39_mena_wave17_*
  - data/processed/v39_mena_patches/CHT-MENA-14*.npz
  - data/processed/v39_mena_plates/CHT-MENA-14*.jpg
  - data/processed/v39_mena_triage_sheets/*

Does NOT touch docs/, master_catalog.json, ironclad_catalog.json, audit_log.json,
src/core/__init__.py, or src/vetting/plate_generator.py.

Mission:
  Sweep 32 fresh Jordan Harrat al-Sham z=18 (0.50 m/px) basalt tiles fanning out across
  Wadi Rajil, Wisad Pools, Azraq East, Jabal Qurma, and Wadi Qattafi.
"""

from __future__ import annotations

import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.bayesian_fusion import load_frozen_gates, score_candidate
from src.core.connectors import (
    _esri_placeholder_fraction,
    fetch_cop_dem,
    fetch_esri_imagery,
    fetch_sentinel1_sar,
)
from src.core.detectors import detect_arid_optical_structures
from src.core.morphometry import measure_optical_footprint
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters.global_sweep import (
    _clean_registry_block,
    _crop_centered_2d,
    _estimate_cop_dem_slope_deg,
    _estimate_green_crop_fraction,
    _is_esri_placeholder,
)
from src.theaters.v2_expansion_sweep import get_mena_wave4_zones, get_us_wave4_zones
from src.theaters.v21_deep_mena_us_sweep import (
    _veg_exg_metric,
    get_mena_jordan_pool,
    get_mena_saudi_pool,
    get_us_wave5_pool,
)
from src.theaters.v31_mena_sweep import (
    get_mena_wave9_jordan_pool,
    get_mena_wave9_saudi_pool,
)
from src.theaters.v32_wave10_sweep import (
    build_mena_jordan_pool as get_mena_wave10_jordan_pool,
    build_mena_saudi_pool as get_mena_wave10_saudi_pool,
)
from src.theaters.v33_wave11_sweep import (
    build_mena_jordan_pool as get_mena_wave11_jordan_pool,
    build_mena_saudi_pool as get_mena_wave11_saudi_pool,
    build_us_wave11_pool as get_us_wave11_pool,
)
from src.theaters.v34_mena_us_wave12_sweep import (
    build_mena_jordan_pool as get_mena_wave12_jordan_pool,
    build_mena_saudi_pool as get_mena_wave12_saudi_pool,
    build_us_wave12_pool as get_us_wave12_pool,
)
from src.theaters.v35_mena_wave13_sweep import (
    build_wave13_jordan_pool as get_mena_wave13_jordan_pool,
)
from src.theaters.v36_mena_wave14_sweep import (
    build_wave14_jordan_pool as get_mena_wave14_jordan_pool,
)
from src.theaters.v37_mena_wave15_sweep import (
    build_wave15_jordan_pool as get_mena_wave15_jordan_pool,
)
from src.theaters.v38_mena_wave16_sweep import (
    build_wave16_jordan_pool as get_mena_wave16_jordan_pool,
)
from src.vetting.plate_generator import (
    ACCENT_CYAN,
    BG_DARK,
    BORDER_CLR,
    PANEL_BG,
    TEXT_MUTED,
    TEXT_PRIMARY,
    _add_open_crosshair,
    _add_scale_bar,
    _crop_center,
    _enhance_optical_rgb,
    _extract_patch_pixel_sizes,
    _is_valid_rgb,
    load_patch_npz,
    render_candidate_plate,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "v39_mena_patches"
PLATES_DIR = DATA_DIR / "v39_mena_plates"
TRIAGE_DIR = DATA_DIR / "v39_mena_triage_sheets"
OUT_CANDS_JSON = DATA_DIR / "v39_mena_wave17_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v39_mena_wave17_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v39_mena_wave17_stats.json"

WAVE_TAG = "v3.9_mena_wave17"
TARGET_TILES = 32
CANDIDATE_CAP = 20
ID_START = 1401

IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_DISCOVERY_CLEARANCE_M = 100.0
MIN_CAND_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0


def _log(msg: str) -> None:
    print(msg, flush=True)


def _imagery_ok(img: Optional[np.ndarray], min_std: float = 5.0) -> bool:
    if img is None or img.size == 0:
        return False
    if float(_esri_placeholder_fraction(img)) > 0.0 or _is_esri_placeholder(img):
        return False
    if float(np.std(img.astype(np.float32))) < min_std:
        return False
    return True


# ---------------------------------------------------------------------------
# Prior Exclusion Index (>= 1,050 m tile center / >= 500 m candidate, v1.0-v3.8)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    """Collect (all_screened_pts, discovery_pts) from all prior v1.0-v3.8 files & pools."""
    all_pts: List[Tuple[float, float]] = []
    disc_pts: List[Tuple[float, float]] = []
    seen_all = set()
    seen_disc = set()

    def _add(target: List[Tuple[float, float]], seen: set, lat: float, lon: float) -> None:
        if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
            k = (round(lat, 5), round(lon, 5))
            if k not in seen:
                seen.add(k)
                target.append((lat, lon))

    def _walk(obj: Any, is_disc_file: bool = False) -> None:
        if isinstance(obj, list):
            for item in obj:
                _walk(item, is_disc_file)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    la, lo = float(obj["lat"]), float(obj["lon"])
                    _add(all_pts, seen_all, la, lo)
                    if is_disc_file or obj.get("redteam_status") in ("IRONCLAD_SURVIVOR", "SURVIVOR", "PASS"):
                        _add(disc_pts, seen_disc, la, lo)
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v, is_disc_file)

    for fp in sorted(DATA_DIR.rglob("*.json")):
        if fp.name.startswith("v39_mena") or "v39_mena_" in str(fp):
            continue
        is_disc = fp.name in ("master_catalog.json", "ironclad_catalog.json") or "verdicts" in fp.name
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")), is_disc_file=is_disc)
        except Exception:
            pass

    for z in (
        get_mena_wave4_zones()
        + get_us_wave4_zones()
        + get_mena_jordan_pool()
        + get_mena_saudi_pool()
        + get_us_wave5_pool()
        + get_mena_wave9_jordan_pool()
        + get_mena_wave9_saudi_pool()
        + get_mena_wave10_jordan_pool()
        + get_mena_wave10_saudi_pool()
        + get_mena_wave11_jordan_pool()
        + get_mena_wave11_saudi_pool()
        + get_us_wave11_pool()
        + get_mena_wave12_jordan_pool()
        + get_mena_wave12_saudi_pool()
        + get_us_wave12_pool()
        + get_mena_wave13_jordan_pool()
        + get_mena_wave14_jordan_pool()
        + get_mena_wave15_jordan_pool()
        + get_mena_wave16_jordan_pool()
    ):
        _add(all_pts, seen_all, float(z["lat"]), float(z["lon"]))

    return all_pts, disc_pts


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
    return str(out.relative_to(PROJECT_ROOT)).replace("\\", "/")


# ---------------------------------------------------------------------------
# Wave 17 Jordan Harrat al-Sham Basalt Pool
# Fanning out across Wadi Rajil, Wisad Pools, Azraq East, Jabal Qurma, Wadi Qattafi
# ---------------------------------------------------------------------------

def build_wave17_jordan_pool() -> List[Dict[str, Any]]:
    raw = [
        # PRIORITY 1: Wadi Rajil high-yield basalt corridor (fanning around W16 survivors 1302 & 1304)
        ("W17-JO-01", "Harrat al-Sham - Wadi Rajil Far-North Ridge West", 32.482, 37.392),
        ("W17-JO-02", "Harrat al-Sham - Wadi Rajil Upper-North Rim Mid", 32.442, 37.418),
        ("W17-JO-03", "Harrat al-Sham - Wadi Rajil Upper-North Shelf Center", 32.468, 37.448),
        ("W17-JO-04", "Harrat al-Sham - Wadi Rajil Northwest Outer Bench", 32.435, 37.272),
        ("W17-JO-05", "Harrat al-Sham - Wadi Rajil West Shelf North", 32.402, 37.262),
        ("W17-JO-06", "Harrat al-Sham - Wadi Rajil NW Terrace East", 32.418, 37.338),
        ("W17-JO-07", "Harrat al-Sham - Wadi Rajil Far-NW Basalt Plain", 32.482, 37.308),
        ("W17-JO-08", "Harrat al-Sham - Wadi Rajil Far-North Crest", 32.555, 37.415),
        ("W17-JO-09", "Harrat al-Sham - Wadi Rajil Far-North Rim East", 32.532, 37.508),
        ("W17-JO-10", "Harrat al-Sham - Wadi Rajil North-East High Shelf", 32.488, 37.542),
        ("W17-JO-11", "Harrat al-Sham - Wadi Rajil Central-West Shelf", 32.352, 37.322),
        ("W17-JO-12", "Harrat al-Sham - Wadi Rajil Central-East Terrace", 32.342, 37.492),
        ("W17-JO-13", "Harrat al-Sham - Wadi Rajil East Ridge Mid", 32.362, 37.588),
        ("W17-JO-14", "Harrat al-Sham - Wadi Rajil East Outer Plain", 32.368, 37.668),
        ("W17-JO-15", "Harrat al-Sham - Wadi Rajil South-East Shelf", 32.288, 37.515),
        ("W17-JO-16", "Harrat al-Sham - Wadi Rajil South-Central West", 32.292, 37.342),
        ("W17-JO-17", "Harrat al-Sham - Wadi Rajil Far-West Shelf", 32.338, 37.228),
        ("W17-JO-18", "Harrat al-Sham - Wadi Rajil Far-NW Outer Fringe", 32.448, 37.218),

        # PRIORITY 2: Wisad Pools SE & Outer Shelves (fanning around W16 survivors 1307 & 1318)
        ("W17-JO-19", "Harrat al-Sham - Wisad Pools SE Outer Bench North", 31.892, 37.762),
        ("W17-JO-20", "Harrat al-Sham - Wisad Pools SE Outer Bench East", 31.868, 37.785),
        ("W17-JO-21", "Harrat al-Sham - Wisad Pools SE Outer Bench South", 31.842, 37.738),
        ("W17-JO-22", "Harrat al-Sham - Wisad Pools East-Central Rim", 31.918, 37.798),
        ("W17-JO-23", "Harrat al-Sham - Wisad Pools Far-East Shelf North", 31.988, 37.828),
        ("W17-JO-24", "Harrat al-Sham - Wisad Pools Far-East Shelf South", 31.892, 37.848),
        ("W17-JO-25", "Harrat al-Sham - Wisad Pools South-East Terrace", 31.812, 37.712),
        ("W17-JO-26", "Harrat al-Sham - Wisad Pools Outer-North Shelf East", 32.142, 37.688),
        ("W17-JO-27", "Harrat al-Sham - Wisad Pools Outer-North Ridge Mid", 32.128, 37.642),
        ("W17-JO-28", "Harrat al-Sham - Wisad Pools Far-NE Basalt Plain", 32.155, 37.742),
        ("W17-JO-29", "Harrat al-Sham - Wisad Pools North-East Outer Rim", 32.092, 37.718),
        ("W17-JO-30", "Harrat al-Sham - Wisad Pools Far-South Rim East", 31.745, 37.658),
        ("W17-JO-31", "Harrat al-Sham - Wisad Pools South Outer Plain", 31.732, 37.542),
        ("W17-JO-32", "Harrat al-Sham - Wisad Pools East Basin Fringe", 32.012, 37.752),

        # PRIORITY 3: Azraq East basalt harraat fringe (fanning around W16 kite 1310)
        ("W17-JO-33", "Harrat al-Sham - Azraq East East-Rim North", 32.118, 37.105),
        ("W17-JO-34", "Harrat al-Sham - Azraq East East-Rim South", 32.068, 37.102),
        ("W17-JO-35", "Harrat al-Sham - Azraq East East-Rim Outer", 32.098, 37.138),
        ("W17-JO-36", "Harrat al-Sham - Azraq East Mid-North Terrace", 32.145, 37.078),
        ("W17-JO-37", "Harrat al-Sham - Azraq East Upper-North Ridge", 32.182, 37.018),
        ("W17-JO-38", "Harrat al-Sham - Azraq East Upper-East Plain", 32.172, 37.148),
        ("W17-JO-39", "Harrat al-Sham - Azraq East NE Transition Rim", 32.125, 37.212),
        ("W17-JO-40", "Harrat al-Sham - Azraq East Central-East Plain", 32.048, 37.168),
        ("W17-JO-41", "Harrat al-Sham - Azraq East South-Central Shelf", 31.995, 37.075),
        ("W17-JO-42", "Harrat al-Sham - Azraq East SE Terrace East", 31.942, 37.108),
        ("W17-JO-43", "Harrat al-Sham - Azraq East Far-NW Lava Rim", 32.152, 36.968),
        ("W17-JO-44", "Harrat al-Sham - Azraq East Far-NE Shelf", 32.222, 37.152),
        ("W17-JO-45", "Harrat al-Sham - Azraq East Outer-SE Plain", 31.902, 37.145),
        ("W17-JO-46", "Harrat al-Sham - Azraq East South-Rim Mid", 31.862, 37.038),

        # PRIORITY 4: Jabal Qurma outer basalt mesas & ridges
        ("W17-JO-47", "Harrat al-Sham - Jabal Qurma NE Outer Mesa", 31.878, 37.488),
        ("W17-JO-48", "Harrat al-Sham - Jabal Qurma East Ridge Outer", 31.828, 37.548),
        ("W17-JO-49", "Harrat al-Sham - Jabal Qurma SE Shelf Mid", 31.748, 37.458),
        ("W17-JO-50", "Harrat al-Sham - Jabal Qurma South Outer Terrace", 31.682, 37.392),
        ("W17-JO-51", "Harrat al-Sham - Jabal Qurma South-West Shelf", 31.652, 37.248),
        ("W17-JO-52", "Harrat al-Sham - Jabal Qurma West Mesa North", 31.762, 37.088),
        ("W17-JO-53", "Harrat al-Sham - Jabal Qurma West Ridge Mid", 31.712, 37.142),
        ("W17-JO-54", "Harrat al-Sham - Jabal Qurma NW Outer Bench", 31.838, 37.088),
        ("W17-JO-55", "Harrat al-Sham - Jabal Qurma SW Outer Rim", 31.688, 37.092),
        ("W17-JO-56", "Harrat al-Sham - Jabal Qurma Far-SE Rim", 31.638, 37.442),

        # PRIORITY 5: Wadi Qattafi outer basalt rims & corridors
        ("W17-JO-57", "Harrat al-Sham - Wadi Qattafi North-West Ridge", 32.162, 37.268),
        ("W17-JO-58", "Harrat al-Sham - Wadi Qattafi North-Central Shelf", 32.178, 37.358),
        ("W17-JO-59", "Harrat al-Sham - Wadi Qattafi Upper-North Rim", 32.238, 37.348),
        ("W17-JO-60", "Harrat al-Sham - Wadi Qattafi Far-NE Shelf", 32.212, 37.515),
        ("W17-JO-61", "Harrat al-Sham - Wadi Qattafi East-Central Rim", 32.078, 37.542),
        ("W17-JO-62", "Harrat al-Sham - Wadi Qattafi SE Outer Terrace", 31.978, 37.562),
        ("W17-JO-63", "Harrat al-Sham - Wadi Qattafi South-West Terrace", 31.948, 37.168),
        ("W17-JO-64", "Harrat al-Sham - Wadi Qattafi West-Central Bench", 32.028, 37.218),
        ("W17-JO-65", "Harrat al-Sham - Wadi Qattafi Outer-West Rim", 32.108, 37.232),
        ("W17-JO-66", "Harrat al-Sham - Wadi Qattafi Mid-East Shelf", 32.012, 37.535),
        ("W17-JO-67", "Harrat al-Sham - Wadi Rajil Far-NE Outer Bench", 32.518, 37.628),
        ("W17-JO-68", "Harrat al-Sham - Wadi Rajil Far-West Terrace", 32.388, 37.225),
        ("W17-JO-69", "Harrat al-Sham - Wisad Pools Far-SE Plain", 31.825, 37.812),
        ("W17-JO-70", "Harrat al-Sham - Azraq East Far-East Fringe", 32.072, 37.225),
        ("W17-JO-71", "Harrat al-Sham - Jabal Qurma Far-East Mesa", 31.788, 37.592),
        ("W17-JO-72", "Harrat al-Sham - Wadi Qattafi North Bridge", 32.268, 37.468),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "MENA_ARID",
            "country": "Jordan",
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 450,
            "area_km2": 0.81,
            "require_z18": True,
        }
        for zid, reg, lat, lon in raw
    ]


# ---------------------------------------------------------------------------
# Compact 3x3 Triage Sheet Renderer
# ---------------------------------------------------------------------------

def render_triage_sheets(cands: List[Dict[str, Any]], out_dir: Path) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: List[Path] = []
    batch_size = 9
    for b_idx in range(0, len(cands), batch_size):
        batch = cands[b_idx : b_idx + batch_size]
        sheet_num = b_idx // batch_size + 1
        out_p = out_dir / f"triage_sheet_{sheet_num:02d}.jpg"

        fig = plt.figure(figsize=(15.0, 15.6), facecolor=BG_DARK)
        gs = gridspec.GridSpec(
            3, 3, figure=fig,
            left=0.02, right=0.98, top=0.935, bottom=0.02,
            wspace=0.08, hspace=0.19,
        )
        fig.text(
            0.02, 0.975,
            f"CHTHONOS v3.9 WAVE 17 JORDAN TRIAGE SHEET {sheet_num:02d}  |  Candidates {b_idx+1}–{b_idx+len(batch)} of {len(cands)}",
            color=TEXT_PRIMARY, fontsize=14.0, fontweight="bold", va="top",
        )
        fig.text(
            0.02, 0.950,
            "Enhanced 2.2× Optical Close-Up (z=18, ~0.50 m/px)  •  Open crosshair preserves unobstructed core structure",
            color=TEXT_MUTED, fontsize=9.2, va="top",
        )

        for i, cand in enumerate(batch):
            r, c = divmod(i, 3)
            ax = fig.add_subplot(gs[r, c])
            ax.set_facecolor(PANEL_BG)
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_edgecolor(BORDER_CLR)
                sp.set_linewidth(1.1)

            npz_p = PROJECT_ROOT / cand.get("tile_npz_path", "")
            patch = load_patch_npz(npz_p)
            opt_rgb = patch.get("optical_rgb")
            _, opt_px = _extract_patch_pixel_sizes(patch, cand)
            if _is_valid_rgb(opt_rgb):
                zoom = _crop_center(_enhance_optical_rgb(opt_rgb), zoom_factor=2.2)
                ax.imshow(zoom, interpolation="nearest")
                _add_open_crosshair(ax, zoom.shape[0], zoom.shape[1], color=ACCENT_CYAN, gap_frac=0.25)
                _add_scale_bar(ax, zoom.shape[0], zoom.shape[1], opt_px)
            else:
                ax.text(0.5, 0.5, "NO OPTICAL", color=TEXT_MUTED, ha="center", va="center")

            cid = cand.get("candidate_id", "")
            diam = float(cand.get("diameter_or_length_m", 0.0))
            sc = cand.get("scores", {}) or {}
            bf = float(sc.get("raw_log_bf", 0.0))
            prob = float(sc.get("posterior_prob", 0.0))
            snr = float(sc.get("snr_sigma", 0.0))
            sym = float(sc.get("radial_or_ortho_score", 0.0))
            morph = str(cand.get("morphology", "")).replace("_", " ")
            reg = str(cand.get("region", "")).replace("Harrat al-Sham - ", "")
            ax.set_title(
                f"{cid}  |  {morph} ({diam:.0f}m)\n{reg[:32]}  |  BF={bf:.1f} P={prob:.2f} σ={snr:.1f} s={sym:.2f}",
                color=TEXT_PRIMARY, fontsize=8.0, fontweight="bold", pad=4, loc="left",
            )

        fig.savefig(out_p, dpi=145, facecolor=BG_DARK)
        plt.close(fig)
        paths.append(out_p)
        _log(f"  [TRIAGE] Saved {out_p.name} ({len(batch)} candidates)")
    return paths


# ---------------------------------------------------------------------------
# Main Wave 17 Sweep Execution
# ---------------------------------------------------------------------------

def main() -> None:
    t0 = time.time()
    cal = load_frozen_gates()
    prior_pts, disc_pts = load_all_prior_points()
    _log("=== CHTHONOS v3.9 MENA Wave 17 Jordan Harrat al-Sham Sweep ===")
    _log(
        f"Loaded {len(prior_pts)} prior screened points (tile>={MIN_TILE_CLEARANCE_M:.0f}m) "
        f"and {len(disc_pts)} prior discoveries (cand>={MIN_DISCOVERY_CLEARANCE_M:.0f}m, strict>={MIN_CAND_CLEARANCE_M:.0f}m)"
    )

    max_slope = 6.5
    max_exg = 0.008
    max_grn = 0.10
    min_sym = max(0.53, IRONCLAD_MIN_SYM)

    pool = build_wave17_jordan_pool()
    _log(f"\n=== [W17 PROBE] Probing {len(pool)} Jordan z=18 tiles (target={TARGET_TILES}) ===")

    def _probe_one(z: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        lat, lon = float(z["lat"]), float(z["lon"])
        dist = min_dist_m(lat, lon, prior_pts)
        if dist < MIN_TILE_CLEARANCE_M:
            return None
        try:
            img, _m = fetch_esri_imagery(lat, lon, half_size_m=220.0, zoom=18, min_zoom=18, use_cache=True)
            if not _imagery_ok(img, min_std=5.0):
                return None
        except Exception:
            return None
        exg = _veg_exg_metric(img)
        grn = _estimate_green_crop_fraction(img)
        if exg > max_exg or grn > max_grn:
            return None
        slope = 0.0
        try:
            dem, dm = fetch_cop_dem(lat, lon, half_size_m=300.0, res_m=30.0, use_cache=True)
            slope = _estimate_cop_dem_slope_deg(dem, dm, lat, lon)
        except Exception:
            pass
        if slope > max_slope:
            return None
        zo = dict(z)
        zo["verified_zoom"] = 18
        zo["placeholder_frac"] = 0.0
        zo["img_std"] = round(float(np.std(img.astype(np.float32))), 2)
        zo["exg_mean"] = round(exg, 4)
        zo["slope_deg"] = round(slope, 2)
        zo["prior_dist_m"] = round(dist, 0)
        _log(
            f"  [OK] {z['zone_id']:10s} z=18 std={zo['img_std']:5.1f} slp={slope:.2f} "
            f"ExG={exg:.4f} dist={dist:.0f}m | {z['region']}"
        )
        return zo

    verified: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for res in ex.map(_probe_one, pool):
            if res is not None:
                if all(haversine_m(res["lat"], res["lon"], v["lat"], v["lon"]) >= MIN_TILE_CLEARANCE_M for v in verified):
                    verified.append(res)

    selected_tiles = verified[:TARGET_TILES]
    _log(f"=== [W17 PROBE] Verified {len(verified)}/{len(pool)}, selected {len(selected_tiles)} tiles ===")

    stats: Dict[str, Any] = {
        "theater": "MENA_ARID",
        "wave": WAVE_TAG,
        "tiles_requested": len(selected_tiles),
        "tiles_ok": 0,
        "area_km2": 0.0,
        "raw_detections": 0,
        "passed_geom_slope_filter": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "below_ironclad_gate": 0,
        "tier1_ironclad_pool": 0,
        "final_ironclad_candidates": 0,
        "elapsed_s": 0.0,
        "zones": [],
    }

    def _run_one(z: Dict[str, Any]):
        zid = z["zone_id"]
        lat, lon = float(z["lat"]), float(z["lon"])
        half_m = float(z.get("half_size_m", 450))
        try:
            rgb, rgb_meta = fetch_esri_imagery(lat, lon, half_size_m=half_m, zoom=18, min_zoom=18, use_cache=True)
            if not _imagery_ok(rgb, min_std=5.0):
                return [], False, 0.0, 0, 0, 0, 0, 0, z
        except Exception as exc:
            _log(f"  [ERR] {zid}: {exc}")
            return [], False, 0.0, 0, 0, 0, 0, 0, z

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

        pix_m = float(rgb_meta.get("pixel_size_m", 0.50))
        raw_cands = detect_arid_optical_structures(
            rgb, pix_m, rgb_meta, sar_dict=sar_d, sar_meta=sar_m, min_snr=3.4, max_candidates=16
        )

        promising = []
        for c in raw_cands:
            clat, clon = float(c["lat"]), float(c["lon"])
            if min_dist_m(clat, clon, prior_pts) < MIN_CAND_CLEARANCE_M:
                continue
            if min_dist_m(clat, clon, disc_pts) < MIN_DISCOVERY_CLEARANCE_M:
                continue
            slp = _estimate_cop_dem_slope_deg(cop_dem, cop_m, clat, clon)
            c["mean_slope_deg"] = slp
            if slp > max_slope:
                continue
            if float(c.get("radial_or_ortho_score", 0.0)) < min_sym:
                continue
            if float(c.get("diameter_or_length_m", 0.0)) < 18.0:
                continue
            if float(c.get("plow_fft_score", 0.0)) > 0.48:
                continue
            if float(c.get("snr_sigma", 0.0)) < IRONCLAD_MIN_SNR:
                continue
            promising.append(c)

        promising.sort(
            key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.45 + 0.55 * float(c.get("radial_or_ortho_score", 0.0))),
            reverse=True,
        )
        promising = promising[:4]

        out = []
        mk = kk = below_gate = 0
        for cand in promising:
            clat, clon = float(cand["lat"]), float(cand["lon"])
            diam_m = float(cand.get("diameter_or_length_m", 35.0))
            reg = vet_candidate_registries(
                clat,
                clon,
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
                    clat, clon, half_size_m=patch_half_m, zoom=18, min_zoom=18, use_cache=True
                )
                if not _imagery_ok(opt_rgb, min_std=5.0):
                    continue
            except Exception:
                continue

            patch_exg = _veg_exg_metric(opt_rgb)
            patch_grn = _estimate_green_crop_fraction(opt_rgb)
            if patch_exg > max_exg or patch_grn > max_grn:
                continue

            scores = score_candidate(
                cand,
                s2_features=None,
                sar_features=cand.get("meta_features", {}),
                registry_vetting=reg,
                canopy_occluded=False,
                calibration_params=cal,
            )
            raw_bf = float(scores["raw_log_bf"])
            post_p = float(scores["posterior_prob"])
            snr_v = float(scores.get("snr_sigma", cand.get("snr_sigma", 0.0)))
            sym_v = float(scores.get("radial_or_ortho_score", cand.get("radial_or_ortho_score", 0.0)))

            if raw_bf < IRONCLAD_MIN_BF or post_p < IRONCLAD_MIN_PROB or snr_v < IRONCLAD_MIN_SNR or sym_v < IRONCLAD_MIN_SYM:
                below_gate += 1
                continue

            opt_px = float(opt_meta.get("pixel_size_m", 0.50))
            opt_z = opt_meta.get("zoom", 18)

            # Compute optical footprint morphometry around patch center
            morph_stats = {}
            try:
                morph_stats = measure_optical_footprint(opt_rgb, pixel_size_m=opt_px, mode="auto", z_thresh=1.5)
            except Exception:
                pass

            sar_vv = _crop_centered_2d(sar_d.get("vv") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            sar_vh = _crop_centered_2d(sar_d.get("vh") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            sar_rat = _crop_centered_2d(sar_d.get("vv_vh_ratio") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            dem_c = _crop_centered_2d(cop_dem, cop_m, clat, clon, max(patch_half_m, 240.0), min_px=6)

            sources = [f"Esri_z{opt_z}_{opt_px:.2f}m_Optical"]
            if sar_d is not None:
                sources.append("Sentinel1_RTC_SAR")
            if cop_dem is not None:
                sources.append("COP_DEM_GLO30")

            out.append(
                {
                    "theater": "MENA_ARID",
                    "country": "Jordan",
                    "region": z["region"],
                    "zone_id": zid,
                    "corridor": z["region"],
                    "wave": WAVE_TAG,
                    "lat": round(clat, 6),
                    "lon": round(clon, 6),
                    "morphology": str(cand["morphology"]),
                    "archetype": str(cand["morphology"]),
                    "diameter_or_length_m": round(diam_m, 1),
                    "diameter_m": round(diam_m, 1),
                    "detector_template_m": round(diam_m, 1),
                    "width_m": round(float(cand.get("width_m", diam_m)), 1),
                    "morphometry": morph_stats,
                    "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                    "snr_sigma": round(snr_v, 2),
                    "radial_or_ortho_score": round(sym_v, 3),
                    "mean_slope_deg": round(float(cand.get("mean_slope_deg", 0.0)), 2),
                    "patch_exg": round(float(patch_exg), 4),
                    "patch_rgb_std": round(float(np.std(opt_rgb.astype(np.float32))), 2),
                    "canopy_occluded": False,
                    "data_sources": sources,
                    "scores": scores,
                    "raw_log_bf": round(raw_bf, 4),
                    "posterior_prob": round(post_p, 4),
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
                        "meta": json.dumps(
                            {
                                "zone_id": zid,
                                "theater": "MENA_ARID",
                                "country": "Jordan",
                                "lat": round(clat, 6),
                                "lon": round(clon, 6),
                                "pixel_size_m": round(opt_px, 3),
                                "esri_zoom": opt_z,
                                "wave": WAVE_TAG,
                            }
                        ),
                    },
                }
            )

        _log(
            f"  [W17] {zid:10s} z=18 raw={len(raw_cands):2d} geom={len(promising)} "
            f"tier1={len(out)} (mod={mk} known={kk} lowBF={below_gate})"
        )
        return out, True, float(z.get("area_km2", 0.81)), len(raw_cands), len(promising), mk, kk, below_gate, z

    pool_cands: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for out, ok, area, raw_n, geom_n, mk, kk, below, z in ex.map(_run_one, selected_tiles):
            if ok:
                stats["tiles_ok"] += 1
                stats["area_km2"] += area
                stats["raw_detections"] += raw_n
                stats["passed_geom_slope_filter"] += geom_n
                stats["auto_killed_modern"] += mk
                stats["auto_killed_known"] += kk
                stats["below_ironclad_gate"] += below
                stats["zones"].append(z["zone_id"])
                pool_cands.extend(out)

    # Deduplicate spatially within Wave 17 (>= 120 m separation)
    pool_cands.sort(key=lambda c: float(c["raw_log_bf"]), reverse=True)
    deduped: List[Dict[str, Any]] = []
    for c in pool_cands:
        if all(haversine_m(c["lat"], c["lon"], d["lat"], d["lon"]) >= 120.0 for d in deduped):
            deduped.append(c)

    stats["tier1_ironclad_pool"] = len(deduped)
    final_cands = deduped[:CANDIDATE_CAP]
    stats["final_ironclad_candidates"] = len(final_cands)

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    saved_cands: List[Dict[str, Any]] = []
    for idx, c in enumerate(final_cands):
        cid = f"CHT-MENA-{ID_START + idx}"
        c["candidate_id"] = cid
        arrays = c.pop("_patch_arrays")
        npz_rel = _save_patch_npz(cid, arrays)
        c["tile_npz_path"] = npz_rel
        plate_out = PLATES_DIR / f"{cid}.jpg"
        render_candidate_plate(c, PROJECT_ROOT / npz_rel, plate_out)
        c["plate_path"] = str(plate_out.relative_to(PROJECT_ROOT)).replace("\\", "/")
        saved_cands.append(c)
        mp = c.get("morphometry", {}) or {}
        _log(
            f"  [SAVED] {cid} | BF={c['raw_log_bf']:.2f} P={c['posterior_prob']:.3f} σ={c['snr_sigma']:.2f} | "
            f"opt_fp={mp.get('length_m',0):.1f}x{mp.get('width_m',0):.1f}m | "
            f"{c['lat']:.6f}, {c['lon']:.6f} | {c['region']}"
        )

    stats["area_km2"] = round(stats["area_km2"], 2)
    stats["elapsed_s"] = round(time.time() - t0, 1)
    stats["timestamp_utc"] = datetime.now(timezone.utc).isoformat()

    OUT_CANDS_JSON.write_text(json.dumps(saved_cands, indent=2), encoding="utf-8")
    OUT_STATS_JSON.write_text(json.dumps(stats, indent=2), encoding="utf-8")

    csv_fields = [
        "candidate_id", "theater", "country", "region", "zone_id", "lat", "lon",
        "morphology", "diameter_or_length_m", "width_m", "detector_template_m",
        "snr_sigma", "radial_or_ortho_score", "mean_slope_deg", "patch_exg",
        "patch_rgb_std", "raw_log_bf", "posterior_prob", "redteam_status",
        "tile_npz_path", "plate_path",
    ]
    with OUT_CANDS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        for c in saved_cands:
            writer.writerow(c)

    render_triage_sheets(saved_cands, TRIAGE_DIR)

    _log(
        f"\n=== [W17 COMPLETE] tiles_ok={stats['tiles_ok']}/{stats['tiles_requested']} "
        f"area={stats['area_km2']:.2f} km² raw={stats['raw_detections']} "
        f"geom={stats['passed_geom_slope_filter']} tier1={stats['tier1_ironclad_pool']} "
        f"saved={stats['final_ironclad_candidates']} elapsed={stats['elapsed_s']}s ==="
    )


if __name__ == "__main__":
    main()
