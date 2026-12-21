"""Apply 100% visual Red-Team verdicts for MENA Wave 32B (CHT-MENA-4101..4133),
re-render surviving Tier-1 plates with emerald banner, write
data/processed/v54_mena_wave32b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v54_mena_wave32b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v54_mena_wave32b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4101": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_AND_TRACK",
        "note": "Bright crescent silt blowout / glare on blurry basalt with a straight modern track cutting across the NW corner; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-4102": {
        "status": "KILLED",
        "category": "MODERN_PIPELINE_OR_ROAD",
        "note": "Straight modern graded track / pipeline trench running ENE-WSW across the frame; zero archaeological masonry.",
    },
    "CHT-MENA-4103": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_DEPRESSION",
        "note": "Blurry dark basalt edge adjacent to a bright natural circular silt depression / blowout in SE quadrant; zero coherent stacked masonry walls.",
    },
    "CHT-MENA-4104": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural mottled dark basalt rubble and pale silt mosaic; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-4105": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_TRACK",
        "note": "Natural pale sandy flat speckled with dark desert shrubs/bushes and a curved modern track along the southern edge; zero masonry.",
    },
    "CHT-MENA-4106": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_WADI",
        "note": "Pixelated pale sandy wadi wash / slope; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4107": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile on basalt/silt; zero resolvable masonry.",
    },
    "CHT-MENA-4108": {
        "status": "KILLED",
        "category": "MODERN_TRACK_FORK",
        "note": "Bright modern dirt vehicle track fork converging straight through the crosshair; zero archaeological masonry.",
    },
    "CHT-MENA-4109": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_AND_TRACK",
        "note": "Pixelated basalt/silt mosaic with straight parallel modern vehicle tracks crossing the SE corner; zero coherent masonry.",
    },
    "CHT-MENA-4110": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIM",
        "note": "Natural curved basalt/silt rim; zero stacked dry-stone masonry enclosure walls.",
    },
    "CHT-MENA-4111": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MASSIVE_HONEYCOMB_BASALT_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 55.0,
        "width_m": 42.0,
        "note": "Razor-sharp textbook multi-cellular honeycomb dry-stone basalt enclosure complex (~55m N-S x 42m E-W main walled complex: 6-7 interlocking polygonal/rounded stacked-basalt cells with bright cleared silt interiors) on a basalt bench, accompanied by a circular stone enclosure ~90m NNE and a companion cluster ~70m SSW; zero modern tracks anywhere in the patch.",
    },
    "CHT-MENA-4112": {
        "status": "KILLED",
        "category": "NATURAL_SILT_RIDGE",
        "note": "Blurry bright pale silt ridge/glare on basalt slope; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-4113": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN_AND_SCRUB",
        "note": "Natural bright pale silt flat with dark irregular basalt/shrub clusters; zero masonry enclosure walls.",
    },
    "CHT-MENA-4114": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated basalt/silt Esri tile; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-4115": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4116": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHADOW",
        "note": "Blurry dark basalt rubble / shadow patch on pale silt; zero coherent stacked masonry walls.",
    },
    "CHT-MENA-4117": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4118": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 52.0,
        "width_m": 38.0,
        "note": "Dead-center multi-cellular dry-stone basalt enclosure cluster (~52m E-W x 38m N-S comprising 6-8 rounded/ovoid stacked-basalt cells with bright cleared silt interiors) set into a dark basalt ring/platform; zero modern tracks anywhere in the patch. Detector template corrected from desert_kite (18m) to arid_stone_enclosure.",
    },
    "CHT-MENA-4119": {
        "status": "KILLED",
        "category": "MODERN_TRACK_INTERSECTION",
        "note": "Straight bright modern vehicle tracks intersecting directly across the dark basalt feature at the crosshair; killed under strict modern-disturbance rule.",
    },
    "CHT-MENA-4120": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MASSIVE_HONEYCOMB_BASALT_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 46.0,
        "width_m": 38.0,
        "note": "Dead-center textbook multi-cellular honeycomb dry-stone basalt enclosure complex (~46m N-S x 38m E-W: ~6 interlocking polygonal/rounded stacked-basalt cells with bright cleared silt interiors) resting intact on a basalt bench; a pair of dirt tracks passes clearly ~12-15m south of the southernmost wall without touching or bisecting the masonry. Detector template corrected from desert_kite (18m) to arid_stone_enclosure.",
    },
    "CHT-MENA-4121": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural mottled dark basalt rubble and bright silt mosaic; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-4122": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MEANDERING_WADI_RIM_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 35.0,
        "width_m": 20.0,
        "note": "Dead-center multi-lobed stacked-basalt dry-stone enclosure (~35m N-S x 20m E-W) perched along the western rim of a pale wadi channel with clear thin dark masonry walls enclosing bright cleared silt pockets, corroborated in true-color Esri imagery (Panel 4) alongside a companion oval stone enclosure ~65m SE across the wash; zero modern tracks.",
    },
    "CHT-MENA-4123": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Dead-straight modern highway / pipeline corridor running ENE-WSW across the southern half of the patch; zero archaeological masonry.",
    },
    "CHT-MENA-4124": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT",
        "note": "Natural eroded silt wash and basalt mosaic with a curved track in SE corner; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-4125": {
        "status": "KILLED",
        "category": "MODERN_TRACK_BISECTING",
        "note": "Straight bright modern vehicle track cutting directly across the crosshair and bright silt spot; zero coherent masonry.",
    },
    "CHT-MENA-4126": {
        "status": "KILLED",
        "category": "MODERN_TRACK_BISECTING",
        "note": "Straight modern vehicle tracks running diagonally alongside/through the bright silt feature; zero coherent masonry.",
    },
    "CHT-MENA-4127": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution blurry/pixelated basalt and silt mosaic; zero resolvable stacked masonry walls.",
    },
    "CHT-MENA-4128": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4129": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4130": {
        "status": "KILLED",
        "category": "NATURAL_PARALLEL_GULLIES",
        "note": "Dark parallel linear gullies / shadow streaks on blurry basalt; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-4131": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHADOW",
        "note": "Blurry dark shadow/basalt blobs on pale silt; zero coherent stacked masonry walls.",
    },
    "CHT-MENA-4132": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN",
        "note": "Natural large pale sandy silt pan bordered by dark basalt/scrub; zero crisp stacked dry-stone masonry enclosure walls.",
    },
    "CHT-MENA-4133": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 189, f"Expected 189 existing discoveries, got {len(existing_list)}"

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

        min_d = None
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
            print(f"  [EMERALD PLATE] Re-rendered {cid} ({v['morphology']}, {v['length_m']}x{v['width_m']}m, dist={min_d:.0f}m)")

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
        if min_d is not None:
            rec["nearest_prior_discovery_m"] = round(min_d, 1)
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
