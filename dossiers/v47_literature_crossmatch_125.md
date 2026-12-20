# CHTHONOS v4.7 — 125/125 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-20T22:43:26Z`
- **Total Verified Discoveries Evaluated:** `125 / 125` (`115` reused from `v46_literature_crossmatch_115.json` + `10` newly queried live v4.6 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`60/60` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`10/10` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **125** | **0** (0.0%) | 11 | 15 | 99 | **114 (91.2%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **96** | **0** (0.0%) | 1 | 3 | 92 | **95 (99.0%)** |

## Newly Queried v4.6 Jordan Discoveries (10 Sites — Wave 24A + Wave 24B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-2426` | `v4.6_mena_wave24a` | `32.319119, 37.200767` | Harrat al-Sham - North Wadi Qattafi 23 | 13.54 | 80.3% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2427` | `v4.6_mena_wave24a` | `32.421914, 37.394347` | Harrat al-Sham - North Wadi Qattafi 68 | 13.50 | 80.1% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2431` | `v4.6_mena_wave24a` | `32.339485, 37.199050` | Harrat al-Sham - North Wadi Qattafi 33 | 13.44 | 80.0% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2502` | `v4.6_mena_wave24b` | `32.061676, 37.408058` | Harrat al-Sham - Wadi Qattafi SW 21 | 14.95 | 83.5% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2503` | `v4.6_mena_wave24b` | `32.022929, 37.239862` | Harrat al-Sham - Wadi Qattafi SW 51 | 14.93 | 83.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2511` | `v4.6_mena_wave24b` | `32.065554, 37.404115` | Harrat al-Sham - Wadi Qattafi SW 21 | 13.95 | 81.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2519` | `v4.6_mena_wave24b` | `31.812865, 37.494715` | Harrat al-Sham - Jabal Qurma East 17 | 13.19 | 79.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2521` | `v4.6_mena_wave24b` | `32.062394, 37.409222` | Harrat al-Sham - Wadi Qattafi SW 21 | 13.13 | 79.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2524` | `v4.6_mena_wave24b` | `31.812596, 37.493299` | Harrat al-Sham - Jabal Qurma East 17 | 12.90 | 78.6% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2531` | `v4.6_mena_wave24b` | `32.019454, 37.237974` | Harrat al-Sham - Wadi Qattafi SW 51 | 12.61 | 77.9% | — | 0 | `NO_HIT_GT_1000M` |

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
