To: nmr.wales@rcahmw.gov.uk; toby.driver@rcahmw.gov.uk; her@heneb.org.uk; scheduledmonuments@gov.wales
Cc: info@heneb.org.uk
Subject: Open NRW DataMapWales 1m LiDAR Candidate Pack (CHTHONOS v3.3): 2 Visually Verified Uncharted Structures for Heritage Cross-Check

Dear Dr. Driver, NMRW / Coflein Team (RCAHMW), Heneb HER Team, and Cadw Scheduled Monuments Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/wales_lidar_dossier.md

### Summary of NRW DataMapWales 1m LiDAR Screening & Blind Validation (CHTHONOS v3.3)
Using open **NRW DataMapWales 1m LiDAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **31.83 km² across 50 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **22 6-panel forensic plates** (**20 rejected = 90.9% kill rate**; 0 provisional holds), **2 candidates** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-WA-202` (Tier 1 · Ironclad) — Swansea - Gower (Fairwood Common / Clyne Ridge)**
   - **Coordinates (WGS84):** `51.60735, -4.08448`
   - **Morphology & Metrics:** Open/exposed barrow mound (`14 m × 14 m`, raw log BF `16.30`, Platt `P = 86.1%`). Visual inspection: razor-sharp, perfectly symmetric +150cm conical circular barrow mound (~14m diameter) encircled by a continuous -20cm ring-ditch (SYM=0.98, SNR=13.63 sigma, P=0.861) on open heathland of Fairwood Common, Gower; uncharted in Wikidata/OSM (nearest Wiki 406m; Coflein/Heneb HER check recommended).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-WA-202.jpg

2. **`CHT-WA-011` (Tier 1 · Ironclad) — Anglesey Brynsiencyn / Llanidan**
   - **Coordinates (WGS84):** `53.19232, -4.27214`
   - **Morphology & Metrics:** Open/exposed barrow mound (`22 m × 22 m`, raw log BF `13.03`, Platt `P = 79.0%`). Visual audit (1m Wales DTM VAT/SLRM/SVF + Optical + S2): crisp ~22m plowed-down circular barrow mound (+38cm symmetric dome identical in E-W and N-S cross-sections with flanking -15cm ring-ditch troughs, SNR=8.22sigma, Sym=0.94, S2 cropmark BF=+0.72, P=0.790) paired with an adjacent sub-surface mound/enclosure earthwork 20-45m WNW beneath flat featureless green pasture in the Brynsiencyn/Llanidan ritual landscape on Anglesey; zero Wikidata/OSM heritage overlap.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-WA-011.jpg

### Honest Scientific Caveats & Coflein / Heneb HER Verification Request
`CHT-WA-011` is strictly presented as a **Candidate Uncharted Archaeological Structure**, not a confirmed discovery. Because automated novelty filtering queries only public open global APIs (Wikidata/OSM) and does not query **Coflein (NMRW)**, the **Heneb (pan-Wales) Historic Environment Record (HER)**, or **Cadw Scheduled Monument** polygons directly, this barrow may already hold an NPRN/PRN record—especially given the extraordinary density of prehistoric ritual monuments along the Menai Strait—or prove on field check to be a historic agricultural mound.

All GIS layers (GeoJSON/CSV/KML), high-resolution 6-panel forensic plates, and the transparent Red-Team audit log are freely available above. If your teams have a moment to check `53.19232, -4.27214` against Coflein/Archwilio—or request coordinate coarsening/redaction if heritage-sensitive—I would be delighted to collaborate and update the public record promptly.

With kind regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
