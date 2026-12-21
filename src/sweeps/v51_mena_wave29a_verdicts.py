"""Apply 100% visual Red-Team verdicts for MENA Wave 29A (CHT-MENA-3401..3436),
write data/processed/v51_mena_wave29a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v51_mena_wave29a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v51_mena_wave29a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3401": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright triangular pale silt/caliche patch with diffuse edges (NE Harrat Basalt 34); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3402": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACKS_AND_BASALT_BLOB",
        "note": "Natural dark basalt/shrub oval directly adjacent to prominent curving double modern vehicle tracks (Wadi Rajil East Core 18); zero dry-stone walls.",
    },
    "CHT-MENA-3403": {
        "status": "KILLED",
        "category": "NATURAL_DIFFUSE_BASALT_SMEAR",
        "note": "Low-contrast diffuse pale/dark basalt smear on mottled silt (Wadi Rajil East Core 48); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-3404": {
        "status": "KILLED",
        "category": "MODERN_TRACK_PROXIMITY_AND_SILT_PAN",
        "note": "Strict red-team kill: bright pale silt pan with a prominent curving modern vehicle double-track running past the crosshair on the SE side in Panel 1 and Panel 4 (separate honeycomb cluster lies ~110m NW off-center).",
    },
    "CHT-MENA-3405": {
        "status": "KILLED",
        "category": "NATURAL_SILT_STREAKS_AND_TRACKS",
        "note": "Natural linear pale silt/basalt streaks with faint vehicle tracks along the east edge (Wadi Rajil East Core 28); zero dry-stone walls.",
    },
    "CHT-MENA-3406": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Agglutinative Honeycomb Settlement Complex",
        "length_m": 80.0,
        "width_m": 52.0,
        "note": "Crown-jewel museum-grade prehistoric basalt agglutinative honeycomb enclosure settlement complex dead-on crosshair: ~15-20 crisp interlocking stacked dark dry-stone circular/polygonal chambers with bright pale sandy interiors (~80x52m overall). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4 (nearest road is ~162m SW near killed CHT-MENA-3419); relief=16.7cm.",
    },
    "CHT-MENA-3407": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright irregular natural pale silt/caliche patch in mottled basalt (Wadi Rajil East Core 43); zero dry-stone walls.",
    },
    "CHT-MENA-3408": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHRUB_SMUDGE",
        "note": "Small dark basalt/shrub blob on pale silt (Wadi Rajil East Core 48); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-3409": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_PIPELINE_AND_SHRUBS",
        "note": "Scattered desert shrubs/dark mottling crossed by a razor-straight E-W modern vehicle track/pipeline scar (Wadi Rajil East Core 03); zero dry-stone walls.",
    },
    "CHT-MENA-3410": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACKS_AND_BASALT",
        "note": "Dark basalt/shrub patches crossed directly by straight diagonal modern vehicle double/triple tracks (Far East Basalt Core 05); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3411": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_TRACK",
        "note": "Natural irregular dark basalt outcrop bordering a bright sandy qa/pan with a curving modern vehicle track cutting across the NE corner in Panel 1 and Panel 4 (Wadi Rajil East Core 13); zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-3412": {
        "status": "KILLED",
        "category": "NATURAL_FRACTURED_BASALT",
        "note": "Natural fractured dark basalt outcrop and pale silt pockets (NE Harrat Basalt 09); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3413": {
        "status": "KILLED",
        "category": "MODERN_TRACK_JUNCTION_AND_SILT",
        "note": "Bright X-shaped intersection of straight modern tracks/trails across a pale silt patch (Wadi Rajil North Core 12); zero dry-stone walls.",
    },
    "CHT-MENA-3414": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural parallel SW-NE linear dark basalt ridges / bedrock fractures (NE Harrat Basalt 19); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3415": {
        "status": "KILLED",
        "category": "NATURAL_SILT_CHANNEL",
        "note": "Bright NW-SE linear pale silt streak / drainage channel in dark basalt (Far East Basalt Core 20); zero dry-stone walls.",
    },
    "CHT-MENA-3416": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright jagged natural pale silt/caliche pocket inside dark basalt (NE Harrat Basalt 04); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3417": {
        "status": "KILLED",
        "category": "NATURAL_ESCARPMENT_AND_WADI",
        "note": "Natural rocky basalt escarpment flanked by bright curving drainage channels/tracks to the north (Wadi Rajil Core 26); zero dry-stone walls.",
    },
    "CHT-MENA-3418": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACKS",
        "note": "Natural sandy/basalt ground flanked directly on both west and east sides by curving modern vehicle double-tracks (Wadi Rajil East Core 18); zero dry-stone walls.",
    },
    "CHT-MENA-3419": {
        "status": "KILLED",
        "category": "MODERN_ROAD_PROXIMITY",
        "note": "Strict red-team kill: although a crisp prehistoric basalt honeycomb enclosure sits dead-on crosshair (~65x40m), a prominent razor-straight bright modern graded road runs ~15-20m directly along its SW edge in Panel 1 and Panel 4, creating unacceptable modern-road disturbance/reuse risk.",
    },
    "CHT-MENA-3420": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural dark dendritic wadi/drainage crack cutting diagonally across bare basalt/silt (NE Harrat Basalt 54); zero dry-stone walls.",
    },
    "CHT-MENA-3421": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BANDS",
        "note": "Natural horizontal dark basalt and pale silt striations (Far East Basalt Core 05); zero dry-stone walls.",
    },
    "CHT-MENA-3422": {
        "status": "KILLED",
        "category": "NATURAL_NOISY_BASALT_OUTCROP",
        "note": "Low-contrast pixelated natural dark basalt outcrop and silt mottling (NE Harrat Basalt 04); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-3423": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Enclosure Settlement Complex",
        "length_m": 90.0,
        "width_m": 65.0,
        "note": "Crown-jewel museum-grade prehistoric basalt multi-cell enclosure complex dead-on crosshair: crisp stacked dark dry-stone circular/polygonal chambers with bright pale sandy interiors (central ~25x20m chamber, eastern ~28x25m divided chamber, and northern ~35x28m ring cluster spanning ~90x65m overall). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=22.6cm.",
    },
    "CHT-MENA-3424": {
        "status": "KILLED",
        "category": "NATURAL_QA_MARGIN_AND_TRACKS",
        "note": "Natural bright qa/escarpment margin bordered by curving modern vehicle tracks along the west side (Far East Basalt Core 25); zero dry-stone walls.",
    },
    "CHT-MENA-3425": {
        "status": "KILLED",
        "category": "NATURAL_SILT_CHANNEL",
        "note": "Natural bright curving pale silt channel/fracture in dark basalt (NE Harrat Basalt 24); zero dry-stone walls.",
    },
    "CHT-MENA-3426": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Diffuse natural dark basalt cobble mottling and shrub patches on brown silt (Wadi Rajil North Core 07); lacks crisp stacked dry-stone walls or pale cleared enclosure floors.",
    },
    "CHT-MENA-3427": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BASALT_PATCHES",
        "note": "Diffuse irregular natural pale silt and dark basalt mottling (Wadi Rajil Core 41); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3428": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BANDS",
        "note": "Natural horizontal pale silt/caliche bands alternating with dark basalt (NE Harrat Basalt 29); zero dry-stone walls.",
    },
    "CHT-MENA-3429": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural parallel SW-NE linear dark basalt ridges / bedrock fractures (NE Harrat Basalt 14); zero dry-stone walls.",
    },
    "CHT-MENA-3430": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_TRACK",
        "note": "Natural dark basalt ridge/outcrop with diffuse bright silt pockets and a curving track/drainage line in the SE corner of Panel 1 and Panel 4 (Wadi Rajil Core 46); zero crisp dry-stone enclosure walls at crosshair.",
    },
    "CHT-MENA-3431": {
        "status": "KILLED",
        "category": "NATURAL_SHRUBS_AND_WADI",
        "note": "Scattered desert shrubs/dots on pale sandy wadi margin (Wadi Rajil East Core 38); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3432": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Terrace Multi-Cell Honeycomb Complex",
        "length_m": 95.0,
        "width_m": 60.0,
        "note": "Crown-jewel museum-grade prehistoric basalt terrace multi-cell honeycomb settlement complex dead-on crosshair: 20+ crisp interlocking circular/polygonal stacked dark dry-stone chambers (~95x60m overall) perched directly along a basalt terrace edge overlooking a broad bright pale sandy wadi/qa margin to the east. Zero modern roads, vehicle tracks, or buildings approaching the complex in Panel 1 or Panel 4; relief=13.3cm.",
    },
    "CHT-MENA-3433": {
        "status": "KILLED",
        "category": "MODERN_STRUCTURE_AND_ROAD",
        "note": "Bright white rectangular modern concrete/roof structure adjacent to a curving modern graded road in the SE corner (Wadi Rajil East Core 38).",
    },
    "CHT-MENA-3434": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Enclosure & Connecting Wall Complex",
        "length_m": 115.0,
        "width_m": 55.0,
        "note": "Museum-grade prehistoric basalt multi-cell enclosure complex with connecting guide walls dead-on crosshair: crisp stacked dark dry-stone chambers with bright pale sandy interiors arranged in a NW-SE linear complex (central ~38x32m cluster at crosshair linked by thin dry-stone walls to a chain of interlocking polygonal chambers ~45m NW, ~115x55m overall). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=17.7cm.",
    },
    "CHT-MENA-3435": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACKS",
        "note": "Flat desert silt crossed by prominent razor-straight parallel NW-SE modern vehicle double-tracks (Far East Basalt Core 40); zero dry-stone walls.",
    },
    "CHT-MENA-3436": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BLOBS_AND_TRACK",
        "note": "Natural irregular dark basalt/shrub blobs with a straight diagonal modern track cutting across the SE corner (NE Harrat Basalt 34); zero dry-stone walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 29A partition!"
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
