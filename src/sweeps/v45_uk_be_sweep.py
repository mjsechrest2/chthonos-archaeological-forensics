"""CHTHONOS v4.5 ("Operation Beyond Thousand") — UK & Belgium Sub-Canopy LiDAR Wave 23 Sweep.

Agent 3 — UK England EA 1.0m & Belgium Flanders DHMV II 1.0m:
  - 14 fresh UK England EA 1.0m tiles (`UK_ENGLAND_LIDAR`, IDs `CHT-UK-1501..`):
      New Forest (3), Hampshire (3), Sussex (3), Dorset (3), Surrey (2)
  - 10 fresh Belgium Flanders DHMV II 1.0m tiles (`BELGIUM_FLANDERS_DHMV`, IDs `CHT-BE-1001..`):
      Kempen (3), Limburg (3), Haspengouw (2), Voeren (2)

Clearance enforcement:
  - >= 1,000 m from ALL prior screened UK/BE tile/candidate coordinates in `data/processed/*.json`
  - >= 100 m from ALL 104 existing discoveries in `data/processed/chthonos_final_survivors.json`

Morphometry & elongation pre-vetting:
  - Integrates BOTH `measure_lidar_footprint` AND the fixed token-boundary
    `check_elongation_flag` from `src.core`
  - Flags elongated non-linear anomalies (`aspect_ratio > 3.5`, exempting linear morphologies)
  - Logs exact Stage-1 and final elongation filter catches.

Locked frozen gates & Platt calibration (`data/validation/frozen_gates.json`):
  - Always passes FULL `gates` dict to `score_candidate(..., calibration_params=gates)`
  - Tier-1 Ironclad: `raw_log_bf >= 12.0855`, `posterior_prob >= 0.7646`, `snr_sigma >= 3.5`,
    `radial_or_ortho_score >= 0.51`, `osm_modern_kill == False`, `UNCHARTED_CANDIDATE`.
  - Tier-2 Visual Priority: `raw_log_bf >= 8.6925`, `posterior_prob >= 0.6583`, `snr_sigma >= 2.5`,
    `osm_modern_kill == False`.

Strict ownership:
  - src/sweeps/v45_uk_be_sweep.py
  - data/processed/v45_uk_be_portal_stats.json
  - data/processed/v45_uk_be_candidates.json
  - data/processed/v45_uk_be_verdicts.json
  - data/processed/v45_ukbe_patches/
  - data/processed/v45_ukbe_plates/
"""

from __future__ import annotations

import json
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
    check_elongation_flag,
    compute_slrm,
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
    extract_s2_features_at_point,
    fetch_be_flanders_dtm,
    fetch_sentinel2_cropmark,
    fetch_uk_ea_dtm,
    load_frozen_gates,
    measure_lidar_footprint,
    score_candidate,
    vet_candidate_registries,
)
from src.core.registry_vetting import haversine_m
from src.theaters.global_sweep import _clean_registry_block
from src.theaters.v21_deep_eu_sweep import (
    _compute_canopy_metrics,
    _crop_s2_patch,
    _extract_lidar_patch,
    _fetch_candidate_optical,
)
from src.vetting.plate_generator import render_candidate_plate

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "v45_ukbe_patches"
PLATES_DIR = DATA_DIR / "v45_ukbe_plates"
OUT_CANDS_JSON = DATA_DIR / "v45_uk_be_candidates.json"
OUT_STATS_JSON = DATA_DIR / "v45_uk_be_portal_stats.json"
OUT_VERDICTS_JSON = DATA_DIR / "v45_uk_be_verdicts.json"
SURVIVORS_JSON = DATA_DIR / "chthonos_final_survivors.json"

WAVE_TAG = "v4.5_operation_beyond_thousand_uk_be"

# Locked frozen gates
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51

TIER2_MIN_BF = 8.6925
TIER2_MIN_PROB = 0.6583
TIER2_MIN_SNR = 2.5

ELONGATION_THRESHOLD = 3.5
MIN_TILE_CLEARANCE_M = 1000.0
MIN_SURVIVOR_CLEARANCE_M = 100.0
INTRA_WAVE_DEDUP_M = 120.0

# Caps per theater (keep all strong candidates for strict visual Red-Team inspection)
MAX_CANDS_UK = 14
MAX_CANDS_BE = 12

# Collision-free ID namespaces
UK_ID_START = 1501
BE_ID_START = 1001


# 14 fresh UK England EA 1.0m ancient woodland zones
# (New Forest, Hampshire, Sussex, Dorset, Surrey)
UK_ZONES: List[Dict[str, Any]] = [
    # New Forest (3)
    {"zone_id": "V45-UK-01", "region": "New Forest", "name": "Mark Ash Wood", "lat": 50.8730, "lon": -1.6120},
    {"zone_id": "V45-UK-02", "region": "New Forest", "name": "Slufters Inclosure", "lat": 50.8850, "lon": -1.6850},
    {"zone_id": "V45-UK-03", "region": "New Forest", "name": "Broomy Inclosure", "lat": 50.8920, "lon": -1.7320},
    # Hampshire (3)
    {"zone_id": "V45-UK-04", "region": "Hampshire", "name": "Pamber Forest Silchester", "lat": 51.3480, "lon": -1.1150},
    {"zone_id": "V45-UK-05", "region": "Hampshire", "name": "Micheldever Wood", "lat": 51.1240, "lon": -1.2420},
    {"zone_id": "V45-UK-06", "region": "Hampshire", "name": "Alice Holt Forest", "lat": 51.1780, "lon": -0.8480},
    # Sussex (3)
    {"zone_id": "V45-UK-07", "region": "Sussex", "name": "Slindon Estate Woods", "lat": 50.8780, "lon": -0.6480},
    {"zone_id": "V45-UK-08", "region": "Sussex", "name": "St Leonards Forest", "lat": 51.0550, "lon": -0.2550},
    {"zone_id": "V45-UK-09", "region": "Sussex", "name": "Bedgebury Pinetum Fringe", "lat": 51.0720, "lon": 0.4520},
    # Dorset (3)
    {"zone_id": "V45-UK-10", "region": "Dorset", "name": "Moreton Forest Dorset", "lat": 50.7080, "lon": -2.2680},
    {"zone_id": "V45-UK-11", "region": "Dorset", "name": "Hurn Forest Ringwood", "lat": 50.7980, "lon": -1.8250},
    {"zone_id": "V45-UK-12", "region": "Dorset", "name": "Puddletown Forest", "lat": 50.7420, "lon": -2.3520},
    # Surrey (2)
    {"zone_id": "V45-UK-13", "region": "Surrey", "name": "Winterfold Forest Hurtwood", "lat": 51.1820, "lon": -0.4980},
    {"zone_id": "V45-UK-14", "region": "Surrey", "name": "Frensham Common Woods", "lat": 51.1580, "lon": -0.7880},
]

# 10 fresh Belgium Flanders DHMV II 1.0m woodland zones
# (Kempen, Limburg, Haspengouw, Voeren)
BE_ZONES: List[Dict[str, Any]] = [
    # Kempen (3)
    {"zone_id": "V45-BE-01", "region": "Kempen", "name": "Kasterlee Lichtaart Bos", "lat": 51.2420, "lon": 4.8920},
    {"zone_id": "V45-BE-02", "region": "Kempen", "name": "Ravels Boswachterij", "lat": 51.3920, "lon": 4.9620},
    {"zone_id": "V45-BE-03", "region": "Kempen", "name": "Brasschaat De Inslag", "lat": 51.3080, "lon": 4.5250},
    # Limburg (3)
    {"zone_id": "V45-BE-04", "region": "Limburg", "name": "Gruitrode Solterheide", "lat": 51.0980, "lon": 5.6120},
    {"zone_id": "V45-BE-05", "region": "Limburg", "name": "Lommelse Sahara Woods", "lat": 51.2580, "lon": 5.2920},
    {"zone_id": "V45-BE-06", "region": "Limburg", "name": "Zutendaal Hoge Kempen", "lat": 50.9420, "lon": 5.5980},
    # Haspengouw (2)
    {"zone_id": "V45-BE-07", "region": "Haspengouw", "name": "Wellen Kortessem Woods", "lat": 50.8380, "lon": 5.3720},
    {"zone_id": "V45-BE-08", "region": "Haspengouw", "name": "Borgloon Kolmontbos", "lat": 50.7950, "lon": 5.4120},
    # Voeren (2)
    {"zone_id": "V45-BE-09", "region": "Voeren", "name": "Voeren Altembrouckbos", "lat": 50.7520, "lon": 5.7920},
    {"zone_id": "V45-BE-10", "region": "Voeren", "name": "Remersdaal Stroevenbos", "lat": 50.7280, "lon": 5.8620},
]


def _log(msg: str) -> None:
    print(msg, flush=True)


def load_prior_points() -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    """Return (all_prior_uk_be_pts, existing_104_survivor_pts)."""
    prior_pts: List[Tuple[float, float]] = []
    seen_p = set()

    def _walk(obj: Any) -> None:
        if isinstance(obj, list):
            for x in obj:
                _walk(x)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    lat, lon = float(obj["lat"]), float(obj["lon"])
                    if 49.0 <= lat <= 56.0 and -6.0 <= lon <= 7.0:
                        k = (round(lat, 5), round(lon, 5))
                        if k not in seen_p:
                            seen_p.add(k)
                            prior_pts.append((lat, lon))
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v)

    for fp in sorted(DATA_DIR.glob("*.json")):
        if fp.name.startswith("v45_uk_be_"):
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass

    surv_pts: List[Tuple[float, float]] = []
    try:
        sdata = json.loads(SURVIVORS_JSON.read_text(encoding="utf-8"))
        items = sdata.get("candidates", sdata.get("survivors", [])) if isinstance(sdata, dict) else sdata
        for item in items:
            if "lat" in item and "lon" in item:
                surv_pts.append((float(item["lat"]), float(item["lon"])))
    except Exception as exc:
        _log(f"[WARN] Could not read survivors JSON: {exc}")

    return prior_pts, surv_pts


def _min_dist_m(lat: float, lon: float, pts: List[Tuple[float, float]]) -> float:
    best = 1e9
    for plat, plon in pts:
        if abs(lat - plat) > 0.25 or abs(lon - plon) > 0.35:
            continue
        d = haversine_m(lat, lon, plat, plon)
        if d < best:
            best = d
    return best


def _eval_elongation(slrm: np.ndarray, res_m: float, morphology: str) -> Dict[str, Any]:
    """Run BOTH measure_lidar_footprint and fixed token-boundary check_elongation_flag."""
    morph_l = (morphology or "").lower()
    polarity = "negative" if any(k in morph_l for k in ("ditch", "pit", "pond", "moat")) else "positive"
    fp = measure_lidar_footprint(
        slrm,
        pixel_size_m=res_m,
        center_rc=(slrm.shape[0] / 2.0, slrm.shape[1] / 2.0),
        polarity=polarity,
        z_thresh=1.5,
    )
    ar = float(fp.get("aspect_ratio", 0.0) or 0.0)
    flag = check_elongation_flag(ar, morphology=morphology, max_aspect_ratio=ELONGATION_THRESHOLD)
    return {
        "footprint": fp,
        "elongation": flag,
        "aspect_ratio": flag["aspect_ratio"],
        "length_m": fp.get("length_m", 0.0),
        "width_m": fp.get("width_m", 0.0),
        "equivalent_diameter_m": fp.get("equivalent_diameter_m", 0.0),
        "peak_relief_cm": fp.get("peak_relief_cm", 0.0),
        "solidity": fp.get("solidity", 0.0),
        "orientation_deg": fp.get("orientation_deg", 0.0),
        "polarity_used": fp.get("polarity_used", polarity),
        "footprint_found": bool(fp.get("found", False)),
        "elongation_warning": bool(flag["flagged"]),
        "elongation_exempt": bool(flag["exempt"]),
        "elongation_reason": flag["reason"],
    }


def _classify_tier(raw_log_bf: float, post_prob: float, snr: float, sym: float, reg_status: str, osm_kill: bool) -> str:
    if osm_kill or reg_status != "UNCHARTED_CANDIDATE":
        return "BELOW_GATE"
    if (
        raw_log_bf >= IRONCLAD_MIN_BF
        and post_prob >= IRONCLAD_MIN_PROB
        and snr >= IRONCLAD_MIN_SNR
        and sym >= IRONCLAD_MIN_SYM
    ):
        return "TIER_1_IRONCLAD"
    if raw_log_bf >= TIER2_MIN_BF and post_prob >= TIER2_MIN_PROB and snr >= TIER2_MIN_SNR:
        return "TIER_2_VISUAL_PRIORITY"
    return "BELOW_GATE"


def _screen_tile(
    theater: str,
    zone: Dict[str, Any],
    res_m: float,
    half_size_m: float,
    prior_pts: List[Tuple[float, float]],
    surv_pts: List[Tuple[float, float]],
    gates: Dict[str, Any],
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Download one real LiDAR tile, run detectors + elongation pre-vet + Bayesian Stage-1."""
    zlat, zlon = float(zone["lat"]), float(zone["lon"])
    d_prior = _min_dist_m(zlat, zlon, prior_pts)
    d_surv = _min_dist_m(zlat, zlon, surv_pts)
    if d_prior < MIN_TILE_CLEARANCE_M or d_surv < MIN_SURVIVOR_CLEARANCE_M:
        _log(f"  [SKIP_CLR] {zone['zone_id']} {zone['name']}: d_prior={d_prior:.1f}m d_surv={d_surv:.1f}m")
        return {
            "zone_id": zone["zone_id"],
            "theater": theater,
            "region": zone["region"],
            "name": zone["name"],
            "lat": zlat,
            "lon": zlon,
            "status": "SKIPPED_CLEARANCE",
            "dist_prior_m": round(d_prior, 1),
            "dist_survivor_m": round(d_surv, 1),
            "area_km2": 0.0,
            "raw_detections": 0,
            "stage1_passed": 0,
            "stage1_elongation_flagged": 0,
            "stage1_elongation_exempt": 0,
        }, []

    t0 = time.time()
    try:
        if theater == "UK_ENGLAND_LIDAR":
            dtm, meta = fetch_uk_ea_dtm(zlat, zlon, half_size_m=half_size_m, res_m=res_m, use_cache=True)
        else:
            dtm, meta = fetch_be_flanders_dtm(zlat, zlon, half_size_m=half_size_m, res_m=res_m, use_cache=True)
    except Exception as exc:
        _log(f"  [ERR] {zone['zone_id']} {zone['name']}: fetch failed: {exc}")
        return {
            "zone_id": zone["zone_id"],
            "theater": theater,
            "region": zone["region"],
            "name": zone["name"],
            "lat": zlat,
            "lon": zlon,
            "status": f"FETCH_ERROR: {exc}",
            "area_km2": 0.0,
            "raw_detections": 0,
            "stage1_passed": 0,
            "stage1_elongation_flagged": 0,
            "stage1_elongation_exempt": 0,
        }, []

    valid_frac = float(np.isfinite(dtm).mean()) if dtm is not None and dtm.size > 0 else 0.0
    if dtm is None or valid_frac < 0.65:
        _log(f"  [SKIP] {zone['zone_id']} {zone['name']}: valid_frac={valid_frac:.2f}")
        return {
            "zone_id": zone["zone_id"],
            "theater": theater,
            "region": zone["region"],
            "name": zone["name"],
            "lat": zlat,
            "lon": zlon,
            "status": f"LOW_COVERAGE_{valid_frac:.2f}",
            "area_km2": 0.0,
            "raw_detections": 0,
            "stage1_passed": 0,
            "stage1_elongation_flagged": 0,
            "stage1_elongation_exempt": 0,
        }, []

    h_px, w_px = dtm.shape
    px_m = float(meta.get("pixel_size_m", res_m))
    area_km2 = round((h_px * w_px * (px_m ** 2)) / 1e6, 4)

    tile_slrm = compute_slrm(dtm, pixel_size_m=px_m, radius_m=15.0)
    dets_a = detect_lidar_structures(dtm, px_m, meta, min_snr=TIER2_MIN_SNR, max_candidates=25, include_rectilinear_v2=False) or []
    dets_b = detect_rectilinear_earthworks_v2(dtm, px_m, meta, min_snr=TIER2_MIN_SNR, max_candidates=15) or []
    raw_dets = list(dets_a) + list(dets_b)

    try:
        s2_data, s2_meta = fetch_sentinel2_cropmark(zlat, zlon, half_size_m=max(half_size_m, 400.0), res_m=10.0, use_cache=True)
    except Exception:
        s2_data, s2_meta = None, None

    stage1_elong_flagged = 0
    stage1_elong_exempt = 0
    shortlist: List[Dict[str, Any]] = []

    for det in raw_dets:
        clat = float(det.get("lat", 0.0))
        clon = float(det.get("lon", 0.0))
        if not (-90.0 <= clat <= 90.0 and -180.0 <= clon <= 180.0):
            continue
        if _min_dist_m(clat, clon, surv_pts) < MIN_SURVIVOR_CLEARANCE_M:
            continue

        morph = str(det.get("morphology", "unknown"))
        snr = float(det.get("snr_sigma", det.get("peak_z", 0.0)) or 0.0)
        sym = float(det.get("radial_or_ortho_score", det.get("radial_symmetry", det.get("ortho_score", 0.0))) or 0.0)
        if snr < TIER2_MIN_SNR:
            continue

        diam = float(det.get("diameter_or_length_m", det.get("diameter_m", 30.0)) or 30.0)
        patch_half_m = max(95.0, min(165.0, round(diam * 1.45 / 5.0) * 5.0))
        row_i = int(det.get("row", h_px // 2))
        col_i = int(det.get("col", w_px // 2))
        half_px = max(16, int(round(patch_half_m / px_m)))
        r0, r1 = max(0, row_i - half_px), min(h_px, row_i + half_px)
        c0, c1 = max(0, col_i - half_px), min(w_px, col_i + half_px)
        slrm_win = tile_slrm[r0:r1, c0:c1]
        if slrm_win.size < 100:
            continue

        elong_info = _eval_elongation(slrm_win, res_m=px_m, morphology=morph)
        if elong_info["elongation_warning"]:
            stage1_elong_flagged += 1
        elif elong_info["elongation_exempt"] and elong_info["aspect_ratio"] > ELONGATION_THRESHOLD:
            stage1_elong_exempt += 1

        s2_feats = extract_s2_features_at_point(clat, clon, s2_data, s2_meta) if (s2_data is not None and s2_meta is not None) else None
        # IMPORTANT: pass FULL gates dict so Platt calibration uses frozen platt_a/platt_b
        bay = score_candidate(det, s2_features=s2_feats, sar_features=None, registry_vetting=None, canopy_occluded=False, calibration_params=gates)
        raw_bf = float(bay.get("raw_log_bf", 0.0))
        post_p = float(bay.get("posterior_prob", 0.0))

        if raw_bf < TIER2_MIN_BF or post_p < TIER2_MIN_PROB:
            continue

        shortlist.append({
            "theater": theater,
            "zone_id": zone["zone_id"],
            "region": zone["region"],
            "zone_name": zone["name"],
            "lat": round(clat, 6),
            "lon": round(clon, 6),
            "morphology": morph,
            "snr_sigma": round(snr, 3),
            "radial_or_ortho_score": round(sym, 4),
            "diameter_m": round(diam, 2),
            "raw_log_bf": round(raw_bf, 4),
            "posterior_prob": round(post_p, 4),
            "bayes_detail": bay,
            "detector_detail": det,
            "morphometry": elong_info,
            "elongation_warning": elong_info["elongation_warning"],
            "elongation_exempt": elong_info["elongation_exempt"],
            "aspect_ratio": elong_info["aspect_ratio"],
            "res_m": px_m,
            "patch_half_m": patch_half_m,
            "row_i": row_i,
            "col_i": col_i,
            "dtm": dtm,
            "s2_data": s2_data,
            "s2_meta": s2_meta,
            "dist_prior_tile_m": round(d_prior, 1),
            "dist_survivor_m": round(_min_dist_m(clat, clon, surv_pts), 1),
            "dtm_source_meta": {
                "source": meta.get("source", theater),
                "res_m": px_m,
                "crs": meta.get("crs", ""),
            },
        })

    dt = time.time() - t0
    _log(
        f"  [OK] {zone['zone_id']} {theater[:2]} {zone['region']:12s} | {zone['name'][:28]:28s} "
        f"| {area_km2:.2f} km2 | raw={len(raw_dets):3d} | pass_s1={len(shortlist):2d} "
        f"| elong_flag={stage1_elong_flagged:2d} exempt={stage1_elong_exempt:2d} | {dt:.1f}s"
    )
    tile_stat = {
        "zone_id": zone["zone_id"],
        "theater": theater,
        "region": zone["region"],
        "name": zone["name"],
        "lat": zlat,
        "lon": zlon,
        "status": "OK",
        "valid_frac": round(valid_frac, 4),
        "area_km2": area_km2,
        "raw_detections": len(raw_dets),
        "stage1_passed": len(shortlist),
        "stage1_elongation_flagged": stage1_elong_flagged,
        "stage1_elongation_exempt": stage1_elong_exempt,
        "dist_prior_m": round(d_prior, 1),
        "dist_survivor_m": round(d_surv, 1),
        "elapsed_s": round(dt, 2),
    }
    return tile_stat, shortlist


def _dedup_shortlist(items: List[Dict[str, Any]], max_keep: int) -> List[Dict[str, Any]]:
    """Rank by elongation-clean priority, Tier-1 potential, and raw_log_bf; enforce >= 120 m intra-wave dedup."""
    def _rank(c: Dict[str, Any]) -> Tuple[int, int, float, float]:
        is_clean = 0 if c["elongation_warning"] else 1
        is_t1 = 1 if (
            c["raw_log_bf"] >= IRONCLAD_MIN_BF
            and c["posterior_prob"] >= IRONCLAD_MIN_PROB
            and c["snr_sigma"] >= IRONCLAD_MIN_SNR
            and c["radial_or_ortho_score"] >= IRONCLAD_MIN_SYM
        ) else 0
        return (is_clean, is_t1, float(c["raw_log_bf"]), float(c["snr_sigma"]))

    ordered = sorted(items, key=_rank, reverse=True)
    kept: List[Dict[str, Any]] = []
    for cand in ordered:
        too_close = False
        for prev in kept:
            if haversine_m(cand["lat"], cand["lon"], prev["lat"], prev["lon"]) < INTRA_WAVE_DEDUP_M:
                too_close = True
                break
        if not too_close:
            kept.append(cand)
        if len(kept) >= max_keep:
            break
    return kept


def _finalize_candidate(cand: Dict[str, Any], cid: str, gates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Run live registry vetting, fetch optical RGB + S2 patch, save .npz and render 6-panel plate."""
    clat, clon = cand["lat"], cand["lon"]
    theater = cand["theater"]

    reg_raw = vet_candidate_registries(clat, clon, use_cache=True)
    reg = _clean_registry_block(reg_raw)
    reg_status = str(reg.get("novelty_status", reg.get("status", "UNKNOWN")))
    osm_kill = bool(reg.get("osm_modern_kill", False))

    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    npz_path = PATCHES_DIR / f"{cid}.npz"
    plate_path = PLATES_DIR / f"{cid}.jpg"

    px_m = float(cand["res_m"])
    half_m = float(cand["patch_half_m"])
    lpatch = _extract_lidar_patch(cand["dtm"], px_m, int(cand["row_i"]), int(cand["col_i"]), half_m)
    if lpatch is None:
        _log(f"  [WARN] _extract_lidar_patch failed for {cid}")
        return None

    opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(clat, clon, half_size_m=half_m)
    canopy_occ, canopy_frac, full_canopy_frac = _compute_canopy_metrics(opt_rgb, "forest")

    s2_d, s2_m = cand["s2_data"], cand["s2_meta"]
    s2_feats = extract_s2_features_at_point(clat, clon, s2_d, s2_m) if (s2_d is not None and s2_m is not None) else None
    s2_dndvi, s2_swir = _crop_s2_patch(s2_d, s2_m, clat, clon, half_m)

    # IMPORTANT: pass FULL gates dict so Platt calibration uses frozen platt_a=0.15391, platt_b=-0.682045
    scores = score_candidate(
        cand["detector_detail"],
        s2_features=s2_feats,
        sar_features=None,
        registry_vetting=reg,
        canopy_occluded=canopy_occ,
        calibration_params=gates,
    )
    raw_bf = float(scores.get("raw_log_bf", cand["raw_log_bf"]))
    cal_bf = float(scores.get("calibrated_log_bf", 0.0))
    post_p = float(scores.get("posterior_prob", cand["posterior_prob"]))

    tier = _classify_tier(
        raw_bf,
        post_p,
        cand["snr_sigma"],
        cand["radial_or_ortho_score"],
        reg_status,
        osm_kill,
    )

    patch_arrays: Dict[str, Any] = {
        "dtm": lpatch["dtm"],
        "slrm": lpatch["slrm"],
        "svf": lpatch["svf"],
        "openness_pos": lpatch["openness_pos"],
        "vat": lpatch["vat"],
        "optical_rgb": opt_rgb if opt_rgb is not None else np.zeros((1, 1, 3), dtype=np.uint8),
        "s2_delta_ndvi": s2_dndvi if s2_dndvi is not None else np.zeros((1, 1), dtype=np.float32),
        "s2_swir": s2_swir if s2_swir is not None else np.zeros((1, 1), dtype=np.float32),
        "meta": json.dumps({
            "pixel_size_m": px_m,
            "optical_pixel_size_m": float(opt_meta.get("pixel_size_m", 0.35)) if opt_meta else 0.35,
            "patch_half_m": half_m,
            "lat": round(clat, 6),
            "lon": round(clon, 6),
            "zone_id": cand["zone_id"],
            "theater": theater,
            "source": cand["dtm_source_meta"].get("source", theater),
            "optical_source": opt_src,
            "canopy_fraction": canopy_frac,
            "full_window_canopy_fraction": full_canopy_frac,
            "wave": WAVE_TAG,
        }),
    }
    np.savez_compressed(npz_path, **patch_arrays)

    rel_npz = str(npz_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
    rel_plate = str(plate_path.relative_to(PROJECT_ROOT)).replace("\\", "/")

    morph_info = cand["morphometry"]
    scores_block = {
        "raw_log_bf": round(raw_bf, 4),
        "calibrated_log_bf": round(cal_bf, 4),
        "posterior_prob": round(post_p, 4),
        "snr_sigma": round(float(scores.get("snr_sigma", cand["snr_sigma"])), 3),
        "radial_or_ortho_score": round(float(scores.get("radial_or_ortho_score", cand["radial_or_ortho_score"])), 4),
        "family_a_lidar_bf": round(float(scores.get("family_a_lidar_bf", 0.0)), 3),
        "family_b_cropmark_bf": round(float(scores.get("family_b_cropmark_bf", 0.0)), 3),
        "family_c_sar_optical_bf": round(float(scores.get("family_c_sar_optical_bf", 0.0)), 3),
        "family_d_context_bf": round(float(scores.get("family_d_context_bf", 0.0)), 3),
    }

    out_rec: Dict[str, Any] = {
        "id": cid,
        "candidate_id": cid,
        "wave": WAVE_TAG,
        "theater": theater,
        "country": "United Kingdom" if theater == "UK_ENGLAND_LIDAR" else "Belgium",
        "region": cand["region"],
        "zone_id": cand["zone_id"],
        "zone_name": cand["zone_name"],
        "lat": clat,
        "lon": clon,
        "morphology": cand["morphology"],
        "archetype": cand["morphology"],
        "diameter_m": cand["diameter_m"],
        "res_m": px_m,
        "snr_sigma": cand["snr_sigma"],
        "radial_or_ortho_score": cand["radial_or_ortho_score"],
        "raw_log_bf": round(raw_bf, 4),
        "calibrated_log_bf": round(cal_bf, 4),
        "posterior_prob": round(post_p, 4),
        "scores": scores_block,
        "bayesian_scores": scores,
        "gate_tier": tier,
        "redteam_verdict": "PENDING",
        "registry_vetting": reg,
        "osm_modern_kill": osm_kill,
        "aspect_ratio": morph_info["aspect_ratio"],
        "length_m": morph_info["length_m"],
        "width_m": morph_info["width_m"],
        "equivalent_diameter_m": morph_info["equivalent_diameter_m"],
        "peak_relief_cm": morph_info["peak_relief_cm"],
        "solidity": morph_info["solidity"],
        "orientation_deg": morph_info["orientation_deg"],
        "elongation_warning": morph_info["elongation_warning"],
        "elongation_exempt": morph_info["elongation_exempt"],
        "elongation_reason": morph_info["elongation_reason"],
        "morphometry": {
            "length_m": morph_info["length_m"],
            "width_m": morph_info["width_m"],
            "aspect_ratio": morph_info["aspect_ratio"],
            "equivalent_diameter_m": morph_info["equivalent_diameter_m"],
            "peak_relief_cm": morph_info["peak_relief_cm"],
            "solidity": morph_info["solidity"],
            "orientation_deg": morph_info["orientation_deg"],
            "polarity_used": morph_info["polarity_used"],
            "footprint_found": morph_info["footprint_found"],
            "elongation_warning": morph_info["elongation_warning"],
            "elongation_exempt": morph_info["elongation_exempt"],
            "elongation_reason": morph_info["elongation_reason"],
        },
        "dist_prior_tile_m": cand["dist_prior_tile_m"],
        "dist_survivor_m": cand["dist_survivor_m"],
        "tile_npz_path": rel_npz,
        "patch_path": rel_npz,
        "plate_path": rel_plate,
        "canopy_metrics": {
            "canopy_occluded": canopy_occ,
            "canopy_fraction": canopy_frac,
            "full_window_canopy_fraction": full_canopy_frac,
        },
        "source_meta": cand["dtm_source_meta"],
    }

    try:
        render_candidate_plate(out_rec, npz_path, plate_path, dpi=150)
    except Exception as exc:
        _log(f"  [WARN] Plate render failed for {cid}: {exc}")

    _log(
        f"  [CAND] {cid} | {theater[:2]} | ({clat:.5f}, {clon:.5f}) | {cand['morphology']:20s} "
        f"| BF={raw_bf:.2f} cal={cal_bf:.2f} P={post_p:.4f} SNR={cand['snr_sigma']:.2f} "
        f"| AR={morph_info['aspect_ratio']:.2f} elong={morph_info['elongation_warning']} "
        f"| reg={reg_status} osm_kill={osm_kill} | tier={tier}"
    )
    return out_rec


def main() -> None:
    t_start = time.time()
    gates = load_frozen_gates()
    _log("=== CHTHONOS v4.5 UK & Belgium Sub-Canopy LiDAR Wave 23 Sweep ===")
    _log(f"Platt calibration loaded: platt_a={gates.get('platt_a')} platt_b={gates.get('platt_b')}")
    prior_pts, surv_pts = load_prior_points()
    _log(f"Prior UK/BE coords loaded: {len(prior_pts)} | Existing final survivors: {len(surv_pts)}")

    all_tile_stats: List[Dict[str, Any]] = []
    shortlist_by_theater: Dict[str, List[Dict[str, Any]]] = {
        "UK_ENGLAND_LIDAR": [],
        "BELGIUM_FLANDERS_DHMV": [],
    }

    _log(f"\n--- Screening {len(UK_ZONES)} UK England EA 1.0m ancient woodland tiles ---")
    for z in UK_ZONES:
        st, sl = _screen_tile("UK_ENGLAND_LIDAR", z, res_m=1.0, half_size_m=350.0, prior_pts=prior_pts, surv_pts=surv_pts, gates=gates)
        all_tile_stats.append(st)
        shortlist_by_theater["UK_ENGLAND_LIDAR"].extend(sl)

    _log(f"\n--- Screening {len(BE_ZONES)} Belgium Flanders DHMV II 1.0m woodland tiles ---")
    for z in BE_ZONES:
        st, sl = _screen_tile("BELGIUM_FLANDERS_DHMV", z, res_m=1.0, half_size_m=350.0, prior_pts=prior_pts, surv_pts=surv_pts, gates=gates)
        all_tile_stats.append(st)
        shortlist_by_theater["BELGIUM_FLANDERS_DHMV"].extend(sl)

    uk_short = _dedup_shortlist(shortlist_by_theater["UK_ENGLAND_LIDAR"], max_keep=MAX_CANDS_UK)
    be_short = _dedup_shortlist(shortlist_by_theater["BELGIUM_FLANDERS_DHMV"], max_keep=MAX_CANDS_BE)

    _log(
        f"\n--- Finalizing candidates (registry vetting + optical + plate render): "
        f"UK={len(uk_short)} (from {len(shortlist_by_theater['UK_ENGLAND_LIDAR'])}), "
        f"BE={len(be_short)} (from {len(shortlist_by_theater['BELGIUM_FLANDERS_DHMV'])}) ---"
    )

    final_candidates: List[Dict[str, Any]] = []
    for i, c in enumerate(uk_short):
        rec = _finalize_candidate(c, f"CHT-UK-{UK_ID_START + i}", gates)
        if rec is not None:
            final_candidates.append(rec)
    for i, c in enumerate(be_short):
        rec = _finalize_candidate(c, f"CHT-BE-{BE_ID_START + i}", gates)
        if rec is not None:
            final_candidates.append(rec)

    def _agg(theater: str) -> Dict[str, Any]:
        ts = [t for t in all_tile_stats if t["theater"] == theater]
        ok = [t for t in ts if t["status"] == "OK"]
        return {
            "tiles_ok": len(ok),
            "tiles_attempted": len(ts),
            "area_km2": round(sum(float(t["area_km2"]) for t in ok), 2),
            "raw_detections": int(sum(int(t["raw_detections"]) for t in ok)),
            "stage1_passed": int(sum(int(t.get("stage1_passed", 0)) for t in ok)),
            "stage1_elongation_flagged": int(sum(int(t.get("stage1_elongation_flagged", 0)) for t in ok)),
            "stage1_elongation_exempt": int(sum(int(t.get("stage1_elongation_exempt", 0)) for t in ok)),
        }

    uk_agg = _agg("UK_ENGLAND_LIDAR")
    be_agg = _agg("BELGIUM_FLANDERS_DHMV")

    total_stage1_elong_flagged = uk_agg["stage1_elongation_flagged"] + be_agg["stage1_elongation_flagged"]
    total_stage1_elong_exempt = uk_agg["stage1_elongation_exempt"] + be_agg["stage1_elongation_exempt"]
    final_elong_flagged = sum(1 for c in final_candidates if c.get("elongation_warning"))
    final_elong_exempt = sum(1 for c in final_candidates if c.get("elongation_exempt") and c.get("aspect_ratio", 0.0) > ELONGATION_THRESHOLD)

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    portal_stats = {
        "version": WAVE_TAG,
        "generated_utc": now_utc,
        "theaters": {
            "UK_ENGLAND_LIDAR": {
                "tiles_ok": uk_agg["tiles_ok"],
                "area_km2": uk_agg["area_km2"],
                "raw_detections": uk_agg["raw_detections"],
            },
            "BELGIUM_FLANDERS_DHMV": {
                "tiles_ok": be_agg["tiles_ok"],
                "area_km2": be_agg["area_km2"],
                "raw_detections": be_agg["raw_detections"],
            },
        },
        "totals": {
            "tiles_screened": uk_agg["tiles_ok"] + be_agg["tiles_ok"],
            "total_area_km2": round(uk_agg["area_km2"] + be_agg["area_km2"], 2),
            "raw_detections": uk_agg["raw_detections"] + be_agg["raw_detections"],
        },
        "elongation_filter": {
            "max_aspect_ratio": ELONGATION_THRESHOLD,
            "stage1_elongation_flagged": total_stage1_elong_flagged,
            "stage1_elongation_exempt": total_stage1_elong_exempt,
            "final_elongation_flagged": final_elong_flagged,
            "final_elongation_exempt": final_elong_exempt,
            "uk_stage1_elongation_flagged": uk_agg["stage1_elongation_flagged"],
            "uk_stage1_elongation_exempt": uk_agg["stage1_elongation_exempt"],
            "be_stage1_elongation_flagged": be_agg["stage1_elongation_flagged"],
            "be_stage1_elongation_exempt": be_agg["stage1_elongation_exempt"],
        },
        "tile_details": all_tile_stats,
        "elapsed_s": round(time.time() - t_start, 2),
    }

    OUT_STATS_JSON.write_text(json.dumps(portal_stats, indent=2), encoding="utf-8")
    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "generated_utc": now_utc,
                "count": len(final_candidates),
                "frozen_gates": {
                    "ironclad_min_bf": IRONCLAD_MIN_BF,
                    "ironclad_min_prob": IRONCLAD_MIN_PROB,
                    "ironclad_min_snr": IRONCLAD_MIN_SNR,
                    "ironclad_min_sym": IRONCLAD_MIN_SYM,
                    "tier2_min_bf": TIER2_MIN_BF,
                    "tier2_min_prob": TIER2_MIN_PROB,
                    "tier2_min_snr": TIER2_MIN_SNR,
                    "platt_a": gates.get("platt_a"),
                    "platt_b": gates.get("platt_b"),
                },
                "elongation_filter": portal_stats["elongation_filter"],
                "candidates": final_candidates,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    _log("\n=== SWEEP COMPLETE ===")
    _log(f"UK: {uk_agg['tiles_ok']}/{uk_agg['tiles_attempted']} tiles | {uk_agg['area_km2']:.2f} km2 | raw={uk_agg['raw_detections']} | s1_elong_flag={uk_agg['stage1_elongation_flagged']} exempt={uk_agg['stage1_elongation_exempt']}")
    _log(f"BE: {be_agg['tiles_ok']}/{be_agg['tiles_attempted']} tiles | {be_agg['area_km2']:.2f} km2 | raw={be_agg['raw_detections']} | s1_elong_flag={be_agg['stage1_elongation_flagged']} exempt={be_agg['stage1_elongation_exempt']}")
    _log(f"TOTAL: {portal_stats['totals']['tiles_screened']} tiles | {portal_stats['totals']['total_area_km2']:.2f} km2 | raw={portal_stats['totals']['raw_detections']} | cands={len(final_candidates)} | final_elong_flag={final_elong_flagged} exempt={final_elong_exempt}")
    _log(f"Elapsed: {portal_stats['elapsed_s']:.1f}s")


if __name__ == "__main__":
    main()
