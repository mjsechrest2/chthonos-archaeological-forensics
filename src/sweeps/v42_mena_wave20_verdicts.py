"""Apply 100% visual Red-Team verdicts for MENA Wave 20 (CHT-MENA-1701..1728),
write data/processed/v42_mena_wave20_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v42_mena_wave20_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v42_mena_wave20_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-1701": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Concentric Ring & Honeycomb Basalt Enclosure Complex",
        "length_m": 60.0,
        "width_m": 45.0,
        "note": "Museum-grade prehistoric basalt dry-stone concentric ring and multi-cell honeycomb enclosure complex (60x45m dead-center cluster of crisp circular bright-floored stone cells, immediately north of an intact ~55m concentric double-ring basalt wheel enclosure) on Wadi Rajil basalt plain. Zero modern tracks crossing any chamber in Panel 4 natural-color view; relief=25.5cm.",
    },
    "CHT-MENA-1702": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 55.0,
        "width_m": 45.0,
        "note": "Crisp prehistoric basalt dry-stone circular/polygonal honeycomb enclosure complex (55x45m core of interlocking bright-floored circular chambers with thick dark basalt walls) bordering pale silt/qa to the east on Wadi Qattafi basalt plain. Zero modern roads/tracks crossing the site in Panel 4 natural-color view; relief=19.2cm.",
    },
    "CHT-MENA-1703": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_ADJACENT_TO_MODERN_CORRAL_OR_TRACK",
        "note": "Strict red-team kill: impressive prehistoric honeycomb basalt enclosure dead-center, but a bright crisp white trapezoidal/rectangular modern fenced corral or freshly bulldozed wall loop sits immediately against the southern edge (~40m S of core) in Panels 1 and 4.",
    },
    "CHT-MENA-1704": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_BASALT_RISE",
        "note": "Soft pale silt/playa pan ring surrounding a diffuse dark rise on Jabal Qurma plain; zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-1705": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_SCRUB",
        "note": "Branching pale sandy dry wadi channel lined with scattered dark green desert shrubs/bushes; zero anthropogenic masonry.",
    },
    "CHT-MENA-1706": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Twin Circular Basalt Ring Enclosure Complex",
        "length_m": 45.0,
        "width_m": 25.0,
        "note": "Crisp twin-chamber prehistoric circular basalt boulder ring enclosure complex (45x25m stacked figure-8 pair of bright-floored dry-stone rings dead-center, ~130m SSW of CHT-MENA-1701, flanked by the intact ~55m concentric double-ring basalt wheel ~50m NNE and another multi-cell cluster ~80m S) on Wadi Rajil basalt plain. Zero modern roads/tracks crossing any structure in Panel 4 natural-color view; relief=26.0cm.",
    },
    "CHT-MENA-1707": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 75.0,
        "width_m": 55.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (75x55m core spanning dead-center ring-pair and adjoining dense ~60x50m eastern grid of 10+ razor-sharp interlocking polygonal/circular bright-floored chambers, plus flanking western cluster) on Jabal Qurma basalt plain. Zero modern roads/tracks anywhere near the site in Panel 4 natural-color view; relief=20.2cm.",
    },
    "CHT-MENA-1708": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Circular Basalt Ring Enclosure Complex",
        "length_m": 45.0,
        "width_m": 38.0,
        "note": "Textbook isolated prehistoric circular basalt ring / multi-cell enclosure (45x38m outer dry-stone apron enclosing 6-8 bright-floored ovoid chambers arranged in a tight ring) perched on a dark basalt rise facing pale silt to the east in Wadi Rajil. Zero modern roads/tracks anywhere near the structure in Panel 4 natural-color view; relief=15.9cm.",
    },
    "CHT-MENA-1709": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 65.0,
        "width_m": 55.0,
        "note": "Crisp prehistoric basalt dry-stone honeycomb enclosure complex (65x55m core of interlocking bright-floored circular/ovoid stone chambers with thick black basalt walls and faint curvilinear stone wall extending SE) bordering a pale silt/qa pan to the NE in Azraq East. Zero modern vehicle tracks crossing the site in Panel 4 natural-color view; relief=22.1cm.",
    },
    "CHT-MENA-1710": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NATURAL_RIDGES",
        "note": "Straight linear modern vehicle track bundle cutting SSW-NNE directly across the crosshair through parallel basalt/aeolian drainage ridges.",
    },
    "CHT-MENA-1711": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_SILT",
        "note": "Irregular dark basalt outcrop patch amid pale silt channels; no coherent dry-stone walls.",
    },
    "CHT-MENA-1712": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_BLOWOUT",
        "note": "Bright pale silt/playa patch bisected immediately by a wide curved double-track modern road/rut running NW-SE.",
    },
    "CHT-MENA-1713": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_WADI",
        "note": "Parallel NW-SE linear tracks/drainage cuts emerging into a bright pale silt blowout; zero dry-stone enclosure walls at the crosshair.",
    },
    "CHT-MENA-1714": {
        "status": "KILLED",
        "category": "MODERN_ORTHOGONAL_COMPOUND",
        "note": "Strict red-team kill: razor-sharp rectangular walled enclosure (~40x35m) with ruler-straight double walls, crisp 90-degree corners, bright white/blue-tinted roofed structure in NE corner, and internal orthogonal layout — modern compound/ruin rather than prehistoric basalt honeycomb architecture.",
    },
    "CHT-MENA-1715": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_SILT",
        "note": "Mottled dark basalt rubble beside a bright pale silt patch on Jabal Qurma plain; no coherent enclosure walls.",
    },
    "CHT-MENA-1716": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NATURAL_RIDGES",
        "note": "Wide multi-track modern desert road/rut slicing NW-SE straight through the crosshair and curving ESE.",
    },
    "CHT-MENA-1717": {
        "status": "KILLED",
        "category": "AMBIGUOUS_BASALT_KNOLL_NO_CRISP_WALLS",
        "note": "Strict red-team kill: thick dark amorphous basalt mound/knoll (~50m) with pale interior; ambiguous between eroded natural knoll and collapsed cairn with no crisp interlocking dry-stone walls in Panel 4 natural-color view.",
    },
    "CHT-MENA-1718": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_ESCARPMENT_EDGE",
        "note": "Sharp N-S geological boundary between pale silt plain (west) and dark basalt pavement (east); zero anthropogenic architecture.",
    },
    "CHT-MENA-1719": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Circular Basalt Ring & Honeycomb Enclosure Complex",
        "length_m": 50.0,
        "width_m": 45.0,
        "note": "Museum-grade prehistoric basalt dry-stone circular ring and adjoining honeycomb enclosure complex (dead-center ~28x24m razor-sharp boulder ring with dark perimeter cairns, flanked ~45m NNE by a textbook ~50x45m 5-cell polygonal honeycomb enclosure, ~30m W by an ~18m ring, and ~85m E by a ~22m ring; ~185m SW of CHT-MENA-1707) on Jabal Qurma basalt plain. Zero modern roads/tracks anywhere near the site in Panel 4 natural-color view; relief=24.7cm.",
    },
    "CHT-MENA-1720": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_WADI",
        "note": "Bright pale silt/playa blowout in a narrow wadi constriction on Wadi Qattafi plain; zero stone walls.",
    },
    "CHT-MENA-1721": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_WADI",
        "note": "Bright pale silt/playa patch crossed by winding dark basalt drainage braids on Azraq East plain; no dry-stone architecture.",
    },
    "CHT-MENA-1722": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 52.0,
        "width_m": 42.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (52x42m dead-center core of 8+ razor-sharp interlocking bright-floored circular/polygonal chambers with thick black basalt walls, plus a secondary intact multi-cell cluster ~75m S across a pale silt rise) on Azraq East basalt plain. Zero modern roads/tracks crossing either complex in Panel 4 natural-color view; relief=24.0cm.",
    },
    "CHT-MENA-1723": {
        "status": "KILLED",
        "category": "AMBIGUOUS_BASALT_KNOLL_NO_CRISP_WALLS",
        "note": "Dark eroded basalt mound/knoll with two tiny dark pits/cairns on the crest; no coherent interlocking dry-stone enclosure wall system visible in Panel 4 natural-color view.",
    },
    "CHT-MENA-1724": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_SCRUB",
        "note": "Sinuous pale dry wadi channel dotted with dark green desert shrubs/bushes on Jabal Qurma plain; zero stone architecture.",
    },
    "CHT-MENA-1725": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_BASALT_OUTCROP",
        "note": "Bright pale silt/playa patch next to a dark basalt rise on Jabal Qurma plain; no dry-stone walls.",
    },
    "CHT-MENA-1726": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_BLOWOUT",
        "note": "Faint straight linear modern track cutting WSW-ENE straight across the crosshair through pale silt and dark basalt scatter.",
    },
    "CHT-MENA-1727": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE_AND_SCRUB",
        "note": "Smooth curved shoreline of a bright pale silt/playa (qa) meeting a basalt cobble edge with scattered shrubs at Wisad Pools; zero enclosure walls.",
    },
    "CHT-MENA-1728": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_SCRUB",
        "note": "Braided N-S pale wadi channel lined with dark green desert shrubs on Jabal Qurma plain; zero anthropogenic masonry.",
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
