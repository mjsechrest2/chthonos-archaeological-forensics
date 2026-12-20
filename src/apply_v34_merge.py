"""CHTHONOS v3.4 ("Operation Frontier Expansion") — Deterministic Merge Script.
Merges Wave 12 EU LiDAR (15 kills, 0 promoted) and Wave 12 Arid MENA/US (21 kills,
3 promoted: CHT-MENA-906, 907, 909) into chthonos_final_survivors.{json,csv,geojson}
and chthonos_redteam_audit.{json,csv}, preserving all 41 existing discoveries and
exact two-tier frozen-gate tags (41 TIER_1_IRONCLAD + 3 TIER_2_VISUAL_PRIORITY = 44).
"""
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PROC = ROOT / "data" / "processed"
VAL = ROOT / "data" / "validation"
PLATES = ROOT / "docs" / "plates"


def _map_eu_status(kill_cat: str) -> str:
    kc = (kill_cat or "").upper()
    if any(k in kc for k in ("NATURAL", "STREAM", "GULLY", "DUNE", "PIT_OR_POND")):
        return "KILLED_NATURAL"
    if any(k in kc for k in ("AMBIGUOUS", "LOW_SNR")):
        return "KILLED_LOW_SNR"
    return "KILLED_MODERN"


def main():
    gates = json.loads((VAL / "frozen_gates.json").read_text(encoding="utf-8"))
    min_bf = float(gates["min_raw_log_bf"])
    min_p = float(gates["min_posterior_prob"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Load existing survivors (41)
    sp = PROC / "chthonos_final_survivors.json"
    sdoc = json.loads(sp.read_text(encoding="utf-8"))
    existing = sdoc["candidates"]
    existing_ids = {c["candidate_id"] for c in existing}
    assert len(existing) == 41, f"Expected 41 existing survivors, got {len(existing)}"

    # 2. Load Wave 12 candidate dicts and verdicts
    eu_cands = {
        c["candidate_id"]: c
        for c in json.loads((PROC / "v34_eu_wave12_candidates.json").read_text(encoding="utf-8"))["candidates"]
    }
    mu_cands = {
        c["candidate_id"]: c
        for c in json.loads((PROC / "v34_mena_us_wave12_candidates.json").read_text(encoding="utf-8"))["candidates"]
    }
    eu_verdicts = json.loads((PROC / "v34_eu_verdicts.json").read_text(encoding="utf-8"))["verdicts"]
    mu_verdicts = json.loads((PROC / "v34_mena_us_verdicts.json").read_text(encoding="utf-8"))["verdicts"]

    # 3. Load audit log
    ap = PROC / "chthonos_redteam_audit.json"
    adoc = json.loads(ap.read_text(encoding="utf-8"))
    records = adoc["audit_records"]
    rec_ids = {r.get("candidate_id") for r in records}

    promoted = []
    # Merge EU verdicts (all 15 killed)
    for v in eu_verdicts:
        cid = v["candidate_id"]
        c = dict(eu_cands[cid])
        c["redteam_status"] = _map_eu_status(v.get("kill_category", ""))
        c["redteam_reason"] = f"[{v.get('kill_category', 'KILLED')}] {v.get('redteam_reason', '')}"
        c["cleared_frozen_ironclad_gate"] = True
        c["cleared_provisional_gate"] = True
        if "detector_template_m" not in c:
            c["detector_template_m"] = float(c.get("diameter_or_length_m") or 0.0)
        if cid not in rec_ids:
            records.append(c)
            rec_ids.add(cid)

    # Merge MENA/US verdicts (3 promoted, 21 killed)
    for v in mu_verdicts:
        cid = v["candidate_id"]
        c = dict(mu_cands[cid])
        st = v["redteam_status"]
        c["redteam_status"] = st
        c["redteam_reason"] = v.get("redteam_reason", "")
        if "detector_template_m" not in c:
            c["detector_template_m"] = float(c.get("diameter_or_length_m") or 0.0)
        sc = c.get("scores", {})
        bf = float(sc.get("raw_log_bf", 0.0))
        p = float(sc.get("posterior_prob", 0.0))
        if st == "IRONCLAD_SURVIVOR":
            assert bf >= min_bf and p >= min_p, f"{cid} fails locked Ironclad gate!"
            if v.get("measured_length_m") is not None:
                c["diameter_or_length_m"] = float(v["measured_length_m"])
            if v.get("measured_width_m") is not None:
                c["width_m"] = float(v["measured_width_m"])
            elif v.get("diameter_or_length_m") is not None:
                c["diameter_or_length_m"] = float(v["diameter_or_length_m"])
            if v.get("width_m") is not None:
                c["width_m"] = float(v["width_m"])
            c["tier"] = "TIER_1_IRONCLAD"
            c["tier_label"] = "Tier 1 · Ironclad"
            c["cleared_frozen_ironclad_gate"] = True
            c["cleared_provisional_gate"] = True
            c["plate_path"] = f"docs/plates/{cid}.jpg"
            if cid not in existing_ids:
                promoted.append(c)
                existing_ids.add(cid)
        if cid not in rec_ids:
            records.append(c)
            rec_ids.add(cid)

    assert len(promoted) == 3, f"Expected 3 promoted v3.4 survivors, got {len(promoted)}"
    merged = existing + promoted
    merged.sort(key=lambda x: float(x.get("scores", {}).get("raw_log_bf", 0.0)), reverse=True)

    t1 = sum(1 for x in merged if x.get("tier") == "TIER_1_IRONCLAD")
    t2 = sum(1 for x in merged if x.get("tier") == "TIER_2_VISUAL_PRIORITY")
    assert t1 == 41 and t2 == 3 and len(merged) == 44, f"Unexpected tiers: T1={t1} T2={t2} total={len(merged)}"

    # Save survivors JSON
    sdoc["pipeline"] = "CHTHONOS v3.4 (Operation Frontier Expansion)"
    sdoc["generated_utc"] = now
    sdoc["count"] = len(merged)
    sdoc["tier1_ironclad_count"] = t1
    sdoc["tier2_visual_priority_count"] = t2
    sdoc["candidates"] = merged
    sp.write_text(json.dumps(sdoc, indent=2, ensure_ascii=False), encoding="utf-8")

    # Save survivors CSV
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
        for c in merged:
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

    # Save survivors GeoJSON
    feats = []
    for c in merged:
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

    # Save audit log JSON & CSV
    kills = sum(1 for r in records if str(r.get("redteam_status", "")).startswith("KILLED"))
    holds = sum(1 for r in records if r.get("redteam_status") == "PROVISIONAL_HOLD")
    adoc["pipeline"] = "CHTHONOS v3.4 (Operation Frontier Expansion)"
    adoc["generated_utc"] = now
    adoc["audit_records"] = records
    assert len(records) == 662, f"Expected 662 total audit records (623+39), got {len(records)}"
    adoc.setdefault("summary", {})
    adoc["summary"]["total_audited"] = len(records)
    adoc["summary"]["ironclad_survivors"] = t1
    adoc["summary"]["visual_priority_tier2"] = t2
    adoc["summary"]["verified_discoveries_total"] = len(merged)
    adoc["summary"]["provisional_holds"] = holds
    adoc["summary"]["killed_total"] = kills
    adoc["summary"]["kill_rate_pct"] = round(kills / len(records) * 100.0, 1)
    ap.write_text(json.dumps(adoc, indent=2, ensure_ascii=False), encoding="utf-8")

    # Regenerate MENA master plate + Global showcase plate
    from src.vetting.plate_generator import render_theater_master_plate, render_global_master_plate
    mena_survs = [c for c in merged if c["theater"] == "MENA_ARID"]
    render_theater_master_plate("MENA_ARID", mena_survs, PROC / "patches", PLATES / "theater_mena_arid_plate.jpg")
    render_global_master_plate(merged, PROC / "patches", PLATES / "chthonos_global_master_plate.jpg")

    print(
        f"v3.4 MERGE OK: {len(merged)} verified ({t1} T1 + {t2} T2), "
        f"{len(records)} audited ({kills} killed = {kills/len(records)*100:.1f}%, {holds} holds)"
    )


if __name__ == "__main__":
    main()
