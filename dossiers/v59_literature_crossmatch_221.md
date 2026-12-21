# CHTHONOS v5.9 — 221/221 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T12:36:55Z`
- **Total Verified Discoveries Evaluated:** `221 / 221` (`211` reused from `v58_literature_crossmatch_211.json` + `10` newly queried live v5.8 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`60/60` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s` / `60s` retry on `CHT-MENA-4931`): **`10/10` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **221** | **0** (0.0%) | 13 | 17 | 191 | **208 (94.1%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **192** | **0** (0.0%) | 3 | 5 | 184 | **189 (98.4%)** |

## Newly Queried v5.8 Jordan Discoveries (10 Sites — Wave 36A + Wave 36B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-4834` | `v5.8_mena_wave36a` | `32.610823, 37.742192` | Harrat al-Sham - Wadi Rajil Core 16 | 13.53 | 80.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4836` | `v5.8_mena_wave36a` | `32.615224, 37.747449` | Harrat al-Sham - Wadi Rajil Core 16 | 13.38 | 79.9% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4901` | `v5.8_mena_wave36b` | `32.220655, 37.682781` | Harrat al-Sham - North Wadi Qattafi 42 | 15.99 | 85.6% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4902` | `v5.8_mena_wave36b` | `31.962574, 37.669987` | Harrat al-Sham - Central Wadi Qattafi 08 | 15.23 | 84.0% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4910` | `v5.8_mena_wave36b` | `31.917447, 37.730347` | Harrat al-Sham - Central Wadi Qattafi 18 | 13.65 | 80.5% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4914` | `v5.8_mena_wave36b` | `31.967425, 37.650509` | Harrat al-Sham - Central Wadi Qattafi 03 | 13.27 | 79.6% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4917` | `v5.8_mena_wave36b` | `31.928297, 37.735604` | Harrat al-Sham - Central Wadi Qattafi 38 | 13.22 | 79.5% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4922` | `v5.8_mena_wave36b` | `32.222629, 37.683017` | Harrat al-Sham - North Wadi Qattafi 42 | 13.03 | 79.0% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4925` | `v5.8_mena_wave36b` | `31.921222, 37.735497` | Harrat al-Sham - Central Wadi Qattafi 18 | 12.93 | 78.7% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-4931` | `v5.8_mena_wave36b` | `31.974679, 37.642762` | Harrat al-Sham - Central Wadi Qattafi 43 | 12.52 | 77.6% | — | 0 | `NO_HIT_GT_1000M` |

> All `10 / 10` newly queried v5.8 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
