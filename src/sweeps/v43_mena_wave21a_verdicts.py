"""Apply 100% visual Red-Team verdicts for MENA Wave 21A (CHT-MENA-1801..1836),
write data/processed/v43_mena_wave21a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v43_mena_wave21a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v43_mena_wave21a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-1801": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_SILT_BLOWOUT",
        "note": "Bright pale silt/playa patch adjacent to a major modern graded road/track bundle running SW-NE across the NW corner; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1802": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Circular Basalt Ring Enclosure Chain",
        "length_m": 80.0,
        "width_m": 40.0,
        "note": "Museum-grade prehistoric basalt dry-stone circular/polygonal ring enclosure chain on Wadi Rajil North basalt plain (dead-center razor-sharp ~22x22m dark-walled circular ring with bright silt floor, part of a dense 80x40m N-S string of 7+ intact circular and twin-cell enclosures bordering pale silt to the east). Zero modern tracks crossing any structure in Panel 4 natural-color view; relief=51.9cm.",
    },
    "CHT-MENA-1803": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Honeycomb Basalt Enclosure Complex",
        "length_m": 85.0,
        "width_m": 65.0,
        "note": "Extraordinary museum-grade prehistoric basalt dry-stone honeycomb enclosure complex on Wadi Rajil North basalt plain (85x65m dead-center oval outer dry-stone wall enclosing 15-20 razor-sharp interlocking bright-floored polygonal/circular stone chambers, plus an intact ~45m spoked wheel enclosure ~60m SE). Zero modern tracks crossing any structure in Panel 4 natural-color view; relief=18.9cm.",
    },
    "CHT-MENA-1804": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT",
        "note": "Isolated bright circular pale silt/playa blowout on dark basalt plain (Wisad Pools East); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-1805": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural bright pale silt/qa shoreline lapping against a dark basalt rise (Wisad Pools East); zero crisp dry-stone walls.",
    },
    "CHT-MENA-1806": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_SCRUB",
        "note": "Natural desert scrub/vegetation scattered across pale silt/wadi drainage on Wisad Pools East; relief=4.3cm, zero anthropogenic masonry.",
    },
    "CHT-MENA-1807": {
        "status": "KILLED",
        "category": "MODERN_ORTHOGONAL_COMPOUND",
        "note": "Strict red-team kill: modern rectangular walled compound with bright white roofed building, crisp 90-degree corners, and vehicle track approaching from the south on Burqu Basalt East.",
    },
    "CHT-MENA-1808": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 55.0,
        "width_m": 45.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex on Wadi Rajil North basalt plain (55x45m dead-center core of 10+ razor-sharp interlocking bright-floored circular/polygonal stone chambers, flanked by intact satellite clusters immediately N and ~80m S). Zero modern tracks crossing any chamber in Panel 4 natural-color view; relief=12.7cm.",
    },
    "CHT-MENA-1809": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Circular Basalt Ring Enclosure Complex",
        "length_m": 45.0,
        "width_m": 32.0,
        "note": "Crisp prehistoric basalt dry-stone multi-cell ring enclosure complex on Wadi Rajil North basalt plain (45x32m dead-center cluster of 5+ sharp interlocking circular/ovoid bright-floored basalt-walled chambers on the edge of a pale silt patch, with an additional enclosure ~90m NNW). Zero modern tracks crossing the site in Panel 4 natural-color view; relief=17.5cm.",
    },
    "CHT-MENA-1810": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_STRIP",
        "note": "Wide linear pale silt/wadi strip and straight faint modern vehicle track running NW-SE across Burqu Basalt East; zero dry-stone architecture.",
    },
    "CHT-MENA-1811": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_BASALT_OUTCROP",
        "note": "Natural pale silt/qa blowout lobes lapping around dark basalt cobble patches with a faint straight linear track crossing the NW corner; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1812": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 42.0,
        "width_m": 35.0,
        "note": "Textbook prehistoric basalt dry-stone honeycomb enclosure complex on Wadi Rajil East basalt plain (42x35m dead-center cloverleaf/honeycomb cluster of 7+ razor-sharp interlocking bright-floored polygonal/circular stone chambers overlooking a pale silt basin/wadi to the SE, flanked ~50m NE by a second multi-cell cluster). Zero modern tracks crossing any structure in Panel 4 natural-color view; relief=13.5cm.",
    },
    "CHT-MENA-1813": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_ADJACENT_TO_MODERN_ROAD",
        "note": "Strict red-team kill: ambiguous dark basalt ring/mound directly adjacent (~50m S) to a major modern double-track vehicle road intersection slicing NW-SE across the NE corner.",
    },
    "CHT-MENA-1814": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_WADI",
        "note": "Natural NW-SE bright pale silt/playa strip across dark basalt plain on Burqu Basalt East; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1815": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Twin Circular Basalt Ring & Honeycomb Enclosure Complex",
        "length_m": 45.0,
        "width_m": 25.0,
        "note": "Stunning prehistoric basalt dry-stone twin-ring and honeycomb enclosure complex on Wadi Rajil East basalt plain (45x25m dead-center stacked figure-8 pair of crisp dark-walled circular rings, linked via curvilinear dry-stone walls to an intact ~50m multi-cell honeycomb cluster ~80m SSW and another cluster ~85m N). Zero modern roads/tracks crossing the core in Panel 4 natural-color view; relief=21.7cm.",
    },
    "CHT-MENA-1816": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_ESCARPMENT_EDGE",
        "note": "Natural bright pale silt/qa shoreline lapping against a dark N-S basalt escarpment edge on Wadi Rajil East; zero enclosure walls.",
    },
    "CHT-MENA-1817": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT",
        "note": "Isolated bright pale silt blowout patch on a dark basalt plain (Burqu Basalt East); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1818": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Circular Basalt Ring & Satellite Enclosure Cluster",
        "length_m": 68.0,
        "width_m": 45.0,
        "note": "Crisp prehistoric basalt dry-stone circular ring and satellite enclosure cluster on Wisad Pools East basalt plain (dead-center ~26x22m razor-sharp bright-floored circular dry-stone ring with thick dark basalt walls, flanked immediately NW by a curved chain of 4-5 interlocking 12-16m circular stone cells spanning 68x45m overall). Zero modern roads/tracks crossing any structure in Panel 4 natural-color view; relief=10.1cm.",
    },
    "CHT-MENA-1819": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_OFF_CENTER",
        "note": "Bright pale silt/playa blowout patch with zero dry-stone enclosure walls at the crosshair (unrelated honeycomb cluster sits far off-center at the southern frame edge ~125m SSW).",
    },
    "CHT-MENA-1820": {
        "status": "KILLED",
        "category": "MODERN_LINEAR_INFRASTRUCTURE",
        "note": "Textbook modern linear infrastructure: two razor-straight parallel bright berms/graded tracks slicing SW-NE directly across the crosshair on Wadi Rajil East.",
    },
    "CHT-MENA-1821": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural bright pale silt/qa pan edge bounded by a curved dark basalt rim/wadi bank on Wadi Rajil North; zero anthropogenic dry-stone enclosure cells.",
    },
    "CHT-MENA-1822": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Natural smooth curved shoreline of a bright pale silt/qa basin meeting a dark basalt slope on Wadi Rajil North; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1823": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_TRACK",
        "note": "Bright pale silt/playa patch across basalt plain on Wisad Pools East with faint diagonal track to the NE; zero crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-1824": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_MODERN_TRACK",
        "note": "Strict red-team kill: real prehistoric triple-cell circular basalt ring enclosure dead-center, but a faint straight pale N-S vehicle track grazes its western edge and a major graded SW-NE road runs ~50m N.",
    },
    "CHT-MENA-1825": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_SILT",
        "note": "Natural dark basalt rise/outcrop streaks amid pale silt/playa plain on Burqu Basalt East; zero anthropogenic dry-stone walls.",
    },
    "CHT-MENA-1826": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_AND_MODERN_ROAD",
        "note": "Natural dark basalt ridge/drainage depression on Burqu Basalt East; straight modern graded road visible along the SE edge. Zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1827": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 45.0,
        "width_m": 38.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex on Wadi Rajil East basalt plain (45x38m dead-center razor-sharp circular cluster of 8+ interlocking bright-floored polygonal/circular chambers with thick black basalt walls, with an adjoining multi-cell cluster immediately south). Broad natural wadi/ridge arcs ~50m N; zero modern tracks crossing any chamber in Panel 4 natural-color view; relief=15.6cm.",
    },
    "CHT-MENA-1828": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_TRACK",
        "note": "Small ambiguous pale ring/silt blowout (~15m) lacking crisp interlocking basalt dry-stone walls, with faint linear tracks nearby on Wadi Rajil East.",
    },
    "CHT-MENA-1829": {
        "status": "KILLED",
        "category": "NATURAL_QA_SHORELINE",
        "note": "Smooth natural pale silt/playa lobe (qa meander) on dark basalt plain on Wadi Rajil East; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1830": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_TRACK",
        "note": "Strict red-team kill: isolated small circular basalt pit/ring (~18m) sitting directly inside/grazed by a pale braided wadi/track running W-SE through the crosshair.",
    },
    "CHT-MENA-1831": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_BLOWOUT",
        "note": "Parallel modern vehicle track bundles slicing SSW-NNE directly across pale silt/playa lobes on Burqu Basalt East; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1832": {
        "status": "KILLED",
        "category": "AMBIGUOUS_BASALT_KNOLL_NO_CRISP_WALLS",
        "note": "Strict red-team kill: diffuse eroded dark basalt ring/knoll (~55m) with soft dark boulders and pale silt interior; ambiguous between natural basalt outcrop/rise and collapsed structure with no crisp interlocking dry-stone walls in Panel 4 natural-color view.",
    },
    "CHT-MENA-1833": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_EDGE",
        "note": "Natural linear SW-NE basalt ridge/scarp edge next to pale silt on Wisad Pools East; zero coherent dry-stone walls at the crosshair.",
    },
    "CHT-MENA-1834": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_TRACKS",
        "note": "Heavy modern multi-track vehicle road bundle slicing SW-NE directly across the crosshair next to a wide dirt highway at the southern edge of Wadi Rajil North.",
    },
    "CHT-MENA-1835": {
        "status": "KILLED",
        "category": "NATURAL_QA_AND_SCRUB",
        "note": "Small sparse desert scrub/cobble patch inside a bright pale silt/qa basin on Wisad Pools East; relief=9.8cm, zero dry-stone architecture.",
    },
    "CHT-MENA-1836": {
        "status": "KILLED",
        "category": "AMBIGUOUS_BASALT_KNOLL_NO_CRISP_WALLS",
        "note": "Strict red-team kill: ambiguous eroded ring/silt blowout patch (~30m) lacking crisp dark dry-stone enclosure wall definition, with faint linear disturbance cutting SW-NE across Panel 1/4.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 21A partition!"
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
