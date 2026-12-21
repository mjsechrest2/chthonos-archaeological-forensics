"""Apply 100% visual Red-Team verdicts for MENA Wave 36B (CHT-MENA-4901..4936),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v58_mena_wave36b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v58_mena_wave36b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v58_mena_wave36b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4901": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_RADIAL_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 70.0,
        "width_m": 58.0,
        "note": "Dead-center monumental multi-cellular stacked-basalt dry-stone wheel/petal enclosure complex (~70m N-S x 58m E-W total masonry footprint) with razor-sharp black walls enclosing bright cleared silt radial cells. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in the frame. Detector template preserved (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-4902": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 66.0,
        "width_m": 58.0,
        "note": "Dead-center textbook multi-cellular stacked-basalt dry-stone enclosure complex (~66m N-S x 58m E-W masonry cluster, with a bonus satellite enclosure complex ~90m SSW) showing razor-sharp black circular/oval walls enclosing bright cleared silt interiors. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads. Detector template preserved (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-4903": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright orange-yellow glare/silt blob inside noisy pixelated basalt mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4904": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_SILT_BLOBS",
        "note": "Pale silt blobs flanked by straight bright modern vehicle tracks/scars on east edge; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-4905": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Chromatic dark/white basalt noise mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4906": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Pixelated low-resolution brown/white glare blob; zero resolvable masonry walls.",
    },
    "CHT-MENA-4907": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SCRUB",
        "note": "Prominent straight bright modern road/track cutting diagonally on west edge with scattered dark boulders/desert scrub; zero masonry.",
    },
    "CHT-MENA-4908": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural curved dark basalt flow/terrace edge against pale silt flat; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-4909": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry dark basalt/pale silt slope noise; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4910": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 48.0,
        "width_m": 42.0,
        "note": "Dead-center textbook multi-cellular stacked-basalt dry-stone enclosure complex (~48m N-S x 42m E-W masonry cluster) perched on basalt bench above pale wadi floor to south, with razor-sharp black walls enclosing cleared silt cells. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads. Detector template preserved (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-4911": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright orange-pink circular glare blob inside pixelated low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-4912": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RUBBLE_EDGE",
        "note": "Natural eroded dark basalt/silt rubble edge; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-4913": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Curved bright yellow/white natural wadi/silt channel in noisy mosaic; zero masonry.",
    },
    "CHT-MENA-4914": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 62.0,
        "width_m": 48.0,
        "note": "Dead-center textbook multi-cellular stacked-basalt dry-stone enclosure complex (~62m N-S x 48m E-W total masonry footprint including northern satellite cells) situated along the east bank of a natural curved wadi channel, with crisp black walls enclosing bright cleared silt cells. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern roads/tracks. Detector template preserved.",
    },
    "CHT-MENA-4915": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_FLOW_BAND",
        "note": "Irregular dark basalt flow/scrub band against pale silt; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-4916": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Scattered dark basalt boulders/desert scrub on orange-brown slope with diagonal track; zero coherent masonry.",
    },
    "CHT-MENA-4917": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_HONEYCOMB_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 68.0,
        "width_m": 52.0,
        "note": "Dead-center textbook multi-cellular honeycomb/petal stacked-basalt dry-stone enclosure complex (~68m N-S x 52m E-W total masonry cluster) overlooking pale wadi floor to SE, with razor-sharp black walls enclosing bright cleared silt cells. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads. Detector template preserved (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-4918": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry pale silt streak / basalt noise; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4919": {
        "status": "KILLED",
        "category": "NATURAL_TERRACE_EDGE",
        "note": "Natural curved dark basalt terrace/wadi bank edge against pale silt; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4920": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Noisy pixelated dark/orange/cyan basalt blotch; zero resolvable masonry walls.",
    },
    "CHT-MENA-4921": {
        "status": "KILLED",
        "category": "MODERN_ROADS_AND_GLARE",
        "note": "Straight intersecting modern roads/vehicle tracks/powerline corridors paired with bright white glare.",
    },
    "CHT-MENA-4922": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 38.0,
        "width_m": 30.0,
        "note": "Dead-center textbook multi-cellular stacked-basalt dry-stone enclosure (~38m NW-SE x 30m NE-SW main masonry cluster inside a ~60m cleared stone apron) with razor-sharp black walls enclosing bright cleared silt cells. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads. Detector template preserved.",
    },
    "CHT-MENA-4923": {
        "status": "KILLED",
        "category": "MODERN_INTERSECTING_TRACKS",
        "note": "Multiple intersecting straight modern vehicle tracks/roads crossing bright silt disturbance.",
    },
    "CHT-MENA-4924": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Scattered dark basalt boulders/desert scrub on pale silt flat; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-4925": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_HONEYCOMB_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 62.0,
        "width_m": 52.0,
        "note": "Dead-center textbook multi-cellular honeycomb/petal stacked-basalt dry-stone enclosure complex (~62m N-S x 52m E-W masonry cluster) perched on a dark basalt bluff overlooking a curved pale wadi floor to SE. Crisp walls corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads. Detector template preserved (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-4926": {
        "status": "KILLED",
        "category": "MODERN_LINEAR_EMBANKMENT",
        "note": "Straight dark linear track/trench/embankment cutting diagonally through frame; modern anthropogenic feature.",
    },
    "CHT-MENA-4927": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright yellow-white glare blob in pixelated low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-4928": {
        "status": "KILLED",
        "category": "LOW_RELIEF_AMBIGUOUS_NETWORK",
        "note": "Inspected full 6-panel plate: sprawling low-relief curvilinear dark network of desiccated drainage/shrub rills or severely degraded walls with only 4.8 cm optical relief and curved dark linear scar along south edge; does not meet Ironclad razor-sharp masonry standard.",
    },
    "CHT-MENA-4929": {
        "status": "KILLED",
        "category": "MODERN_ROADS_AND_GLARE",
        "note": "Bright white glare blob flanked closely on east by straight modern roads/tracks.",
    },
    "CHT-MENA-4930": {
        "status": "KILLED",
        "category": "NATURAL_SILT_POCKET_AND_RIDGE",
        "note": "Inspected full 6-panel plate: natural pale silt pocket/blowout bordered by curved dark basalt outcrop ridges; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4931": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 56.0,
        "width_m": 38.0,
        "note": "Dead-center textbook multi-cellular stacked-basalt dry-stone enclosure complex (~56m N-S x 38m E-W including north satellite cells; ~42m x 30m main oval loop with internal divider cell) with razor-sharp dark walls enclosing bright cleared silt interiors. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads. Detector template preserved.",
    },
    "CHT-MENA-4932": {
        "status": "KILLED",
        "category": "NATURAL_ERODED_RIDGES",
        "note": "Natural eroded silt ridges/shadow cracks with scattered dark boulders/scrub; zero masonry.",
    },
    "CHT-MENA-4933": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_GLARE",
        "note": "Bright white glare star intersected by straight modern vehicle tracks/roads.",
    },
    "CHT-MENA-4934": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural rounded dark basalt outcrop/depression; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4935": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Scattered dark basalt boulders/desert scrub on orange-brown ridge; zero coherent masonry.",
    },
    "CHT-MENA-4936": {
        "status": "KILLED",
        "category": "MODERN_GRADED_ROAD",
        "note": "Prominent diagonal modern graded road/vehicle tracks cutting across frame.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 211, f"Expected 211 existing discoveries, got {len(existing_list)}"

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
