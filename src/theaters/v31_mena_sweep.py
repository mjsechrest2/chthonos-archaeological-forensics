"""CHTHONOS v3.1 ("Operation New Horizons") — Wave 9 High-Yield Arid MENA Discovery Sweep.

Executes Wave 9 MENA_ARID discovery sweep (CHT-MENA-601..) across 32 fresh crisp basalt
harraat tiles (~25.92 km²):
  - Jordanian Black Desert (Harrat al-Sham, 20 fresh z=18 tiles):
      Wisad Pools, Qasr Burqu, Wadi Qattafi, Jabal Qurma, Azraq East, Safawi, Ruwayshid
  - Saudi Arabia (12 fresh z=17/18 tiles):
      Harrat Khaybar, Harrat Uwayrid, AlUla periphery, Harrat Rahat

Uses the exact proven Wave 5 MENA pipeline:
  fetch_esri_imagery (placeholder_frac == 0.0) -> fetch_sentinel1_sar -> fetch_cop_dem ->
  detect_arid_optical_structures -> score_candidate(..., calibration_params=gates) ->
  Wikidata/OSM registry vetting -> slope <= 6.5 deg, ExG <= 0.008.

Strict Tier-1 Ironclad Pre-Filter:
  Forwards ONLY candidates clearing the Locked Frozen Ironclad Gate
  (raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5, radial_or_ortho_score >= 0.51),
  capped at top 24 Tier-1 candidates with 600-series IDs (CHT-MENA-601..).

Strict >=500m clearance enforced against ALL prior tiles and candidates (v1.0–v3.0).

Strict ownership:
  - src/theaters/v31_mena_sweep.py
  - data/processed/v31_mena_zones.json
  - data/processed/v31_mena_candidates.json / .csv
  - data/processed/v31_mena_stats.json
  - data/processed/patches/CHT-MENA-6*.npz
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters.global_sweep import (
    _clean_registry_block,
    _crop_centered_2d,
    _estimate_cop_dem_slope_deg,
    _estimate_green_crop_fraction,
    _is_esri_placeholder,
)
from src.theaters.v2_expansion_sweep import get_mena_wave4_zones
from src.theaters.v21_deep_mena_us_sweep import (
    _veg_exg_metric,
    get_mena_jordan_pool,
    get_mena_saudi_pool,
)

DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_PROCESSED / "patches"
OUT_ZONES_JSON = DATA_PROCESSED / "v31_mena_zones.json"
OUT_CANDS_JSON = DATA_PROCESSED / "v31_mena_candidates.json"
OUT_CANDS_CSV = DATA_PROCESSED / "v31_mena_candidates.csv"
OUT_STATS_JSON = DATA_PROCESSED / "v31_mena_stats.json"

MAX_SLOPE_DEG = 6.5
MAX_EXG = 0.008
MAX_GREEN_FRAC = 0.10
MIN_CLEARANCE_PRIOR_M = 500.0
MIN_TILE_CENTER_CLEARANCE_M = 1100.0
MIN_INTRA_WAVE_CAND_SEP_M = 80.0


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Load ALL Prior Exclusion Points (v1.0 - v3.0, >=500m non-overlap guarantee)
# ---------------------------------------------------------------------------

def load_all_prior_exclusion_points() -> List[Tuple[float, float, str]]:
    """Collect every prior tile center & candidate coordinate across all waves."""
    pts: List[Tuple[float, float, str]] = []
    seen = set()

    def _add(lat: float, lon: float, label: str) -> None:
        key = (round(lat, 5), round(lon, 5))
        if key not in seen:
            seen.add(key)
            pts.append((lat, lon, label))

    # 1. Scan ALL JSON files in data/processed (excluding our own v31_mena_* outputs)
    for p in DATA_PROCESSED.rglob("*.json"):
        if p.name.startswith("v31_mena"):
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        items: List[Any] = []
        if isinstance(doc, list):
            items = doc
        elif isinstance(doc, dict):
            for k in ("zones", "candidates", "survivors", "results"):
                val = doc.get(k)
                if isinstance(val, list):
                    items.extend(val)
        for it in items:
            if isinstance(it, dict) and "lat" in it and "lon" in it:
                try:
                    lat = float(it["lat"])
                    lon = float(it["lon"])
                    lbl = str(it.get("candidate_id") or it.get("zone_id") or p.name)
                    _add(lat, lon, lbl)
                except Exception:
                    continue

    # 2. Hardcoded prior MENA pools (Wave 4 & Wave 5)
    for z in get_mena_wave4_zones() + get_mena_jordan_pool() + get_mena_saudi_pool():
        _add(float(z["lat"]), float(z["lon"]), str(z.get("zone_id", "")))

    return pts


def is_clear_of_prior(
    lat: float,
    lon: float,
    excl_pts: List[Tuple[float, float, str]],
    min_dist_m: float = MIN_CLEARANCE_PRIOR_M,
) -> bool:
    for elat, elon, _ in excl_pts:
        if abs(lat - elat) > 0.025 or abs(lon - elon) > 0.035:
            continue
        if haversine_m(lat, lon, elat, elon) < min_dist_m:
            return False
    return True


def _save_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


# ---------------------------------------------------------------------------
# Wave 9 MENA_ARID Candidate Pools (Jordan 20 @ z=18 + Saudi 12 @ z=17/18)
# Interleaved across all target corridors for balanced geographic coverage.
# ---------------------------------------------------------------------------

def get_mena_wave9_jordan_pool() -> List[Dict[str, Any]]:
    """35 fresh Jordanian Black Desert (Harrat al-Sham) basalt sectors across 7 corridors."""
    raw = [
        # Round 1: one per corridor
        ("MENAW9-JO-01", "Jordan", "Harrat al-Sham - Wisad Pools North-West Basalt Wheel Corridor", 32.028, 37.452),
        ("MENAW9-JO-02", "Jordan", "Harrat al-Sham - Qasr Burqu North-Central Kite & Wheel Plain", 32.724, 37.958),
        ("MENAW9-JO-03", "Jordan", "Harrat al-Sham - Wadi Qattafi Central-East Basalt Mesa", 31.868, 37.385),
        ("MENAW9-JO-04", "Jordan", "Harrat al-Sham - Jabal Qurma North-East Basalt Wheel Plain", 31.805, 37.278),
        ("MENAW9-JO-05", "Jordan", "Harrat al-Sham - Azraq East Far-South Basalt Harra", 31.812, 37.118),
        ("MENAW9-JO-06", "Jordan", "Harrat al-Sham - Safawi North-East Basalt Kite Plain", 32.352, 37.445),
        ("MENAW9-JO-07", "Jordan", "Harrat al-Sham - Ruwayshid West-South Basalt Kite Corridor", 32.455, 37.942),
        # Round 2
        ("MENAW9-JO-08", "Jordan", "Harrat al-Sham - Wisad Pools East-Northeast Compound Plateau", 31.982, 37.648),
        ("MENAW9-JO-09", "Jordan", "Harrat al-Sham - Qasr Burqu East-Southeast Basalt Harra", 32.578, 38.018),
        ("MENAW9-JO-10", "Jordan", "Harrat al-Sham - Wadi Qattafi North-West Lava Shelf", 31.932, 37.312),
        ("MENAW9-JO-11", "Jordan", "Harrat al-Sham - Jabal Qurma South-East Cairn & Wheel Field", 31.732, 37.292),
        ("MENAW9-JO-12", "Jordan", "Harrat al-Sham - Azraq East North-Central Harra Shelf", 31.882, 37.168),
        ("MENAW9-JO-13", "Jordan", "Harrat al-Sham - Safawi Central-East Wheel & Kite Field", 32.212, 37.468),
        ("MENAW9-JO-14", "Jordan", "Harrat al-Sham - Ruwayshid Far-Southwest Harra Fringe", 32.392, 38.045),
        # Round 3
        ("MENAW9-JO-15", "Jordan", "Harrat al-Sham - Wisad Pools South-East Basalt Wheel Shelf", 31.915, 37.595),
        ("MENAW9-JO-16", "Jordan", "Harrat al-Sham - Qasr Burqu West-Northwest Kite Field", 32.675, 37.828),
        ("MENAW9-JO-17", "Jordan", "Harrat al-Sham - Wadi Qattafi South-West Basalt Terrace", 31.815, 37.352),
        ("MENAW9-JO-18", "Jordan", "Harrat al-Sham - Jabal Qurma West Basalt Enclosure Plain", 31.758, 37.195),
        ("MENAW9-JO-19", "Jordan", "Harrat al-Sham - Azraq East North-East Basalt Plain", 31.948, 37.228),
        ("MENAW9-JO-20", "Jordan", "Harrat al-Sham - Safawi South-Central Lava Plateau", 32.142, 37.372),
        ("MENAW9-JO-21", "Jordan", "Harrat al-Sham - Ruwayshid North-West Basalt Shelf", 32.532, 38.035),
        # Round 4 (high-yield Wisad / Burqu / Qattafi / Safawi backup & depth)
        ("MENAW9-JO-22", "Jordan", "Harrat al-Sham - Wisad Pools Far-North Basalt Wheel Field", 32.055, 37.528),
        ("MENAW9-JO-23", "Jordan", "Harrat al-Sham - Qasr Burqu South-West Harra Terrace", 32.538, 37.835),
        ("MENAW9-JO-24", "Jordan", "Harrat al-Sham - Wadi Qattafi East-Northeast Wheel Plain", 31.918, 37.438),
        ("MENAW9-JO-25", "Jordan", "Harrat al-Sham - Jabal Qurma Far-East Basalt Shelf", 31.788, 37.338),
        ("MENAW9-JO-26", "Jordan", "Harrat al-Sham - Azraq East South-East Lava Field", 31.855, 37.215),
        ("MENAW9-JO-27", "Jordan", "Harrat al-Sham - Safawi North-West Basalt Margin", 32.285, 37.315),
        ("MENAW9-JO-28", "Jordan", "Harrat al-Sham - Ruwayshid South-Central Kite Plain", 32.332, 38.015),
        # Round 5 (extra reserves to guarantee 20 crisp z=18 tiles)
        ("MENAW9-JO-29", "Jordan", "Harrat al-Sham - Wisad Pools South-West Basalt Mesa", 31.862, 37.492),
        ("MENAW9-JO-30", "Jordan", "Harrat al-Sham - Qasr Burqu Far-North-East Harra", 32.712, 38.015),
        ("MENAW9-JO-31", "Jordan", "Harrat al-Sham - Wisad Pools Far-East Lava Shelf", 31.942, 37.672),
        ("MENAW9-JO-32", "Jordan", "Harrat al-Sham - Safawi East-Northeast Basalt Plain", 32.295, 37.535),
        ("MENAW9-JO-33", "Jordan", "Harrat al-Sham - Wadi Qattafi North Basalt Plain", 31.978, 37.395),
        ("MENAW9-JO-34", "Jordan", "Harrat al-Sham - Qasr Burqu Central-South Kite Plain", 32.492, 37.925),
        ("MENAW9-JO-35", "Jordan", "Harrat al-Sham - Wisad Pools Central-North Wheel Plain", 32.042, 37.595),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "MENA_ARID",
            "country": country,
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 450,
            "area_km2": 0.81,
            "require_z18": True,
        }
        for zid, country, reg, lat, lon in raw
    ]


def get_mena_wave9_saudi_pool() -> List[Dict[str, Any]]:
    """24 fresh Saudi Arabia basalt harraat sectors across Khaybar, Uwayrid, AlUla, Rahat."""
    raw = [
        # Round 1
        ("MENAW9-SA-01", "Saudi Arabia", "Harrat Khaybar - North-West Mustatil & Kite Field", 26.012, 39.965),
        ("MENAW9-SA-02", "Saudi Arabia", "Harrat Uwayrid - North-Central Mustatil Plateau", 26.835, 37.645),
        ("MENAW9-SA-03", "Saudi Arabia", "AlUla North-East - Basalt Funerary & Kite Plain", 26.995, 38.175),
        ("MENAW9-SA-04", "Saudi Arabia", "Harrat Rahat North-West - Basalt Kite & Pendant Field", 24.215, 39.815),
        # Round 2
        ("MENAW9-SA-05", "Saudi Arabia", "Harrat Khaybar - Central-West Pendant & Kite Corridor", 25.885, 39.955),
        ("MENAW9-SA-06", "Saudi Arabia", "Harrat Uwayrid - Central-West Basalt Enclosure Shelf", 26.695, 37.565),
        ("MENAW9-SA-07", "Saudi Arabia", "AlUla East-Northeast - Mustatil & Pendant Terrace", 26.855, 38.335),
        ("MENAW9-SA-08", "Saudi Arabia", "Harrat Rahat Central-North - Lava Wheel & Kite Plain", 24.025, 39.885),
        # Round 3
        ("MENAW9-SA-09", "Saudi Arabia", "Harrat Khaybar - East-Central Basalt Kite Plain", 25.785, 40.195),
        ("MENAW9-SA-10", "Saudi Arabia", "Harrat Uwayrid - South-East Mustatil & Avenue Plain", 26.585, 37.745),
        ("MENAW9-SA-11", "Saudi Arabia", "AlUla South-East - Basalt Kite & Cairn Shelf", 26.655, 38.245),
        ("MENAW9-SA-12", "Saudi Arabia", "Harrat Rahat Central-South - Basalt Mustatil Plateau", 23.815, 39.985),
        # Round 4 (reserves)
        ("MENAW9-SA-13", "Saudi Arabia", "Harrat Khaybar - South-West Lava Kite & Pendant Field", 25.635, 39.945),
        ("MENAW9-SA-14", "Saudi Arabia", "Harrat Uwayrid - Far-North Basalt Shelf", 26.865, 37.545),
        ("MENAW9-SA-15", "Saudi Arabia", "AlUla North-Central - Basalt Mustatil Plain", 26.915, 38.285),
        ("MENAW9-SA-16", "Saudi Arabia", "Harrat Rahat North-East - Harra Stone Enclosure Plain", 24.135, 40.025),
        # Round 5 (extra reserves)
        ("MENAW9-SA-17", "Saudi Arabia", "Harrat Khaybar - Far-North-East Kite & Mustatil Field", 26.085, 40.145),
        ("MENAW9-SA-18", "Saudi Arabia", "Harrat Khaybar - South-East Basalt Pendant Plain", 25.665, 40.155),
        ("MENAW9-SA-19", "Saudi Arabia", "Harrat Uwayrid - South-Central Lava Terrace", 26.525, 37.685),
        ("MENAW9-SA-20", "Saudi Arabia", "AlUla East-Southeast - Funerary Avenue Corridor", 26.745, 38.345),
        ("MENAW9-SA-21", "Saudi Arabia", "Harrat Rahat South-East - Basalt Kite Plain", 23.695, 40.085),
        ("MENAW9-SA-22", "Saudi Arabia", "Harrat Khaybar - Central-North Basalt Shelf", 25.925, 40.095),
        ("MENAW9-SA-23", "Saudi Arabia", "Harrat Uwayrid - East Rim Basalt Plateau", 26.735, 37.755),
        ("MENAW9-SA-24", "Saudi Arabia", "Harrat Rahat West-Central - Lava Pendant Corridor", 23.925, 39.845),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "MENA_ARID",
            "country": country,
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 450,
            "area_km2": 0.81,
            "require_z18": False,  # z=18 preferred, z=17 allowed if placeholder_frac == 0
        }
        for zid, country, reg, lat, lon in raw
    ]


# ---------------------------------------------------------------------------
# Tile Probing (placeholder_frac == 0.0, slope <= 6.5 deg, ExG <= 0.008)
# ---------------------------------------------------------------------------

def probe_mena_tiles(
    pool: List[Dict[str, Any]],
    target_n: int,
    excl_pts: List[Tuple[float, float, str]],
    label: str,
    workers: int = 6,
) -> List[Dict[str, Any]]:
    _log(f"\n=== [WAVE 9 MENA PROBE: {label}] Probing {len(pool)} candidate tiles (target={target_n}) ===")

    def _probe_one(z: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        lat, lon = float(z["lat"]), float(z["lon"])
        if not is_clear_of_prior(lat, lon, excl_pts, MIN_TILE_CENTER_CLEARANCE_M):
            _log(f"  [SKIP-EXCL] {z['zone_id']} within {MIN_TILE_CENTER_CLEARANCE_M:.0f}m of prior tile/cand")
            return None
        req_z18 = bool(z.get("require_z18", False))
        zoom_used = None
        rgb = None
        for zm in ([18] if req_z18 else [18, 17]):
            try:
                img, _meta = fetch_esri_imagery(lat, lon, half_size_m=180.0, zoom=zm, min_zoom=zm, use_cache=True)
                pfrac = float(_esri_placeholder_fraction(img))
                if pfrac == 0.0 and not _is_esri_placeholder(img):
                    rgb = img
                    zoom_used = zm
                    break
            except Exception:
                continue
        if rgb is None or zoom_used is None:
            _log(f"  [FAIL-IMG]  {z['zone_id']} (no placeholder-free z={18 if req_z18 else '18/17'})")
            return None

        exg = _veg_exg_metric(rgb)
        grn_frac = _estimate_green_crop_fraction(rgb)
        if exg > MAX_EXG or grn_frac > MAX_GREEN_FRAC:
            _log(f"  [FAIL-VEG]  {z['zone_id']} ExG={exg:.4f} (>{MAX_EXG}) grn={grn_frac:.3f}")
            return None

        slope = 0.0
        try:
            dem, dmeta = fetch_cop_dem(lat, lon, half_size_m=300.0, res_m=30.0, use_cache=True)
            slope = _estimate_cop_dem_slope_deg(dem, dmeta, lat, lon)
        except Exception:
            pass
        if slope > MAX_SLOPE_DEG:
            _log(f"  [FAIL-SLP]  {z['zone_id']} slope={slope:.2f}° > {MAX_SLOPE_DEG}°")
            return None

        z_ok = dict(z)
        z_ok["verified_zoom"] = zoom_used
        z_ok["placeholder_frac"] = 0.0
        z_ok["exg_mean"] = round(exg, 4)
        z_ok["green_frac"] = round(grn_frac, 4)
        z_ok["slope_deg"] = round(slope, 2)
        _log(f"  [OK]        {z['zone_id']:12s} | z={zoom_used} | slope={slope:.2f}° ExG={exg:.4f} | {z['region']}")
        return z_ok

    verified: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(_probe_one, pool):
            if res is not None:
                # Also ensure no intra-pool overlap (< 1000m)
                if all(haversine_m(res["lat"], res["lon"], v["lat"], v["lon"]) >= 1000.0 for v in verified):
                    verified.append(res)

    selected = verified[:target_n]
    _log(f"=== [WAVE 9 MENA PROBE: {label}] Verified {len(verified)}/{len(pool)}, selected {len(selected)} ===")
    return selected


# ---------------------------------------------------------------------------
# Wave 9 MENA_ARID Sweep Runner
# ---------------------------------------------------------------------------

def run_mena_wave9(
    cal: Dict[str, Any],
    excl_pts: List[Tuple[float, float, str]],
    jo_target: int = 20,
    sa_target: int = 12,
    max_forward: int = 24,
    workers: int = 4,
    limit_zones: int = 0,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()

    min_log_bf = float(cal.get("min_raw_log_bf", 12.0855))
    min_post_p = float(cal.get("min_posterior_prob", 0.7646))
    min_snr = float(cal.get("min_snr_sigma", 3.5))
    min_sym = max(0.53, float(cal.get("min_radial_or_ortho_score", 0.51)))

    if limit_zones > 0:
        jo_target = max(1, (limit_zones * 20) // 32)
        sa_target = max(0, limit_zones - jo_target)

    jo_zones = probe_mena_tiles(
        get_mena_wave9_jordan_pool(), jo_target, excl_pts, "Jordan Black Desert z=18", workers=6
    )
    sa_zones = (
        probe_mena_tiles(
            get_mena_wave9_saudi_pool(), sa_target, excl_pts, "Saudi Harraat z=17/18", workers=6
        )
        if sa_target > 0
        else []
    )
    zones = jo_zones + sa_zones
    if limit_zones > 0:
        zones = zones[:limit_zones]

    OUT_ZONES_JSON.write_text(
        json.dumps(
            {
                "campaign": "CHTHONOS v3.1 Wave 9 MENA_ARID",
                "generated_utc": datetime.now(timezone.utc).isoformat(),
                "jordan_tiles": len(jo_zones),
                "saudi_tiles": len(sa_zones),
                "total_tiles": len(zones),
                "zones": zones,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    _log(
        f"\n=== [V3.1 WAVE 9] MENA_ARID: running {len(zones)} verified basalt harraat tiles "
        f"(JO={len(jo_zones)}, SA={len(sa_zones)}) | Ironclad Gate: BF>={min_log_bf:.4f}, P>={min_post_p:.4f} ==="
    )

    stats: Dict[str, Any] = {
        "campaign": "CHTHONOS v3.1 Wave 9 MENA_ARID",
        "theater": "MENA_ARID",
        "wave": "v31_new_horizons_wave9",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "calibration_frozen": bool(cal.get("frozen", False)),
        "ironclad_gate": {
            "min_raw_log_bf": min_log_bf,
            "min_posterior_prob": min_post_p,
            "min_snr_sigma": min_snr,
            "min_radial_or_ortho_score": min_sym,
            "max_slope_deg": MAX_SLOPE_DEG,
            "max_exg": MAX_EXG,
        },
        "tiles_attempted": len(zones),
        "tiles_screened": 0,
        "jordan_tiles": len(jo_zones),
        "saudi_tiles": len(sa_zones),
        "total_area_km2": 0.0,
        "raw_detections": 0,
        "passed_geom_slope_filter": 0,
        "auto_killed_modern": 0,
        "auto_killed_known": 0,
        "below_ironclad_gate": 0,
        "tier1_ironclad_pool": 0,
        "forwarded_to_redteam": 0,
        "jordan_forwarded": 0,
        "saudi_forwarded": 0,
        "elapsed_s": 0.0,
    }

    def _run_one(z: Dict[str, Any]):
        zid = z["zone_id"]
        lat, lon = float(z["lat"]), float(z["lon"])
        half_m = float(z.get("half_size_m", 450))
        zm = int(z.get("verified_zoom", 18))
        try:
            rgb, rgb_meta = fetch_esri_imagery(lat, lon, half_size_m=half_m, zoom=zm, min_zoom=zm, use_cache=True)
            if float(_esri_placeholder_fraction(rgb)) > 0.0 or _is_esri_placeholder(rgb):
                _log(f"  [SKIP-PH]   {zid}: full tile contained Esri placeholder")
                return [], False, 0.0, 0, 0, 0, 0, 0
        except Exception as exc:
            _log(f"  [ERR]       {zid}: {exc}")
            return [], False, 0.0, 0, 0, 0, 0, 0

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

        pix_m = float(rgb_meta.get("pixel_size_m", 0.6))
        raw_cands = detect_arid_optical_structures(
            rgb, pix_m, rgb_meta, sar_dict=sar_d, sar_meta=sar_m, min_snr=3.4, max_candidates=16
        )

        promising = []
        for c in raw_cands:
            clat, clon = float(c["lat"]), float(c["lon"])
            if not is_clear_of_prior(clat, clon, excl_pts, MIN_CLEARANCE_PRIOR_M):
                continue
            slp = _estimate_cop_dem_slope_deg(cop_dem, cop_m, clat, clon)
            c["mean_slope_deg"] = slp
            if slp > MAX_SLOPE_DEG:
                continue
            if float(c.get("radial_or_ortho_score", 0.0)) < min_sym:
                continue
            if float(c.get("diameter_or_length_m", 0.0)) < 18.0:
                continue
            if float(c.get("plow_fft_score", 0.0)) > 0.48:
                continue
            if float(c.get("snr_sigma", 0.0)) < min_snr:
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
                    clat, clon, half_size_m=patch_half_m, zoom=zm, min_zoom=zm, use_cache=True
                )
                if float(_esri_placeholder_fraction(opt_rgb)) > 0.0 or _is_esri_placeholder(opt_rgb):
                    continue
            except Exception:
                continue

            patch_exg = _veg_exg_metric(opt_rgb)
            patch_grn = _estimate_green_crop_fraction(opt_rgb)
            if patch_exg > MAX_EXG or patch_grn > MAX_GREEN_FRAC:
                continue

            scores = score_candidate(
                cand,
                s2_features=None,
                sar_features=cand.get("meta_features", {}),
                registry_vetting=reg,
                canopy_occluded=False,
                calibration_params=cal,
            )

            # Strict Tier-1 Ironclad Gate Pre-Filter
            if (
                float(scores["raw_log_bf"]) < min_log_bf
                or float(scores["posterior_prob"]) < min_post_p
                or float(scores.get("snr_sigma", 0.0)) < min_snr
            ):
                below_gate += 1
                continue

            opt_px = float(opt_meta.get("pixel_size_m", 0.6))
            opt_z = opt_meta.get("zoom", zm)
            sar_vv = _crop_centered_2d(sar_d.get("vv") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            sar_vh = _crop_centered_2d(sar_d.get("vh") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            sar_rat = _crop_centered_2d(
                sar_d.get("vv_vh_ratio") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8
            )
            dem_c = _crop_centered_2d(cop_dem, cop_m, clat, clon, max(patch_half_m, 240.0), min_px=6)

            sources = [f"Esri_z{opt_z}_{opt_px:.2f}m_Optical"]
            if sar_d is not None:
                sources.append("Sentinel1_RTC_SAR")
            if cop_dem is not None:
                sources.append("COP_DEM_GLO30")

            out.append(
                {
                    "theater": "MENA_ARID",
                    "country": z["country"],
                    "region": z["region"],
                    "zone_id": zid,
                    "lat": round(clat, 6),
                    "lon": round(clon, 6),
                    "morphology": str(cand["morphology"]),
                    "diameter_or_length_m": round(diam_m, 1),
                    "width_m": round(float(cand.get("width_m", diam_m)), 1),
                    "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                    "mean_slope_deg": round(float(cand.get("mean_slope_deg", 0.0)), 2),
                    "patch_exg": round(float(patch_exg), 4),
                    "canopy_occluded": False,
                    "data_sources": sources,
                    "scores": scores,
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
                                "country": z["country"],
                                "lat": round(clat, 6),
                                "lon": round(clon, 6),
                                "pixel_size_m": round(opt_px, 3),
                                "esri_zoom": opt_z,
                                "wave": "v31_new_horizons_wave9",
                            }
                        ),
                    },
                }
            )

        _log(
            f"  [MENA-W9]   {zid:12s} | z={zm} | raw={len(raw_cands):2d} geom={len(promising)} "
            f"tier1={len(out)} (mod={mk} known={kk} lowBF={below_gate})"
        )
        return out, True, float(z.get("area_km2", 0.81)), len(raw_cands), len(promising), mk, kk, below_gate

    pool_cands: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for out, ok, area, raw_n, geom_n, mk, kk, below_g in ex.map(_run_one, zones):
            if ok:
                stats["tiles_screened"] += 1
                stats["total_area_km2"] = round(stats["total_area_km2"] + area, 3)
            stats["raw_detections"] += raw_n
            stats["passed_geom_slope_filter"] += geom_n
            stats["auto_killed_modern"] += mk
            stats["auto_killed_known"] += kk
            stats["below_ironclad_gate"] += below_g
            pool_cands.extend(out)

    stats["tier1_ironclad_pool"] = len(pool_cands)

    # Sort descending by raw_log_bf (secondary: posterior_prob, snr_sigma)
    pool_cands.sort(
        key=lambda x: (
            float(x["scores"]["raw_log_bf"]),
            float(x["scores"]["posterior_prob"]),
            float(x["scores"].get("snr_sigma", 0.0)),
        ),
        reverse=True,
    )

    final_cands: List[Dict[str, Any]] = []
    zcnt: Dict[str, int] = {}
    for item in pool_cands:
        if any(
            haversine_m(item["lat"], item["lon"], p["lat"], p["lon"]) < MIN_INTRA_WAVE_CAND_SEP_M
            for p in final_cands
        ):
            continue
        if zcnt.get(item["zone_id"], 0) >= 2:
            continue
        idx = 601 + len(final_cands)
        cid = f"CHT-MENA-{idx:03d}"
        arrays = item.pop("_patch_arrays")
        item["candidate_id"] = cid
        item["plate_path"] = f"docs/plates/{cid}.jpg"
        item["tile_npz_path"] = _save_npz(cid, arrays)
        final_cands.append(item)
        zcnt[item["zone_id"]] = zcnt.get(item["zone_id"], 0) + 1
        if len(final_cands) >= max_forward:
            break

    stats["forwarded_to_redteam"] = len(final_cands)
    stats["jordan_forwarded"] = sum(1 for c in final_cands if c["country"] == "Jordan")
    stats["saudi_forwarded"] = sum(1 for c in final_cands if c["country"] == "Saudi Arabia")
    stats["elapsed_s"] = round(time.time() - t0, 1)

    _write_outputs(final_cands, stats)
    return final_cands, stats


def _write_outputs(cands: List[Dict[str, Any]], stats: Dict[str, Any]) -> None:
    OUT_CANDS_JSON.write_text(json.dumps(cands, indent=2), encoding="utf-8")

    fields = [
        "candidate_id",
        "theater",
        "country",
        "region",
        "zone_id",
        "lat",
        "lon",
        "morphology",
        "diameter_or_length_m",
        "width_m",
        "relief_amplitude_cm",
        "mean_slope_deg",
        "patch_exg",
        "canopy_occluded",
        "data_sources",
        "family_a_lidar_bf",
        "family_b_cropmark_bf",
        "family_c_sar_optical_bf",
        "family_d_context_bf",
        "raw_log_bf",
        "calibrated_log_bf",
        "posterior_prob",
        "radial_or_ortho_score",
        "snr_sigma",
        "osm_modern_kill",
        "novelty_status",
        "redteam_status",
        "plate_path",
        "tile_npz_path",
    ]
    with open(OUT_CANDS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for c in cands:
            sc = c["scores"]
            rv = c["registry_vetting"]
            w.writerow(
                {
                    "candidate_id": c["candidate_id"],
                    "theater": c["theater"],
                    "country": c["country"],
                    "region": c["region"],
                    "zone_id": c.get("zone_id", ""),
                    "lat": c["lat"],
                    "lon": c["lon"],
                    "morphology": c["morphology"],
                    "diameter_or_length_m": c["diameter_or_length_m"],
                    "width_m": c["width_m"],
                    "relief_amplitude_cm": c["relief_amplitude_cm"],
                    "mean_slope_deg": c.get("mean_slope_deg", 0.0),
                    "patch_exg": c.get("patch_exg", 0.0),
                    "canopy_occluded": c["canopy_occluded"],
                    "data_sources": ";".join(c["data_sources"]),
                    "family_a_lidar_bf": sc["family_a_lidar_bf"],
                    "family_b_cropmark_bf": sc["family_b_cropmark_bf"],
                    "family_c_sar_optical_bf": sc["family_c_sar_optical_bf"],
                    "family_d_context_bf": sc["family_d_context_bf"],
                    "raw_log_bf": sc["raw_log_bf"],
                    "calibrated_log_bf": sc["calibrated_log_bf"],
                    "posterior_prob": sc["posterior_prob"],
                    "radial_or_ortho_score": sc["radial_or_ortho_score"],
                    "snr_sigma": sc["snr_sigma"],
                    "osm_modern_kill": rv["osm_modern_kill"],
                    "novelty_status": rv["novelty_status"],
                    "redteam_status": c["redteam_status"],
                    "plate_path": c["plate_path"],
                    "tile_npz_path": c["tile_npz_path"],
                }
            )

    OUT_STATS_JSON.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    _log(
        f"\n=== SAVED WAVE 9 MENA_ARID: {stats['tiles_screened']}/{stats['tiles_attempted']} tiles "
        f"(JO={stats['jordan_tiles']}, SA={stats['saudi_tiles']}), {stats['total_area_km2']:.2f} km², "
        f"raw={stats['raw_detections']}, tier1_pool={stats['tier1_ironclad_pool']}, "
        f"forwarded={stats['forwarded_to_redteam']} (JO={stats['jordan_forwarded']}, SA={stats['saudi_forwarded']}) "
        f"in {stats['elapsed_s']:.1f}s ==="
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.1 Wave 9 MENA_ARID High-Yield Sweeper")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--jo-target", type=int, default=20)
    parser.add_argument("--sa-target", type=int, default=12)
    parser.add_argument("--max-forward", type=int, default=24)
    parser.add_argument("--limit-zones", type=int, default=0)
    args = parser.parse_args()

    cal = load_frozen_gates()
    excl_pts = load_all_prior_exclusion_points()
    _log(
        f"Loaded {len(excl_pts)} prior exclusion points (>=500m candidate / >=1100m tile clearance) "
        f"| frozen={cal.get('frozen')}"
    )

    cands, stats = run_mena_wave9(
        cal=cal,
        excl_pts=excl_pts,
        jo_target=args.jo_target,
        sa_target=args.sa_target,
        max_forward=args.max_forward,
        workers=args.workers,
        limit_zones=args.limit_zones,
    )
    _log("\nTop forwarded Tier-1 Ironclad candidates:")
    for c in cands[:12]:
        sc = c["scores"]
        _log(
            f"  {c['candidate_id']} | {c['country']:12s} | {c['morphology']:22s} | "
            f"diam={c['diameter_or_length_m']:5.1f}m | BF={sc['raw_log_bf']:6.3f} P={sc['posterior_prob']:.4f} | "
            f"{c['region']}"
        )


if __name__ == "__main__":
    main()
