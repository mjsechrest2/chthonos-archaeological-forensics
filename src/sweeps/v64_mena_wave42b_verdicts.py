"""Apply 100% visual Red-Team verdicts for MENA Wave 42B (CHT-MENA-6101..6136),
write data/processed/v64_mena_wave42b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v64_mena_wave42b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v64_mena_wave42b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-6101": {
        "status": "KILLED",
        "category": "NATURAL_WADI_SILT_AND_SCRUB",
        "note": "Pale silt/wadi flat between basalt banks dotted with dark basalt boulders/scrub; zero closed dry-stone masonry enclosure.",
    },
    "CHT-MENA-6102": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_PROXIMITY_AND_NO_MASONRY",
        "note": "Inspected full 6-panel plate: irregular L-shaped pale patch with sparse dark scrub/boulders ~80m east of a major straight N-S modern graded dirt highway/pipeline along the west margin of Panels 1 & 4; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-6103": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Chromatic pink-cyan pixelated basalt boulder scatter along silt margin; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-6104": {
        "status": "KILLED",
        "category": "NATURAL_SILT_POCKET",
        "note": "Smooth pale silt pocket protruding into dark basalt; zero coursed dry-stone walls.",
    },
    "CHT-MENA-6105": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_PIPELINE",
        "note": "Dense straight diagonal modern vehicle tracks/pipeline scars bisecting frame.",
    },
    "CHT-MENA-6106": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SCRUB_MARGIN",
        "note": "Natural dark basalt boulder/scrub scatter along linear margin; zero coherent dry-stone walls.",
    },
    "CHT-MENA-6107": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_ROADSIDE_EARTHWORKS",
        "note": "Inspected full 6-panel plate: multiple irregular pale excavated pits/spoil heaps sitting ~40-80m east of a major straight N-S modern graded dirt highway/pipeline corridor (Panels 1 & 4, strong SAR backscatter); modern roadside borrow pits, not ancient dry-stone enclosures.",
    },
    "CHT-MENA-6108": {
        "status": "KILLED",
        "category": "NATURAL_SILT_FLAT_AND_BOULDERS",
        "note": "Bright pale silt flat dotted with dark basalt boulders/scrub; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-6109": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Chromatic pink-cyan pixelated basalt boulder scatter along silt margin; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-6110": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Winding pale silt/wadi channel cutting through dark basalt with faint track in upper right.",
    },
    "CHT-MENA-6111": {
        "status": "KILLED",
        "category": "LOWRES_SILT_MARGIN",
        "note": "Low-resolution blurry silt/basalt margin; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-6112": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCATTER",
        "note": "Chaotic dark basalt boulder/scrub scatter on pale silt; zero coherent coursed dry-stone walls.",
    },
    "CHT-MENA-6113": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PATCH_AND_TRACKS",
        "note": "Irregular pale silt patch with dark boulders/scrub and faint tracks; zero closed masonry enclosure.",
    },
    "CHT-MENA-6114": {
        "status": "KILLED",
        "category": "DARK_VEGETATION_OR_SPOTS_NO_MASONRY",
        "note": "Inspected full 6-panel plate: two small dark circular vegetation/soil spots on a smooth featureless pale silt flat (Panel 4); zero stacked dry-stone masonry walls or structural enclosure footprint.",
    },
    "CHT-MENA-6115": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Heavy chromatic pixelated noise along dark basalt/wadi ridge; zero resolvable masonry.",
    },
    "CHT-MENA-6116": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BASALT_MOSAIC",
        "note": "Irregular pale silt and dark basalt mosaic; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-6117": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Straight E-W modern graded road/berm/pipeline cutting across center of frame.",
    },
    "CHT-MENA-6118": {
        "status": "KILLED",
        "category": "NATURAL_WADI_INTERSECTION",
        "note": "Intersecting pale wadi/drainage channels cutting through dark basalt; zero dry-stone enclosure.",
    },
    "CHT-MENA-6119": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_PROXIMITY",
        "note": "Major straight NW-SE modern graded dirt highway/tracks crossing frame.",
    },
    "CHT-MENA-6120": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_ROADSIDE_EARTHWORK",
        "note": "Inspected full 6-panel plate: pale excavated earthwork/borrow-pit patch (~32m) sitting ~85m west of a major straight NNE-SSW modern graded dirt highway/pipeline corridor (blazing bright in Panels 1 & 4 and Sentinel-1 SAR Panel 3), with a curved vehicle track branching off it.",
    },
    "CHT-MENA-6121": {
        "status": "KILLED",
        "category": "NATURAL_SILT_FLAT_AND_BOULDERS",
        "note": "Irregular pale silt flat with rough dark basalt boulder scatter; zero coherent dry-stone walls.",
    },
    "CHT-MENA-6122": {
        "status": "KILLED",
        "category": "MODERN_TRACK_ON_BASALT",
        "note": "Straight diagonal modern tracks cutting across blurry basalt; zero coherent dry-stone enclosure.",
    },
    "CHT-MENA-6123": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_ROADSIDE_EARTHWORK",
        "note": "Inspected full 6-panel plate: pale excavated earthwork/spoil mound (~28m) sitting ~45m east of the same major straight NNE-SSW modern graded highway/pipeline corridor (Panels 1 & 4); textbook modern roadside borrow pit/quarry spoil.",
    },
    "CHT-MENA-6124": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_PIPELINE",
        "note": "Crisp straight diagonal modern tracks/pipeline corridors crossing frame.",
    },
    "CHT-MENA-6125": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_PIPELINE",
        "note": "Crisp straight diagonal modern tracks/pipeline corridors crossing frame.",
    },
    "CHT-MENA-6126": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDER_RIDGE",
        "note": "Natural elongated dark basalt boulder/scrub ridge on pale silt flat; zero closed dry-stone enclosure.",
    },
    "CHT-MENA-6127": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCATTER",
        "note": "Scattered dark basalt boulders/scrub on pale silt flat; zero coherent coursed dry-stone walls.",
    },
    "CHT-MENA-6128": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Crisp straight E-W modern graded dirt road/pipeline bisecting frame.",
    },
    "CHT-MENA-6129": {
        "status": "KILLED",
        "category": "MODERN_PIPELINE_OR_ROAD",
        "note": "Straight dark E-W modern pipeline/trench/road cutting across center of frame.",
    },
    "CHT-MENA-6130": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SCATTER",
        "note": "Sparse irregular dark basalt scatter on pale silt; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-6131": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_PROXIMITY_AND_BOULDER_CLUSTER",
        "note": "Inspected full 6-panel plate: small irregular cluster of dark scrub/boulders on a pale wadi silt pocket sitting ~80m east of the major straight NNE-SSW modern graded dirt highway/pipeline corridor (Panels 1 & 4); zero coherent stacked dry-stone masonry enclosure walls in Panel 4.",
    },
    "CHT-MENA-6132": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCATTER",
        "note": "Scattered dark basalt boulders/scrub on pale silt flat; zero coherent coursed dry-stone walls.",
    },
    "CHT-MENA-6133": {
        "status": "KILLED",
        "category": "NATURAL_SILT_POCKET",
        "note": "Inspected full 6-panel plate: smooth natural peanut-shaped pale silt pocket/pan extending north from a large silt flat in dark basalt (Panels 1 & 4); zero dry-stone masonry walls.",
    },
    "CHT-MENA-6134": {
        "status": "KILLED",
        "category": "LOWRES_CHROMATIC_SPOT",
        "note": "Blurry low-resolution chromatic pixelated tile with tiny bright orange/white spot; zero resolvable masonry.",
    },
    "CHT-MENA-6135": {
        "status": "KILLED",
        "category": "LOWRES_SILT_PATCHES",
        "note": "Blurry pale silt/basalt patches; zero resolvable dry-stone masonry walls.",
    },
    "CHT-MENA-6136": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_PIPELINE",
        "note": "Dense straight parallel E-W modern tracks/pipeline corridors crossing frame.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 258, f"Expected 258 existing discoveries, got {len(existing_list)}"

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
        "corridor": "Harrat al-Sham East Wisad Pools & Qattafi Basalt Core (Wisad Pools East Core, North Wadi Qattafi East, Central Wadi Qattafi East, Qattafi Basalt South-East, Wisad Far-East Margin)",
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
