"""Apply 100% visual Red-Team verdicts for MENA Wave 29B (CHT-MENA-3501..3536),
re-render surviving Tier-1 plates with emerald banner, write
data/processed/v51_mena_wave29b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v51_mena_wave29b_sweep import (
    DATA_DIR,
    IRONCLAD_MIN_BF,
    IRONCLAD_MIN_PROB,
    IRONCLAD_MIN_SNR,
    IRONCLAD_MIN_SYM,
    MAX_LAT,
    MIN_LAT,
    MIN_LON,
    OUT_CANDS_CSV,
    OUT_CANDS_JSON,
    OUT_STATS_JSON,
    PLATT_A,
    PLATT_B,
    PLATES_DIR,
    WAVE_TAG,
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v51_mena_wave29b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3501": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Irregular bright pale natural silt/mudflat blowout on dark basalt; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-3502": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SAND",
        "note": "Natural pale sandy flat dotted with dark desert bushes/shrubs; zero masonry enclosure walls.",
    },
    "CHT-MENA-3503": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_LOWRES",
        "note": "Unmistakable bright braided modern desert vehicle tracks crossing a low-resolution pixelated tile.",
    },
    "CHT-MENA-3504": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark basalt flow edge/slope meeting sandy plain; zero coherent masonry walls.",
    },
    "CHT-MENA-3505": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SAND",
        "note": "Natural pale sandy flat/wadi margin dotted with dark desert bushes/shrubs; zero masonry walls.",
    },
    "CHT-MENA-3506": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated/color-artifact Esri tile with bright diffuse glare spot; zero resolvable masonry.",
    },
    "CHT-MENA-3507": {
        "status": "KILLED",
        "category": "OFF_CENTER_WALL_AND_MODERN_ROAD",
        "note": "Crosshair lands on natural bright amorphous silt pan (~50x40m) with a straight graded modern desert road passing ~80m SE (separate curving basalt wall loop sits off-center E/S).",
    },
    "CHT-MENA-3508": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diffuse bright pale circular natural silt/mudflat blowout without crisp stacked dry-stone masonry enclosure walls.",
    },
    "CHT-MENA-3509": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_WHEEL_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 50.0,
        "width_m": 45.0,
        "note": "Razor-sharp concentric multi-cellular dry-stone basalt enclosure ('wheel'/subdivided compound, ~50m N-S x 45m E-W including small northern stone annex; main ring ~42x38m) with thick dark stacked-basalt perimeter wall, inner circular chamber, crisp radiating partition walls, and bright cleared silt interiors perched cleanly on a flat basalt terrace; zero modern tracks.",
    },
    "CHT-MENA-3510": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark basalt/sand slope edge with scattered boulders/shrubs; zero coherent masonry walls.",
    },
    "CHT-MENA-3511": {
        "status": "KILLED",
        "category": "NATURAL_RADIAL_GULLIES",
        "note": "Natural radial erosion gullies/rills draining down a dark basalt ridge/cone flank; zero masonry enclosure walls.",
    },
    "CHT-MENA-3512": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CLIFF_EDGE",
        "note": "Natural basalt wadi edge/cliff cut bordered by pale sandy flat; zero coherent masonry walls.",
    },
    "CHT-MENA-3513": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with bright diffuse spot; zero resolvable masonry.",
    },
    "CHT-MENA-3514": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT",
        "note": "Diffuse pale natural silt patch crossed directly by a straight modern desert vehicle track.",
    },
    "CHT-MENA-3515": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Fuzzy low-resolution dark basalt/silt cloud with no coherent masonry enclosure geometry.",
    },
    "CHT-MENA-3516": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MASSIVE_HONEYCOMB_BASALT_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 60.0,
        "width_m": 48.0,
        "note": "Extraordinary massive multi-cellular honeycomb dry-stone basalt enclosure complex (~60m N-S x 48m E-W central cluster with 12+ interlocking crisp rounded polygonal stone-walled cells and bright cleared silt interiors; flanked by western and eastern satellite cell clusters spanning ~180m E-W) perched on a basalt ridge overlooking a pale curving wadi wash N; zero modern tracks.",
    },
    "CHT-MENA-3517": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diffuse bright pale natural silt/mudflat blowout patch without crisp stacked dry-stone masonry walls.",
    },
    "CHT-MENA-3518": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural dark basalt rubble/outcrop edge; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-3519": {
        "status": "KILLED",
        "category": "NATURAL_WADI_WASH",
        "note": "Natural pale sandy flat / wadi wash with rocky basalt margins; zero masonry walls.",
    },
    "CHT-MENA-3520": {
        "status": "KILLED",
        "category": "AMBIGUOUS_SMALL_OUTCROP_OFF_CENTER_SITE",
        "note": "Small bright smooth oval pale patch (~18x12m) on dark basalt without crisp multi-cell masonry walls (ambiguous natural limestone outcrop/pit; separate basalt stone ring sits ~100m NNE off-center).",
    },
    "CHT-MENA-3521": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Natural rocky basalt ridge and sandy slope; zero coherent masonry walls.",
    },
    "CHT-MENA-3522": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with bright curved artifact blob; zero resolvable masonry.",
    },
    "CHT-MENA-3523": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN",
        "note": "Smooth bright pale natural silt/mudflat pan bordered by dark basalt; zero masonry walls.",
    },
    "CHT-MENA-3524": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diffuse narrow pale natural silt blowout strip in dark basalt; zero coherent masonry walls.",
    },
    "CHT-MENA-3525": {
        "status": "KILLED",
        "category": "AMBIGUOUS_LINEAR_DIKE_AND_TRACK",
        "note": "Teardrop/oval loop (~42x25m) formed by a long curving dark basalt line/channel running SW-NE, with a straight modern vehicle track cutting SW; ambiguous natural braided channel/dike vs wall under strict Red-Team standards.",
    },
    "CHT-MENA-3526": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_LOWRES",
        "note": "Unmistakable bright braided modern desert vehicle tracks crossing a low-resolution pixelated tile.",
    },
    "CHT-MENA-3527": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural rocky basalt/sand mosaic; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-3528": {
        "status": "KILLED",
        "category": "NATURAL_WADI_WASH",
        "note": "Natural pale sandy wadi/silt wash flat; zero masonry walls.",
    },
    "CHT-MENA-3529": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Unmistakable straight modern vehicle tracks / pipeline scar cutting NE-SW directly across the frame.",
    },
    "CHT-MENA-3530": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural rocky basalt/silt mosaic with ambiguous eroded curves; lacks crisp stacked masonry walls.",
    },
    "CHT-MENA-3531": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_LOWRES",
        "note": "Unmistakable straight modern desert vehicle track cutting NW-SE across a low-resolution pixelated tile.",
    },
    "CHT-MENA-3532": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "HONEYCOMB_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 58.0,
        "width_m": 42.0,
        "note": "Textbook multi-cellular honeycomb dry-stone basalt enclosure complex (~58m N-S x 42m E-W outer rubble collar; ~42x30m inner core cluster of 8+ crisp interlocking rounded polygonal stacked-basalt cells with bright cleared silt interiors) perched cleanly on a flat basalt plateau terrace; zero modern tracks.",
    },
    "CHT-MENA-3533": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark basalt flow edge/slope; zero coherent masonry walls.",
    },
    "CHT-MENA-3534": {
        "status": "KILLED",
        "category": "NATURAL_SILT_FLAT",
        "note": "Natural pale silt/sand flat bordering rocky basalt; zero coherent masonry walls.",
    },
    "CHT-MENA-3535": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3536": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_LOWRES",
        "note": "Unmistakable curving modern desert road/track crossing a low-resolution pixelated tile.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 169, f"Expected 169 existing discoveries, got {len(existing_list)}"

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        assert cid in VERDICT_MAP, f"Missing verdict for {cid}"
        assert (MIN_LAT <= c["lat"] < MAX_LAT) and (c["lon"] >= MIN_LON), f"{cid} outside partition!"

        # Verify Platt calibration gate
        raw_bf = float(c["scores"]["raw_log_bf"])
        expected_p = 1.0 / (1.0 + math.exp(-(PLATT_A * raw_bf + PLATT_B)))
        assert raw_bf >= IRONCLAD_MIN_BF, f"{cid} raw_log_bf={raw_bf} < {IRONCLAD_MIN_BF}"
        assert expected_p >= IRONCLAD_MIN_PROB, f"{cid} platt_p={expected_p} < {IRONCLAD_MIN_PROB}"
        assert abs(float(c["scores"]["posterior_prob"]) - expected_p) < 1e-4, f"{cid} Platt mismatch!"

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
            print(f"  [EMERALD PLATE] Re-rendered {cid} ({v['length_m']}x{v['width_m']}m, dist={min_d:.0f}m)")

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
        "partition": f"{MIN_LAT} <= lat < {MAX_LAT} AND lon >= {MIN_LON}",
        "corridor": "Harrat al-Sham Wisad Pools & Qattafi Core (Wisad Pools Core, North Wadi Qattafi, Central Wadi Qattafi, Jabal Qurma E Basalt, Wisad East Margin)",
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
