"""CHTHONOS Automated Release Sync & ID-Collision Guard.

Catches the exact drift bugs seen across rapid multi-wave releases:
  1. Version / PDF filename drift between build scripts, CI workflow, and tests.
  2. Duplicate candidate_ids in survivors or red-team audit log.
  3. Missing nested `scores` dicts or missing `plate_path` / `tile_npz_path` files.
  4. Provides `next_safe_id_number(prefix, audit_records)` so new sweeps never collide.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
CI_YML = ROOT / ".github" / "workflows" / "chthonos_ci.yml"


def next_safe_id_number(prefix: str, existing_ids: Iterable[str]) -> int:
    """Return max numeric suffix + 1 for IDs matching `<prefix><digits>`."""
    pat = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    max_n = 0
    for cid in existing_ids:
        m = pat.match(str(cid))
        if m:
            max_n = max(max_n, int(m.group(1)))
    return max_n + 1


def check_sync() -> list[str]:
    errors: list[str] = []

    sdoc = json.loads((PROC / "chthonos_final_survivors.json").read_text(encoding="utf-8"))
    adoc = json.loads((PROC / "chthonos_redteam_audit.json").read_text(encoding="utf-8"))
    survivors = sdoc["candidates"]
    audit_records = adoc["audit_records"]

    # 1. Version / PDF sync across CI & build_pdf_dossier.py & plate_generator.py
    pdf_txt = (ROOT / "src" / "build_pdf_dossier.py").read_text(encoding="utf-8")
    m_pdf = re.search(r"CHTHONOS_v(\d+_\d+)_Discovery_Dossier\.pdf", pdf_txt)
    if not m_pdf:
        errors.append("Could not detect PDF filename in src/build_pdf_dossier.py")
    else:
        expected_pdf = f"CHTHONOS_v{m_pdf.group(1)}_Discovery_Dossier.pdf"
        ci_txt = CI_YML.read_text(encoding="utf-8")
        if expected_pdf not in ci_txt:
            errors.append(f"CI workflow missing expected PDF check: {expected_pdf}")
        if not (DOCS / "data" / expected_pdf).exists():
            errors.append(f"Missing generated PDF: docs/data/{expected_pdf}")

    # 2. Unique candidate_ids
    surv_ids = [c["candidate_id"] for c in survivors]
    if len(surv_ids) != len(set(surv_ids)):
        errors.append("Duplicate candidate_id found in chthonos_final_survivors.json")

    audit_ids = [r.get("candidate_id") for r in audit_records]
    if len(audit_ids) != len(set(audit_ids)):
        errors.append("Duplicate candidate_id found in chthonos_redteam_audit.json")

    # 3. Required nested `scores` & existing assets for every survivor
    for c in survivors:
        cid = c["candidate_id"]
        sc = c.get("scores")
        if not isinstance(sc, dict):
            errors.append(f"{cid}: missing nested 'scores' dict")
        else:
            for k in ("raw_log_bf", "posterior_prob", "snr_sigma"):
                if k not in sc or sc[k] is None:
                    errors.append(f"{cid}: scores missing '{k}'")
            # Enforce locked Platt calibration consistency (platt_a=0.15391, platt_b=-0.682045)
            if sc.get("raw_log_bf") is not None and sc.get("posterior_prob") is not None:
                import math
                gates_p = ROOT / "data" / "validation" / "frozen_gates.json"
                if gates_p.exists():
                    gates = json.loads(gates_p.read_text(encoding="utf-8"))
                    pa = float(gates.get("calibration", gates)["platt_a"])
                    pb = float(gates.get("calibration", gates)["platt_b"])
                    exp_p = 1.0 / (1.0 + math.exp(-(pa * float(sc["raw_log_bf"]) + pb)))
                    if abs(float(sc["posterior_prob"]) - exp_p) > 0.02:
                        errors.append(
                            f"{cid}: uncalibrated posterior_prob={sc['posterior_prob']} "
                            f"(expected Platt {exp_p:.4f} for BF={sc['raw_log_bf']})"
                        )
        if c.get("tier") not in ("TIER_1_IRONCLAD", "TIER_2_VISUAL_PRIORITY"):
            errors.append(f"{cid}: invalid tier={c.get('tier')!r}")
        plate = c.get("plate_path") or f"docs/plates/{cid}.jpg"
        if not (ROOT / plate).exists():
            errors.append(f"{cid}: missing plate {plate}")
        if (PROC / "patches").exists():
            npz = c.get("tile_npz_path")
            if not npz or not (ROOT / npz).exists():
                errors.append(f"{cid}: missing tile_npz_path {npz!r}")

    return errors


def main() -> int:
    errs = check_sync()
    if errs:
        print("RELEASE SYNC ERRORS:")
        for e in errs:
            print("  -", e)
        return 1
    adoc = json.loads((PROC / "chthonos_redteam_audit.json").read_text(encoding="utf-8"))
    ids = [r.get("candidate_id", "") for r in adoc["audit_records"]]
    print("RELEASE SYNC OK — next safe prefixes:", {
        "CHT-MENA-": next_safe_id_number("CHT-MENA-", ids),
        "CHT-FR-": next_safe_id_number("CHT-FR-", ids),
        "CHT-UK-": next_safe_id_number("CHT-UK-", ids),
        "CHT-NL-": next_safe_id_number("CHT-NL-", ids),
        "CHT-BE-": next_safe_id_number("CHT-BE-", ids),
        "CHT-ES-": next_safe_id_number("CHT-ES-", ids),
        "CHT-PL-": next_safe_id_number("CHT-PL-", ids),
    })
    return 0


if __name__ == "__main__":
    sys.exit(main())
