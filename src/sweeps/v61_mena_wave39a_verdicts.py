"""Apply 100% visual Red-Team verdicts for MENA Wave 39A (CHT-MENA-5401..5436),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v61_mena_wave39a_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v61_mena_wave39a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v61_mena_wave39a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5401": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Blurry basalt/silt mosaic crossed by faint straight horizontal/diagonal modern track; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5402": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 40.0,
        "width_m": 30.0,
        "note": "Inspected full 6-panel plate: crisp multi-cellular stacked-basalt dry-stone enclosure cluster (~40m N-S x 30m E-W core, relief 4.5 cm) perched above a major pale NE-SW wadi ridge, adjacent to a dark basalt rubble/mound scatter to the NE. Crosshair rests on the east wall of the interlocking cells. Corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Detector template preserved (28.0m).",
    },
    "CHT-MENA-5403": {
        "status": "KILLED",
        "category": "OFF_CENTER_SMALL_PIT_OR_RING",
        "note": "Inspected full 6-panel plate: dead-center feature is a small isolated bright-centered circular pit/ring (~12m) that lacks clear stacked-wall context. Note for future targeting: a crisp multi-cellular basalt enclosure cluster sits ~80m NW off-center inside the same frame. Killed under strict centered Ironclad clarity bar.",
    },
    "CHT-MENA-5404": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 42.0,
        "width_m": 28.0,
        "note": "Inspected full 6-panel plate: textbook dead-center multi-cellular stacked-basalt dry-stone enclosure complex (~42m N-S x 28m E-W contiguous core, relief 15.9 cm, SNR 12.77σ, sym 0.86) perched on a dark basalt spur bordering a pale silt flat on the west. Razor-sharp interlocking cells plus small northern satellite cell corroborated cleanly in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5405": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry mottled pale silt and dark basalt noise mosaic; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5406": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Straight diagonal pale sandy wadi channel flanked by dark scrub/basalt ridges; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5407": {
        "status": "KILLED",
        "category": "OFF_CENTER_ENCLOSURE_CLUSTER",
        "note": "Inspected full 6-panel plate: crosshair lands on bare mottled basalt terrain; a prominent crisp multi-cellular stacked-basalt enclosure complex (~85m x 65m) sits ~95m SSW well off-center near the bottom edge of Panel 1. Killed under strict centered-detection policy (note for future targeted revisit).",
    },
    "CHT-MENA-5408": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_COMPOUND_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 78.0,
        "width_m": 48.0,
        "note": "Inspected full 6-panel plate: museum-grade dead-center multi-cellular stacked-basalt dry-stone compound complex (~78m N-S x 48m E-W main interlocking core, extending to ~115m N-S with northern attached cells; relief 17.2 cm) perched cleanly along the east bank of a pale N-S wadi channel. Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Distinct site ~600m NE of CHT-MENA-5419. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5409": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural bright oval silt flat/playa margin against dark basalt; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5410": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Dark noisy basalt/shadow mosaic with scattered pale specks; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5411": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blurry bright white silt glare blob inside dark basalt noise; zero resolvable masonry walls.",
    },
    "CHT-MENA-5412": {
        "status": "KILLED",
        "category": "NATURAL_WADI_AND_SCRUB",
        "note": "Natural pale sandy wadi/track flat lined with dark desert scrub bushes; zero stacked dry-stone masonry.",
    },
    "CHT-MENA-5413": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_NOISE",
        "note": "Curved bright modern track/wadi edge crossing dark basalt noise with scattered bright specks; zero coherent masonry.",
    },
    "CHT-MENA-5414": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 62.0,
        "width_m": 46.0,
        "note": "Inspected full 6-panel plate: textbook dead-center multi-cellular stacked-basalt dry-stone enclosure complex (~62m E-W x 46m N-S contiguous interlocking cells, relief 16.0 cm, sym 0.81) perched on a basalt terrace directly south of a broad curving pale wadi. Cleanly corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5415": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Overexposed bright glare/silt patch in dark blurry basalt noise; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5416": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Irregular bright silt pockets inside dark low-resolution basalt noise; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5417": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_VEG_RING",
        "note": "Inspected full 6-panel plate: circular vegetated depression/mudpan (~18m) with a crisp straight modern graded road/track cutting across the southern frame (~60m S). Killed under strict Ironclad modern-proximity/clarity bar.",
    },
    "CHT-MENA-5418": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Coarse mottled scatter of dark basalt boulders/scrub and pale silt; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5419": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "TWIN_MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 52.0,
        "width_m": 44.0,
        "note": "Inspected full 6-panel plate: dead-center multi-cellular stacked-basalt dry-stone enclosure cluster (~52m x 44m centered southern interlocking core, relief 17.6 cm, SNR 9.30σ) paired with a second crisp ~42m x 38m multi-cellular cluster ~55m NNW (total twin-site span ~110m N-S), overlooking a major curving pale wadi channel to the E and S. Impeccably corroborated in true-color Esri imagery (Panel 4) with zero modern tracks/roads anywhere in frame. Distinct site ~600m SW of CHT-MENA-5408. Detector template preserved (desert_kite -> arid_stone_enclosure, 18.0m).",
    },
    "CHT-MENA-5420": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Scattered dark basalt boulder/scrub patches against pale silt with faint diagonal track; zero coherent masonry walls.",
    },
    "CHT-MENA-5421": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry pale silt and dark basalt drainage streaks; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5422": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Curving natural silt/basalt ridge edge with glare; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5423": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry pale silt blotches in noisy dark basalt terrain; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5424": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_SCATTER",
        "note": "Evenly speckled dark desert scrub dots on bare flat sand/silt; zero stacked dry-stone masonry.",
    },
    "CHT-MENA-5425": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry mottled basalt and pale silt noise; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5426": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCRUB_SCATTER",
        "note": "Pixelated dark basalt outcrop/scrub noise with bright silt pockets; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5427": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural jagged dark basalt and pale silt contact edge; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5428": {
        "status": "KILLED",
        "category": "NATURAL_QAA_PLAYA_DEPRESSION",
        "note": "Inspected full 6-panel plate: flat bright oval silt mudpan / qa'a closed drainage playa (~88m) with flat reflectance plateau in Panel 6 and zero stacked dry-stone masonry walls.",
    },
    "CHT-MENA-5429": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Blurry mottled dark basalt ridge meeting pale silt corner; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5430": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Bright irregular silt patches ringed by very dark blurry basalt noise; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-5431": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Isolated bright white silt/glare patch inside dark blurry basalt mosaic; zero resolvable masonry walls.",
    },
    "CHT-MENA-5432": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Heavily pixelated chromatic mosaic around a blurry dark shadow blob; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5433": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural pale silt flat bordering dark basalt slope; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5434": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Dark noisy basalt/boulder speckle against faint silt margin; zero coherent stacked dry-stone walls.",
    },
    "CHT-MENA-5435": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STREAKS",
        "note": "Natural dark basalt streaks across pale silt ridge; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-5436": {
        "status": "KILLED",
        "category": "LOWRES_SILT_GLARE",
        "note": "Blurry bright white silt/glare blob inside noisy basalt terrain; zero resolvable stacked dry-stone masonry.",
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
