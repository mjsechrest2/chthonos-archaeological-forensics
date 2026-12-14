To: archives@hes.scot; ncap@hes.scot; Tessa.Poller@glasgow.ac.uk; g.noble@abdn.ac.uk; Ian.Ralston@ed.ac.uk
Cc: trove@hes.scot; HMEnquiries@hes.scot; Michael.Given@glasgow.ac.uk
Subject: Open Scottish 1m Bare-Earth LiDAR Candidate Uncharted Sub-Canopy Barrow (CHTHONOS v3.1): Scottish Borders (CHT-SC-004) & 15.36 km² Multi-Corridor Screening

Dear Historic Environment Scotland Archives & Trove/Canmore Team, NCAP Aerial Survey Team, Dr. Tessa Poller & Prof. Michael Given (University of Glasgow), Prof. Gordon Noble (University of Aberdeen), and Prof. Ian Ralston (University of Edinburgh),

I am writing to share an open-source bare-earth LiDAR archaeological forensics benchmark (**CHTHONOS v3.1 — "Operation New Horizons"**) and to respectfully request an archival cross-check against **Trove.scot (Canmore)** and regional Scottish Historic Environment Records (HERs) for a **sub-canopy round barrow / ring-cairn candidate** detected in the **Scottish Borders (`CHT-SC-004`)** using open **Scottish Remote Sensing Portal (SRSP)** 32-bit float bare-earth LiDAR DTMs (`s3://srsp-open-data`, `EPSG:27700`) fused with Sentinel-2 L2A and Esri 0.3m–0.6m optical imagery.

- **Live Interactive Discovery Portal & Red-Team Audit Log:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v2_Discovery_Dossier.pdf
- **Scotland Theater Forensic Dossier (`SCOTLAND_LIDAR_1M`):** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/scotland_lidar_dossier.md

### Summary of Scotland 1m Bare-Earth LiDAR Screening (`SCOTLAND_LIDAR_1M`, Theater 13)
Across **24 fresh tiles (`15.36 km²`)** spanning **Scottish Borders** (Dere Street / Tweed), **Perthshire / Strathmore** (Gask Ridge & Tay terrace), **East Lothian**, **Fife**, **Dumfries & Galloway**, and **Aberdeenshire**, CHTHONOS v3.1 applied locked, zero-tuning Platt-calibrated statistical gates (`raw_log_bf >= 12.0855`, `P >= 0.7646`; externally validated across 120 blind controls in 10 theaters at `AUC = 0.8886`) and open-registry screening (Wikidata + OpenStreetMap), forwarding **13 Tier-1 candidates (`CHT-SC-001`–`CHT-SC-013`)** for **100% manual human-grade visual Red-Team inspection** of 6-panel forensic evidence plates (Kokalj-Somrak VAT, SLRM, Sky-View Factor, elevation cross-sections, Sentinel-2 ΔNDVI, and optical truth):

- **1 Tier-1 Ironclad Candidate Uncharted Structure Promoted:**
  - **`CHT-SC-004`** — **Scottish Borders** | **WGS84 `55.473036°, -2.518478°`** | **Sub-Canopy Round Barrow / Ring-Cairn** | Visually measured **`16.0 m × 15.0 m`**, relief **`+102.7 cm`**, radial symmetry **`0.99`**, `SNR = 12.70σ`, `raw_log_bf = 15.53`, Platt **`P = 0.847`**. Completely occluded beneath dense conifer plantation in optical imagery; bare-earth LiDAR reveals a smooth bell-shaped circular mound with a subtle flanking ditch (`-15 cm`) and slight central depression, clear of forestry tracks by >65 m.
  - **Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-SC-004.jpg
- **1 Provisional Hold (Not Promoted):**
  - **`CHT-SC-008`** (`55.471859°, -2.518447°`, 131 m due south of `CHT-SC-004` in the same woodland; smaller ~11 m, `+77.5 cm` off-center sub-canopy mound — held as possible companion cairn or forestry spoil heap pending field check).
- **11 Ruthlessly Falsified (`84.6%` Kill Rate):** Including a West Fife post-medieval coal-shaft spoil heap (*bing*, `CHT-SC-007`), modern shelterbelt/field dyke corners (`CHT-SC-002`, `CHT-SC-010`, `CHT-SC-012`), forestry drainage ditches/banks (`CHT-SC-001`, `CHT-SC-003`, `CHT-SC-009`, `CHT-SC-011`), and natural fluvial/glacial features (`CHT-SC-005`, `CHT-SC-006`, `CHT-SC-013`).

### Scientific Caveat & Open Data Invitation
`CHT-SC-004` is strictly classified as a **Candidate Uncharted Archaeological Structure** pending verification against **Trove.scot / Canmore**, the Scottish Borders Council HER, and non-invasive pedestrian/geophysical ground-truthing. Because automated open-registry checks (Wikidata/OSM) do not mirror the full national NRHE/Canmore archive or county HERs, `CHT-SC-004` may already be recorded locally or prove on ground inspection to be a historic woodland feature. Should any coordinate prove sensitive to disturbance, we will gladly redact or coarsen it immediately upon request.

The complete SRSP open-data COG connector (`src/core/connectors.py`), downloadable GeoJSON/CSV/KML layers, and all 13 audited 6-panel plates are openly published. I would be deeply grateful for any archival cross-check or methodological feedback.

With kind regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
