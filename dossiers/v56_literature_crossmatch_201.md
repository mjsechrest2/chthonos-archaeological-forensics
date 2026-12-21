# CHTHONOS v5.6 — 201/201 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T05:02:24Z`
- **Total Verified Discoveries Evaluated:** `201 / 201` (`196` reused from `v55_literature_crossmatch_196.json` + `5` newly queried live v5.5 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`30/30` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`5/5` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **201** | **0** (0.0%) | 13 | 17 | 171 | **188 (93.5%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **172** | **0** (0.0%) | 3 | 5 | 164 | **169 (98.3%)** |

## Newly Queried v5.5 Jordan Discoveries (5 Sites — Wave 33A + Wave 33B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-4222` | `v5.5_mena_wave33a` | `32.637642, 37.665282` | Harrat al-Sham - Wadi Rajil Core 36 | 13.26 | 79.5% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4227` | `v5.5_mena_wave33a` | `32.639233, 37.665631` | Harrat al-Sham - Wadi Rajil Core 36 | 13.10 | 79.1% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4304` | `v5.5_mena_wave33b` | `31.921199, 37.651190` | Harrat al-Sham - Central Wadi Qattafi 13 | 15.28 | 84.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4309` | `v5.5_mena_wave33b` | `31.917934, 37.653041` | Harrat al-Sham - Central Wadi Qattafi 13 | 14.74 | 83.0% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4314` | `v5.5_mena_wave33b` | `31.828919, 37.590846` | Harrat al-Sham - Jabal Qurma E Basalt 04 | 14.29 | 82.0% | — | 0 | `NO_HIT_GT_1000M` |

> All `5 / 5` newly queried v5.5 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
