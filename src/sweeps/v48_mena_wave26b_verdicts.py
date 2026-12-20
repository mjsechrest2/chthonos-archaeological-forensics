"""Apply 100% visual Red-Team verdicts for MENA Wave 26B (CHT-MENA-2901..2936),
write data/processed/v48_mena_wave26b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v48_mena_wave26b_sweep import (
    DATA_DIR,
    IRONCLAD_MIN_BF,
    IRONCLAD_MIN_PROB,
    IRONCLAD_MIN_SNR,
    IRONCLAD_MIN_SYM,
    MAX_LAT,
    MAX_LON,
    OUT_CANDS_CSV,
    OUT_CANDS_JSON,
    OUT_STATS_JSON,
    PLATES_DIR,
    WAVE_TAG,
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v48_mena_wave26b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2901": {
        "status": "KILLED",
        "category": "NATURAL_ROCK_OUTCROP_AND_SCRUB",
        "note": "Natural dark volcanic rock mound/outcrop (~22m) surrounded by pale sand and scattered desert shrubs near a steep wadi scarp east; zero coherent dry-stone masonry walls.",
    },
    "CHT-MENA-2902": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Dense natural patch of dark desert shrubs on a pale sandy flat; zero masonry walls.",
    },
    "CHT-MENA-2903": {
        "status": "KILLED",
        "category": "NATURAL_BEDROCK_FRACTURES",
        "note": "Natural fractured sedimentary bedrock strata/jointing ridges intersecting diagonally; zero archaeological structure.",
    },
    "CHT-MENA-2904": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Smooth pale natural silt pan/blowout (~80m) bordered by dark rocky/gravel rim and wadi bank; zero sharp dry-stone masonry walls.",
    },
    "CHT-MENA-2905": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Unmistakable razor-straight modern graded highway/pipeline embankment cutting SW-NE straight through the crosshair with intersecting vehicle tracks.",
    },
    "CHT-MENA-2906": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Sinuous bright pale sandy wadi channel dotted with dark desert shrubs cutting SW-NE directly through crosshair.",
    },
    "CHT-MENA-2907": {
        "status": "KILLED",
        "category": "NATURAL_MESA_SCARP",
        "note": "Natural eroded sedimentary escarpment/ridge and incised gullies; zero dry-stone masonry walls.",
    },
    "CHT-MENA-2908": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Smooth pale natural silt/playa lobe bordered by low gravel/scrub rim; zero coherent masonry walls.",
    },
    "CHT-MENA-2909": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Curved natural cluster of dark desert shrubs along a sandy wash margin; zero masonry.",
    },
    "CHT-MENA-2910": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_OUTCROP",
        "note": "Natural patch of scattered dark desert shrubs/boulders and shallow sandy swales; zero closed enclosure walls.",
    },
    "CHT-MENA-2911": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Pale rounded natural silt patch with faint diffuse edges and nearby parallel linear track/scarp SW; zero sharp masonry.",
    },
    "CHT-MENA-2912": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_MODERN_TRACK",
        "note": "Crisp straight diagonal dark shrub-lined embankment/track cutting NW-SE immediately below crosshair amid scattered desert shrubs.",
    },
    "CHT-MENA-2913": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Narrow sinuous shrub-lined sandy wadi drainage cutting NW-SE through crosshair; zero masonry.",
    },
    "CHT-MENA-2914": {
        "status": "KILLED",
        "category": "MODERN_AGRICULTURE",
        "note": "Unmistakable modern gridded olive orchard/plantation with straight irrigation canals and farm roads.",
    },
    "CHT-MENA-2915": {
        "status": "KILLED",
        "category": "NATURAL_BADLANDS_RIDGES",
        "note": "Natural eroded parallel sandstone/limestone badlands ridges and shadow gullies; zero masonry.",
    },
    "CHT-MENA-2916": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Razor-straight modern graded road/pipeline cutting NW-SE straight through the crosshair, intersecting a dirt track.",
    },
    "CHT-MENA-2917": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_TRACKS",
        "note": "Crisp straight diagonal modern vehicle road/tracks cutting NW-SE immediately east of crosshair with secondary tracks intersecting center.",
    },
    "CHT-MENA-2918": {
        "status": "KILLED",
        "category": "NATURAL_BEDROCK_FRACTURES",
        "note": "Natural fractured sedimentary bedrock strata/jointing ridges across the entire frame; zero archaeological structure.",
    },
    "CHT-MENA-2919": {
        "status": "KILLED",
        "category": "MODERN_RECTANGULAR_EXCAVATIONS",
        "note": "Razor-sharp modern rectangular excavated basins/water cisterns/bermed pits with right-angled straight earthen walls and a straight vehicle track leading directly into them from the north.",
    },
    "CHT-MENA-2920": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Wide braided bundle of straight parallel modern vehicle tracks cutting NNW-SSE directly along the eastern edge of a pale silt/rock patch.",
    },
    "CHT-MENA-2921": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Same wide braided bundle of straight parallel modern vehicle tracks cutting NNW-SSE immediately east of crosshair (duplicate corridor of CHT-MENA-2920).",
    },
    "CHT-MENA-2922": {
        "status": "KILLED",
        "category": "MODERN_PIPELINE_OR_ROAD",
        "note": "Unmistakable wide multi-track modern graded road/pipeline corridor cutting WSW-ENE straight through the center of the frame.",
    },
    "CHT-MENA-2923": {
        "status": "KILLED",
        "category": "MODERN_TRACK_JUNCTION",
        "note": "Crisp intersecting straight modern dirt tracks meeting at a branching sandy drainage gully SW of center; zero masonry.",
    },
    "CHT-MENA-2924": {
        "status": "KILLED",
        "category": "MODERN_ROAD_ADJACENT",
        "note": "Razor-straight wide N-S modern graded road/berm passes ~45m west of a natural braided sandy gravel bar/wadi island.",
    },
    "CHT-MENA-2925": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Pale sandy/silt blowout lobe with faint diffuse edges and a straight thin track NW; zero sharp masonry.",
    },
    "CHT-MENA-2926": {
        "status": "KILLED",
        "category": "MODERN_AGRICULTURE_AND_BUILDING",
        "note": "Unmistakable modern gridded orchard, long blue-roofed farm shed/greenhouse, and dark lined irrigation pond.",
    },
    "CHT-MENA-2927": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_MODERN_TRACK",
        "note": "Irregular natural desert shrub/rock bands on a pale sandy flat bordering a dark silt plain, with a crisp straight NW-SE modern track/fence line visible in the NE corner; zero dry-stone masonry walls.",
    },
    "CHT-MENA-2928": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Narrow sinuous sandy wadi wash lined with scattered dark desert shrubs cutting NW-SE through center.",
    },
    "CHT-MENA-2929": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Dense natural patch of dark desert shrubs on a sandy plain bordering a smooth pale silt lobe NW; zero masonry walls.",
    },
    "CHT-MENA-2930": {
        "status": "KILLED",
        "category": "NATURAL_WADI_AND_MODERN_TRACK",
        "note": "Shrub-lined N-S drainage gully intersected directly at crosshair by crisp straight diagonal modern dirt tracks.",
    },
    "CHT-MENA-2931": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright pale sandy/silt blowout (~30m) on smooth desert plain with straight E-W vehicle track/road ~90m north; zero masonry.",
    },
    "CHT-MENA-2932": {
        "status": "KILLED",
        "category": "MODERN_TRACK_JUNCTION",
        "note": "Crisp straight intersecting modern vehicle tracks meeting right at the dark-basalt/pale-sand margin at crosshair.",
    },
    "CHT-MENA-2933": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Diagonal natural band of scattered dark desert shrubs along a slight sandy ridge; zero masonry walls.",
    },
    "CHT-MENA-2934": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_MOUND",
        "note": "Crisp straight diagonal modern dirt track cutting NW-SE immediately west of a pale rounded silt/mound line; zero dry-stone basalt enclosure masonry.",
    },
    "CHT-MENA-2935": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Natural dense field of dark desert shrubs with bare circular sandy openings on a plain next to a wadi scarp east; zero masonry walls.",
    },
    "CHT-MENA-2936": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Small bright pale sandy blowout along a curved natural wadi bank/scarp; zero coherent dry-stone masonry walls.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 139, f"Expected 139 existing discoveries, got {len(existing_list)}"

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        assert cid in VERDICT_MAP, f"Missing verdict for {cid}"
        assert c["lat"] < MAX_LAT and c["lon"] < MAX_LON, f"{cid} outside partition!"
        v = VERDICT_MAP[cid]
        is_surv = v["status"] == "IRONCLAD_SURVIVOR"
        tmpl = c.get("detector_template_m", c.get("diameter_or_length_m", 0.0))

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
            npz_path = PROJECT_ROOT / c["tile_npz_path"]
            plate_path = PLATES_DIR / f"{cid}.jpg"
            render_candidate_plate(c, npz_path, plate_path)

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
            "scores": c.get("scores", {}),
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
        "partition": f"lat < {MAX_LAT} AND lon < {MAX_LON}",
        "corridor": "Harrat al-Sham South & West (Wadi Qattafi SW, Jabal Qurma East/South, Azraq-Qattafi Margin, South Harrah Basalt)",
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
    print(f"[DONE] Audited={len(verdicts)}, Killed={payload['killed_count']}, Survivors={len(survivors)} ({payload['survival_rate_pct']}%)")
    print(f"       Saved {OUT_VERDICTS_JSON}")


if __name__ == "__main__":
    main()
