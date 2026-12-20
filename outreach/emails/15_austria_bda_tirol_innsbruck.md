To: tirol@bda.gv.at; johannes.poell@bda.gv.at; Archaeologien@uibk.ac.at
Subject: Open 0.5m Bare-Earth LiDAR Benchmark & Zero-FP Null Report — Tirol, Austria (CHTHONOS v3.5)

Dear Landeskonservatorat für Tirol (Bundesdenkmalamt), Mag. Johannes Pöll (Archäologie Tirol), and Institut für Archäologien (Universität Innsbruck),

I am writing to share an openly reproducible remote-sensing screening report from **CHTHONOS v3.5**, an open-source multi-modal archaeological forensics engine combining national bare-earth LiDAR DTMs with optical and SAR imagery. In our latest expansion wave, we integrated **Land Tirol 0.5m bare-earth LiDAR (`AUSTRIA_TIROL_DGM_0.5M`)** across 14 pilot valley and forest terrace tiles in the Inn Valley, Mieming Sun Terrace, and Seefeld Plateau. We are reporting our transparent **zero-false-positive (0-FP) scientific null** openly to the Tyrolean heritage and research community.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.5):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_5_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **Open Red-Team Falsification Audit (JSON):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_redteam_audit.json

### Summary of Land Tirol 0.5m Screening (`AUSTRIA_TIROL_DGM_0.5M`)
- **Coverage:** **14 / 14 tiles valid** (**2.835 km²** screened at 0.5 m GSD) across the Upper Inn Terrace (Imst/Tarrenz, Oberhofen/Flaurling, Inzing/Hatting, Polling/Pettnau), Lower Inn Terrace (Schwaz/Terfens, Stans/Jenbach, Vomp), Mieming Sun Terrace (Barwies/Wildermieming, Untermieming), and Seefeld Glacial Plateau.
- **Automated Detections:** 457 raw local-relief anomalies; 112 rectilinear v2 detections; 6 auto-killed as modern infrastructure; 1 uncharted anomaly prior to the frozen Stage-3 Bayesian/Platt scoring gate.
- **Stage-3 Survivors:** **0 candidates passed Stage-3 (0 Ironclad survivors)**.

### Honest Null Discipline & Invitation for Collaboration
Alpine fluvial benches and terraced valleys pose a demanding false-positive environment (forestry tracks, glacial/fluvial scarps, and modern retaining embankments). Because all scoring thresholds and Platt calibration parameters were frozen prior to screening, **0 candidates** cleared the high-confidence archaeological bar—which we record transparently as an honest scientific null rather than lowering thresholds.

We would deeply value any guidance from BDA Tirol or Universität Innsbruck on:
1. Gentle forested terrace zones or upland benches in Tyrol where sub-canopy archaeological earthworks might be underrepresented in existing surveys.
2. Publicly shareable known-site reference coordinates (e.g., Alpine barrows, terrace settlements, or Roman road/camp features) to refine slope-aware calibration for 0.5 m Alpine DTMs.

All data pipelines, thresholds, and audit records are openly published. Thank you for your work preserving Tyrol's archaeological landscape.

Best regards,  
Michael Sechrest  
Investigator, CHTHONOS Archaeological Forensics  
https://mjsechrest2.github.io/chthonos-archaeological-forensics/
