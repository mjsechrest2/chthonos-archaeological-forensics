"""Apply 100% visual Red-Team verdicts for MENA Wave 19 (CHT-MENA-1601..1624),
write data/processed/v41_mena_wave19_verdicts.json, update candidates JSON/CSV,
and re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.sweeps.v41_mena_wave19_sweep import (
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
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v41_mena_wave19_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-1601": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 60.0,
        "width_m": 45.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (60x45m core of interlocking bright-floored circular/ovoid stone cells with thick dark basalt walls) bordering a meandering natural pale silt channel on Azraq East basalt plain, with a flanking multi-cell cluster ~90m NW. Zero modern vehicle tracks crossing the chambers in Panel 4 natural-color view; relief=17.2cm.",
    },
    "CHT-MENA-1602": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 50.0,
        "width_m": 38.0,
        "note": "Textbook twin-complex prehistoric basalt dry-stone honeycomb enclosure (50x38m dead-center core of 8+ razor-sharp interlocking polygonal/circular bright-floored chambers, plus a secondary intact twin-lobe enclosure ~35m NE) on Wadi Qattafi basalt plain. Zero modern roads/tracks crossing either complex in Panel 1, 2, or natural-color Panel 4; relief=15.3cm.",
    },
    "CHT-MENA-1603": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_TRACK",
        "note": "Strict red-team kill: real stacked multi-cell basalt enclosure (~55x25m), but a faint straight diagonal modern vehicle track enters from the eastern qa and cuts WSW grazing the southern tip of the basalt mound in Panels 1, 2, and 4.",
    },
    "CHT-MENA-1604": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 105.0,
        "width_m": 75.0,
        "note": "Large prehistoric basalt dry-stone honeycomb enclosure complex (105x75m of dozens of interlocking circular/ovoid stone chambers centered on a flat basalt rise surrounded by pale silt/qa) in Jabal Qurma. Zero modern roads/tracks crossing the site in Panel 4 natural-color view (nearest faint track lies >100m away in NW corner); relief=8.1cm.",
    },
    "CHT-MENA-1605": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_TRACK",
        "note": "Strict red-team kill: real multi-cell basalt enclosure dead-center, but bounded immediately by a straight pale modern vehicle track ~20m east and a wide graded desert road ~35m southwest.",
    },
    "CHT-MENA-1606": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_TRACK",
        "note": "Strict red-team kill: real circular basalt ring (~30m), but a wide bundle of modern vehicle tracks slices NW-SE straight across the entire structure.",
    },
    "CHT-MENA-1607": {
        "status": "KILLED",
        "category": "NATURAL_VEGETATION_SCRUB",
        "note": "Scattered dark green desert shrubs/bushes across a pale silt/playa patch; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1608": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Circular Basalt Ring Enclosure",
        "length_m": 35.0,
        "width_m": 30.0,
        "note": "Crisp prehistoric circular basalt boulder ring enclosure / cairn-ring (35x30m outer wall apron enclosing a hollow ~18m ring with eastern outer lobe cells) perched on a dark basalt knoll in Wadi Rajil. Zero modern roads/tracks anywhere near the structure in Panel 4 natural-color view; relief=25.3cm.",
    },
    "CHT-MENA-1609": {
        "status": "KILLED",
        "category": "NATURAL_VEGETATION_SCRUB",
        "note": "Dense cluster of dark desert shrubs/bushes lining a pale silt margin on Jabal Qurma plain; no stone architecture.",
    },
    "CHT-MENA-1610": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 55.0,
        "width_m": 42.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (55x42m core of 6+ razor-sharp interlocking bright-floored circular/polygonal chambers with thick black basalt walls, plus intact secondary honeycomb clusters ~60m SE and ~65m E) at Wisad Pools. Zero modern roads/tracks crossing the site in Panel 4 natural-color view; relief=19.2cm.",
    },
    "CHT-MENA-1611": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_SILT",
        "note": "Bright pale silt/limestone ridge edge immediately north of CHT-MENA-1608 with no coherent dry-stone enclosure walls at the crosshair.",
    },
    "CHT-MENA-1612": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_SCRUB",
        "note": "Curved pale silt/playa blowout rimmed by scattered dark desert scrub bushes; zero anthropogenic architecture.",
    },
    "CHT-MENA-1613": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_WADI",
        "note": "Bright pale silt/playa junction blowout beside a dry wadi with zero dry-stone walls.",
    },
    "CHT-MENA-1614": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY",
        "note": "Natural sinuous dry wadi channel / basalt escarpment edge winding SW-NE; no enclosure walls.",
    },
    "CHT-MENA-1615": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_TRACK",
        "note": "Irregular dark basalt outcrop patches with pale silt scatter and straight linear track crossing SW.",
    },
    "CHT-MENA-1616": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 95.0,
        "width_m": 70.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (95x70m dense grid of 15+ razor-sharp interlocking bright-floored circular/polygonal chambers with thick black basalt walls and flanking eastern cells) on Wadi Rajil basalt plain. Main core complex is pristine in Panel 4 natural-color view; relief=27.8cm.",
    },
    "CHT-MENA-1617": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_WADI",
        "note": "Bright circular silt/playa pan at the center of radiating natural basalt drainage braids with a thin diagonal track entering NNE.",
    },
    "CHT-MENA-1618": {
        "status": "KILLED",
        "category": "NATURAL_WADI_BRAIDS_AND_ROAD",
        "note": "Parallel natural basalt/aeolian drainage ridges with a wide bright modern road running WNW-ESE immediately south.",
    },
    "CHT-MENA-1619": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY",
        "note": "Natural pale wadi/mudflat channel running NW-SE between dark basalt banks with scattered cobbles and scrub.",
    },
    "CHT-MENA-1620": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_NOISE",
        "note": "Dark basalt slope with faint curving drainage braids and no coherent dry-stone walls at the crosshair.",
    },
    "CHT-MENA-1621": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 50.0,
        "width_m": 35.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (50x35m dead-center core of 6-7 razor-sharp interlocking bright-floored circular/polygonal chambers with thick black basalt walls, plus secondary intact enclosure clusters ~80m WNW and ~85m SW) on Wadi Rajil basalt plain. Zero modern roads/tracks crossing the core in Panel 4 natural-color view; relief=18.7cm.",
    },
    "CHT-MENA-1622": {
        "status": "KILLED",
        "category": "OFF_CENTER_OR_AMBIGUOUS_CAIRN",
        "note": "Strict red-team kill: isolated small ~15m dark ring/pit with pale silt center ~150m south of CHT-MENA-1603; ambiguous cairn vs. natural basalt blowout at 0.51 m/px.",
    },
    "CHT-MENA-1623": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NATURAL_RIDGES",
        "note": "Parallel basalt drainage ridges cutting NW-SE with a faint N-S linear track running straight through the crosshair.",
    },
    "CHT-MENA-1624": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 48.0,
        "width_m": 40.0,
        "note": "Museum-grade twin prehistoric basalt dry-stone honeycomb enclosure complex (48x40m dead-center core of 6-8 razor-sharp interlocking bright-floored circular/polygonal chambers, plus an intact secondary ~35x28m circular honeycomb enclosure ~45m W; ~545m N of CHT-MENA-1602) on Wadi Qattafi basalt plain. Zero modern roads/tracks crossing either complex in Panel 4 natural-color view; relief=11.1cm.",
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
                f"({v['length_m']}x{v['width_m']}m, min_disc_dist={min_d:.0f}m)"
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
        "corridor": "Harrat al-Sham (Wadi Rajil, Wisad Pools, Wadi Qattafi, Jabal Qurma, Azraq East)",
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
