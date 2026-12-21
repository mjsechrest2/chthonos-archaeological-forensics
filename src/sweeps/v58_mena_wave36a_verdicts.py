"""Apply 100% visual Red-Team verdicts for MENA Wave 36A (CHT-MENA-4801..4836),
write data/processed/v58_mena_wave36a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v58_mena_wave36a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v58_mena_wave36a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4801": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Pale silt blowout with off-center features at top corners (Wadi Rajil North Core 22); zero coherent dry-stone masonry at crosshair.",
    },
    "CHT-MENA-4802": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_EARTHWORK",
        "note": "Bright circular disturbed mound/pit immediately east of a ruler-straight N-S modern graded road/track (Wadi Rajil East Core 13).",
    },
    "CHT-MENA-4803": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Noisy mottled basalt outcrop/scree texture (Far East Basalt Core 35); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4804": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_QUARRY",
        "note": "Full-plate Panel 1/4 check kills: sharp rectilinear modern graded/bulldozed pale earthen spoil berm / quarry pad with faint crossing tracks on dark basalt (Wadi Rajil East Core 23); zero prehistoric stacked dry-stone masonry.",
    },
    "CHT-MENA-4805": {
        "status": "KILLED",
        "category": "MODERN_TRENCH_AND_PIT",
        "note": "Obvious modern linear trench/dark shadows cutting into a bright white disturbed pit (Far East Basalt Core 15).",
    },
    "CHT-MENA-4806": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Pale silt blowout with scattered dark basalt cobbles/boulders (Wadi Rajil East Core 38); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4807": {
        "status": "KILLED",
        "category": "NATURAL_BOULDERS_AND_TRACKS",
        "note": "Dark circular shrub/boulder clumps in a pale basin surrounded by tracks (Wadi Rajil East Core 23); zero cohesive prehistoric dry-stone masonry.",
    },
    "CHT-MENA-4808": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_OR_TRACK",
        "note": "Linear diagonal dark basalt ridge/outcrop/track (Wadi Rajil North Core 32); zero prehistoric enclosure walls.",
    },
    "CHT-MENA-4809": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs on pale silt (Wadi Rajil East Core 48); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4810": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_QUARRY",
        "note": "Bright pale disturbed earthen bank/quarry ridge beside dark basalt slope (Wadi Rajil East Core 13); zero stacked prehistoric masonry.",
    },
    "CHT-MENA-4811": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STRIATIONS",
        "note": "Natural parallel oriented basalt ridges/striations on pale silt (Far East Basalt Core 05); zero enclosure walls.",
    },
    "CHT-MENA-4812": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Pale silt mottling with scattered dark basalt cobbles/shrubs (Wadi Rajil East Core 38); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4813": {
        "status": "KILLED",
        "category": "NATURAL_SILT_NOISE",
        "note": "Blurry low-contrast pale silt/shadow texture (Wadi Rajil North Core 52); zero coherent dry-stone masonry.",
    },
    "CHT-MENA-4814": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_DITCH",
        "note": "Ruler-straight V-shaped dark vehicle track/ditch feature on bright pale silt (NE Harrat Basalt 54); zero stacked prehistoric dry-stone walls.",
    },
    "CHT-MENA-4815": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Scattered dark basalt spots/shrubs on pale silt (Wadi Rajil North Core 32); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4816": {
        "status": "KILLED",
        "category": "MODERN_PIT_AND_TRACKS",
        "note": "Bright pale disturbed pit/flare with straight radiating modern vehicle tracks (Wadi Rajil North Core 02).",
    },
    "CHT-MENA-4817": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_AND_ROADS",
        "note": "Obvious modern rectilinear earthen berm/compound with ruler-straight roads/tracks (Wadi Rajil East Core 33).",
    },
    "CHT-MENA-4818": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Natural pale/dark basalt mottling (Wadi Rajil North Core 12); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4819": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Ruler-straight diagonal modern road/pipeline cutting across the NW flank beside scattered basalt cobbles (Wadi Rajil North Core 07).",
    },
    "CHT-MENA-4820": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_BERM",
        "note": "Ruler-straight modern graded road/berm cutting across the NE flank beside basalt scree (NE Harrat Basalt 49).",
    },
    "CHT-MENA-4821": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders on bright pale silt (Far East Basalt Core 50); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4822": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STRIATIONS",
        "note": "Natural parallel curved basalt ridges/erosion bands (Far East Basalt Core 55); zero enclosure walls.",
    },
    "CHT-MENA-4823": {
        "status": "KILLED",
        "category": "MODERN_PIT_AND_TRENCH",
        "note": "Bright white modern pit/spoil pile with straight trench/access track (Wadi Rajil East Core 13).",
    },
    "CHT-MENA-4824": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_STRIATIONS",
        "note": "Parallel natural basalt ridges with ruler-straight diagonal track at top-left (Far East Basalt Core 10).",
    },
    "CHT-MENA-4825": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_AND_TRACKS",
        "note": "Bright pale silt blowout/quarry with sweeping modern vehicle tracks (Wadi Rajil East Core 28).",
    },
    "CHT-MENA-4826": {
        "status": "KILLED",
        "category": "NATURAL_BLOWOUT_OR_SCAR",
        "note": "Blurry dark/bright blowout with linear scar (Wadi Rajil East Core 48); zero coherent dry-stone masonry.",
    },
    "CHT-MENA-4827": {
        "status": "KILLED",
        "category": "NATURAL_BOULDERS_AND_BERM",
        "note": "Pale silt/boulder mottling with straight linear shadow/berm (Wadi Rajil East Core 38); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-4828": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_SILT",
        "note": "Bright pale silt margin beside ruler-straight NE road/track (NE Harrat Basalt 49).",
    },
    "CHT-MENA-4829": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_AND_TRACKS",
        "note": "Full-plate Panel 1/4 check kills: natural eroded pale silt/calcrete pockets ringed by irregular dark basalt/shrub mottling with braided vehicle tracks sweeping across the east side (Wadi Rajil East Core 38); zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-4830": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Scattered dark basalt mottling across pale silt (Far East Basalt Core 25); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4831": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_SILT",
        "note": "Bright pale disturbed silt/earthwork (Wadi Rajil East Core 08); zero stacked prehistoric dry-stone masonry.",
    },
    "CHT-MENA-4832": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt cobbles/shrubs on pale silt (Wadi Rajil East Core 53); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4833": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Blurry dark basalt ridge/mottling (Wadi Rajil North Core 07); zero coherent enclosure walls.",
    },
    "CHT-MENA-4834": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Compound / Enclosure Cluster",
        "length_m": 50.0,
        "width_m": 40.0,
        "note": "Museum-grade prehistoric Harrat al-Sham basalt multi-cell enclosure complex / village cluster dead-on crosshair (~50x40m core cluster, Wadi Rajil Core 16): 6-8 crisp interconnected circular/ovoid dark stacked basalt dry-stone cells with bright pale cleared interior floors along a dark basalt bench overlooking a smooth natural pale silt pan / qa, accompanied by a razor-sharp ~28m circular ring enclosure ~55m NW and multiple smaller circular cells extending SE. Panel 4 raw Esri confirms zero modern paved roads, buildings, bulldozed berms, pipelines, or modern vehicle tracks. Relief=25.5cm, SNR=11.60σ, SYM=0.73, BF=13.53, P=0.802.",
    },
    "CHT-MENA-4835": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright saturated pale mound/blowout on dark basalt (Wadi Rajil East Core 43); zero coherent dry-stone masonry.",
    },
    "CHT-MENA-4836": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Ring Enclosure / Compound",
        "length_m": 35.0,
        "width_m": 30.0,
        "note": "Extraordinary razor-sharp prehistoric stacked dark basalt multi-cell ring enclosure / compound dead-on crosshair (~35x30m, Wadi Rajil Core 16) with 4-5 crisp interconnected polygonal/sub-circular dry-stone basalt cells directly abutting the western bank of a natural meandering sandy/silty wadi channel (variable width, smooth natural bends, no road cuts or berms), plus additional prehistoric enclosure walls ~100m S and a small circular cell ~85m SE across the wadi. Panel 4 raw Esri confirms zero modern paved roads, buildings, pipelines, or bulldozed earthworks. Relief=12.8cm, SNR=9.29σ, SYM=0.63, BF=13.38, P=0.799.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 36A partition!"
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
