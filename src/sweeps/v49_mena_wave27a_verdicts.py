"""Apply 100% visual Red-Team verdicts for MENA Wave 27A (CHT-MENA-3001..3032),
write data/processed/v49_mena_wave27a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v49_mena_wave27a_sweep import (
    DATA_DIR,
    IRONCLAD_MIN_BF,
    IRONCLAD_MIN_PROB,
    IRONCLAD_MIN_SNR,
    IRONCLAD_MIN_SYM,
    OUT_CANDS_CSV,
    OUT_CANDS_JSON,
    OUT_STATS_JSON,
    PLATES_DIR,
    PLATT_A,
    PLATT_B,
    WAVE_TAG,
    _in_partition,
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v49_mena_wave27a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3001": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Wheel / Ringed Enclosure Complex",
        "length_m": 72.0,
        "width_m": 48.0,
        "note": "Museum-grade prehistoric basalt dry-stone multi-cell enclosure complex dead-on crosshair: central ~22x20m crisp circular-polygonal basalt chamber flanked by ~6-8 attached satellite stone cells spanning ~72x48m overall. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=23.4cm.",
    },
    "CHT-MENA-3002": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACKS",
        "note": "Bright irregular natural silt/caliche patch sliced by straight parallel NE-SW modern vehicle double-tracks (NE Harrat Basalt); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3003": {
        "status": "KILLED",
        "category": "NATURAL_SILT_DRAINAGE_FAN",
        "note": "Diffuse pale natural silt/drainage fan along basalt slope (Wadi Rajil East Core); zero crisp dry-stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-3004": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT_OUTCROP",
        "note": "Natural irregular pale silt/caliche pocket and rocky dark basalt ridge/drainage (NE Harrat Basalt); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-3005": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACKS",
        "note": "Diffuse bright pale silt pocket on dark basalt plain with faint straight modern tracks along the NW side (Wadi Rajil Core); zero crisp stone walls.",
    },
    "CHT-MENA-3006": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Twin-Cluster Multi-Cell Dry-Stone Enclosure Complex",
        "length_m": 75.0,
        "width_m": 40.0,
        "note": "Textbook prehistoric basalt dry-stone multi-cell enclosure complex: distinct north and south clusters of interlocking circular/polygonal dark stone chambers (~12-18m each) spanning ~75x40m overall on an elevated basalt terrace. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=14.1cm.",
    },
    "CHT-MENA-3007": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE_AND_TRACK",
        "note": "Natural pale qa/silt plain bordered by dark basalt slope with a razor-straight NW-SE modern vehicle double-track cutting directly along the edge (NE Harrat Basalt).",
    },
    "CHT-MENA-3008": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_BASALT_MOUND",
        "note": "Natural elongated silt/basalt mound with a razor-straight NNW-SSE modern vehicle double-track running immediately past its west flank (NE Harrat Basalt).",
    },
    "CHT-MENA-3009": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Circular Ringed Enclosure / Cairn Ring",
        "length_m": 20.0,
        "width_m": 18.0,
        "note": "Textbook standalone prehistoric basalt dry-stone ringed enclosure/cairn ring dead-on crosshair (~20x18m crisp dark stacked basalt ring wall enclosing a bright pale sandy interior pit with bright rubble collar). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=21.3cm.",
    },
    "CHT-MENA-3010": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACKS",
        "note": "Bright pale silt/caliche circular blowout with razor-straight N-S modern vehicle tracks running past the west edge (NE Harrat Basalt); zero dry-stone walls.",
    },
    "CHT-MENA-3011": {
        "status": "KILLED",
        "category": "NATURAL_SILT_DRAINAGE_PLAIN",
        "note": "Broad natural pale silt/drainage plain beside dark basalt slope (Wadi Rajil East Core); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3012": {
        "status": "KILLED",
        "category": "AMBIGUOUS_DIFFUSE_NATURAL_BASALT",
        "note": "Strict red-team kill: blurry low-contrast natural dark basalt depression surrounded by diffuse pale silt (Far East Basalt Core); lacks crisp stacked dry-stone walls in Panel 4.",
    },
    "CHT-MENA-3013": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE_AND_TRACK",
        "note": "Natural geological contact between bright pale qa/silt plain and dark basalt slope with a straight NE-SW modern vehicle track in the NW corner (NE Harrat Basalt).",
    },
    "CHT-MENA-3014": {
        "status": "KILLED",
        "category": "MODERN_ROAD_PROXIMITY_AND_POSSIBLE_REUSE",
        "note": "Strict red-team kill: although a multi-cell prehistoric basalt enclosure complex sits dead-on crosshair (~280m south of CHT-MENA-3006), a prominent bright curving modern graded road/track and rectangular modern berm/corral sit ~40-50m east in Panel 1 & Panel 4, creating unacceptable modern-road proximity/reuse risk.",
    },
    "CHT-MENA-3015": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Honeycomb Settlement Complex",
        "length_m": 110.0,
        "width_m": 80.0,
        "note": "Crown-jewel prehistoric basalt agglutinative honeycomb enclosure settlement dead-on crosshair: 20+ interlocking crisp dark dry-stone circular/polygonal chambers (8-20m each) spanning ~110x80m overall perched on a dark basalt terrace. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=13.5cm.",
    },
    "CHT-MENA-3016": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACKS",
        "note": "Bright irregular natural silt/caliche blowout with prominent parallel straight NE-SW modern vehicle tracks in the NW corner (NE Harrat Basalt).",
    },
    "CHT-MENA-3017": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright diffuse pale silt/caliche patch on dark basalt slope (Wadi Rajil East Core); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3018": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural dark basalt outcrop/scarp and bright pale qa/silt plain (NE Harrat Basalt); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-3019": {
        "status": "KILLED",
        "category": "MODERN_CROSSING_TRACKS",
        "note": "Two razor-straight crossing modern vehicle double-tracks intersecting right beside a bright pale silt blowout (Far East Basalt Core).",
    },
    "CHT-MENA-3020": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural linear ENE-WSW pale sandy wadi/drainage channel bordered by dark basalt ridges (NE Harrat Basalt).",
    },
    "CHT-MENA-3021": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_TRACK",
        "note": "Natural linear E-W pale wadi/drainage channel with faint straight modern vehicle tracks along the north rim (NE Harrat Basalt).",
    },
    "CHT-MENA-3022": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright pale silt blowout/pan at center connected to a narrow straight pale drainage/track streak extending NW (Wadi Rajil North Core); lacks crisp dry-stone walls in Panel 4.",
    },
    "CHT-MENA-3023": {
        "status": "KILLED",
        "category": "SILT_PATCH_AND_MODERN_TRACKS",
        "note": "Teardrop-shaped bright pale silt/caliche patch sliced by straight NE-SW and N-S modern vehicle tracks (NE Harrat Basalt).",
    },
    "CHT-MENA-3024": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES_AND_TRACKS",
        "note": "Natural rocky dark basalt ridges with diffuse pale silt pockets and curving modern vehicle tracks across the SW/west side (Wadi Rajil Core).",
    },
    "CHT-MENA-3025": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Clustered Ring Enclosure Complex",
        "length_m": 70.0,
        "width_m": 55.0,
        "note": "Stunning prehistoric basalt multi-cell ring enclosure complex (distinct, ~388m WNW of CHT-MENA-3001): crisp circular dark dry-stone rings (~14-18m each) centered right on crosshair with a larger faint ~40m ring to the NW and a dense honeycomb sub-cluster immediately NNE spanning ~70x55m overall. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=16.9cm.",
    },
    "CHT-MENA-3026": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT",
        "note": "Bright pale silt/caliche patch along natural dark basalt ridges with thin braided footpaths/drainage (Wadi Rajil North Core); lacks unmistakable closed dry-stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-3027": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT_STREAKS",
        "note": "Natural dark basalt plain with diffuse pale wind-blown silt streaks (Far East Basalt Core); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3028": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural parallel NW-SE banded dark basalt outcrop ridges and pale sand streaks (Wadi Rajil East Core).",
    },
    "CHT-MENA-3029": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Ringed Dry-Stone Enclosure & Cairn Complex",
        "length_m": 32.0,
        "width_m": 28.0,
        "note": "Crisp prehistoric basalt horseshoe/C-shaped ringed dry-stone enclosure dead-on crosshair (~32x28m outer stacked dark basalt wall footprint with ~15m bright-filled inner cell) overlooking a pale sandy qa basin immediately to the south/SE. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=17.6cm.",
    },
    "CHT-MENA-3030": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Small isolated bright pale silt blowout on flat basalt plain next to broad pale qa margin (Wadi Rajil East Core); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3031": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT",
        "note": "Diffuse pale mottled silt/caliche patches on dark basalt plain (Wadi Rajil Core); zero coherent closed dry-stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-3032": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural parallel E-W banded dark basalt escarpment ridges and pale wind-blown silt pockets (Far East Basalt Core).",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 27A partition!"
        sc = c.get("scores", {}) or {}
        raw_bf = float(sc.get("raw_log_bf", c.get("raw_log_bf", 0.0)))
        platt_p = 1.0 / (1.0 + math.exp(-(PLATT_A * raw_bf + PLATT_B)))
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
        "corridor": "Harrat al-Sham Wadi Rajil Core & Far-East Basalt (Wadi Rajil Core, Wadi Rajil North Core, Wadi Rajil East Core, NE Harrat Basalt, Far East Basalt Core)",
        "spatial_partition": "lat >= 32.30 AND lon >= 37.20",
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
