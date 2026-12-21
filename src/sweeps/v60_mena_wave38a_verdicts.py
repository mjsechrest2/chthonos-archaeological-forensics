"""Apply 100% visual Red-Team verdicts for MENA Wave 38A (CHT-MENA-5201..5236),
write data/processed/v60_mena_wave38a_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v60_mena_wave38a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v60_mena_wave38a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5201": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Row of scattered dark basalt clumps/shrubs along a pale silt strip (Wadi Rajil North Core 32); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5202": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Jagged natural dark basalt outcrop margin against bright pale silt (Far East Basalt Core 45); zero enclosure walls.",
    },
    "CHT-MENA-5203": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Blurry bright pale oval silt/blowout patch in dark basalt (Wadi Rajil East Core 43); zero coherent masonry.",
    },
    "CHT-MENA-5204": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STRIATIONS",
        "note": "Wavy natural basalt pressure ridges and drainage striations (NE Harrat Basalt 24); zero prehistoric walls.",
    },
    "CHT-MENA-5205": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright pale silt/blowout spot inside blurry dark basalt (Wadi Rajil East Core 03); zero stacked dry-stone walls.",
    },
    "CHT-MENA-5206": {
        "status": "KILLED",
        "category": "MODERN_PIT_OR_BLOWOUT",
        "note": "Bright white disturbed silt/quarry blowout with straight vertical track/artifact (Wadi Rajil East Core 38).",
    },
    "CHT-MENA-5207": {
        "status": "KILLED",
        "category": "NATURAL_DARK_BLOB",
        "note": "Solid dark blob/depression/shadow on flat pale silt (Wadi Rajil North Core 32); zero enclosure wall geometry.",
    },
    "CHT-MENA-5208": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright pale disturbed spot inside blurry dark basalt (Wadi Rajil East Core 33); zero coherent masonry.",
    },
    "CHT-MENA-5209": {
        "status": "KILLED",
        "category": "MODERN_DISTURBED_PITS",
        "note": "Cluster of bright white circular modern pits/tanks/blowouts on disturbed pale ground (Wadi Rajil North Core 37).",
    },
    "CHT-MENA-5210": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural linear basalt and silt ridges (Far East Basalt Core 35); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-5211": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_TRACK",
        "note": "Curved dark basalt patch beside a straight track/faint contour (Wadi Rajil North Core 52); zero enclosure walls.",
    },
    "CHT-MENA-5212": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Blurry dark reddish basalt ridge/outcrop (Far East Basalt Core 05); zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5213": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Elongated pale silt ridge bordered by natural dark basalt edges (Wadi Rajil North Core 47); zero enclosure walls.",
    },
    "CHT-MENA-5214": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Full-plate Panel 1/4 check kills: scattered dark basalt boulders/shrubs across pale silt pockets flanked by natural curved drainage flats extending off-frame (Wadi Rajil North Core 12); zero stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5215": {
        "status": "KILLED",
        "category": "NATURAL_CALCRETE_CHANNEL_LOOP",
        "note": "Full-plate Panel 1/4 check kills: broad pale calcrete/silt drainage bands sweeping continuously from the NW around a natural dark basalt knob (Wadi Rajil North Core 47); lacks crisp thin dark basalt stacked-stone walls of a desert kite or prehistoric enclosure.",
    },
    "CHT-MENA-5216": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulder field (Wadi Rajil North Core 07); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5217": {
        "status": "KILLED",
        "category": "NATURAL_ROCKY_RIDGE",
        "note": "Blurry natural rocky basalt ridge (Far East Basalt Core 40); zero enclosure walls.",
    },
    "CHT-MENA-5218": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_TRACK",
        "note": "Straight dark modern road/track cutting diagonally across pale/dark basalt (Wadi Rajil North Core 42).",
    },
    "CHT-MENA-5219": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright pale oval silt/blowout patch with straight edge (Wadi Rajil East Core 43); zero coherent masonry.",
    },
    "CHT-MENA-5220": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright white irregular silt blowout (Wadi Rajil East Core 33); zero enclosure walls.",
    },
    "CHT-MENA-5221": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Noisy mottled basalt and silt texture (Far East Basalt Core 30); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5222": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_OR_RIDGES",
        "note": "Intersecting straight dark tracks/ridges (NE Harrat Basalt 34); zero prehistoric masonry.",
    },
    "CHT-MENA-5223": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Noisy blurry dark basalt mottling (Far East Basalt Core 40); zero coherent enclosure walls.",
    },
    "CHT-MENA-5224": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CUT",
        "note": "Straight white track cutting across dark basalt outcrop (Wadi Rajil Core 21).",
    },
    "CHT-MENA-5225": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STRIATIONS",
        "note": "Oriented parallel natural basalt striations/ridges (Far East Basalt Core 35); zero enclosure walls.",
    },
    "CHT-MENA-5226": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT",
        "note": "Full-plate Panel 1/4 check kills: irregular eroded pale silt pockets between dark basalt ridges/boulders (Wadi Rajil Core 06); zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5227": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Irregular dark basalt clumps and mottling (Far East Basalt Core 30); zero coherent enclosure walls.",
    },
    "CHT-MENA-5228": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders and mottling (Wadi Rajil North Core 17); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5229": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders and mottling (Wadi Rajil North Core 17); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5230": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Smooth curved bright channel/wadi cut edge (Far East Basalt Core 40); zero prehistoric masonry.",
    },
    "CHT-MENA-5231": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Irregular pale silt ridge bordered by dark basalt (NE Harrat Basalt 04); zero enclosure walls.",
    },
    "CHT-MENA-5232": {
        "status": "KILLED",
        "category": "NATURAL_BLOWOUT_AND_TRACKS",
        "note": "Bright white blowout/clearing with radiating tracks (Wadi Rajil Core 51); zero coherent dry-stone walls.",
    },
    "CHT-MENA-5233": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Dark linear shadow/ridge (Far East Basalt Core 45); zero coherent enclosure walls.",
    },
    "CHT-MENA-5234": {
        "status": "KILLED",
        "category": "MODERN_DISTURBED_PITS",
        "note": "Bright white oval modern pits/structures in blurry basalt (Wadi Rajil East Core 13).",
    },
    "CHT-MENA-5235": {
        "status": "KILLED",
        "category": "OFF_CENTER_DETECTION_ON_LAVA_EDGE",
        "note": "Full-plate Panel 1/4 check kills detection as off-center: crosshair sits on the dark basalt promontory rim immediately north of a pale qa' pan, ~35 m SE (~20 m W, ~29 m N offset) of a genuine-looking multi-cell circular prehistoric basalt enclosure cluster. Killed without coordinate fuzzing; recommend future targeted re-centering on the NW cluster.",
    },
    "CHT-MENA-5236": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulder cluster on pale silt (Wadi Rajil North Core 07); zero coherent enclosure walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 38A partition!"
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
