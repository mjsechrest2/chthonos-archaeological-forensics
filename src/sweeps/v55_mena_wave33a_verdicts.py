"""Apply 100% visual Red-Team verdicts for MENA Wave 33A (CHT-MENA-4201..4236),
write data/processed/v55_mena_wave33a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v55_mena_wave33a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v55_mena_wave33a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-4201": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Irregular scattered dark basalt cobbles and mottling on pale silt (Far East Basalt Core 50); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4202": {
        "status": "KILLED",
        "category": "NATURAL_WADI_EDGE",
        "note": "Curving natural basalt-silt margin and orange/tan eroded sediment edge (Far East Basalt Core 25); zero dry-stone walls.",
    },
    "CHT-MENA-4203": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Irregular cross-shaped dark basalt scree/outcrop on pale silt (Far East Basalt Core 45); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4204": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_FAINT_TRAILS",
        "note": "Full-plate check kills: Panel 4 raw Esri shows diffuse basalt plateau mottling with faint desert trails crossing SW-NE and scattered pale spots; no crisp stacked dry-stone monument dead-on crosshair (Wadi Rajil Core 01).",
    },
    "CHT-MENA-4205": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Elongated natural bright pale silt/caliche blowout on dark basalt (Wadi Rajil East Core 58); zero dry-stone walls.",
    },
    "CHT-MENA-4206": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Full-plate check kills: Panel 4 raw Esri reveals a smooth flat oval natural pale silt/qa blowout with eroded rim, not stacked prehistoric dry-stone masonry (Far East Basalt Core 10).",
    },
    "CHT-MENA-4207": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING_AND_TRAIL",
        "note": "Full-plate check kills: irregular diffuse basalt/silt mottling with a curving faint desert trail skirting NE/E; lacks crisp coherent dry-stone enclosure walls on crosshair (Wadi Rajil Core 06).",
    },
    "CHT-MENA-4208": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Noisy mottled dark basalt cobbles and pale silt pockets (NE Harrat Basalt 54); zero coherent enclosure walls.",
    },
    "CHT-MENA-4209": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Ruler-straight diagonal modern graded road/track cutting across top of frame above natural dark basalt margin (Far East Basalt Core 20).",
    },
    "CHT-MENA-4210": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_SILT_POCKET",
        "note": "Full-plate check kills: irregular wind-scoured pale silt pocket swirling around a dark basalt mound (Wadi Rajil Core 56); lacks crisp stacked dry-stone masonry geometry.",
    },
    "CHT-MENA-4211": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_BLOWOUT",
        "note": "Strong vertical/diagonal modern tire tracks cutting across a bright silt blowout (Wadi Rajil East Core 18).",
    },
    "CHT-MENA-4212": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Blurry orange/brown basalt with an irregular bright pale silt patch (NE Harrat Basalt 44); zero dry-stone walls.",
    },
    "CHT-MENA-4213": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Smooth natural dark basalt flow margin bordering a bright pale silt lobe (Far East Basalt Core 15); zero dry-stone walls.",
    },
    "CHT-MENA-4214": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STREAKS",
        "note": "Broken irregular dark basalt patches/streaks on pale silt (Far East Basalt Core 25); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4215": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE_AND_TRACK",
        "note": "Natural dark basalt scree edge bordering pale silt with faint straight tracks to the north (Far East Basalt Core 40).",
    },
    "CHT-MENA-4216": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Full-plate check kills: Panel 4 raw Esri shows two irregular dark basalt outcrop/erosion lobes beside a pale marl depression with a straight dark track SW-NE to the west (Far East Basalt Core 05); not stacked dry-stone walls.",
    },
    "CHT-MENA-4217": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Irregular cross-shaped dark basalt ridge and mottling (NE Harrat Basalt 04); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4218": {
        "status": "KILLED",
        "category": "NATURAL_SILT_TERRACE_AMBIGUOUS",
        "note": "Full-plate check kills: pale silt terrace beside a braided wadi channel to the east with only a faint low-contrast ~12m ring/scatter on crosshair (Wadi Rajil Core 21); insufficient structural clarity.",
    },
    "CHT-MENA-4219": {
        "status": "KILLED",
        "category": "MODERN_TRACKS_AND_BASALT",
        "note": "Full-plate check kills: straight unpaved desert tracks converge across dark basalt near a small rock tumble beside pale silt pockets (Wadi Rajil Core 06); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4220": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Curving natural pale silt/wadi channel bordered by dark basalt (Wadi Rajil North Core 07); zero dry-stone walls.",
    },
    "CHT-MENA-4221": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Strong ruler-straight diagonal modern road/track bundle and bright specular glare/blowout (Wadi Rajil East Core 13).",
    },
    "CHT-MENA-4222": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Desert Kite & Guiding-Wall Enclosure Complex",
        "length_m": 75.0,
        "width_m": 45.0,
        "note": "Museum-grade prehistoric Harrat al-Sham basalt desert kite / guiding-wall enclosure complex dead-on crosshair (~75x45m overall, Wadi Rajil Core 36): crisp circular/sub-circular stacked basalt head chamber (~22m across) with bright pale cleared sandy floor/rim and two sharp converging/radiating guiding walls extending NE (~75m+) and SE (~55m+) plus secondary curving wall arcs to the NW-SW. Panel 4 raw Esri confirms zero modern asphalt roads, buildings, or pipelines; undisturbed basalt plateau (~180m south of distinct ring enclosure CHT-MENA-4227). Relief=21.7cm, SNR=8.87σ, SYM=0.77.",
    },
    "CHT-MENA-4223": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Scattered dark basalt boulders on bright pale silt (Far East Basalt Core 50); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-4224": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Curving natural orange/white eroded sediment band/wadi channel (Far East Basalt Core 55); zero dry-stone walls.",
    },
    "CHT-MENA-4225": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Smooth natural pale silt bordered by dark basalt rubble (Far East Basalt Core 05); zero dry-stone walls.",
    },
    "CHT-MENA-4226": {
        "status": "KILLED",
        "category": "BLURRY_STRIPED_ARTIFACT",
        "note": "Low-resolution blurry patch with vertical linear striping artifacts / tracks (Wadi Rajil East Core 48); zero dry-stone walls.",
    },
    "CHT-MENA-4227": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Circular Ring Enclosure / Wheel",
        "length_m": 22.0,
        "width_m": 20.0,
        "note": "Museum-grade standalone prehistoric Harrat al-Sham basalt circular ring enclosure/wheel dead-on crosshair (~22x20m, Wadi Rajil Core 36): ultra-crisp circular stacked dark basalt perimeter with bright pale stone-cleared rim/ring and dark central core. Panel 4 raw Esri confirms zero modern paved roads, buildings, or pipelines; only a faint narrow curving unpaved trail passes ~40m north (~180m north of distinct desert kite complex CHT-MENA-4222). Relief=17.6cm, SNR=8.47σ, SYM=0.85.",
    },
    "CHT-MENA-4228": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Natural dark basalt mottling beside pale silt streaks (Far East Basalt Core 55); zero dry-stone walls.",
    },
    "CHT-MENA-4229": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BOULDERS",
        "note": "Dense noisy dark basalt boulder field (NE Harrat Basalt 34); zero coherent enclosure walls.",
    },
    "CHT-MENA-4230": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Dense natural dark basalt cobble mottling (NE Harrat Basalt 19); zero coherent dry-stone walls.",
    },
    "CHT-MENA-4231": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Diffuse mottled dark basalt and pale silt (NE Harrat Basalt 29); zero dry-stone walls.",
    },
    "CHT-MENA-4232": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Irregular natural dark basalt patch on smooth bright pale silt (Far East Basalt Core 25); zero dry-stone walls.",
    },
    "CHT-MENA-4233": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_BASALT",
        "note": "Fuzzy orange/white eroded sediment and mottled dark basalt (NE Harrat Basalt 44); zero dry-stone walls.",
    },
    "CHT-MENA-4234": {
        "status": "KILLED",
        "category": "MODERN_ROAD_OR_PIPELINE",
        "note": "Ruler-straight diagonal modern graded road/track cutting directly across crosshair (NE Harrat Basalt 39).",
    },
    "CHT-MENA-4235": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural vertical dark basalt/scree edge next to smooth grey silt (Far East Basalt Core 15); zero dry-stone walls.",
    },
    "CHT-MENA-4236": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_OFF_CENTER",
        "note": "Full-plate check kills: crosshair lands on dark basalt margin just east of a bright natural oval pale silt blowout (~35m), off-center with zero crisp stacked stone enclosure walls (Wadi Rajil Core 01).",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 33A partition!"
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
        "corridor": "Harrat al-Sham Wadi Rajil Core & Far-East Basalt (Wadi Rajil Core, Wadi Rajil North Core, Wadi Rajil East Core, NE Harrat Basalt, Far East Basalt Core)",
        "spatial_partition": "lat >= 32.30 AND lon >= 37.20",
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
