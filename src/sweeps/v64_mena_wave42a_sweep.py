"""CHTHONOS v6.4 ("Operation 2,500 km²") — MENA Wave 42A (West Wadi Qattafi & Jabal Qurma Core) Sweep.

Strictly owns:
  - src/sweeps/v64_mena_wave42a_sweep.py
  - src/sweeps/v64_mena_wave42a_verdicts.py
  - data/processed/v64_mena_wave42a_*
  - data/processed/v64_mena_a_patches/CHT-MENA-60*.npz
  - data/processed/v64_mena_a_plates/CHT-MENA-60*.jpg
  - data/processed/v64_mena_a_triage_sheets/*

Does NOT touch docs/, chthonos_final_survivors.*, chthonos_redteam_audit.json,
src/core/*, or src/vetting/plate_generator.py.

Spatial partition (zero overlap with Agent 2 / Wave 42B):
  ONLY tiles and candidates with 31.70 <= lat < 32.30 AND 37.20 <= lon < 37.65
  (West Wadi Qattafi & Jabal Qurma Core).

ID namespace:
  CHT-MENA-6001, CHT-MENA-6002, ... (strictly within 6001..6099)
"""

from __future__ import annotations

import csv
import json
import math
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
from src.theaters.v21_deep_mena_us_sweep import _veg_exg_metric
from src.sweeps.v50_mena_wave28a_sweep import build_wave28a_jordan_pool
from src.sweeps.v50_mena_wave28b_sweep import build_wave28b_jordan_pool
from src.sweeps.v51_mena_wave29a_sweep import build_wave29a_jordan_pool
from src.sweeps.v51_mena_wave29b_sweep import build_wave29b_jordan_pool
from src.sweeps.v52_mena_wave30a_sweep import build_wave30a_jordan_pool
from src.sweeps.v52_mena_wave30b_sweep import build_wave30b_jordan_pool
from src.sweeps.v53_mena_wave31a_sweep import build_wave31a_jordan_pool
from src.sweeps.v53_mena_wave31b_sweep import build_wave31b_jordan_pool
from src.sweeps.v54_mena_wave32a_sweep import build_wave32a_jordan_pool
from src.sweeps.v54_mena_wave32b_sweep import build_wave32b_jordan_pool
from src.sweeps.v55_mena_wave33a_sweep import build_wave33a_jordan_pool
from src.sweeps.v55_mena_wave33b_sweep import build_wave33b_jordan_pool
from src.sweeps.v56_mena_wave34a_sweep import build_wave34a_jordan_pool
from src.sweeps.v56_mena_wave34b_sweep import build_wave34b_jordan_pool
from src.sweeps.v57_mena_wave35a_sweep import build_wave35a_jordan_pool
from src.sweeps.v57_mena_wave35b_sweep import build_wave35b_jordan_pool
from src.sweeps.v58_mena_wave36a_sweep import build_wave36a_jordan_pool
from src.sweeps.v58_mena_wave36b_sweep import build_wave36b_jordan_pool
from src.sweeps.v59_mena_wave37a_sweep import build_wave37a_jordan_pool
from src.sweeps.v59_mena_wave37b_sweep import build_wave37b_jordan_pool
from src.sweeps.v61_mena_wave39a_sweep import build_wave39a_jordan_pool
from src.sweeps.v61_mena_wave39b_sweep import build_wave39b_jordan_pool
from src.sweeps.v62_mena_wave40a_sweep import build_wave40a_jordan_pool
from src.sweeps.v62_mena_wave40b_sweep import build_wave40b_jordan_pool
from src.sweeps.v63_mena_wave41a_sweep import build_wave41a_jordan_pool
from src.sweeps.v63_mena_wave41b_sweep import build_wave41b_jordan_pool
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
PATCHES_DIR = DATA_DIR / "v64_mena_a_patches"
PLATES_DIR = DATA_DIR / "v64_mena_a_plates"
TRIAGE_DIR = DATA_DIR / "v64_mena_a_triage_sheets"
OUT_CANDS_JSON = DATA_DIR / "v64_mena_wave42a_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v64_mena_wave42a_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v64_mena_wave42a_stats.json"

WAVE_TAG = "v6.4_mena_wave42a"
TARGET_TILES = 44
CANDIDATE_CAP = 36
ID_START = 6001
ID_MAX = 6099

# Strict spatial partition bounds: 31.70 <= lat < 32.30 AND 37.20 <= lon < 37.65
MIN_LAT = 31.70
MAX_LAT = 32.30
MIN_LON = 37.20
MAX_LON = 37.65

# Locked frozen gates & Platt calibration (data/validation/frozen_gates.json)
PLATT_A = 0.15391
PLATT_B = -0.682045
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_DISCOVERY_CLEARANCE_M = 100.0
MIN_CAND_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0


def _log(msg: str) -> None:
    print(msg, flush=True)


def _platt_prob(raw_log_bf: float) -> float:
    z = PLATT_A * raw_log_bf + PLATT_B
    z = max(-40.0, min(40.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def _imagery_ok(img: Optional[np.ndarray], min_std: float = 5.0) -> bool:
    if img is None or img.size == 0:
        return False
    if float(_esri_placeholder_fraction(img)) > 0.0 or _is_esri_placeholder(img):
        return False
    if float(np.std(img.astype(np.float32))) < min_std:
        return False
    return True


def _in_partition(lat: float, lon: float) -> bool:
    return (MIN_LAT <= lat < MAX_LAT) and (MIN_LON <= lon < MAX_LON)


# ---------------------------------------------------------------------------
# Fast Flat Prior Exclusion Index (no recursive load_all_prior_points chains)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    """Fast flat loader for (all_screened_pts, discovery_pts) from all v1.0-v6.3
    processed JSON files plus ONE-pass linear reconstruction of recent A/B pools
    (v50-v63), avoiding recursive calls into load_all_prior_points.
    """
    all_pts: List[Tuple[float, float]] = []
    disc_pts: List[Tuple[float, float]] = []
    pre_v62_pts: List[Tuple[float, float]] = []
    pre_v63_pts: List[Tuple[float, float]] = []
    seen_all: set = set()
    seen_disc: set = set()
    seen_pre62: set = set()
    seen_pre63: set = set()

    def _add(target: List[Tuple[float, float]], seen: set, lat: float, lon: float) -> None:
        if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
            k = (round(lat, 5), round(lon, 5))
            if k not in seen:
                seen.add(k)
                target.append((lat, lon))

    def _walk(obj: Any, is_disc_file: bool = False, is_v62_file: bool = False, is_v63_file: bool = False) -> None:
        if isinstance(obj, list):
            for item in obj:
                _walk(item, is_disc_file, is_v62_file, is_v63_file)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    la, lo = float(obj["lat"]), float(obj["lon"])
                    _add(all_pts, seen_all, la, lo)
                    if not is_v62_file and not is_v63_file:
                        _add(pre_v62_pts, seen_pre62, la, lo)
                    if not is_v63_file:
                        _add(pre_v63_pts, seen_pre63, la, lo)
                    if is_disc_file or obj.get("redteam_status") in ("IRONCLAD_SURVIVOR", "SURVIVOR", "PASS"):
                        _add(disc_pts, seen_disc, la, lo)
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v, is_disc_file, is_v62_file, is_v63_file)

    for fp in sorted(DATA_DIR.glob("*.json")):
        if fp.name.startswith("v64_mena_wave42"):
            continue
        is_disc = ("verdicts" in fp.name) or (fp.name == "chthonos_final_survivors.json")
        is_v62 = fp.name.startswith("v62_mena_wave40")
        is_v63 = fp.name.startswith("v63_mena_wave41")
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")), is_disc_file=is_disc, is_v62_file=is_v62, is_v63_file=is_v63)
        except Exception:
            pass

    # One-pass linear pool reconstruction (explicitly passing base snapshot so no recursion occurs)
    base_snapshot_62 = list(pre_v62_pts)
    base_snapshot_63 = list(pre_v63_pts)
    for label, fn, snap in (
        ("W28A", build_wave28a_jordan_pool, base_snapshot_62),
        ("W28B", build_wave28b_jordan_pool, base_snapshot_62),
        ("W29A", build_wave29a_jordan_pool, base_snapshot_62),
        ("W29B", build_wave29b_jordan_pool, base_snapshot_62),
        ("W30A", build_wave30a_jordan_pool, base_snapshot_62),
        ("W30B", build_wave30b_jordan_pool, base_snapshot_62),
        ("W31A", build_wave31a_jordan_pool, base_snapshot_62),
        ("W31B", build_wave31b_jordan_pool, base_snapshot_62),
        ("W32A", build_wave32a_jordan_pool, base_snapshot_62),
        ("W32B", build_wave32b_jordan_pool, base_snapshot_62),
        ("W33A", build_wave33a_jordan_pool, base_snapshot_62),
        ("W33B", build_wave33b_jordan_pool, base_snapshot_62),
        ("W34A", build_wave34a_jordan_pool, base_snapshot_62),
        ("W34B", build_wave34b_jordan_pool, base_snapshot_62),
        ("W35A", build_wave35a_jordan_pool, base_snapshot_62),
        ("W35B", build_wave35b_jordan_pool, base_snapshot_62),
        ("W36A", build_wave36a_jordan_pool, base_snapshot_62),
        ("W36B", build_wave36b_jordan_pool, base_snapshot_62),
        ("W37A", build_wave37a_jordan_pool, base_snapshot_62),
        ("W37B", build_wave37b_jordan_pool, base_snapshot_62),
        ("W39A", build_wave39a_jordan_pool, base_snapshot_62),
        ("W39B", build_wave39b_jordan_pool, base_snapshot_62),
        ("W40A", build_wave40a_jordan_pool, base_snapshot_62),
        ("W40B", build_wave40b_jordan_pool, base_snapshot_62),
        ("W41A", build_wave41a_jordan_pool, base_snapshot_63),
        ("W41B", build_wave41b_jordan_pool, base_snapshot_63),
    ):
        try:
            for z in fn(snap):
                _add(all_pts, seen_all, float(z["lat"]), float(z["lon"]))
        except Exception as exc:
            _log(f"  [WARN] Could not reconstruct {label} pool: {exc}")

    # Strictly ensure every existing discovery in chthonos_final_survivors.json is in disc_pts
    surv_path = DATA_DIR / "chthonos_final_survivors.json"
    if surv_path.exists():
        raw = json.loads(surv_path.read_text(encoding="utf-8"))
        lst = raw.get("candidates", raw.get("survivors", raw)) if isinstance(raw, dict) else raw
        for item in lst:
            if isinstance(item, dict) and "lat" in item and "lon" in item:
                _add(disc_pts, seen_disc, float(item["lat"]), float(item["lon"]))
                _add(all_pts, seen_all, float(item["lat"]), float(item["lon"]))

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


def build_wave42a_jordan_pool(prior_pts: Optional[List[Tuple[float, float]]] = None) -> List[Dict[str, Any]]:
    """Fresh Jordan Harrat al-Sham basalt tiles strictly inside 31.70 <= lat < 32.30 AND 37.20 <= lon < 37.65."""
    if prior_pts is None:
        prior_pts, _ = load_all_prior_points()

    corridors = [
        ("North Qattafi West",       32.06, 32.295, 37.20, 37.645, 32.19, 37.38, 200),
        ("Central Qattafi West",     31.88, 32.08,  37.20, 37.645, 31.96, 37.40, 200),
        ("Jabal Qurma North",        31.80, 32.02,  37.20, 37.55,  31.92, 37.32, 200),
        ("Jabal Qurma South",        31.70, 31.88,  37.20, 37.645, 31.77, 37.46, 200),
        ("West Qattafi East Margin", 31.70, 32.295, 37.45, 37.645, 32.04, 37.58, 200),
    ]
    all_picked: List[Tuple[float, float]] = []
    by_corr: Dict[str, List[Tuple[str, float, float]]] = {}

    for name, la0, la1, lo0, lo1, cla, clo, quota in corridors:
        cands: List[Tuple[float, float, float]] = []
        la = max(MIN_LAT, la0) + 0.0025
        while la <= la1 + 1e-9:
            if la >= MAX_LAT:
                break
            lo = max(MIN_LON, lo0) + 0.0030
            while lo <= lo1 + 1e-9:
                if lo >= MAX_LON:
                    break
                if _in_partition(la, lo):
                    d = min_dist_m(la, lo, prior_pts)
                    if 1080.0 <= d <= 95000.0:
                        cd = haversine_m(la, lo, cla, clo)
                        cands.append((cd, round(la, 5), round(lo, 5)))
                lo += 0.0095
            la += 0.0085
        cands.sort(key=lambda x: x[0])
        picked: List[Tuple[str, float, float]] = []
        for _cd, la, lo in cands:
            if not _in_partition(la, lo):
                continue
            if all(haversine_m(la, lo, p[0], p[1]) >= 1120.0 for p in all_picked):
                picked.append((name, la, lo))
                all_picked.append((la, lo))
            if len(picked) >= quota:
                break
        by_corr[name] = picked
        _log(f"  [POOL] {name:24s}: {len(picked):2d} candidates")

    interleaved: List[Tuple[str, float, float]] = []
    idx = 0
    corr_names = [c[0] for c in corridors]
    while any(idx < len(v) for v in by_corr.values()):
        for name in corr_names:
            if idx < len(by_corr[name]):
                interleaved.append(by_corr[name][idx])
        idx += 1

    pool: List[Dict[str, Any]] = []
    for i, (name, lat, lon) in enumerate(interleaved, 1):
        assert _in_partition(lat, lon), f"Out of partition: {lat}, {lon}"
        pool.append(
            {
                "zone_id": f"W42A-JO-{i:02d}",
                "theater": "MENA_ARID",
                "country": "Jordan",
                "region": f"Harrat al-Sham - {name} {i:02d}",
                "lat": lat,
                "lon": lon,
                "half_size_m": 450,
                "area_km2": 0.81,
                "require_z18": True,
            }
        )
    return pool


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
            f"CHTHONOS v6.4 WAVE 42A WEST WADI QATTAFI & JABAL QURMA CORE TRIAGE SHEET {sheet_num:02d}  |  Candidates {b_idx+1}–{b_idx+len(batch)} of {len(cands)}",
            color=TEXT_PRIMARY, fontsize=12.2, fontweight="bold", va="top",
        )
        fig.text(
            0.02, 0.950,
            "Enhanced 2.2× Optical Close-Up (z=18, ~0.50 m/px)  •  Partition: 31.70 <= lat < 32.30, 37.20 <= lon < 37.65",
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


def main() -> None:
    t0 = time.time()
    cal = load_frozen_gates()
    prior_pts, disc_pts = load_all_prior_points()
    _log("=== CHTHONOS v6.4 MENA Wave 42A (West Wadi Qattafi & Jabal Qurma Core) Sweep ===")
    _log(
        f"Partition: {MIN_LAT} <= lat < {MAX_LAT} AND {MIN_LON} <= lon < {MAX_LON} | IDs: CHT-MENA-{ID_START}..{ID_MAX} | Target: {TARGET_TILES} tiles"
    )
    _log(
        f"Loaded {len(prior_pts)} prior screened points (tile>={MIN_TILE_CLEARANCE_M:.0f}m) "
        f"and {len(disc_pts)} prior discoveries (cand>={MIN_DISCOVERY_CLEARANCE_M:.0f}m, strict>={MIN_CAND_CLEARANCE_M:.0f}m)"
    )

    max_slope = 6.5
    max_exg = 0.008
    max_grn = 0.10
    min_sym = max(0.53, IRONCLAD_MIN_SYM)

    pool = build_wave42a_jordan_pool(prior_pts)
    _log(f"\n=== [W42A PROBE] Probing pool of {len(pool)} Jordan z=18 tiles (need {TARGET_TILES} verified) ===")

    def _probe_one(z: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        lat, lon = float(z["lat"]), float(z["lon"])
        if not _in_partition(lat, lon):
            return None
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
            f"  [OK] {z['zone_id']:11s} z=18 std={zo['img_std']:5.1f} slp={slope:.2f} "
            f"ExG={exg:.4f} dist={dist:.0f}m | {lat:.4f},{lon:.4f} | {z['region']}"
        )
        return zo

    verified: List[Dict[str, Any]] = []
    chunk_size = 24
    with ThreadPoolExecutor(max_workers=10) as ex:
        for start in range(0, len(pool), chunk_size):
            chunk = pool[start : start + chunk_size]
            for res in ex.map(_probe_one, chunk):
                if res is not None:
                    if all(haversine_m(res["lat"], res["lon"], v["lat"], v["lon"]) >= MIN_TILE_CLEARANCE_M for v in verified):
                        verified.append(res)
            if len(verified) >= TARGET_TILES + 12:
                break

    _log(f"=== [W42A PROBE] Verified {len(verified)} tiles (target={TARGET_TILES} ok) ===")

    stats: Dict[str, Any] = {
        "theater": "MENA_ARID",
        "wave": WAVE_TAG,
        "tiles_requested": TARGET_TILES,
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
        "partition": f"{MIN_LAT} <= lat < {MAX_LAT} AND {MIN_LON} <= lon < {MAX_LON}",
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
            if not _in_partition(clat, clon):
                continue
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
            platt_p = _platt_prob(raw_bf)
            scores["posterior_prob"] = round(platt_p, 6)
            post_p = float(scores["posterior_prob"])
            snr_v = float(scores.get("snr_sigma", cand.get("snr_sigma", 0.0)))
            sym_v = float(scores.get("radial_or_ortho_score", cand.get("radial_or_ortho_score", 0.0)))

            if raw_bf < IRONCLAD_MIN_BF or post_p < IRONCLAD_MIN_PROB or snr_v < IRONCLAD_MIN_SNR or sym_v < IRONCLAD_MIN_SYM:
                below_gate += 1
                continue

            opt_px = float(opt_meta.get("pixel_size_m", 0.50))
            opt_z = opt_meta.get("zoom", 18)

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
            f"  [W42A] {zid:11s} z=18 raw={len(raw_cands):2d} geom={len(promising)} "
            f"tier1={len(out)} (mod={mk} known={kk} lowBF={below_gate})"
        )
        return out, True, float(z.get("area_km2", 0.81)), len(raw_cands), len(promising), mk, kk, below_gate, z

    pool_cands: List[Dict[str, Any]] = []
    initial_batch = verified[:TARGET_TILES]
    backups = verified[TARGET_TILES:]
    with ThreadPoolExecutor(max_workers=8) as ex:
        for out, ok, area, raw_n, geom_n, mk, kk, below, z in ex.map(_run_one, initial_batch):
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

    for z in backups:
        if stats["tiles_ok"] >= TARGET_TILES:
            break
        out, ok, area, raw_n, geom_n, mk, kk, below, z = _run_one(z)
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

    # Deduplicate spatially within Wave 42A (>= 120 m separation)
    pool_cands.sort(key=lambda c: float(c["raw_log_bf"]), reverse=True)
    deduped: List[Dict[str, Any]] = []
    for c in pool_cands:
        if all(haversine_m(c["lat"], c["lon"], d["lat"], d["lon"]) >= 120.0 for d in deduped):
            deduped.append(c)

    stats["tier1_ironclad_pool"] = len(deduped)
    final_cands = deduped[:CANDIDATE_CAP]
    assert ID_START + len(final_cands) - 1 <= ID_MAX, "Candidate ID overflow!"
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
        f"\n=== [W42A COMPLETE] tiles_ok={stats['tiles_ok']}/{stats['tiles_requested']} "
        f"area={stats['area_km2']:.2f} km² raw={stats['raw_detections']} "
        f"geom={stats['passed_geom_slope_filter']} tier1={stats['tier1_ironclad_pool']} "
        f"saved={stats['final_ironclad_candidates']} elapsed={stats['elapsed_s']}s ==="
    )


if __name__ == "__main__":
    main()
