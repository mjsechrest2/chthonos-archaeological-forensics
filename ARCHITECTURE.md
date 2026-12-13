# CHTHONOS v1.0 — Multi-Modal Archaeological Forensics Architecture

**Project Root:** `C:\Users\gayai\.gemini\antigravity\scratch\chthonos-archaeological-forensics`
**Python Interpreter:** `C:\Users\gayai\.gemini\antigravity\scratch\chthonos-archaeological-forensics\.venv\Scripts\python.exe`
**Author / Investigator:** Michael Sechrest (completing the PELAGOS · OURANOS · CHTHONOS trilogy)

## Strict Scientific Standards (Zero Mock Data / Zero Hallucination)
1. **100% Real Geospatial Measurements**: Every candidate MUST derive from real downloaded bare-earth LiDAR DTM (0.5m–1.0m), Sentinel-2 L2A multispectral, Sentinel-1 RTC SAR, and/or high-resolution optical imagery (0.1m–0.6m) with exact WGS84 `(lat, lon)`, metric dimensions, relief amplitude in cm, and saved raster/imagery evidence.
2. **4 Physically Independent Evidence Families (Sub-Additive Covariance-Discounted Bayesian Log-BF)**:
   - **Family A — Bare-Earth LiDAR Micro-Topography**: SLRM (multi-scale local relief), SVF (Sky-View Factor), Positive/Negative Openness, Kokalj-Somrak VAT, annular/rectilinear/linear geometric template correlation & dipole bank-ditch relief profile.
   - **Family B — Multi-Temporal Multispectral Cropmark / Soilmark Forensics**: Multi-season Sentinel-2 L2A (wet vs dry summer across years) differential $\Delta\text{NDVI}$, $\Delta\text{NDRE}$, MSAVI2, SWIR soilmark persistence $P_{\text{persist}}$.
   - **Family C — C-Band SAR & High-Res Optical Structural Forensics**: Sentinel-1 RTC (VV/VH backscatter & pol-ratio anomaly) + 0.1m–0.6m optical structural segmentation (for arid-zone masonry/kites/wheels/enclosures AND sub-canopy verification).
   - **Family D — Archaeological Landscape Context & Uncharted Novelty Gate**: Multi-registry spatial exclusion (Historic England NHLE, NPS NRHP, Wikidata SPARQL, Pleiades, OSM Overpass) + Mundane-Null Red-Team Competition ($H_{\text{modern}}, H_{\text{agri}}, H_{\text{geology}}, H_{\text{forestry}}, H_{\text{hydrology}}$).
3. **Frozen-Gate Blind Validation**: Lock scoring parameters BEFORE scoring discovery sweeps; test blind on >=25 known subtle ancient structures (Positive Controls) and >=30 modern/natural traps (Negative Controls). Report Recall, Empirical Null Floor (FPR), ROC-AUC, Platt-calibrated probabilities, and Brier Score.
4. **100% Visual Red-Team Falsification**: Generate multi-panel Forensic Evidence Plates (LiDAR VAT + SLRM + SVF + Elevation Cross-Section + Current High-Res Optical Satellite + S2/S1 panel) and **visually inspect every surviving plate** via `read_file`. Ruthlessly kill ANY modern barn, quarry, roundabout, pond, forestry track, center-pivot, modern fence, or already-recorded monument, logging every kill transparently in the Red-Team Audit Log.

## Verified Live Open Endpoints (Tested 2026-12-13)
- **England 1m LiDAR DTM (EA)**: `https://environment.data.gov.uk/image/rest/services/SURVEY/LIDAR_Composite_1m_DTM_2022_Elevation/ImageServer/exportImage` (also WCS: `https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m/wcs`)
- **Historic England NHLE (Official Heritage Registry)**: `https://services-eu1.arcgis.com/ZOdjAz3a08K420qF/arcgis/rest/services/National_Heritage_List_for_England_NHLE_v02_VIEW/FeatureServer/{layer_id}/query` (check layers 0..6, especially Scheduled Monuments!)
- **Netherlands 0.5m LiDAR DTM (PDOK AHN4)**: `https://service.pdok.nl/rws/ahn/wcs/v1_0` (WCS 2.0.1 `GetCoverage`, coverage `dtm_05m`, EPSG:28992)
- **Switzerland 0.5m LiDAR DTM (swisstopo swissALTI3D)**: STAC `https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.swissalti3d/items` (direct 0.5m COG GeoTIFFs, EPSG:2056)
- **Switzerland 0.1m Orthophoto (swisstopo SWISSIMAGE)**: STAC `https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.swissimage-dop10/items`
- **US 1m LiDAR DTM (USGS 3DEP via Planetary Computer STAC)**:
  - Search: `https://planetarycomputer.microsoft.com/api/stac/v1/search` (`collections: ["3dep-lidar-dtm"]`)
  - SAS token: `https://planetarycomputer.microsoft.com/api/sas/v1/token/3dep-lidar-dtm`
- **Global Sentinel-2 L2A (Planetary Computer STAC)**: collection `sentinel-2-l2a` + SAS `https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-2-l2a`
- **Global Sentinel-1 RTC SAR (Planetary Computer STAC)**: collection `sentinel-1-rtc` + SAS `https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-1-rtc`
- **Global 0.3m-0.6m Optical Satellite**: Esri World Imagery XYZ `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}`
- **US National Register of Historic Places (NPS NRHP)**: `https://mapservices.nps.gov/arcgis/rest/services/cultural_resources/nrhp_locations/MapServer`
- **Wikidata SPARQL Geo-Query**: `https://query.wikidata.org/sparql`
- **Pleiades Gazetteer**: `https://pleiades.stoa.org/places/{id}/json`
- **OSM Overpass (Fast Primary Mirror)**: `https://maps.mail.ru/osm/tools/overpass/api/interpreter` (fallback: `https://overpass-api.de/api/interpreter`)

## Shared Candidate Schema (JSON/CSV Contract)
Every detected candidate dict across all theaters MUST contain:
```json
{
  "candidate_id": "CHT-UK-001",
  "theater": "UK_ENGLAND_LIDAR",
  "country": "United Kingdom",
  "region": "Northumberland / Cumbria",
  "lat": 55.012345,
  "lon": -2.345678,
  "morphology": "rectilinear_enclosure | annular_ringwork | barrow_mound | linear_earthwork | arid_stone_enclosure | desert_kite | stepped_platform",
  "diameter_or_length_m": 64.2,
  "width_m": 48.5,
  "relief_amplitude_cm": 42.0,
  "canopy_occluded": true,
  "data_sources": ["EA_1m_DTM", "Sentinel2_L2A", "Esri_0.3m"],
  "scores": {
    "family_a_lidar_bf": 9.4,
    "family_b_cropmark_bf": 2.1,
    "family_c_sar_optical_bf": 1.8,
    "family_d_context_bf": 1.2,
    "raw_log_bf": 14.5,
    "calibrated_log_bf": 12.8,
    "posterior_prob": 0.96,
    "radial_or_ortho_score": 0.84,
    "snr_sigma": 6.2
  },
  "registry_vetting": {
    "nhle_nearest_m": null,
    "nrhp_nearest_m": null,
    "wikidata_nearest_m": 1840.0,
    "osm_historic_nearest_m": 2150.0,
    "osm_modern_kill": false,
    "osm_modern_tags": [],
    "novelty_status": "UNCHARTED_CANDIDATE"
  },
  "redteam_status": "PENDING | IRONCLAD_SURVIVOR | KILLED_MODERN | KILLED_NATURAL | KILLED_KNOWN | PROVISIONAL_HOLD",
  "redteam_reason": "",
  "plate_path": "docs/plates/CHT-UK-001.jpg",
  "tile_npz_path": "data/processed/patches/CHT-UK-001.npz"
}
```

## Directory Ownership (Strict Non-Overlapping Boundaries)
- `core-engine`: `src/core/*`, `tests/test_core.py`
- `validator`: `src/validation/*`, `data/validation/*`
- `eu-lidar-sweeper`: `src/theaters/europe_sweep.py`, `data/processed/europe_*`
- `global-sweeper`: `src/theaters/global_sweep.py`, `data/processed/global_*`
- `redteam-auditor`: `src/vetting/*`, `docs/plates/*`, `dossiers/*`, `data/processed/chthonos_final_*`
- `portal-outreach`: `docs/index.html`, `docs/.nojekyll`, `docs/data/*`, `outreach/*`, `README.md`
