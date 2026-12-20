To: postmottak@ra.no; postmottak@khm.uio.no; post@niku.no
Subject: Open Bare-Earth LiDAR Benchmark & Zero-FP Null Report — Norway (Høydedata 1m DTM, CHTHONOS v3.5)

Dear Riksantikvaren Secretariat, Museum of Cultural History (University of Oslo) Department of Archaeology, and NIKU Digital Archaeology Team (incl. Head of Department Knut Paasche),

I am writing to share an openly reproducible remote-sensing screening report from **CHTHONOS v3.5**, an open-source multi-modal archaeological forensics engine combining national bare-earth LiDAR DTMs with optical and SAR imagery. In our latest expansion wave, we integrated **Kartverket / Høydedata 1m bare-earth LiDAR** across pilot benches in **Østfold and Rogaland** and are sharing our transparent **zero-false-positive (0-FP) scientific null** alongside our full open validation archive.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.5):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_5_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **Open Red-Team Falsification Audit (JSON):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_redteam_audit.json

### Summary of Norway Høydedata 1m Screening (`NORWAY_HOYDEDATA_1M`)
- **Coverage:** 18 tiles requested, **14 tiles valid** (**5.04 km²** screened at 1 m GSD)
- **Automated Detections:** 516 raw local-relief anomalies; 129 rectilinear v2 detections; 5 auto-killed as modern infrastructure; 4 uncharted prior to Stage-3 scoring gate
- **Stage-3 Survivors Audited Visually:** **3 candidates** — **3 / 3 rejected (`100%` kill rate, 0 Ironclad survivors)**:
  1. `CHT-NO-001` (*Østfold — Rygge / Dilling Wooded Bench*, `59.394451, 10.719124`) — **KILLED_NATURAL**: irregular wooded rocky outcrop (*åkerholme*) left unplowed inside a modern cultivated field adjacent to farm buildings, with an asymmetric central depression rather than a coherent burial mound.
  2. `CHT-NO-002` (*Østfold — Sarpsborg / Tune / Kalnes Woods*, `59.304988, 11.063569`) — **KILLED_MODERN**: open, flat graded agricultural/sand pad bounded by a modern straight embankment beside a treeline and waterbody.
  3. `CHT-NO-003` (*Rogaland — Klepp / Orre Heathland Fringe*, `58.754214, 5.561555`) — **KILLED_MODERN**: sharp modern L-bend agricultural trackway, drainage ditch, and field boundary wall cutting open pasture.

### Why Share a Zero-FP Null?
We treat **honest null results** as a core standard of archaeological remote sensing. Rather than inflating candidate counts with rocky outcrops (*åkerholmer*), graded pads, or farm trackways, our pipeline logs every rejection publicly in the Red-Team Audit Log. Because Norwegian counties (*fylkeskommuner*) and university museums hold the authoritative Askeladden / regional heritage records, we would welcome any feedback on:
1. Priority forested or heathland study corridors in Norway suitable for a deeper, higher-density survey using `NORWAY_HOYDEDATA_1M`.
2. Non-sensitive public known-site coordinates that could strengthen our multi-theater blind-validation benchmark for Nordic burial mounds and Iron Age enclosures.

All code, calibration weights, and falsification plates are open and freely reusable. Thank you for your stewardship of Norway's cultural heritage.

Best regards,  
Michael Sechrest  
Investigator, CHTHONOS Archaeological Forensics  
https://mjsechrest2.github.io/chthonos-archaeological-forensics/
