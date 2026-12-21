"""Apply 100% visual Red-Team verdicts for MENA Wave 41B (CHT-MENA-5901..5936),
re-render surviving Tier-1 plates with emerald IRONCLAD_SURVIVOR banner, write
data/processed/v63_mena_wave41b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v63_mena_wave41b_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v63_mena_wave41b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-5901": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_AND_TRACK",
        "note": "Parallel curved dark basalt ridges and pale linear track/wadi channel; zero coherent stacked dry-stone masonry enclosure.",
    },
    "CHT-MENA-5902": {
        "status": "KILLED",
        "category": "LOWRES_GLARE_MOSAIC",
        "note": "Bright white rectangular pad/glare inside blurry chromatic mosaic; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-5903": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SCARP_AND_WADI",
        "note": "Dark basalt scarp edge bordering pale wadi drainage lines; zero coherent dry-stone enclosure.",
    },
    "CHT-MENA-5904": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP_AND_HIGHWAY",
        "note": "Inspected full 6-panel plate: irregular dark basalt outcrop/boulder mass (not a walled enclosure) ~65m west of a major straight N-S modern graded dirt highway. Note: a circular ring earthwork sits ~95m SE right beside the highway, off-center.",
    },
    "CHT-MENA-5905": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SCRUB_ARC",
        "note": "Irregular sparse arc of dark basalt boulders/scrub on pale ground; zero coherent coursed dry-stone walls.",
    },
    "CHT-MENA-5906": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_HEADLAND",
        "note": "Inspected full 6-panel plate: classic natural dark basalt headland/flow lobe jutting east into a pale silt pan; dark knob at tip lacks hollow courtyard or coursed dry-stone wall.",
    },
    "CHT-MENA-5907": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE_AND_TRACK",
        "note": "Noisy chromatic basalt texture with bright straight track along bottom margin; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5908": {
        "status": "KILLED",
        "category": "MODERN_RECTANGULAR_PAD_OR_GLARE",
        "note": "Bright white rectangular modern pad/glare spot on blurry silt flat; zero ancient dry-stone masonry.",
    },
    "CHT-MENA-5909": {
        "status": "KILLED",
        "category": "MODERN_ROAD_PROXIMITY",
        "note": "Irregular dark basalt mound/scatter sitting immediately south of a wide curved modern graded dirt road/track.",
    },
    "CHT-MENA-5910": {
        "status": "KILLED",
        "category": "MODERN_TRACK_OR_PIPELINE",
        "note": "Crisp straight diagonal modern tracks/pipelines crossing frame across noisy basalt.",
    },
    "CHT-MENA-5911": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_AND_AMBIGUOUS_MOUND",
        "note": "Inspected full 6-panel plate: rough crescentic dark boulder heap with uncertain interior sitting ~60m west of a major straight N-S modern graded dirt highway/road; fails Ironclad clarity and isolation bar.",
    },
    "CHT-MENA-5912": {
        "status": "KILLED",
        "category": "MODERN_VEHICLE_TRACK_HUB",
        "note": "Bright white silt spot with radiating modern vehicle tracks crossing frame.",
    },
    "CHT-MENA-5913": {
        "status": "KILLED",
        "category": "MODERN_CORRIDOR_OR_PIPELINE",
        "note": "Multiple straight parallel modern tracks/fences/pipeline corridors bisecting frame.",
    },
    "CHT-MENA-5914": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_EDGE",
        "note": "Irregular dark basalt boulder scatter and ridge edge on pale silt; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5915": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Chromatic red-cyan pixelated basalt noise mosaic; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5916": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_ROADSIDE_EARTHWORK",
        "note": "Inspected full 6-panel plate: mound/borrow feature sits immediately south (<15m) of a major straight E-W modern graded highway/pipeline corridor with dense modern vehicle tracks curving around its base.",
    },
    "CHT-MENA-5917": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_LOBES",
        "note": "Blurry natural dark basalt lobes on bright white silt flat; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-5918": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 32.0,
        "width_m": 28.0,
        "note": "Inspected full 6-panel plate: dead-center textbook multi-celled stacked-basalt dry-stone enclosure comprising 4 contiguous sub-circular/oval dark stone-walled chambers (~32m N-S x 28m E-W outer compound, relief 14.4 cm, SNR 10.06σ, sym/ortho 0.79) perched on the edge of a dark basalt terrace overlooking a pale silt flat. A smaller satellite enclosure sits ~95m SSW in Panels 1 & 4. Corroborated cleanly in true-color Esri World Imagery (Panel 4) with zero modern roads, tracks, pipelines, or rectangular corrals anywhere near the masonry. Detector template preserved (18.0m).",
    },
    "CHT-MENA-5919": {
        "status": "KILLED",
        "category": "NATURAL_WADI_OR_TRACK",
        "note": "Chromatic reddish curved track/wadi channel across dark basalt; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5920": {
        "status": "KILLED",
        "category": "LOWRES_SILT_EDGE_AND_TRACK",
        "note": "Blurry silt/basalt margin with faint straight diagonal track; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-5921": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_NOISE_AND_TRACK",
        "note": "Noisy chromatic basalt scatter with faint diagonal track; zero coherent dry-stone walls.",
    },
    "CHT-MENA-5922": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Straight modern graded road/berm/pipeline cutting SW-NE across frame.",
    },
    "CHT-MENA-5923": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_HEADLAND",
        "note": "Inspected full 6-panel plate: natural dark basalt headland/flow lobe projecting east into a pale silt pan; zero hollow walled enclosure at crosshair (two tiny ring cairns sit ~40m NE/ENE, off-center).",
    },
    "CHT-MENA-5924": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Wide straight modern graded road/berm bisecting frame.",
    },
    "CHT-MENA-5925": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_ROADSIDE_EARTHWORK",
        "note": "Same modern highway/pipeline roadside earthwork zone as CHT-MENA-5916; sits immediately south of major straight E-W graded highway.",
    },
    "CHT-MENA-5926": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "OVAL_PARTITIONED_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 30.0,
        "width_m": 20.0,
        "note": "Inspected full 6-panel plate: dead-center razor-sharp oval stacked-basalt double-walled/partitioned stone enclosure (~30m N-S x 20m E-W outer dark basalt stone wall enclosing a bright pale courtyard with internal cross-wall/sub-chamber, relief 16.2 cm, SNR 9.77σ, sym/ortho 0.78) set cleanly within a basalt ridge. Corroborated cleanly in true-color Esri World Imagery (Panel 4) with zero modern roads, tracks, pipelines, or rectangular corrals anywhere in frame. Detector template preserved (28.0m).",
    },
    "CHT-MENA-5927": {
        "status": "KILLED",
        "category": "NATURAL_SILT_POCKETS_AND_BOULDERS",
        "note": "Bright pale silt pockets dotted with dark basalt boulders/scrub; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5928": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_HEADLAND",
        "note": "Blurry dark basalt headland/edge on pale silt pan; zero resolvable dry-stone walls.",
    },
    "CHT-MENA-5929": {
        "status": "KILLED",
        "category": "NATURAL_SILT_POCKETS_AND_BASALT_NOISE",
        "note": "Inspected full 6-panel plate: irregular pale silt pockets and dark basalt boulder ridges in Panel 4; zero resolvable coursed dry-stone masonry walls or coherent closed ring/enclosure.",
    },
    "CHT-MENA-5930": {
        "status": "KILLED",
        "category": "NATURAL_WADI_RIDGES_AND_TRACKS",
        "note": "Linear basalt/wadi ridges with vertical vehicle tracks; zero coherent dry-stone enclosure.",
    },
    "CHT-MENA-5931": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Chaotic chromatic pixelated basalt noise; zero coherent stacked dry-stone masonry.",
    },
    "CHT-MENA-5932": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SCARP_EDGE",
        "note": "Straight vertical natural basalt scarp edge meeting pale silt flat; zero walled enclosure.",
    },
    "CHT-MENA-5933": {
        "status": "KILLED",
        "category": "LOWRES_CHROMATIC_SPOT",
        "note": "Blurry low-resolution chromatic spot; zero resolvable dry-stone masonry.",
    },
    "CHT-MENA-5934": {
        "status": "KILLED",
        "category": "LOWRES_BASALT_NOISE",
        "note": "Noisy chromatic basalt/scrub mosaic with thin linear lines; zero coherent dry-stone masonry.",
    },
    "CHT-MENA-5935": {
        "status": "KILLED",
        "category": "NATURAL_BOULDER_SCATTER",
        "note": "Scattered dark basalt boulders on pale silt flat; zero coherent coursed dry-stone walls.",
    },
    "CHT-MENA-5936": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE_AND_TRACK",
        "note": "Straight parallel diagonal basalt ridge and pale linear track; zero coherent dry-stone enclosure.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 248, f"Expected 248 existing discoveries, got {len(existing_list)}"

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        assert cid in VERDICT_MAP, f"Missing verdict for {cid}"
        assert (MIN_LAT <= c["lat"] < MAX_LAT) and (c["lon"] >= MIN_LON), f"{cid} outside partition!"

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
        "corridor": "Harrat al-Sham East Wisad Pools & Qattafi Basalt Core (Wisad Pools East Core, North Wadi Qattafi East, Central Wadi Qattafi East, Qattafi Basalt South-East, Wisad Far-East Margin)",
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
