To: oar@ua.edu; mdgage@ua.edu; chaco@virginia.edu
Cc: cast@uark.edu; arkarch@uark.edu; blepper@ohiohistory.org; betzenha@illinois.edu; ky-osa@uky.edu; rwatson@crt.la.gov; Phil.Hodge@tn.gov
Subject: Open USGS 3DEP 1m LiDAR Candidate Pack (CHTHONOS v3.3): 2 Visually Verified Uncharted Structures for Heritage Cross-Check

Dear Matthew Gage (University of Alabama OAR), Chaco Research Archive Team, and US Archaeological Remote-Sensing Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/us_3dep_dossier.md

### Summary of USGS 3DEP 1m LiDAR Screening & Blind Validation (CHTHONOS v3.3)
Using open **USGS 3DEP 1m LiDAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **59.71 km² across 60 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **55 6-panel forensic plates** (**53 rejected = 96.4% kill rate**; 0 provisional holds), **2 candidates** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-US-024` (Tier 1 · Ironclad) — Alabama — Black Warrior River Wooded Terrace (Hale Co.)**
   - **Coordinates (WGS84):** `33.04223, -87.60219`
   - **Morphology & Metrics:** Sub-canopy occluded barrow mound (`22 m × 22 m`, raw log BF `15.45`, Platt `P = 84.5%`). Visual audit (3DEP VAT/SLRM/SVF/Optical): razor-sharp ~22m sub-canopy conical mound (+78cm symmetrical smooth dome with shallow -25cm ring moat/borrow ditch, Sym=0.91, SNR=13.4σ, P=0.845) on Black Warrior River wooded terrace (~5km N of Moundville), 100% invisible under unbroken forest canopy with zero NRHP/Wikidata/OSM record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-US-024.jpg

2. **`CHT-US-019` (Tier 1 · Ironclad) — New Mexico — Chaco East / Torreon Bench (Sandoval Co.)**
   - **Coordinates (WGS84):** `35.93501, -107.48535`
   - **Morphology & Metrics:** Open/exposed rectilinear enclosure (`35 m × 35 m`, raw log BF `13.96`, Platt `P = 81.3%`). Visual audit (3DEP VAT/SLRM/SVF/Optical): crisp ~35m×35m horseshoe/rectilinear rubble-mound enclosure (+45cm raised perimeter walls on W/N/SE enclosing a sunken -30cm circular central depression, Sym=0.78, SNR=13.8σ) on flat San Juan Basin sagebrush bench (Chaco East), isolated from washes/roads with zero NRHP/Wikidata/OSM record — classic Ancestral Puebloan small-house roomblock + kiva morphology.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-US-019.jpg

### Honest Scientific Caveats & Responsible Heritage Disclosure
Both targets are strictly **Candidate Uncharted Archaeological Structures**, not confirmed discoveries. Open-data screening against NRHP/Wikidata/OSM cannot access restricted **State Archaeological Site Files** (Alabama State Site File / New Mexico Cultural Resource Information System [NMCRIS]), where either site may already be formally recorded, nor can remote sensing alone rule out historic ranching/oilfield/agricultural earthworks without field ground-truthing.

Because we take archaeological site protection and anti-looting ethics seriously, if either coordinate corresponds to a sensitive or restricted cultural resource, please let me know immediately and I will promptly coarsen or redact its public coordinates in both the portal and repository. Otherwise, all GeoJSON/KML layers and 6-panel forensic plates are freely shared for archival cross-checking and collaboration.

Respectfully,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
