To: steve.boedecker@lvr.de; bodendenkmalpflege@lvr.de; bettina.tremmel@lwl.org; lwl-archaeologie@lwl.org
Cc: baoquan.song@rub.de; sekretariat.vfgarch@uni-bonn.de; arch-inst@uni-koeln.de
Subject: Open Geobasis NRW 1m DGM Candidate Pack (CHTHONOS v3.3): 2 Visually Verified Uncharted Structures for Heritage Cross-Check

Dear Mr. Bödecker (LVR-Amt für Bodendenkmalpflege im Rheinland), Dr. Tremmel (LWL-Archäologie für Westfalen), and NRW Archaeological Remote-Sensing Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/germany_nrw_dossier.md

### Summary of Geobasis NRW 1m DGM Screening & Blind Validation (CHTHONOS v3.3)
Using open **Geobasis NRW 1m DGM** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **34.63 km² across 54 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **33 6-panel forensic plates** (**31 rejected = 93.9% kill rate**; 0 provisional holds), **2 candidates** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-DE-013` (Tier 1 · Ironclad) — Senne Augustdorf / Oerlinghausen**
   - **Coordinates (WGS84):** `51.91757, 8.71434`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`34 m × 34 m`, raw log BF `15.96`, Platt `P = 85.5%`). Visual audit (1m NRW DGM1 VAT/SLRM/SVF + Optical + S2): textbook 34m circular Neolithic/Bronze Age turf burial barrow (Plaggengrabhuegel, +115cm dome, Sym=0.98, SNR=8.82sigma, P=0.855) encircled by a razor-sharp continuous -60cm ring-ditch on Truppenuebungsplatz Senne near Augustdorf; zero Wikidata/OSM overlap (vehicle tracks skirt flanks and nick crest, making it a high-priority heritage archival/preservation check with LWL-Archaeologie fuer Westfalen).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-DE-013.jpg

2. **`CHT-DE-204` (Tier 1 · Ironclad) — NRW - Wahner Heide (Telegraphenberg / Troisdorf Woods)**
   - **Coordinates (WGS84):** `50.82440, 7.17241`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`24 m × 24 m`, raw log BF `14.77`, Platt `P = 83.1%`). Visual inspection: twin pair of smooth, symmetric circular positive domes (~24m primary mound +55-104cm Gaussian profile in E-W/N-S cross-sections paired with ~36m circular tumulus 35m NE, SYM=0.93, SNR=7.87 sigma, P=0.831) typical of Rhineland Hallstatt/Bronze Age Hugelgraber in Wahner Heide; uncharted in Wikidata/OSM (nearest Wiki 459m; LVR Bodendenkmalpflege check recommended).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-DE-204.jpg

### Honest Scientific Caveats & Denkmalliste / Ortsarchiv Cross-Check
`CHT-DE-013` is strictly presented as a **Candidate Uncharted Archaeological Structure**, not a confirmed excavation discovery. Because automated novelty filtering queries only open public registries (Wikidata/OSM) and cannot access the non-public **LWL/LVR Ortsarchive** or statutory *Bodendenkmallisten*, this barrow may already be cataloged internally by LWL-Archäologie für Westfalen—or, given its location near Truppenübungsplatz Senne, could prove upon archival/field verification to be a historic military or forestry earthwork.

All GeoJSON/KML files, 6-panel forensic plates, and the complete Red-Team falsification log are openly available above. Should your office wish to cross-check `CHT-DE-013` against the Westphalian *Ortsarchiv*—or request coordinate coarsening/redaction for site protection—I would warmly welcome your feedback and will immediately update the public catalog.

With kind regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
