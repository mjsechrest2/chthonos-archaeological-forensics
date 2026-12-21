# CHTHONOS v6.0 — 225/225 Open-Literature Novelty Cross-Match Report

- **Generated (UTC):** `2026-12-21T12:58:10Z`
- **Total Verified Discoveries Evaluated:** `225 / 225` (`221` reused from `v59_literature_crossmatch_221.json` + `4` newly queried live v5.9 Jordan sites)
- **New Live API Queries:** Wikipedia (`en, nl, fr, de, es, pl`, `1,000 m`): **`24/24` OK** (`0` errors) · Wikidata SPARQL (`wikibase:around`, `1,000 m`, `timeout=45s`): **`4/4` OK** (`0` errors)
- **Source Module:** `src/core/novelty.py` (unmodified)

## Aggregate Novelty Band Summary

| Subset | Total Sites | Direct Hit ≤150 m | Nearby Context 150–500 m | Distant Context 500–1,000 m | No Hit >1,000 m | Completely Unrecorded >500 m |
|---|---:|---:|---:|---:|---:|---:|
| **Global (All 19 Theaters)** | **225** | **0** (0.0%) | 13 | 17 | 195 | **212 (94.2%)** |
| **MENA Arid Subset (Jordan + Saudi Arabia)** | **196** | **0** (0.0%) | 3 | 5 | 188 | **193 (98.5%)** |

## Newly Queried v5.9 Jordan Discoveries (4 Sites — Wave 37B)

| ID | Wave | WGS84 (Lat, Lon) | Region | BF | Platt P | Nearest Hit (m) | Hits ≤1,000 m | Classification |
|---|---|---|---|---:|---:|---:|---:|---|
| `CHT-MENA-5104` | `v5.9_mena_wave37b` | `32.074482, 37.613226` | Harrat al-Sham - North Wadi Qattafi 02 | 14.61 | 82.7% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5107` | `v5.9_mena_wave37b` | `32.232721, 37.645852` | Harrat al-Sham - North Wadi Qattafi 22 | 14.37 | 82.2% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5108` | `v5.9_mena_wave37b` | `31.720015, 37.579671` | Harrat al-Sham - Jabal Qurma E Basalt 34 | 14.27 | 82.0% | — | 0 | `NO_HIT_GT_1000M` |
| `CHT-MENA-5125` | `v5.9_mena_wave37b` | `32.233370, 37.637870` | Harrat al-Sham - North Wadi Qattafi 22 | 13.00 | 78.9% | — | 0 | `NO_HIT_GT_1000M` |

> All `4 / 4` newly queried v5.9 Jordan discoveries returned `NO_HIT_GT_1000M` (`0` hits within `1,000 m` across all 6 Wikipedia languages and Wikidata).

## Caveat

This automated cross-match queries only open public Wikipedia (`en, nl, fr, de, es, pl`) and Wikidata GeoSearch/SPARQL registries within `1,000 m`. It does **not** query restricted national or regional heritage databases (e.g., EAMENA, APAAME, MEGA-Jordan, Archis 3, CAI, NHLE non-public HERs). Zero hits therefore indicate novelty relative to open public literature only.
