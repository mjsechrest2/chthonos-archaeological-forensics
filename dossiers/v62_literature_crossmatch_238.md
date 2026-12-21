# CHTHONOS v6.2 — 238/238 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T13:42:58Z`
- **Total Verified Discoveries Evaluated:** `238 / 238` (`230` reused from `v61_literature_crossmatch_230.json` + `8` newly queried live v6.1 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`48/48` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`8/8` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **238** | **0** (0.0%) | 13 | 17 | 208 | **225 (94.5%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **209** | **0** (0.0%) | 3 | 5 | 201 | **206 (98.6%)** |

## Newly Queried v6.1 Jordan Discoveries (8 Sites — Wave 39A & Wave 39B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-5402` | `v6.1_mena_wave39a` | `31.749174, 37.387379` | Harrat al-Sham - Jabal Qurma South 24 | 15.10 | 83.8% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5404` | `v6.1_mena_wave39a` | `31.977960, 37.444880` | Harrat al-Sham - Central Qattafi West 02 | 14.91 | 83.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5408` | `v6.1_mena_wave39a` | `31.991796, 37.433572` | Harrat al-Sham - Central Qattafi West 07 | 14.04 | 81.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5414` | `v6.1_mena_wave39a` | `32.171592, 37.431377` | Harrat al-Sham - North Qattafi West 06 | 13.63 | 80.5% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5419` | `v6.1_mena_wave39a` | `31.986974, 37.430626` | Harrat al-Sham - Central Qattafi West 07 | 13.32 | 79.7% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5505` | `v6.1_mena_wave39b` | `32.149130, 37.966210` | Harrat al-Sham - North Wadi Qattafi East 17 | 15.44 | 84.5% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5511` | `v6.1_mena_wave39b` | `31.870335, 37.918198` | Harrat al-Sham - Central Wadi Qattafi East 23 | 13.95 | 81.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5520` | `v6.1_mena_wave39b` | `31.889339, 37.914529` | Harrat al-Sham - Central Wadi Qattafi East 18 | 13.27 | 79.6% | — | 0 | `NO_HIT_GT_1000M` |

> All `8 / 8` newly queried v6.1 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
