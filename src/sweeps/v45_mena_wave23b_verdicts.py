"""Apply 100% visual Red-Team verdicts for MENA Wave 23B (CHT-MENA-2301..2336),
write data/processed/v45_mena_wave23b_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v45_mena_wave23b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v45_mena_wave23b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2301": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Basalt Dry-Stone Circular Enclosure",
        "length_m": 24.0,
        "width_m": 22.0,
        "note": "Pristine prehistoric basalt dry-stone circular enclosure (24x22m pale-floored central ring bounded by thick dark basalt masonry wall with an attached small western cairn/wall ridge and adjacent SW enclosure cluster) on a basalt rise in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, tire double-tracks, or fences anywhere in the 260m frame. SNR=17.21σ, sym=0.85, relief=35.5cm.",
    },
    "CHT-MENA-2302": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SPUR_AND_TRACKS",
        "note": "Natural dark basalt outcrop/spur bordering pale silt with multiple radiating modern vehicle tracks cutting directly across the lower frame.",
    },
    "CHT-MENA-2303": {
        "status": "KILLED",
        "category": "NATURAL_WADI_SCARP",
        "note": "Natural dark basalt cliff/scarp bordering a curved pale sandy wadi channel/silt pan; zero anthropogenic dry-stone masonry walls.",
    },
    "CHT-MENA-2304": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_EARTHWORK",
        "note": "Straight modern graded road/embankment cutting SW-NE directly beside modern bulldozed spoil piles and dark trenches.",
    },
    "CHT-MENA-2305": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_DENDRITIC_OUTCROP",
        "note": "Natural eroded dendritic dark basalt outcrop and rocky drainage fissures on pale silt; zero coherent circular or orthogonal enclosure walls.",
    },
    "CHT-MENA-2306": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_TRENCH",
        "note": "Wide curved modern dirt road/berm cutting directly beneath the crosshair alongside an angular modern excavated trench/embankment.",
    },
    "CHT-MENA-2307": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_SCATTER",
        "note": "Natural eroded dark basalt outcrop/boulder scatter on pale silt; zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-2308": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_SCRUB",
        "note": "Incised branching dry sandy wadi channel lined with dark green desert shrubs/trees; zero masonry.",
    },
    "CHT-MENA-2309": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SCRUB",
        "note": "Wide curved modern double-track dirt road crossing the upper frame above a pale silt pan dotted with dark desert shrubs.",
    },
    "CHT-MENA-2310": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND",
        "note": "Modern rectangular concrete/metal-roofed agricultural or military compound with sharp right-angled bright roofs, graded earth berm, and parked vehicles/containers.",
    },
    "CHT-MENA-2311": {
        "status": "KILLED",
        "category": "MODERN_QUARRY_EARTHWORK",
        "note": "Modern bulldozer/quarry excavation site with parallel linear spoil rows and sharp angular trenches in Azraq East.",
    },
    "CHT-MENA-2312": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 95.0,
        "width_m": 70.0,
        "note": "Textbook prehistoric basalt dry-stone multi-cell enclosure complex (95x70m contiguous cluster of 10-14 razor-sharp interlocking circular/ovoid pale-floored chambers bounded by thick dark basalt walls) overlooking an incised dry basalt wadi in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=8.55σ, sym=0.74, relief=16.9cm.",
    },
    "CHT-MENA-2313": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 60.0,
        "width_m": 52.0,
        "note": "Museum-grade prehistoric basalt dry-stone multi-cell enclosure complex (60x52m contiguous cluster of 7-9 razor-sharp interlocking circular/ovoid pale-floored chambers bounded by thick dark basalt walls) on a basalt ridge in Wadi Qattafi SW, distinct separate complex 124m south of CHT-MENA-2301. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=11.71σ, sym=0.73, relief=23.8cm.",
    },
    "CHT-MENA-2314": {
        "status": "KILLED",
        "category": "NATURAL_SEDIMENTARY_BEDDING",
        "note": "Natural folded and fractured sedimentary rock bedding/badlands ridge in Azraq East; zero anthropogenic dry-stone walls.",
    },
    "CHT-MENA-2315": {
        "status": "KILLED",
        "category": "MODERN_TRACK_INTERSECTION",
        "note": "Modern double-track vehicle road intersection cutting NE-SW across a pale silt band dotted with desert shrubs.",
    },
    "CHT-MENA-2316": {
        "status": "KILLED",
        "category": "SILT_WADI_MARGIN_AND_TRACK",
        "note": "Pale linear silt/gravel wadi margin dotted with desert shrubs crossed by a thin straight diagonal modern vehicle track just east.",
    },
    "CHT-MENA-2317": {
        "status": "KILLED",
        "category": "AMBIGUOUS_EARTHEN_RING_SOFT_WALLS",
        "note": "Strict red-team kill: diffuse pale circular mound/ring/blowout (~45x40m) in Jabal Qurma West lacking crisp interlocking dry-stone basalt masonry walls, with a faint vehicle track ~60-70m north.",
    },
    "CHT-MENA-2318": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_OUTCROP",
        "note": "Modern parallel vehicle tracks running NNE-SSW immediately west of a natural dark rock/scrub depression.",
    },
    "CHT-MENA-2319": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING_MOUND",
        "note": "Natural rounded hill/mound sliced directly through its center by a crisp straight N-S modern vehicle track intersecting an E-W track just north.",
    },
    "CHT-MENA-2320": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_SCRUB",
        "note": "Natural pale diagonal sandy wadi/silt channel dotted with desert shrubs; zero masonry.",
    },
    "CHT-MENA-2321": {
        "status": "KILLED",
        "category": "NATURAL_MOUNDS_AND_TRACKS",
        "note": "Linear chain of natural eroded hillocks/spoil mounds with modern parallel vehicle tracks running alongside the western flank.",
    },
    "CHT-MENA-2322": {
        "status": "KILLED",
        "category": "NATURAL_WADI_MARGIN_AND_TRACKS",
        "note": "Natural pale diagonal silt/gravel wadi margin dotted with desert shrubs, crossed by faint diagonal vehicle tracks.",
    },
    "CHT-MENA-2323": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_TRACK",
        "note": "Natural arcuate dark basalt outcrop and pale silt blowout with faint vehicle tracks sweeping around the eastern side.",
    },
    "CHT-MENA-2324": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural branching pale sandy wadi/silt channel cutting between dark basalt slopes; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2325": {
        "status": "KILLED",
        "category": "NATURAL_SLOPE_AND_SCRUB",
        "note": "Natural rocky slope/shadow lined with scattered dark desert shrubs; zero masonry.",
    },
    "CHT-MENA-2326": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_DEPRESSION_AND_TRACK",
        "note": "Natural eroded basalt/silt depression with a curved modern road/track passing NW.",
    },
    "CHT-MENA-2327": {
        "status": "KILLED",
        "category": "NATURAL_BADLANDS_GULLIES",
        "note": "Natural scalloped badlands erosion gullies/arroyos with modern tracks along the southern bottom edge.",
    },
    "CHT-MENA-2328": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BAR_AND_TRACK",
        "note": "Natural pale gravel/silt bar dotted with desert shrubs bordered by a wide curved modern vehicle track to the SW.",
    },
    "CHT-MENA-2329": {
        "status": "KILLED",
        "category": "NATURAL_PLAYA_SILT_EDGE",
        "note": "Natural bright pale playa silt pan margin dotted with dark desert shrubs (relief=6.5cm); zero masonry.",
    },
    "CHT-MENA-2330": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Star-Shaped Basalt Desert Kite",
        "length_m": 130.0,
        "width_m": 125.0,
        "note": "Spectacular, textbook pristine prehistoric basalt dry-stone Star-Shaped Desert Kite (130x125m polygonal hunting-trap enclosure head ringed by 6+ crisp circular corner hunting blinds/cells with converging NW dry-stone guiding wall arms) in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=13.06σ, sym=0.80, relief=30.5cm.",
    },
    "CHT-MENA-2331": {
        "status": "KILLED",
        "category": "MODERN_QUARRY_EARTHWORK",
        "note": "Modern bulldozer/quarry spoil mounds and parallel linear earthmoving trenches in Azraq East (same disturbed zone as 2311).",
    },
    "CHT-MENA-2332": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BAR_AND_SCRUB",
        "note": "Natural N-S pale gravel/silt bar dotted with dark desert shrubs; zero masonry.",
    },
    "CHT-MENA-2333": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS_ON_SILT",
        "note": "Natural dark basalt boulders/cobble patches scattered on pale silt; zero coherent walls or enclosure.",
    },
    "CHT-MENA-2334": {
        "status": "KILLED",
        "category": "NATURAL_EROSION_GULLIES",
        "note": "Natural dendritic erosion gullies along a curved rocky ridge slope.",
    },
    "CHT-MENA-2335": {
        "status": "KILLED",
        "category": "DUPLICATE_COMPONENT_OF_2330",
        "note": "Strict red-team dedup kill: crisp southern circular corner hunting blind/cell (~14m dia) of the exact same prehistoric Desert Kite monument already accepted as CHT-MENA-2330 (~130m north).",
    },
    "CHT-MENA-2336": {
        "status": "KILLED",
        "category": "NATURAL_DEPRESSION_AND_TRACKS",
        "note": "Natural rocky basalt/silt drainage depression with curved modern vehicle tracks crossing the upper frame.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 104, f"Expected 104 existing discoveries, got {len(existing_list)}"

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
        "corridor": "Harrat al-Sham South & West (Jabal Qurma East/West, Wadi Qattafi SW, Azraq East, South Harrah Plains)",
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
