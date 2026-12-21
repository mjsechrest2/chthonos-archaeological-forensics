"""Apply 100% visual Red-Team verdicts for MENA Wave 34B (CHT-MENA-4501..4536),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v56_mena_wave34b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v56_mena_wave34b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v56_mena_wave34b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4501": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BASALT_EDGE",
        "note": "Diagonal natural contact between pale silt flat and low-contrast basalt rubble; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4502": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Large rounded dark basalt flow tongue/mound bordered by pale silt; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-4503": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 33.0,
        "width_m": 24.0,
        "note": "Dead-center textbook multi-cellular stacked-basalt dry-stone enclosure (~33m E-W x 24m N-S, matching auto optical morphometry 33.7x25.1m) with razor-sharp black walls enclosing bright cleared silt interiors and short flanking arms; surrounded by a companion cluster of ~8-10 smaller stone rings 30-60m north in Panels 1 and 4. Corroborated in true-color Esri imagery (Panel 4) with zero modern tracks. Detector template preserved at 18m (desert_kite -> arid_stone_enclosure).",
    },
    "CHT-MENA-4504": {
        "status": "KILLED",
        "category": "MODERN_POWERLINE_AND_GLARE",
        "note": "Two blown-out bright white glare/silt spots crossed by straight linear modern tracks/powerlines; zero archaeological masonry.",
    },
    "CHT-MENA-4505": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Blurry low-resolution dark/white basalt ridge noise; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4506": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Mottled natural dark basalt rubble with irregular pale silt gaps; zero coherent stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-4507": {
        "status": "KILLED",
        "category": "NATURAL_SILT_GLARE",
        "note": "Blurry bright white silt blowout/glare patch on grey basalt terrain; zero resolvable masonry.",
    },
    "CHT-MENA-4508": {
        "status": "KILLED",
        "category": "NATURAL_ERODED_SLOPE",
        "note": "Natural eroded ridge gullies and scree slope; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4509": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_ROAD",
        "note": "Sweeping bright modern vehicle tracks/graded road cutting diagonally across frame; zero archaeological masonry.",
    },
    "CHT-MENA-4510": {
        "status": "KILLED",
        "category": "NATURAL_SILT_SLOPE",
        "note": "Blurry eroded pale silt slope with scattered stones/scrub; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4511": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_LOBE",
        "note": "Natural curved dark basalt lobe/ridge flanking smooth silt; zero coherent archaeological enclosure masonry.",
    },
    "CHT-MENA-4512": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Smooth pale silt blowout with sparse scattered boulders; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4513": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_EDGE",
        "note": "Straight intersecting modern vehicle tracks along a basalt/silt margin; tiny distant ring far north outside crosshair.",
    },
    "CHT-MENA-4514": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_AND_TRACK",
        "note": "Blurry speckled yellow-brown terrain with a diagonal modern track lower-right; zero resolvable masonry.",
    },
    "CHT-MENA-4515": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_WASH",
        "note": "Natural sandy/silt wash speckled with dark desert shrubs/basalt boulders; zero coherent masonry.",
    },
    "CHT-MENA-4516": {
        "status": "KILLED",
        "category": "NATURAL_SILT_GLARE",
        "note": "Bright white silt glare patch surrounded by scattered basalt stones/scrub; zero coherent stacked masonry.",
    },
    "CHT-MENA-4517": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CLOVERLEAF_HONEYCOMB_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 32.0,
        "width_m": 22.0,
        "note": "Dead-center textbook 3-cell cloverleaf/honeycomb stacked-basalt dry-stone enclosure (~32m E-W x 22m N-S) perched cleanly along the basalt ridge overlooking a bright pale silt flat to the north; razor-sharp dark dry-stone walls enclosing cleared silt interiors, corroborated in true-color Esri imagery (Panel 4) with zero modern tracks. Detector template preserved at 18m.",
    },
    "CHT-MENA-4518": {
        "status": "KILLED",
        "category": "LOWRES_WADI_WASH",
        "note": "Blurry pale sandy/wadi wash with scattered dark boulders/scrub; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4519": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "CIRCULAR_STONE_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 19.0,
        "width_m": 18.0,
        "note": "Dead-center textbook circular/sub-circular stacked-basalt dry-stone enclosure ring (~19m E-W x 18m N-S) with a crisp dark ring wall and bright cleared silt interior, corroborated in true-color Esri imagery (Panel 4) alongside two faint companion stone rings ~90m SE; zero modern tracks anywhere in the patch. Detector template preserved at 18m.",
    },
    "CHT-MENA-4520": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Diagonal natural bright sandy wadi channel lined with scattered stones/scrub; zero coherent masonry.",
    },
    "CHT-MENA-4521": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Very blurry low-resolution dark/light RGB mosaic; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4522": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_TRACK",
        "note": "Natural dark basalt margin abutting a diagonal modern track bottom-right; zero coherent masonry.",
    },
    "CHT-MENA-4523": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Horizontal bright pale silt blowout/wadi floor with scattered boulders; zero coherent masonry.",
    },
    "CHT-MENA-4524": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE",
        "note": "Blurry dark basalt rubble mosaic with green/cyan chromatic noise; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4525": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_GULLY",
        "note": "Blurry diagonal dark basalt shadow/drainage gully; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4526": {
        "status": "KILLED",
        "category": "NATURAL_ESCARPMENT_RIDGE",
        "note": "Natural curved dark ridge/escarpment bordering pale silt; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4527": {
        "status": "KILLED",
        "category": "NATURAL_SILT_MOUND",
        "note": "Natural pale silt mound/outcrop speckled with tiny dark boulders; zero coherent masonry walls.",
    },
    "CHT-MENA-4528": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Inspected full 6-panel plate: irregular bright pale silt gaps inside chaotic dark basalt rubble; zero coherent stacked dry-stone masonry walls.",
    },
    "CHT-MENA-4529": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Vertical bright pale silt channel speckled with dark boulders/scrub; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4530": {
        "status": "KILLED",
        "category": "NATURAL_SILT_GLARE",
        "note": "Blown-out bright white glare/silt spots on blurry grey slope; zero resolvable masonry.",
    },
    "CHT-MENA-4531": {
        "status": "KILLED",
        "category": "OFF_CENTER_WITH_NEARBY_TRACK",
        "note": "Inspected full 6-panel plate: small ovoid stone enclosure (~16x10m) sits ~22-24m off-center west of crosshair on a basalt mound flanked ~45m NW by a prominent graded modern track/road; killed under strict centering and modern-disturbance Red-Team audit.",
    },
    "CHT-MENA-4532": {
        "status": "KILLED",
        "category": "NATURAL_SILT_GLARE",
        "note": "Bright blown-out white glare spot on blurry low-resolution mosaic; zero resolvable masonry.",
    },
    "CHT-MENA-4533": {
        "status": "KILLED",
        "category": "NATURAL_SILT_FLAT",
        "note": "Pale sandy flat with sparse basalt rubble and natural curved rim far NW; zero coherent masonry at crosshair.",
    },
    "CHT-MENA-4534": {
        "status": "KILLED",
        "category": "NATURAL_SILT_EDGE",
        "note": "Scalloped bright white silt edge abutting reddish-brown basalt ridge; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-4535": {
        "status": "KILLED",
        "category": "LOWRES_GLARE_NOISE",
        "note": "Blurry red/white/blue terrain glare and chromatic noise; zero resolvable stacked dry-stone masonry.",
    },
    "CHT-MENA-4536": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_AND_TRACKS",
        "note": "Rectangular modern bright structure/compound crossed by straight vehicle tracks/roads; modern anthropogenic feature.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 201, f"Expected 201 existing discoveries, got {len(existing_list)}"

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
