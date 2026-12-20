"""Apply 100% visual Red-Team verdicts for MENA Wave 24A (CHT-MENA-2401..2432),
write data/processed/v46_mena_wave24a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v46_mena_wave24a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v46_mena_wave24a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2401": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_AND_QA_EDGE",
        "note": "Natural irregular dark basalt/caliche ridge meeting a bright pale silt/qa basin (Burqu Basalt East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2402": {
        "status": "KILLED",
        "category": "NATURAL_WADI_SCRUB_AND_MODERN_TRACK",
        "note": "Natural wadi drainage channel dotted with dark desert scrub bushes and a straight modern dirt track along the NW edge (Wisad Pools East).",
    },
    "CHT-MENA-2403": {
        "status": "KILLED",
        "category": "NATURAL_ESCARPMENT_AND_MODERN_ROAD",
        "note": "Natural sinuous dark bedrock/basalt escarpment ridges wrapping a pale silt depression with a straight modern graded road running N-S along the west edge (Burqu Basalt East).",
    },
    "CHT-MENA-2404": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Diffuse natural silt/caliche patch along the edge of a smooth pale qa shoreline (Wadi Rajil East); zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-2405": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_ROAD",
        "note": "Bright pale silt blowouts beside a razor-straight NW-SE multi-lane modern dirt vehicle road (Wadi Rajil East).",
    },
    "CHT-MENA-2406": {
        "status": "KILLED",
        "category": "NATURAL_LINEAR_OUTCROP",
        "note": "Natural linear wind-eroded limestone/silt outcrop stripes (Burqu Basalt East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2407": {
        "status": "KILLED",
        "category": "MODERN_QUARRY_OR_BERM",
        "note": "Textbook modern excavated quarry/berm/embankment mound with terraced linear spoil piles (Burqu Basalt East).",
    },
    "CHT-MENA-2408": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Single bright pale circular silt/caliche blowout dead-center on a plain with a straight modern vehicle track along the north/south edges (Burqu Basalt East).",
    },
    "CHT-MENA-2409": {
        "status": "KILLED",
        "category": "NATURAL_MOUNDS_AND_MODERN_TRACKS",
        "note": "Solid dark amorphous basalt mounds/spoil piles on a bright qa edge with sharp modern graded vehicle tracks looping directly around the east side (North Wadi Qattafi).",
    },
    "CHT-MENA-2410": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PATCH",
        "note": "Diffuse natural pale silt/caliche patch in a mudflat/desert plain (Burqu Basalt East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2411": {
        "status": "KILLED",
        "category": "MODERN_EMBANKMENT_OR_PIPELINE",
        "note": "Textbook straight modern graded berm / pipeline / water-channel embankment cutting SW-NE directly through the center (Wadi Rajil North).",
    },
    "CHT-MENA-2412": {
        "status": "KILLED",
        "category": "NATURAL_SILT_EDGE_AND_MODERN_TRACK",
        "note": "Faint diffuse silt/caliche margin with a razor-straight modern double-track vehicle road running SSW-NNE ~35m west of center (Burqu Basalt East).",
    },
    "CHT-MENA-2413": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_MODERN_TRACK",
        "note": "Diffuse natural pale silt/caliche patches sliced directly by a straight modern NNE-SSW multi-lane vehicle track (Burqu Basalt East).",
    },
    "CHT-MENA-2414": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Diffuse natural pale silt/sand blowout and dendritic drainage streaks (Burqu Basalt East); zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-2415": {
        "status": "KILLED",
        "category": "MODERN_RECTANGULAR_COMPOUND_AND_ROAD",
        "note": "Textbook modern rectangular walled concrete/masonry compound/cistern (~28x18m) sitting immediately beside a dense modern N-S vehicle road corridor (Burqu Basalt East).",
    },
    "CHT-MENA-2416": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB",
        "note": "Scattered dark desert scrub bushes/clumps on a pale silt/qa margin (Wisad Pools East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2417": {
        "status": "KILLED",
        "category": "MODERN_MILITARY_RING_AND_TRACKS",
        "note": "Textbook modern military/SAM/artillery radial firing ring (perfectly circular ring of uniform rectangular revetment/firing pads around a central command pad) crossed directly by razor-straight modern N-S vehicle tracks (Burqu Basalt East).",
    },
    "CHT-MENA-2418": {
        "status": "KILLED",
        "category": "DISTURBED_PITS_NEXT_TO_MODERN_TRACKS",
        "note": "Strict red-team kill: cluster of pits/enclosures immediately adjacent to straight modern vehicle tracks running N-S ~20-40m west of the cluster (Burqu Basalt East), ambiguous modern quarrying/disturbed pads.",
    },
    "CHT-MENA-2419": {
        "status": "KILLED",
        "category": "MODERN_TRACK_PROXIMITY",
        "note": "Isolated pale mound/enclosure sitting next to a prominent straight modern NNE-SSW multi-lane vehicle road ~45m west (Burqu Basalt East).",
    },
    "CHT-MENA-2420": {
        "status": "KILLED",
        "category": "AMBIGUOUS_FAINT_ARCS_LOW_CONTRAST",
        "note": "Strict red-team kill: faint pale crescentic/circular arcs near a bright qa shoreline on Burqu Basalt East; very low wall contrast in Panel 4 natural-color view without heavy black basalt dry-stone walls.",
    },
    "CHT-MENA-2421": {
        "status": "KILLED",
        "category": "NATURAL_RIDGE_AND_SCRUB",
        "note": "Natural reddish-brown ridge/scarp and scattered dark desert scrub bushes (Burqu Basalt East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2422": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Natural bright pale silt/caliche blowout streak (Burqu Basalt East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2423": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural dendritic/scalloped dark basalt margin meeting a smooth bright pale silt/qa basin (Wadi Rajil East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2424": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT_OUTCROP",
        "note": "Diffuse natural pale silt/caliche patches and dark basalt outcrops on Wadi Rajil North; zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2425": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Bright pale silt/caliche blowout dead-center crossed on the west flank by a curved modern vehicle track (Burqu Basalt East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2426": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Honeycomb Basalt Enclosure Complex",
        "length_m": 60.0,
        "width_m": 38.0,
        "note": "Razor-sharp prehistoric basalt dry-stone honeycomb / multi-cell circular enclosure cluster nestled on a dark basalt peninsula pinching a pale silt wadi channel on North Wadi Qattafi (~60x38m overall cluster of ~10-12 crisp interlocking bright-floored circular/polygonal stone cells with thick black basalt walls; central ring ~16x14m). Zero modern roads or vehicle tracks anywhere in Panel 1 or Panel 4; relief=23.3cm.",
    },
    "CHT-MENA-2427": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Multi-Cell Honeycomb Basalt Enclosure Complex",
        "length_m": 85.0,
        "width_m": 50.0,
        "note": "Museum-grade prehistoric basalt dry-stone multi-cell honeycomb enclosure complex on North Wadi Qattafi (~85x50m overall span of ~14-16 razor-sharp interlocking bright-floored circular/polygonal chambers with thick black basalt walls; main dense cluster ~65x45m immediately west of a smooth curving pale natural sandy wadi channel). Zero modern roads or vehicle tracks anywhere in Panel 1 or Panel 4; relief=15.2cm.",
    },
    "CHT-MENA-2428": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_EMBANKMENT",
        "note": "Straight modern graded road / embankment cutting NNE-SSW ~45m west of center, with diffuse terrain/wadi bank near center (North Wadi Qattafi).",
    },
    "CHT-MENA-2429": {
        "status": "KILLED",
        "category": "AMBIGUOUS_ISOLATED_RING_NEAR_ROAD",
        "note": "Strict red-team kill: isolated ~26x22m dark-walled oval ring dead-center without adjoining honeycomb cells (possible cairn vs shallow pit/crater), with a straight modern road running ~100m NW (Wadi Rajil North).",
    },
    "CHT-MENA-2430": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT_RIDGE",
        "note": "Diffuse natural pale silt/caliche patch and dark basalt cobble ridge (Wadi Rajil East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2431": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Ring Cairn & Lobed Enclosure Platform",
        "length_m": 70.0,
        "width_m": 55.0,
        "note": "Classic prehistoric basalt dry-stone ring cairn and lobed enclosure platform on North Wadi Qattafi (~70x55m overall dark basalt enclosure platform flanked by smooth bright pale silt/qa flats, centered on a razor-sharp circular stone ring cairn/chamber ~24x22m outer wall with ~12m bright stone-cleared core). Zero modern roads or vehicle tracks anywhere in Panel 1 or Panel 4; relief=24.5cm.",
    },
    "CHT-MENA-2432": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SCATTER",
        "note": "Diffuse irregular dark basalt cobble scatter / scrub on pale silt/qa plain (North Wadi Qattafi); zero coherent dry-stone enclosure walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 24A partition!"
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
