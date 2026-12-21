"""Apply 100% visual Red-Team verdicts for MENA Wave 34A (CHT-MENA-4401..4436),
write data/processed/v56_mena_wave34a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v56_mena_wave34a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v56_mena_wave34a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4401": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_AND_TRACKS",
        "note": "Full-plate check kills: Panel 4 raw Esri shows an eroded/excavated plateau margin with ruler-straight parallel bulldozer/vehicle tracks running N-S ~60m east (Wadi Rajil East Core 33); not stacked prehistoric dry-stone masonry.",
    },
    "CHT-MENA-4402": {
        "status": "KILLED",
        "category": "MODERN_BERMS_AND_ROAD",
        "note": "Full-plate check kills: Panel 4 raw Esri clearly reveals a modern raised/graded road or pipeline embankment running straight WNW-ESE directly north of the twin earthen pits/berms, with dense parallel vehicle/dozer tracks sweeping down the right side (Wadi Rajil East Core 13).",
    },
    "CHT-MENA-4403": {
        "status": "KILLED",
        "category": "NATURAL_WADI_EDGE",
        "note": "Irregular pale eroded silt/wadi margin on dark basalt (Wadi Rajil East Core 53); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4404": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders on bright pale silt blowout (Far East Basalt Core 55); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4405": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Elongated natural pale silt blowout with mottled dark basalt cobbles (Far East Basalt Core 35); zero dry-stone walls.",
    },
    "CHT-MENA-4406": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Small irregular clump of dark basalt boulders on pale silt (Far East Basalt Core 15); zero coherent enclosure walls.",
    },
    "CHT-MENA-4407": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BADLANDS",
        "note": "Ribbed/combed excavated or eroded earthen embankments with dark spots (Wadi Rajil East Core 28); same disturbed terrain signature as 4401.",
    },
    "CHT-MENA-4408": {
        "status": "KILLED",
        "category": "MODERN_EMBANKMENT_OR_QUARRY",
        "note": "Bright white ruler-straight modern embankment/ramp/excavation face (Wadi Rajil East Core 23); zero prehistoric dry-stone walls.",
    },
    "CHT-MENA-4409": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Pale silt blowout with scattered tiny dark basalt flecks (Far East Basalt Core 20); zero dry-stone walls.",
    },
    "CHT-MENA-4410": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Scattered dark basalt cobbles across pale silt (Far East Basalt Core 15); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4411": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_TRENCH",
        "note": "Ruler-straight N-S linear trench/track/embankment on reddish silt (Far East Basalt Core 25).",
    },
    "CHT-MENA-4412": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BADLANDS",
        "note": "Curved ribbed/combed earthen ridge/embankment in disturbed terrain (Wadi Rajil East Core 28); zero stacked dry-stone masonry.",
    },
    "CHT-MENA-4413": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_OR_RIG",
        "note": "Obvious modern excavation/metallic or blue-roofed structure/equipment with straight lines (Far East Basalt Core 45).",
    },
    "CHT-MENA-4414": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Full-plate check kills: Panel 4 raw Esri shows diffuse natural pale silt/qa blowout pockets in dark basalt with faint scattered desert trails curving to the NE (Wadi Rajil Core 16); lacks crisp stacked dry-stone masonry walls dead-on crosshair.",
    },
    "CHT-MENA-4415": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BADLANDS",
        "note": "Ribbed/combed excavated or eroded badlands margin (Wadi Rajil East Core 08); same disturbed terrain signature as 4401.",
    },
    "CHT-MENA-4416": {
        "status": "KILLED",
        "category": "MODERN_STRUCTURE_AND_ROADS",
        "note": "Obvious bright modern rectangular tank/trailer/structure surrounded by curved graded roads (Wadi Rajil East Core 23).",
    },
    "CHT-MENA-4417": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BADLANDS",
        "note": "Deeply ribbed/striped earthen mounds/embankments with grader lines (Wadi Rajil East Core 13); zero stacked prehistoric dry-stone walls.",
    },
    "CHT-MENA-4418": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BADLANDS",
        "note": "Ribbed/combed eroded or excavated escarpment (Wadi Rajil East Core 08); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4419": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BADLANDS",
        "note": "Disturbed quarry/earthwork mounds with mottled debris (Wadi Rajil East Core 33); zero prehistoric dry-stone walls.",
    },
    "CHT-MENA-4420": {
        "status": "KILLED",
        "category": "MODERN_BERM_AND_GRADER_LINES",
        "note": "Large oval earthen embankment surrounded by crisp straight bulldozer/grader lines on left and right (Wadi Rajil East Core 13).",
    },
    "CHT-MENA-4421": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Full-plate check kills: Panel 4 raw Esri shows an irregular eroded dark basalt outcrop/scree island surrounded by smooth tan silt with parallel desert tracks sweeping diagonally SW-NE to the SE (NE Harrat Basalt 09); not a dry-stone enclosure.",
    },
    "CHT-MENA-4422": {
        "status": "KILLED",
        "category": "MODERN_BUILDINGS_COMPOUND",
        "note": "Obvious modern walled compound with multiple blue-roofed buildings (Far East Basalt Core 45).",
    },
    "CHT-MENA-4423": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_COMPOUND",
        "note": "Disturbed modern earthwork/quarry/compound with rectangular bright features (Wadi Rajil East Core 33).",
    },
    "CHT-MENA-4424": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_ROAD",
        "note": "Faint blurry basalt/silt mottling with straight diagonal road on left (Wadi Rajil North Core 47); zero dry-stone walls.",
    },
    "CHT-MENA-4425": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_QUARRY",
        "note": "Obvious modern graded road/ramp/excavation cut (Wadi Rajil East Core 23).",
    },
    "CHT-MENA-4426": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Natural dark basalt boulder cluster on pale silt (Far East Basalt Core 15); zero coherent enclosure walls.",
    },
    "CHT-MENA-4427": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Compound / Enclosure Cluster",
        "length_m": 65.0,
        "width_m": 55.0,
        "note": "Museum-grade prehistoric Harrat al-Sham basalt multi-cell compound / enclosure cluster dead-on crosshair (~65x55m core cluster, Wadi Rajil Core 61): 10+ crisp interconnected circular/sub-circular stacked dark basalt dry-stone enclosure cells with bright pale cleared sandy floors perched on a low basalt mound beside a pale braided wadi margin, plus an outer curved basalt perimeter ring and twin satellite circular cells ~45m ENE. Panel 4 raw Esri confirms zero modern asphalt roads, buildings, bulldozed tracks, or pipelines. Relief=7.8cm, SNR=8.92σ, SYM=0.74, BF=13.97, P=0.813.",
    },
    "CHT-MENA-4428": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_BASALT",
        "note": "Faint curved unpaved desert track crossing mottled basalt/silt (Wadi Rajil North Core 37); zero dry-stone walls.",
    },
    "CHT-MENA-4429": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Circular Ring Enclosure / Pendant Cairn Cluster",
        "length_m": 28.0,
        "width_m": 22.0,
        "note": "Crisp standalone prehistoric Harrat al-Sham basalt circular ring enclosure / pendant cairn cluster dead-on crosshair (~28x22m overall, Wadi Rajil North Core 27): sharp circular dark stacked basalt central ring/chamber (~14-16m across) ringed by a bright pale stone-cleared apron with three distinct smaller circular/ovoid pendant cells radiating NE/E on an undisturbed flat dark basalt plateau. Panel 4 raw Esri confirms zero modern paved roads, buildings, bulldozed embankments, or pipelines. Relief=17.4cm, SNR=9.72σ, SYM=0.58, BF=13.75, P=0.807.",
    },
    "CHT-MENA-4430": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_TRACK",
        "note": "Full-plate check kills: Panel 4 raw Esri shows a curving N-S pale silt wadi channel bordered by a smooth dark vehicle track curving right along its eastern bank and branching NW (NE Harrat Basalt 59); not a dry-stone wall.",
    },
    "CHT-MENA-4431": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT",
        "note": "Blurry mottled pale silt/basalt ridge (Wadi Rajil East Core 48); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4432": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Natural dark basalt mottling/streaks on pale silt (Far East Basalt Core 50); zero dry-stone walls.",
    },
    "CHT-MENA-4433": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BADLANDS",
        "note": "Ribbed/combed eroded or excavated escarpment (Wadi Rajil East Core 08); same disturbed terrain signature as 4401.",
    },
    "CHT-MENA-4434": {
        "status": "KILLED",
        "category": "MODERN_STRUCTURE_OR_TANK",
        "note": "Obvious bright white modern linear structure/trough/concrete slab/vehicle (Wadi Rajil East Core 43).",
    },
    "CHT-MENA-4435": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BADLANDS",
        "note": "Ribbed/combed eroded or excavated escarpment (Wadi Rajil East Core 08); zero prehistoric dry-stone enclosure walls.",
    },
    "CHT-MENA-4436": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Ruler-straight modern road/pipeline cutting diagonally across center (Far East Basalt Core 05).",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 34A partition!"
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
