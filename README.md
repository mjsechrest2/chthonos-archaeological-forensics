# CHTHONOS v2.0 ("Operation Stratigraphy") — Multi-Modal Bare-Earth LiDAR & Orbital Archaeological Forensics

**Research by Michael Sechrest** · **Live Interactive Discovery Portal:** [https://mjsechrest2.github.io/chthonos-archaeological-forensics/](https://mjsechrest2.github.io/chthonos-archaeological-forensics/) · **Illustrated PDF Dossier:** [CHTHONOS_v2_Discovery_Dossier.pdf](docs/data/CHTHONOS_v2_Discovery_Dossier.pdf)

Completing the open-source forensic discovery trilogy alongside **[PELAGOS](https://mjsechrest2.github.io/pelagos-shipwreck-forensics/)** *(Sea — Maritime Shipwreck Forensics)* and **[OURANOS](https://mjsechrest2.github.io/ouranos-celestial-forensics/)** *(Sky — Celestial Compact Remnant Forensics)*, **CHTHONOS v2.0 ("Operation Stratigraphy")** *(Earth)* screens **206.51 km² across 328 live geospatial tiles** spanning **10 global theaters** (including **4 brand-new European 1m bare-earth LiDAR nations**: Germany NRW, Belgium Flanders, Wales, and Estonia!) using **4 physically independent evidence families**, locked frozen-gate Platt calibration, multi-registry archival exclusion, and **100.0% manual visual Red-Team falsification**.

![CHTHONOS v2.0 Global 9-Theater Showcase](docs/plates/chthonos_global_master_plate.jpg)

---

## Campaign Progress Scorecard (v1.0 → v2.0)

| Metric | CHTHONOS v1.0 | **CHTHONOS v2.0 ("Operation Stratigraphy")** | Growth |
|---|---:|---:|---:|
| **Total Area Screened (Live Rasters)** | `112.76 km²` | **`206.51 km²`** | `+93.75 km² (+83.1%)` |
| **Geospatial Tiles Analyzed** | `175` | **`328`** | `+153 tiles` |
| **Global Theaters (Active Discovery)** | `6 (5 active)` | **`10 (9 active)`** | `+4 new European LiDAR nations` |
| **Raw Multi-Physics Detections** | `3,498` | **`8,435`** | `+4,937 raw detections` |
| **Visually Audited 6-Panel Plates (100% Manual)** | `205` | **`314`** | `+109 audited plates` |
| **False Alarms Ruthlessly Killed (Kill Rate)** | `183 (89.3%)` | **`282 (89.8%)`** | `+99 traps caught` |
| **Provisional Holds (Follow-Up)** | `7` | **`11`** | `+4 holds` |
| **Ironclad Uncharted Candidates (Sub-Canopy)** | `15 (10 canopy)` | **`21 (13 canopy)`** | **`+6 new Ironclad`** |
| **Verified Heritage & Academic Outreach Contacts** | `42 (6 theaters)` | **`58 (10 theaters)`** | `+16 verified contacts` |

- **Frozen-Gate Blind Validation (`70` real-coordinate controls: `34` Positive Ancient Structures + `36` Negative Modern/Natural Traps — locked strictly prior to v1.0 & v2.0 sweeps):**
  - **Overall ROC-AUC:** **`0.8856`** (`95% CI: [0.7949, 0.9526]`; Brier Score **`0.1323`**, ECE **`0.0480`**, Platt scaling `a = 0.15391`, `b = -0.682045`).
  - **Per-Theater ROC-AUC:** UK **`0.9556`** · US **`0.9286`** · Arid MENA **`0.9048`** · Netherlands **`0.8889`** · Switzerland **`0.6333`** *(steep Jura hillslope limitation documented honestly, leading to flat-terrace isolation gating)*.
  - **Empirical Null Floor (Locked Ironclad Gate `raw log BF ≥ 12.0855`, `P ≥ 0.7646`):** **`0.0%` (`0 / 26`) Modern Infrastructure FPR** (100% rejection of roundabouts, quarries, golf courses, WWTPs, reservoirs, wind turbines, farmyards, and center-pivot irrigation) and **`5.6%` (`2 / 36`)** overall Empirical Null Floor (`90.9%` Precision, `58.8%` Recall [`20/34`]).
- **Adversarial Red-Team Falsification (`314` audited plates — `100.0%` visual inspection):**
  - **282 ruthlessly killed (`89.8%` Red-Team Kill Rate):** `133 KILLED_MODERN`, `119 KILLED_NATURAL`, `29 KILLED_LOW_SNR`, and `1 KILLED_KNOWN`.
  - **11 Provisional Holds** (including `CHT-CH-024`, `CHT-SA-050`, `CHT-BE-007`, `CHT-EE-015`, `CHT-NL-119`, `CHT-MENA-115`).
  - **21 Ironclad Uncharted Survivors** across **9 active discovery theaters (10 countries)** — **13 completely sub-canopy occluded** (minimum pairwise separation **`1,352 m`**, zero duplicates) — plus an **honest scientific null result** in South America (`0 / 56` Ironclad, `98.2%` kill rate).

---

## 10-Theater Screening & Survival Breakdown

| Theater | Primary Open Sensor | Tiles | Area (km²) | Raw Detections | Audited | Killed (Kill %) | Holds | **Ironclad (Canopy)** |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Netherlands** (`NETHERLANDS_AHN4`) | PDOK AHN4 0.5m DTM | `36` | `12.04` | `920` | `34` | `27 (79.4%)` | `2` | **`5 (4)`** |
| **Arid MENA & N. Africa** (`MENA_ARID`) | 0.3m Optical + S1/S2 | `36` | `29.16` | `466` | `54` | `47 (87.0%)` | `3` | **`4 (0)`** |
| **UK / England** (`UK_ENGLAND_LIDAR`) | EA 1m Bare-Earth DTM | `56` | `35.93` | `1,589` | `41` | `36 (87.8%)` | `2` | **`3 (2)`** |
| **Switzerland** (`SWITZERLAND_ALTI3D`) | swisstopo 0.5m DTM | `50` | `18.03` | `1,451` | `36` | `32 (88.9%)` | `1` | **`3 (3)`** |
| **United States** (`US_3DEP_LIDAR`) | USGS 3DEP 1m LiDAR | `26` | `25.91` | `558` | `37` | `35 (94.6%)` | `0` | **`2 (1)`** |
| **Germany (NRW)** *(NEW v2.0)* (`GERMANY_NRW_DGM`) | Geobasis NRW 1m DGM | `28` | `17.96` | `927` | `15` | `14 (93.3%)` | `0` | **`1 (1)`** |
| **Belgium (Flanders)** *(NEW v2.0)* (`BELGIUM_FLANDERS_DHMV`) | Digitaal Vlaanderen 1m | `14` | `8.98` | `548` | `12` | `10 (83.3%)` | `1` | **`1 (1)`** |
| **Wales** *(NEW v2.0)* (`WALES_LIDAR_1M`) | DataMapWales 1m COG | `26` | `16.68` | `896` | `13` | `12 (92.3%)` | `0` | **`1 (0)`** |
| **Estonia** *(NEW v2.0)* (`ESTONIA_MAAAMET_1M`) | Maa-amet 1m ALS DTM | `14` | `8.98` | `532` | `16` | `14 (87.5%)` | `1` | **`1 (1)`** |
| **South America / Andes** (`SOUTH_AMERICA_ANDEAN`) | 0.5m Optical + S1/S2 | `42` | `32.83` | `548` | `56` | `55 (98.2%)` | `1` | **`0 (0)`** *(Honest Null)* |
| **TOTAL (10 Theaters)** | **Multi-Modal LiDAR + Orbital** | **`328`** | **`206.51`** | **`8,435`** | **`314`** | **`282 (89.8%)`** | **`11`** | **`21 (13)`** |

---

## Final 21 Ironclad Uncharted Candidates

> **Mandatory Scientific Status:** Every survivor below is a **Candidate Uncharted Archaeological Structure** derived from open remote-sensing physics — **not** a confirmed excavation discovery. Automated novelty screening queries open public registries (Historic England NHLE, NPS NRHP, Wikidata, Pleiades, OpenStreetMap) and cannot replace restricted county HERs, Dutch Archis, Flemish CAI, Welsh Coflein/Heneb HER, German LVR/LWL records, Estonian National Register, Swiss cantonal inventories, SHPO site files, or field ground-truthing.

| Candidate ID | Theater | Region (Country) | WGS84 (Lat, Lon) | Morphology | Size / Relief | Canopy | Raw log BF | Platt P | Nearest Open Registry |
|---|---|---|---|---|---:|---:|---:|---:|---|
| **`CHT-NL-003`** | `NETHERLANDS_AHN4` | Veluwe — Hoog Buurlo (NL) | `52.16954, 5.87810` | Annular Ringwork | 36.0m / 153.9cm | Yes | `16.34` | `86.2%` | Clear (>500m) |
| **`CHT-DE-013`** *(v2.0)* | `GERMANY_NRW_DGM` | Senne — Augustdorf / Oerlinghausen (DE) | `51.91757, 8.71434` | Plaggengrabhügel + Ring-Ditch | 34.0m / 197.8cm | Yes | `15.96` | `85.5%` | Clear (>500m) |
| **`CHT-NL-004`** | `NETHERLANDS_AHN4` | Veluwezoom — Onzalige Bossen (NL) | `52.04715, 6.03827` | Barrow + Ring-Ditch | 22.0m / 222.2cm | Yes | `15.83` | `85.2%` | Clear (>500m) |
| **`CHT-UK-034`** | `UK_ENGLAND_LIDAR` | Hampshire — New Forest Hatchet Moor (UK) | `50.81071, -1.49735` | Bell/Bowl Barrow | 34.0m / 82.2cm | Open | `15.47` | `84.5%` | NHLE: 378 m |
| **`CHT-US-024`** | `US_3DEP_LIDAR` | Alabama — Black Warrior River, Hale Co. (US) | `33.04223, -87.60219` | Conical Mound + Moat | 22.0m / 117.5cm | Yes | `15.45` | `84.5%` | Clear (>500m) |
| **`CHT-NL-015`** | `NETHERLANDS_AHN4` | Veluwe — Ede / Ginkelse Bos (NL) | `52.05003, 5.74732` | Triple Barrow / Langbed | 34.0m / 76.8cm | Yes | `15.10` | `83.8%` | Clear (>500m) |
| **`CHT-NL-014`** | `NETHERLANDS_AHN4` | Veluwe — Loenermark Woods (NL) | `52.10008, 6.00293` | Barrow Mound | 52.0m / 59.5cm | Yes | `14.64` | `82.8%` | Clear (>500m) |
| **`CHT-UK-036`** | `UK_ENGLAND_LIDAR` | Dorset — Purbeck Hartland Heath (UK) | `50.66994, -2.07984` | Twin Barrow / Ring-Barrow | 34.0m / 95.2cm | Yes | `14.13` | `81.7%` | Clear (>500m) |
| **`CHT-EE-010`** *(v2.0)* | `ESTONIA_MAAAMET_1M` | Saaremaa — Kaarma Terrace (EE) | `58.31232, 22.50163` | 80×65m Dry-Stone Enclosure + Cairn | 34.0m / 65.8cm | Yes | `14.11` | `81.6%` | Clear (>500m) |
| **`CHT-CH-025`** | `SWITZERLAND_ALTI3D` | Bern — Forst Central-North Plateau (CH) | `46.92445, 7.30860` | Hallstatt Grabhügel | 14.0m / 66.4cm | Yes | `14.09` | `81.6%` | Clear (>500m) |
| **`CHT-US-019`** | `US_3DEP_LIDAR` | New Mexico — Chaco East, Sandoval Co. (US) | `35.93501, -107.48535` | Puebloan Roomblock + Kiva | 32.0m / 113.4cm | Open | `13.96` | `81.3%` | Clear (>500m) |
| **`CHT-CH-019`** | `SWITZERLAND_ALTI3D` | Bern — Forst / Neuenegg West (CH) | `46.91235, 7.30681` | Twin Hallstatt Grabhügel | 14.0m / 67.8cm | Yes | `13.60` | `80.4%` | Clear (>500m) |
| **`CHT-MENA-002`** | `MENA_ARID` | Harrat al-Sham — Burqu South (Jordan) | `32.56399, 37.89104` | Multi-Cellular Basalt Wheel | 18.0m / Opt+SAR | Open | `13.57` | `80.3%` | Clear (>500m) |
| **`CHT-MENA-104`** *(v2.0)* | `MENA_ARID` | Harrat al-Sham — Burqu North (Jordan) | `32.63541, 37.91486` | Bi-Cellular Basalt Stone Enclosure | 28.0m / Opt+SAR | Open | `13.45` | `80.0%` | Clear (>500m) |
| **`CHT-UK-029`** | `UK_ENGLAND_LIDAR` | Norfolk — Thetford Forest (UK) | `52.45365, 0.67606` | Rectilinear Double Bank | 32.0m / 114.1cm | Yes | `13.23` | `79.5%` | NHLE: 416 m |
| **`CHT-WA-011`** *(v2.0)* | `WALES_LIDAR_1M` | Anglesey — Brynsiencyn / Llanidan (Wales) | `53.19232, -4.27214` | Plowed-Down Ring-Ditch Barrow | 22.0m / 56.4cm | Open | `13.03` | `79.0%` | Clear (>500m) |
| **`CHT-MENA-027`** | `MENA_ARID` | Harrat Khaybar — Central Kite Field (KSA) | `25.79347, 40.08752` | Basalt Desert Kite/Pendant | 28.0m / Opt+SAR | Open | `12.48` | `77.5%` | Clear (>500m) |
| **`CHT-CH-028`** | `SWITZERLAND_ALTI3D` | Zürich — Hardwald Kloten-Dietlikon (CH) | `47.43614, 8.60278` | Hallstatt Grabhügel | 34.0m / 63.3cm | Yes | `12.34` | `77.2%` | Wikidata: 345 m |
| **`CHT-BE-008`** *(v2.0)* | `BELGIUM_FLANDERS_DHMV` | Antwerp — Ravels Wolfsdonk (BE) | `51.38213, 4.97641` | 96×80m Rounded-Corner Enclosure | 96.0m / 134.1cm | Yes | `11.86` | `75.8%` | Clear (>500m) |
| **`CHT-MENA-014`** | `MENA_ARID` | Harrat al-Sham — Wisad Pools (Jordan) | `31.94527, 37.54783` | Spoked Basalt Wheel | 42.0m / Opt+SAR | Open | `11.72` | `75.4%` | Clear (>500m) |
| **`CHT-NL-112`** *(v2.0)* | `NETHERLANDS_AHN4` | Veluwe — Wolfheze / Bilderberg Woods (NL) | `52.00904, 5.80160` | Leveled Barrow + Continuous Ring-Ditch | 34.0m / 36.1cm | Open | `11.68` | `75.3%` | Clear (>500m) |

---

## Multi-Physics Forensic Architecture (4 Evidence Families)

1. **Family A — Bare-Earth LiDAR Micro-Topography (`0.5m–1.0m` DTM):** Multi-scale Simple Local Relief Model (SLRM), Sky-View Factor (SVF), Positive/Negative Topographic Openness, Kokalj-Somrak VAT RGB blends, directional FFT plow-ridge suppression, 12-sector outer-annulus forestry-road isolation, radial bank-ditch matched filtering, and v2.0's specialized `detect_rectilinear_earthworks_v2` playing-card/rounded-corner perimeter detector.
2. **Family B — Multi-Temporal Multispectral Cropmark & Soilmark Forensics (`Sentinel-2 L2A`):** Multi-year dry-summer vs. wet-season differential $\Delta\text{NDVI}$, $\Delta\text{NDRE}$, SWIR soilmark persistence, and irrigated-agriculture vetoes (eliminating 100% of desert center-pivots).
3. **Family C — C-Band SAR & Sub-Meter Optical Structural Forensics (`Sentinel-1 RTC` + `0.1m–0.6m` Optical):** Dual-pol VV/VH backscatter roughness anomaly fusion paired with sub-meter optical structural segmentation and an automated Esri `z=18` placeholder-tile guard.
4. **Family D — Multi-Registry Context & Mundane-Null Red-Team Competition:** Automated spatial exclusion against live **Historic England NHLE**, **NPS NRHP**, **Wikidata SPARQL**, **Pleiades**, and **OpenStreetMap**, paired with 5 explicit mundane-null tests ($H_{\text{modern}}, H_{\text{agri}}, H_{\text{geology}}, H_{\text{forestry}}, H_{\text{known}}$) and **100% human-grade visual plate auditing**.

---

## Repository Layout

- `docs/index.html` — Self-contained 4-tab GitHub Pages Discovery Portal:
  1. **Simple Guide & Progress** — Plain-English zero-jargon storytelling, v1.0 → v2.0 Progress Tracker, "Look What We Found" Flagship Gallery, and one-click Illustrated PDF download
  2. **Interactive Map & Catalog** — 10-Theater Leaflet Map with quick-jump controls, searchable Ironclad Catalog, live filtered CSV/GeoJSON/KML exports, and Forensic Dossier Drawer
  3. **Evidence Plates & Red-Team Audit** — Global + 9 Theater Master Plates, 6-Panel Lightbox Gallery, Mandatory Scientific Caveats, and Full Transparent Kill Log
  4. **Scientific Validation & Outreach** — 70-Site Blind Validation Chart.js plots, 4-Family Bayesian Explorer, Direct GIS/PDF Downloads, and Verified 10-Theater Outreach Directory
- `docs/data/CHTHONOS_v2_Discovery_Dossier.pdf` — Museum-grade illustrated multi-page executive PDF dossier generated via ReportLab + Pillow (`src/build_pdf_dossier.py`)
- `docs/data/` — Open GIS & benchmark pack (`chthonos_ironclad_catalog.{geojson,csv,kml,json}`, `chthonos_redteam_audit.{csv,json}`, `chthonos_validation_summary.json`, `chthonos_portal_data.json`)
- `docs/plates/` — All **314** individual 6-panel Forensic Evidence Plates + **9 Per-Theater Master Composite Plates** + **3×3 Global 9-Theater Showcase Plate**
- `dossiers/` — Ten theater-level Markdown forensic dossiers (`uk_england`, `netherlands_veluwe`, `switzerland_alpine`, `us_3dep`, `mena_arid`, `south_america`, `germany_nrw`, `belgium_flanders`, `wales_lidar`, `estonia_baltic`)
- `outreach/` — Verified 10-theater heritage agency & academic directory (`researcher_directory.json` with **58 live-verified contacts**, `RESEARCHER_OUTREACH_PACK.md`) and **10** tailored outreach letters (`outreach/emails/01..10_*.md`)
- `src/core/` — Live open-data connectors for 8 national/global LiDAR & orbital endpoints (`connectors.py`), LiDAR visualization (`lidar_viz.py`), multi-modal + rectilinear v2 detectors (`detectors.py`), sub-additive Bayesian fusion (`bayesian_fusion.py`), and multi-registry vetting (`registry_vetting.py`)
- `src/build_v2_portal.py` & `src/build_pdf_dossier.py` — Reproducible portal data sync, HTML generator, PDF renderer, and automated asset/schema integrity assertions
- `.github/workflows/chthonos_ci.yml` — Automated GitHub Actions CI validating catalog schema, GeoJSON/CSV/KML parity, plate existence, PDF validity, portal sync, and core Bayesian physics

---

## Reproducibility & Running Locally

```bash
# 1. Verify all 8 live open geospatial connectors & v2 rectilinear detector (9/9 tests)
pytest tests/test_core.py -v

# 2. Re-run 70-site frozen-gate blind validation benchmark
python -m src.validation.calibration

# 3. Rebuild docs/data/*, docs/index.html, and Illustrated PDF Dossier + run integrity checks
python src/build_v2_portal.py

# 4. Inspect the interactive portal locally
# Open docs/index.html directly in any browser (embedded JSON works offline & on GitHub Pages)
```

---

## Responsible Heritage Disclosure & Researcher Collaboration

We warmly invite regional heritage agencies and academic remote-sensing groups across all 10 theaters—including **Historic England**, **RCE / Utrecht / Leiden / Heritage Quest**, **Swiss Cantonal Archaeology Services**, **LVR-Amt für Bodendenkmalpflege / LWL-Archäologie (NRW)**, **Agentschap Onroerend Erfgoed / Ghent University (Flanders)**, **RCAHMW / Heneb / Cadw (Wales)**, **Muinsuskaitseamet / University of Tartu (Estonia)**, **University of Alabama OAR / Chaco Research Archive / CAST / SHPOs**, **Oxford EAMENA / APAAME / UWA AAKSA**, and **GeoPACHA / Yamagata Institute of Nasca**—to cross-check these candidates against restricted local archives and conduct non-invasive ground-truthing. Any official heritage authority may request immediate coordinate coarsening or redaction for loot-sensitive sites via GitHub Issues.

*Part of the open-science forensic discovery trilogy by **Michael Sechrest**: [PELAGOS](https://mjsechrest2.github.io/pelagos-shipwreck-forensics/) · [OURANOS](https://mjsechrest2.github.io/ouranos-celestial-forensics/) · [CHTHONOS](https://mjsechrest2.github.io/chthonos-archaeological-forensics/).*
