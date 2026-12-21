"""Apply 100% visual Red-Team verdicts for MENA Wave 35A (CHT-MENA-4601..4636),
write data/processed/v57_mena_wave35a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v57_mena_wave35a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v57_mena_wave35a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4601": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_AND_TRACKS",
        "note": "Modern graded earthwork, linear embankments, and crossing vehicle tracks (Wadi Rajil East Core 53); zero prehistoric stacked dry-stone masonry.",
    },
    "CHT-MENA-4602": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Compound / Enclosure Cluster",
        "length_m": 70.0,
        "width_m": 45.0,
        "note": "Museum-grade prehistoric Harrat al-Sham basalt multi-cell compound / enclosure cluster dead-on crosshair (~70x45m core cluster, Wadi Rajil Core 46): 8-10 crisp interconnected circular/sub-circular dark stacked basalt dry-stone enclosure cells with bright pale cleared floors, plus satellite circular cells ~30m SW and additional rings extending SSW. Panel 4 raw Esri confirms zero modern paved roads, buildings, bulldozed tracks, or pipelines. Relief=34.2cm, SNR=12.85σ, SYM=0.821, BF=15.386, P=0.8437.",
    },
    "CHT-MENA-4603": {
        "status": "KILLED",
        "category": "MODERN_FEATURE_AND_TRACKS",
        "note": "Full-plate Panel 4 check kills: ruler-straight N-S/NE-SW vehicle tracks cross the north and west flanks, and the triangular pale patch with isolated dark spots (shrubs/boulders) along its perimeter lacks cohesive prehistoric stacked dry-stone walls (Wadi Rajil East Core 03).",
    },
    "CHT-MENA-4604": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Blurry dark basalt spots on pale silt blowout (Wadi Rajil North Core 57); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4605": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_TRACK",
        "note": "Eroded pale silt margin/slope with linear desert track crossing bottom (Wadi Rajil East Core 23); zero dry-stone masonry.",
    },
    "CHT-MENA-4606": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Scattered dark basalt cobbles on pale silt with faint straight linear tracks at top (NE Harrat Basalt 49); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4607": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Natural scattered basalt cobbles and pale silt blowout (Far East Basalt Core 15); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4608": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Irregular dark basalt outcrop/scree mottling on pale silt (Wadi Rajil North Core 52); zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-4609": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_CHANNEL",
        "note": "Linear diagonal ridge/road/wadi channel cutting NE-SW across frame (NE Harrat Basalt 04); zero prehistoric enclosure walls.",
    },
    "CHT-MENA-4610": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_AND_VEHICLES",
        "note": "Obvious modern bright rectangular tanks/trailers/vehicles at bottom adjacent to bright white circular pit/berm (Wadi Rajil East Core 53).",
    },
    "CHT-MENA-4611": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_QUARRY",
        "note": "Disturbed pale earthen embankment/quarry ridge (Wadi Rajil East Core 18); zero stacked prehistoric dry-stone masonry.",
    },
    "CHT-MENA-4612": {
        "status": "KILLED",
        "category": "MODERN_BERMS_AND_ROADS",
        "note": "Modern earthen pit/embankment flanked by straight graded roads/tracks (Wadi Rajil East Core 48).",
    },
    "CHT-MENA-4613": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Blurry low-contrast dark basalt/silt mottling (Wadi Rajil East Core 28); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4614": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_AND_TRACKS",
        "note": "Modern graded ridges/berms with sweeping tracks (Wadi Rajil East Core 43); zero prehistoric dry-stone walls.",
    },
    "CHT-MENA-4615": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_AND_TRACKS",
        "note": "Modern earthen mounds/berms with linear vehicle tracks (Wadi Rajil East Core 43); zero prehistoric dry-stone walls.",
    },
    "CHT-MENA-4616": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_BASALT",
        "note": "Bright curved modern road/track cutting across scattered basalt cobbles (NE Harrat Basalt 54); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-4617": {
        "status": "KILLED",
        "category": "NATURAL_SILT_OR_EARTHWORK",
        "note": "Irregular pale mottled mounds/outcrop on dark basalt (Wadi Rajil East Core 48); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4618": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_BASALT",
        "note": "Ruler-straight N-S/diagonal modern track cutting through basalt cobble mottling (NE Harrat Basalt 44); zero enclosure walls.",
    },
    "CHT-MENA-4619": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Compound / Enclosure Cluster",
        "length_m": 80.0,
        "width_m": 65.0,
        "note": "Crisp prehistoric Harrat al-Sham basalt multi-cell ring enclosure / compound cluster dead-on crosshair (~80x65m overall, Wadi Rajil North Core 27): 12+ interconnected circular/ovoid dark stacked basalt dry-stone cells with bright pale cleared floors wrapping around a central cleared court. Panel 4 raw Esri confirms an undisturbed arid basalt plateau with zero modern paved roads, buildings, bulldozed embankments, or pipelines. Relief=5.5cm, SNR=8.20σ, SYM=0.861, BF=13.925, P=0.8117.",
    },
    "CHT-MENA-4620": {
        "status": "KILLED",
        "category": "MODERN_BERM_AND_ROADS",
        "note": "Full-plate Panel 4 check kills: huge sweeping modern bulldozed road/berm/pipeline tracks cut across the NE and SW corners surrounding a bright white modern pit/saltpan feature and a large oval graded berm (Wadi Rajil East Core 38).",
    },
    "CHT-MENA-4621": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Scattered dark basalt cobbles on pale silt (NE Harrat Basalt 04); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4622": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Irregular dark basalt/bright silt blowout (NE Harrat Basalt 49); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4623": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_AND_ROADS",
        "note": "Obvious modern graded earthwork/berm complex with ruler-straight wide pale roads (Wadi Rajil East Core 38).",
    },
    "CHT-MENA-4624": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Curved modern graded road/pipeline embankment cutting N-S (Far East Basalt Core 55).",
    },
    "CHT-MENA-4625": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_RIDGE",
        "note": "Irregular eroded pale ridge/outcrop with dark basalt mottling (Far East Basalt Core 10); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4626": {
        "status": "KILLED",
        "category": "MODERN_BERM_AND_PIPELINE",
        "note": "Twin bright ring pits/craters directly beside ruler-straight modern graded berm/road/pipeline (Wadi Rajil East Core 13).",
    },
    "CHT-MENA-4627": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Dark irregular basalt outcrop/shadow on pale silt ridge (Wadi Rajil North Core 17); zero coherent enclosure walls.",
    },
    "CHT-MENA-4628": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Small natural clump of dark basalt boulders on bright pale silt (Wadi Rajil North Core 02); zero dry-stone walls.",
    },
    "CHT-MENA-4629": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_QUARRY",
        "note": "Irregular bright pale earthen mound/quarry pit on dark basalt (Wadi Rajil East Core 23); zero dry-stone masonry.",
    },
    "CHT-MENA-4630": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Circular Ring Enclosure with Pendant Cell",
        "length_m": 32.0,
        "width_m": 28.0,
        "note": "Stunning standalone prehistoric Harrat al-Sham basalt circular ring enclosure dead-on crosshair (~32x28m core ring, Wadi Rajil Core 51) with a crisp internal/NW subsidiary circular chamber (~10-12m across) and adjacent prehistoric basalt enclosures ~70-100m south visible in Panel 1. Panel 4 raw Esri confirms zero modern paved roads, buildings, bulldozed embankments, or pipelines on an undisturbed arid basalt margin. Relief=9.1cm, SNR=8.15σ, SYM=0.742, BF=13.506, P=0.8017.",
    },
    "CHT-MENA-4631": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_AND_EARTHWORK",
        "note": "Full-plate Panel 4 check kills: ruler-straight modern paved/graded highway/pipeline cuts diagonally across the SE corner, and the feature itself is a modern rectilinear earthen berm/excavation trench flanked by parallel tracks (NE Harrat Basalt 29).",
    },
    "CHT-MENA-4632": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Elongated irregular dark basalt ridge/outcrop mottling (NE Harrat Basalt 19); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4633": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_OR_QUARRY",
        "note": "Obvious modern rectangular excavation/compound/structure with straight walls (Wadi Rajil East Core 03).",
    },
    "CHT-MENA-4634": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders across pale silt (Wadi Rajil North Core 37); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4635": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_OR_BERM",
        "note": "Curved pale earthen berm/ridge in disturbed terrain (Wadi Rajil East Core 18); zero stacked prehistoric dry-stone walls.",
    },
    "CHT-MENA-4636": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_TRACK",
        "note": "Blurry dark basalt mottling with straight linear track on right (Wadi Rajil North Core 57); zero dry-stone enclosure walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 35A partition!"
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
