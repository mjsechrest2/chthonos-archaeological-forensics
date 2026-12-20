# CHTHONOS v4.8 — 139/139 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-20T23:31:35Z`
- **Total Verified Discoveries Evaluated:** `139 / 139` (`125` reused from `v47_literature_crossmatch_125.json` + `14` newly queried live v4.7 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`84/84` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`14/14` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **139** | **0** (0.0%) | 11 | 16 | 112 | **128 (92.1%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **110** | **0** (0.0%) | 1 | 4 | 105 | **109 (99.1%)** |

## Newly Queried v4.7 Jordan Discoveries (14 Sites — Wave 25A + Wave 25B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-2603` | `v4.7_mena_wave25a` | `32.587576, 37.339834` | Harrat al-Sham - Wadi Rajil North 17 | 14.83 | 83.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2606` | `v4.7_mena_wave25a` | `32.736428, 37.436307` | Harrat al-Sham - Wadi Rajil North 42 | 14.28 | 82.0% | 775.2 | 1 | `DISTANT_500_1000M` |
| `CHT-MENA-2626` | `v4.7_mena_wave25a` | `32.430345, 37.320055` | Harrat al-Sham - North Wadi Qattafi 26 | 12.72 | 78.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2627` | `v4.7_mena_wave25a` | `32.410901, 37.280959` | Harrat al-Sham - North Wadi Qattafi 06 | 12.71 | 78.1% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2632` | `v4.7_mena_wave25a` | `32.611872, 37.302932` | Harrat al-Sham - Wadi Rajil North 27 | 12.56 | 77.8% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2703` | `v4.7_mena_wave25b` | `31.921577, 37.301827` | Harrat al-Sham - Wadi Qattafi SW 51 | 15.39 | 84.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2706` | `v4.7_mena_wave25b` | `31.882530, 37.505219` | Harrat al-Sham - Jabal Qurma East 42 | 14.80 | 83.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2711` | `v4.7_mena_wave25b` | `31.882288, 37.502773` | Harrat al-Sham - Jabal Qurma East 42 | 14.02 | 81.4% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2716` | `v4.7_mena_wave25b` | `31.995946, 37.271223` | Harrat al-Sham - Wadi Qattafi SW 26 | 13.82 | 80.9% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2722` | `v4.7_mena_wave25b` | `31.977245, 37.326562` | Harrat al-Sham - Wadi Qattafi SW 16 | 13.43 | 80.0% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2725` | `v4.7_mena_wave25b` | `31.750556, 37.543741` | Harrat al-Sham - Jabal Qurma East 47 | 13.29 | 79.6% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2730` | `v4.7_mena_wave25b` | `31.778300, 37.541289` | Harrat al-Sham - Jabal Qurma East 17 | 13.10 | 79.1% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2734` | `v4.7_mena_wave25b` | `31.947740, 37.457593` | Harrat al-Sham - Wadi Qattafi SW 31 | 12.97 | 78.8% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-2735` | `v4.7_mena_wave25b` | `31.994490, 37.268439` | Harrat al-Sham - Wadi Qattafi SW 26 | 12.95 | 78.8% | — | 0 | `NO_HIT_GT_1000M` |

> **Note on `CHT-MENA-2606`:** The single distant hit within `1,000 m` is Wikidata [`Q21596559`](https://www.wikidata.org/wiki/Q21596559) (`Wādī ar Riyāḥī`, instance of: *watercourse*) at `775.2 m` — a natural wadi drainage feature, not a recorded archaeological structure. All `13` other Wave 25 discoveries returned `NO_HIT_GT_1000M` (`0` hits). (`CHT-MENA-2735` Wikidata query initially hit a transient HTTP 429 and succeeded cleanly on retry with `0` hits.)

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
