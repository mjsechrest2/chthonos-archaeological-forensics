"""Apply 100% visual Red-Team verdicts for MENA Wave 30A (CHT-MENA-3601..3636),
write data/processed/v52_mena_wave30a_verdicts.json, update candidates JSON/CSV,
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

from src.sweeps.v52_mena_wave30a_sweep import (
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

OUT_VERDICTS_JSON = DATA_DIR / "v52_mena_wave30a_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3601": {
        "status": "KILLED",
        "category": "NATURAL_SILT_PAN_AND_BASALT_EDGE",
        "note": "Strict red-team kill: Panel 4 raw Esri confirms a natural bright sandy silt pan/drift bordering a dark basalt flow edge (Wadi Rajil East Core 13), with zero crisp stacked dry-stone walls and a curving vehicle track across the SE corner.",
    },
    "CHT-MENA-3602": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHRUB_POCKMARKS_OFF_CENTER",
        "note": "Strict red-team kill: dense scattered dark basalt/shrub cobble pockmarks across pale silt (Wadi Rajil North Core 22); crosshair falls on a bare silt gap with no crisp coherent stacked dry-stone enclosure complex centered in Panel 4.",
    },
    "CHT-MENA-3603": {
        "status": "KILLED",
        "category": "NATURAL_DARK_BASALT_BLOB_OR_ARTIFACT",
        "note": "Large smooth dark amorphous patch/basalt island inside a pale qa/pan (Wadi Rajil North Core 27); zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3604": {
        "status": "KILLED",
        "category": "MODERN_BERM_OR_EMPLACEMENT",
        "note": "Strict red-team kill: sharp rectangular modern bulldozed earthen berm/pit/military emplacement (~35x30m) directly adjacent to a straight modern graded road/embankment on its SE edge in Panel 1 and Panel 4 (Far East Basalt Core 50).",
    },
    "CHT-MENA-3605": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Natural diagonal dark basalt ridge/scarp on pale silt (Far East Basalt Core 20); zero dry-stone walls.",
    },
    "CHT-MENA-3606": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright white amorphous natural pale silt/caliche patch inside dark basalt (NE Harrat Basalt 09); zero dry-stone walls.",
    },
    "CHT-MENA-3607": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Diffuse natural dark basalt cobble and shrub mottling on pale silt (Far East Basalt Core 05); zero dry-stone walls.",
    },
    "CHT-MENA-3608": {
        "status": "KILLED",
        "category": "MODERN_ROAD_PROXIMITY",
        "note": "Dark basalt patch crossed directly by a bright orange straight modern graded road (Wadi Rajil North Core 02); zero dry-stone walls.",
    },
    "CHT-MENA-3609": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_STREAKS",
        "note": "Diffuse diagonal natural basalt/silt streaks and shrub mottling (Far East Basalt Core 25); zero dry-stone walls.",
    },
    "CHT-MENA-3610": {
        "status": "KILLED",
        "category": "NATURAL_SILT_CHANNEL",
        "note": "Broad bright vertical pale silt pan/channel between dark basalt outcrops (Wadi Rajil East Core 13); zero dry-stone walls.",
    },
    "CHT-MENA-3611": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_AND_TRACKS",
        "note": "Irregular mottled basalt outcrop flanked by straight vertical modern tracks along the east edge (Wadi Rajil North Core 02); zero dry-stone walls.",
    },
    "CHT-MENA-3612": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGES",
        "note": "Natural parallel dark basalt ridges and pale silt striations (Far East Basalt Core 45); zero dry-stone walls.",
    },
    "CHT-MENA-3613": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BANDS",
        "note": "Natural horizontal dark basalt and pale silt striations (Far East Basalt Core 25); zero dry-stone walls.",
    },
    "CHT-MENA-3614": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Diffuse irregular pale silt pockets and dark basalt mottling (Far East Basalt Core 20); zero dry-stone walls.",
    },
    "CHT-MENA-3615": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Circular Ring Enclosure",
        "length_m": 20.0,
        "width_m": 17.0,
        "note": "Museum-grade prehistoric basalt circular/oval dry-stone ring enclosure dead-on crosshair (~20x17m): ultra-crisp thick stacked dark basalt ring wall enclosing a bright pale sandy cleared interior, perched directly on the NW margin of a pale sandy qa/pan (~110x55m). Clean Sentinel-1 SAR VV backscatter contrast, relief=19.2cm, zero modern roads, vehicle tracks, or buildings in Panel 1 or Panel 4.",
    },
    "CHT-MENA-3616": {
        "status": "KILLED",
        "category": "NATURAL_QA_MARGIN_AND_ROAD",
        "note": "Dark basalt patch bordering a straight pale road/qa margin (Far East Basalt Core 40); zero dry-stone walls.",
    },
    "CHT-MENA-3617": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright triangular natural pale silt/caliche patch in mottled basalt (NE Harrat Basalt 29); zero dry-stone walls.",
    },
    "CHT-MENA-3618": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Diffuse natural dark basalt ridge/mottling on pale silt (Wadi Rajil Core 06); zero coherent dry-stone walls.",
    },
    "CHT-MENA-3619": {
        "status": "KILLED",
        "category": "MODERN_ROAD_PROXIMITY",
        "note": "Dark basalt patches directly adjacent to a bright orange modern graded road crossing the SE corner (Wadi Rajil North Core 27); zero dry-stone walls.",
    },
    "CHT-MENA-3620": {
        "status": "KILLED",
        "category": "NATURAL_ROCKY_SLOPE",
        "note": "Natural bright rocky/silt slope bordering dark basalt (NE Harrat Basalt 14); zero dry-stone walls.",
    },
    "CHT-MENA-3621": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural dark dendritic wadi drainage channel cutting across pale silt (NE Harrat Basalt 34); zero dry-stone walls.",
    },
    "CHT-MENA-3622": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright white irregular natural silt blowout near bottom edge (NE Harrat Basalt 44); zero dry-stone walls.",
    },
    "CHT-MENA-3623": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural curving dark basalt flow edge beside a bright silt pocket (NE Harrat Basalt 39); zero dry-stone walls.",
    },
    "CHT-MENA-3624": {
        "status": "KILLED",
        "category": "NATURAL_WADI_CHANNEL",
        "note": "Natural dark dendritic wadi drainage crack across pale silt (NE Harrat Basalt 34); zero dry-stone walls.",
    },
    "CHT-MENA-3625": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_SHRUB_FIELD",
        "note": "Noisy natural dark basalt and shrub mottling (Wadi Rajil Core 16); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-3626": {
        "status": "KILLED",
        "category": "NATURAL_QA_MARGIN_AND_TRACKS",
        "note": "Natural bright qa/escarpment margin flanked by curving tracks on SE edge (NE Harrat Basalt 44); zero dry-stone walls.",
    },
    "CHT-MENA-3627": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_BANDS",
        "note": "Natural parallel SW-NE dark basalt and pale silt striations (Far East Basalt Core 25); zero dry-stone walls.",
    },
    "CHT-MENA-3628": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Strict red-team kill: Panel 4 raw Esri confirms pure diffuse natural dark basalt cobble/outcrop mottling on brown silt (Wadi Rajil Core 11); zero crisp stacked dry-stone enclosure walls.",
    },
    "CHT-MENA-3629": {
        "status": "KILLED",
        "category": "MODERN_TRACK_PROXIMITY",
        "note": "Bright pale silt patch with straight vertical modern vehicle tracks passing directly over its east side (Wadi Rajil East Core 08); zero dry-stone walls.",
    },
    "CHT-MENA-3630": {
        "status": "KILLED",
        "category": "NATURAL_SILT_POCKETS_AND_TRACK",
        "note": "Bright irregular pale silt pockets in dark basalt crossed by a straight diagonal modern track (NE Harrat Basalt 14); zero dry-stone walls.",
    },
    "CHT-MENA-3631": {
        "status": "KILLED",
        "category": "MODERN_ROAD_PROXIMITY",
        "note": "Dark basalt streak adjacent to a bright orange modern graded road crossing the NW corner (Wadi Rajil North Core 32); zero dry-stone walls.",
    },
    "CHT-MENA-3632": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "IRONCLAD_SURVIVOR",
        "morphology": "Prehistoric Basalt Terrace Multi-Cell Honeycomb Settlement Complex",
        "length_m": 78.0,
        "width_m": 36.0,
        "note": "Crown-jewel museum-grade prehistoric basalt terrace multi-cell honeycomb enclosure complex dead-on crosshair (~78x36m overall): ~10-14 crisp interlocking circular/polygonal stacked dark dry-stone chambers with bright pale sandy cleared interiors perched along the western basalt terrace bank overlooking a broad curving sandy Wadi Rajil channel (with a separate companion honeycomb cluster visible ~110m E on the opposite bank in Panel 1). Faint sandy wadi-floor meander track stays ~35-45m east away from the terrace walls; zero modern buildings, graded roads, or pipelines in Panel 1 or Panel 4; relief=12.3cm.",
    },
    "CHT-MENA-3633": {
        "status": "KILLED",
        "category": "MODERN_ROAD_ARTIFACT",
        "note": "Bright orange modern graded road and striped optical artifact across pale silt (Wadi Rajil North Core 32); zero dry-stone walls.",
    },
    "CHT-MENA-3634": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_MOTTLING",
        "note": "Diffuse mottled pale silt and dark basalt ground (Wadi Rajil East Core 48); zero coherent dry-stone enclosure walls.",
    },
    "CHT-MENA-3635": {
        "status": "KILLED",
        "category": "MODERN_CORRAL_AND_TRACKS",
        "note": "Crisp bright square modern concrete/berm corral (~25x25m) with prominent curving double modern vehicle tracks wrapping directly around its south wall (Wadi Rajil East Core 08).",
    },
    "CHT-MENA-3636": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Bright vertical natural pale silt/caliche patch in dark basalt (Wadi Rajil East Core 43); zero dry-stone walls.",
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
        assert _in_partition(float(c["lat"]), float(c["lon"])), f"{cid} outside Wave 30A partition!"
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
