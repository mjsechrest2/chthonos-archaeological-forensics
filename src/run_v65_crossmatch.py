"""CHTHONOS v6.5 — 265/265 Open-Literature Novelty Cross-Match.

Reuses the 258 verified entries from v64_literature_crossmatch_258.json and
runs live 6-language Wikipedia + Wikidata SPARQL (timeout=45s) via
src/core/novelty.py on the 7 new v6.4 Jordan discoveries (Wave 42A).
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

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
    "CHT-MENA-6003",
    "CHT-MENA-6006",
    "CHT-MENA-6007",
    "CHT-MENA-6011",
    "CHT-MENA-6020",
    "CHT-MENA-6022",
    "CHT-MENA-6034",
]


def retry_call(fn, *args, retries: int = 3, delay: float = 2.0, **kwargs):
    last_err = None
    for attempt in range(retries):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            last_err = exc
            wait = delay * (2 ** attempt)
            print(f"    [retry {attempt+1}/{retries}] {str(exc)[:120]} — waiting {wait:.1f}s", flush=True)
            time.sleep(wait)
    raise last_err


def main() -> None:
    print("=== Running CHTHONOS v6.5 — 265/265 Literature Cross-Match ===", flush=True)
    v64_path = ROOT / "data" / "processed" / "v64_literature_crossmatch_258.json"
    surv_path = ROOT / "data" / "processed" / "chthonos_final_survivors.json"

    v64 = json.loads(v64_path.read_text(encoding="utf-8"))
    surv = json.loads(surv_path.read_text(encoding="utf-8"))

    reused_records: list[dict[str, Any]] = list(v64["results"])
    surv_by_id = {c["candidate_id"]: c for c in surv["candidates"]}

    v64_ids = {r["candidate_id"] for r in reused_records}
    surv_ids = set(surv_by_id.keys())
    assert set(NEW_IDS) == (surv_ids - v64_ids), (
        f"NEW_IDS mismatch: diff={sorted(surv_ids - v64_ids)}"
    )
    assert len(v64_ids - surv_ids) == 0, f"Removed IDs found: {sorted(v64_ids - surv_ids)}"

    new_records: list[dict[str, Any]] = []
    wp_ok = wp_err = wd_ok = wd_err = 0
    notes: list[str] = []

    for cid in NEW_IDS:
        c = surv_by_id[cid]
        lat = float(c["lat"])
        lon = float(c["lon"])
        sc = c.get("scores", {})
        print(f"  Querying {cid} ({lat:.6f}, {lon:.6f}) [{c.get('region')}]...", flush=True)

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
                retries=3,
                delay=3.0,
            )
            all_hits.extend(wd_hits)
            wd_ok += 1
        except Exception as exc:
            wd_err += 1
            notes.append(f"{cid} wikidata error: {exc}")
        time.sleep(0.5)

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
            "wave": c.get("wave", "v6.4_mena_wave42a"),
            "morphology": c.get("morphology", ""),
            "tier": c.get("tier", "TIER_1_IRONCLAD"),
            "lat": lat,
            "lon": lon,
            "raw_log_bf": round(float(sc.get("raw_log_bf", c.get("raw_log_bf", 0.0))), 3),
            "posterior_prob": round(float(sc.get("posterior_prob", c.get("posterior_prob", 0.0))), 4),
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
        "version": "v6.5",
        "generated_utc": now_utc,
        "reused_from": "data/processed/v64_literature_crossmatch_258.json",
        "new_ids_queried": NEW_IDS,
        "api_stats": {
            "wikipedia_ok": wp_ok,
            "wikipedia_err": wp_err,
            "wikidata_ok": wd_ok,
            "wikidata_err": wd_err,
            "notes": notes,
        },
        "global_summary": summary,
        "mena_summary": mena_summary,
        "results": combined,
    }
    out_json = ROOT / "data" / "processed" / "v65_literature_crossmatch_265.json"
    out_json.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write markdown dossier
    def _band_line(label: str, s: dict[str, Any]) -> str:
        bc = s.get("band_counts", s.get("counts", {}))
        tot = s.get("total", s.get("count", 0))
        d150 = bc.get("DIRECT_HIT_LE_150M", 0)
        m500 = bc.get("NEARBY_CONTEXT_150_500M", 0)
        d1000 = bc.get("DISTANT_CONTEXT_500_1000M", 0)
        no_hit = bc.get("NO_HIT_GT_1000M", 0)
        unrec = d1000 + no_hit
        pct = (100.0 * unrec / tot) if tot else 0.0
        return f"| **{label}** | **{tot}** | **{d150}** ({100.0*d150/tot:.1f}%) | {m500} | {d1000} | {no_hit} | **{unrec} ({pct:.1f}%)** |"

    rows = []
    for r in new_records:
        nh = f"{r['nearest_hit_m']:.0f} m" if r["nearest_hit_m"] is not None else "—"
        rows.append(
            f"| `{r['candidate_id']}` | `{r['wave']}` | `{r['lat']:.6f}, {r['lon']:.6f}` | "
            f"{r['region']} | {r['raw_log_bf']:.2f} | {r['posterior_prob']*100:.1f}% | "
            f"{nh} | {r['hit_counts']['total_le_1000m']} | `{r['classification']}` |"
        )

    md = "\n".join([
        "# CHTHONOS v6.5 — 265/265 Open-Literature Novelty Cross-Match Report",
        "",
        f"- **Generated (UTC):** `{now_utc}`",
        "- **Total Verified Discoveries Evaluated:** `265 / 265` (`258` reused from `v64_literature_crossmatch_258.json` + `7` newly queried live v6.4 Jordan sites)",
        f"- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`{wp_ok}/{wp_ok+wp_err}` OK** (`{wp_err}` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`{wd_ok}/{wd_ok+wd_err}` OK** (`{wd_err}` errors)",
        "- **Source Module:** `src/core/novelty.py` (unmodified)",
        "",
        "## Aggregate Novelty Band Summary",
        "",
        "| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |",
        "|---|---:|---:|---:|---:|---:|---:|",
        _band_line("Global (All 19 Theaters)", summary),
        _band_line("MENA Arid Subset (Jordan + Saudi Arabia)", mena_summary),
        "",
        "## Newly Queried v6.4 Jordan Discoveries (7 Sites — Wave 42A)",
        "",
        "| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |",
        "|---|---|---|---|---:|---:|---:|---:|---|",
        *rows,
        "",
        "## Caveat",
        "",
        "This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.",
        "",
    ])
    out_md = ROOT / "dossiers" / "v65_literature_crossmatch_265.md"
    out_md.write_text(md, encoding="utf-8")

    print("\n=== DONE ===")
    print("Global summary:", json.dumps(summary))
    print("MENA summary:", json.dumps(mena_summary))
    print(f"API stats: wp={wp_ok}/{wp_ok+wp_err}, wd={wd_ok}/{wd_ok+wd_err}")
    if notes:
        print("Notes:", notes)


if __name__ == "__main__":
    main()
