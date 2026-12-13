To: s.wernke@vanderbilt.edu; parker_vanvalkenburgh@brown.edu; sakai@human.kj.yamagata-u.ac.jp
Cc: masma@gestion.uta.cl; arqueologia@monumentos.gob.cl
Subject: Open Methodological Note & Honest Null Result (CHTHONOS v2.0): Optical/SAR Resolution Limits Across 32.83 km² in Peru, Bolivia & Chile

Dear Prof. Wernke, Prof. VanValkenburgh, Prof. Sakai, and Andean Archaeological Colleagues,

I am reaching out to share an open-source multi-modal archaeological remote-sensing benchmark (**CHTHONOS v2.0 — "Operation Stratigraphy"**) and—in the spirit of transparent negative-result reporting—to highlight a specific methodological finding from our **South America / Andean theater (`32.83 km²`, 42 tiles including a v2.0 `z=18`-only verified pass across 7 Chilean desert pampa tiles)** spanning coastal Peru (Casma, Nepeña, Santa, Supe, Palpa, Ica, Tacna), the Bolivian Altiplano (Oruro), and northern Chile (Azapa / Tarapacá / Antofagasta Calama & Rio Loa).

- **Live Interactive Discovery Portal & Red-Team Audit Log:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v2_Discovery_Dossier.pdf
- **South America Theater Dossier (Honest Null Report):** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/south_america_dossier.md
- **Ministerio de Cultura Peru Official Portal Reference:** https://www.gob.pe/cultura

### Why We Report an Honest Null Result (0 Ironclad Survivors, 1 Provisional Hold)
While CHTHONOS v2.0 produced **21 visually verified Ironclad Uncharted Candidates** across 9 other theaters in Europe, the United States, and Arid MENA (under a frozen 70-site blind validation benchmark achieving ROC-AUC **0.8856** and **0.0%** modern-infrastructure FPR), **100% manual visual Red-Team inspection** of all **56 Andean candidates** (51 v1.0 + 5 v2.0 `z=18` Chilean pampa candidates) yielded **55 kills (98.2% kill rate)** and **0 Ironclad Survivors**, with only **1 Provisional Hold**:

- **`CHT-SA-050` (Provisional Hold) — Peru, Ica (Pampa de Socos / Nasca Margin)**
  - **Coordinates (WGS84):** `-14.84145, -75.04199` (see South America Dossier & Red-Team Log for full 6-panel optical/SAR plate)
  - **Assessment:** Faint parallel linear desert surface features visible on flat pampa (`slope < 3°`), held as `PROVISIONAL_HOLD` because open Esri z17 imagery (`~1.15 m/px`) cannot definitively distinguish ancient geoglyph/trapezoid clearings from eroded historic vehicle tracks without `< 0.30 m/px` imagery or bare-earth LiDAR.

### Key Methodological Lesson for Open Andean Remote Sensing
Our transparent audit log (`docs/data/chthonos_redteam_audit.csv`) documents two concrete pitfalls for automated open-imagery pipelines in the Andes:
1. **Esri `z=18` Silent Placeholder Tiles:** Over much of coastal Peru, `z=18` tile servers return grey `"Map data not yet available"` placeholders; our visual Red-Team audit caught 18 false detections in Wave 1 and led us to implement an automated placeholder-fraction guard falling back to `z=17`.
2. **The `~1.15 m/px` Optical Resolution Ceiling:** Without open sub-meter bare-earth LiDAR or `<= 0.30 m/px` commercial imagery (such as the datasets curated in GeoPACHA or the Yamagata University Nasca Institute surveys), automated wall/geoglyph detectors at `1.15 m/px` cannot reliably separate eroded adobe/stone foundations from desert pavement, dry washes, and historic tracks without an unacceptable false-positive burden.

We publish this negative theater result openly alongside our 21 Ironclad discoveries across the other 9 theaters so future open-science pipelines benefit from both the successes and the documented failure modes. Should your teams ever wish to test the CHTHONOS multi-physics fusion code against higher-resolution Andean UAV/LiDAR or `0.3m` optical mosaics, the entire codebase is open-source and freely available.

With admiration for your work on GeoPACHA and Nasca remote sensing,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
