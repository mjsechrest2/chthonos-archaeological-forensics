To: oar@ua.edu; mdgage@ua.edu; chaco@virginia.edu
Cc: cast@uark.edu; arkarch@uark.edu; blepper@ohiohistory.org; betzenha@illinois.edu; ky-osa@uky.edu; rwatson@crt.la.gov; Phil.Hodge@tn.gov
Subject: Open USGS 3DEP LiDAR Candidate Pack (CHTHONOS v2.0): 2 Uncharted Earthwork/Roomblock Candidates in Hale Co., AL & Sandoval Co., NM

Dear Matthew Gage (University of Alabama OAR), Chaco Research Archive Team, and US Archaeological Remote-Sensing Colleagues,

I am writing to share an open-source bare-earth LiDAR candidate dataset produced by **CHTHONOS v2.0 ("Operation Stratigraphy")**, a multi-modal archaeological remote-sensing pipeline combining **USGS 3DEP bare-earth LiDAR DTMs**, multi-temporal **Sentinel-2 L2A**, and high-resolution optical imagery.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v2_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **Open Repository & US Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/us_3dep_dossier.md

### Summary of USGS 3DEP Screening & Blind Validation
Across **25.91 km² (26 live 3DEP tiles)** spanning Alabama, New Mexico, Ohio, Kentucky, Arkansas, Louisiana, Indiana, Illinois, Mississippi, and Wisconsin (v1.0 + v2.0 Wave 4 expansion), CHTHONOS applied frozen scoring parameters validated blind on 70 global controls (overall ROC-AUC **0.8856**, US theater ROC-AUC **0.9286**, **0.0% [0/8]** US false-positive rate, and **0.0% [0/26]** modern-infrastructure FPR overall).

After querying the **NPS National Register of Historic Places (NRHP)**, Wikidata, and OpenStreetMap—and performing **100% manual visual Red-Team falsification** of all **37 US 6-panel forensic plates** (**35 ruthlessly killed = 94.6% kill rate**, eliminating Arkansas Mima/pimple-mound fields, reservoir headlands, bayou banks, oil-well pads, floodplain field edges, and badland arroyos)—**2 Ironclad Uncharted Candidates** survived:

1. **`CHT-US-024` — Alabama, Hale County (Black Warrior River Wooded Terrace / Moundville Periphery)**
   - **Coordinates (WGS84):** `33.04223, -87.60219`
   - **Morphology & Metrics:** Sub-canopy conical mound (`D = 22.0 m`, `+78 cm` dome surrounded by a shallow `-25 cm` ring moat, total relief `117.5 cm`, radial symmetry `0.910`, raw log BF `15.45`, Platt `P = 84.5%`), completely concealed beneath unbroken deciduous woodland canopy.
   - **Archival Status:** Zero NRHP, Wikidata, or OSM historic records within 500 m.

2. **`CHT-US-019` — New Mexico, Sandoval County (Chaco East / Torreon Bench)**
   - **Coordinates (WGS84):** `35.93501, -107.48535`
   - **Morphology & Metrics:** Rectilinear/horseshoe rubble-mound roomblock candidate (`32.0–35.0 m` footprint, `+45 cm` U-shaped earthen/rubble walls enclosing a sunken `-30 cm` circular kiva-like depression, total relief `113.4 cm`, raw log BF `13.96`, Platt `P = 81.3%`).
   - **Archival Status:** Zero NRHP, Wikidata, or OSM historic records within 500 m.

### Honest Scientific Caveats & Responsible Heritage Disclosure
Both targets are strictly **Candidate Uncharted Archaeological Structures**, not confirmed discoveries. Open-data screening against NRHP/Wikidata/OSM cannot access restricted **State Archaeological Site Files** (Alabama State Site File / New Mexico Cultural Resource Information System [NMCRIS]), where either site may already be formally recorded, nor can remote sensing alone rule out historic ranching/oilfield/agricultural earthworks without field ground-truthing.

Because we take archaeological site protection and anti-looting ethics seriously, if either coordinate corresponds to a sensitive or restricted cultural resource, please let me know immediately and I will promptly coarsen or redact its public coordinates in both the portal and repository. Otherwise, all GeoJSON/KML layers and 6-panel forensic plates are freely shared for archival cross-checking and collaboration.

Respectfully,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
