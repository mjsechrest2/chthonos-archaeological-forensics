"""Apply 100% visual Red-Team verdicts for MENA Wave 37B (CHT-MENA-5101..5136),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v59_mena_wave37b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v59_mena_wave37b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v59_mena_wave37b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5101": {
        "status": "KILLED",
        "category": "NATURAL_WADI_EDGE",
        "note": "Natural pale wadi/silt channel edge lined with scattered dark basalt boulders/desert scrub; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5102": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry bright silt/basalt noise mosaic; zero resolvable stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5103": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_SILT_BLOBS",
        "note": "Faint straight modern vehicle tracks cutting diagonally across pale silt glare blobs; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5104": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CIRCULAR_RING_AND_SATELLITE_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 40.0,
        "width_m": 28.0,
        "note": "Inspected full 6-panel plate: dead-center razor-sharp circular stacked-basalt dry-stone enclosure (~19m main ring) with attached SE satellite ring (~11m) forming a ~40m x 28m cluster along a pale curved wadi terrace edge (additional contiguous stone cells extend SW along the same bank for ~85m total). Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern compounds or rectangular corrals. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5105": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white glare/silt blob inside pixelated low-resolution mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5106": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry dark basalt/scrub mosaic noise; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5107": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "WHEEL_RING_AND_SATELLITE_CAIRN_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 38.0,
        "width_m": 34.0,
        "note": "Inspected full 6-panel plate: dead-center textbook circular stacked-basalt dry-stone wheel/ring enclosure (~22m inner ring diameter) surrounded by an arc of small satellite cairns/cells on its NW/N perimeter (~38m x 34m total centered cluster), with a second monumental multi-cellular honeycomb basalt enclosure complex visible ~95m SSE in Panels 1 and 4. Zero modern tracks/roads anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-5108": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_HONEYCOMB_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 46.0,
        "width_m": 26.0,
        "note": "Inspected full 6-panel plate: textbook interlocking multi-cellular honeycomb stacked-basalt dry-stone enclosure cluster (~46m E-W x 26m N-S contiguous 3-cell cluster at crosshair, full ridge chain ~70m NW-SE) perched along a low basalt ridge edge. Razor-sharp dark walls enclosing cleared silt interiors corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads. Detector template preserved (28.0m).",
    },
    "CHT-MENA-5109": {
        "status": "KILLED",
        "category": "NATURAL_WADI_AND_TRACK",
        "note": "Straight diagonal pale wadi/track bordered by scattered dark boulders/scrub; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5110": {
        "status": "KILLED",
        "category": "MODERN_GRADED_TRACKS",
        "note": "Bright parallel vertical modern vehicle tracks/graded roads cutting across frame.",
    },
    "CHT-MENA-5111": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright circular white glare/silt blob inside pixelated low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-5112": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_AND_TRACKS",
        "note": "Bright rectangular modern structure/compound connected to straight modern vehicle tracks.",
    },
    "CHT-MENA-5113": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Pixelated low-resolution chromatic glare/noise mosaic; zero resolvable masonry walls.",
    },
    "CHT-MENA-5114": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural pale silt flat/drainage wadi channel emerging into dark basalt; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5115": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Pixelated chromatic orange/cyan boulder and scrub band; zero resolvable masonry.",
    },
    "CHT-MENA-5116": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_SCRUB",
        "note": "Straight modern road/track running along bottom edge with scattered dark boulders/scrub on slope.",
    },
    "CHT-MENA-5117": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_AND_ROAD",
        "note": "Bright modern rectangular compound/building flanked by crisp straight modern graded road on west edge.",
    },
    "CHT-MENA-5118": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright orange rounded glare blob in pixelated low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-5119": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white glare spot inside noisy low-resolution basalt mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-5120": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural pale sandy wadi channel with scattered dark bushes/boulders; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5121": {
        "status": "KILLED",
        "category": "LOWRES_CURVED_ARTIFACT_EDGE",
        "note": "Curved low-resolution basalt/silt berm or imagery-seam edge; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-5122": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Noisy mottled basalt/silt clutter; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5123": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Pixelated orange/yellow scatter of dark basalt boulders/desert scrub; zero coherent masonry.",
    },
    "CHT-MENA-5124": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Pixelated dark basalt rubble/scrub edge against pale silt; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5125": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "BASALT_HUB_AND_RADIAL_WALL_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 58.0,
        "width_m": 42.0,
        "note": "Inspected full 6-panel plate: dead-center prominent dark oval basalt hub/cairn/pool (~22m x 14m, relief 13.8 cm) anchored to razor-sharp radiating linear and polygonal stacked-basalt dry-stone walls enclosing cleared chambers extending eastward (~58m E-W x 42m N-S total complex). Located ~750m W of CHT-MENA-5107 in pristine North Wadi Qattafi basalt plain; corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads. Detector template preserved (42.0m).",
    },
    "CHT-MENA-5126": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Natural elongated dark basalt outcrop/ridge bordering pale silt streak; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5127": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Blurry pale silt slope meeting dark basalt edge; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5128": {
        "status": "KILLED",
        "category": "LOWRES_WADI_STREAK",
        "note": "Blurry low-resolution pale diagonal silt streak/wadi; zero resolvable masonry.",
    },
    "CHT-MENA-5129": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white rounded silt/glare blob surrounded by dark basalt noise; zero resolvable masonry.",
    },
    "CHT-MENA-5130": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Pixelated low-resolution bright glare spot in dark mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-5131": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white glare/silt blob inside mottled basalt mosaic; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5132": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Low-resolution chromatic orange/purple glare mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-5133": {
        "status": "KILLED",
        "category": "MODERN_TRACK_IN_NOISE",
        "note": "Straight pale modern vehicle track/road zigzagging through pixelated basalt noise.",
    },
    "CHT-MENA-5134": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_GLARE",
        "note": "Crisp straight double-track modern road crossing frame alongside bright glare spots.",
    },
    "CHT-MENA-5135": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural branching pale silt drainage/wadi floor carving through basalt; zero coherent masonry.",
    },
    "CHT-MENA-5136": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Blurry bright pale silt flat bordered by irregular basalt noise; zero coherent stacked dry-stone masonry.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 221, f"Expected 221 existing discoveries, got {len(existing_list)}"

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
