"""Apply 100% visual Red-Team verdicts for MENA Wave 27B (CHT-MENA-3101..3136),
re-render surviving Tier-1 plates with emerald banner, write
data/processed/v49_mena_wave27b_verdicts.json, and update candidates JSON/CSV.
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

from src.sweeps.v49_mena_wave27b_sweep import (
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
    PLATES_DIR,
    WAVE_TAG,
)
from src.core.registry_vetting import haversine_m
from src.vetting.plate_generator import render_candidate_plate

OUT_VERDICTS_JSON = DATA_DIR / "v49_mena_wave27b_verdicts.json"

VERDICT_MAP: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-3101": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "DESERT_KITE_RING_AND_WALLS",
        "morphology": "desert_kite",
        "length_m": 18.0,
        "width_m": 16.0,
        "note": "Crisp circular dry-stone basalt hide/cell ring (~18x16m at crosshair) with two long straight converging stone guide walls extending ENE (>120m) and NNW (>90m) across a cleared dark basalt enclosure, immediately SE of a multi-celled honeycomb stone corral cluster in the NW quadrant; zero modern tracks or structures.",
    },
    "CHT-MENA-3102": {
        "status": "KILLED",
        "category": "AMBIGUOUS_PITS_AND_SCRUB",
        "note": "Cluster of dark rounded shadows/pits surrounded by bright pale spoil mounds lining a mudflat edge; lacks coherent stacked dry-stone masonry enclosure walls.",
    },
    "CHT-MENA-3103": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "DOUBLE_RING_BASALT_ENCLOSURE",
        "morphology": "arid_stone_enclosure",
        "length_m": 30.0,
        "width_m": 22.0,
        "note": "Textbook double-chambered figure-8 dry-stone basalt enclosure (~30m N-S x 22m E-W; lower rounded chamber ~18m, upper chamber ~13m) perched cleanly on pale silt overlooking a dark basalt promontory; thick intact stone perimeter walls, zero modern disturbance.",
    },
    "CHT-MENA-3104": {
        "status": "KILLED",
        "category": "AMBIGUOUS_LINEAR_FEATURE",
        "note": "Possible small stone ring (~14m) along a winding high-contrast pale linear feature connecting NE toward a second ring, but pale linear signature is too ambiguous under strict Red-Team standards (potential worn track/bedrock fracture vs. kite wall).",
    },
    "CHT-MENA-3105": {
        "status": "KILLED",
        "category": "MODERN_EARTHEN_DAM_OR_BERM",
        "note": "Razor-straight dark earthen water-harvesting dam/retention embankment (~55m top wall + angled southern berm) projecting onto the pale mudflat/qa'a edge.",
    },
    "CHT-MENA-3106": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural dark rocky basalt flow edge meeting a pale sandy flat; zero coherent masonry walls.",
    },
    "CHT-MENA-3107": {
        "status": "KILLED",
        "category": "NATURAL_WADI_AND_BASALT_EDGE",
        "note": "Natural rocky basalt/silt slope bordering a pale sinuous wadi wash; zero coherent masonry walls.",
    },
    "CHT-MENA-3108": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_PATCHES",
        "note": "Diffuse bright pale silt/limestone patches crossed directly E-W by a razor-straight modern vehicle track, with a straight road ~100m south.",
    },
    "CHT-MENA-3109": {
        "status": "KILLED",
        "category": "MODERN_TRACK_JUNCTION",
        "note": "Unmistakable braided modern vehicle tracks converging at a bright pale silt patch/track junction.",
    },
    "CHT-MENA-3110": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "OVAL_BASALT_ENCLOSURE_WITH_CAIRN",
        "morphology": "arid_stone_enclosure",
        "length_m": 28.0,
        "width_m": 20.0,
        "note": "Textbook oval dry-stone basalt enclosure (~28m N-S x 20m E-W) with a dense circular cairn/turret (~8m) built into its southern apex, perched on the western edge of a smooth pale mudflat/qa'a; second smaller enclosure ~30m SW. Faint track only at extreme south edge (~120m away).",
    },
    "CHT-MENA-3111": {
        "status": "KILLED",
        "category": "OFF_CENTER_NATURAL_BANK",
        "note": "Crosshair lands on natural dark basalt rubble along a pale wadi bank edge (separate circular basalt enclosure sits ~45m S off-center).",
    },
    "CHT-MENA-3112": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_AND_ROAD",
        "note": "Diffuse bright pale oval silt/salt blowout (~25m) lacking stone masonry walls, with a razor-sharp curving modern road ~70m north.",
    },
    "CHT-MENA-3113": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Smooth bright pale natural silt/playa lobe bordered by branching sandy erosional rills; zero masonry.",
    },
    "CHT-MENA-3114": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTICELLULAR_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 65.0,
        "width_m": 60.0,
        "note": "Exceptional multi-cellular agglutinated dry-stone basalt enclosure complex (~65m E-W x 60m N-S overall; 10+ interlocking circular stone-walled cells 8-18m across inside a curvilinear courtyard perimeter) perched on a bluff overlooking a curving wadi bank SE; zero modern structures.",
    },
    "CHT-MENA-3115": {
        "status": "KILLED",
        "category": "NATURAL_DESERT_SCRUB_PLAIN",
        "note": "Natural desert scrub and sandy wash bands across a plain; zero masonry.",
    },
    "CHT-MENA-3116": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT",
        "note": "Natural curved silt/gravel pan and windblown sand ridge; zero dry-stone masonry walls.",
    },
    "CHT-MENA-3117": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural rocky basalt/sand ridges with scattered desert scrub; zero coherent masonry.",
    },
    "CHT-MENA-3118": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_EDGE",
        "note": "Natural rocky basalt promontory edge meeting a pale silt plain, with a crisp diagonal track NW; zero coherent walls.",
    },
    "CHT-MENA-3119": {
        "status": "KILLED",
        "category": "NATURAL_WADI_AND_OUTCROP",
        "note": "Bright pale sandy wadi channel cutting straight E-W with a diffuse eroded outcrop/spoil pile on its bank; zero crisp masonry walls.",
    },
    "CHT-MENA-3120": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "HONEYCOMB_BASALT_ENCLOSURE_COMPLEX",
        "morphology": "arid_stone_enclosure",
        "length_m": 48.0,
        "width_m": 40.0,
        "note": "Textbook multi-cellular honeycomb dry-stone basalt enclosure complex (~48m N-S x 40m E-W overall; 6-7 interlocking rounded polygonal stone-walled cells 8-16m across with bright cleared silt interiors) perched on a basalt bluff overlooking a wadi wash SE; zero modern structures.",
    },
    "CHT-MENA-3121": {
        "status": "KILLED",
        "category": "MODERN_TRACK_AND_SILT_MARGIN",
        "note": "Natural eroded sand/mudflat margin intersected by modern vehicle tracks running SE from the playa edge.",
    },
    "CHT-MENA-3122": {
        "status": "IRONCLAD_SURVIVOR",
        "category": "MULTILOBED_BASALT_ENCLOSURE_AND_RING",
        "morphology": "arid_stone_enclosure",
        "length_m": 55.0,
        "width_m": 42.0,
        "note": "Razor-sharp multi-lobed dry-stone basalt enclosure complex (~55m E-W x 42m N-S including detached satellite circular stone ring ~8m immediately west) with thick dark stacked-basalt walls forming a central spiral/double-chambered plan on flat basalt-silt plain; zero modern tracks or disturbance.",
    },
    "CHT-MENA-3123": {
        "status": "KILLED",
        "category": "OFF_CENTER_NATURAL_BLOWOUT",
        "note": "Crosshair lands on a smooth bright pale natural silt blowout rimmed by dark basalt rubble (separate heart-shaped enclosure sits ~90m NW off-center).",
    },
    "CHT-MENA-3124": {
        "status": "KILLED",
        "category": "AMBIGUOUS_RUBBLE_MOUND_OR_OUTCROP",
        "note": "Solid featureless dark basalt rubble mound (~22x20m) with no visible internal cell wall or ring opening; ambiguous collapsed cairn vs. natural basalt outcrop.",
    },
    "CHT-MENA-3125": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_RIDGE",
        "note": "Irregular dark basalt boulder/rock ridge bordering a pale sandy mudflat with narrow erosional rills; zero masonry enclosure walls.",
    },
    "CHT-MENA-3126": {
        "status": "KILLED",
        "category": "NATURAL_EROSIONAL_GULLIES",
        "note": "Classic natural dendritic erosional gullies / badlands fans; zero archaeological structure.",
    },
    "CHT-MENA-3127": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_AND_ROAD",
        "note": "Natural rocky basalt/silt pattern with a straight modern road/track passing NW.",
    },
    "CHT-MENA-3128": {
        "status": "KILLED",
        "category": "MODERN_TRACK_CROSSING",
        "note": "Unmistakable braided straight modern vehicle tracks cutting NW-SE directly through the crosshair.",
    },
    "CHT-MENA-3129": {
        "status": "KILLED",
        "category": "AMBIGUOUS_ISOLATED_MOUND_AND_TRACK",
        "note": "Single isolated small dark rounded bush/rock mound (~12m) on a bright pale mudflat next to a straight diagonal track; lacks coherent masonry walls.",
    },
    "CHT-MENA-3130": {
        "status": "KILLED",
        "category": "NATURAL_OUTCROP_AND_TRACKS",
        "note": "Solid featureless dark basalt rubble island/outcrop (~28x24m) in a pale mudflat next to straight modern vehicle tracks crossing above and SE.",
    },
    "CHT-MENA-3131": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Natural rocky basalt islands and pale sandy swales; zero coherent masonry walls.",
    },
    "CHT-MENA-3132": {
        "status": "KILLED",
        "category": "NATURAL_SILT_AND_SCRUB",
        "note": "Bright pale sandy silt/limestone patches dotted with dark desert shrubs/boulders and a thin straight track NW; zero dry-stone enclosure walls.",
    },
    "CHT-MENA-3133": {
        "status": "KILLED",
        "category": "MODERN_EARTHWORK_TRENCH_AND_TRACK",
        "note": "Straight parallel N-S modern bulldozer earth berms/excavated trench ridges crossed by a straight E-W track.",
    },
    "CHT-MENA-3134": {
        "status": "KILLED",
        "category": "NATURAL_SILT_BLOWOUT_AND_TRACK",
        "note": "Bright diffuse pale silt blowout (~35m) with no stone masonry walls and a straight modern track ~70m NW.",
    },
    "CHT-MENA-3135": {
        "status": "KILLED",
        "category": "MODERN_HIGHWAY_OR_PIPELINE",
        "note": "Unmistakable razor-straight modern graded highway/pipeline embankment cutting SW-NE straight through the crosshair.",
    },
    "CHT-MENA-3136": {
        "status": "KILLED",
        "category": "NATURAL_BASALT_OUTCROP",
        "note": "Irregular natural dark basalt boulder island (~25x16m) surrounded by smooth pale mudflat silt; zero masonry wall ring.",
    },
}


def main() -> None:
    cands = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    stats = json.loads(OUT_STATS_JSON.read_text(encoding="utf-8"))

    existing_raw = json.loads((DATA_DIR / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_list = existing_raw.get("candidates", existing_raw) if isinstance(existing_raw, dict) else existing_raw
    assert len(existing_list) == 140, f"Expected 140 existing discoveries, got {len(existing_list)}"

    verdicts: List[Dict[str, Any]] = []
    survivors: List[Dict[str, Any]] = []

    for c in cands:
        cid = c["candidate_id"]
        assert cid in VERDICT_MAP, f"Missing verdict for {cid}"
        assert (MIN_LAT <= c["lat"] < MAX_LAT) and (c["lon"] >= MIN_LON), f"{cid} outside partition!"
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
            print(f"  [EMERALD PLATE] Re-rendered {cid} ({v['length_m']}x{v['width_m']}m, dist={min_d:.0f}m)")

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
        "partition": f"{MIN_LAT} <= lat < {MAX_LAT} AND lon >= {MIN_LON}",
        "corridor": "Harrat al-Sham Wisad Pools & North/Central Wadi Qattafi Core (Wisad Pools Core, North Wadi Qattafi, Central Wadi Qattafi, Jabal Qurma E Basalt, Wisad East Margin)",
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
