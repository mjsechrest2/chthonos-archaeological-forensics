"""Apply 100% visual Red-Team verdicts for MENA Wave 23A (CHT-MENA-2201..2232),
write data/processed/v45_mena_wave23a_verdicts.json, update candidates JSON/CSV,
and re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.sweeps.v45_mena_wave23a_sweep import (
    DATA_DIR,
    IRONCLAD_MIN_BF,
    IRONCLAD_MIN_PROB,
    IRONCLAD_MIN_SNR,
    IRONCLAD_MIN_SYM,
    OUT_CANDS_CSV,
    OUT_CANDS_JSON,
    OUT_STATS_JSON,
    PLATES_DIR,
    WAVE_TAG,
    _in_partition,
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v45_mena_wave23a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2201": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SILT_PATCHES",
        "note": "Natural bright pale silt patches/mounds surrounded by diffuse basalt cobbles on Burqu Basalt East; zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-2202": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_KNOLL_AND_MODERN_TRACKS",
        "note": "Natural fractured basalt/caliche knoll with straight modern double-track vehicle road crossing the bottom edge (Wadi Rajil East); zero coherent dry-stone architecture.",
    },
    "CHT-MENA-2203": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_AND_ROAD",
        "note": "Textbook modern walled agricultural/residential compound with straight perimeter walls, tree rows, modern rectangular buildings, and graded access road (Burqu Basalt East).",
    },
    "CHT-MENA-2204": {
        "status": "KILLED",
        "category": "MODERN_ORCHARD_PLANTATION",
        "note": "Textbook modern olive/tree orchard plantation with perfectly regular gridded rows and an irrigation canal along the north edge (Burqu Basalt East).",
    },
    "CHT-MENA-2205": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Spoked-Wheel Honeycomb Basalt Enclosure Complex",
        "length_m": 130.0,
        "width_m": 65.0,
        "note": "Extraordinary museum-grade prehistoric basalt dry-stone spoked-wheel and honeycomb enclosure complex on North Wadi Qattafi basalt plain (~130x65m overall N-S complex span: dead-center ~60m circular spoked wheel with thick black basalt outer wall and 6-7 crisp interlocking bright-floored chambers, flanked by an attached NW circular stone ring chain and a crisp ~40x36m southern multi-cell circular enclosure). Zero modern roads or vehicle tracks crossing any structure in Panel 4 natural-color view; relief=34.7cm.",
    },
    "CHT-MENA-2206": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural dendritic/scalloped dark basalt rim meeting a smooth bright pale silt/qa basin (Burqu Basalt East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2207": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Bright pale circular silt blowout dead-center crossed directly by a razor-straight diagonal NW-SE modern vehicle track (Wadi Rajil East); zero coherent dry-stone enclosure walls at center.",
    },
    "CHT-MENA-2208": {
        "status": "KILLED",
        "category": "MODERN_TRACK_INTERSECTION_AND_DARK_MOUND",
        "note": "Dark circular mound/pit/bush cluster sitting directly in a pale silt/qa flat crisscrossed by multiple razor-straight modern vehicle tracks (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2209": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_KNOLL_AND_SILT_BLOWOUT",
        "note": "Diffuse pale silt blowout / shallow mound with a dark basalt halo and tiny scrub dots on Wadi Rajil East; zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-2210": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB",
        "note": "Line of natural dark desert scrub bushes/trees along the edge of a pale silt/sand flat (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2211": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE_AND_MODERN_ROAD",
        "note": "Natural bright pale silt/qa shoreline lapping against a dark basalt rise with a razor-straight modern graded road slicing SW-NE just south of center (Burqu Basalt East).",
    },
    "CHT-MENA-2212": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_TRACK_INTERSECTION",
        "note": "Textbook straight modern graded road/embankment slicing NNW-SSE directly through the crosshair, intersected by a dirt cross-track (Burqu Basalt East).",
    },
    "CHT-MENA-2213": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_NEXT_TO_MODERN_TRACKS",
        "note": "Strict red-team kill: real prehistoric ovoid basalt ring (~24x18m) dead-center (with larger prehistoric rings to SW and NW), but multiple sharp pale modern vehicle tracks run directly past ~25m east and ~100m east.",
    },
    "CHT-MENA-2214": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural dendritic/scalloped dark basalt rim meeting a smooth bright pale silt/qa basin (Burqu Basalt East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2215": {
        "status": "KILLED",
        "category": "MODERN_TRACK_DISTURBANCE_AND_QA_EDGE",
        "note": "Diffuse dark basalt/qa edge with multiple curved modern vehicle tracks/berms along the west and northwest edges (Wadi Rajil East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2216": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Honeycomb Basalt Enclosure Complex",
        "length_m": 85.0,
        "width_m": 45.0,
        "note": "Crisp prehistoric basalt dry-stone honeycomb / multi-cell enclosure complex on Wadi Rajil North basalt plain (~85x45m NW-SE cluster of ~10-12 razor-sharp interlocking bright-floored polygonal/circular chambers with thick black basalt walls), bordering a smooth curving natural pale silt wadi band on its SW flank. Zero modern roads or vehicle tracks crossing any structure in Panel 4 natural-color view; relief=15.6cm.",
    },
    "CHT-MENA-2217": {
        "status": "KILLED",
        "category": "NATURAL_DARK_BUSH_OR_PIT_AND_MODERN_ROAD",
        "note": "Single solid dark amorphous blob/pit sitting on a pale silt/qa plain with a curved modern dirt vehicle road sweeping ~60m north (Wisad Pools East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2218": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Multi-Cell Basalt Ring Enclosure",
        "length_m": 38.0,
        "width_m": 34.0,
        "note": "Textbook prehistoric basalt dry-stone multi-cell circular ring enclosure dead-center on Wadi Rajil East (~38x34m overall cluster of interlocking bright-floored circular/ovoid stone cells with thick black basalt walls; central ring ~16x14m). Zero modern roads or vehicle tracks anywhere in Panel 1 or 4; relief=14.8cm.",
    },
    "CHT-MENA-2219": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_BISECTED_BY_LINEAR_TRACK",
        "note": "Strict red-team kill: real prehistoric double-cell basalt ring (~44x24m N-S, same tile as CHT-MENA-2216), but a crisp narrow bright linear track/footpath runs NE directly from the upper margin of the cluster.",
    },
    "CHT-MENA-2220": {
        "status": "KILLED",
        "category": "AMBIGUOUS_RECTILINEAR_FOOTINGS_POSSIBLY_MODERN",
        "note": "Strict red-team kill: faint grid of rectilinear wall footings on a pale silt/basalt margin on Wadi Rajil East; ambiguous modern/recent ruined compound vs eroded structure.",
    },
    "CHT-MENA-2221": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_AND_QA_EDGE",
        "note": "Diffuse bright pale silt/sand blowout streaking SW-NE against a dark basalt plain (Wisad Pools East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2222": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_KNOLL_IN_QA",
        "note": "Single fuzzy circular dark basalt cobble/bush patch sitting in a smooth bright pale silt/qa pan (Wadi Rajil East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2223": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Ring & Honeycomb Enclosure Complex",
        "length_m": 85.0,
        "width_m": 45.0,
        "note": "Crisp prehistoric basalt dry-stone enclosure complex on Wadi Rajil North (~85x45m overall span: dead-center razor-sharp ovoid bright-floored basalt ring ~24x19m paired immediately south with a dense ~15-cell honeycomb cluster of interlocking stone chambers), bordering a smooth curving natural sandy wadi channel to the north. Zero modern roads or vehicle tracks crossing any structure in Panel 4 natural-color view; relief=23.1cm.",
    },
    "CHT-MENA-2224": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Twin Honeycomb Basalt Enclosure Complex",
        "length_m": 115.0,
        "width_m": 55.0,
        "note": "Museum-grade prehistoric basalt dry-stone twin honeycomb enclosure complex perched on a dark basalt peninsula overlooking a bright pale silt/qa basin (Wisad Pools East, ~115x55m overall NW-SE span: dead-center razor-sharp ~7-cell cluster ~38x34m paired with a second crisp multi-cell basalt cluster immediately NW ~75x45m). Zero modern roads or vehicle tracks anywhere in Panel 1 or 4; relief=8.1cm.",
    },
    "CHT-MENA-2225": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_OR_DISTURBED_PAD_AND_TRACK",
        "note": "Ambiguous bright rectangular/keyhole disturbed pad or modern ruin immediately south of a straight NW-SE track on Burqu Basalt East; zero prehistoric basalt dry-stone rings.",
    },
    "CHT-MENA-2226": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Desert Kite Head Enclosure with Corner Hides",
        "length_m": 170.0,
        "width_m": 110.0,
        "note": "Textbook prehistoric desert kite head enclosure on Wisad Pools East (~170x110m scalloped multi-lobed basalt dry-stone perimeter wall with distinct circular corner hides/hunting cells pinned at the vertices overlooking a bright pale silt basin). Zero modern roads or vehicle tracks crossing any structure in Panel 1 or 4 natural-color view; relief=10.5cm.",
    },
    "CHT-MENA-2227": {
        "status": "KILLED",
        "category": "MODERN_BUILDING_AND_CANAL",
        "note": "Textbook modern white rectangular building/pump house sitting directly beside a straight concrete/lined irrigation canal bend (Burqu Basalt East).",
    },
    "CHT-MENA-2228": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_AND_QA_EDGE",
        "note": "Diffuse pale silt blowout/wadi wash on Wisad Pools East; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2229": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Multi-Cell Honeycomb Basalt Enclosure Chain",
        "length_m": 105.0,
        "width_m": 42.0,
        "note": "Museum-grade prehistoric basalt dry-stone multi-cell honeycomb enclosure chain on Wadi Rajil East (~105x42m overall N-S span: dead-center razor-sharp trefoil/four-leaf cluster of interlocking bright-floored circular stone rings ~36x32m continuing north into a dense ~10-cell polygonal honeycomb basalt cluster ~55x36m). Zero modern roads or vehicle tracks anywhere in Panel 1 or 4; relief=15.9cm.",
    },
    "CHT-MENA-2230": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_SCRUB",
        "note": "Natural dark basalt/scrub drainage line winding NW-SE through pale silt plain (Wisad Pools East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2231": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural pale silt/qa fingers lapping against dark basalt cobble lobes (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2232": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_AND_DIFFUSE_OUTCROP",
        "note": "Fuzzy circular pale silt/outcrop ring with no crisp dry-stone basalt enclosure walls in Panel 4 (Wisad Pools East).",
    },
}


def main() -> None:
    cands: List[Dict[str, Any]] = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats: Dict[str, Any] = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))
    final_surv_path = DATA_DIR / "chthonos_final_survivors.json"
    existing_surv = json.loads(final_surv_path.read_text(encoding="utf-8"))
    if isinstance(existing_surv, dict):
        existing_list = (
            existing_surv.get("candidates", [])
            or existing_surv.get("survivors", [])
            or existing_surv.get("discoveries", [])
        )
    else:
        existing_list = existing_surv
    print(f"Loaded {len(existing_list)} existing discoveries from {final_surv_path.name}")

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        v = VERDICT_MAP[cid]
        is_surv = v["status"] == "IRONCLAD_SURVIVOR"

        # Verify locked spatial partition & Platt calibration gate
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 23A partition!"
        sc = c.get("scores", {}) or {}
        raw_bf = float(sc.get("raw_log_bf", c.get("raw_log_bf", 0.0)))
        platt_p = 1.0 / (1.0 + math.exp(-(0.15391 * raw_bf - 0.682045)))
        assert raw_bf >= IRONCLAD_MIN_BF, f"{cid} BF {raw_bf} < {IRONCLAD_MIN_BF}"
        assert platt_p >= IRONCLAD_MIN_PROB, f"{cid} Platt P {platt_p:.4f} < {IRONCLAD_MIN_PROB}"

        # Preserve original detector template dimension
        tmpl = float(c.get("detector_template_m", c.get("diameter_or_length_m", 18.0)))
        c["detector_template_m"] = tmpl
        c["redteam_status"] = v["status"]
        c["redteam_reason"] = v["note"]

        if is_surv:
            min_d = min(
                haversine_m(c["lat"], c["lon"], float(s["lat"]), float(s["lon"]))
                for s in existing_list
                if "lat" in s and "lon" in s
            )
            assert min_d >= 100.0, f"{cid} too close ({min_d:.1f}m) to existing discovery!"
            c["morphology"] = v["morphology"]
            c["archetype"] = v["morphology"]
            c["diameter_or_length_m"] = v["length_m"]
            c["diameter_m"] = v["length_m"]
            c["width_m"] = v["width_m"]
            # Re-render surviving Tier-1 plate with emerald verdict banner
            npz_path = PROJECT_ROOT / c["tile_npz_path"]
            plate_path = PLATES_DIR / f"{cid}.jpg"
            render_candidate_plate(c, npz_path, plate_path)
            print(
                f"  [RE-RENDERED EMERALD] {cid} -> {plate_path.name} "
                f"({v['length_m']}x{v['width_m']}m, min_disc_dist={min_d:.0f}m, BF={raw_bf:.3f}, P={platt_p:.4f})"
            )

        rec = {
            "candidate_id": cid,
            "redteam_status": v["status"],
            "tier": "TIER_1_IRONCLAD" if is_surv else "REJECTED",
            "kill_or_pass_category": v["category"],
            "verdict_note": v["note"],
            "lat": c["lat"],
            "lon": c["lon"],
            "country": c.get("country", "Jordan"),
            "region": c.get("region", ""),
            "zone_id": c.get("zone_id", ""),
            "morphology": c.get("morphology", ""),
            "diameter_or_length_m": c.get("diameter_or_length_m", tmpl),
            "width_m": c.get("width_m", tmpl),
            "detector_template_m": tmpl,
            "morphometry_auto": c.get("morphometry", {}),
            "scores": sc,
            "raw_log_bf": c.get("raw_log_bf", 0.0),
            "posterior_prob": c.get("posterior_prob", 0.0),
            "snr_sigma": c.get("snr_sigma", 0.0),
            "radial_or_ortho_score": c.get("radial_or_ortho_score", 0.0),
            "relief_amplitude_cm": c.get("relief_amplitude_cm", 0.0),
            "tile_npz_path": c.get("tile_npz_path", ""),
            "plate_path": c.get("plate_path", ""),
        }
        verdicts.append(rec)
        if is_surv:
            survivors.append(rec)

    OUT_CANDS_JSON.write_text(json.dumps(cands, indent=2), encoding="utf-8")

    csv_fields = [
        "candidate_id", "theater", "country", "region", "zone_id", "lat", "lon",
        "morphology", "diameter_or_length_m", "width_m", "detector_template_m",
        "snr_sigma", "radial_or_ortho_score", "mean_slope_deg", "patch_exg",
        "patch_rgb_std", "raw_log_bf", "posterior_prob", "redteam_status",
        "tile_npz_path", "plate_path",
    ]
    with OUT_CANDS_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        for c in cands:
            writer.writerow(c)

    payload = {
        "wave": WAVE_TAG,
        "theater": "MENA_ARID",
        "country": "Jordan",
        "corridor": "Harrat al-Sham North & East (Wadi Rajil North, Wadi Rajil East, North Wadi Qattafi, Wisad Pools East, Burqu Basalt East)",
        "spatial_partition": "lat >= 32.15 OR lon >= 37.55",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "frozen_gates": {
            "min_raw_log_bf": IRONCLAD_MIN_BF,
            "min_posterior_prob": IRONCLAD_MIN_PROB,
            "min_snr_sigma": IRONCLAD_MIN_SNR,
            "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
        },
        "tiles_screened": stats["tiles_ok"],
        "tiles_requested": stats["tiles_requested"],
        "area_km2": stats["area_km2"],
        "raw_detections": stats["raw_detections"],
        "passed_geom_slope_filter": stats["passed_geom_slope_filter"],
        "tier1_pool": stats["tier1_ironclad_pool"],
        "audited_count": len(verdicts),
        "killed_count": len(verdicts) - len(survivors),
        "survivor_count": len(survivors),
        "survival_rate_pct": round(100.0 * len(survivors) / max(1, len(verdicts)), 1),
        "survivors": survivors,
        "verdicts": verdicts,
    }
    OUT_VERDICTS_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\n[DONE] Audited={len(verdicts)}, Killed={payload['killed_count']}, Survivors={len(survivors)} ({payload['survival_rate_pct']}%)")
    print(f"       Saved {OUT_VERDICTS_JSON}")


if __name__ == "__main__":
    main()
