"""Apply 100% visual Red-Team verdicts for MENA Wave 21B (CHT-MENA-1901..1936),
write data/processed/v43_mena_wave21b_verdicts.json, update candidates JSON/CSV,
and re-render surviving Tier-1 plate with emerald IRONCLAD_SURVIVOR banner.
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

from src.sweeps.v43_mena_wave21b_sweep import (
    DATA_DIR,
    IRONCLAD_MIN_BF,
    IRONCLAD_MIN_PROB,
    IRONCLAD_MIN_SNR,
    IRONCLAD_MIN_SYM,
    MAX_LAT,
    MAX_LON,
    OUT_CANDS_CSV,
    OUT_CANDS_JSON,
    OUT_STATS_JSON,
    PLATES_DIR,
    WAVE_TAG,
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v43_mena_wave21b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-1901": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_MARGIN",
        "note": "Curved modern double-track vehicle road cutting directly through the crosshair along the margin of a pale silt pan.",
    },
    "CHT-MENA-1902": {
        "status": "KILLED",
        "category": "MODERN_TRACK_INTERSECTION",
        "note": "Multiple straight/curved modern dirt roads and vehicle tracks intersecting near the crosshair across pale silt/playa.",
    },
    "CHT-MENA-1903": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_ON_SILT_PAN",
        "note": "Scattered dark desert shrubs/bushes over a pale sandy plain with a vehicle track skirting the north edge; zero dry-stone masonry walls.",
    },
    "CHT-MENA-1904": {
        "status": "KILLED",
        "category": "MODERN_QUARRY_OR_BERM_EXCAVATION",
        "note": "Bright white freshly bulldozed/excavated rectangular quarry/berm pit (and second one NW) along a dark ridge; clearly modern earthwork.",
    },
    "CHT-MENA-1905": {
        "status": "KILLED",
        "category": "MODERN_EXCAVATION_OR_LIMESTONE_QUARRY",
        "note": "Heavily terraced/bulldozed rocky mound with parallel mechanical scraping trenches on the NE flank and a N-S graded road immediately east.",
    },
    "CHT-MENA-1906": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_ON_BASALT_MARGIN",
        "note": "Dense cluster of dark desert shrubs/trees at the tip of a pale silt lobe bordered by dark basalt; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1907": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_AND_MODERN_TRACK",
        "note": "Scattered dark desert shrubs/trees over pale silt margin with a N-S vehicle road immediately west.",
    },
    "CHT-MENA-1908": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_SILT",
        "note": "Diffuse pale silt depression bordered by natural basalt outcrop ridge to the east; zero masonry.",
    },
    "CHT-MENA-1909": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_MODERN_TRACK",
        "note": "Strict red-team kill: genuine prehistoric basalt dry-stone ovoid/multi-cell enclosure (~48x42m, Azraq East, relief=19.8cm) with thick dark basalt walls and interior cells, but straight modern vehicle tracks cut immediately past the SW/S perimeter (~10-20m from southern annex wall) in Panels 1 and 4.",
    },
    "CHT-MENA-1910": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CONVERGENCE",
        "note": "Heavy modern vehicle tracks fanning and looping right across the crosshair and flanking pale silt strip.",
    },
    "CHT-MENA-1911": {
        "status": "KILLED",
        "category": "BASALT_KNOB_WITH_MODERN_LOOP_TRACK",
        "note": "Isolated dark basalt/scrub knob skirted tightly on the east and south by a bright curved modern vehicle track.",
    },
    "CHT-MENA-1912": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_OUTCROP",
        "note": "Irregular NW-SE pale silt channel/outcrop border; zero coherent stone walls.",
    },
    "CHT-MENA-1913": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Irregular bright pale silt patch on dark basalt with a straight horizontal modern track crossing right beneath it.",
    },
    "CHT-MENA-1914": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_AND_SILT_PAN",
        "note": "Pale silt basin dotted with dark desert shrubs and a curved modern dirt road running across the south.",
    },
    "CHT-MENA-1915": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_ON_BASALT_MARGIN",
        "note": "Dark basalt margin meeting pale sandy silt dotted with dark desert shrubs; zero masonry.",
    },
    "CHT-MENA-1916": {
        "status": "KILLED",
        "category": "NATURAL_LIMESTONE_OUTCROP_AND_ROAD",
        "note": "Bright natural stratified rock outcrops beside a straight graded modern road/pipeline berm running SW-NE.",
    },
    "CHT-MENA-1917": {
        "status": "KILLED",
        "category": "DIFFUSE_SOIL_SPOT_LOW_RELIEF",
        "note": "Soft fuzzy circular silt/soil patch (relief=3.6 cm) with zero crisp basalt stone walls in natural-color Panel 4.",
    },
    "CHT-MENA-1918": {
        "status": "KILLED",
        "category": "NATURAL_BEDROCK_STRATA_OR_QUARRY",
        "note": "Heavily fractured parallel sedimentary bedrock ledges/excavation terraces with straight mechanical cuts on Azraq East ridge, not basalt dry-stone enclosure.",
    },
    "CHT-MENA-1919": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_AND_MODERN_TRACK",
        "note": "Diffuse pale silt depression with dark desert shrubs and a straight N-S dirt track right next to the crosshair.",
    },
    "CHT-MENA-1920": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Honeycomb Basalt Enclosure Complex",
        "length_m": 130.0,
        "width_m": 90.0,
        "note": "Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (130x90m unified interlocking cluster of 25+ razor-sharp circular and polygonal bright-floored chambers bounded by thick dark basalt walls, crosshair on SE chamber group) on Wadi Qattafi SW basalt plain. Zero modern roads, vehicle tracks, corrals, or fences anywhere near the site in Panel 4 natural-color view; relief=20.2cm, sym=0.84, SNR=12.93σ.",
    },
    "CHT-MENA-1921": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_ON_SILT",
        "note": "Large dark natural basalt patch protruding into bright pale playa silt; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-1922": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_SCRUB",
        "note": "Diagonal dry wadi channel lined with dark green desert shrubs/bushes.",
    },
    "CHT-MENA-1923": {
        "status": "KILLED",
        "category": "MODERN_GRADED_ROAD_OR_TRACK",
        "note": "Bright crisp straight modern desert road/track cutting diagonally NW-SE directly through the crosshair.",
    },
    "CHT-MENA-1924": {
        "status": "KILLED",
        "category": "NATURAL_WADI_BRAID",
        "note": "Smooth dendritic dry wadi drainage channel braiding across uniform silt plain (relief=5.3 cm).",
    },
    "CHT-MENA-1925": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_PATCH",
        "note": "Elongated pale silt blowout/pan surrounded by basalt rubble; zero coherent dry-stone walls in natural-color Panel 4.",
    },
    "CHT-MENA-1926": {
        "status": "KILLED",
        "category": "NATURAL_WADI_GULLY_AND_SCRUB",
        "note": "Meandering dry sandy wadi bed dotted with dark desert shrubs.",
    },
    "CHT-MENA-1927": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_OUTCROP",
        "note": "Diffuse pale silt ribbon between dark basalt patches; zero anthropogenic masonry walls.",
    },
    "CHT-MENA-1928": {
        "status": "KILLED",
        "category": "MODERN_TRACK_INTERSECTION",
        "note": "Crisp web of intersecting modern dirt roads/vehicle tracks crisscrossing the entire frame directly over the crosshair.",
    },
    "CHT-MENA-1929": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_WITH_MODERN_TRACKS",
        "note": "Elongated pale silt streak/blowout crossed by multiple faint NW-SE vehicle tracks.",
    },
    "CHT-MENA-1930": {
        "status": "KILLED",
        "category": "DIFFUSE_SOIL_SPOT_AND_MODERN_TRACK",
        "note": "Low-relief (3.6 cm) diffuse soil spot with a curved modern track sweeping immediately north of center.",
    },
    "CHT-MENA-1931": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CONVERGENCE",
        "note": "Heavy intersecting modern off-road vehicle tracks across dark basalt right through the crosshair.",
    },
    "CHT-MENA-1932": {
        "status": "KILLED",
        "category": "NATURAL_WADI_SCARP_AND_OUTCROP",
        "note": "Sinuous incised natural basalt/limestone drainage scarp casting a dark shadow across the center; zero masonry enclosure.",
    },
    "CHT-MENA-1933": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_AND_SCRUB",
        "note": "Diffuse pale silt patch with scattered desert shrubs/small rocks on low-relief (6.3 cm) plain; zero coherent enclosure walls.",
    },
    "CHT-MENA-1934": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_LEDGE_AND_SCRUB",
        "note": "Diagonal pale sandy wadi margin lined with dark desert shrubs against a bright scarp edge.",
    },
    "CHT-MENA-1935": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_BASALT_OUTCROP",
        "note": "Irregular bright pale silt patch embedded in dark natural basalt cobbles/outcrop; zero coherent dry-stone walls in natural-color Panel 4.",
    },
    "CHT-MENA-1936": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_AND_MODERN_TRACK",
        "note": "Linear band of dark desert shrubs running NNW-SSE alongside a crisp straight modern vehicle track on uniform sandy plain.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 89, f"Expected 89 existing discoveries, got {len(existing_list)}"

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        assert cid in VERDICT_MAP, f"Missing verdict for {cid}"
        assert c["lat"] < MAX_LAT and c["lon"] < MAX_LON, f"{cid} outside partition!"
        v = VERDICT_MAP[cid]
        is_surv = v["status"] == "IRONCLAD_SURVIVOR"
        tmpl = c.get("detector_template_m", c.get("diameter_or_length_m", 0.0))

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
            npz_path = PROJECT_ROOT / c["tile_npz_path"]
            plate_path = PLATES_DIR / f"{cid}.jpg"
            render_candidate_plate(c, npz_path, plate_path)
            print(
                f"  [RE-RENDERED EMERALD] {cid} -> {plate_path.name} "
                f"({v['length_m']}x{v['width_m']}m, min_disc_dist={min_d:.0f}m)"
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
            "scores": c.get("scores", {}),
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
        "partition": f"lat < {MAX_LAT} AND lon < {MAX_LON}",
        "corridor": "Harrat al-Sham South & West (Jabal Qurma West/East, Azraq East, Wadi Qattafi SW, South Harrah Plains)",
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
