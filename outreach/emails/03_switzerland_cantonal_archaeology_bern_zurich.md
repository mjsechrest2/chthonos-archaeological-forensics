To: adb.sab@be.ch; are.archaeologie@bd.zh.ch; info@archaeologie-schweiz.ch
Cc: archaeologie@ag.ch; archaeologie@tg.ch; archeologie@vd.ch; peter-andrew.schwarz@unibas.ch; albert.hafner@unibe.ch
Subject: Open swisstopo swissALTI3D 0.5m LiDAR Candidate Pack (CHTHONOS v3.3): 3 Visually Verified Uncharted Structures for Heritage Cross-Check

Dear Archäologischer Dienst des Kantons Bern, Kantonsarchäologie Zürich, Archäologie Schweiz, and Swiss Archaeological Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/switzerland_alpine_dossier.md

### Summary of swisstopo swissALTI3D 0.5m LiDAR Screening & Blind Validation (CHTHONOS v3.3)
Using open **swisstopo swissALTI3D 0.5m LiDAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **18.03 km² across 50 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **36 6-panel forensic plates** (**32 rejected = 88.9% kill rate**; 1 provisional holds), **3 candidates** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-CH-025` (Tier 1 · Ironclad) — Bern - Forst Central-North Flat Plateau**
   - **Coordinates (WGS84):** `46.92445, 7.30860`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`16 m × 16 m`, raw log BF `14.09`, Platt `P = 81.6%`). Visual audit (0.5m swissALTI3D VAT/SLRM/SVF + 0.1m SWISSIMAGE): razor-sharp 16m sub-canopy circular burial barrow (Grabhügel, +45cm smooth symmetrical dome with faint -15cm ring-ditch, Sym=0.93, SNR=9.1σ, P=0.816) on dead-flat Bern Forst moraine plateau, completely invisible beneath dense canopy in 0.1m SWISSIMAGE with zero Wikidata/OSM heritage record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-CH-025.jpg

2. **`CHT-CH-019` (Tier 1 · Ironclad) — Bern - Forst / Neuenegg West Flat Plateau**
   - **Coordinates (WGS84):** `46.91235, 7.30681`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`20 m × 20 m`, raw log BF `13.60`, Platt `P = 80.4%`). Visual audit (0.5m swissALTI3D VAT/SLRM/SVF + 0.1m SWISSIMAGE): stunning pair of twin sub-canopy circular burial barrows (Grabhügel) on dead-flat Bern Forst moraine plateau (4.8° slope): dead-center 15m smooth circular dome (+55cm, Sym=0.96, P=0.804) paired with twin +75cm circular barrow 20m directly South, 100% concealed beneath unbroken dense forest canopy in 0.1m SWISSIMAGE with zero Wikidata/OSM record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-CH-019.jpg

3. **`CHT-CH-028` (Tier 1 · Ironclad) — Zurich - Hardwald Kloten-Dietlikon Interior**
   - **Coordinates (WGS84):** `47.43614, 8.60278`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`24 m × 24 m`, raw log BF `12.34`, Platt `P = 77.2%`). Visual audit (0.5m swissALTI3D VAT/SLRM/SVF + 0.1m SWISSIMAGE): crisp ~24m sub-canopy circular burial barrow (Grabhügel, +32cm smooth symmetrical dome on dead-flat 3.5° Hardwald glacial terrace, Sym=0.89, P=0.772), 345m from nearest Wikidata monument, completely invisible beneath unbroken canopy in 0.1m SWISSIMAGE.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-CH-028.jpg

### Honest Scientific Caveats & Cantonal Inventory Cross-Check
These targets are strictly **Candidate Uncharted Archaeological Structures** pending cantonal archival verification and field inspection. Automated filtering only checks public Wikidata and OpenStreetMap layers and cannot query non-public **Cantonal Archaeological Inventories** (Fundstelleninventare of Bern or Zürich); these mounds may already be cataloged internally or represent historic forestry/charcoal/WWII earthworks.

All GIS packages and 6-panel swissALTI3D plates are freely available above. If your cantonal service wishes to cross-check these coordinates or request coordinate coarsening/redaction for site protection, please let me know and I will update the portal immediately.

With best regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
