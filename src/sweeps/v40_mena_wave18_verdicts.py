"""Apply 100% visual Red-Team verdicts for MENA Wave 18 (CHT-MENA-1501..1524),
write data/processed/v40_mena_wave18_verdicts.json, update candidates JSON/CSV,
and re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner.
"""

from __future__ import annotations

import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.sweeps.v40_mena_wave18_sweep import (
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
)
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v40_mena_wave18_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-1501": {
        "status": "KILLED",
        "category": "NATURAL_VEGETATION_SCRUB",
        "note": "Scattered dark green desert shrubs/bushes lining a dry NW-SE drainage channel on Jabal Qurma plain; no dry-stone architecture.",
    },
    "CHT-MENA-1502": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 65.0,
        "width_m": 45.0,
        "note": "Textbook multi-chambered prehistoric basalt dry-stone honeycomb enclosure complex (65x45m core of interlocking polygonal/sub-circular chambers) perched on the western bank of a dry wadi at Wisad Pools, with a secondary intact twin-cell ring visible across the wadi SE. Zero modern roads/tracks crossing the site in Panel 4 natural-color view; relief=17.8cm.",
    },
    "CHT-MENA-1503": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Compound",
        "length_m": 50.0,
        "width_m": 24.0,
        "note": "Crisp prehistoric basalt multi-cell enclosure / cairn-ring compound (50x24m core of stacked circular/ovoid stone cells dead-center on a dry qa/mudflat edge at Wisad Pools, with an additional flanking honeycomb cluster ~60m NE). Zero modern roads/tracks crossing the core in Panel 4 natural-color view; relief=7.9cm.",
    },
    "CHT-MENA-1504": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_GEOMORPH_EDGE",
        "note": "Qa/mudflat shoreline edge with a modern dirt track/berm running straight along the bank directly through the crosshair.",
    },
    "CHT-MENA-1505": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 95.0,
        "width_m": 75.0,
        "note": "Museum-grade prehistoric basalt honeycomb/cellular enclosure complex (95x75m N-S x E-W, 12+ interlocking razor-sharp circular and polygonal dry-stone chambers with radial outer lobes and a curving NW stone guiding wall arm/cairn ring) on Wadi Qattafi basalt plain. Zero modern roads/tracks crossing the structure in Panel 1, 2, or natural-color Panel 4; relief=19.3cm.",
    },
    "CHT-MENA-1506": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_WADI",
        "note": "Bright triangular pale silt/playa patch beside a dry wadi and scattered scrub bushes; zero stone wall structure.",
    },
    "CHT-MENA-1507": {
        "status": "KILLED",
        "category": "OFF_CENTER_OR_AMBIGUOUS_CAIRN",
        "note": "Crosshair lands on an isolated small dark pit/shrub surrounded by natural basalt scatter (a real enclosure complex sits ~90m off-center to the W).",
    },
    "CHT-MENA-1508": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND_OR_WATER_TANK",
        "note": "Modern rectangular shed/water-tank/livestock pen with sharp dark shadow immediately south of a circular pit, plus two additional modern rectilinear structures NE.",
    },
    "CHT-MENA-1509": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_TRACK",
        "note": "Strict red-team kill: real circular basalt ring (~20m) flanked by adjacent honeycomb compounds, but a straight graded modern desert track runs NNE along the mudflat margin grazing the structure.",
    },
    "CHT-MENA-1510": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY",
        "note": "Sharp dark jagged drainage gully/wadi crack cutting SW-NE across pale silt/mudflat.",
    },
    "CHT-MENA-1511": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_EXCAVATION",
        "note": "Rectilinear pale X/V-shaped earthwork/bulldozer ramp and modern disturbed debris pile on the white qa/playa margin.",
    },
    "CHT-MENA-1512": {
        "status": "KILLED",
        "category": "NATURAL_VEGETATION_SCRUB",
        "note": "Scattered dark green desert bushes/shrubs across a pale wadi fan; no anthropogenic walls.",
    },
    "CHT-MENA-1513": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_TRACK",
        "note": "Strict red-team kill: real basalt circular enclosure (~25m), but a sharp straight white modern vehicle track cuts WNW-ESE ~15m north directly grazing the site.",
    },
    "CHT-MENA-1514": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING_BASALT",
        "note": "Distinct X-shaped/diagonal pale modern vehicle tracks crossing dark basalt plain straight through the crosshair.",
    },
    "CHT-MENA-1515": {
        "status": "KILLED",
        "category": "NATURAL_VEGETATION_SCRUB",
        "note": "Scattered dark green desert shrubs/trees lining a dry pale wadi channel.",
    },
    "CHT-MENA-1516": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_TRACK",
        "note": "Curvilinear pale drainage braiding / wheel ruts through dark basalt terrain without crisp dry-stone enclosure walls.",
    },
    "CHT-MENA-1517": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_FAN",
        "note": "Vehicle tracks curving N-S between pale silt pans and basalt outcrops.",
    },
    "CHT-MENA-1518": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_BASALT_OUTCROP",
        "note": "Straight diagonal modern vehicle track cutting directly through dark basalt outcrops and silt patches.",
    },
    "CHT-MENA-1519": {
        "status": "KILLED",
        "category": "NATURAL_VEGETATION_SCRUB",
        "note": "Crosshair lands on dark desert shrubs lining an E-W wadi channel (two real multi-cell honeycomb enclosures sit ~60m north off-center).",
    },
    "CHT-MENA-1520": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Circular Basalt Ring Enclosure",
        "length_m": 20.0,
        "width_m": 18.0,
        "note": "Crisp circular prehistoric basalt boulder ring enclosure / cairn-ring (20x18m outer, ~10m inner courtyard cavity) dead-center on Wadi Rajil basalt plain. Nearest straight modern track lies ~75-80m clear to the NW with zero spur/contact; relief=15.1cm.",
    },
    "CHT-MENA-1521": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 78.0,
        "width_m": 65.0,
        "note": "Museum-grade multi-chambered prehistoric basalt honeycomb enclosure complex (78x65m main complex of 8-10 razor-sharp interlocking circular/ovoid/polygonal dry-stone rooms with curving perimeter wall and flanking eastern twin-lobe annex, plus an additional cluster ~80m south) on Wadi Rajil basalt plain. Zero modern roads/tracks crossing the site in Panel 1, 2, or natural-color Panel 4; relief=18.6cm.",
    },
    "CHT-MENA-1522": {
        "status": "KILLED",
        "category": "MODERN_ROAD_TRACK",
        "note": "Obvious curved graded desert road running NNW-SSE straight through the crosshair.",
    },
    "CHT-MENA-1523": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_NOISE",
        "note": "No coherent dry-stone walls; scattered bright basalt cobbles and speckle noise on undulating plain.",
    },
    "CHT-MENA-1524": {
        "status": "KILLED",
        "category": "AMBIGUOUS_BRIGHT_PAD_WITH_LINEAR_TRACK",
        "note": "Strict red-team kill: bright stone pad/enclosure on crosshair with a sharp pale linear track/wall exiting S-SE directly from its rim and an E-W linear mark abutting its eastern edge.",
    },
}


def main() -> None:
    cands: List[Dict[str, Any]] = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats: Dict[str, Any] = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        v = VERDICT_MAP[cid]
        is_surv = v["status"] == "IRONCLAD_SURVIVOR"

        # Preserve original detector template dimension
        tmpl = float(c.get("detector_template_m", c.get("diameter_or_length_m", 18.0)))
        c["detector_template_m"] = tmpl
        c["redteam_status"] = v["status"]
        c["redteam_reason"] = v["note"]

        if is_surv:
            c["morphology"] = v["morphology"]
            c["archetype"] = v["morphology"]
            c["diameter_or_length_m"] = v["length_m"]
            c["diameter_m"] = v["length_m"]
            c["width_m"] = v["width_m"]
            # Re-render surviving Tier-1 plate with emerald verdict banner
            npz_path = PROJECT_ROOT / c["tile_npz_path"]
            plate_path = PLATES_DIR / f"{cid}.jpg"
            render_candidate_plate(c, npz_path, plate_path)
            print(f"  [RE-RENDERED EMERALD] {cid} -> {plate_path.name} ({v['length_m']}x{v['width_m']}m)")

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
        "corridor": "Harrat al-Sham (Wadi Rajil, Wisad Pools, Jabal Qurma, Wadi Qattafi, Azraq East)",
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
