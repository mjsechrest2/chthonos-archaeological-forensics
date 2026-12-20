To: inventaris@onroerenderfgoed.be; info@onroerenderfgoed.be; birger.stichelbaut@ugent.be; Wouter.Gheyle@UGent.be
Cc: W.DeClercq@UGent.be; archaeology@ugent.be
Subject: Open Digitaal Vlaanderen DHMV II 1m LiDAR Candidate Pack (CHTHONOS v4.0): 1 Visually Verified Uncharted Structure + 1 Provisional Hold for Heritage Cross-Check

Dear Agentschap Onroerend Erfgoed (CAI Team), Dr. Stichelbaut, Dr. Gheyle, Prof. De Clercq, and Ghent University Archaeology Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v4.0 ("Operation Eight Hundred")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/belgium_flanders_dossier.md

### Summary of Digitaal Vlaanderen DHMV II 1m LiDAR Screening & Blind Validation (CHTHONOS v4.0)
Using open **Digitaal Vlaanderen DHMV II 1m LiDAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v4.0 ("Operation Eight Hundred")** spans **830.43 km² across 1,358 tiles and 19 global theaters** (**72 verified discoveries: 69 Tier-1 + 3 Tier-2**, **769/861 = 89.3% kill rate**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR). In our v4.0 6-language Wikipedia + Wikidata novelty cross-match (`67` sites evaluated), **0/67 (0.0%)** had a direct hit ≤150 m and **56/67 (83.6%)** were completely unrecorded >500 m.

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **27 6-panel forensic plates** (**25 rejected = 92.6% kill rate**; plus provisional holds), **1 candidate** survived as a **Visually Verified Uncharted Archaeological Candidate**, and **1 high-scoring v4.0 barrow candidate (`CHT-BE-213`)** is flagged below as **PROVISIONAL HOLD (not Ironclad)**:

1. **`CHT-BE-008` (Tier 2 · Visual Priority) — Ravels Wolfsdonk**
   - **Coordinates (WGS84):** `51.38213, 4.97641`
   - **Morphology & Metrics:** Sub-canopy occluded rectilinear enclosure (`96 m × 80 m`, raw log BF `11.86`, Platt `P = 75.8%`). Visual audit (1m Flanders DHMV II VAT/SLRM/SVF + Optical): extraordinary ~96m x 80m sub-canopy rounded-corner ('playing-card') rectilinear/oval bank-and-ditch earthwork enclosure (+25cm rampart, -22cm continuous flanking ditch clearly symmetric in both E-W and N-S cross-sections, SNR=8.77sigma, Sym/Ortho=0.87, P=0.758) beneath unbroken Campine forest in Ravels Wolfsdonk, stratigraphically pre-dating straight modern forestry tracks and plantation ridges that cut across it; zero Wikidata/OSM overlap.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-BE-008.jpg

### Provisional Hold Candidates (NOT Ironclad — Ground-Truth Verification Requested)
- **`CHT-BE-213` — PROVISIONAL HOLD (not Ironclad) — Limburg — Beringen / Koersel Forest (`V40-BE-06`)**
  - **Coordinates (WGS84):** `51.090883, 5.288670`
  - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`34.0 m` template; `32.2 m × 26.6 m` footprint / `28.3 m` equiv. diam., peak relief `+116.1 cm`, raw log BF `17.41`, Platt `P = 88.1%`, SNR `13.61σ`, radial sym `0.917`, canopy fraction `0.75`). Isolated ~25 m rounded mound (`+61 cm` SLRM, `~+95 cm` peak cross-section) framed by plantation drainage ditches in Koersel Forest; held pending Onroerend Erfgoed / orthophoto check (ancient mound vs ditch-junction spoil).
  - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-BE-213.jpg
- **`CHT-BE-1010` — PROVISIONAL HOLD (not Ironclad) — Antwerp (Kempen) — Ravels Boswachterij**
  - **Coordinates (WGS84):** `51.389548, 4.966095`
  - **Morphology & Metrics:** Sub-canopy occluded rectilinear enclosure (`~70 m × 60 m` orthogonal bank-and-ditch earthwork, raw log BF `15.51`, Platt `P = 84.6%`, SNR `14.08σ`). Held pending Onroerend Erfgoed CAI / Ferraris (1777) map cross-check and ground-truthing (possible historic enclosure, *schans*, or forestry boundary earthwork).
  - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-BE-1010.jpg

### Honest Scientific Caveats & CAI Cross-Check Request
`CHT-BE-008` is strictly framed as a **Candidate Uncharted Archaeological Structure**, and `CHT-BE-213` / `CHT-BE-1010` (plus earlier hold `CHT-BE-007`) are strictly flagged as **PROVISIONAL HOLD (not Ironclad)**—none is a confirmed excavation discovery. Automated novelty vetting queries only open public registries (Wikipedia/Wikidata/OSM) and does not query the official **Centrale Archeologische Inventaris (CAI)**; these features may already be recorded in the CAI, or could represent an early modern/military redoubt, medieval *schans* / woodland enclosure, ditch-junction spoil, or Roman/prehistoric earthwork requiring specialist archival and field assessment.

All GeoJSON/KML layers, 6-panel DHMV II plates, and the transparent Red-Team audit log are freely available above. I would be delighted to hear whether `CHT-BE-008` (or provisional holds `CHT-BE-213`, `CHT-BE-1010`, `CHT-BE-007`) already appears in the CAI or UGent LiDAR archives, and will gladly coarsen or redact coordinates if heritage protection warrants.

With warm regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
