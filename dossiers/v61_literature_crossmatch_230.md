# CHTHONOS v6.1 — 230/230 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T13:20:15Z`
- **Total Verified Discoveries Evaluated:** `230 / 230` (`225` reused from `v60_literature_crossmatch_225.json` + `5` newly queried live v6.0 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`30/30` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`5/5` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **230** | **0** (0.0%) | 13 | 17 | 200 | **217 (94.3%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **201** | **0** (0.0%) | 3 | 5 | 193 | **198 (98.5%)** |

## Newly Queried v6.0 Jordan Discoveries (5 Sites — Wave 38B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-5301` | `v6.0_mena_wave38b` | `31.796658, 37.717483` | Harrat al-Sham - Central Wadi Qattafi 28 | 15.54 | 84.7% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5308` | `v6.0_mena_wave38b` | `31.926954, 37.436334` | Harrat al-Sham - Jabal Qurma E Basalt 34 | 14.45 | 82.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5310` | `v6.0_mena_wave38b` | `32.231841, 37.608221` | Harrat al-Sham - North Wadi Qattafi 37 | 14.21 | 81.8% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5318` | `v6.0_mena_wave38b` | `31.831822, 37.571544` | Harrat al-Sham - Central Wadi Qattafi 03 | 13.49 | 80.1% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5324` | `v6.0_mena_wave38b` | `31.929704, 37.441672` | Harrat al-Sham - Jabal Qurma E Basalt 34 | 13.32 | 79.7% | — | 0 | `NO_HIT_GT_1000M` |

> All `5 / 5` newly queried v6.0 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
