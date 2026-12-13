To: nmr.wales@rcahmw.gov.uk; toby.driver@rcahmw.gov.uk; her@heneb.org.uk; scheduledmonuments@gov.wales
Cc: info@heneb.org.uk
Subject: Open DataMapWales 1m LiDAR Candidate Pack (CHTHONOS v2.0): Plowed-Down Circular Ring-Ditch Barrow Candidate on Anglesey (Brynsiencyn / Llanidan)

Dear Dr. Driver, NMRW / Coflein Team (RCAHMW), Heneb HER Team, and Cadw Scheduled Monuments Colleagues,

I am writing to share an open-source bare-earth LiDAR candidate dataset from **CHTHONOS v2.0 ("Operation Stratigraphy")**, utilizing the official **DataMapWales 1m bare-earth LiDAR DTM** paired with multi-temporal Sentinel-2 L2A cropmark forensics and 0.3m optical imagery across Welsh upland plateaus and Anglesey.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v2_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **Open Repository & Wales Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/wales_lidar_dossier.md

### Summary of DataMapWales 1m DTM Screening & Red-Team Audit
Across two focused waves covering **16.68 km² (26 live 1m DTM tiles)** across Mynydd Preseli, Llanbedr Hill, Mynydd Hiraethog, Cefn Bryn, Mynydd Eppynt, and Anglesey (`896` raw detections), CHTHONOS v2.0 applied locked Platt-calibrated scoring parameters validated blind on 70 global controls (overall ROC-AUC **0.8856**, UK/England LiDAR ROC-AUC **0.9556**, **0.0% [0/26]** modern-infrastructure FPR).

Following Wikidata/OSM vetting and **100% manual visual Red-Team inspection** of all **13 shortlisted Welsh 6-panel forensic plates**, **12 were ruthlessly rejected (92.3% kill rate)** as upland stream meanders, bog channels, hedgerow lanes, or bedrock outcrops—leaving **1 Ironclad Uncharted Candidate**:

1. **`CHT-WA-011` — Anglesey (Ynys Môn), Brynsiencyn / Llanidan Menai Strait Terrace**
   - **Coordinates (WGS84):** `53.19232, -4.27214`
   - **Morphology & Metrics:** Plowed-down circular burial barrow candidate (`D = 22.0 m`, `+38 cm` symmetric low dome flanked by a subtle `-15 cm` circular ring-ditch, total relief amplitude `56.4 cm`, `SNR = 8.22σ`, radial symmetry `0.94`, corroborating Sentinel-2 multi-temporal cropmark evidence `BF = +0.72`, raw log BF `13.03`, Platt `P = 79.0%`). Bare-earth VAT/SLRM imagery also reveals an adjacent low mound/enclosure feature `20–45 m` WNW beneath flat, visually featureless pasture.
   - **Archival Status:** Zero Wikidata or OSM historic monument records within 500 m.

### Honest Scientific Caveats & Coflein / Heneb HER Verification Request
`CHT-WA-011` is strictly presented as a **Candidate Uncharted Archaeological Structure**, not a confirmed discovery. Because automated novelty filtering queries only public open global APIs (Wikidata/OSM) and does not query **Coflein (NMRW)**, the **Heneb (pan-Wales) Historic Environment Record (HER)**, or **Cadw Scheduled Monument** polygons directly, this barrow may already hold an NPRN/PRN record—especially given the extraordinary density of prehistoric ritual monuments along the Menai Strait—or prove on field check to be a historic agricultural mound.

All GIS layers (GeoJSON/CSV/KML), high-resolution 6-panel forensic plates, and the transparent Red-Team audit log are freely available above. If your teams have a moment to check `53.19232, -4.27214` against Coflein/Archwilio—or request coordinate coarsening/redaction if heritage-sensitive—I would be delighted to collaborate and update the public record promptly.

With kind regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
