"""Apply 100% visual Red-Team verdicts for MENA Wave 39B (CHT-MENA-5501..5536),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v61_mena_wave39b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v61_mena_wave39b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v61_mena_wave39b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5501": {
        "status": "KILLED",
        "category": "MODERN_STORAGE_TANKS",
        "note": "Modern white cylindrical storage tanks/silos casting sharp parallel dark shadows inside a graded compound.",
    },
    "CHT-MENA-5502": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white glare/silt flat inside noisy dark basalt mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5503": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_SCATTER",
        "note": "Natural orange sand/silt pocket dotted with dark desert scrub/boulders; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5504": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Crisp straight modern highway/pipeline corridor cutting diagonally across frame.",
    },
    "CHT-MENA-5505": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "DOUBLE_CELL_FIGURE8_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 26.0,
        "width_m": 18.0,
        "note": "Inspected full 6-panel plate: dead-center textbook double-celled figure-8 stacked-basalt dry-stone enclosure (~26m E-W x 18m N-S main contiguous dark stone unit; broader pale stone apron/terrace ~42m x 34m, relief 14.4 cm) perched on a pale silt spur overlooking dark basalt. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads or rectangular corrals anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5506": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROPS",
        "note": "Inspected full 6-panel plate: natural pale silt/basalt ridge outcrops and curved erosion scarps in Panel 4; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5507": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Heavily chromatic orange/cyan pixelated basalt boulder and desert scrub scatter; zero coherent masonry.",
    },
    "CHT-MENA-5508": {
        "status": "KILLED",
        "category": "MODERN_STORAGE_TANK_AND_ROAD",
        "note": "Modern white cylindrical storage tank/silo with dark shadow inside bermed compound beside a straight vertical modern road.",
    },
    "CHT-MENA-5509": {
        "status": "KILLED",
        "category": "AMBIGUOUS_NATURAL_PLAYA_RIM",
        "note": "Inspected full 6-panel plate: ~88m pale sub-circular ring in far-eastern desert between SW-NE drainage channels, but Panel 4 is soft with zero resolvable stacked dry-stone masonry courses or internal wall architecture. Killed under strict Ironclad clarity bar.",
    },
    "CHT-MENA-5510": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural basalt/silt margin lined with scattered dark desert scrub; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5511": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "SPIRAL_PARTITIONED_BASALT_RING_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 20.0,
        "width_m": 20.0,
        "note": "Inspected full 6-panel plate: dead-center razor-sharp circular/spiral stacked-basalt dry-stone enclosure (~20m E-W x 20m N-S, relief 8.0 cm) with an inner curved stone partition cell (~10m) and scattered outer stone apron. Corroborated cleanly in true-color Esri imagery (Panel 4). Note: a straight faint dirt track passes ~55m S without intersecting the ancient masonry, and a secondary small stone ring sits ~100m SE. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5512": {
        "status": "KILLED",
        "category": "NATURAL_WADI_MARGIN",
        "note": "Natural pale silt pocket/wadi margin against dark basalt; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5513": {
        "status": "KILLED",
        "category": "LOWRES_SILT_POCKET",
        "note": "Blurry pale silt patch inside noisy dark basalt mosaic; zero resolvable stacked dry-stone walls.",
    },
    "CHT-MENA-5514": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_SCATTER",
        "note": "Scattered dark desert scrub/boulders on sand/silt with faint vertical track on west edge; zero dry-stone masonry.",
    },
    "CHT-MENA-5515": {
        "status": "KILLED",
        "category": "LOWRES_SILT_NOISE",
        "note": "Blurry low-resolution pale silt noise mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5516": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Straight bright modern highway/pipeline corridor bisecting frame.",
    },
    "CHT-MENA-5517": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry dark basalt noise with tiny bright dot; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5518": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Straight modern road/pipeline with scrub band running E-W across frame.",
    },
    "CHT-MENA-5519": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural basalt/silt edge with scattered desert scrub; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5520": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_WHEEL_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 44.0,
        "width_m": 34.0,
        "note": "Inspected full 6-panel plate: dead-center textbook multi-celled segmented wheel/lobed stacked-basalt dry-stone enclosure (~44m E-W x 34m N-S, relief 5.9 cm) comprising 5-6 distinct radiating stone-walled chambers within a razor-sharp kidney/oval dark basalt perimeter wall. Corroborated with exceptional clarity in true-color Esri imagery (Panel 4) with zero modern tracks/roads or rectangular corrals anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5521": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_OR_ERODED_CAIRN",
        "note": "Inspected full 6-panel plate: irregular dark basalt mound/outcrop sitting in a pale Y-shaped silt junction; zero resolvable hollow ring or stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5522": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_PAD",
        "note": "Modern graded road/pipeline on north edge and straight dirt track on south edge flanking a flat mound/pad.",
    },
    "CHT-MENA-5523": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Chromatic red/cyan pixelated basalt boulder and scrub band; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5524": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_NEAR_HIGHWAY",
        "note": "Inspected full 6-panel plate: modern bulldozed earthen square compound/reservoir sitting immediately south (<20m) of a straight paved highway/pipeline corridor.",
    },
    "CHT-MENA-5525": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white glare/silt blob inside dark noisy mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5526": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Blurry basalt/silt ridge and dark curved drainage channel/track; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5527": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry chromatic basalt/silt noise mosaic; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5528": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Blurry natural basalt ridge/drainage edge; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5529": {
        "status": "KILLED",
        "category": "LOWRES_SILT_POCKETS",
        "note": "Blurry low-resolution pale silt pockets inside basalt noise; zero resolvable masonry walls.",
    },
    "CHT-MENA-5530": {
        "status": "KILLED",
        "category": "MODERN_GRADED_ROAD",
        "note": "Straight diagonal bright modern graded road/track bisecting frame.",
    },
    "CHT-MENA-5531": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACKS",
        "note": "Intersecting curved modern vehicle tracks crossing basalt/silt flat; zero ancient masonry.",
    },
    "CHT-MENA-5532": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Straight modern highway/pipeline corridor with scrub line cutting diagonally across frame.",
    },
    "CHT-MENA-5533": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN",
        "note": "Natural flat pale silt pan/wadi margin against basalt noise; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5534": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Chromatic red/black pixelated boulder and desert scrub scatter; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5535": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_PIPELINE",
        "note": "Straight diagonal modern track/pipeline bisecting center of frame.",
    },
    "CHT-MENA-5536": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Chromatic blue/orange pixelated basalt noise; zero coherent stacked dry-stone masonry.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 230, f"Expected 230 existing discoveries, got {len(existing_list)}"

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
