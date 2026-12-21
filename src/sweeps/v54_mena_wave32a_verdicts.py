"""Apply 100% visual Red-Team verdicts for MENA Wave 32A (CHT-MENA-4001..4036),
write data/processed/v54_mena_wave32a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v54_mena_wave32a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v54_mena_wave32a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4001": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT",
        "note": "Irregular natural pale silt patch surrounded by dark basalt scree (Wadi Rajil East Core 43); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4002": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHRUB_MOTTLING",
        "note": "Scattered dark basalt cobbles and desert shrub mottling beside a bright silt blowout (Far East Basalt Core 50); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-4003": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Curving natural pale silt/marl lobe bordered by dark basalt scree and linear striations (Far East Basalt Core 45); zero dry-stone walls.",
    },
    "CHT-MENA-4004": {
        "status": "KILLED",
        "category": "MODERN_PIT_AND_TRACKS",
        "note": "Full-plate check kills: ruler-straight bright diagonal modern vehicle tracks pass ~25m NE of a dark circular pit/depression/borehole with smooth raised pale rim (Wadi Rajil North Core 37); not stacked prehistoric dry-stone masonry.",
    },
    "CHT-MENA-4005": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright elongated natural pale silt/caliche blowout across dark basalt (Wadi Rajil East Core 13); zero dry-stone walls.",
    },
    "CHT-MENA-4006": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diagonal bright pinched natural pale silt patch on mottled desert soil (Wadi Rajil East Core 38); zero dry-stone walls.",
    },
    "CHT-MENA-4007": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Dense chaotic dark basalt boulder scatter and pale silt pockets (Wadi Rajil Core 56); zero coherent enclosure walls.",
    },
    "CHT-MENA-4008": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Curving natural dark basalt ridge/scree margin next to pale silt (Far East Basalt Core 30); zero dry-stone walls.",
    },
    "CHT-MENA-4009": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Ruler-straight multi-rutted diagonal modern graded road/track bundle cutting directly across frame (Wadi Rajil East Core 03).",
    },
    "CHT-MENA-4010": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Meandering dark natural wadi drainage channel/edge cutting across bright pale silt (Wadi Rajil North Core 27); zero dry-stone walls.",
    },
    "CHT-MENA-4011": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Irregular natural dark basalt outcrop and pale silt pockets (Far East Basalt Core 20); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4012": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Terrace Multi-Cell Honeycomb Settlement Complex",
        "length_m": 125.0,
        "width_m": 75.0,
        "note": "Crown-jewel museum-grade prehistoric Harrat al-Sham basalt terrace multi-cell honeycomb settlement complex dead-on crosshair (~125x75m overall, Wadi Rajil Core 51): 20+ ultra-crisp interlocking circular/polygonal stacked dark basalt dry-stone chambers with bright pale cleared sandy interiors perched directly above a sinuous pale Wadi Rajil channel to the south. Panel 4 raw Esri confirms zero modern graded roads, pipelines, or buildings; only a faint narrow curving desert trail skirts well north (~80m N). Relief=13.8cm, SNR=7.81σ, SYM=0.90.",
    },
    "CHT-MENA-4013": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Forked dark natural drainage/wadi channels incised across flat grey desert silt (Far East Basalt Core 15); zero dry-stone walls.",
    },
    "CHT-MENA-4014": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Smooth natural pale silt/marl margin bounded by dark basalt scree along west and east edges (Far East Basalt Core 45); zero dry-stone walls.",
    },
    "CHT-MENA-4015": {
        "status": "KILLED",
        "category": "SENSOR_GLINT_OR_MODERN_DEBRIS",
        "note": "Blurry low-contrast dark basalt with bright saturated specular glints/modern objects (Wadi Rajil East Core 33); zero dry-stone walls.",
    },
    "CHT-MENA-4016": {
        "status": "KILLED",
        "category": "NATURAL_WADI_BEND",
        "note": "Broad curving natural pale silt/wadi bend bordered by dark basalt gravel (Wadi Rajil East Core 18); zero dry-stone walls.",
    },
    "CHT-MENA-4017": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_TRACK",
        "note": "Full-plate check kills: straight bright diagonal modern vehicle track cutting directly across a pale eroded silt strip in Panel 4 raw Esri (Wadi Rajil Core 51); no crisp stacked dry-stone walls centered on crosshair.",
    },
    "CHT-MENA-4018": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Fuzzy irregular pale silt blowout in low-contrast brown basalt (Wadi Rajil East Core 28); zero dry-stone walls.",
    },
    "CHT-MENA-4019": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CONFLUENCE",
        "note": "Branching dark natural drainage/wadi channels cutting across bright silt (Wadi Rajil East Core 43); zero dry-stone walls.",
    },
    "CHT-MENA-4020": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Wheel Honeycomb Enclosure Complex",
        "length_m": 48.0,
        "width_m": 42.0,
        "note": "Crown-jewel textbook Harrat al-Sham prehistoric basalt multi-cell wheel/honeycomb enclosure complex dead-on crosshair (~48x42m, Wadi Rajil Core 21): 7-8 ultra-crisp interlocking circular/polygonal stacked dark basalt dry-stone chambers with bright pale cleared sandy interiors perched on an isolated basalt spur overlooking pale silt qa/wadi to the east. Panel 4 raw Esri confirms zero modern graded roads, pipelines, or buildings; only faint unpaved desert tracks skirt ~100m NE along the silt margin. Relief=25.8cm, SNR=11.95σ, SYM=0.80.",
    },
    "CHT-MENA-4021": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNELS",
        "note": "Dendritic dark natural drainage cracks and basalt edges across bright silt (Wadi Rajil East Core 43); zero dry-stone walls.",
    },
    "CHT-MENA-4022": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Angular natural dark basalt/scree edge bordering bright flat white silt/marl (Far East Basalt Core 55); zero dry-stone walls.",
    },
    "CHT-MENA-4023": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_OFF_COMPLEX",
        "note": "Full-plate check kills: crosshair lands on a natural pale sandy blowout/saddle crossed by faint converging tracks (~185m N of CHT-MENA-4012, visible at bottom edge of Panel 1); zero dry-stone enclosure centered on crosshair (Wadi Rajil Core 51).",
    },
    "CHT-MENA-4024": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Ruler-straight dark/bright diagonal modern graded track or pipeline scar cutting directly through crosshair (NE Harrat Basalt 44).",
    },
    "CHT-MENA-4025": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Scalloped natural dark basalt flow margin bordering bright smooth pale silt/marl (Far East Basalt Core 35); zero dry-stone walls.",
    },
    "CHT-MENA-4026": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Dense Multi-Cell Honeycomb Settlement Complex",
        "length_m": 135.0,
        "width_m": 110.0,
        "note": "Crown-jewel massive prehistoric Harrat al-Sham basalt dense multi-cell honeycomb settlement complex dead-on crosshair (~135x110m overall, Wadi Rajil Core 16): dozens of ultra-crisp circular and polygonal stacked dark basalt dry-stone chambers with bright pale cleared interiors, including a prominent ~25m oval/circular enclosure immediately south of crosshair, overlooking a sinuous pale sandy Wadi Rajil channel to the SE. Panel 4 raw Esri confirms zero modern asphalt roads, buildings, or pipelines; only faint narrow unpaved desert trails skirt the west/NW margin. Relief=16.9cm, SNR=7.73σ, SYM=0.78.",
    },
    "CHT-MENA-4027": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHRUB_MOTTLING",
        "note": "Diffuse pale silt and dark basalt mottling with faint cracks (Wadi Rajil East Core 18); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4028": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Diffuse mottled dark basalt edge bordering smooth pale silt (Far East Basalt Core 10); zero dry-stone walls.",
    },
    "CHT-MENA-4029": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Sharp natural linear dark basalt spur/edge jutting across smooth pale silt (Far East Basalt Core 50); zero dry-stone walls.",
    },
    "CHT-MENA-4030": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_TRACK",
        "note": "Full-plate check kills: diffuse noisy dark basalt plateau with curving unpaved desert tracks in Panel 1 and Panel 4 raw Esri (Wadi Rajil Core 06); zero coherent stacked dry-stone enclosure centered on crosshair.",
    },
    "CHT-MENA-4031": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Elongated bright pale silt patch in noisy dark basalt with vertical striations (NE Harrat Basalt 54); zero dry-stone walls.",
    },
    "CHT-MENA-4032": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE_AND_TRACK",
        "note": "Low-contrast dark basalt edge beside smooth pale silt crossed by faint straight tracks (Far East Basalt Core 55); zero dry-stone walls.",
    },
    "CHT-MENA-4033": {
        "status": "KILLED",
        "category": "MODERN_EXCAVATED_RESERVOIRS_OR_SINKS",
        "note": "Full-plate check kills: two ultra-smooth dark circular features sit on a flat white marl/silt rim beside a linear black scarp with smooth earthen berms rather than weathered stacked dark basalt dry-stone masonry, and faint modern vehicle tracks run along the ridge to the NE (Far East Basalt Core 35).",
    },
    "CHT-MENA-4034": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BAND",
        "note": "Blurry curving natural pale silt/caliche band across low-contrast brown basalt (Wadi Rajil East Core 28); zero dry-stone walls.",
    },
    "CHT-MENA-4035": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Noisy mottled basalt cobbles bordering a curving dark drainage edge (NE Harrat Basalt 19); zero dry-stone walls.",
    },
    "CHT-MENA-4036": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Irregular natural dark basalt outcrop lobes on pale silt (Far East Basalt Core 20); zero dry-stone enclosure walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 32A partition!"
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
