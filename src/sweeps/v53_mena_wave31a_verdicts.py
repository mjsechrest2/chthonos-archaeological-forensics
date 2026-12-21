"""Apply 100% visual Red-Team verdicts for MENA Wave 31A (CHT-MENA-3801..3836),
write data/processed/v53_mena_wave31a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v53_mena_wave31a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v53_mena_wave31a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3801": {
        "status": "KILLED",
        "category": "MODERN_ROAD_PROXIMITY",
        "note": "Straight bright modern graded road/pipeline edge cutting directly alongside a natural pale silt patch (Far East Basalt Core 05); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3802": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Amorphous dark basalt outcrop and rocky ridge margin bordering pale silt (Wadi Rajil North Core 22); zero coherent dry-stone walls.",
    },
    "CHT-MENA-3803": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Terrace Multi-Cell Honeycomb Settlement Complex",
        "length_m": 75.0,
        "width_m": 58.0,
        "note": "Crown-jewel museum-grade prehistoric basalt terrace multi-cell honeycomb settlement complex perched on an isolated basalt terrace/island surrounded by pale sandy wadi channels (Wadi Rajil Core 51): ultra-crisp main circular dry-stone ring (~18x16m, thick stacked dark basalt wall, pale cleared interior) dead-on crosshair, contiguous with ~12-18 interlocking circular/polygonal dry-stone chambers extending east/SE (~75x58m overall). Panel 4 raw Esri confirms zero modern roads, vehicle tracks, pipelines, or buildings; relief=13.5cm.",
    },
    "CHT-MENA-3804": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_TRACK",
        "note": "Irregular natural dark basalt ridge with straight vehicle track near NW corner (Wadi Rajil East Core 18); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3805": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Horseshoe Dry-Stone Enclosure Ring",
        "length_m": 18.0,
        "width_m": 16.0,
        "note": "Crisp isolated prehistoric basalt C-shaped/horseshoe dry-stone enclosure ring dead-on crosshair (~18x16m): uniform thick stacked dark basalt arc wall enclosing a flat pale sandy cleared interior opening SW on an undisturbed silt plain (Wadi Rajil Core 21). Nearest track/scarp lies ~80m NE; zero modern roads, buildings, or pipelines in Panel 1 or Panel 4; relief=15.8cm.",
    },
    "CHT-MENA-3806": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHRUB_MOTTLING",
        "note": "Diffuse scattered dark basalt cobbles and shrub pockmarks across pale silt (Wadi Rajil East Core 18); zero dry-stone walls.",
    },
    "CHT-MENA-3807": {
        "status": "KILLED",
        "category": "NATURAL_SILT_RIDGE",
        "note": "Strict red-team kill: Panel 4 raw Esri confirms a sinuous natural bright pale silt/caliche ridge across brown desert soil (NE Harrat Basalt 39); zero stacked dry-stone walls.",
    },
    "CHT-MENA-3808": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_TRACK",
        "note": "Straight vertical dark drainage crack/track flanked by scattered dark basalt cobbles (NE Harrat Basalt 54); zero dry-stone walls.",
    },
    "CHT-MENA-3809": {
        "status": "KILLED",
        "category": "MODERN_PITS_OR_TRACKS",
        "note": "Modern earthen pits/berms directly adjacent to a straight diagonal graded track across pale silt (Wadi Rajil East Core 23).",
    },
    "CHT-MENA-3810": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright white irregular natural pale silt/caliche blowout in dark basalt (Wadi Rajil East Core 33); zero dry-stone walls.",
    },
    "CHT-MENA-3811": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural diagonal dark wadi drainage channel and scattered basalt cobbles (Wadi Rajil North Core 22); zero dry-stone walls.",
    },
    "CHT-MENA-3812": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Honeycomb Settlement Complex",
        "length_m": 72.0,
        "width_m": 62.0,
        "note": "Crown-jewel museum-grade prehistoric basalt multi-cell honeycomb settlement complex dead-on crosshair (~72x62m overall, Wadi Rajil Core 36): ~12-16 ultra-crisp interlocking circular/polygonal stacked dark basalt dry-stone chambers with bright pale sandy cleared interiors (plus a companion cluster ~100m SE in Panel 1). A narrow curving unpaved desert track skirts the eastern ridge margin, not a modern graded road or berm; zero modern buildings or pipelines; relief=22.0cm.",
    },
    "CHT-MENA-3813": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Diffuse natural dark basalt and pale silt mottling (Wadi Rajil East Core 23); zero coherent dry-stone walls.",
    },
    "CHT-MENA-3814": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural dendritic dark wadi drainage channel cutting across pale silt (Wadi Rajil North Core 27); zero dry-stone walls.",
    },
    "CHT-MENA-3815": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STREAKS",
        "note": "Diagonal natural dark basalt streaks and rocky ridges on pale silt (NE Harrat Basalt 24); zero dry-stone walls.",
    },
    "CHT-MENA-3816": {
        "status": "KILLED",
        "category": "NATURAL_SILT_HEADLAND",
        "note": "Strict red-team kill: Panel 4 raw Esri confirms a natural pale silt/caliche headland lobe inside dark basalt (NE Harrat Basalt 09); zero stacked dry-stone walls.",
    },
    "CHT-MENA-3817": {
        "status": "KILLED",
        "category": "NATURAL_WADI_BEND",
        "note": "Natural curved bright pale silt/wadi bend in dark basalt (Wadi Rajil East Core 33); zero dry-stone walls.",
    },
    "CHT-MENA-3818": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright irregular natural pale silt blowout in mottled basalt (Wadi Rajil East Core 23); zero dry-stone walls.",
    },
    "CHT-MENA-3819": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Natural diagonal dark basalt ridge/track across pale silt (Far East Basalt Core 35); zero dry-stone walls.",
    },
    "CHT-MENA-3820": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Strict red-team kill: Panel 4 raw Esri confirms a natural dark basalt flow edge with two irregular dark shrub/erosion tongues on pale qa (Wadi Rajil East Core 18); zero stacked dry-stone walls.",
    },
    "CHT-MENA-3821": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BLOBS",
        "note": "Irregular amorphous dark basalt patches on pale silt (Wadi Rajil Core 46); zero dry-stone walls.",
    },
    "CHT-MENA-3822": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE_AND_TRACKS",
        "note": "Strict red-team kill: Panel 4 raw Esri confirms a natural basalt/silt headland margin with straight modern tracks/corral line in the NW corner of Panel 1 (Wadi Rajil East Core 08); zero crisp stacked dry-stone walls centered on crosshair.",
    },
    "CHT-MENA-3823": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Terrace Twin Figure-8 Dry-Stone Enclosure",
        "length_m": 28.0,
        "width_m": 18.0,
        "note": "Museum-grade prehistoric basalt terrace twin figure-8 dry-stone enclosure dead-on crosshair (~28x18m, Wadi Rajil Core 31): two ultra-crisp interlocking thick stacked dark basalt chambers with pale cleared interiors perched on the western basalt terrace bank overlooking a broad bright sandy Wadi Rajil channel, with companion circular stone rings immediately north (~35-60m N) and south (~60m S) along the same terrace edge in Panel 1 and Panel 4. Zero modern roads, vehicle tracks, buildings, or pipelines; relief=16.9cm.",
    },
    "CHT-MENA-3824": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHRUB_MOTTLING",
        "note": "Scattered natural dark basalt cobbles and shrub mottling on pale silt (Wadi Rajil North Core 47); zero dry-stone walls.",
    },
    "CHT-MENA-3825": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright elongated natural pale silt blowout in dark basalt (Wadi Rajil East Core 48); zero dry-stone walls.",
    },
    "CHT-MENA-3826": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural parallel NW-SE dark basalt ridges and drainage striations (Wadi Rajil East Core 28); zero dry-stone walls.",
    },
    "CHT-MENA-3827": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright white amorphous natural pale silt/caliche patch in basalt (NE Harrat Basalt 09); zero dry-stone walls.",
    },
    "CHT-MENA-3828": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright orange irregular natural silt/caliche blowout on dark basalt (Wadi Rajil East Core 48); zero dry-stone walls.",
    },
    "CHT-MENA-3829": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural curving dark basalt flow edge bordering pale silt (Wadi Rajil East Core 18); zero dry-stone walls.",
    },
    "CHT-MENA-3830": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Circular Ring Cairn / Tower Enclosure",
        "length_m": 16.0,
        "width_m": 16.0,
        "note": "Museum-grade prehistoric basalt circular ring cairn / desert tower enclosure dead-on crosshair (~16x16m core ring with ~45-55m subtle concentric basalt apron, Wadi Rajil Core 46): crisp weathered stacked stone ring enclosing a bright pale sandy interior with a dark central boulder/chamber/shadow, set on undisturbed dark Harrat al-Sham basalt plateau. Zero modern roads, vehicle tracks, buildings, or pipelines in Panel 1 or Panel 4; relief=25.0cm.",
    },
    "CHT-MENA-3831": {
        "status": "KILLED",
        "category": "MODERN_TRACK_NOISE",
        "note": "Noisy mottled dark basalt crossed by faint criss-crossing modern vehicle tracks (Wadi Rajil North Core 07); zero coherent dry-stone walls.",
    },
    "CHT-MENA-3832": {
        "status": "KILLED",
        "category": "NATURAL_SILT_CHANNEL",
        "note": "Broad bright vertical natural pale silt pan/channel between basalt slopes (Wadi Rajil North Core 17); zero dry-stone walls.",
    },
    "CHT-MENA-3833": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BAND",
        "note": "Blurry bright vertical natural silt band/edge in low-contrast basalt (Wadi Rajil East Core 53); zero dry-stone walls.",
    },
    "CHT-MENA-3834": {
        "status": "KILLED",
        "category": "MODERN_ROAD_BISECTION",
        "note": "Strict red-team kill: although a multi-cell basalt enclosure cluster (~50x35m) is present, a ruler-straight bright white diagonal modern graded dirt road cuts directly through the SE side of the structure in Panel 1, Panel 2, and Panel 4 (Wadi Rajil Core 01).",
    },
    "CHT-MENA-3835": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Diffuse natural dark basalt cobble and pale silt mottling (Wadi Rajil North Core 02); zero coherent dry-stone walls.",
    },
    "CHT-MENA-3836": {
        "status": "KILLED",
        "category": "MODERN_TRACK_NETWORK",
        "note": "Noisy dark basalt crossed by multiple straight bright modern vehicle tracks/trails (Wadi Rajil North Core 57); zero dry-stone walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 31A partition!"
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
