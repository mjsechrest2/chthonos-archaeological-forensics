To: archives@hes.scot; ncap@hes.scot; Tessa.Poller@glasgow.ac.uk; g.noble@abdn.ac.uk; Ian.Ralston@ed.ac.uk
Cc: trove@hes.scot; HMEnquiries@hes.scot; Michael.Given@glasgow.ac.uk
Subject: Open SRSP 1m Bare-Earth LiDAR Candidate Pack (CHTHONOS v3.3): 1 Visually Verified Uncharted Structure for Heritage Cross-Check

Dear Historic Environment Scotland Archives & Trove/Canmore Team, NCAP Aerial Survey Team, Dr. Tessa Poller & Prof. Michael Given (University of Glasgow), Prof. Gordon Noble (University of Aberdeen), and Prof. Ian Ralston (University of Edinburgh),

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/scotland_lidar_dossier.md

### Summary of SRSP 1m Bare-Earth LiDAR Screening & Blind Validation (CHTHONOS v3.3)
Using open **SRSP 1m Bare-Earth LiDAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **29.41 km² across 46 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **25 6-panel forensic plates** (**23 rejected = 92.0% kill rate**; 1 provisional holds), **1 candidate** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-SC-004` (Tier 1 · Ironclad) — Scottish Borders**
   - **Coordinates (WGS84):** `55.47304, -2.51848`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`16 m × 15 m`, raw log BF `15.53`, Platt `P = 84.7%`). Isolated, razor-sharp sub-canopy round barrow/ring-cairn (16m x 15m, +102.7cm relief, sym=0.99, SNR=12.70 sigma) with smooth bell-shaped E-W/N-S cross-sections, faint flanking ditch (-15cm), and slight central depression preserved beneath dense Scottish Borders conifer plantation; forestry tracks clear by >65m.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-SC-004.jpg
