#!/usr/bin/env python3
"""
CHTHONOS v3.0 ("Operation Full-Spectrum") — Wave 8 Visual Red-Team Audit & Merge.

Applies 100% manual visual red-team verdicts for all 48 Wave 8 Tier-1 candidates
across 6 European LiDAR theaters (including new Theater 12: Germany Brandenburg DGM1),
runs automated mundane-null telemetry, re-renders all 48 Wave 8 6-panel plates with
final verdict badges, merges into chthonos_redteam_audit.{json,csv} and
chthonos_final_survivors.{json,csv,geojson} (preserving all 30 v1.0-v2.4 verified
discoveries 100% untouched), refreshes the Global Showcase Master Plate, and generates
dossiers/germany_brandenburg_dossier.md + updated affected dossiers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from src.vetting.plate_generator import render_candidate_plate, render_global_master_plate
from src.vetting.redteam_audit import (
    export_audit_and_catalogs,
    generate_theater_dossiers,
    run_mundane_null_competition,
)

# 100% manually verified visual verdicts for all 48 Wave 8 candidates
# Format: candidate_id -> (redteam_status, redteam_reason)
WAVE8_VERDICTS: Dict[str, Tuple[str, str]] = {
    # --- GERMANY BRANDENBURG (9/9 killed — honest scientific null) ---
    "CHT-BB-501": (
        "KILLED_NATURAL",
        "Visual audit (LGB 1m DGM1 VAT/SLRM/SVF + Esri optical): textbook Weichselian glacial kettle hole / wet bog (Soll / Kesselmoor) in Uckermark pine forest with open marshy depression visible in optical truth.",
    ),
    "CHT-BB-502": (
        "KILLED_NATURAL",
        "Visual audit (LGB 1m DGM1): irregular natural moraine undulations adjacent to a straight forestry road/ditch corridor; no discrete archaeological enclosure or barrow.",
    ),
    "CHT-BB-503": (
        "KILLED_NATURAL",
        "Visual audit (LGB 1m DGM1): large glacial kettle depression/pit offset west of crosshair while center sits on featureless flat woodland floor.",
    ),
    "CHT-BB-504": (
        "KILLED_MODERN",
        "Visual audit (LGB 1m DGM1): straight parallel forestry road and drainage ditch corridor cutting across natural moraine ridges in Schorfheide.",
    ),
    "CHT-BB-505": (
        "KILLED_MODERN",
        "Visual audit (LGB 1m DGM1 + Esri optical): modern road embankment and shoreline dike bordering a Havelland lake/pond.",
    ),
    "CHT-BB-506": (
        "KILLED_MODERN",
        "Visual audit (LGB 1m DGM1): textbook orthogonal forestry track and drainage ditch cross-junction in Schorfheide pine plantation.",
    ),
    "CHT-BB-507": (
        "KILLED_MODERN",
        "Visual audit (LGB 1m DGM1): orthogonal forestry road and drainage ditch intersection in Schorfheide pine plantation.",
    ),
    "CHT-BB-508": (
        "KILLED_NATURAL",
        "Visual audit (LGB 1m DGM1): irregular natural glacial moraine ridge along a forestry clearcut margin; no coherent monument geometry.",
    ),
    "CHT-BB-509": (
        "KILLED_MODERN",
        "Visual audit (LGB 1m DGM1): deep modern forestry drainage ditch and woodland track Y-junction in Barnim Chorin.",
    ),
    # --- NETHERLANDS AHN4 (7/7 killed) ---
    "CHT-NL-501": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m VAT/SLRM): modern forestry plantation compartment bounded by straight drainage ditches with faint natural sand-drift ridge inside.",
    ),
    "CHT-NL-502": (
        "KILLED_NATURAL",
        "Visual audit (AHN4 0.5m): irregular aeolian cover-sand dune blowouts beside a straight modern woodland path and shed in Dwingelderveld.",
    ),
    "CHT-NL-503": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m + Esri optical): braided modern sandy bridleways and heathland vehicle tracks in Loonse en Drunense Duinen.",
    ),
    "CHT-NL-504": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m + Esri optical): rectangular modern conifer plantation stand with LiDAR canopy-dropout stippling beside a drainage canal.",
    ),
    "CHT-NL-505": (
        "KILLED_MODERN",
        "Visual audit (AHN4 0.5m + Esri optical): modern agricultural silage clamp / linear earthen hedgerow bank at active field boundary.",
    ),
    "CHT-NL-506": (
        "KILLED_NATURAL",
        "Visual audit (AHN4 0.5m): natural meandering heathland pond (ven) shoreline embankment in Drenthe.",
    ),
    "CHT-NL-507": (
        "KILLED_NATURAL",
        "Visual audit (AHN4 0.5m): natural meandering heathland pond (ven) shoreline ridge in Drenthe.",
    ),
    # --- BELGIUM FLANDERS DHMV II (9/9 killed) ---
    "CHT-BE-501": (
        "KILLED_MODERN",
        "Visual audit (DHMV II 1m): straight forestry compartment road and drainage ditch intersection in Bosland Pijnven.",
    ),
    "CHT-BE-502": (
        "KILLED_MODERN",
        "Visual audit (DHMV II 1m + Esri optical): modern rectangular clearing/structure pad and circular pond adjacent to dense forestry plow furrows.",
    ),
    "CHT-BE-503": (
        "KILLED_NATURAL",
        "Visual audit (DHMV II 1m): irregular natural Campine inland sand-dune blowout intersected by forestry track in Bosland Pijnven.",
    ),
    "CHT-BE-504": (
        "KILLED_NATURAL",
        "Visual audit (DHMV II 1m): natural Campine inland sand-dune hummocks bisected by straight forestry track crossroad.",
    ),
    "CHT-BE-505": (
        "KILLED_MODERN",
        "Visual audit (DHMV II 1m + Esri optical): textbook agricultural field-corner drainage ditch intersection near Postel Abbey Woods.",
    ),
    "CHT-BE-506": (
        "KILLED_NATURAL",
        "Visual audit (DHMV II 1m): irregular natural Campine sand-dune ridges adjacent to straight forestry canal/road.",
    ),
    "CHT-BE-507": (
        "KILLED_MODERN",
        "Visual audit (DHMV II 1m): modern ditched/fenced forestry plantation parcel with dense parallel mechanical plow rows.",
    ),
    "CHT-BE-508": (
        "KILLED_MODERN",
        "Visual audit (DHMV II 1m): straight forestry tracks and drainage ditch junction in Postel Abbey Woods.",
    ),
    "CHT-BE-509": (
        "KILLED_NATURAL",
        "Visual audit (DHMV II 1m): irregular natural Campine inland sand-dune hummocks and blowout hollows beneath woodland canopy.",
    ),
    # --- ESTONIA MAA-AMET 1M (9/9 killed) ---
    "CHT-EE-501": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): modern agricultural field-clearance stone pile (kivihunnik) surrounded by active tractor plow lines on Saaremaa.",
    ),
    "CHT-EE-502": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): elongated linear field-edge agricultural stone clearance bank between active plowed fields.",
    ),
    "CHT-EE-503": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): dry-stone field wall and modern farm lane junction in East Valjala.",
    ),
    "CHT-EE-504": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): agricultural clearance cairn in active pasture immediately adjacent to modern farmstead and paddock walls.",
    ),
    "CHT-EE-505": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): modern agricultural boulder clearance pile (kivihunnik) with bright dumped limestone boulders in active plowed field.",
    ),
    "CHT-EE-506": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): small clearance mound positioned directly along a straight modern stone property wall.",
    ),
    "CHT-EE-507": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): irregular field-edge earth/stone dump at modern agricultural parcel corner.",
    ),
    "CHT-EE-508": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): small agricultural clearance mound in active pasture immediately beside modern farmstead.",
    ),
    "CHT-EE-509": (
        "KILLED_MODERN",
        "Visual audit (Maa-amet 1m + Esri optical): modern forest limestone/gravel quarry scrape and haul-road embankment on Saaremaa.",
    ),
    # --- WALES NRW 1M (6/6 killed) ---
    "CHT-WA-501": (
        "KILLED_MODERN",
        "Visual audit (Wales 1m DTM + Esri optical): modern farm track scrape and quarry scoop at stone field-wall junction on Rhossili Down.",
    ),
    "CHT-WA-502": (
        "KILLED_NATURAL",
        "Visual audit (6-panel zoom, Wales 1m DTM): natural interfluve knoll (+22m S of crosshair) framed by braided moorland erosion gullies/holloways on Cefn Bryn.",
    ),
    "CHT-WA-503": (
        "KILLED_NATURAL",
        "Visual audit (Wales 1m DTM): small irregular hummock directly bordering a moorland track/holloway and natural stream gully on Cefn Bryn.",
    ),
    "CHT-WA-504": (
        "KILLED_MODERN",
        "Visual audit (6-panel zoom, Wales 1m DTM + Esri optical): irregular rocky gorse/bracken hummock immediately adjacent to modern stone field wall and cottage on Rhossili Down.",
    ),
    "CHT-WA-505": (
        "KILLED_NATURAL",
        "Visual audit (Wales 1m DTM): elongated natural bedrock outcrop / glacial drumlin ridge in Anglesey pasture.",
    ),
    "CHT-WA-506": (
        "KILLED_MODERN",
        "Visual audit (Wales 1m DTM + Esri optical): stone field-wall termination and bedrock knoll immediately beside modern Anglesey farmstead.",
    ),
    # --- UK ENGLAND EA 1M (8/8 killed) ---
    "CHT-UK-501": (
        "KILLED_MODERN",
        "Visual audit (EA 1m DTM + Esri optical): historic/modern field hedgerow bank and farm track corner adjacent to Dorset cottage.",
    ),
    "CHT-UK-502": (
        "KILLED_MODERN",
        "Visual audit (6-panel zoom, EA 1m DTM): offset trackside mound (-25m W of crosshair) amid LiDAR TIN water-triangulation artifacts and linear heathland ditch on Beaulieu Heath.",
    ),
    "CHT-UK-503": (
        "KILLED_MODERN",
        "Visual audit (EA 1m DTM + Esri optical): linear modern hedgerow/earthen bank segment immediately north of Purbeck farm buildings.",
    ),
    "CHT-UK-504": (
        "KILLED_MODERN",
        "Visual audit (6-panel zoom, EA 1m DTM + Esri optical + Sentinel-2): steep-sided +65cm berm sitting directly on the straight E-W WWII RAF Beaulieu Airfield perimeter/runway track.",
    ),
    "CHT-UK-505": (
        "KILLED_NATURAL",
        "Visual audit (EA 1m DTM): natural woodland stream and drainage channel confluence in New Forest.",
    ),
    "CHT-UK-506": (
        "KILLED_MODERN",
        "Visual audit (EA 1m DTM + Esri optical): modern military/chalk vehicle track Y-junction on Salisbury Plain.",
    ),
    "CHT-UK-507": (
        "KILLED_NATURAL",
        "Visual audit (EA 1m DTM): natural heathland stream gully and track crossing in West New Forest.",
    ),
    "CHT-UK-508": (
        "KILLED_NATURAL",
        "Visual audit (EA 1m DTM): natural valley-floor stream erosion lobe in West New Forest.",
    ),
}


def main() -> None:
    proc_dir = ROOT / "data" / "processed"
    w8_data = json.loads((proc_dir / "v3_wave8_candidates.json").read_text(encoding="utf-8"))
    w8_cands: List[Dict[str, Any]] = w8_data["candidates"] if isinstance(w8_data, dict) else w8_data
    assert len(w8_cands) == 48, f"Expected 48 Wave 8 candidates, got {len(w8_cands)}"

    existing_audit = json.loads((proc_dir / "chthonos_redteam_audit.json").read_text(encoding="utf-8"))
    existing_records: List[Dict[str, Any]] = existing_audit.get("audit_records", [])
    existing_ids = {r["candidate_id"] for r in existing_records}

    # Remove any prior Wave 8 entries if re-running idempotently
    base_records = [r for r in existing_records if r["candidate_id"] not in WAVE8_VERDICTS]
    print(f"Base audit records (v1.0-v2.4): {len(base_records)} (survivors={sum(1 for r in base_records if r.get('redteam_status') == 'IRONCLAD_SURVIVOR')})")

    w8_audited: List[Dict[str, Any]] = []
    for c in w8_cands:
        cid = c["candidate_id"]
        assert cid in WAVE8_VERDICTS, f"Missing manual verdict for {cid}"
        status, reason = WAVE8_VERDICTS[cid]
        c = dict(c)
        c["wave"] = "v3.0_wave8"
        c["redteam_status"] = status
        c["redteam_reason"] = reason
        c["visual_inspected"] = True
        c["plate_path"] = f"docs/plates/{cid}.jpg"

        npz_path = ROOT / c["tile_npz_path"]
        c["mundane_null_audit"] = run_mundane_null_competition(c, npz_path)

        # Re-render plate with final KILLED badge
        render_candidate_plate(c, npz_path, ROOT / c["plate_path"], dpi=145)
        w8_audited.append(c)

    merged = base_records + w8_audited
    print(f"Merged total audited records: {len(merged)} (Wave 8 added: {len(w8_audited)})")

    # Export updated audit & survivors (render_master_plates=False first so we only refresh Global plate)
    audit_payload = export_audit_and_catalogs(merged, ROOT, render_master_plates=False)

    # Preserve tier-2 count metadata in summary for portal/PDF transparency
    survivors = [r for r in merged if r.get("redteam_status") == "IRONCLAD_SURVIVOR"]
    n_t2 = sum(1 for s in survivors if s.get("tier") == "TIER_2_VISUAL_PRIORITY")
    audit_payload["summary"]["visual_priority_tier2"] = n_t2
    audit_payload["summary"]["verified_discoveries_total"] = len(survivors)
    (proc_dir / "chthonos_redteam_audit.json").write_text(
        json.dumps(audit_payload, indent=2), encoding="utf-8"
    )

    # Refresh Global Master Plate with v3.0 header
    top_global: List[Dict[str, Any]] = []
    seen_th = set()
    surv_sorted = sorted(
        survivors,
        key=lambda x: float((x.get("scores") or {}).get("raw_log_bf", 0.0)),
        reverse=True,
    )
    for s in surv_sorted:
        th = s.get("theater")
        if th not in seen_th:
            top_global.append(s)
            seen_th.add(th)
    render_global_master_plate(
        top_global,
        ROOT / "docs/plates/chthonos_global_master_plate.jpg",
        base_dir=ROOT,
    )
    print(f"Refreshed chthonos_global_master_plate.jpg with {len(top_global)} flagship theaters")

    # Generate/update all per-theater Markdown dossiers (including new germany_brandenburg_dossier.md!)
    written = generate_theater_dossiers(audit_payload, ROOT)
    print(f"Updated {len(written)} dossiers (incl. germany_brandenburg_dossier.md)")
    print("Final Summary:", json.dumps(audit_payload["summary"], indent=2))


if __name__ == "__main__":
    main()
