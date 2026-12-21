# CHTHONOS v5.7 — 206/206 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T05:23:14Z`
- **Total Verified Discoveries Evaluated:** `206 / 206` (`201` reused from `v56_literature_crossmatch_201.json` + `5` newly queried live v5.6 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`30/30` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`5/5` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **206** | **0** (0.0%) | 13 | 17 | 176 | **193 (93.7%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **177** | **0** (0.0%) | 3 | 5 | 169 | **174 (98.3%)** |

## Newly Queried v5.6 Jordan Discoveries (5 Sites — Wave 34A + Wave 34B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-4427` | `v5.6_mena_wave34a` | `32.660217, 37.586817` | Harrat al-Sham - Wadi Rajil Core 61 | 13.97 | 81.3% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4429` | `v5.6_mena_wave34a` | `33.187288, 37.771031` | Harrat al-Sham - Wadi Rajil North Core 27 | 13.75 | 80.8% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4503` | `v5.6_mena_wave34b` | `32.132020, 37.644704` | Harrat al-Sham - North Wadi Qattafi 02 | 14.19 | 81.8% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4517` | `v5.6_mena_wave34b` | `32.117891, 37.671237` | Harrat al-Sham - North Wadi Qattafi 17 | 13.61 | 80.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4519` | `v5.6_mena_wave34b` | `31.755323, 37.590609` | Harrat al-Sham - Jabal Qurma E Basalt 29 | 13.49 | 80.1% | — | 0 | `NO_HIT_GT_1000M` |

> All `5 / 5` newly queried v5.6 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
