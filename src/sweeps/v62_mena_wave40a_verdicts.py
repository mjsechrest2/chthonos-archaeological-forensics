"""Apply 100% visual Red-Team verdicts for MENA Wave 40A (CHT-MENA-5601..5636),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v62_mena_wave40a_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v62_mena_wave40a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v62_mena_wave40a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5601": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "STACKED_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 24.0,
        "width_m": 18.0,
        "note": "Inspected full 6-panel plate: dead-center crisp stacked-basalt dry-stone keyhole/figure-8 enclosure (~24m N-S x 18m E-W core within ~35m cleared apron, relief 19.3 cm, SNR 14.76σ, sym 0.81) perched on a basalt margin overlooking a pale silt flat to the east. Cleanly corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads or buildings anywhere in frame. Distinct site ~215m N of CHT-MENA-5612 and ~530m WSW of CHT-MENA-5603. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5602": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Inspected full 6-panel plate: natural dark basalt outcrop/lobe rising out of pale flat sand/silt with rounded boulder lobes on its west flank; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5603": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 46.0,
        "width_m": 24.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center 4-cell interlocking stacked-basalt dry-stone enclosure cluster (~46m N-S x 24m E-W contiguous walls, relief 20.0 cm, SNR 15.69σ) perched on a pale terrace west of a curving wadi channel. Razor-sharp walls impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Distinct site ~530m ENE of CHT-MENA-5601. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5604": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry pale silt and dark basalt terrain edge; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5605": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Straight modern graded road/track cutting vertically through basalt/silt noise; zero coherent masonry.",
    },
    "CHT-MENA-5606": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Blurry dark basalt lobe/ridge meeting pale silt flat; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5607": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Noisy pixelated basalt speckle with faint thin wall off-center at top-right corner; zero centered masonry structure.",
    },
    "CHT-MENA-5608": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Heavily pixelated dark basalt lobe on flat pale silt; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5609": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SCRUB",
        "note": "Diagonal modern track/wadi crossed by evenly speckled dark desert scrub bushes; zero stacked dry-stone walls.",
    },
    "CHT-MENA-5610": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Straight diagonal modern road/track across top-left of dark blurry basalt terrain; zero coherent masonry.",
    },
    "CHT-MENA-5611": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Overexposed bright white silt glare blob inside dark blurry basalt noise; zero resolvable dry-stone walls.",
    },
    "CHT-MENA-5612": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 44.0,
        "width_m": 32.0,
        "note": "Inspected full 6-panel plate: textbook dead-center multi-cellular stacked-basalt dry-stone enclosure cluster (~44m N-S x 32m E-W core, relief 16.4 cm, SNR 11.15σ, sym 0.86) with prominent southern ovoid cell, adjoining northern cells, and satellite cells visible to the E and NE. Cleanly corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Distinct site ~215m S of CHT-MENA-5601. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5613": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Coarsely pixelated chromatic basalt/boulder speckle; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5614": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Noisy low-contrast dark basalt terrain with faint small arc left of center; fails Ironclad clarity bar.",
    },
    "CHT-MENA-5615": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Pixelated dark basalt and bright silt glare transition edge; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5616": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SCRUB",
        "note": "Straight diagonal sandy track/wadi dotted with dark scrub bushes; zero stacked dry-stone masonry.",
    },
    "CHT-MENA-5617": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Inspected full 6-panel plate: natural sinuous dendritic basalt ridge and incised drainage gully; zero coherent stacked dry-stone enclosure or kite walls.",
    },
    "CHT-MENA-5618": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Natural terraced basalt shadow bands crossed by faint straight track on left; zero stacked dry-stone masonry.",
    },
    "CHT-MENA-5619": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Blurry dark basalt mound/outcrop margin against pale silt; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5620": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_TERRACES",
        "note": "Parallel horizontal basalt ridge ledges/terraces meeting pale silt margin; zero coherent enclosure walls.",
    },
    "CHT-MENA-5621": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Dark blurry basalt terrain with faint linear cracks/tracks; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5622": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Blurry rounded dark basalt lobe against pale silt flat; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5623": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CHAMBERED_BASALT_PLATFORM_OR_CAIRN",
        "morphology": "arid_stone_enclosure",
        "length_m": 22.0,
        "width_m": 20.0,
        "note": "Inspected full 6-panel plate: razor-sharp dead-center square/rectangular chambered stone structure or weathered cairn/tower (~22m x 20m, relief 17.7 cm, SNR 8.93σ, sym 0.71) with distinct internal dark compartments, perched centrally on a cleared dark-basalt ridge summit. Zero modern roads, vehicle tracks, or metallic roof glare anywhere in frame; cleanly corroborated in true-color Esri imagery (Panel 4). Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5624": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blurry bright white silt/glare streak across mottled basalt terrain; zero resolvable stacked dry-stone walls.",
    },
    "CHT-MENA-5625": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Noisy rubble/boulder scatter on silt margin with straight modern track cutting across upper-right corner; fails Ironclad clarity bar.",
    },
    "CHT-MENA-5626": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_OFF_CENTER_CLUSTER",
        "note": "Inspected full 6-panel plate: crosshair lands directly on a straight double-lane modern graded road/track crossing a bright silt flat. Note for future targeting: a crisp multi-cellular basalt enclosure complex sits ~85m WNW off-center.",
    },
    "CHT-MENA-5627": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "TEXTBOOK_DESERT_KITE",
        "morphology": "desert_kite",
        "length_m": 68.0,
        "width_m": 42.0,
        "note": "Inspected full 6-panel plate: museum-grade textbook dead-center Desert Kite head complex (~68m E-W x 42m N-S enclosure head core with twin crisp circular corner hunting cells/hides, relief 14.8 cm, SNR 7.01σ, sym 0.88) and long converging V-shaped dry-stone guide walls extending far to the SSW, SE, and E (>250m total span across frame). Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern roads cutting the structure. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5628": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_COMPOUND_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 82.0,
        "width_m": 54.0,
        "note": "Inspected full 6-panel plate: museum-grade massive dead-center multi-cellular interlocking stacked-basalt dry-stone compound complex (~82m N-S x 54m E-W main core, relief 22.1 cm, SNR 11.56σ, sym 0.84) with additional crisp satellite enclosure clusters to the NE and SW. Razor-sharp masonry impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5629": {
        "status": "KILLED",
        "category": "LOWRES_SILT_CLEARING_NO_WALLS",
        "note": "Inspected full 6-panel plate: blurry pale silt clearing surrounded by dark basalt with low wall definition in Panels 2 and 4; fails Ironclad clarity bar.",
    },
    "CHT-MENA-5630": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_MOUND",
        "note": "Blurry dark circular basalt mound/scrub patch with diagonal bright modern track on upper right; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5631": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural jagged dark basalt and pale silt contact edge; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5632": {
        "status": "KILLED",
        "category": "OFF_CENTER_ENCLOSURE_CLUSTER",
        "note": "Inspected full 6-panel plate: crosshair lands on noisy dark basalt rubble/mound scatter with indistinct partial rings. Note for future targeting: a crisp multi-cellular stacked-basalt enclosure cluster sits ~55m NW off-center bordering a pale silt edge. Killed under strict centered-detection policy.",
    },
    "CHT-MENA-5633": {
        "status": "KILLED",
        "category": "MODERN_STRUCTURE_OR_SHED",
        "note": "Bright white rectangular modern roof/container/shed visible on left side of frame; disqualified as modern.",
    },
    "CHT-MENA-5634": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Multiple straight modern vehicle tracks crossing pale silt and dark basalt margin; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5635": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Blurry dark oval basalt outcrop/mound surrounded by pale silt; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5636": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 64.0,
        "width_m": 52.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center multi-cellular interlocking stacked-basalt dry-stone enclosure complex (~64m E-W x 52m N-S contiguous core, relief 19.8 cm, SNR 10.32σ, sym 0.77) perched along the basalt terrace edge overlooking a broad pale flat to the E/NE. Razor-sharp interlocking stone cells cleanly corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Detector template preserved (18.0m).",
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
