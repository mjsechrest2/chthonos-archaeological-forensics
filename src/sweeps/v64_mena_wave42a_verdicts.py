"""Apply 100% visual Red-Team verdicts for MENA Wave 42A (CHT-MENA-6001..6036),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v64_mena_wave42a_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v64_mena_wave42a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v64_mena_wave42a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-6001": {
        "status": "KILLED",
        "category": "MODERN_ROAD_ADJACENT",
        "note": "Inspected full 6-panel plate: genuine 5-cell basalt enclosure cluster at center, but a razor-straight bright modern graded road runs N-S ~20-25m east of center, directly grazing/bisecting the eastern flank of the archaeological complex. Killed under ruthless modern-infrastructure exclusion policy.",
    },
    "CHT-MENA-6002": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry mottled basalt rubble and scrub scatter along pale silt transition; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-6003": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_COMPOUND",
        "morphology": "arid_stone_enclosure",
        "length_m": 78.0,
        "width_m": 58.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center interlocking multicellular stacked-basalt dry-stone enclosure compound (~78m NE-SW x 58m NW-SE central contiguous core within a massive >160m SW-NE aggregate complex, relief 20.8 cm, SNR 14.30σ, sym 0.86) perched on a dark basalt margin overlooking pale silt. Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern roads or tracks anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-6004": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_BASALT_EDGE",
        "note": "Natural dark basalt margin with straight bright modern track/road cutting E-W across frame; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-6005": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Straight bright modern graded road/track slicing diagonally across frame beside small dark basalt dot at center; disqualified as modern.",
    },
    "CHT-MENA-6006": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 52.0,
        "width_m": 48.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center 5-6 cell interlocking stacked-basalt dry-stone enclosure cluster (~52m N-S x 48m E-W core, relief 28.8 cm, SNR 18.03σ, sym 0.89), flanked by multiple crisp circular satellite enclosures ~50-70m W, NE, and NW (~191m S of CHT-MENA-6003). Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern roads or tracks anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-6007": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "HONEYCOMB_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 54.0,
        "width_m": 44.0,
        "note": "Inspected full 6-panel plate: crisp dead-center 6+ cell stacked-basalt dry-stone honeycomb enclosure cluster (~54m E-W x 44m N-S contiguous core inside a ~95m basalt-ridge complex, relief 25.0 cm, SNR 11.61σ, sym 0.73). Faint curving dirt track runs along the northern ridge ~85m N/NE, well clear of the entire structure. Cleanly corroborated in true-color Esri imagery (Panel 4). Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-6008": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural dark basalt lobe bordering pale silt pocket; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-6009": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT_POCKETS",
        "note": "Bright white silt pockets inside natural dark basalt ridge; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6010": {
        "status": "KILLED",
        "category": "MODERN_ROAD",
        "note": "Straight modern double-track dirt road running N-S directly through center of frame; disqualified as modern.",
    },
    "CHT-MENA-6011": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_COMPOUND",
        "morphology": "arid_stone_enclosure",
        "length_m": 68.0,
        "width_m": 38.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center 7-cell stacked-basalt dry-stone compound (~68m N-S x 38m E-W core, relief 23.4 cm, SNR 12.01σ, sym 0.82) featuring 4 interlocking northern circular/ovoid cells joined along a crisp linear stacked-stone wall to 3 southern chambers on a pale silt flat. Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern roads or tracks anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-6012": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Blurry dark basalt ridge framing bright white silt pocket; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6013": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Noisy speckled dark basalt/scrub transition with chromatic aberration; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-6014": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry mottled basalt terrain noise; zero resolvable stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-6015": {
        "status": "KILLED",
        "category": "MODERN_RADIATING_TRACKS",
        "note": "Multiple radiating straight modern vehicle tracks intersecting at center; disqualified as modern.",
    },
    "CHT-MENA-6016": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Overexposed bright white silt clearing inside mottled dark basalt rubble; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6017": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_NOISE",
        "note": "Straight pale modern vehicle tracks crisscrossing blurry basalt lobes; zero coherent masonry.",
    },
    "CHT-MENA-6018": {
        "status": "KILLED",
        "category": "MODERN_ROAD",
        "note": "Straight modern double-track dirt road cutting diagonally across frame; disqualified as modern.",
    },
    "CHT-MENA-6019": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNELS",
        "note": "Dark basalt lobe framing winding pale silt wadi pocket; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6020": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "TWIN_MULTICELLULAR_BASALT_COMPOUNDS",
        "morphology": "arid_stone_enclosure",
        "length_m": 62.0,
        "width_m": 46.0,
        "note": "Inspected full 6-panel plate: museum-grade twin interlocking multicellular stacked-basalt dry-stone compounds straddling center (~62m x 46m primary western honeycomb cluster facing a crisp ~44m eastern circular wheel across a ~20m gap, total twin complex spanning ~110m E-W, relief 24.9 cm, SNR 10.13σ, sym 0.80). Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern graded roads anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-6021": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT_POCKETS",
        "note": "Bright white silt pockets inside dark basalt rubble; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6022": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CLOVER_WHEEL_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 42.0,
        "width_m": 34.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center 4-cell clover/wheel stacked-basalt dry-stone enclosure (~42m N-S x 34m E-W central core, relief 15.9 cm, SNR 10.02σ, sym 0.74), flanked by a razor-sharp 5-cell elongated enclosure ~40m SE and circular satellite enclosures ~55m W and ~55m N. Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern roads or tracks anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-6023": {
        "status": "KILLED",
        "category": "NATURAL_DRAINAGE_AND_SCRUB",
        "note": "Overexposed yellow-orange drainage channel dotted with dark desert scrub bushes; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6024": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_TRACK",
        "note": "Scattered dark desert scrub bushes across pale silt flat with faint diagonal track; zero coherent masonry.",
    },
    "CHT-MENA-6025": {
        "status": "KILLED",
        "category": "LOW_RELIEF_MOSAIC_BORDERLINE",
        "note": "Inspected full 6-panel plate: real faint double-cell stone ring beside linear wall at center, but very low relief (5.9 cm), blocky Esri mosaic seam directly adjacent to eastern flank, and curved vehicle tracks ~110m E/W. Killed under strict Ironclad clarity bar.",
    },
    "CHT-MENA-6026": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Straight pale modern vehicle track running N-S along dark basalt ridge; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6027": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_BASALT_EDGE",
        "note": "Bright curving modern vehicle tracks crisscrossing dark basalt lobes; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6028": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNELS",
        "note": "Winding bright silt wadi channel with faint vehicle tracks in dark basalt; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6029": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry mottled dark basalt outcrops on pale silt; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-6030": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry dark basalt rubble surrounding bright pale silt pocket; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6031": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Overexposed bright white silt pocket inside dark basalt terrain; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6032": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_NOISE",
        "note": "Braided modern vehicle tracks across pale silt and dark basalt margin; zero coherent masonry.",
    },
    "CHT-MENA-6033": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Overexposed bright white silt pocket inside dark basalt terrain; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6034": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "DOUBLE_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 34.0,
        "width_m": 24.0,
        "note": "Inspected full 6-panel plate: museum-grade textbook dead-center figure-8 / double-cell stacked-basalt dry-stone enclosure (~34m N-S x 24m E-W core, relief 11.2 cm, SNR 8.22σ, sym 0.82) isolated cleanly on a pale silt flat at the basalt terrace margin (~177m E of CHT-MENA-6022). Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern roads or tracks anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-6035": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright white silt pocket with faint radiating tracks/drainage lines; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-6036": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry dark basalt rubble and pale silt pocket; zero coherent stacked dry-stone masonry walls.",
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
