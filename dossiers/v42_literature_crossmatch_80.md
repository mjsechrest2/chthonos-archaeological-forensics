# CHTHONOS v4.2 — Full 80-Site Secondary Literature Cross-Match

- **Generated UTC:** `2026-12-20T05:19:03Z`
- **Source cohort:** `data/processed/chthonos_final_survivors.json` (**80** verified v4.1 survivors: `77 T1 + 3 T2`)
- **Method:** Reused **67** verified entries from `data/processed/v40_literature_crossmatch.json` + live queries for **13** new v4.0/v4.1 Jordan discoveries (`CHT-MENA-1502/1503/1505/1520/1521`, `CHT-MENA-1601/1602/1604/1608/1610/1616/1621/1624`) via `src/core/novelty.py`
- **Sources queried (live):** Wikipedia GeoSearch (`en, nl, fr, de, es, pl`) + Wikidata SPARQL (`wikibase:around`)
- **Search radius:** `1,000 m`
- **API reliability:** Wikipedia `480/480` OK · Wikidata `80/80` OK

## Novelty & Proximity Summary (80/80)

| Band | Sites | Share |
| --- | ---: | ---: |
| Direct hits (`≤ 150 m`) | **0** | 0.0% |
| Nearby context (`150–500 m`) | **11** | 13.8% |
| Distant context (`500–1,000 m`) | **14** | 17.5% |
| Zero hits (`> 1,000 m`) | **55** | 68.8% |
| **Completely unrecorded (`> 500 m`)** | **69** | **86.2%** |

## Newly Queried v4.0/v4.1 Jordan Discoveries (13 Sites)

| Candidate | Lat, Lon | Band | Nearest (m) | Hits ≤1,000 m | Closest Title / QID |
| --- | --- | --- | ---: | ---: | --- |
| `CHT-MENA-1502` | `31.960712, 37.766455` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1503` | `31.914428, 37.745925` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1505` | `32.091749, 37.375191` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1520` | `32.478585, 37.418894` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1521` | `32.458255, 37.369740` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1601` | `32.110853, 37.087347` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1602` | `32.073841, 37.481529` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1604` | `31.743919, 37.394288` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1608` | `32.426967, 37.409593` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1610` | `31.954190, 37.699781` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1616` | `32.515622, 37.387314` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1621` | `32.533638, 37.435819` | `NO_HIT_GT_1000M` | — | 0 | — |
| `CHT-MENA-1624` | `32.078745, 37.481776` | `NO_HIT_GT_1000M` | — | 0 | — |

## All Hits Within `≤ 500 m`

| Candidate | Country | Band | Dist (m) | Source | Title / QID | Instance Of |
| --- | --- | --- | ---: | --- | --- | --- |
| `CHT-BE-008` | Belgium | 150–500 m | 498.1 | `wikidata` | [Zwart Lang Ven (Q21760386)](https://www.wikidata.org/wiki/Q21760386) | wetland |
| `CHT-CH-028` | Switzerland | 150–500 m | 192.3 | `wikipedia:de` | [Hardwald](https://de.wikipedia.org/?curid=12368739) | — |
| `CHT-CH-028` | Switzerland | 150–500 m | 192.3 | `wikipedia:de` | [Hardwaldturm](https://de.wikipedia.org/?curid=12311807) | — |
| `CHT-CH-028` | Switzerland | 150–500 m | 224.4 | `wikidata` | [Hardwaldturm (Q113147274)](https://www.wikidata.org/wiki/Q113147274) | wooden tower |
| `CHT-CH-028` | Switzerland | 150–500 m | 344.8 | `wikidata` | [Hardwald, Hallstatt period burial mounds (Q29932833)](https://www.wikidata.org/wiki/Q29932833) | archaeological site |
| `CHT-DE-204` | Germany | 150–500 m | 459.2 | `wikidata` | [Waldfriedhof (Q111024615)](https://www.wikidata.org/wiki/Q111024615) | cemetery |
| `CHT-MENA-612` | Jordan | 150–500 m | 383.3 | `wikidata` | [Q49768861 (Q49768861)](https://www.wikidata.org/wiki/Q49768861) | wadi |
| `CHT-NL-003` | Netherlands | 150–500 m | 237.5 | `wikidata` | [Ugchelse Bos (Q33409485)](https://www.wikidata.org/wiki/Q33409485) | forest |
| `CHT-NL-112` | Netherlands | 150–500 m | 264.2 | `wikidata` | [Grenspaal 47 (Q125225631)](https://www.wikidata.org/wiki/Q125225631) | work of art |
| `CHT-NL-112` | Netherlands | 150–500 m | 419.7 | `wikidata` | [Glidermonument (Q116682146)](https://www.wikidata.org/wiki/Q116682146) | war memorial, sculpture |
| `CHT-NL-112` | Netherlands | 150–500 m | 438.3 | `wikidata` | [Sara Mansveltweg (Q19507482)](https://www.wikidata.org/wiki/Q19507482) | street |
| `CHT-NL-203` | Netherlands | 150–500 m | 409.0 | `wikidata` | [Werkschuur aan de Boshuisweg (Q107427205)](https://www.wikidata.org/wiki/Q107427205) | — |
| `CHT-NL-203` | Netherlands | 150–500 m | 463.8 | `wikidata` | [Boshuisweg (Q18963115)](https://www.wikidata.org/wiki/Q18963115) | street |
| `CHT-NL-810` | Netherlands | 150–500 m | 451.8 | `wikidata` | [Witte Loop (Q14520163)](https://www.wikidata.org/wiki/Q14520163) | stream |
| `CHT-UK-029` | United Kingdom | 150–500 m | 420.4 | `wikidata` | [Church of St Mary (Q17542669)](https://www.wikidata.org/wiki/Q17542669) | church building |
| `CHT-UK-029` | United Kingdom | 150–500 m | 433.6 | `wikidata` | [Cross-base 2 Metres North West Of Church Of St Mary (Q17542648)](https://www.wikidata.org/wiki/Q17542648) | built structure |
| `CHT-UK-029` | United Kingdom | 150–500 m | 456.8 | `wikidata` | [Stanton Downham Park (Q24677125)](https://www.wikidata.org/wiki/Q24677125) | park |
| `CHT-UK-034` | United Kingdom | 150–500 m | 397.5 | `wikidata` | [Bowl barrow 1000m west of Hatchet Pond (Q17648094)](https://www.wikidata.org/wiki/Q17648094) | bowl barrow |
| `CHT-WA-202` | United Kingdom (Wales) | 150–500 m | 406.3 | `wikidata` | [Fairwood, Pengwern, Abertawe (Q20594237)](https://www.wikidata.org/wiki/Q20594237) | site of special scientific interest |

## Per-Site Breakdown (500–1,000 m Context Only)

| Candidate | Country | Nearest (m) | Source | Closest Title / QID |
| --- | --- | ---: | --- | --- |

## MENA Arid Subset Summary

- **Total MENA sites evaluated:** **52**
- **Direct hits (`≤ 150 m`):** **0**
- **Nearby context (`150–500 m`):** **1**
- **Distant context (`500–1,000 m`):** **3**
- **Zero hits (`> 1,000 m`):** **48**
- **Completely unrecorded (`> 500 m`):** **51/52 (98.1%)**

## Caveat

Absence from Wikipedia (6 languages) and Wikidata does not constitute proof of non-publication in specialist archaeological journals, grey literature, or national/regional HER/SHPO/EAMENA/APAAME archives. Field ground-truthing and archival consultation remain required prior to formal archaeological designation.
