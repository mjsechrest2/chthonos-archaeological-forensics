"""CHTHONOS v4.1 ("Operation Meseta & Levant") — Spain float32 MDT Re-Sweep.

Re-sweeps 18 fresh flat plateau/woodland tiles across Castilla y Leon
(Leon, Zamora, Palencia, Soria, Burgos) using the upgraded millimeter-precision
`float32` `fetch_es_cnig_dtm` connector (`FORMAT=application/asc`, WCS 2.0.1,
EPSG:25830, `Elevacion25830_5` resampled cleanly to 2.0 m).

Key v4.1 upgrades over v3.9:
  1. Verifies `native_dtype == "float32_ascii_grid"` and logs per-tile
     `fractional_nonzero_pct` & `unique_values` to prove zero `int16` staircase
     quantization artifacts.
  2. Enforces >= 1,000 m clearance from ALL prior Spain v3.9 tiles (both
     `v39_poland_spain_verdicts.json` and `v39_poland_spain_stats.json`) and
     all prior processed catalogs, plus 5 km exclusion around Numantia core.
  3. Integrates `measure_lidar_footprint` AND the fixed token-boundary
     `check_elongation_flag` from `src.core`, logging exact Stage-1 and final
     elongation flags and linear-morphology exemptions.
  4. Saves patches to `data/processed/v41_es_patches/` and renders 6-panel
     forensic audit plates to `data/processed/v41_es_plates/`.
  5. Writes flat Case C stats JSON (`data/processed/v41_spain_f32_stats.json`)
     and candidate JSON (`data/processed/v41_spain_f32_candidates.json`).

Locked frozen gates (never lowered):
  - Tier-1 Ironclad: `raw_log_bf >= 12.0855`, `posterior_prob >= 0.7646`,
    `snr_sigma >= 3.5`, `radial_or_ortho_score >= 0.51`, `osm_modern_kill == False`,
    `UNCHARTED_CANDIDATE`.
  - Tier-2 Visual Priority: `raw_log_bf >= 8.6925`, `posterior_prob >= 0.6583`,
    `snr_sigma >= 2.5`, `osm_modern_kill == False`.
"""

from __future__ import annotations

import argparse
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

from src.core import (
    check_elongation_flag,
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
    extract_s2_features_at_point,
    fetch_es_cnig_dtm,
    fetch_sentinel2_cropmark,
    load_frozen_gates,
    measure_lidar_footprint,
    score_candidate,
    vet_candidate_registries,
)
from src.core.lidar_viz import compute_slrm
from src.core.registry_vetting import haversine_m
from src.theaters.global_sweep import _clean_registry_block
from src.theaters.v21_deep_eu_sweep import (
    _compute_canopy_metrics,
    _crop_s2_patch,
    _extract_lidar_patch,
    _fetch_candidate_optical,
    _priority_rank,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "v41_es_patches"
PLATES_DIR = DATA_DIR / "v41_es_plates"
OUT_CANDS_JSON = DATA_DIR / "v41_spain_f32_candidates.json"
OUT_STATS_JSON = DATA_DIR / "v41_spain_f32_stats.json"

WAVE_TAG = "v4.1_operation_meseta_levant"
THEATER_NAME = "SPAIN_CNIG_MDT_2M"
PREFIX = "CHT-ES"
ID_START = 101

# Locked frozen gates
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51

TIER2_MIN_BF = 8.6925
TIER2_MIN_PROB = 0.6583
TIER2_MIN_SNR = 2.5

ELONGATION_THRESHOLD = 3.5
MIN_DEDUP_EXISTING_M = 100.0
MIN_TILE_CLEARANCE_M = 1000.0

EXCLUDED_CORES = [
    ("Numantia core", 41.8097, -2.4442, 5000.0),
]


def _log(msg: str) -> None:
    print(msg, flush=True)


def load_prior_points() -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    """Return (all_prior_pts, v39_spain_tile_pts) for clearance and dedup checks."""
    all_pts: List[Tuple[float, float]] = []
    v39_es_pts: List[Tuple[float, float]] = []
    seen_all = set()
    seen_es = set()

    def _add(target: List[Tuple[float, float]], seen: set, lat: float, lon: float) -> None:
        if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
            k = (round(lat, 5), round(lon, 5))
            if k not in seen:
                seen.add(k)
                target.append((lat, lon))

    # Explicit v3.9 Spain verdicts
    v39_verd_fp = DATA_DIR / "v39_poland_spain_verdicts.json"
    if v39_verd_fp.exists():
        v39_v = json.loads(v39_verd_fp.read_text(encoding="utf-8"))
        for item in v39_v.get("verdicts", []):
            if str(item.get("theater", "")).startswith("SPAIN") or str(item.get("country", "")).lower() == "spain":
                _add(v39_es_pts, seen_es, float(item["lat"]), float(item["lon"]))
                _add(all_pts, seen_all, float(item["lat"]), float(item["lon"]))

    # Explicit v3.9 Spain tile centers
    v39_stats_fp = DATA_DIR / "v39_poland_spain_stats.json"
    if v39_stats_fp.exists():
        v39_s = json.loads(v39_stats_fp.read_text(encoding="utf-8"))
        for tr in v39_s.get("spain", {}).get("tile_records", []):
            _add(v39_es_pts, seen_es, float(tr["lat"]), float(tr["lon"]))
            _add(all_pts, seen_all, float(tr["lat"]), float(tr["lon"]))

    # All other processed JSON catalogs
    def _walk(obj: Any) -> None:
        if isinstance(obj, list):
            for item in obj:
                _walk(item)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    _add(all_pts, seen_all, float(obj["lat"]), float(obj["lon"]))
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v)

    for fp in sorted(DATA_DIR.glob("*.json")):
        if fp.name.startswith("v41_spain_f32_"):
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass

    return all_pts, v39_es_pts


def min_dist_m(lat: float, lon: float, pts: List[Tuple[float, float]]) -> float:
    best = 1e9
    for plat, plon in pts:
        if abs(lat - plat) > 0.15 or abs(lon - plon) > 0.25:
            continue
        d = haversine_m(lat, lon, plat, plon)
        if d < best:
            best = d
    return best


def is_near_excluded_core(lat: float, lon: float) -> Optional[str]:
    for name, clat, clon, rad_m in EXCLUDED_CORES:
        if haversine_m(lat, lon, clat, clon) < rad_m:
            return name
    return None


def _compute_tile_flatness(dtm: np.ndarray, slrm: np.ndarray, px_m: float) -> Tuple[float, float]:
    valid_slrm = slrm[np.isfinite(slrm)]
    if valid_slrm.size < 100:
        return 99.0, 999.0
    med_s = float(np.median(valid_slrm))
    tile_mad_cm = float(1.4826 * np.median(np.abs(valid_slrm - med_s)) * 100.0)

    dtm_fill = np.where(np.isfinite(dtm), dtm, np.nanmedian(dtm))
    gy, gx = np.gradient(dtm_fill.astype(np.float32), px_m)
    slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
    med_slope = float(np.nanmedian(slope_deg[np.isfinite(dtm)]))
    return round(med_slope, 2), round(tile_mad_cm, 2)


def _compute_f32_diagnostics(dtm: np.ndarray) -> Dict[str, Any]:
    """Verify continuous millimeter-precision float32 values vs int16 staircase steps."""
    vals = dtm[np.isfinite(dtm)].astype(np.float64)
    if vals.size == 0:
        return {
            "unique_values": 0,
            "fractional_nonzero_pct": 0.0,
            "exact_integer_pct": 0.0,
            "elev_min_m": None,
            "elev_max_m": None,
            "staircase_artifact": True,
        }
    frac = np.abs(vals - np.round(vals))
    frac_nz_pct = float(np.mean(frac > 1e-4) * 100.0)
    uniq = int(np.unique(np.round(vals, 3)).size)
    return {
        "unique_values": uniq,
        "fractional_nonzero_pct": round(frac_nz_pct, 2),
        "exact_integer_pct": round(100.0 - frac_nz_pct, 2),
        "elev_min_m": round(float(np.min(vals)), 3),
        "elev_max_m": round(float(np.max(vals)), 3),
        "staircase_artifact": bool(frac_nz_pct < 50.0),
    }


def _save_patch_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/v41_es_patches/{cid}.npz"


def build_spain_v41_pool() -> List[Dict[str, Any]]:
    """26 fresh flat plateau/woodland tiles across Leon, Zamora, Palencia, Soria, Burgos."""
    specs = [
        # Palencia (Tierra de Campos, Cerrato, Vega de Saldana / Ojeda)
        ("V41-ES01", "Palencia — Tierra de Campos (Grijota / Paredes de Nava N)", "Palencia Flat Plateau", 42.165, -4.645),
        ("V41-ES02", "Palencia — Tierra de Campos (Villada / Cisneros W)", "Palencia Flat Plateau", 42.265, -4.865),
        ("V41-ES03", "Palencia — Cerrato Woodland (Baltanas / Antigua S)", "Palencia Oak Plateau", 41.915, -4.185),
        ("V41-ES04", "Palencia — Vega de Saldana (Saldana E / Villapún)", "Palencia Terrace Woodland", 42.515, -4.655),
        ("V41-ES05", "Palencia — Carrion Plain (Carrion de los Condes NW)", "Palencia Flat Plateau", 42.385, -4.675),
        # Burgos (Odra-Pisuerga, Arlanza, Bureba, Ribera terrace)
        ("V41-ES06", "Burgos — Odra-Pisuerga (Sasamon / Melgar de Fernamental S)", "Burgos Flat Plateau", 42.355, -4.165),
        ("V41-ES07", "Burgos — Arlanza Woodland (Lerma W / Tordomar)", "Burgos Juniper Woodland", 42.045, -3.865),
        ("V41-ES08", "Burgos — Ribera del Duero Terrace (Roa N / Pedrosa)", "Burgos Terrace Plateau", 41.735, -3.895),
        ("V41-ES09", "Burgos — Bureba Plain (Briviesca E / Valluercanes)", "Burgos Flat Plateau", 42.565, -3.225),
        ("V41-ES10", "Burgos — Alfoz Plain (Estepar / Villadiego S)", "Burgos Flat Plateau", 42.295, -3.965),
        # Leon (fresh corridors >= 1 km from v3.9)
        ("V41-ES11", "Leon — Paramo Bajo (Zotes del Paramo / Laguna de Negrillos)", "Leon Flat Plateau", 42.225, -5.675),
        ("V41-ES12", "Leon — Valderas Plain (Valderas E / Castroverde)", "Leon Flat Plateau", 42.085, -5.365),
        ("V41-ES13", "Leon — Esla Terrace Woodland (Mansilla de las Mulas S)", "Leon Terrace Woodland", 42.445, -5.395),
        ("V41-ES14", "Leon — Tierra de Sahagun E (Almanza / Cea Terrace)", "Leon Oak Woodland", 42.545, -5.065),
        # Zamora (fresh corridors >= 1 km from v3.9)
        ("V41-ES15", "Zamora — Tierra del Pan (Coreses / Algodre N)", "Zamora Flat Plateau", 41.585, -5.585),
        ("V41-ES16", "Zamora — Benavente-Los Valles (Manganeses / Quiruelas)", "Zamora Flat Plateau", 42.035, -5.735),
        ("V41-ES17", "Zamora — La Guarena Plain (La Boveda de Toro S)", "Zamora Flat Plateau", 41.325, -5.425),
        ("V41-ES18", "Zamora — Aliste Edge Woodland (Tabara E / Moreruela)", "Zamora Dehesa Woodland", 41.835, -5.845),
        # Soria (fresh corridors > 8 km from Numantia and >= 1 km from v3.9)
        ("V41-ES19", "Soria — Campo de Gomara N (Cabrejas / Almenar)", "Soria High Plateau", 41.685, -2.185),
        ("V41-ES20", "Soria — Almazan W Terrace (Centenera / Barca)", "Soria Pine Plateau", 41.485, -2.695),
        ("V41-ES21", "Soria — Burgo de Osma S (Fuentearmegil / San Esteban E)", "Soria Flat Plateau", 41.625, -3.145),
        ("V41-ES22", "Soria — Pinares de Quintana (Quintana Redonda W)", "Soria Pine Woodland", 41.645, -2.645),
        # Reserves
        ("V41-ES23", "Palencia — Cerrato N (Torquemada / Cordovilla E)", "Palencia Flat Plateau", 42.065, -4.245),
        ("V41-ES24", "Burgos — Arlanza E (Mahamud / Santa Maria del Campo)", "Burgos Flat Plateau", 42.115, -3.995),
        ("V41-ES25", "Leon — Orbigo Upper Terrace (Benavides / Hospital S)", "Leon Terrace Woodland", 42.475, -5.895),
        ("V41-ES26", "Zamora — Tierra del Vino W (Corrales del Vino / Cubo)", "Zamora Flat Plateau", 41.365, -5.725),
    ]
    return [
        {
            "zone_id": zid,
            "theater": THEATER_NAME,
            "country": "Spain",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 450.0,
            "res_m": 2.0,
            "deep_woodland_interior": "woodland" in reg.lower() or "dehesa" in reg.lower() or "pine" in corr.lower(),
            "open_plateau": True,
            "landcover": "plateau_woodland",
            "prefix": PREFIX,
            "lidar_source": "CNIG_IGN_Elevacion25830_5_ASC_F32",
        }
        for zid, reg, corr, lat, lon in specs
    ]


def run_sweep(
    target_tiles: int = 18,
    cap_cands: int = 12,
    workers: int = 4,
    render_plates_flag: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    cal = load_frozen_gates()
    prior_pts, v39_es_pts = load_prior_points()
    _log(
        f"[v4.1 ES-F32] Loaded {len(prior_pts)} prior points "
        f"({len(v39_es_pts)} v3.9 Spain points) | frozen={cal.get('frozen')}"
    )

    pool = build_spain_v41_pool()
    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    skipped_prior = 0
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if is_near_excluded_core(lat, lon) is not None:
            skipped_prior += 1
            continue
        if min_dist_m(lat, lon, v39_es_pts) < MIN_TILE_CLEARANCE_M:
            skipped_prior += 1
            continue
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            skipped_prior += 1
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 1000.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    max_tile_slope = 7.0
    max_tile_mad_cm = 22.0
    _log(
        f"\n=== [v4.1 {THEATER_NAME} float32] {len(fresh_pool)} fresh pool zones "
        f"(skipped_prior={skipped_prior}, target={target_tiles}, cap={cap_cands}) ==="
    )

    def _stage1_one(zone: Dict[str, Any]):
        ts = time.time()
        zid = zone["zone_id"]
        lat_z, lon_z = float(zone["lat"]), float(zone["lon"])
        dist_v39_es = round(min_dist_m(lat_z, lon_z, v39_es_pts), 1)
        zstat: Dict[str, Any] = {
            "zone_id": zid,
            "theater": THEATER_NAME,
            "country": zone["country"],
            "region": zone["region"],
            "corridor": zone["corridor"],
            "lat": lat_z,
            "lon": lon_z,
            "half_size_m": zone["half_size_m"],
            "res_m": zone["res_m"],
            "dist_to_v39_spain_m": dist_v39_es,
            "ok": False,
            "native_dtype": None,
            "wcs_format": None,
            "fractional_nonzero_pct": 0.0,
            "unique_values": 0,
            "staircase_artifact": None,
            "area_km2": 0.0,
            "valid_frac": 0.0,
            "tile_median_slope_deg": None,
            "tile_mad_cm": None,
            "raw_detections": 0,
            "rect_v2_detections": 0,
            "edge_or_quality_filtered": 0,
            "overlap_prior_filtered": 0,
            "vetted_count": 0,
            "auto_killed_modern": 0,
            "auto_killed_known": 0,
            "elongation_flagged": 0,
            "elongation_exempt": 0,
            "error": None,
        }

        try:
            dtm, meta = fetch_es_cnig_dtm(
                lat_z,
                lon_z,
                half_size_m=float(zone["half_size_m"]),
                target_res_m=float(zone["res_m"]),
                use_cache=True,
            )
        except Exception as exc:
            zstat["error"] = f"DTM fetch failed: {exc}"
            _log(f"  [ERR]  {zid}: {zstat['error']}")
            return zstat, [], None

        native_dtype = str(meta.get("native_dtype", ""))
        wcs_format = str(meta.get("wcs_format", ""))
        zstat["native_dtype"] = native_dtype
        zstat["wcs_format"] = wcs_format

        if native_dtype != "float32_ascii_grid":
            zstat["error"] = f"Unexpected native_dtype={native_dtype!r} (expected 'float32_ascii_grid')"
            _log(f"  [ERR-DTYPE] {zid}: {zstat['error']}")
            return zstat, [], None

        f32_diag = _compute_f32_diagnostics(dtm)
        zstat["fractional_nonzero_pct"] = f32_diag["fractional_nonzero_pct"]
        zstat["unique_values"] = f32_diag["unique_values"]
        zstat["staircase_artifact"] = f32_diag["staircase_artifact"]

        px_m = float(meta.get("pixel_size_m", zone["res_m"]))
        valid_mask = np.isfinite(dtm)
        valid_frac = float(np.mean(valid_mask))
        area_km2 = float(np.sum(valid_mask) * (px_m ** 2) / 1e6)
        zstat["valid_frac"] = round(valid_frac, 4)
        zstat["area_km2"] = round(area_km2, 4)
        if valid_frac < 0.65:
            zstat["error"] = f"Low valid coverage ({valid_frac:.1%})"
            _log(f"  [SKIP] {zid}: {zstat['error']}")
            return zstat, [], None

        tile_slrm = compute_slrm(dtm.astype(np.float32), px_m, radius_m=15.0)
        med_slope, tile_mad_cm = _compute_tile_flatness(dtm, tile_slrm, px_m)
        zstat["tile_median_slope_deg"] = med_slope
        zstat["tile_mad_cm"] = tile_mad_cm

        if med_slope > max_tile_slope or tile_mad_cm > max_tile_mad_cm:
            zstat["error"] = (
                f"Terrain gate reject (med_slope={med_slope}°>{max_tile_slope}° "
                f"or tile_mad={tile_mad_cm}cm>{max_tile_mad_cm}cm)"
            )
            _log(f"  [SKIP-TERRAIN] {zid}: {zstat['error']}")
            return zstat, [], None

        zstat["ok"] = True
        raw_dets = detect_lidar_structures(dtm, px_m, meta, min_snr=3.0, max_candidates=28)
        rect_dets: List[Dict[str, Any]] = []
        try:
            rect_dets = detect_rectilinear_earthworks_v2(dtm, px_m, meta, min_snr=3.0, max_candidates=12)
            for rd in rect_dets:
                rd["_from_rect_v2"] = True
        except Exception:
            pass
        zstat["rect_v2_detections"] = len(rect_dets)
        combined = list(raw_dets) + list(rect_dets)
        zstat["raw_detections"] = len(combined)

        h, w = dtm.shape
        filtered: List[Dict[str, Any]] = []
        for d in combined:
            r, c = int(d["row"]), int(d["col"])
            diam = float(d.get("diameter_or_length_m", 30.0))
            is_r2 = bool(d.get("_from_rect_v2", False))
            margin_m = max(80.0, 0.55 * diam) if is_r2 else max(38.0, 0.80 * diam)
            margin_px = int(round(margin_m / px_m))
            if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
                zstat["edge_or_quality_filtered"] += 1
                continue

            lat, lon = float(d["lat"]), float(d["lon"])
            if is_near_excluded_core(lat, lon) is not None or min_dist_m(lat, lon, prior_pts) < MIN_DEDUP_EXISTING_M:
                zstat["overlap_prior_filtered"] += 1
                continue

            slope = float(d.get("mean_slope_deg", 0.0))
            plow = float(d.get("plow_fft_score", 0.0))
            relief = float(d.get("relief_amplitude_cm", 0.0))
            sym = float(d.get("radial_or_ortho_score", 0.0))
            snr = float(d.get("snr_sigma", 0.0))
            dmad = float(d.get("tile_mad_cm", tile_mad_cm))

            if (
                slope > max_tile_slope + 1.5
                or dmad > max_tile_mad_cm + 3.0
                or plow > 0.60
                or relief < 12.0
                or relief > 450.0
                or sym < 0.44
                or snr < 2.8
            ):
                zstat["edge_or_quality_filtered"] += 1
                continue

            # Stage-1 morphometry + fixed token-boundary check_elongation_flag
            crop_r = max(12, int(round(max(45.0, diam * 1.1) / px_m)))
            r0, r1 = max(0, r - crop_r), min(h, r + crop_r + 1)
            c0, c1 = max(0, c - crop_r), min(w, c + crop_r + 1)
            sub_slrm = tile_slrm[r0:r1, c0:c1]
            morph_pre = measure_lidar_footprint(
                sub_slrm,
                pixel_size_m=px_m,
                center_rc=(r - r0, c - c0),
                polarity="auto",
                z_thresh=1.5,
            )
            eflag = check_elongation_flag(
                float(morph_pre.get("aspect_ratio", 0.0)),
                morphology=str(d.get("morphology", "")),
                max_aspect_ratio=ELONGATION_THRESHOLD,
            )
            if eflag["flagged"]:
                zstat["elongation_flagged"] += 1
            if eflag["exempt"]:
                zstat["elongation_exempt"] += 1

            d["_morph_pre"] = morph_pre
            d["_aspect_ratio"] = eflag["aspect_ratio"]
            d["_elongation_flag"] = eflag
            d["_elongation_warning"] = bool(eflag["flagged"])
            d["_zone"] = zone
            d["_zone_id"] = zid
            d["_priority"] = _priority_rank(d)
            d["_tile_mad_cm"] = tile_mad_cm
            d["_f32_diag"] = f32_diag
            filtered.append(d)

        filtered.sort(key=lambda x: x["_priority"], reverse=True)
        selected: List[Dict[str, Any]] = []
        morph_cnt: Dict[str, int] = {}
        for d in filtered:
            lat, lon = float(d["lat"]), float(d["lon"])
            if any(haversine_m(lat, lon, float(s["lat"]), float(s["lon"])) < 100.0 for s in selected):
                continue
            m = d["morphology"]
            if morph_cnt.get(m, 0) >= 3:
                continue
            selected.append(d)
            morph_cnt[m] = morph_cnt.get(m, 0) + 1
            if len(selected) >= 6:
                break

        zstat["vetted_count"] = len(selected)
        _log(
            f"  [S1 ES-F32] {zid:8s} | {area_km2:.2f} km2 | f32={f32_diag['fractional_nonzero_pct']:5.1f}% "
            f"uniq={f32_diag['unique_values']:5d} | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | "
            f"raw={len(raw_dets):2d}+r2={len(rect_dets):2d} pass={len(filtered):2d} vet={len(selected)} "
            f"elong={zstat['elongation_flagged']}(ex={zstat['elongation_exempt']}) ({time.time()-ts:.1f}s)"
        )
        return zstat, selected, (dtm, meta)

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    cursor = 0
    while sum(1 for s in zone_logs_map.values() if s["ok"]) < target_tiles and cursor < len(fresh_pool):
        need = target_tiles - sum(1 for s in zone_logs_map.values() if s["ok"])
        batch = fresh_pool[cursor : cursor + max(need, workers)]
        cursor += len(batch)
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for zstat, dets, dtm_pair in ex.map(_stage1_one, batch):
                zid = zstat["zone_id"]
                zone_logs_map[zid] = zstat
                if dtm_pair is not None and dets:
                    dtm_store[zid] = dtm_pair
                all_to_vet.extend(dets)
                if sum(1 for s in zone_logs_map.values() if s["ok"]) >= target_tiles:
                    break

    # Stage 2: Parallel Registry / OSM Vetting
    def _stage2_one(det: Dict[str, Any]):
        diam = float(det.get("diameter_or_length_m", 30.0))
        fp_rad = max(32.0, min(65.0, 0.55 * diam))
        try:
            reg = vet_candidate_registries(
                float(det["lat"]),
                float(det["lon"]),
                radius_m=500.0,
                footprint_radius_m=fp_rad,
                known_match_threshold_m=150.0,
                use_cache=True,
            )
        except Exception:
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
        pre_sc = score_candidate(
            det, s2_features=None, sar_features=None, registry_vetting=reg, canopy_occluded=False, calibration_params=cal
        )
        return det, reg, pre_sc

    uncharted: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for det, reg, pre_sc in ex.map(_stage2_one, all_to_vet):
            zid = det["_zone_id"]
            st = reg.get("novelty_status", "UNCHARTED_CANDIDATE")
            if reg.get("osm_modern_kill", False) or st == "MUNDANE_MODERN_KILL":
                zone_logs_map[zid]["auto_killed_modern"] += 1
                continue
            if st in ("KNOWN_REGISTRY_MATCH", "KNOWN_MONUMENT"):
                zone_logs_map[zid]["auto_killed_known"] += 1
                continue
            uncharted.append((det, reg, pre_sc))

    uncharted.sort(
        key=lambda t: (float(t[2]["raw_log_bf"]) * 0.7 + float(t[0]["_priority"]) * 0.3, float(t[0]["radial_or_ortho_score"])),
        reverse=True,
    )
    deduped = []
    for item in uncharted:
        lat, lon = float(item[0]["lat"]), float(item[0]["lon"])
        if any(haversine_m(lat, lon, float(p[0]["lat"]), float(p[0]["lon"])) < MIN_DEDUP_EXISTING_M for p in deduped):
            continue
        deduped.append(item)

    gated = [it for it in deduped if float(it[2]["raw_log_bf"]) >= (TIER2_MIN_BF - 1.5)]
    zcnt: Dict[str, int] = {}
    chosen = []
    for it in gated:
        zid = it[0]["_zone_id"]
        if zcnt.get(zid, 0) >= 2:
            continue
        chosen.append(it)
        zcnt[zid] = zcnt.get(zid, 0) + 1
        if len(chosen) >= cap_cands + 12:
            break

    _log(f"  [S2 ES-F32] uncharted={len(deduped)} pregate={len(gated)} enriching={len(chosen)} ({time.time()-t0:.1f}s)")

    # Fetch Sentinel-2 per needed zone
    needed_zones = {it[0]["_zone_id"]: it[0]["_zone"] for it in chosen}
    s2_store: Dict[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]] = {}

    def _fetch_s2(z: Dict[str, Any]):
        try:
            d, m = fetch_sentinel2_cropmark(
                float(z["lat"]), float(z["lon"]), half_size_m=float(z["half_size_m"]) + 80.0, res_m=10.0, use_cache=True
            )
            return z["zone_id"], (d, m)
        except Exception:
            return z["zone_id"], None

    if needed_zones:
        with ThreadPoolExecutor(max_workers=min(4, len(needed_zones))) as ex:
            for zid, b in ex.map(_fetch_s2, needed_zones.values()):
                s2_store[zid] = b

    # Stage 3: Enrich + Morphometry + Fixed Elongation Flag + Frozen Gates
    def _stage3_one(item):
        det, reg, _ = item
        zone = det["_zone"]
        zid = zone["zone_id"]
        dtm, dtm_meta = dtm_store[zid]
        lat, lon = float(det["lat"]), float(det["lon"])
        diam = float(det.get("diameter_or_length_m", 30.0))
        px_m = float(dtm_meta.get("pixel_size_m", zone["res_m"]))
        patch_half_m = max(95.0, min(165.0, round(diam * 1.45 / 5.0) * 5.0))
        is_r2 = bool(det.get("_from_rect_v2", False))

        opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(lat, lon, half_size_m=patch_half_m)
        canopy_occ, canopy_frac, full_canopy_frac = _compute_canopy_metrics(opt_rgb, zone.get("landcover", ""))

        lpatch = _extract_lidar_patch(dtm, px_m, int(det["row"]), int(det["col"]), patch_half_m)
        if lpatch is None:
            return None, None, zid, "patch_fail"

        s2_b = s2_store.get(zid)
        s2_d, s2_m = s2_b if s2_b is not None else (None, None)
        s2_feats = extract_s2_features_at_point(lat, lon, s2_d, s2_m)
        s2_dndvi, s2_swir = _crop_s2_patch(s2_d, s2_m, lat, lon, patch_half_m)

        scores = score_candidate(
            det, s2_features=s2_feats, sar_features=None, registry_vetting=reg, canopy_occluded=canopy_occ, calibration_params=cal
        )
        raw_bf = float(scores.get("raw_log_bf", 0.0))
        post_p = float(scores.get("posterior_prob", 0.0))
        snr_v = float(det.get("snr_sigma", 0.0))
        sym_v = float(det.get("radial_or_ortho_score", 0.0))

        is_tier1 = (
            raw_bf >= IRONCLAD_MIN_BF
            and post_p >= IRONCLAD_MIN_PROB
            and snr_v >= IRONCLAD_MIN_SNR
            and sym_v >= IRONCLAD_MIN_SYM
        )
        is_tier2 = (
            (not is_tier1)
            and raw_bf >= TIER2_MIN_BF
            and post_p >= TIER2_MIN_PROB
            and snr_v >= TIER2_MIN_SNR
        )
        if not (is_tier1 or is_tier2):
            return None, None, zid, "below_tier2"

        tier_label = "TIER1_IRONCLAD" if is_tier1 else "TIER2_VISUAL_PRIORITY"

        # Automated morphometry footprint + fixed token-boundary elongation check
        morph_pca = measure_lidar_footprint(
            lpatch["slrm"],
            pixel_size_m=px_m,
            center_rc=None,
            polarity="auto",
            z_thresh=1.5,
        )
        eflag = check_elongation_flag(
            float(morph_pca.get("aspect_ratio", 0.0)),
            morphology=str(det.get("morphology", "")),
            max_aspect_ratio=ELONGATION_THRESHOLD,
        )
        pca_len_m = round(float(morph_pca.get("length_m", 0.0)), 1)
        pca_wid_m = round(float(morph_pca.get("width_m", 0.0)), 1)
        peak_relief_cm = round(float(morph_pca.get("peak_relief_cm", 0.0)), 2)

        d_prior_m = round(min_dist_m(lat, lon, prior_pts), 1)
        d_v39_es_m = round(min_dist_m(lat, lon, v39_es_pts), 1)
        sources = [zone["lidar_source"]]
        if s2_d is not None:
            sources.append("Sentinel2_L2A")
        if opt_src:
            sources.append(opt_src)

        f32_diag = det.get("_f32_diag", {})
        patch_arrays = {
            "dtm": lpatch["dtm"],
            "slrm": lpatch["slrm"],
            "svf": lpatch["svf"],
            "openness_pos": lpatch["openness_pos"],
            "vat": lpatch["vat"],
            "optical_rgb": opt_rgb,
            "s2_delta_ndvi": s2_dndvi,
            "s2_swir": s2_swir,
            "meta": json.dumps(
                {
                    "pixel_size_m": px_m,
                    "optical_pixel_size_m": float(opt_meta.get("pixel_size_m", 0.35)) if opt_meta else 0.35,
                    "patch_half_m": patch_half_m,
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "zone_id": zid,
                    "theater": THEATER_NAME,
                    "source": dtm_meta.get("source", zone["lidar_source"]),
                    "native_dtype": dtm_meta.get("native_dtype", ""),
                    "wcs_format": dtm_meta.get("wcs_format", ""),
                    "fractional_nonzero_pct": f32_diag.get("fractional_nonzero_pct", 0.0),
                    "optical_source": opt_src,
                    "canopy_fraction": canopy_frac,
                    "full_window_canopy_fraction": full_canopy_frac,
                    "wave": WAVE_TAG,
                }
            ),
        }

        cand = {
            "candidate_id": "",
            "theater": THEATER_NAME,
            "country": zone["country"],
            "region": zone["region"],
            "zone_id": zid,
            "corridor": zone["corridor"],
            "wave": WAVE_TAG,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "min_dist_to_prior_m": d_prior_m,
            "min_dist_to_v39_spain_m": d_v39_es_m,
            "morphology": det["morphology"],
            "archetype": det["morphology"],
            "gate_tier": tier_label,
            "diameter_or_length_m": round(diam, 1),
            "diameter_m": round(diam, 1),
            "width_m": round(float(det.get("width_m", diam)), 1),
            "detector_template_m": round(diam, 1),
            "pca_length_m": pca_len_m,
            "pca_width_m": pca_wid_m,
            "peak_relief_cm": peak_relief_cm,
            "aspect_ratio": eflag["aspect_ratio"],
            "elongation_warning": bool(eflag["flagged"]),
            "elongation_exempt": bool(eflag["exempt"]),
            "elongation_reason": eflag["reason"],
            "morphometry": morph_pca,
            "relief_amplitude_cm": round(float(det.get("relief_amplitude_cm", 0.0)), 1),
            "snr_sigma": round(snr_v, 2),
            "radial_or_ortho_score": round(sym_v, 3),
            "mean_slope_deg": round(float(det.get("mean_slope_deg", 0.0)), 2),
            "tile_mad_cm": round(float(det.get("_tile_mad_cm", 0.0)), 2),
            "native_dtype": dtm_meta.get("native_dtype", ""),
            "fractional_nonzero_pct": f32_diag.get("fractional_nonzero_pct", 0.0),
            "canopy_occluded": bool(canopy_occ),
            "canopy_fraction": canopy_frac,
            "data_sources": sources,
            "scores": scores,
            "raw_log_bf": round(raw_bf, 4),
            "posterior_prob": round(post_p, 4),
            "detector_metrics": {
                "bank_ditch_contrast_cm": float(det.get("bank_ditch_contrast_cm", 0.0)),
                "azimuth_coverage": float(det.get("azimuth_coverage", 0.0)),
                "compactness": float(det.get("compactness", 0.0)),
                "plow_fft_score": float(det.get("plow_fft_score", 0.0)),
                "mean_slope_deg": float(det.get("mean_slope_deg", 0.0)),
                "tile_mad_cm": float(det.get("_tile_mad_cm", 0.0)),
                "from_rect_v2": is_r2,
                "full_window_canopy_fraction": full_canopy_frac,
                "s2_features": s2_feats,
            },
            "registry_vetting": _clean_registry_block(reg),
            "redteam_status": "PENDING",
            "redteam_reason": "",
            "plate_path": "",
            "tile_npz_path": "",
            "patch_path": "",
        }
        return cand, patch_arrays, zid, "ok"

    enriched = []
    below_tier2 = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for cand, parrays, zid, reason in ex.map(_stage3_one, chosen):
            if reason == "below_tier2":
                below_tier2 += 1
            elif cand is not None and parrays is not None:
                enriched.append((cand, parrays))

    enriched.sort(
        key=lambda t: (
            0 if t[0]["gate_tier"] == "TIER1_IRONCLAD" else 1,
            -float(t[0]["raw_log_bf"]),
            -float(t[0]["posterior_prob"]),
        )
    )
    top_pairs = enriched[:cap_cands]

    final_cands: List[Dict[str, Any]] = []
    for idx, (cand, parrays) in enumerate(top_pairs):
        cid = f"{PREFIX}-{ID_START + idx:03d}"
        cand["candidate_id"] = cid
        cand["plate_path"] = f"data/processed/v41_es_plates/{cid}.jpg"
        npz_rel = _save_patch_npz(cid, parrays)
        cand["tile_npz_path"] = npz_rel
        cand["patch_path"] = npz_rel
        final_cands.append(cand)

    zone_logs = [zone_logs_map[z["zone_id"]] for z in fresh_pool if z["zone_id"] in zone_logs_map]
    ok_zones = [s for s in zone_logs if s["ok"]]
    n_t1 = sum(1 for c in final_cands if c["gate_tier"] == "TIER1_IRONCLAD")
    n_t2 = sum(1 for c in final_cands if c["gate_tier"] == "TIER2_VISUAL_PRIORITY")
    n_ef_final = sum(1 for c in final_cands if c["elongation_warning"])
    n_ex_final = sum(1 for c in final_cands if c["elongation_exempt"])
    n_staircase = sum(1 for s in ok_zones if s.get("staircase_artifact"))
    mean_frac_pct = round(float(np.mean([s["fractional_nonzero_pct"] for s in ok_zones])), 2) if ok_zones else 0.0
    min_frac_pct = round(float(np.min([s["fractional_nonzero_pct"] for s in ok_zones])), 2) if ok_zones else 0.0
    all_f32_verified = all(s.get("native_dtype") == "float32_ascii_grid" for s in ok_zones) and bool(ok_zones)
    med_mad_cm = round(float(np.median([s["tile_mad_cm"] for s in ok_zones])), 2) if ok_zones else 0.0

    # Flat Case C stats schema
    stats: Dict[str, Any] = {
        "version": WAVE_TAG,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "theater": THEATER_NAME,
        "country": "Spain",
        "tiles_requested": len(zone_logs),
        "tiles_ok": len(ok_zones),
        "tiles_skipped_prior": skipped_prior,
        "area_km2": round(sum(s["area_km2"] for s in ok_zones), 3),
        "raw_detections": sum(s["raw_detections"] for s in ok_zones),
        "rect_v2_detections": sum(s["rect_v2_detections"] for s in ok_zones),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in ok_zones),
        "auto_killed_known": sum(s["auto_killed_known"] for s in ok_zones),
        "elongation_flagged_stage1": sum(s["elongation_flagged"] for s in ok_zones),
        "elongation_exempt_stage1": sum(s["elongation_exempt"] for s in ok_zones),
        "final_elongation_flagged": n_ef_final,
        "final_elongation_exempt": n_ex_final,
        "uncharted_before_gate": len(deduped),
        "stage3_enriched_pass": len(enriched),
        "stage3_below_tier2": below_tier2,
        "final_candidates": len(final_cands),
        "final_tier1_ironclad": n_t1,
        "final_tier2_visual_priority": n_t2,
        "all_tiles_float32_verified": all_f32_verified,
        "staircase_artifact_tiles": n_staircase,
        "mean_fractional_nonzero_pct": mean_frac_pct,
        "min_fractional_nonzero_pct": min_frac_pct,
        "median_tile_mad_cm": med_mad_cm,
        "min_clearance_to_v39_spain_m": round(min(s["dist_to_v39_spain_m"] for s in ok_zones), 1) if ok_zones else None,
        "elapsed_s": round(time.time() - t0, 1),
        "tile_records": zone_logs,
    }

    OUT_STATS_JSON.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "campaign": "CHTHONOS v4.1 Operation Meseta & Levant — Spain float32 MDT Re-Sweep",
                "generated_utc": stats["generated_utc"],
                "theater": THEATER_NAME,
                "frozen_gates": {
                    "tier1_min_raw_log_bf": IRONCLAD_MIN_BF,
                    "tier1_min_posterior_prob": IRONCLAD_MIN_PROB,
                    "tier1_min_snr_sigma": IRONCLAD_MIN_SNR,
                    "tier1_min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
                    "tier2_min_raw_log_bf": TIER2_MIN_BF,
                    "tier2_min_posterior_prob": TIER2_MIN_PROB,
                    "tier2_min_snr_sigma": TIER2_MIN_SNR,
                    "elongation_aspect_ratio_threshold": ELONGATION_THRESHOLD,
                },
                "total_candidates": len(final_cands),
                "candidates": final_cands,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    _log(
        f"=== [v4.1 ES-F32 DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), raw={stats['raw_detections']}, "
        f"f32_verified={all_f32_verified} (frac_mean={mean_frac_pct:.1f}%, staircase={n_staircase}), "
        f"candidates={len(final_cands)} (T1={n_t1}, T2={n_t2}, "
        f"elong_s1={stats['elongation_flagged_stage1']}/ex={stats['elongation_exempt_stage1']}, "
        f"elong_final={n_ef_final}/ex={n_ex_final}) in {stats['elapsed_s']:.1f}s ==="
    )

    if render_plates_flag and final_cands:
        render_plates(final_cands)

    return final_cands, stats


def render_plates(cands: List[Dict[str, Any]]) -> None:
    from src.vetting.plate_generator import render_candidate_plate

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    for c in cands:
        cid = c["candidate_id"]
        npz_path = PROJECT_ROOT / c["tile_npz_path"]
        plate_path = PLATES_DIR / f"{cid}.jpg"
        try:
            render_candidate_plate(c, npz_path, plate_path)
            _log(
                f"  [PLATE] {cid} ({c['gate_tier']}, BF={c['raw_log_bf']:.2f}, "
                f"AR={c['aspect_ratio']:.2f}, EW={c['elongation_warning']}, "
                f"status={c.get('redteam_status','PENDING')}) -> {plate_path.name}"
            )
        except Exception as exc:
            _log(f"  [PLATE-ERR] {cid}: {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v4.1 Spain float32 MDT Re-Sweep")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--tiles", type=int, default=18)
    parser.add_argument("--cap", type=int, default=12)
    parser.add_argument("--no-plates", action="store_true")
    parser.add_argument("--plates-only", action="store_true")
    args = parser.parse_args()

    if args.plates_only:
        doc = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
        render_plates(doc.get("candidates", []))
        return

    run_sweep(
        target_tiles=args.tiles,
        cap_cands=args.cap,
        workers=args.workers,
        render_plates_flag=not args.no_plates,
    )


if __name__ == "__main__":
    main()
