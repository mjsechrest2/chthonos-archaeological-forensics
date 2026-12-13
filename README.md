# CHTHONOS v1.0 — Multi-Modal Bare-Earth LiDAR & Orbital Archaeological Forensics

**Research by Michael Sechrest** · **Live Interactive Discovery Portal:** [https://mjsechrest2.github.io/chthonos-archaeological-forensics/](https://mjsechrest2.github.io/chthonos-archaeological-forensics/)

Completing the open-source forensic discovery trilogy alongside **[PELAGOS](https://mjsechrest2.github.io/pelagos-shipwreck-forensics/)** *(Sea — Maritime Shipwreck Forensics)* and **[OURANOS](https://mjsechrest2.github.io/ouranos-celestial-forensics/)** *(Sky — Celestial Compact Remnant Forensics)*, **CHTHONOS v1.0** *(Earth)* screens **112.76 km² across 175 live geospatial tiles** in **6 global theaters** using **4 physically independent evidence families**, frozen-gate Platt calibration, multi-registry archival exclusion, and **100.0% manual visual Red-Team falsification**.

![CHTHONOS Global Master Showcase](docs/plates/chthonos_global_master_plate.jpg)

---

## Campaign Totals & Scientific Highlights

- **112.76 km² screened across 175 live tiles** (`47.97 km²` European 0.5m–1.0m bare-earth LiDAR across 99 tiles + `64.79 km²` Global US/MENA/Andes across 76 tiles) → **3,498 raw detections** → **205 candidate anomalies visually audited (100.0% manual plate inspection)**.
- **Frozen-Gate Blind Validation (`70` real-coordinate controls: `34` Positive Ancient Structures + `36` Negative Modern/Natural Traps):**
  - **Overall ROC-AUC:** **`0.8856`** (`95% CI: [0.7949, 0.9526]`; Brier Score **`0.1323`**, ECE **`0.0480`**, Platt scaling `a = 0.15391`, `b = -0.682045`).
  - **Per-Theater ROC-AUC:** UK **`0.9556`** · US **`0.9286`** · Arid MENA **`0.9048`** · Netherlands **`0.8889`** · Switzerland **`0.6333`** *(steep Jura hillslope limitation documented honestly, leading to flat-terrace isolation gating)*.
  - **Empirical Null Floor (Locked Ironclad Gate `raw log BF ≥ 12.0855`, `P ≥ 0.7646`):** **`0.0%` (`0 / 26`) Modern Infrastructure FPR** (100% rejection of roundabouts, quarries, golf courses, WWTPs, reservoirs, wind turbines, farmyards, and center-pivot irrigation) and **`5.6%` (`2 / 36`)** overall Empirical Null Floor (`90.9%` Precision, `58.8%` Recall [`20/34`]; Provisional Screening Gate yields `76.5%` Recall at `16.7%` FPR).
- **Adversarial Red-Team Falsification (`205` audited plates):**
  - **183 ruthlessly killed (`89.3%` Red-Team Kill Rate):** `78 KILLED_MODERN` (forestry tracks, bell-pits, WWII bunkers, suburban edges, boat docks, orchards, gravel pits), `76 KILLED_NATURAL` (stream meanders, Mima pimple-mound fields, karst sinkholes, drift dunes, wadis), `28 KILLED_LOW_SNR` (including 26 Wave-1 Esri `z=18` grey placeholder tiles caught visually and fixed in `src/core/connectors.py`), and `1 KILLED_KNOWN`.
  - **7 Provisional Holds** (including `CHT-CH-024`, a straight raised sub-canopy causeway in Bern Bremgartenwald, and `CHT-SA-050`, faint parallel desert lines on Peru's Pampa de Socos).
  - **15 Ironclad Uncharted Survivors** across **5 active discovery theaters (6 countries)** — **10 completely sub-canopy occluded** — plus an **honest scientific null result** in South America (`0 / 51` Ironclad, `98.0%` kill rate due to the `1.15 m/px` open optical resolution ceiling without bare-earth LiDAR).

---

## Final 15 Ironclad Uncharted Candidates

> **Mandatory Scientific Status:** Every survivor below is a **Candidate Uncharted Archaeological Structure** derived from open remote-sensing physics — **not** a confirmed excavation discovery. Automated novelty screening queries open public registries (Historic England NHLE, NPS NRHP, Wikidata, Pleiades, OpenStreetMap) and cannot replace restricted county HERs, national Archis/cantonal inventories, SHPO site files, or field ground-truthing.

| Candidate ID | Theater | Region (Country) | WGS84 (Lat, Lon) | Morphology | Size / Relief | Canopy | Raw log BF | Platt P | Nearest Open Registry |
|---|---|---|---|---|---:|---:|---:|---:|---|
| **`CHT-NL-003`** | `NETHERLANDS_AHN4` | Veluwe — Hoog Buurlo (NL) | `52.16954, 5.87810` | Annular Ringwork | 36.0m / 153.9cm | Yes | `16.34` | `86.2%` | Clear (>500m) |
| **`CHT-NL-004`** | `NETHERLANDS_AHN4` | Veluwezoom — Onzalige Bossen (NL) | `52.04715, 6.03827` | Barrow + Ring-Ditch | 22.0m / 222.2cm | Yes | `15.83` | `85.2%` | Clear (>500m) |
| **`CHT-UK-034`** | `UK_ENGLAND_LIDAR` | Hampshire — New Forest Hatchet Moor (UK) | `50.81071, -1.49735` | Bell/Bowl Barrow | 34.0m / 82.2cm | Open | `15.47` | `84.5%` | NHLE: 378 m |
| **`CHT-US-024`** | `US_3DEP_LIDAR` | Alabama — Black Warrior River, Hale Co. (US) | `33.04223, -87.60219` | Conical Mound + Moat | 22.0m / 117.5cm | Yes | `15.45` | `84.5%` | Clear (>500m) |
| **`CHT-NL-015`** | `NETHERLANDS_AHN4` | Veluwe — Ede / Ginkelse Bos (NL) | `52.05003, 5.74732` | Triple Barrow / Langbed | 34.0m / 76.8cm | Yes | `15.10` | `83.8%` | Clear (>500m) |
| **`CHT-NL-014`** | `NETHERLANDS_AHN4` | Veluwe — Loenermark Woods (NL) | `52.10008, 6.00293` | Barrow Mound | 52.0m / 59.5cm | Yes | `14.64` | `82.8%` | Clear (>500m) |
| **`CHT-UK-036`** | `UK_ENGLAND_LIDAR` | Dorset — Purbeck Hartland Heath (UK) | `50.66994, -2.07984` | Twin Barrow / Ring-Barrow | 34.0m / 95.2cm | Yes | `14.13` | `81.7%` | Clear (>500m) |
| **`CHT-CH-025`** | `SWITZERLAND_ALTI3D` | Bern — Forst Central-North Plateau (CH) | `46.92445, 7.30860` | Hallstatt Grabhügel | 14.0m / 66.4cm | Yes | `14.09` | `81.6%` | Clear (>500m) |
| **`CHT-US-019`** | `US_3DEP_LIDAR` | New Mexico — Chaco East, Sandoval Co. (US) | `35.93501, -107.48535` | Puebloan Roomblock + Kiva | 32.0m / 113.4cm | Open | `13.96` | `81.3%` | Clear (>500m) |
| **`CHT-CH-019`** | `SWITZERLAND_ALTI3D` | Bern — Forst / Neuenegg West (CH) | `46.91235, 7.30681` | Twin Hallstatt Grabhügel | 14.0m / 67.8cm | Yes | `13.60` | `80.4%` | Clear (>500m) |
| **`CHT-MENA-002`** | `MENA_ARID` | Harrat al-Sham — Burqu South (Jordan) | `32.56399, 37.89104` | Multi-Cellular Basalt Wheel | 18.0m / Optical+SAR | Open | `13.57` | `80.3%` | Clear (>500m) |
| **`CHT-UK-029`** | `UK_ENGLAND_LIDAR` | Norfolk — Thetford Forest (UK) | `52.45365, 0.67606` | Rectilinear Double Bank | 32.0m / 114.1cm | Yes | `13.23` | `79.5%` | NHLE: 416 m |
| **`CHT-MENA-027`** | `MENA_ARID` | Harrat Khaybar — Central Kite Field (KSA) | `25.79347, 40.08752` | Basalt Desert Kite/Pendant | 28.0m / Optical+SAR | Open | `12.48` | `77.5%` | Clear (>500m) |
| **`CHT-CH-028`** | `SWITZERLAND_ALTI3D` | Zürich — Hardwald Kloten-Dietlikon (CH) | `47.43614, 8.60278` | Hallstatt Grabhügel | 34.0m / 63.3cm | Yes | `12.34` | `77.2%` | Wikidata: 345 m |
| **`CHT-MENA-014`** | `MENA_ARID` | Harrat al-Sham — Wisad Pools (Jordan) | `31.94527, 37.54783` | Spoked Basalt Wheel | 42.0m / Optical+SAR | Open | `11.72` | `75.4%` | Clear (>500m) |

---

## Multi-Physics Forensic Architecture (4 Evidence Families)

1. **Family A — Bare-Earth LiDAR Micro-Topography (`0.5m–1.0m` DTM):** Multi-scale Simple Local Relief Model (SLRM), Sky-View Factor (SVF), Positive/Negative Topographic Openness, Kokalj-Somrak VAT RGB blends, directional FFT plow-ridge suppression, 12-sector outer-annulus forestry-road isolation, and radial/rectilinear bank-ditch matched filtering.
2. **Family B — Multi-Temporal Multispectral Cropmark & Soilmark Forensics (`Sentinel-2 L2A`):** Multi-year dry-summer vs. wet-season differential $\Delta\text{NDVI}$, $\Delta\text{NDRE}$, SWIR soilmark persistence, and irrigated-agriculture vetoes (eliminating 100% of desert center-pivots).
3. **Family C — C-Band SAR & Sub-Meter Optical Structural Forensics (`Sentinel-1 RTC` + `0.1m–0.6m` Optical):** Dual-pol VV/VH backscatter roughness anomaly fusion paired with sub-meter optical structural segmentation and an automated Esri placeholder-tile fallback guard.
4. **Family D — Multi-Registry Context & Mundane-Null Red-Team Competition:** Automated spatial exclusion against live **Historic England NHLE**, **NPS NRHP**, **Wikidata SPARQL**, **Pleiades**, and **OpenStreetMap**, paired with 5 explicit mundane-null tests ($H_{\text{modern}}, H_{\text{agri}}, H_{\text{geology}}, H_{\text{forestry}}, H_{\text{known}}$) and **100% human-grade visual plate auditing**.

---

## Repository Layout

- `docs/index.html` — Self-contained GitHub Pages Discovery Portal (interactive Leaflet satellite/topo map, Chart.js blind validation ROC & score-separation panels, searchable/filterable catalog with live CSV/GeoJSON/KML exports, embedded high-res evidence plates with Lightbox modal, and transparent Red-Team Audit Log)
- `docs/.nojekyll` — Disables Jekyll processing for direct static GitHub Pages serving
- `docs/data/` — Ready-to-download GIS & benchmark packages (`chthonos_ironclad_catalog.{geojson,csv,kml,json}`, `chthonos_redteam_audit.{csv,json}`, `chthonos_validation_summary.json`, `chthonos_portal_data.json`)
- `docs/plates/` — All **205** individual 6-panel Forensic Evidence Plates + **5 Theater Master Plates** + **Global Master Showcase Plate**
- `dossiers/` — Six theater-level Markdown forensic reports (`uk_england_dossier.md`, `netherlands_veluwe_dossier.md`, `switzerland_alpine_dossier.md`, `us_3dep_dossier.md`, `mena_arid_dossier.md`, `south_america_dossier.md`)
- `outreach/` — Verified global archaeological researcher & heritage agency directory (`researcher_directory.json`, `RESEARCHER_OUTREACH_PACK.md`) and 6 tailored, ready-to-send outreach letters (`outreach/emails/`)
- `src/core/` — Live open-data connectors (`connectors.py`), LiDAR visualization (`lidar_viz.py`), multi-modal detectors (`detectors.py`), sub-additive Bayesian fusion (`bayesian_fusion.py`), and multi-registry vetting (`registry_vetting.py`)
- `src/validation/` — 70-site blind control catalog (`control_catalog.py`) and frozen-gate Platt calibration runner (`calibration.py`)
- `src/theaters/` — European bare-earth LiDAR sweep (`europe_sweep.py`) and Global US/MENA/Andean sweep (`global_sweep.py`)
- `src/vetting/` — 6-panel Forensic Evidence Plate renderer (`plate_generator.py`) and Red-Team audit/dossier generator (`redteam_audit.py`)
- `tests/test_core.py` — 7/7 live end-to-end integration tests against open geospatial APIs

---

## Reproducibility & Running Locally

```bash
# 1. Verify live open geospatial connectors & physics engine (7/7 tests)
pytest tests/test_core.py -v

# 2. Re-run 70-site frozen-gate blind validation benchmark
python -m src.validation.calibration

# 3. Inspect the interactive portal locally
# Open docs/index.html directly in any browser (embedded data works offline & over GitHub Pages)
```

---

## Responsible Heritage Disclosure & Researcher Collaboration

We warmly invite regional heritage agencies and academic remote-sensing groups—including **Historic England**, **RCE / Utrecht / Leiden / Heritage Quest**, **Swiss Cantonal Archaeology Services**, **University of Alabama OAR / Chaco Research Archive / CAST / SHPOs**, **Oxford EAMENA / APAAME / UWA AAKSA**, and **GeoPACHA / Yamagata Institute of Nasca**—to cross-check these candidates against local archives and conduct non-invasive ground-truthing. Any official heritage authority may request immediate coordinate coarsening or redaction for loot-sensitive sites via GitHub Issues.

*Part of the open-science forensic discovery trilogy by **Michael Sechrest**: [PELAGOS](https://mjsechrest2.github.io/pelagos-shipwreck-forensics/) · [OURANOS](https://mjsechrest2.github.io/ouranos-celestial-forensics/) · [CHTHONOS](https://mjsechrest2.github.io/chthonos-archaeological-forensics/).*
