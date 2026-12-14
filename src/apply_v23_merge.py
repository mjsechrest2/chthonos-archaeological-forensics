"""CHTHONOS v2.3 ("Operation Deep Field — Wave 6 Strict Goldmine Search") Merge & Plate Sync:
1. Applies 100% visually audited red-team verdicts for all 27 v2.3 Ironclad candidates:
   - 1 Tier-1 Ironclad Survivor: CHT-FR-301 (Forêt de Châtillon 90x80m Gallo-Roman walled enclosure)
   - 26 Ruthless Kills (17 KILLED_MODERN, 8 KILLED_NATURAL, 1 KILLED_KNOWN/dedup CHT-FR-302)
2. Preserves all 29 existing v1.0-v2.2 survivors untouched (26 T1 + 3 T2 -> 27 T1 + 3 T2 = 30 total).
3. Syncs chthonos_final_survivors.{json,csv,geojson} and chthonos_redteam_audit.{json,csv}.
4. Re-renders docs/plates/CHT-FR-301.jpg (IRONCLAD_SURVIVOR), theater_france_lidarhd_plate.jpg,
   and chthonos_global_master_plate.jpg.
"""
import csv
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.vetting.plate_generator import (
    render_candidate_plate,
    render_global_master_plate,
    render_theater_master_plate,
)

PROC = ROOT / "data" / "processed"
VAL = ROOT / "data" / "validation"
PLATES = ROOT / "docs" / "plates"

# 100% visually audited verdicts for all 27 v2.3 Wave 6 candidates
V23_VERDICTS = {
    "CHT-FR-301": (
        "IRONCLAD_SURVIVOR",
        "Visual inspection: unmistakable sub-canopy Gallo-Roman double-compartmented rectilinear walled enclosure (~90m x 80m outer masonry/earthwork perimeter, northern ~60m x 20m annex range, central ~18m x 18m masonry mound/shrine +40cm, eastern wall bastion; SNR=12.93 sigma, P=0.824) cut obliquely by a later forestry track under 100% unbroken forest canopy in Forêt de Châtillon; uncharted in Wikidata/OSM.",
        (90.0, 80.0),
    ),
    "CHT-FR-302": (
        "KILLED_KNOWN",
        "Dedup kill (50m SE of CHT-FR-301): eastern masonry wall bastion belonging to the same CHT-FR-301 Gallo-Roman rectilinear enclosure complex in Forêt de Châtillon.",
        None,
    ),
    "CHT-NL-301": (
        "KILLED_MODERN",
        "Visual inspection: elongated roadside spoil berm/embankment directly abutting a straight modern forestry track in Veluwe Kootwijk.",
        None,
    ),
    "CHT-NL-303": (
        "KILLED_NATURAL",
        "Visual inspection: natural aeolian drift-sand dune hummock and blowout complex in Veluwe Uddel inland sand-drift terrain.",
        None,
    ),
    "CHT-NL-304": (
        "KILLED_MODERN",
        "Visual inspection: straight modern forestry road and clearing crossroad embankment in Utrechtse Heuvelrug.",
        None,
    ),
    "CHT-NL-302": (
        "KILLED_NATURAL",
        "Visual inspection: natural elongated parabolic drift-sand dune ridge with adjacent blowout hollow in Veluwe Kootwijk.",
        None,
    ),
    "CHT-DE-301": (
        "KILLED_MODERN",
        "Visual inspection: steep-sided flat-topped modern mound/bunker/spoil block (+100cm cliff) offset 25m W of crosshair in an open grassy clearing in Königsforst.",
        None,
    ),
    "CHT-NL-305": (
        "KILLED_NATURAL",
        "Visual inspection: natural curved aeolian drift-sand dune ridge and blowout in open heathland at Veluwe Uddel.",
        None,
    ),
    "CHT-DE-302": (
        "KILLED_MODERN",
        "Visual inspection: segmented linear forestry plantation windrow / parallel drainage spoil ridges in Die Haard.",
        None,
    ),
    "CHT-NL-306": (
        "KILLED_MODERN",
        "Visual inspection: straight modern forestry track crossroad and drainage ditch intersection adjacent to buildings in Utrechtse Heuvelrug.",
        None,
    ),
    "CHT-DE-303": (
        "KILLED_MODERN",
        "Visual inspection: segmented linear forestry plantation windrow / parallel drainage spoil ridges in Die Haard.",
        None,
    ),
    "CHT-DE-305": (
        "KILLED_MODERN",
        "Visual inspection: modern excavated pond / drainage basin at a straight forestry ditch junction in Kottenforst.",
        None,
    ),
    "CHT-NL-307": (
        "KILLED_MODERN",
        "Visual inspection: sharp -60cm WWII bomb crater / military pit with raised ejecta rim directly beside a modern rectangular military earthwork and track in Utrechtse Heuvelrug.",
        None,
    ),
    "CHT-DE-304": (
        "KILLED_MODERN",
        "Visual inspection: converging forestry road V-junction enclosing a dense cluster of WWII bomb craters / extraction pits in Kottenforst.",
        None,
    ),
    "CHT-DE-309": (
        "KILLED_NATURAL",
        "Visual inspection: natural dendritic branching woodland stream gully and drainage channel in Königsforst.",
        None,
    ),
    "CHT-FR-303": (
        "KILLED_NATURAL",
        "Visual inspection: natural meandering woodland stream channel crossed by a forestry track culvert in Forêt de Haguenau.",
        None,
    ),
    "CHT-FR-304": (
        "KILLED_NATURAL",
        "Visual inspection: natural braided paleochannel and dendritic stream gully network in Forêt de Haguenau.",
        None,
    ),
    "CHT-DE-306": (
        "KILLED_MODERN",
        "Visual inspection: ambiguous low-contrast micro-relief immediately beside a straight modern forestry road in Kottenforst.",
        None,
    ),
    "CHT-DE-308": (
        "KILLED_MODERN",
        "Visual inspection: orthogonal modern forestry compartment track grid with WWII bomb craters/ponds in Kottenforst.",
        None,
    ),
    "CHT-FR-305": (
        "KILLED_NATURAL",
        "Visual inspection: ambiguous irregular positive knoll sitting inside a karstic dry-valley floor (vallon sec) among erosional lobes in Forêt de Haye; cannot rule out natural limestone hummock.",
        None,
    ),
    "CHT-FR-306": (
        "KILLED_NATURAL",
        "Visual inspection: natural meandering woodland stream channel in Forêt de Haguenau.",
        None,
    ),
    "CHT-FR-307": (
        "KILLED_MODERN",
        "Visual inspection: WWII crenulated zig-zag defensive trench line and foxhole network beside a forestry track in Forêt de Haguenau.",
        None,
    ),
    "CHT-FR-308": (
        "KILLED_MODERN",
        "Visual inspection: forking forestry drainage ditch / stream Y-junction in Forêt de Haguenau.",
        None,
    ),
    "CHT-FR-309": (
        "KILLED_MODERN",
        "Visual inspection: straight modern forestry road with flanking drainage ditches and roadside spoil in Forêt de Haguenau.",
        None,
    ),
    "CHT-DE-307": (
        "KILLED_MODERN",
        "Visual inspection: ambiguous micro-relief in disturbed/pitted forest floor beside a forestry track in Kottenforst.",
        None,
    ),
    "CHT-FR-310": (
        "KILLED_NATURAL",
        "Visual inspection: ambiguous forest-floor micro-hummock / windthrow noise in Forêt de Haguenau.",
        None,
    ),
    "CHT-DE-310": (
        "KILLED_MODERN",
        "Visual inspection: ~26m sunken circular ring-bank with western breach adjacent to a major road embankment and nearby crater in Königsforst (east of Cologne); cannot exclude WWII Flak/searchlight emplacement.",
        None,
    ),
}


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(min(1.0, math.sqrt(a)))


def main():
    gates = json.loads((VAL / "frozen_gates.json").read_text(encoding="utf-8"))
    min_bf = float(gates["min_raw_log_bf"])
    min_p = float(gates["min_posterior_prob"])
    prov_bf = float(gates.get("provisional_screening_gate", {}).get("min_raw_log_bf", 8.6925))
    prov_p = float(gates.get("provisional_screening_gate", {}).get("min_posterior_prob", 0.6583))

    v23_doc = json.loads((PROC / "v23_goldmine_candidates.json").read_text(encoding="utf-8"))
    v23_cands = v23_doc["candidates"]
    assert len(v23_cands) == 27, f"Expected 27 v2.3 candidates, got {len(v23_cands)}"

    surv_path = PROC / "chthonos_final_survivors.json"
    surv_doc = json.loads(surv_path.read_text(encoding="utf-8"))
    existing_cands = [c for c in surv_doc["candidates"] if c.get("wave") != "v2.3_wave6_goldmine"]
    assert len(existing_cands) == 29, f"Expected 29 existing survivors, got {len(existing_cands)}"

    new_survivors = []
    audited_v23 = []

    for c in v23_cands:
        cid = c["candidate_id"]
        assert cid in V23_VERDICTS, f"Missing verdict for {cid}"
        status, reason, meas_dims = V23_VERDICTS[cid]
        c["detector_template_m"] = float(c.get("diameter_or_length_m") or 0.0)
        if meas_dims is not None:
            c["diameter_or_length_m"] = float(meas_dims[0])
            c["width_m"] = float(meas_dims[1])
        c["redteam_status"] = status
        c["redteam_reason"] = reason
        sc = c.get("scores", {})
        bf = float(sc.get("raw_log_bf", 0.0))
        p = float(sc.get("posterior_prob", 0.0))
        cleared_iron = (bf >= min_bf) and (p >= min_p)
        cleared_prov = (bf >= prov_bf) and (p >= prov_p)
        c["cleared_frozen_ironclad_gate"] = cleared_iron
        c["cleared_provisional_gate"] = cleared_prov

        if status == "IRONCLAD_SURVIVOR":
            assert cleared_iron, f"{cid} failed Ironclad gate!"
            # Strict >= 100m dedup against all existing 29 survivors
            for ex in existing_cands:
                d = haversine_m(c["lat"], c["lon"], ex["lat"], ex["lon"])
                assert d >= 100.0, f"{cid} too close ({d:.1f}m) to {ex['candidate_id']}"
            c["tier"] = "TIER_1_IRONCLAD"
            c["tier_label"] = "Tier 1 · Ironclad"
            new_survivors.append(c)
        audited_v23.append(c)

    # Save updated v23_goldmine_candidates.json with audit verdicts
    v23_doc["candidates"] = audited_v23
    (PROC / "v23_goldmine_candidates.json").write_text(
        json.dumps(v23_doc, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Merge into chthonos_final_survivors.json (preserve all 29 untouched + append new, sort by raw_log_bf desc)
    all_survivors = existing_cands + new_survivors
    all_survivors.sort(key=lambda x: float(x.get("scores", {}).get("raw_log_bf", 0.0)), reverse=True)

    t1_count = sum(1 for c in all_survivors if c.get("tier") == "TIER_1_IRONCLAD")
    t2_count = sum(1 for c in all_survivors if c.get("tier") == "TIER_2_VISUAL_PRIORITY")
    assert t1_count == 27 and t2_count == 3 and len(all_survivors) == 30, (
        f"Unexpected counts: T1={t1_count}, T2={t2_count}, total={len(all_survivors)}"
    )

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    surv_doc["pipeline"] = "CHTHONOS v2.3 (Operation Deep Field — Wave 6 Goldmine)"
    surv_doc["generated_utc"] = now
    surv_doc["count"] = len(all_survivors)
    surv_doc["tier1_ironclad_count"] = t1_count
    surv_doc["tier2_visual_priority_count"] = t2_count
    surv_doc["candidates"] = all_survivors
    surv_path.write_text(json.dumps(surv_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    # Rewrite chthonos_final_survivors.csv
    csv_fields = [
        "candidate_id", "tier", "redteam_status", "cleared_frozen_ironclad_gate",
        "theater", "country", "region", "lat", "lon", "morphology",
        "diameter_or_length_m", "width_m", "detector_template_m",
        "relief_amplitude_cm", "canopy_occluded",
        "raw_log_bf", "calibrated_log_bf", "posterior_prob", "snr_sigma",
        "radial_or_ortho_score", "novelty_status", "plate_path", "redteam_reason",
    ]
    with open(PROC / "chthonos_final_survivors.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields)
        w.writeheader()
        for c in all_survivors:
            sc = c.get("scores", {})
            rv = c.get("registry_vetting", {})
            w.writerow({
                "candidate_id": c["candidate_id"],
                "tier": c["tier"],
                "redteam_status": c["redteam_status"],
                "cleared_frozen_ironclad_gate": c["cleared_frozen_ironclad_gate"],
                "theater": c["theater"],
                "country": c["country"],
                "region": c["region"],
                "lat": c["lat"],
                "lon": c["lon"],
                "morphology": c["morphology"],
                "diameter_or_length_m": c["diameter_or_length_m"],
                "width_m": c["width_m"],
                "detector_template_m": c["detector_template_m"],
                "relief_amplitude_cm": c.get("relief_amplitude_cm"),
                "canopy_occluded": c.get("canopy_occluded"),
                "raw_log_bf": sc.get("raw_log_bf"),
                "calibrated_log_bf": sc.get("calibrated_log_bf"),
                "posterior_prob": sc.get("posterior_prob"),
                "snr_sigma": sc.get("snr_sigma"),
                "radial_or_ortho_score": sc.get("radial_or_ortho_score"),
                "novelty_status": rv.get("novelty_status", "UNCHARTED_CANDIDATE"),
                "plate_path": c.get("plate_path"),
                "redteam_reason": c.get("redteam_reason", ""),
            })

    # Rewrite chthonos_final_survivors.geojson
    feats = []
    for c in all_survivors:
        sc = c.get("scores", {})
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(c["lon"]), float(c["lat"])]},
            "properties": {
                "candidate_id": c["candidate_id"],
                "tier": c["tier"],
                "tier_label": c["tier_label"],
                "redteam_status": c["redteam_status"],
                "cleared_frozen_ironclad_gate": c["cleared_frozen_ironclad_gate"],
                "theater": c["theater"],
                "country": c["country"],
                "region": c["region"],
                "morphology": c["morphology"],
                "diameter_or_length_m": c["diameter_or_length_m"],
                "width_m": c["width_m"],
                "detector_template_m": c["detector_template_m"],
                "relief_amplitude_cm": c.get("relief_amplitude_cm"),
                "canopy_occluded": c.get("canopy_occluded"),
                "raw_log_bf": sc.get("raw_log_bf"),
                "posterior_prob": sc.get("posterior_prob"),
                "snr_sigma": sc.get("snr_sigma"),
                "plate_path": c.get("plate_path"),
                "redteam_reason": c.get("redteam_reason", ""),
            },
        })
    (PROC / "chthonos_final_survivors.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # Sync chthonos_redteam_audit.json & .csv
    audit_path = PROC / "chthonos_redteam_audit.json"
    audit_doc = json.loads(audit_path.read_text(encoding="utf-8"))
    rec_key = "audit_records" if "audit_records" in audit_doc else ("records" if "records" in audit_doc else "candidates")
    base_records = [r for r in audit_doc[rec_key] if r.get("wave") != "v2.3_wave6_goldmine"]
    assert len(base_records) == 422, f"Expected 422 base audit records, got {len(base_records)}"
    all_records = base_records + audited_v23
    audit_doc[rec_key] = all_records

    # Recompute summary & by_theater cleanly
    killed_statuses = {"KILLED_MODERN", "KILLED_NATURAL", "KILLED_KNOWN", "KILLED_LOW_SNR"}
    k_break = {k: 0 for k in ("KILLED_MODERN", "KILLED_NATURAL", "KILLED_KNOWN", "KILLED_LOW_SNR")}
    holds = 0
    t1_a = 0
    t2_a = 0
    by_th = audit_doc.get("by_theater", {})

    # Reset theater counts from all_records
    th_stats = {}
    for r in all_records:
        th = r.get("theater", "UNKNOWN")
        st = th_stats.setdefault(th, {
            "total_audited": 0, "ironclad_survivors": 0, "provisional_holds": 0,
            "killed_total": 0, "killed_modern": 0, "killed_natural": 0,
            "killed_known": 0, "killed_low_snr": 0, "kill_rate_pct": 0.0,
            "master_plate": by_th.get(th, {}).get("master_plate"),
        })
        st["total_audited"] += 1
        rs = str(r.get("redteam_status", "")).upper()
        if rs == "IRONCLAD_SURVIVOR":
            t1_a += 1
            st["ironclad_survivors"] += 1
        elif rs == "VISUAL_PRIORITY_TIER2":
            t2_a += 1
            st["ironclad_survivors"] += 1  # preserve existing theater survivor count convention
        elif rs == "PROVISIONAL_HOLD":
            holds += 1
            st["provisional_holds"] += 1
        elif rs in killed_statuses:
            k_break[rs] += 1
            st["killed_total"] += 1
            if rs == "KILLED_MODERN":
                st["killed_modern"] += 1
            elif rs == "KILLED_NATURAL":
                st["killed_natural"] += 1
            elif rs == "KILLED_KNOWN":
                st["killed_known"] += 1
            elif rs == "KILLED_LOW_SNR":
                st["killed_low_snr"] += 1

    for th, st in th_stats.items():
        st["kill_rate_pct"] = round(100.0 * st["killed_total"] / max(1, st["total_audited"]), 1)

    total_killed = sum(k_break.values())
    total_audited = len(all_records)
    audit_doc["pipeline"] = "CHTHONOS v2.3 (Operation Deep Field — Wave 6 Goldmine)"
    audit_doc["generated_utc"] = now
    audit_doc["summary"] = {
        "total_audited": total_audited,
        "ironclad_survivors": t1_a,
        "provisional_holds": holds,
        "total_killed": total_killed,
        "kill_rate_pct": round(100.0 * total_killed / max(1, total_audited), 1),
        "killed_breakdown": k_break,
        "visual_inspection_coverage_pct": 100.0,
        "visual_priority_tier2": t2_a,
        "verified_discoveries_total": t1_a + t2_a,
    }
    audit_doc["by_theater"] = th_stats
    audit_path.write_text(json.dumps(audit_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    # Rewrite chthonos_redteam_audit.csv
    audit_csv_path = PROC / "chthonos_redteam_audit.csv"
    with open(audit_csv_path, "r", encoding="utf-8") as f:
        audit_csv_fields = next(csv.reader(f))
    with open(audit_csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=audit_csv_fields, extrasaction="ignore")
        w.writeheader()
        for r in all_records:
            sc = r.get("scores", {})
            rv = r.get("registry_vetting", {})
            row = dict(r)
            row.setdefault("raw_log_bf", sc.get("raw_log_bf"))
            row.setdefault("calibrated_log_bf", sc.get("calibrated_log_bf"))
            row.setdefault("posterior_prob", sc.get("posterior_prob"))
            row.setdefault("snr_sigma", sc.get("snr_sigma"))
            row.setdefault("radial_or_ortho_score", sc.get("radial_or_ortho_score"))
            row.setdefault("novelty_status", rv.get("novelty_status", "UNCHARTED_CANDIDATE"))
            w.writerow(row)

    # Re-render CHT-FR-301 plate with IRONCLAD_SURVIVOR badge & measured 90x80m dims
    fr301 = new_survivors[0]
    render_candidate_plate(fr301, ROOT / fr301["tile_npz_path"], PLATES / "CHT-FR-301.jpg", dpi=165)
    print("Re-rendered docs/plates/CHT-FR-301.jpg (IRONCLAD_SURVIVOR, 90x80m)")

    # Re-render France Theater Master Plate (4 survivors)
    fr_surv = [c for c in all_survivors if c.get("theater") == "FRANCE_LIDAR_HD"]
    render_theater_master_plate(
        "FRANCE_LIDAR_HD",
        fr_surv,
        PLATES / "theater_france_lidarhd_plate.jpg",
        base_dir=ROOT,
    )
    print(f"Re-rendered theater_france_lidarhd_plate.jpg ({len(fr_surv)} survivors)")

    # Re-render Global Master Plate (top survivors)
    render_global_master_plate(
        all_survivors,
        PLATES / "chthonos_global_master_plate.jpg",
        base_dir=ROOT,
    )
    print("Re-rendered chthonos_global_master_plate.jpg")

    print(
        f"\nSUCCESS: {t1_count} Tier-1 Ironclad + {t2_count} Tier-2 Visual Priority = {len(all_survivors)} total discoveries.\n"
        f"Audit totals: {total_audited} audited | {total_killed} killed ({audit_doc['summary']['kill_rate_pct']}%) | "
        f"{holds} holds | Breakdown: {k_break}"
    )


if __name__ == "__main__":
    main()
