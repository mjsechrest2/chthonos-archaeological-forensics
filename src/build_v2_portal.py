#!/usr/bin/env python3
"""
CHTHONOS v2.0 ("Operation Stratigraphy") — Data Sync, Portal Builder & Integrity Validator.

Syncs all v2.0 catalogs, red-team audit logs, validation summaries, and multi-wave sweep
statistics into docs/data/, generates Google Earth KML, builds the 4-tab docs/index.html
(Simple Guide & Progress + Interactive Map & Catalog + Evidence Plates & Red-Team Audit +
Scientific Validation & Outreach), invokes src/build_pdf_dossier.py, and runs strict
integrity assertions.
"""

from __future__ import annotations

import csv
import html
import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PROC = PROJECT_ROOT / "data" / "processed"
DATA_VAL = PROJECT_ROOT / "data" / "validation"
DOCS_DIR = PROJECT_ROOT / "docs"
DOCS_DATA = DOCS_DIR / "data"
DOCS_PLATES = DOCS_DIR / "plates"
OUTREACH_DIR = PROJECT_ROOT / "outreach"

THEATER_META: Dict[str, Dict[str, Any]] = {
    "UK_ENGLAND_LIDAR": {
        "label": "UK / England (EA 1m LiDAR)",
        "short": "UK / England",
        "sensor": "EA 1m Bare-Earth DTM",
        "master_file": "theater_uk_england_plate.jpg",
    },
    "NETHERLANDS_AHN4": {
        "label": "Netherlands (AHN4 0.5m)",
        "short": "Netherlands",
        "sensor": "PDOK AHN4 0.5m DTM",
        "master_file": "theater_netherlands_veluwe_plate.jpg",
    },
    "SWITZERLAND_ALTI3D": {
        "label": "Switzerland (swissALTI3D 0.5m)",
        "short": "Switzerland",
        "sensor": "swisstopo swissALTI3D 0.5m",
        "master_file": "theater_switzerland_alpine_plate.jpg",
    },
    "GERMANY_NRW_DGM": {
        "label": "Germany / NRW (1m DGM)",
        "short": "Germany (NRW)",
        "sensor": "Geobasis NRW 1m DGM",
        "master_file": "theater_germany_nrw_plate.jpg",
    },
    "BELGIUM_FLANDERS_DHMV": {
        "label": "Belgium / Flanders (DHMV II 1m)",
        "short": "Belgium (Flanders)",
        "sensor": "Digitaal Vlaanderen DHMV II 1m",
        "master_file": "theater_belgium_flanders_plate.jpg",
    },
    "WALES_LIDAR_1M": {
        "label": "Wales (NRW 1m LiDAR)",
        "short": "Wales",
        "sensor": "NRW Wales 1m DTM",
        "master_file": "theater_wales_lidar_plate.jpg",
    },
    "ESTONIA_MAAAMET_1M": {
        "label": "Estonia (Maa-amet 1m LiDAR)",
        "short": "Estonia",
        "sensor": "Maa-amet 1m ALS DTM",
        "master_file": "theater_estonia_baltic_plate.jpg",
    },
    "FRANCE_LIDAR_HD": {
        "label": "France (IGN LiDAR HD 0.5m)",
        "short": "France",
        "sensor": "IGN LiDAR HD 0.5m DTM",
        "master_file": "theater_france_lidarhd_plate.jpg",
    },
    "GERMANY_BRANDENBURG_DGM": {
        "label": "Germany / Brandenburg (LGB 1m DGM1)",
        "short": "Germany (Brandenburg)",
        "sensor": "LGB GeoBasis-BB 1m DGM1",
        "master_file": "theater_germany_brandenburg_plate.jpg",
    },
    "SCOTLAND_LIDAR_1M": {
        "label": "Scotland (SRSP 1m LiDAR)",
        "short": "Scotland",
        "sensor": "SRSP 1m Bare-Earth DTM",
        "master_file": "theater_scotland_lidar_plate.jpg",
    },
    "US_3DEP_LIDAR": {
        "label": "United States (USGS 3DEP 1m)",
        "short": "United States",
        "sensor": "USGS 3DEP 1m LiDAR",
        "master_file": "theater_us_3dep_plate.jpg",
    },
    "MENA_ARID": {
        "label": "Arid MENA & N. Africa (Opt + SAR)",
        "short": "Arid MENA",
        "sensor": "0.3m Optical + Sentinel-1/2",
        "master_file": "theater_mena_arid_plate.jpg",
    },
    "NORTH_AFRICA_ARID": {
        "label": "North Africa Arid (Opt + SAR)",
        "short": "North Africa",
        "sensor": "0.3m Optical + Sentinel-1/2",
        "master_file": "theater_north_africa_plate.jpg",
    },
    "SOUTH_AMERICA_ANDEAN": {
        "label": "Andes / Peru & Chile (Opt + SAR)",
        "short": "South America",
        "sensor": "0.5m Optical + Sentinel-1/2",
        "master_file": "theater_south_america_plate.jpg",
    },
    "POLAND_GUGIK_1M": {
        "label": "Poland (GUGiK NMT 1m)",
        "short": "Poland",
        "sensor": "GUGiK NMT 1m DTM",
        "master_file": "theater_poland_gugik_plate.jpg",
    },
    "SPAIN_CNIG_MDT_2M": {
        "label": "Spain (CNIG/IGN MDT 2m)",
        "short": "Spain",
        "sensor": "CNIG/IGN MDT 5m→2m",
        "master_file": "theater_spain_cnig_plate.jpg",
    },
}

THEATER_ALIASES = {
    "NETHERLANDS_AHN4_LIDAR": "NETHERLANDS_AHN4",
    "SWITZERLAND_ALTI3D_LIDAR": "SWITZERLAND_ALTI3D",
    "ARID_MENA_OPTICAL_SAR": "MENA_ARID",
    "SOUTH_AMERICA_ANDES_OPTICAL": "SOUTH_AMERICA_ANDEAN",
}


def canon_theater(th: str) -> str:
    th_clean = re.sub(r"_wave\d+$", "", (th or "").strip(), flags=re.IGNORECASE)
    return THEATER_ALIASES.get(th_clean, th_clean)


def load_json(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def aggregate_sweep_stats() -> Tuple[Dict[str, Any], Dict[str, Dict[str, Any]]]:
    """
    Aggregate exact screening stats from all sweep stats JSON files:
      - europe_sweep_stats.json
      - global_sweep_stats.json
      - v2_expansion_stats.json
      - v2_new_nations_stats.json
    """
    stat_files = [
        ("v1_europe", DATA_PROC / "europe_sweep_stats.json"),
        ("v1_global", DATA_PROC / "global_sweep_stats.json"),
        ("v2_expansion", DATA_PROC / "v2_expansion_stats.json"),
        ("v2_new_nations", DATA_PROC / "v2_new_nations_stats.json"),
        ("v21_france", DATA_PROC / "v21_france_stats.json"),
        ("v21_deep_eu", DATA_PROC / "v21_deep_eu_stats.json"),
        ("v21_deep_mena_us", DATA_PROC / "v21_deep_mena_us_stats.json"),
        ("v23_goldmine", DATA_PROC / "v23_goldmine_stats.json"),
        ("v24_france", DATA_PROC / "v24_france_stats.json"),
        ("v30_wave8", DATA_PROC / "v3_wave8_stats.json"),
        ("v31_scotland", DATA_PROC / "v31_scotland_stats.json"),
        ("v31_mena", DATA_PROC / "v31_mena_stats.json"),
        ("v32_wave10", DATA_PROC / "v32_wave10_stats.json"),
        ("v33_wave11", DATA_PROC / "v33_wave11_stats.json"),
        ("v34_eu_wave12", DATA_PROC / "v34_eu_wave12_stats.json"),
        ("v34_mena_us_wave12", DATA_PROC / "v34_mena_us_wave12_stats.json"),
        ("v35_no_at", DATA_PROC / "v35_no_at_stats.json"),
        ("v35_ca_nz", DATA_PROC / "v35_ca_nz_stats.json"),
        ("v35_mena_wave13", DATA_PROC / "v35_mena_stats.json"),
        ("v36_no_ca", DATA_PROC / "v36_no_ca_stats.json"),
        ("v36_mena_wave14", DATA_PROC / "v36_mena_stats.json"),
        ("v37_nl_fr", DATA_PROC / "v37_nl_fr_stats.json"),
        ("v37_mena_wave15", DATA_PROC / "v37_mena_stats.json"),
        ("v38_fr_wave16", DATA_PROC / "v38_fr_stats.json"),
        ("v38_mena_wave16", DATA_PROC / "v38_mena_stats.json"),
        ("v39_poland_spain", DATA_PROC / "v39_poland_spain_portal_stats.json"),
        ("v39_mena_wave17", DATA_PROC / "v39_mena_wave17_stats.json"),
        ("v40_nl_be", DATA_PROC / "v40_nl_be_portal_stats.json"),
        ("v40_mena_wave18", DATA_PROC / "v40_mena_wave18_stats.json"),
        ("v41_spain_f32", DATA_PROC / "v41_spain_f32_stats.json"),
        ("v41_mena_wave19", DATA_PROC / "v41_mena_wave19_stats.json"),
        ("v42_fr_uk", DATA_PROC / "v42_fr_uk_portal_stats.json"),
        ("v42_mena_wave20", DATA_PROC / "v42_mena_wave20_stats.json"),
        ("v43_nl_fr", DATA_PROC / "v43_nl_fr_portal_stats.json"),
        ("v43_mena_wave21a", DATA_PROC / "v43_mena_wave21a_stats.json"),
        ("v43_mena_wave21b", DATA_PROC / "v43_mena_wave21b_stats.json"),
        ("v44_mena_wave22a", DATA_PROC / "v44_mena_wave22a_stats.json"),
        ("v44_mena_wave22b", DATA_PROC / "v44_mena_wave22b_stats.json"),
        ("v45_uk_be", DATA_PROC / "v45_uk_be_portal_stats.json"),
        ("v45_mena_wave23a", DATA_PROC / "v45_mena_wave23a_stats.json"),
        ("v45_mena_wave23b", DATA_PROC / "v45_mena_wave23b_stats.json"),
        ("v46_mena_wave24a", DATA_PROC / "v46_mena_wave24a_stats.json"),
        ("v46_mena_wave24b", DATA_PROC / "v46_mena_wave24b_stats.json"),
        ("v47_mena_wave25a", DATA_PROC / "v47_mena_wave25a_stats.json"),
        ("v47_mena_wave25b", DATA_PROC / "v47_mena_wave25b_stats.json"),
        ("v48_mena_wave26a", DATA_PROC / "v48_mena_wave26a_stats.json"),
        ("v48_mena_wave26b", DATA_PROC / "v48_mena_wave26b_stats.json"),
        ("v49_nl_de", DATA_PROC / "v49_nl_de_portal_stats.json"),
        ("v49_mena_wave27a", DATA_PROC / "v49_mena_wave27a_stats.json"),
        ("v49_mena_wave27b", DATA_PROC / "v49_mena_wave27b_stats.json"),
        ("v50_mena_wave28a", DATA_PROC / "v50_mena_wave28a_stats.json"),
        ("v50_mena_wave28b", DATA_PROC / "v50_mena_wave28b_stats.json"),
        ("v51_mena_wave29a", DATA_PROC / "v51_mena_wave29a_stats.json"),
        ("v51_mena_wave29b", DATA_PROC / "v51_mena_wave29b_stats.json"),
        ("v52_mena_wave30a", DATA_PROC / "v52_mena_wave30a_stats.json"),
        ("v52_mena_wave30b", DATA_PROC / "v52_mena_wave30b_stats.json"),
        ("v53_mena_wave31a", DATA_PROC / "v53_mena_wave31a_stats.json"),
        ("v53_mena_wave31b", DATA_PROC / "v53_mena_wave31b_stats.json"),
        ("v54_mena_wave32a", DATA_PROC / "v54_mena_wave32a_stats.json"),
        ("v54_mena_wave32b", DATA_PROC / "v54_mena_wave32b_stats.json"),
        ("v55_mena_wave33a", DATA_PROC / "v55_mena_wave33a_stats.json"),
        ("v55_mena_wave33b", DATA_PROC / "v55_mena_wave33b_stats.json"),
        ("v56_mena_wave34a", DATA_PROC / "v56_mena_wave34a_stats.json"),
        ("v56_mena_wave34b", DATA_PROC / "v56_mena_wave34b_stats.json"),
        ("v57_mena_wave35a", DATA_PROC / "v57_mena_wave35a_stats.json"),
        ("v57_mena_wave35b", DATA_PROC / "v57_mena_wave35b_stats.json"),
        ("v58_mena_wave36a", DATA_PROC / "v58_mena_wave36a_stats.json"),
        ("v58_mena_wave36b", DATA_PROC / "v58_mena_wave36b_stats.json"),
        ("v59_mena_wave37a", DATA_PROC / "v59_mena_wave37a_stats.json"),
        ("v59_mena_wave37b", DATA_PROC / "v59_mena_wave37b_stats.json"),
        ("v60_mena_wave38a", DATA_PROC / "v60_mena_wave38a_stats.json"),
        ("v60_mena_wave38b", DATA_PROC / "v60_mena_wave38b_stats.json"),
        ("v61_mena_wave39a", DATA_PROC / "v61_mena_wave39a_stats.json"),
        ("v61_mena_wave39b", DATA_PROC / "v61_mena_wave39b_stats.json"),
        ("v62_mena_wave40a", DATA_PROC / "v62_mena_wave40a_stats.json"),
        ("v62_mena_wave40b", DATA_PROC / "v62_mena_wave40b_stats.json"),
        ("v63_mena_wave41a", DATA_PROC / "v63_mena_wave41a_stats.json"),
        ("v63_mena_wave41b", DATA_PROC / "v63_mena_wave41b_stats.json"),
        ("v64_mena_wave42a", DATA_PROC / "v64_mena_wave42a_stats.json"),
        ("v64_mena_wave42b", DATA_PROC / "v64_mena_wave42b_stats.json"),
        ("v65_mena_wave43a", DATA_PROC / "v65_mena_wave43a_stats.json"),
        ("v66_mena_wave43b", DATA_PROC / "v66_mena_wave43b_stats.json"),
    ]

    total_area = 0.0
    total_tiles = 0
    total_raw = 0
    per_theater: Dict[str, Dict[str, Any]] = {}

    def add_theater(th_key: str, tiles: int, area: float, raw: int) -> None:
        tk = canon_theater(th_key)
        entry = per_theater.setdefault(tk, {"tiles_screened": 0, "area_km2": 0.0, "raw_detections": 0})
        entry["tiles_screened"] += int(tiles or 0)
        entry["area_km2"] = round(entry["area_km2"] + float(area or 0.0), 3)
        entry["raw_detections"] += int(raw or 0)

    loaded_sources = []
    for tag, p in stat_files:
        if not p.exists():
            continue
        loaded_sources.append(p.name)
        d = load_json(p)

        # Case A: europe_sweep_stats / v2_new_nations_stats style ("totals" + "theaters")
        if isinstance(d.get("theaters"), dict) and d["theaters"]:
            t_dict = d["theaters"]
            sum_area = 0.0
            sum_tiles = 0
            sum_raw = 0
            for th_k, tv in t_dict.items():
                if not isinstance(tv, dict):
                    continue
                tiles = int(tv.get("tiles_screened") or tv.get("zones_succeeded") or tv.get("tiles_ok") or 0)
                area = float(tv.get("total_area_km2") or tv.get("area_screened_km2") or tv.get("area_km2") or 0.0)
                raw = int(tv.get("raw_detections") or tv.get("raw_detections_total") or tv.get("stage1_dets") or tv.get("final_ironclad_candidates") or 0)
                add_theater(th_k, tiles, area, raw)
                sum_tiles += tiles
                sum_area += area
                sum_raw += raw
            totals = d.get("totals") or {}
            total_area += float(totals.get("total_area_km2") or totals.get("area_screened_km2") or d.get("total_area_km2") or sum_area)
            total_tiles += int(totals.get("tiles_screened") or totals.get("zones_succeeded") or d.get("total_tiles_ok") or sum_tiles)
            total_raw += int(totals.get("raw_detections") or totals.get("raw_detections_total") or totals.get("total_raw_detections") or sum_raw)
            continue

        # Case B: global_sweep_stats / v2_expansion_stats style ("by_theater")
        if isinstance(d.get("by_theater"), dict) and d["by_theater"]:
            sum_area = 0.0
            sum_tiles = 0
            sum_raw = 0
            for th_k, tv in d["by_theater"].items():
                if not isinstance(tv, dict):
                    continue
                tiles = int(tv.get("zones_succeeded") or tv.get("tiles_screened") or 0)
                area = float(tv.get("area_screened_km2") or tv.get("total_area_km2") or 0.0)
                raw = int(tv.get("raw_detections") or tv.get("raw_detections_total") or 0)
                add_theater(th_k, tiles, area, raw)
                sum_tiles += tiles
                sum_area += area
                sum_raw += raw
            total_area += float(d.get("area_screened_km2") or d.get("total_area_km2") or sum_area)
            total_tiles += int(d.get("zones_succeeded") or d.get("tiles_screened") or sum_tiles)
            total_raw += int(d.get("raw_detections_total") or d.get("raw_detections") or sum_raw)
            continue

        # Case C: flat top-level totals (e.g., single-theater v21_france_stats.json, v31_scotland_stats.json, v31_mena_stats.json)
        t_area = float(d.get("total_area_km2") or d.get("area_screened_km2") or d.get("area_km2") or 0.0)
        t_tiles = int(d.get("tiles_screened") or d.get("zones_succeeded") or d.get("tiles_ok") or 0)
        t_raw = int(d.get("raw_detections_total") or d.get("raw_detections") or 0)
        if d.get("theater"):
            add_theater(str(d["theater"]), t_tiles, t_area, t_raw)
        elif tag == "v21_france":
            add_theater("FRANCE_LIDAR_HD", t_tiles, t_area, t_raw)
        total_area += t_area
        total_tiles += t_tiles
        total_raw += t_raw

    # Also check if europe_sweep_stats had wave2/wave3 tiles in totals already (yes: 99 tiles = 47.97 km2)
    agg = {
        "total_area_km2": round(total_area, 2),
        "total_tiles_analyzed": int(total_tiles),
        "raw_detections_total": int(total_raw),
        "stats_sources": loaded_sources,
    }
    return agg, per_theater


def build_validation_payload() -> Dict[str, Any]:
    v32_sum_path = DATA_VAL / "validation_summary_v32.json"
    v32_res_path = DATA_VAL / "blind_validation_results_v32.json"
    use_v32 = v32_sum_path.exists() and v32_res_path.exists()

    v3_sum_path = DATA_VAL / "validation_summary_v3.json"
    v3_res_path = DATA_VAL / "blind_validation_results_v3.json"
    use_v3 = (not use_v32) and v3_sum_path.exists() and v3_res_path.exists()

    if use_v32:
        val_sum = load_json(v32_sum_path)
        raw_res = load_json(v32_res_path)
    elif use_v3:
        val_sum = load_json(v3_sum_path)
        raw_res = load_json(v3_res_path)
    else:
        val_sum = load_json(DATA_VAL / "validation_summary.json") if (DATA_VAL / "validation_summary.json").exists() else {}
        raw_res = load_json(DATA_VAL / "blind_validation_results.json") if (DATA_VAL / "blind_validation_results.json").exists() else []
    gates = load_json(DATA_VAL / "frozen_gates.json") if (DATA_VAL / "frozen_gates.json").exists() else {}

    if isinstance(raw_res, dict) and "results" in raw_res:
        results_list = raw_res["results"]
    elif isinstance(raw_res, list):
        results_list = raw_res
    else:
        results_list = []

    om = val_sum.get("overall_metrics") or {}
    fg = om.get("frozen_gate_performance") or {}
    vm = gates.get("validation_metrics_at_gate") or val_sum.get("overall") or val_sum
    platt = om.get("platt_calibration") or gates.get("platt_calibration") or gates.get("platt") or {}
    controls = []
    tp_c = fn_c = fp_c = tn_c = 0
    for r in results_list:
        is_pos = int(r.get("label", 1 if r.get("ground_truth") == "POSITIVE" else 0)) == 1
        pred = bool(r.get("gate_pass") if "gate_pass" in r else (r.get("predicted_positive") or r.get("passed_ironclad")))
        outcome = str(r.get("outcome") or (("TP" if pred else "FN") if is_pos else ("FP" if pred else "TN")))
        if outcome == "TP":
            tp_c += 1
        elif outcome == "FN":
            fn_c += 1
        elif outcome == "FP":
            fp_c += 1
        else:
            tn_c += 1
        controls.append(
            {
                "control_id": r.get("control_id") or r.get("id"),
                "label": 1 if is_pos else 0,
                "ground_truth": "POSITIVE" if is_pos else "NEGATIVE",
                "name": r.get("name") or r.get("description"),
                "theater": canon_theater(r.get("theater") or ""),
                "validation_split": r.get("validation_split", "original_calibration_70"),
                "lat": r.get("lat"),
                "lon": r.get("lon"),
                "raw_log_bf": r.get("raw_log_bf") if r.get("raw_log_bf") is not None else r.get("effective_log_bf"),
                "posterior_prob": r.get("posterior_prob"),
                "predicted_positive": pred,
                "gate_pass": pred,
                "outcome": outcome,
            }
        )
    if use_v32:
        assert len(controls) == 140 and tp_c == 40 and fn_c == 29 and fp_c == 4 and tn_c == 67, (
            f"v3.2 140-site blind validation mismatch: N={len(controls)} TP={tp_c} FN={fn_c} FP={fp_c} TN={tn_c}"
        )
    elif use_v3:
        assert len(controls) == 120 and tp_c == 35 and fn_c == 24 and fp_c == 4 and tn_c == 57, (
            f"v3 120-site blind validation mismatch: N={len(controls)} TP={tp_c} FN={fn_c} FP={fp_c} TN={tn_c}"
        )
    else:
        assert tp_c == 20 and fn_c == 14 and fp_c == 2 and tn_c == 34, (
            f"Blind validation control outcome mismatch: TP={tp_c} FN={fn_c} FP={fp_c} TN={tn_c}"
        )

    out = {
        "schema_version": val_sum.get("schema_version", "3.2" if use_v32 else ("3.0" if use_v3 else "1.0")),
        "n_total": len(controls),
        "n_theaters": len(val_sum.get("per_theater") or {}),
        "roc_auc": om.get("roc_auc", vm.get("roc_auc", 0.8886)),
        "roc_auc_ci95": om.get("roc_auc_ci95", vm.get("roc_auc_ci95", [0.8241, 0.9433])),
        "detector_only_roc_auc": om.get("detector_only_roc_auc", vm.get("detector_only_roc_auc", 0.7827)),
        "brier_score": om.get("brier_score", vm.get("brier_score", 0.1316)),
        "ece": om.get("ece", vm.get("ece", 0.0439)),
        "platt_a": platt.get("a", gates.get("platt_a", 0.15391)),
        "platt_b": platt.get("b", gates.get("platt_b", -0.682045)),
        "frozen_threshold_bf": fg.get("raw_log_bf_threshold", gates.get("min_raw_log_bf", 12.0855)),
        "frozen_min_prob": om.get("frozen_gate_min_posterior_prob", gates.get("min_posterior_prob", 0.7646)),
        "recall": fg.get("recall_tpr", vm.get("recall_tpr", 0.5932)),
        "fpr": fg.get("empirical_null_fpr", vm.get("empirical_null_fpr", 0.0656)),
        "precision": fg.get("precision", vm.get("precision", 0.8974)),
        "f1_score": fg.get("f1_score", vm.get("f1_score", 0.7143)),
        "tp": tp_c,
        "fp": fp_c,
        "fn": fn_c,
        "tn": tn_c,
        "n_positives": tp_c + fn_c,
        "n_negatives": fp_c + tn_c,
        "modern_infrastructure_fpr": om.get("modern_infrastructure_fpr", vm.get("modern_infrastructure_fpr", 0.0244)),
        "modern_infrastructure_fp": om.get("modern_infrastructure_fp", vm.get("modern_infrastructure_fp", 1)),
        "modern_infrastructure_total": om.get("modern_infrastructure_total", vm.get("modern_infrastructure_total", 41)),
        "natural_feature_fpr": om.get("untagged_natural_trap_fpr", 0.1364),
        "natural_feature_fp": om.get("untagged_natural_trap_fp", 3),
        "natural_feature_total": om.get("untagged_natural_trap_total", 22),
        "per_theater": val_sum.get("per_theater", {}),
        "per_trap_category": val_sum.get("per_trap_category", {}),
        "roc_curve": val_sum.get("roc_curve", []),
        "calibration_curve": val_sum.get("calibration_curve", []),
        "out_of_sample_50": val_sum.get("out_of_sample_50") or val_sum.get("oos_50_v3"),
        "oos_20_v32": val_sum.get("oos_20_v32"),
        "oos_70_total": val_sum.get("oos_70_total"),
        "original_70": val_sum.get("original_70"),
        "controls": controls,
        "unvalidated_theaters": [
            "SOUTH_AMERICA_ANDEAN", "NORWAY_HOYDEDATA_1M", "AUSTRIA_TIROL_DGM_0.5M",
            "CANADA_HRDEM_1M", "NZ_LINZ_DEM_1M", "POLAND_GUGIK_1M", "SPAIN_CNIG_MDT_2M",
        ] if use_v32 else (
            ["SOUTH_AMERICA_ANDEAN", "GERMANY_BRANDENBURG_DGM", "SCOTLAND_LIDAR_1M"] if use_v3 else [
                "GERMANY_NRW_DGM", "BELGIUM_FLANDERS_DHMV", "WALES_LIDAR_1M",
                "ESTONIA_MAAAMET_1M", "FRANCE_LIDAR_HD", "SOUTH_AMERICA_ANDEAN",
            ]
        ),
    }
    return out


def write_geojson(survivors: List[Dict[str, Any]], path: Path) -> None:
    features = []
    for s in survivors:
        sc = s.get("scores") or {}
        rv = s.get("registry_vetting") or {}
        props = {
            "candidate_id": s["candidate_id"],
            "tier": s.get("tier", "TIER_1_IRONCLAD"),
            "tier_label": s.get("tier_label", "Tier 1 · Ironclad"),
            "cleared_frozen_ironclad_gate": bool(s.get("cleared_frozen_ironclad_gate", True)),
            "theater": s["theater"],
            "country": s.get("country", ""),
            "region": s.get("region", ""),
            "morphology": s.get("morphology", ""),
            "diameter_or_length_m": s.get("diameter_or_length_m"),
            "width_m": s.get("width_m"),
            "detector_template_m": s.get("detector_template_m"),
            "relief_amplitude_cm": s.get("relief_amplitude_cm"),
            "canopy_occluded": bool(s.get("canopy_occluded")),
            "raw_log_bf": sc.get("raw_log_bf"),
            "calibrated_log_bf": sc.get("calibrated_log_bf"),
            "posterior_prob": sc.get("posterior_prob"),
            "snr_sigma": sc.get("snr_sigma"),
            "novelty_status": rv.get("novelty_status", "UNCHARTED_CANDIDATE"),
            "redteam_status": s.get("redteam_status", "IRONCLAD_SURVIVOR"),
            "redteam_reason": s.get("redteam_reason", ""),
            "plate_path": s.get("plate_path", f"docs/plates/{s['candidate_id']}.jpg"),
        }
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [float(s["lon"]), float(s["lat"])]},
                "properties": props,
            }
        )
    fc = {
        "type": "FeatureCollection",
        "name": "CHTHONOS_v2_Ironclad_Uncharted_Candidates",
        "features": features,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(fc, f, indent=2, ensure_ascii=False)


def write_csv(rows: List[Dict[str, Any]], path: Path) -> None:
    fieldnames = [
        "candidate_id",
        "tier",
        "cleared_frozen_ironclad_gate",
        "theater",
        "country",
        "region",
        "lat",
        "lon",
        "morphology",
        "diameter_or_length_m",
        "width_m",
        "detector_template_m",
        "relief_amplitude_cm",
        "canopy_occluded",
        "raw_log_bf",
        "calibrated_log_bf",
        "posterior_prob",
        "snr_sigma",
        "novelty_status",
        "redteam_status",
        "redteam_reason",
        "plate_path",
    ]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for s in rows:
            sc = s.get("scores") or {}
            rv = s.get("registry_vetting") or {}
            w.writerow(
                {
                    "candidate_id": s.get("candidate_id", ""),
                    "tier": s.get("tier", "TIER_1_IRONCLAD"),
                    "cleared_frozen_ironclad_gate": bool(s.get("cleared_frozen_ironclad_gate", True)),
                    "theater": s.get("theater", ""),
                    "country": s.get("country", ""),
                    "region": s.get("region", ""),
                    "lat": s.get("lat", ""),
                    "lon": s.get("lon", ""),
                    "morphology": s.get("morphology", ""),
                    "diameter_or_length_m": s.get("diameter_or_length_m", ""),
                    "width_m": s.get("width_m", ""),
                    "detector_template_m": s.get("detector_template_m", ""),
                    "relief_amplitude_cm": s.get("relief_amplitude_cm", ""),
                    "canopy_occluded": bool(s.get("canopy_occluded")),
                    "raw_log_bf": sc.get("raw_log_bf", ""),
                    "calibrated_log_bf": sc.get("calibrated_log_bf", ""),
                    "posterior_prob": sc.get("posterior_prob", ""),
                    "snr_sigma": sc.get("snr_sigma", ""),
                    "novelty_status": rv.get("novelty_status", ""),
                    "redteam_status": s.get("redteam_status", ""),
                    "redteam_reason": s.get("redteam_reason", ""),
                    "plate_path": s.get("plate_path", ""),
                }
            )


def write_kml(survivors: List[Dict[str, Any]], path: Path) -> None:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<kml xmlns="http://www.opengis.net/kml/2.2">',
        "<Document>",
        "<name>CHTHONOS v6.6 — Verified Uncharted Archaeological Candidates</name>",
        "<description>Candidate uncharted archaeological structures surviving frozen-gate multi-modal forensics and 100% visual Red-Team falsification. Research by Michael Sechrest.</description>",
        '<Style id="ironcladPin"><IconStyle><color>ff6e760f</color><scale>1.1</scale><Icon><href>http://maps.google.com/mapfiles/kml/paddle/ylw-circle.png</href></Icon></IconStyle></Style>',
    ]
    by_theater: Dict[str, List[Dict[str, Any]]] = {}
    for s in survivors:
        by_theater.setdefault(s.get("theater", "OTHER"), []).append(s)

    for th, items in by_theater.items():
        th_lbl = THEATER_META.get(th, {}).get("label", th)
        lines.append(f"<Folder><name>{html.escape(th_lbl)} ({len(items)})</name>")
        for s in items:
            sc = s.get("scores") or {}
            cid = s["candidate_id"]
            lat = float(s["lat"])
            lon = float(s["lon"])
            bf = sc.get("raw_log_bf", 0.0)
            prob = float(sc.get("posterior_prob") or 0.0) * 100.0
            desc = (
                f"<b>{html.escape(cid)}</b> ({html.escape(str(s.get('morphology', '')))})<br/>"
                f"Region: {html.escape(str(s.get('region') or s.get('country') or ''))}<br/>"
                f"Size: {s.get('diameter_or_length_m')} m | Relief: {s.get('relief_amplitude_cm')} cm | Canopy: {s.get('canopy_occluded')}<br/>"
                f"Raw log BF: {bf} | Platt P: {prob:.1f}%<br/>"
                f"Audit: {html.escape(str(s.get('redteam_reason', '')))}<br/>"
                f"Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/"
            )
            lines.append(
                "<Placemark>"
                f"<name>{html.escape(cid)} — {html.escape(str(s.get('morphology', '')))}</name>"
                "<styleUrl>#ironcladPin</styleUrl>"
                f"<description><![CDATA[{desc}]]></description>"
                f"<Point><coordinates>{lon:.6f},{lat:.6f},0</coordinates></Point>"
                "</Placemark>"
            )
        lines.append("</Folder>")
    lines.append("</Document></kml>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def discover_master_plates(survivors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    counts: Dict[str, int] = {}
    canopy_counts: Dict[str, int] = {}
    for s in survivors:
        th = s.get("theater", "")
        counts[th] = counts.get(th, 0) + 1
        if s.get("canopy_occluded"):
            canopy_counts[th] = canopy_counts.get(th, 0) + 1

    plates: List[Dict[str, Any]] = []
    global_p = DOCS_PLATES / "chthonos_global_master_plate.jpg"
    if global_p.exists():
        active_n = len(counts)
        plates.append(
            {
                "theater": "GLOBAL",
                "path": "docs/plates/chthonos_global_master_plate.jpg",
                "title": "CHTHONOS v6.6 Global Discovery Showcase",
                "subtitle": f"{len(survivors)} Ironclad Uncharted Candidates across {active_n} active discovery theaters ({sum(canopy_counts.values())} canopy-occluded)",
            }
        )

    # Known ordered theaters
    seen_files = {"chthonos_global_master_plate.jpg"}
    for th, meta in THEATER_META.items():
        fname = meta.get("master_file")
        if fname and (DOCS_PLATES / fname).exists():
            seen_files.add(fname)
            n = counts.get(th, 0)
            cn = canopy_counts.get(th, 0)
            sub = f"{n} Ironclad Survivor{'s' if n != 1 else ''}"
            if cn > 0:
                sub += f" ({cn} sub-canopy occluded)"
            sub += f" · {meta['sensor']}"
            plates.append(
                {
                    "theater": th,
                    "path": f"docs/plates/{fname}",
                    "title": meta["label"],
                    "subtitle": sub,
                }
            )

    # Catch any additional theater_*_plate.jpg files produced by redteam
    for extra in sorted(DOCS_PLATES.glob("theater_*_plate.jpg")):
        if extra.name not in seen_files:
            seen_files.add(extra.name)
            title = extra.stem.replace("theater_", "").replace("_plate", "").replace("_", " ").title()
            plates.append(
                {
                    "theater": extra.stem.upper(),
                    "path": f"docs/plates/{extra.name}",
                    "title": title,
                    "subtitle": "Regional Theater Master Overview Plate",
                }
            )
    return plates


def build_portal_data() -> Dict[str, Any]:
    DOCS_DATA.mkdir(parents=True, exist_ok=True)

    # Load survivors
    surv_raw = load_json(DATA_PROC / "chthonos_final_survivors.json")
    survivors: List[Dict[str, Any]] = (
        surv_raw["candidates"] if isinstance(surv_raw, dict) and "candidates" in surv_raw else surv_raw
    )
    for s in survivors:
        s["theater"] = canon_theater(s.get("theater", ""))
        if not s.get("plate_path"):
            s["plate_path"] = f"docs/plates/{s['candidate_id']}.jpg"

    # Sort survivors by descending raw_log_bf
    survivors.sort(
        key=lambda x: (
            float((x.get("scores") or {}).get("raw_log_bf") or 0.0),
            float((x.get("scores") or {}).get("posterior_prob") or 0.0),
        ),
        reverse=True,
    )

    # Load full redteam audit log
    audit_raw = load_json(DATA_PROC / "chthonos_redteam_audit.json")
    if isinstance(audit_raw, dict):
        all_audited = (
            audit_raw.get("audit_records")
            or audit_raw.get("candidates")
            or audit_raw.get("audit_log")
            or audit_raw.get("records")
            or []
        )
    else:
        all_audited = audit_raw
    for a in all_audited:
        a["theater"] = canon_theater(a.get("theater", ""))

    # Separate non-survivors for the audit table (kills + holds), while computing exact total audited
    surv_ids = {s["candidate_id"] for s in survivors}
    audit_non_survivors = [
        a for a in all_audited
        if a.get("candidate_id") not in surv_ids and a.get("redteam_status") not in ("IRONCLAD_SURVIVOR", "VISUAL_PRIORITY_TIER2")
    ]
    kills_total = sum(1 for a in audit_non_survivors if str(a.get("redteam_status", "")).startswith("KILLED"))
    holds_total = sum(1 for a in audit_non_survivors if a.get("redteam_status") == "PROVISIONAL_HOLD")
    audited_total = len(survivors) + len(audit_non_survivors)
    kill_rate_pct = round((kills_total / audited_total * 100.0), 1) if audited_total > 0 else 0.0
    canopy_total = sum(1 for s in survivors if s.get("canopy_occluded"))

    # Aggregate sweep stats
    agg_stats, theater_breakdown = aggregate_sweep_stats()

    # Merge survivor/audit counts into theater_breakdown
    all_theaters = set(theater_breakdown.keys()) | {s["theater"] for s in survivors} | {a["theater"] for a in audit_non_survivors}
    for th in sorted(all_theaters):
        tb = theater_breakdown.setdefault(th, {"tiles_screened": 0, "area_km2": 0.0, "raw_detections": 0})
        th_s = [s for s in survivors if s["theater"] == th]
        th_a = [a for a in audit_non_survivors if a["theater"] == th]
        tb["ironclad"] = len(th_s)
        tb["canopy_occluded"] = sum(1 for s in th_s if s.get("canopy_occluded"))
        tb["kills"] = sum(1 for a in th_a if str(a.get("redteam_status", "")).startswith("KILLED"))
        tb["holds"] = sum(1 for a in th_a if a.get("redteam_status") == "PROVISIONAL_HOLD")
        tb["audited"] = len(th_s) + len(th_a)

    active_theaters = len({s["theater"] for s in survivors})
    theaters_count = max(len(all_theaters), active_theaters)

    # Validation summary
    validation = build_validation_payload()

    # Outreach directory
    outreach_dir = load_json(OUTREACH_DIR / "researcher_directory.json") if (OUTREACH_DIR / "researcher_directory.json").exists() else {"theaters": []}
    outreach_contacts_total = sum(len(th.get("contacts") or []) for th in (outreach_dir.get("theaters") or []))

    # Master plates
    master_plates = discover_master_plates(survivors)

    # Compact audit records for portal JSON (keep essential fields so HTML stays fast & crisp)
    compact_audit = [
        {
            "candidate_id": a.get("candidate_id"),
            "theater": a.get("theater"),
            "country": a.get("country"),
            "region": a.get("region"),
            "lat": a.get("lat"),
            "lon": a.get("lon"),
            "morphology": a.get("morphology"),
            "scores": {"raw_log_bf": (a.get("scores") or {}).get("raw_log_bf")},
            "redteam_status": a.get("redteam_status"),
            "redteam_reason": a.get("redteam_reason", ""),
        }
        for a in audit_non_survivors
    ]

    has_v33 = True
    has_v32 = (DATA_PROC / "v32_wave10_stats.json").exists() or (DATA_VAL / "validation_summary_v32.json").exists()
    has_v31 = (DATA_PROC / "v31_scotland_stats.json").exists() or (DATA_PROC / "v31_mena_stats.json").exists()
    has_v30 = (DATA_PROC / "v3_wave8_stats.json").exists() or (DATA_VAL / "validation_summary_v3.json").exists()
    has_v23 = (DATA_PROC / "v23_goldmine_stats.json").exists()
    has_v21 = any(
        (DATA_PROC / fn).exists()
        for fn in ("v21_france_stats.json", "v21_deep_eu_stats.json", "v21_deep_mena_us_stats.json")
    )
    version_str = "6.6"
    codename_str = "Operation East Ruwayshid Audit" if has_v33 else ("Operation Meridian" if has_v32 else ("Operation New Horizons" if has_v31 else ("Operation Full-Spectrum" if has_v30 else ("Operation Deep Field" if (has_v23 or has_v21) else "Operation Stratigraphy"))))

    portal_data: Dict[str, Any] = {
        "version": version_str,
        "codename": codename_str,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "v1_baseline": {
            "total_area_km2": 112.76,
            "total_tiles_analyzed": 175,
            "theaters_count": 6,
            "active_discovery_theaters": 5,
            "raw_detections_total": 3498,
            "audited_candidates_total": 205,
            "redteam_kills_total": 183,
            "provisional_holds_total": 7,
            "redteam_kill_rate_pct": 89.3,
            "ironclad_survivors_total": 15,
            "canopy_occluded_survivors": 10,
            "outreach_contacts_total": 42,
        },
        "v20_baseline": {
            "total_area_km2": 206.51,
            "total_tiles_analyzed": 328,
            "theaters_count": 10,
            "active_discovery_theaters": 9,
            "raw_detections_total": 8435,
            "audited_candidates_total": 314,
            "redteam_kills_total": 282,
            "provisional_holds_total": 11,
            "redteam_kill_rate_pct": 89.8,
            "ironclad_survivors_total": 21,
            "canopy_occluded_survivors": 13,
            "outreach_contacts_total": 58,
        },
        "summary": {
            "total_area_km2": agg_stats["total_area_km2"],
            "total_tiles_analyzed": agg_stats["total_tiles_analyzed"],
            "raw_detections_total": agg_stats["raw_detections_total"],
            "audited_candidates_total": audited_total,
            "theaters_count": theaters_count,
            "active_discovery_theaters": active_theaters,
            "redteam_kills_total": kills_total,
            "provisional_holds_total": holds_total,
            "redteam_kill_rate_pct": kill_rate_pct,
            "ironclad_survivors_total": len(survivors),
            "canopy_occluded_survivors": canopy_total,
            "outreach_contacts_total": outreach_contacts_total,
            "stats_sources": agg_stats["stats_sources"],
        },
        "theater_breakdown": theater_breakdown,
        "validation": validation,
        "master_plates": master_plates,
        "survivors": survivors,
        "audit_log": compact_audit,
        "outreach_theaters": outreach_dir.get("theaters", []),
    }

    # Write all docs/data/* artifacts cleanly
    with open(DOCS_DATA / "chthonos_ironclad_catalog.json", "w", encoding="utf-8") as f:
        json.dump({"version": version_str, "count": len(survivors), "candidates": survivors}, f, indent=2, ensure_ascii=False)
    write_csv(survivors, DOCS_DATA / "chthonos_ironclad_catalog.csv")
    write_geojson(survivors, DOCS_DATA / "chthonos_ironclad_catalog.geojson")
    write_kml(survivors, DOCS_DATA / "chthonos_ironclad_catalog.kml")

    with open(DOCS_DATA / "chthonos_redteam_audit.json", "w", encoding="utf-8") as f:
        json.dump(all_audited, f, indent=2, ensure_ascii=False)
    write_csv(all_audited, DOCS_DATA / "chthonos_redteam_audit.csv")

    with open(DOCS_DATA / "chthonos_validation_summary.json", "w", encoding="utf-8") as f:
        json.dump(validation, f, indent=2, ensure_ascii=False)

    # Write blind validation CSV matching n_total (e.g. chthonos_blind_validation_140.csv)
    val_csv_path = DOCS_DATA / f"chthonos_blind_validation_{validation['n_total']}.csv"
    with open(val_csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "control_id",
                "ground_truth",
                "name",
                "theater",
                "lat",
                "lon",
                "raw_log_bf",
                "posterior_prob",
                "gate_pass",
                "outcome",
            ],
        )
        w.writeheader()
        for c in validation.get("controls") or []:
            w.writerow(
                {
                    "control_id": c.get("control_id"),
                    "ground_truth": c.get("ground_truth"),
                    "name": c.get("name"),
                    "theater": c.get("theater"),
                    "lat": c.get("lat"),
                    "lon": c.get("lon"),
                    "raw_log_bf": c.get("raw_log_bf"),
                    "posterior_prob": c.get("posterior_prob"),
                    "gate_pass": c.get("gate_pass"),
                    "outcome": c.get("outcome"),
                }
            )

    with open(DOCS_DATA / "chthonos_portal_data.json", "w", encoding="utf-8") as f:
        json.dump(portal_data, f, separators=(",", ":"), ensure_ascii=False)

    return portal_data


PORTAL_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="#0c1e30" />
  <title>CHTHONOS v6.6 ("Operation East Ruwayshid Audit") — Multi-Modal Archaeological Forensics | Michael Sechrest</title>
  <meta name="description" content="CHTHONOS v6.6 (Operation East Ruwayshid Audit): Open-source multi-modal bare-earth LiDAR and orbital archaeological discovery portal across 19 global theaters with 140-site 12-theater frozen-gate blind validation and 100% visual Red-Team falsification. Research by Michael Sechrest." />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;1,6..72,400&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
  <style>
    :root {
      --paper: #f7f5ef;
      --surface: #ffffff;
      --surface-alt: #f1eee7;
      --ink: #0c1e30;
      --ink-body: #334155;
      --ink-muted: #64748b;
      --border: #e1ddd3;
      --navy: #0c1e30;
      --teal: #0d6e66;
      --amber: #b4650f;
      --crimson: #991b1b;
      --serif: 'Newsreader', Georgia, 'Times New Roman', serif;
      --sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      --mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
    }
    html { scroll-behavior: smooth; -webkit-tap-highlight-color: transparent; }
    body {
      background: var(--paper);
      color: var(--ink-body);
      font-family: var(--sans);
      -webkit-font-smoothing: antialiased;
      padding-bottom: calc(4.25rem + env(safe-area-inset-bottom));
    }
    @media (min-width: 768px) { body { padding-bottom: 0; } }
    .font-serif-editorial { font-family: var(--serif); }
    .font-mono-data { font-family: var(--mono); font-variant-numeric: tabular-nums; }
    .editorial-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      box-shadow: 0 1px 2px rgba(12, 30, 48, 0.04), 0 6px 20px -12px rgba(12, 30, 48, 0.08);
    }
    .hero-mesh {
      background-color: #ffffff;
      background-image:
        radial-gradient(at 92% 8%, rgba(13, 110, 102, 0.075) 0px, transparent 48%),
        radial-gradient(at 8% 92%, rgba(180, 101, 15, 0.06) 0px, transparent 45%),
        linear-gradient(to right, rgba(12, 30, 48, 0.025) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(12, 30, 48, 0.025) 1px, transparent 1px);
      background-size: 100% 100%, 100% 100%, 36px 36px, 36px 36px;
    }
    .card-lift {
      transition: transform 180ms cubic-bezier(0.22, 1, 0.36, 1), box-shadow 180ms ease, border-color 180ms ease;
    }
    .card-lift:hover {
      transform: translateY(-2px);
      box-shadow: 0 10px 28px -12px rgba(12, 30, 48, 0.14);
      border-color: #cfc9bb;
    }
    .pill-btn { transition: all 150ms ease; min-height: 32px; }
    .pill-btn.active {
      background: var(--navy);
      color: #ffffff;
      border-color: var(--navy);
      box-shadow: 0 2px 6px rgba(12, 30, 48, 0.18);
    }
    .view-tab {
      position: relative;
      transition: all 160ms ease;
      border-bottom: 2.5px solid transparent;
      min-height: 44px;
    }
    .view-tab.active {
      color: var(--ink);
      border-bottom-color: var(--teal);
      background: rgba(255, 255, 255, 0.92);
    }
    .mobile-nav-btn {
      transition: color 150ms ease, background 150ms ease;
      min-height: 52px;
    }
    .mobile-nav-btn.active {
      color: var(--teal);
      background: rgba(13, 110, 102, 0.06);
    }
    .mobile-nav-btn.active .mnav-indicator { opacity: 1; transform: scaleX(1); }
    .mnav-indicator {
      position: absolute;
      top: 0;
      left: 22%;
      right: 22%;
      height: 2.5px;
      border-radius: 0 0 3px 3px;
      background: var(--teal);
      opacity: 0;
      transform: scaleX(0.4);
      transition: opacity 180ms ease, transform 180ms ease;
    }
    .tab-panel:not(.hidden) { animation: panelFadeIn 220ms cubic-bezier(0.22, 1, 0.36, 1); }
    @keyframes panelFadeIn {
      from { opacity: 0; transform: translateY(6px); }
      to { opacity: 1; transform: translateY(0); }
    }
    #chthonosMap {
      height: 360px;
      width: 100%;
      border-radius: 10px;
      z-index: 1;
    }
    @media (min-width: 640px) { #chthonosMap { height: 480px; } }
    @media (min-width: 1024px) { #chthonosMap { height: 560px; } }
    .no-scrollbar::-webkit-scrollbar { display: none; }
    .no-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
    .leaflet-popup-content-wrapper {
      border-radius: 12px;
      font-family: var(--sans);
      box-shadow: 0 14px 32px rgba(12, 30, 48, 0.2);
    }
    .leaflet-popup-content { margin: 12px 14px; min-width: 240px; max-width: 82vw; }
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: #f1eee7; }
    ::-webkit-scrollbar-thumb { background: #c9c3b6; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #a8a090; }
    .drawer-backdrop { background: rgba(12, 30, 48, 0.56); backdrop-filter: blur(3px); }
    .lightbox-backdrop { background: rgba(8, 14, 24, 0.94); backdrop-filter: blur(6px); }
    .plate-img { cursor: zoom-in; transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1); }
    .plate-img:hover { transform: scale(1.018); }
    :focus-visible { outline: 2px solid var(--teal); outline-offset: 2px; }
    #scrollTopBtn {
      opacity: 0;
      pointer-events: none;
      transform: translateY(10px);
      transition: opacity 200ms ease, transform 200ms ease;
    }
    #scrollTopBtn.visible {
      opacity: 1;
      pointer-events: auto;
      transform: translateY(0);
    }
  </style>
  <meta property="og:type" content="website" />
  <meta property="og:title" content="CHTHONOS — Multi-Modal Archaeological Forensics" />
  <meta property="og:description" content="Open-source bare-earth LiDAR, SAR, and orbital archaeological screening portal with blind validation and visual Red-Team audit logs." />
  <meta property="og:url" content="https://mjsechrest2.github.io/chthonos-archaeological-forensics/" />
  <meta property="og:image" content="https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-BB-501.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="CHTHONOS — Multi-Modal Archaeological Forensics" />
  <meta name="twitter:description" content="Open-source bare-earth LiDAR, SAR, and orbital archaeological screening portal with blind validation." />
  <meta name="twitter:image" content="https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-BB-501.jpg" />
</head>
<body class="antialiased selection:bg-teal-100 selection:text-teal-900">

  <!-- Sticky Editorial Masthead -->
  <header class="sticky top-0 z-40 bg-[#f7f5ef]/95 backdrop-blur-md border-b border-[#e1ddd3]">
    <div class="h-1 w-full bg-gradient-to-r from-[#0c1e30] via-[#0d6e66] to-[#c27803]"></div>
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-2.5 sm:py-3 flex items-center justify-between gap-3">
      <div class="flex items-baseline gap-3 min-w-0">
        <a href="#top" class="flex items-center gap-2 text-[#0c1e30] hover:no-underline shrink-0">
          <span class="inline-flex items-center justify-center w-7 h-7 rounded-lg bg-[#0c1e30] text-amber-300 font-serif-editorial font-bold text-sm shadow-sm">C</span>
          <span class="font-serif-editorial font-bold text-xl sm:text-2xl tracking-tight">CHTHONOS</span>
          <span class="text-[11px] font-mono-data font-semibold px-2 py-0.5 rounded-full bg-teal-50 text-teal-800 border border-teal-200">v6.6</span>
        </a>
        <span class="hidden lg:inline text-xs text-slate-500 font-medium truncate">Operation East Ruwayshid Audit · Multi-Modal Archaeological Forensics · Michael Sechrest</span>
      </div>
      <div class="flex items-center gap-2 shrink-0">
        <a href="./data/CHTHONOS_v6_6_Discovery_Dossier.pdf" download class="inline-flex items-center gap-1.5 px-3 py-2 sm:py-1.5 rounded-lg bg-[#0d6e66] hover:bg-[#095750] text-white font-semibold text-xs shadow-sm transition">
          <span class="hidden sm:inline">Download PDF Report</span>
          <span class="sm:hidden">PDF</span>
          <span class="font-mono-data">↓</span>
        </a>
        <a href="https://github.com/mjsechrest2/chthonos-archaeological-forensics" target="_blank" rel="noopener" class="inline-flex items-center gap-1 px-2.5 sm:px-3 py-2 sm:py-1.5 rounded-lg border border-slate-300 bg-white text-slate-900 hover:bg-slate-50 font-semibold text-xs transition">
          <span class="hidden sm:inline">GitHub Repo</span>
          <span class="sm:hidden">GitHub</span>
          <span>↗</span>
        </a>
      </div>
    </div>

    <!-- Top-Level 4-View Desktop Navigation Tabs -->
    <div class="hidden md:block border-t border-[#e7e3da] bg-[#f1eee7]/75">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 flex items-stretch gap-1 overflow-x-auto no-scrollbar" role="tablist" aria-label="CHTHONOS Portal Views">
        <button type="button" role="tab" data-tab="simple" aria-selected="true" class="view-tab active whitespace-nowrap px-4 py-2.5 text-sm font-semibold text-slate-600 hover:text-[#0c1e30]">
          1. Simple Guide &amp; Progress
        </button>
        <button type="button" role="tab" data-tab="explore" aria-selected="false" class="view-tab whitespace-nowrap px-4 py-2.5 text-sm font-semibold text-slate-600 hover:text-[#0c1e30]">
          2. Interactive Map &amp; Catalog
        </button>
        <button type="button" role="tab" data-tab="evidence" aria-selected="false" class="view-tab whitespace-nowrap px-4 py-2.5 text-sm font-semibold text-slate-600 hover:text-[#0c1e30]">
          3. Evidence Plates &amp; Red-Team Audit
        </button>
        <button type="button" role="tab" data-tab="science" aria-selected="false" class="view-tab whitespace-nowrap px-4 py-2.5 text-sm font-semibold text-slate-600 hover:text-[#0c1e30]">
          4. Scientific Validation &amp; Outreach
        </button>
      </div>
    </div>
  </header>

  <main id="top" class="max-w-7xl mx-auto px-4 sm:px-6 py-5 sm:py-7 space-y-6 sm:space-y-8">

    <!-- Persistent Executive Hero & Live KPI Strip -->
    <section class="editorial-card hero-mesh p-5 sm:p-8">
      <div class="flex flex-wrap items-center justify-between gap-2.5 mb-4">
        <div class="flex flex-wrap items-center gap-1.5 sm:gap-2">
          <span class="text-[10px] sm:text-[11px] font-bold uppercase tracking-widest px-2.5 py-1 rounded-md bg-[#0c1e30] text-white">Open Forensic Discovery Trilogy</span>
          <a href="https://mjsechrest2.github.io/pelagos-shipwreck-forensics/" target="_blank" rel="noopener" class="text-[10px] sm:text-[11px] font-semibold px-2.5 py-1 rounded-md bg-white/90 text-slate-700 border border-slate-200 hover:bg-slate-100 transition">PELAGOS (Sea) ↗</a>
          <a href="https://mjsechrest2.github.io/ouranos-celestial-forensics/" target="_blank" rel="noopener" class="text-[10px] sm:text-[11px] font-semibold px-2.5 py-1 rounded-md bg-white/90 text-slate-700 border border-slate-200 hover:bg-slate-100 transition">OURANOS (Sky) ↗</a>
          <span class="text-[10px] sm:text-[11px] font-bold px-2.5 py-1 rounded-md bg-amber-50 text-amber-900 border border-amber-300">CHTHONOS v6.6 (Earth)</span>
        </div>
        <span class="text-[11px] sm:text-xs font-medium text-amber-900 bg-amber-50/90 border border-amber-200 px-3 py-1 rounded-full">
          Status: Uncharted Candidates Pending Field &amp; HER Verification
        </span>
      </div>

      <h1 class="font-serif-editorial text-2xl sm:text-4xl lg:text-[2.7rem] font-bold text-[#0c1e30] leading-[1.12] tracking-tight max-w-4xl">
        Operation East Ruwayshid Audit: Finding Hidden Ancient Earthworks Beneath Forests &amp; Deserts
      </h1>
      <p class="mt-3 text-sm sm:text-base text-slate-700 leading-relaxed max-w-4xl">
        <strong>CHTHONOS v6.6</strong> combines open national bare-earth LiDAR (0.5m–1.0m across European, North American &amp; NZ LiDAR regimes including Scotland SRSP 1m, France IGN LiDAR HD 0.5m, Poland GUGiK 1m, Spain CNIG float32 MDT, Norway, Austria, Canada &amp; NZ), multi-season Sentinel-2 cropmarks, Sentinel-1 radar, and 0.1m–0.6m orbital imagery across <strong>19 global theaters</strong> — calibrated and out-of-sample blind-validated on <strong>140 real-coordinate controls across 12 theaters</strong> (including 70 zero-tuning OOS controls) with <strong>100% manual visual Red-Team falsification</strong>.
      </p>

      <!-- Live 6-Card KPI Strip -->
      <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2.5 sm:gap-3 mt-5 sm:mt-6">
        <div class="p-3.5 sm:p-4 rounded-xl bg-white/95 border border-[#e1ddd3] border-t-2 border-t-[#0c1e30] shadow-sm">
          <div class="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-slate-500">Area Screened</div>
          <div id="kpiArea" class="mt-1 text-xl sm:text-2xl font-extrabold text-[#0c1e30] font-mono-data">—</div>
          <div id="kpiAreaSub" class="text-[11px] text-slate-500 mt-0.5">19 global theaters</div>
        </div>
        <div class="p-3.5 sm:p-4 rounded-xl bg-white/95 border border-[#e1ddd3] border-t-2 border-t-slate-500 shadow-sm">
          <div class="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-slate-500">Tiles Analyzed</div>
          <div id="kpiTiles" class="mt-1 text-xl sm:text-2xl font-extrabold text-[#0c1e30] font-mono-data">—</div>
          <div id="kpiTilesSub" class="text-[11px] text-slate-500 mt-0.5">Raw detections</div>
        </div>
        <div class="p-3.5 sm:p-4 rounded-xl bg-teal-50/80 border border-teal-200 border-t-2 border-t-teal-700 shadow-sm">
          <div class="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-teal-800">Blind Recall</div>
          <div id="kpiRecall" class="mt-1 text-xl sm:text-2xl font-extrabold text-teal-900 font-mono-data">—</div>
          <div id="kpiRecallSub" class="text-[11px] text-teal-700 mt-0.5">140-site 12-theater lab</div>
        </div>
        <div class="p-3.5 sm:p-4 rounded-xl bg-teal-50/80 border border-teal-200 border-t-2 border-t-teal-700 shadow-sm">
          <div class="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-teal-800">Null Floor FPR</div>
          <div id="kpiFpr" class="mt-1 text-xl sm:text-2xl font-extrabold text-teal-900 font-mono-data">—</div>
          <div id="kpiAucSub" class="text-[11px] text-teal-700 mt-0.5">ROC-AUC —</div>
        </div>
        <div class="p-3.5 sm:p-4 rounded-xl bg-red-50/80 border border-red-200 border-t-2 border-t-red-700 shadow-sm">
          <div class="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-red-800">Red-Team Kills</div>
          <div id="kpiKills" class="mt-1 text-xl sm:text-2xl font-extrabold text-red-900 font-mono-data">—</div>
          <div id="kpiKillsSub" class="text-[11px] text-red-700 mt-0.5">False alarms rejected</div>
        </div>
        <div class="p-3.5 sm:p-4 rounded-xl bg-[#0c1e30] text-white border border-[#0c1e30] border-t-2 border-t-amber-400 shadow-md">
          <div class="text-[10px] sm:text-[11px] font-bold uppercase tracking-wider text-amber-300">Verified Survivors</div>
          <div id="kpiSurvivors" class="mt-1 text-xl sm:text-2xl font-extrabold text-white font-mono-data">—</div>
          <div id="kpiSurvivorsSub" class="text-[11px] text-slate-300 mt-0.5">Uncharted candidates</div>
        </div>
      </div>
    </section>

    <!-- =================================================================== -->
    <!-- TAB 1: SIMPLE GUIDE & PROGRESS (PLAIN-ENGLISH STORYTELLING)         -->
    <!-- =================================================================== -->
    <div id="tab-simple" class="tab-panel space-y-8">

      <!-- What is CHTHONOS? (3 Visual Plain-English Cards) -->
      <section class="space-y-4">
        <div>
          <div class="text-xs font-bold uppercase tracking-widest text-teal-700">Plain-English Guide · Zero Jargon</div>
          <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0f2236]">What is CHTHONOS — and How Does It Work?</h2>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div class="editorial-card p-6 border-t-4 border-t-[#102a43] space-y-2.5">
            <div class="inline-flex items-center justify-center w-9 h-9 rounded-lg bg-[#102a43] text-white font-bold text-sm">1</div>
            <h3 class="font-serif-editorial text-xl font-bold text-[#0f2236]">Laser Vision Through Forests</h3>
            <p class="text-sm text-slate-600 leading-relaxed">
              National mapping planes fire millions of harmless laser pulses (LiDAR) down through tree leaves to measure the bare ground underneath. CHTHONOS strips away the trees digitally to reveal 2,000–4,000-year-old burial mounds, ditches, and fort ramparts completely invisible on Google Maps.
            </p>
          </div>

          <div class="editorial-card p-6 border-t-4 border-t-teal-700 space-y-2.5">
            <div class="inline-flex items-center justify-center w-9 h-9 rounded-lg bg-teal-700 text-white font-bold text-sm">2</div>
            <h3 class="font-serif-editorial text-xl font-bold text-[#0f2236]">Double-Checked From Space</h3>
            <p class="text-sm text-slate-600 leading-relaxed">
              Every candidate shape is cross-checked against multi-year European Space Agency satellites (cropmarks and radar) and five public heritage databases (Historic England, US National Register, Wikidata, Pleiades, OpenStreetMap) to verify it isn't already known or a modern structure.
            </p>
          </div>

          <div class="editorial-card p-6 border-t-4 border-t-red-800 space-y-2.5">
            <div class="inline-flex items-center justify-center w-9 h-9 rounded-lg bg-red-800 text-white font-bold text-sm">3</div>
            <h3 class="font-serif-editorial text-xl font-bold text-[#0f2236]">Every Sighting Checked By Eye &amp; Eliminated If Fake</h3>
            <p class="text-sm text-slate-600 leading-relaxed">
              Automated software gets fooled by road forks, quarries, barns, sand dunes, and ponds. So we visually inspect <strong>100% of shortlisted plates by eye</strong> — ruthlessly rejecting ~90% as false alarms and keeping only unmistakable ancient-type earthworks &amp; stone structures for archaeologists to verify.
            </p>
          </div>
        </div>
      </section>

      <!-- Campaign Progress So Far Tracker (v1.0 -> v2.0 -> v3.0) -->
      <section class="editorial-card p-6 space-y-5">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div class="text-xs font-bold uppercase tracking-widest text-teal-700">Campaign Progress Tracker</div>
            <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0c1e30]">Progress So Far: v1.0 Baseline → v2.0 Stratigraphy → v6.6 Operation East Ruwayshid Audit</h2>
          </div>
          <span class="text-xs font-mono-data px-2.5 py-1 rounded-full bg-teal-50 text-teal-800 border border-teal-200 font-semibold">19 Global Theaters · 140-Site 12-Theater OOS Lab · 258/258 Cross-Match</span>
        </div>

        <!-- 4 Growth Milestone Cards -->
        <div id="progressMilestoneCards" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4"></div>

        <!-- Per-Theater Progress Table -->
        <div class="overflow-x-auto pt-2">
          <table class="w-full text-left text-xs border-collapse">
            <thead class="bg-slate-50 border-y border-slate-200 text-slate-600">
              <tr>
                <th class="py-2.5 px-3 font-semibold">Theater / Region</th>
                <th class="py-2.5 px-3 font-semibold">Primary Open Sensor</th>
                <th class="py-2.5 px-3 font-semibold text-right">Tiles Screened</th>
                <th class="py-2.5 px-3 font-semibold text-right">Area (km²)</th>
                <th class="py-2.5 px-3 font-semibold text-right">Visually Audited</th>
                <th class="py-2.5 px-3 font-semibold text-right">False Alarms Killed</th>
                <th class="py-2.5 px-3 font-semibold text-right">Ironclad Candidates</th>
              </tr>
            </thead>
            <tbody id="progressTheaterTbody" class="divide-y divide-slate-100"></tbody>
          </table>
        </div>
      </section>

      <!-- Look What We Found: Visual Highlight Gallery -->
      <section class="space-y-4">
        <div class="flex flex-wrap items-end justify-between gap-2">
          <div>
            <div class="text-xs font-bold uppercase tracking-widest text-amber-700">Visual Highlight Gallery</div>
            <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0f2236]">Look What We Found Beneath the Trees &amp; Desert Sand</h2>
          </div>
          <span class="text-xs text-slate-500">Top flagship candidate from every active discovery theater · Click any image to zoom</span>
        </div>

        <!-- Global Showcase Hero Plate -->
        <div class="editorial-card overflow-hidden">
          <div class="bg-slate-950">
            <img src="./plates/chthonos_global_master_plate.jpg" alt="CHTHONOS v6.6 Global Discovery Showcase Plate" class="w-full max-h-[440px] object-contain mx-auto plate-img" onclick="window.__openLightboxBySrc('./plates/chthonos_global_master_plate.jpg')" />
          </div>
          <div class="p-4 flex flex-wrap items-center justify-between gap-3 bg-[#f8f7f3] border-t border-[#e2dfd7]">
            <div>
              <div class="text-sm font-bold text-[#0f2236]">CHTHONOS v6.6 Global Showcase Montage</div>
              <div id="globalShowcaseCaption" class="text-xs text-slate-600">Flagship bare-earth LiDAR and desert stone-structure candidates spanning continents.</div>
            </div>
            <button type="button" onclick="window.__openLightboxBySrc('./plates/chthonos_global_master_plate.jpg')" class="px-3 py-1.5 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-slate-800 hover:bg-slate-100">Inspect Full-Res ↗</button>
          </div>
        </div>

        <!-- Flagship Cards Grid -->
        <div id="simpleFlagshipGrid" class="grid grid-cols-1 md:grid-cols-2 gap-5"></div>
      </section>

      <!-- Bottom Action CTA Banner -->
      <section class="editorial-card p-6 sm:p-7 bg-gradient-to-r from-[#102a43] via-[#153656] to-[#0f766e] text-white flex flex-wrap items-center justify-between gap-5">
        <div class="max-w-2xl space-y-1.5">
          <div class="text-xs font-bold uppercase tracking-widest text-amber-300">Take It With You · Or Dive Into the Raw Data</div>
          <h3 class="font-serif-editorial text-2xl font-bold">Download the Illustrated Executive PDF or Explore the Live Map</h3>
          <p class="text-xs sm:text-sm text-slate-200 leading-relaxed">
            Share the illustrated museum-grade PDF dossier with colleagues, friends, or heritage officers — or switch to the full interactive GIS map, searchable catalog, and 140-site 12-theater blind validation lab.
          </p>
        </div>
        <div class="flex flex-wrap gap-3">
          <a href="./data/CHTHONOS_v6_6_Discovery_Dossier.pdf" download class="px-4 py-2.5 rounded-lg bg-amber-400 hover:bg-amber-300 text-[#0f2236] font-bold text-xs sm:text-sm shadow transition">
            Download Illustrated PDF Report ↓
          </a>
          <button type="button" onclick="window.__switchTab('explore')" class="px-4 py-2.5 rounded-lg bg-white/15 hover:bg-white/25 border border-white/30 text-white font-semibold text-xs sm:text-sm transition">
            Switch to Full Technical Forensics Portal →
          </button>
        </div>
      </section>
    </div>

    <!-- =================================================================== -->
    <!-- TAB 2: INTERACTIVE MAP & CATALOG                                    -->
    <!-- =================================================================== -->
    <div id="tab-explore" class="tab-panel hidden space-y-8">

      <!-- Interactive Global Multi-Theater Leaflet Map -->
      <section id="map-section" class="space-y-4">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div class="text-xs font-bold uppercase tracking-widest text-teal-700">Spatial Explorer · 19 Global Theaters</div>
            <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0f2236]">Interactive Global Multi-Theater Discovery Map</h2>
          </div>
          <div class="flex flex-wrap items-center gap-2 text-xs">
            <span class="font-semibold text-slate-500">Basemap:</span>
            <select id="basemapSelect" class="px-2.5 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-teal-700">
              <option value="esri_sat">Esri World Imagery (0.3–0.6m Satellite)</option>
              <option value="opentopo">OpenTopoMap (Topographic Relief)</option>
              <option value="carto_light">CartoDB Positron (Clean Scientific)</option>
              <option value="esri_hillshade">Esri World Hillshade</option>
            </select>
          </div>
        </div>

        <div class="editorial-card p-4 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div id="mapTheaterButtons" class="flex flex-wrap gap-1.5"></div>
            <label class="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 cursor-pointer select-none">
              <input id="showKilledOnMap" type="checkbox" class="rounded border-slate-300 text-red-700 focus:ring-red-600" />
              Show Red-Team Killed Traps (×)
            </label>
          </div>
          <div id="chthonosMap" class="border border-slate-200"></div>
          <div id="mapLegend" class="flex flex-wrap items-center gap-x-4 gap-y-1.5 pt-1 text-xs text-slate-600"></div>
        </div>
      </section>

      <!-- Searchable, Filterable Ironclad Candidate Catalog -->
      <section id="catalog" class="space-y-4">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div class="text-xs font-bold uppercase tracking-widest text-teal-700">Verified Survivors · Open GIS Exports</div>
            <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0f2236]">Ironclad Uncharted Candidate Catalog</h2>
          </div>
          <div class="flex flex-wrap gap-2">
            <button id="btnExportCsv" type="button" class="px-3 py-1.5 rounded-lg bg-[#102a43] hover:bg-[#1e3a5f] text-white text-xs font-semibold transition">Export Filtered CSV</button>
            <button id="btnExportGeoJson" type="button" class="px-3 py-1.5 rounded-lg bg-teal-700 hover:bg-teal-800 text-white text-xs font-semibold transition">Export Filtered GeoJSON</button>
            <button id="btnExportKml" type="button" class="px-3 py-1.5 rounded-lg bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 text-xs font-semibold transition">Export KML (Google Earth)</button>
          </div>
        </div>

        <div class="editorial-card p-5 space-y-4">
          <div class="flex flex-wrap items-center gap-2" id="catalogTheaterPills"></div>

          <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <input id="catalogSearch" type="text" placeholder="Search ID, region, morphology, notes..." class="lg:col-span-2 px-3 py-2 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-teal-700" />
            <select id="catalogMorphFilter" class="px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-teal-700">
              <option value="ALL">All Morphologies</option>
            </select>
            <select id="catalogSort" class="px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-teal-700">
              <option value="prob_desc">Sort: Posterior P / Raw log BF (High → Low)</option>
              <option value="relief_desc">Sort: Relief Amplitude (cm)</option>
              <option value="size_desc">Sort: Size / Diameter (m)</option>
              <option value="id_asc">Sort: Candidate ID (A → Z)</option>
            </select>
            <label class="inline-flex items-center justify-center gap-2 px-3 py-2 text-xs font-medium text-slate-700 bg-slate-50 border border-slate-200 rounded-lg cursor-pointer select-none">
              <input id="catalogCanopyOnly" type="checkbox" class="rounded border-slate-300 text-teal-700 focus:ring-teal-700" />
              Canopy-Occluded Only
            </label>
          </div>

          <div class="flex items-center justify-between text-xs text-slate-500">
            <span id="catalogCountLabel">Showing 0 candidates</span>
            <span>Click any row to open the full Forensic Dossier &amp; 6-panel Evidence Plate</span>
          </div>

          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs border-collapse">
              <thead class="bg-slate-50 border-y border-slate-200 text-slate-600">
                <tr>
                  <th class="py-2.5 px-3 font-semibold">Candidate ID</th>
                  <th class="py-2.5 px-3 font-semibold">Theater &amp; Region</th>
                  <th class="py-2.5 px-3 font-semibold">Morphology</th>
                  <th class="py-2.5 px-3 font-semibold">Coords (WGS84)</th>
                  <th class="py-2.5 px-3 font-semibold text-right">Size (m)</th>
                  <th class="py-2.5 px-3 font-semibold text-right">Relief</th>
                  <th class="py-2.5 px-3 font-semibold text-right">Raw log BF</th>
                  <th class="py-2.5 px-3 font-semibold text-right">Post. P</th>
                  <th class="py-2.5 px-3 font-semibold">Nearest Registry</th>
                  <th class="py-2.5 px-3 font-semibold text-right">Inspect</th>
                </tr>
              </thead>
              <tbody id="catalogTbody" class="divide-y divide-slate-100"></tbody>
            </table>
          </div>
        </div>
      </section>
    </div>

    <!-- =================================================================== -->
    <!-- TAB 3: EVIDENCE PLATES & RED-TEAM AUDIT                             -->
    <!-- =================================================================== -->
    <div id="tab-evidence" class="tab-panel hidden space-y-8">

      <!-- Forensic Evidence Plate Gallery -->
      <section id="plates" class="space-y-4">
        <div class="flex flex-wrap items-end justify-between gap-2">
          <div>
            <div class="text-xs font-bold uppercase tracking-widest text-teal-700">Visual Proof · High-Resolution Plates</div>
            <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0f2236]">Forensic Evidence Plate Gallery</h2>
          </div>
          <span class="text-xs text-slate-500">Click any plate for full-resolution Lightbox inspection (use ← / → keys)</span>
        </div>

        <div id="masterPlatesBlock" class="space-y-3 hidden">
          <h3 class="text-sm font-bold uppercase tracking-wider text-slate-600">Global &amp; Per-Theater Master Overview Plates</h3>
          <div id="masterPlatesGrid" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"></div>
        </div>

        <div class="editorial-card p-5 space-y-4">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <h3 class="text-sm font-bold text-[#0f2236]">Per-Candidate 6-Panel Forensic Plates (LiDAR VAT · SLRM · SVF · Cross-Section · Optical · S2/S1)</h3>
            <select id="plateTheaterFilter" class="px-3 py-1.5 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-teal-700">
              <option value="ALL">All Theaters</option>
            </select>
          </div>
          <div id="candidatePlatesGrid" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"></div>
        </div>
      </section>

      <!-- Transparent Red-Team Falsification Audit Log -->
      <section id="redteam" class="space-y-4">
        <div class="flex flex-wrap items-end justify-between gap-2">
          <div>
            <div class="text-xs font-bold uppercase tracking-widest text-red-800">Adversarial Falsification · 100% Manual Plate Review</div>
            <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0f2236]">Transparent Red-Team Audit Log &amp; Scientific Caveats</h2>
          </div>
          <span id="redteamStatsBadge" class="text-xs font-mono-data px-2.5 py-1 rounded bg-red-50 text-red-900 border border-red-200">—</span>
        </div>

        <div class="p-5 rounded-xl bg-amber-50/80 border border-amber-300 text-amber-950 space-y-2">
          <h3 class="text-sm font-bold flex items-center gap-2">
            <span>⚠ Mandatory Scientific Caveats &amp; Responsible Heritage Disclosure</span>
          </h3>
          <ul class="text-xs leading-relaxed list-disc pl-5 space-y-1">
            <li><strong>Candidate Status Only:</strong> Every Ironclad Survivor in this portal is a <em>Candidate Uncharted Archaeological Structure</em> derived from open remote-sensing physics — <strong>not</strong> a confirmed excavation discovery.</li>
            <li><strong>Non-Public Archive Limitation:</strong> Automated registry exclusion queries open national/global APIs (Historic England NHLE, NPS NRHP, Wikidata, Pleiades, OSM). It cannot inspect restricted county Historic Environment Records (HERs), Netherlands Archis, Flanders CAI, Welsh Coflein/Heneb HER, German LVR/LWL records, Estonian National Register, French SRA / Patriarche / INRAP archives, Swiss cantonal archives, or US SHPO site files.</li>
            <li><strong>Ground-Truthing Required:</strong> Authoritative archaeological confirmation requires local archival lookup, non-invasive geophysical survey (magnetometry/GPR), or licensed pedestrian inspection by regional heritage professionals.</li>
            <li><strong>Site Protection &amp; Redaction Policy:</strong> Any official heritage authority may request immediate coordinate coarsening or removal for loot-sensitive sites via GitHub Issues.</li>
          </ul>
        </div>

        <div class="editorial-card p-5 space-y-4">
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input id="rtSearch" type="text" placeholder="Search killed ID, region, or rejection reason..." class="sm:col-span-2 px-3 py-2 text-xs rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-red-700" />
            <select id="rtStatusFilter" class="px-3 py-2 text-xs rounded-lg border border-slate-300 bg-white focus:outline-none focus:ring-2 focus:ring-red-700">
              <option value="ALL">All Audit Dispositions</option>
              <option value="KILLED_MODERN">KILLED_MODERN (Modern Infrastructure)</option>
              <option value="KILLED_NATURAL">KILLED_NATURAL (Geology / Hydrology)</option>
              <option value="KILLED_LOW_SNR">KILLED_LOW_SNR (Placeholders / Low SNR)</option>
              <option value="KILLED_KNOWN">KILLED_KNOWN (Known Recorded Site)</option>
              <option value="PROVISIONAL_HOLD">PROVISIONAL_HOLD (Ambiguous / Hold)</option>
            </select>
          </div>

          <div class="overflow-x-auto max-h-[480px]">
            <table class="w-full text-left text-xs border-collapse">
              <thead class="bg-slate-50 border-y border-slate-200 text-slate-600 sticky top-0">
                <tr>
                  <th class="py-2.5 px-3 font-semibold">Candidate ID</th>
                  <th class="py-2.5 px-3 font-semibold">Theater &amp; Region</th>
                  <th class="py-2.5 px-3 font-semibold">Coords</th>
                  <th class="py-2.5 px-3 font-semibold">Morphology</th>
                  <th class="py-2.5 px-3 font-semibold text-right">Raw log BF</th>
                  <th class="py-2.5 px-3 font-semibold">Disposition</th>
                  <th class="py-2.5 px-3 font-semibold">Red-Team Rejection Reason</th>
                </tr>
              </thead>
              <tbody id="rtTbody" class="divide-y divide-slate-100"></tbody>
            </table>
          </div>
        </div>
      </section>
    </div>

    <!-- =================================================================== -->
    <!-- TAB 4: SCIENTIFIC VALIDATION & OUTREACH                             -->
    <!-- =================================================================== -->
    <div id="tab-science" class="tab-panel hidden space-y-8">

      <!-- Multi-Physics Architecture & Interactive Log-BF Explorer -->
      <section id="methodology" class="space-y-4">
        <div class="flex flex-wrap items-end justify-between gap-2">
          <div>
            <div class="text-xs font-bold uppercase tracking-widest text-teal-700">Architecture · 4 Independent Evidence Families</div>
            <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0f2236]">Technique &amp; Multi-Physics Bayesian Fusion</h2>
          </div>
          <span class="text-xs font-mono-data text-slate-500">Sub-Additive Covariance-Discounted Log Bayes Factor</span>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div class="editorial-card p-5 border-t-4 border-t-[#102a43]">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold uppercase tracking-wider text-[#102a43]">Family A</span>
              <span class="text-[11px] font-mono-data px-2 py-0.5 rounded bg-slate-100 text-slate-700">0.5m–1.0m DTM</span>
            </div>
            <h3 class="font-bold text-slate-900 text-base mb-1.5">Bare-Earth LiDAR Micro-Topography</h3>
            <p class="text-xs text-slate-600 leading-relaxed">
              Multi-scale SLRM, Sky-View Factor (SVF), Positive/Negative Openness, and Kokalj-Somrak VAT blends expose 10–60 cm eroded earthworks beneath forest canopy. Scored via annular/rectilinear matched filters and bank-ditch dipoles.
            </p>
          </div>
          <div class="editorial-card p-5 border-t-4 border-t-teal-700">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold uppercase tracking-wider text-teal-800">Family B</span>
              <span class="text-[11px] font-mono-data px-2 py-0.5 rounded bg-teal-50 text-teal-800">Sentinel-2 L2A</span>
            </div>
            <h3 class="font-bold text-slate-900 text-base mb-1.5">Multi-Temporal Cropmark &amp; Soilmark</h3>
            <p class="text-xs text-slate-600 leading-relaxed">
              Contrasts dry-summer vs. wet-season multispectral imagery via &Delta;NDVI, &Delta;NDRE, MSAVI2, and SWIR persistence, while vetoing modern irrigated center-pivots.
            </p>
          </div>
          <div class="editorial-card p-5 border-t-4 border-t-amber-700">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold uppercase tracking-wider text-amber-800">Family C</span>
              <span class="text-[11px] font-mono-data px-2 py-0.5 rounded bg-amber-50 text-amber-900">S1 SAR + 0.3m Opt</span>
            </div>
            <h3 class="font-bold text-slate-900 text-base mb-1.5">C-Band SAR &amp; High-Res Optical</h3>
            <p class="text-xs text-slate-600 leading-relaxed">
              Sentinel-1 RTC VV/VH backscatter roughness fusion paired with 0.1m–0.6m orbital optical structural segmentation for arid-zone basalt wheels, desert kites, mustatils, and canopy verification.
            </p>
          </div>
          <div class="editorial-card p-5 border-t-4 border-t-red-800">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold uppercase tracking-wider text-red-800">Family D</span>
              <span class="text-[11px] font-mono-data px-2 py-0.5 rounded bg-red-50 text-red-800">5 Registries + RT</span>
            </div>
            <h3 class="font-bold text-slate-900 text-base mb-1.5">Context &amp; Mundane-Null Red-Team</h3>
            <p class="text-xs text-slate-600 leading-relaxed">
              Automated exclusion against NHLE, NRHP, Wikidata, Pleiades, and OSM, competing every candidate against 5 explicit mundane nulls plus 100% visual plate auditing.
            </p>
          </div>
        </div>

        <!-- Interactive Bayesian Log-BF Odds Converter -->
        <div class="editorial-card p-5 bg-[#f8f7f3]">
          <div class="flex flex-wrap items-center justify-between gap-4">
            <div class="max-w-xl">
              <h3 class="text-sm font-bold text-[#0f2236]">Interactive Calibrated Log-BF &amp; Posterior Odds Explorer</h3>
              <p class="text-xs text-slate-600 mt-1">
                Slide to inspect how raw Bayesian evidence maps through the frozen Platt logistic calibration fitted strictly on the 70-site blind control benchmark.
              </p>
            </div>
            <div class="flex flex-wrap items-center gap-4">
              <div>
                <label for="bfSlider" class="block text-[11px] font-bold uppercase tracking-wider text-slate-500">Raw Evidence log BF: <span id="bfSliderVal" class="font-mono-data text-[#0f2236]">12.1</span></label>
                <input id="bfSlider" type="range" min="-10" max="22" step="0.2" value="12.1" class="w-48 accent-teal-700 mt-1" />
              </div>
              <div class="px-3.5 py-2 rounded-lg bg-white border border-[#e1ddd3] text-center min-w-[120px]">
                <div class="text-[10px] font-bold uppercase text-slate-400">Calibrated log-odds</div>
                <div id="bfLinearVal" class="font-mono-data text-sm font-bold text-[#0c1e30]">+1.18</div>
              </div>
              <div class="px-3.5 py-2 rounded-lg bg-white border border-[#e1ddd3] text-center min-w-[120px]">
                <div class="text-[10px] font-bold uppercase text-slate-400">Platt P(Arch)</div>
                <div id="bfProbVal" class="font-mono-data text-sm font-bold text-teal-800">76.5%</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Frozen-Gate Blind Validation Panel -->
      <section id="validation" class="space-y-4">
        <div class="flex flex-wrap items-end justify-between gap-2">
          <div>
            <div class="text-xs font-bold uppercase tracking-widest text-teal-700">Empirical Calibration &amp; Zero-Tuning Out-of-Sample Proof</div>
            <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-[#0f2236]">140-Site 12-Theater Frozen-Gate Blind Validation Benchmark</h2>
          </div>
          <div id="valSummaryBadges" class="flex flex-wrap gap-2 text-xs font-mono-data"></div>
        </div>

        <div id="valSplitBanner" class="grid grid-cols-1 md:grid-cols-3 gap-4"></div>

        <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div class="editorial-card p-5">
            <div class="flex items-center justify-between mb-3">
              <h3 class="text-sm font-bold text-[#0f2236]">ROC Curve &amp; Operating Threshold (140 Blind Controls)</h3>
              <span id="rocBadge" class="text-xs font-mono-data px-2 py-0.5 rounded bg-teal-50 text-teal-800 border border-teal-200">AUC: —</span>
            </div>
            <div class="h-72 relative"><canvas id="rocChart"></canvas></div>
            <p class="text-xs text-slate-500 mt-3 leading-relaxed">
              Combines the original <strong>70-site calibration suite</strong> (5 theaters: UK, NL, CH, US, MENA) with <strong>70 zero-tuning out-of-sample (OOS) controls</strong> across 7 European LiDAR expansion theaters (50 EU controls in DE-NRW, BE, Wales, EE, FR + 20 SC/BB controls in Scotland SRSP 1m &amp; Germany Brandenburg DGM1, achieving <strong>SC+BB OOS ROC-AUC 0.9700 with 0.0% FPR</strong>) evaluated under the exact unchanged locked gate (<code class="font-mono-data">log BF ≥ 12.0855</code>, <code class="font-mono-data">P ≥ 76.5%</code>). <strong>Honest limitations:</strong> untagged natural landforms still leak at <strong>12.0% (3/25</strong> karst/chalk traps), and 1 unmapped quarry spoil mound leaked in Estonia (<strong>2.1% [1/48]</strong> modern-trap FPR), demonstrating why 100% visual Red-Team audit remains mandatory. South America (honest null theater) is the sole remaining theater without a dedicated blind-control suite.
            </p>
          </div>

          <div class="editorial-card p-5">
            <div class="flex items-center justify-between mb-3">
              <h3 class="text-sm font-bold text-[#0f2236]">Score Separation: Positive Controls vs. Negative Traps</h3>
              <span id="brierBadge" class="text-xs font-mono-data px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">Brier: —</span>
            </div>
            <div class="h-72 relative"><canvas id="separationChart"></canvas></div>
            <div id="confusionStrip" class="grid grid-cols-4 gap-2 mt-3 text-center"></div>
          </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div class="editorial-card p-5">
            <div class="flex items-center justify-between mb-3">
              <h3 class="text-sm font-bold text-[#0f2236]">Per-Theater Blind ROC-AUC &amp; Null Floor</h3>
              <span id="modernFprBadge" class="text-xs font-mono-data px-2 py-0.5 rounded bg-teal-50 text-teal-800 border border-teal-200">Modern Trap FPR: —</span>
            </div>
            <div id="theaterValGrid" class="space-y-2 text-xs"></div>
          </div>
          <div class="editorial-card p-5">
            <div class="flex items-center justify-between mb-3">
              <h3 class="text-sm font-bold text-[#0f2236]">Empirical Negative-Trap Kill Rate by Category</h3>
              <span class="text-xs text-slate-500">Frozen Ironclad Gate</span>
            </div>
            <div id="trapCategoryGrid" class="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs"></div>
          </div>
        </div>

        <details class="editorial-card p-4">
          <summary class="cursor-pointer text-sm font-semibold text-[#102a43] select-none flex items-center justify-between">
            <span>Inspect Full Frozen-Gate Blind Control Benchmark Table (<span id="valControlCount">0</span> controls)</span>
            <span class="text-xs text-slate-500 font-normal">Click to expand ▾</span>
          </summary>
          <div class="mt-4 overflow-x-auto max-h-96">
            <table class="w-full text-left text-xs border-collapse">
              <thead class="bg-slate-50 border-y border-slate-200 text-slate-600 sticky top-0">
                <tr>
                  <th class="py-2 px-3 font-semibold">Control ID</th>
                  <th class="py-2 px-3 font-semibold">Ground Truth</th>
                  <th class="py-2 px-3 font-semibold">Name / Trap Type</th>
                  <th class="py-2 px-3 font-semibold">Theater</th>
                  <th class="py-2 px-3 font-semibold">Coords (WGS84)</th>
                  <th class="py-2 px-3 font-semibold text-right">Raw log BF</th>
                  <th class="py-2 px-3 font-semibold text-right">Cal P</th>
                  <th class="py-2 px-3 font-semibold">Outcome</th>
                </tr>
              </thead>
              <tbody id="valControlTbody" class="divide-y divide-slate-100"></tbody>
            </table>
          </div>
        </details>
      </section>

      <!-- Researcher Collaboration, GIS Downloads & 10-Theater Outreach Directory -->
      <section id="collaborate" class="space-y-5">
        <div class="editorial-card p-6 sm:p-8 bg-gradient-to-br from-[#102a43] to-[#163a5c] text-white">
          <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
            <div class="lg:col-span-2 space-y-3">
              <div class="text-xs font-bold uppercase tracking-widest text-amber-300">Open Science &amp; Field Verification</div>
              <h2 class="font-serif-editorial text-2xl sm:text-3xl font-bold text-white">Researcher Collaboration &amp; Ground-Truthing Packages</h2>
              <p class="text-sm text-slate-200 leading-relaxed">
                CHTHONOS v6.6 is an open-science initiative developed by <strong>Michael Sechrest</strong>. We warmly invite heritage authorities and academic remote-sensing teams across all 19 theaters — including <strong>Historic England</strong>, <strong>Historic Environment Scotland (Trove/Canmore) &amp; Scottish Universities</strong>, <strong>RCE / Utrecht / Leiden</strong>, <strong>Swiss Cantonal Archaeology</strong>, <strong>LVR / LWL NRW</strong>, <strong>BLDAM / FU Berlin (Brandenburg)</strong>, <strong>Onroerend Erfgoed / UGent</strong>, <strong>RCAHMW / Heneb / Cadw</strong>, <strong>Muinsuskaitseamet / Univ. of Tartu</strong>, <strong>INRAP / DRAC / CNRS</strong>, <strong>US SHPOs / CAST / Chaco Archive</strong>, <strong>Oxford EAMENA / APAAME / UWA AAKSA</strong>, and <strong>GeoPACHA / Yamagata</strong> — to cross-check candidates against restricted local archives.
              </p>
              <p class="text-xs text-slate-300 leading-relaxed">
                All GIS packages, illustrated PDF dossier, forensic evidence plates, source code, and blind validation benchmarks are released openly. Any official heritage authority may request immediate coordinate coarsening or redaction via GitHub Issues.
              </p>
            </div>

            <div class="bg-white/10 backdrop-blur rounded-xl p-4 border border-white/15 space-y-2">
              <div class="text-xs font-bold uppercase tracking-wider text-amber-300">Direct Downloads</div>
              <a href="./data/CHTHONOS_v6_6_Discovery_Dossier.pdf" download class="flex items-center justify-between px-3 py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-[#0f2236] text-xs font-bold transition">
                <span>Illustrated Executive Dossier (PDF)</span>
                <span class="font-mono-data">↓</span>
              </a>
              <a href="./data/chthonos_ironclad_catalog.geojson" download class="flex items-center justify-between px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold text-white transition">
                <span>Ironclad Catalog (GeoJSON — QGIS/ArcGIS)</span>
                <span class="font-mono-data">↓</span>
              </a>
              <a href="./data/chthonos_ironclad_catalog.csv" download class="flex items-center justify-between px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold text-white transition">
                <span>Ironclad Catalog (CSV Spreadsheet)</span>
                <span class="font-mono-data">↓</span>
              </a>
              <a href="./data/chthonos_ironclad_catalog.kml" download class="flex items-center justify-between px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold text-white transition">
                <span>Google Earth Placemarks (KML)</span>
                <span class="font-mono-data">↓</span>
              </a>
              <a href="./data/chthonos_redteam_audit.csv" download class="flex items-center justify-between px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold text-white transition">
                <span>Full Red-Team Audit Log (CSV)</span>
                <span class="font-mono-data">↓</span>
              </a>
              <a href="./data/chthonos_validation_summary.json" download class="flex items-center justify-between px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold text-white transition">
                <span>140-Site Validation Benchmark (JSON)</span>
                <span class="font-mono-data">↓</span>
              </a>
              <a href="./data/chthonos_blind_validation_140.csv" download class="flex items-center justify-between px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-semibold text-white transition">
                <span>140-Site Blind Controls Table (CSV)</span>
                <span class="font-mono-data">↓</span>
              </a>
            </div>
          </div>
        </div>

        <!-- Verified Heritage & Academic Outreach Directory -->
        <div class="editorial-card p-5 space-y-3">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h3 class="text-sm font-bold text-[#0c1e30]">Verified Heritage &amp; Academic Outreach Directory</h3>
            <span id="outreachCountBadge" class="text-xs font-mono-data px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">—</span>
          </div>
          <div id="outreachDirectoryGrid" class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs"></div>
        </div>
      </section>
    </div>

  </main>

  <footer class="border-t border-[#e2dfd7] bg-white mt-12 py-8">
    <div class="max-w-7xl mx-auto px-4 sm:px-6 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-500">
      <div>
        <strong class="text-slate-800">CHTHONOS v6.6 ("Operation East Ruwayshid Audit")</strong> — Multi-Modal Archaeological Forensics · Research by <strong class="text-slate-800">Michael Sechrest</strong>
      </div>
      <div class="flex flex-wrap items-center gap-4">
        <a href="./data/CHTHONOS_v6_6_Discovery_Dossier.pdf" download class="font-semibold text-teal-800 hover:underline">PDF Dossier ↓</a>
        <a href="https://mjsechrest2.github.io/pelagos-shipwreck-forensics/" target="_blank" rel="noopener" class="hover:text-slate-900">Pelagos (Maritime)</a>
        <a href="https://mjsechrest2.github.io/ouranos-celestial-forensics/" target="_blank" rel="noopener" class="hover:text-slate-900">Ouranos (Celestial)</a>
        <a href="https://github.com/mjsechrest2/chthonos-archaeological-forensics" target="_blank" rel="noopener" class="hover:text-slate-900">GitHub Repository</a>
      </div>
    </div>
  </footer>

  <!-- Mobile Sticky Bottom Tab Navigation -->
  <nav class="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-white/95 backdrop-blur-md border-t border-[#e1ddd3] shadow-[0_-4px_20px_rgba(12,30,48,0.08)]" style="padding-bottom: env(safe-area-inset-bottom);" aria-label="Mobile Navigation">
    <div class="grid grid-cols-4">
      <button type="button" data-tab="simple" class="mobile-nav-btn active relative flex flex-col items-center justify-center gap-0.5 text-[10px] font-semibold text-slate-500">
        <span class="mnav-indicator"></span>
        <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"/></svg>
        <span>Guide</span>
      </button>
      <button type="button" data-tab="explore" class="mobile-nav-btn relative flex flex-col items-center justify-center gap-0.5 text-[10px] font-semibold text-slate-500">
        <span class="mnav-indicator"></span>
        <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7"/></svg>
        <span>Map</span>
      </button>
      <button type="button" data-tab="evidence" class="mobile-nav-btn relative flex flex-col items-center justify-center gap-0.5 text-[10px] font-semibold text-slate-500">
        <span class="mnav-indicator"></span>
        <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/></svg>
        <span>Plates</span>
      </button>
      <button type="button" data-tab="science" class="mobile-nav-btn relative flex flex-col items-center justify-center gap-0.5 text-[10px] font-semibold text-slate-500">
        <span class="mnav-indicator"></span>
        <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="1.8" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"/></svg>
        <span>Science</span>
      </button>
    </div>
  </nav>

  <!-- Floating Scroll-to-Top Button -->
  <button id="scrollTopBtn" type="button" aria-label="Scroll to top" class="fixed bottom-20 md:bottom-6 right-4 md:right-6 z-30 w-10 h-10 rounded-full bg-[#0c1e30] hover:bg-[#0d6e66] text-white shadow-lg flex items-center justify-center transition">
    <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.2" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" d="M5 15l7-7 7 7"/></svg>
  </button>

  <!-- Slide-Over Candidate Detail Drawer -->
  <div id="candidateDrawer" class="fixed inset-0 z-50 hidden">
    <div id="drawerBackdrop" class="absolute inset-0 drawer-backdrop"></div>
    <div class="absolute right-0 top-0 bottom-0 w-full max-w-2xl bg-white shadow-2xl overflow-y-auto flex flex-col">
      <div class="sticky top-0 z-10 bg-white border-b border-slate-200 px-6 py-4 flex items-center justify-between">
        <div>
          <div id="drawerSub" class="text-[11px] font-bold uppercase tracking-wider text-teal-700">Candidate Dossier</div>
          <h3 id="drawerTitle" class="font-serif-editorial text-2xl font-bold text-[#0f2236]">—</h3>
        </div>
        <button id="drawerClose" type="button" class="px-3 py-1.5 rounded-lg border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-100">Close ✕</button>
      </div>
      <div id="drawerBody" class="p-6 space-y-5 text-sm"></div>
    </div>
  </div>

  <!-- Full-Screen Plate Lightbox Modal -->
  <div id="plateLightbox" class="fixed inset-0 z-[60] hidden flex items-center justify-center p-4 lightbox-backdrop">
    <button id="lbPrev" type="button" class="absolute left-3 sm:left-6 top-1/2 -translate-y-1/2 px-3 py-2 rounded-full bg-white/15 hover:bg-white/25 text-white text-lg font-bold transition" aria-label="Previous plate">‹</button>
    <button id="lbNext" type="button" class="absolute right-3 sm:right-6 top-1/2 -translate-y-1/2 px-3 py-2 rounded-full bg-white/15 hover:bg-white/25 text-white text-lg font-bold transition" aria-label="Next plate">›</button>
    <button id="lbClose" type="button" class="absolute top-4 right-5 px-3 py-1.5 rounded-lg bg-white/15 hover:bg-white/25 text-white text-xs font-semibold transition">Close (Esc) ✕</button>
    <div class="max-w-6xl w-full flex flex-col items-center gap-3">
      <img id="lbImg" src="" alt="Forensic Evidence Plate" class="max-h-[82vh] max-w-full rounded-lg shadow-2xl border border-white/15 bg-slate-900 object-contain" />
      <div class="w-full flex flex-wrap items-center justify-between gap-2 text-xs text-slate-200 px-2">
        <div id="lbCaption" class="font-medium"></div>
        <a id="lbDownload" href="" download class="px-3 py-1 rounded bg-white/15 hover:bg-white/25 text-white font-semibold transition">Download High-Res Plate ↓</a>
      </div>
    </div>
  </div>

  <!-- CHTHONOS_EMBEDDED_DATA_START -->
  <script>window.CHTHONOS_EMBEDDED_DATA = __EMBEDDED_DATA_JSON__;</script>
  <!-- CHTHONOS_EMBEDDED_DATA_END -->

  <script>
  (() => {
    'use strict';

    const MORPH_META = {
      rectilinear_enclosure: { label: 'Rectilinear Enclosure', color: '#0f766e' },
      annular_ringwork:      { label: 'Annular Ringwork',      color: '#1d4ed8' },
      barrow_mound:          { label: 'Barrow / Tumulus',      color: '#b45309' },
      linear_earthwork:      { label: 'Linear Earthwork',      color: '#7c3aed' },
      arid_stone_enclosure:  { label: 'Arid Stone Enclosure',  color: '#c2410c' },
      desert_kite:           { label: 'Desert Kite / Funnel',  color: '#be123c' },
      mustatil:              { label: 'Neolithic Mustatil',    color: '#9333ea' },
      stepped_platform:      { label: 'Stepped Platform / Compound', color: '#0369a1' }
    };

    const THEATER_LABELS = {
      UK_ENGLAND_LIDAR: 'UK / England (EA 1m LiDAR)',
      NETHERLANDS_AHN4: 'Netherlands (AHN4 0.5m)',
      NETHERLANDS_AHN4_LIDAR: 'Netherlands (AHN4 0.5m)',
      SWITZERLAND_ALTI3D: 'Switzerland (swissALTI3D 0.5m)',
      SWITZERLAND_ALTI3D_LIDAR: 'Switzerland (swissALTI3D 0.5m)',
      GERMANY_NRW_DGM: 'Germany / NRW (1m DGM)',
      BELGIUM_FLANDERS_DHMV: 'Belgium / Flanders (DHMV II 1m)',
      WALES_LIDAR_1M: 'Wales (NRW 1m LiDAR)',
      ESTONIA_MAAAMET_1M: 'Estonia (Maa-amet 1m LiDAR)',
      FRANCE_LIDAR_HD: 'France (IGN LiDAR HD 0.5m)',
      US_3DEP_LIDAR: 'United States (USGS 3DEP 1m)',
      MENA_ARID: 'Arid MENA & N. Africa (Opt + SAR)',
      ARID_MENA_OPTICAL_SAR: 'Arid MENA & N. Africa (Opt + SAR)',
      NORTH_AFRICA_ARID: 'North Africa Arid (Opt + SAR)',
      SOUTH_AMERICA_ANDEAN: 'Andes / Peru & Chile (Opt + SAR)',
      SOUTH_AMERICA_ANDES_OPTICAL: 'Andes / Peru & Chile (Opt + SAR)',
      POLAND_GUGIK_1M: 'Poland (GUGiK NMT 1m)',
      SPAIN_CNIG_MDT_2M: 'Spain (CNIG/IGN MDT 2m)'
    };

    const THEATER_SENSORS = {
      UK_ENGLAND_LIDAR: 'EA 1m Bare-Earth DTM',
      NETHERLANDS_AHN4: 'PDOK AHN4 0.5m DTM',
      SWITZERLAND_ALTI3D: 'swisstopo swissALTI3D 0.5m',
      GERMANY_NRW_DGM: 'Geobasis NRW 1m DGM',
      BELGIUM_FLANDERS_DHMV: 'Digitaal Vlaanderen DHMV II 1m',
      WALES_LIDAR_1M: 'NRW Wales 1m DTM',
      ESTONIA_MAAAMET_1M: 'Maa-amet 1m ALS DTM',
      FRANCE_LIDAR_HD: 'IGN LiDAR HD 0.5m DTM',
      US_3DEP_LIDAR: 'USGS 3DEP 1m LiDAR',
      MENA_ARID: '0.3m Optical + Sentinel-1/2',
      NORTH_AFRICA_ARID: '0.3m Optical + Sentinel-1/2',
      SOUTH_AMERICA_ANDEAN: '0.5m Optical + Sentinel-1/2',
      POLAND_GUGIK_1M: 'GUGiK NMT 1m DTM',
      SPAIN_CNIG_MDT_2M: 'CNIG/IGN MDT 5m→2m'
    };

    const state = {
      data: null,
      survivors: [],
      auditLog: [],
      filtered: [],
      activeTheater: 'ALL',
      activeTab: 'simple',
      map: null,
      mapBounds: [],
      tileLayer: null,
      survivorLayer: null,
      killedLayer: null,
      markersById: {},
      lightboxItems: [],
      lightboxIdx: 0,
      rocChart: null,
      sepChart: null,
      chartsRendered: false,
      plattA: 0.15391,
      plattB: -0.682045
    };

    const $ = (id) => document.getElementById(id);
    const fmtNum = (n, d = 1) => (n === null || n === undefined || Number.isNaN(Number(n))) ? '—' : Number(n).toFixed(d);
    const fmtInt = (n) => (n === null || n === undefined || Number.isNaN(Number(n))) ? '—' : Number(n).toLocaleString();
    const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[c]));

    function morphInfo(m) {
      return MORPH_META[m] || { label: (m || 'Structure').replace(/_/g, ' '), color: '#334155' };
    }
    function theaterLabel(t) {
      return THEATER_LABELS[t] || t || 'Unknown';
    }
    function normalizePlateSrc(p) {
      if (!p) return '';
      return p.replace(/^docs\//, './');
    }

    // Tab Navigation
    window.__switchTab = (tabName) => {
      state.activeTab = tabName;
      document.querySelectorAll('.tab-panel').forEach(el => el.classList.add('hidden'));
      const panel = $('tab-' + tabName);
      if (panel) panel.classList.remove('hidden');

      document.querySelectorAll('.view-tab').forEach(btn => {
        const isActive = btn.dataset.tab === tabName;
        btn.classList.toggle('active', isActive);
        btn.setAttribute('aria-selected', isActive ? 'true' : 'false');
      });
      document.querySelectorAll('.mobile-nav-btn').forEach(btn => {
        const isActive = btn.dataset.tab === tabName;
        btn.classList.toggle('active', isActive);
        btn.setAttribute('aria-current', isActive ? 'page' : 'false');
      });

      if (tabName === 'explore') {
        setTimeout(() => {
          if (state.map) {
            state.map.invalidateSize();
            if (state.mapBounds.length && !state._mapFittedOnce) {
              state.map.fitBounds(state.mapBounds, { padding: [35, 35], maxZoom: 6 });
              state._mapFittedOnce = true;
            }
          }
        }, 60);
      }
      if (tabName === 'science' && !state.chartsRendered && state.data) {
        renderValidation(state.data);
        state.chartsRendered = true;
      }
      window.scrollTo({ top: 0, behavior: 'smooth' });
    };

    document.querySelectorAll('.view-tab, .mobile-nav-btn').forEach(btn => {
      btn.addEventListener('click', () => window.__switchTab(btn.dataset.tab));
    });

    const scrollTopBtn = $('scrollTopBtn');
    if (scrollTopBtn) {
      window.addEventListener('scroll', () => {
        scrollTopBtn.classList.toggle('visible', window.scrollY > 420);
      }, { passive: true });
      scrollTopBtn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
    }

    function externalLinksHtml(c) {
      const lat = Number(c.lat).toFixed(6);
      const lon = Number(c.lon).toFixed(6);
      const links = [
        { name: 'Google Satellite', url: `https://www.google.com/maps/@?api=1&map_action=map&center=${lat},${lon}&zoom=18&basemap=satellite` },
        { name: 'Google Earth', url: `https://earth.google.com/web/@${lat},${lon},120a,450d,35y,0h,0t,0r` },
        { name: 'OpenStreetMap', url: `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=17/${lat}/${lon}` },
        { name: 'Bing Aerial', url: `https://www.bing.com/maps?cp=${lat}~${lon}&lvl=18&style=a` }
      ];
      if (c.theater === 'UK_ENGLAND_LIDAR') links.push({ name: 'Historic England', url: 'https://historicengland.org.uk/listing/the-list/map-search?clearresults=true' });
      else if (c.theater === 'NETHERLANDS_AHN4') links.push({ name: 'AHN Viewer', url: 'https://ahn.arcgisonline.nl/ahnviewer/' });
      else if (c.theater === 'SWITZERLAND_ALTI3D') links.push({ name: 'swisstopo', url: 'https://map.geo.admin.ch/?lang=en&topic=ech&bgLayer=ch.swisstopo.swissimage' });
      else if (c.theater === 'GERMANY_NRW_DGM') links.push({ name: 'TIM-online NRW', url: 'https://www.tim-online.nrw.de/' });
      else if (c.theater === 'BELGIUM_FLANDERS_DHMV') links.push({ name: 'Geopunt Flanders', url: 'https://www.geopunt.be/' });
      else if (c.theater === 'WALES_LIDAR_1M') links.push({ name: 'Coflein / DataMapWales', url: 'https://coflein.gov.uk/' });
      else if (c.theater === 'ESTONIA_MAAAMET_1M') links.push({ name: 'Maa-amet X-GIS', url: 'https://xgis.maaamet.ee/xgis2/page/app/maainfo' });
      else if (c.theater === 'FRANCE_LIDAR_HD') links.push({ name: 'Géoportail IGN', url: 'https://www.geoportail.gouv.fr/carte' });
      else if (c.theater === 'GERMANY_BRANDENBURG_DGM') links.push({ name: 'Brandenburg Viewer', url: 'https://bb-viewer.geobasis-bb.de/' });
      else if (c.theater === 'SCOTLAND_LIDAR_1M') links.push({ name: 'Trove.scot (HES)', url: 'https://www.trove.scot/' });
      else if (c.theater === 'US_3DEP_LIDAR') links.push({ name: 'USGS National Map', url: 'https://apps.nationalmap.gov/viewer/' });
      return links.map(l => `<a href="${l.url}" target="_blank" rel="noopener" class="inline-block px-2 py-0.5 rounded bg-slate-100 hover:bg-teal-50 text-slate-700 hover:text-teal-900 border border-slate-200 text-[11px] font-medium transition">${l.name} ↗</a>`).join(' ');
    }

    function nearestRegistryStr(rv) {
      if (!rv) return 'Uncharted';
      const dists = [
        ['NHLE', rv.nhle_nearest_m],
        ['NRHP', rv.nrhp_nearest_m],
        ['Wikidata', rv.wikidata_nearest_m],
        ['OSM Hist', rv.osm_historic_nearest_m]
      ].filter(([, v]) => v !== null && v !== undefined && Number.isFinite(Number(v)));
      if (!dists.length) return 'Clear (>500 m)';
      dists.sort((a, b) => a[1] - b[1]);
      const [src, m] = dists[0];
      return m >= 1000 ? `${src}: ${(m / 1000).toFixed(2)} km` : `${src}: ${Math.round(m)} m`;
    }

    // Interactive Log-BF Explorer
    function updateBfExplorer() {
      const val = parseFloat($('bfSlider').value);
      $('bfSliderVal').textContent = val.toFixed(1);
      const logit = state.plattA * val + state.plattB;
      $('bfLinearVal').textContent = `${logit >= 0 ? '+' : ''}${logit.toFixed(2)}`;
      const p = 1 / (1 + Math.exp(-logit));
      $('bfProbVal').textContent = `${(p * 100).toFixed(1)}%`;
    }
    $('bfSlider').addEventListener('input', updateBfExplorer);

    async function loadPortalData() {
      if (window.CHTHONOS_EMBEDDED_DATA) return window.CHTHONOS_EMBEDDED_DATA;
      try {
        const res = await fetch('./data/chthonos_portal_data.json', { cache: 'no-store' });
        if (res.ok) return await res.json();
      } catch (e) {
        console.warn('Could not fetch ./data/chthonos_portal_data.json:', e);
      }
      return null;
    }

    function renderKpis(d) {
      const m = d.summary || {};
      const v = d.validation || {};
      $('kpiArea').textContent = m.total_area_km2 ? `${fmtNum(m.total_area_km2, 1)} km²` : '—';
      $('kpiAreaSub').textContent = `${m.theaters_count || 10} theaters (${m.active_discovery_theaters || 0} active)`;
      $('kpiTiles').textContent = fmtInt(m.total_tiles_analyzed);
      $('kpiTilesSub').textContent = `${fmtInt(m.raw_detections_total)} raw detections`;
      $('kpiRecall').textContent = v.recall !== undefined ? `${(v.recall * 100).toFixed(1)}%` : '—';
      $('kpiRecallSub').textContent = `${v.tp ?? 35} / ${v.n_positives ?? 59} blind positives (${v.n_total ?? 120} sites)`;
      $('kpiFpr').textContent = v.fpr !== undefined ? `${(v.fpr * 100).toFixed(1)}%` : '—';
      const mfprPct = v.modern_infrastructure_fpr !== undefined ? (v.modern_infrastructure_fpr * 100).toFixed(1) : '2.4';
      $('kpiAucSub').textContent = `ROC-AUC ${fmtNum(v.roc_auc, 3)} · ${mfprPct}% modern FPR`;
      $('kpiKills').textContent = fmtInt(m.redteam_kills_total);
      $('kpiKillsSub').textContent = `${fmtNum(m.redteam_kill_rate_pct, 1)}% false alarms killed`;
      const t1 = state.survivors.filter(s => s.cleared_frozen_ironclad_gate !== false).length;
      const t2 = state.survivors.length - t1;
      $('kpiSurvivors').textContent = fmtInt(state.survivors.length);
      $('kpiSurvivorsSub').textContent = `${t1} Tier-1 Ironclad · ${t2} Tier-2 Visual Priority · ${m.canopy_occluded_survivors ?? 0} canopy`;

      if (v.platt_a !== undefined && v.platt_b !== undefined) {
        state.plattA = Number(v.platt_a);
        state.plattB = Number(v.platt_b);
        updateBfExplorer();
      }
    }

    // Tab 1: Simple Guide & Progress
    function renderSimpleGuide(d) {
      const m = d.summary || {};
      const b = d.v1_baseline || { total_area_km2: 112.76, theaters_count: 6, redteam_kills_total: 183, ironclad_survivors_total: 15, total_tiles_analyzed: 175 };
      const b20 = d.v20_baseline || { total_area_km2: 206.51, theaters_count: 10, redteam_kills_total: 282, ironclad_survivors_total: 21, total_tiles_analyzed: 328 };

      const deltaStr = (cur, prev, suffix = '', decimals = 0) => {
        const diff = Number(cur) - Number(prev);
        const sign = diff >= 0 ? '+' : '';
        return `${sign}${decimals ? diff.toFixed(decimals) : Math.round(diff).toLocaleString()}${suffix}`;
      };

      const t1Count = state.survivors.filter(s => s.cleared_frozen_ironclad_gate !== false).length;
      const t2Count = state.survivors.length - t1Count;
      const cards = [
        {
          title: 'Total Land Scanned',
          cur: `${fmtNum(m.total_area_km2, 1)} km²`,
          sub: `v1.0: ${fmtNum(b.total_area_km2, 1)} → v2.0: ${fmtNum(b20.total_area_km2, 1)} → v6.6: ${fmtNum(m.total_area_km2, 1)} (${deltaStr(m.total_area_km2, b.total_area_km2, ' km² since v1.0', 1)})`,
          pct: 100,
          bar: 'bg-[#0c1e30]'
        },
        {
          title: 'Global Theaters Explored',
          cur: `${m.theaters_count || 19} Theaters`,
          sub: `v1.0: ${b.theaters_count} → v2.0: ${b20.theaters_count} → v6.6: ${m.theaters_count || 19} (${deltaStr(m.theaters_count || 19, b.theaters_count, ' added since v1.0')})`,
          pct: 100,
          bar: 'bg-teal-700'
        },
        {
          title: 'Fake Signals Caught & Rejected',
          cur: `${fmtInt(m.redteam_kills_total)} Killed`,
          sub: `${fmtNum(m.redteam_kill_rate_pct, 1)}% kill rate across ${fmtInt(m.audited_candidates_total)} visual audits`,
          pct: Math.round(Number(m.redteam_kill_rate_pct || 89)),
          bar: 'bg-red-700'
        },
        {
          title: 'Verified Candidates for Archaeologists',
          cur: `${fmtInt(state.survivors.length)} Verified`,
          sub: `${t1Count} Tier-1 Ironclad (≥76.5% gate) + ${t2Count} Tier-2 Visual Priority · ${m.canopy_occluded_survivors} under trees`,
          pct: 100,
          bar: 'bg-amber-600'
        }
      ];

      $('progressMilestoneCards').innerHTML = cards.map(c => `
        <div class="p-4 rounded-xl bg-[#faf9f6] border border-[#e2dfd7] space-y-2">
          <div class="text-[11px] font-bold uppercase tracking-wider text-slate-500">${esc(c.title)}</div>
          <div class="font-mono-data text-2xl font-extrabold text-[#0f2236]">${esc(c.cur)}</div>
          <div class="w-full h-2 rounded-full bg-slate-200 overflow-hidden"><div class="h-full ${c.bar}" style="width:${c.pct}%"></div></div>
          <div class="text-[11px] text-slate-600">${esc(c.sub)}</div>
        </div>
      `).join('');

      // Per-Theater Progress Table
      const tb = d.theater_breakdown || {};
      const orderedTheaters = [
        'UK_ENGLAND_LIDAR', 'NETHERLANDS_AHN4', 'SWITZERLAND_ALTI3D',
        'GERMANY_NRW_DGM', 'BELGIUM_FLANDERS_DHMV', 'WALES_LIDAR_1M', 'ESTONIA_MAAAMET_1M',
        'FRANCE_LIDAR_HD',
        'US_3DEP_LIDAR', 'MENA_ARID', 'NORTH_AFRICA_ARID', 'SOUTH_AMERICA_ANDEAN',
        'POLAND_GUGIK_1M', 'SPAIN_CNIG_MDT_2M'
      ];
      Object.keys(tb).forEach(k => { if (!orderedTheaters.includes(k)) orderedTheaters.push(k); });

      $('progressTheaterTbody').innerHTML = orderedTheaters
        .filter(k => tb[k] && (tb[k].tiles_screened > 0 || tb[k].audited > 0))
        .map(k => {
          const r = tb[k];
          return `
            <tr class="hover:bg-slate-50">
              <td class="py-2.5 px-3 font-semibold text-slate-800">${esc(theaterLabel(k))}</td>
              <td class="py-2.5 px-3 text-slate-600">${esc(THEATER_SENSORS[k] || 'Open Remote Sensing')}</td>
              <td class="py-2.5 px-3 text-right font-mono-data">${fmtInt(r.tiles_screened)}</td>
              <td class="py-2.5 px-3 text-right font-mono-data">${fmtNum(r.area_km2, 1)}</td>
              <td class="py-2.5 px-3 text-right font-mono-data">${fmtInt(r.audited)}</td>
              <td class="py-2.5 px-3 text-right font-mono-data text-red-800">${fmtInt(r.kills)}</td>
              <td class="py-2.5 px-3 text-right font-mono-data font-bold text-teal-800">${fmtInt(r.ironclad)}</td>
            </tr>
          `;
        }).join('');

      $('globalShowcaseCaption').textContent = `${m.ironclad_survivors_total || state.survivors.length} Ironclad uncharted candidates across ${m.active_discovery_theaters || 0} active discovery theaters (${m.canopy_occluded_survivors || 0} hidden beneath unbroken forest canopy).`;

      // Flagship Visual Highlight Cards (top survivor from each active theater, up to 10)
      const flagships = [];
      const seenTh = new Set();
      state.survivors.forEach(s => {
        if (!seenTh.has(s.theater) && s.plate_path) {
          seenTh.add(s.theater);
          flagships.push(s);
        }
      });

      $('simpleFlagshipGrid').innerHTML = flagships.map(c => {
        const mi = morphInfo(c.morphology);
        const src = normalizePlateSrc(c.plate_path);
        const plainStory = c.canopy_occluded
          ? `On regular satellite photos, this spot in ${c.region || c.country} looks like ordinary dense forest. Bare-earth laser scanning peels away the trees to reveal a sharp ${fmtNum(c.diameter_or_length_m, 0)}m ${mi.label.toLowerCase()} with ${fmtNum(c.relief_amplitude_cm, 0)} cm of ground relief — completely absent from open national heritage maps.`
          : `On open terrain in ${c.region || c.country}, multi-sensor orbital forensics reveal a crisp ${fmtNum(c.diameter_or_length_m, 0)}m ${mi.label.toLowerCase()} clearly distinct from modern tracks or natural geology, with zero matching record in queried public registries.`;
        return `
          <div class="editorial-card overflow-hidden flex flex-col">
            <div class="bg-slate-900 overflow-hidden aspect-[16/10]">
              <img src="${esc(src)}" alt="${esc(c.candidate_id)} flagship plate" loading="lazy" class="w-full h-full object-cover plate-img" onclick="window.__openLightboxBySrc('${esc(src)}')" />
            </div>
            <div class="p-4 space-y-2.5 flex-1 flex flex-col justify-between">
              <div class="space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-[11px] font-bold uppercase tracking-wider text-teal-700">${esc(theaterLabel(c.theater))}</span>
                  <span class="font-mono-data text-xs font-bold px-2 py-0.5 rounded bg-slate-100 text-[#0f2236]">${esc(c.candidate_id)}</span>
                </div>
                <h3 class="font-serif-editorial text-lg font-bold text-[#0f2236]">${esc(mi.label)} · ${esc(c.region || c.country)}</h3>
                <p class="text-xs text-slate-600 leading-relaxed">${esc(plainStory)}</p>
              </div>
              <div class="flex items-center justify-between pt-2.5 border-t border-slate-100 text-xs">
                <span class="font-mono-data text-slate-500">Confidence: <strong class="text-teal-800">${((c.scores?.posterior_prob || 0) * 100).toFixed(1)}%</strong></span>
                <div class="flex gap-3">
                  <button type="button" onclick="window.__openLightboxBySrc('${esc(src)}')" class="font-semibold text-teal-800 hover:underline">Zoom Plate</button>
                  <button type="button" onclick="window.__openDrawer('${esc(c.candidate_id)}')" class="font-semibold text-[#102a43] hover:underline">Full Dossier →</button>
                </div>
              </div>
            </div>
          </div>
        `;
      }).join('');
    }

    // Tab 4: Validation & Outreach
    function renderValidation(d) {
      const v = d.validation || {};
      const badges = [];
      if (v.roc_auc !== undefined) badges.push(`<span class="px-2.5 py-1 rounded bg-teal-50 text-teal-800 border border-teal-200 font-semibold">ROC-AUC: ${fmtNum(v.roc_auc, 3)}</span>`);
      if (v.brier_score !== undefined) badges.push(`<span class="px-2.5 py-1 rounded bg-slate-100 text-slate-700 border border-slate-200 font-semibold">Brier: ${fmtNum(v.brier_score, 4)}</span>`);
      if (v.frozen_threshold_bf !== undefined) badges.push(`<span class="px-2.5 py-1 rounded bg-[#102a43] text-white font-semibold">Frozen Gate: log BF ≥ ${fmtNum(v.frozen_threshold_bf, 1)}</span>`);
      $('valSummaryBadges').innerHTML = badges.join('');
      $('rocBadge').textContent = `AUC: ${fmtNum(v.roc_auc, 3)}`;
      $('brierBadge').textContent = `Brier: ${fmtNum(v.brier_score, 4)}`;

      const oos70 = v.oos_70_total && v.oos_70_total.overall_metrics ? v.oos_70_total.overall_metrics : null;
      const oos20 = v.oos_20_v32 && v.oos_20_v32.overall_metrics ? v.oos_20_v32.overall_metrics : null;
      const oos = oos70 || (v.out_of_sample_50 && v.out_of_sample_50.overall_metrics ? v.out_of_sample_50.overall_metrics : null);
      const orig = v.original_70 && v.original_70.overall_metrics ? v.original_70.overall_metrics : null;
      if ($('valSplitBanner') && oos && orig) {
        const oFg = orig.frozen_gate_performance || {};
        const sFg = oos.frozen_gate_performance || {};
        const oos20Note = oos20 ? ` · SC+BB OOS-20 AUC=${fmtNum(oos20.roc_auc, 3)} (0% FPR)` : '';
        $('valSplitBanner').innerHTML = `
          <div class="editorial-card p-4 border-l-4 border-l-[#102a43]">
            <div class="text-[11px] font-bold uppercase tracking-wider text-slate-500">Original Calibration Suite (70 Sites · 5 Theaters)</div>
            <div class="font-mono-data text-lg font-extrabold text-[#0f2236] mt-1">ROC-AUC ${fmtNum(orig.roc_auc, 4)} · Precision ${(Number(oFg.precision||0)*100).toFixed(1)}%</div>
            <div class="text-xs text-slate-600 mt-1">TP=${oFg.tp}, FN=${oFg.fn}, FP=${oFg.fp}, TN=${oFg.tn} · Modern FPR 0.0% (0/26)</div>
          </div>
          <div class="editorial-card p-4 border-l-4 border-l-teal-700 bg-teal-50/30">
            <div class="text-[11px] font-bold uppercase tracking-wider text-teal-800">Zero-Tuning Out-of-Sample (70 Sites · 7 EU Theaters)</div>
            <div class="font-mono-data text-lg font-extrabold text-teal-900 mt-1">ROC-AUC ${fmtNum(oos.roc_auc, 4)} · Precision ${(Number(sFg.precision||0)*100).toFixed(1)}%</div>
            <div class="text-xs text-slate-600 mt-1">TP=${sFg.tp}, FN=${sFg.fn}, FP=${sFg.fp}, TN=${sFg.tn}${oos20Note}</div>
          </div>
          <div class="editorial-card p-4 border-l-4 border-l-amber-600">
            <div class="text-[11px] font-bold uppercase tracking-wider text-amber-900">Combined Global Benchmark (${v.n_total || 140} Sites · ${v.n_theaters || 12} Theaters)</div>
            <div class="font-mono-data text-lg font-extrabold text-[#0f2236] mt-1">ROC-AUC ${fmtNum(v.roc_auc, 4)} · Precision ${(Number(v.precision||0)*100).toFixed(1)}%</div>
            <div class="text-xs text-slate-600 mt-1">TP=${v.tp}, FN=${v.fn}, FP=${v.fp}, TN=${v.tn} · Null FPR ${(Number(v.fpr||0)*100).toFixed(1)}% · ECE ${fmtNum(v.ece, 4)}</div>
          </div>
        `;
      }

      const cm = [
        { k: 'True Pos (TP)', v: v.tp ?? '—', cls: 'bg-teal-50 text-teal-900 border-teal-200' },
        { k: 'False Neg (FN)', v: v.fn ?? '—', cls: 'bg-amber-50 text-amber-900 border-amber-200' },
        { k: 'True Neg (TN)', v: v.tn ?? '—', cls: 'bg-slate-50 text-slate-900 border-slate-200' },
        { k: 'False Pos (FP)', v: v.fp ?? '—', cls: 'bg-red-50 text-red-900 border-red-200' }
      ];
      $('confusionStrip').innerHTML = cm.map(x => `
        <div class="p-2 rounded-lg border ${x.cls}">
          <div class="text-[10px] font-bold uppercase tracking-wider opacity-75">${x.k}</div>
          <div class="font-mono-data text-base font-extrabold">${x.v}</div>
        </div>
      `).join('');

      const rocPts = (v.roc_curve && v.roc_curve.length)
        ? v.roc_curve.map(pt => ({ x: pt.fpr, y: pt.tpr }))
        : [{ x: 0, y: 0 }, { x: v.fpr || 0, y: v.recall || 0.9 }, { x: 1, y: 1 }];

      if (state.rocChart) state.rocChart.destroy();
      state.rocChart = new Chart($('rocChart'), {
        type: 'scatter',
        data: {
          datasets: [
            { label: `CHTHONOS Frozen Gate (AUC = ${fmtNum(v.roc_auc, 3)})`, data: rocPts, showLine: true, borderColor: '#0f766e', backgroundColor: 'rgba(15, 118, 110, 0.14)', fill: true, borderWidth: 2.5, pointRadius: 2.5, tension: 0.1 },
            { label: 'Random Chance (AUC = 0.500)', data: [{ x: 0, y: 0 }, { x: 1, y: 1 }], showLine: true, borderColor: '#94a3b8', borderDash: [5, 5], borderWidth: 1.5, pointRadius: 0 },
            ...(v.fpr !== undefined && v.recall !== undefined ? [{ label: 'Operating Gate', data: [{ x: v.fpr, y: v.recall }], backgroundColor: '#b45309', borderColor: '#ffffff', borderWidth: 2, pointRadius: 7 }] : [])
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          scales: {
            x: { min: 0, max: 1, title: { display: true, text: 'False Positive Rate (Empirical Null Floor)', font: { size: 11 } } },
            y: { min: 0, max: 1.02, title: { display: true, text: 'True Positive Rate (Recall)', font: { size: 11 } } }
          },
          plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } } }
        }
      });

      const controls = v.controls || [];
      const posScores = controls.filter(c => c.label === 1 || c.ground_truth === 'POSITIVE').map(c => Number(c.raw_log_bf ?? 0));
      const negScores = controls.filter(c => c.label === 0 || c.ground_truth === 'NEGATIVE').map(c => Number(c.raw_log_bf ?? 0));
      const binLabels = ['<0', '0–4', '4–8', '8–12', '12–16', '16–20', '20+'];
      const hist = (arr) => {
        const counts = new Array(binLabels.length).fill(0);
        arr.forEach(s => {
          if (s < 0) counts[0]++; else if (s < 4) counts[1]++; else if (s < 8) counts[2]++;
          else if (s < 12) counts[3]++; else if (s < 16) counts[4]++; else if (s < 20) counts[5]++; else counts[6]++;
        });
        return counts;
      };

      if (state.sepChart) state.sepChart.destroy();
      state.sepChart = new Chart($('separationChart'), {
        type: 'bar',
        data: {
          labels: binLabels,
          datasets: [
            { label: `Negative Traps (n=${negScores.length})`, data: hist(negScores), backgroundColor: 'rgba(185, 28, 28, 0.72)', borderRadius: 4 },
            { label: `Positive Controls (n=${posScores.length})`, data: hist(posScores), backgroundColor: 'rgba(15, 118, 110, 0.85)', borderRadius: 4 }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          scales: { x: { title: { display: true, text: 'Log Bayes Factor Bin', font: { size: 11 } } }, y: { beginAtZero: true, title: { display: true, text: 'Control Count', font: { size: 11 } } } },
          plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } } }
        }
      });

      const pt = v.per_theater || {};
      const ptEntries = Object.entries(pt).sort((a, b) => (b[1].roc_auc || 0) - (a[1].roc_auc || 0));
      if (v.modern_infrastructure_fpr !== undefined) {
        $('modernFprBadge').textContent = `Modern Trap FPR: ${(v.modern_infrastructure_fpr * 100).toFixed(1)}% (${v.modern_infrastructure_fp ?? 0}/${v.modern_infrastructure_total ?? 26})`;
      }
      $('theaterValGrid').innerHTML = ptEntries.map(([th, s]) => {
        const auc = Number(s.roc_auc || 0);
        const sp = String(s.validation_split || '');
        const badge = sp.includes('20') || sp.includes('v32')
          ? '<span class="ml-1.5 text-[10px] font-mono-data px-1.5 py-0.5 rounded bg-amber-50 text-amber-900 border border-amber-300">OOS-20 (SC+BB)</span>'
          : (sp === 'out_of_sample_50'
            ? '<span class="ml-1.5 text-[10px] font-mono-data px-1.5 py-0.5 rounded bg-teal-50 text-teal-800 border border-teal-200">OOS-50</span>'
            : '<span class="ml-1.5 text-[10px] font-mono-data px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200">CAL-70</span>');
        return `
          <div class="space-y-1">
            <div class="flex items-center justify-between">
              <span class="font-semibold text-slate-800">${esc(theaterLabel(th))}${badge}</span>
              <span class="font-mono-data text-slate-600">AUC <strong>${auc.toFixed(3)}</strong> · FPR ${(Number(s.fpr || 0) * 100).toFixed(1)}% · n=${s.n_total}</span>
            </div>
            <div class="w-full h-2 rounded-full bg-slate-100 overflow-hidden"><div class="h-full ${auc >= 0.85 ? 'bg-teal-700' : 'bg-amber-600'}" style="width:${Math.min(100, auc * 100)}%"></div></div>
          </div>
        `;
      }).join('');

      const tc = v.per_trap_category || {};
      $('trapCategoryGrid').innerHTML = Object.entries(tc).map(([cat, s]) => {
        const killed = (s.n || 0) - (s.false_positives || 0);
        const perfect = (s.false_positives || 0) === 0;
        return `
          <div class="p-2.5 rounded-lg border ${perfect ? 'bg-teal-50/50 border-teal-200' : 'bg-amber-50/60 border-amber-200'}">
            <div class="font-semibold text-slate-800 truncate" title="${esc(cat)}">${esc(cat.replace(/_/g, ' '))}</div>
            <div class="font-mono-data text-[11px] mt-0.5 ${perfect ? 'text-teal-800' : 'text-amber-900'} font-bold">${killed}/${s.n} rejected (${((1 - (s.fpr || 0)) * 100).toFixed(0)}%)</div>
          </div>
        `;
      }).join('');

      $('valControlCount').textContent = controls.length;
      $('valControlTbody').innerHTML = controls.map(c => {
        const isPos = c.label === 1 || c.ground_truth === 'POSITIVE';
        const passed = Boolean(c.gate_pass ?? c.predicted_positive ?? c.passed_gate);
        const correct = (isPos && passed) || (!isPos && !passed);
        const outcomeTxt = c.outcome || (correct ? (isPos ? 'TP' : 'TN') : (isPos ? 'FN' : 'FP'));
        return `
          <tr class="hover:bg-slate-50">
            <td class="py-2 px-3 font-mono-data font-semibold text-slate-800">${esc(c.control_id || c.id)}</td>
            <td class="py-2 px-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold ${isPos ? 'bg-teal-50 text-teal-800 border border-teal-200' : 'bg-red-50 text-red-800 border border-red-200'}">${isPos ? 'POSITIVE' : 'NEGATIVE'}</span></td>
            <td class="py-2 px-3 text-slate-700">${esc(c.name || c.description)}</td>
            <td class="py-2 px-3 text-slate-500">${esc(theaterLabel(c.theater))}</td>
            <td class="py-2 px-3 font-mono-data text-slate-600">${fmtNum(c.lat, 4)}, ${fmtNum(c.lon, 4)}</td>
            <td class="py-2 px-3 text-right font-mono-data font-semibold">${fmtNum(c.raw_log_bf, 2)}</td>
            <td class="py-2 px-3 text-right font-mono-data">${c.posterior_prob !== undefined ? (c.posterior_prob * 100).toFixed(1) + '%' : '—'}</td>
            <td class="py-2 px-3 font-semibold ${correct ? 'text-teal-700' : 'text-red-700'}">${esc(outcomeTxt)} ${correct ? '✓' : '✗'}</td>
          </tr>
        `;
      }).join('');
    }

    function renderOutreach(d) {
      const theaters = d.outreach_theaters || [];
      const total = theaters.reduce((acc, th) => acc + (th.contacts || []).length, 0);
      $('outreachCountBadge').textContent = `${total} live-verified contacts across ${theaters.length} theaters`;
      $('outreachDirectoryGrid').innerHTML = theaters.map(th => `
        <div class="p-4 rounded-xl bg-[#f7f5ef] border border-[#e1ddd3] space-y-1.5">
          <div class="font-bold text-[#0f2236]">${esc(th.theater_name || theaterLabel(th.theater_id))}</div>
          <ul class="space-y-1 text-[11px] text-slate-600">
            ${(th.contacts || []).map(c => `
              <li><strong>${esc(c.organization.split(' — ')[0])}</strong> (${esc(c.contact_name)}) · ${c.email ? `<span class="font-mono-data text-teal-800">${esc(c.email)}</span>` : `<a href="${esc(c.portal_url)}" target="_blank" rel="noopener" class="text-teal-800 underline">Official Portal ↗</a>`}</li>
            `).join('')}
          </ul>
        </div>
      `).join('');
    }

    // Leaflet Map
    const BASEMAPS = {
      esri_sat: () => L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { attribution: 'Tiles © Esri — Maxar, Earthstar Geographics', maxZoom: 19 }),
      opentopo: () => L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png', { attribution: '© OpenTopoMap (CC-BY-SA)', maxZoom: 17 }),
      carto_light: () => L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', { attribution: '© OpenStreetMap, © CARTO', maxZoom: 19 }),
      esri_hillshade: () => L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}', { attribution: 'Tiles © Esri Hillshade', maxZoom: 16 })
    };

    function initMap() {
      if (state.map) return;
      state.map = L.map('chthonosMap', { scrollWheelZoom: false }).setView([45, 5], 3);
      state.tileLayer = BASEMAPS.esri_sat().addTo(state.map);
      state.survivorLayer = L.layerGroup().addTo(state.map);
      state.killedLayer = L.layerGroup();

      $('basemapSelect').addEventListener('change', (e) => {
        if (state.tileLayer) state.map.removeLayer(state.tileLayer);
        state.tileLayer = (BASEMAPS[e.target.value] || BASEMAPS.esri_sat)().addTo(state.map);
      });
      $('showKilledOnMap').addEventListener('change', (e) => {
        if (e.target.checked) state.killedLayer.addTo(state.map);
        else state.map.removeLayer(state.killedLayer);
      });
    }

    function renderMapPins() {
      initMap();
      state.survivorLayer.clearLayers();
      state.killedLayer.clearLayers();
      state.markersById = {};
      state.mapBounds = [];

      state.survivors.forEach(c => {
        if (c.lat == null || c.lon == null) return;
        const mi = morphInfo(c.morphology);
        const marker = L.circleMarker([c.lat, c.lon], {
          radius: 8, fillColor: mi.color, color: '#ffffff', weight: 2.2, opacity: 1, fillOpacity: 0.92
        });
        const plateSrc = normalizePlateSrc(c.plate_path);
        marker.bindPopup(`
          <div class="space-y-2">
            <div class="flex items-center justify-between gap-2">
              <span class="font-mono-data font-bold text-sm text-[#0f2236]">${esc(c.candidate_id)}</span>
              <span class="px-2 py-0.5 rounded text-[10px] font-bold text-white" style="background:${mi.color}">${esc(mi.label)}</span>
            </div>
            <div class="text-xs text-slate-600">${esc(c.region || c.country)} · <span class="font-mono-data">${fmtNum(c.lat, 5)}, ${fmtNum(c.lon, 5)}</span></div>
            <div class="grid grid-cols-3 gap-1.5 text-center bg-slate-50 rounded-lg p-1.5 border border-slate-200">
              <div><div class="text-[9px] uppercase text-slate-400">Size</div><div class="font-mono-data text-xs font-bold">${fmtNum(c.diameter_or_length_m, 1)}m</div></div>
              <div><div class="text-[9px] uppercase text-slate-400">Relief</div><div class="font-mono-data text-xs font-bold">${c.relief_amplitude_cm != null ? fmtNum(c.relief_amplitude_cm, 0) + 'cm' : 'Opt'}</div></div>
              <div><div class="text-[9px] uppercase text-slate-400">Raw log BF</div><div class="font-mono-data text-xs font-bold text-teal-800">${fmtNum(c.scores?.raw_log_bf, 1)}</div></div>
            </div>
            ${plateSrc ? `<img src="${esc(plateSrc)}" alt="${esc(c.candidate_id)}" class="w-full h-28 object-cover rounded border border-slate-200 cursor-pointer" onclick="window.__openDrawer('${esc(c.candidate_id)}')" />` : ''}
            <div class="flex flex-wrap gap-1 pt-0.5">${externalLinksHtml(c)}</div>
            <button type="button" onclick="window.__openDrawer('${esc(c.candidate_id)}')" class="w-full py-1.5 rounded-lg bg-[#102a43] hover:bg-[#1e3a5f] text-white text-xs font-semibold transition">Open Forensic Dossier &amp; Plate</button>
          </div>
        `, { maxWidth: 320 });
        marker.addTo(state.survivorLayer);
        state.markersById[c.candidate_id] = marker;
        state.mapBounds.push([c.lat, c.lon]);
      });

      state.auditLog.forEach(k => {
        if (k.lat == null || k.lon == null) return;
        const m = L.circleMarker([k.lat, k.lon], { radius: 4.5, fillColor: '#991b1b', color: '#ffffff', weight: 1.2, fillOpacity: 0.75 });
        m.bindPopup(`
          <div class="space-y-1 text-xs">
            <div class="font-mono-data font-bold text-red-900">${esc(k.candidate_id)} · ${esc(k.redteam_status)}</div>
            <div class="text-slate-600">${esc(k.region || k.country)} (${fmtNum(k.lat, 5)}, ${fmtNum(k.lon, 5)})</div>
            <div class="text-slate-800 pt-1">${esc(k.redteam_reason)}</div>
          </div>
        `);
        m.addTo(state.killedLayer);
      });

      const counts = {};
      state.survivors.forEach(c => { counts[c.theater] = (counts[c.theater] || 0) + 1; });
      const theaters = Object.keys(counts);
      $('mapTheaterButtons').innerHTML = [
        `<button type="button" data-jump="ALL" class="map-jump pill-btn active px-2.5 py-1 text-xs font-semibold rounded-full border border-slate-300">Global View (${state.survivors.length})</button>`,
        ...theaters.map(t => `<button type="button" data-jump="${esc(t)}" class="map-jump pill-btn px-2.5 py-1 text-xs font-semibold rounded-full border border-slate-300 bg-white text-slate-700 hover:bg-slate-50">${esc(theaterLabel(t))} (${counts[t]})</button>`)
      ].join('');

      document.querySelectorAll('.map-jump').forEach(btn => {
        btn.addEventListener('click', () => {
          document.querySelectorAll('.map-jump').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          const t = btn.dataset.jump;
          const pts = state.survivors.filter(c => t === 'ALL' || c.theater === t).map(c => [c.lat, c.lon]);
          if (pts.length) state.map.fitBounds(pts, { padding: [45, 45], maxZoom: 12 });
        });
      });

      const presentMorphs = [...new Set(state.survivors.map(c => c.morphology))];
      $('mapLegend').innerHTML = `<span class="font-semibold text-slate-700">Morphology Legend:</span>` + presentMorphs.map(m => {
        const mi = morphInfo(m);
        return `<span class="inline-flex items-center gap-1.5"><span class="w-3 h-3 rounded-full inline-block border border-white shadow-sm" style="background:${mi.color}"></span>${esc(mi.label)}</span>`;
      }).join('');
    }

    window.__flyToCandidate = (id) => {
      window.__switchTab('explore');
      const m = state.markersById[id];
      if (!m || !state.map) return;
      setTimeout(() => {
        state.map.invalidateSize();
        state.map.setView(m.getLatLng(), 15, { animate: true });
        m.openPopup();
      }, 250);
    };

    // Catalog Controls & Rendering
    function initCatalogControls() {
      const counts = {};
      state.survivors.forEach(c => { counts[c.theater] = (counts[c.theater] || 0) + 1; });
      const theaters = Object.keys(counts);

      $('catalogTheaterPills').innerHTML = [
        `<button type="button" data-th="ALL" class="cat-pill pill-btn active px-3 py-1.5 text-xs font-semibold rounded-full border border-slate-300">All Theaters (${state.survivors.length})</button>`,
        ...theaters.map(t => `<button type="button" data-th="${esc(t)}" class="cat-pill pill-btn px-3 py-1.5 text-xs font-semibold rounded-full border border-slate-300 bg-white text-slate-700 hover:bg-slate-50">${esc(theaterLabel(t))} (${counts[t]})</button>`)
      ].join('');

      document.querySelectorAll('.cat-pill').forEach(btn => {
        btn.addEventListener('click', () => {
          document.querySelectorAll('.cat-pill').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          state.activeTheater = btn.dataset.th;
          applyCatalogFilter();
        });
      });

      const morphs = [...new Set(state.survivors.map(c => c.morphology))].sort();
      $('catalogMorphFilter').innerHTML = `<option value="ALL">All Morphologies</option>` + morphs.map(m => `<option value="${esc(m)}">${esc(morphInfo(m).label)}</option>`).join('');
      $('plateTheaterFilter').innerHTML = `<option value="ALL">All Theaters (${state.survivors.length})</option>` + theaters.map(t => `<option value="${esc(t)}">${esc(theaterLabel(t))} (${counts[t]})</option>`).join('');

      ['catalogSearch', 'catalogMorphFilter', 'catalogSort', 'catalogCanopyOnly'].forEach(id => {
        $(id).addEventListener(id === 'catalogSearch' ? 'input' : 'change', applyCatalogFilter);
      });
      $('plateTheaterFilter').addEventListener('change', renderPlates);
    }

    function applyCatalogFilter() {
      const q = $('catalogSearch').value.trim().toLowerCase();
      const morph = $('catalogMorphFilter').value;
      const canopyOnly = $('catalogCanopyOnly').checked;
      const sortBy = $('catalogSort').value;

      let rows = state.survivors.filter(c => {
        if (state.activeTheater !== 'ALL' && c.theater !== state.activeTheater) return false;
        if (morph !== 'ALL' && c.morphology !== morph) return false;
        if (canopyOnly && !c.canopy_occluded) return false;
        if (q) {
          const hay = `${c.candidate_id} ${c.theater} ${c.country} ${c.region} ${c.morphology} ${c.redteam_reason}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      rows.sort((a, b) => {
        if (sortBy === 'prob_desc') return (b.scores?.raw_log_bf ?? -99) - (a.scores?.raw_log_bf ?? -99);
        if (sortBy === 'relief_desc') return (b.relief_amplitude_cm ?? 0) - (a.relief_amplitude_cm ?? 0);
        if (sortBy === 'size_desc') return (b.diameter_or_length_m ?? 0) - (a.diameter_or_length_m ?? 0);
        return String(a.candidate_id).localeCompare(String(b.candidate_id));
      });

      state.filtered = rows;
      $('catalogCountLabel').textContent = `Showing ${rows.length} of ${state.survivors.length} Ironclad Uncharted Candidates`;

      if (!rows.length) {
        $('catalogTbody').innerHTML = `<tr><td colspan="10" class="py-8 text-center text-slate-400">No candidates match the current filter criteria.</td></tr>`;
        return;
      }

      $('catalogTbody').innerHTML = rows.map(c => {
        const mi = morphInfo(c.morphology);
        const prob = c.scores?.posterior_prob !== undefined ? `${(c.scores.posterior_prob * 100).toFixed(1)}%` : '—';
        return `
          <tr class="hover:bg-teal-50/40 cursor-pointer transition" onclick="window.__openDrawer('${esc(c.candidate_id)}')">
            <td class="py-2.5 px-3 font-mono-data font-bold text-[#0f2236] whitespace-nowrap">
              ${esc(c.candidate_id)}
              ${c.cleared_frozen_ironclad_gate === false ? `<span class="ml-1 inline-block px-1.5 py-0.5 text-[9px] rounded bg-amber-50 text-amber-900 border border-amber-300 font-sans font-bold" title="Cleared Frozen Provisional Gate (≥65.8%) + Visual Red-Team Verification; just below strict 76.5% Ironclad cutoff">Tier 2</span>` : `<span class="ml-1 inline-block px-1.5 py-0.5 text-[9px] rounded bg-teal-50 text-teal-900 border border-teal-200 font-sans font-bold">Tier 1</span>`}
              ${c.canopy_occluded ? `<span class="ml-1 inline-block px-1.5 py-0.5 text-[9px] rounded bg-emerald-50 text-emerald-800 border border-emerald-200 font-sans font-semibold">Canopy</span>` : ''}
            </td>
            <td class="py-2.5 px-3">
              <div class="font-semibold text-slate-800">${esc(c.region || c.country)}</div>
              <div class="text-[11px] text-slate-500">${esc(theaterLabel(c.theater))}</div>
            </td>
            <td class="py-2.5 px-3 whitespace-nowrap">
              <span class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-slate-800">
                <span class="w-2 h-2 rounded-full" style="background:${mi.color}"></span>${esc(mi.label)}
              </span>
            </td>
            <td class="py-2.5 px-3 font-mono-data text-slate-600 whitespace-nowrap" onclick="event.stopPropagation(); window.__flyToCandidate('${esc(c.candidate_id)}')">
              <span class="underline decoration-dotted hover:text-teal-800" title="Fly to map">${fmtNum(c.lat, 5)}, ${fmtNum(c.lon, 5)}</span>
            </td>
            <td class="py-2.5 px-3 text-right font-mono-data text-slate-700">${fmtNum(c.diameter_or_length_m, 1)}</td>
            <td class="py-2.5 px-3 text-right font-mono-data text-slate-700">${c.relief_amplitude_cm != null ? fmtNum(c.relief_amplitude_cm, 0) + ' cm' : 'Optical'}</td>
            <td class="py-2.5 px-3 text-right font-mono-data font-bold text-[#102a43]">${fmtNum(c.scores?.raw_log_bf, 2)}</td>
            <td class="py-2.5 px-3 text-right font-mono-data font-semibold text-teal-800">${prob}</td>
            <td class="py-2.5 px-3 text-slate-600 whitespace-nowrap">${esc(nearestRegistryStr(c.registry_vetting))}</td>
            <td class="py-2.5 px-3 text-right whitespace-nowrap">
              <button type="button" class="px-2.5 py-1 rounded bg-slate-100 hover:bg-[#102a43] hover:text-white text-slate-800 font-semibold text-[11px] transition">Dossier →</button>
            </td>
          </tr>
        `;
      }).join('');
    }

    // Drawer
    window.__openDrawer = (id) => {
      const c = state.survivors.find(x => x.candidate_id === id);
      if (!c) return;
      const mi = morphInfo(c.morphology);
      const plateSrc = normalizePlateSrc(c.plate_path);
      const sc = c.scores || {};
      const rv = c.registry_vetting || {};

      $('drawerSub').textContent = `${theaterLabel(c.theater)} · ${c.country || ''}`;
      $('drawerTitle').textContent = `${c.candidate_id} — ${mi.label}`;

      const famBar = (label, val, max = 12, color = 'bg-teal-700') => {
        const v = Number(val ?? 0);
        const pct = Math.max(0, Math.min(100, (v / max) * 100));
        return `
          <div>
            <div class="flex justify-between text-xs mb-1"><span class="font-medium text-slate-700">${label}</span><span class="font-mono-data font-semibold text-slate-900">${fmtNum(v, 2)}</span></div>
            <div class="w-full h-2 rounded-full bg-slate-100 overflow-hidden"><div class="h-full ${color}" style="width:${pct}%"></div></div>
          </div>
        `;
      };

      $('drawerBody').innerHTML = `
        <div class="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
          <div class="flex flex-wrap items-center gap-2 font-mono-data text-xs text-slate-600">
            <span>WGS84: <strong>${fmtNum(c.lat, 6)}, ${fmtNum(c.lon, 6)}</strong></span>
            <button type="button" onclick="window.__copyCoords('${fmtNum(c.lat, 6)}, ${fmtNum(c.lon, 6)}', this)" class="px-2 py-0.5 rounded border border-slate-300 bg-slate-50 hover:bg-slate-100 text-[10px] font-sans font-semibold text-slate-700 transition">Copy</button>
            <span class="text-slate-400">·</span>
            <span class="font-sans">${esc(c.region || '')}</span>
          </div>
          <span class="px-2.5 py-0.5 rounded-full text-xs font-bold bg-teal-50 text-teal-900 border border-teal-200">${esc(c.redteam_status || 'IRONCLAD_SURVIVOR')}</span>
        </div>
        ${plateSrc ? `<div class="space-y-1.5"><img src="${esc(plateSrc)}" alt="${esc(c.candidate_id)} forensic plate" class="w-full rounded-lg border border-slate-200 plate-img" onclick="window.__openLightboxBySrc('${esc(plateSrc)}')" /><div class="text-[11px] text-slate-500 text-right">Click plate to zoom full-resolution</div></div>` : ''}
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
          <div class="p-3 rounded-lg bg-slate-50 border border-slate-200"><div class="text-[10px] font-bold uppercase text-slate-400">Length / Diam</div><div class="font-mono-data text-base font-bold text-[#0f2236]">${fmtNum(c.diameter_or_length_m, 1)} m</div></div>
          <div class="p-3 rounded-lg bg-slate-50 border border-slate-200"><div class="text-[10px] font-bold uppercase text-slate-400">Width</div><div class="font-mono-data text-base font-bold text-[#0f2236]">${fmtNum(c.width_m, 1)} m</div></div>
          <div class="p-3 rounded-lg bg-slate-50 border border-slate-200"><div class="text-[10px] font-bold uppercase text-slate-400">Relief Amp</div><div class="font-mono-data text-base font-bold text-[#0f2236]">${c.relief_amplitude_cm != null ? fmtNum(c.relief_amplitude_cm, 1) + ' cm' : 'Optical'}</div></div>
          <div class="p-3 rounded-lg bg-teal-50 border border-teal-200"><div class="text-[10px] font-bold uppercase text-teal-700">Posterior P</div><div class="font-mono-data text-base font-bold text-teal-900">${sc.posterior_prob !== undefined ? (sc.posterior_prob * 100).toFixed(1) + '%' : '—'}</div></div>
        </div>
        <div class="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2.5">
          <div class="flex items-center justify-between"><h4 class="text-xs font-bold uppercase tracking-wider text-slate-700">4-Family Bayesian Evidence</h4><span class="font-mono-data text-xs font-bold text-[#102a43]">Raw log BF = ${fmtNum(sc.raw_log_bf, 2)}</span></div>
          ${famBar('Family A — Bare-Earth LiDAR Micro-Topography', sc.family_a_lidar_bf, 15, 'bg-[#102a43]')}
          ${famBar('Family B — Multi-Temporal Sentinel-2 Cropmark/Soilmark', sc.family_b_cropmark_bf, 8, 'bg-teal-700')}
          ${famBar('Family C — Sentinel-1 SAR & High-Res Optical', sc.family_c_sar_optical_bf, 8, 'bg-amber-600')}
          ${famBar('Family D — Archaeological Context & Novelty', sc.family_d_context_bf, 5, 'bg-indigo-700')}
          <div class="flex flex-wrap gap-3 pt-1 text-[11px] font-mono-data text-slate-600">
            <span>SNR: ${fmtNum(sc.snr_sigma, 2)}σ</span>
            <span>Geom Match: ${fmtNum(sc.radial_or_ortho_score, 3)}</span>
            <span>Sensors: ${(c.data_sources || []).join(', ')}</span>
          </div>
        </div>
        <div class="p-4 rounded-xl bg-white border border-slate-200 space-y-2">
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-700">Registry Exclusion &amp; Visual Red-Team Assessment</h4>
          <div class="grid grid-cols-2 gap-2 text-xs">
            <div><span class="text-slate-500">Novelty Gate:</span> <strong class="text-teal-800">${esc(rv.novelty_status || 'UNCHARTED_CANDIDATE')}</strong></div>
            <div><span class="text-slate-500">OSM Modern Kill:</span> <strong>${rv.osm_modern_kill ? 'YES' : 'None (Clear)'}</strong></div>
            <div><span class="text-slate-500">Nearest NHLE:</span> <span class="font-mono-data">${rv.nhle_nearest_m != null ? Math.round(rv.nhle_nearest_m) + ' m' : 'N/A'}</span></div>
            <div><span class="text-slate-500">Nearest NRHP:</span> <span class="font-mono-data">${rv.nrhp_nearest_m != null ? Math.round(rv.nrhp_nearest_m) + ' m' : 'N/A'}</span></div>
            <div><span class="text-slate-500">Nearest Wikidata:</span> <span class="font-mono-data">${rv.wikidata_nearest_m != null ? Math.round(rv.wikidata_nearest_m) + ' m' : 'Clear'}</span></div>
            <div><span class="text-slate-500">Nearest OSM Historic:</span> <span class="font-mono-data">${rv.osm_historic_nearest_m != null ? Math.round(rv.osm_historic_nearest_m) + ' m' : 'Clear'}</span></div>
          </div>
          <div class="pt-2 border-t border-slate-100 text-xs text-slate-700 leading-relaxed">
            <strong class="text-slate-900">Visual Audit Assessment:</strong> ${esc(c.redteam_reason || 'Passed 6-panel forensic plate inspection.')}
          </div>
        </div>
        <div class="space-y-2">
          <div class="text-xs font-bold uppercase tracking-wider text-slate-600">Independent External Satellite &amp; LiDAR Verification</div>
          <div class="flex flex-wrap gap-1.5">${externalLinksHtml(c)}</div>
        </div>
      `;

      $('candidateDrawer').classList.remove('hidden');
      document.body.style.overflow = 'hidden';
    };

    function closeDrawer() {
      $('candidateDrawer').classList.add('hidden');
      document.body.style.overflow = '';
    }
    $('drawerClose').addEventListener('click', closeDrawer);
    $('drawerBackdrop').addEventListener('click', closeDrawer);
    window.__copyCoords = (txt, btn) => {
      const done = () => {
        if (!btn) return;
        const orig = btn.textContent;
        btn.textContent = 'Copied ✓';
        btn.classList.add('bg-teal-50', 'border-teal-300', 'text-teal-800');
        setTimeout(() => {
          btn.textContent = orig;
          btn.classList.remove('bg-teal-50', 'border-teal-300', 'text-teal-800');
        }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(done).catch(done);
      } else {
        const ta = document.createElement('textarea');
        ta.value = txt;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand('copy'); } catch (e) {}
        document.body.removeChild(ta);
        done();
      }
    };
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !$('candidateDrawer').classList.contains('hidden')) closeDrawer();
    });

    // Plates & Lightbox
    function renderPlates() {
      const masterPlates = state.data?.master_plates || [];
      const lbItems = [];

      if (masterPlates.length) {
        $('masterPlatesBlock').classList.remove('hidden');
        $('masterPlatesGrid').innerHTML = masterPlates.map(mp => {
          const src = normalizePlateSrc(mp.path);
          const idx = lbItems.length;
          lbItems.push({ src, caption: `${mp.title || theaterLabel(mp.theater)} — ${mp.subtitle || 'Master Overview Plate'}` });
          return `
            <div class="editorial-card overflow-hidden flex flex-col">
              <div class="bg-slate-900 overflow-hidden aspect-[16/10]">
                <img src="${esc(src)}" alt="${esc(mp.title)}" loading="lazy" class="w-full h-full object-cover plate-img" onclick="window.__openLightbox(${idx})" />
              </div>
              <div class="p-3 flex items-center justify-between gap-2">
                <div>
                  <div class="text-xs font-bold text-[#0f2236]">${esc(mp.title || theaterLabel(mp.theater))}</div>
                  <div class="text-[11px] text-slate-500">${esc(mp.subtitle || '')}</div>
                </div>
                <button type="button" onclick="window.__openLightbox(${idx})" class="text-[11px] font-semibold text-teal-800 hover:underline">Zoom ↗</button>
              </div>
            </div>
          `;
        }).join('');
      }

      const thFilter = $('plateTheaterFilter').value;
      const shown = state.survivors.filter(c => (thFilter === 'ALL' || c.theater === thFilter) && c.plate_path);
      $('candidatePlatesGrid').innerHTML = shown.map(c => {
        const src = normalizePlateSrc(c.plate_path);
        const mi = morphInfo(c.morphology);
        const idx = lbItems.length;
        lbItems.push({
          src,
          caption: `${c.candidate_id} · ${mi.label} · ${c.region || c.country} (${fmtNum(c.lat, 5)}, ${fmtNum(c.lon, 5)}) · Raw log BF ${fmtNum(c.scores?.raw_log_bf, 2)} (P=${((c.scores?.posterior_prob || 0) * 100).toFixed(1)}%)`
        });
        return `
          <div class="rounded-xl border border-[#e2dfd7] bg-white overflow-hidden flex flex-col">
            <div class="bg-slate-900 overflow-hidden aspect-[16/11]">
              <img src="${esc(src)}" alt="${esc(c.candidate_id)} evidence plate" loading="lazy" class="w-full h-full object-cover plate-img" onclick="window.__openLightbox(${idx})" />
            </div>
            <div class="p-3 space-y-1.5 flex-1 flex flex-col justify-between">
              <div>
                <div class="flex items-center justify-between gap-2">
                  <span class="font-mono-data text-xs font-bold text-[#0f2236]">${esc(c.candidate_id)}</span>
                  <span class="font-mono-data text-[11px] font-bold text-teal-800">BF ${fmtNum(c.scores?.raw_log_bf, 1)} · ${((c.scores?.posterior_prob || 0) * 100).toFixed(0)}%</span>
                </div>
                <div class="text-xs font-medium text-slate-700">${esc(mi.label)} · ${esc(c.region || c.country)}</div>
                <div class="text-[11px] font-mono-data text-slate-500">${fmtNum(c.diameter_or_length_m, 1)}m · ${c.relief_amplitude_cm != null ? fmtNum(c.relief_amplitude_cm, 0) + 'cm relief' : 'Optical/SAR'}</div>
              </div>
              <div class="flex items-center justify-between pt-2 border-t border-slate-100 text-[11px]">
                <button type="button" onclick="window.__openLightbox(${idx})" class="font-semibold text-teal-800 hover:underline">Inspect Plate</button>
                <button type="button" onclick="window.__openDrawer('${esc(c.candidate_id)}')" class="font-semibold text-[#102a43] hover:underline">Full Dossier →</button>
              </div>
            </div>
          </div>
        `;
      }).join('');
      state.lightboxItems = lbItems;
    }

    function showLightbox(idx) {
      if (!state.lightboxItems.length) return;
      state.lightboxIdx = (idx + state.lightboxItems.length) % state.lightboxItems.length;
      const item = state.lightboxItems[state.lightboxIdx];
      $('lbImg').src = item.src;
      $('lbCaption').textContent = item.caption;
      $('lbDownload').href = item.src;
      $('plateLightbox').classList.remove('hidden');
      document.body.style.overflow = 'hidden';
    }
    window.__openLightbox = (idx) => showLightbox(idx);
    window.__openLightboxBySrc = (src) => {
      const idx = state.lightboxItems.findIndex(x => x.src === src);
      if (idx >= 0) showLightbox(idx);
      else {
        $('lbImg').src = src;
        $('lbCaption').textContent = src.split('/').pop();
        $('lbDownload').href = src;
        $('plateLightbox').classList.remove('hidden');
        document.body.style.overflow = 'hidden';
      }
    };
    function closeLightbox() {
      $('plateLightbox').classList.add('hidden');
      if ($('candidateDrawer').classList.contains('hidden')) document.body.style.overflow = '';
    }
    $('lbClose').addEventListener('click', closeLightbox);
    $('lbPrev').addEventListener('click', () => showLightbox(state.lightboxIdx - 1));
    $('lbNext').addEventListener('click', () => showLightbox(state.lightboxIdx + 1));
    $('plateLightbox').addEventListener('click', (e) => { if (e.target === $('plateLightbox')) closeLightbox(); });
    document.addEventListener('keydown', (e) => {
      if (!$('plateLightbox').classList.contains('hidden')) {
        if (e.key === 'Escape') closeLightbox();
        else if (e.key === 'ArrowLeft') showLightbox(state.lightboxIdx - 1);
        else if (e.key === 'ArrowRight') showLightbox(state.lightboxIdx + 1);
      } else if (!$('candidateDrawer').classList.contains('hidden') && e.key === 'Escape') {
        closeDrawer();
      }
    });

    // Red-Team Audit Table
    function renderRedTeam() {
      const q = $('rtSearch').value.trim().toLowerCase();
      const st = $('rtStatusFilter').value;
      const rows = state.auditLog.filter(r => {
        if (st !== 'ALL' && r.redteam_status !== st) return false;
        if (q) {
          const hay = `${r.candidate_id} ${r.theater} ${r.region} ${r.morphology} ${r.redteam_status} ${r.redteam_reason}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const m = state.data?.summary || {};
      $('redteamStatsBadge').textContent = `${fmtInt(m.redteam_kills_total)} killed · ${fmtInt(m.provisional_holds_total)} held · ${fmtNum(m.redteam_kill_rate_pct, 1)}% kill rate`;

      if (!rows.length) {
        $('rtTbody').innerHTML = `<tr><td colspan="7" class="py-6 text-center text-slate-400">No matching audit entries.</td></tr>`;
        return;
      }

      const statusBadge = (s) => {
        if (s === 'PROVISIONAL_HOLD') return 'bg-amber-50 text-amber-900 border-amber-200';
        if (s === 'KILLED_KNOWN') return 'bg-indigo-50 text-indigo-900 border-indigo-200';
        return 'bg-red-50 text-red-900 border-red-200';
      };

      $('rtTbody').innerHTML = rows.map(r => `
        <tr class="hover:bg-slate-50">
          <td class="py-2 px-3 font-mono-data font-semibold text-slate-800 whitespace-nowrap">${esc(r.candidate_id)}</td>
          <td class="py-2 px-3 text-slate-700">${esc(r.region || r.country)}<div class="text-[10px] text-slate-400">${esc(theaterLabel(r.theater))}</div></td>
          <td class="py-2 px-3 font-mono-data text-slate-500 whitespace-nowrap">${fmtNum(r.lat, 4)}, ${fmtNum(r.lon, 4)}</td>
          <td class="py-2 px-3 text-slate-600">${esc(morphInfo(r.morphology).label)}</td>
          <td class="py-2 px-3 text-right font-mono-data">${fmtNum(r.scores?.raw_log_bf, 1)}</td>
          <td class="py-2 px-3 whitespace-nowrap"><span class="px-2 py-0.5 rounded border text-[10px] font-bold ${statusBadge(r.redteam_status)}">${esc(r.redteam_status)}</span></td>
          <td class="py-2 px-3 text-slate-600 max-w-md">${esc(r.redteam_reason)}</td>
        </tr>
      `).join('');
    }
    $('rtSearch').addEventListener('input', renderRedTeam);
    $('rtStatusFilter').addEventListener('change', renderRedTeam);

    // Filtered Client-Side Exports
    function downloadBlob(content, filename, mime) {
      const blob = new Blob([content], { type: mime });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(a.href), 1500);
    }
    $('btnExportCsv').addEventListener('click', () => {
      const hdr = ['candidate_id','tier','cleared_frozen_ironclad_gate','theater','country','region','lat','lon','morphology','diameter_or_length_m','width_m','detector_template_m','relief_amplitude_cm','canopy_occluded','raw_log_bf','posterior_prob','redteam_status'];
      const escCsv = v => `"${String(v ?? '').replace(/"/g, '""')}"`;
      const lines = [hdr.join(','), ...state.filtered.map(c => [
        c.candidate_id, c.tier || 'TIER_1_IRONCLAD', c.cleared_frozen_ironclad_gate !== false, c.theater, c.country, c.region, c.lat, c.lon, c.morphology,
        c.diameter_or_length_m, c.width_m, c.detector_template_m, c.relief_amplitude_cm, c.canopy_occluded,
        c.scores?.raw_log_bf, c.scores?.posterior_prob, c.redteam_status
      ].map(escCsv).join(','))];
      downloadBlob(lines.join('\n'), 'chthonos_v2_2_filtered_catalog.csv', 'text/csv;charset=utf-8;');
    });
    $('btnExportGeoJson').addEventListener('click', () => {
      const fc = {
        type: 'FeatureCollection',
        features: state.filtered.map(c => ({
          type: 'Feature',
          geometry: { type: 'Point', coordinates: [Number(c.lon), Number(c.lat)] },
          properties: { candidate_id: c.candidate_id, theater: c.theater, region: c.region, morphology: c.morphology, raw_log_bf: c.scores?.raw_log_bf, posterior_prob: c.scores?.posterior_prob }
        }))
      };
      downloadBlob(JSON.stringify(fc, null, 2), 'chthonos_v2_filtered_catalog.geojson', 'application/geo+json');
    });
    $('btnExportKml').addEventListener('click', () => {
      const pms = state.filtered.map(c => `<Placemark><name>${esc(c.candidate_id)}</name><description>${esc(c.morphology)} - ${esc(c.region)}</description><Point><coordinates>${c.lon},${c.lat},0</coordinates></Point></Placemark>`).join('');
      const kml = `<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>CHTHONOS v6.6 Filtered</name>${pms}</Document></kml>`;
      downloadBlob(kml, 'chthonos_v2_filtered_catalog.kml', 'application/vnd.google-earth.kml+xml');
    });

    // Boot
    (async () => {
      const d = await loadPortalData();
      if (!d) return;
      state.data = d;
      state.survivors = d.survivors || [];
      state.auditLog = d.audit_log || [];
      renderKpis(d);
      renderSimpleGuide(d);
      renderMapPins();
      initCatalogControls();
      applyCatalogFilter();
      renderPlates();
      renderRedTeam();
      renderOutreach(d);
    })();
  })();
  </script>
</body>
</html>
"""


def build_index_html(portal_data: Dict[str, Any]) -> Path:
    embedded_json = json.dumps(portal_data, separators=(",", ":"), ensure_ascii=False)
    # Prevent accidental </script> termination inside JSON
    embedded_json = embedded_json.replace("</", "<\\/")
    html_out = PORTAL_HTML_TEMPLATE.replace("__EMBEDDED_DATA_JSON__", embedded_json)
    out_path = DOCS_DIR / "index.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_out)
    (DOCS_DIR / ".nojekyll").touch()
    return out_path


def run_integrity_assertions(portal_data: Dict[str, Any], pdf_path: Path) -> None:
    print("Running CHTHONOS v6.6 Portal / Data / Asset Integrity Assertions...")

    survivors = portal_data["survivors"]
    assert len(survivors) >= 39, f"Expected >= 39 survivors, got {len(survivors)}"
    assert all(s.get("tier") is not None for s in survivors), "Found survivor with tier=None!"
    assert len(portal_data["audit_log"]) >= 530, f"Expected >= 530 audit_log records, got {len(portal_data['audit_log'])}"
    assert portal_data["summary"]["theaters_count"] >= 19, f"Expected >= 19 theaters, got {portal_data['summary']['theaters_count']}"
    assert len(portal_data["theater_breakdown"]) >= 13, f"Expected >= 13 theater_breakdown entries, got {len(portal_data['theater_breakdown'])}"
    v = portal_data["validation"]
    assert len(v.get("controls") or []) == 140, f"Expected 140 blind validation controls, got {len(v.get('controls') or [])}"
    assert (v.get("tp"), v.get("fn"), v.get("fp"), v.get("tn")) == (40, 29, 4, 67), "140-site TP/FN/FP/TN mismatch"

    # 1. Verify JSON / CSV / GeoJSON / KML parity
    cat_json = load_json(DOCS_DATA / "chthonos_ironclad_catalog.json")
    assert len(cat_json["candidates"]) == len(survivors)

    gj = load_json(DOCS_DATA / "chthonos_ironclad_catalog.geojson")
    assert gj["type"] == "FeatureCollection"
    assert len(gj["features"]) == len(survivors)

    with open(DOCS_DATA / "chthonos_ironclad_catalog.csv", "r", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    assert len(csv_rows) == len(survivors)

    kml_text = (DOCS_DATA / "chthonos_ironclad_catalog.kml").read_text(encoding="utf-8")
    ET.fromstring(kml_text)
    assert kml_text.count("<Placemark>") == len(survivors)

    # 2. Verify every candidate plate & master plate exists and is non-empty
    seen_ids = set()
    for s in survivors:
        cid = s["candidate_id"]
        assert cid not in seen_ids, f"Duplicate ID: {cid}"
        seen_ids.add(cid)
        p = PROJECT_ROOT / s["plate_path"]
        assert p.exists() and p.stat().st_size > 10_000, f"Broken/missing plate: {p}"

    for mp in portal_data["master_plates"]:
        p = PROJECT_ROOT / mp["path"]
        assert p.exists() and p.stat().st_size > 10_000, f"Broken/missing master plate: {p}"

    # 3. Verify docs/index.html structure
    html_text = (DOCS_DIR / "index.html").read_text(encoding="utf-8")
    assert "__EMBEDDED_DATA_JSON__" not in html_text
    for required_snippet in [
        "CHTHONOS_v6_6_Discovery_Dossier.pdf",
        "chthonos_blind_validation_140.csv",
        "1. Simple Guide",
        "2. Interactive Map",
        "3. Evidence Plates",
        "4. Scientific Validation",
        "window.CHTHONOS_EMBEDDED_DATA =",
    ]:
        assert required_snippet in html_text, f"Missing in docs/index.html: {required_snippet}"

    # 4. Verify PDF dossier exists & starts with %PDF-
    assert pdf_path.exists() and pdf_path.stat().st_size > 50_000, f"PDF missing or too small: {pdf_path}"
    with open(pdf_path, "rb") as f:
        hdr = f.read(5)
    assert hdr == b"%PDF-", f"Invalid PDF header: {hdr!r}"

    # 5. Verify researcher_directory.json has all 10 theaters
    rdir = load_json(OUTREACH_DIR / "researcher_directory.json")
    assert len(rdir["theaters"]) >= 10, f"Expected >= 10 outreach theaters, got {len(rdir['theaters'])}"

    print(
        f"ALL INTEGRITY ASSERTIONS PASSED! "
        f"Survivors={len(survivors)}, AuditNonSurv={len(portal_data['audit_log'])}, "
        f"MasterPlates={len(portal_data['master_plates'])}, "
        f"Area={portal_data['summary']['total_area_km2']} km2, "
        f"PDF={pdf_path.stat().st_size / 1024:.1f} KB"
    )


def main() -> None:
    portal_data = build_portal_data()
    build_index_html(portal_data)

    # Import and run PDF dossier builder
    sys.path.insert(0, str(PROJECT_ROOT))
    from src.build_pdf_dossier import build_pdf

    pdf_path = build_pdf()
    # Keep legacy v3.2, v3.1 and v2 PDF filenames synced so zero legacy links 404
    for legacy_name in ("CHTHONOS_v3_2_Discovery_Dossier.pdf", "CHTHONOS_v3_1_Discovery_Dossier.pdf", "CHTHONOS_v2_Discovery_Dossier.pdf"):
        legacy_path = DOCS_DATA / legacy_name
        if legacy_path.resolve() != pdf_path.resolve():
            shutil.copy2(pdf_path, legacy_path)
    run_integrity_assertions(portal_data, pdf_path)


if __name__ == "__main__":
    main()
