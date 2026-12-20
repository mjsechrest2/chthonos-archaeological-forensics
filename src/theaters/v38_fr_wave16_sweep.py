"""CHTHONOS v3.8 ("Operation Europe & Levant") — France Lorraine & Burgundy Wave 16 Sweep.

Sweeps 24 fresh dead-flat 0.5 m IGN LiDAR HD tiles (~8.65 km², slope <= 4.5°, tile_mad <= 9 cm)
strictly >= 500 m from ALL prior v1.0-v3.7 tiles & candidates (>= 1050 m tile centers),
across:
  - Forêt de la Reine (fanning around 48.79, 5.85)
  - Forêt de Haye
  - Forêt de Châtillon
  - Forêt de Haguenau
  (STRICTLY NO WWI Compiègne!)

Uses 1300-series IDs (`CHT-FR-1301..`), locked `data/validation/frozen_gates.json`
strict Tier-1 Ironclad pre-filter:
    raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5,
    radial_or_ortho_score >= 0.51, osm_modern_kill == False, UNCHARTED_CANDIDATE.
Also calls `from src.core import measure_lidar_footprint` on each candidate to record
automated PCA `pca_length_m` & `pca_width_m` alongside `detector_template_m`.
Cap top 12 Tier-1.

Strict ownership:
  - src/theaters/v38_fr_wave16_sweep.py
  - data/processed/v38_fr_*
  - data/processed/v38_fr_triage_sheets/*
  - data/processed/v38_fr_verdicts.json
  - data/processed/patches/CHT-FR-13*.npz
  - docs/plates/CHT-FR-13*.jpg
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

from src.core import measure_lidar_footprint
from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    fetch_fr_lidarhd_dtm,
    fetch_sentinel2_cropmark,
)
from src.core.detectors import (
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
)
from src.core.lidar_viz import compute_slrm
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
RUNS_DIR = DATA_DIR / "v38_fr_runs"
TRIAGE_DIR = DATA_DIR / "v38_fr_triage_sheets"
OUT_CANDS_JSON = DATA_DIR / "v38_fr_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v38_fr_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v38_fr_stats.json"

WAVE_TAG = "v3.8_operation_europe_levant_fr_wave16"
THEATER = "FRANCE_LIDAR_HD"
PREFIX = "CHT-FR"
LIDAR_SRC = "FR_IGN_LIDAR_HD_05m"

TARGET_TILES = 24
CAP_CANDS = 12
ID_BASE = 1301

IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0

MAX_CAND_SLOPE = 4.5
MAX_TILE_SLOPE = 4.5
MAX_TILE_MAD_CM = 9.0


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Comprehensive Prior Exclusion Index (>= 500 m Hard Guard across v1.0-v3.7)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all prior v1.0-v3.7 JSON files."""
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

    for fp in sorted(DATA_DIR.rglob("*.json")):
        if fp.name.startswith("v38_fr_") or any(p.startswith("v38_fr_") for p in fp.parts):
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


def _save_patch_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


# ---------------------------------------------------------------------------
# France Wave 16 Pool (24 target dead-flat 0.5m tiles, generous reserve pool)
#   - Forêt de la Reine (fanning around 48.79, 5.85)
#   - Forêt de Haye
#   - Forêt de Châtillon
#   - Forêt de Haguenau
#   (STRICTLY NO WWI Compiègne!)
# ---------------------------------------------------------------------------

def build_fr_v38_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1 — Interleaved across all 4 target forests
        ("V38-FR01", "Lorraine — Foret de la Reine (Minorville / Royaumeix N)", "Lorraine Reine Plain Forest", 48.776, 5.870),
        ("V38-FR02", "Lorraine — Foret de Haye (Velaine-en-Haye / Gondreville)", "Lorraine Haye Limestone Plateau", 48.698, 6.012),
        ("V38-FR03", "Burgundy — Foret de Chatillon (Villiers-le-Duc / Vanvey)", "Chatillonais Limestone Plateau", 47.826, 4.745),
        ("V38-FR04", "Alsace — Foret de Haguenau (Soufflenheim / Schirrhein N)", "Haguenau Alluvial Terrace", 48.838, 7.912),

        # Round 2
        ("V38-FR05", "Lorraine — Foret de la Reine (Manonville / Noviant-aux-Pres S)", "Lorraine Reine Plain Forest", 48.802, 5.882),
        ("V38-FR06", "Lorraine — Foret de Haye (Sexey-les-Bois / Velaine W)", "Lorraine Haye Limestone Plateau", 48.712, 5.992),
        ("V38-FR07", "Burgundy — Foret de Chatillon (Prusly-sur-Ource / Maisey)", "Chatillonais Limestone Plateau", 47.848, 4.718),
        ("V38-FR08", "Alsace — Foret de Haguenau (Surbourg / Biblisheim W)", "Haguenau Alluvial Terrace", 48.888, 7.812),

        # Round 3
        ("V38-FR09", "Lorraine — Foret de la Reine (Royaumeix / Andilly E)", "Lorraine Reine Plain Forest", 48.772, 5.898),
        ("V38-FR10", "Lorraine — Foret de Haye (Champigneulles / Marbache W)", "Lorraine Haye Limestone Plateau", 48.742, 6.092),
        ("V38-FR11", "Burgundy — Foret de Chatillon (Nod-sur-Seine / Aisey)", "Chatillonais Limestone Plateau", 47.768, 4.652),
        ("V38-FR12", "Alsace — Foret de Haguenau (Bischwiller / Oberhoffen E)", "Haguenau Alluvial Terrace", 48.798, 7.892),

        # Round 4
        ("V38-FR13", "Lorraine — Foret de la Reine (Hamonville / Mandres-aux-Quatre-Tours)", "Lorraine Reine Plain Forest", 48.818, 5.818),
        ("V38-FR14", "Lorraine — Foret de Haye (Gondreville / Villey-Saint-Etienne)", "Lorraine Haye Limestone Plateau", 48.718, 5.952),
        ("V38-FR15", "Burgundy — Foret de Chatillon (Mauvilly / Beaulieu N)", "Chatillonais Limestone Plateau", 47.765, 4.758),
        ("V38-FR16", "Alsace — Foret de Haguenau (Haguenau / Marienthal E)", "Haguenau Alluvial Terrace", 48.812, 7.838),

        # Round 5
        ("V38-FR17", "Lorraine — Foret de la Reine (Sanzey / Menil-la-Tour N)", "Lorraine Reine Plain Forest", 48.768, 5.838),
        ("V38-FR18", "Lorraine — Foret de Haye (Maron / Chaligny W Plateau)", "Lorraine Haye Limestone Plateau", 48.652, 6.028),
        ("V38-FR19", "Burgundy — Foret de Chatillon (Bremur-et-Vaurois / Semond)", "Chatillonais Limestone Plateau", 47.742, 4.682),
        ("V38-FR20", "Alsace — Foret de Haguenau (Hatten / Rittershoffen S)", "Haguenau Alluvial Terrace", 48.882, 7.932),

        # Round 6
        ("V38-FR21", "Lorraine — Foret de la Reine (Rambucourt / Bouconville E)", "Lorraine Reine Plain Forest", 48.838, 5.792),
        ("V38-FR22", "Lorraine — Foret de Haye (Maron / Clairlieu Interior)", "Lorraine Haye Limestone Plateau", 48.668, 6.062),
        ("V38-FR23", "Burgundy — Foret de Chatillon (Essarois / Recey-sur-Ource N)", "Chatillonais Limestone Plateau", 47.762, 4.812),
        ("V38-FR24", "Alsace — Foret de Haguenau (Sessenheim / Stattmatten W)", "Haguenau Alluvial Terrace", 48.812, 7.958),

        # Round 7 (Reserves for strict slope <= 4.5° / mad <= 9cm & >= 1050m clearance)
        ("V38-FR25", "Lorraine — Foret de la Reine (Minorville / Domèvre-en-Haye)", "Lorraine Reine Plain Forest", 48.788, 5.918),
        ("V38-FR26", "Lorraine — Foret de Haye (Fontenoy-sur-Moselle / Liverdun)", "Lorraine Haye Limestone Plateau", 48.738, 5.978),
        ("V38-FR27", "Burgundy — Foret de Chatillon (Louesme / Courban S)", "Chatillonais Limestone Plateau", 47.878, 4.718),
        ("V38-FR28", "Alsace — Foret de Haguenau (Schirrhein / Soufflenheim W)", "Haguenau Alluvial Terrace", 48.822, 7.892),

        # Round 8 (Reserves)
        ("V38-FR29", "Lorraine — Foret de la Reine (Beaumont / Seicheprey W)", "Lorraine Reine Plain Forest", 48.848, 5.812),
        ("V38-FR30", "Lorraine — Foret de Haye (Liverdun / Pompey Interior)", "Lorraine Haye Limestone Plateau", 48.755, 6.048),
        ("V38-FR31", "Burgundy — Foret de Chatillon (Voulaines / Leuglay W)", "Chatillonais Limestone Plateau", 47.812, 4.798),
        ("V38-FR32", "Alsace — Foret de Haguenau (Kaltenhouse / Oberhoffen N)", "Haguenau Alluvial Terrace", 48.785, 7.852),

        # Round 9 (Reserves)
        ("V38-FR33", "Lorraine — Foret de la Reine (Bouconville / Xivray-et-Marvoisin)", "Lorraine Reine Plain Forest", 48.858, 5.768),
        ("V38-FR34", "Lorraine — Foret de Haye (Maxeville / Laxou W Plateau)", "Lorraine Haye Limestone Plateau", 48.695, 6.078),
        ("V38-FR35", "Burgundy — Foret de Chatillon (Chambain / Beneuvre W)", "Chatillonais Limestone Plateau", 47.785, 4.892),
        ("V38-FR36", "Alsace — Foret de Haguenau (Dauendorf / Neubourg E)", "Haguenau Alluvial Terrace", 48.825, 7.772),

        # Round 10 (Reserves)
        ("V38-FR37", "Lorraine — Foret de la Reine (Broussey-en-Woevre / Raulecourt)", "Lorraine Reine Plain Forest", 48.812, 5.722),
        ("V38-FR38", "Lorraine — Foret de Haye (Pierre-la-Treiche / Chaudeney E)", "Lorraine Haye Limestone Plateau", 48.645, 5.968),
        ("V38-FR39", "Burgundy — Foret de Chatillon (Montliot-et-Courcelles / Vix E)", "Chatillonais Limestone Plateau", 47.895, 4.622),
        ("V38-FR40", "Alsace — Foret de Haguenau (Niederschaeffolsheim / Harthouse W)", "Haguenau Alluvial Terrace", 48.785, 7.798),

        # Round 11 (Extra Reserves)
        ("V38-FR41", "Lorraine — Foret de la Reine (Manonville / Tremblecourt W)", "Lorraine Reine Plain Forest", 48.808, 5.915),
        ("V38-FR42", "Lorraine — Foret de Haye (Chavigny / Messein W Plateau)", "Lorraine Haye Limestone Plateau", 48.638, 6.048),
        ("V38-FR43", "Burgundy — Foret de Chatillon (Coulmier-le-Sec / Puits N)", "Chatillonais Limestone Plateau", 47.752, 4.542),
        ("V38-FR44", "Alsace — Foret de Haguenau (Kutzenhausen / Lobsann S)", "Haguenau Alluvial Terrace", 48.918, 7.868),

        # Round 12 (Extra Reserves)
        ("V38-FR45", "Lorraine — Foret de la Reine (Lagney / Lucey E Woods)", "Lorraine Reine Plain Forest", 48.748, 5.872),
        ("V38-FR46", "Lorraine — Foret de Haye (Aingeray / Sexey-les-Bois N)", "Lorraine Haye Limestone Plateau", 48.732, 5.968),
        ("V38-FR47", "Burgundy — Foret de Chatillon (St-Germain-le-Rocheux / Rochefort)", "Chatillonais Limestone Plateau", 47.742, 4.628),
        ("V38-FR48", "Alsace — Foret de Haguenau (Betschdorf / Schwabwiller E)", "Haguenau Alluvial Terrace", 48.888, 7.905),

        # Round 13 (Extra Reserves)
        ("V38-FR49", "Lorraine — Foret de la Reine (Flirey / Limey-Remenauville)", "Lorraine Reine Plain Forest", 48.875, 5.868),
        ("V38-FR50", "Lorraine — Foret de Haye (Saizerais / Marbache N)", "Lorraine Haye Limestone Plateau", 48.782, 6.048),
        ("V38-FR51", "Burgundy — Foret de Chatillon (Recey-sur-Ource / Menesble)", "Chatillonais Limestone Plateau", 47.732, 4.868),
        ("V38-FR52", "Alsace — Foret de Haguenau (Rountzenheim / Kauffenheim N)", "Haguenau Alluvial Terrace", 48.852, 7.972),

        # Round 14 (Extra Reserves)
        ("V38-FR53", "Lorraine — Foret de la Reine (Boucq / Sanzey W Woods)", "Lorraine Reine Plain Forest", 48.765, 5.792),
        ("V38-FR54", "Lorraine — Foret de Haye (Neuves-Maisons / Pont-St-Vincent W)", "Lorraine Haye Limestone Plateau", 48.618, 6.048),
        ("V38-FR55", "Burgundy — Foret de Chatillon (Buncey / Ampilly-le-Sec E)", "Chatillonais Limestone Plateau", 47.825, 4.625),
        ("V38-FR56", "Alsace — Foret de Haguenau (Drusenheim / Herrlisheim N)", "Haguenau Alluvial Terrace", 48.772, 7.932),

        # Round 15 (Extra Reserves)
        ("V38-FR57", "Lorraine — Foret de la Reine (Gironville / Geville N)", "Lorraine Reine Plain Forest", 48.798, 5.742),
        ("V38-FR58", "Lorraine — Foret de Haye (Villers-les-Nancy / Chavigny W)", "Lorraine Haye Limestone Plateau", 48.662, 6.082),
        ("V38-FR59", "Burgundy — Foret de Chatillon (Bissey-la-Cote / Courban)", "Chatillonais Limestone Plateau", 47.852, 4.775),
        ("V38-FR60", "Alsace — Foret de Haguenau (Forstfeld / Kesseldorf W)", "Haguenau Alluvial Terrace", 48.868, 7.968),
    ]
    return [
        {
            "zone_id": zid,
            "theater": THEATER,
            "country": "France",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300.0,
            "res_m": 0.5,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_oak_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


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


def run_fr_wave16(
    pool: List[Dict[str, Any]],
    cal: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()

    # Pre-filter pool for >= MIN_TILE_CLEARANCE_M from ALL prior v1.0-v3.7 points & >= 900m mutual spacing
    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    skipped_prior = 0
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            skipped_prior += 1
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 900.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    _log(
        f"\n=== [v3.8 {THEATER}] {len(fresh_pool)} fresh pool zones (skipped_prior={skipped_prior}, "
        f"target={TARGET_TILES}, cap={CAP_CANDS}, max_slope={MAX_CAND_SLOPE}°, max_mad={MAX_TILE_MAD_CM}cm) ==="
    )

    def _stage1_one(zone: Dict[str, Any]):
        ts = time.time()
        zid = zone["zone_id"]
        deep_wood = bool(zone.get("deep_woodland_interior", False))
        open_plat = bool(zone.get("open_plateau", False))
        allow_rect_v2 = deep_wood or open_plat
        zstat: Dict[str, Any] = {
            "zone_id": zid,
            "theater": THEATER,
            "region": zone["region"],
            "corridor": zone.get("corridor", ""),
            "lat": zone["lat"],
            "lon": zone["lon"],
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
            "auto_killed_nonqual_rect": 0,
            "error": None,
        }

        try:
            dtm, meta = fetch_fr_lidarhd_dtm(
                float(zone["lat"]),
                float(zone["lon"]),
                half_size_m=float(zone["half_size_m"]),
                res_m=float(zone["res_m"]),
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

        if med_slope > MAX_TILE_SLOPE or tile_mad_cm > MAX_TILE_MAD_CM:
            zstat["error"] = (
                f"Terrain gate reject (med_slope={med_slope}°>{MAX_TILE_SLOPE}° "
                f"or tile_mad={tile_mad_cm}cm>{MAX_TILE_MAD_CM}cm)"
            )
            _log(f"  [SKIP-TERRAIN] {zid}: {zstat['error']}")
            return zstat, [], None

        zstat["ok"] = True
        raw_dets = detect_lidar_structures(dtm, px_m, meta, min_snr=3.3, max_candidates=28)
        rect_dets: List[Dict[str, Any]] = []
        if allow_rect_v2:
            try:
                rect_dets = detect_rectilinear_earthworks_v2(dtm, px_m, meta, min_snr=3.3, max_candidates=10)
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
            margin_m = max(120.0, 0.72 * diam) if is_r2 else max(44.0, 0.92 * diam)
            margin_px = int(round(margin_m / px_m))
            if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
                zstat["edge_or_quality_filtered"] += 1
                continue

            lat, lon = float(d["lat"]), float(d["lon"])
            if min_dist_m(lat, lon, prior_pts) < MIN_CLEARANCE_M:
                zstat["overlap_prior_filtered"] += 1
                continue

            slope = float(d.get("mean_slope_deg", 0.0))
            plow = float(d.get("plow_fft_score", 0.0))
            relief = float(d.get("relief_amplitude_cm", 0.0))
            sym = float(d.get("radial_or_ortho_score", 0.0))
            snr = float(d.get("snr_sigma", 0.0))
            dmad = float(d.get("tile_mad_cm", tile_mad_cm))

            if (
                slope > MAX_CAND_SLOPE
                or dmad > MAX_TILE_MAD_CM
                or plow > 0.58
                or relief < 14.0
                or relief > 350.0
                or sym < 0.48
                or snr < 3.3
            ):
                zstat["edge_or_quality_filtered"] += 1
                continue
            if is_r2 and (plow > 0.50 or sym < IRONCLAD_MIN_SYM):
                zstat["edge_or_quality_filtered"] += 1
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
            if any(haversine_m(lat, lon, float(s["lat"]), float(s["lon"])) < 40.0 for s in selected):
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
            f"  [S1 FR] {zid:8s} | {area_km2:.2f} km2 | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | "
            f"raw={len(raw_dets):2d}+r2={len(rect_dets):2d} pass={len(filtered):2d} vet={len(selected)} ({time.time()-ts:.1f}s)"
        )
        return zstat, selected, (dtm, meta)

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    cursor = 0
    while sum(1 for s in zone_logs_map.values() if s["ok"]) < TARGET_TILES and cursor < len(fresh_pool):
        need = TARGET_TILES - sum(1 for s in zone_logs_map.values() if s["ok"])
        batch = fresh_pool[cursor : cursor + max(need, workers)]
        cursor += len(batch)
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for zstat, dets, dtm_pair in ex.map(_stage1_one, batch):
                zid = zstat["zone_id"]
                zone_logs_map[zid] = zstat
                if dtm_pair is not None and dets:
                    dtm_store[zid] = dtm_pair
                all_to_vet.extend(dets)
                if sum(1 for s in zone_logs_map.values() if s["ok"]) >= TARGET_TILES:
                    break

    # Stage 2: Parallel Registry Vetting
    def _stage2_one(det: Dict[str, Any]):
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
        if any(haversine_m(lat, lon, float(p[0]["lat"]), float(p[0]["lon"])) < 85.0 for p in deduped):
            continue
        deduped.append(item)

    gated = [it for it in deduped if float(it[2]["raw_log_bf"]) >= (IRONCLAD_MIN_BF - 1.8)]
    zcnt: Dict[str, int] = {}
    chosen = []
    for it in gated:
        zid = it[0]["_zone_id"]
        if zcnt.get(zid, 0) >= 2:
            continue
        chosen.append(it)
        zcnt[zid] = zcnt.get(zid, 0) + 1
        if len(chosen) >= CAP_CANDS + 16:
            break

    _log(f"  [S2 FR] uncharted={len(deduped)} pregate={len(gated)} enriching={len(chosen)} ({time.time()-t0:.1f}s)")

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

    # Stage 3: Enrich + PCA Morphometry + Strict Ironclad Gate
    def _stage3_one(item):
        det, reg, _ = item
        zone = det["_zone"]
        zid = zone["zone_id"]
        dtm, dtm_meta = dtm_store[zid]
        lat, lon = float(det["lat"]), float(det["lon"])
        diam = float(det.get("diameter_or_length_m", 30.0))
        px_m = float(dtm_meta.get("pixel_size_m", zone["res_m"]))
        patch_half_m = max(95.0, min(155.0, round(diam * 1.45 / 5.0) * 5.0))
        is_r2 = bool(det.get("_from_rect_v2", False))

        opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(
            lat, lon, half_size_m=max(patch_half_m, 155.0) if is_r2 else patch_half_m
        )
        canopy_occ, canopy_frac, full_canopy_frac = _compute_canopy_metrics(opt_rgb, zone.get("landcover", ""))

        if is_r2:
            is_deep = canopy_occ and full_canopy_frac >= 0.42 and canopy_frac >= 0.45
            is_open = bool(zone.get("open_plateau", False)) and float(det.get("plow_fft_score", 0.0)) <= 0.48
            if not (is_deep or is_open):
                return None, None, zid, "nonqual_rect"

        if opt_rgb is not None and is_r2 and max(patch_half_m, 155.0) > patch_half_m + 5.0:
            opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(lat, lon, half_size_m=patch_half_m)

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

        if raw_bf < IRONCLAD_MIN_BF or post_p < IRONCLAD_MIN_PROB or snr_v < IRONCLAD_MIN_SNR or sym_v < IRONCLAD_MIN_SYM:
            return None, None, zid, "below_ironclad"

        # Automated PCA footprint measurement on patch SLRM
        morph_pca = measure_lidar_footprint(
            lpatch["slrm"],
            pixel_size_m=px_m,
            center_rc=None,
            polarity="auto",
            z_thresh=1.5,
        )
        pca_len_m = round(float(morph_pca.get("length_m", 0.0)), 1)
        pca_wid_m = round(float(morph_pca.get("width_m", 0.0)), 1)

        d_prior_m = round(min_dist_m(lat, lon, prior_pts), 1)

        sources = [LIDAR_SRC]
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
                    "theater": THEATER,
                    "source": dtm_meta.get("source", LIDAR_SRC),
                    "optical_source": opt_src,
                    "canopy_fraction": canopy_frac,
                    "full_window_canopy_fraction": full_canopy_frac,
                    "wave": WAVE_TAG,
                }
            ),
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
            "min_dist_to_prior_m": d_prior_m,
            "morphology": det["morphology"],
            "archetype": det["morphology"],
            "diameter_or_length_m": round(diam, 1),
            "diameter_m": round(diam, 1),
            "width_m": round(float(det.get("width_m", diam)), 1),
            "detector_template_m": round(diam, 1),
            "pca_length_m": pca_len_m,
            "pca_width_m": pca_wid_m,
            "pca_morphometry": morph_pca,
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
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for cand, parrays, zid, reason in ex.map(_stage3_one, chosen):
            if reason == "nonqual_rect":
                zone_logs_map[zid]["auto_killed_nonqual_rect"] += 1
            elif cand is not None and parrays is not None:
                enriched.append((cand, parrays))

    enriched.sort(key=lambda t: (-float(t[0]["raw_log_bf"]), -float(t[0]["posterior_prob"])))
    top_pairs = enriched[:CAP_CANDS]

    final_cands: List[Dict[str, Any]] = []
    for idx, (cand, parrays) in enumerate(top_pairs):
        cid = f"{PREFIX}-{ID_BASE + idx:04d}"
        cand["candidate_id"] = cid
        cand["plate_path"] = f"docs/plates/{cid}.jpg"
        npz_rel = _save_patch_npz(cid, parrays)
        cand["tile_npz_path"] = npz_rel
        cand["patch_path"] = npz_rel
        final_cands.append(cand)

    zone_logs = [zone_logs_map[z["zone_id"]] for z in fresh_pool if z["zone_id"] in zone_logs_map]
    stats = {
        "theater": THEATER,
        "wave": WAVE_TAG,
        "tiles_requested": len(zone_logs),
        "tiles_ok": sum(1 for s in zone_logs if s["ok"]),
        "tiles_skipped_prior": skipped_prior,
        "area_km2": round(sum(s["area_km2"] for s in zone_logs if s["ok"]), 3),
        "raw_detections": sum(s["raw_detections"] for s in zone_logs),
        "rect_v2_detections": sum(s["rect_v2_detections"] for s in zone_logs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zone_logs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zone_logs),
        "auto_killed_nonqual_rect": sum(s["auto_killed_nonqual_rect"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "stage3_ironclad_pass": len(enriched),
        "final_ironclad_candidates": len(final_cands),
        "elapsed_s": round(time.time() - t0, 1),
        "zones": zone_logs,
    }
    _log(
        f"=== [v3.8 {THEATER} DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{len(enriched)} in {stats['elapsed_s']:.1f}s ==="
    )
    return final_cands, stats


def export_results(cands: List[Dict[str, Any]], stats: Dict[str, Any]) -> None:
    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "campaign": "CHTHONOS v3.8 Operation Europe & Levant — France Lorraine & Burgundy Wave 16",
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ironclad_gate": {
                    "min_raw_log_bf": IRONCLAD_MIN_BF,
                    "min_posterior_prob": IRONCLAD_MIN_PROB,
                    "min_snr_sigma": IRONCLAD_MIN_SNR,
                    "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
                },
                "total_candidates": len(cands),
                "candidates": cands,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    csv_fields = [
        "candidate_id",
        "theater",
        "country",
        "region",
        "zone_id",
        "lat",
        "lon",
        "min_dist_to_prior_m",
        "morphology",
        "detector_template_m",
        "pca_length_m",
        "pca_width_m",
        "diameter_or_length_m",
        "width_m",
        "relief_amplitude_cm",
        "mean_slope_deg",
        "tile_mad_cm",
        "snr_sigma",
        "radial_or_ortho_score",
        "canopy_occluded",
        "canopy_fraction",
        "raw_log_bf",
        "posterior_prob",
        "novelty_status",
        "osm_modern_kill",
        "plate_path",
        "tile_npz_path",
    ]
    with OUT_CANDS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for c in cands:
            rv = c.get("registry_vetting", {})
            row = dict(c)
            row["novelty_status"] = rv.get("novelty_status", "UNCHARTED_CANDIDATE")
            row["osm_modern_kill"] = rv.get("osm_modern_kill", False)
            w.writerow(row)

    OUT_STATS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "campaign": "CHTHONOS v3.8 Operation Europe & Levant — France Lorraine & Burgundy Wave 16",
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ironclad_gate": {
                    "min_raw_log_bf": IRONCLAD_MIN_BF,
                    "min_posterior_prob": IRONCLAD_MIN_PROB,
                    "min_snr_sigma": IRONCLAD_MIN_SNR,
                    "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
                },
                **stats,
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def render_plates_and_sheets() -> None:
    from PIL import Image, ImageDraw
    from src.vetting.plate_generator import render_candidate_plate

    doc = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    cands = doc.get("candidates", [])
    if not cands:
        _log("[PLATES] No candidates to render.")
        return

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    TRIAGE_DIR.mkdir(parents=True, exist_ok=True)

    rendered_paths: List[Tuple[Dict[str, Any], Path]] = []
    for c in cands:
        cid = c["candidate_id"]
        npz_path = PROJECT_ROOT / c["tile_npz_path"]
        plate_path = PLATES_DIR / f"{cid}.jpg"
        try:
            render_candidate_plate(c, npz_path, plate_path)
            rendered_paths.append((c, plate_path))
            _log(f"  [PLATE] {cid} -> {plate_path.name}")
        except Exception as exc:
            _log(f"  [PLATE-ERR] {cid}: {exc}")

    # Build compact 3x3 contact sheets
    cell_w, cell_h = 640, 420
    pad = 12
    sheet_idx = 1
    for i in range(0, len(rendered_paths), 9):
        chunk = rendered_paths[i : i + 9]
        cols, rows = 3, 3
        canvas = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * cell_h + (rows + 1) * pad), (18, 18, 22))
        draw = ImageDraw.Draw(canvas)
        for j, (c, ppath) in enumerate(chunk):
            r, col = divmod(j, cols)
            x0 = pad + col * (cell_w + pad)
            y0 = pad + r * (cell_h + pad)
            try:
                im = Image.open(ppath).convert("RGB")
                im.thumbnail((cell_w, cell_h - 26))
                canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + 24))
            except Exception:
                pass
            lbl = (
                f"{c['candidate_id']} | {c['morphology']} | tmpl={c['detector_template_m']}m "
                f"pca={c.get('pca_length_m',0)}x{c.get('pca_width_m',0)}m | "
                f"BF={c['raw_log_bf']:.1f} P={c['posterior_prob']:.2f}"
            )
            draw.text((x0 + 6, y0 + 4), lbl, fill=(240, 230, 190))
        out_sheet = TRIAGE_DIR / f"v38_fr_triage_sheet_{sheet_idx:02d}.jpg"
        canvas.save(out_sheet, quality=88)
        _log(f"  [SHEET] {out_sheet.name} ({len(chunk)} candidates)")
        sheet_idx += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.8 France Lorraine & Burgundy Wave 16 Sweep")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--render-plates", action="store_true")
    parser.add_argument("--plates-only", action="store_true")
    args = parser.parse_args()

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if args.plates_only:
        render_plates_and_sheets()
        return

    cal = load_frozen_gates()
    prior_pts = load_all_prior_points()
    _log(
        f"[v3.8 FR Wave 16] Loaded {len(prior_pts)} prior exclusion points (v1.0-v3.7) "
        f"(clearance >= {MIN_CLEARANCE_M}m) | frozen={cal.get('frozen')}"
    )

    cands, stats = run_fr_wave16(build_fr_v38_pool(), cal, prior_pts, workers=args.workers)
    (RUNS_DIR / f"{THEATER}.json").write_text(
        json.dumps({"stats": stats, "candidates": cands}, indent=2),
        encoding="utf-8",
    )
    export_results(cands, stats)
    if args.render_plates:
        render_plates_and_sheets()


if __name__ == "__main__":
    main()
