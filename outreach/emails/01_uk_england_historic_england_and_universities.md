To: RemoteSensing@HistoricEngland.org.uk; heritagelistenquiries@historicengland.org.uk
Cc: v.l.gaffney@bradford.ac.uk; c.g.gaffney@bradford.ac.uk; james.taylor@york.ac.uk; m.robinson3@exeter.ac.uk
Subject: Open EA 1m Bare-Earth LiDAR Candidate Pack (CHTHONOS v3.3): 3 Visually Verified Uncharted Structures for Heritage Cross-Check

Dear Aerial Investigation & Mapping Team, Heritage List Enquiries, and UK Landscape Archaeology Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/uk_england_dossier.md

### Summary of EA 1m Bare-Earth LiDAR Screening & Blind Validation (CHTHONOS v3.3)
Using open **EA 1m Bare-Earth LiDAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **64.16 km² across 100 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **63 6-panel forensic plates** (**58 rejected = 92.1% kill rate**; 2 provisional holds), **3 candidates** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-UK-034` (Tier 1 · Ironclad) — Hampshire - New Forest (Hatchet Moor / Beaulieu Heath)**
   - **Coordinates (WGS84):** `50.81071, -1.49735`
   - **Morphology & Metrics:** Open/exposed barrow mound (`34 m × 34 m`, raw log BF `15.47`, Platt `P = 84.5%`). Visual audit (EA 1m VAT/SLRM/SVF/Optical): museum-textbook 34m Bronze Age bell/bowl barrow mound (+90cm smooth circular dome, Sym=0.96, SNR=12.8σ, P=0.845) surrounded by a razor-sharp continuous circular ring-ditch (-18cm) and subtle outer berm on New Forest Hatchet Moor, 378m from nearest NHLE Scheduled Monument with zero modern infrastructure or Wikidata/OSM heritage record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-UK-034.jpg

2. **`CHT-UK-036` (Tier 1 · Ironclad) — Dorset - Hartland / Stoborough Heath**
   - **Coordinates (WGS84):** `50.66994, -2.07984`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`22 m × 22 m`, raw log BF `14.13`, Platt `P = 81.7%`). Visual audit (EA 1m VAT/SLRM/SVF/Optical): crisp 22m circular positive barrow mound (+60cm dome, Sym=0.93, P=0.817) on Hartland/Stoborough Heath paired with a prominent 42m circular ring-barrow (+130cm rampart with central saucer) 60m due North, zero NHLE/Wikidata/OSM heritage record and zero modern buildings.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-UK-036.jpg

3. **`CHT-UK-029` (Tier 1 · Ironclad) — Norfolk - Thetford Forest (Santon / Grimes Graves Fringe)**
   - **Coordinates (WGS84):** `52.45365, 0.67606`
   - **Morphology & Metrics:** Sub-canopy occluded rectilinear enclosure (`60 m × 45 m`, raw log BF `13.23`, Platt `P = 79.5%`). Visual audit (EA 1m VAT/SLRM/SVF/Optical): crisp sub-canopy rectilinear double bank-and-ditch earthwork enclosure corner (+35..+55cm straight banks flanked by -35cm ditches, Sym=0.74, SNR=11.0σ) completely concealed beneath unbroken Thetford Forest canopy (zero tracks/roads in optical Panel 4, 416m from nearest NHLE monument — candidate ancient/medieval Breckland rectilinear enclosure or warren bank).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-UK-029.jpg

### Honest Scientific Caveats & Collaboration Offer
All three features are strictly **Candidate Uncharted Archaeological Structures**, not confirmed discoveries. Because automated vetting only queries open national APIs (NHLE/Wikidata/OSM), any of these earthworks may already be logged in non-public **County Historic Environment Records (HERs)** (Hampshire, Dorset, or Norfolk) or prove upon inspection to be unrecorded post-medieval/forestry earthworks.

All coordinates, GeoJSON/KML layers, raw 6-panel forensic plates, and the complete Red-Team falsification log are freely available without restriction. If your team has a moment to cross-check these three coordinates against local HERs or the Aerial Archaeology Mapping Explorer—or if any coordinate proves heritage-sensitive and should be coarsened or redacted—I would be delighted to collaborate and update the public audit log accordingly.

With kind regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
