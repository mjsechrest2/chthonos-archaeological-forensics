# CHTHONOS v5.8 — 211/211 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T11:56:03Z`
- **Total Verified Discoveries Evaluated:** `211 / 211` (`206` reused from `v57_literature_crossmatch_206.json` + `5` newly queried live v5.7 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`30/30` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`5/5` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **211** | **0** (0.0%) | 13 | 17 | 181 | **198 (93.8%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **182** | **0** (0.0%) | 3 | 5 | 174 | **179 (98.4%)** |

## Newly Queried v5.7 Jordan Discoveries (5 Sites — Wave 35A + Wave 35B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-4602` | `v5.7_mena_wave35a` | `32.496590, 37.591387` | Harrat al-Sham - Wadi Rajil Core 46 | 15.39 | 84.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4619` | `v5.7_mena_wave35a` | `33.191458, 37.683865` | Harrat al-Sham - Wadi Rajil North Core 27 | 13.93 | 81.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4630` | `v5.7_mena_wave35a` | `32.498422, 37.646560` | Harrat al-Sham - Wadi Rajil Core 51 | 13.51 | 80.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4701` | `v5.7_mena_wave35b` | `32.089681, 37.685318` | Harrat al-Sham - North Wadi Qattafi 37 | 17.31 | 87.9% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4702` | `v5.7_mena_wave35b` | `32.084545, 37.678704` | Harrat al-Sham - North Wadi Qattafi 37 | 16.49 | 86.5% | — | 0 | `NO_HIT_GT_1000M` |

> All `5 / 5` newly queried v5.7 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
