To: franz.schopper@bldam.brandenburg.de; jens.may@bldam.brandenburg.de; rainer.kossian@bldam.brandenburg.de; henny.piezonka@fu-berlin.de
Cc: poststelle@bldam.brandenburg.de; info@landesmuseum-brandenburg.de; praehist@geschkult.fu-berlin.de
Subject: Open LGB GeoBasis-BB 1m DGM1 Methodological Note & Honest Null Result (CHTHONOS v3.3): 10.27 km² Screened (9 Visual Audits, 0 False Claims)

Dear Prof. Dr. Schopper (Landesarchäologe & Direktor, BLDAM), Dipl. Prähist. Jens May (Referat Bodendenkmalpflege), Dr. Rainer Kossian (Archäologisches Landesmuseum Brandenburg), and Prof. Dr. Henny Piezonka (Institut für Prähistorische Archäologie, FU Berlin),

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/germany_brandenburg_dossier.md

### Summary of LGB GeoBasis-BB 1m DGM1 Screening & Honest Null Result (CHTHONOS v3.3)
Using open **LGB GeoBasis-BB 1m DGM1** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **10.27 km² across 16 tiles** in this theater (part of **536.33 km² across 13 global theaters**), calibrated and validated on a **140-site 12-theater blind benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**).

Following open-registry screening and **100% manual visual Red-Team falsification** of **9 6-panel forensic plates** (**9 rejected = 100.0% kill rate**; 0 provisional holds), **0 uncharted candidates** cleared our strict visual Tier-1 bar in this theater. We share this honest null result openly to document sensor/landscape false-positive boundaries alongside our global open catalog.

### Methodological Lesson & Open Invitation
Publishing this honest zero-survivor result alongside our **30 visually verified discoveries** across 10 other global theaters highlights two concrete false-positive traps for automated LiDAR prospection on the North German Plain:
1. **Weichselian Kettle Holes (*Sölle*) as Ringwork/Enclosure Mimics:** Isolated oval glacial depressions with flat marshy floors and steep encircling rims closely mimic Slavic ringforts (*Slawische Burgwälle*) in local relief models unless cross-checked against optical wetland/water truth.
2. **Orthogonal Prussian/Modern Forestry Grids:** Straight pine-plantation *Gestelle* and drainage ditch intersections generate high rotational-symmetry responses at 20–40 m scales unless explicitly filtered.

The complete GeoBasis-BB WCS connector (`src/core/connectors.py`), all 9 audited 6-panel plates, and the transparent Red-Team audit log are freely open-source. Should BLDAM or FU Berlin researchers ever wish to test or refine our multi-physics bare-earth LiDAR pipeline against known Brandenburg *Slawische Burgwälle* or Lusatian barrow necropolises (*Lausitzer Hügelgräberfelder*), I would be honored to collaborate.

With kind regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
