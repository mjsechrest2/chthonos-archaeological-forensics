"""Apply 100% visual Red-Team verdicts for MENA Wave 25A (CHT-MENA-2601..2632),
write data/processed/v47_mena_wave25a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v47_mena_wave25a_sweep import (
    DATA_DIR,
    IRONCLAD_MIN_BF,
    IRONCLAD_MIN_PROB,
    IRONCLAD_MIN_SNR,
    IRONCLAD_MIN_SYM,
    OUT_CANDS_CSV,
    OUT_CANDS_JSON,
    OUT_STATS_JSON,
    PLATES_DIR,
    PLATT_A,
    PLATT_B,
    WAVE_TAG,
    _in_partition,
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v47_mena_wave25a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2601": {
        "status": "KILLED",
        "category": "MODERN_PAD_AND_VEHICLE_TRACKS",
        "note": "Modern rectangular graded pad/compound near the top edge with straight vehicle tracks slicing diagonally across pale natural silt patches (Far East Basalt).",
    },
    "CHT-MENA-2602": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Single bright pale circular silt/caliche blowout on Far East Basalt plain; zero dry-stone enclosure walls, modern tracks visible NE.",
    },
    "CHT-MENA-2603": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Double-Ring & Crescentic Pendant Cairn",
        "length_m": 45.0,
        "width_m": 36.0,
        "note": "Razor-sharp prehistoric basalt dry-stone double-ring / crescentic pendant cairn and enclosure on Wadi Rajil North (~45x36m overall cluster; inner thick-walled ring ~26x24m surrounding a ~10m dark cairn/pit core with an adjoining crescentic outer cell/annex to the SW). Zero modern roads or graded vehicle tracks in Panel 1 or Panel 4; relief=28.0cm.",
    },
    "CHT-MENA-2604": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT_OUTCROP",
        "note": "Strict red-team kill: irregular pale silt patches and faint curved basalt ridges near a pale qa basin (North Wadi Qattafi); lacks crisp unmistakable multi-cell stacked stone enclosure walls in Panel 4.",
    },
    "CHT-MENA-2605": {
        "status": "KILLED",
        "category": "MODERN_GRADED_ROAD",
        "note": "Razor-straight modern multi-lane graded dirt road cutting NNW-SSE directly through the center of irregular pale silt/caliche patches (Far East Basalt).",
    },
    "CHT-MENA-2606": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Multi-Cell Honeycomb Basalt Enclosure Complex",
        "length_m": 75.0,
        "width_m": 35.0,
        "note": "Textbook prehistoric basalt dry-stone multi-cell honeycomb enclosure complex perched along the dark basalt edge overlooking a smooth pale silt/qa basin on Wadi Rajil North (~75x35m N-S cluster of ~8-10 razor-sharp interlocking dark-walled circular/polygonal stone cells; main central bright-floored chamber ~22x18m with adjoining rings north and south). Zero modern roads or vehicle tracks anywhere in Panel 1 or Panel 4; relief=10.8cm.",
    },
    "CHT-MENA-2607": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Bright pale silt blowout sliced directly by a razor-straight diagonal SW-NE modern vehicle track (Wisad Pools East).",
    },
    "CHT-MENA-2608": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_SILT",
        "note": "Strict red-team kill: natural dark basalt outcrop margin around irregular pale silt patches (North Wadi Qattafi); lacks crisp closed dry-stone enclosure geometry in Panel 4.",
    },
    "CHT-MENA-2609": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_AND_TRACKS",
        "note": "Scattered dark desert scrub bushes along a narrow sandy drainage ridge with modern vehicle tracks on the NW and E edges (Wisad Pools East).",
    },
    "CHT-MENA-2610": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACKS",
        "note": "Diffuse pale silt patches and criss-crossing modern vehicle tracks / narrow wadi channels (Wadi Rajil North); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2611": {
        "status": "KILLED",
        "category": "NATURAL_LINEAR_EROSION",
        "note": "Natural wind-eroded linear caliche/silt striations and pale mudflat margin (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2612": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Bright pale silt blowout beside a straight N-S modern vehicle track along the east flank (Far East Basalt).",
    },
    "CHT-MENA-2613": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACKS",
        "note": "Irregular bright pale silt/caliche patch crossed by straight NW-SE modern vehicle tracks on the SW edge (Wadi Rajil North); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2614": {
        "status": "KILLED",
        "category": "NATURAL_SCRUB_AND_MODERN_ROAD",
        "note": "Irregular dark bush/basalt clump beside a straight N-S modern graded road ~70m west of center (Wadi Rajil North).",
    },
    "CHT-MENA-2615": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACKS",
        "note": "Diffuse natural silt/caliche streaks crossed by razor-straight N-S and SW-NE modern vehicle tracks (Wisad Pools East).",
    },
    "CHT-MENA-2616": {
        "status": "KILLED",
        "category": "NATURAL_LINEAR_EROSION",
        "note": "Natural linear wind-rippled silt/caliche erosion ridges (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2617": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE_AND_TRACK",
        "note": "Natural dark basalt headland/spur jutting into a smooth bright pale qa shoreline with a straight graded track along the top edge (North Wadi Qattafi).",
    },
    "CHT-MENA-2618": {
        "status": "KILLED",
        "category": "NATURAL_WADI_AND_MODERN_TRACKS",
        "note": "Natural wadi drainage channel braided with straight modern dirt vehicle tracks curving NW-SE around a dark basalt slope (Wadi Rajil East).",
    },
    "CHT-MENA-2619": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT_OUTCROP",
        "note": "Diffuse pale silt/caliche patch and natural irregular dark basalt depression (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2620": {
        "status": "KILLED",
        "category": "NATURAL_LINEAR_EROSION",
        "note": "Natural SW-NE wind-eroded sand/silt streaks across dark basalt plain (Far East Basalt).",
    },
    "CHT-MENA-2621": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACK",
        "note": "Natural mottled silt/basalt terrain crossed by a straight N-S modern double-track vehicle road (Wadi Rajil East).",
    },
    "CHT-MENA-2622": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Single bright pale circular silt/caliche blowout dead-center with zero dry-stone enclosure walls (Far East Basalt).",
    },
    "CHT-MENA-2623": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural curving dark basalt/qa shoreline and drainage channel (Wisad Pools East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2624": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE_AND_TRACK",
        "note": "Natural dark basalt/qa shoreline crossed directly by a razor-straight SW-NE modern vehicle track (Wisad Pools East).",
    },
    "CHT-MENA-2625": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Bright pale triangular natural silt/qa pocket and irregular dark basalt cobbles (North Wadi Qattafi); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2626": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Twin-Lobed & Chain-of-Cells Enclosure Complex",
        "length_m": 130.0,
        "width_m": 35.0,
        "note": "Razor-sharp prehistoric basalt dry-stone figure-eight / twin-lobed enclosure (~32x22m central core) anchored inside a linear string of ~8-10 interlocking bright-floored circular/polygonal stone cells stretching SW-NE (~130x35m full chain visible in Panel 1 and Panel 4) with a curving stone wing wall on North Wadi Qattafi. Zero modern roads or vehicle tracks anywhere in Panel 1 or Panel 4; relief=16.6cm.",
    },
    "CHT-MENA-2627": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Polygonal Basalt Desert Kite Head with Corner Cells",
        "length_m": 115.0,
        "width_m": 95.0,
        "note": "Museum-grade prehistoric basalt dry-stone polygonal desert kite head (~115x95m walled hunting enclosure) on North Wadi Qattafi featuring thick black basalt perimeter walls, circular perimeter corner cells/blinds, crisp internal radiating stone partitions, and converging guiding wings extending SW/SE. Zero modern roads or vehicle tracks anywhere in Panel 1 or Panel 4; relief=18.8cm.",
    },
    "CHT-MENA-2628": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Diffuse pale silt/caliche blowout on Wisad Pools East with a straight modern NNE-SSW vehicle track along the east edge.",
    },
    "CHT-MENA-2629": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Diffuse dark basalt outcrop and pale silt patch (Far East Basalt); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2630": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_AND_TRACK_PROXIMITY",
        "note": "Strict red-team kill: although curved stone walls border a pale qa margin, Panel 1 upper-left (~100m NW) shows a prominent modern rectangular building/compound with bright roof and a modern vehicle track curving directly along the SW/S/E flank right up against the walls (Wadi Rajil East).",
    },
    "CHT-MENA-2631": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SLOPE_AND_ROAD",
        "note": "Diffuse natural mottled basalt/silt slope at center with a straight modern road along the far north edge (North Wadi Qattafi); zero coherent enclosure walls at crosshair center.",
    },
    "CHT-MENA-2632": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Multi-Cell Enclosure Cluster",
        "length_m": 55.0,
        "width_m": 30.0,
        "note": "Crisp prehistoric basalt dry-stone multi-cell enclosure cluster (~55x30m main row of ~4-5 thick-walled bright-floored circular/oval stone cells) flanking the south bank of a smooth pale natural wadi channel on Wadi Rajil North, with a distinct ~32m circular ring/enclosure directly south and additional stone cells NE across the wadi. Zero modern roads or vehicle tracks anywhere in Panel 1 or Panel 4; relief=13.7cm.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 25A partition!"
        sc = c.get("scores", {}) or {}
        raw_bf = float(sc.get("raw_log_bf", c.get("raw_log_bf", 0.0)))
        platt_p = 1.0 / (1.0 + math.exp(-(PLATT_A * raw_bf + PLATT_B)))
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
        "corridor": "Harrat al-Sham North & East (North Wadi Qattafi, Wadi Rajil North, Wadi Rajil East, Wisad Pools East, Far East Basalt)",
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
