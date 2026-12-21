"""Apply 100% visual Red-Team verdicts for MENA Wave 38B (CHT-MENA-5301..5336),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v60_mena_wave38b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v60_mena_wave38b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v60_mena_wave38b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5301": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 60.0,
        "width_m": 48.0,
        "note": "Inspected full 6-panel plate: prominent multi-cellular stacked-basalt dry-stone enclosure cluster perched on a basalt spur overlooking a pale wadi. Multiple razor-sharp circular stone rings (~12-18m each) form an interlocking core cluster (~60m x 48m centered; broader perimeter apron ~110m x 95m in Panel 4). Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads or rectangular corrals anywhere in frame. Detector template preserved (28.0m).",
    },
    "CHT-MENA-5302": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Irregular natural basalt/silt contact edge with vague scattered boulder/scrub speckles; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5303": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Dark blurry basalt outcrop/shadow noise against pale silt slope; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5304": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Pixelated chromatic orange/cyan basalt boulder and scrub noise; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-5305": {
        "status": "KILLED",
        "category": "LOW_CONTRAST_NOISY_RING_NEAR_TRACK",
        "note": "Inspected full 6-panel plate: faint circular stone ring visible in Panel 4, but heavily degraded by chromatic noise/low contrast in Panels 1-2 with a straight diagonal modern vehicle track cutting across the NW corner (~120m away). Killed under strict Ironclad clarity bar.",
    },
    "CHT-MENA-5306": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Straight pale sandy wadi channel/track lined with dark desert bushes; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5307": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Pixelated scatter of dark basalt boulders and desert scrub; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5308": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "ISOLATED_BASALT_RING_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 18.0,
        "width_m": 15.0,
        "note": "Inspected full 6-panel plate: dead-center razor-sharp isolated dark stacked-basalt ring enclosure (~18m E-W x 15m N-S, relief 18.4 cm) standing in a pale silt flat with subtle ancillary stone walls/terraces extending SW (~65m total site extent). Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Distinct site ~590m WSW of CHT-MENA-5324. Detector template preserved (desert_kite -> arid_stone_enclosure, 28.0m).",
    },
    "CHT-MENA-5309": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_SCATTER",
        "note": "Scattered dark desert scrub dots across flat orange sand/silt; zero stacked dry-stone masonry.",
    },
    "CHT-MENA-5310": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "DOUBLE_CELL_FIGURE8_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 32.0,
        "width_m": 18.0,
        "note": "Inspected full 6-panel plate: dead-center textbook double-celled figure-8 stacked-basalt dry-stone enclosure (~32m N-S x 18m E-W main contiguous unit, relief 18.2 cm) with a crisp detached circular satellite ring (~9m) immediately north (~44m x 22m cohesive cluster; minor ring ~50m SE). Corroborated cleanly in true-color Esri imagery (Panel 4). Note: a straight N-S dirt track passes ~55m E without intersecting the ancient masonry. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5311": {
        "status": "KILLED",
        "category": "MODERN_PIPELINE_AND_GLARE",
        "note": "Bright white glare/silt blob adjacent to straight vertical modern graded track/pipeline on west edge.",
    },
    "CHT-MENA-5312": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry low-resolution pale silt and dark basalt noise mosaic; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5313": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural pale curved silt/wadi pocket enclosed by irregular basalt noise; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5314": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Crisp straight modern graded highway/pipeline running N-S across frame.",
    },
    "CHT-MENA-5315": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white glare/silt blob inside low-resolution mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5316": {
        "status": "KILLED",
        "category": "MODERN_GRADED_ROAD",
        "note": "Straight diagonal bright modern graded road cutting across chromatic basalt noise.",
    },
    "CHT-MENA-5317": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Heavily pixelated chromatic boulder/scrub band; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5318": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CLUSTERED_RING_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 56.0,
        "width_m": 30.0,
        "note": "Inspected full 6-panel plate: dead-center crisp circular stacked-basalt ring enclosure (~18m x 16m, relief 13.7 cm) anchoring a contiguous 3-ring central cluster (~56m E-W x 30m N-S) within a broader multi-ring settlement/enclosure complex spanning ~100m E-W (6-8 circular stone rings visible cleanly in Panel 4). Zero modern tracks/roads anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5319": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Blurry basalt/silt noise with straight diagonal modern track cutting across upper-right corner.",
    },
    "CHT-MENA-5320": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blurry bright pale silt patch surrounded by dark low-resolution mosaic noise; zero resolvable masonry.",
    },
    "CHT-MENA-5321": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_SCATTER",
        "note": "Scattered dark desert scrub dots on bare sand/silt; zero stacked dry-stone masonry.",
    },
    "CHT-MENA-5322": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry dark basalt and pale silt noise mosaic; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5323": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_GLARE",
        "note": "Bright rectangular modern structure/glare artifact inside noisy chromatic mosaic.",
    },
    "CHT-MENA-5324": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "DSHAPED_WADI_BANK_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 20.0,
        "width_m": 15.0,
        "note": "Inspected full 6-panel plate: dead-center razor-sharp D-shaped/rounded stacked-basalt dry-stone enclosure (~20m N-S x 15m E-W main cell, relief 15.9 cm) perched on the east bank of a pale N-S wadi channel, with subtle attached outer stone court (~36m x 22m). Two additional crisp circular stone enclosures sit ~55m W across the wadi and a C-shaped cell sits ~70m NNW. Zero modern tracks/roads anywhere in frame. Distinct site ~590m ENE of CHT-MENA-5308. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5325": {
        "status": "KILLED",
        "category": "NATURAL_WADI_AND_TRACK",
        "note": "Linear dark basalt drainage/track feature crossing frame; zero coherent stacked dry-stone enclosure.",
    },
    "CHT-MENA-5326": {
        "status": "KILLED",
        "category": "MODERN_TRACK_IN_NOISE",
        "note": "Blurry basalt/silt noise crossed by faint straight diagonal modern vehicle tracks.",
    },
    "CHT-MENA-5327": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Pixelated dark basalt boulder/scrub scatter; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5328": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Blurry silt/basalt ridge edge with vertical streak; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5329": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OFF_CENTER",
        "note": "Straight diagonal modern track/pipeline bisecting center; small faint ring sits well off-center to the north.",
    },
    "CHT-MENA-5330": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_GLARE",
        "note": "Straight modern road/track across top edge above blurry bright silt glare blob.",
    },
    "CHT-MENA-5331": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Pixelated scatter of dark boulders and scrub; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5332": {
        "status": "KILLED",
        "category": "LOWRES_SILT_POCKETS",
        "note": "Blurry low-resolution pale silt pockets between dark basalt ridges; zero resolvable masonry walls.",
    },
    "CHT-MENA-5333": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural pale silt flat/edge against basalt noise; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5334": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blurry bright pale silt flat inside low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-5335": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STREAKS",
        "note": "Natural dark basalt/drainage streaks; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-5336": {
        "status": "KILLED",
        "category": "LOWRES_GLARE_AND_TRACK",
        "note": "Bright white glare blob next to dark shadow/track edge in low-resolution mosaic; zero resolvable masonry.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 225, f"Expected 225 existing discoveries, got {len(existing_list)}"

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
