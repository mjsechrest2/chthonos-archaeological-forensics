"""CHTHONOS v6.5 — MENA Wave 43A (West Qattafi / Mafraq-Azraq Basalt Apron) Sweep.

Spatial partition (virgin z=18 western flank outside prior dense core):
  31.70 <= lat < 32.35 AND 36.95 <= lon < 37.20

ID namespace:
  CHT-MENA-6137, CHT-MENA-6138, ... (strictly >= 6137 per check_release_sync.py)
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
from src.vetting.plate_generator import (
    ACCENT_CYAN,
    BG_DARK,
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
PATCHES_DIR = DATA_DIR / "v65_mena_a_patches"
PLATES_DIR = DATA_DIR / "v65_mena_a_plates"
TRIAGE_DIR = DATA_DIR / "v65_mena_a_triage_sheets"
OUT_CANDS_JSON = DATA_DIR / "v65_mena_wave43a_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v65_mena_wave43a_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v65_mena_wave43a_stats.json"

WAVE_TAG = "v6.5_mena_wave43a"
TARGET_TILES = 24
CANDIDATE_CAP = 20
ID_START = 6137

MIN_LAT = 31.70
MAX_LAT = 32.35
MIN_LON = 36.95
MAX_LON = 37.20

PLATT_A = 0.15391
PLATT_B = -0.682045
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.53
MIN_DISCOVERY_CLEARANCE_M = 100.0
MIN_CAND_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0


def _log(msg: str) -> None:
    print(msg, flush=True)


def _platt_prob(bf: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-40.0, min(40.0, PLATT_A * bf + PLATT_B))))


def _imagery_ok(img: Optional[np.ndarray], min_std: float = 8.0) -> bool:
    if img is None or img.size == 0:
        return False
    if float(_esri_placeholder_fraction(img)) > 0.0 or _is_esri_placeholder(img):
        return False
    if float(np.std(img.astype(np.float32))) < min_std:
        return False
    return True


def _in_partition(lat: float, lon: float) -> bool:
    return (MIN_LAT <= lat < MAX_LAT) and (MIN_LON <= lon < MAX_LON)


def load_prior_points() -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    all_pts: List[Tuple[float, float]] = []
    disc_pts: List[Tuple[float, float]] = []
    seen_all: set = set()
    seen_disc: set = set()

    def _add(target, seen, la, lo):
        if -90 <= la <= 90 and -180 <= lo <= 180:
            k = (round(la, 5), round(lo, 5))
            if k not in seen:
                seen.add(k)
                target.append((la, lo))

    def _walk(o, is_disc=False):
        if isinstance(o, list):
            for x in o:
                _walk(x, is_disc)
        elif isinstance(o, dict):
            if "lat" in o and "lon" in o:
                try:
                    la, lo = float(o["lat"]), float(o["lon"])
                    if 31.2 <= la <= 33.0 and 36.5 <= lo <= 38.6:
                        _add(all_pts, seen_all, la, lo)
                        if is_disc or o.get("redteam_status") in ("IRONCLAD_SURVIVOR", "SURVIVOR", "PASS"):
                            _add(disc_pts, seen_disc, la, lo)
                except Exception:
                    pass
            for v in o.values():
                if isinstance(v, (list, dict)):
                    _walk(v, is_disc)

    for p in sorted(DATA_DIR.glob("*.json")):
        if p.name.startswith("v65_"):
            continue
        is_disc = "final_survivors" in p.name
        try:
            _walk(json.loads(p.read_text(encoding="utf-8")), is_disc=is_disc)
        except Exception:
            pass
    return all_pts, disc_pts


def min_dist_m(lat: float, lon: float, pts: List[Tuple[float, float]]) -> float:
    if not pts:
        return 1e9
    return min(haversine_m(lat, lon, a, b) for a, b in pts)


def build_grid() -> List[Dict[str, Any]]:
    zones = []
    idx = 0
    for lat in np.arange(31.73, 32.33, 0.045):
        for lon in np.arange(36.97, 37.19, 0.042):
            idx += 1
            zones.append({
                "zone_id": f"W43A-{idx:03d}",
                "lat": round(float(lat), 5),
                "lon": round(float(lon), 5),
                "half_size_m": 450.0,
                "region": f"Harrat al-Sham - West Qattafi Apron {idx:02d}",
                "country": "Jordan",
            })
    return zones


def build_triage_sheets(cands: List[Dict[str, Any]]) -> List[Path]:
    TRIAGE_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    per_sheet = 6
    for s_idx in range(0, len(cands), per_sheet):
        batch = cands[s_idx : s_idx + per_sheet]
        out_p = TRIAGE_DIR / f"triage_sheet_{s_idx // per_sheet + 1:02d}.jpg"
        cols = 3
        rows = math.ceil(len(batch) / cols)
        fig = plt.figure(figsize=(15.0, 5.2 * rows), facecolor=BG_DARK)
        gs = gridspec.GridSpec(rows, cols, figure=fig, hspace=0.28, wspace=0.14, left=0.03, right=0.97, top=0.92, bottom=0.03)
        fig.suptitle(f"CHTHONOS v6.5 MENA Wave 43A Triage Sheet {s_idx // per_sheet + 1}", color=TEXT_PRIMARY, fontsize=13, fontweight="bold")
        for i, cand in enumerate(batch):
            ax = fig.add_subplot(gs[i // cols, i % cols])
            ax.set_facecolor(PANEL_BG)
            ax.set_xticks([])
            ax.set_yticks([])
            npz = load_patch_npz(PROJECT_ROOT / cand["tile_npz_path"])
            opt_rgb = npz.get("optical_rgb")
            opt_px, _ = _extract_patch_pixel_sizes(npz)
            if _is_valid_rgb(opt_rgb):
                zoom = _crop_center(_enhance_optical_rgb(opt_rgb), zoom_factor=2.2)
                ax.imshow(zoom, interpolation="nearest")
                _add_open_crosshair(ax, zoom.shape[0], zoom.shape[1], color=ACCENT_CYAN, gap_frac=0.25)
                _add_scale_bar(ax, zoom.shape[0], zoom.shape[1], opt_px)
            else:
                ax.text(0.5, 0.5, "NO OPTICAL", color=TEXT_MUTED, ha="center", va="center")
            sc = cand.get("scores", {})
            ax.set_title(
                f"{cand['candidate_id']} | {cand['morphology'].replace('_',' ')} ({cand['diameter_or_length_m']:.0f}m)\n"
                f"BF={sc['raw_log_bf']:.2f} P={sc['posterior_prob']:.3f} σ={sc['snr_sigma']:.1f} s={sc['radial_or_ortho_score']:.2f}",
                color=TEXT_PRIMARY, fontsize=8.5, fontweight="bold", pad=4, loc="left",
            )
        fig.savefig(out_p, dpi=140, facecolor=BG_DARK)
        plt.close(fig)
        paths.append(out_p)
        _log(f"  [TRIAGE] Saved {out_p.name} ({len(batch)} candidates)")
    return paths


def main() -> None:
    t0 = time.time()
    cal = load_frozen_gates()
    prior_pts, disc_pts = load_prior_points()
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    PLATES_DIR.mkdir(parents=True, exist_ok=True)

    _log(f"=== CHTHONOS v6.5 MENA Wave 43A (West Qattafi / Mafraq-Azraq Basalt Apron) ===")
    _log(f"Loaded {len(prior_pts)} prior screened pts and {len(disc_pts)} prior discoveries in Jordan bounds")

    pool = build_grid()
    _log(f"Probing {len(pool)} candidate grid points for {TARGET_TILES} crisp z=18 tiles...")

    def _probe(z):
        lat, lon = z["lat"], z["lon"]
        dist = min_dist_m(lat, lon, prior_pts)
        if dist < MIN_TILE_CLEARANCE_M:
            return None
        try:
            img, _ = fetch_esri_imagery(lat, lon, half_size_m=220.0, zoom=18, min_zoom=18, use_cache=True)
            if not _imagery_ok(img, min_std=10.0):
                return None
        except Exception:
            return None
        exg = _veg_exg_metric(img)
        grn = _estimate_green_crop_fraction(img)
        if exg > 0.008 or grn > 0.10:
            return None
        slope = 0.0
        try:
            dem, dm = fetch_cop_dem(lat, lon, half_size_m=300.0, res_m=30.0, use_cache=True)
            slope = _estimate_cop_dem_slope_deg(dem, dm, lat, lon)
        except Exception:
            pass
        if slope > 6.5:
            return None
        zo = dict(z)
        zo["img_std"] = round(float(np.std(img.astype(np.float32))), 2)
        zo["exg_mean"] = round(exg, 4)
        zo["slope_deg"] = round(slope, 2)
        zo["prior_dist_m"] = round(dist, 0)
        _log(f"  [OK] {z['zone_id']} std={zo['img_std']:5.1f} slp={slope:.2f} exg={exg:.4f} dist={dist:.0f}m ({lat:.4f},{lon:.4f})")
        return zo

    verified: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(_probe, pool):
            if res is not None and all(haversine_m(res["lat"], res["lon"], v["lat"], v["lon"]) >= MIN_TILE_CLEARANCE_M for v in verified):
                verified.append(res)
                if len(verified) >= TARGET_TILES:
                    break

    _log(f"Verified {len(verified)} virgin z=18 tiles!")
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
        "partition": f"{MIN_LAT} <= lat < {MAX_LAT} AND {MIN_LON} <= lon < {MAX_LON}",
        "zones": [],
    }

    def _run_one(z):
        lat, lon = z["lat"], z["lon"]
        half_m = float(z["half_size_m"])
        try:
            rgb, rgb_meta = fetch_esri_imagery(lat, lon, half_size_m=half_m, zoom=18, min_zoom=18, use_cache=True)
            if not _imagery_ok(rgb, min_std=8.0):
                return [], False, 0.0, 0, 0, 0, 0, 0, z
        except Exception as e:
            _log(f"  [ERR] {z['zone_id']}: {e}")
            return [], False, 0.0, 0, 0, 0, 0, 0, z

        sar_d = sar_m = None
        try:
            sar_d, sar_m = fetch_sentinel1_sar(lat, lon, half_size_m=half_m, res_m=10.0, n_scenes=2, use_cache=True)
        except Exception:
            pass
        cop_dem = cop_m = None
        try:
            cop_dem, cop_m = fetch_cop_dem(lat, lon, half_size_m=half_m + 180.0, res_m=30.0, use_cache=True)
        except Exception:
            pass

        pix_m = float(rgb_meta.get("pixel_size_m", 0.50))
        raw_cands = detect_arid_optical_structures(rgb, pix_m, rgb_meta, sar_dict=sar_d, sar_meta=sar_m, min_snr=3.4, max_candidates=16)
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
            if slp > 6.5:
                continue
            if float(c.get("radial_or_ortho_score", 0.0)) < IRONCLAD_MIN_SYM:
                continue
            if float(c.get("diameter_or_length_m", 0.0)) < 18.0:
                continue
            if float(c.get("plow_fft_score", 0.0)) > 0.48:
                continue
            if float(c.get("snr_sigma", 0.0)) < IRONCLAD_MIN_SNR:
                continue
            promising.append(c)

        promising.sort(key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.45 + 0.55 * float(c.get("radial_or_ortho_score", 0.0))), reverse=True)
        promising = promising[:3]

        out = []
        mk = kk = bg = 0
        for cand in promising:
            clat, clon = float(cand["lat"]), float(cand["lon"])
            diam_m = float(cand.get("diameter_or_length_m", 35.0))
            reg = vet_candidate_registries(clat, clon, radius_m=500.0, footprint_radius_m=max(42.0, min(75.0, diam_m * 0.65)), known_match_threshold_m=150.0, use_cache=True)
            if reg.get("osm_modern_kill"):
                mk += 1
                continue
            if reg.get("novelty_status") in ("KNOWN_MONUMENT", "KNOWN_REGISTRY_MATCH"):
                kk += 1
                continue

            patch_half_m = max(130.0, min(200.0, diam_m * 2.2))
            try:
                opt_rgb, opt_meta = fetch_esri_imagery(clat, clon, half_size_m=patch_half_m, zoom=18, min_zoom=18, use_cache=True)
                if not _imagery_ok(opt_rgb, min_std=5.0):
                    continue
            except Exception:
                continue

            if _veg_exg_metric(opt_rgb) > 0.008 or _estimate_green_crop_fraction(opt_rgb) > 0.10:
                continue

            scores = score_candidate(cand, s2_features=None, sar_features=cand.get("meta_features", {}), registry_vetting=reg, canopy_occluded=False, calibration_params=cal)
            raw_bf = float(scores["raw_log_bf"])
            post_p = round(_platt_prob(raw_bf), 6)
            scores["posterior_prob"] = post_p
            if raw_bf < IRONCLAD_MIN_BF or post_p < IRONCLAD_MIN_PROB:
                bg += 1
                continue

            opt_px = float(opt_meta.get("pixel_size_m", 0.50))
            fp = measure_optical_footprint(opt_rgb, opt_px)
            w_m = float(fp.get("width_m", diam_m * 0.78)) if isinstance(fp, dict) else round(diam_m * 0.78, 1)
            l_m = float(fp.get("length_m", diam_m)) if isinstance(fp, dict) else round(diam_m, 1)

            sar_patch = None
            if isinstance(sar_d, dict) and sar_d.get("vv") is not None:
                sar_patch = _crop_centered_2d(sar_d["vv"], sar_m, clat, clon, half_size_m=patch_half_m)
            dem_patch = _crop_centered_2d(cop_dem, cop_m, clat, clon, half_size_m=patch_half_m + 60.0) if cop_dem is not None else None

            out.append({
                "zone_id": z["zone_id"],
                "theater": "MENA_ARID",
                "country": "Jordan",
                "region": z["region"],
                "wave": WAVE_TAG,
                "lat": round(clat, 6),
                "lon": round(clon, 6),
                "morphology": cand.get("morphology", "arid_stone_enclosure"),
                "detector_template_m": round(diam_m, 1),
                "diameter_or_length_m": round(max(diam_m, l_m), 1),
                "width_m": round(max(10.0, w_m), 1),
                "relief_amplitude_cm": None,
                "canopy_occluded": False,
                "mean_slope_deg": round(float(cand.get("mean_slope_deg", 0.0)), 2),
                "data_sources": ["Esri_World_Imagery_z18", "Sentinel1_RTC", "Copernicus_30m_DEM"],
                "scores": scores,
                "registry_vetting": _clean_registry_block(reg),
                "redteam_status": "PENDING",
                "_opt_rgb": opt_rgb,
                "_opt_px": opt_px,
                "_sar_patch": sar_patch,
                "_dem_patch": dem_patch,
            })

        return out, True, (2 * half_m / 1000.0) ** 2, len(raw_cands), len(promising), mk, kk, bg, z

    all_cands = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for out, ok, area, nr, np_, mk, kk, bg, z in ex.map(_run_one, verified):
            if ok:
                stats["tiles_ok"] += 1
                stats["area_km2"] = round(stats["area_km2"] + area, 4)
                stats["raw_detections"] += nr
                stats["passed_geom_slope_filter"] += np_
                stats["auto_killed_modern"] += mk
                stats["auto_killed_known"] += kk
                stats["below_ironclad_gate"] += bg
                stats["zones"].append(z)
                all_cands.extend(out)
                _log(f"  [TILE] {z['zone_id']} ok | raw={nr} prom={np_} kept={len(out)} (mod={mk} known={kk} lowBF={bg})")

    stats["tier1_ironclad_pool"] = len(all_cands)
    all_cands.sort(key=lambda c: float(c["scores"]["raw_log_bf"]), reverse=True)

    # Deduplicate >= 150 m within this wave
    final_cands = []
    for c in all_cands:
        if all(haversine_m(c["lat"], c["lon"], k["lat"], k["lon"]) >= 150.0 for k in final_cands):
            final_cands.append(c)
        if len(final_cands) >= CANDIDATE_CAP:
            break

    saved_records = []
    for i, c in enumerate(final_cands):
        cid = f"CHT-MENA-{ID_START + i}"
        opt_rgb = c.pop("_opt_rgb")
        opt_px = c.pop("_opt_px")
        sar_p = c.pop("_sar_patch")
        dem_p = c.pop("_dem_patch")
        c["candidate_id"] = cid
        npz_path = PATCHES_DIR / f"{cid}.npz"
        plate_path = PLATES_DIR / f"{cid}.jpg"
        np.savez_compressed(
            npz_path,
            optical_rgb=opt_rgb,
            optical_pixel_size_m=np.array([opt_px], dtype=np.float32),
            lidar_pixel_size_m=np.array([opt_px], dtype=np.float32),
            sar_vv=sar_p if sar_p is not None else np.array([], dtype=np.float32),
            cop_dem=dem_p if dem_p is not None else np.array([], dtype=np.float32),
        )
        c["tile_npz_path"] = str(npz_path.relative_to(PROJECT_ROOT))
        c["plate_path"] = str(plate_path.relative_to(PROJECT_ROOT))
        try:
            render_candidate_plate(c, npz_path, plate_path)
        except Exception as e:
            _log(f"  [PLATE WARN] {cid}: {e}")
        saved_records.append(c)

    stats["final_ironclad_candidates"] = len(saved_records)
    stats["elapsed_s"] = round(time.time() - t0, 1)

    OUT_CANDS_JSON.write_text(json.dumps({
        "wave": WAVE_TAG,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(saved_records),
        "candidates": saved_records,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    OUT_STATS_JSON.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")

    if saved_records:
        build_triage_sheets(saved_records)

    _log(f"\n=== WAVE 43A COMPLETE in {stats['elapsed_s']:.1f}s ===")
    _log(f"Tiles OK: {stats['tiles_ok']} ({stats['area_km2']:.2f} km²) | Raw: {stats['raw_detections']} | Ironclad Pool: {stats['tier1_ironclad_pool']} | Exported: {len(saved_records)}")


if __name__ == "__main__":
    main()
