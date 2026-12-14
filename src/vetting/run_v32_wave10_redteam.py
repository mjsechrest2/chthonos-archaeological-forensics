#!/usr/bin/env python3
"""
CHTHONOS v3.2 ("Operation Meridian") — Wave 10 Visual Red-Team Audit & Merge.

Applies 100% manual visual red-team verdicts for all 43 Wave 10 Tier-1 candidates
across 4 high-yield theaters (MENA_ARID, SCOTLAND_LIDAR_1M, FRANCE_LIDAR_HD,
NETHERLANDS_AHN4), enforces >= 100 m spatial deduplication against all 35 existing
v1.0-v3.1 discoveries (preserving all 35 existing discoveries & exact tier fields
100% intact), re-renders all 43 Wave 10 6-panel plates with final verdict badges,
merges into chthonos_final_survivors.{json,csv,geojson} and
chthonos_redteam_audit.{json,csv}, and refreshes affected Master Plates + Dossiers.
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from src.vetting.plate_generator import (
    render_candidate_plate,
    render_global_master_plate,
    render_theater_master_plate,
)
from src.vetting.redteam_audit import (
    export_audit_and_catalogs,
    generate_theater_dossiers,
    run_mundane_null_competition,
)

# 100% manually verified visual verdicts for all 43 Wave 10 candidates
# Format: candidate_id -> (redteam_status, redteam_reason)
WAVE10_VERDICTS: Dict[str, Tuple[str, str]] = {
    # --- MENA ARID (18 audited -> 3 TIER-1 IRONCLAD, 15 KILLED_NATURAL) ---
    "CHT-MENA-701": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural pale qa' mudflat/playa lobe with irregular organic margins in basalt harra; no dry-stone enclosure walls.",
    ),
    "CHT-MENA-702": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural sandstone/basalt wadi bend and dark scree apron east-southeast of AlUla.",
    ),
    "CHT-MENA-703": (
        "IRONCLAD_SURVIVOR",
        "Visual audit (Esri z18 0.50m + S1 RTC SAR): unmistakable thick-walled basalt dry-stone ring enclosure (18.0x16.0m, ~3m rubble wall enclosing sunken central courtyard) with abutting secondary cellular rooms to N/W in pristine Jordanian Ruwayshid harra (BF=14.80, P=0.832, SNR=17.14s, sym=0.80).",
    ),
    "CHT-MENA-704": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural dark basalt scree streaks mottling pale limestone/silt near Qasr Burqu; no coherent masonry geometry.",
    ),
    "CHT-MENA-705": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural narrow canyon/wadi headcut eroded into AlUla sandstone plateau.",
    ),
    "CHT-MENA-706": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): irregular triangular pale silt pocket (qa') in Harrat Khaybar lava field; full-plate zoom shows no discrete stone enclosure walls.",
    ),
    "CHT-MENA-707": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural vegetated braided desert wadi channel in Jabal Qurma.",
    ),
    "CHT-MENA-708": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): bright oval natural silt pan (qa') inside Harrat Khaybar lava depression; full-plate zoom shows no masonry walls.",
    ),
    "CHT-MENA-709": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural oval pale qa' playa depression surrounded by dark Harrat Khaybar basalt flow.",
    ),
    "CHT-MENA-710": (
        "IRONCLAD_SURVIVOR",
        "Visual audit (Esri z18 0.50m + S1 RTC SAR): textbook multi-cellular basalt dry-stone compound (48.0x36.0m footprint, ~8-10 dark stone-walled chambers/pens around pale interior courtyards) in pristine Jordanian Ruwayshid harra (BF=13.89, P=0.811, SNR=10.82s, sym=0.76).",
    ),
    "CHT-MENA-711": (
        "IRONCLAD_SURVIVOR",
        "Visual audit (Esri z17 1.07m + Optical Wall-Edge Gradient): first Saudi Arabian Tier-1 discovery — monumental basalt funerary pendant / keyhole-tailed enclosure (82.0x36.0m total length, triangular cleared head with integrated ~16m circular basalt ring-cairn chamber and dead-straight ~65m southern stone tail/avenue) in Harrat Khaybar (BF=13.88, P=0.811, SNR=11.93s, sym=0.69).",
    ),
    "CHT-MENA-712": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural vegetated braided wadi channel with desert scrub in Jabal Qurma.",
    ),
    "CHT-MENA-713": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural pale qa' silt patch and basalt talus margin near Wisad Pools without discrete stone enclosure walls.",
    ),
    "CHT-MENA-714": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural dark basalt scree lobes resting on pale silt near Qasr Burqu.",
    ),
    "CHT-MENA-715": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural basalt boulder outcrop and scrub cluster along pale Wadi Qattafi margin.",
    ),
    "CHT-MENA-716": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural pale silt pockets in Wadi Qattafi basalt lava field without coherent stone walls.",
    ),
    "CHT-MENA-717": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): faint natural pale qa' drainage streak and unimproved desert track in Ruwayshid North.",
    ),
    "CHT-MENA-718": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural curving dark basalt escarpment rim east of Azraq.",
    ),
    # --- SCOTLAND LIDAR 1M (12 audited -> 0 survivors, 9 KILLED_MODERN, 3 KILLED_NATURAL) ---
    "CHT-SC-701": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): straight forestry road and field-boundary dike intersection in Scottish Borders conifer plantation.",
    ),
    "CHT-SC-702": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): right-angle modern field wall and forestry track corner in Scottish Borders.",
    ),
    "CHT-SC-703": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): modern woodland boundary wall and curved road embankment in Aberdeenshire.",
    ),
    "CHT-SC-704": (
        "KILLED_NATURAL",
        "Visual audit (SRSP 1m VAT/SLRM): natural rugged rocky knolls and glacial hummocks inside Aberdeenshire woodland; no isolated barrow.",
    ),
    "CHT-SC-705": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): full-plate zoom confirms modern gravel forestry track and straight drainage ditch junction spoil heap in Scottish Borders.",
    ),
    "CHT-SC-706": (
        "KILLED_NATURAL",
        "Visual audit (SRSP 1m VAT/SLRM): natural rugged rocky woodland slope with irregular glacial hummocks and forestry plow furrows in East Lothian.",
    ),
    "CHT-SC-707": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): modern road/stream embankment and agricultural field corner in Fife.",
    ),
    "CHT-SC-708": (
        "KILLED_NATURAL",
        "Visual audit (SRSP 1m VAT/SLRM): natural rugged rocky woodland slope with irregular hummocks under canopy in East Lothian.",
    ),
    "CHT-SC-709": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): modern farmstead buildings, access lane, and agricultural yard embankment in Dumfries & Galloway.",
    ),
    "CHT-SC-710": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): modern agricultural dry-stone field boundary dike and treeline embankment in Aberdeenshire.",
    ),
    "CHT-SC-711": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): straight modern farm trackway and field-boundary bank across Fife pasture.",
    ),
    "CHT-SC-712": (
        "KILLED_MODERN",
        "Visual audit (SRSP 1m VAT/SLRM + Esri optical): straight modern road and drainage channel embankment along woodland margin in Fife.",
    ),
    # --- FRANCE LIDAR HD (8 audited -> 0 survivors, 8 KILLED_MODERN) ---
    "CHT-FR-701": (
        "KILLED_MODERN",
        "Visual audit (IGN LiDAR HD 0.5m): modern forestry compartment grid with parallel drainage ditches and woodland tracks in Foret de Haguenau.",
    ),
    "CHT-FR-702": (
        "KILLED_MODERN",
        "Visual audit (IGN LiDAR HD 0.5m): straight parallel forestry tracks and woodland parcel boundary walls on Chatillonais Plateau.",
    ),
    "CHT-FR-703": (
        "KILLED_MODERN",
        "Visual audit (IGN LiDAR HD 0.5m): textbook straight forestry road X-intersection in Foret de Haguenau.",
    ),
    "CHT-FR-704": (
        "KILLED_MODERN",
        "Visual audit (IGN LiDAR HD 0.5m): textbook right-angle forestry road and drainage canal T-junction in Foret de Haguenau.",
    ),
    "CHT-FR-705": (
        "KILLED_MODERN",
        "Visual audit (IGN LiDAR HD 0.5m): straight forestry road and drainage ditch junction in Foret de Haguenau.",
    ),
    "CHT-FR-706": (
        "KILLED_MODERN",
        "Visual audit (IGN LiDAR HD 0.5m): textbook straight forestry road X-crossroads in Foret de Haguenau.",
    ),
    "CHT-FR-707": (
        "KILLED_MODERN",
        "Visual audit (IGN LiDAR HD 0.5m): straight forestry road and drainage ditch corner in Foret de Haguenau.",
    ),
    "CHT-FR-708": (
        "KILLED_MODERN",
        "Visual audit (IGN LiDAR HD 0.5m + Esri optical): major modern highway/canal embankment cutting across agricultural fields near Foret de Haguenau.",
    ),
    # --- NETHERLANDS AHN4 (5 audited -> 1 TIER-1 IRONCLAD, 4 KILLED_MODERN) ---
    "CHT-NL-701": (
        "IRONCLAD_SURVIVOR",
        "Visual audit (PDOK AHN4 0.5m VAT/SLRM/SVF): textbook prehistoric Veluwe barrow alignment (3 discrete circular mounds along woodland-heath margin in Planken Wambuis; primary mound 16.0x15.0m, +64.9cm symmetric Gaussian relief, sym=0.95, SNR=11.86s, BF=15.64, P=0.849).",
    ),
    "CHT-NL-702": (
        "KILLED_MODERN",
        "Visual audit (PDOK AHN4 0.5m): modern forestry plantation plow-furrows and compartment ditches in Boswachterij Hooghalen.",
    ),
    "CHT-NL-703": (
        "KILLED_MODERN",
        "Visual audit (PDOK AHN4 0.5m): straight modern forestry road and drainage ditch grid in Boswachterij Sleen.",
    ),
    "CHT-NL-704": (
        "KILLED_MODERN",
        "Visual audit (PDOK AHN4 0.5m + Esri optical): full-plate zoom confirms sharp corner of modern agricultural field-boundary embankment and forest-edge dike near Elspeet.",
    ),
    "CHT-NL-705": (
        "KILLED_MODERN",
        "Visual audit (PDOK AHN4 0.5m): straight modern forestry plantation compartment ditches and tracks in Chaamse Bossen.",
    ),
}

# True visually measured dimensions (preserving detector_template_m!)
VISUAL_MEASUREMENTS: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-703": {
        "diameter_or_length_m": 18.0,
        "width_m": 16.0,
        "morphology": "arid_stone_enclosure",
    },
    "CHT-MENA-710": {
        "diameter_or_length_m": 48.0,
        "width_m": 36.0,
        "morphology": "arid_stone_enclosure",
    },
    "CHT-MENA-711": {
        "diameter_or_length_m": 82.0,
        "width_m": 36.0,
        "morphology": "desert_kite",
    },
    "CHT-NL-701": {
        "diameter_or_length_m": 16.0,
        "width_m": 15.0,
        "morphology": "barrow_mound",
    },
}


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def main() -> None:
    proc = ROOT / "data" / "processed"
    plates_dir = ROOT / "docs" / "plates"
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Load existing 35 survivors & 534 audit records (preserve 100% intact!)
    existing_surv_raw = json.loads((proc / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    existing_surv = (
        existing_surv_raw["candidates"]
        if isinstance(existing_surv_raw, dict) and "candidates" in existing_surv_raw
        else existing_surv_raw
    )
    existing_audit_raw = json.loads((proc / "chthonos_redteam_audit.json").read_text(encoding="utf-8"))
    existing_audit = (
        existing_audit_raw["audit_records"]
        if isinstance(existing_audit_raw, dict) and "audit_records" in existing_audit_raw
        else existing_audit_raw
    )

    # Remove any prior Wave 10 entries if re-running idempotently
    w10_ids = set(WAVE10_VERDICTS.keys())
    existing_surv = [s for s in existing_surv if s["candidate_id"] not in w10_ids]
    existing_audit = [a for a in existing_audit if a["candidate_id"] not in w10_ids]

    assert len(existing_surv) == 35, f"Expected 35 existing survivors, got {len(existing_surv)}"
    assert len(existing_audit) == 534, f"Expected 534 existing audit records, got {len(existing_audit)}"
    assert Counter(s.get("tier") for s in existing_surv) == {
        "TIER_1_IRONCLAD": 32,
        "TIER_2_VISUAL_PRIORITY": 3,
    }, f"Existing survivor tiers unexpected: {Counter(s.get('tier') for s in existing_surv)}"

    # Snapshot exact existing survivor dicts by ID so we guarantee 100% preservation
    existing_surv_by_id = {s["candidate_id"]: s for s in existing_surv}
    # Ensure existing_audit has the exact rich fields from existing_surv for all 35 survivors
    base_records = []
    for rec in existing_audit:
        cid = rec["candidate_id"]
        if cid in existing_surv_by_id:
            base_records.append(dict(existing_surv_by_id[cid]))
        else:
            base_records.append(rec)

    # 2. Load Wave 10 candidates
    w10_raw = json.loads((proc / "v32_wave10_candidates.json").read_text(encoding="utf-8"))
    w10_cands = w10_raw["candidates"] if isinstance(w10_raw, dict) and "candidates" in w10_raw else w10_raw
    assert len(w10_cands) == 43, f"Expected 43 Wave 10 candidates, got {len(w10_cands)}"

    new_survivors: List[Dict[str, Any]] = []
    audited_w10: List[Dict[str, Any]] = []

    for c in w10_cands:
        cid = c["candidate_id"]
        assert cid in WAVE10_VERDICTS, f"Missing manual verdict for {cid}"
        status, reason = WAVE10_VERDICTS[cid]

        rec = dict(c)
        rec["wave"] = "v3.2_meridian_wave10"
        if rec.get("detector_template_m") is None:
            rec["detector_template_m"] = float(rec.get("diameter_or_length_m") or 18.0)

        rec["redteam_status"] = status
        rec["redteam_reason"] = reason
        rec["visual_inspected"] = True
        rec["visual_audit_timestamp"] = ts
        rec["plate_path"] = f"docs/plates/{cid}.jpg"

        npz_path = ROOT / (rec.get("tile_npz_path") or f"data/processed/patches/{cid}.npz")
        if not npz_path.exists():
            npz_path = proc / "patches" / f"{cid}.npz"
        rec["mundane_null_audit"] = run_mundane_null_competition(rec, npz_path)

        if status == "IRONCLAD_SURVIVOR":
            sc = rec["scores"]
            raw_bf = float(sc["raw_log_bf"])
            post_p = float(sc["posterior_prob"])
            assert raw_bf >= 12.0855 and post_p >= 0.7646, (
                f"{cid} fails locked Tier-1 Ironclad gate: BF={raw_bf}, P={post_p}"
            )
            vm = VISUAL_MEASUREMENTS[cid]
            rec["diameter_or_length_m"] = vm["diameter_or_length_m"]
            rec["width_m"] = vm["width_m"]
            rec["morphology"] = vm["morphology"]
            rec["cleared_frozen_ironclad_gate"] = True
            rec["cleared_provisional_gate"] = True
            rec["tier"] = "TIER_1_IRONCLAD"
            rec["tier_label"] = "Tier-1 Ironclad"

            for ex in existing_surv + new_survivors:
                d_m = haversine_m(rec["lat"], rec["lon"], ex["lat"], ex["lon"])
                assert d_m >= 100.0, f"{cid} too close to {ex['candidate_id']}: {d_m:.1f} m"

            new_survivors.append(rec)

        render_candidate_plate(rec, npz_path, plates_dir / f"{cid}.jpg", dpi=155)
        audited_w10.append(rec)

    print(f"Audited {len(audited_w10)} Wave 10 candidates -> {len(new_survivors)} NEW TIER-1 IRONCLAD survivors.")

    # 3. Merge & export catalogs
    merged_audit = base_records + audited_w10
    assert len(merged_audit) == 577, f"Expected 577 merged audit records, got {len(merged_audit)}"

    audit_payload = export_audit_and_catalogs(merged_audit, ROOT, render_master_plates=False)

    # Verify exported survivors preserve ALL 35 existing + 4 new = 39 with exact tiers!
    exp_surv_raw = json.loads((proc / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    exp_surv = exp_surv_raw["candidates"] if isinstance(exp_surv_raw, dict) else exp_surv_raw
    assert len(exp_surv) == 39, f"Expected 39 exported survivors, got {len(exp_surv)}"
    tier_counts = Counter(s.get("tier") for s in exp_surv)
    assert None not in tier_counts and tier_counts == {
        "TIER_1_IRONCLAD": 36,
        "TIER_2_VISUAL_PRIORITY": 3,
    }, f"Exported tier count mismatch: {tier_counts}"

    # Update summary transparency fields in chthonos_redteam_audit.json
    audit_payload["summary"]["visual_priority_tier2"] = 3
    audit_payload["summary"]["verified_discoveries_total"] = len(exp_surv)
    (proc / "chthonos_redteam_audit.json").write_text(
        json.dumps(audit_payload, indent=2), encoding="utf-8"
    )
    print("Exported merged survivors (39: 36 T1 + 3 T2) & audit log (577) to data/processed/.")

    # 4. Refresh affected Master Plates (MENA_ARID, NETHERLANDS_AHN4) + Global Master Plate
    for th, fname in [
        ("MENA_ARID", "theater_mena_arid_plate.jpg"),
        ("NETHERLANDS_AHN4", "theater_netherlands_veluwe_plate.jpg"),
    ]:
        th_surv = [s for s in exp_surv if s["theater"] == th]
        th_surv.sort(key=lambda x: float(x["scores"]["raw_log_bf"]), reverse=True)
        out_mp = render_theater_master_plate(th, th_surv, plates_dir / fname, base_dir=ROOT)
        print(f"Refreshed master plate: {out_mp}")

    top_global: List[Dict[str, Any]] = []
    seen_th = set()
    for s in sorted(exp_surv, key=lambda x: float((x.get("scores") or {}).get("raw_log_bf", 0.0)), reverse=True):
        th = s.get("theater")
        if th not in seen_th:
            top_global.append(s)
            seen_th.add(th)
    global_mp = render_global_master_plate(
        top_global,
        plates_dir / "chthonos_global_master_plate.jpg",
        base_dir=ROOT,
    )
    print(f"Refreshed global master plate: {global_mp} ({len(top_global)} active theaters)")

    # 5. Regenerate theater dossiers
    written = generate_theater_dossiers(audit_payload, ROOT)
    print(f"Refreshed {len(written)} dossiers in dossiers/.")


if __name__ == "__main__":
    main()
