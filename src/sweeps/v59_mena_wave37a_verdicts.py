"""Apply 100% visual Red-Team verdicts for MENA Wave 37A (CHT-MENA-5001..5036),
write data/processed/v59_mena_wave37a_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v59_mena_wave37a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v59_mena_wave37a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5001": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright pale disturbed silt blowout with scattered dark basalt clumps (Wadi Rajil East Core 58); zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5002": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 57); zero coherent enclosure walls.",
    },
    "CHT-MENA-5003": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 17); zero coherent enclosure walls.",
    },
    "CHT-MENA-5004": {
        "status": "KILLED",
        "category": "MODERN_PIT_AND_TRACKS",
        "note": "Bright white disturbed modern pit/spoil pad with straight vertical vehicle tracks (Wadi Rajil East Core 38).",
    },
    "CHT-MENA-5005": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_AND_BERMS",
        "note": "Full-plate Panel 1/4 check kills: twin bright circular modern earthen berms/reservoirs surrounded by ruler-straight vehicle tracks and modern white rectangular structures/containers at SW and NW margins (Wadi Rajil East Core 53).",
    },
    "CHT-MENA-5006": {
        "status": "KILLED",
        "category": "MODERN_PIT_AND_ROAD",
        "note": "Single bright circular modern earthen pit/berm beside ruler-straight double vehicle track (Wadi Rajil East Core 53).",
    },
    "CHT-MENA-5007": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_LOBE",
        "note": "Full-plate Panel 1/4 check kills: irregular dark basalt boulder lobe/terrace tapering NW into smooth pale silt (Wadi Rajil North Core 02); lacks crisp uniform-width stacked dry-stone walls of a desert kite or enclosure.",
    },
    "CHT-MENA-5008": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 57); zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5009": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Irregular natural dark basalt margin and mottling against pale silt (Wadi Rajil North Core 07); zero enclosure walls.",
    },
    "CHT-MENA-5010": {
        "status": "KILLED",
        "category": "MODERN_QUARRY_OR_PIT",
        "note": "Bright white rectangular modern quarry/pit/ramp cut into dark basalt (Wadi Rajil East Core 08).",
    },
    "CHT-MENA-5011": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_OR_QUARRY",
        "note": "Sharp rectilinear modern earthen compound/quarry excavation with deep black shadow (Wadi Rajil East Core 38).",
    },
    "CHT-MENA-5012": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Scattered dark basalt spots and mottling across pale silt (Wadi Rajil North Core 12); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5013": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_OR_RIDGE",
        "note": "Linear N-S natural dark basalt boulder ridge on pale silt (Wadi Rajil East Core 23); zero enclosure walls.",
    },
    "CHT-MENA-5014": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_FLOW_EDGE",
        "note": "Full-plate Panel 1/4 check kills: jagged dendritic dark basalt flow edges and drainage ridges bordering pale calcrete/silt flats extending off-frame (Wadi Rajil North Core 12); zero closed stacked dry-stone masonry cells.",
    },
    "CHT-MENA-5015": {
        "status": "KILLED",
        "category": "NATURAL_BLOWOUT_AND_TRACKS",
        "note": "Bright pale disturbed blowout surrounded by dark linear ridge/tracks (Far East Basalt Core 20); zero prehistoric masonry.",
    },
    "CHT-MENA-5016": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Irregular pale silt blowout cutting through dark basalt (Far East Basalt Core 05); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5017": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STRIATIONS",
        "note": "Blurry natural parallel oriented basalt ridges/striations (Wadi Rajil Core 21); zero enclosure walls.",
    },
    "CHT-MENA-5018": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Noisy low-contrast mottled basalt texture with faint tracks (Far East Basalt Core 25); zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5019": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 52); zero coherent enclosure walls.",
    },
    "CHT-MENA-5020": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CORRIDOR",
        "note": "Irregular pale silt corridor/wadi bed bordered by natural dark basalt edges (Far East Basalt Core 40).",
    },
    "CHT-MENA-5021": {
        "status": "KILLED",
        "category": "MODERN_STRUCTURES_AND_ROADS",
        "note": "Full-plate Panel 1/4 check kills: bright white modern rectangular structures/vehicle with blue tarp at SE edge, ruler-straight graded tracks, and modern twin circular earthen berms (Wadi Rajil East Core 58).",
    },
    "CHT-MENA-5022": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_BERM",
        "note": "Obvious modern graded road/berm cutting diagonally across the frame (Wadi Rajil East Core 53).",
    },
    "CHT-MENA-5023": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 22); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5024": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 32); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5025": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_AND_ROAD",
        "note": "Full-plate Panel 1/4 check kills: ruler-straight dark modern road/track cuts immediately north of an irregular pale eroded bedrock mound/ridge flanked by natural dark basalt bands sweeping SW-NE (Far East Basalt Core 30); zero stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5026": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 22); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5027": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_APRON",
        "note": "Full-plate Panel 1/4 check kills: continuous NW-SE natural basalt ridge/scarp boulder apron overlooking a flat pale silt pan (Wadi Rajil North Core 27); irregular pale openings are eroded natural pockets rather than uniform stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-5028": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_APRON",
        "note": "Full-plate Panel 1/4 check kills: adjacent segment of the same NW-SE natural basalt ridge/scarp boulder apron as 5027 (Wadi Rajil North Core 27); zero crisp uniform-thickness prehistoric dry-stone masonry rings.",
    },
    "CHT-MENA-5029": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_AND_ROAD",
        "note": "Obvious modern graded spoil heaps/earthwork berms immediately west of a ruler-straight N-S road/track bundle (Wadi Rajil East Core 23).",
    },
    "CHT-MENA-5030": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 57); zero coherent enclosure walls.",
    },
    "CHT-MENA-5031": {
        "status": "KILLED",
        "category": "NATURAL_BOULDERS_AND_TRACK",
        "note": "Scattered dark basalt boulders/shrubs beside a straight track (Wadi Rajil North Core 17); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5032": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Irregular dark basalt patch/mottling surrounded by pale silt (Far East Basalt Core 45); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5033": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Blurry dark basalt ridges and mottling (Wadi Rajil Core 16); zero coherent enclosure walls.",
    },
    "CHT-MENA-5034": {
        "status": "KILLED",
        "category": "NATURAL_BOULDERS_AND_TRACK",
        "note": "Scattered dark basalt spots beside a straight vertical track on the right (Wadi Rajil North Core 52); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5035": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACKS",
        "note": "Radiating modern vehicle tracks converging at a small bright spot (Wadi Rajil East Core 13); zero prehistoric masonry.",
    },
    "CHT-MENA-5036": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders/shrubs across pale silt (Wadi Rajil North Core 52); zero coherent enclosure walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 37A partition!"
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
