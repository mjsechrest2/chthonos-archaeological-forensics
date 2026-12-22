"""CHTHONOS v6.5 ("Operation Western Flank") — Deterministic Merge Script.

Merges:
  - Wave 43A West Qattafi / Mafraq-Azraq Basalt Apron (24 virgin z=18 tiles, 19.44 km2;
    10 visually audited: 8 killed [5 modern, 3 natural], 2 promoted Tier-1 Ironclad:
    CHT-MENA-6143 [bi-cellular basalt compound, 0 hits <=1,000m],
    CHT-MENA-6146 [multi-cellular spoked/rosette compound, 862.2m to Wikidata spring])
into chthonos_final_survivors.{json,csv,geojson} and chthonos_redteam_audit.json:
  - 267 verified discoveries (264 Tier-1 + 3 Tier-2)
  - 2,591 audited plates (2,297 killed = 88.7% kill rate, 27 holds)
  - 2,548.04 km2 screened, 3,524 live tiles
"""
import csv
import json
import math
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PROC = ROOT / "data" / "processed"
VAL = ROOT / "data" / "validation"
PLATES = ROOT / "docs" / "plates"
PATCHES = PROC / "patches"


def main():
    gates = json.loads((VAL / "frozen_gates.json").read_text(encoding="utf-8"))
    min_bf = float(gates["min_raw_log_bf"])
    min_p = float(gates["min_posterior_prob"])
    pa = float(gates.get("calibration", gates)["platt_a"])
    pb = float(gates.get("calibration", gates)["platt_b"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _platt(bf: float) -> float:
        return round(1.0 / (1.0 + math.exp(-(pa * bf + pb))), 4)

    # Copy all 10 Wave 43A plates and patches into canonical locations
    for jpg in sorted((PROC / "v65_mena_a_plates").glob("CHT-MENA-61*.jpg")):
        shutil.copy2(jpg, PLATES / jpg.name)
    PATCHES.mkdir(parents=True, exist_ok=True)
    for npz in sorted((PROC / "v65_mena_a_patches").glob("CHT-MENA-61*.npz")):
        shutil.copy2(npz, PATCHES / npz.name)

    sp = PROC / "chthonos_final_survivors.json"
    sdoc = json.loads(sp.read_text(encoding="utf-8"))
    existing = sdoc["candidates"]
    existing_ids = {c["candidate_id"] for c in existing}
    assert len(existing) == 265, f"Expected 265 existing v6.4 survivors, got {len(existing)}"

    cands_raw = json.loads((PROC / "v65_mena_wave43a_candidates.json").read_text(encoding="utf-8"))
    cand_map = {c["candidate_id"]: c for c in cands_raw["candidates"]}
    verdicts = json.loads((PROC / "v65_mena_wave43a_verdicts.json").read_text(encoding="utf-8"))["verdicts"]
    assert len(verdicts) == 10, f"Expected 10 Wave 43A verdicts, got {len(verdicts)}"

    ap = PROC / "chthonos_redteam_audit.json"
    adoc = json.loads(ap.read_text(encoding="utf-8"))
    records = adoc["audit_records"]
    rec_ids = {r.get("candidate_id") for r in records}
    assert len(records) == 2581, f"Expected 2581 existing audit records, got {len(records)}"

    promoted = []
    for v in verdicts:
        cid = v["candidate_id"]
        c = dict(cand_map[cid])
        st = v["redteam_status"].upper()
        c["redteam_status"] = st
        c["redteam_reason"] = v.get("verdict_note", "")
        sc = c["scores"]
        bf = float(sc["raw_log_bf"])
        if abs(float(sc.get("posterior_prob", 0.0)) - _platt(bf)) > 0.02:
            sc["posterior_prob"] = _platt(bf)
        p = float(sc["posterior_prob"])
        c["plate_path"] = f"docs/plates/{cid}.jpg"
        c["tile_npz_path"] = f"data/processed/patches/{cid}.npz"
        if st == "IRONCLAD_SURVIVOR":
            assert bf >= min_bf and p >= min_p, f"{cid} fails locked gate! BF={bf} P={p}"
            c["tier"] = "TIER_1_IRONCLAD"
            c["tier_label"] = "Tier 1 · Ironclad"
            c["cleared_frozen_ironclad_gate"] = True
            c["cleared_provisional_gate"] = True
            if cid not in existing_ids:
                promoted.append(c)
                existing_ids.add(cid)
        if cid not in rec_ids:
            records.append(c)
            rec_ids.add(cid)

    assert len(promoted) == 2, f"Expected 2 promoted v6.5 survivors, got {len(promoted)}"
    merged = existing + promoted
    merged.sort(key=lambda x: float(x.get("scores", {}).get("raw_log_bf", 0.0)), reverse=True)

    t1 = sum(1 for x in merged if x.get("tier") == "TIER_1_IRONCLAD")
    t2 = sum(1 for x in merged if x.get("tier") == "TIER_2_VISUAL_PRIORITY")
    assert t1 == 264 and t2 == 3 and len(merged) == 267, f"Unexpected tiers: T1={t1} T2={t2} total={len(merged)}"
    assert len(records) == 2591, f"Expected 2591 audit records, got {len(records)}"

    sdoc["pipeline"] = "CHTHONOS v6.5 (Operation Western Flank)"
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
                "candidate_id": c["candidate_id"], "tier": c["tier"],
                "redteam_status": c["redteam_status"],
                "cleared_frozen_ironclad_gate": c["cleared_frozen_ironclad_gate"],
                "theater": c["theater"], "country": c["country"], "region": c["region"],
                "lat": c["lat"], "lon": c["lon"], "morphology": c["morphology"],
                "diameter_or_length_m": c["diameter_or_length_m"], "width_m": c["width_m"],
                "detector_template_m": c["detector_template_m"],
                "relief_amplitude_cm": c.get("relief_amplitude_cm"),
                "canopy_occluded": c.get("canopy_occluded"),
                "raw_log_bf": sc.get("raw_log_bf"), "calibrated_log_bf": sc.get("calibrated_log_bf"),
                "posterior_prob": sc.get("posterior_prob"), "snr_sigma": sc.get("snr_sigma"),
                "radial_or_ortho_score": sc.get("radial_or_ortho_score"),
                "novelty_status": rv.get("novelty_status", "UNCHARTED_CANDIDATE"),
                "plate_path": c.get("plate_path"), "redteam_reason": c.get("redteam_reason", ""),
            })

    feats = []
    for c in merged:
        sc = c.get("scores", {})
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(c["lon"]), float(c["lat"])]},
            "properties": {
                "candidate_id": c["candidate_id"], "tier": c["tier"], "tier_label": c["tier_label"],
                "redteam_status": c["redteam_status"],
                "cleared_frozen_ironclad_gate": c["cleared_frozen_ironclad_gate"],
                "theater": c["theater"], "country": c["country"], "region": c["region"],
                "morphology": c["morphology"], "diameter_or_length_m": c["diameter_or_length_m"],
                "width_m": c["width_m"], "detector_template_m": c["detector_template_m"],
                "relief_amplitude_cm": c.get("relief_amplitude_cm"),
                "canopy_occluded": c.get("canopy_occluded"),
                "raw_log_bf": sc.get("raw_log_bf"), "posterior_prob": sc.get("posterior_prob"),
                "snr_sigma": sc.get("snr_sigma"), "plate_path": c.get("plate_path"),
                "redteam_reason": c.get("redteam_reason", ""),
            },
        })
    (PROC / "chthonos_final_survivors.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    kills = sum(1 for r in records if str(r.get("redteam_status", "")).startswith("KILLED"))
    holds = sum(1 for r in records if r.get("redteam_status") == "PROVISIONAL_HOLD")
    adoc["pipeline"] = "CHTHONOS v6.5 (Operation Western Flank)"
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

    from src.vetting.plate_generator import render_theater_master_plate, render_global_master_plate
    render_theater_master_plate("MENA_ARID", [c for c in merged if c["theater"] == "MENA_ARID"], PLATES / "theater_mena_arid_plate.jpg", base_dir=ROOT)
    render_global_master_plate(merged, PLATES / "chthonos_global_master_plate.jpg", base_dir=ROOT)

    print(
        f"v6.5 MERGE OK: {len(merged)} verified ({t1} T1 + {t2} T2), "
        f"{len(records)} audited ({kills} killed = {kills/len(records)*100:.1f}%, {holds} holds)"
    )


if __name__ == "__main__":
    main()
