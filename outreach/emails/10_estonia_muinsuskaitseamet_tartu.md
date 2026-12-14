To: info@muinsuskaitseamet.ee; nele.kangert@muinsuskaitseamet.ee; aivar.kriiska@ut.ee; ajalugu@ut.ee
Cc: mari.torv@ut.ee
Subject: Open Maa-amet 1m ALS LiDAR Candidate Pack (CHTHONOS v3.3): 1 Visually Verified Uncharted Structure for Heritage Cross-Check

Dear Nele Kangert, Muinsuskaitseamet Team, Prof. Kriiska, Dr. Tõrv, and University of Tartu Archaeology Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/estonia_baltic_dossier.md

### Summary of Maa-amet 1m ALS LiDAR Screening & Blind Validation (CHTHONOS v3.3)
Using open **Maa-amet 1m ALS LiDAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **24.38 km² across 38 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **40 6-panel forensic plates** (**37 rejected = 92.5% kill rate**; 2 provisional holds), **1 candidate** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-EE-010` (Tier 1 · Ironclad) — Saaremaa Kaarma Terrace**
   - **Coordinates (WGS84):** `58.31232, 22.50163`
   - **Morphology & Metrics:** Sub-canopy occluded annular ringwork (`80 m × 65 m`, raw log BF `14.11`, Platt `P = 81.6%`). Visual audit (1m Maa-amet DTM VAT/SLRM/SVF + Optical): unmistakable sub-canopy Saaremaa Iron Age / prehistoric dry-stone banked enclosure (~80m x 65m curvilinear/polygonal perimeter wall) containing a prominent +35cm central stone cairn/mound (SNR=8.75sigma, Sym=0.89, P=0.816) beneath dense alvar woodland on Kaarma Terrace, completely invisible in optical imagery and stratigraphically distinct from modern drainage ditches 85m W; zero Wikidata/OSM overlap.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-EE-010.jpg

### Honest Scientific Caveats & National Register Cross-Check Request
`CHT-EE-010` is strictly framed as a **Candidate Uncharted Archaeological Structure**, not a confirmed excavation discovery. Automated novelty screening queries only public global APIs (Wikidata/OSM) and does not query the official Estonian **National Register of Cultural Monuments (*Kultuurimälestiste register*)** or internal University of Tartu / Muinsuskaitseamet archives; this enclosure and cairn may already be cataloged as a known stone-cist grave (*kivikirstkalme*), *tarand*-grave complex, or historic farmstead/pasture wall (*kiviaed*).

All GeoJSON/KML layers, 6-panel Maa-amet 1m forensic plates, and the transparent Red-Team audit log are freely available above. If your office or research group wishes to cross-check `58.31232, 22.50163` (or hold `CHT-EE-015`)—or request coordinate coarsening/redaction to safeguard heritage—I would be honored to collaborate and promptly update the public record.

With kind regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
