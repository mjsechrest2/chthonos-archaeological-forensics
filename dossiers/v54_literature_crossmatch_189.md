# CHTHONOS v5.4 — 189/189 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T04:09:57Z`
- **Total Verified Discoveries Evaluated:** `189 / 189` (`182` reused from `v53_literature_crossmatch_182.json` + `7` newly queried live v5.3 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`42/42` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`7/7` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **189** | **0** (0.0%) | 13 | 17 | 159 | **176 (93.1%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **160** | **0** (0.0%) | 3 | 5 | 152 | **157 (98.1%)** |

## Newly Queried v5.3 Jordan Discoveries (7 Sites — Wave 31A + Wave 31B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-3803` | `v5.3_mena_wave31a` | `32.674226, 37.664193` | Harrat al-Sham - Wadi Rajil Core 51 | 15.04 | 83.7% | 825.0 | 1 | `DISTANT_500_1000M` |
| `CHT-MENA-3805` | `v5.3_mena_wave31a` | `32.568048, 37.731844` | Harrat al-Sham - Wadi Rajil Core 21 | 14.70 | 82.9% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3812` | `v5.3_mena_wave31a` | `32.580959, 37.724387` | Harrat al-Sham - Wadi Rajil Core 36 | 13.74 | 80.7% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3823` | `v5.3_mena_wave31a` | `32.661496, 37.681982` | Harrat al-Sham - Wadi Rajil Core 31 | 13.13 | 79.2% | 153.7 | 1 | `NEARBY_150_500M` |
| `CHT-MENA-3830` | `v5.3_mena_wave31a` | `32.705188, 37.599359` | Harrat al-Sham - Wadi Rajil Core 46 | 12.67 | 78.0% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3908` | `v5.3_mena_wave31b` | `32.272041, 37.587031` | Harrat al-Sham - North Wadi Qattafi 37 | 13.93 | 81.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3912` | `v5.3_mena_wave31b` | `32.122538, 37.636743` | Harrat al-Sham - North Wadi Qattafi 22 | 13.79 | 80.9% | — | 0 | `NO_HIT_GT_1000M` |

### Hits Returned Within 1,000 m (New 7 Sites)
- **`CHT-MENA-3803`:** wikidata `Q49773144` (Q49773144, wadi) at `825.0 m`
- **`CHT-MENA-3823`:** wikidata `Q35273323` (Wādī Mismā ash Sharqī, wadi) at `153.7 m`

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
