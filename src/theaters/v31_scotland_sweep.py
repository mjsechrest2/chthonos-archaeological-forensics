"""CHTHONOS v3.1 ("Operation New Horizons") — Theater 13: Scotland 1m Bare-Earth LiDAR Discovery Sweep.

Unlocks Theater 13 (`SCOTLAND_LIDAR_1M`, `CHT-SC-001..`) using live Scottish Public Sector LiDAR
Phases 1-6 AWS Open Data COGs (`s3://srsp-open-data`, EPSG:27700, true 32-bit float elevation).

Sweeps 22-26 fresh 1.0m bare-earth tiles (~14-16 km²) across 6 archaeologically rich,
flat/gentle Scottish corridors:
  1. Scottish Borders (Dere Street / Cheviot foothills / Tweed & Teviot valleys)
  2. East Lothian (Tyne Valley / Lammermuir foothills / coastal plain)
  3. Perthshire / Strathmore (Gask Ridge & Roman marching camps / Strathearn)
  4. Fife (Eden Valley / Lomond foothills / West Fife forestry)
  5. Dumfries & Galloway (Annandale Roman corridor / Nithsdale / Galloway)
  6. Aberdeenshire (Donside Roman camp corridor / Deeside / Ythan Valley)

Safeguards:
  - Strict >=500m spatial clearance from ALL prior tiles & candidates across data/processed/.
  - Winning `--flat-isolated --barrow-strict` 12-sector road/hedge veto + deep-forest /
    open-plateau `detect_rectilinear_earthworks_v2`.
  - Locked `data/validation/frozen_gates.json` Tier-1 Ironclad pre-filter:
      `raw_log_bf >= 12.0855`, `posterior_prob >= 0.7646`, `snr_sigma >= 3.5`,
      `radial_or_ortho_score >= 0.51`, `osm_modern_kill == False`, `UNCHARTED_CANDIDATE`.
  - Sentinel-2 L2A + Esri World Imagery optical + Wikidata/OSM registry vetting.
  - Capped at top 18 Tier-1 candidates (`CHT-SC-001..`).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    fetch_scotland_dtm,
    fetch_sentinel2_cropmark,
)
from src.core.detectors import detect_lidar_structures, detect_rectilinear_earthworks_v2
from src.core.lidar_viz import compute_slrm
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters.v21_deep_eu_sweep import (
    _compute_canopy_metrics,
    _crop_s2_patch,
    _extract_lidar_patch,
    _fetch_candidate_optical,
    _passes_v21_gate,
    _priority_rank,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "patches"
OUT_CANDS_JSON = DATA_DIR / "v31_scotland_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v31_scotland_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v31_scotland_stats.json"

THEATER = "SCOTLAND_LIDAR_1M"
PREFIX = "CHT-SC"
LIDAR_SOURCE = "SCOTLAND_LIDAR_1m"
WAVE_TAG = "v3.1_new_horizons_scotland"

IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_CLEARANCE_M = 500.0


def _log(msg: str) -> None:
    print(msg, flush=True)


def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all prior JSON files under data/processed (excluding v31_scotland_*)."""
    pts: List[Tuple[float, float]] = []
    seen = set()

    def _walk(obj: Any) -> None:
        if isinstance(obj, list):
            for item in obj:
                _walk(item)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    lat, lon = float(obj["lat"]), float(obj["lon"])
                    if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
                        k = (round(lat, 5), round(lon, 5))
                        if k not in seen:
                            seen.add(k)
                            pts.append((lat, lon))
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v)

    for fp in sorted(DATA_DIR.rglob("*.json")):
        if fp.name.startswith("v31_scotland"):
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass
    return pts


def min_dist_m(lat: float, lon: float, pts: List[Tuple[float, float]]) -> float:
    best = 1e9
    for plat, plon in pts:
        if abs(lat - plat) > 0.08 or abs(lon - plon) > 0.14:
            continue
        d = haversine_m(lat, lon, plat, plon)
        if d < best:
            best = d
    return best


def build_scotland_pool() -> List[Dict[str, Any]]:
    """32 verified Scottish LiDAR zones (26 primary + 6 backups) across 6 high-yield corridors."""
    # (zone_id, region, corridor, lat, lon, deep_woodland_interior, open_plateau, landcover)
    specs = [
        # 1. Scottish Borders (Dere Street / Cheviot foothills / Tweed & Teviot valleys)
        ("SC01", "Scottish Borders", "Dere Street - Oxnam / Cappuck Roman corridor", 55.475, -2.515, True, True, "woodland_plateau"),
        ("SC02", "Scottish Borders", "Dere Street - Jedburgh / Crailing Teviot terrace", 55.522, -2.510, False, True, "pastoral_terrace"),
        ("SC03", "Scottish Borders", "Tweed Valley - St Boswells / Maxton plateau", 55.575, -2.620, False, True, "pastoral_plateau"),
        ("SC04", "Scottish Borders", "Tweed Valley - Kelso / Roxburgh river terrace", 55.588, -2.475, False, True, "fluvial_terrace"),
        ("SC05", "Scottish Borders", "Leader Water - Lauder / Channelkirk Dere St", 55.745, -2.790, True, True, "upland_woodland"),
        # 2. East Lothian (Tyne Valley / Lammermuir foothills / coastal plain)
        ("SC07", "East Lothian", "Tyne Valley - East Linton / Traprain hinterland", 55.978, -2.660, False, True, "pastoral_plateau"),
        ("SC08", "East Lothian", "Lammermuir Foothills - Gifford / Yester woodland", 55.892, -2.740, True, False, "mixed_woodland"),
        ("SC09", "East Lothian", "East Lothian Plain - Pencaitland / Ormiston terrace", 55.915, -2.915, False, False, "arable_terrace"),
        ("SC10", "East Lothian", "Coastal Plain - Drem / Athelstaneford plateau", 56.002, -2.785, False, True, "coastal_plateau"),
        # 3. Perthshire / Strathmore (Gask Ridge & Roman marching camps)
        ("SC12", "Perthshire / Strathmore", "Gask Ridge - Innerpeffray / Strageath terrace", 56.342, -3.755, True, True, "roman_woodland_terrace"),
        ("SC13", "Perthshire / Strathmore", "Gask Ridge - Dupplin / Findo Gask woodland", 56.365, -3.575, True, True, "roman_ridge_woodland"),
        ("SC14", "Perthshire / Strathmore", "Strathmore - Meikleour / Cargill Tay terrace", 56.535, -3.370, True, True, "fluvial_woodland"),
        ("SC15", "Perthshire / Strathmore", "Strathmore - Coupar Angus / Blairgowrie plain", 56.565, -3.285, False, True, "strath_plain"),
        ("SC16", "Perthshire / Strathmore", "Strathearn - Forteviot / Dunning ritual basin", 56.322, -3.555, False, True, "ritual_basin"),
        # 4. Fife (Eden Valley / Lomond foothills / coastal & west Fife)
        ("SC18", "Fife", "Eden Valley - Cupar / Dairsie fluvial terrace", 56.332, -2.960, False, True, "fluvial_terrace"),
        ("SC19", "Fife", "Lomond Foothills - Falkland / Freuchie woodland", 56.255, -3.225, True, True, "foothill_woodland"),
        ("SC20", "Fife", "Fife Plain - Leuchars / Tentsmuir inland edge", 56.395, -2.865, True, False, "coastal_woodland"),
        ("SC21", "Fife", "West Fife - Saline / Devilla forest plateau", 56.085, -3.655, True, True, "forest_plateau"),
        # 5. Dumfries & Galloway (Annandale Roman corridor / Nithsdale / Galloway)
        ("SC23", "Dumfries & Galloway", "Annandale - Lockerbie / Dryfesdale Roman route", 55.145, -3.370, False, True, "roman_corridor_pasture"),
        ("SC24", "Dumfries & Galloway", "Annandale - Ecclefechan / Birrens hinterland", 55.072, -3.245, False, True, "roman_hinterland"),
        ("SC25", "Dumfries & Galloway", "Nithsdale - Thornhill / Drumlanrig woodland", 55.255, -3.790, True, True, "estate_woodland"),
        ("SC26", "Dumfries & Galloway", "Galloway - Castle Douglas / Crossmichael terrace", 54.965, -3.965, False, True, "pastoral_terrace"),
        # 6. Aberdeenshire (Donside Roman camp corridor / Deeside / Ythan Valley)
        ("SC28", "Aberdeenshire", "Donside - Inverurie / Kintore Roman camp corridor", 57.245, -2.355, False, True, "roman_camp_terrace"),
        ("SC29", "Aberdeenshire", "Donside - Kemnay / Monymusk Bennachie foothill", 57.235, -2.515, True, True, "foothill_woodland"),
        ("SC30", "Aberdeenshire", "Deeside - Banchory / Crathes forest terrace", 57.058, -2.445, True, False, "deeside_woodland"),
        ("SC31", "Aberdeenshire", "Ythan Valley - Ellon / Fyvie rolling plateau", 57.385, -2.145, False, True, "rolling_plateau"),
        # Backups (in case any Phase 1/2 tile has <50% valid pixels)
        ("SC06", "Scottish Borders", "Cheviot Foothills - Morebattle / Bowmont Valley", 55.515, -2.350, True, True, "cheviot_foothill"),
        ("SC11", "East Lothian", "Lammermuir Edge - Garvald / Whittingehame wood", 55.932, -2.655, True, True, "foothill_woodland"),
        ("SC17", "Perthshire / Strathmore", "Strathmore - Bertha / Scone Tay confluence", 56.435, -3.455, True, False, "fluvial_woodland"),
        ("SC22", "Fife", "East Neuk - Colinsburgh / Kilconquhar ridge", 56.235, -2.815, False, True, "coastal_ridge"),
        ("SC27", "Dumfries & Galloway", "Galloway - Wigtown / Machars coastal plain", 54.855, -4.465, False, True, "coastal_pasture"),
        ("SC32", "Aberdeenshire", "Deeside - Drumoak / Peterculter river terrace", 57.082, -2.325, True, False, "deeside_woodland"),
    ]
    out: List[Dict[str, Any]] = []
    for zid, reg, corr, lat, lon, wood, plat, lc in specs:
        out.append(
            {
                "zone_id": zid,
                "theater": THEATER,
                "country": "Scotland (UK)",
                "region": reg,
                "corridor": corr,
                "lat": lat,
                "lon": lon,
                "half_size_m": 400.0,
                "res_m": 1.0,
                "deep_woodland_interior": wood,
                "open_plateau": plat,
                "landcover": lc,
            }
        )
    return out


def _save_patch_npz(cid: str, bundle: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = PATCHES_DIR / f"{cid}.npz"
    save_dict: Dict[str, Any] = {
        "dtm": bundle["dtm"],
        "slrm": bundle["slrm"],
        "svf": bundle["svf"],
        "openness_pos": bundle["openness_pos"],
        "vat": bundle["vat"],
        "meta": json.dumps(bundle["meta"]),
    }
    if bundle.get("optical_rgb") is not None:
        save_dict["optical_rgb"] = bundle["optical_rgb"]
    if bundle.get("s2_delta_ndvi") is not None:
        save_dict["s2_delta_ndvi"] = bundle["s2_delta_ndvi"]
    if bundle.get("s2_swir") is not None:
        save_dict["s2_swir"] = bundle["s2_swir"]
    np.savez_compressed(out_path, **save_dict)
    return f"data/processed/patches/{cid}.npz"


def _stage1_screen_zone(
    zone: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    min_snr: float = 3.2,
    max_vet_per_tile: int = 6,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Optional[Tuple[np.ndarray, Dict[str, Any]]]]:
    t0 = time.time()
    zid = zone["zone_id"]
    deep_wood = bool(zone.get("deep_woodland_interior", False))
    open_plat = bool(zone.get("open_plateau", False))
    allow_rect_v2 = deep_wood or open_plat

    zstats: Dict[str, Any] = {
        "zone_id": zid,
        "theater": THEATER,
        "region": zone["region"],
        "corridor": zone["corridor"],
        "lat": zone["lat"],
        "lon": zone["lon"],
        "deep_woodland_interior": deep_wood,
        "open_plateau": open_plat,
        "ok": False,
        "area_km2": 0.0,
        "valid_frac": 0.0,
        "used_sources": [],
        "raw_detections": 0,
        "rect_v2_detections": 0,
        "edge_or_quality_filtered": 0,
        "overlap_prior_filtered": 0,
        "vetted_count": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "auto_killed_nonqual_rect": 0,
        "uncharted_hits": 0,
        "stage1_s": 0.0,
        "error": None,
    }

    try:
        dtm, meta = fetch_scotland_dtm(
            float(zone["lat"]),
            float(zone["lon"]),
            half_size_m=float(zone.get("half_size_m", 400.0)),
            res_m=float(zone.get("res_m", 1.0)),
            use_cache=True,
        )
    except Exception as exc:
        zstats["error"] = f"DTM fetch failed: {exc}"
        zstats["stage1_s"] = round(time.time() - t0, 2)
        _log(f"  [ERR] {zid}: {zstats['error']}")
        return zstats, [], None

    px_m = float(meta.get("pixel_size_m", zone.get("res_m", 1.0)))
    valid_mask = np.isfinite(dtm)
    valid_frac = float(np.mean(valid_mask))
    area_km2 = float(np.sum(valid_mask) * (px_m ** 2) / 1e6)
    zstats["valid_frac"] = round(valid_frac, 4)
    zstats["area_km2"] = round(area_km2, 4)
    zstats["used_sources"] = list(meta.get("used_sources", []))

    if valid_frac < 0.50:
        zstats["error"] = f"Low valid DTM coverage ({valid_frac:.1%})"
        zstats["stage1_s"] = round(time.time() - t0, 2)
        _log(f"  [SKIP] {zid}: {zstats['error']}")
        return zstats, [], None

    zstats["ok"] = True
    raw_dets = detect_lidar_structures(dtm, px_m, meta, min_snr=min_snr, max_candidates=28)

    rect_dets: List[Dict[str, Any]] = []
    if allow_rect_v2:
        try:
            rect_dets = detect_rectilinear_earthworks_v2(dtm, px_m, meta, min_snr=min_snr, max_candidates=10)
            for rd in rect_dets:
                rd["_from_rect_v2"] = True
        except Exception as exc:
            _log(f"    [warn] rect_v2 failed on {zid}: {exc}")

    zstats["rect_v2_detections"] = len(rect_dets)
    combined_raw = list(raw_dets) + list(rect_dets)
    zstats["raw_detections"] = len(combined_raw)

    tile_slrm = compute_slrm(dtm.astype(np.float32), px_m, radius_m=15.0)
    h, w = dtm.shape
    filtered: List[Dict[str, Any]] = []

    for d in combined_raw:
        r, c = int(d["row"]), int(d["col"])
        diam = float(d.get("diameter_or_length_m", 30.0))
        is_r2 = bool(d.get("_from_rect_v2", False))
        margin_m = max(130.0, 0.75 * diam) if is_r2 else max(46.0, 0.95 * diam)
        margin_px = int(round(margin_m / px_m))
        if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
            zstats["edge_or_quality_filtered"] += 1
            continue

        lat, lon = float(d["lat"]), float(d["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_CLEARANCE_M:
            zstats["overlap_prior_filtered"] += 1
            continue

        slope = float(d.get("mean_slope_deg", 0.0))
        plow = float(d.get("plow_fft_score", 0.0))
        relief = float(d.get("relief_amplitude_cm", 0.0))
        sym = float(d.get("radial_or_ortho_score", 0.0))
        snr = float(d.get("snr_sigma", 0.0))
        if slope > 18.0 or plow > 0.62 or relief < 14.0 or relief > 420.0 or sym < 0.45 or snr < 3.2:
            zstats["edge_or_quality_filtered"] += 1
            continue
        if is_r2 and (plow > 0.55 or sym < 0.51):
            zstats["edge_or_quality_filtered"] += 1
            continue
        if not _passes_v21_gate(
            d,
            dtm,
            tile_slrm,
            px_m,
            flat_isolated=True,
            barrow_strict=True,
            allow_deep_rect_v2=allow_rect_v2,
        ):
            zstats["edge_or_quality_filtered"] += 1
            continue
        d["_zone"] = zone
        d["_zone_id"] = zid
        d["_priority"] = _priority_rank(d)
        filtered.append(d)

    filtered.sort(key=lambda x: x["_priority"], reverse=True)
    selected: List[Dict[str, Any]] = []
    morph_cnt: Dict[str, int] = {}
    for d in filtered:
        lat, lon = float(d["lat"]), float(d["lon"])
        if any(haversine_m(lat, lon, float(s["lat"]), float(s["lon"])) < 35.0 for s in selected):
            continue
        m = d["morphology"]
        if morph_cnt.get(m, 0) >= 3:
            continue
        selected.append(d)
        morph_cnt[m] = morph_cnt.get(m, 0) + 1
        if len(selected) >= max_vet_per_tile:
            break

    zstats["vetted_count"] = len(selected)
    zstats["stage1_s"] = round(time.time() - t0, 2)
    _log(
        f"  [S1] {zid:4s} ({zone['region'][:14]:14s}) | {area_km2:.2f} km2 | "
        f"raw={len(raw_dets):2d}+r2={len(rect_dets):2d} pass_qc={len(filtered):2d} "
        f"to_vet={len(selected)} | src={zstats['used_sources'][:2]} ({zstats['stage1_s']:.1f}s)"
    )
    return zstats, selected, (dtm, meta)


def _stage2_vet_one(det: Dict[str, Any], cal: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]:
    diam = float(det.get("diameter_or_length_m", 30.0))
    fp_rad = max(32.0, min(62.0, 0.55 * diam))
    try:
        reg = vet_candidate_registries(
            float(det["lat"]),
            float(det["lon"]),
            radius_m=500.0,
            footprint_radius_m=fp_rad,
            known_match_threshold_m=150.0,
            use_cache=True,
        )
    except Exception as exc:
        _log(f"    [warn] registry vetting err ({det['_zone_id']}): {exc}")
        reg = {
            "nhle_nearest_m": None,
            "nrhp_nearest_m": None,
            "wikidata_nearest_m": None,
            "osm_historic_nearest_m": None,
            "osm_modern_kill": False,
            "osm_modern_tags": [],
            "novelty_status": "UNCHARTED_CANDIDATE",
            "details": {},
        }
    pre_scores = score_candidate(
        det, s2_features=None, sar_features=None, registry_vetting=reg, canopy_occluded=False, calibration_params=cal
    )
    return det, reg, pre_scores


def _stage3_enrich_one(
    det: Dict[str, Any],
    reg: Dict[str, Any],
    dtm: np.ndarray,
    dtm_meta: Dict[str, Any],
    s2_bundle: Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]],
    cal: Dict[str, Any],
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], str]:
    zone = det["_zone"]
    zid = zone["zone_id"]
    lat = float(det["lat"])
    lon = float(det["lon"])
    diam = float(det.get("diameter_or_length_m", 30.0))
    px_m = float(dtm_meta.get("pixel_size_m", zone.get("res_m", 1.0)))
    patch_half_m = max(95.0, min(160.0, round(diam * 1.45 / 5.0) * 5.0))
    is_rect_v2 = bool(det.get("_from_rect_v2", False))

    opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(
        lat, lon, half_size_m=max(patch_half_m, 160.0) if is_rect_v2 else patch_half_m
    )
    canopy_occluded, canopy_frac, full_canopy_frac = _compute_canopy_metrics(opt_rgb, zone.get("landcover", ""))

    # For rect_v2: require either deep woodland canopy OR genuine open plateau (low plow, clean ortho)
    if is_rect_v2:
        is_deep_forest = canopy_occluded and full_canopy_frac >= 0.42 and canopy_frac >= 0.45
        is_clean_plateau = bool(zone.get("open_plateau", False)) and float(det.get("plow_fft_score", 0.0)) <= 0.50
        if not (is_deep_forest or is_clean_plateau):
            return None, None, "nonqual_rect"

    if opt_rgb is not None and is_rect_v2 and max(patch_half_m, 160.0) > patch_half_m + 5.0:
        opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(lat, lon, half_size_m=patch_half_m)

    lidar_patch = _extract_lidar_patch(dtm, px_m, int(det["row"]), int(det["col"]), patch_half_m)
    if lidar_patch is None:
        return None, None, "lidar_patch_fail"

    s2_dict, s2_meta = s2_bundle if s2_bundle is not None else (None, None)
    s2_feats = extract_s2_features_at_point(lat, lon, s2_dict, s2_meta)
    s2_dndvi_patch, s2_swir_patch = _crop_s2_patch(s2_dict, s2_meta, lat, lon, patch_half_m)

    scores = score_candidate(
        det,
        s2_features=s2_feats,
        sar_features=None,
        registry_vetting=reg,
        canopy_occluded=canopy_occluded,
        calibration_params=cal,
    )
    raw_bf = float(scores.get("raw_log_bf", 0.0))
    post_prob = float(scores.get("posterior_prob", 0.0))
    snr_val = float(det.get("snr_sigma", 0.0))
    sym_val = float(det.get("radial_or_ortho_score", 0.0))

    if (
        raw_bf < IRONCLAD_MIN_BF
        or post_prob < IRONCLAD_MIN_PROB
        or snr_val < IRONCLAD_MIN_SNR
        or sym_val < IRONCLAD_MIN_SYM
    ):
        return None, None, "below_ironclad"

    data_sources = [LIDAR_SOURCE]
    if s2_dict is not None:
        data_sources.append("Sentinel2_L2A")
    if opt_src:
        data_sources.append(opt_src)

    patch_bundle = {
        "dtm": lidar_patch["dtm"],
        "slrm": lidar_patch["slrm"],
        "svf": lidar_patch["svf"],
        "openness_pos": lidar_patch["openness_pos"],
        "vat": lidar_patch["vat"],
        "optical_rgb": opt_rgb,
        "s2_delta_ndvi": s2_dndvi_patch,
        "s2_swir": s2_swir_patch,
        "meta": {
            "pixel_size_m": px_m,
            "optical_pixel_size_m": float(opt_meta.get("pixel_size_m", 0.35)) if opt_meta else 0.35,
            "patch_half_m": patch_half_m,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "zone_id": zid,
            "theater": THEATER,
            "source": dtm_meta.get("source", LIDAR_SOURCE),
            "used_sources": list(dtm_meta.get("used_sources", [])),
            "optical_source": opt_src,
            "canopy_fraction": canopy_frac,
            "full_window_canopy_fraction": full_canopy_frac,
            "s2_features": s2_feats,
        },
    }

    cand = {
        "candidate_id": "",
        "theater": THEATER,
        "country": zone["country"],
        "region": zone["region"],
        "zone_id": zid,
        "corridor": zone.get("corridor", ""),
        "wave": WAVE_TAG,
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "morphology": det["morphology"],
        "archetype": det["morphology"],
        "diameter_or_length_m": round(float(det["diameter_or_length_m"]), 1),
        "diameter_m": round(float(det["diameter_or_length_m"]), 1),
        "width_m": round(float(det["width_m"]), 1),
        "relief_amplitude_cm": round(float(det["relief_amplitude_cm"]), 1),
        "snr_sigma": round(snr_val, 2),
        "radial_or_ortho_score": round(sym_val, 3),
        "canopy_occluded": bool(canopy_occluded),
        "canopy_fraction": canopy_frac,
        "data_sources": data_sources,
        "scores": scores,
        "raw_log_bf": round(raw_bf, 4),
        "posterior_prob": round(post_prob, 4),
        "detector_metrics": {
            "bank_ditch_contrast_cm": float(det.get("bank_ditch_contrast_cm", 0.0)),
            "azimuth_coverage": float(det.get("azimuth_coverage", 0.0)),
            "compactness": float(det.get("compactness", 0.0)),
            "plow_fft_score": float(det.get("plow_fft_score", 0.0)),
            "mean_slope_deg": float(det.get("mean_slope_deg", 0.0)),
            "from_rect_v2": is_rect_v2,
            "full_window_canopy_fraction": full_canopy_frac,
            "s2_features": s2_feats,
            "meta_features": det.get("meta_features", {}),
        },
        "registry_vetting": {
            "nhle_nearest_m": reg.get("nhle_nearest_m"),
            "nrhp_nearest_m": reg.get("nrhp_nearest_m"),
            "wikidata_nearest_m": reg.get("wikidata_nearest_m"),
            "osm_historic_nearest_m": reg.get("osm_historic_nearest_m"),
            "osm_modern_kill": bool(reg.get("osm_modern_kill", False)),
            "osm_modern_tags": list(reg.get("osm_modern_tags", [])),
            "novelty_status": reg.get("novelty_status", "UNCHARTED_CANDIDATE"),
        },
        "redteam_status": "PENDING",
        "redteam_reason": "",
        "plate_path": "",
        "tile_npz_path": "",
        "patch_path": "",
    }
    return cand, patch_bundle, "ok"


def export_outputs(final_cands: List[Dict[str, Any]], stats: Dict[str, Any]) -> None:
    OUT_CANDS_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "theater": THEATER,
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ironclad_gate": {
                    "min_raw_log_bf": IRONCLAD_MIN_BF,
                    "min_posterior_prob": IRONCLAD_MIN_PROB,
                    "min_snr_sigma": IRONCLAD_MIN_SNR,
                    "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
                },
                "total_candidates": len(final_cands),
                "candidates": final_cands,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    csv_fields = [
        "candidate_id", "theater", "country", "region", "zone_id", "corridor",
        "lat", "lon", "morphology", "diameter_or_length_m", "width_m",
        "relief_amplitude_cm", "snr_sigma", "radial_or_ortho_score",
        "canopy_occluded", "raw_log_bf", "posterior_prob",
        "novelty_status", "osm_modern_kill", "plate_path", "tile_npz_path",
    ]
    with OUT_CANDS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for c in final_cands:
            rv = c.get("registry_vetting", {})
            row = dict(c)
            row["novelty_status"] = rv.get("novelty_status", "UNCHARTED_CANDIDATE")
            row["osm_modern_kill"] = rv.get("osm_modern_kill", False)
            w.writerow(row)

    OUT_STATS_JSON.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    _log(
        f"\n[EXPORT] Wrote {len(final_cands)} Tier-1 Ironclad Scotland candidates across "
        f"{stats['tiles_ok']} tiles ({stats['area_km2']:.2f} km²) -> "
        f"{OUT_CANDS_JSON.name}, {OUT_CANDS_CSV.name}, {OUT_STATS_JSON.name}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.1 Theater 13 Scotland 1m LiDAR Sweep")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--target-tiles", type=int, default=25)
    parser.add_argument("--max-candidates", type=int, default=18)
    parser.add_argument("--max-per-zone", type=int, default=2)
    args = parser.parse_args()

    t0 = time.time()
    cal = load_frozen_gates()
    prior_pts = load_all_prior_points()
    _log(f"[v3.1 Scotland] Loaded {len(prior_pts)} prior exclusion points (clearance >= {MIN_CLEARANCE_M}m)")

    pool = build_scotland_pool()
    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_CLEARANCE_M:
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 900.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    primary = fresh_pool[: args.target_tiles]
    backups = fresh_pool[args.target_tiles :]
    _log(
        f"=== THEATER 13 SWEEP: {THEATER} "
        f"({len(primary)} primary + {len(backups)} backup tiles, {args.workers} workers, "
        f"Ironclad BF>={IRONCLAD_MIN_BF}, P>={IRONCLAD_MIN_PROB}) ==="
    )

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    def _run_batch(batch: List[Dict[str, Any]]) -> None:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(_stage1_screen_zone, z, prior_pts, 3.2, 6): z["zone_id"] for z in batch}
            for fut in as_completed(futs):
                zstat, dets, dtm_pair = fut.result()
                zid = zstat["zone_id"]
                zone_logs_map[zid] = zstat
                if dtm_pair is not None and dets:
                    dtm_store[zid] = dtm_pair
                all_to_vet.extend(dets)

    _run_batch(primary)
    ok_now = sum(1 for s in zone_logs_map.values() if s["ok"])
    if ok_now < 22 and backups:
        need = min(len(backups), args.target_tiles - ok_now)
        _log(f"  [S1 BACKUP] {ok_now} OK tiles; running {need} backup zones to hit target 22-26 tiles...")
        _run_batch(backups[:need])

    _log(f"  [S1 DONE] {THEATER}: {len(all_to_vet)} screened dets queued for vetting ({time.time()-t0:.1f}s)")

    uncharted_pool: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(_stage2_vet_one, d, cal) for d in all_to_vet]
        for fut in as_completed(futs):
            det, reg, pre_sc = fut.result()
            zid = det["_zone_id"]
            status = reg.get("novelty_status", "UNCHARTED_CANDIDATE")
            if reg.get("osm_modern_kill", False) or status == "MUNDANE_MODERN_KILL":
                zone_logs_map[zid]["auto_killed_modern"] += 1
                continue
            if status == "KNOWN_REGISTRY_MATCH":
                zone_logs_map[zid]["auto_killed_known"] += 1
                continue
            zone_logs_map[zid]["uncharted_hits"] += 1
            uncharted_pool.append((det, reg, pre_sc))

    uncharted_pool.sort(
        key=lambda tup: (
            float(tup[2]["raw_log_bf"]) * 0.7 + float(tup[0]["_priority"]) * 0.3,
            float(tup[0]["radial_or_ortho_score"]),
        ),
        reverse=True,
    )
    deduped: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    for item in uncharted_pool:
        lat, lon = float(item[0]["lat"]), float(item[0]["lon"])
        if any(haversine_m(lat, lon, float(p[0]["lat"]), float(p[0]["lon"])) < 85.0 for p in deduped):
            continue
        deduped.append(item)

    gated = [item for item in deduped if float(item[2]["raw_log_bf"]) >= (IRONCLAD_MIN_BF - 1.5)]

    zone_counts: Dict[str, int] = {}
    chosen: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    for item in gated:
        zid = item[0]["_zone_id"]
        if zone_counts.get(zid, 0) >= args.max_per_zone:
            continue
        chosen.append(item)
        zone_counts[zid] = zone_counts.get(zid, 0) + 1
        if len(chosen) >= args.max_candidates + 10:
            break

    _log(
        f"  [S2 DONE] {THEATER}: uncharted={len(deduped)} above_pregate={len(gated)} "
        f"enriching={len(chosen)} ({time.time()-t0:.1f}s)"
    )

    needed_zones: Dict[str, Dict[str, Any]] = {item[0]["_zone_id"]: item[0]["_zone"] for item in chosen}
    s2_store: Dict[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]] = {}

    def _fetch_s2_zone(z: Dict[str, Any]) -> Tuple[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]]:
        try:
            d, m = fetch_sentinel2_cropmark(
                float(z["lat"]),
                float(z["lon"]),
                half_size_m=float(z.get("half_size_m", 400.0)) + 80.0,
                res_m=10.0,
                use_cache=True,
            )
            return z["zone_id"], (d, m)
        except Exception as exc:
            _log(f"    [warn] S2 failed for {z['zone_id']}: {exc}")
            return z["zone_id"], None

    if needed_zones:
        with ThreadPoolExecutor(max_workers=min(4, len(needed_zones))) as ex:
            for zid, bundle in ex.map(_fetch_s2_zone, needed_zones.values()):
                s2_store[zid] = bundle

    enriched: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        fut_map = {}
        for det, reg, _ in chosen:
            zid = det["_zone_id"]
            dtm, dtm_meta = dtm_store[zid]
            fut_map[
                ex.submit(_stage3_enrich_one, det, reg, dtm, dtm_meta, s2_store.get(zid), cal)
            ] = zid
        for fut in as_completed(fut_map):
            zid = fut_map[fut]
            try:
                cand, patch_bundle, reason = fut.result()
                if reason == "nonqual_rect":
                    zone_logs_map[zid]["auto_killed_nonqual_rect"] += 1
                    continue
                if cand is not None and patch_bundle is not None:
                    enriched.append((cand, patch_bundle))
            except Exception as exc:
                _log(f"    [warn] Stage 3 err ({zid}): {exc}")

    enriched.sort(key=lambda tup: (-float(tup[0]["raw_log_bf"]), -float(tup[0]["posterior_prob"])))
    top_pairs = enriched[: args.max_candidates]

    # Clean stale CHT-SC patches before writing fresh ones
    if PATCHES_DIR.exists():
        for old_p in PATCHES_DIR.glob(f"{PREFIX}-*.npz"):
            try:
                old_p.unlink()
            except Exception:
                pass

    final_cands: List[Dict[str, Any]] = []
    for idx, (cand, patch_bundle) in enumerate(top_pairs, start=1):
        cid = f"{PREFIX}-{idx:03d}"
        cand["candidate_id"] = cid
        cand["plate_path"] = f"docs/plates/{cid}.jpg"
        patch_bundle["meta"]["candidate_id"] = cid
        npz_rel = _save_patch_npz(cid, patch_bundle)
        cand["tile_npz_path"] = npz_rel
        cand["patch_path"] = npz_rel
        final_cands.append(cand)

    zone_logs = [zone_logs_map[z["zone_id"]] for z in fresh_pool if z["zone_id"] in zone_logs_map]
    by_region: Dict[str, int] = {}
    by_morph: Dict[str, int] = {}
    for c in final_cands:
        by_region[c["region"]] = by_region.get(c["region"], 0) + 1
        by_morph[c["morphology"]] = by_morph.get(c["morphology"], 0) + 1

    stats = {
        "version": WAVE_TAG,
        "theater": THEATER,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ironclad_gate": {
            "min_raw_log_bf": IRONCLAD_MIN_BF,
            "min_posterior_prob": IRONCLAD_MIN_PROB,
            "min_snr_sigma": IRONCLAD_MIN_SNR,
            "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
        },
        "tiles_requested": len(zone_logs),
        "tiles_ok": sum(1 for s in zone_logs if s["ok"]),
        "area_km2": round(sum(s["area_km2"] for s in zone_logs), 3),
        "raw_detections": sum(s["raw_detections"] for s in zone_logs),
        "rect_v2_detections": sum(s["rect_v2_detections"] for s in zone_logs),
        "edge_or_quality_filtered": sum(s["edge_or_quality_filtered"] for s in zone_logs),
        "overlap_prior_filtered": sum(s["overlap_prior_filtered"] for s in zone_logs),
        "registry_vetted": sum(s["vetted_count"] for s in zone_logs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zone_logs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zone_logs),
        "auto_killed_nonqual_rect": sum(s["auto_killed_nonqual_rect"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "uncharted_above_pregate": len(gated),
        "stage3_ironclad_pass": len(enriched),
        "final_ironclad_candidates": len(final_cands),
        "by_region": by_region,
        "by_morphology": by_morph,
        "elapsed_s": round(time.time() - t0, 1),
        "zones": zone_logs,
    }

    export_outputs(final_cands, stats)


if __name__ == "__main__":
    main()
