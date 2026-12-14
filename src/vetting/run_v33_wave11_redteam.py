#!/usr/bin/env python3
"""
CHTHONOS v3.3 ("Operation Half-Thousand") — Wave 11 Visual Red-Team Audit & Merge.

Applies 100% manual visual red-team verdicts for all 46 Wave 11 Tier-1 candidates
across 4 high-yield theaters (MENA_ARID, NETHERLANDS_AHN4, UK_ENGLAND_LIDAR,
US_3DEP_LIDAR), enforces >= 100 m spatial deduplication against all 39 existing
v1.0-v3.2 discoveries (preserving all 39 existing discoveries & exact tier fields
100% intact), re-renders all 46 Wave 11 6-panel plates with final verdict badges,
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

# 100% manually verified visual verdicts for all 46 Wave 11 candidates
# Format: candidate_id -> (redteam_status, redteam_reason)
WAVE11_VERDICTS: Dict[str, Tuple[str, str]] = {
    # --- MENA ARID (20 audited -> 1 TIER-1 IRONCLAD, 16 KILLED_NATURAL, 3 KILLED_MODERN) ---
    "CHT-MENA-801": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural pale qa' playa margin against dark basalt harra with faint desert track near Qasr Burqu; no dry-stone walls.",
    ),
    "CHT-MENA-802": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR, full-plate zoom): natural bright silt pocket (qa') adjacent to a sinuous pale wadi in Harrat Khaybar; no stone enclosure walls.",
    ),
    "CHT-MENA-803": (
        "KILLED_MODERN",
        "Visual audit (Esri z17 1.08m + S1 SAR, full-plate zoom): modern bulldozed E-W graded desert road and converging vehicle tracks around a bright borrow pit/clearing in Harrat Khaybar.",
    ),
    "CHT-MENA-804": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.06m + S1 SAR): natural pale sand/silt apron bordering dark fractured sandstone/basalt slope near AlUla.",
    ),
    "CHT-MENA-805": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural pale silt playa (qa') with irregular organic margins inside dark basalt lava field near Qasr Burqu.",
    ),
    "CHT-MENA-806": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.51m + S1 SAR): natural pale qa' mudflat lobe surrounded by dark basalt scree near Wisad Pools; no masonry perimeter.",
    ),
    "CHT-MENA-807": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.50m + S1 SAR): natural dark basalt talus mottling on pale silt near Qasr Burqu; no coherent stone geometry.",
    ),
    "CHT-MENA-808": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.06m + S1 SAR): natural curving dry wadi channel and braided drainage apron in Harrat Uwayrid.",
    ),
    "CHT-MENA-809": (
        "KILLED_MODERN",
        "Visual audit (Esri z18 0.51m + S1 SAR, full-plate zoom): modern parallel desert vehicle tracks cutting NNW-SSE across a natural basalt/silt depression in Wadi Qattafi.",
    ),
    "CHT-MENA-810": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural elongated pale silt pocket (qa') inside dark Harrat Ithnayn lava flow; no dry-stone walls.",
    ),
    "CHT-MENA-811": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural meandering pale silt wadi channel winding through dark basalt flows in Harrat Ithnayn.",
    ),
    "CHT-MENA-812": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.06m + S1 SAR): natural bright rocky braided wadi bed cutting across Harrat Uwayrid.",
    ),
    "CHT-MENA-813": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural bright silt pocket in dark Harrat Khaybar basalt field without discrete masonry walls.",
    ),
    "CHT-MENA-814": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural crenulated dark basalt lava flow margin against pale playa sediment in Harrat Ithnayn.",
    ),
    "CHT-MENA-815": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural braided rocky wadi and scree slope along Harrat Uwayrid western rim.",
    ),
    "CHT-MENA-816": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural curving desert canyon/wadi channel along Harrat Uwayrid western rim.",
    ),
    "CHT-MENA-817": (
        "KILLED_MODERN",
        "Visual audit (Esri z18 0.50m + S1 SAR): curving modern desert vehicle tracks crossing a pale silt plain in Ruwayshid North.",
    ),
    "CHT-MENA-818": (
        "IRONCLAD_SURVIVOR",
        "Visual audit (Esri z18 0.50m + S1 RTC SAR, full-plate zoom): unmistakable multi-cellular basalt dry-stone enclosure complex (68.0x48.0m overall compound footprint anchored by a crisp ~18x16m thick-walled circular basalt ring-chamber enclosing a sunken interior and abutting pale cleared courtyards) in pristine Jordanian Ruwayshid harra (BF=13.39, P=0.799, SNR=12.18s, sym=0.75).",
    ),
    "CHT-MENA-819": (
        "KILLED_NATURAL",
        "Visual audit (Esri z18 0.51m + S1 SAR, full-plate zoom): natural dark basalt mesa summit and radiating boulder scree gullies in Jabal Qurma; no coherent stone enclosure walls.",
    ),
    "CHT-MENA-820": (
        "KILLED_NATURAL",
        "Visual audit (Esri z17 1.07m + S1 SAR): natural fractured basalt lava surface and pale silt pocket in north-central Harrat Ithnayn.",
    ),
    # --- NETHERLANDS AHN4 (10 audited -> 1 TIER-1 IRONCLAD, 4 KILLED_NATURAL, 5 KILLED_MODERN) ---
    "CHT-NL-801": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical): straight parallel forestry drainage ditches and plantation tracks in Dwingelderveld, Drenthe.",
    ),
    "CHT-NL-802": (
        "KILLED_NATURAL",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical): irregular woodland micro-topography and natural drift-sand undulations in Utrechtse Heuvelrug.",
    ),
    "CHT-NL-803": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical): modern straight drainage canal and rectangular embankment/pond along Veluwe woodland edge.",
    ),
    "CHT-NL-804": (
        "KILLED_NATURAL",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical): natural parabolic drift-sand ridges and blowouts in Oisterwijkse Bossen, Noord-Brabant.",
    ),
    "CHT-NL-805": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical, full-plate zoom): isolated single-tree unplowed mound/rootball beside a modern straight polder drainage canal in a drained Utrecht pasture.",
    ),
    "CHT-NL-806": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical): parallel modern forestry plantation ridges and skid tracks in Dwingelderveld, Drenthe.",
    ),
    "CHT-NL-807": (
        "KILLED_NATURAL",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical): natural drift-sand hummocks and irregular woodland floor in Utrechtse Heuvelrug.",
    ),
    "CHT-NL-808": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical, full-plate zoom): spoil berm along the southern edge of a modern rectangular ~85x75m forestry water-retention clearing aligned with straight forestry roads in Stippelberg.",
    ),
    "CHT-NL-809": (
        "KILLED_NATURAL",
        "Visual audit (AHN4 0.5m VAT/SLRM + Esri optical): natural drift-sand ridge beside a woodland path in Utrechtse Heuvelrug.",
    ),
    "CHT-NL-810": (
        "IRONCLAD_SURVIVOR",
        "Visual audit (AHN4 0.5m VAT/SLRM/SVF + Esri optical, full-plate zoom): textbook circular burial barrow (26.0x24.0m symmetric +40cm convex dome in both E-W and N-S elevation profiles, total relief 73.8cm, radial symmetry 0.96, encircled by a shallow -15 to -20cm ring-ditch halo of ~38m outer diameter) on pristine Strabrechtse Heide heathland, Noord-Brabant — first Noord-Brabant discovery (BF=13.47, P=0.801, SNR=6.02s).",
    ),
    # --- UK ENGLAND LIDAR (8 audited -> 0 survivors, 3 KILLED_NATURAL, 5 KILLED_MODERN) ---
    "CHT-UK-801": (
        "KILLED_NATURAL",
        "Visual audit (EA 1m VAT/SLRM + Esri optical): natural curving stream valley spur cut by a forestry track in the New Forest, Hampshire.",
    ),
    "CHT-UK-802": (
        "KILLED_MODERN",
        "Visual audit (EA 1m VAT/SLRM + Esri optical): straight modern military trackway embankment on Salisbury Plain, Wiltshire.",
    ),
    "CHT-UK-803": (
        "KILLED_MODERN",
        "Visual audit (EA 1m VAT/SLRM + Esri optical): modern farm/military building compound clearly visible in Esri optical imagery on Salisbury Plain.",
    ),
    "CHT-UK-804": (
        "KILLED_NATURAL",
        "Visual audit (EA 1m VAT/SLRM + Esri optical): natural heathland undulations and drainage gullies on Parley Common, Dorset.",
    ),
    "CHT-UK-805": (
        "KILLED_MODERN",
        "Visual audit (EA 1m VAT/SLRM + Esri optical, full-plate zoom): sharp triangular MOD military training earthwork/berm wedged directly into an acute tank-track junction on Salisbury Plain.",
    ),
    "CHT-UK-806": (
        "KILLED_MODERN",
        "Visual audit (EA 1m VAT/SLRM + Esri optical, full-plate zoom): deeply excavated multi-lobed -70cm depression with irregular outer spoil banks (+30 to +45cm) under New Forest canopy — classic historic marl/gravel extraction pit.",
    ),
    "CHT-UK-807": (
        "KILLED_MODERN",
        "Visual audit (EA 1m VAT/SLRM + Esri optical): modern heathland trackway and drainage ditch intersection on Holt Heath, Dorset.",
    ),
    "CHT-UK-808": (
        "KILLED_NATURAL",
        "Visual audit (EA 1m VAT/SLRM + Esri optical): irregular heathland micro-topography and shallow natural/extraction hollows on Holt Heath, Dorset.",
    ),
    # --- US 3DEP LIDAR (8 audited -> 0 survivors, 6 KILLED_NATURAL, 2 KILLED_MODERN) ---
    "CHT-US-801": (
        "KILLED_MODERN",
        "Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): modern farm road, pond embankment, and creek bend along White River, Indiana.",
    ),
    "CHT-US-802": (
        "KILLED_NATURAL",
        "Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural sinuous creek meander channel and alluvial terrace bank along Wabash River, Indiana.",
    ),
    "CHT-US-803": (
        "KILLED_NATURAL",
        "Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural creek meander loop crossed by a modern road bridge in American Bottom, Illinois.",
    ),
    "CHT-US-804": (
        "KILLED_NATURAL",
        "Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural river oxbow/meander terrace spur under forest canopy along Tombigbee River, Alabama.",
    ),
    "CHT-US-805": (
        "KILLED_NATURAL",
        "Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural meandering floodplain creek channel along Black Warrior River, Alabama.",
    ),
    "CHT-US-806": (
        "KILLED_NATURAL",
        "Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural floodplain meander bank along Black Warrior River, Alabama.",
    ),
    "CHT-US-807": (
        "KILLED_MODERN",
        "Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): modern residential buildings, driveways, and road grid clearly visible in optical imagery along White River, Indiana.",
    ),
    "CHT-US-808": (
        "KILLED_NATURAL",
        "Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): irregular natural wetland depression/pond margin along Rock River, Wisconsin.",
    ),
}

# Visually measured true structural dimensions for the 2 new Tier-1 Ironclad survivors
# (detector_template_m preserves original matched-filter template size)
VISUAL_MEASUREMENTS: Dict[str, Dict[str, Any]] = {
    "CHT-MENA-818": {
        "diameter_or_length_m": 68.0,
        "width_m": 48.0,
        "morphology": "arid_stone_enclosure",
    },
    "CHT-NL-810": {
        "diameter_or_length_m": 26.0,
        "width_m": 24.0,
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

    # 1. Load existing 39 survivors & 577 audit records (preserve 100% intact!)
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

    # Remove any prior Wave 11 entries if re-running idempotently
    w11_ids = set(WAVE11_VERDICTS.keys())
    existing_surv = [s for s in existing_surv if s["candidate_id"] not in w11_ids]
    existing_audit = [a for a in existing_audit if a["candidate_id"] not in w11_ids]

    assert len(existing_surv) == 39, f"Expected 39 existing survivors, got {len(existing_surv)}"
    assert len(existing_audit) == 577, f"Expected 577 existing audit records, got {len(existing_audit)}"
    assert Counter(s.get("tier") for s in existing_surv) == {
        "TIER_1_IRONCLAD": 36,
        "TIER_2_VISUAL_PRIORITY": 3,
    }, f"Existing survivor tiers unexpected: {Counter(s.get('tier') for s in existing_surv)}"

    # Snapshot exact existing survivor dicts by ID so we guarantee 100% preservation
    existing_surv_by_id = {s["candidate_id"]: s for s in existing_surv}
    base_records = []
    for rec in existing_audit:
        cid = rec["candidate_id"]
        if cid in existing_surv_by_id:
            base_records.append(dict(existing_surv_by_id[cid]))
        else:
            base_records.append(rec)

    # 2. Load Wave 11 candidates
    w11_raw = json.loads((proc / "v33_wave11_candidates.json").read_text(encoding="utf-8"))
    w11_cands = w11_raw["candidates"] if isinstance(w11_raw, dict) and "candidates" in w11_raw else w11_raw
    assert len(w11_cands) == 46, f"Expected 46 Wave 11 candidates, got {len(w11_cands)}"

    new_survivors: List[Dict[str, Any]] = []
    audited_w11: List[Dict[str, Any]] = []

    for c in w11_cands:
        cid = c["candidate_id"]
        assert cid in WAVE11_VERDICTS, f"Missing manual verdict for {cid}"
        status, reason = WAVE11_VERDICTS[cid]

        rec = dict(c)
        rec["wave"] = "v3.3_half_thousand_wave11"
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
        audited_w11.append(rec)

    print(f"Audited {len(audited_w11)} Wave 11 candidates -> {len(new_survivors)} NEW TIER-1 IRONCLAD survivors.")

    # 3. Merge & export catalogs
    merged_audit = base_records + audited_w11
    assert len(merged_audit) == 623, f"Expected 623 merged audit records, got {len(merged_audit)}"

    audit_payload = export_audit_and_catalogs(merged_audit, ROOT, render_master_plates=False)

    # Verify exported survivors preserve ALL 39 existing + 2 new = 41 with exact tiers!
    exp_surv_raw = json.loads((proc / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    exp_surv = exp_surv_raw["candidates"] if isinstance(exp_surv_raw, dict) else exp_surv_raw
    assert len(exp_surv) == 41, f"Expected 41 exported survivors, got {len(exp_surv)}"
    tier_counts = Counter(s.get("tier") for s in exp_surv)
    assert None not in tier_counts and tier_counts == {
        "TIER_1_IRONCLAD": 38,
        "TIER_2_VISUAL_PRIORITY": 3,
    }, f"Exported tier count mismatch: {tier_counts}"

    # Update summary transparency fields in chthonos_redteam_audit.json
    audit_payload["summary"]["visual_priority_tier2"] = 3
    audit_payload["summary"]["verified_discoveries_total"] = len(exp_surv)
    (proc / "chthonos_redteam_audit.json").write_text(
        json.dumps(audit_payload, indent=2), encoding="utf-8"
    )
    print("Exported merged survivors (41: 38 T1 + 3 T2) & audit log (623) to data/processed/.")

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
