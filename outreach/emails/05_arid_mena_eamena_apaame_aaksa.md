To: eamena@arch.ox.ac.uk; apaame-classics@uwa.edu.au; hugh.thomas@uwa.edu.au; melissa.kennedy@uwa.edu.au
Cc: david.kennedy@uwa.edu.au; jasonur@fas.harvard.edu
Subject: Open Sub-Meter Optical + Sentinel-1 RTC SAR Candidate Pack (CHTHONOS v3.3): 14 Visually Verified Uncharted Structures for Heritage Cross-Check

Dear EAMENA Team (Oxford), APAAME Archive, Dr. Thomas, Dr. Kennedy, and Near Eastern Remote-Sensing Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v3.3 ("Operation Half-Thousand")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.3):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_3_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/mena_arid_dossier.md

### Summary of Sub-Meter Optical + Sentinel-1 RTC SAR Screening & Blind Validation (CHTHONOS v3.3)
Using open **Sub-Meter Optical + Sentinel-1 RTC SAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v3.3 ("Operation Half-Thousand")** screened **136.08 km² across 168 tiles** in this theater (part of **536.33 km² across 13 global theaters**). All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** of **140 6-panel forensic plates** (**120 rejected = 85.7% kill rate**; 6 provisional holds), **14 candidates** survived as **Visually Verified Uncharted Archaeological Candidates**:

1. **`CHT-MENA-605` (Tier 1 · Ironclad) — Harrat al-Sham - Ruwayshid West-South Basalt Kite Corridor**
   - **Coordinates (WGS84):** `32.45601, 37.94066`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`84 m × 62 m`, raw log BF `14.97`, Platt `P = 83.5%`). Unmistakable prehistoric multi-cellular basalt dry-stone compound (84m x 62m core, ~14-16 interlocking chambers with pale silt floors and thick stacked-basalt walls) with two long diverging stone guiding walls extending >150m WSW and E; strong S1 SAR VV backscatter, zero modern disturbance.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-605.jpg

2. **`CHT-MENA-703` (Tier-1 Ironclad) — Harrat al-Sham - Ruwayshid West-Central Harra Fringe**
   - **Coordinates (WGS84):** `32.42478, 37.99066`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`18 m × 16 m`, raw log BF `14.80`, Platt `P = 83.2%`). Visual audit (Esri z18 0.50m + S1 RTC SAR): unmistakable thick-walled basalt dry-stone ring enclosure (18.0x16.0m, ~3m rubble wall enclosing sunken central courtyard) with abutting secondary cellular rooms to N/W in pristine Jordanian Ruwayshid harra (BF=14.80, P=0.832, SNR=17.14s, sym=0.80).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-703.jpg

3. **`CHT-MENA-202` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools Northwest Wheel Plain**
   - **Coordinates (WGS84):** `31.99010, 37.46817`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`48 m × 42 m`, raw log BF `14.64`, Platt `P = 82.8%`). Visual inspection: razor-sharp prehistoric basalt multi-cellular stone enclosure/wheel compound (~48m x 34m) with 6 distinct internal dry-stone chambers, flanking cairns along western rim, and adjacent NE annex on Wisad Pools mudflat; SNR=13.68 sigma, P=0.828, uncharted in Wikidata/OSM.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-202.jpg

4. **`CHT-MENA-610` (Tier 1 · Ironclad) — Harrat al-Sham - Ruwayshid South-Central Kite Plain**
   - **Coordinates (WGS84):** `32.33320, 38.01362`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`64 m × 48 m`, raw log BF `14.37`, Platt `P = 82.2%`). Textbook prehistoric multi-cellular basalt dry-stone compound (64m x 48m, ~12-15 tightly clustered curvilinear/polygonal rooms with pale interior silt floors and crisp stacked-basalt walls) dead-center on crosshair in undisturbed Ruwayshid harra, with a companion compound ~85m SE.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-610.jpg

5. **`CHT-MENA-612` (Tier 1 · Ironclad) — Harrat al-Sham - Qasr Burqu West-Northwest Kite Field**
   - **Coordinates (WGS84):** `32.67862, 37.82360`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`110 m × 68 m`, raw log BF `14.07`, Platt `P = 81.5%`). Sprawling prehistoric agglomerated multi-cellular basalt settlement/enclosure complex (110m x 68m, ~25-30 interlocking circular and polygonal dry-stone chambers bordering a pale qa' margin) with strong S1 SAR VV double-bounce signature; faint desert track passes ~55m E without disturbing masonry.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-612.jpg

6. **`CHT-MENA-615` (Tier 1 · Ironclad) — Harrat al-Sham - Ruwayshid Far-Southwest Harra Fringe**
   - **Coordinates (WGS84):** `32.39467, 38.04225`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`16 m × 14 m`, raw log BF `13.89`, Platt `P = 81.1%`). Razor-sharp solitary thick-walled basalt dry-stone ring enclosure (16m x 14m, ~2.5m-wide stacked dark basalt wall enclosing bright flat silt interior) dead-center in completely undisturbed Ruwayshid harra pavement; zero modern tracks, fencing, or vehicles.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-615.jpg

7. **`CHT-MENA-710` (Tier-1 Ironclad) — Harrat al-Sham - Ruwayshid West-Central Harra Fringe**
   - **Coordinates (WGS84):** `32.42364, 37.98555`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`48 m × 36 m`, raw log BF `13.89`, Platt `P = 81.1%`). Visual audit (Esri z18 0.50m + S1 RTC SAR): textbook multi-cellular basalt dry-stone compound (48.0x36.0m footprint, ~8-10 dark stone-walled chambers/pens around pale interior courtyards) in pristine Jordanian Ruwayshid harra (BF=13.89, P=0.811, SNR=10.82s, sym=0.76).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-710.jpg

8. **`CHT-MENA-711` (Tier-1 Ironclad) — Harrat Khaybar - Central-East Kite & Mustatil Plain**
   - **Coordinates (WGS84):** `25.83753, 40.15623`
   - **Morphology & Metrics:** Open/exposed desert kite (`82 m × 36 m`, raw log BF `13.88`, Platt `P = 81.1%`). Visual audit (Esri z17 1.07m + Optical Wall-Edge Gradient): first Saudi Arabian Tier-1 discovery — monumental basalt funerary pendant / keyhole-tailed enclosure (82.0x36.0m total length, triangular cleared head with integrated ~16m circular basalt ring-cairn chamber and dead-straight ~65m southern stone tail/avenue) in Harrat Khaybar (BF=13.88, P=0.811, SNR=11.93s, sym=0.69).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-711.jpg

9. **`CHT-MENA-002` (Tier 1 · Ironclad) — Harrat al-Sham — Burqu Southwest Basalt Margin**
   - **Coordinates (WGS84):** `32.56399, 37.89104`
   - **Morphology & Metrics:** Open/exposed desert kite (`45 m × 38 m`, raw log BF `13.57`, Platt `P = 80.3%`). Visual audit (0.50m Optical + S1-RTC SAR): unmistakable prehistoric basalt-walled multi-cellular stone wheel/compound enclosure ('Works of the Old Men', ~35m compound with crisp dark dry-stone walls & bright silt courts, bright S1 VV backscatter -7.5 dB, SNR=13.0σ) in remote Burqu South Harrat al-Sham with zero modern tracks/buildings or Wikidata/OSM record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-002.jpg

10. **`CHT-MENA-104` (Tier 1 · Ironclad) — Harrat al-Sham - Burqu North Basalt Plain**
   - **Coordinates (WGS84):** `32.63541, 37.91486`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`42 m × 22 m`, raw log BF `13.45`, Platt `P = 80.0%`). Visual audit (0.50m Esri z18 Optical + 2.2x Zoom + S1 C-Band SAR): unmistakable prehistoric Black Desert bi-cellular / figure-8 dark basalt dry-stone enclosure (~42m N-S x 22m E-W) with crisp continuous perimeter masonry, central dividing wall/cairn, and two pale wind-swept interior chambers isolated on flat alluvial qa (Burqu North, Jordan); zero Wikidata/OSM/Pleiades overlap (SNR=11.36sigma, P=0.800).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-104.jpg

11. **`CHT-MENA-818` (Tier-1 Ironclad) — Harrat al-Sham - Ruwayshid Central-South Basalt Shelf**
   - **Coordinates (WGS84):** `32.27547, 37.99686`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`68 m × 48 m`, raw log BF `13.39`, Platt `P = 79.9%`). Visual audit (Esri z18 0.50m + S1 RTC SAR, full-plate zoom): unmistakable multi-cellular basalt dry-stone enclosure complex (68.0x48.0m overall compound footprint anchored by a crisp ~18x16m thick-walled circular basalt ring-chamber enclosing a sunken interior and abutting pale cleared courtyards) in pristine Jordanian Ruwayshid harra (BF=13.39, P=0.799, SNR=12.18s, sym=0.75).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-818.jpg

12. **`CHT-MENA-215` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools Far-East Basalt Plain**
   - **Coordinates (WGS84):** `31.95642, 37.61274`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`24 m × 22 m`, raw log BF `13.38`, Platt `P = 79.8%`). Visual inspection: unmistakable prehistoric basalt multi-cellular stone enclosure cluster (~24m 4-chamber core + 2-cell northern satellite compound) on dark basalt promontory overlooking pale wadi in Wisad Pools sector; SNR=8.27 sigma, P=0.798, uncharted in Wikidata/OSM.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-215.jpg

13. **`CHT-MENA-027` (Tier 1 · Ironclad) — Harrat Khaybar — Central Kite & Mustatil Field**
   - **Coordinates (WGS84):** `25.79347, 40.08752`
   - **Morphology & Metrics:** Open/exposed desert kite (`30 m × 30 m`, raw log BF `12.48`, Platt `P = 77.5%`). Visual audit (1.08m Esri Optical + S1-RTC SAR): unmistakable prehistoric Saudi basalt desert kite / pendant structure (~28–30m dark-stone circular/polygonal head enclosure with a crisp >150m straight stone guide wall extending NE and converging SW arm, bright S1 VV backscatter) in remote Harrat Khaybar with zero modern roads/buildings or Wikidata/OSM record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-027.jpg

14. **`CHT-MENA-014` (Tier 2 · Visual Priority) — Harrat al-Sham — Wisad Pools East Basalt Plateau**
   - **Coordinates (WGS84):** `31.94527, 37.54783`
   - **Morphology & Metrics:** Open/exposed desert kite (`50 m × 50 m`, raw log BF `11.72`, Platt `P = 75.4%`). Visual audit (0.51m Optical + S1-RTC SAR): unmistakable ~45–55m prehistoric multi-chambered basalt 'Wheel' stone enclosure ('Works of the Old Men') with radial spoke walls and bright cleared petal-like courts in remote Wisad Pools Harrat al-Sham, zero modern roads/buildings or Wikidata/OSM record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-014.jpg

### Honest Scientific Caveats & Database Cross-Check Request
All four features are framed strictly as **Candidate Uncharted Structures** relative to open global registries (Wikidata/OSM). Given the extraordinary comprehensiveness of the **EAMENA**, **APAAME**, and **AAKSA** archaeological inventories across the Jordanian Badia and Harrat Khaybar, any or all of these stone structures may already hold internal EAMENA/APAAME/AAKSA record IDs—which would simultaneously serve as an invaluable external validation of the automated Optical + Sentinel-1 SAR detector!

All GeoJSON/KML layers, 6-panel optical/SAR plates, and full audit logs are openly available above. I would welcome any cross-check feedback, existing record IDs, or collaboration opportunities.

With warm regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics
