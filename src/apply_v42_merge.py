"""CHTHONOS v4.2 ("Operation Nine Hundred") — Deterministic Merge Script.
Merges:
  - Wave 20 Jordan Harrat al-Sham (28 audited: 20 killed, 8 promoted Tier-1 Ironclad:
    CHT-MENA-1701, 1702, 1706, 1707, 1708, 1709, 1719, 1722)
  - Wave 20 FR IGN LiDAR HD 0.5m + UK EA 1.0m (26 audited: 24 killed, 1 promoted
    Tier-1 Ironclad CHT-FR-1411, 1 PROVISIONAL_HOLD CHT-UK-508)
into chthonos_final_survivors.{json,csv,geojson} and chthonos_redteam_audit.json,
preserving all 80 existing discoveries and exact two-tier frozen-gate tags
(86 TIER_1_IRONCLAD + 3 TIER_2_VISUAL_PRIORITY = 89).
"""
import csv
import json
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


def _norm_status(v: dict) -> str:
    st = (v.get("redteam_status") or v.get("redteam_verdict") or v.get("verdict") or "").upper()
    kc = (v.get("kill_or_pass_category") or v.get("kill_category") or "").upper()
    if st == "IRONCLAD_SURVIVOR":
        return "IRONCLAD_SURVIVOR"
    if st == "PROVISIONAL_HOLD":
        return "PROVISIONAL_HOLD"
    combo = f"{st} {kc}"
    if any(k in combo for k in ("KNOWN", "DUPLICATE", "REGISTRY")):
        return "KILLED_KNOWN"
    if any(k in combo for k in ("NATURAL", "GEOLOGY", "WADI", "OUTCROP", "BLOWOUT", "SCARP", "DUNE", "GULLY", "RIPARIAN")):
        return "KILLED_NATURAL"
    if any(k in combo for k in ("AMBIGUOUS", "LOW_SNR", "NOISE", "OFF_CENTER")):
        return "KILLED_LOW_SNR"
    return "KILLED_MODERN"


def main():
    gates = json.loads((VAL / "frozen_gates.json").read_text(encoding="utf-8"))
    min_bf = float(gates["min_raw_log_bf"])
    min_p = float(gates["min_posterior_prob"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _remap_id(cid: str) -> str:
        # Avoid colliding with prior CHT-UK-501..508 wave records; place v4.2 UK in CHT-UK-14xx
        if cid.startswith("CHT-UK-5"):
            return "CHT-UK-14" + cid[len("CHT-UK-5"):]
        return cid

    # 1. Copy v4.2 MENA & FR/UK plates & patches into canonical locations (remapping UK 5xx -> 14xx)
    for src_dir, pat in (
        (PROC / "v42_mena_plates", "CHT-MENA-17*.jpg"),
        (PROC / "v42_fruk_plates", "CHT-*.jpg"),
    ):
        if src_dir.exists():
            for jpg in sorted(src_dir.glob(pat)):
                dst_name = _remap_id(jpg.stem) + ".jpg"
                shutil.copy2(jpg, PLATES / dst_name)
    PATCHES.mkdir(parents=True, exist_ok=True)
    for src_dir, pat in (
        (PROC / "v42_mena_patches", "CHT-MENA-17*.npz"),
        (PROC / "v42_fruk_patches", "CHT-*.npz"),
    ):
        if src_dir.exists():
            for npz in sorted(src_dir.glob(pat)):
                dst_name = _remap_id(npz.stem) + ".npz"
                shutil.copy2(npz, PATCHES / dst_name)

    # 2. Load existing survivors & audit records
    sp = PROC / "chthonos_final_survivors.json"
    sdoc = json.loads(sp.read_text(encoding="utf-8"))
    existing = sdoc["candidates"]
    existing_ids = {c["candidate_id"] for c in existing}
    assert len(existing) == 80, f"Expected 80 existing v4.1 survivors, got {len(existing)}"

    def _load_cands(fn):
        raw = json.loads((PROC / fn).read_text(encoding="utf-8"))
        lst = raw["candidates"] if isinstance(raw, dict) else raw
        return {c["candidate_id"]: c for c in lst}

    cand_map = {}
    cand_map.update(_load_cands("v42_mena_wave20_candidates.json"))
    cand_map.update(_load_cands("v42_fr_uk_candidates.json"))

    mena_doc = json.loads((PROC / "v42_mena_wave20_verdicts.json").read_text(encoding="utf-8"))
    fruk_doc = json.loads((PROC / "v42_fr_uk_verdicts.json").read_text(encoding="utf-8"))
    all_v = list(mena_doc["verdicts"]) + list(fruk_doc["verdicts"])
    assert len(all_v) == 54, f"Expected 54 v4.2 verdicts (28 MENA + 26 FR/UK), got {len(all_v)}"

    ap = PROC / "chthonos_redteam_audit.json"
    adoc = json.loads(ap.read_text(encoding="utf-8"))
    records = adoc["audit_records"]
    rec_ids = {r.get("candidate_id") for r in records}
    assert len(records) == 897, f"Expected 897 existing audit records, got {len(records)}"

    promoted = []
    for v in all_v:
        orig_cid = v["candidate_id"]
        cid = _remap_id(orig_cid)
        c = dict(cand_map[orig_cid])
        c["candidate_id"] = cid
        st = _norm_status(v)
        c["redteam_status"] = st
        c["redteam_reason"] = (
            v.get("verdict_note")
            or v.get("redteam_rationale")
            or v.get("redteam_reason")
            or v.get("notes")
            or ""
        )
        if "detector_template_m" not in c:
            c["detector_template_m"] = float(v.get("detector_template_m") or v.get("diameter_m") or c.get("diameter_or_length_m") or 0.0)
        if "scores" not in c or not isinstance(c.get("scores"), dict):
            bs = c.get("bayesian_scores") if isinstance(c.get("bayesian_scores"), dict) else {}
            c["scores"] = {
                "raw_log_bf": float(bs.get("raw_log_bf", c.get("raw_log_bf", v.get("raw_log_bf", 0.0)))),
                "calibrated_log_bf": float(bs.get("calibrated_log_bf", bs.get("raw_log_bf", c.get("raw_log_bf", 0.0)))),
                "posterior_prob": float(bs.get("posterior_prob", c.get("posterior_prob", v.get("posterior_prob", 0.0)))),
                "snr_sigma": float(bs.get("snr_sigma", c.get("snr_sigma", v.get("snr_sigma", 0.0)))),
                "radial_or_ortho_score": float(bs.get("radial_or_ortho_score", c.get("radial_or_ortho_score", v.get("radial_or_ortho_score", 0.0)))),
            }
        sc = c.get("scores", {})
        bf = float(sc.get("raw_log_bf", v.get("raw_log_bf", 0.0)))
        p = float(sc.get("posterior_prob", v.get("posterior_prob", 0.0)))
        c["plate_path"] = f"docs/plates/{cid}.jpg"
        if not c.get("tile_npz_path"):
            c["tile_npz_path"] = f"data/processed/patches/{cid}.npz"
        if st == "IRONCLAD_SURVIVOR":
            assert bf >= min_bf and p >= min_p, f"{cid} fails locked Ironclad gate! BF={bf} P={p}"
            if v.get("diameter_or_length_m") is not None:
                c["diameter_or_length_m"] = float(v["diameter_or_length_m"])
            elif v.get("length_m") is not None:
                c["diameter_or_length_m"] = float(v["length_m"])
            if v.get("width_m") is not None:
                c["width_m"] = float(v["width_m"])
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

    assert len(promoted) == 9, f"Expected 9 promoted v4.2 survivors, got {len(promoted)}"
    merged = existing + promoted
    merged.sort(key=lambda x: float(x.get("scores", {}).get("raw_log_bf", 0.0)), reverse=True)

    t1 = sum(1 for x in merged if x.get("tier") == "TIER_1_IRONCLAD")
    t2 = sum(1 for x in merged if x.get("tier") == "TIER_2_VISUAL_PRIORITY")
    assert t1 == 86 and t2 == 3 and len(merged) == 89, f"Unexpected tiers: T1={t1} T2={t2} total={len(merged)}"
    assert len(records) == 951, f"Expected 951 audit records (897+54), got {len(records)}"

    sdoc["pipeline"] = "CHTHONOS v4.2 (Operation Nine Hundred)"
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
    adoc["pipeline"] = "CHTHONOS v4.2 (Operation Nine Hundred)"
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
    render_theater_master_plate("FRANCE_LIDAR_HD", [c for c in merged if c["theater"] == "FRANCE_LIDAR_HD"], PLATES / "theater_france_lidarhd_plate.jpg", base_dir=ROOT)
    render_global_master_plate(merged, PLATES / "chthonos_global_master_plate.jpg", base_dir=ROOT)

    print(
        f"v4.2 MERGE OK: {len(merged)} verified ({t1} T1 + {t2} T2), "
        f"{len(records)} audited ({kills} killed = {kills/len(records)*100:.1f}%, {holds} holds)"
    )


if __name__ == "__main__":
    main()
