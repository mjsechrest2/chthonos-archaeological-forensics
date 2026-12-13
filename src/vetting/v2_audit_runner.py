"""
CHTHONOS v2.0 ("Operation Stratigraphy") — Stream-Audit & Final Merge CLI.

Workflow:
1. `prepare <batch_json> --tag <tag>`:
   - Loads candidate dicts from a sweeper theater/batch JSON (supports list or
     `{"candidates": [...]}`).
   - Runs 5 automated Mundane-Null Competition tests + 100m spatial dedup check
     against all already-accepted Ironclad Survivors (v1.0 + v2.0 so far).
   - Renders 4-row visual audit contact sheets (`data/processed/v2_audit_sheets/<tag>_p*.jpg`)
     AND initial 6-panel Forensic Evidence Plates (`docs/plates/<cid>.jpg`).
   - Saves pre-triaged batch metadata to `data/processed/v2_audit_batches/<tag>.json`
     and prints a concise triage table.
2. `verdicts <verdicts_json>`:
   - Merges human-grade visual verdicts (`{cid: [status, reason]}` or
     `{cid: {"status": ..., "reason": ..., "morphology": ...}}`) into
     `data/processed/v2_redteam_verdicts.json` and re-renders final stamped
     6-panel Forensic Evidence Plates (`docs/plates/<cid>.jpg`) for every
     adjudicated candidate.
   - Enforces strict <=100m spatial deduplication: automatically blocks any
     `IRONCLAD_SURVIVOR` within 100m of an already-accepted Ironclad Survivor.
3. `finalize`:
   - Preserves ALL 205 locked v1.0 audit records (15 Ironclad Survivors, 7 Holds,
     183 Kills) 100% intact.
   - Merges all visually inspected v2.0 batches + verdicts.
   - Exports unified `chthonos_final_survivors.{json,csv,geojson}` and
     `chthonos_redteam_audit.{json,csv}`, Per-Theater Master Plates, updated
     Global Showcase Plate, and all Per-Theater Markdown Dossiers (`dossiers/*.md`).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .plate_generator import (
    render_audit_contact_sheet,
    render_candidate_plate,
)
from .redteam_audit import (
    THEATER_META,
    VALID_VERDICTS,
    apply_visual_verdicts,
    audit_candidate_batch,
    export_audit_and_catalogs,
    find_duplicate_survivor,
    generate_theater_dossiers,
)

BASE_DIR = Path(__file__).resolve().parents[2]
PROC_DIR = BASE_DIR / "data" / "processed"
BATCHES_DIR = PROC_DIR / "v2_audit_batches"
SHEETS_DIR = PROC_DIR / "v2_audit_sheets"
VERDICTS_FILE = PROC_DIR / "v2_redteam_verdicts.json"
V1_SNAPSHOT_FILE = PROC_DIR / "v1_redteam_audit_locked.json"


def ensure_v1_snapshot() -> Dict[str, Any]:
    """Snapshot the 205-record v1.0 audit once so v1.0 stays 100% preserved across re-runs."""
    if V1_SNAPSHOT_FILE.exists():
        return json.loads(V1_SNAPSHOT_FILE.read_text(encoding="utf-8"))
    cur_path = PROC_DIR / "chthonos_redteam_audit.json"
    data = json.loads(cur_path.read_text(encoding="utf-8"))
    V1_SNAPSHOT_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def load_verdicts() -> Dict[str, Dict[str, Any]]:
    if not VERDICTS_FILE.exists():
        return {}
    return json.loads(VERDICTS_FILE.read_text(encoding="utf-8"))


def save_verdicts(verdicts: Dict[str, Dict[str, Any]]) -> None:
    VERDICTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    VERDICTS_FILE.write_text(json.dumps(verdicts, indent=2), encoding="utf-8")


def load_candidates_from_json(path: Path) -> List[Dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for k in ("candidates", "audit_records", "items"):
            if isinstance(raw.get(k), list):
                return raw[k]
    raise ValueError(f"Unrecognized candidate JSON format in {path}")


def collect_accepted_survivors() -> List[Dict[str, Any]]:
    """Collect all locked v1.0 Ironclad Survivors + all v2.0 Ironclad Survivors accepted so far."""
    v1 = ensure_v1_snapshot()
    accepted = [
        r for r in v1.get("audit_records", [])
        if r.get("redteam_status") == "IRONCLAD_SURVIVOR"
    ]
    seen_ids = {r["candidate_id"] for r in accepted}
    verdicts = load_verdicts()

    if BATCHES_DIR.exists():
        for bf in sorted(BATCHES_DIR.glob("*.json")):
            data = json.loads(bf.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                continue
            for rec in data:
                cid = rec.get("candidate_id")
                v = verdicts.get(cid)
                if v and v.get("status") == "IRONCLAD_SURVIVOR" and cid not in seen_ids:
                    accepted.append(rec)
                    seen_ids.add(cid)
    return accepted


def cmd_prepare(batch_json: Path, tag: str, rows_per_sheet: int = 4, render_6panel: bool = True) -> None:
    ensure_v1_snapshot()
    cands = load_candidates_from_json(batch_json)
    accepted = collect_accepted_survivors()
    v1_ids = {r["candidate_id"] for r in ensure_v1_snapshot().get("audit_records", [])}

    # Filter out any candidate ID already in locked v1.0
    fresh = [c for c in cands if c.get("candidate_id") not in v1_ids]
    print(f"[{tag}] Loaded {len(cands)} candidates ({len(fresh)} new beyond locked v1.0).")

    audited = audit_candidate_batch(
        fresh,
        base_dir=BASE_DIR,
        plates_dir="docs/plates",
        render_plates=render_6panel,
    )

    # Check 100m spatial deduplication against all accepted Ironclad Survivors
    for c in audited:
        dup = find_duplicate_survivor(c, accepted, radius_m=100.0)
        c["dedup_hit"] = {"survivor_id": dup[0], "distance_m": dup[1]} if dup else None

    BATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out_batch = BATCHES_DIR / f"{tag}.json"
    out_batch.write_text(json.dumps(audited, indent=2), encoding="utf-8")

    # Render 4-row contact sheets for rapid 100% visual inspection
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    sheet_paths: List[Path] = []
    for i in range(0, len(audited), rows_per_sheet):
        chunk = audited[i : i + rows_per_sheet]
        page = i // rows_per_sheet + 1
        sp = SHEETS_DIR / f"{tag}_p{page:02d}.jpg"
        render_audit_contact_sheet(
            chunk,
            sp,
            base_dir=BASE_DIR,
            title=f"CHTHONOS v2.0 AUDIT SHEET | {tag} | Page {page} ({chunk[0]['candidate_id']}..{chunk[-1]['candidate_id']})",
        )
        sheet_paths.append(sp)

    # Print concise forensic summary table
    print(f"\n[{tag}] Contact sheets ({len(sheet_paths)}):")
    for sp in sheet_paths:
        print(f"  {sp}")
    print(f"\n{'CID':<14} {'THEATER':<22} {'MORPH':<20} {'D(m)':>5} {'dZ':>5} {'BF':>5} {'P':>5} {'SYM':>4} {'SLP':>4} {'TRIAGE/DEDUP'}")
    for c in audited:
        sc = c.get("scores", {}) or {}
        mn = c.get("mundane_null_audit", {}) or {}
        slp = mn.get("tests", {}).get("H_geology_karst_slope", {}).get("mean_slope_deg")
        slp_s = f"{slp:.1f}" if isinstance(slp, (int, float)) else "-"
        triage = mn.get("auto_triage", "")
        if c.get("dedup_hit"):
            triage = f"DUP<{c['dedup_hit']['survivor_id']}@{c['dedup_hit']['distance_m']}m>"
        elif mn.get("warnings"):
            triage += f" ({len(mn['warnings'])}w)"
        print(
            f"{c['candidate_id']:<14} {c.get('theater',''):<22} {str(c.get('morphology','')):<20} "
            f"{float(c.get('diameter_or_length_m',0) or 0):5.0f} {float(c.get('relief_amplitude_cm',0) or 0):5.0f} "
            f"{float(sc.get('calibrated_log_bf', sc.get('raw_log_bf',0)) or 0):5.1f} "
            f"{float(sc.get('posterior_prob',0) or 0):5.3f} "
            f"{float(sc.get('radial_or_ortho_score',0) or 0):4.2f} {slp_s:>4} {triage}"
        )


def cmd_verdicts(verdicts_json: Path, rerender: bool = True) -> None:
    ensure_v1_snapshot()
    incoming = json.loads(verdicts_json.read_text(encoding="utf-8"))
    store = load_verdicts()

    # Load all v2 candidates by ID for dedup & plate re-rendering
    v2_by_id: Dict[str, Dict[str, Any]] = {}
    if BATCHES_DIR.exists():
        for bf in sorted(BATCHES_DIR.glob("*.json")):
            data = json.loads(bf.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                continue
            for rec in data:
                v2_by_id[rec["candidate_id"]] = rec

    accepted = collect_accepted_survivors()
    accepted_ids = {r["candidate_id"] for r in accepted}

    applied_pairs: Dict[str, Tuple[str, str]] = {}
    for cid, val in incoming.items():
        if isinstance(val, (list, tuple)):
            status, reason = str(val[0]), str(val[1])
            morph_override = None
        elif isinstance(val, dict):
            status = str(val["status"])
            reason = str(val["reason"])
            morph_override = val.get("morphology")
        else:
            raise ValueError(f"Bad verdict entry for {cid}: {val}")

        if status not in VALID_VERDICTS:
            raise ValueError(f"Invalid verdict {status} for {cid}")

        cand = v2_by_id.get(cid)
        if status == "IRONCLAD_SURVIVOR" and cand is not None:
            dup = find_duplicate_survivor(cand, accepted, radius_m=100.0)
            if dup is not None:
                raise RuntimeError(
                    f"DEDUP GUARD BLOCKED {cid}: within {dup[1]}m of accepted survivor {dup[0]}!"
                )
            if cid not in accepted_ids:
                accepted.append(cand)
                accepted_ids.add(cid)

        store[cid] = {"status": status, "reason": reason}
        if morph_override:
            store[cid]["morphology"] = morph_override
        applied_pairs[cid] = (status, reason)

    save_verdicts(store)

    if rerender:
        to_render = []
        for cid in applied_pairs:
            if cid in v2_by_id:
                c = dict(v2_by_id[cid])
                if store[cid].get("morphology"):
                    c["morphology"] = store[cid]["morphology"]
                to_render.append(c)
        apply_visual_verdicts(to_render, applied_pairs, base_dir=BASE_DIR, rerender_plates=True)

    counts: Dict[str, int] = {}
    for v in applied_pairs.values():
        counts[v[0]] = counts.get(v[0], 0) + 1
    print(f"Applied {len(applied_pairs)} visual verdicts -> {counts} (total v2 verdicts stored: {len(store)})")


def _load_combined_sweep_stats() -> Dict[str, Dict[str, Any]]:
    """Aggregate tiles_screened & area_km2 across v1.0 + v2.0 sweep stat JSONs."""
    import re
    combined: Dict[str, Dict[str, float]] = {}
    stat_files = [
        PROC_DIR / "europe_sweep_stats.json",
        PROC_DIR / "global_sweep_stats.json",
        PROC_DIR / "v2_expansion_stats.json",
        PROC_DIR / "v2_new_nations_stats.json",
    ]
    for sf in stat_files:
        if not sf.exists():
            continue
        raw = json.loads(sf.read_text(encoding="utf-8"))
        theaters = raw.get("theaters", raw.get("by_theater", raw))
        if not isinstance(theaters, dict):
            continue
        for th_raw, st in theaters.items():
            if not isinstance(st, dict):
                continue
            th = re.sub(r"_WAVE\d+$", "", str(th_raw).upper())
            if th not in THEATER_META:
                continue
            d = combined.setdefault(th, {"tiles_screened": 0, "area_km2": 0.0, "raw_detections": 0})
            d["tiles_screened"] += int(
                st.get("tiles_screened") or st.get("zones_succeeded") or st.get("tiles_ok") or 0
            )
            d["area_km2"] += float(
                st.get("total_area_km2") or st.get("area_screened_km2") or st.get("area_km2") or 0.0
            )
            d["raw_detections"] += int(st.get("raw_detections") or 0)
    return combined


def cmd_finalize() -> None:
    v1 = ensure_v1_snapshot()
    v1_records: List[Dict[str, Any]] = list(v1.get("audit_records", []))
    v1_ids = {r["candidate_id"] for r in v1_records}
    verdicts = load_verdicts()

    v2_by_id: Dict[str, Dict[str, Any]] = {}
    if BATCHES_DIR.exists():
        for bf in sorted(BATCHES_DIR.glob("*.json")):
            data = json.loads(bf.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                continue
            for rec in data:
                cid = rec["candidate_id"]
                if cid not in v1_ids:
                    v2_by_id[cid] = rec

    pending = [cid for cid in v2_by_id if cid not in verdicts]
    if pending:
        raise RuntimeError(f"Cannot finalize with {len(pending)} un-audited v2 candidates: {pending[:10]}")

    # Apply visual verdicts to v2 records (plates already stamped, skip redundant re-render)
    verdict_pairs = {cid: (v["status"], v["reason"]) for cid, v in verdicts.items() if cid in v2_by_id}
    v2_list = []
    for cid in sorted(v2_by_id.keys()):
        c = dict(v2_by_id[cid])
        if verdicts[cid].get("morphology"):
            c["morphology"] = verdicts[cid]["morphology"]
        v2_list.append(c)
    v2_adjudicated = apply_visual_verdicts(v2_list, verdict_pairs, base_dir=BASE_DIR, rerender_plates=False)

    # Final deduplication assertion across ALL Ironclad Survivors (v1 + v2)
    merged = v1_records + v2_adjudicated
    ironclads = [r for r in merged if r.get("redteam_status") == "IRONCLAD_SURVIVOR"]
    checked: List[Dict[str, Any]] = []
    for s in ironclads:
        dup = find_duplicate_survivor(s, checked, radius_m=100.0)
        if dup is not None:
            raise RuntimeError(f"FINAL DEDUP VIOLATION: {s['candidate_id']} is {dup[1]}m from {dup[0]}!")
        checked.append(s)

    audit_payload = export_audit_and_catalogs(merged, base_dir=BASE_DIR, render_master_plates=True)
    sweep_stats = _load_combined_sweep_stats()
    dossiers = generate_theater_dossiers(audit_payload, base_dir=BASE_DIR, sweep_stats=sweep_stats)

    s = audit_payload["summary"]
    print(
        f"\n=== CHTHONOS v2.0 FINALIZED ===\n"
        f"Total Audited     : {s['total_audited']} (v1={len(v1_records)}, v2={len(v2_adjudicated)})\n"
        f"Ironclad Survivors: {s['ironclad_survivors']}\n"
        f"Provisional Holds : {s['provisional_holds']}\n"
        f"Total Killed      : {s['total_killed']} ({s['kill_rate_pct']}%)\n"
        f"Visual Coverage   : {s['visual_inspection_coverage_pct']}%\n"
        f"Dossiers Written  : {len(dossiers)}"
    )
    for th, st in sorted(audit_payload["by_theater"].items()):
        print(
            f"  {th:<24} audited={st['total_audited']:>3}  ironclad={st['ironclad_survivors']:>2}  "
            f"holds={st['provisional_holds']:>2}  kills={st['killed_total']:>3} ({st['kill_rate_pct']:>4.1f}%)"
        )


def main() -> None:
    p = argparse.ArgumentParser(description="CHTHONOS v2.0 Red-Team Stream-Audit Runner")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_prep = sub.add_parser("prepare", help="Pre-triage batch + render contact sheets & 6-panel plates")
    p_prep.add_argument("batch_json", type=Path)
    p_prep.add_argument("--tag", required=True)
    p_prep.add_argument("--rows", type=int, default=4)
    p_prep.add_argument("--no-6panel", action="store_true")

    p_verd = sub.add_parser("verdicts", help="Apply visual verdicts JSON & stamp plates")
    p_verd.add_argument("verdicts_json", type=Path)
    p_verd.add_argument("--no-rerender", action="store_true")

    sub.add_parser("finalize", help="Merge v1.0 + v2.0, export catalogs, master plates & dossiers")

    args = p.parse_args()
    if args.cmd == "prepare":
        cmd_prepare(args.batch_json, args.tag, rows_per_sheet=args.rows, render_6panel=not args.no_6panel)
    elif args.cmd == "verdicts":
        cmd_verdicts(args.verdicts_json, rerender=not args.no_rerender)
    elif args.cmd == "finalize":
        cmd_finalize()


if __name__ == "__main__":
    main()
