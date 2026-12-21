"""Apply 100% visual Red-Team verdicts for MENA Wave 30B (CHT-MENA-3701..3736),
re-render surviving Tier-1 plates with emerald banner, write
data/processed/v52_mena_wave30b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v52_mena_wave30b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v52_mena_wave30b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3701": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 60.0,
        "width_m": 28.0,
        "note": "Razor-sharp multi-cellular dry-stone basalt enclosure complex (~60m N-S x 28m E-W total span: northern ~18x16m circular stacked-basalt cell linked to a contiguous southern cluster of 4-5 interlocking polygonal/rounded cells ~32x24m) with thick dark masonry walls and bright cleared silt interiors perched on a basalt bench overlooking a pale curving wadi wash SE; zero modern tracks.",
    },
    "CHT-MENA-3702": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diffuse bright pale natural silt blowout / eroded basalt noise; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-3703": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3704": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3705": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3706": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SCRUB",
        "note": "Natural pale sandy margin and rocky basalt scatter dotted with dark desert bushes; zero masonry enclosure walls.",
    },
    "CHT-MENA-3707": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SAND",
        "note": "Natural pale sandy flat densely speckled with dark desert shrubs/bushes; zero masonry walls.",
    },
    "CHT-MENA-3708": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with bright diffuse glare spot; zero resolvable masonry.",
    },
    "CHT-MENA-3709": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural eroded dark basalt depressions/flow lobes meeting pale sandy silt; zero stacked dry-stone masonry walls.",
    },
    "CHT-MENA-3710": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_AND_TRACKS",
        "note": "Low-resolution blurry basalt slope crossed by faint linear vehicle scratches; zero coherent masonry.",
    },
    "CHT-MENA-3711": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SCRUB",
        "note": "Unmistakable straight modern desert vehicle track cutting diagonally across a sandy flat dotted with dark bushes.",
    },
    "CHT-MENA-3712": {
        "status": "KILLED",
        "category": "NATURAL_RADIAL_GULLIES",
        "note": "Natural radial erosion gullies draining into a bright silt pan, bordered by a modern road/track along the top edge.",
    },
    "CHT-MENA-3713": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural rocky basalt and pale silt mosaic; zero crisp stacked dry-stone masonry enclosure walls.",
    },
    "CHT-MENA-3714": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MASSIVE_HONEYCOMB_BASALT_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 68.0,
        "width_m": 52.0,
        "note": "Extraordinary textbook multi-cellular honeycomb dry-stone basalt enclosure complex (~68m E-W x 52m N-S main walled complex; 10+ crisp interlocking rounded/polygonal stacked-basalt cells with bright cleared silt interiors) perched dead-center on a basalt outcrop surrounded by pale silt flats; zero modern tracks.",
    },
    "CHT-MENA-3715": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_DEPRESSIONS",
        "note": "Natural dark depressions/shrubs on striated basalt slope; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-3716": {
        "status": "KILLED",
        "category": "OFF_CENTER_RING_AND_NATURAL_OUTCROP",
        "note": "Crosshair lands dead on a natural dark basalt slope/shadow outcrop; a crisp ~28m circular stone ring sits ~45-50m NW off-center. Killed under strict centering rules.",
    },
    "CHT-MENA-3717": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with bright diffuse glare blob; zero resolvable masonry.",
    },
    "CHT-MENA-3718": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Unmistakable straight modern desert vehicle track cutting NE-SW across a sandy flat dotted with dark bushes.",
    },
    "CHT-MENA-3719": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_LOWRES",
        "note": "Unmistakable straight modern desert road/track crossing top of a low-resolution pixelated tile.",
    },
    "CHT-MENA-3720": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark basalt flow edge meeting pale sandy flat; zero coherent masonry walls.",
    },
    "CHT-MENA-3721": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3722": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_CLOVERLEAF_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 34.0,
        "width_m": 30.0,
        "note": "Crisp dead-center multi-cellular dry-stone basalt enclosure ('cloverleaf'/subdivided compound, ~34m E-W x 30m N-S comprising 4+ interlocking rounded stacked-basalt cells with bright cleared silt interiors) perched on flat dark basalt just west of a pale curving wadi wash; zero modern tracks.",
    },
    "CHT-MENA-3723": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3724": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural rocky basalt rubble mosaic; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-3725": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3726": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3727": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "NEOLITHIC_DESERT_KITE_HEAD_ENCLOSURE",
        "morphology": "desert_kite",
        "length_m": 145.0,
        "width_m": 85.0,
        "note": "Textbook Neolithic desert kite head enclosure (~145m E-W x 85m N-S scalloped dry-stone basalt perimeter wall studded with 10+ crisp circular stacked-basalt blind cells/hides ~7-10m diameter each, with guiding funnel wall curving off along the dark basalt plain in the Wisad Pools core); zero modern tracks.",
    },
    "CHT-MENA-3728": {
        "status": "KILLED",
        "category": "AMBIGUOUS_NATURAL_BASALT_AND_SILT",
        "note": "Irregular bright silt pockets amid rocky dark basalt outcrop; lacks crisp continuous stacked-basalt masonry perimeter walls required under strict Red-Team standards.",
    },
    "CHT-MENA-3729": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_LOWRES",
        "note": "Unmistakable bright straight modern desert road/scar crossing a low-resolution pixelated tile.",
    },
    "CHT-MENA-3730": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with bright diffuse glare spot; zero resolvable masonry.",
    },
    "CHT-MENA-3731": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark basalt/sand slope edge with runoff shadows; zero coherent masonry walls.",
    },
    "CHT-MENA-3732": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RUBBLE",
        "note": "Natural basalt rubble scatter with bright irregular silt patches; zero crisp masonry walls.",
    },
    "CHT-MENA-3733": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural parallel rocky basalt ridges/striations; zero coherent masonry walls.",
    },
    "CHT-MENA-3734": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3735": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural dark basalt/silt banded ridges; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-3736": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_OUTCROP",
        "note": "Low-resolution fuzzy basalt/silt outcrop; zero crisp resolvable masonry.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 176, f"Expected 176 existing discoveries, got {len(existing_list)}"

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
