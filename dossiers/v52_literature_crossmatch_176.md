# CHTHONOS v5.2 — 176/176 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T03:08:25Z`
- **Total Verified Discoveries Evaluated:** `176 / 176` (`169` reused from `v51_literature_crossmatch_169.json` + `7` newly queried live v5.1 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`42/42` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`7/7` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **176** | **0** (0.0%) | 12 | 16 | 148 | **164 (93.2%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **147** | **0** (0.0%) | 2 | 4 | 141 | **145 (98.6%)** |

## Newly Queried v5.1 Jordan Discoveries (7 Sites — Wave 29A + Wave 29B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-3406` | `v5.1_mena_wave29a` | `32.568848, 37.409501` | Harrat al-Sham - Wadi Rajil Core 36 | 14.40 | 82.3% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3423` | `v5.1_mena_wave29a` | `32.521190, 37.457980` | Harrat al-Sham - Wadi Rajil Core 06 | 13.25 | 79.5% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3432` | `v5.1_mena_wave29a` | `32.947888, 37.548247` | Harrat al-Sham - Wadi Rajil North Core 17 | 12.98 | 78.9% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3434` | `v5.1_mena_wave29a` | `32.451134, 37.422371` | Harrat al-Sham - Wadi Rajil Core 46 | 12.95 | 78.8% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3509` | `v5.1_mena_wave29b` | `32.152205, 37.534058` | Harrat al-Sham - North Wadi Qattafi 17 | 14.32 | 82.1% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3516` | `v5.1_mena_wave29b` | `32.172641, 37.547281` | Harrat al-Sham - North Wadi Qattafi 12 | 13.55 | 80.3% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3532` | `v5.1_mena_wave29b` | `32.084472, 37.528017` | Harrat al-Sham - North Wadi Qattafi 47 | 12.32 | 77.1% | — | 0 | `NO_HIT_GT_1000M` |

> All `7 / 7` newly queried v5.1 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
