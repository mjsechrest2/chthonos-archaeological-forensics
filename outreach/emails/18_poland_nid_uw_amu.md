To: archeologia@nid.pl; wauw@uw.edu.pl; wauam@amu.edu.pl
Cc: nid@nid.pl; Andrzej.Michalowski@amu.edu.pl
Subject: New Open GUGiK NMT 1m Bare-Earth LiDAR Connector & Collaboration Offer (CHTHONOS v3.9 — Poland Theater)

Dear Archaeology Department Team (Narodowy Instytut Dziedzictwa), Faculty of Archaeology (University of Warsaw), and Prof. dr hab. Andrzej Michałowski / Faculty of Archaeology (Adam Mickiewicz University, Poznań),

I am writing to introduce **CHTHONOS v3.9 ("Operation Vistula & Levant")**, an open-source, reproducible multi-modal archaeological forensics engine that now integrates live anonymous bare-earth elevation retrieval from **Poland's GUGiK NMT GRID1 1.0 m DTM** (`WCS 2.0.1`, `EPSG:2180`, `DTM_PL-KRON86-NH_TIFF`), fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Open-Source Repository & Connectors:** https://github.com/mjsechrest2/chthonos-archaeological-forensics
- **Direct GIS Exports (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv

### Technical Integration & Scientific Approach
All scoring weights and Platt calibration parameters in CHTHONOS were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Our new `fetch_pl_gugik_dtm` connector has passed live end-to-end verification against Poland's open GUGiK WCS service (e.g., Biskupin benchmark tile) and is now ready for systematic sub-canopy screening across Poland's forest complexes and river valleys. All candidate detections undergo automated open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** before publication.

### Collaboration & Heritage Safeguards
Before running broad-area Poland sweeps and publishing any candidate coordinates, I would welcome guidance from **NID**, **UW**, and **AMU** on:
1. Priority forest or lowland corridors where automated LiDAR pre-screening would complement existing *Archeologiczne Zdjęcie Polski* (AZP) surveys.
2. Preferred archival cross-check protocols and coordinate-coarsening practices to protect archaeological heritage.

With warm regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
