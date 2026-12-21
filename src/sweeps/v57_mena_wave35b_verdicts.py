"""Apply 100% visual Red-Team verdicts for MENA Wave 35B (CHT-MENA-4701..4736),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v57_mena_wave35b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v57_mena_wave35b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v57_mena_wave35b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4701": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_RADIAL_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 76.0,
        "width_m": 62.0,
        "note": "Monumental multi-cellular stacked-basalt dry-stone wheel/petal enclosure complex (~76m N-S x 62m E-W total masonry cluster) with razor-sharp black walls enclosing bright cleared silt radial cells and upper-north satellite rings; crosshair intersects the central/NE ring masonry. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks anywhere in the frame. Detector template preserved at 18m (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-4702": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CLOVERLEAF_MULTICELLULAR_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 36.0,
        "width_m": 28.0,
        "note": "Dead-center textbook 4-cell cloverleaf/multi-cellular stacked-basalt dry-stone enclosure (~36m N-S x 28m E-W inner masonry footprint inside a ~55x62m cleared stone apron) with razor-sharp black dry-stone walls enclosing bright cleared silt interiors. Corroborated in true-color Esri imagery (Panel 4). Faint older diagonal desert track passes cleanly ~35m SW without touching or intersecting the intact masonry. Detector template preserved at 18m (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-4703": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blown-out bright white glare/silt blob inside pixelated low-resolution mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4704": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Scattered dark basalt boulders/desert shrubs on pale silt flat; zero coherent continuous stacked dry-stone walls.",
    },
    "CHT-MENA-4705": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Smooth pale silt blowout/eroded slope; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4706": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE_AND_TRACK",
        "note": "Inspected full 6-panel plate: jagged natural dark basalt ridge with prominent bright modern vehicle tracks/graded road cutting across bottom-right; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4707": {
        "status": "KILLED",
        "category": "NATURAL_ERODED_SLOPE",
        "note": "Natural eroded scree slope with bright streaks; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4708": {
        "status": "KILLED",
        "category": "MODERN_LINEAR_EMBANKMENT",
        "note": "Straight N-S modern embankment/track/pipeline cutting vertically through frame; modern anthropogenic feature.",
    },
    "CHT-MENA-4709": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SILT_PATCH",
        "note": "Irregular pale silt pocket inside dark basalt rubble; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4710": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_SCRUB_CLUSTER",
        "note": "Inspected full 6-panel plate: scattered dark basalt boulders/desert shrubs flanked closely on both west (~40m) and east (~35m) by straight modern vehicle tracks/roads; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4711": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_GLARE",
        "note": "Blown-out bright white glare blob in pixelated mosaic with straight modern track/powerline along bottom.",
    },
    "CHT-MENA-4712": {
        "status": "KILLED",
        "category": "NATURAL_SILT_STREAKS",
        "note": "Blurry pale silt streaks across dark basalt terrain; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4713": {
        "status": "KILLED",
        "category": "NATURAL_WADI_AND_ROAD",
        "note": "Sinuous dark wadi/drainage line paired with straight bright modern road across bottom-right; zero masonry.",
    },
    "CHT-MENA-4714": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Large irregular pale silt blowout/eroded slope; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4715": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Straight NW-SE modern road/pipeline trench cutting diagonally through frame; modern linear infrastructure.",
    },
    "CHT-MENA-4716": {
        "status": "KILLED",
        "category": "MODERN_STRUCTURES_AND_ROAD",
        "note": "Modern dark anthropogenic blocks/shadows with straight modern road along bottom edge.",
    },
    "CHT-MENA-4717": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Blurry blown-out pale silt flat on low-resolution mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4718": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blown-out yellow-white glare blob in pixelated low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-4719": {
        "status": "KILLED",
        "category": "NATURAL_SILT_TONGUE",
        "note": "Natural bright pale silt tongue bordered by dark basalt flow; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-4720": {
        "status": "KILLED",
        "category": "MODERN_LINEAR_SCARS",
        "note": "Parallel straight diagonal dark linear scars/tracks cutting across frame; zero archaeological masonry.",
    },
    "CHT-MENA-4721": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blown-out bright white glare blob in pixelated low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-4722": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_ROAD",
        "note": "Inspected full 6-panel plate: prominent straight bright road/track running west of crosshair; natural dark basalt rubble mosaic with zero coherent stacked dry-stone masonry at center.",
    },
    "CHT-MENA-4723": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_SILT",
        "note": "Irregular pale silt blowout crossed at bottom by crisp twin straight modern vehicle tracks.",
    },
    "CHT-MENA-4724": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Straight NNW-SSE modern road/tracks/pipeline corridor cutting vertically through pixelated imagery.",
    },
    "CHT-MENA-4725": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry chromatic dark/white basalt noise mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4726": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SLOPE_EDGE",
        "note": "Natural curved dark basalt slope edge against pale silt; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4727": {
        "status": "KILLED",
        "category": "NATURAL_ERODED_SILT_SLOPE",
        "note": "Natural eroded pale silt gullies and ridges; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4728": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Pale silt flat with sparse scattered dark boulders/scrub; zero coherent stacked dry-stone masonry at crosshair.",
    },
    "CHT-MENA-4729": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blown-out bright white glare blob in pixelated low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-4730": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blown-out yellow-white glare blobs in pixelated low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-4731": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_LOBE",
        "note": "Natural dark basalt flow lobe flanking smooth pale silt; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-4732": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_GLARE",
        "note": "Straight modern track paired with cyan chromatic glare/noise in pixelated imagery.",
    },
    "CHT-MENA-4733": {
        "status": "KILLED",
        "category": "NATURAL_ERODED_SLOPE",
        "note": "Natural eroded dark basalt slope with pale silt streaks; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4734": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry chromatic basalt/silt noise mosaic; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4735": {
        "status": "KILLED",
        "category": "MODERN_INTERSECTING_TRACKS",
        "note": "Multiple intersecting straight modern vehicle tracks/roads across scattered boulders/scrub.",
    },
    "CHT-MENA-4736": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Scattered dark basalt boulders/scrub on pale silt flat; zero coherent continuous stacked dry-stone walls.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 206, f"Expected 206 existing discoveries, got {len(existing_list)}"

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
