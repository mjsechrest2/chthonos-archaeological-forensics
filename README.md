# CHTHONOS v3.3 ("Operation Half-Thousand") — Multi-Modal Bare-Earth LiDAR & Orbital Archaeological Forensics

**Research by Michael Sechrest** · **Live Interactive Discovery Portal:** [https://mjsechrest2.github.io/chthonos-archaeological-forensics/](https://mjsechrest2.github.io/chthonos-archaeological-forensics/) · **Illustrated PDF Dossier:** [CHTHONOS_v3_3_Discovery_Dossier.pdf](docs/data/CHTHONOS_v3_3_Discovery_Dossier.pdf)

Completing the open-source forensic discovery trilogy alongside **[PELAGOS](https://mjsechrest2.github.io/pelagos-shipwreck-forensics/)** *(Sea — Maritime Shipwreck Forensics)* and **[OURANOS](https://mjsechrest2.github.io/ouranos-celestial-forensics/)** *(Sky — Celestial Compact Remnant Forensics)*, **CHTHONOS v3.3 ("Operation Half-Thousand")** *(Earth)* surpasses the **500 km² milestone** — screening **536.33 km² across 868 live geospatial tiles** spanning **13 global theaters** (including **Wave 11 High-Yield sweeps** across Jordan/Saudi basalt *harraat*, Netherlands AHN4 0.5m, UK England EA 1m, and US USGS 3DEP 1m) using **4 physically independent evidence families**, a **140-site 12-theater frozen-gate blind validation benchmark** (including **70 zero-tuning out-of-sample controls** across 7 European LiDAR theaters achieving **70-site OOS ROC-AUC `0.9200`** and **20-site Scotland+Brandenburg OOS ROC-AUC `0.9700` with `0.0%` FPR**), multi-registry archival exclusion, and **100.0% manual visual Red-Team falsification**.

![CHTHONOS v3.3 Global 11-Theater Showcase](docs/plates/chthonos_global_master_plate.jpg)

---

## Campaign Progress Scorecard (v1.0 → v2.0 → v3.3)

| Metric | CHTHONOS v1.0 | CHTHONOS v2.0 | **CHTHONOS v3.3 ("Operation Half-Thousand")** | Total Growth |
|---|---:|---:|---:|---:|
| **Total Area Screened (Live Rasters)** | `112.76 km²` | `206.51 km²` | **`536.33 km²`** | `+423.57 km² (+375.6%)` |
| **Geospatial Tiles Analyzed** | `175` | `328` | **`868`** | `+693 tiles` |
| **Global Theaters (Active Discovery)** | `6 (5 active)` | `10 (9 active)` | **`13 (11 active, 2 honest nulls)`** | `+7 European LiDAR theaters` |
| **Raw Multi-Physics Detections** | `3,498` | `8,435` | **`22,818`** | `+19,320 raw detections` |
| **Visually Audited 6-Panel Plates (100%)** | `205` | `314` | **`623`** | `+418 audited plates` |
| **False Alarms Ruthlessly Killed (Kill Rate)** | `183 (89.3%)` | `282 (89.8%)` | **`564 (90.5%)`** | `+381 traps caught` |
| **Provisional Holds (Follow-Up)** | `7` | `11` | **`18`** | `+11 holds` |
| **Verified Uncharted Discoveries (Sub-Canopy)** | `15 (10 canopy)` | `21 (13 canopy)` | **`41 (38 Tier-1 + 3 Tier-2 · 21 canopy)`** | **`+26 verified discoveries`** |
| **Blind Validation Controls (Theaters)** | `70 (5 theaters)` | `70 (5 theaters)` | **`140 (12 theaters · 70 OOS)`** | **`+70 zero-tuning OOS controls`** |
| **Verified Heritage & Academic Contacts** | `42 (6 theaters)` | `58 (10 theaters)` | **`73 (13 theaters)`** | `+31 verified contacts` |

- **140-Site 12-Theater Frozen-Gate Blind Validation (ZERO Parameter Tuning — exact locked `frozen_gates.json`: `raw log BF ≥ 12.0855`, `P ≥ 0.7646`, Platt `a = 0.15391`, `b = -0.682045`):**
  - **Combined 140-Site Global Benchmark (`69` Positive Ancient Structures + `71` Negative Modern/Natural Traps across `12` Theaters):** **ROC-AUC `0.8979`** (`95% CI: [0.8422, 0.9451]`; Brier `0.1306`, ECE `0.0628`; `TP=40, FN=29, FP=4, TN=67`; Precision **`90.9%`**, Recall `58.0%`, Null FPR `5.6%` [4/71], Modern-Trap FPR **`2.1%`** [1/48], Natural-Trap FPR `12.0%` [3/25]).
  - **20-Site Zero-Tuning Out-of-Sample Extension (Scotland SRSP 1m + Germany Brandenburg DGM1):** **OOS ROC-AUC `0.9700`** (`95% CI: [0.8800, 1.0000]`; Brier `0.1246`; `TP=5, FN=5, FP=0, TN=10`; **Precision `100.0%`**, **Null FPR `0.0%`** [0/10]) — **Scotland `1.0000`** (1/5 TP, 0/5 FP) · **Brandenburg `0.9600`** (4/5 TP, 0/5 FP, cleanly rejecting Weichselian kettle hole *Soll* & all 4 modern traps).
  - **Combined 70-Site Zero-Tuning OOS Proof (7 European LiDAR Theaters: EU-50 + SC/BB-20):** **OOS ROC-AUC `0.9200`** (`95% CI: [0.8424, 0.9788]`; `TP=20, FN=15, FP=2, TN=33`; Precision `90.9%`, Recall `57.1%`, Null FPR `5.7%` [2/35]).
  - **Original 70-Site Calibration Suite (5 Theaters — 100% Untouched):** **ROC-AUC `0.8856`** (`95% CI: [0.7949, 0.9526]`; `TP=20, FN=14, FP=2, TN=34`; Modern-Trap FPR **`0.0%`** [0/26]; UK `0.9556`, US `0.9286`, MENA `0.9048`, NL `0.8889`, CH `0.6333`).
- **Adversarial Red-Team Falsification (`623` audited plates — `100.0%` visual inspection):**
  - **564 ruthlessly killed (`90.5%` Red-Team Kill Rate):** every modern road, WWII airfield berm, quarry, historic New Forest marl pit, Salisbury Plain MOD track earthwork, Fife coal-shaft *bing*, agricultural stone clearance pile (*kivihunnik*), Weichselian glacial kettle hole (*Soll*), forestry ditch, floodplain creek meander, and geological outcrop visually falsified and logged transparently.
  - **18 Provisional Holds** (including `CHT-SC-008`, `CHT-MENA-606`, `CHT-MENA-618`, `CHT-FR-001`, `CHT-NL-215`, `CHT-MENA-222`, `CHT-EE-201`, `CHT-CH-024`, `CHT-SA-050`, `CHT-BE-007`).
  - **41 Verified Uncharted Discoveries** (`38` Tier-1 Ironclad clearing `log BF ≥ 12.0855` + `3` Tier-2 Visual Priority `CHT-BE-008`, `CHT-MENA-014`, `CHT-NL-112`) across **11 active discovery theaters (12 countries/nations)** — **21 sub-canopy occluded** (strict `>=100m` spatial deduplication verified) — plus **2 honest scientific null theaters** (South America `0 / 56` and Germany Brandenburg `0 / 9`).

---

## 13-Theater Screening & Survival Breakdown

| Theater | Primary Open Sensor | Tiles | Area (km²) | Raw Detections | Audited | Killed (Kill %) | Holds | **Verified (Canopy)** |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Arid MENA & N. Africa** *(v3.3 Wave 11)* (`MENA_ARID`) | 0.3m Optical + S1/S2 | `168` | `136.08` | `2,452` | `140` | `120 (85.7%)` | `6` | **`14 (0)`** |
| **Netherlands** *(v3.3 Wave 11)* (`NETHERLANDS_AHN4`) | PDOK AHN4 0.5m DTM | `120` | `39.62` | `3,373` | `79` | `68 (86.1%)` | `3` | **`8 (7)`** |
| **France** (`FRANCE_LIDAR_HD`) | IGN LiDAR HD 0.5m DTM | `86` | `31.01` | `2,017` | `38` | `33 (86.8%)` | `1` | **`4 (3)`** |
| **UK / England** *(v3.3 Wave 11)* (`UK_ENGLAND_LIDAR`) | EA 1m Bare-Earth DTM | `100` | `64.16` | `3,015` | `63` | `58 (92.1%)` | `2` | **`3 (2)`** |
| **Switzerland** (`SWITZERLAND_ALTI3D`) | swisstopo 0.5m DTM | `50` | `18.03` | `1,451` | `36` | `32 (88.9%)` | `1` | **`3 (3)`** |
| **United States** *(v3.3 Wave 11)* (`US_3DEP_LIDAR`) | USGS 3DEP 1m LiDAR | `60` | `59.71` | `1,830` | `55` | `53 (96.4%)` | `0` | **`2 (1)`** |
| **Germany (NRW)** (`GERMANY_NRW_DGM`) | Geobasis NRW 1m DGM | `54` | `34.63` | `1,463` | `33` | `31 (93.9%)` | `0` | **`2 (2)`** |
| **Wales** (`WALES_LIDAR_1M`) | DataMapWales 1m COG | `50` | `31.83` | `1,568` | `22` | `20 (90.9%)` | `0` | **`2 (0)`** |
| **Scotland** (`SCOTLAND_LIDAR_1M`) | SRSP 1m Bare-Earth COG | `46` | `29.41` | `1,716` | `25` | `23 (92.0%)` | `1` | **`1 (1)`** |
| **Belgium (Flanders)** (`BELGIUM_FLANDERS_DHMV`) | Digitaal Vlaanderen 1m | `38` | `24.38` | `1,458` | `27` | `25 (92.6%)` | `1` | **`1 (1)`** |
| **Estonia** (`ESTONIA_MAAAMET_1M`) | Maa-amet 1m ALS DTM | `38` | `24.38` | `1,323` | `40` | `37 (92.5%)` | `2` | **`1 (1)`** |
| **South America / Andes** (`SOUTH_AMERICA_ANDEAN`) | 0.5m Optical + S1/S2 | `42` | `32.83` | `548` | `56` | `55 (98.2%)` | `1` | **`0 (0)`** *(Honest Null)* |
| **Germany (Brandenburg)** (`GERMANY_BRANDENBURG_DGM`) | LGB GeoBasis-BB 1m DGM1 | `16` | `10.27` | `604` | `9` | `9 (100.0%)` | `0` | **`0 (0)`** *(Honest Null)* |
| **TOTAL (13 Theaters)** | **Multi-Modal LiDAR + Orbital** | **`868`** | **`536.33`** | **`22,818`** | **`623`** | **`564 (90.5%)`** | **`18`** | **`41 (21)`** |

---

## Final 41 Verified Uncharted Discoveries (38 Tier-1 Ironclad + 3 Tier-2 Visual Priority)

> **Mandatory Scientific Status:** Every survivor below is a **Candidate Uncharted Archaeological Structure** derived from open remote-sensing physics — **not** a confirmed excavation discovery. Automated novelty screening queries open public registries (Historic England NHLE, NPS NRHP, Wikidata, Pleiades, OpenStreetMap) and cannot replace restricted county HERs, Historic Environment Scotland Trove/Canmore, Dutch Archis, Flemish CAI, Welsh Coflein/Heneb HER, German LVR/LWL/BLDAM records, Estonian National Register, French SRA / Patriarche / INRAP archives, Swiss cantonal inventories, SHPO site files, or field ground-truthing.

### v3.3 "Operation Half-Thousand" Wave 11 Tier-1 Ironclad Survivors (2)

| Candidate ID | Theater | Region (Country) | WGS84 (Lat, Lon) | Morphology | Visually Measured Size / Relief | Canopy | Raw log BF | Platt P | Nearest Open Registry |
|---|---|---|---|---|---:|---:|---:|---:|---|
| **`CHT-NL-810`** *(v3.3 NEW!)* | `NETHERLANDS_AHN4` | Noord-Brabant — Strabrechtse Heide (NL) | `51.39393, 5.59527` | Circular Burial Barrow + Shallow Ring-Ditch | 26.0×24.0m / 73.8cm | Yes | `13.47` | `80.1%` | Clear (>500m) |
| **`CHT-MENA-818`** *(v3.3 NEW!)* | `MENA_ARID` | Harrat al-Sham — Ruwayshid Central-South (Jordan) | `32.27547, 37.99686` | Multi-Cellular Basalt Stone Compound + Ring-Chamber | 68.0×48.0m / Opt+SAR | Open | `13.39` | `79.9%` | Clear (>500m) |

### v3.2 "Operation Meridian" Wave 10 Tier-1 Ironclad Survivors (4)

| Candidate ID | Theater | Region (Country) | WGS84 (Lat, Lon) | Morphology | Visually Measured Size / Relief | Canopy | Raw log BF | Platt P | Nearest Open Registry |
|---|---|---|---|---|---:|---:|---:|---:|---|
| **`CHT-NL-701`** *(v3.2 NEW!)* | `NETHERLANDS_AHN4` | Gelderland — Veluwe Planken Wambuis (NL) | `52.07414, 5.79323` | Prehistoric Barrow Alignment (3 Mounds) | 16.0×15.0m / 64.9cm | Yes | `15.64` | `84.9%` | Clear (>500m) |
| **`CHT-MENA-703`** *(v3.2 NEW!)* | `MENA_ARID` | Harrat al-Sham — Ruwayshid West (Jordan) | `32.42478, 37.99066` | Thick-Walled Basalt Ring Enclosure + Cells | 18.0×16.0m / Opt+SAR | Open | `14.80` | `83.2%` | Clear (>500m) |
| **`CHT-MENA-710`** *(v3.2 NEW!)* | `MENA_ARID` | Harrat al-Sham — Ruwayshid West (Jordan) | `32.42364, 37.98555` | Multi-Cellular Basalt Stone Compound | 48.0×36.0m / Opt+SAR | Open | `13.89` | `81.1%` | Clear (>500m) |
| **`CHT-MENA-711`** *(v3.2 NEW!)* | `MENA_ARID` | Harrat Khaybar — Central-East (Saudi Arabia) | `25.83753, 40.15623` | Basalt Funerary Pendant / Keyhole Enclosure | 82.0×36.0m / Opt+SAR | Open | `13.88` | `81.1%` | Clear (>500m) |

### v3.1 "Operation New Horizons" Tier-1 Ironclad Survivors (5)

| Candidate ID | Theater | Region (Country) | WGS84 (Lat, Lon) | Morphology | Visually Measured Size / Relief | Canopy | Raw log BF | Platt P | Nearest Open Registry |
|---|---|---|---|---|---:|---:|---:|---:|---|
| **`CHT-SC-004`** *(v3.1 NEW!)* | `SCOTLAND_LIDAR_1M` | Scottish Borders — Dere Street Corridor (Scotland) | `55.47304, -2.51848` | Sub-Canopy Round Barrow / Ring-Cairn | 16.0×15.0m / 102.7cm | Yes | `15.53` | `84.7%` | Clear (>500m) |
| **`CHT-MENA-605`** *(v3.1 NEW!)* | `MENA_ARID` | Harrat al-Sham — Ruwayshid West-South (Jordan) | `32.45601, 37.94066` | Multi-Cellular Basalt Compound + Guiding Walls | 84.0×62.0m / Opt+SAR | Open | `14.97` | `83.5%` | Clear (>500m) |
| **`CHT-MENA-610`** *(v3.1 NEW!)* | `MENA_ARID` | Harrat al-Sham — Ruwayshid South-Central (Jordan) | `32.33320, 38.01362` | Multi-Cellular Basalt Stone Compound | 64.0×48.0m / Opt+SAR | Open | `14.37` | `82.2%` | Clear (>500m) |
| **`CHT-MENA-612`** *(v3.1 NEW!)* | `MENA_ARID` | Harrat al-Sham — Qasr Burqu WNW (Jordan) | `32.67862, 37.82360` | Agglomerated Multi-Cellular Basalt Complex | 110.0×68.0m / Opt+SAR | Open | `14.07` | `81.5%` | Clear (>500m) |
| **`CHT-MENA-615`** *(v3.1 NEW!)* | `MENA_ARID` | Harrat al-Sham — Ruwayshid Far-Southwest (Jordan) | `32.39467, 38.04225` | Solitary Thick-Walled Basalt Ring Enclosure | 16.0×14.0m / Opt+SAR | Open | `13.89` | `81.1%` | Clear (>500m) |

### v2.1–v2.4 Deep Field & Goldmine Tier-1 Survivors (9)

| Candidate ID | Theater | Region (Country) | WGS84 (Lat, Lon) | Morphology | Size / Relief | Canopy | Raw log BF | Platt P | Nearest Open Registry |
|---|---|---|---|---|---:|---:|---:|---:|---|
| **`CHT-WA-202`** *(v2.1)* | `WALES_LIDAR_1M` | Swansea — Gower Fairwood Common (Wales) | `51.60735, -4.08448` | Conical Barrow + Ring-Ditch | 14.0m / 165.1cm | Open | `16.30` | `86.1%` | Wiki: 406 m |
| **`CHT-FR-006`** *(v2.1)* | `FRANCE_LIDAR_HD` | Alsace — Forêt de Haguenau (FR) | `48.82819, 7.85200` | Hallstatt/Bronze Age Tumulus | 34.0m / 61.0cm | Yes | `14.91` | `83.4%` | Clear (>500m) |
| **`CHT-DE-204`** *(v2.1)* | `GERMANY_NRW_DGM` | NRW — Wahner Heide Telegraphenberg (DE) | `50.82440, 7.17241` | Twin Rhineland Barrow Pair | 34.0m / 104.5cm | Yes | `14.77` | `83.1%` | Wiki: 459 m |
| **`CHT-MENA-202`** *(v2.1)* | `MENA_ARID` | Harrat al-Sham — Wisad Pools NW (Jordan) | `31.99010, 37.46817` | 6-Chamber Basalt Wheel Compound | 18.0m / Opt+SAR | Open | `14.64` | `82.8%` | Clear (>500m) |
| **`CHT-FR-301`** *(v2.3)* | `FRANCE_LIDAR_HD` | Burgundy — Forêt de Châtillon (FR) | `47.82385, 4.66224` | Double-Compartmented Gallo-Roman Enclosure | 90×80m / 80.7cm | Yes | `14.45` | `82.4%` | Clear (>500m) |
| **`CHT-NL-203`** *(v2.1)* | `NETHERLANDS_AHN4` | Veluwe — Vierhouten / Gortelse Bos (NL) | `52.31074, 5.87435` | Bell-Curve Barrow Mound | 22.0m / 93.1cm | Yes | `14.29` | `82.0%` | Clear (>500m) |
| **`CHT-FR-016`** *(v2.1)* | `FRANCE_LIDAR_HD` | Hauts-de-France — Forêt de Compiègne (FR) | `49.38410, 2.91504` | Ring-Ditched Barrow / Tumulus | 14.0m / 41.7cm | Yes | `13.74` | `80.7%` | Clear (>500m) |
| **`CHT-MENA-215`** *(v2.1)* | `MENA_ARID` | Harrat al-Sham — Wisad Pools Far-East (Jordan) | `31.95642, 37.61274` | 4-Chamber Basalt Enclosure Cluster | 18.0m / Opt+SAR | Open | `13.38` | `79.8%` | Clear (>500m) |
| **`CHT-FR-020`** *(v2.1)* | `FRANCE_LIDAR_HD` | Lorraine — Forêt de Haye (FR) | `48.68368, 6.06160` | Multi-Room Gallo-Roman Enclosure | 90×55m / 60.7cm | Yes* | `12.82` | `78.4%` | Clear (>500m) |

### Locked v1.0 & v2.0 Ironclad Survivors (21)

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
  1. **Simple Guide & Progress** — Plain-English zero-jargon storytelling, v1.0 → v2.0 → v3.3 Progress Tracker, "Look What We Found" Flagship Gallery, and one-click Illustrated PDF download
  2. **Interactive Map & Catalog** — 13-Theater Leaflet Map with quick-jump controls, searchable Ironclad Catalog, live filtered CSV/GeoJSON/KML exports, and Forensic Dossier Drawer
  3. **Evidence Plates & Red-Team Audit** — Global + 11 Per-Theater Master Plates, 6-Panel Lightbox Gallery, Mandatory Scientific Caveats, and Full Transparent Kill Log
  4. **Scientific Validation & Outreach** — 140-Site 12-Theater Blind Validation Chart.js plots, 4-Family Bayesian Explorer, Direct GIS/PDF/CSV Downloads, and Verified 13-Theater Outreach Directory
- `docs/data/CHTHONOS_v3_3_Discovery_Dossier.pdf` — Museum-grade illustrated multi-page executive PDF dossier generated via ReportLab + Pillow (`src/build_pdf_dossier.py`, with synced legacy `v3_2`, `v3_1` & `v2` copies)
- `docs/data/` — Open GIS & benchmark pack (`chthonos_ironclad_catalog.{geojson,csv,kml,json}`, `chthonos_redteam_audit.{csv,json}`, `chthonos_validation_summary.json`, `chthonos_blind_validation_140.csv`, `chthonos_portal_data.json`)
- `docs/plates/` — All **623** individual 6-panel Forensic Evidence Plates + **11 Per-Theater Master Composite Plates** + **Global 11-Theater Showcase Plate**
- `dossiers/` — Thirteen theater-level Markdown forensic dossiers (`uk_england`, `netherlands_veluwe`, `switzerland_alpine`, `us_3dep`, `mena_arid`, `south_america`, `germany_nrw`, `belgium_flanders`, `wales_lidar`, `estonia_baltic`, `france_lidarhd`, `germany_brandenburg`, `scotland_lidar`)
- `outreach/` — Verified 13-theater heritage agency & academic directory (`researcher_directory.json` with **73 live-verified contacts**, `RESEARCHER_OUTREACH_PACK.md`) and **13** tailored outreach letters (`outreach/emails/01..13_*.md`)
- `src/core/` — Live open-data connectors for 10 national/global LiDAR & orbital endpoints (`connectors.py`, including SRSP Scotland AWS Open Data COGs & GeoBasis-BB Brandenburg WCS), LiDAR visualization (`lidar_viz.py`), multi-modal + rectilinear v2 detectors (`detectors.py`), sub-additive Bayesian fusion (`bayesian_fusion.py`), and multi-registry vetting (`registry_vetting.py`)
- `src/build_v2_portal.py` & `src/build_pdf_dossier.py` — Reproducible portal data sync, HTML generator, PDF renderer, and automated asset/schema integrity assertions
- `.github/workflows/chthonos_ci.yml` — Automated GitHub Actions CI validating catalog schema, GeoJSON/CSV/KML parity, plate existence, PDF validity, portal sync, and core Bayesian physics

---

## Reproducibility & Running Locally

```bash
# 1. Verify all 8 live open geospatial connectors & v2 rectilinear detector (9/9 tests)
pytest tests/test_core.py -v

# 2. Run ruthless automated cross-file portal, catalog, validation & asset self-audit
pytest tests/test_portal_audit.py -v

# 3. Rebuild docs/data/*, docs/index.html, and Illustrated PDF Dossier + run integrity checks
python src/build_v2_portal.py

# 4. Inspect the interactive portal locally
# Open docs/index.html directly in any browser (embedded JSON works offline & on GitHub Pages)
```

---

## Responsible Heritage Disclosure & Researcher Collaboration

We warmly invite regional heritage agencies and academic remote-sensing groups across all 13 theaters—including **Historic England**, **Historic Environment Scotland (Trove/Canmore Archives & NCAP) / Universities of Glasgow, Aberdeen & Edinburgh**, **RCE / Utrecht / Leiden / Heritage Quest**, **Swiss Cantonal Archaeology Services**, **LVR-Amt für Bodendenkmalpflege / LWL-Archäologie (NRW)**, **BLDAM / FU Berlin (Brandenburg)**, **INRAP / DRAC-SRA / CNRS Chrono-environnement / UMR 7044 (France)**, **Agentschap Onroerend Erfgoed / Ghent University (Flanders)**, **RCAHMW / Heneb / Cadw (Wales)**, **Muinsuskaitseamet / University of Tartu (Estonia)**, **University of Alabama OAR / Chaco Research Archive / CAST / SHPOs**, **Oxford EAMENA / APAAME / UWA AAKSA**, and **GeoPACHA / Yamagata Institute of Nasca**—to cross-check these candidates against restricted local archives and conduct non-invasive ground-truthing. Any official heritage authority may request immediate coordinate coarsening or redaction for loot-sensitive sites via GitHub Issues.

*Part of the open-science forensic discovery trilogy by **Michael Sechrest**: [PELAGOS](https://mjsechrest2.github.io/pelagos-shipwreck-forensics/) · [OURANOS](https://mjsechrest2.github.io/ouranos-celestial-forensics/) · [CHTHONOS](https://mjsechrest2.github.io/chthonos-archaeological-forensics/).*
