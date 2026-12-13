To: s.l.m.stevens@uu.nl; w.b.verschoof@arch.leidenuniv.nl; e.kaptijn@erfgoedgelderland.nl; info@cultureelerfgoed.nl
Subject: Open AHN4 0.5m LiDAR Candidate Pack (CHTHONOS v2.0): 5 Veluwe Earthworks (4 Sub-Canopy + 1 Wolfheze Ring-Ditch Barrow) for Archis / Heritage Quest Cross-Check

Dear Dr. Stevens, Dr. Verschoof-van der Vaart, Dr. Kaptijn, and RCE Archaeological Heritage Team,

Inspired by the remarkable AHN LiDAR research conducted on the Veluwe through *Constructing the Limes* and *Erfgoed Gezocht* (Heritage Quest), I am sharing a small, openly reproducible candidate dataset from **CHTHONOS v2.0 ("Operation Stratigraphy")**, a multi-modal bare-earth LiDAR forensic screening engine.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v2_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **Open Repository & Netherlands Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/netherlands_veluwe_dossier.md

### Summary of PDOK AHN4 Screening & Blind Validation
Using official **PDOK AHN4 0.5m DTM** bare-earth tiles fused with multi-temporal Sentinel-2 L2A and 0.3m optical imagery, CHTHONOS v2.0 screened **12.04 km² across 36 woodland tiles** in the Veluwe, Utrechtse Heuvelrug, Drenthe, and Sallandse Heuvelrug (including Wave 4's 22 fresh tiles which automatically caught 15 already-known monuments in open registries). Prior to scoring discovery tiles, scoring thresholds and Platt calibration were frozen on a 70-site blind benchmark (overall ROC-AUC **0.8856**, Netherlands theater ROC-AUC **0.8889**, **0.0% [0/6]** Netherlands false-positive rate, and **0.0% [0/26]** modern-infrastructure FPR overall).

After open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **34 audited 6-panel forensic plates** (**27 rejected = 79.4% kill rate**; 2 provisional holds including `CHT-NL-119`), **5 Veluwe earthworks (4 completely canopy-occluded + 1 leveled ring-ditch barrow)** survived as **Ironclad Uncharted Candidates**:

1. **`CHT-NL-003` — Gelderland, Veluwe (Hoog Buurlo / Radio Kootwijk Woods)**
   - **Coordinates (WGS84):** `52.16954, 5.87810`
   - **Morphology & Metrics:** Sub-canopy circular annular ringwork (`D = 36.0 m`, `+60 cm` continuous earthen rampart enclosing a `-75 cm` flat court, total relief `153.9 cm`, symmetry `0.869`, SNR `12.55σ`, raw log BF `16.34`, Platt `P = 86.2%`).

2. **`CHT-NL-004` — Gelderland, Veluwezoom (Onzalige Bossen)**
   - **Coordinates (WGS84):** `52.04715, 6.03827`
   - **Morphology & Metrics:** Sub-canopy circular burial barrow (`D = 22.0 m`, `+135 cm` convex dome encircled by a continuous `-55 cm` ring-ditch, symmetry `0.934`, raw log BF `15.83`, Platt `P = 85.2%`).

3. **`CHT-NL-015` — Gelderland, Veluwe (Ede / Ginkelse Bos)**
   - **Coordinates (WGS84):** `52.05003, 5.74732`
   - **Morphology & Metrics:** Sub-canopy cluster of three crisp circular and oval (`~65 m` langbed-like) ring-banks (`D = 34.0 m` primary focus, relief `76.8 cm`, symmetry `0.966`, raw log BF `15.10`, Platt `P = 83.8%`).

4. **`CHT-NL-014` — Gelderland, Veluwe (Loenermark Woods)**
   - **Coordinates (WGS84):** `52.10008, 6.00293`
   - **Morphology & Metrics:** Sub-canopy burial barrow (`D = 52.0 m` footprint / ~38 m core dome, relief `59.5 cm`, symmetry `0.907`, raw log BF `14.64`, Platt `P = 82.8%`).

5. **`CHT-NL-112` *(NEW in v2.0)* — Gelderland, Veluwe (Wolfheze / Bilderberg Woods)**
   - **Coordinates (WGS84):** `52.00904, 5.80160`
   - **Morphology & Metrics:** Museum-textbook leveled circular burial barrow (`D = 30–34 m` symmetric `+26 cm` dome in both E–W and N–S elevation profiles, total relief `36.1 cm`, radial symmetry `0.95`, encircled by a continuous `-12 cm` circular ring-ditch of `~45 m` outer diameter, raw log BF `11.68`, Platt `P = 75.3%`). Zero Wikidata or OSM historic records within 500 m.

### Honest Scientific Caveats & Archis Verification Request
All five features are strictly presented as **Candidate Uncharted Archaeological Structures**. Because our automated novelty filter only accesses public open datasets (Wikidata/OSM) and does not query the restricted national **Archis** database or internal *Heritage Quest* citizen-science inventories, some or all of these five Veluwe earthworks may already be known in Archis/AMK or prove upon field check to be historic charcoal kilns, forestry features, or drift-sand formations.

All GeoJSON/KML layers and 6-panel 0.5m AHN4 plates are openly published for free inspection. If you are able to cross-check these five coordinates against Archis or *Erfgoed Gezocht*—or wish any sensitive coordinate coarsened/redacted—I would greatly appreciate your feedback and will promptly credit and update the public record.

Warm regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
