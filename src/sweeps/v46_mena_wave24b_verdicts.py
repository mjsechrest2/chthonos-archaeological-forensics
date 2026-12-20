"""Apply 100% visual Red-Team verdicts for MENA Wave 24B (CHT-MENA-2501..2536),
write data/processed/v46_mena_wave24b_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v46_mena_wave24b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v46_mena_wave24b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2501": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_AND_TRACK",
        "note": "Natural bright pale silt blowout dotted with dark desert shrubs bordered immediately north by a crisp modern double-track dirt road.",
    },
    "CHT-MENA-2502": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 85.0,
        "width_m": 65.0,
        "note": "Pristine prehistoric basalt dry-stone multi-cell enclosure complex (85x65m dense dark basalt stone-walled cluster of circular/ovoid pale-floored chambers with cellular extensions on the eastern basalt rim) overlooking pale silt flats in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=14.45σ, sym=0.79, relief=16.6cm.",
    },
    "CHT-MENA-2503": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 68.0,
        "width_m": 62.0,
        "note": "Museum-grade prehistoric basalt dry-stone multi-cell enclosure complex (68x62m contiguous cluster of 10-12 razor-sharp interlocking circular/ovoid pale-floored chambers bounded by thick dark basalt walls, with a companion cluster ~80m north) overlooking a bright sandy wadi flat east in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=12.53σ, sym=0.71, relief=24.7cm.",
    },
    "CHT-MENA-2504": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_AGRICULTURE",
        "note": "Modern graded road bordering irrigated agricultural orchards/row-crop plots and planted trees in Azraq East.",
    },
    "CHT-MENA-2505": {
        "status": "KILLED",
        "category": "NATURAL_WADI_RIDGE_AND_SCRUB",
        "note": "Natural curved sandy/gravel wadi ridge dotted with scattered dark desert shrubs (relief=6.4cm); zero masonry.",
    },
    "CHT-MENA-2506": {
        "status": "KILLED",
        "category": "NATURAL_LIMESTONE_OUTCROP",
        "note": "Natural pale fractured limestone/chalk outcrop ridge (~55x22m) amid dark basalt terrain; zero anthropogenic walls or cells.",
    },
    "CHT-MENA-2507": {
        "status": "KILLED",
        "category": "MODERN_ROAD_ADJACENT",
        "note": "Strict red-team kill: crisp wide straight modern graded dirt road/track cuts diagonally NW-SE directly along the northern edge (~15m) of the rocky circular cells.",
    },
    "CHT-MENA-2508": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND",
        "note": "Modern fenced rectangular compound with sharp right-angled walls, modern buildings/structures, trees, and curved vehicle tracks circling the site.",
    },
    "CHT-MENA-2509": {
        "status": "KILLED",
        "category": "MODERN_EXCAVATED_STRUCTURE",
        "note": "Modern rectangular excavated concrete/earth trench or cistern/structure with crisp straight parallel walls and converging modern vehicle tracks.",
    },
    "CHT-MENA-2510": {
        "status": "KILLED",
        "category": "NATURAL_BADLANDS_LEDGES",
        "note": "Natural eroded badlands/sedimentary rock ledges and pale silt patches on a slope in Azraq East; zero anthropogenic dry-stone masonry walls.",
    },
    "CHT-MENA-2511": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 95.0,
        "width_m": 75.0,
        "note": "Textbook museum-grade prehistoric basalt dry-stone multi-cell enclosure complex (95x75m contiguous cluster of 10-14 razor-sharp interlocking circular/ovoid pale-floored chambers bounded by thick dark basalt walls, plus a satellite ring 60m south) perched on a dark basalt rise overlooking a bright sandy flat north in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=13.09σ, sym=0.74, relief=13.2cm.",
    },
    "CHT-MENA-2512": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MESA_SCARP",
        "note": "Natural eroded basalt mesa/scarp edge and pale dendritic silt drainage channels; zero masonry.",
    },
    "CHT-MENA-2513": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_PLAYA_MARGIN",
        "note": "Natural dark basalt flow/fracture slope bordering a bright pale playa silt flat (zero coherent enclosure walls at crosshair).",
    },
    "CHT-MENA-2514": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Flat pale desert gravel plain densely dotted with dark desert shrubs; zero masonry.",
    },
    "CHT-MENA-2515": {
        "status": "KILLED",
        "category": "NATURAL_DRAINAGE_GULLIES",
        "note": "Natural branching rocky drainage gullies/badlands ridges; zero masonry.",
    },
    "CHT-MENA-2516": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACK",
        "note": "Thin straight diagonal modern vehicle track cutting NW-SE across dark desert gravel and scrub (relief=3.5cm).",
    },
    "CHT-MENA-2517": {
        "status": "KILLED",
        "category": "MODERN_DOUBLE_TRACK_ROAD",
        "note": "Curved modern double-track vehicle road curving SW-NE along a pale sandy wadi margin dotted with desert shrubs.",
    },
    "CHT-MENA-2518": {
        "status": "KILLED",
        "category": "NATURAL_LIMESTONE_OUTCROP",
        "note": "Natural pale fractured limestone/chalk outcrop ledges (~38x22m) on dark terrain in Azraq East (same geology as 2506); zero anthropogenic walls.",
    },
    "CHT-MENA-2519": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Basalt Dry-Stone Circular Enclosure",
        "length_m": 18.0,
        "width_m": 15.0,
        "note": "Pristine prehistoric basalt dry-stone circular enclosure (18x15m pale-floored central ring bounded by crisp dark basalt masonry wall) on dark basalt terrain in Jabal Qurma East. Distinct separate monument ~137m east of CHT-MENA-2524. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=8.66σ, sym=0.77, relief=5.8cm.",
    },
    "CHT-MENA-2520": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_SILT_MOUNDS",
        "note": "Crisp modern vehicle double-tracks and curved dirt road immediately west of pale silt/rock mounds.",
    },
    "CHT-MENA-2521": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 68.0,
        "width_m": 58.0,
        "note": "Textbook museum-grade prehistoric basalt dry-stone multi-cell enclosure complex (68x58m contiguous cluster of 8-11 razor-sharp interlocking circular/ovoid pale-floored chambers bounded by thick dark basalt walls) overlooking the bright pale sandy flat north in Wadi Qattafi SW. Distinct separate complex ~135m NE of CHT-MENA-2502. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=12.47σ, sym=0.84, relief=11.2cm.",
    },
    "CHT-MENA-2522": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PLAIN_AND_MODERN_BASIN",
        "note": "Natural pale silt/sand plain with dark rock shadows and a modern rectangular concrete/earth excavated basin/berm in the SW corner.",
    },
    "CHT-MENA-2523": {
        "status": "KILLED",
        "category": "NATURAL_GEOLOGICAL_STRIATIONS",
        "note": "Natural linear geological striations/sand-rock ridges in Jabal Qurma West; zero masonry.",
    },
    "CHT-MENA-2524": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Basalt Dry-Stone Circular Enclosure Cluster",
        "length_m": 45.0,
        "width_m": 32.0,
        "note": "Pristine prehistoric basalt dry-stone enclosure cluster in Jabal Qurma East: crisp 16x15m circular dark-walled basalt ring at crosshair paired with a second 14x13m ring ~22m SE and a prominent 45x40m multi-cell interlocking basalt complex ~55m NW. Distinct separate monument ~137m west of CHT-MENA-2519. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=9.30σ, sym=0.72, relief=6.6cm.",
    },
    "CHT-MENA-2525": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural pale sandy diagonal wadi channel cutting NE-SW through dark basalt slopes (bright sand bar at crosshair); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2526": {
        "status": "KILLED",
        "category": "MODERN_QUARRY_EARTHWORK",
        "note": "Modern bulldozed/graded spoil mounds and sharp linear rectangular excavated pits on the west side of the frame in South Harrah Plains.",
    },
    "CHT-MENA-2527": {
        "status": "KILLED",
        "category": "MODERN_DOUBLE_TRACK_ROAD",
        "note": "Modern double-track vehicle road cutting diagonally NW-SE directly through the crosshair intersection with rocky limestone outcrops.",
    },
    "CHT-MENA-2528": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_FLOW_MARGIN",
        "note": "Natural eroded dark basalt flow/slope bordering a pale silt flat in Azraq East; zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2529": {
        "status": "KILLED",
        "category": "MODERN_ROAD_CUTTING_FRAME",
        "note": "Wide crisp straight modern dirt/gravel road cutting diagonally NW-SE directly across the frame immediately south of the crosshair.",
    },
    "CHT-MENA-2530": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Natural desert gravel plain densely dotted with dark desert shrubs bordered by pale eroded silt slopes east; zero masonry.",
    },
    "CHT-MENA-2531": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 62.0,
        "width_m": 50.0,
        "note": "Textbook museum-grade prehistoric basalt dry-stone multi-cell enclosure complex (62x50m contiguous cluster of 10-12 razor-sharp interlocking circular/ovoid pale-floored chambers enclosed by a curved outer dark basalt perimeter wall, with adjacent southern satellite cells and a NW ring ~80m away) overlooking a bright sandy wadi flat east in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=10.04σ, sym=0.71, relief=17.3cm.",
    },
    "CHT-MENA-2532": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_ON_ROCK",
        "note": "Multiple thin straight modern vehicle tracks crisscrossing dark rocky terrain in Jabal Qurma West; zero coherent enclosure masonry.",
    },
    "CHT-MENA-2533": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Flat pale desert gravel plain densely dotted with dark desert shrubs; zero masonry.",
    },
    "CHT-MENA-2534": {
        "status": "KILLED",
        "category": "NATURAL_WIND_SCOURED_RIDGE",
        "note": "Natural curved wind-scoured/eroded ridge and sandy depression shadow in Jabal Qurma West; zero anthropogenic masonry walls.",
    },
    "CHT-MENA-2535": {
        "status": "KILLED",
        "category": "NATURAL_RIDGE_SHADOW",
        "note": "Natural smooth low ridge and cloud/topographic shadow across featureless sandy desert gravel; zero masonry.",
    },
    "CHT-MENA-2536": {
        "status": "KILLED",
        "category": "NATURAL_BADLANDS_RIDGES",
        "note": "Natural folded rocky badlands ridges and eroded wadi gullies in South Harrah Plains; zero masonry.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 115, f"Expected 115 existing discoveries, got {len(existing_list)}"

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

    # Check pairwise separation among Wave 24B survivors
    print("\n--- Wave 24B Survivor Pairwise Separation (< 5 km) ---")
    for i in range(len(survivors)):
        for j in range(i + 1, len(survivors)):
            d = haversine_m(survivors[i]["lat"], survivors[i]["lon"], survivors[j]["lat"], survivors[j]["lon"])
            if d < 5000.0:
                print(f"  {survivors[i]['candidate_id']} <-> {survivors[j]['candidate_id']} = {d:.1f} m")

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
        "corridor": "Harrat al-Sham South & West (Wadi Qattafi SW, Jabal Qurma East/West, Azraq East, South Harrah Plains)",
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
