"""CHTHONOS v3.7 ("Operation Seven Hundred") — Deterministic Merge Script.
Merges Wave 15 Jordan (15 kills, 5 promoted: CHT-MENA-1203, 1204, 1207, 1214, 1216)
and Wave 15 NL/FR precision 0.5m LiDAR (10 kills, 1 promoted: CHT-FR-1203) into
chthonos_final_survivors.{json,csv,geojson} and chthonos_redteam_audit.json,
preserving all 52 existing discoveries and exact two-tier frozen-gate tags
(55 TIER_1_IRONCLAD + 3 TIER_2_VISUAL_PRIORITY = 58).
Re-renders CHT-FR-1203.jpg with emerald IRONCLAD SURVIVOR badge & 52x35m dims.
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


def _norm_status(v: dict) -> str:
    st = (v.get("redteam_status") or "").upper()
    kc = (v.get("kill_or_pass_category") or v.get("kill_category") or "").upper()
    if st == "IRONCLAD_SURVIVOR":
        return "IRONCLAD_SURVIVOR"
    combo = f"{st} {kc}"
    if any(k in combo for k in ("NATURAL", "GEOLOGY", "WADI", "OUTCROP", "BLOWOUT", "SCARP")):
        return "KILLED_NATURAL"
    if any(k in combo for k in ("AMBIGUOUS", "LOW_SNR")):
        return "KILLED_LOW_SNR"
    return "KILLED_MODERN"


def main():
    gates = json.loads((VAL / "frozen_gates.json").read_text(encoding="utf-8"))
    min_bf = float(gates["min_raw_log_bf"])
    min_p = float(gates["min_posterior_prob"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    sp = PROC / "chthonos_final_survivors.json"
    sdoc = json.loads(sp.read_text(encoding="utf-8"))
    existing = sdoc["candidates"]
    existing_ids = {c["candidate_id"] for c in existing}
    assert len(existing) == 52, f"Expected 52 existing survivors, got {len(existing)}"

    def _load_cands(fn):
        raw = json.loads((PROC / fn).read_text(encoding="utf-8"))
        lst = raw["candidates"] if isinstance(raw, dict) else raw
        return {c["candidate_id"]: c for c in lst}

    cand_map = {}
    cand_map.update(_load_cands("v37_mena_candidates.json"))
    cand_map.update(_load_cands("v37_nl_fr_candidates.json"))

    mena_v = json.loads((PROC / "v37_mena_verdicts.json").read_text(encoding="utf-8"))
    nl_fr_v = json.loads((PROC / "v37_nl_fr_verdicts.json").read_text(encoding="utf-8"))["verdicts"]
    all_v = mena_v + nl_fr_v

    ap = PROC / "chthonos_redteam_audit.json"
    adoc = json.loads(ap.read_text(encoding="utf-8"))
    records = adoc["audit_records"]
    rec_ids = {r.get("candidate_id") for r in records}

    from src.vetting.plate_generator import render_candidate_plate, render_theater_master_plate, render_global_master_plate

    promoted = []
    for v in all_v:
        cid = v["candidate_id"]
        c = dict(cand_map[cid])
        st = _norm_status(v)
        c["redteam_status"] = st
        c["redteam_reason"] = v.get("redteam_reason", "")
        if "detector_template_m" not in c:
            c["detector_template_m"] = float(v.get("detector_template_m") or c.get("diameter_or_length_m") or 0.0)
        sc = c.get("scores", {})
        bf = float(sc.get("raw_log_bf", 0.0))
        p = float(sc.get("posterior_prob", 0.0))
        if st == "IRONCLAD_SURVIVOR":
            assert bf >= min_bf and p >= min_p, f"{cid} fails locked Ironclad gate!"
            if v.get("diameter_or_length_m") is not None:
                c["diameter_or_length_m"] = float(v["diameter_or_length_m"])
            if v.get("width_m") is not None:
                c["width_m"] = float(v["width_m"])
            c["tier"] = "TIER_1_IRONCLAD"
            c["tier_label"] = "Tier 1 · Ironclad"
            c["cleared_frozen_ironclad_gate"] = True
            c["cleared_provisional_gate"] = True
            c["plate_path"] = f"docs/plates/{cid}.jpg"
            if cid == "CHT-FR-1203":
                render_candidate_plate(c, PROC / "patches" / f"{cid}.npz", PLATES / f"{cid}.jpg")
            if cid not in existing_ids:
                promoted.append(c)
                existing_ids.add(cid)
        if cid not in rec_ids:
            records.append(c)
            rec_ids.add(cid)

    assert len(promoted) == 6, f"Expected 6 promoted v3.7 survivors, got {len(promoted)}"
    merged = existing + promoted
    merged.sort(key=lambda x: float(x.get("scores", {}).get("raw_log_bf", 0.0)), reverse=True)

    t1 = sum(1 for x in merged if x.get("tier") == "TIER_1_IRONCLAD")
    t2 = sum(1 for x in merged if x.get("tier") == "TIER_2_VISUAL_PRIORITY")
    assert t1 == 55 and t2 == 3 and len(merged) == 58, f"Unexpected tiers: T1={t1} T2={t2} total={len(merged)}"
    assert len(records) == 752, f"Expected 752 audit records (721+31), got {len(records)}"

    sdoc["pipeline"] = "CHTHONOS v3.7 (Operation Seven Hundred)"
    sdoc["generated_utc"] = now
    sdoc["count"] = len(merged)
    sdoc["tier1_ironclad_count"] = t1
    sdoc["tier2_visual_priority_count"] = t2
    sdoc["candidates"] = merged
    sp.write_text(json.dumps(sdoc, indent=2, ensure_ascii=False), encoding="utf-8")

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

    kills = sum(1 for r in records if str(r.get("redteam_status", "")).startswith("KILLED"))
    holds = sum(1 for r in records if r.get("redteam_status") == "PROVISIONAL_HOLD")
    adoc["pipeline"] = "CHTHONOS v3.7 (Operation Seven Hundred)"
    adoc["generated_utc"] = now
    adoc["audit_records"] = records
    adoc.setdefault("summary", {})
    adoc["summary"]["total_audited"] = len(records)
    adoc["summary"]["ironclad_survivors"] = t1
    adoc["summary"]["visual_priority_tier2"] = t2
    adoc["summary"]["verified_discoveries_total"] = len(merged)
    adoc["summary"]["provisional_holds"] = holds
    adoc["summary"]["killed_total"] = kills
    adoc["summary"]["kill_rate_pct"] = round(kills / len(records) * 100.0, 1)
    ap.write_text(json.dumps(adoc, indent=2, ensure_ascii=False), encoding="utf-8")

    render_theater_master_plate("MENA_ARID", [c for c in merged if c["theater"] == "MENA_ARID"], PROC / "patches", PLATES / "theater_mena_arid_plate.jpg")
    render_theater_master_plate("FRANCE_LIDAR_HD", [c for c in merged if c["theater"] == "FRANCE_LIDAR_HD"], PROC / "patches", PLATES / "theater_france_lidarhd_plate.jpg")
    render_global_master_plate(merged, PROC / "patches", PLATES / "chthonos_global_master_plate.jpg")

    print(
        f"v3.7 MERGE OK: {len(merged)} verified ({t1} T1 + {t2} T2), "
        f"{len(records)} audited ({kills} killed = {kills/len(records)*100:.1f}%, {holds} holds)"
    )


if __name__ == "__main__":
    main()
