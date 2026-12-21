# CHTHONOS v5.3 — 182/182 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T03:38:29Z`
- **Total Verified Discoveries Evaluated:** `182 / 182` (`176` reused from `v52_literature_crossmatch_176.json` + `6` newly queried live v5.2 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`36/36` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`6/6` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **182** | **0** (0.0%) | 12 | 16 | 154 | **170 (93.4%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **153** | **0** (0.0%) | 2 | 4 | 147 | **151 (98.7%)** |

## Newly Queried v5.2 Jordan Discoveries (6 Sites — Wave 30A + Wave 30B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-3615` | `v5.2_mena_wave30a` | `32.538015, 37.420515` | Harrat al-Sham - Wadi Rajil Core 21 | 13.89 | 81.1% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3632` | `v5.2_mena_wave30a` | `32.596150, 37.555274` | Harrat al-Sham - Wadi Rajil Core 06 | 13.08 | 79.1% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3701` | `v5.2_mena_wave30b` | `32.069481, 37.558895` | Harrat al-Sham - North Wadi Qattafi 17 | 15.97 | 85.5% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3714` | `v5.2_mena_wave30b` | `32.224603, 37.453667` | Harrat al-Sham - North Wadi Qattafi 22 | 13.92 | 81.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3722` | `v5.2_mena_wave30b` | `32.072186, 37.554105` | Harrat al-Sham - North Wadi Qattafi 17 | 13.16 | 79.3% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-3727` | `v5.2_mena_wave30b` | `31.975775, 38.017590` | Harrat al-Sham - Wisad Pools Core 06 | 12.81 | 78.4% | — | 0 | `NO_HIT_GT_1000M` |

> All `6 / 6` newly queried v5.2 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
