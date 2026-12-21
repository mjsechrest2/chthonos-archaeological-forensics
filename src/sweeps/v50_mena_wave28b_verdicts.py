"""Apply 100% visual Red-Team verdicts for MENA Wave 28B (CHT-MENA-3301..3336),
re-render surviving Tier-1 plates with emerald banner, write
data/processed/v50_mena_wave28b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v50_mena_wave28b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v50_mena_wave28b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3301": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN",
        "note": "Smooth bright pale natural silt/mudflat pan (~88m) bordered by dark basalt slopes (separate stone ring sits far off-center ~150m SE); zero masonry at crosshair.",
    },
    "CHT-MENA-3302": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright diffuse pale silt/limestone blowout patch (~42m) dotted with scattered dark bushes/boulders; zero coherent dry-stone masonry walls.",
    },
    "CHT-MENA-3303": {
        "status": "KILLED",
        "category": "OFF_CENTER_BASALT_EDGE_AND_TRACK",
        "note": "Crosshair lands on natural rocky basalt ridge/outcrop edge with pale sand flat and straight modern vehicle tracks passing NW (separate curved stone ring sits ~100m S off-center).",
    },
    "CHT-MENA-3304": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural rocky basalt/sand outcrop with diffuse polygonal desert cracks/rills; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-3305": {
        "status": "KILLED",
        "category": "MODERN_TRACK_JUNCTION_AND_SILT",
        "note": "Bright pale silt blowout/mudflat pocket intersected by straight modern vehicle tracks radiating ENE, WSW, and SE.",
    },
    "CHT-MENA-3306": {
        "status": "KILLED",
        "category": "AMBIGUOUS_CLIFF_EDGE_AND_LINEAR",
        "note": "Small dark oval depression on basalt cliff edge overlooking pale wadi with narrow straight pale linear feature running WSW; ambiguous natural bedrock fissure/wall edge under strict Red-Team standards.",
    },
    "CHT-MENA-3307": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "PENDANT_CAIRN_AND_STONE_TAIL",
        "morphology": "arid_stone_enclosure",
        "length_m": 52.0,
        "width_m": 18.0,
        "note": "Razor-sharp isolated circular dry-stone basalt cairn/ring (~18m outer diameter, ~8m dark sunken central chamber) with a crisp straight ~34m E-W dry-stone wall/tail extending due east across flat dark basalt plain (~52m E-W x 18m N-S overall); zero modern tracks anywhere in frame.",
    },
    "CHT-MENA-3308": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Unmistakable razor-straight modern vehicle track/graded line running SW-NE directly through the crosshair across a natural basalt plain.",
    },
    "CHT-MENA-3309": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "HONEYCOMB_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 48.0,
        "width_m": 38.0,
        "note": "Textbook multi-cellular honeycomb dry-stone basalt enclosure complex (~48m N-S x 38m E-W core cluster; 6-7 interlocking rounded polygonal stone-walled cells with bright cleared silt interiors) perched cleanly on a dark basalt bluff overlooking a pale wadi flat, with detached satellite cluster ~45m E; zero modern tracks.",
    },
    "CHT-MENA-3310": {
        "status": "KILLED",
        "category": "MODERN_ROADSIDE_STRUCTURE",
        "note": "Modern roadside vehicle/compound structure directly alongside a sharp curving graded desert track, with a bright rectangular modern roof/tarp far SE.",
    },
    "CHT-MENA-3311": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_TRACKS",
        "note": "Natural rocky sandy plain dotted with dark desert bushes/boulders and straight modern tire tracks SE.",
    },
    "CHT-MENA-3312": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark basalt flow edge bordering a pale sandy silt slope; zero coherent masonry walls.",
    },
    "CHT-MENA-3313": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "HONEYCOMB_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 45.0,
        "width_m": 36.0,
        "note": "Exceptional multi-cellular honeycomb dry-stone basalt enclosure complex (~45m E-W x 36m N-S core cluster; ~80m N-S including intact curving dry-stone northern outer boundary wall) with 7+ crisp interlocking rounded polygonal stone-walled cells and bright cleared silt interiors perched on a bluff overlooking a pale curving wadi wash SE; zero modern tracks.",
    },
    "CHT-MENA-3314": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_WASH",
        "note": "Natural pale branching sandy rill/wash intersected directly by straight modern vehicle tracks running N-S and SW-NE.",
    },
    "CHT-MENA-3315": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diffuse bright pale triangular natural silt/mudflat blowout (~48m) surrounded by rocky basalt slopes; lacks crisp stacked dry-stone masonry enclosure walls.",
    },
    "CHT-MENA-3316": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN_AND_SCRUB",
        "note": "Smooth bright pale natural silt/mudflat pan dotted with dark desert shrubs/boulders; zero masonry walls.",
    },
    "CHT-MENA-3317": {
        "status": "KILLED",
        "category": "NATURAL_SANDY_SADDLE",
        "note": "Smooth pale sandy saddle/crossroads blowout between dark basalt mounds (separate tiny stone ring sits ~70m E off-center).",
    },
    "CHT-MENA-3318": {
        "status": "KILLED",
        "category": "MODERN_DESERT_TRACK",
        "note": "Unmistakable razor-sharp curving modern desert track cutting N-S directly through the crosshair.",
    },
    "CHT-MENA-3319": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_BASALT",
        "note": "Natural rocky basalt/silt mosaic crossed directly by thin straight modern desert tracks.",
    },
    "CHT-MENA-3320": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE_AND_ROAD",
        "note": "Natural dark basalt flow edge bordering pale sandy silt plain with a straight graded modern road/track passing NW.",
    },
    "CHT-MENA-3321": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Natural rocky basalt outcrop ridges and sandy plain; zero coherent masonry walls.",
    },
    "CHT-MENA-3322": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_AND_ROAD",
        "note": "Natural dark basalt boulder cluster/outcrop alongside a sharp curving modern desert road/track immediately east.",
    },
    "CHT-MENA-3323": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SLOPE",
        "note": "Natural rocky basalt slope edge meeting pale silt plain; zero coherent masonry walls.",
    },
    "CHT-MENA-3324": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MASSIVE_HONEYCOMB_BASALT_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 95.0,
        "width_m": 50.0,
        "note": "Massive multi-cellular honeycomb dry-stone basalt enclosure complex (~95m E-W x 50m N-S overall including attached western twin-cell complex; central cluster ~46m x 36m with 8-10+ interlocking rounded polygonal stone-walled cells and bright cleared silt interiors) perched on a basalt slope overlooking a pale wadi margin; zero modern tracks.",
    },
    "CHT-MENA-3325": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_TRACKS",
        "note": "Natural fractured basalt/silt mosaic crossed by thin straight diagonal modern vehicle tracks SE.",
    },
    "CHT-MENA-3326": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Razor-straight modern vehicle track running SW-NE straight through the crosshair (same corridor track as 3308).",
    },
    "CHT-MENA-3327": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "QUADRUPLE_CELL_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 30.0,
        "width_m": 28.0,
        "note": "Crisp 4-cell agglutinated dry-stone basalt enclosure complex (~30m E-W x 28m N-S) with thick dark stacked-basalt walls and bright cleared silt interiors set cleanly on a flat basalt terrace overlooking a wadi slope S; zero modern tracks or disturbance.",
    },
    "CHT-MENA-3328": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "SUBDIVIDED_OVAL_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 72.0,
        "width_m": 50.0,
        "note": "Extraordinary subdivided oval dry-stone basalt enclosure complex (~72m N-S x 50m E-W) with thick intact dark stacked-basalt perimeter wall, crisp internal radiating/cellular partition walls dividing bright cleared silt chambers, and a small circular stone feature in the east chamber; zero modern tracks or disturbance.",
    },
    "CHT-MENA-3329": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "OVAL_MULTICELLULAR_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 45.0,
        "width_m": 36.0,
        "note": "Textbook oval multi-cellular dry-stone basalt enclosure complex (~45m N-S x 36m E-W core; 5+ interlocking rounded polygonal stone-walled cells with bright cleared silt interiors and dark rubble ring collar) perched cleanly on flat basalt terrace; zero modern tracks.",
    },
    "CHT-MENA-3330": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_TRACKS",
        "note": "Natural rocky basalt/sand ridge dotted with desert shrubs/boulders and straight modern vehicle tracks running SW-NE.",
    },
    "CHT-MENA-3331": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural dark basalt rubble/outcrop area across a pale sand plain; zero coherent masonry walls.",
    },
    "CHT-MENA-3332": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural fractured basalt/silt mosaic with scattered boulders; zero coherent masonry walls.",
    },
    "CHT-MENA-3333": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Smooth bright pale crescent-shaped natural silt/sand blowout (~45m) bordered by rocky basalt; lacks dry-stone masonry walls.",
    },
    "CHT-MENA-3334": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PATCHES",
        "note": "Diffuse bright pale silt patches between dark basalt flows; zero coherent masonry walls.",
    },
    "CHT-MENA-3335": {
        "status": "KILLED",
        "category": "MODERN_RECTANGULAR_PAD",
        "note": "Unmistakable razor-sharp modern rectangular graded pad / concrete slab / fenced structure (~38x28m) directly at the crosshair with bright artificial reflectance.",
    },
    "CHT-MENA-3336": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural rocky basalt outcrop/boulder scatter on pale sand; zero coherent masonry enclosure walls.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 152, f"Expected 152 existing discoveries, got {len(existing_list)}"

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
        "corridor": "Harrat al-Sham Wisad Pools & North/Central Wadi Qattafi Core (Wisad Pools Core, North Wadi Qattafi, Central Wadi Qattafi, Jabal Qurma E Basalt, Wisad East Margin)",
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
