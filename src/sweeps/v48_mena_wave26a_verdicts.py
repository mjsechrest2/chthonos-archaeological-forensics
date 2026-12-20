"""Apply 100% visual Red-Team verdicts for MENA Wave 26A (CHT-MENA-2801..2832),
write data/processed/v48_mena_wave26a_verdicts.json, update candidates JSON/CSV,
and re-render surviving Tier-1 plate(s) with emerald IRONCLAD_SURVIVOR banner.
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

from src.sweeps.v48_mena_wave26a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v48_mena_wave26a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2801": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACKS",
        "note": "Bright irregular natural silt/caliche patch on Wadi Rajil East with straight modern vehicle tracks running along the SW/west edge; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2802": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_SILT_BLOWOUT",
        "note": "Bright pale blowout/trench junction right beside curved graded modern vehicle tracks curving N-S (Wadi Rajil East).",
    },
    "CHT-MENA-2803": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural pale qa shoreline along the bottom with irregular dark basalt slope and pale sandy drainage channel at center (North Wadi Qattafi); zero crisp dry-stone walls.",
    },
    "CHT-MENA-2804": {
        "status": "KILLED",
        "category": "MODERN_GRADED_ROAD",
        "note": "Razor-straight modern graded dirt road cutting diagonally NW-SE directly through a bright pale silt blowout (Wadi Rajil East).",
    },
    "CHT-MENA-2805": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_MODERN_TRACK",
        "note": "Natural rocky ridge and silt patch dotted with dark basalt cobbles/scrub bushes; straight modern vehicle track along the east edge (Wisad Pools East).",
    },
    "CHT-MENA-2806": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT_OUTCROP",
        "note": "Natural irregular pale silt/caliche pockets along a dark basalt margin (Wadi Rajil East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2807": {
        "status": "KILLED",
        "category": "MODERN_GRADED_BERM_AND_ROAD",
        "note": "Modern bulldozed earthen compound/berm pad with straight angular embankments and a razor-straight modern road directly along the west flank (Wadi Rajil East).",
    },
    "CHT-MENA-2808": {
        "status": "KILLED",
        "category": "MODERN_EARTHEN_BERM_AND_ROAD",
        "note": "Modern bulldozed rectangular/polygonal earthen berm/pit right beside a razor-straight modern graded/paved road on the east flank (Wadi Rajil East).",
    },
    "CHT-MENA-2809": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural geological contact between bright pale silt/caliche plain (west) and dark basalt slope (east) on Far East Basalt; zero stone walls.",
    },
    "CHT-MENA-2810": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT_OUTCROP",
        "note": "Diffuse irregular pale silt/caliche patches on dark basalt plain (Wadi Rajil East); lacks crisp stacked stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-2811": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACKS",
        "note": "Diffuse mottled pale silt patches crossed by straight diagonal NW-SE modern vehicle tracks on the west edge (Wadi Rajil East).",
    },
    "CHT-MENA-2812": {
        "status": "KILLED",
        "category": "MODERN_ROAD_PROXIMITY_AND_POSSIBLE_REUSE",
        "note": "Strict red-team kill: although thick-walled stone enclosures sit along the wadi bank (Wadi Rajil North), a prominent bright curving modern graded road/track runs literally ~20m west right along the structure's flank with branching NW tracks, creating unacceptable modern-road proximity/reuse risk.",
    },
    "CHT-MENA-2813": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_BASALT_OUTCROP",
        "note": "Natural dark basalt outcrop/drainage crack sliced by multiple razor-straight parallel NNE-SSW modern vehicle tracks (Wadi Rajil East).",
    },
    "CHT-MENA-2814": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT_OUTCROP",
        "note": "Natural irregular pale silt/qa basin with small dark basalt cobble/bush clump at center (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2815": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_BASALT_OUTCROP",
        "note": "Modern curving graded track/road winding around dark basalt hills on the west side with diffuse pale silt patches at center (North Wadi Qattafi).",
    },
    "CHT-MENA-2816": {
        "status": "KILLED",
        "category": "MODERN_BULLDOZED_TRENCH_OR_TRACK",
        "note": "Razor-sharp bright L-shaped modern bulldozed trench/track or dam embankment cutting south across dark basalt slope (North Wadi Qattafi).",
    },
    "CHT-MENA-2817": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT",
        "note": "Mottled dark basalt terrain with small scattered bright silt/caliche spots (North Wadi Qattafi); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2818": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACKS",
        "note": "Natural sandy wadi/silt edge beside dark basalt slope crossed by straight WSW-ENE modern vehicle double-tracks (Far East Basalt).",
    },
    "CHT-MENA-2819": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_TRACKS",
        "note": "Natural rocky dark basalt outcrop with braided pale drainage/vehicle tracks curving south (Wadi Rajil North); zero crisp closed stone enclosure walls.",
    },
    "CHT-MENA-2820": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_SILT",
        "note": "Irregular dark basalt outcrops protruding across bright pale silt/qa plain (Far East Basalt); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2821": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_SILT",
        "note": "Razor-straight NW-SE modern vehicle double-track slicing directly across pale natural silt pocket (Far East Basalt).",
    },
    "CHT-MENA-2822": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Bright pale silt blowout right next to a straight diagonal NW-SE modern vehicle double-track (Wadi Rajil East).",
    },
    "CHT-MENA-2823": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Elongated bright pale natural T-shaped silt/caliche pocket on dark basalt plain (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2824": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Large bright pale comma-shaped silt/caliche blowout dead-center with faint straight track along west margin (Far East Basalt).",
    },
    "CHT-MENA-2825": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT_STREAKS",
        "note": "Strict red-team kill: radiating pale wind-blown/eroded silt streaks around a basalt knob on Wadi Rajil North; lacks crisp stacked dry-stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-2826": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural dark basalt rocky ridges and curving pale drainage pockets (Wadi Rajil North); lacks crisp closed dry-stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-2827": {
        "status": "KILLED",
        "category": "MODERN_GRADED_ROAD_AND_TRACKS",
        "note": "Multiple razor-straight NNE-SSW modern vehicle tracks and prominent graded road running directly past irregular pale silt patches (North Wadi Qattafi).",
    },
    "CHT-MENA-2828": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_ROAD",
        "note": "Natural elongated pale silt/caliche patch with a razor-straight diagonal NW-SE modern road visible in the NE corner (Wadi Rajil East).",
    },
    "CHT-MENA-2829": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Ringed Cairn Enclosure & Adjacent Multi-Cell Honeycomb Complex",
        "length_m": 26.0,
        "width_m": 24.0,
        "note": "Museum-grade prehistoric basalt dry-stone ringed cairn/enclosure centered dead-on crosshair (~26x24m outer bright-rimmed basalt collar surrounding a sharp ~8-10m dark central cairn/pit core) with attached curving stone wall spurs and a ~14m eastern satellite cell; additionally, ~90m NW in Panel 1 & Panel 4 sits a textbook ~65x50m multi-cell honeycomb enclosure cluster (~8-10 interlocking circular/polygonal stone chambers). Zero modern roads, vehicle tracks, or buildings anywhere in Panel 1 or Panel 4; relief=25.7cm.",
    },
    "CHT-MENA-2830": {
        "status": "KILLED",
        "category": "AMBIGUOUS_DIFFUSE_RING_NATURAL_OR_ERODED",
        "note": "Strict red-team kill: borderline circular pale pan/depression surrounded by dark basalt ridges on Wadi Rajil North; appears soft and diffuse in Panel 4 without unmistakable stacked dry-stone walls.",
    },
    "CHT-MENA-2831": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACK",
        "note": "Elongated string of natural pale silt/caliche spots with a straight SW-NE modern vehicle track in the SE corner (Wadi Rajil East).",
    },
    "CHT-MENA-2832": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural sharp straight geological contact between bright pale silt plain (west) and dark basalt pavement (east) on Wadi Rajil East; zero stone walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 26A partition!"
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
        "corridor": "Harrat al-Sham North & East (North Wadi Qattafi, Wadi Rajil North, Wadi Rajil East, Wisad Pools East, Far East Basalt)",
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
