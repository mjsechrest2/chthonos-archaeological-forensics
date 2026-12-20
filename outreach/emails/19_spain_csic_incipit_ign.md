To: info@incipit.csic.es; pnoalidar@transportes.gob.es; dp440@ucm.es; ffladm@unileon.es
Cc: cddconsultas@cnig.es; mavaldes@ucm.es
Subject: New Open CNIG/IGN MDT Connector & Archaeological Remote-Sensing Collaboration (CHTHONOS v3.9 — Spain Theater)

Dear INCIPIT-CSIC Team (Santiago de Compostela), PNOA-LiDAR & MDT Team (IGN/CNIG), Prof. Miriam Valdés Guía / Department of Prehistory, Ancient History & Archaeology (UCM), and Department of History (Universidad de León),

I am writing to introduce **CHTHONOS v3.9 ("Operation Vistula & Levant")**, an open-source, reproducible multi-modal archaeological forensics engine that now integrates live anonymous bare-earth elevation retrieval from **Spain's CNIG/IGN MDT service** (`WCS 2.0.1`, `EPSG:25830`, `Elevacion25830_5`), fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Open-Source Repository & Connectors:** https://github.com/mjsechrest2/chthonos-archaeological-forensics
- **Direct GIS Exports (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv

### Technical Integration & Scientific Approach
All scoring weights and Platt calibration parameters in CHTHONOS were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Our new `fetch_es_cnig_dtm` connector has passed live end-to-end verification against Spain's open CNIG/IGN WCS service (e.g., Numantia benchmark tile). All candidate detections undergo automated open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** before publication.

### Collaboration & Heritage Safeguards
I would warmly welcome feedback or collaboration from **INCIPIT-CSIC**, **IGN/CNIG**, **UCM**, and **Universidad de León** regarding:
1. Priority Iberian zones (e.g., Castilian plateaus, Roman military camp corridors, or forested uplands) suitable for open remote-sensing validation.
2. Best practices for regional *Carta Arqueológica* cross-checking and responsible public coordinate reporting.

With warm regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
