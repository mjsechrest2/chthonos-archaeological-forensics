"""Apply 100% visual Red-Team verdicts for MENA Wave 40B (CHT-MENA-5701..5736),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v62_mena_wave40b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v62_mena_wave40b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v62_mena_wave40b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5701": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "ISOLATED_BASALT_RING_CAIRN_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 24.0,
        "width_m": 22.0,
        "note": "Inspected full 6-panel plate: dead-center isolated circular stacked-basalt ring cairn/enclosure (~24m N-S x 22m E-W outer dark basalt stone ring with subtle inner central depression/chamber, relief 23.4 cm) perched in the middle of a clean pale silt clearing ringed by dark basalt ridges. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks, roads, pipelines, or rectangular corrals anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5702": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_AND_TRACK",
        "note": "Inspected full 6-panel plate: natural dark basalt terrace/lobe bordering a bright pale silt flat with a straight/curved dirt track or linear fault/channel cutting across the south edge; zero resolvable stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5703": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Crisp straight diagonal modern road/pipeline bisecting center of frame.",
    },
    "CHT-MENA-5704": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROPS",
        "note": "Inspected full 6-panel plate: irregular dark basalt boulders/mounds protruding through a pale silt pan; zero coherent ring or walled enclosure architecture.",
    },
    "CHT-MENA-5705": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Straight modern road/pipeline cutting diagonally across noisy chromatic basalt.",
    },
    "CHT-MENA-5706": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Natural chromatic basalt boulder and desert scrub scatter; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5707": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_SCATTER",
        "note": "Scattered dark desert scrub/boulders on sand/silt flat; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5708": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural basalt edge / wadi margin with chromatic pixelation; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5709": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CIRCULAR_BASALT_RING_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 20.0,
        "width_m": 19.0,
        "note": "Inspected full 6-panel plate: dead-center razor-sharp circular stacked-basalt ring enclosure (~20m x 19m dark basalt wall enclosing a bright pale circular courtyard, nestled inside a larger pale silt apron ~36m x 28m, relief 17.1 cm). Corroborated cleanly in true-color Esri imagery (Panel 4). Note: a faint straight dirt track passes ~65m north without intersecting the ancient masonry. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5710": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 32.0,
        "width_m": 28.0,
        "note": "Inspected full 6-panel plate: dead-center multi-celled clustered stacked-basalt dry-stone enclosure (~32m x 28m compound comprising 3-4 distinct pale circular/oval stone-walled chambers, relief 14.7 cm) set within a dark basalt lobe overlooking pale silt flats (~400m N of CHT-MENA-5709). Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks, roads, or rectangular corrals anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5711": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_CORRAL_JUNCTION",
        "note": "Crisp straight modern graded road/corral fence junction bisecting frame.",
    },
    "CHT-MENA-5712": {
        "status": "KILLED",
        "category": "LOWRES_SILT_FLAT",
        "note": "Blurry low-resolution pale silt flat/scarp; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5713": {
        "status": "KILLED",
        "category": "AMBIGUOUS_BASALT_HEADLAND",
        "note": "Inspected full 6-panel plate: rounded dark basalt headland extending SW into pale silt flat (~233m ENE of CHT-MENA-5709), but pale patch on its north side is off-center and lacks razor-sharp coursed dry-stone wall partitions in Panel 4. Killed under strict Ironclad clarity bar.",
    },
    "CHT-MENA-5714": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white glare/oval silt spot in blurry chromatic mosaic; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-5715": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Chromatic blurry mosaic with vertical edge/track; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5716": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_SCATTER_AND_TRACK",
        "note": "Natural desert scrub/boulder scatter with faint vertical dirt track; zero coherent masonry.",
    },
    "CHT-MENA-5717": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Heavily chromatic pixelated boulder and desert scrub patch; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5718": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Parallel straight modern highway/pipeline lanes cutting diagonally across frame.",
    },
    "CHT-MENA-5719": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROPS",
        "note": "Inspected full 6-panel plate: natural dark basalt lobes/mounds flanking a curved silt drainage channel/wadi margin; crosshair sits between outcrops with zero coherent enclosure.",
    },
    "CHT-MENA-5720": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Crisp straight diagonal modern highway/pipeline corridor bisecting frame.",
    },
    "CHT-MENA-5721": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Natural dark basalt boulder/scrub patches on pale silt; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5722": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Chromatic basalt noise with faint linear track; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5723": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_EDGE",
        "note": "Inspected full 6-panel plate: crosshair sits off-center on pale silt margin beside a natural dark basalt ridge/outcrop; zero resolvable hollow ring or dry-stone masonry walls.",
    },
    "CHT-MENA-5724": {
        "status": "KILLED",
        "category": "NATURAL_DRAINAGE_SCARP",
        "note": "Blurry pinkish natural drainage/scarp; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5725": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Parallel straight modern highway/pipeline lanes cutting diagonally across frame.",
    },
    "CHT-MENA-5726": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Straight diagonal modern highway/pipeline corridor bisecting frame.",
    },
    "CHT-MENA-5727": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN_EDGE",
        "note": "Blurry natural silt pan edge meeting dark basalt ridge; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5728": {
        "status": "KILLED",
        "category": "AMBIGUOUS_NATURAL_SILT_POCKETS",
        "note": "Inspected full 6-panel plate: cluster of irregular pale silt pockets inside dark basalt in Panel 1 & Panel 4, soft resolution with zero resolvable stacked dry-stone masonry courses or enclosing ring wall.",
    },
    "CHT-MENA-5729": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACKS",
        "note": "Crisp X-intersection of modern graded dirt roads/tracks crossing frame.",
    },
    "CHT-MENA-5730": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_BASALT_NOISE",
        "note": "Noisy chromatic basalt edge with straight modern road in bottom-right corner.",
    },
    "CHT-MENA-5731": {
        "status": "KILLED",
        "category": "MODERN_RECTANGULAR_CORRAL",
        "note": "Modern rectangular fenced corral/pad with straight access tracks.",
    },
    "CHT-MENA-5732": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_PIPELINE_INTERSECTION",
        "note": "Crisp X-intersection of modern graded tracks/pipelines bisecting frame.",
    },
    "CHT-MENA-5733": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Noisy pixelated basalt/scrub mosaic; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5734": {
        "status": "KILLED",
        "category": "MODERN_WATER_POND_AND_ROAD",
        "note": "Inspected full 6-panel plate: stark black oval pit/reservoir sitting immediately south (<20m) of a wide curved modern graded dirt road/berm.",
    },
    "CHT-MENA-5735": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Parallel straight modern highway/pipeline lanes crossing frame.",
    },
    "CHT-MENA-5736": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Dark basalt edge/noise against pale silt flat; zero coherent stacked dry-stone masonry.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 238, f"Expected 238 existing discoveries, got {len(existing_list)}"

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
