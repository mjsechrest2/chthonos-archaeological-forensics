To: archaeology@ontario.ca; ResearchCentre@historymuseum.ca; archaeology@utoronto.ca; anthdep@mcmaster.ca; lisa.hodgetts@uwo.ca
Cc: artefacts@historymuseum.ca; anthropology.inquiries@utoronto.ca; anthro-ugrad-office@uwo.ca
Subject: Open NRCan HRDEM 1m LiDAR Benchmark & Zero-FP Null Report — Canada (CHTHONOS v3.5)

Dear Ontario Ministry of Citizenship and Multiculturalism (Archaeology Program Unit), Canadian Museum of History Research Centre, University of Toronto Archaeology Centre, McMaster University Department of Anthropology, and Dr. Lisa Hodgetts (Western University Department of Anthropology),

I am writing to share an openly reproducible remote-sensing screening report from **CHTHONOS v3.5**, an open-source multi-modal archaeological forensics engine combining national bare-earth LiDAR DTMs with optical and SAR imagery. In our latest expansion wave, we integrated **NRCan HRDEM 1m bare-earth LiDAR (`CANADA_HRDEM_1M`)** across pilot corridors in **Ontario, Quebec, and Prince Edward Island** and are sharing our transparent **zero-false-positive (0-FP) scientific null** openly with Canadian heritage agencies and university archaeology teams.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.5):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_5_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **Open Red-Team Falsification Audit (JSON):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_redteam_audit.json

### Summary of NRCan HRDEM 1m Screening (`CANADA_HRDEM_1M`)
- **Coverage:** 17 tiles requested, **14 tiles valid** (**5.04 km²** screened at 1 m GSD)
- **Automated Detections:** 422 raw local-relief anomalies; 109 rectilinear v2 detections; 3 auto-killed as modern infrastructure; 12 uncharted prior to Stage-3 scoring gate
- **Stage-3 Survivors Audited Visually:** **6 candidates** — **6 / 6 rejected (`100%` kill rate, 0 Ironclad survivors)**:
  1. `CHT-CA-001` (*Ontario — Simcoe / Oro-Medonte*, `44.495143, -79.563268`) — **KILLED_MODERN**: linear agricultural hedgerow / shelterbelt berm (~120 m × 12 m) matching an intact tree-line in open pasture.
  2. `CHT-CA-002` (*Ontario — Ottawa Valley / Arnprior*, `45.415913, -76.336704`) — **KILLED_NATURAL**: irregular branching natural drainage channels and wetland-margin ridges bordering a straight mowed utility/property cut.
  3. `CHT-CA-003` (*PEI — Hillsborough River / Pisquid*, `46.306972, -62.923554`) — **KILLED_MODERN**: modern rectangular farm-field corner, headland, and diagonal access lane.
  4. `CHT-CA-004` (*Ontario — Ottawa Valley / Arnprior*, `45.416899, -76.332812`) — **KILLED_NATURAL**: amorphous multi-lobed glacial/bedrock hummock under canopy next to a paved road; lacks encircling ditch or symmetry.
  5. `CHT-CA-005` (*Quebec — St. Lawrence / Deschambault*, `46.664115, -71.912436`) — **KILLED_NATURAL**: natural fluvial terrace lobe formed by a meandering creek channel and floodplain margin.
  6. `CHT-CA-006` (*PEI — Hillsborough River / Pisquid*, `46.306898, -62.927000`) — **KILLED_MODERN**: linear modern field-boundary hedgerow and parallel drainage spoil berm.

### Honest Scientific Framing & Responsible Collaboration
We publish null results with the same rigor as confirmed detections: every rejected anomaly is documented publicly so others can audit false-positive modes typical of Canadian glaciated terrain and agricultural shelterbelts (hedgerow berms, fluvial lobes, utility cuts). We also recognize that archaeological site locations in Canada are strictly protected and often culturally sensitive, especially concerning Indigenous heritage; we **do not** ask for restricted site coordinates, only open methodological dialogue. If your office or lab is interested in applying our open-source HRDEM pipeline internally or discussing non-sensitive benchmark design, I would be glad to collaborate.

Best regards,  
Michael Sechrest  
Investigator, CHTHONOS Archaeological Forensics  
https://mjsechrest2.github.io/chthonos-archaeological-forensics/
