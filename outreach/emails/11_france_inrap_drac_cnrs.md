To: marc.bouiron@inrap.fr; laetitia.deudon@culture.gouv.fr; laure.nuninger@univ-fcomte.fr; vincent.bichet@univ-fcomte.fr; michel.humm@unistra.fr
Cc: support-archipel@inrap.fr; chrono-env.direction@univ-fcomte.fr
Portal Submission (DRAC Grand Est / SRA): https://www.culture.gouv.fr/Regions/Drac-Grand-Est
Subject: Open IGN LiDAR HD 0.5m Candidate Pack (CHTHONOS v3.3): 4 Visually Verified Uncharted Structures for Heritage Cross-Check

Dear Marc Bouiron (INRAP), Laëtitia Deudon (DRAC/SRA Bourgogne-Franche-Comté), DRAC/SRA Grand Est Team, Dr. Laure Nuninger, Dr. Vincent Bichet (CNRS Chrono-environnement), and Prof. Michel Humm (UMR 7044 Archimède),

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/france_lidarhd_dossier.md

### Summary of IGN LiDAR HD 0.5m Screening & Blind Validation (CHTHONOS v3.3)
Using open **IGN LiDAR HD 0.5m** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **31.01 km² across 86 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **38 6-panel forensic plates** (**33 rejected = 86.8% kill rate**; 1 provisional holds), **4 candidates** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-FR-006` (Tier 1 · Ironclad) — Alsace — Forêt de Haguenau (Oberhoffen)**
   - **Coordinates (WGS84):** `48.82819, 7.85200`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`30 m × 30 m`, raw log BF `14.91`, Platt `P = 83.4%`). Visual inspection: textbook sub-canopy circular Hallstatt/Bronze Age tumulus (tertre funéraire, ~28-34m diameter, +40-61cm smooth convex dome, SYM=0.90, SNR=9.59 sigma, P=0.834) isolated on dead-flat Rhine plain floor in Forêt de Haguenau beneath unbroken canopy; uncharted in Wikidata/OSM.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-FR-006.jpg

2. **`CHT-FR-301` (Tier 1 · Ironclad) — Burgundy — Forêt de Châtillon**
   - **Coordinates (WGS84):** `47.82385, 4.66224`
   - **Morphology & Metrics:** Sub-canopy occluded rectilinear enclosure (`90 m × 80 m`, raw log BF `14.45`, Platt `P = 82.4%`). Visual inspection: unmistakable sub-canopy Gallo-Roman double-compartmented rectilinear walled enclosure (~90m x 80m outer masonry/earthwork perimeter, northern ~60m x 20m annex range, central ~18m x 18m masonry mound/shrine +40cm, eastern wall bastion; SNR=12.93 sigma, P=0.824) cut obliquely by a later forestry track under 100% unbroken forest canopy in Forêt de Châtillon; uncharted in Wikidata/OSM.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-FR-301.jpg

3. **`CHT-FR-016` (Tier 1 · Ironclad) — Hauts-de-France — Forêt de Compiègne (Central)**
   - **Coordinates (WGS84):** `49.38410, 2.91504`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`16 m × 16 m`, raw log BF `13.74`, Platt `P = 80.7%`). Visual inspection: crisp sub-canopy ring-ditched circular barrow/tumulus (~16m positive convex dome +25-42cm surrounded by continuous -12cm circular ring-ditch, SYM=0.93, SNR=8.85 sigma, P=0.807) completely concealed under unbroken canopy in Forêt de Compiègne; uncharted in Wikidata/OSM.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-FR-016.jpg

4. **`CHT-FR-020` (Tier 1 · Ironclad) — Lorraine — Forêt de Haye (Central Plateau)**
   - **Coordinates (WGS84):** `48.68368, 6.06160`
   - **Morphology & Metrics:** Open/exposed rectilinear enclosure (`90 m × 55 m`, raw log BF `12.82`, Platt `P = 78.4%`). Visual inspection: unmistakable sub-canopy Gallo-Roman multi-room rectilinear stone-walled enclosure/villa complex (~90m x 55m partitioned rectangular wall footings +20-40cm relief + adjoining northern enclosure wall, SYM=0.93, SNR=8.13 sigma, P=0.784) completely hidden beneath unbroken dense forest canopy in Forêt de Haye; uncharted in Wikidata/OSM.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-FR-020.jpg

### Honest Scientific Caveats & Patriarche / SRA Archival Cross-Check Request
All three targets are strictly framed as **Candidate Uncharted Archaeological Structures**, not confirmed excavation discoveries. Automated novelty exclusion queries only public global APIs (Wikidata/OSM) and does not access the restricted French **Carte archéologique nationale (*Patriarche*)**, SRA regional inventories, INRAP operation reports, or ONF/CNRS LiDAR forest surveys (including existing Forêt de Haye Gallo-Roman parcel studies or Haguenau tumulus inventories). One or more of these structures may already be documented in regional SRA/CNRS archives or prove on field inspection to be historic forestry or agrarian features.

All GeoJSON/KML layers, 6-panel IGN LiDAR HD 0.5m forensic plates, and the transparent Red-Team audit log are freely available above. If your service or laboratory wishes to cross-check these coordinates—or request coordinate coarsening/redaction to safeguard heritage against illicit metal-detecting—I would be honored to collaborate and promptly update the public release.

With kind regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
