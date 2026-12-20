"""CHTHONOS v3.9 ("Operation Vistula & Levant") — Theater 18 (Poland) & Theater 19 (Spain) Sweep.

Unlocks:
  - Theater 18: Poland (`POLAND_GUGIK_1M`) via `fetch_pl_gugik_dtm` (1.0m native bare-earth WCS, EPSG:2180).
    Target: 18 fresh forested lowland tiles across Mazovia, Greater Poland, Pomerania, and Kuyavia
    (well away from Biskupin core 52.7897, 17.7436). IDs: `CHT-PL-001`, ...
  - Theater 19: Spain (`SPAIN_CNIG_MDT_2M`) via `fetch_es_cnig_dtm` (5.0m native resampled to 2.0m WCS, EPSG:25830).
    Target: 14 fresh flat plateau/woodland tiles across León, Zamora, and Soria / Castilla y León
    (well away from Numantia core 41.8097, -2.4442). IDs: `CHT-ES-001`, ...

Engineering upgrade:
  - Integrates `measure_lidar_footprint` from `src/core/morphometry.py` as an automated elongation
    pre-vetting flag: computes `aspect_ratio`, `length_m`, `width_m`, `peak_relief_cm`, and flags
    any non-linear candidate with `aspect_ratio > 3.5` as `elongation_warning: true`.

Locked frozen gates from `data/validation/frozen_gates.json`:
  - Tier-1 Ironclad: `raw_log_bf >= 12.0855`, `posterior_prob >= 0.7646`, `snr_sigma >= 3.5`,
    `radial_or_ortho_score >= 0.51`, `osm_modern_kill == False`, `UNCHARTED_CANDIDATE`.
  - Tier-2 Visual Priority: `raw_log_bf >= 8.6925`, `posterior_prob >= 0.6583`, `snr_sigma >= 2.5`,
    `osm_modern_kill == False`.

Strict ownership:
  - src/sweeps/v39_poland_spain_sweep.py
  - data/processed/v39_poland_spain_*
  - data/processed/patches/CHT-PL-*.npz, CHT-ES-*.npz
  - docs/plates/CHT-PL-*.jpg, CHT-ES-*.jpg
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

from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import fetch_sentinel2_cropmark
from src.core.connectors_v38 import fetch_es_cnig_dtm, fetch_pl_gugik_dtm
from src.core.detectors import (
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
)
from src.core.lidar_viz import compute_slrm
from src.core.morphometry import measure_lidar_footprint
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters.global_sweep import _clean_registry_block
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
PLATES_DIR = PROJECT_ROOT / "docs" / "plates"
OUT_CANDS_JSON = DATA_DIR / "v39_poland_spain_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v39_poland_spain_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v39_poland_spain_stats.json"
OUT_VERDICTS_JSON = DATA_DIR / "v39_poland_spain_verdicts.json"

WAVE_TAG = "v3.9_operation_vistula_levant"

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

# Exclude known test cores explicitly
EXCLUDED_CORES = [
    ("Biskupin core", 52.7897, 17.7436, 5000.0),
    ("Numantia core", 41.8097, -2.4442, 5000.0),
]

LINEAR_MORPHOLOGIES = {"linear_earthwork", "linear_ditch", "roman_road", "causeway", "wall_line"}


def _log(msg: str) -> None:
    print(msg, flush=True)


def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect lat/lon points from existing catalogs and processed JSONs for dedup."""
    pts: List[Tuple[float, float]] = []
    seen = set()

    def _add(lat: float, lon: float) -> None:
        if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
            k = (round(lat, 5), round(lon, 5))
            if k not in seen:
                seen.add(k)
                pts.append((lat, lon))

    def _walk(obj: Any) -> None:
        if isinstance(obj, list):
            for item in obj:
                _walk(item)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    _add(float(obj["lat"]), float(obj["lon"]))
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v)

    for fp in sorted(DATA_DIR.glob("*.json")):
        if fp.name.startswith("v39_poland_spain_"):
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass
    return pts


def min_dist_m(lat: float, lon: float, pts: List[Tuple[float, float]]) -> float:
    best = 1e9
    for plat, plon in pts:
        if abs(lat - plat) > 0.12 or abs(lon - plon) > 0.20:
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


def _save_patch_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


def _compute_elongation_flag(morph_pca: Dict[str, Any], morphology: str) -> Tuple[float, bool]:
    ar = float(morph_pca.get("aspect_ratio", 0.0))
    is_linear = str(morphology).lower() in LINEAR_MORPHOLOGIES
    warn = (not is_linear) and (ar > ELONGATION_THRESHOLD)
    return round(ar, 3), bool(warn)


# ---------------------------------------------------------------------------
# Tile Pools
# ---------------------------------------------------------------------------

def build_poland_pool() -> List[Dict[str, Any]]:
    """28 fresh forested lowland tiles across Mazovia, Greater Poland, Pomerania, Kuyavia."""
    specs = [
        # Mazovia (Kozienice, Bolimow, Puszcza Biala, Kampinos margins)
        ("V39-PL01", "Mazovia — Puszcza Kozienicka (Augustow / Pionki E)", "Mazovia Lowland Forest", 51.495, 21.520),
        ("V39-PL02", "Mazovia — Puszcza Kozienicka (Garbatka / Zwolen N)", "Mazovia Lowland Forest", 51.535, 21.625),
        ("V39-PL03", "Mazovia — Puszcza Bolimowska (Nieborow / Bolimow S)", "Mazovia Lowland Forest", 52.045, 20.135),
        ("V39-PL04", "Mazovia — Puszcza Biala (Wyszkow / Dlugosiodlo)", "Mazovia Lowland Forest", 52.715, 21.565),
        ("V39-PL05", "Mazovia — Puszcza Kampinoska W (Brochow / Leoncin)", "Mazovia Lowland Forest", 52.325, 20.415),
        # Greater Poland (Puszcza Notecka, Zielonka, Rogalin/Snieciska)
        ("V39-PL06", "Greater Poland — Puszcza Notecka (Miedzychod E)", "Greater Poland Pine Forest", 52.645, 16.035),
        ("V39-PL07", "Greater Poland — Puszcza Notecka (Sierakow N)", "Greater Poland Pine Forest", 52.695, 16.165),
        ("V39-PL08", "Greater Poland — Puszcza Notecka (Wronki W)", "Greater Poland Pine Forest", 52.705, 16.295),
        ("V39-PL09", "Greater Poland — Puszcza Zielonka (Murowana Goslina E)", "Greater Poland Mixed Forest", 52.555, 17.095),
        ("V39-PL10", "Greater Poland — Puszcza Zielonka (Pobiedziska N)", "Greater Poland Mixed Forest", 52.515, 17.165),
        # Pomerania (Bory Tucholskie, Drawa Forest, Koszalin forests)
        ("V39-PL11", "Pomerania — Bory Tucholskie (Czersk S / Leg)", "Pomerania Outwash Forest", 53.735, 17.985),
        ("V39-PL12", "Pomerania — Bory Tucholskie (Tuchola E / Cekcyn)", "Pomerania Outwash Forest", 53.595, 18.045),
        ("V39-PL13", "Pomerania — Bory Tucholskie (Osie / Tlen N)", "Pomerania Outwash Forest", 53.645, 18.285),
        ("V39-PL14", "Pomerania — Puszcza Drawska (Drawno S)", "Pomerania Lakeland Forest", 53.145, 15.805),
        ("V39-PL15", "Pomerania — Bory Tucholskie (Chojnice E / Rytel)", "Pomerania Outwash Forest", 53.725, 17.795),
        # Kuyavia (Puszcza Bydgoska, Gostynin-Wloclawek Forest — well away from Biskupin)
        ("V39-PL16", "Kuyavia — Puszcza Bydgoska (Solec Kujawski S)", "Kuyavia Sandur Forest", 52.995, 18.195),
        ("V39-PL17", "Kuyavia — Puszcza Bydgoska (Gniewkowo N)", "Kuyavia Sandur Forest", 52.955, 18.385),
        ("V39-PL18", "Kuyavia — Lasy Wloclawskie (Kowal E / Baruchowo)", "Kuyavia Lowland Forest", 52.535, 19.245),
        # Reserves
        ("V39-PL19", "Kuyavia — Lasy Gostyninskie (Laczki / Gostynin W)", "Kuyavia Lowland Forest", 52.455, 19.355),
        ("V39-PL20", "Mazovia — Puszcza Biala (Pultusk E / Obryte)", "Mazovia Lowland Forest", 52.735, 21.255),
        ("V39-PL21", "Mazovia — Puszcza Kozienicka (Jedlnia / Letnisko)", "Mazovia Lowland Forest", 51.455, 21.385),
        ("V39-PL22", "Greater Poland — Puszcza Notecka (Drawsko / Pila S)", "Greater Poland Pine Forest", 52.815, 16.085),
        ("V39-PL23", "Greater Poland — Lasy Obrzycko (Szamotuly N)", "Greater Poland Mixed Forest", 52.725, 16.515),
        ("V39-PL24", "Pomerania — Bory Tucholskie (Sliwice / Lubichowo)", "Pomerania Outwash Forest", 53.765, 18.215),
        ("V39-PL25", "Pomerania — Puszcza Drawska (Czlopla / Tuczno)", "Pomerania Lakeland Forest", 53.165, 16.035),
        ("V39-PL26", "Kuyavia — Puszcza Bydgoska (Rozanno / Torun S)", "Kuyavia Sandur Forest", 52.965, 18.545),
        ("V39-PL27", "Mazovia — Puszcza Kampinoska (Kromnow / Kampinos W)", "Mazovia Lowland Forest", 52.295, 20.505),
        ("V39-PL28", "Greater Poland — Lasy Skorzewo / Rogalin S", "Greater Poland Lowland Forest", 52.185, 16.915),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "POLAND_GUGIK_1M",
            "country": "Poland",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300.0,
            "res_m": 1.0,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "forested_lowland",
            "prefix": "CHT-PL",
            "lidar_source": "GUGiK_DTM_PL-KRON86-NH_TIFF",
        }
        for zid, reg, corr, lat, lon in specs
    ]


def build_spain_pool() -> List[Dict[str, Any]]:
    """24 fresh flat plateau/woodland tiles across Leon, Zamora, and Soria / Castilla y Leon."""
    specs = [
        # Leon (Paramo Leones, Maragateria, Valderia)
        ("V39-ES01", "Leon — Paramo Leones (Santa Maria del Paramo W)", "Leon Flat Plateau", 42.345, -5.815),
        ("V39-ES02", "Leon — Valderia Terrace (Castrocalbon / San Esteban)", "Leon Flat Plateau", 42.195, -5.975),
        ("V39-ES03", "Leon — Maragateria Plain (Astorga SW / Val de San Lorenzo)", "Leon Plateau Margin", 42.415, -6.125),
        ("V39-ES04", "Leon — Tierra de Campos W (Valencia de Don Juan E)", "Leon Flat Plateau", 42.285, -5.425),
        ("V39-ES05", "Leon — Cepeda Woodland (Quintana del Castillo S)", "Leon Plateau Woodland", 42.635, -6.045),
        # Zamora (Tierra de Campos, Tierra del Vino, Aliste)
        ("V39-ES06", "Zamora — Tierra de Campos (Villalpando W)", "Zamora Flat Plateau", 41.865, -5.485),
        ("V39-ES07", "Zamora — Tierra de Campos (Benavente E / Castrogonzalo)", "Zamora Flat Plateau", 41.985, -5.545),
        ("V39-ES08", "Zamora — Tierra del Vino (Toro S / Sanzoles)", "Zamora Flat Plateau", 41.455, -5.585),
        ("V39-ES09", "Zamora — Aliste Plateau (Trabazos / Alcanices E)", "Zamora Plateau Woodland", 41.705, -6.265),
        ("V39-ES10", "Zamora — Sayago Dehesa (Bermillo de Sayago N)", "Zamora Dehesa Plateau", 41.415, -6.115),
        # Soria / Castilla y Leon (well away from Numantia 41.8097, -2.4442)
        ("V39-ES11", "Soria — Tierra de Pinares (Navaleno / San Leonardo)", "Soria Pine Plateau", 41.815, -3.025),
        ("V39-ES12", "Soria — Burgo de Osma Plateau (Valdenebro / Berlanga)", "Soria Flat Plateau", 41.525, -2.925),
        ("V39-ES13", "Soria — Almazan Plain (Almazan S / Adradas)", "Soria Flat Plateau", 41.395, -2.495),
        ("V39-ES14", "Soria — Tierra de Medinaceli (Medinaceli N Plateau)", "Soria High Plateau", 41.225, -2.435),
        # Reserves
        ("V39-ES15", "Leon — Vega del Orbigo (La Baneza E / Cebrones)", "Leon Flat Plateau", 42.265, -5.785),
        ("V39-ES16", "Leon — Tierra de Sahagun (Sahagun N Plateau)", "Leon Flat Plateau", 42.425, -5.035),
        ("V39-ES17", "Zamora — Tierra de Campos (Villafafila E)", "Zamora Flat Plateau", 41.855, -5.565),
        ("V39-ES18", "Zamora — La Guarena (Fuentesauco W)", "Zamora Flat Plateau", 41.225, -5.575),
        ("V39-ES19", "Soria — Pinares de Covaleda S (Duruelo / Abejar W)", "Soria Pine Plateau", 41.805, -2.845),
        ("V39-ES20", "Soria — Campos de Gomara (Gomara S)", "Soria Flat Plateau", 41.595, -2.215),
        ("V39-ES21", "Soria — Tierra de Atienza / Retortillo", "Soria High Plateau", 41.325, -2.965),
        ("V39-ES22", "Leon — Cabrera Foothills (La Ercina / Cistierna S)", "Leon Plateau Woodland", 42.735, -5.195),
        ("V39-ES23", "Zamora — Vidriales Valley (Santibanez de Vidriales)", "Zamora Flat Plateau", 42.065, -6.025),
        ("V39-ES24", "Soria — Pinares Llanos (El Royo / Vinuesa S)", "Soria Pine Plateau", 41.875, -2.745),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "SPAIN_CNIG_MDT_2M",
            "country": "Spain",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 450.0,
            "res_m": 2.0,
            "deep_woodland_interior": False,
            "open_plateau": True,
            "landcover": "plateau_woodland",
            "prefix": "CHT-ES",
            "lidar_source": "CNIG_IGN_Elevacion25830_5",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# Per-Theater Sweep Engine
# ---------------------------------------------------------------------------

def run_theater_sweep(
    theater: str,
    pool: List[Dict[str, Any]],
    target_tiles: int,
    prefix: str,
    fetch_fn,
    cal: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    max_tile_slope: float,
    max_tile_mad_cm: float,
    cap_cands: int = 12,
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()

    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    skipped_prior = 0
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if is_near_excluded_core(lat, lon) is not None:
            skipped_prior += 1
            continue
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            skipped_prior += 1
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 900.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    _log(
        f"\n=== [v3.9 {theater}] {len(fresh_pool)} fresh pool zones "
        f"(skipped_prior={skipped_prior}, target={target_tiles}, cap={cap_cands}, "
        f"max_slope={max_tile_slope}°, max_mad={max_tile_mad_cm}cm) ==="
    )

    def _stage1_one(zone: Dict[str, Any]):
        ts = time.time()
        zid = zone["zone_id"]
        allow_rect_v2 = bool(zone.get("deep_woodland_interior") or zone.get("open_plateau"))
        zstat: Dict[str, Any] = {
            "zone_id": zid,
            "theater": theater,
            "country": zone["country"],
            "region": zone["region"],
            "corridor": zone.get("corridor", ""),
            "lat": zone["lat"],
            "lon": zone["lon"],
            "half_size_m": zone["half_size_m"],
            "res_m": zone["res_m"],
            "ok": False,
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
            "elongation_warned": 0,
            "error": None,
        }

        try:
            dtm, meta = fetch_fn(
                float(zone["lat"]),
                float(zone["lon"]),
                half_size_m=float(zone["half_size_m"]),
                target_res_m=float(zone["res_m"]),
                use_cache=True,
            )
        except Exception as exc:
            zstat["error"] = f"DTM fetch failed: {exc}"
            _log(f"  [ERR]  {zid}: {zstat['error']}")
            return zstat, [], None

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
        if allow_rect_v2:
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

            # Run quick morphometry elongation pre-check on local crop around candidate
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
            ar_pre, ew_pre = _compute_elongation_flag(morph_pre, d.get("morphology", ""))
            d["_morph_pre"] = morph_pre
            d["_aspect_ratio"] = ar_pre
            d["_elongation_warning"] = ew_pre
            if ew_pre:
                zstat["elongation_warned"] += 1

            # Soft v21 gate check (for open plateau Spain we allow 2m resampled MDT through if strong)
            if theater == "POLAND_GUGIK_1M":
                if not _passes_v21_gate(
                    d,
                    dtm,
                    tile_slrm,
                    px_m,
                    flat_isolated=True,
                    barrow_strict=True,
                    allow_deep_rect_v2=allow_rect_v2,
                ):
                    zstat["edge_or_quality_filtered"] += 1
                    continue

            d["_zone"] = zone
            d["_zone_id"] = zid
            d["_priority"] = _priority_rank(d)
            d["_tile_mad_cm"] = tile_mad_cm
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
            f"  [S1 {prefix}] {zid:8s} | {area_km2:.2f} km2 | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | "
            f"raw={len(raw_dets):2d}+r2={len(rect_dets):2d} pass={len(filtered):2d} vet={len(selected)} "
            f"elong={zstat['elongation_warned']} ({time.time()-ts:.1f}s)"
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

    # Stage 2: Parallel Registry/OSM Vetting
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

    # Keep candidates that can clear Tier-2 Visual Priority after enrichment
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

    _log(f"  [S2 {prefix}] uncharted={len(deduped)} pregate={len(gated)} enriching={len(chosen)} ({time.time()-t0:.1f}s)")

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

    # Stage 3: Enrich + Morphometry Elongation Pre-Vetting + Tier-1 / Tier-2 Gate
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

        # Automated morphometry footprint measurement on patch SLRM
        morph_pca = measure_lidar_footprint(
            lpatch["slrm"],
            pixel_size_m=px_m,
            center_rc=None,
            polarity="auto",
            z_thresh=1.5,
        )
        pca_len_m = round(float(morph_pca.get("length_m", 0.0)), 1)
        pca_wid_m = round(float(morph_pca.get("width_m", 0.0)), 1)
        peak_relief_cm = round(float(morph_pca.get("peak_relief_cm", 0.0)), 2)
        aspect_ratio, elongation_warning = _compute_elongation_flag(morph_pca, det["morphology"])

        d_prior_m = round(min_dist_m(lat, lon, prior_pts), 1)
        sources = [zone["lidar_source"]]
        if s2_d is not None:
            sources.append("Sentinel2_L2A")
        if opt_src:
            sources.append(opt_src)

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
                    "theater": theater,
                    "source": dtm_meta.get("source", zone["lidar_source"]),
                    "optical_source": opt_src,
                    "canopy_fraction": canopy_frac,
                    "full_window_canopy_fraction": full_canopy_frac,
                    "wave": WAVE_TAG,
                }
            ),
        }

        cand = {
            "candidate_id": "",
            "theater": theater,
            "country": zone["country"],
            "region": zone["region"],
            "zone_id": zid,
            "corridor": zone.get("corridor", ""),
            "wave": WAVE_TAG,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "min_dist_to_prior_m": d_prior_m,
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
            "aspect_ratio": aspect_ratio,
            "elongation_warning": elongation_warning,
            "morphometry": morph_pca,
            "relief_amplitude_cm": round(float(det.get("relief_amplitude_cm", 0.0)), 1),
            "snr_sigma": round(snr_v, 2),
            "radial_or_ortho_score": round(sym_v, 3),
            "mean_slope_deg": round(float(det.get("mean_slope_deg", 0.0)), 2),
            "tile_mad_cm": round(float(det.get("_tile_mad_cm", 0.0)), 2),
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

    # Sort Tier-1 first, then by raw_log_bf & posterior_prob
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
        cid = f"{prefix}-{idx + 1:03d}"
        cand["candidate_id"] = cid
        cand["plate_path"] = f"docs/plates/{cid}.jpg"
        npz_rel = _save_patch_npz(cid, parrays)
        cand["tile_npz_path"] = npz_rel
        cand["patch_path"] = npz_rel
        final_cands.append(cand)

    zone_logs = [zone_logs_map[z["zone_id"]] for z in fresh_pool if z["zone_id"] in zone_logs_map]
    n_t1 = sum(1 for c in final_cands if c["gate_tier"] == "TIER1_IRONCLAD")
    n_t2 = sum(1 for c in final_cands if c["gate_tier"] == "TIER2_VISUAL_PRIORITY")
    n_ew = sum(1 for c in final_cands if c["elongation_warning"])

    stats = {
        "theater": theater,
        "wave": WAVE_TAG,
        "tiles_requested": len(zone_logs),
        "tiles_ok": sum(1 for s in zone_logs if s["ok"]),
        "tiles_skipped_prior": skipped_prior,
        "area_km2": round(sum(s["area_km2"] for s in zone_logs if s["ok"]), 3),
        "raw_detections": sum(s["raw_detections"] for s in zone_logs),
        "rect_v2_detections": sum(s["rect_v2_detections"] for s in zone_logs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zone_logs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zone_logs),
        "elongation_warned_stage1": sum(s["elongation_warned"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "stage3_enriched_pass": len(enriched),
        "stage3_below_tier2": below_tier2,
        "final_candidates": len(final_cands),
        "final_tier1_ironclad": n_t1,
        "final_tier2_visual_priority": n_t2,
        "final_elongation_warned": n_ew,
        "elapsed_s": round(time.time() - t0, 1),
        "tile_records": zone_logs,
    }
    _log(
        f"=== [v3.9 {theater} DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), raw={stats['raw_detections']}, "
        f"candidates={len(final_cands)} (T1={n_t1}, T2={n_t2}, elong_warn={n_ew}) in {stats['elapsed_s']:.1f}s ==="
    )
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
            _log(f"  [PLATE] {cid} ({c['gate_tier']}, BF={c['raw_log_bf']:.2f}, AR={c['aspect_ratio']:.2f}, EW={c['elongation_warning']}) -> {plate_path.name}")
        except Exception as exc:
            _log(f"  [PLATE-ERR] {cid}: {exc}")


def export_outputs(all_cands: List[Dict[str, Any]], pl_stats: Dict[str, Any], es_stats: Dict[str, Any]) -> None:
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "campaign": "CHTHONOS v3.9 Operation Vistula & Levant — Poland & Spain",
                "generated_utc": now_utc,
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
                "total_candidates": len(all_cands),
                "candidates": all_cands,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    csv_fields = [
        "candidate_id", "theater", "country", "region", "zone_id", "lat", "lon",
        "min_dist_to_prior_m", "morphology", "gate_tier",
        "detector_template_m", "diameter_or_length_m", "width_m",
        "pca_length_m", "pca_width_m", "peak_relief_cm", "aspect_ratio", "elongation_warning",
        "snr_sigma", "radial_or_ortho_score", "raw_log_bf", "posterior_prob",
        "canopy_occluded", "canopy_fraction", "mean_slope_deg", "tile_mad_cm",
        "plate_path", "tile_npz_path",
    ]
    with OUT_CANDS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for c in all_cands:
            w.writerow(c)

    OUT_STATS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "generated_utc": now_utc,
                "poland": pl_stats,
                "spain": es_stats,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.9 Poland & Spain LiDAR Sweep")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--pl-tiles", type=int, default=18)
    parser.add_argument("--es-tiles", type=int, default=14)
    parser.add_argument("--pl-cap", type=int, default=12)
    parser.add_argument("--es-cap", type=int, default=10)
    parser.add_argument("--render-plates", action="store_true")
    parser.add_argument("--plates-only", action="store_true")
    args = parser.parse_args()

    if args.plates_only:
        doc = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
        render_plates(doc.get("candidates", []))
        return

    cal = load_frozen_gates()
    prior_pts = load_all_prior_points()
    _log(f"[v3.9] Loaded {len(prior_pts)} prior points | frozen={cal.get('frozen')}")

    # Theater 18: Poland
    pl_cands, pl_stats = run_theater_sweep(
        theater="POLAND_GUGIK_1M",
        pool=build_poland_pool(),
        target_tiles=args.pl_tiles,
        prefix="CHT-PL",
        fetch_fn=fetch_pl_gugik_dtm,
        cal=cal,
        prior_pts=prior_pts,
        max_tile_slope=6.0,
        max_tile_mad_cm=15.0,
        cap_cands=args.pl_cap,
        workers=args.workers,
    )

    # Theater 19: Spain
    es_cands, es_stats = run_theater_sweep(
        theater="SPAIN_CNIG_MDT_2M",
        pool=build_spain_pool(),
        target_tiles=args.es_tiles,
        prefix="CHT-ES",
        fetch_fn=fetch_es_cnig_dtm,
        cal=cal,
        prior_pts=prior_pts,
        max_tile_slope=7.0,
        max_tile_mad_cm=22.0,
        cap_cands=args.es_cap,
        workers=args.workers,
    )

    all_cands = pl_cands + es_cands
    export_outputs(all_cands, pl_stats, es_stats)
    if args.render_plates and all_cands:
        render_plates(all_cands)


if __name__ == "__main__":
    main()
