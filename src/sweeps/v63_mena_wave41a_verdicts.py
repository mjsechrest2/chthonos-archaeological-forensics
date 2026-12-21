"""Apply 100% visual Red-Team verdicts for MENA Wave 41A (CHT-MENA-5801..5836),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v63_mena_wave41a_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v63_mena_wave41a_sweep import (
    DATA_DIR,
    IRONCLAD_MIN_BF,
    IRONCLAD_MIN_PROB,
    IRONCLAD_MIN_SNR,
    IRONCLAD_MIN_SYM,
    MAX_LAT,
    MAX_LON,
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

OUT_VERDICTS_JSON = DATA_DIR / "v63_mena_wave41a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5801": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "STEPPED_BASALT_WALL_AND_CELLS",
        "morphology": "arid_stone_enclosure",
        "length_m": 56.0,
        "width_m": 30.0,
        "note": "Inspected full 6-panel plate: dead-center crisp stepped/zig-zag stacked-basalt dry-stone wall segment with integrated ovoid/circular hunting cells (~56m N-S x 30m E-W core, wall spanning >180m across frame, relief 22.1 cm, SNR 10.83σ, sym 0.69) tracing a basalt ridge margin overlooking a pale silt flat. Cleanly corroborated in true-color Esri imagery (Panel 4) with zero modern roads/tracks or buildings anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5802": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "LINEAR_WALL_ENCLOSURE_CHAIN",
        "morphology": "desert_kite",
        "length_m": 48.0,
        "width_m": 28.0,
        "note": "Inspected full 6-panel plate: textbook dead-center multi-cellular stacked-basalt enclosure chain built astride a razor-sharp linear dry-stone guide wall (~48m NW-SE x 28m NE-SW central complex, with a crisp 3-cell northern satellite cluster ~45m NNE and southern cells extending >120m along the wall, relief 19.2 cm, SNR 12.02σ, sym 0.62). Narrow single-course dark stone wall confirmed in true-color Esri imagery (Panel 4) with zero modern vehicle tracks or paved roads anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5803": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_NOISE",
        "note": "Broad curving modern vehicle tracks sweeping across pale silt flat next to basalt margin; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5804": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry basalt rubble and pale silt terrain transition; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5805": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RUBBLE_AND_TRACK",
        "note": "Inspected full 6-panel plate: natural blurry basalt rubble/mounds and curving wadi shadow edge with faint curving track on left; fails Ironclad crisp masonry bar.",
    },
    "CHT-MENA-5806": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 44.0,
        "width_m": 28.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center teardrop/oval stacked-basalt dry-stone enclosure with internal dividing wall and attached small circular satellite cells (~44m NE-SW x 28m NW-SE core, relief 22.7 cm, SNR 10.89σ, sym 0.78), accompanied by a crisp bright-floored circular satellite enclosure ~55m SW. Cleanly corroborated in true-color Esri imagery (Panel 4) with zero modern roads/tracks anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5807": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Dark basalt lobe/ridge meeting pale silt flat; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5808": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Blurry basalt ridge/outcrop edge with faint diagonal scratch/track; zero coherent masonry.",
    },
    "CHT-MENA-5809": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Pixelated dark basalt/scrub speckle along silt transition; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5810": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Straight bright modern graded road or pipeline cutting diagonally across upper frame; disqualified as modern.",
    },
    "CHT-MENA-5811": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 46.0,
        "width_m": 42.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center 4-cell interlocking stacked-basalt dry-stone enclosure cluster (~46m E-W x 42m N-S contiguous core, relief 11.6 cm, SNR 10.67σ, sym 0.78) isolated on a pale silt flat west of a dark basalt margin. Textbook Harrat al-Sham aggregate architecture impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5812": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "DOUBLE_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 30.0,
        "width_m": 18.0,
        "note": "Inspected full 6-panel plate: crisp dead-center figure-8 / double-cell stacked-basalt dry-stone enclosure (~30m N-S x 18m E-W core, relief 20.1 cm, SNR 7.74σ, sym 0.70) perched right on the basalt terrace margin overlooking a pale silt flat to the east, with subtle cleared interior cells and low wing wall extending east. Cleanly corroborated in true-color Esri imagery (Panel 4). Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5813": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry dark basalt rubble patch on pale silt; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5814": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Noisy mottled basalt boulder/scrub scatter; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5815": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Clear double-track modern dirt road running N-S down right side of frame; zero coherent masonry.",
    },
    "CHT-MENA-5816": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry dark basalt terrain noise; zero resolvable stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5817": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Straight diagonal modern road/track across flat silt/basalt margin; disqualified as modern.",
    },
    "CHT-MENA-5818": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Coarsely mottled dark basalt rubble and pale glare edge; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5819": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_TERRACE_AND_GLARE",
        "note": "Bright white silt glare corridor between dark natural basalt terrace flanks; zero coherent masonry.",
    },
    "CHT-MENA-5820": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNELS",
        "note": "Bright white silt clearing meeting dark basalt ridge and incised drainage channels; zero coherent enclosure walls.",
    },
    "CHT-MENA-5821": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "POLYGONAL_BASALT_ENCLOSURE_GROUP",
        "morphology": "arid_stone_enclosure",
        "length_m": 26.0,
        "width_m": 20.0,
        "note": "Inspected full 6-panel plate: razor-sharp dead-center polygonal/sub-rectangular stacked-basalt dry-stone enclosure (~26m N-S x 20m E-W core, relief 15.2 cm, SNR 9.61σ, sym 0.84) with two additional crisp satellite enclosures ~42m NNW (triangular) and ~70m ENE (circular). Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern roads/tracks cutting any structure. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5822": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Overexposed bright white silt clearing blob inside dark basalt terrain; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5823": {
        "status": "KILLED",
        "category": "NATURAL_DRAINAGE_AND_SCRUB",
        "note": "Dendritic dark drainage channels and speckled desert scrub with blue chromatic cast; zero stacked dry-stone masonry.",
    },
    "CHT-MENA-5824": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNELS",
        "note": "Pale silt flat with faint winding drainage channels; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5825": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Straight bright modern graded road or pipeline running across bottom of frame; disqualified as modern.",
    },
    "CHT-MENA-5826": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY",
        "note": "Paved modern highway/road cutting across top of frame; disqualified as modern.",
    },
    "CHT-MENA-5827": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_WHEEL_COMPOUND",
        "morphology": "arid_stone_enclosure",
        "length_m": 72.0,
        "width_m": 54.0,
        "note": "Inspected full 6-panel plate: museum-grade extraordinary dead-center multi-cellular interlocking stacked-basalt wheel/aggregate compound (~72m E-W x 54m N-S central core joining a crisp twin-cell SW unit and a large 5-cell central wheel, relief 25.4 cm, SNR 14.63σ, sym 0.53), plus an equally crisp large 5-cell satellite wheel ~40m NE (~115m total N-S span). Razor-sharp masonry impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5828": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Blurry dark basalt mound/outcrop margin against bright pale silt; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5829": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Blurry curved dark basalt ridge edge; zero resolvable stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5830": {
        "status": "KILLED",
        "category": "MODERN_TRACK_JUNCTION",
        "note": "Straight intersecting modern dirt tracks forming a Y-junction across dark basalt; disqualified as modern.",
    },
    "CHT-MENA-5831": {
        "status": "KILLED",
        "category": "MODERN_RADIATING_TRACKS",
        "note": "Multiple radiating pale modern vehicle tracks crossing basalt terrain; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5832": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark basalt margin against pale silt with faint diagonal track; zero coherent masonry.",
    },
    "CHT-MENA-5833": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "HONEYCOMB_MULTICELLULAR_COMPOUND",
        "morphology": "arid_stone_enclosure",
        "length_m": 72.0,
        "width_m": 54.0,
        "note": "Inspected full 6-panel plate: museum-grade jaw-dropping dead-center cellular honeycomb stacked-basalt dry-stone compound (~72m N-S x 54m E-W main ovoid perimeter enclosing 10+ razor-sharp interlocking dry-stone rooms/cells, plus northern annex lobby reaching ~88m total N-S span, relief 23.1 cm, SNR 11.58σ, sym 0.72). Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern roads/tracks anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5834": {
        "status": "KILLED",
        "category": "LOWRES_CLUSTER_NEAR_TRACKS",
        "note": "Inspected full 6-panel plate: small compact dark cairn/ring cluster on pale silt flat with faint straight crossing dirt tracks ~30-50m NW and NE; killed under ruthless Ironclad clarity bar.",
    },
    "CHT-MENA-5835": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Blurry curved dark basalt lobe surrounding pale silt pocket; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5836": {
        "status": "KILLED",
        "category": "OFF_CENTER_BASALT_NOISE",
        "note": "Noisy mottled basalt rubble across center with faint small cells far off-center at top edge; killed under strict centered-detection policy.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 248, f"Expected 248 existing discoveries, got {len(existing_list)}"

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        assert cid in VERDICT_MAP, f"Missing verdict for {cid}"
        assert (MIN_LAT <= c["lat"] < MAX_LAT) and (MIN_LON <= c["lon"] < MAX_LON), f"{cid} outside partition!"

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
        "partition": f"{MIN_LAT} <= lat < {MAX_LAT} AND {MIN_LON} <= lon < {MAX_LON}",
        "corridor": "Harrat al-Sham West Wadi Qattafi & Jabal Qurma Core (North Qattafi West, Central Qattafi West, Jabal Qurma North, Jabal Qurma South, West Qattafi East Margin)",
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
