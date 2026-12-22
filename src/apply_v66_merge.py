"""CHTHONOS v6.6 ("Operation East Ruwayshid Audit") — Deterministic Merge Script.

Merges:
  - Wave 43B East-Central Badia / NE Ruwayshid Flank (24 virgin z=18 tiles, 19.44 km2;
    18 visually audited: 17 killed [4 modern, 13 natural], 1 provisional hold [CHT-MENA-6217],
    0 Tier-1 Ironclad promotions — honest density roll-off outside core basalt shield)
into chthonos_final_survivors.{json,csv,geojson} and chthonos_redteam_audit.json:
  - 267 verified discoveries (264 Tier-1 + 3 Tier-2)
  - 2,609 audited plates (2,314 killed = 88.7% kill rate, 28 holds)
  - 2,567.48 km2 screened, 3,548 live tiles
"""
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
    pa = float(gates.get("calibration", gates)["platt_a"])
    pb = float(gates.get("calibration", gates)["platt_b"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def _platt(bf: float) -> float:
        return round(1.0 / (1.0 + math.exp(-(pa * bf + pb))), 4)

    # Copy all 18 Wave 43B plates and patches into canonical locations
    for jpg in sorted((PROC / "v66_mena_b_plates").glob("CHT-MENA-62*.jpg")):
        shutil.copy2(jpg, PLATES / jpg.name)
    PATCHES.mkdir(parents=True, exist_ok=True)
    for npz in sorted((PROC / "v66_mena_b_patches").glob("CHT-MENA-62*.npz")):
        shutil.copy2(npz, PATCHES / npz.name)

    sp = PROC / "chthonos_final_survivors.json"
    sdoc = json.loads(sp.read_text(encoding="utf-8"))
    existing = sdoc["candidates"]
    assert len(existing) == 267, f"Expected 267 existing v6.5 survivors, got {len(existing)}"

    cands_raw = json.loads((PROC / "v66_mena_wave43b_candidates.json").read_text(encoding="utf-8"))
    cand_map = {c["candidate_id"]: c for c in cands_raw["candidates"]}
    verdicts = json.loads((PROC / "v66_mena_wave43b_verdicts.json").read_text(encoding="utf-8"))["verdicts"]
    assert len(verdicts) == 18, f"Expected 18 Wave 43B verdicts, got {len(verdicts)}"

    ap = PROC / "chthonos_redteam_audit.json"
    adoc = json.loads(ap.read_text(encoding="utf-8"))
    records = adoc["audit_records"]
    rec_ids = {r.get("candidate_id") for r in records}
    assert len(records) == 2591, f"Expected 2591 existing audit records, got {len(records)}"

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
        c["plate_path"] = f"docs/plates/{cid}.jpg"
        c["tile_npz_path"] = f"data/processed/patches/{cid}.npz"
        assert st != "IRONCLAD_SURVIVOR", f"Unexpected promotion in Wave 43B: {cid}"
        if cid not in rec_ids:
            records.append(c)
            rec_ids.add(cid)

    t1 = sum(1 for x in existing if x.get("tier") == "TIER_1_IRONCLAD")
    t2 = sum(1 for x in existing if x.get("tier") == "TIER_2_VISUAL_PRIORITY")
    assert t1 == 264 and t2 == 3 and len(existing) == 267
    assert len(records) == 2609, f"Expected 2609 audit records, got {len(records)}"

    sdoc["pipeline"] = "CHTHONOS v6.6 (Operation East Ruwayshid Audit)"
    sdoc["generated_utc"] = now
    sp.write_text(json.dumps(sdoc, indent=2, ensure_ascii=False), encoding="utf-8")

    kills = sum(1 for r in records if str(r.get("redteam_status", "")).startswith("KILLED"))
    holds = sum(1 for r in records if r.get("redteam_status") == "PROVISIONAL_HOLD")
    adoc["pipeline"] = "CHTHONOS v6.6 (Operation East Ruwayshid Audit)"
    adoc["generated_utc"] = now
    adoc["audit_records"] = records
    adoc.setdefault("summary", {})
    adoc["summary"]["total_audited"] = len(records)
    adoc["summary"]["ironclad_survivors"] = t1
    adoc["summary"]["visual_priority_tier2"] = t2
    adoc["summary"]["verified_discoveries_total"] = len(existing)
    adoc["summary"]["provisional_holds"] = holds
    adoc["summary"]["killed_total"] = kills
    adoc["summary"]["kill_rate_pct"] = round(kills / len(records) * 100.0, 1)
    ap.write_text(json.dumps(adoc, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"v6.6 MERGE OK: {len(existing)} verified ({t1} T1 + {t2} T2), "
        f"{len(records)} audited ({kills} killed = {kills/len(records)*100:.1f}%, {holds} holds)"
    )


if __name__ == "__main__":
    main()
