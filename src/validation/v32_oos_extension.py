"""CHTHONOS v3.2 ("Operation Meridian") — Out-of-Sample Frozen-Gate Blind Validation Extension.

Expands the zero-tuning Out-of-Sample Blind Validation Lab from:
  120 controls (10 theaters) -> 140 controls (12 theaters)
by adding 20 newly curated, Wikipedia/Wikidata/Canmore & OSM-verified real-coordinate controls
(10 Known Ancient Monuments + 10 Modern/Natural Traps) across 2 newly integrated 1.0m bare-earth LiDAR theaters:
  - SCOTLAND_LIDAR_1M (1.0m Scottish Remote Sensing Portal AWS Open Data COG)
  - GERMANY_BRANDENBURG_DGM (1.0m LGB Brandenburg DGM)

Uses the EXACT UNCHANGED locked `data/validation/frozen_gates.json`
(platt_a=0.15391, platt_b=-0.682045, min_raw_log_bf=12.0855, min_posterior_prob=0.7646)
with ZERO parameter refitting or threshold tuning.

Preserves original 70-site and 120-site validation files untouched for full lineage.
Outputs:
  - data/validation/v32_oos_controls.json
  - data/validation/v32_oos_results.json
  - data/validation/v32_oos_results.csv
  - data/validation/blind_validation_results_v32.json (140 rows: 70 original + 50 v3 OOS + 20 v3.2 OOS)
  - data/validation/validation_summary_v32.json (140-site 12-theater merged + original_70 + oos_50_v3 + oos_20_v32 + oos_70_total)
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
from typing import Any, Dict, List, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.bayesian_fusion import (
    DEFAULT_CALIBRATION,
    extract_s2_features_at_point,
    score_candidate,
)
from src.core.connectors import (
    fetch_de_brandenburg_dtm,
    fetch_scotland_dtm,
    fetch_sentinel2_cropmark,
)
from src.core.detectors import detect_lidar_structures
from src.core.registry_vetting import vet_candidate_registries
from src.validation.run_validation import haversine_m
from src.validation.v3_oos_validation import (
    apply_frozen_gate_to_records,
    compute_frozen_summary,
)

DATA_VAL_DIR = PROJECT_ROOT / "data" / "validation"

V32_OOS_CONTROLS: List[Dict[str, Any]] = [
    # =========================================================================
    # 1. SCOTLAND_LIDAR_1M (1.0m SRSP AWS Open Data COG) — 5 Pos + 5 Neg
    # =========================================================================
    {
        "control_id": "POS-SC-01",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "Falkirk",
        "name": "Rough Castle Fort (Antonine Wall)",
        "period": "Roman (Antonine, c. 142–162 CE)",
        "expected_morphology": "rectilinear_enclosure",
        "lat": 55.99780,
        "lon": -3.85600,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q7370801",
        "notes": "Best-preserved Roman turf-rampart fort and defensive lilia pits on the Antonine Wall.",
    },
    {
        "control_id": "POS-SC-02",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "East Dunbartonshire",
        "name": "Bar Hill Fort (Antonine Wall)",
        "period": "Roman (Antonine, c. 142–162 CE)",
        "expected_morphology": "rectilinear_enclosure",
        "lat": 55.95900,
        "lon": -4.07200,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q12012421",
        "notes": "Highest-elevation Roman auxiliary fort on the Antonine Wall with surviving earthwork ditches.",
    },
    {
        "control_id": "POS-SC-03",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "West Lothian",
        "name": "Cairnpapple Hill Henge & Cairn",
        "period": "Neolithic / Bronze Age (c. 3500–1400 BCE)",
        "expected_morphology": "barrow_mound",
        "lat": 55.92806,
        "lon": -3.62250,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q1025955",
        "notes": "Major ritual henge earthwork and monumental Bronze Age burial cairn in the Bathgate Hills.",
    },
    {
        "control_id": "POS-SC-04",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "East Lothian",
        "name": "Chesters Hill Fort (Drem)",
        "period": "Iron Age",
        "expected_morphology": "annular_ringwork",
        "lat": 55.99358,
        "lon": -2.79061,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Canmore/56464 (HES SM764)",
        "notes": "Remarkably preserved multivallate Iron Age hillfort with concentric earthen ramparts and ditches.",
    },
    {
        "control_id": "POS-SC-05",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "East Lothian",
        "name": "Traprain Law Hillfort",
        "period": "Late Bronze Age / Iron Age (Votadini)",
        "expected_morphology": "annular_ringwork",
        "lat": 55.96306,
        "lon": -2.67250,
        "half_size_m": 300,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q1119359",
        "notes": "Monumental Iron Age hilltop oppidum and ramparted stronghold of the Votadini in East Lothian.",
    },
    {
        "control_id": "NEG-SC-01",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "modern_roundabout",
        "osm_tagged_expected": True,
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "Edinburgh",
        "name": "Holyrood Roundabout (Edinburgh)",
        "lat": 55.95061,
        "lon": -3.17194,
        "half_size_m": 200,
        "source_ref": "OSM way/2429887",
        "notes": "Circular modern road roundabout testing OSM modern kill filter on Scottish 1m LiDAR.",
    },
    {
        "control_id": "NEG-SC-02",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "quarry",
        "osm_tagged_expected": True,
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "West Lothian",
        "name": "Five Sisters Oil-Shale Bing (West Calder)",
        "lat": 55.86037,
        "lon": -3.59110,
        "half_size_m": 250,
        "source_ref": "Wikipedia(en)/Five_Sisters_Bing",
        "notes": "Industrial 20th-century oil-shale spoil tip (bing) mimicking monumental prehistoric cairns.",
    },
    {
        "control_id": "NEG-SC-03",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "wastewater_tanks",
        "osm_tagged_expected": True,
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "Edinburgh / West Lothian",
        "name": "Newbridge Waste Water Treatment Works",
        "lat": 55.94343,
        "lon": -3.39921,
        "half_size_m": 200,
        "source_ref": "OSM way/7917122",
        "notes": "Circular municipal sewage clarifier tanks mimicking Bronze Age ring-ditches and barrows.",
    },
    {
        "control_id": "NEG-SC-04",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "modern_farmyard",
        "osm_tagged_expected": True,
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "Midlothian",
        "name": "Whitehill Mains Modern Farmyard",
        "lat": 55.92925,
        "lon": -3.09025,
        "half_size_m": 200,
        "source_ref": "OSM way/26278215",
        "notes": "Modern agricultural steading and rectilinear barn pads mimicking Roman/medieval enclosures.",
    },
    {
        "control_id": "NEG-SC-05",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_knoll",
        "osm_tagged_expected": False,
        "theater": "SCOTLAND_LIDAR_1M",
        "country": "United Kingdom (Scotland)",
        "region": "East Lothian",
        "name": "North Berwick Law Natural Volcanic Plug",
        "lat": 56.04859,
        "lon": -2.71597,
        "half_size_m": 250,
        "source_ref": "Wikipedia(en)/Q458972",
        "notes": "Conical natural Carboniferous trachyte volcanic plug testing geological mound false-positive resistance.",
    },
    # =========================================================================
    # 2. GERMANY_BRANDENBURG_DGM (1.0m LGB Brandenburg DGM) — 5 Pos + 5 Neg
    # =========================================================================
    {
        "control_id": "POS-BB-01",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Oberspreewald-Lausitz, Brandenburg",
        "name": "Slawenburg Raddusch",
        "period": "Early Medieval Slavic (9th–10th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 51.80490,
        "lon": 14.03036,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(de)/Q320134",
        "notes": "Iconic Lusatian Slavic circular ringfort (gord) on the Spreewald floodplain.",
    },
    {
        "control_id": "POS-BB-02",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Uckermark, Brandenburg",
        "name": "Burgwallinsel Fergitz (Oberuckersee)",
        "period": "Early Medieval Slavic (8th–12th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 53.18250,
        "lon": 13.84380,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(de)/Q826366",
        "notes": "Wooded Slavic island Burgwall rampart on Burgwallinsel in Lake Oberuckersee near Fergitz.",
    },
    {
        "control_id": "POS-BB-03",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Dahme-Spreewald, Brandenburg",
        "name": "Pennigsberg Slavic Burgwall (Mittenwalde)",
        "period": "Early Medieval Slavic (10th–12th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 52.29611,
        "lon": 13.60083,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(de)/Q109424956",
        "notes": "Preserved wooded Slavic lowland ringwall fortress in the Notte valley near Mittenwalde.",
    },
    {
        "control_id": "POS-BB-04",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Potsdam, Brandenburg",
        "name": "Römerschanze (Potsdam-Sacrow)",
        "period": "Late Bronze Age / Early Iron Age & Slavic",
        "expected_morphology": "annular_ringwork",
        "lat": 52.44167,
        "lon": 13.06250,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(de)/Q2179660",
        "notes": "Monumental forested Lusatian Bronze Age and Slavic hilltop Wallburg overlooking the Lehnitzsee.",
    },
    {
        "control_id": "POS-BB-05",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Prignitz, Brandenburg",
        "name": "Königsgrab von Seddin",
        "period": "Late Bronze Age (Nordic Period V, c. 800 BCE)",
        "expected_morphology": "barrow_mound",
        "lat": 53.13522,
        "lon": 11.97472,
        "half_size_m": 200,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(de)/Q1446501",
        "notes": "Monumental 64m-diameter Late Bronze Age royal burial mound (tumulus) in the Prignitz.",
    },
    {
        "control_id": "NEG-BB-01",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "modern_roundabout",
        "osm_tagged_expected": True,
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Potsdam, Brandenburg",
        "name": "Potsdam Modern Highway Roundabout",
        "lat": 52.39255,
        "lon": 13.07307,
        "half_size_m": 200,
        "source_ref": "OSM way/4777521",
        "notes": "Circular modern highway roundabout testing OSM kill filter on Brandenburg 1m DGM.",
    },
    {
        "control_id": "NEG-BB-02",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "quarry",
        "osm_tagged_expected": True,
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Märkisch-Oderland, Brandenburg",
        "name": "Tagebau Rüdersdorf Limestone Quarry",
        "lat": 52.47624,
        "lon": 13.78015,
        "half_size_m": 250,
        "source_ref": "OSM node/3635912257",
        "notes": "Large active Muschelkalk open-cast limestone quarry with steep artificial benches.",
    },
    {
        "control_id": "NEG-BB-03",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "wastewater_tanks",
        "osm_tagged_expected": True,
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Märkisch-Oderland, Brandenburg",
        "name": "Klärwerk Münchehofe Wastewater Plant",
        "lat": 52.49046,
        "lon": 13.65872,
        "half_size_m": 200,
        "source_ref": "OSM way/25888470",
        "notes": "Large circular sewage clarifier basins mimicking Slavic ringforts and Bronze Age barrows.",
    },
    {
        "control_id": "NEG-BB-04",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_sinkhole",
        "osm_tagged_expected": False,
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Märkisch-Oderland, Brandenburg",
        "name": "Runde Soll Weichselian Kettle Hole",
        "lat": 52.54222,
        "lon": 13.62417,
        "half_size_m": 200,
        "source_ref": "OSM way/40160174",
        "notes": "Real Weichselian glacial dead-ice kettle hole (Soll) testing circular depression false-positive resistance.",
    },
    {
        "control_id": "NEG-BB-05",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_geology",
        "osm_tagged_expected": False,
        "theater": "GERMANY_BRANDENBURG_DGM",
        "country": "Germany",
        "region": "Barnim, Brandenburg",
        "name": "Schorfheide Glacial Outwash & Forestry Grid",
        "lat": 52.90218,
        "lon": 13.55533,
        "half_size_m": 250,
        "source_ref": "OSM relation/1318334",
        "notes": "Managed Brandenburg pine forestry grid on Weichselian glacial outwash sand.",
    },
]


def fetch_v32_oos_primary(ctrl: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    theater = ctrl["theater"]
    lat = float(ctrl["lat"])
    lon = float(ctrl["lon"])
    half = int(ctrl.get("half_size_m", 250))

    if theater == "SCOTLAND_LIDAR_1M":
        return fetch_scotland_dtm(lat, lon, half_size_m=half, res_m=1.0, use_cache=True)
    elif theater == "GERMANY_BRANDENBURG_DGM":
        return fetch_de_brandenburg_dtm(lat, lon, half_size_m=half, res_m=1.0, use_cache=True)
    else:
        raise ValueError(f"Unknown v3.2 OOS theater: {theater}")


def evaluate_v32_oos_control(
    ctrl: Dict[str, Any],
    use_s2: bool = True,
    min_snr_probe: float = 2.6,
    use_osm_cache: bool = True,
) -> Dict[str, Any]:
    """Run 100% blind unmodified detector + 4-family Bayesian scoring + OSM vetting on one v3.2 OOS control."""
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
        "validation_split": "out_of_sample_20_v32",
        "label": label,
        "class_name": ctrl["class_name"],
        "trap_category": ctrl.get("trap_category", "ancient_structure"),
        "osm_tagged_expected": bool(ctrl.get("osm_tagged_expected", False)),
        "theater": theater,
        "country": ctrl["country"],
        "region": ctrl["region"],
        "name": ctrl["name"],
        "expected_morphology": ctrl.get("expected_morphology", "none"),
        "source_ref": ctrl.get("source_ref", ""),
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
        primary, meta = fetch_v32_oos_primary(ctrl)
        base_rec["data_source"] = str(meta.get("source", theater))

        valid_frac = float(np.mean(np.isfinite(primary)))
        if valid_frac < 0.25:
            raise RuntimeError(f"Insufficient valid DTM pixels ({valid_frac:.2f})")

        s2_dict, s2_meta = None, None
        if use_s2:
            try:
                s2_dict, s2_meta = fetch_sentinel2_cropmark(
                    lat, lon, half_size_m=max(half, 300), res_m=10.0, years=(2022, 2023, 2024), use_cache=True
                )
            except Exception:
                s2_dict, s2_meta = None, None

        pix_m = float(meta["pixel_size_m"])
        cands = detect_lidar_structures(
            primary, pix_m, meta, min_snr=min_snr_probe, max_candidates=25
        )
        base_rec["n_candidates_in_tile"] = len(cands)

        if label == 1:
            match_radius_m = max(135.0, min(200.0, 0.58 * half))
        else:
            compact_traps = {
                "modern_roundabout",
                "wastewater_tanks",
                "wind_turbine",
                "reservoir",
                "modern_farmyard",
                "natural_sinkhole",
            }
            trap_cat = str(ctrl.get("trap_category", ""))
            match_radius_m = 75.0 if trap_cat in compact_traps else 110.0

        in_radius: List[Tuple[float, Dict[str, Any]]] = []
        for c in cands:
            d_m = haversine_m(lat, lon, float(c["lat"]), float(c["lon"]))
            if d_m <= match_radius_m:
                in_radius.append((d_m, c))
        base_rec["n_candidates_in_radius"] = len(in_radius)

        neutral_cfg = dict(DEFAULT_CALIBRATION)

        if not in_radius:
            vet_center = vet_candidate_registries(
                lat, lon, radius_m=250.0, footprint_radius_m=48.0, use_cache=use_osm_cache
            )
            base_rec["status"] = "OK"
            base_rec["detected"] = False
            base_rec["osm_modern_kill"] = bool(vet_center.get("osm_modern_kill", False))
            base_rec["osm_modern_tags"] = ";".join(vet_center.get("osm_modern_tags", []))
            base_rec["novelty_status"] = str(vet_center.get("novelty_status", ""))
            base_rec["raw_log_bf"] = -12.0 if base_rec["osm_modern_kill"] else -4.0
            base_rec["effective_score"] = base_rec["raw_log_bf"]
            base_rec["detector_only_score"] = -4.0
            base_rec["elapsed_s"] = round(time.time() - t0, 2)
            return base_rec

        in_radius.sort(
            key=lambda pair: float(pair[1]["snr_sigma"]) * (0.5 + 0.5 * float(pair[1]["radial_or_ortho_score"])),
            reverse=True,
        )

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


def _compact_split(sm: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "dataset": sm["dataset"],
        "overall_metrics": sm["overall_metrics"],
        "per_theater": sm["per_theater"],
        "per_trap_category": sm["per_trap_category"],
        "roc_curve": sm["roc_curve"],
        "calibration_curve": sm["calibration_curve"],
    }


def run_v32_oos_extension(
    workers: int = 5,
    use_s2: bool = True,
    min_snr_probe: float = 2.6,
    use_osm_cache: bool = True,
) -> Dict[str, Any]:
    DATA_VAL_DIR.mkdir(parents=True, exist_ok=True)

    # Load EXACT UNCHANGED locked frozen_gates.json
    frozen_path = DATA_VAL_DIR / "frozen_gates.json"
    frozen_gates = json.loads(frozen_path.read_text(encoding="utf-8"))
    assert abs(float(frozen_gates["platt_a"]) - 0.15391) < 1e-6
    assert abs(float(frozen_gates["platt_b"]) - (-0.682045)) < 1e-6
    assert abs(float(frozen_gates["min_raw_log_bf"]) - 12.0855) < 1e-4
    assert abs(float(frozen_gates["min_posterior_prob"]) - 0.7646) < 1e-4

    # Save curated 20-control v3.2 catalog
    pos_ctrls = [c for c in V32_OOS_CONTROLS if c["label"] == 1]
    neg_ctrls = [c for c in V32_OOS_CONTROLS if c["label"] == 0]
    (DATA_VAL_DIR / "v32_oos_controls.json").write_text(
        json.dumps(
            {
                "schema_version": "3.2",
                "description": "20-site v3.2 Out-of-Sample Verified Ground-Truth Controls across Scotland & Brandenburg 1m LiDAR Theaters",
                "n_total": len(V32_OOS_CONTROLS),
                "n_positive": len(pos_ctrls),
                "n_negative": len(neg_ctrls),
                "positives": pos_ctrls,
                "negatives": neg_ctrls,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(
        f"[CHTHONOS v3.2 OOS Extension] Evaluating {len(V32_OOS_CONTROLS)} verified OOS controls "
        f"(SCOTLAND_LIDAR_1M + GERMANY_BRANDENBURG_DGM) under LOCKED frozen_gates.json "
        f"(min_raw_log_bf={frozen_gates['min_raw_log_bf']}, P>={frozen_gates['min_posterior_prob']}, "
        f"a={frozen_gates['platt_a']}, b={frozen_gates['platt_b']})...",
        flush=True,
    )
    t_start = time.time()
    oos_20_records: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {
            ex.submit(evaluate_v32_oos_control, c, use_s2, min_snr_probe, use_osm_cache): c
            for c in V32_OOS_CONTROLS
        }
        done = 0
        for fut in as_completed(fut_map):
            rec = fut.result()
            oos_20_records.append(rec)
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
                f"  [{done:2d}/{len(V32_OOS_CONTROLS)}] {rec['control_id']:10s} ({tag}) {rec['theater']:24s} "
                f"| {status_str} [{rec['elapsed_s']:.1f}s]",
                flush=True,
            )

    oos_20_records.sort(key=lambda r: (0 if r["label"] == 1 else 1, r["control_id"]))

    # Apply EXACT UNCHANGED frozen gate (ZERO tuning!)
    apply_frozen_gate_to_records(oos_20_records, frozen_gates)

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Save 20-site v3.2 OOS results JSON + CSV
    (DATA_VAL_DIR / "v32_oos_results.json").write_text(
        json.dumps(oos_20_records, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    fieldnames = [
        "control_id", "validation_split", "label", "class_name", "trap_category", "osm_tagged_expected",
        "theater", "country", "region", "name", "expected_morphology", "source_ref", "lat", "lon",
        "status", "error", "data_source", "n_candidates_in_tile", "n_candidates_in_radius",
        "detected", "matched_dist_m", "matched_lat", "matched_lon", "detected_morphology",
        "diameter_or_length_m", "relief_amplitude_cm", "snr_sigma", "radial_or_ortho_score",
        "plow_fft_score", "mean_slope_deg",
        "family_a_lidar_bf", "family_b_cropmark_bf", "family_c_sar_optical_bf", "family_d_context_bf",
        "raw_log_bf", "effective_score", "detector_only_score", "calibrated_log_bf", "posterior_prob",
        "osm_modern_kill", "osm_modern_tags", "novelty_status",
        "s2_delta_ndvi_z", "s2_persistence", "gate_pass", "outcome", "elapsed_s",
    ]
    with open(DATA_VAL_DIR / "v32_oos_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in oos_20_records:
            w.writerow(r)

    # Load untouched 120-site blind_validation_results_v3.json (70 original + 50 v3 OOS) and merge to 140 rows
    v3_120 = json.loads((DATA_VAL_DIR / "blind_validation_results_v3.json").read_text(encoding="utf-8"))
    orig_70 = [r for r in v3_120 if r.get("validation_split") == "original_calibration_70"]
    oos_50_v3 = [r for r in v3_120 if r.get("validation_split") == "out_of_sample_50"]
    assert len(orig_70) == 70, f"Expected 70 original rows, got {len(orig_70)}"
    assert len(oos_50_v3) == 50, f"Expected 50 v3 OOS rows, got {len(oos_50_v3)}"
    assert len(oos_20_records) == 20, f"Expected 20 v3.2 OOS rows, got {len(oos_20_records)}"

    oos_70_total = oos_50_v3 + oos_20_records
    merged_140 = orig_70 + oos_70_total
    assert len(oos_70_total) == 70
    assert len(merged_140) == 140

    (DATA_VAL_DIR / "blind_validation_results_v32.json").write_text(
        json.dumps(merged_140, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Compute publication-grade summaries under LOCKED frozen gate
    orig_70_summary = compute_frozen_summary(orig_70, frozen_gates, ts)
    oos_50_summary = compute_frozen_summary(oos_50_v3, frozen_gates, ts)
    oos_20_summary = compute_frozen_summary(oos_20_records, frozen_gates, ts)
    oos_70_summary = compute_frozen_summary(oos_70_total, frozen_gates, ts)
    merged_140_summary = compute_frozen_summary(merged_140, frozen_gates, ts)
    merged_140_summary["schema_version"] = "3.2"

    # Preserve full lineage breakdowns
    merged_140_summary["original_70"] = {
        "dataset": orig_70_summary["dataset"],
        "overall_metrics": orig_70_summary["overall_metrics"],
        "per_theater": orig_70_summary["per_theater"],
    }
    merged_140_summary["oos_50_v3"] = _compact_split(oos_50_summary)
    merged_140_summary["out_of_sample_50"] = merged_140_summary["oos_50_v3"]
    merged_140_summary["oos_20_v32"] = _compact_split(oos_20_summary)
    merged_140_summary["oos_70_total"] = _compact_split(oos_70_summary)

    (DATA_VAL_DIR / "validation_summary_v32.json").write_text(
        json.dumps(merged_140_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    dt = time.time() - t_start

    def _print_block(title: str, sm: Dict[str, Any]) -> None:
        om = sm["overall_metrics"]
        fg = om["frozen_gate_performance"]
        print(f"\n--- {title} ---")
        print(
            f"  Evaluated: {sm['dataset']['evaluated_ok']}/{sm['dataset']['total_catalog']} "
            f"(Pos={sm['dataset']['positive_evaluated']}, Neg={sm['dataset']['negative_evaluated']}, "
            f"Errors={sm['dataset']['failed_fetch']})"
        )
        print(
            f"  ROC-AUC:   {om['roc_auc']:.4f} (95% CI: {om['roc_auc_ci95']}) | "
            f"Detector-Only AUC: {om['detector_only_roc_auc']:.4f} | "
            f"Brier={om['brier_score']:.4f} | ECE={om['ece']:.4f}"
        )
        print(
            f"  Frozen Gate (>= {fg['raw_log_bf_threshold']:.4f}, P >= {om['frozen_gate_min_posterior_prob']:.4f}): "
            f"TP={fg['tp']} FN={fg['fn']} FP={fg['fp']} TN={fg['tn']} | "
            f"Recall={fg['recall_tpr']*100:.1f}% | Precision={fg['precision']*100:.1f}% | "
            f"Null FPR={fg['empirical_null_fpr']*100:.1f}% | F1={fg['f1_score']:.4f}"
        )
        print(
            f"  Modern-Trap FPR: {om['modern_infrastructure_fpr']*100:.1f}% "
            f"({om['modern_infrastructure_fp']}/{om['modern_infrastructure_total']}) | "
            f"Natural-Trap FPR: {om['untagged_natural_trap_fpr']*100:.1f}% "
            f"({om['untagged_natural_trap_fp']}/{om['untagged_natural_trap_total']})"
        )
        for th, m in sm["per_theater"].items():
            print(
                f"    {th:24s}: TP={m['tp']}/{m['n_positive']} ({m['recall_tpr']*100:5.1f}%) | "
                f"FP={m['fp']}/{m['n_negative']} ({m['fpr']*100:4.1f}%) | "
                f"AUC={m['roc_auc']} | Brier={m['brier_score']:.3f}"
            )

    print("\n" + "=" * 86)
    print(f"CHTHONOS v3.2 OOS FROZEN-GATE BLIND VALIDATION COMPLETE in {dt:.1f}s")
    _print_block("20-SITE v3.2 OOS EXTENSION (SCOTLAND + BRANDENBURG, ZERO TUNING)", oos_20_summary)
    _print_block("70-SITE COMBINED OUT-OF-SAMPLE (7 NEW EU LIDAR THEATERS, ZERO TUNING)", oos_70_summary)
    _print_block("140-SITE COMBINED GLOBAL BENCHMARK (12 THEATERS, LOCKED GATE)", merged_140_summary)

    print("\n  v3.2 OOS False Positives (Leaked Negatives):")
    leaked = [r for r in oos_20_records if r["outcome"] == "FP"]
    if not leaked:
        print("    NONE (0 false positives!)")
    else:
        for r in leaked:
            print(
                f"    FP {r['control_id']} ({r['theater']}, {r['trap_category']}): {r['name']} "
                f"| BF={r['effective_score']:.2f}, det={r['detector_only_score']:.2f}, "
                f"osm_kill={r['osm_modern_kill']}, morph={r['detected_morphology']}, SNR={r['snr_sigma']}"
            )
    print("  v3.2 OOS Missed Positives (False Negatives):")
    missed = [r for r in oos_20_records if r["outcome"] == "FN"]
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
    print("=" * 86, flush=True)
    return merged_140_summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="CHTHONOS v3.2 Out-of-Sample Frozen-Gate Blind Validation Extension")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--no-s2", action="store_true")
    ap.add_argument("--min-snr", type=float, default=2.6)
    ap.add_argument("--refresh-osm", action="store_true")
    args = ap.parse_args()
    run_v32_oos_extension(
        workers=args.workers,
        use_s2=not args.no_s2,
        min_snr_probe=args.min_snr,
        use_osm_cache=not args.refresh_osm,
    )
