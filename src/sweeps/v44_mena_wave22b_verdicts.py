"""Apply 100% visual Red-Team verdicts for MENA Wave 22B (CHT-MENA-2101..2136),
write data/processed/v44_mena_wave22b_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v44_mena_wave22b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v44_mena_wave22b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-2101": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Enclosure Complex",
        "length_m": 75.0,
        "width_m": 45.0,
        "note": "Pristine prehistoric basalt dry-stone multi-cell enclosure complex (75x45m contiguous cluster of 6-8 razor-sharp interlocking circular/ovoid pale-floored chambers bounded by thick dark basalt walls) atop a dark basalt rise in Jabal Qurma East. Natural-color Panel 4 confirms zero tracks/roads touching or grazing the structure (only a very faint distant E-W rut ~95-105m south near frame edge). SNR=16.33σ, sym=0.83, relief=8.0cm.",
    },
    "CHT-MENA-2102": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_AND_WADI",
        "note": "Scattered dark desert shrubs/bushes along a dry sandy wadi channel with zero dry-stone masonry walls.",
    },
    "CHT-MENA-2103": {
        "status": "KILLED",
        "category": "MODERN_TRACK_INTERSECTION",
        "note": "Multiple parallel diagonal modern vehicle tracks cutting directly across pale silt patches and dark basalt.",
    },
    "CHT-MENA-2104": {
        "status": "KILLED",
        "category": "LINEAR_BERM_WITH_MODERN_EARTHWORK",
        "note": "Sinuous bright linear wall/berm/track with straight sharp modern bulldozed earthwork intersection visible in NE quadrant of Panel 1.",
    },
    "CHT-MENA-2105": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_ADJACENT_TO_MODERN_ROAD",
        "note": "Strict red-team kill: genuine prehistoric basalt dry-stone multi-cell enclosure (~68x60m) with sharp interlocking chambers, but two wide bright straight modern graded roads/pipelines cut SW-NE only ~30m NW of the perimeter in Panels 1 and 4.",
    },
    "CHT-MENA-2106": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_BASALT_OUTCROP",
        "note": "Diffuse pale silt depression bordered by natural dark basalt outcrop; zero masonry walls.",
    },
    "CHT-MENA-2107": {
        "status": "KILLED",
        "category": "MODERN_GRADED_ROAD_EMBANKMENT",
        "note": "Massive straight modern graded road/berm/pipeline embankment cutting SW-NE right through the crosshair, lined with desert scrub.",
    },
    "CHT-MENA-2108": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_GRAZED_BY_MODERN_TRACK",
        "note": "Strict red-team kill: real prehistoric 3-cell basalt dry-stone enclosure (~35x30m) in Azraq East, but N-S modern vehicle tracks run directly past and graze the eastern perimeter in Panels 1 and 2.",
    },
    "CHT-MENA-2109": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACK",
        "note": "Diffuse pale silt/basalt margin with low relief (6.3 cm) and a thin diagonal modern vehicle track crossing the lower half.",
    },
    "CHT-MENA-2110": {
        "status": "KILLED",
        "category": "REAL_STRUCTURE_ADJACENT_TO_MODERN_ROAD",
        "note": "Strict red-team kill: genuine prehistoric basalt dry-stone multi-cell enclosure chain (~100x50m), but a wide bright straight modern graded road runs N-S only ~25-30m west of the complex.",
    },
    "CHT-MENA-2111": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN_AND_WADI",
        "note": "Natural dendritic pale silt blowout/wadi pan bordered by dark basalt cobbles; zero masonry walls.",
    },
    "CHT-MENA-2112": {
        "status": "KILLED",
        "category": "NATURAL_WADI_SCARP_AND_OUTCROP",
        "note": "Eroded natural rocky bank along pale silt fan edge east of Wadi Qattafi road; zero closed dry-stone enclosure walls.",
    },
    "CHT-MENA-2113": {
        "status": "KILLED",
        "category": "SILT_BLOWOUT_AND_MODERN_TRACKS",
        "note": "Bright pale silt depression/blowout with radiating modern vehicle tracks converging at the center.",
    },
    "CHT-MENA-2114": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_SCRUB",
        "note": "Incised N-S dry sandy wadi channel lined with dark green desert shrubs/trees; zero masonry.",
    },
    "CHT-MENA-2115": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Multi-Cell Basalt Stone Enclosure",
        "length_m": 36.0,
        "width_m": 26.0,
        "note": "Compact pristine prehistoric basalt dry-stone multi-cell enclosure (36x26m interlocking cluster of 3-4 sharp pale-floored circular/ovoid chambers ringed by thick dark basalt walls) on an isolated basalt rise in Wadi Qattafi SW. Natural-color Panel 4 confirms zero modern roads, vehicle tracks, corrals, or fences anywhere in the 260m frame. SNR=10.18σ, sym=0.64, relief=11.5cm.",
    },
    "CHT-MENA-2116": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_PATCH",
        "note": "Curving modern double-track vehicle road cutting directly beside a diffuse pale silt patch.",
    },
    "CHT-MENA-2117": {
        "status": "KILLED",
        "category": "DESERT_SCRUB_AND_MODERN_TRACK",
        "note": "Natural pale silt pan dotted with dark desert shrubs/bushes with a straight modern vehicle track just west.",
    },
    "CHT-MENA-2118": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CUTTING_OUTCROP",
        "note": "Crisp curved modern double-track vehicle road cutting diagonally through the center of a dark basalt rise.",
    },
    "CHT-MENA-2119": {
        "status": "KILLED",
        "category": "LINEAR_BERM_OR_SHADOWED_TRACK",
        "note": "Sinuous shadowed linear earthwork/berm/pipeline running N-S across pale silt plain (continuation of same linear feature as 2104).",
    },
    "CHT-MENA-2120": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_WADI",
        "note": "Straight NW-SE modern track/ditch cutting diagonally across dry wadi and basalt at crosshair (unrelated small enclosure sits ~120m NW at frame corner).",
    },
    "CHT-MENA-2121": {
        "status": "KILLED",
        "category": "CISTERN_OR_RESERVOIR_WITH_TRACK",
        "note": "Dark oval shadowed pit/reservoir along dry sandy wadi bed ringed by a curved modern track with modern dark structure/shed ~40m south.",
    },
    "CHT-MENA-2122": {
        "status": "KILLED",
        "category": "NATURAL_LEDGE_AND_MODERN_TRACKS",
        "note": "Natural arcuate rock ledge/silt margin with curved modern vehicle tracks skirting its southern edge.",
    },
    "CHT-MENA-2123": {
        "status": "KILLED",
        "category": "MODERN_AGRICULTURAL_COMPOUND",
        "note": "Modern farm building, straight orchard rows, and graded road immediately east of spoil/mound piles.",
    },
    "CHT-MENA-2124": {
        "status": "KILLED",
        "category": "MODERN_CANAL_OR_ROAD_EMBANKMENT",
        "note": "Straight modern asphalt/canal/berm embankment cutting NW-SE through desert scrub and spoil piles.",
    },
    "CHT-MENA-2125": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL_AND_SCRUB",
        "note": "Forking dry sandy wadi channel densely lined with dark green desert shrubs/trees.",
    },
    "CHT-MENA-2126": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_MARGIN",
        "note": "Bright pale silt margin meeting straight modern vehicle tracks/berms running NNE-SSW immediately west.",
    },
    "CHT-MENA-2127": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_AND_SCRUB",
        "note": "Natural rocky slope with scattered dark shrubs above flat pale silt plain (relief=6.1 cm); zero masonry.",
    },
    "CHT-MENA-2128": {
        "status": "KILLED",
        "category": "MODERN_CANAL_OR_ROAD_EMBANKMENT",
        "note": "Massive straight modern embankment/canal/road cutting NW-SE beside the crosshair (same feature as 2124).",
    },
    "CHT-MENA-2129": {
        "status": "KILLED",
        "category": "NATURAL_WADI_FLOODPLAIN_AND_SCRUB",
        "note": "Braided dry sandy wadi floodplain densely dotted with dark desert shrubs/trees.",
    },
    "CHT-MENA-2130": {
        "status": "KILLED",
        "category": "NATURAL_DRAINAGE_SCARP",
        "note": "Natural sinuous dark rocky drainage scarp/pale silt depression running NW-SE; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-2131": {
        "status": "KILLED",
        "category": "DIFFUSE_SILT_CHANNEL_AND_TRACK",
        "note": "Low-relief (5.2 cm) diffuse pale silt drainage channel crossed by a faint straight NW-SE modern track.",
    },
    "CHT-MENA-2132": {
        "status": "KILLED",
        "category": "NATURAL_PLAYA_SILT_EDGE",
        "note": "Natural V-shaped bright playa silt pan edge bordered by dark basalt slopes; zero anthropogenic masonry walls.",
    },
    "CHT-MENA-2133": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_LOW_RELIEF",
        "note": "Low-relief (4.0 cm) irregular dark basalt cobble/outcrop patch on pale silt with parallel modern tracks in SE corner.",
    },
    "CHT-MENA-2134": {
        "status": "KILLED",
        "category": "BASALT_SCRUB_MOUNDS_ON_SILT",
        "note": "Two diffuse dark basalt/scrub mounds surrounded by pale windblown silt; zero coherent dry-stone walls.",
    },
    "CHT-MENA-2135": {
        "status": "KILLED",
        "category": "NATURAL_BADLANDS_AND_SCRUB",
        "note": "Eroded limestone/basalt badlands hillside dotted with dark desert shrubs; zero masonry.",
    },
    "CHT-MENA-2136": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING_CENTER",
        "note": "Crisp bright straight modern double-track vehicle road cutting diagonally SW-NE directly through the crosshair.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 98, f"Expected 98 existing discoveries, got {len(existing_list)}"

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
        "corridor": "Harrat al-Sham South & West (Wadi Qattafi SW, Azraq East, Jabal Qurma West/East, South Harrah Plains)",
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
