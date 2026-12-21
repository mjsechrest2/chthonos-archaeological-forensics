"""CHTHONOS v5.1 — 169/169 Literature Cross-Match & 27-Hold Queue Refresh.

1. Reuses the 152 verified entries from v50_literature_crossmatch_152.json
   and runs live 6-language Wikipedia + Wikidata SPARQL (timeout=45s) via
   src/core/novelty.py on the 17 new v5.0 Jordan discoveries (Wave 28A + 28B).
2. Rebuilds provisional_holds_queue.json and provisional_holds_review_queue.md
   directly from chthonos_redteam_audit.json (read-only), harmonized to locked
   Platt curve (a=0.15391, b=-0.682045), verifying all 27 live plate URLs.
"""

from __future__ import annotations

import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.core.novelty import (
    DEFAULT_WIKI_LANGS,
    classify_novelty_distance,
    query_wikidata_around,
    query_wikipedia_geosearch,
    summarize_novelty_results,
)

NEW_IDS = [
    "CHT-MENA-3201",
    "CHT-MENA-3203",
    "CHT-MENA-3205",
    "CHT-MENA-3206",
    "CHT-MENA-3215",
    "CHT-MENA-3219",
    "CHT-MENA-3223",
    "CHT-MENA-3226",
    "CHT-MENA-3228",
    "CHT-MENA-3232",
    "CHT-MENA-3307",
    "CHT-MENA-3309",
    "CHT-MENA-3313",
    "CHT-MENA-3324",
    "CHT-MENA-3327",
    "CHT-MENA-3328",
    "CHT-MENA-3329",
]

PLATT_A = 0.15391
PLATT_B = -0.682045

ARCHIVE_MAP = {
    "BELGIUM_FLANDERS_DHMV": "Onroerend Erfgoed Geoportaal / Ferraris (1777)",
    "NETHERLANDS_AHN4": "Archis 3 (RCE) / Topotijdreis 1900-1950 maps",
    "UK_ENGLAND_LIDAR": "County HER (e.g., Dorset/Hampshire) / Historic England APs",
    "SCOTLAND_LIDAR_1M": "HES Canmore / NLS 19th-c. OS maps",
    "SPAIN_CNIG_MDT_2M": "Vuelo Americano Serie B (1956-57) / Catastro / Palencia HER",
    "SWITZERLAND_ALTI3D": "Cantonal Archaeology / swisstopo Zeitreise",
    "ESTONIA_MAAAMET_1M": "Maa-amet Cultural Monuments Registry",
    "FRANCE_LIDAR_HD": "Patriarche (SRA/DRAC) / IGN Remonter le temps (1950s)",
    "MENA_ARID": "EAMENA / APAAME / MEGA-Jordan",
    "SOUTH_AMERICA_ANDEAN": "Regional Heritage Registry & Historical Aerials",
    "GERMANY_NRW_DGM": "LVR/LWL Bodendenkmalpflege / TIM-online NRW historical maps",
}

PLATE_BASE = "https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates"


def platt_prob(raw_log_bf: float) -> float:
    z = PLATT_A * raw_log_bf + PLATT_B
    return 1.0 / (1.0 + math.exp(-z))


def retry_call(fn, *args, retries: int = 3, delay: float = 2.0, **kwargs):
    last_err = None
    for attempt in range(retries):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            last_err = exc
            msg = str(exc)
            wait = delay * (2 ** attempt)
            print(f"    [retry {attempt+1}/{retries}] {msg[:120]} — waiting {wait:.1f}s", flush=True)
            time.sleep(wait)
    raise last_err


def run_crossmatch_169() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    print("=== [1/2] Running 169/169 Secondary Literature Cross-Match ===")
    v50_path = ROOT / "data" / "processed" / "v50_literature_crossmatch_152.json"
    surv_path = ROOT / "data" / "processed" / "chthonos_final_survivors.json"

    v50 = json.loads(v50_path.read_text(encoding="utf-8"))
    surv = json.loads(surv_path.read_text(encoding="utf-8"))

    reused_records: list[dict[str, Any]] = list(v50["results"])
    surv_by_id = {c["candidate_id"]: c for c in surv["candidates"]}

    # Sanity check: ensure NEW_IDS matches exact diff between survivors and v50
    v50_ids = {r["candidate_id"] for r in reused_records}
    surv_ids = set(surv_by_id.keys())
    assert set(NEW_IDS) == (surv_ids - v50_ids), (
        f"NEW_IDS mismatch: diff={sorted(surv_ids - v50_ids)}"
    )
    assert len(v50_ids - surv_ids) == 0, f"Removed IDs found: {sorted(v50_ids - surv_ids)}"

    new_records: list[dict[str, Any]] = []
    wp_ok = 0
    wp_err = 0
    wd_ok = 0
    wd_err = 0
    notes: list[str] = []

    for cid in NEW_IDS:
        c = surv_by_id[cid]
        lat = float(c["lat"])
        lon = float(c["lon"])
        print(f"  Querying {cid} ({lat:.6f}, {lon:.6f}) [{c.get('wave')}]...", flush=True)

        all_hits: list[dict[str, Any]] = []
        for lang in DEFAULT_WIKI_LANGS:
            try:
                hits = retry_call(
                    query_wikipedia_geosearch,
                    lat,
                    lon,
                    lang=lang,
                    radius_m=1000,
                    timeout=20,
                    retries=3,
                    delay=1.5,
                )
                all_hits.extend(hits)
                wp_ok += 1
            except Exception as exc:
                wp_err += 1
                notes.append(f"{cid} wikipedia:{lang} error: {exc}")
            time.sleep(0.15)

        try:
            wd_hits = retry_call(
                query_wikidata_around,
                lat,
                lon,
                radius_m=1000,
                timeout=45,
                retries=4,
                delay=3.0,
            )
            all_hits.extend(wd_hits)
            wd_ok += 1
        except Exception as exc:
            wd_err += 1
            notes.append(f"{cid} wikidata error: {exc}")
        time.sleep(0.8)

        all_hits.sort(key=lambda h: h["distance_m"])
        nearest = all_hits[0]["distance_m"] if all_hits else None
        cls = classify_novelty_distance(nearest)
        hits_le_150 = [h for h in all_hits if h["distance_m"] <= 150.0]
        hits_150_500 = [h for h in all_hits if 150.0 < h["distance_m"] <= 500.0]
        hits_500_1000 = [h for h in all_hits if 500.0 < h["distance_m"] <= 1000.0]

        rec = {
            "candidate_id": cid,
            "country": c.get("country", "Jordan"),
            "theater": c.get("theater", "MENA_ARID"),
            "region": c.get("region", ""),
            "wave": c.get("wave", ""),
            "morphology": c.get("morphology", ""),
            "tier": c.get("tier", "TIER_1_IRONCLAD"),
            "lat": lat,
            "lon": lon,
            "raw_log_bf": round(float(c.get("raw_log_bf", 0.0)), 3),
            "posterior_prob": round(float(c.get("posterior_prob", 0.0)), 4),
            "nearest_hit_m": nearest,
            "classification": cls,
            "hit_counts": {
                "le_150m": len(hits_le_150),
                "m_150_500": len(hits_150_500),
                "m_500_1000": len(hits_500_1000),
                "total_le_1000m": len(all_hits),
            },
            "hits_le_500m": hits_le_150 + hits_150_500,
            "hits_500_1000m": hits_500_1000,
        }
        new_records.append(rec)
        print(f"    -> {cls} | nearest={nearest} | total_hits={len(all_hits)}", flush=True)

    combined = reused_records + new_records
    summary = summarize_novelty_results(combined)
    mena_records = [
        r
        for r in combined
        if "MENA" in str(r.get("theater", ""))
        or str(r.get("candidate_id", "")).startswith("CHT-MENA-")
    ]
    mena_summary = summarize_novelty_results(mena_records)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    out = {
        "version": "v5.1",
        "generated_utc": now_utc,
        "total_sites": len(combined),
        "reused_from_v50": len(reused_records),
        "new_sites_queried": len(new_records),
        "new_wp_queries_ok": wp_ok,
        "new_wp_queries_err": wp_err,
        "new_wd_queries_ok": wd_ok,
        "new_wd_queries_err": wd_err,
        "summary": summary,
        "mena_summary": mena_summary,
        "notes": notes,
        "results": combined,
    }

    json_out = ROOT / "data" / "processed" / "v51_literature_crossmatch_169.json"
    json_out.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Saved {json_out}")

    # Build crisp Markdown report
    md_lines = [
        "# CHTHONOS v5.1 — 169/169 Open-Literature Novelty Cross-Match Report",
        "",
        f"- **Generated (UTC):** `{now_utc}`",
        f"- **Total Verified Discoveries Evaluated:** `{len(combined)} / 169` (`{len(reused_records)}` reused from `v50_literature_crossmatch_152.json` + `{len(new_records)}` newly queried live v5.0 Jordan sites)",
        f"- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`{wp_ok}/{len(new_records)*len(DEFAULT_WIKI_LANGS)}` OK** (`{wp_err}` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`{wd_ok}/{len(new_records)}` OK** (`{wd_err}` errors)",
        "- **Source Module:** `src/core/novelty.py` (unmodified)",
        "",
        "## Aggregate Novelty Band Summary",
        "",
        "| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| **Global (All 19 Theaters)** | **{summary['total_sites']}** | **{summary['direct_hits_le_150m']}** ({summary['pct_direct_le_150m']:.1f}%) | {summary['nearby_context_150_500m']} | {summary['context_500_1000m']} | {summary['no_hit_gt_1000m']} | **{summary['completely_unrecorded_gt_500m']} ({summary['pct_unrecorded_gt_500m']:.1f}%)** |",
        f"| **MENA Arid Subset (Jordan + Saudi Arabia)** | **{mena_summary['total_sites']}** | **{mena_summary['direct_hits_le_150m']}** ({mena_summary['pct_direct_le_150m']:.1f}%) | {mena_summary['nearby_context_150_500m']} | {mena_summary['context_500_1000m']} | {mena_summary['no_hit_gt_1000m']} | **{mena_summary['completely_unrecorded_gt_500m']} ({mena_summary['pct_unrecorded_gt_500m']:.1f}%)** |",
        "",
        "## Newly Queried v5.0 Jordan Discoveries (17 Sites — Wave 28A + Wave 28B)",
        "",
        "| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |",
        "|---|---|---|---|---:|---:|---:|---:|---|",
    ]

    hit_notes = []
    for r in new_records:
        nh = f"{r['nearest_hit_m']:.1f}" if r["nearest_hit_m"] is not None else "—"
        th = r["hit_counts"]["total_le_1000m"]
        md_lines.append(
            f"| `{r['candidate_id']}` | `{r['wave']}` | `{r['lat']:.6f}, {r['lon']:.6f}` | {r['region']} | {r['raw_log_bf']:.2f} | {r['posterior_prob']*100:.1f}% | {nh} | {th} | `{r['classification']}` |"
        )
        all_h = r["hits_le_500m"] + r["hits_500_1000m"]
        if all_h:
            desc = "; ".join(
                f"{h['source']} `{h['qid'] or h['pageid']}` ({h['title']}, {h.get('instance_of') or 'n/a'}) at `{h['distance_m']:.1f} m`"
                for h in all_h
            )
            hit_notes.append(f"- **`{r['candidate_id']}`:** {desc}")

    if hit_notes:
        md_lines.extend(["", "### Hits Returned Within 1,000 m (New 17 Sites)", *hit_notes])
    else:
        md_lines.extend([
            "",
            "> All `17 / 17` newly queried v5.0 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).",
        ])

    if notes:
        md_lines.extend(["", "### Query Notes / Errors", *[f"- {n}" for n in notes]])

    md_lines.extend([
        "",
        "## Caveat",
        "",
        "This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.",
        "",
    ])

    md_out = ROOT / "dossiers" / "v51_literature_crossmatch_169.md"
    md_out.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"  Saved {md_out}")
    return out, new_records


def refresh_holds_queue() -> dict[str, Any]:
    print("\n=== [2/2] Refreshing 27-Hold Provisional Queue & Verifying Live Plates ===")
    audit_path = ROOT / "data" / "processed" / "chthonos_redteam_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8"))

    raw_holds = [
        r
        for r in audit["audit_records"]
        if str(r.get("verdict") or r.get("redteam_status") or "").upper()
        == "PROVISIONAL_HOLD"
    ]
    print(f"  Found {len(raw_holds)} PROVISIONAL_HOLD records in audit log.")

    holds: list[dict[str, Any]] = []
    session = requests.Session()
    session.headers.update({"User-Agent": "CHTHONOS-Plate-Verifier/5.1"})
    ok_200 = 0

    for r in raw_holds:
        cid = r.get("candidate_id") or r.get("id")
        theater = r.get("theater", "")
        raw_bf = r.get("raw_log_bf")
        if raw_bf is None:
            raw_bf = 0.0
        raw_bf_f = float(raw_bf)
        p_harm = round(platt_prob(raw_bf_f), 4)
        snr = r.get("snr_sigma")
        snr_f = round(float(snr), 2) if snr is not None else 0.0
        plate_url = f"{PLATE_BASE}/{cid}.jpg"

        try:
            resp = session.head(plate_url, timeout=15, allow_redirects=True)
            status = resp.status_code
            if status == 405 or status == 403:
                resp = session.get(plate_url, timeout=15, stream=True)
                status = resp.status_code
                resp.close()
        except Exception:
            status = 0

        if status == 200:
            ok_200 += 1

        reason = (r.get("redteam_reason") or r.get("redteam_notes") or "").strip()
        holds.append(
            {
                "candidate_id": cid,
                "theater": theater,
                "country": r.get("country", "") or "",
                "region": r.get("region", "") or "",
                "lat": float(r.get("lat", 0.0)),
                "lon": float(r.get("lon", 0.0)),
                "morphology": r.get("morphology", "") or "",
                "raw_log_bf": round(raw_bf_f, 2),
                "posterior_prob": p_harm,
                "snr_sigma": snr_f,
                "recommended_archive": ARCHIVE_MAP.get(
                    theater, "Regional Heritage Registry & Historical Aerials"
                ),
                "plate_url": plate_url,
                "plate_http_status": status,
                "redteam_reason": reason,
            }
        )
        print(f"    {cid:<14} BF={raw_bf_f:>5.2f} P={p_harm*100:>4.1f}% HTTP {status}")

    # Sort descending by raw_log_bf, then candidate_id ascending for deterministic tie-break
    holds.sort(key=lambda h: (-h["raw_log_bf"], h["candidate_id"]))
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    out = {
        "version": "v5.1",
        "generated_utc": now_utc,
        "total_holds": len(holds),
        "plates_live_http_200": ok_200,
        "platt_params": {"a": PLATT_A, "b": PLATT_B},
        "holds": holds,
    }
    json_out = ROOT / "data" / "processed" / "provisional_holds_queue.json"
    json_out.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Saved {json_out} ({ok_200}/{len(holds)} HTTP 200)")

    md_lines = [
        "# CHTHONOS — Provisional Holds Priority Review Queue",
        "",
        f"- **Generated (UTC):** `{now_utc}`",
        f"- **Total Holds:** `{len(holds)}` (NOT counted in the 169 verified Ironclad/Tier-2 discoveries)",
        f"- **Live Plates Verified HTTP 200:** `{ok_200} / {len(holds)}`",
        f"- **Calibration:** All `posterior_prob` values harmonized to locked Platt curve (`a={PLATT_A}, b={PLATT_B}`).",
        "",
        "| Rank | ID | Theater | WGS84 (Lat, Lon) | BF | Platt P | SNR (σ) | Recommended Archive | Plate |",
        "|---:|---|---|---|---:|---:|---:|---|---|",
    ]
    for idx, h in enumerate(holds, 1):
        md_lines.append(
            f"| {idx} | `{h['candidate_id']}` | `{h['theater']}` | `{h['lat']:.6f}, {h['lon']:.6f}` | {h['raw_log_bf']:.2f} | {h['posterior_prob']*100:.1f}% | {h['snr_sigma']:.2f} | {h['recommended_archive']} | [Plate]({h['plate_url']}) (HTTP {h['plate_http_status']}) |"
        )
    md_lines.append("")

    md_out = ROOT / "dossiers" / "provisional_holds_review_queue.md"
    md_out.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"  Saved {md_out}")
    return out


if __name__ == "__main__":
    xm, new_recs = run_crossmatch_169()
    hq = refresh_holds_queue()
    print("\n=== DONE ===")
    print("Global 169/169 summary:", json.dumps(xm["summary"]))
    print("MENA 140/140 summary:", json.dumps(xm["mena_summary"]))
    print(f"Holds: {hq['total_holds']} total, {hq['plates_live_http_200']}/{hq['total_holds']} HTTP 200")
