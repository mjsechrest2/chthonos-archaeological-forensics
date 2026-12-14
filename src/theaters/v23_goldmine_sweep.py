"""CHTHONOS v2.3 ("Operation Deep Field — Wave 6 Strict Goldmine Search").

High-yield, Ironclad-pre-filtered Wave 6 sweep across our 4 highest-yield theaters:
  1. FRANCE_LIDAR_HD  (20 fresh 0.5m IGN LiDAR HD tiles, ~7.2 km², CHT-FR-301..)
  2. NETHERLANDS_AHN4 (16 fresh 0.5m PDOK AHN4 tiles, ~5.8 km², CHT-NL-301..)
  3. MENA_ARID        (18 fresh z=18 Jordanian Black Desert basalt tiles, ~14.6 km², CHT-MENA-301..)
  4. GERMANY_NRW_DGM  (12 fresh 1.0m NRW DGM deep-interior tiles, ~7.7 km², CHT-DE-301..)

Safeguards:
  - Strict >=500m spatial clearance from ALL v1.0, v2.0, and v2.1 tiles & candidates.
  - Locked `data/validation/frozen_gates.json` (`platt_a=0.15391, platt_b=-0.682045`).
  - Pre-filtered to ONLY candidates clearing the Locked Frozen Ironclad Gate
    (`raw_log_bf >= 12.0855`, `posterior_prob >= 0.7646`).
  - Capped at ~12-14 top Tier-1 candidates per theater (max ~54 total) for crisp red-teaming.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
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
    _esri_placeholder_fraction,
    fetch_cop_dem,
    fetch_esri_imagery,
    fetch_sentinel1_sar,
    fetch_sentinel2_cropmark,
)
from src.core.detectors import detect_arid_optical_structures
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters import v21_deep_eu_sweep as eu_mod
from src.theaters import v21_france_sweep as fr_mod
from src.theaters.global_sweep import (
    _clean_registry_block,
    _crop_centered_2d,
    _estimate_cop_dem_slope_deg,
    _estimate_green_crop_fraction,
    _fetch_valid_optical,
    _is_esri_placeholder,
)
from src.theaters.v21_deep_mena_us_sweep import _save_npz as save_mena_npz
from src.theaters.v21_deep_mena_us_sweep import _veg_exg_metric

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "patches"
OUT_CANDS_JSON = DATA_DIR / "v23_goldmine_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v23_goldmine_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v23_goldmine_stats.json"

IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
MIN_CLEARANCE_M = 500.0


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Comprehensive v1.0 / v2.0 / v2.1 Exclusion Index (>=500m Hard Guard)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all v1.0, v2.0, and v2.1 JSON files under data/processed."""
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
        if fp.name.startswith("v23_goldmine"):
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass
    return pts


def min_dist_m(lat: float, lon: float, pts: List[Tuple[float, float]]) -> float:
    best = 1e9
    for plat, plon in pts:
        if abs(lat - plat) > 0.08 or abs(lon - plon) > 0.12:
            continue
        d = haversine_m(lat, lon, plat, plon)
        if d < best:
            best = d
    return best


def filter_fresh_zones(
    pool: List[Dict[str, Any]],
    prior_pts: List[Tuple[float, float]],
    target_n: int,
    min_prior_m: float = MIN_CLEARANCE_M,
    min_self_m: float = 750.0,
) -> List[Dict[str, Any]]:
    """Select up to target_n zones guaranteed >= min_prior_m from all prior points and >= min_self_m apart."""
    selected: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        d_prior = min_dist_m(lat, lon, prior_pts)
        if d_prior < min_prior_m:
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < min_self_m:
            continue
        zc = dict(z)
        zc["min_dist_to_prior_m"] = round(d_prior, 1)
        selected.append(zc)
        sel_pts.append((lat, lon))
        if len(selected) >= target_n:
            break
    return selected


# ---------------------------------------------------------------------------
# Fresh Wave 6 Goldmine Zone Pools
# ---------------------------------------------------------------------------

def _grid_zones(
    centers: List[Tuple[str, str, float, float]],
    offsets: List[Tuple[float, float]],
    theater: str,
    country: str,
    prefix: str,
    half_size_m: int,
    res_m: float,
    landcover: str,
    deep_woodland: bool = True,
    extra: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    zones: List[Dict[str, Any]] = []
    idx = 1
    for corridor, region, clat, clon in centers:
        for dlat, dlon in offsets:
            z: Dict[str, Any] = {
                "zone_id": f"{prefix}{300 + idx}",
                "theater": theater,
                "country": country,
                "region": region,
                "corridor": corridor,
                "lat": round(clat + dlat, 5),
                "lon": round(clon + dlon, 5),
                "half_size_m": half_size_m,
                "res_m": res_m,
                "landcover": landcover,
                "deep_woodland_interior": deep_woodland,
            }
            if extra:
                z.update(extra)
            zones.append(z)
            idx += 1
    return zones


def build_france_pool() -> List[Dict[str, Any]]:
    # Forêt de Haye (Lorraine), Forêt de Haguenau (Alsace), Forêt de Châtillon (Burgundy),
    # Forêt de Compiègne (Oise), Forêt de la Reine (Lorraine), Forêt de Tronçais (Allier)
    centers = [
        ("Forêt de Haye", "Lorraine — Forêt de Haye", 48.685, 6.085),
        ("Forêt de Haye", "Lorraine — Forêt de Haye South", 48.648, 6.075),
        ("Forêt de Haguenau", "Alsace — Forêt de Haguenau", 48.855, 7.875),
        ("Forêt de Haguenau", "Alsace — Forêt de Haguenau East", 48.842, 7.935),
        ("Forêt de Châtillon", "Burgundy — Forêt de Châtillon", 47.825, 4.665),
        ("Forêt de Châtillon", "Burgundy — Forêt de Châtillon East", 47.808, 4.725),
        ("Forêt de Compiègne", "Oise — Forêt de Compiègne", 49.395, 2.895),
        ("Forêt de Compiègne", "Oise — Forêt de Compiègne East", 49.375, 2.945),
        ("Forêt de la Reine", "Lorraine — Forêt de la Reine", 48.795, 5.815),
        ("Forêt de Tronçais", "Allier — Forêt de Tronçais", 46.635, 2.685),
    ]
    offsets = [
        (0.000, 0.000),
        (0.011, 0.015),
        (-0.011, -0.015),
        (0.011, -0.015),
        (-0.011, 0.015),
    ]
    return _grid_zones(
        centers, offsets, "FRANCE_LIDAR_HD", "France", "FR", 300, 0.5,
        "ancient_forest_canopy", True,
        {"target_archetype": "Gallo-Roman enclosures, Hallstatt/Bronze Age tumuli & ring-banks"},
    )


def build_nl_pool() -> List[Dict[str, Any]]:
    # Veluwe (Speulderbos, Vierhouten, Elspeet, Uddel, Kootwijk, Loenermark), Utrechtse Heuvelrug, Drenthe
    centers = [
        ("Veluwe — Speulderbos", "Gelderland — Veluwe Speulderbos", 52.255, 5.695),
        ("Veluwe — Vierhouten", "Gelderland — Veluwe Vierhouten", 52.325, 5.835),
        ("Veluwe — Elspeet", "Gelderland — Veluwe Elspeeterbos", 52.295, 5.775),
        ("Veluwe — Uddel", "Gelderland — Veluwe Uddel", 52.248, 5.775),
        ("Veluwe — Kootwijk", "Gelderland — Veluwe Kootwijk", 52.185, 5.775),
        ("Veluwe — Loenermark", "Gelderland — Veluwe Loenermark", 52.105, 6.005),
        ("Utrechtse Heuvelrug", "Utrecht — Utrechtse Heuvelrug", 52.065, 5.365),
        ("Drenthe", "Drenthe — Drents-Friese Wold / Boswachterij", 52.895, 6.555),
    ]
    offsets = [
        (0.000, 0.000),
        (0.010, 0.016),
        (-0.010, -0.016),
        (0.010, -0.016),
        (-0.010, 0.016),
    ]
    return _grid_zones(
        centers, offsets, "NETHERLANDS_AHN4", "Netherlands", "NL", 300, 0.5,
        "deep_beech_pine_forest", True,
    )


def build_de_pool() -> List[Dict[str, Any]]:
    # Wahner Heide, Senne, Königsforst, Kottenforst, Haard, Hohe Mark
    centers = [
        ("Wahner Heide", "NRW — Wahner Heide", 50.855, 7.165),
        ("Senne", "NRW — Senne Woods", 51.865, 8.715),
        ("Königsforst", "NRW — Königsforst", 50.925, 7.155),
        ("Kottenforst", "NRW — Kottenforst", 50.675, 7.055),
        ("Haard", "NRW — Die Haard", 51.695, 7.225),
        ("Hohe Mark", "NRW — Hohe Mark", 51.775, 7.065),
    ]
    offsets = [
        (0.000, 0.000),
        (0.011, 0.016),
        (-0.011, -0.016),
        (0.011, -0.016),
        (-0.011, 0.016),
    ]
    return _grid_zones(
        centers, offsets, "GERMANY_NRW_DGM", "Germany", "DE", 400, 1.0,
        "deep_pine_beech_forest", True,
    )


def build_mena_jordan_pool() -> List[Dict[str, Any]]:
    # Jordanian Black Desert basalt harraat (Harrat al-Sham): Wisad Pools, Qasr Burqu, Wadi Qattafi, Azraq East, Safawi
    centers = [
        ("Wisad Pools", "Jordan — Harrat al-Sham (Wisad Pools)", 31.925, 37.945),
        ("Wisad Pools South", "Jordan — Harrat al-Sham (Wisad South)", 31.865, 37.915),
        ("Qasr Burqu", "Jordan — Harrat al-Sham (Qasr Burqu)", 32.615, 37.965),
        ("Qasr Burqu West", "Jordan — Harrat al-Sham (Burqu West)", 32.585, 37.845),
        ("Wadi Qattafi", "Jordan — Harrat al-Sham (Wadi Qattafi)", 31.905, 37.485),
        ("Wadi Qattafi North", "Jordan — Harrat al-Sham (Qattafi North)", 31.985, 37.525),
        ("Azraq East", "Jordan — Harrat al-Sham (Azraq East)", 31.895, 37.145),
        ("Safawi", "Jordan — Harrat al-Sham (Safawi Basalt)", 32.225, 37.245),
        ("Safawi East", "Jordan — Harrat al-Sham (Safawi East)", 32.265, 37.425),
    ]
    offsets = [
        (0.000, 0.000),
        (0.015, 0.018),
        (-0.015, -0.018),
        (0.015, -0.018),
        (-0.015, 0.018),
        (0.030, 0.000),
    ]
    zones: List[Dict[str, Any]] = []
    idx = 1
    for corridor, region, clat, clon in centers:
        for dlat, dlon in offsets:
            zones.append({
                "zone_id": f"MN{300 + idx}",
                "theater": "MENA_ARID",
                "country": "Jordan",
                "region": region,
                "corridor": corridor,
                "lat": round(clat + dlat, 5),
                "lon": round(clon + dlon, 5),
                "half_size_m": 450,
                "zoom": 18,
                "landcover": "arid_basalt_harraat",
            })
            idx += 1
    return zones


# ---------------------------------------------------------------------------
# Theater 1: FRANCE_LIDAR_HD (reuses v21_france_sweep stages with 300-series IDs + Ironclad gate)
# ---------------------------------------------------------------------------

def run_france_goldmine(
    zones: List[Dict[str, Any]],
    prior_pts: List[Tuple[float, float]],
    cal: Dict[str, Any],
    max_forward: int = 14,
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    _log(f"\n[FRANCE_LIDAR_HD] Running {len(zones)} fresh 0.5m IGN LiDAR HD tiles...")
    t0 = time.time()
    raw_dets: List[Dict[str, Any]] = []
    zone_dtms: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    tiles_ok = 0
    area_km2 = 0.0

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {
            ex.submit(fr_mod._stage1_screen_zone, z, 3.2, 6, True, True): z
            for z in zones
        }
        for fut in as_completed(futs):
            z = futs[fut]
            try:
                zstat, dets, dtm_pack = fut.result()
                if dtm_pack is not None:
                    tiles_ok += 1
                    area_km2 += float(zstat.get("area_km2", 0.36))
                    zone_dtms[z["zone_id"]] = dtm_pack
                    for d in dets:
                        if min_dist_m(float(d["lat"]), float(d["lon"]), prior_pts) >= MIN_CLEARANCE_M:
                            raw_dets.append(d)
            except Exception as exc:
                _log(f"  [FR] {z['zone_id']} error: {exc}")

    _log(f"  [FR] Stage 1 complete: {tiles_ok}/{len(zones)} tiles ok ({area_km2:.2f} km²), {len(raw_dets)} screened dets")

    # Stage 2: Registry vetting + Ironclad pre-filter
    vetted: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(fr_mod._stage2_vet_one, d, cal) for d in raw_dets]
        for fut in as_completed(futs):
            try:
                det, reg, prelim = fut.result()
                if reg.get("osm_modern_kill") or reg.get("has_osm_modern_kill"):
                    continue
                if float(prelim.get("raw_log_bf", 0.0)) >= IRONCLAD_MIN_BF:
                    vetted.append((det, reg, prelim))
            except Exception:
                pass

    # Rank by preliminary raw_log_bf descending, max 2 per zone
    vetted.sort(key=lambda x: float(x[2].get("raw_log_bf", 0.0)), reverse=True)
    selected: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    per_zone: Dict[str, int] = {}
    for det, reg, _ in vetted:
        zid = str(det.get("_zone_id", det.get("zone_id", "")))
        if per_zone.get(zid, 0) >= 2:
            continue
        selected.append((det, reg))
        per_zone[zid] = per_zone.get(zid, 0) + 1
        if len(selected) >= max_forward:
            break

    # Stage 3: Full enrichment + patch save (CHT-FR-301..)
    final_cands: List[Dict[str, Any]] = []
    cid_num = 301
    for det, reg in selected:
        zid = str(det.get("_zone_id", det.get("zone_id", "")))
        if zid not in zone_dtms:
            continue
        dtm, dtm_meta = zone_dtms[zid]
        cid = f"CHT-FR-{cid_num:03d}"
        try:
            rec = fr_mod._stage3_enrich_candidate(cid, det, reg, dtm, dtm_meta, None, cal)
            if rec is None:
                continue
            sc = rec.get("scores", rec.get("bayesian_score", {}))
            bf = float(sc.get("raw_log_bf", rec.get("raw_log_bf", 0.0)))
            prob = float(sc.get("posterior_prob", rec.get("posterior_prob", 0.0)))
            if bf >= IRONCLAD_MIN_BF and prob >= IRONCLAD_MIN_PROB:
                rec["wave"] = "v2.3_wave6_goldmine"
                rec["raw_log_bf"] = round(bf, 4)
                rec["posterior_prob"] = round(prob, 4)
                final_cands.append(rec)
                cid_num += 1
            else:
                # Remove patch if it dropped below Ironclad gate after S2/optical
                pp = PATCHES_DIR / f"{cid}.npz"
                if pp.exists():
                    pp.unlink(missing_ok=True)
        except Exception as exc:
            _log(f"  [FR] Stage 3 {cid} error: {exc}")

    stats = {
        "theater": "FRANCE_LIDAR_HD",
        "tiles_requested": len(zones),
        "tiles_ok": tiles_ok,
        "area_km2": round(area_km2, 2),
        "stage1_dets": len(raw_dets),
        "stage2_ironclad_pass": len(vetted),
        "final_ironclad_candidates": len(final_cands),
        "elapsed_s": round(time.time() - t0, 1),
    }
    _log(f"  [FR] Done: {len(final_cands)} Ironclad candidates in {stats['elapsed_s']}s")
    return final_cands, stats


# ---------------------------------------------------------------------------
# Theater 3: MENA_ARID (Jordanian Black Desert z=18 + S1 RTC SAR + Ironclad gate)
# ---------------------------------------------------------------------------

def _probe_one_jordan_tile(zone: Dict[str, Any]) -> Optional[Tuple[Dict[str, Any], np.ndarray, Dict[str, Any], float, float]]:
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone.get("half_size_m", 450))
    zoom = int(zone.get("zoom", 18))
    try:
        rgb, meta = fetch_esri_imagery(lat, lon, half_size_m=half_m, zoom=zoom, use_cache=True)
        if rgb is None or rgb.ndim != 3 or rgb.shape[0] < 128:
            return None
        if _esri_placeholder_fraction(rgb) > 0.0 or _is_esri_placeholder(rgb):
            return None
        exg = float(_veg_exg_metric(rgb))
        if exg > 0.008:
            return None
        dem, dem_meta = fetch_cop_dem(lat, lon, half_size_m=half_m, use_cache=True)
        slope = float(_estimate_cop_dem_slope_deg(dem, dem_meta, lat, lon))
        if slope > 6.5:
            return None
        return zone, rgb, meta, slope, exg
    except Exception:
        return None


def run_mena_goldmine(
    pool: List[Dict[str, Any]],
    prior_pts: List[Tuple[float, float]],
    cal: Dict[str, Any],
    target_tiles: int = 18,
    max_forward: int = 14,
    workers: int = 6,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    _log(f"\n[MENA_ARID] Probing Jordanian Black Desert z=18 pool ({len(pool)} candidates) for {target_tiles} clean basalt tiles...")
    t0 = time.time()
    fresh_pool = filter_fresh_zones(pool, prior_pts, target_n=len(pool), min_prior_m=MIN_CLEARANCE_M, min_self_m=900.0)

    clean_tiles: List[Tuple[Dict[str, Any], np.ndarray, Dict[str, Any], float, float]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_probe_one_jordan_tile, z) for z in fresh_pool]
        for fut in as_completed(futs):
            res = fut.result()
            if res is not None:
                clean_tiles.append(res)
                if len(clean_tiles) >= target_tiles:
                    break
    clean_tiles = clean_tiles[:target_tiles]
    area_km2 = sum((2.0 * float(z["half_size_m"]) / 1000.0) ** 2 for z, *_ in clean_tiles)
    _log(f"  [MENA] Probed {len(clean_tiles)}/{target_tiles} crisp z=18 basalt tiles ({area_km2:.2f} km²)")

    # Stage 1: Arid optical structure detection
    raw_dets: List[Tuple[Dict[str, Any], Dict[str, Any], np.ndarray, Dict[str, Any], float, float]] = []
    for z, rgb, meta, slope, exg in clean_tiles:
        try:
            px_m = float(meta.get("pixel_size_m", 0.5))
            dets = detect_arid_optical_structures(
                rgb,
                px_m,
                meta,
                min_snr=3.2,
                max_candidates=10,
            )
            for d in dets:
                dlat, dlon = float(d["lat"]), float(d["lon"])
                if min_dist_m(dlat, dlon, prior_pts) < MIN_CLEARANCE_M:
                    continue
                d["zone_id"] = z["zone_id"]
                d["theater"] = "MENA_ARID"
                d["country"] = "Jordan"
                d["region"] = z["region"]
                d["corridor"] = z["corridor"]
                d["tile_slope_deg"] = round(slope, 2)
                d["tile_exg"] = round(exg, 5)
                raw_dets.append((d, z, rgb, meta, slope, exg))
        except Exception as exc:
            _log(f"  [MENA] {z['zone_id']} detect error: {exc}")

    _log(f"  [MENA] Stage 1 complete: {len(raw_dets)} arid basalt detections")

    # Stage 2 & 3: Registry vetting + S1 RTC SAR + S2 + locked Bayesian scoring + Ironclad gate
    def _vet_and_score(item):
        d, z, rgb, meta, slope, exg = item
        lat, lon = float(d["lat"]), float(d["lon"])
        reg = _clean_registry_block(vet_candidate_registries(lat, lon))
        if reg.get("osm_modern_kill") or reg.get("has_osm_modern_kill"):
            return None
        # Fetch S1 RTC SAR
        sar_feat: Dict[str, Any] = {}
        sar_arr = None
        try:
            s1, s1_meta = fetch_sentinel1_sar(lat, lon, half_size_m=200, use_cache=True)
            if isinstance(s1, dict) and s1.get("vv_db") is not None:
                vv = s1["vv_db"]
                sar_arr = _crop_centered_2d(vv, s1_meta, lat, lon, half_size_m=120)
                if sar_arr is not None and sar_arr.size >= 16:
                    c_h, c_w = sar_arr.shape
                    core = sar_arr[c_h // 4 : 3 * c_h // 4, c_w // 4 : 3 * c_w // 4]
                    sar_z = float((np.nanmean(core) - np.nanmean(sar_arr)) / max(float(np.nanstd(sar_arr)), 1e-3))
                    sar_feat = {
                        "sar_available": True,
                        "sar_vv_z": round(sar_z, 3),
                        "sar_coherence": float(s1.get("coherence_mean", 0.5)),
                    }
        except Exception:
            pass

        # Fetch S2 cropmark/soil
        s2_feat: Dict[str, Any] = {}
        try:
            s2, s2_meta = fetch_sentinel2_cropmark(lat, lon, half_size_m=200, use_cache=True)
            if s2 and s2_meta:
                s2_feat = extract_s2_features_at_point(s2, s2_meta, lat, lon)
        except Exception:
            pass

        score = score_candidate(
            detector_result=d,
            registry_vetting=reg,
            s2_features=s2_feat,
            sar_features=sar_feat,
            canopy_occluded=False,
            calibration_params=cal,
        )
        bf = float(score.get("raw_log_bf", 0.0))
        prob = float(score.get("posterior_prob", 0.0))
        if bf < IRONCLAD_MIN_BF or prob < IRONCLAD_MIN_PROB:
            return None
        return (bf, d, z, rgb, meta, reg, score, sar_arr, sar_feat, s2_feat)

    scored: List[Any] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_vet_and_score, it) for it in raw_dets]
        for fut in as_completed(futs):
            try:
                r = fut.result()
                if r is not None:
                    scored.append(r)
            except Exception:
                pass

    scored.sort(key=lambda x: x[0], reverse=True)
    final_cands: List[Dict[str, Any]] = []
    per_zone: Dict[str, int] = {}
    cid_num = 301

    for bf, d, z, rgb, meta, reg, score, sar_arr, sar_feat, s2_feat in scored:
        zid = str(z["zone_id"])
        if per_zone.get(zid, 0) >= 2:
            continue
        cid = f"CHT-MENA-{cid_num:03d}"
        lat, lon = float(d["lat"]), float(d["lon"])
        opt_patch, _, _ = _fetch_valid_optical(lat, lon, half_size_m=100, zoom=18)
        if opt_patch is None:
            opt_patch = rgb
        patch_path = PATCHES_DIR / f"{cid}.npz"
        save_mena_npz(
            patch_path,
            optical_rgb=opt_patch,
            sar_vv_db=sar_arr,
        )
        rec = {
            "candidate_id": cid,
            "theater": "MENA_ARID",
            "wave": "v2.3_wave6_goldmine",
            "country": "Jordan",
            "region": z["region"],
            "corridor": z["corridor"],
            "zone_id": zid,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "archetype": d.get("archetype", "arid_stone_enclosure"),
            "diameter_m": round(float(d.get("diameter_m", 0.0)), 1),
            "snr_sigma": round(float(d.get("snr_sigma", 0.0)), 2),
            "radial_score": round(float(d.get("radial_score", d.get("ortho_score", 0.0))), 3),
            "data_source": "Esri_z18_Basalt + S1_RTC_SAR",
            "patch_path": str(patch_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "registry_vetting": reg,
            "sar_features": sar_feat,
            "s2_features": s2_feat,
            "bayesian_score": score,
            "raw_log_bf": round(bf, 4),
            "posterior_prob": round(float(score.get("posterior_prob", 0.0)), 4),
            "tile_slope_deg": d.get("tile_slope_deg"),
            "tile_exg": d.get("tile_exg"),
        }
        final_cands.append(rec)
        per_zone[zid] = per_zone.get(zid, 0) + 1
        cid_num += 1
        if len(final_cands) >= max_forward:
            break

    stats = {
        "theater": "MENA_ARID",
        "tiles_requested": target_tiles,
        "tiles_ok": len(clean_tiles),
        "area_km2": round(area_km2, 2),
        "stage1_dets": len(raw_dets),
        "stage2_ironclad_pass": len(scored),
        "final_ironclad_candidates": len(final_cands),
        "elapsed_s": round(time.time() - t0, 1),
    }
    _log(f"  [MENA] Done: {len(final_cands)} Ironclad candidates in {stats['elapsed_s']}s")
    return final_cands, stats


# ---------------------------------------------------------------------------
# Export Combined v2.3 Goldmine Outputs
# ---------------------------------------------------------------------------

def export_outputs(all_cands: List[Dict[str, Any]], theater_stats: Dict[str, Any], total_elapsed_s: float) -> None:
    OUT_CANDS_JSON.parent.mkdir(parents=True, exist_ok=True)

    # Normalize top-level raw_log_bf / posterior_prob for uniform downstream consumption
    for c in all_cands:
        bs = c.get("scores", c.get("bayesian_score", {}))
        if "raw_log_bf" not in c and "raw_log_bf" in bs:
            c["raw_log_bf"] = round(float(bs["raw_log_bf"]), 4)
        if "posterior_prob" not in c and "posterior_prob" in bs:
            c["posterior_prob"] = round(float(bs["posterior_prob"]), 4)

    all_cands.sort(key=lambda x: float(x.get("raw_log_bf", 0.0)), reverse=True)

    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": "v2.3_wave6_goldmine",
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ironclad_gate": {"min_raw_log_bf": IRONCLAD_MIN_BF, "min_posterior_prob": IRONCLAD_MIN_PROB},
                "total_candidates": len(all_cands),
                "candidates": all_cands,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    csv_cols = [
        "candidate_id", "theater", "country", "region", "zone_id",
        "lat", "lon", "archetype", "diameter_m", "snr_sigma",
        "raw_log_bf", "posterior_prob", "patch_path",
    ]
    with OUT_CANDS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_cols, extrasaction="ignore")
        w.writeheader()
        for c in all_cands:
            w.writerow(c)

    total_tiles = sum(int(s.get("tiles_ok", 0)) for s in theater_stats.values())
    total_area = round(sum(float(s.get("area_km2", 0.0)) for s in theater_stats.values()), 2)
    OUT_STATS_JSON.write_text(
        json.dumps(
            {
                "version": "v2.3_wave6_goldmine",
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "total_tiles_ok": total_tiles,
                "total_area_km2": total_area,
                "total_ironclad_candidates": len(all_cands),
                "elapsed_s": round(total_elapsed_s, 1),
                "theaters": theater_stats,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    _log(f"\n[EXPORT] Wrote {len(all_cands)} Ironclad candidates -> {OUT_CANDS_JSON.name}, {OUT_CANDS_CSV.name}, {OUT_STATS_JSON.name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v2.3 Wave 6 Strict Goldmine Sweep")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--only", type=str, default="", help="Comma-separated theaters to run (merges with existing)")
    args = parser.parse_args()

    only_set = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else set()

    t_start = time.time()
    cal = load_frozen_gates()
    prior_pts = load_all_prior_points()
    _log(f"[v2.3] Loaded {len(prior_pts)} prior v1.0/v2.0/v2.1 exclusion points (min clearance >= {MIN_CLEARANCE_M}m)")

    fr_zones = filter_fresh_zones(build_france_pool(), prior_pts, target_n=20)
    nl_zones = filter_fresh_zones(build_nl_pool(), prior_pts, target_n=16)
    de_zones = filter_fresh_zones(build_de_pool(), prior_pts, target_n=12)
    _log(f"[v2.3] Fresh tiles selected: FR={len(fr_zones)}, NL={len(nl_zones)}, DE={len(de_zones)}, MENA target=18")

    all_cands: List[Dict[str, Any]] = []
    theater_stats: Dict[str, Any] = {}
    if only_set and OUT_CANDS_JSON.exists() and OUT_STATS_JSON.exists():
        prev_c = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8")).get("candidates", [])
        prev_s = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8")).get("theaters", {})
        all_cands = [c for c in prev_c if c.get("theater") not in only_set]
        theater_stats = {k: v for k, v in prev_s.items() if k not in only_set}

    # 1. FRANCE_LIDAR_HD
    if not only_set or "FRANCE_LIDAR_HD" in only_set:
        fr_cands, fr_stats = run_france_goldmine(fr_zones, prior_pts, cal, max_forward=14, workers=args.workers)
        all_cands.extend(fr_cands)
        theater_stats["FRANCE_LIDAR_HD"] = fr_stats

    # 2. NETHERLANDS_AHN4 (reuses v21_deep_eu_sweep.run_theater with 300-series IDs + Ironclad gate)
    if not only_set or "NETHERLANDS_AHN4" in only_set:
        _log(f"\n[NETHERLANDS_AHN4] Running {len(nl_zones)} fresh 0.5m PDOK AHN4 tiles...")
        nl_cands, nl_stats = eu_mod.run_theater(
            theater="NETHERLANDS_AHN4",
            zones=nl_zones,
            existing_pts=prior_pts,
            calibration_params=cal,
            max_forward_per_theater=14,
            max_per_zone=2,
            min_raw_bf=IRONCLAD_MIN_BF,
            id_start=301,
            workers=args.workers,
            flat_isolated=True,
            barrow_strict=True,
        )
        nl_cands = [
            c for c in nl_cands
            if float(c.get("scores", c.get("bayesian_score", {})).get("raw_log_bf", c.get("raw_log_bf", 0.0))) >= IRONCLAD_MIN_BF
            and float(c.get("scores", c.get("bayesian_score", {})).get("posterior_prob", c.get("posterior_prob", 0.0))) >= IRONCLAD_MIN_PROB
        ]
        for c in nl_cands:
            c["wave"] = "v2.3_wave6_goldmine"
        all_cands.extend(nl_cands)
        theater_stats["NETHERLANDS_AHN4"] = {
            "theater": "NETHERLANDS_AHN4",
            "tiles_requested": len(nl_zones),
            "tiles_ok": nl_stats.get("tiles_ok", len(nl_zones)),
            "area_km2": nl_stats.get("area_km2", round(len(nl_zones) * 0.36, 2)),
            "final_ironclad_candidates": len(nl_cands),
        }

    # 3. MENA_ARID (Jordanian Black Desert z=18 + S1 RTC SAR)
    if not only_set or "MENA_ARID" in only_set:
        mena_cands, mena_stats = run_mena_goldmine(
            build_mena_jordan_pool(), prior_pts, cal, target_tiles=18, max_forward=14, workers=max(4, args.workers)
        )
        all_cands.extend(mena_cands)
        theater_stats["MENA_ARID"] = mena_stats

    # 4. GERMANY_NRW_DGM (reuses v21_deep_eu_sweep.run_theater with 300-series IDs + Ironclad gate)
    if not only_set or "GERMANY_NRW_DGM" in only_set:
        _log(f"\n[GERMANY_NRW_DGM] Running {len(de_zones)} fresh 1.0m NRW DGM tiles...")
        de_cands, de_stats = eu_mod.run_theater(
            theater="GERMANY_NRW_DGM",
            zones=de_zones,
            existing_pts=prior_pts,
            calibration_params=cal,
            max_forward_per_theater=12,
            max_per_zone=2,
            min_raw_bf=IRONCLAD_MIN_BF,
            id_start=301,
            workers=args.workers,
            flat_isolated=True,
            barrow_strict=True,
        )
        de_cands = [
            c for c in de_cands
            if float(c.get("scores", c.get("bayesian_score", {})).get("raw_log_bf", c.get("raw_log_bf", 0.0))) >= IRONCLAD_MIN_BF
            and float(c.get("scores", c.get("bayesian_score", {})).get("posterior_prob", c.get("posterior_prob", 0.0))) >= IRONCLAD_MIN_PROB
        ]
        for c in de_cands:
            c["wave"] = "v2.3_wave6_goldmine"
        all_cands.extend(de_cands)
        theater_stats["GERMANY_NRW_DGM"] = {
            "theater": "GERMANY_NRW_DGM",
            "tiles_requested": len(de_zones),
            "tiles_ok": de_stats.get("tiles_ok", len(de_zones)),
            "area_km2": de_stats.get("area_km2", round(len(de_zones) * 0.64, 2)),
            "final_ironclad_candidates": len(de_cands),
        }

    export_outputs(all_cands, theater_stats, time.time() - t_start)


if __name__ == "__main__":
    main()
