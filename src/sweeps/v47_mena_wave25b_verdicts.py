"""Apply 100% visual Red-Team verdicts for MENA Wave 25B (CHT-MENA-2701..2736),
write data/processed/v47_mena_wave25b_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v47_mena_wave25b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v47_mena_wave25b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2701": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright pale triangular sandy/silt blowout at wadi confluence in Wadi Qattafi SW; zero coherent dry-stone masonry walls.",
    },
    "CHT-MENA-2702": {
        "status": "KILLED",
        "category": "MODERN_ROAD_ADJACENT",
        "note": "Strict red-team kill: crisp wide smooth north-south modern dirt road/wadi embankment passes ~25m east and a straight linear dark cut/track intersects the central ring.",
    },
    "CHT-MENA-2703": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 65.0,
        "width_m": 55.0,
        "note": "Museum-grade prehistoric basalt dry-stone multi-cell enclosure complex (65x55m contiguous cluster of razor-sharp interlocking polygonal/circular pale-floored chambers bounded by thick dark basalt walls, plus a companion cluster ~80m NE) in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=14.81σ, sym=0.86, relief=17.2cm.",
    },
    "CHT-MENA-2704": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright pale smooth silt pan/blowout bordered by natural dark basalt margin; zero masonry.",
    },
    "CHT-MENA-2705": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Multiple crisp straight parallel modern vehicle tracks cutting diagonally NW-SE directly through the crosshair in Azraq-Qattafi Margin.",
    },
    "CHT-MENA-2706": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Basalt Dry-Stone Enclosure Complex",
        "length_m": 35.0,
        "width_m": 28.0,
        "note": "Crisp prehistoric basalt dry-stone circular/ovoid enclosure cell (35x28m pale-floored chamber with thick dark basalt masonry wall) at crosshair, paired with a textbook ~55x48m multi-cell basalt complex ~90m WSW in Jabal Qurma East. Distinct separate monument ~233m east of CHT-MENA-2711. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=11.44σ, sym=0.79, relief=7.1cm.",
    },
    "CHT-MENA-2707": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_WADI_SCARP",
        "note": "Crisp wide straight diagonal modern road/graded embankment cutting SW-NE immediately north of a curved sandy wadi bank in South Harrah Basalt.",
    },
    "CHT-MENA-2708": {
        "status": "KILLED",
        "category": "NATURAL_VOLCANIC_KNOLL",
        "note": "Strict red-team kill: eroded circular rocky knoll/outcrop mound (~50m) with radial drainage gullies and scattered boulders/shrubs; zero sharp interlocking dry-stone masonry walls.",
    },
    "CHT-MENA-2709": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_TRACK",
        "note": "Crisp wide bright sandy E-W wadi channel with braided bars and straight parallel modern tracks cutting straight through the center.",
    },
    "CHT-MENA-2710": {
        "status": "KILLED",
        "category": "NATURAL_WADI_SCARP_CURVES",
        "note": "Natural curved faint rock/drainage scarps and pale sandy wash in Jabal Qurma East; zero closed masonry enclosure walls.",
    },
    "CHT-MENA-2711": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 48.0,
        "width_m": 42.0,
        "note": "Crisp prehistoric dark basalt dry-stone multi-cell enclosure cluster (48x42m interlocking ovoid/circular chambers on a dark basalt rise, plus a companion multi-cell complex ~95m east) in Jabal Qurma East. Distinct separate monument ~233m west of CHT-MENA-2706. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=9.77σ, sym=0.79, relief=5.8cm.",
    },
    "CHT-MENA-2712": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Crisp straight diagonal modern vehicle double-tracks cutting SW-NE through the NW quadrant with natural patchy basalt/silt terrain.",
    },
    "CHT-MENA-2713": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Pale desert plain heavily dotted with dark desert shrubs; crosshair is directly on natural scrub/sand.",
    },
    "CHT-MENA-2714": {
        "status": "KILLED",
        "category": "NATURAL_SAND_OUTCROP",
        "note": "Natural wind-sculpted sandy/bedrock outcrop lobe on dark basalt plain in Jabal Qurma South; zero masonry walls.",
    },
    "CHT-MENA-2715": {
        "status": "KILLED",
        "category": "NATURAL_MESA_SCARP",
        "note": "Natural eroded desert gravel slope and layered sedimentary mesa/scarp south; zero masonry.",
    },
    "CHT-MENA-2716": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Basalt Dry-Stone Circular Enclosure Complex",
        "length_m": 55.0,
        "width_m": 50.0,
        "note": "Pristine prehistoric basalt dry-stone circular enclosure complex in Wadi Qattafi SW: razor-sharp ~55x48m ovoid dark-walled basalt enclosure ring immediately NNE of crosshair paired with a ~28x26m pale-floored mound/enclosure at crosshair and a smaller sharp ring ~80m south. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=8.51σ, sym=0.79, relief=11.6cm.",
    },
    "CHT-MENA-2717": {
        "status": "KILLED",
        "category": "MODERN_PIPELINE_OR_ROAD",
        "note": "Unmistakable razor-straight modern graded road/berm/pipeline cutting diagonally SW-NE right through the frame.",
    },
    "CHT-MENA-2718": {
        "status": "KILLED",
        "category": "NATURAL_LIMESTONE_OUTCROP",
        "note": "Natural pale chalk/limestone outcrop patches along an E-W topographic ridge; zero masonry walls.",
    },
    "CHT-MENA-2719": {
        "status": "KILLED",
        "category": "NATURAL_BADLANDS_RIDGES",
        "note": "Natural eroded parallel sandstone/limestone bedding ridges and boulders in South Harrah Basalt; zero masonry.",
    },
    "CHT-MENA-2720": {
        "status": "KILLED",
        "category": "MODERN_COMPOUND",
        "note": "Unmistakable razor-sharp modern rectangular walled/fenced enclosure with corner posts, straight right-angled walls, and a modern building in the NW corner.",
    },
    "CHT-MENA-2721": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Bright sinuous sandy E-W wadi channel cutting through dark basalt; zero masonry.",
    },
    "CHT-MENA-2722": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 65.0,
        "width_m": 55.0,
        "note": "Hall-of-fame museum-grade prehistoric basalt dry-stone multi-cell enclosure complex (65x55m razor-sharp ovoid outer basalt perimeter wall enclosing 8-10 interlocking circular/polygonal pale-floored honeycomb chambers) perched on the dark basalt rim overlooking a bright pale sandy flat east in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=10.36σ, sym=0.58, relief=8.4cm.",
    },
    "CHT-MENA-2723": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SILT_PATCHES",
        "note": "Natural irregular pale silt/playa patches amid dark basalt lava flows; zero coherent enclosure walls.",
    },
    "CHT-MENA-2724": {
        "status": "KILLED",
        "category": "DUPLICATE_OF_CHT-MENA-2716",
        "note": "Red-team deduplication kill: exact same 55x48m ovoid dark-walled basalt enclosure ring and adjacent pale-floored mound as higher-scoring CHT-MENA-2716 (BF=13.82 vs 13.41).",
    },
    "CHT-MENA-2725": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 75.0,
        "width_m": 55.0,
        "note": "Textbook museum-grade prehistoric basalt dry-stone multi-cell enclosure complex in Jabal Qurma East (75x55m razor-sharp cluster of 6-8 interlocking circular/ovoid pale-floored stone-walled chambers at center-east paired with a companion cluster of 2-3 sharp ovoid basalt rings ~60m ESE). Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=13.24σ, sym=0.58, relief=12.0cm.",
    },
    "CHT-MENA-2726": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Unmistakable wide straight modern graded highway/pipeline corridor cutting SW-NE immediately north of circular spoil pits.",
    },
    "CHT-MENA-2727": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_MOUND",
        "note": "Sharp triangular pale scraped/bulldozed earthwork mound with a thin straight N-S dirt track passing directly through it.",
    },
    "CHT-MENA-2728": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural NW-SE pale sandy wadi wash/drainage channel; zero masonry walls.",
    },
    "CHT-MENA-2729": {
        "status": "KILLED",
        "category": "MODERN_BUILDING_AND_ROAD",
        "note": "Unmistakable modern concrete/roofed compound in SW corner with curved paved/graded road and straight triangular earthen berms.",
    },
    "CHT-MENA-2730": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Basalt Dry-Stone Enclosure & Pendant Wall Complex",
        "length_m": 135.0,
        "width_m": 115.0,
        "note": "Textbook prehistoric basalt dry-stone enclosure and guide-wall complex in Jabal Qurma East (135x115m sweeping curved stone perimeter/guide walls enclosing a razor-sharp 26x22m dark basalt double-cell circular ring at crosshair plus multiple interlocking satellite cells SE). Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=9.29σ, sym=0.59, relief=6.9cm.",
    },
    "CHT-MENA-2731": {
        "status": "KILLED",
        "category": "MODERN_ROAD_AND_AGRICULTURE",
        "note": "Crisp wide straight modern highway/graded road and planted agricultural/orchard rows directly adjacent.",
    },
    "CHT-MENA-2732": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_KNOLL_AND_SILT",
        "note": "Natural dark rocky basalt outcrop knoll flanked by a pale windblown silt flat; zero masonry walls.",
    },
    "CHT-MENA-2733": {
        "status": "KILLED",
        "category": "MODERN_ROAD_ADJACENT",
        "note": "Strict red-team kill: crisp straight wide modern graded dirt road cuts diagonally SW-NE in the SE corner (~60m) and the rounded pale depression lacks sharp dark basalt masonry.",
    },
    "CHT-MENA-2734": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Basalt Dry-Stone Pendant Tomb / Cairn Ring",
        "length_m": 45.0,
        "width_m": 28.0,
        "note": "Textbook Harrat al-Sham prehistoric basalt dry-stone pendant tomb / cairn ring (45x28m overall including ~30m linear stone tail extending SE from a crisp 18x16m circular basalt ring with bright central chamber and twin companion cell east) perched on dark basalt plain in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, or fences anywhere in the 260m frame. SNR=8.54σ, sym=0.88, relief=17.4cm.",
    },
    "CHT-MENA-2735": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Basalt Dry-Stone Ovoid Enclosure & Cairn Ring",
        "length_m": 48.0,
        "width_m": 35.0,
        "note": "Clean prehistoric basalt dry-stone ovoid enclosure (48x35m pale-floored chamber) paired with a crisp attached 10x9m dark-walled circular ring/tomb on the southern rim in Wadi Qattafi SW. No modern roads or tracks contaminate the monument (faint distant line >110m SW at frame corner only). SNR=11.50σ, sym=0.68, relief=8.0cm.",
    },
    "CHT-MENA-2736": {
        "status": "KILLED",
        "category": "NATURAL_LIMESTONE_OUTCROP",
        "note": "Irregular bright pale fractured chalk/limestone outcrop patch with radial erosion streaks; zero dry-stone masonry walls.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 125, f"Expected 125 existing discoveries, got {len(existing_list)}"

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

    # Check pairwise separation among Wave 25B survivors
    print("\n--- Wave 25B Survivor Pairwise Separation (< 5 km) ---")
    for i in range(len(survivors)):
        for j in range(i + 1, len(survivors)):
            d = haversine_m(survivors[i]["lat"], survivors[i]["lon"], survivors[j]["lat"], survivors[j]["lon"])
            if d < 5000.0:
                print(f"  {survivors[i]['candidate_id']} <-> {survivors[j]['candidate_id']} = {d:.1f} m")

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
        "corridor": "Harrat al-Sham South & West (Wadi Qattafi SW, Jabal Qurma East/South, Azraq-Qattafi Margin, South Harrah Basalt)",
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
