"""Apply 100% visual Red-Team verdicts for MENA Wave 31B (CHT-MENA-3901..3936),
re-render surviving Tier-1 plates with emerald banner, write
data/processed/v53_mena_wave31b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v53_mena_wave31b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v53_mena_wave31b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3901": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with curved glare/track artifact; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-3902": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diffuse bright pale glare spot / eroded silt blowout on blurry basalt; zero coherent stacked masonry walls.",
    },
    "CHT-MENA-3903": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Low-resolution pixelated basalt rubble and silt mosaic; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-3904": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3905": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SAND",
        "note": "Natural pale sandy flat densely speckled with dark desert shrubs/bushes; zero masonry walls.",
    },
    "CHT-MENA-3906": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile along bright sandy streak; zero resolvable masonry.",
    },
    "CHT-MENA-3907": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN_AND_SCRUB",
        "note": "Natural elongated bright silt pan / wadi wash bordered by dark desert shrubs; zero masonry enclosure walls.",
    },
    "CHT-MENA-3908": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_CLUSTER",
        "morphology": "arid_stone_enclosure",
        "length_m": 28.0,
        "width_m": 24.0,
        "note": "Crisp dead-center multi-cellular dry-stone basalt enclosure cluster (~28m E-W x 24m N-S comprising 4-5 interlocking polygonal/rounded stacked-basalt cells with bright cleared silt interiors) perched on a dark basalt bench overlooking a dry slope SE; a larger companion honeycomb enclosure sits ~65m NNE on the same rim; zero modern tracks.",
    },
    "CHT-MENA-3909": {
        "status": "KILLED",
        "category": "NATURAL_RADIAL_GULLIES",
        "note": "Natural bright flat silt pan with dark basalt runoff gullies draining radially; zero coherent masonry walls.",
    },
    "CHT-MENA-3910": {
        "status": "KILLED",
        "category": "NATURAL_SILT_SPOTS_ON_BASALT",
        "note": "Diffuse bright silt pockets on dark basalt slope; zero crisp stacked dry-stone masonry enclosure walls.",
    },
    "CHT-MENA-3911": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3912": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MASSIVE_HONEYCOMB_BASALT_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 48.0,
        "width_m": 38.0,
        "note": "Textbook multi-cellular honeycomb dry-stone basalt enclosure complex (~48m N-S x 38m E-W main walled complex: 10+ razor-sharp interlocking polygonal/rounded stacked-basalt cells with bright cleared silt interiors) perched dead-center on a basalt bench above a dry sandy wash, with satellite stone enclosures visible ~50m SE and ~80m NE; zero modern tracks.",
    },
    "CHT-MENA-3913": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3914": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with bright diffuse glare spot; zero resolvable masonry.",
    },
    "CHT-MENA-3915": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile crossed by bright curved artifact/track; zero resolvable masonry.",
    },
    "CHT-MENA-3916": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3917": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SAND",
        "note": "Natural pale sandy slope dotted with dark desert bushes/shrubs; zero masonry walls.",
    },
    "CHT-MENA-3918": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with bright curved glare/road; zero resolvable masonry.",
    },
    "CHT-MENA-3919": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3920": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3921": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SAND",
        "note": "Natural banded pale sandy flat densely speckled with dark desert shrubs/bushes; zero masonry walls.",
    },
    "CHT-MENA-3922": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile crossed by bright diagonal track/artifact; zero resolvable masonry.",
    },
    "CHT-MENA-3923": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOSAIC",
        "note": "Natural rocky basalt rubble mosaic with diffuse bright silt pockets; zero crisp stacked masonry walls.",
    },
    "CHT-MENA-3924": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark basalt outcrop meeting pale sandy margin; zero coherent masonry enclosure walls.",
    },
    "CHT-MENA-3925": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_AND_TRACK",
        "note": "Natural dark basalt ridge with diffuse silt spots and a thin linear track at the top; zero coherent masonry.",
    },
    "CHT-MENA-3926": {
        "status": "KILLED",
        "category": "MODERN_TRACK_BISECTING_AND_OFF_CENTER",
        "note": "Dead-straight bright modern graded track/pipeline trench cuts NNE-SSW right through the crosshair and directly alongside/into the eastern margin of an otherwise authentic stone enclosure cluster (~15-30m W off-center). Killed under strict Red-Team modern-disturbance and centering rules.",
    },
    "CHT-MENA-3927": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3928": {
        "status": "KILLED",
        "category": "NATURAL_WADI_EDGE",
        "note": "Natural curving basalt wadi/terrace edge with diffuse pale silt; zero coherent stacked masonry walls.",
    },
    "CHT-MENA-3929": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile crossed by diagonal streak; zero resolvable masonry.",
    },
    "CHT-MENA-3930": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile; zero resolvable masonry.",
    },
    "CHT-MENA-3931": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile with diagonal glare band; zero resolvable masonry.",
    },
    "CHT-MENA-3932": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diffuse bright pale silt blowout amid blurry dark basalt; zero coherent stacked masonry walls.",
    },
    "CHT-MENA-3933": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_TRACK_FORK",
        "note": "Unmistakable straight modern highway/graded road across the southern frame with a bright Y-shaped modern dirt vehicle track branching north straight through the crosshair.",
    },
    "CHT-MENA-3934": {
        "status": "KILLED",
        "category": "LOWRES_PIXELATED_NOISE",
        "note": "Low-resolution pixelated RGB-artifact Esri tile along horizontal streak; zero resolvable masonry.",
    },
    "CHT-MENA-3935": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_SAND",
        "note": "Natural pale sandy flat densely speckled with dark desert shrubs/bushes; zero masonry walls.",
    },
    "CHT-MENA-3936": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIM",
        "note": "Natural curved basalt/silt rim; zero stacked dry-stone masonry enclosure walls.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 182, f"Expected 182 existing discoveries, got {len(existing_list)}"

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        assert cid in VERDICT_MAP, f"Missing verdict for {cid}"
        assert (MIN_LAT <= c["lat"] < MAX_LAT) and (c["lon"] >= MIN_LON), f"{cid} outside partition!"

        # Verify Platt calibration gate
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
