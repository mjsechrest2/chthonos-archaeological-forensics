"""Apply 100% visual Red-Team verdicts for MENA Wave 28A (CHT-MENA-3201..3232),
write data/processed/v50_mena_wave28a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v50_mena_wave28a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v50_mena_wave28a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3201": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Wheel / Ringed Enclosure Complex",
        "length_m": 60.0,
        "width_m": 40.0,
        "note": "Museum-grade prehistoric basalt dry-stone multi-cell enclosure complex dead-on crosshair: crisp dark stacked basalt walls forming a central ~25x22m circular-polygonal chamber with bright floor and attached southern stone chambers (~20x18m), spanning ~60x40m overall (distinct honeycomb cluster CHT-MENA-3219 sits ~137m SE). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=20.6cm.",
    },
    "CHT-MENA-3202": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STREAKS_AND_TRACKS",
        "note": "Natural dark basalt/vegetation streaks on pale sand crossed by razor-straight modern vehicle tracks (Wadi Rajil East Core); zero dry-stone enclosure walls in Panel 1 or Panel 4.",
    },
    "CHT-MENA-3203": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Agglutinative Honeycomb Settlement Wheel",
        "length_m": 68.0,
        "width_m": 62.0,
        "note": "Crown-jewel prehistoric basalt agglutinative honeycomb settlement wheel dead-on crosshair: ~15-20 crisp interlocking circular/polygonal dark stacked dry-stone chambers tightly enclosed within a ~68x62m circular perimeter wall on dark basalt terrain. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=18.3cm.",
    },
    "CHT-MENA-3204": {
        "status": "KILLED",
        "category": "NATURAL_SILT_STREAKS_AND_ROAD",
        "note": "Natural elongated pale silt/caliche streaks adjacent to a razor-straight modern graded road/berm on the NE flank (Wadi Rajil East Core); zero dry-stone walls.",
    },
    "CHT-MENA-3205": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Honeycomb Enclosure Complex",
        "length_m": 75.0,
        "width_m": 58.0,
        "note": "Museum-grade prehistoric basalt multi-cell honeycomb enclosure complex dead-on crosshair: 15+ interlocking crisp stacked dark dry-stone circular/polygonal chambers spanning ~75x58m overall, with an auxiliary oval ring enclosure ~70m west. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=14.1cm.",
    },
    "CHT-MENA-3206": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Cluster Enclosure on Terrace",
        "length_m": 45.0,
        "width_m": 32.0,
        "note": "Textbook prehistoric basalt multi-cell cluster enclosure dead-on crosshair: ~8-10 crisp circular/polygonal stacked dark dry-stone chambers (~45x32m core cluster) perched directly along a basalt escarpment terrace above a pale sandy plain. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=22.3cm.",
    },
    "CHT-MENA-3207": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STREAKS_AND_TRACKS",
        "note": "Same natural dark basalt/vegetation smudge as CHT-MENA-3202 crossed by razor-straight parallel NE-SW and NW-SE modern vehicle tracks (Wadi Rajil East Core); zero dry-stone walls.",
    },
    "CHT-MENA-3208": {
        "status": "KILLED",
        "category": "NATURAL_BRAIDED_CHANNELS",
        "note": "Natural braided pale sandy drainage channels curving around rocky dark basalt outcrops (Wadi Rajil East Core); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3209": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural parallel SW-NE linear dark basalt ridges / escarpment fractures on pale sand (NE Harrat Basalt); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3210": {
        "status": "KILLED",
        "category": "MODERN_TRACK_JUNCTION_AND_SILT_BLOWOUT",
        "note": "Strict red-team kill: bright pale silt/caliche circular blowout at a junction of modern trails/tracks directly under the crosshair (a separate prehistoric honeycomb cluster lies ~120m NE outside the crosshair).",
    },
    "CHT-MENA-3211": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACKS",
        "note": "Bright irregular natural silt/caliche patch with prominent straight NW-SE modern vehicle double-tracks cutting past the SW side (Wadi Rajil East Core); zero dry-stone walls.",
    },
    "CHT-MENA-3212": {
        "status": "KILLED",
        "category": "MODERN_STRUCTURE_AND_ROAD",
        "note": "Bright rectangular modern concrete/metal roofs or tanks/containers dead-on crosshair with a straight E-W modern road/track immediately north (Wadi Rajil East Core).",
    },
    "CHT-MENA-3213": {
        "status": "KILLED",
        "category": "MODERN_TRACK_PROXIMITY",
        "note": "Strict red-team kill: although a multi-cell prehistoric basalt enclosure complex sits dead-on crosshair (~60x40m), a prominent bright continuous curving modern vehicle track runs ~20-30m along its western edge in Panel 1 and Panel 4, creating unacceptable modern-track proximity/reuse risk.",
    },
    "CHT-MENA-3214": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_TRACKS",
        "note": "Natural dendritic wadi/drainage channel running NNW-SSE across pale silt flanked by straight parallel modern vehicle tracks (Far East Basalt Core); zero dry-stone walls.",
    },
    "CHT-MENA-3215": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Mega-Honeycomb Enclosure Settlement Complex",
        "length_m": 115.0,
        "width_m": 90.0,
        "note": "Crown-jewel prehistoric basalt mega-honeycomb enclosure settlement complex: massive contiguous cluster of 25+ interlocking crisp stacked dark dry-stone circular/polygonal chambers extending directly across the crosshair (~115x90m overall on dark basalt plateau). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=22.5cm.",
    },
    "CHT-MENA-3216": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright diffuse natural pale silt/caliche patch with faint linear NW-SE track in the NE corner (NE Harrat Basalt); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-3217": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES_AND_CHANNELS",
        "note": "Natural dark basalt ridges separated by braided pale sandy drainage channels with a straight modern track cutting diagonally across the SE corner (Wadi Rajil North Core).",
    },
    "CHT-MENA-3218": {
        "status": "KILLED",
        "category": "AMBIGUOUS_DIFFUSE_NATURAL_BASALT",
        "note": "Strict red-team kill: blurry low-contrast natural rocky dark basalt depression/mound surrounded by pale silt (Wadi Rajil North Core); lacks crisp unmistakable stacked dry-stone walls in Panel 4.",
    },
    "CHT-MENA-3219": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Honeycomb Enclosure Cluster",
        "length_m": 48.0,
        "width_m": 42.0,
        "note": "Textbook museum-grade prehistoric basalt multi-cell honeycomb enclosure dead-on crosshair: dense circular cluster of 10+ interlocking crisp dark dry-stone chambers (~48x42m overall) with two small outlier rings ~30m NW (distinct complex ~137m SE of CHT-MENA-3201). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=24.9cm.",
    },
    "CHT-MENA-3220": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_EARTHWORK",
        "note": "Prominent razor-straight modern graded road/berm/track running N-S right past the crosshair beside disturbed rocky escarpment and possible modern earthwork (Wadi Rajil East Core).",
    },
    "CHT-MENA-3221": {
        "status": "KILLED",
        "category": "MODERN_ACCESS_TRACK_AND_POSSIBLE_REUSE",
        "note": "Strict red-team kill: although a crisp isolated circular stone ring/well sits at center, a prominent bright curving modern graded access track/wall runs directly to it from the east and continues NW in Panel 1 and Panel 4, creating unacceptable modern reuse/well/track risk.",
    },
    "CHT-MENA-3222": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural scalloped dark basalt outcrop/escarpment edge bordering a broad bright pale qa/silt plain (NE Harrat Basalt); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3223": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Terrace Multi-Cell Honeycomb Complex",
        "length_m": 72.0,
        "width_m": 48.0,
        "note": "Museum-grade prehistoric basalt multi-cell honeycomb enclosure complex dead-on crosshair: dense cluster of 15+ interlocking crisp stacked dark dry-stone chambers (~72x48m) perched along a basalt terrace edge overlooking a broad pale sandy wadi/qa margin to the east (with a second ring cluster ~85m west). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=14.7cm.",
    },
    "CHT-MENA-3224": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACKS",
        "note": "Bright pale silt/caliche blowout sandwiched directly between two razor-straight parallel modern vehicle double-tracks (NE Harrat Basalt).",
    },
    "CHT-MENA-3225": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACKS",
        "note": "Natural silt/basalt ground scarred by heavy parallel NW-SE modern vehicle/tire tracks across the entire frame (Far East Basalt Core); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3226": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Twin-Cell / Multi-Cell Ringed Enclosure",
        "length_m": 42.0,
        "width_m": 26.0,
        "note": "Textbook museum-grade prehistoric basalt twin-cell/multi-cell ringed dry-stone enclosure dead-on crosshair (~42x26m crisp stacked dark basalt figure-eight/triple chamber complex overlooking a broad bright sandy qa margin immediately to the east; distinct complex ~225m SSE of CHT-MENA-3215). Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=26.5cm.",
    },
    "CHT-MENA-3227": {
        "status": "KILLED",
        "category": "NATURAL_SILT_DEPRESSION_AND_SHRUBS",
        "note": "Natural bright pale silt pocket/depression with a green desert shrub crescent along its north rim (Wadi Rajil North Core); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3228": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Enclosure & Linear Wall Complex",
        "length_m": 62.0,
        "width_m": 38.0,
        "note": "Stunning prehistoric basalt multi-cell enclosure complex with an attached tail wall dead-on crosshair: ~62x38m cluster of crisp polygonal/circular dark stacked dry-stone chambers plus ~55m linear basalt wall extending SW along the ridge crest beside a pale sandy wadi margin. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=17.5cm.",
    },
    "CHT-MENA-3229": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_MODERN_TRACK",
        "note": "Natural dark basalt outcrop/drainage streaks sliced by a prominent straight NNW-SSE modern vehicle double-track (Far East Basalt Core); zero dry-stone walls.",
    },
    "CHT-MENA-3230": {
        "status": "KILLED",
        "category": "AMBIGUOUS_DIFFUSE_NATURAL_BASALT",
        "note": "Blurry natural rocky dark basalt depression/mound surrounded by pale silt pockets (Wadi Rajil North Core); lacks crisp stacked dry-stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-3231": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_MODERN_TRACKS",
        "note": "Natural irregular dark basalt outcrop and pale silt pockets sliced by straight ENE-WSW modern vehicle tracks (Far East Basalt Core); zero dry-stone walls.",
    },
    "CHT-MENA-3232": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Plateau Enclosure Complex",
        "length_m": 95.0,
        "width_m": 70.0,
        "note": "Textbook museum-grade prehistoric basalt multi-cell dry-stone enclosure complex dead-on crosshair: ~95x70m scattered cluster of 12+ crisp polygonal/circular stacked dark basalt chambers with bright pale sandy interiors perched on a basalt plateau. Zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4; relief=19.5cm.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 28A partition!"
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
