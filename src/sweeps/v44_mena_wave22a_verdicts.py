"""Apply 100% visual Red-Team verdicts for MENA Wave 22A (CHT-MENA-2001..2032),
write data/processed/v44_mena_wave22a_verdicts.json, update candidates JSON/CSV,
and re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner.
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

from src.sweeps.v44_mena_wave22a_sweep import (
    DATA_DIR,
    IRONCLAD_MIN_BF,
    IRONCLAD_MIN_PROB,
    IRONCLAD_MIN_SNR,
    IRONCLAD_MIN_SYM,
    OUT_CANDS_CSV,
    OUT_CANDS_JSON,
    OUT_STATS_JSON,
    PLATES_DIR,
    WAVE_TAG,
    _in_partition,
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v44_mena_wave22a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2001": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_QA_SHORELINE",
        "note": "Natural scattered desert scrub bushes along the shoreline transition between dark basalt and bright pale silt/qa basin (Wisad Pools East); zero dry-stone architecture.",
    },
    "CHT-MENA-2002": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_NEAR_MODERN_TRACK",
        "note": "Strict red-team kill: real small circular basalt ring (~16m) dead-center, but a curved modern dirt vehicle track sweeps ~55m south and a faint linear disturbance runs south from the ring.",
    },
    "CHT-MENA-2003": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Honeycomb Basalt Enclosure Complex",
        "length_m": 100.0,
        "width_m": 65.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex on North Wadi Qattafi basalt plain (~100x65m overall NW-SE span: dense dead-center cluster of ~20 razor-sharp interlocking bright-floored polygonal/circular chambers with thick black basalt walls, plus a crisp twin-cell satellite enclosure immediately SE). Zero modern roads or vehicle tracks crossing any structure in Panel 4 natural-color view; relief=18.7cm.",
    },
    "CHT-MENA-2004": {
        "status": "KILLED",
        "category": "MODERN_TRACK_HUB_AND_SILT_PAD",
        "note": "Bright square-ish pale silt/playa patch / disturbed pad with modern vehicle tracks radiating in all directions (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2005": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB",
        "note": "Natural scattered desert scrub bushes on pale silt/sand plain (Wisad Pools East); zero dry-stone architecture.",
    },
    "CHT-MENA-2006": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_TRACK",
        "note": "Natural braided wadi gully with desert scrub and diagonal linear track slicing SW-NE through the crosshair (Wisad Pools East); zero dry-stone walls.",
    },
    "CHT-MENA-2007": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Smooth natural bright pale silt/qa shoreline lapping against a dark basalt rise (Wadi Rajil East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2008": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Twin Circular Basalt Ring Enclosure",
        "length_m": 36.0,
        "width_m": 22.0,
        "note": "Textbook prehistoric basalt dry-stone twin-ring circular enclosure on the edge of a pale silt/qa basin (Wisad Pools East). Dead-center razor-sharp figure-8 pair of interlocking dark-walled circular stone rings (~36x22m N-S combined footprint, each cell ~16-18m diameter) overlooking a smooth qa shoreline ~45m E. Zero modern roads or vehicle tracks anywhere in Panel 1 or 4; relief=10.8cm.",
    },
    "CHT-MENA-2009": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Smooth natural bright pale silt/qa shoreline lapping against a dark basalt rise (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2010": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural fractured dark basalt cobble/outcrop terrain with diffuse linear wadi streaks (Wadi Rajil North); zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-2011": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural bright pale silt/qa pan edge lapping against dark basalt plain (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2012": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT",
        "note": "Natural pale silt blowout / shallow qa depression edge (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2013": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural pale braided wadi/drainage channel winding N-S through dark basalt plain (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2014": {
        "status": "KILLED",
        "category": "NATURAL_QA_EDGE_AND_SILT_BLOWOUT",
        "note": "Natural dark basalt/scrub margin along a straight diagonal wadi/pale silt edge with a bright silt blowout NW of center (Wisad Pools East); zero dry-stone architecture.",
    },
    "CHT-MENA-2015": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_ROAD",
        "note": "Bright pale circular/ovoid silt blowouts or shallow caliche pans on Burqu Basalt East, with a razor-straight modern double-track road slicing NW-SE in the NE corner; zero dark basalt dry-stone walls.",
    },
    "CHT-MENA-2016": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB",
        "note": "Natural scattered desert scrub bushes along a pale silt margin (Wisad Pools East); zero dry-stone architecture.",
    },
    "CHT-MENA-2017": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_TRACKS",
        "note": "Textbook modern graded vehicle road/track bundle slicing SSW-NNE directly across the crosshair on Burqu Basalt East; zero dry-stone architecture.",
    },
    "CHT-MENA-2018": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_TRACKS",
        "note": "Bright pale silt/playa patch crossed by faint vehicle tracks / radiating trails on Wadi Rajil East; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2019": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_ROAD",
        "note": "Bright pale silt blowout immediately adjacent to a curved modern graded road/track on Wisad Pools East; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2020": {
        "status": "KILLED",
        "category": "MODERN_TRACK_INTERSECTION_DISTURBANCE",
        "note": "Modern disturbed pale mound/track-bisected feature sitting directly on a straight E-W and NNW-SSE modern road/track intersection on Burqu Basalt East.",
    },
    "CHT-MENA-2021": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE_AND_ROAD",
        "note": "Natural bright pale silt/qa shoreline lapping against dark basalt plain, with a straight modern road/track running diagonally across the corner (Burqu Basalt East).",
    },
    "CHT-MENA-2022": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_KNOLL",
        "note": "Natural dark basalt knoll/rise with a small isolated bright silt/rock patch ~25m SSW of the crosshair (Wisad Pools East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2023": {
        "status": "KILLED",
        "category": "MODERN_TRACK_LINKED_SILT_PAD",
        "note": "Pale silt blowout / modern track-linked pit or cleared pad on Burqu Basalt East, with sharp linear vehicle tracks running to the NE and SE; zero prehistoric basalt dry-stone walls.",
    },
    "CHT-MENA-2024": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_QA_EDGE",
        "note": "Bright circular pale silt/playa blowout adjacent to a curved dark basalt rim / qa edge on Wadi Rajil East; zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-2025": {
        "status": "KILLED",
        "category": "MODERN_TRACK_LINKED_PITS",
        "note": "Bright pale pits/mounds linked by razor-straight modern vehicle tracks on Burqu Basalt East; zero prehistoric dry-stone enclosure walls.",
    },
    "CHT-MENA-2026": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Spoked-Wheel Honeycomb Basalt Enclosure",
        "length_m": 46.0,
        "width_m": 45.0,
        "note": "Extraordinary museum-grade prehistoric basalt dry-stone spoked-wheel / honeycomb enclosure on Wadi Rajil East (~46x45m dead-center razor-sharp circular outer basalt wall enclosing 7-8 interlocking radial polygonal bright-floored chambers, sym=0.94, relief=22.0cm). Borders a natural pale silt wadi band ~30m north; zero modern roads or vehicle tracks crossing the wheel in Panel 4 natural-color view.",
    },
    "CHT-MENA-2027": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_DIFFUSE_OUTCROP",
        "note": "Strict red-team kill: diffuse bright pale silt/playa patch running WSW-ENE into a dark basalt outcrop with no crisp interlocking dry-stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-2028": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Multi-Cell Basalt Ring Enclosure Chain",
        "length_m": 68.0,
        "width_m": 32.0,
        "note": "Crisp prehistoric basalt dry-stone circular ring and multi-cell enclosure chain on Wadi Rajil North basalt plain (~68x32m overall N-S footprint: dead-center stacked pair of sharp bright-floored ovoid basalt-walled rings continuing directly north into a cluster of 5-6 intact circular/polygonal stone cells). Zero modern roads or vehicle tracks crossing any structure in Panel 4 natural-color view; relief=32.7cm.",
    },
    "CHT-MENA-2029": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_MODERN_TRACK",
        "note": "Strict red-team kill: real prehistoric multi-cell circular basalt ring cluster dead-center (~38x26m, relief=29.0cm), but a razor-straight pale modern vehicle track slices SW-NE directly past its NW halo (~12-15m from the outer stone wall).",
    },
    "CHT-MENA-2030": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB",
        "note": "Natural scattered desert scrub/cobbles on pale reddish-tan silt plain (Wisad Pools East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2031": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_QA",
        "note": "Natural dark basalt outcrop/ridge next to a smooth bright pale silt/qa patch NW of center (North Wadi Qattafi); zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-2032": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_TRACKS",
        "note": "Natural bright pale silt/playa pan with radiating pale wadi/track lines across Wisad Pools East; zero dry-stone walls at the crosshair (unrelated ruined cluster sits far off-center ~70m NE).",
    },
}


def main() -> None:
    cands: List[Dict[str, Any]] = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats: Dict[str, Any] = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))
    final_surv_path = DATA_DIR / "chthonos_final_survivors.json"
    existing_surv = json.loads(final_surv_path.read_text(encoding="utf-8"))
    if isinstance(existing_surv, dict):
        existing_list = (
            existing_surv.get("candidates", [])
            or existing_surv.get("survivors", [])
            or existing_surv.get("discoveries", [])
        )
    else:
        existing_list = existing_surv
    print(f"Loaded {len(existing_list)} existing discoveries from {final_surv_path.name}")

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        v = VERDICT_MAP[cid]
        is_surv = v["status"] == "IRONCLAD_SURVIVOR"

        # Verify locked spatial partition & Platt calibration gate
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 22A partition!"
        sc = c.get("scores", {}) or {}
        raw_bf = float(sc.get("raw_log_bf", c.get("raw_log_bf", 0.0)))
        platt_p = 1.0 / (1.0 + math.exp(-(0.15391 * raw_bf - 0.682045)))
        assert raw_bf >= IRONCLAD_MIN_BF, f"{cid} BF {raw_bf} < {IRONCLAD_MIN_BF}"
        assert platt_p >= IRONCLAD_MIN_PROB, f"{cid} Platt P {platt_p:.4f} < {IRONCLAD_MIN_PROB}"

        # Preserve original detector template dimension
        tmpl = float(c.get("detector_template_m", c.get("diameter_or_length_m", 18.0)))
        c["detector_template_m"] = tmpl
        c["redteam_status"] = v["status"]
        c["redteam_reason"] = v["note"]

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
            # Re-render surviving Tier-1 plate with emerald verdict banner
            npz_path = PROJECT_ROOT / c["tile_npz_path"]
            plate_path = PLATES_DIR / f"{cid}.jpg"
            render_candidate_plate(c, npz_path, plate_path)
            print(
                f"  [RE-RENDERED EMERALD] {cid} -> {plate_path.name} "
                f"({v['length_m']}x{v['width_m']}m, min_disc_dist={min_d:.0f}m, BF={raw_bf:.3f}, P={platt_p:.4f})"
            )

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
            "scores": sc,
            "raw_log_bf": c.get("raw_log_bf", 0.0),
            "posterior_prob": c.get("posterior_prob", 0.0),
            "snr_sigma": c.get("snr_sigma", 0.0),
            "radial_or_ortho_score": c.get("radial_or_ortho_score", 0.0),
            "relief_amplitude_cm": c.get("relief_amplitude_cm", 0.0),
            "tile_npz_path": c.get("tile_npz_path", ""),
            "plate_path": c.get("plate_path", ""),
        }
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
        "corridor": "Harrat al-Sham North & East (Wadi Rajil North, Wadi Rajil East, North Wadi Qattafi, Wisad Pools East, Burqu Basalt East)",
        "spatial_partition": "lat >= 32.15 OR lon >= 37.55",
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
    print(f"\n[DONE] Audited={len(verdicts)}, Killed={payload['killed_count']}, Survivors={len(survivors)} ({payload['survival_rate_pct']}%)")
    print(f"       Saved {OUT_VERDICTS_JSON}")


if __name__ == "__main__":
    main()
