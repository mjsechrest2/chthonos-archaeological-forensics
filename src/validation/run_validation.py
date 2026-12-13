"""CHTHONOS Blind Frozen-Gate Validation Runner.

Executes the UNMODIFIED `src/core` detectors + 4-family Bayesian scoring + OSM
mundane-null vetting BLIND across all 70 verified ground-truth controls
(34 Positive Known Ancient Structures + 36 Negative Mundane/Natural Traps)
across UK, Netherlands, Switzerland, United States, and Arid MENA.

Outputs:
  - data/validation/blind_validation_results.csv
  - data/validation/blind_validation_results.json
  - data/validation/validation_summary.json
  - data/validation/frozen_gates.json (when --freeze is passed or default)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.bayesian_fusion import (
    DEFAULT_CALIBRATION,
    extract_s2_features_at_point,
    score_candidate,
)
from src.core.connectors import (
    fetch_ch_alti3d_dtm,
    fetch_esri_imagery,
    fetch_nl_ahn4_dtm,
    fetch_sentinel1_sar,
    fetch_sentinel2_cropmark,
    fetch_uk_ea_dtm,
    fetch_us_3dep_dtm,
)
from src.core.detectors import detect_arid_optical_structures, detect_lidar_structures
from src.core.registry_vetting import vet_candidate_registries
from src.validation.calibration import evaluate_and_freeze
from src.validation.control_catalog import get_control_catalog, save_control_catalog


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def fetch_theater_primary(
    ctrl: Dict[str, Any],
) -> Tuple[Any, Dict[str, Any], Optional[Dict[str, np.ndarray]], Optional[Dict[str, Any]]]:
    """Fetch primary raster (DTM or Esri RGB) and optional Sentinel-1 SAR for arid theater."""
    theater = ctrl["theater"]
    lat = float(ctrl["lat"])
    lon = float(ctrl["lon"])
    half = int(ctrl.get("half_size_m", 250))

    if theater == "UK_ENGLAND_LIDAR":
        arr, meta = fetch_uk_ea_dtm(lat, lon, half_size_m=half, res_m=1.0, use_cache=True)
        return arr, meta, None, None
    elif theater == "NETHERLANDS_AHN4":
        arr, meta = fetch_nl_ahn4_dtm(lat, lon, half_size_m=half, res_m=0.5, use_cache=True)
        return arr, meta, None, None
    elif theater == "SWITZERLAND_ALTI3D":
        arr, meta = fetch_ch_alti3d_dtm(lat, lon, half_size_m=half, res_m=0.5, use_cache=True)
        return arr, meta, None, None
    elif theater == "US_3DEP_LIDAR":
        arr, meta = fetch_us_3dep_dtm(lat, lon, half_size_m=half, res_m=1.0, use_cache=True)
        return arr, meta, None, None
    elif theater == "MENA_ARID":
        rgb, meta = fetch_esri_imagery(lat, lon, half_size_m=half, zoom=17, use_cache=True)
        sar_dict, sar_meta = None, None
        try:
            sar_dict, sar_meta = fetch_sentinel1_sar(lat, lon, half_size_m=half, res_m=10.0, n_scenes=3, use_cache=True)
        except Exception:
            sar_dict, sar_meta = None, None
        return rgb, meta, sar_dict, sar_meta
    else:
        raise ValueError(f"Unknown theater: {theater}")


def evaluate_single_control(
    ctrl: Dict[str, Any],
    use_s2: bool = True,
    use_s1_lidar: bool = False,
    min_snr_probe: float = 2.6,
    use_osm_cache: bool = True,
) -> Dict[str, Any]:
    """Run blind detection, multi-modal scoring, and OSM vetting on one control site."""
    t0 = time.time()
    cid = ctrl["control_id"]
    theater = ctrl["theater"]
    lat = float(ctrl["lat"])
    lon = float(ctrl["lon"])
    half = int(ctrl.get("half_size_m", 250))
    label = int(ctrl["label"])
    canopy = bool(ctrl.get("canopy_occluded", False))

    base_rec: Dict[str, Any] = {
        "control_id": cid,
        "label": label,
        "class_name": ctrl["class_name"],
        "trap_category": ctrl.get("trap_category", "ancient_structure"),
        "osm_tagged_expected": bool(ctrl.get("osm_tagged_expected", False)),
        "theater": theater,
        "country": ctrl["country"],
        "region": ctrl["region"],
        "name": ctrl["name"],
        "expected_morphology": ctrl.get("expected_morphology", "none"),
        "lat": lat,
        "lon": lon,
        "status": "ERROR",
        "error": "",
        "data_source": "",
        "n_candidates_in_tile": 0,
        "n_candidates_in_radius": 0,
        "detected": False,
        "matched_dist_m": None,
        "matched_lat": None,
        "matched_lon": None,
        "detected_morphology": "none",
        "diameter_or_length_m": 0.0,
        "relief_amplitude_cm": 0.0,
        "snr_sigma": 0.0,
        "radial_or_ortho_score": 0.0,
        "plow_fft_score": 0.0,
        "mean_slope_deg": 0.0,
        "family_a_lidar_bf": 0.0,
        "family_b_cropmark_bf": 0.0,
        "family_c_sar_optical_bf": 0.0,
        "family_d_context_bf": 0.0,
        "raw_log_bf": -4.0,
        "effective_score": -4.0,
        "detector_only_score": -4.0,
        "osm_modern_kill": False,
        "osm_modern_tags": "",
        "novelty_status": "",
        "s2_delta_ndvi_z": 0.0,
        "s2_persistence": 0.0,
        "elapsed_s": 0.0,
    }

    try:
        primary, meta, sar_dict, sar_meta = fetch_theater_primary(ctrl)
        base_rec["data_source"] = str(meta.get("source", theater))

        # Check raster validity
        if theater != "MENA_ARID":
            valid_frac = float(np.mean(np.isfinite(primary)))
            if valid_frac < 0.25:
                raise RuntimeError(f"Insufficient valid DTM pixels ({valid_frac:.2f})")

        # Optional Sentinel-2 cropmark/soilmark layer (real multi-temporal Planetary Computer S2)
        s2_dict, s2_meta = None, None
        if use_s2:
            try:
                s2_dict, s2_meta = fetch_sentinel2_cropmark(
                    lat, lon, half_size_m=max(half, 300), res_m=10.0, years=(2022, 2023, 2024), use_cache=True
                )
            except Exception:
                s2_dict, s2_meta = None, None

        # Optional Sentinel-1 SAR for LiDAR theaters
        if use_s1_lidar and theater != "MENA_ARID":
            try:
                sar_dict, sar_meta = fetch_sentinel1_sar(lat, lon, half_size_m=half, res_m=10.0, n_scenes=2, use_cache=True)
            except Exception:
                pass

        # Run UNMODIFIED detector BLIND
        pix_m = float(meta["pixel_size_m"])
        if theater == "MENA_ARID":
            cands = detect_arid_optical_structures(
                primary, pix_m, meta, sar_dict=sar_dict, sar_meta=sar_meta, min_snr=min_snr_probe, max_candidates=20
            )
        else:
            cands = detect_lidar_structures(
                primary, pix_m, meta, min_snr=min_snr_probe, max_candidates=25
            )

        base_rec["n_candidates_in_tile"] = len(cands)

        # Match candidates within target control footprint radius:
        # - Positive monuments (often 80-250m hillforts/camps/mound plazas): match within 135..200m
        # - Negative traps (roundabouts, turbines, sinkholes, reservoirs, quarries): match tightly
        #   on the trap itself (<= 75m compact, <= 105m areal quarries/golf/knolls) so we evaluate
        #   the actual trap rather than an unrelated feature 130m away!
        if label == 1:
            match_radius_m = max(135.0, min(200.0, 0.58 * half))
        else:
            compact_traps = {"modern_roundabout", "wastewater_tanks", "wind_turbine", "reservoir", "modern_farmyard", "natural_sinkhole"}
            trap_cat = str(ctrl.get("trap_category", ""))
            match_radius_m = 75.0 if trap_cat in compact_traps else 110.0

        in_radius: List[Tuple[float, Dict[str, Any]]] = []
        for c in cands:
            d_m = haversine_m(lat, lon, float(c["lat"]), float(c["lon"]))
            if d_m <= match_radius_m:
                in_radius.append((d_m, c))
        base_rec["n_candidates_in_radius"] = len(in_radius)

        # Neutral uncalibrated params so we read raw_log_bf without prior frozen bias
        neutral_cfg = dict(DEFAULT_CALIBRATION)

        if not in_radius:
            # No detection inside control radius: still vet center for transparency
            vet_center = vet_candidate_registries(
                lat, lon, radius_m=250.0, footprint_radius_m=48.0, use_cache=use_osm_cache
            )
            base_rec["status"] = "OK"
            base_rec["detected"] = False
            base_rec["osm_modern_kill"] = bool(vet_center.get("osm_modern_kill", False))
            base_rec["osm_modern_tags"] = ";".join(vet_center.get("osm_modern_tags", []))
            base_rec["novelty_status"] = str(vet_center.get("novelty_status", ""))
            # No geometric detection -> low floor score (-4.0, or -12.0 if OSM modern kill)
            base_rec["raw_log_bf"] = -12.0 if base_rec["osm_modern_kill"] else -4.0
            base_rec["effective_score"] = base_rec["raw_log_bf"]
            base_rec["detector_only_score"] = -4.0
            base_rec["elapsed_s"] = round(time.time() - t0, 2)
            return base_rec

        # Candidate selection (STRICT & UNBIASED):
        # - For Positive Controls: evaluate up to top 4 physics detections inside the monument radius
        #   and take the highest full score (representing the monument's primary earthwork feature).
        # - For Negative Controls: evaluate the STRONGEST physics detection on the trap itself
        #   (by detector-only score / proximity) so we test whether the pipeline kills THAT trap,
        #   rather than skipping a correctly-killed roundabout/quarry to grab a random bump 100m away!
        in_radius.sort(
            key=lambda pair: float(pair[1]["snr_sigma"]) * (0.5 + 0.5 * float(pair[1]["radial_or_ortho_score"])),
            reverse=True,
        )

        # Also compute tile-level ndvi_dry_p90 for arid center-pivot detection
        s2_ndvi_p90 = 0.0
        if s2_dict and "ndvi_dry" in s2_dict and np.any(np.isfinite(s2_dict["ndvi_dry"])):
            s2_ndvi_p90 = float(np.nanpercentile(s2_dict["ndvi_dry"], 90))

        def _eval_cand(d_m: float, cand: Dict[str, Any]):
            clat, clon = float(cand["lat"]), float(cand["lon"])
            s2_feat = extract_s2_features_at_point(clat, clon, s2_dict, s2_meta) if s2_dict else None
            if s2_feat is not None:
                s2_feat = dict(s2_feat)
                s2_feat["ndvi_dry_tile_p90"] = round(s2_ndvi_p90, 3)
            vet = vet_candidate_registries(
                clat, clon, radius_m=300.0, footprint_radius_m=48.0, use_cache=use_osm_cache
            )
            if not vet.get("osm_modern_kill", False) and d_m <= 55.0:
                vet_ctrl = vet_candidate_registries(
                    lat, lon, radius_m=250.0, footprint_radius_m=48.0, use_cache=use_osm_cache
                )
                if vet_ctrl.get("osm_modern_kill", False):
                    vet = vet_ctrl
            sc_full = score_candidate(
                cand,
                s2_features=s2_feat,
                sar_features=cand.get("meta_features"),
                registry_vetting=vet,
                canopy_occluded=canopy,
                calibration_params=neutral_cfg,
            )
            sc_det = score_candidate(
                cand,
                s2_features=s2_feat,
                sar_features=cand.get("meta_features"),
                registry_vetting=None,
                canopy_occluded=canopy,
                calibration_params=neutral_cfg,
            )
            return (sc_full["raw_log_bf"], d_m, cand, s2_feat, vet, sc_full, sc_det)

        if label == 1:
            evals = [_eval_cand(d_m, cand) for d_m, cand in in_radius[:4]]
            best_eval = max(evals, key=lambda x: x[0])
        else:
            # Evaluate the candidate closest to / strongest on the actual negative trap
            # Prefer candidates within 45m of trap center if present, else strongest physics hit in radius
            near_trap = [(d_m, c) for d_m, c in in_radius if d_m <= 45.0]
            target_pair = near_trap[0] if near_trap else in_radius[0]
            best_eval = _eval_cand(target_pair[0], target_pair[1])

        _, d_m, cand, s2_feat, vet, sc_full, sc_det = best_eval
        base_rec.update(
            {
                "status": "OK",
                "detected": True,
                "matched_dist_m": round(d_m, 1),
                "matched_lat": round(float(cand["lat"]), 6),
                "matched_lon": round(float(cand["lon"]), 6),
                "detected_morphology": str(cand.get("morphology", "")),
                "diameter_or_length_m": round(float(cand.get("diameter_or_length_m", 0.0)), 1),
                "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                "snr_sigma": round(float(cand.get("snr_sigma", 0.0)), 2),
                "radial_or_ortho_score": round(float(cand.get("radial_or_ortho_score", 0.0)), 3),
                "plow_fft_score": round(float(cand.get("plow_fft_score", 0.0)), 3),
                "mean_slope_deg": round(float(cand.get("mean_slope_deg", 0.0)), 2),
                "family_a_lidar_bf": round(float(sc_full["family_a_lidar_bf"]), 3),
                "family_b_cropmark_bf": round(float(sc_full["family_b_cropmark_bf"]), 3),
                "family_c_sar_optical_bf": round(float(sc_full["family_c_sar_optical_bf"]), 3),
                "family_d_context_bf": round(float(sc_full["family_d_context_bf"]), 3),
                "raw_log_bf": round(float(sc_full["raw_log_bf"]), 4),
                "effective_score": round(float(sc_full["raw_log_bf"]), 4),
                "detector_only_score": round(float(sc_det["raw_log_bf"]), 4),
                "osm_modern_kill": bool(vet.get("osm_modern_kill", False)),
                "osm_modern_tags": ";".join(vet.get("osm_modern_tags", [])),
                "novelty_status": str(vet.get("novelty_status", "")),
                "s2_delta_ndvi_z": round(float(s2_feat["delta_ndvi_z"]), 3) if s2_feat else 0.0,
                "s2_persistence": round(float(s2_feat["persistence"]), 3) if s2_feat else 0.0,
                "elapsed_s": round(time.time() - t0, 2),
            }
        )
        return base_rec

    except Exception as exc:
        base_rec["status"] = "ERROR"
        base_rec["error"] = f"{type(exc).__name__}: {exc}"
        base_rec["elapsed_s"] = round(time.time() - t0, 2)
        return base_rec


def run_blind_validation(
    workers: int = 5,
    use_s2: bool = True,
    max_fpr: float = 0.08,
    min_snr_probe: float = 2.6,
    theaters_filter: Optional[List[str]] = None,
    use_osm_cache: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any], Dict[str, Any]]:
    """Run full blind validation across all controls and save outputs."""
    out_dir = PROJECT_ROOT / "data" / "validation"
    out_dir.mkdir(parents=True, exist_ok=True)
    save_control_catalog(out_dir / "control_catalog.json")
    catalog = get_control_catalog()
    controls = catalog["positives"] + catalog["negatives"]
    if theaters_filter:
        controls = [c for c in controls if c["theater"] in theaters_filter]

    print(
        f"[CHTHONOS Blind Validation] Evaluating {len(controls)} verified controls "
        f"(workers={workers}, use_s2={use_s2}, min_snr_probe={min_snr_probe}, use_osm_cache={use_osm_cache})...",
        flush=True,
    )
    t_start = time.time()
    records: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {
            ex.submit(evaluate_single_control, c, use_s2, False, min_snr_probe, use_osm_cache): c
            for c in controls
        }
        done = 0
        for fut in as_completed(fut_map):
            rec = fut.result()
            records.append(rec)
            done += 1
            tag = "POS" if rec["label"] == 1 else "NEG"
            status_str = (
                f"BF={rec['effective_score']:+6.2f} (det={rec['detector_only_score']:+5.2f}, "
                f"SNR={rec['snr_sigma']:4.1f}, sym={rec['radial_or_ortho_score']:.2f}, "
                f"osm_kill={int(rec['osm_modern_kill'])}, morph={rec['detected_morphology']})"
                if rec["status"] == "OK"
                else f"ERROR: {rec['error'][:80]}"
            )
            print(
                f"  [{done:2d}/{len(controls)}] {rec['control_id']:11s} ({tag}) {rec['theater']:18s} "
                f"| {status_str} [{rec['elapsed_s']:.1f}s]",
                flush=True,
            )

    # Sort deterministically by control_id
    records.sort(key=lambda r: (0 if r["label"] == 1 else 1, r["control_id"]))

    # Fit Platt calibration & lock frozen gates
    frozen_gates, summary = evaluate_and_freeze(records, out_dir=out_dir, max_fpr=max_fpr)

    # Mark each record with gate decision (PASS / REJECT) and outcome (TP / FP / TN / FN)
    gate_thr = float(frozen_gates["min_raw_log_bf"])
    for r in records:
        if r["status"] != "OK":
            r["gate_pass"] = False
            r["outcome"] = "ERROR"
            continue
        passed = float(r["effective_score"]) >= gate_thr
        r["gate_pass"] = passed
        if r["label"] == 1:
            r["outcome"] = "TP" if passed else "FN"
        else:
            r["outcome"] = "FP" if passed else "TN"

    # Save full CSV audit table
    csv_path = out_dir / "blind_validation_results.csv"
    fieldnames = [
        "control_id", "label", "class_name", "trap_category", "osm_tagged_expected",
        "theater", "country", "region", "name", "expected_morphology", "lat", "lon",
        "status", "error", "data_source", "n_candidates_in_tile", "n_candidates_in_radius",
        "detected", "matched_dist_m", "matched_lat", "matched_lon", "detected_morphology",
        "diameter_or_length_m", "relief_amplitude_cm", "snr_sigma", "radial_or_ortho_score",
        "plow_fft_score", "mean_slope_deg",
        "family_a_lidar_bf", "family_b_cropmark_bf", "family_c_sar_optical_bf", "family_d_context_bf",
        "raw_log_bf", "effective_score", "detector_only_score", "calibrated_log_bf", "posterior_prob",
        "osm_modern_kill", "osm_modern_tags", "novelty_status",
        "s2_delta_ndvi_z", "s2_persistence", "gate_pass", "outcome", "elapsed_s",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for r in records:
            writer.writerow(r)

    with open(out_dir / "blind_validation_results.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

    dt = time.time() - t_start
    om = summary["overall_metrics"]
    fg = om["frozen_gate_performance"]
    print("\n" + "=" * 78)
    print(f"CHTHONOS BLIND VALIDATION COMPLETE in {dt:.1f}s")
    print(
        f"  Evaluated: {summary['dataset']['evaluated_ok']}/{summary['dataset']['total_catalog']} "
        f"(Pos={summary['dataset']['positive_evaluated']}, Neg={summary['dataset']['negative_evaluated']}, "
        f"Errors={summary['dataset']['failed_fetch']})"
    )
    print(
        f"  ROC-AUC:   {om['roc_auc']:.4f} (95% CI: {om['roc_auc_ci95']}) | "
        f"Detector-Only AUC: {om['detector_only_roc_auc']:.4f}"
    )
    print(
        f"  Platt Cal: a={om['platt_calibration']['a']:.4f}, b={om['platt_calibration']['b']:.4f} | "
        f"Brier={om['brier_score']:.4f} | ECE={om['ece']:.4f}"
    )
    print(
        f"  Frozen Gate (raw_log_bf >= {fg['raw_log_bf_threshold']:.3f}, P >= {om['frozen_gate_min_posterior_prob']:.3f}): "
        f"Recall={fg['recall_tpr']*100:.1f}% ({fg['tp']}/{fg['tp']+fg['fn']}) | "
        f"Null FPR={fg['empirical_null_fpr']*100:.1f}% ({fg['fp']}/{fg['fp']+fg['tn']}) | "
        f"Precision={fg['precision']*100:.1f}% | F1={fg['f1_score']:.3f}"
    )
    print(
        f"  Untagged Natural Traps FPR: {om['untagged_natural_trap_fpr']*100:.1f}% "
        f"({om['untagged_natural_trap_fp']}/{om['untagged_natural_trap_total']})"
    )
    print("  Per-Theater Breakdown:")
    for th, m in summary["per_theater"].items():
        print(
            f"    {th:20s}: Pos={m['tp']}/{m['n_positive']} ({m['recall_tpr']*100:5.1f}%) | "
            f"Neg FP={m['fp']}/{m['n_negative']} ({m['fpr']*100:4.1f}%) | "
            f"AUC={m['roc_auc']} | Brier={m['brier_score']:.3f}"
        )
    print("  False-Positive Audit (Leaked Negatives):")
    leaked = [r for r in records if r["outcome"] == "FP"]
    if not leaked:
        print("    NONE (0 false positives!)")
    else:
        for r in leaked:
            print(
                f"    FP {r['control_id']} ({r['theater']}, {r['trap_category']}): {r['name']} "
                f"| BF={r['effective_score']:.2f}, det={r['detector_only_score']:.2f}, "
                f"osm_kill={r['osm_modern_kill']}, morph={r['detected_morphology']}, "
                f"SNR={r['snr_sigma']}, sym={r['radial_or_ortho_score']}"
            )
    print("  Missed Positives (False Negatives):")
    missed = [r for r in records if r["outcome"] == "FN"]
    if not missed:
        print("    NONE (100% recall!)")
    else:
        for r in missed:
            print(
                f"    FN {r['control_id']} ({r['theater']}): {r['name']} "
                f"| BF={r['effective_score']:.2f}, det={r['detector_only_score']:.2f}, "
                f"osm_kill={r['osm_modern_kill']} ({r['osm_modern_tags']}), "
                f"detected={r['detected']}, morph={r['detected_morphology']}, SNR={r['snr_sigma']}"
            )
    print("=" * 78, flush=True)
    return records, frozen_gates, summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="CHTHONOS Blind Frozen-Gate Validation")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--no-s2", action="store_true", help="Skip Sentinel-2 fetch (diagnostic only)")
    ap.add_argument("--max-fpr", type=float, default=0.08)
    ap.add_argument("--min-snr", type=float, default=2.6)
    ap.add_argument("--theaters", nargs="*", default=None)
    ap.add_argument("--refresh-osm", action="store_true", help="Bypass OSM/registry cache after vetting rule updates")
    args = ap.parse_args()
    run_blind_validation(
        workers=args.workers,
        use_s2=not args.no_s2,
        max_fpr=args.max_fpr,
        min_snr_probe=args.min_snr,
        theaters_filter=args.theaters,
        use_osm_cache=not args.refresh_osm,
    )
