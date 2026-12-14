To: franz.schopper@bldam.brandenburg.de; jens.may@bldam.brandenburg.de; rainer.kossian@bldam.brandenburg.de; henny.piezonka@fu-berlin.de
Cc: poststelle@bldam.brandenburg.de; info@landesmuseum-brandenburg.de; praehist@geschkult.fu-berlin.de
Subject: Open LGB Brandenburg 1m DGM1 Methodological Note & Honest Null Result (CHTHONOS v3.0): 10.27 km² Sub-Canopy LiDAR Screening Across Uckermark, Barnim & Havelland

Dear Prof. Dr. Schopper (Landesarchäologe & Direktor, BLDAM), Dipl. Prähist. Jens May (Referat Bodendenkmalpflege), Dr. Rainer Kossian (Archäologisches Landesmuseum Brandenburg), and Prof. Dr. Henny Piezonka (Institut für Prähistorische Archäologie, FU Berlin),

I am writing to share an open-source bare-earth LiDAR archaeological forensics benchmark (**CHTHONOS v3.0 — "Operation Full-Spectrum"**) and—in the spirit of transparent negative-result reporting—to document our first automated screening pass across **Brandenburg (`GERMANY_BRANDENBURG_DGM`, Theater 12)** utilizing **LGB GeoBasis-BB's open 1m DGM1 bare-earth LiDAR WCS** (`https://isk.geobasis-bb.de/ows/dgm_wcs`, CoverageId `bb_dgm`, `EPSG:25833`) fused with Sentinel-2 L2A and Esri 0.3m optical imagery.

- **Live Interactive Discovery Portal & Red-Team Audit Log:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v2_Discovery_Dossier.pdf
- **Brandenburg Theater Dossier (Honest Null Report):** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/germany_brandenburg_dossier.md

### Summary of Brandenburg 1m DGM1 Screening & Visual Red-Team Falsification (Honest Null)
Across **16 fresh woodland tiles (`10.27 km²`)** spanning pine and mixed forests in **Uckermark** (Lychen / Templin), **Barnim** (Schorfheide / Chorin), **Havelland**, and **Fläming / Spreewald-fringe**, CHTHONOS v3.0 generated **604 raw detections** under locked Platt-calibrated scoring gates (`raw_log_bf >= 12.0855`, `P >= 0.7646`), of which **9 uncharted Tier-1 candidates (`CHT-BB-501` through `CHT-BB-509`)** cleared automated open-registry screening (Wikidata + OpenStreetMap).

Following **100% manual human-grade visual Red-Team inspection** of all 9 multi-panel forensic evidence plates (VAT hillshade, SLRM, Sky-View Factor, elevation cross-sections, and optical truth), **all 9 were ruthlessly rejected (100.0% kill rate, 0 Ironclad Survivors)**:
- **4 Natural Glacial / Moraine Features (`KILLED_NATURAL`):** Including a textbook Weichselian glacial kettle hole / wet bog (*Soll* / *Kesselmoor*) in Uckermark (`CHT-BB-501`), a deep kettle depression (`CHT-BB-503`), and irregular glacial moraine ridges (`CHT-BB-502`, `CHT-BB-508`).
- **5 Modern Forestry & Shoreline Features (`KILLED_MODERN`):** Orthogonal forestry track and drainage ditch intersections in Schorfheide and Barnim Chorin (`CHT-BB-504`, `CHT-BB-506`, `CHT-BB-507`, `CHT-BB-509`) and a Havelland shoreline road dike (`CHT-BB-505`).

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
