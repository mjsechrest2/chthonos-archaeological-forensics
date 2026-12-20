# CHTHONOS v3.4 — Secondary Registry & Literature Cross-Match Audit

**Date:** 2026-12-20  
**Scope:** All **41** verified uncharted discoveries from `data/processed/chthonos_final_survivors.json` (11 active LiDAR/arid theaters)  
**Machine-readable output:** [`data/processed/v34_literature_crossmatch.json`](file:///C:/Users/gayai/.gemini/antigravity/scratch/chthonos-archaeological-forensics/data/processed/v34_literature_crossmatch.json)

---

## Executive Summary

Every single one of the **41** CHTHONOS v3.3 ironclad discoveries was cross-checked at expanded **500 m / 1,000 m** radii against secondary open heritage and geographic sources beyond the original pipeline gate:

1. **Wikipedia GeoSearch API** (`en`, plus regional `nl`, `fr`, `de` for Benelux, France, Germany, and Switzerland) — **0 / 41** sites have API errors after polite retry pass.
2. **Wikidata SPARQL (`wikibase:around`)** — **1,000 m** radius (**40 / 41** sites completed live with zero errors; 1 site, `CHT-BE-008`, returned transient HTTP 502 / ReadTimeout on Wikidata retry and is transparently flagged below, with zero Wikipedia hits in `en`/`nl`/`fr` within 1,000 m).
3. **Targeted web checks** on flagship near-site labels (`Hardwaldturm`, `Bowl barrow 1000m west of Hatchet Pond`, `Fairwood, Pengwern`) and flagship IDs.

> **Note on Historic England NHLE FeatureServer:** The legacy `v02_VIEW` FeatureServer URL returned `Invalid URL` during this audit; UK England sites (`CHT-UK-029`, `CHT-UK-034`, `CHT-UK-036`) were instead cross-matched via live **Wikidata** (which mirrors NHLE Scheduled Monument items with coordinates, e.g., `Q17648094` *Bowl barrow 1000m west of Hatchet Pond*, `Q17542669` *Church of St Mary*) in addition to their original pipeline NHLE gate.

### Headline Counts (n = 41)

| Cross-Match Classification | Count | Share | Direct Match (≤150 m)? |
| :--- | :---: | :---: | :---: |
| **`POTENTIAL_MATCH_WITHIN_150M`** | **0** | **0.0%** | — |
| **`UNRECORDED_IN_ALL_CHECKED_SOURCES`** (no named feature ≤500 m) | **31** | **75.6%** | No |
| **`NEAR_NONARCH_FEATURE_500M`** (only natural/modern feature 237–452 m) | **4** | **9.8%** | No |
| **`NEAR_ARCH_SITE_500M`** (distinct landmark/monument 224–459 m) | **6** | **14.6%** | No |
| **Total** | **41** | **100.0%** | **0 / 41** |

**Key finding:** **ZERO (0 / 41)** discoveries match any named archaeological site or monument within 150 m in Wikipedia or Wikidata. All **10** sites with a named feature between 224 m and 459 m are clearly **distinct spatial entities** — and two of them (`CHT-CH-028` and `CHT-UK-034`) sit within known prehistoric barrow landscapes, providing strong positive **landscape-context corroboration** while remaining individually unrecorded.

---

## Detailed Review of All 6 `NEAR_ARCH_SITE_500M` Context Flags

| Candidate ID | Theater | Coords | Morphology / Size | Nearest Flagged Feature(s) | Distance | Assessment |
| :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| **`CHT-CH-028`** | `SWITZERLAND_ALTI3D` | `47.43614, 8.60278` | `barrow_mound`, 24 m | `Hardwaldturm` (modern wooden tower, `Q113147274`); `Hardwald, Hallstatt period burial mounds` (`Q29932833`) | 224 m / **345 m** | **Distinct outlier mound** adjacent to a documented Hallstatt tumulus complex — strong contextual validation for prehistoric burial-mound interpretation. |
| **`CHT-UK-034`** | `UK_ENGLAND_LIDAR` | `50.81071, -1.49735` | `barrow_mound`, 34 m | `Bowl barrow 1000m west of Hatchet Pond` (`Q17648094`); `Cold Pixie's Cave` barrow (`Q17648080`) | **397 m** / 574 m | **Distinct outlier barrow** inside a dense New Forest Bronze Age cemetery landscape; NHLE-listed neighbors are ~400–575 m away. |
| **`CHT-UK-029`** | `UK_ENGLAND_LIDAR` | `52.45365, 0.67606` | `rectilinear_enclosure`, 60 m | `Church of St Mary` (`Q17542669`); `Cross-base 2m NW` (`Q17542648`); `Santon Downham` (`en` wiki) | 420 m / 434 m / 643 m | **Distinct woodland earthwork** outside the historic village core. |
| **`CHT-NL-112`** | `NETHERLANDS_AHN4` | `52.00904, 5.80160` | `barrow_mound`, 30 m | `Grenspaal 47` (boundary post, `Q125225631`); `Glidermonument` (WWII war memorial, `Q116682146`) | 264 m / 420 m | **Distinct sub-canopy mound**; nearby entries are a historic boundary stone and a WWII memorial, not a tumulus. |
| **`CHT-DE-204`** | `GERMANY_NRW_DGM` | `50.82440, 7.17241` | `barrow_mound`, 24 m | `Waldfriedhof (Troisdorf)` (`de` wiki / `Q111024615`, modern forest cemetery); `Eremitage am Ravensberg` | 459 m / 543 m | **Distinct woodland mound** ~0.46 km from modern cemetery; no monument overlap. |
| **`CHT-WA-202`** | `WALES_LIDAR_1M` | `51.60735, -4.08448` | `barrow_mound`, 14 m | `Fairwood, Pengwern, Abertawe` (`Q20594237`, ecological SSSI) | 406 m | **Keyword false-positive** (`"site"` in *"site of special scientific interest"*). Ecological designation only, not a heritage monument. |

---

## Detailed Review of All 4 `NEAR_NONARCH_FEATURE_500M` Flags

| Candidate ID | Theater | Morphology / Size | Nearest Feature | Distance | Type |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`CHT-NL-003`** | `NETHERLANDS_AHN4` | `annular_ringwork`, 36 m | `Ugchelse Bos` (`Q33409485`) | 237 m | Forest tract |
| **`CHT-MENA-612`** | `MENA_ARID` | `arid_stone_enclosure`, 110 m | `Q49768861` | 383 m | Wadi (dry valley) |
| **`CHT-NL-203`** | `NETHERLANDS_AHN4` | `barrow_mound`, 22 m | `Werkschuur aan de Boshuisweg` (`Q107427205`); distinct tumulus group `Q17453600` at 693 m | 409 m (693 m) | Forestry shed / street |
| **`CHT-NL-810`** | `NETHERLANDS_AHN4` | `barrow_mound`, 26 m | `Witte Loop` (`Q14520163`) | 452 m | Stream |

---

## Data-Quality & Transparency Note

- **`CHT-BE-008`** (`BELGIUM_FLANDERS_DHMV`): Zero Wikipedia hits in `en`, `nl`, and `fr` within 1,000 m; Wikidata SPARQL returned transient `HTTP 502` / `ReadTimeout` during both passes. It previously passed the pipeline's original Wikidata/OSM exclusion gate.
- All remaining **40 / 41** sites completed **both** Wikipedia GeoSearch (all regional languages) **and** Wikidata SPARQL live with **0 errors**.
- Field ground-truthing and consultation with local non-public HER/SHPO/state monument archives (e.g., Archis3 in NL, Carte Archéologique in FR, LVR/LWL in DE, Kantonsarchäologie in CH, MEGA-Jordan) remain required before formal archaeological designation.

---

## Bonus: v3.4 New Open Bare-Earth LiDAR Connectors Verified Live

Alongside this cross-match audit, four new anonymous, zero-auth, open-government `float32` bare-earth LiDAR DTM connectors were probed, implemented in [`src/core/connectors_v34.py`](file:///C:/Users/gayai/.gemini/antigravity/scratch/chthonos-archaeological-forensics/src/core/connectors_v34.py), and verified live in [`tests/test_connectors_v34.py`](file:///C:/Users/gayai/.gemini/antigravity/scratch/chthonos-archaeological-forensics/tests/test_connectors_v34.py):

1. **`fetch_no_hoydedata_dtm`** — **Norway** Kartverket Høydedata (`1.0 m`, `EPSG:25833`/`25832`, WCS 1.0.0 GeoTIFF) — **PASS**
2. **`fetch_at_tirol_dtm`** — **Austria** Land Tirol (`0.5 m` native `Coverage7` bare-earth DGM, `EPSG:31254`, WCS 2.0.1 multipart GeoTIFF) — **PASS**
3. **`fetch_ca_hrdem_dtm`** — **Canada** NRCan HRDEM (`1.0 m`, `EPSG:3979`, STAC API → AWS S3 COG) — **PASS**
4. **`fetch_nz_linz_dtm`** — **New Zealand** LINZ Open Elevation (`1.0 m`, `EPSG:2193`, S3 STAC → COG) — **PASS**

Full probe log (including rejected/unreachable endpoints such as Finland NLS `401`, Slovakia ZBGIS timeout, Czechia ČÚZK old service `404`, Vorarlberg connection error, and Wallonia/Australia WCS `400`): [`data/processed/v34_new_endpoints_probe.json`](file:///C:/Users/gayai/.gemini/antigravity/scratch/chthonos-archaeological-forensics/data/processed/v34_new_endpoints_probe.json).
