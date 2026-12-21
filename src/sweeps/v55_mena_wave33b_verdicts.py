"""Apply 100% visual Red-Team verdicts for MENA Wave 33B (CHT-MENA-4301..4336),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v55_mena_wave33b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v55_mena_wave33b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v55_mena_wave33b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4301": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Blurry dark basalt rubble surrounding an irregular bright natural silt blowout; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4302": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Reddish silt plateau/outcrop bordered by dark basalt rock edges and natural fractures; zero archaeological masonry.",
    },
    "CHT-MENA-4303": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_FINGER",
        "note": "Natural dark basalt tongue/shadow protruding over pale pink silt; zero coherent stacked masonry enclosure walls.",
    },
    "CHT-MENA-4304": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 44.0,
        "width_m": 26.0,
        "note": "Razor-sharp multi-cellular stacked-basalt dry-stone enclosure complex perched on a basalt bench overlooking a pale silt pan (~44m E-W x 26m N-S main crosshair cluster of 3-4 interlocking ovoid/polygonal cells with bright cleared silt interiors), with a sprawling connected honeycomb annex extending ~45m south; corroborated in true-color Esri imagery (Panel 4) with zero modern tracks. Detector template corrected from desert_kite (18m) to arid_stone_enclosure.",
    },
    "CHT-MENA-4305": {
        "status": "KILLED",
        "category": "NATURAL_SILT_GLARE",
        "note": "Blurry bright white silt glare/blowout on dark basalt; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4306": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated yellow-brown/white RGB-artifact tile; zero resolvable masonry.",
    },
    "CHT-MENA-4307": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT",
        "note": "Blurry dark basalt rubble mosaic with a bright irregular silt patch; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-4308": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural mottled dark basalt rubble and pale silt edge; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4309": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CLOVERLEAF_HONEYCOMB_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 32.0,
        "width_m": 28.0,
        "note": "Dead-center textbook 3-to-4-cell cloverleaf/honeycomb stacked-basalt dry-stone enclosure (~32m E-W x 28m N-S) perched cleanly along the basalt ridge overlooking a pale silt flat to the NW; crisp dark dry-stone walls enclosing bright cleared silt interiors, corroborated in true-color Esri imagery (Panel 4) with zero modern tracks. Detector template corrected from desert_kite (18m) to arid_stone_enclosure.",
    },
    "CHT-MENA-4310": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOSE",
        "note": "Inspected full 6-panel plate: natural rounded dark basalt flow nose protruding into a pale silt flat; tiny pale speck at crosshair is a ~5-6m natural pit/boulder with no coherent enclosing masonry walls.",
    },
    "CHT-MENA-4311": {
        "status": "KILLED",
        "category": "NATURAL_SILT_GLARE",
        "note": "Blurry bright white silt/glare ridge along basalt margin; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4312": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Natural bright circular pale silt flat / blowout bordered by dark basalt rubble; zero coherent masonry walls.",
    },
    "CHT-MENA-4313": {
        "status": "KILLED",
        "category": "LOWRES_GLARE_AND_TRACK",
        "note": "Low-resolution pixelated tile featuring a bright round glare/silt spot and a straight modern track line; zero masonry.",
    },
    "CHT-MENA-4314": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MASSIVE_HONEYCOMB_BASALT_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 78.0,
        "width_m": 48.0,
        "note": "Massive textbook multi-cellular honeycomb dry-stone basalt complex (~78m NE-SW x 48m NW-SE primary crosshair complex comprising 8-10+ interlocking circular/polygonal stacked-basalt cells with bright cleared silt interiors), accompanied by a large companion cellular enclosure cluster ~55m NNW in Panels 1 and 4; zero modern tracks anywhere in the patch. Detector template preserved at 18m.",
    },
    "CHT-MENA-4315": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4316": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Blurry bright pale silt blowout / glare patch; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4317": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4318": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_TONGUE",
        "note": "Large natural dark basalt flow tongue projecting into pale sandy flats (50m scale bar); zero archaeological masonry.",
    },
    "CHT-MENA-4319": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SILT",
        "note": "Natural pale sandy flat speckled with dark basalt cobbles and desert shrubs; zero masonry enclosure walls.",
    },
    "CHT-MENA-4320": {
        "status": "KILLED",
        "category": "MODERN_PIPELINE_OR_ROAD",
        "note": "Dead-straight modern road / pipeline corridor cutting diagonally across bright glare; zero archaeological masonry.",
    },
    "CHT-MENA-4321": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4322": {
        "status": "KILLED",
        "category": "LOWRES_SILT_EDGE",
        "note": "Blurry low-resolution green/white/brown silt edge with vertical tile artifact; zero resolvable masonry.",
    },
    "CHT-MENA-4323": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_SLOPE",
        "note": "Natural pale sandy slope speckled with dark desert shrubs/basalt stones; zero coherent masonry.",
    },
    "CHT-MENA-4324": {
        "status": "KILLED",
        "category": "LOWRES_WADI_AND_TRACKS",
        "note": "Blurry low-resolution pale/dark wadi terrain crossed by faint modern tracks; zero resolvable stacked masonry.",
    },
    "CHT-MENA-4325": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN",
        "note": "Smooth natural grey-white silt pan / wadi wash edge; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4326": {
        "status": "KILLED",
        "category": "NATURAL_SILT_RIM_AND_RUBBLE",
        "note": "Inspected full 6-panel plate: blurry dark basalt terrain with a sinuous bright natural silt blowout/rim NW of crosshair and irregular rubble noise; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4327": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated white/yellow-brown Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4328": {
        "status": "KILLED",
        "category": "NATURAL_SILT_SLOPE",
        "note": "Natural bright white silt slope abutting dark basalt; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4329": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated yellow/brown RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-4330": {
        "status": "KILLED",
        "category": "LOWRES_WADI_WASH",
        "note": "Blurry low-resolution pale/dark wadi wash; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4331": {
        "status": "KILLED",
        "category": "LOWRES_SAND_STREAKS",
        "note": "Blurry pale sandy/silt streaks with zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4332": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Natural dark basalt mosaic surrounding a bright circular silt blowout; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-4333": {
        "status": "KILLED",
        "category": "LOWRES_TILE_SEAM",
        "note": "Low-resolution pixelated tile with a sharp vertical imagery seam artifact; zero resolvable masonry.",
    },
    "CHT-MENA-4334": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_CRACKS",
        "note": "Blurry dark basalt/silt drainage cracks and rubble mosaic; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4335": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_BERM",
        "note": "Dead-straight modern graded road / fence / berm running N-S directly through the frame; zero archaeological masonry.",
    },
    "CHT-MENA-4336": {
        "status": "KILLED",
        "category": "NATURAL_SILT_EDGE",
        "note": "Blurry bright white silt edge against dark basalt; zero coherent stacked dry-stone masonry.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 196, f"Expected 196 existing discoveries, got {len(existing_list)}"

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        assert cid in VERDICT_MAP, f"Missing verdict for {cid}"
        assert (MIN_LAT <= c["lat"] < MAX_LAT) and (c["lon"] >= MIN_LON), f"{cid} outside partition!"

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
