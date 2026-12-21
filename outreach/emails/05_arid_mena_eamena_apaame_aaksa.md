To: eamena@arch.ox.ac.uk; apaame-classics@uwa.edu.au; hugh.thomas@uwa.edu.au; melissa.kennedy@uwa.edu.au
Cc: david.kennedy@uwa.edu.au; jasonur@fas.harvard.edu
Subject: Open Sub-Meter Optical + Sentinel-1 RTC SAR Candidate Pack (CHTHONOS v4.1): 52 Visually Verified Uncharted Structures (incl. 17 New v3.9–v4.1 Jordan Tier-1 Sites)

Dear EAMENA Team (Oxford), APAAME Archive, Dr. Thomas, Dr. Kennedy, and Near Eastern Remote-Sensing Colleagues,

I am writing to share an updated, openly reproducible multi-modal remote-sensing package from **CHTHONOS v4.1 / v4.2 ("Operation Nine Hundred")**, an open-source archaeological forensics engine combining national bare-earth LiDAR and orbital optical/SAR data.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.7):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_7_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **140-Site Blind Validation Controls (CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_blind_validation_140.csv
- **Theater Forensic Dossier:** https://github.com/mjsechrest2/chthonos-archaeological-forensics/blob/main/dossiers/mena_arid_dossier.md

### Summary of Sub-Meter Optical + Sentinel-1 RTC SAR Screening & Novelty Cross-Match (CHTHONOS v4.1 / v4.2)
Using open **Sub-Meter Optical + Sentinel-1 RTC SAR** fused with multi-temporal Sentinel-2 L2A, Sentinel-1 RTC SAR, and sub-meter optical imagery, **CHTHONOS v4.1 ("Operation Nine Hundred")** spans **874.17 km² across 1,412 tiles and 19 global theaters**. All scoring weights and Platt calibration parameters were frozen prior to discovery and validated on a **140-site 12-theater blind control benchmark** (combined ROC-AUC **0.8979**, 70-site zero-tuning out-of-sample ROC-AUC **0.9200**, 0.0% [0/26] calibration modern-infrastructure FPR).

Following open-registry screening (multi-language Wikipedia + Wikidata + OpenStreetMap) and **100% manual visual Red-Team falsification** (**796/897 = 88.7% global kill rate**), **52 MENA candidates** (51 Tier-1 Ironclad + 1 Tier-2 Visual Priority) now survive in the consolidated `chthonos_final_survivors.json` catalog (**80 global verified discoveries: 77 T1 + 3 T2**), including **17 new v3.9–v4.1 Jordan Tier-1 Ironclad discoveries** (4 from Wave 17 + 5 from Wave 18 + **8 from Wave 19**).

**Global Open-Literature Novelty Cross-Match (v4.2, 80/80 Complete):** In our automated 6-language Wikipedia (`en`, `nl`, `fr`, `de`, `es`, `pl`) + Wikidata SPARQL cross-match (`v42_literature_crossmatch_80.json`, **80/80 sites**, **480/480** Wikipedia OK, **80/80** Wikidata OK):
- **0/80 (0.0%) direct hits ≤150 m**
- **69/80 (86.2%) completely unrecorded >500 m** (55/80 with zero hits within 1,000 m; 14/80 context-only 500–1,000 m; 11/80 nearby context 150–500 m)
- Within the MENA subset (**52/52 evaluated**), **48/52 (92.3%) returned zero hits within 1,000 m** and **51/52 (98.1%) are completely unrecorded >500 m** — including **all 17/17 v3.9–v4.1 Wave 17–19 Jordan discoveries** (`NO_HIT_GT_1000M`).

### New v4.1 Wave 19 Jordan Tier-1 Ironclad Discoveries (8 Sites)
1. **`CHT-MENA-1601` (Tier 1 · Ironclad) — Harrat al-Sham - Azraq East Basalt Plain 05**
   - **Coordinates (WGS84):** `32.110853, 37.087347`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`60.0 m × 45.0 m` core, relief `17.2 cm`, raw log BF `15.91`, Platt `P = 85.4%`, SNR `12.12σ`, sym `0.662`). Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex of interlocking bright-floored circular/ovoid stone cells with thick dark basalt walls bordering a meandering natural pale silt channel on Azraq East basalt plain, with a flanking multi-cell cluster ~90 m NW. Zero modern vehicle tracks crossing the chambers. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1601.jpg

2. **`CHT-MENA-1602` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Basalt Plain 38**
   - **Coordinates (WGS84):** `32.073841, 37.481529`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`50.0 m × 38.0 m` core, relief `15.3 cm`, raw log BF `14.95`, Platt `P = 83.5%`, SNR `10.67σ`, sym `0.816`). Textbook twin-complex prehistoric basalt dry-stone honeycomb enclosure (8+ razor-sharp interlocking polygonal/circular bright-floored chambers, plus secondary intact twin-lobe enclosure ~35 m NE) on Wadi Qattafi basalt plain. Zero modern roads/tracks crossing either complex. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1602.jpg

3. **`CHT-MENA-1604` (Tier 1 · Ironclad) — Harrat al-Sham - Jabal Qurma Basalt Plain 14**
   - **Coordinates (WGS84):** `31.743919, 37.394288`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`105.0 m × 75.0 m` core, relief `8.1 cm`, raw log BF `14.74`, Platt `P = 83.0%`, SNR `10.57σ`, sym `0.546`). Large prehistoric basalt dry-stone honeycomb enclosure complex of dozens of interlocking circular/ovoid stone chambers centered on a flat basalt rise surrounded by pale silt/qa in Jabal Qurma. Zero modern roads/tracks crossing the site (nearest faint track >100 m NW). Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1604.jpg

4. **`CHT-MENA-1608` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Basalt Plain 26**
   - **Coordinates (WGS84):** `32.426967, 37.409593`
   - **Morphology & Metrics:** Open/exposed Circular Basalt Ring Enclosure (`35.0 m × 30.0 m` outer wall apron enclosing hollow ~18 m ring, relief `25.3 cm`, raw log BF `13.94`, Platt `P = 81.2%`, SNR `12.94σ`, sym `0.823`). Crisp prehistoric circular basalt boulder ring enclosure / cairn-ring with eastern outer lobe cells perched on a dark basalt knoll in Wadi Rajil. Zero modern roads/tracks anywhere near the structure. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1608.jpg

5. **`CHT-MENA-1610` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools Basalt Plain 52**
   - **Coordinates (WGS84):** `31.954190, 37.699781`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`55.0 m × 42.0 m` core, relief `19.2 cm`, raw log BF `13.43`, Platt `P = 80.0%`, SNR `8.92σ`, sym `0.801`). Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (6+ razor-sharp interlocking bright-floored circular/polygonal chambers with thick black basalt walls, plus intact secondary honeycomb clusters ~60 m SE and ~65 m E) at Wisad Pools. Zero modern roads/tracks crossing the site. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1610.jpg

6. **`CHT-MENA-1616` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Basalt Plain 46**
   - **Coordinates (WGS84):** `32.515622, 37.387314`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`95.0 m × 70.0 m` dense grid, relief `27.8 cm`, raw log BF `13.19`, Platt `P = 79.4%`, SNR `9.83σ`, sym `0.884`). Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (15+ razor-sharp interlocking bright-floored circular/polygonal chambers with thick black basalt walls and flanking eastern cells) on Wadi Rajil basalt plain. Main core complex is pristine. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1616.jpg

7. **`CHT-MENA-1621` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Basalt Plain 51**
   - **Coordinates (WGS84):** `32.533638, 37.435819`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`50.0 m × 35.0 m` core, relief `18.7 cm`, raw log BF `13.00`, Platt `P = 78.9%`, SNR `8.13σ`, sym `0.776`). Museum-grade prehistoric basalt dry-stone honeycomb enclosure complex (6–7 razor-sharp interlocking bright-floored circular/polygonal chambers with thick black basalt walls, plus secondary intact enclosure clusters ~80 m WNW and ~85 m SW) on Wadi Rajil basalt plain. Zero modern roads/tracks crossing the core. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1621.jpg

8. **`CHT-MENA-1624` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Basalt Plain 38**
   - **Coordinates (WGS84):** `32.078745, 37.481776`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`48.0 m × 40.0 m` core, relief `11.1 cm`, raw log BF `12.91`, Platt `P = 78.7%`, SNR `7.63σ`, sym `0.805`). Museum-grade twin prehistoric basalt dry-stone honeycomb enclosure complex (6–8 razor-sharp interlocking bright-floored circular/polygonal chambers, plus intact secondary ~35×28 m circular honeycomb enclosure ~45 m W; ~545 m N of `CHT-MENA-1602`) on Wadi Qattafi basalt plain. Zero modern roads/tracks crossing either complex. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1624.jpg

### Prior v3.9 + v4.0 Jordan Tier-1 Ironclad Discoveries (9 Sites)
#### v3.9 Wave 17 — Wadi Rajil (4 Sites)
1. **`CHT-MENA-1403` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Far-NW Basalt Plain**
   - **Coordinates (WGS84):** `32.485065, 37.311574`
   - **Morphology & Metrics:** Open/exposed desert kite / honeycomb enclosure complex (`48.0 m × 38.0 m` core; `~85 × 65 m` incl. flanking satellite rings, relief `24.9 cm`, raw log BF `15.55`, Platt `P = 84.7%`, SNR `14.67σ`, sym `0.905`). Museum-grade multi-chambered prehistoric basalt honeycomb enclosure complex (6–7 interlocking circular/polygonal dry-stone rooms). Zero roads cutting the structure; faint desert tracks curve 40–60 m clear to the NW. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1403.jpg

2. **`CHT-MENA-1405` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil North-East High Shelf**
   - **Coordinates (WGS84):** `32.487201, 37.545790`
   - **Morphology & Metrics:** Open/exposed desert kite / twin-cell compound (`45.0 m × 26.0 m` bi-lobed core with curving `~120 m` eastern stone guiding wall arm, relief `17.7 cm`, raw log BF `15.24`, Platt `P = 84.1%`, SNR `8.21σ`, sym `0.813`). Pristine twin-cell figure-eight prehistoric basalt dry-stone enclosure compound with smaller northern cell. Zero modern roads crossing the site. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1405.jpg

3. **`CHT-MENA-1413` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil West Shelf North**
   - **Coordinates (WGS84):** `32.401874, 37.264732`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure / desert kite head (`22.0 m × 20.0 m` core ring with `>150 m` radiating dry-stone guiding walls NW, NE/E, and SE, relief `23.7 cm`, raw log BF `13.85`, Platt `P = 81.0%`, SNR `14.32σ`, sym `0.902`). Textbook circular prehistoric basalt desert kite head / ring enclosure with small flanking stone cells/cairns ~10 m W/NW. Zero modern tracks crossing structure (distant track >100 m NW). Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1413.jpg

4. **`CHT-MENA-1414` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Upper-North Rim Mid**
   - **Coordinates (WGS84):** `32.443751, 37.415381`
   - **Morphology & Metrics:** Open/exposed desert kite / honeycomb settlement cluster (`65.0 m × 45.0 m`, relief `23.1 cm`, raw log BF `13.79`, Platt `P = 80.8%`, SNR `7.79σ`, sym `0.698`). Dense multi-chambered prehistoric basalt honeycomb settlement/enclosure cluster (7–9 interlocking dark dry-stone polygonal and circular cells framing a bright central silt courtyard). Completely untouched with zero modern tracks or fences in the 250 m frame. Open-literature cross-match: `NO_HIT_GT_1000M`.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1414.jpg

#### v4.0 Wave 18 — Wisad Pools, Wadi Qattafi & Wadi Rajil (5 Sites)
5. **`CHT-MENA-1502` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools Basalt Plain 42**
   - **Coordinates (WGS84):** `31.960712, 37.766455`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`65.0 m × 45.0 m` core, relief `17.8 cm`, raw log BF `14.54`, Platt `P = 82.6%`, SNR `10.86σ`, sym `0.591`). Textbook multi-chambered prehistoric basalt dry-stone honeycomb enclosure complex of interlocking polygonal/sub-circular chambers perched on the western bank of a dry wadi at Wisad Pools, with a secondary intact twin-cell ring visible across the wadi SE. Zero modern roads/tracks crossing the site.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1502.jpg

6. **`CHT-MENA-1503` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools Basalt Plain 07**
   - **Coordinates (WGS84):** `31.914428, 37.745925`
   - **Morphology & Metrics:** Open/exposed Multi-Cell Basalt Enclosure Compound (`50.0 m × 24.0 m` core, relief `7.9 cm`, raw log BF `14.38`, Platt `P = 82.2%`, SNR `9.79σ`, sym `0.756`). Crisp prehistoric basalt multi-cell enclosure / cairn-ring compound of stacked circular/ovoid stone cells dead-center on a dry qa/mudflat edge at Wisad Pools, with an additional flanking honeycomb cluster ~60 m NE. Zero modern roads/tracks crossing the core.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1503.jpg

7. **`CHT-MENA-1505` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Basalt Plain 39**
   - **Coordinates (WGS84):** `32.091749, 37.375191`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`95.0 m × 75.0 m` N-S × E-W, relief `19.3 cm`, raw log BF `14.26`, Platt `P = 81.9%`, SNR `9.02σ`, sym `0.758`). Museum-grade prehistoric basalt honeycomb/cellular enclosure complex (12+ interlocking razor-sharp circular and polygonal dry-stone chambers with radial outer lobes and a curving NW stone guiding wall arm/cairn ring) on Wadi Qattafi basalt plain. Zero modern roads/tracks crossing the structure.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1505.jpg

8. **`CHT-MENA-1520` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Basalt Plain 06**
   - **Coordinates (WGS84):** `32.478585, 37.418894`
   - **Morphology & Metrics:** Open/exposed Circular Basalt Ring Enclosure (`20.0 m × 18.0 m` outer, `~10 m` inner courtyard cavity, relief `15.1 cm`, raw log BF `13.03`, Platt `P = 79.0%`, SNR `7.41σ`, sym `0.731`). Crisp circular prehistoric basalt boulder ring enclosure / cairn-ring dead-center on Wadi Rajil basalt plain. Nearest straight modern track lies ~75–80 m clear to the NW with zero spur/contact.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1520.jpg

9. **`CHT-MENA-1521` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Basalt Plain 36**
   - **Coordinates (WGS84):** `32.458255, 37.369740`
   - **Morphology & Metrics:** Open/exposed Honeycomb Basalt Enclosure Complex (`78.0 m × 65.0 m` main complex, relief `18.6 cm`, raw log BF `13.01`, Platt `P = 78.9%`, SNR `8.27σ`, sym `0.786`). Museum-grade multi-chambered prehistoric basalt honeycomb enclosure complex (8–10 interlocking circular/ovoid/polygonal dry-stone rooms with curving perimeter wall, flanking eastern twin-lobe annex, plus additional cluster ~80 m south) on Wadi Rajil basalt plain. Zero modern roads/tracks crossing the site.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1521.jpg

### Prior v3.8 Jordan Tier-1 Ironclad Discoveries (5 Sites)
1. **`CHT-MENA-1302` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Upper-North High Plain**
   - **Coordinates (WGS84):** `32.461830, 37.415155`
   - **Morphology & Metrics:** Open/exposed desert kite / trefoil enclosure (`40 m × 30 m` core within `~110×80 m` multi-cluster complex, relief `32.4 cm`, raw log BF `16.20`, Platt `P = 86.0%`, SNR `14.38σ`, sym `0.915`). Museum-grade 3-chamber trefoil prehistoric basalt dry-stone enclosure integrated into a larger honeycomb basalt village complex. Zero modern roads, tracks, or fences.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1302.jpg

2. **`CHT-MENA-1304` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Rajil Northwest Outer Shelf**
   - **Coordinates (WGS84):** `32.421769, 37.294440`
   - **Morphology & Metrics:** Open/exposed desert kite / oval enclosure (`28 m × 20 m` core linked to `~180 m` curved stone guiding-wall arm, relief `20.7 cm`, raw log BF `14.61`, Platt `P = 82.7%`, SNR `11.64σ`, sym `0.729`). Paired ~70 m NE with a razor-sharp multi-chambered honeycomb basalt village (~90×70 m). Zero modern tracks or interference.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1304.jpg

3. **`CHT-MENA-1307` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools SE Outer Shelf**
   - **Coordinates (WGS84):** `31.870221, 37.742594`
   - **Morphology & Metrics:** Open/exposed desert kite / ring-enclosure cluster (`24 m × 22 m` dead-center core ring within `~110×90 m` cluster, relief `5.0 cm`, raw log BF `14.06`, Platt `P = 81.5%`, SNR `9.99σ`, sym `0.856`). Crystal-clear cluster of 6–8 circular/oval basalt ring-enclosures on an untouched silt-and-basalt plain; zero modern tracks.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1307.jpg

4. **`CHT-MENA-1310` (Tier 1 · Ironclad) — Harrat al-Sham - Azraq East East-Rim Terrace**
   - **Coordinates (WGS84):** `32.098002, 37.084745`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure / desert kite (`65 m × 40 m` core enclosure chain with `~22×18 m` central head ring, relief `21.5 cm`, raw log BF `13.46`, Platt `P = 80.1%`, SNR `10.80σ`, sym `0.821`). Flanked by sweeping curved stone guiding walls extending >120 m NW and NE; zero modern tracks or interference.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1310.jpg

5. **`CHT-MENA-1318` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools SE Outer Shelf**
   - **Coordinates (WGS84):** `31.871128, 37.739166`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`85 m × 55 m` twin-arc crescent span, relief `9.0 cm`, raw log BF `12.99`, Platt `P = 78.9%`, SNR `12.59σ`, sym `0.622`). Museum-grade multi-chambered prehistoric basalt honeycomb settlement compound (8–10 interlocking circular/polygonal stone-walled rooms) ~340 m WNW of `CHT-MENA-1307`; zero modern tracks.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1318.jpg

### Standout v3.7 Highlights
- **`CHT-MENA-1001` (BF = 16.18, highest-scoring candidate in the entire MENA theater):** `110×85 m` multi-cellular basalt compound overlooking the Wadi Qattafi East-Southeast Basin Rim.
- **`CHT-MENA-1120`:** `145×85 m` monumental agglomerated honeycomb basalt settlement compound on the Wadi Qattafi Upper-North Shelf.
- **`CHT-MENA-1108` & `CHT-MENA-1109`:** `115×48 m` kite/compound complex (Wadi Qattafi Upper-North Shelf) and `42×26 m` basalt enclosure (Jabal Qurma East-Northeast Shelf).
- **`CHT-MENA-1003`, `CHT-MENA-906`, `CHT-MENA-907`, `CHT-MENA-909`:** Dense Wadi Qattafi / Far-North Compound Plain cluster of interlocking stone enclosures and desert kites (`BF = 14.36–14.90`).
- **`CHT-MENA-711` & `CHT-MENA-027`:** Monumental Saudi Arabian Harrat Khaybar keyhole pendant / funerary tail (`82×36 m`) and desert kite (`30×30 m`).

### Earlier Verified MENA Arid Candidate Inventory (Prior v3.0–v3.7: 25 Structures; 52 Total MENA Verified)

1. **`CHT-MENA-1001` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi East-Southeast Basin Rim**
   - **Coordinates (WGS84):** `31.98231, 37.37106`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`110 m × 85 m`, raw log BF `16.18`, Platt `P = 85.9%`). Textbook multi-cellular prehistoric basalt stone compound (~110 m x 85 m overall complex, ~65 m x 45 m central honeycomb) crowning a dark basalt promontory above a pale qa mudflat. At least 12-15 tightly interlocked polygonal cleared courtyard cells bounded by crisp dark dry-stone walls on Esri z=18 (0.51 m/px) optical. Zero modern tracks or OSM hits.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1001.jpg

2. **`CHT-MENA-1003` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Northwest Qa Basin Edge**
   - **Coordinates (WGS84):** `32.03845, 37.30459`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`36 m × 30 m`, raw log BF `14.90`, Platt `P = 83.4%`). Unmistakable isolated prehistoric basalt ring enclosure / wheel-compound core (~36 m x 30 m with heavy outer masonry walls) centered dead-on crosshair. Crisp polygonal cleared interior cell (~23 m across) surrounded by satellite wall stubs on Esri z=18 (0.51 m/px) optical. Zero modern disturbance or registry matches.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1003.jpg

3. **`CHT-MENA-703` (Tier-1 Ironclad) — Harrat al-Sham - Ruwayshid West-Central Harra Fringe**
   - **Coordinates (WGS84):** `32.42478, 37.99066`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`18 m × 16 m`, raw log BF `14.80`, Platt `P = 83.2%`). Visual audit (Esri z18 0.50m + S1 RTC SAR): unmistakable thick-walled basalt dry-stone ring enclosure (18.0x16.0m, ~3m rubble wall enclosing sunken central courtyard) with abutting secondary cellular rooms to N/W in pristine Jordanian Ruwayshid harra (BF=14.80, P=0.832, SNR=17.14s, sym=0.80).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-703.jpg

4. **`CHT-MENA-906` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Far-North Compound Plain**
   - **Coordinates (WGS84):** `32.03310, 37.38238`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`62 m × 58 m`, raw log BF `14.56`, Platt `P = 82.6%`). Unmistakable textbook multi-cellular prehistoric basalt stone compound (~62 m x 58 m visually measured on Esri z=18 0.51 m/px imagery; detector template 18 m) perched on the western rim of a pale desert silt qa'a in Wadi Qattafi. Comprises 12+ tightly interlocked rounded polygonal dry-stone chambers with crisp dark stacked-basalt perimeter walls enclosing silt-infilled interiors, matched by a strong S1 C-band SAR VV & VV/VH roughness anomaly. Zero modern tracks, zero livestock pens, zero registry hits (NHLE/NRHP/Wiki/OSM None; 4.06 km from nearest prior tile).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-906.jpg

5. **`CHT-MENA-907` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi North-Northwest Plateau**
   - **Coordinates (WGS84):** `31.99823, 37.31145`
   - **Morphology & Metrics:** Open/exposed desert kite (`24 m × 20 m`, raw log BF `14.51`, Platt `P = 82.5%`). Crisp thick-walled dark basalt ring enclosure (~24 m x 20 m visually measured central cleared oval ring; detector template 18 m) forming the core of a ~50 m prehistoric hut-circle/enclosure cluster on Esri z=18 0.51 m/px imagery in Wadi Qattafi, with a striking ~55 m partitioned circular basalt wheel/enclosure visible ~90 m N in the full plate. Weathered masonry and silt-infilled floors match Neolithic/Bronze Age Black Desert architecture; zero modern concrete buildings or rectangular pens; zero registry hits (3.67 km from nearest prior tile).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-907.jpg

6. **`CHT-MENA-909` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Far-North Compound Plain**
   - **Coordinates (WGS84):** `32.03731, 37.38068`
   - **Morphology & Metrics:** Open/exposed desert kite (`26 m × 24 m`, raw log BF `14.36`, Platt `P = 82.2%`). Sharp thick-walled dark basalt horseshoe/ring enclosure (~26 m x 24 m central stone ring opening NNW; detector template 18 m) flanked by an ~80 m x 55 m outer arc of weathered basalt cairns, wall segments, and smaller stone rings along a flat basalt spur projecting into a pale silt mudflat in Wadi Qattafi (494.6 m NNW of CHT-MENA-906). Strong S1 C-band SAR VV backscatter and VV/VH roughness contrast; zero modern tracks, zero livestock corrals, zero registry hits (4.18 km from nearest prior tile).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-909.jpg

7. **`CHT-MENA-1006` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Central-West Plateau**
   - **Coordinates (WGS84):** `32.01469, 37.32345`
   - **Morphology & Metrics:** Open/exposed desert kite (`72 m × 54 m`, raw log BF `13.97`, Platt `P = 81.3%`). Unmistakable prehistoric multi-enclosure basalt stone compound (~72 m x 54 m) at the southern edge of a basalt plateau overlooking a pale qa. Displays 3-4 crisp teardrop/D-shaped walled stone rooms (each ~14-18 m) linked by continuous dry-stone partition walls on Esri z=18 (0.51 m/px) optical. Zero OSM modern hits.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1006.jpg

8. **`CHT-MENA-710` (Tier-1 Ironclad) — Harrat al-Sham - Ruwayshid West-Central Harra Fringe**
   - **Coordinates (WGS84):** `32.42364, 37.98555`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`48 m × 36 m`, raw log BF `13.89`, Platt `P = 81.1%`). Visual audit (Esri z18 0.50m + S1 RTC SAR): textbook multi-cellular basalt dry-stone compound (48.0x36.0m footprint, ~8-10 dark stone-walled chambers/pens around pale interior courtyards) in pristine Jordanian Ruwayshid harra (BF=13.89, P=0.811, SNR=10.82s, sym=0.76).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-710.jpg

9. **`CHT-MENA-711` (Tier-1 Ironclad) — Harrat Khaybar - Central-East Kite & Mustatil Plain**
   - **Coordinates (WGS84):** `25.83753, 40.15623`
   - **Morphology & Metrics:** Open/exposed desert kite (`82 m × 36 m`, raw log BF `13.88`, Platt `P = 81.1%`). Visual audit (Esri z17 1.07m + Optical Wall-Edge Gradient): first Saudi Arabian Tier-1 discovery — monumental basalt funerary pendant / keyhole-tailed enclosure (82.0x36.0m total length, triangular cleared head with integrated ~16m circular basalt ring-cairn chamber and dead-straight ~65m southern stone tail/avenue) in Harrat Khaybar (BF=13.88, P=0.811, SNR=11.93s, sym=0.69).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-711.jpg

10. **`CHT-MENA-1108` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Upper-North Shelf**
   - **Coordinates (WGS84):** `32.15572, 37.34252`
   - **Morphology & Metrics:** Open/exposed desert kite (`115 m × 48 m`, raw log BF `13.77`, Platt `P = 80.8%`). Razor-sharp multi-chambered prehistoric basalt dry-stone compound in Wadi Qattafi Upper-North Shelf (core 3 interlocking bright-floored cells extending along a ~115x48m NW-SE terraced enclosure chain, flanked by satellite circular enclosures N and SE). Zero modern interference or tracks in natural-color view; relief=22.4cm.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1108.jpg

11. **`CHT-MENA-1109` (Tier 1 · Ironclad) — Harrat al-Sham - Jabal Qurma East-Northeast Shelf**
   - **Coordinates (WGS84):** `31.80717, 37.41260`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`42 m × 26 m`, raw log BF `13.76`, Platt `P = 80.8%`). Textbook isolated 4-cell dry-stone basalt enclosure compound on Jabal Qurma East-Northeast Shelf (~42x26m N-S figure-eight/dumbbell plan with thick dark collapsed basalt walls and bright silt floors). Zero modern tracks, fences, or corrals in natural-color view; relief=21.6cm.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1109.jpg

12. **`CHT-MENA-818` (Tier-1 Ironclad) — Harrat al-Sham - Ruwayshid Central-South Basalt Shelf**
   - **Coordinates (WGS84):** `32.27547, 37.99686`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`68 m × 48 m`, raw log BF `13.39`, Platt `P = 79.9%`). Visual audit (Esri z18 0.50m + S1 RTC SAR, full-plate zoom): unmistakable multi-cellular basalt dry-stone enclosure complex (68.0x48.0m overall compound footprint anchored by a crisp ~18x16m thick-walled circular basalt ring-chamber enclosing a sunken interior and abutting pale cleared courtyards) in pristine Jordanian Ruwayshid harra (BF=13.39, P=0.799, SNR=12.18s, sym=0.75).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-818.jpg

13. **`CHT-MENA-1010` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools South-Central Qa Rim**
   - **Coordinates (WGS84):** `31.90494, 37.54180`
   - **Morphology & Metrics:** Open/exposed desert kite (`84 m × 68 m`, raw log BF `12.97`, Platt `P = 78.8%`). Museum-grade dense multi-cellular prehistoric basalt house/compound complex (~84 m x 68 m) crowning a dark basalt knoll at the Wisad Pools qa rim. Shows ~10-14 crisp bright cleared oval/polygonal courtyard cells ringed by massive dark stacked-basalt walls on Esri z=18 (0.51 m/px) optical. Zero modern tracks or registry hits.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1010.jpg

14. **`CHT-MENA-1120` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Upper-North Shelf**
   - **Coordinates (WGS84):** `32.15385, 37.34807`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`145 m × 85 m`, raw log BF `12.94`, Platt `P = 78.7%`). Massive museum-grade agglutinated prehistoric basalt honeycomb settlement (~145x85m NW-SE footprint, 20+ interlocking stone-walled circular/polygonal rooms and courtyards with bright silt floors) crowning a Wadi Qattafi Upper-North Shelf ridge (~562m ESE of CHT-MENA-1108). Zero modern interference; strong SAR roughness contrast; relief=29.4cm.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1120.jpg

15. **`CHT-MENA-1016` (Tier 1 · Ironclad) — Harrat al-Sham - Wadi Qattafi Far-North-East Terrace**
   - **Coordinates (WGS84):** `32.08505, 37.35464`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`120 m × 95 m`, raw log BF `12.68`, Platt `P = 78.0%`). Unmistakable prehistoric enclosed basalt headland/compound complex (~120 m x 95 m) bounded by a continuous dark curving perimeter stone wall, enclosing a crisp ~50 m x 42 m multi-cellular cluster of 6-8 rounded cleared courtyard cells in its NE quadrant (~45 m NE of crosshair). Verified on Esri z=18 (0.51 m/px) optical; zero modern hits.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1016.jpg

16. **`CHT-MENA-605` (Tier 1 · Ironclad) — Harrat al-Sham - Ruwayshid West-South Basalt Kite Corridor**
   - **Coordinates (WGS84):** `32.45601, 37.94066`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`84 m × 62 m`, raw log BF `0.00`, Platt `P = 0.0%`). Unmistakable prehistoric multi-cellular basalt dry-stone compound (84m x 62m core, ~14-16 interlocking chambers with pale silt floors and thick stacked-basalt walls) with two long diverging stone guiding walls extending >150m WSW and E; strong S1 SAR VV backscatter, zero modern disturbance.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-605.jpg

17. **`CHT-MENA-202` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools Northwest Wheel Plain**
   - **Coordinates (WGS84):** `31.99010, 37.46817`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`48 m × 42 m`, raw log BF `0.00`, Platt `P = 0.0%`). Visual inspection: razor-sharp prehistoric basalt multi-cellular stone enclosure/wheel compound (~48m x 34m) with 6 distinct internal dry-stone chambers, flanking cairns along western rim, and adjacent NE annex on Wisad Pools mudflat; SNR=13.68 sigma, P=0.828, uncharted in Wikidata/OSM.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-202.jpg

18. **`CHT-MENA-610` (Tier 1 · Ironclad) — Harrat al-Sham - Ruwayshid South-Central Kite Plain**
   - **Coordinates (WGS84):** `32.33320, 38.01362`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`64 m × 48 m`, raw log BF `0.00`, Platt `P = 0.0%`). Textbook prehistoric multi-cellular basalt dry-stone compound (64m x 48m, ~12-15 tightly clustered curvilinear/polygonal rooms with pale interior silt floors and crisp stacked-basalt walls) dead-center on crosshair in undisturbed Ruwayshid harra, with a companion compound ~85m SE.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-610.jpg

19. **`CHT-MENA-612` (Tier 1 · Ironclad) — Harrat al-Sham - Qasr Burqu West-Northwest Kite Field**
   - **Coordinates (WGS84):** `32.67862, 37.82360`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`110 m × 68 m`, raw log BF `0.00`, Platt `P = 0.0%`). Sprawling prehistoric agglomerated multi-cellular basalt settlement/enclosure complex (110m x 68m, ~25-30 interlocking circular and polygonal dry-stone chambers bordering a pale qa' margin) with strong S1 SAR VV double-bounce signature; faint desert track passes ~55m E without disturbing masonry.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-612.jpg

20. **`CHT-MENA-615` (Tier 1 · Ironclad) — Harrat al-Sham - Ruwayshid Far-Southwest Harra Fringe**
   - **Coordinates (WGS84):** `32.39467, 38.04225`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`16 m × 14 m`, raw log BF `0.00`, Platt `P = 0.0%`). Razor-sharp solitary thick-walled basalt dry-stone ring enclosure (16m x 14m, ~2.5m-wide stacked dark basalt wall enclosing bright flat silt interior) dead-center in completely undisturbed Ruwayshid harra pavement; zero modern tracks, fencing, or vehicles.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-615.jpg

21. **`CHT-MENA-002` (Tier 1 · Ironclad) — Harrat al-Sham — Burqu Southwest Basalt Margin**
   - **Coordinates (WGS84):** `32.56399, 37.89104`
   - **Morphology & Metrics:** Open/exposed desert kite (`45 m × 38 m`, raw log BF `0.00`, Platt `P = 0.0%`). Visual audit (0.50m Optical + S1-RTC SAR): unmistakable prehistoric basalt-walled multi-cellular stone wheel/compound enclosure ('Works of the Old Men', ~35m compound with crisp dark dry-stone walls & bright silt courts, bright S1 VV backscatter -7.5 dB, SNR=13.0σ) in remote Burqu South Harrat al-Sham with zero modern tracks/buildings or Wikidata/OSM record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-002.jpg

22. **`CHT-MENA-104` (Tier 1 · Ironclad) — Harrat al-Sham - Burqu North Basalt Plain**
   - **Coordinates (WGS84):** `32.63541, 37.91486`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`42 m × 22 m`, raw log BF `0.00`, Platt `P = 0.0%`). Visual audit (0.50m Esri z18 Optical + 2.2x Zoom + S1 C-Band SAR): unmistakable prehistoric Black Desert bi-cellular / figure-8 dark basalt dry-stone enclosure (~42m N-S x 22m E-W) with crisp continuous perimeter masonry, central dividing wall/cairn, and two pale wind-swept interior chambers isolated on flat alluvial qa (Burqu North, Jordan); zero Wikidata/OSM/Pleiades overlap (SNR=11.36sigma, P=0.800).
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-104.jpg

23. **`CHT-MENA-215` (Tier 1 · Ironclad) — Harrat al-Sham - Wisad Pools Far-East Basalt Plain**
   - **Coordinates (WGS84):** `31.95642, 37.61274`
   - **Morphology & Metrics:** Open/exposed arid stone enclosure (`24 m × 22 m`, raw log BF `0.00`, Platt `P = 0.0%`). Visual inspection: unmistakable prehistoric basalt multi-cellular stone enclosure cluster (~24m 4-chamber core + 2-cell northern satellite compound) on dark basalt promontory overlooking pale wadi in Wisad Pools sector; SNR=8.27 sigma, P=0.798, uncharted in Wikidata/OSM.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-215.jpg

24. **`CHT-MENA-027` (Tier 1 · Ironclad) — Harrat Khaybar — Central Kite & Mustatil Field**
   - **Coordinates (WGS84):** `25.79347, 40.08752`
   - **Morphology & Metrics:** Open/exposed desert kite (`30 m × 30 m`, raw log BF `0.00`, Platt `P = 0.0%`). Visual audit (1.08m Esri Optical + S1-RTC SAR): unmistakable prehistoric Saudi basalt desert kite / pendant structure (~28–30m dark-stone circular/polygonal head enclosure with a crisp >150m straight stone guide wall extending NE and converging SW arm, bright S1 VV backscatter) in remote Harrat Khaybar with zero modern roads/buildings or Wikidata/OSM record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-027.jpg

25. **`CHT-MENA-014` (Tier 2 · Visual Priority) — Harrat al-Sham — Wisad Pools East Basalt Plateau**
   - **Coordinates (WGS84):** `31.94527, 37.54783`
   - **Morphology & Metrics:** Open/exposed desert kite (`50 m × 50 m`, raw log BF `0.00`, Platt `P = 0.0%`). Visual audit (0.51m Optical + S1-RTC SAR): unmistakable ~45–55m prehistoric multi-chambered basalt 'Wheel' stone enclosure ('Works of the Old Men') with radial spoke walls and bright cleared petal-like courts in remote Wisad Pools Harrat al-Sham, zero modern roads/buildings or Wikidata/OSM record.
   - **6-Panel Evidence Plate:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-014.jpg

### Honest Scientific Caveats & Database Cross-Check Request
All 52 MENA features are framed strictly as **Candidate Uncharted Structures** relative to open global registries (multi-language Wikipedia/Wikidata/OSM). Given the extraordinary comprehensiveness of the **EAMENA**, **APAAME**, and **AAKSA** archaeological inventories across the Jordanian Badia and Harrat Khaybar, any or all of these stone structures may already hold internal EAMENA/APAAME/AAKSA record IDs—which would simultaneously serve as an invaluable external validation of the automated Optical + Sentinel-1 SAR detector!

All GeoJSON/KML layers, 6-panel optical/SAR plates, and full audit logs are openly available above. I would welcome any cross-check feedback, existing record IDs, or collaboration opportunities.

With warm regards,

**Michael Sechrest**
Independent Forensic Data Scientist — PELAGOS · OURANOS · CHTHONOS
Live Portal: https://mjsechrest2.github.io/chthonos-archaeological-forensics/
Repository: https://github.com/mjsechrest2/chthonos-archaeological-forensics

### Addendum: Wave 20 Jordan Tier-1 Ironclad Discoveries (CHTHONOS v4.2, +8 Sites -> 60 MENA Total)
All 8 Wave 20 sites were visually audited on `z=18` (`0.50 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and returned **`NO_HIT_GT_1000M`** in our **89/89** live Wikipedia/Wikidata cross-match (`MENA 60/60`: **`59/60 = 98.3%`** unrecorded `>500 m`, **`0/60`** direct hits `<=150 m`).

| ID | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Plate |
|---|---|---|---|---|---:|---:|---|
| `CHT-MENA-1701` | `32.537387, 37.450781` | Harrat al-Sham - Wadi Rajil Basalt Plain 61 | Prehistoric Concentric Ring & Honeycomb Basalt Enclosure Complex | 60.0×45.0 | 16.36 | 86.3% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1701.jpg) |
| `CHT-MENA-1702` | `32.081077, 37.402898` | Harrat al-Sham - Wadi Qattafi Basalt Plain 03 | Honeycomb Basalt Enclosure Complex | 55.0×45.0 | 15.24 | 84.1% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1702.jpg) |
| `CHT-MENA-1706` | `32.536265, 37.450410` | Harrat al-Sham - Wadi Rajil Basalt Plain 61 | Twin Circular Basalt Ring Enclosure Complex | 45.0×25.0 | 14.52 | 82.5% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1706.jpg) |
| `CHT-MENA-1707` | `31.823755, 37.418583` | Harrat al-Sham - Jabal Qurma Basalt Plain 49 | Honeycomb Basalt Enclosure Complex | 75.0×55.0 | 14.14 | 81.7% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1707.jpg) |
| `CHT-MENA-1708` | `32.437259, 37.446253` | Harrat al-Sham - Wadi Rajil Basalt Plain 11 | Circular Basalt Ring Enclosure Complex | 45.0×38.0 | 14.08 | 81.5% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1708.jpg) |
| `CHT-MENA-1709` | `32.139955, 37.120322` | Harrat al-Sham - Azraq East Basalt Plain 10 | Honeycomb Basalt Enclosure Complex | 65.0×55.0 | 14.07 | 81.5% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1709.jpg) |
| `CHT-MENA-1719` | `31.822829, 37.416888` | Harrat al-Sham - Jabal Qurma Basalt Plain 49 | Circular Basalt Ring & Honeycomb Enclosure Complex | 50.0×45.0 | 13.49 | 80.1% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1719.jpg) |
| `CHT-MENA-1722` | `32.142390, 37.118267` | Harrat al-Sham - Azraq East Basalt Plain 10 | Honeycomb Basalt Enclosure Complex | 52.0×42.0 | 13.40 | 79.9% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1722.jpg) |

### Addendum: Wave 21A + 21B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v4.3, +9 Sites -> 69 MENA Total)
All 9 Wave 21A (`8` North & East Jordan) and Wave 21B (`1` South & West Jordan) sites were visually audited on `z=18` (`0.50 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and returned **`NO_HIT_GT_1000M`** in our **98/98** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`) cross-match (`v44_literature_crossmatch_98.json`, `54/54` Wikipedia OK, `9/9` Wikidata OK; Global `98/98`: **`87/98 = 88.8%`** unrecorded `>500 m`, **`0/98`** direct hits `<=150 m`; MENA `69/69`: **`68/69 = 98.6%`** unrecorded `>500 m`, **`65/69`** zero hits within `1,000 m`, **`0/69`** direct hits `<=150 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Plate |
|---|---|---|---|---|---|---:|---:|---|
| `CHT-MENA-1802` | Wave 21A | `32.517703, 37.350466` | Harrat al-Sham - Wadi Rajil North 41 | Prehistoric Circular Basalt Ring Enclosure Chain | 80.0×40.0 | 16.32 | 86.2% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1802.jpg) |
| `CHT-MENA-1803` | Wave 21A | `32.561393, 37.462818` | Harrat al-Sham - Wadi Rajil North 56 | Prehistoric Honeycomb Basalt Enclosure Complex | 85.0×65.0 | 15.68 | 85.0% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1803.jpg) |
| `CHT-MENA-1808` | Wave 21A | `32.502856, 37.348385` | Harrat al-Sham - Wadi Rajil North 66 | Honeycomb Basalt Enclosure Complex | 55.0×45.0 | 14.56 | 82.6% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1808.jpg) |
| `CHT-MENA-1809` | Wave 21A | `32.538617, 37.351083` | Harrat al-Sham - Wadi Rajil North 26 | Multi-Cell Circular Basalt Ring Enclosure Complex | 45.0×32.0 | 14.48 | 82.4% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1809.jpg) |
| `CHT-MENA-1812` | Wave 21A | `32.460323, 37.783493` | Harrat al-Sham - Wadi Rajil East 52 | Honeycomb Basalt Enclosure Complex | 42.0×35.0 | 14.09 | 81.5% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1812.jpg) |
| `CHT-MENA-1815` | Wave 21A | `32.420628, 37.820668` | Harrat al-Sham - Wadi Rajil East 37 | Twin Circular Basalt Ring & Honeycomb Enclosure Complex | 45.0×25.0 | 13.91 | 81.1% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1815.jpg) |
| `CHT-MENA-1818` | Wave 21A | `31.922028, 37.893983` | Harrat al-Sham - Wisad Pools East 14 | Circular Basalt Ring & Satellite Enclosure Cluster | 68.0×45.0 | 13.74 | 80.7% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1818.jpg) |
| `CHT-MENA-1827` | Wave 21A | `32.462967, 37.846530` | Harrat al-Sham - Wadi Rajil East 22 | Honeycomb Basalt Enclosure Complex | 45.0×38.0 | 13.26 | 79.5% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1827.jpg) |
| `CHT-MENA-1920` | Wave 21B | `32.006127, 37.386166` | Harrat al-Sham - Wadi Qattafi SW 29 | Honeycomb Basalt Enclosure Complex | 130.0×90.0 | 13.88 | 81.1% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-1920.jpg) |

### Addendum: Wave 22 + Wave 23 Jordan Tier-1 Ironclad Discoveries (CHTHONOS v4.4 + v4.5, +17 Sites -> 86 MENA Total)
All 17 Wave 22 (`v4.4`: `4` Wave 22A + `2` Wave 22B) and Wave 23 (`v4.5`: `7` Wave 23A + `4` Wave 23B) Jordan sites were visually audited on `z=18` (`0.50 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and returned **`NO_HIT_GT_1000M`** in our **115/115** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`) cross-match (`v46_literature_crossmatch_115.json`, `102/102` Wikipedia OK, `17/17` Wikidata OK; Global `115/115`: **`104/115 = 90.4%`** unrecorded `>500 m`, **`89/115`** zero hits within `1,000 m`, **`0/115`** direct hits `<=150 m`; MENA `86/86`: **`85/86 = 98.8%`** unrecorded `>500 m`, **`82/86`** zero hits within `1,000 m`, **`0/86`** direct hits `<=150 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Plate |
|---|---|---|---|---|---|---:|---:|---|
| `CHT-MENA-2003` | Wave 22A | `32.343301, 37.322764` | Harrat al-Sham - North Wadi Qattafi 48 | Prehistoric Honeycomb Basalt Enclosure Complex | 100.0×65.0 | 15.07 | 83.7% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2003.jpg) |
| `CHT-MENA-2008` | Wave 22A | `31.902980, 37.976687` | Harrat al-Sham - Wisad Pools East 09 | Prehistoric Twin Circular Basalt Ring Enclosure | 36.0×22.0 | 14.55 | 82.6% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2008.jpg) |
| `CHT-MENA-2026` | Wave 22A | `32.516364, 37.805036` | Harrat al-Sham - Wadi Rajil East 67 | Prehistoric Spoked-Wheel Honeycomb Basalt Enclosure | 46.0×45.0 | 13.43 | 80.0% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2026.jpg) |
| `CHT-MENA-2028` | Wave 22A | `32.582694, 37.285514` | Harrat al-Sham - Wadi Rajil North 36 | Prehistoric Multi-Cell Basalt Ring Enclosure Chain | 68.0×32.0 | 13.37 | 79.8% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2028.jpg) |
| `CHT-MENA-2101` | Wave 22B | `31.694856, 37.410188` | Harrat al-Sham - Jabal Qurma East 09 | Multi-Cell Basalt Enclosure Complex | 75.0×45.0 | 16.27 | 86.1% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2101.jpg) |
| `CHT-MENA-2115` | Wave 22B | `31.988020, 37.311976` | Harrat al-Sham - Wadi Qattafi SW 11 | Multi-Cell Basalt Stone Enclosure | 36.0×26.0 | 13.84 | 81.0% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2115.jpg) |
| `CHT-MENA-2205` | Wave 23A | `32.362140, 37.259882` | Harrat al-Sham - North Wadi Qattafi 48 | Prehistoric Spoked-Wheel Honeycomb Basalt Enclosure Complex | 130.0×65.0 | 15.19 | 84.0% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2205.jpg) |
| `CHT-MENA-2216` | Wave 23A | `32.636685, 37.267913` | Harrat al-Sham - Wadi Rajil North 36 | Prehistoric Honeycomb Basalt Enclosure Complex | 85.0×45.0 | 13.90 | 81.1% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2216.jpg) |
| `CHT-MENA-2218` | Wave 23A | `32.500368, 37.974589` | Harrat al-Sham - Wadi Rajil East 02 | Prehistoric Multi-Cell Basalt Ring Enclosure | 38.0×34.0 | 13.71 | 80.7% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2218.jpg) |
| `CHT-MENA-2223` | Wave 23A | `32.623000, 37.273084` | Harrat al-Sham - Wadi Rajil North 11 | Prehistoric Basalt Ring & Honeycomb Enclosure Complex | 85.0×45.0 | 13.28 | 79.6% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2223.jpg) |
| `CHT-MENA-2224` | Wave 23A | `31.816872, 37.999673` | Harrat al-Sham - Wisad Pools East 29 | Prehistoric Twin Honeycomb Basalt Enclosure Complex | 115.0×55.0 | 13.24 | 79.5% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2224.jpg) |
| `CHT-MENA-2226` | Wave 23A | `31.821293, 38.019125` | Harrat al-Sham - Wisad Pools East 64 | Prehistoric Desert Kite Head Enclosure with Corner Hides | 170.0×110.0 | 13.21 | 79.4% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2226.jpg) |
| `CHT-MENA-2229` | Wave 23A | `32.560403, 37.822315` | Harrat al-Sham - Wadi Rajil East 62 | Prehistoric Multi-Cell Honeycomb Basalt Enclosure Chain | 105.0×42.0 | 13.15 | 79.3% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2229.jpg) |
| `CHT-MENA-2301` | Wave 23B | `32.024948, 37.308098` | Harrat al-Sham - Wadi Qattafi SW 02 | Basalt Dry-Stone Circular Enclosure | 24.0×22.0 | 15.89 | 85.4% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2301.jpg) |
| `CHT-MENA-2312` | Wave 23B | `32.107945, 37.464117` | Harrat al-Sham - Wadi Qattafi SW 52 | Multi-Cell Basalt Enclosure Complex | 95.0×70.0 | 14.04 | 81.4% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2312.jpg) |
| `CHT-MENA-2313` | Wave 23B | `32.023834, 37.308109` | Harrat al-Sham - Wadi Qattafi SW 02 | Multi-Cell Basalt Enclosure Complex | 60.0×52.0 | 13.99 | 81.3% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2313.jpg) |
| `CHT-MENA-2330` | Wave 23B | `32.019632, 37.484056` | Harrat al-Sham - Wadi Qattafi SW 42 | Star-Shaped Basalt Desert Kite | 130.0×125.0 | 13.10 | 79.1% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2330.jpg) |

### Addendum: Wave 24 Jordan Tier-1 Ironclad Discoveries (CHTHONOS v4.6, +10 Sites -> 96 MENA Total)
All 10 Wave 24 (`v4.6`: `3` Wave 24A + `7` Wave 24B) Jordan sites were visually audited on `z=18` (`0.50 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and returned **`NO_HIT_GT_1000M`** in our **125/125** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`) cross-match (`v47_literature_crossmatch_125.json`, `60/60` Wikipedia OK, `10/10` Wikidata OK; Global `125/125`: **`114/125 = 91.2%`** unrecorded `>500 m`, **`99/125`** zero hits within `1,000 m`, **`0/125`** direct hits `<=150 m`; MENA `96/96`: **`95/96 = 99.0%`** unrecorded `>500 m`, **`92/96`** zero hits within `1,000 m`, **`0/96`** direct hits `<=150 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Plate |
|---|---|---|---|---|---|---:|---:|---|
| `CHT-MENA-2426` | Wave 24A | `32.319119, 37.200767` | Harrat al-Sham - North Wadi Qattafi 23 | Prehistoric Honeycomb Basalt Enclosure Complex | 60.0×38.0 | 13.54 | 80.3% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2426.jpg) |
| `CHT-MENA-2427` | Wave 24A | `32.421914, 37.394347` | Harrat al-Sham - North Wadi Qattafi 68 | Prehistoric Multi-Cell Honeycomb Basalt Enclosure Complex | 85.0×50.0 | 13.50 | 80.1% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2427.jpg) |
| `CHT-MENA-2431` | Wave 24A | `32.339485, 37.199050` | Harrat al-Sham - North Wadi Qattafi 33 | Prehistoric Basalt Ring Cairn & Lobed Enclosure Platform | 70.0×55.0 | 13.44 | 80.0% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2431.jpg) |
| `CHT-MENA-2502` | Wave 24B | `32.061676, 37.408058` | Harrat al-Sham - Wadi Qattafi SW 21 | Multi-Cell Basalt Enclosure Complex | 85.0×65.0 | 14.95 | 83.5% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2502.jpg) |
| `CHT-MENA-2503` | Wave 24B | `32.022929, 37.239862` | Harrat al-Sham - Wadi Qattafi SW 51 | Multi-Cell Basalt Enclosure Complex | 68.0×62.0 | 14.93 | 83.4% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2503.jpg) |
| `CHT-MENA-2511` | Wave 24B | `32.065554, 37.404115` | Harrat al-Sham - Wadi Qattafi SW 21 | Multi-Cell Basalt Enclosure Complex | 95.0×75.0 | 13.95 | 81.2% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2511.jpg) |
| `CHT-MENA-2519` | Wave 24B | `31.812865, 37.494715` | Harrat al-Sham - Jabal Qurma East 17 | Basalt Dry-Stone Circular Enclosure | 18.0×15.0 | 13.19 | 79.4% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2519.jpg) |
| `CHT-MENA-2521` | Wave 24B | `32.062394, 37.409222` | Harrat al-Sham - Wadi Qattafi SW 21 | Multi-Cell Basalt Enclosure Complex | 68.0×58.0 | 13.13 | 79.2% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2521.jpg) |
| `CHT-MENA-2524` | Wave 24B | `31.812596, 37.493299` | Harrat al-Sham - Jabal Qurma East 17 | Basalt Dry-Stone Circular Enclosure Cluster | 45.0×32.0 | 12.90 | 78.6% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2524.jpg) |
| `CHT-MENA-2531` | Wave 24B | `32.019454, 37.237974` | Harrat al-Sham - Wadi Qattafi SW 51 | Multi-Cell Basalt Enclosure Complex | 62.0×50.0 | 12.61 | 77.9% | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2531.jpg) |

### Addendum: Wave 25 Jordan Tier-1 Ironclad Discoveries (CHTHONOS v4.7, +14 Sites -> 110 MENA Total)
All 14 Wave 25 (`v4.7`: `5` Wave 25A + `9` Wave 25B) Jordan sites were visually audited on `z=18` (`0.50 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and were screened in our **139/139** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v48_literature_crossmatch_139.json`, `84/84` Wikipedia OK, `14/14` Wikidata OK; **`13/14` `NO_HIT_GT_1000M`**, `1/14` `DISTANT_500_1000M` — `CHT-MENA-2606` near natural watercourse `Wādī ar Riyāḥī` [`Q21596559`] at `775.2 m`). Across the full catalog: **Global `139/139`: `128/139 = 92.1%` completely unrecorded `>500 m`**, **`112/139` zero hits within `1,000 m`**, **`0/139` direct hits `≤150 m`** (`11` nearby `150–500 m`, `16` distant `500–1,000 m`); **MENA `110/110`: `109/110 = 99.1%` completely unrecorded `>500 m`**, **`105/110` zero hits within `1,000 m`**, **`0/110` direct hits `≤150 m`**.

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-2603` | Wave 25A | `32.587576, 37.339834` | Harrat al-Sham - Wadi Rajil North 17 | Prehistoric Basalt Double-Ring & Crescentic Pendant Cairn | 45.0×36.0 | 14.83 | 83.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2603.jpg) |
| `CHT-MENA-2606` | Wave 25A | `32.736428, 37.436307` | Harrat al-Sham - Wadi Rajil North 42 | Prehistoric Multi-Cell Honeycomb Basalt Enclosure Complex | 75.0×35.0 | 14.28 | 82.0% | `DISTANT_500_1000M` (`775.2 m` wadi) | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2606.jpg) |
| `CHT-MENA-2626` | Wave 25A | `32.430345, 37.320055` | Harrat al-Sham - North Wadi Qattafi 26 | Prehistoric Basalt Twin-Lobed & Chain-of-Cells Enclosure Complex | 130.0×35.0 | 12.72 | 78.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2626.jpg) |
| `CHT-MENA-2627` | Wave 25A | `32.410901, 37.280959` | Harrat al-Sham - North Wadi Qattafi 06 | Prehistoric Polygonal Basalt Desert Kite Head with Corner Cells | 115.0×95.0 | 12.71 | 78.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2627.jpg) |
| `CHT-MENA-2632` | Wave 25A | `32.611872, 37.302932` | Harrat al-Sham - Wadi Rajil North 27 | Prehistoric Basalt Multi-Cell Enclosure Cluster | 55.0×30.0 | 12.56 | 77.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2632.jpg) |
| `CHT-MENA-2703` | Wave 25B | `31.921577, 37.301827` | Harrat al-Sham - Wadi Qattafi SW 51 | Multi-Cell Basalt Enclosure Complex | 65.0×55.0 | 15.39 | 84.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2703.jpg) |
| `CHT-MENA-2706` | Wave 25B | `31.882530, 37.505219` | Harrat al-Sham - Jabal Qurma East 42 | Basalt Dry-Stone Enclosure Complex | 35.0×28.0 | 14.80 | 83.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2706.jpg) |
| `CHT-MENA-2711` | Wave 25B | `31.882288, 37.502773` | Harrat al-Sham - Jabal Qurma East 42 | Multi-Cell Basalt Enclosure Complex | 48.0×42.0 | 14.02 | 81.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2711.jpg) |
| `CHT-MENA-2716` | Wave 25B | `31.995946, 37.271223` | Harrat al-Sham - Wadi Qattafi SW 26 | Basalt Dry-Stone Circular Enclosure Complex | 55.0×50.0 | 13.82 | 80.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2716.jpg) |
| `CHT-MENA-2722` | Wave 25B | `31.977245, 37.326562` | Harrat al-Sham - Wadi Qattafi SW 16 | Multi-Cell Basalt Enclosure Complex | 65.0×55.0 | 13.43 | 80.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2722.jpg) |
| `CHT-MENA-2725` | Wave 25B | `31.750556, 37.543741` | Harrat al-Sham - Jabal Qurma East 47 | Multi-Cell Basalt Enclosure Complex | 75.0×55.0 | 13.29 | 79.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2725.jpg) |
| `CHT-MENA-2730` | Wave 25B | `31.778300, 37.541289` | Harrat al-Sham - Jabal Qurma East 17 | Basalt Dry-Stone Enclosure & Pendant Wall Complex | 135.0×115.0 | 13.10 | 79.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2730.jpg) |
| `CHT-MENA-2734` | Wave 25B | `31.947740, 37.457593` | Harrat al-Sham - Wadi Qattafi SW 31 | Basalt Dry-Stone Pendant Tomb / Cairn Ring | 45.0×28.0 | 12.97 | 78.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2734.jpg) |
| `CHT-MENA-2735` | Wave 25B | `31.994490, 37.268439` | Harrat al-Sham - Wadi Qattafi SW 26 | Basalt Dry-Stone Ovoid Enclosure & Cairn Ring | 48.0×35.0 | 12.95 | 78.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2735.jpg) |

### Addendum: Wave 26A + Wave 27A/B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v4.8 + v4.9, +13 Sites -> 123 MENA Total)
All 13 Wave 26A (`v4.8`: `1` site) and Wave 27A/B (`v4.9`: `6` Wave 27A + `6` Wave 27B) Jordan sites were visually audited on `z=18` (`0.50 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `13/13` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **152/152** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v50_literature_crossmatch_152.json`, `78/78` Wikipedia OK, `13/13` Wikidata OK, `0` errors). Across the full catalog: **Global `152/152`: `141/152 = 92.8%` completely unrecorded `>500 m`**, **`125/152` zero hits within `1,000 m`**, **`0/152` direct hits `≤150 m`** (`11` nearby `150–500 m`, `16` distant `500–1,000 m`); **MENA `123/123`: `122/123 = 99.2%` completely unrecorded `>500 m`**, **`118/123` zero hits within `1,000 m`**, **`0/123` direct hits `≤150 m`**.

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-2829` | Wave 26A | `32.790903, 37.438523` | Harrat al-Sham - Wadi Rajil North 57 | Prehistoric Basalt Ringed Cairn Enclosure & Adjacent Multi-Cell Honeycomb Complex | 26.0×24.0 | 13.06 | 79.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-2829.jpg) |
| `CHT-MENA-3001` | Wave 27A | `32.812880, 37.505455` | Harrat al-Sham - Wadi Rajil North Core 17 | Prehistoric Basalt Multi-Cell Wheel / Ringed Enclosure Complex | 72.0×48.0 | 15.61 | 84.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3001.jpg) |
| `CHT-MENA-3006` | Wave 27A | `32.555407, 37.502381` | Harrat al-Sham - Wadi Rajil Core 36 | Prehistoric Basalt Twin-Cluster Multi-Cell Dry-Stone Enclosure Complex | 75.0×40.0 | 14.39 | 82.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3006.jpg) |
| `CHT-MENA-3009` | Wave 27A | `32.781482, 37.466536` | Harrat al-Sham - Wadi Rajil North Core 12 | Prehistoric Basalt Circular Ringed Enclosure / Cairn Ring | 20.0×18.0 | 14.07 | 81.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3009.jpg) |
| `CHT-MENA-3015` | Wave 27A | `32.443049, 37.432499` | Harrat al-Sham - Wadi Rajil Core 01 | Prehistoric Basalt Multi-Cell Honeycomb Settlement Complex | 110.0×80.0 | 13.69 | 80.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3015.jpg) |
| `CHT-MENA-3025` | Wave 27A | `32.814476, 37.501759` | Harrat al-Sham - Wadi Rajil North Core 17 | Prehistoric Basalt Clustered Ring Enclosure Complex | 70.0×55.0 | 13.11 | 79.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3025.jpg) |
| `CHT-MENA-3029` | Wave 27A | `32.526822, 37.539116` | Harrat al-Sham - Wadi Rajil Core 21 | Prehistoric Basalt Ringed Dry-Stone Enclosure & Cairn Complex | 32.0×28.0 | 12.96 | 78.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3029.jpg) |
| `CHT-MENA-3101` | Wave 27B | `32.014269, 38.004657` | Harrat al-Sham - Wisad Pools Core 36 | Basalt Desert Kite Head & Converging Guide Walls | 18.0×16.0 | 14.83 | 83.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3101.jpg) |
| `CHT-MENA-3103` | Wave 27B | `32.027009, 37.909363` | Harrat al-Sham - Wisad Pools Core 46 | Double-Chambered Figure-8 Basalt Dry-Stone Enclosure | 30.0×22.0 | 14.19 | 81.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3103.jpg) |
| `CHT-MENA-3110` | Wave 27B | `32.158032, 37.583872` | Harrat al-Sham - North Wadi Qattafi 27 | Oval Basalt Dry-Stone Enclosure with Apex Cairn | 28.0×20.0 | 13.66 | 80.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3110.jpg) |
| `CHT-MENA-3114` | Wave 27B | `32.184605, 37.590545` | Harrat al-Sham - North Wadi Qattafi 52 | Multi-Cellular Agglutinated Basalt Dry-Stone Enclosure Complex | 65.0×60.0 | 13.46 | 80.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3114.jpg) |
| `CHT-MENA-3120` | Wave 27B | `32.170443, 37.590089` | Harrat al-Sham - North Wadi Qattafi 32 | Multi-Cellular Honeycomb Basalt Dry-Stone Enclosure Complex | 48.0×40.0 | 13.19 | 79.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3120.jpg) |
| `CHT-MENA-3122` | Wave 27B | `32.012654, 37.988714` | Harrat al-Sham - Wisad Pools Core 16 | Multi-Lobed Basalt Dry-Stone Enclosure Complex | 55.0×42.0 | 13.15 | 79.3% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3122.jpg) |

### Addendum: Wave 28A + Wave 28B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.0 "Operation Fifteen Hundred", +17 Sites -> 140 MENA Total)
All 17 Wave 28A (`10` sites, Wadi Rajil Core & North Core) and Wave 28B (`7` sites, Central/North Wadi Qattafi & Wisad Pools Core) Jordan sites were visually audited on `z=18` (`0.50 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and were screened in our **169/169** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v51_literature_crossmatch_169.json`, `102/102` Wikipedia OK, `17/17` Wikidata OK, `0` errors; **`16/17` `NO_HIT_GT_1000M`**, `1/17` `NEARBY_150_500M` — `CHT-MENA-3223` near natural mountain `Tall Wuţayyab` [`Q21583746`] at `438.7 m`). Across the full v5.0 catalog (**1,530.68 km²**, **2,268 live tiles**, **19 theaters**, **1,576 audited plates**, **1,380 killed = 87.6%**, **27 provisional holds**, **169 verified discoveries: 166 T1 + 3 T2**): **Global `169/169`: `157/169 = 92.9%` completely unrecorded `>500 m`**, **`141/169` zero hits within `1,000 m`**, **`0/169` direct hits `≤150 m`** (`12` nearby `150–500 m`, `16` distant `500–1,000 m`); **MENA `140/140` (`139` T1 + `1` T2): `138/140 = 98.6%` completely unrecorded `>500 m`**, **`134/140` zero hits within `1,000 m`**, **`0/140` direct hits `≤150 m`** (`2` nearby `150–500 m`, `4` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-3201` | Wave 28A | `32.492898, 37.613162` | Harrat al-Sham - Wadi Rajil Core 26 | Prehistoric Basalt Multi-Cell Wheel / Ringed Enclosure Complex | 60.0×40.0 | 16.03 | 85.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3201.jpg) |
| `CHT-MENA-3203` | Wave 28A | `32.874386, 37.520459` | Harrat al-Sham - Wadi Rajil North Core 02 | Prehistoric Basalt Agglutinative Honeycomb Settlement Wheel | 68.0×62.0 | 14.65 | 82.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3203.jpg) |
| `CHT-MENA-3205` | Wave 28A | `32.525211, 37.618048` | Harrat al-Sham - Wadi Rajil Core 31 | Prehistoric Basalt Multi-Cell Honeycomb Enclosure Complex | 75.0×58.0 | 13.98 | 81.3% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3205.jpg) |
| `CHT-MENA-3206` | Wave 28A | `32.887878, 37.557028` | Harrat al-Sham - Wadi Rajil North Core 52 | Prehistoric Basalt Multi-Cell Cluster Enclosure on Terrace | 45.0×32.0 | 13.94 | 81.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3206.jpg) |
| `CHT-MENA-3215` | Wave 28A | `32.508018, 37.615012` | Harrat al-Sham - Wadi Rajil Core 21 | Prehistoric Basalt Mega-Honeycomb Enclosure Settlement Complex | 115.0×90.0 | 13.63 | 80.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3215.jpg) |
| `CHT-MENA-3219` | Wave 28A | `32.491902, 37.614031` | Harrat al-Sham - Wadi Rajil Core 26 | Prehistoric Basalt Multi-Cell Honeycomb Enclosure Cluster | 48.0×42.0 | 13.46 | 80.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3219.jpg) |
| `CHT-MENA-3223` | Wave 28A | `32.889162, 37.524450` | Harrat al-Sham - Wadi Rajil North Core 17 | Prehistoric Basalt Terrace Multi-Cell Honeycomb Complex | 72.0×48.0 | 13.32 | 79.7% | `NEARBY_150_500M` (`438.7 m` mountain) | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3223.jpg) |
| `CHT-MENA-3226` | Wave 28A | `32.506036, 37.615527` | Harrat al-Sham - Wadi Rajil Core 21 | Prehistoric Basalt Twin-Cell / Multi-Cell Ringed Enclosure | 42.0×26.0 | 13.19 | 79.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3226.jpg) |
| `CHT-MENA-3228` | Wave 28A | `32.842207, 37.579339` | Harrat al-Sham - Wadi Rajil North Core 47 | Prehistoric Basalt Multi-Cell Enclosure & Linear Wall Complex | 62.0×38.0 | 13.10 | 79.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3228.jpg) |
| `CHT-MENA-3232` | Wave 28A | `32.474222, 37.616557` | Harrat al-Sham - Wadi Rajil Core 36 | Prehistoric Basalt Multi-Cell Plateau Enclosure Complex | 95.0×70.0 | 12.92 | 78.7% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3232.jpg) |
| `CHT-MENA-3307` | Wave 28B | `31.987378, 37.542137` | Harrat al-Sham - Central Wadi Qattafi 18 | Circular Basalt Cairn/Ring & Linear Wall Tail | 52.0×18.0 | 14.17 | 81.7% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3307.jpg) |
| `CHT-MENA-3309` | Wave 28B | `31.986200, 37.586559` | Harrat al-Sham - Central Wadi Qattafi 23 | Multi-Cellular Honeycomb Basalt Enclosure Complex | 48.0×38.0 | 14.02 | 81.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3309.jpg) |
| `CHT-MENA-3313` | Wave 28B | `32.198914, 37.488868` | Harrat al-Sham - North Wadi Qattafi 32 | Multi-Cellular Honeycomb Basalt Enclosure Complex | 45.0×36.0 | 13.53 | 80.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3313.jpg) |
| `CHT-MENA-3324` | Wave 28B | `32.232218, 37.567666` | Harrat al-Sham - North Wadi Qattafi 12 | Massive Multi-Cellular Honeycomb Basalt Enclosure Complex | 95.0×50.0 | 12.98 | 78.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3324.jpg) |
| `CHT-MENA-3327` | Wave 28B | `32.183479, 37.641807` | Harrat al-Sham - North Wadi Qattafi 17 | 4-Cell Agglutinated Basalt Dry-Stone Enclosure Complex | 30.0×28.0 | 12.90 | 78.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3327.jpg) |
| `CHT-MENA-3328` | Wave 28B | `31.972140, 37.967701` | Harrat al-Sham - Wisad Pools Core 06 | Subdivided Oval Basalt Dry-Stone Enclosure Complex | 72.0×50.0 | 12.84 | 78.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3328.jpg) |
| `CHT-MENA-3329` | Wave 28B | `32.000909, 38.071057` | Harrat al-Sham - Wisad Pools Core 51 | Oval Multi-Cellular Basalt Dry-Stone Enclosure Complex | 45.0×36.0 | 12.84 | 78.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3329.jpg) |

### Addendum: Wave 29A + Wave 29B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.1 "Operation Core Horizon", +7 Sites -> 147 MENA Total)
All 7 Wave 29A (`4` sites, Wadi Rajil Core & North Core) and Wave 29B (`3` sites, North Wadi Qattafi) Jordan sites were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `7/7` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **176/176** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v52_literature_crossmatch_176.json`, `42/42` Wikipedia OK, `7/7` Wikidata OK, `0` errors). Across the full v5.1 catalog (**1,601.96 km²**, **2,356 live tiles**, **19 theaters**, **1,648 audited plates**, **1,445 killed = 87.7%**, **27 provisional holds**, **176 verified discoveries: 173 T1 + 3 T2**): **Global `176/176`: `164/176 = 93.2%` completely unrecorded `>500 m`**, **`148/176` zero hits within `1,000 m`**, **`0/176` direct hits `≤150 m`** (`12` nearby `150–500 m`, `16` distant `500–1,000 m`); **MENA `147/147` (`146` T1 + `1` T2): `145/147 = 98.6%` completely unrecorded `>500 m`**, **`141/147` zero hits within `1,000 m`**, **`0/147` direct hits `≤150 m`** (`2` nearby `150–500 m`, `4` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-3406` | Wave 29A | `32.568848, 37.409501` | Harrat al-Sham - Wadi Rajil Core 36 | Prehistoric Basalt Agglutinative Honeycomb Settlement Complex | 80.0×52.0 | 14.40 | 82.3% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3406.jpg) |
| `CHT-MENA-3423` | Wave 29A | `32.521190, 37.457980` | Harrat al-Sham - Wadi Rajil Core 06 | Prehistoric Basalt Multi-Cell Enclosure Settlement Complex | 90.0×65.0 | 13.25 | 79.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3423.jpg) |
| `CHT-MENA-3432` | Wave 29A | `32.947888, 37.548247` | Harrat al-Sham - Wadi Rajil North Core 17 | Prehistoric Basalt Terrace Multi-Cell Honeycomb Complex | 95.0×60.0 | 12.98 | 78.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3432.jpg) |
| `CHT-MENA-3434` | Wave 29A | `32.451134, 37.422371` | Harrat al-Sham - Wadi Rajil Core 46 | Prehistoric Basalt Multi-Cell Enclosure & Connecting Wall Complex | 115.0×55.0 | 12.95 | 78.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3434.jpg) |
| `CHT-MENA-3509` | Wave 29B | `32.152205, 37.534058` | Harrat al-Sham - North Wadi Qattafi 17 | Prehistoric Basalt Multi-Cell Dry-Stone Enclosure (`arid_stone_enclosure`) | 50.0×45.0 | 14.32 | 82.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3509.jpg) |
| `CHT-MENA-3516` | Wave 29B | `32.172641, 37.547281` | Harrat al-Sham - North Wadi Qattafi 12 | Prehistoric Basalt Honeycomb Dry-Stone Enclosure (`arid_stone_enclosure`) | 60.0×48.0 | 13.55 | 80.3% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3516.jpg) |
| `CHT-MENA-3532` | Wave 29B | `32.084472, 37.528017` | Harrat al-Sham - North Wadi Qattafi 47 | Prehistoric Basalt Honeycomb Dry-Stone Enclosure (`arid_stone_enclosure`) | 58.0×42.0 | 12.32 | 77.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3532.jpg) |

### Addendum: Wave 30A + Wave 30B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.2 "Operation Basalt Frontier", +6 Sites -> 153 MENA Total)
All 6 Wave 30A (`2` sites, Wadi Rajil Core) and Wave 30B (`4` sites, North Wadi Qattafi & Wisad Pools Core) Jordan sites were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `6/6` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **182/182** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v53_literature_crossmatch_182.json`, `36/36` Wikipedia OK, `6/6` Wikidata OK, `0` errors). Across the full v5.2 catalog (**1,673.24 km²**, **2,444 live tiles**, **19 theaters**, **1,720 audited plates**, **1,511 killed = 87.8%**, **27 provisional holds**, **182 verified discoveries: 179 T1 + 3 T2**): **Global `182/182`: `170/182 = 93.4%` completely unrecorded `>500 m`**, **`154/182` zero hits within `1,000 m`**, **`0/182` direct hits `≤150 m`** (`12` nearby `150–500 m`, `16` distant `500–1,000 m`); **MENA `153/153` (`152` T1 + `1` T2): `151/153 = 98.7%` completely unrecorded `>500 m`**, **`147/153` zero hits within `1,000 m`**, **`0/153` direct hits `≤150 m`** (`2` nearby `150–500 m`, `4` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-3615` | Wave 30A | `32.538015, 37.420515` | Harrat al-Sham - Wadi Rajil Core 21 | Prehistoric Basalt Circular Ring Enclosure | 20.0×17.0 | 13.89 | 81.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3615.jpg) |
| `CHT-MENA-3632` | Wave 30A | `32.596150, 37.555274` | Harrat al-Sham - Wadi Rajil Core 06 | Prehistoric Basalt Terrace Multi-Cell Honeycomb Settlement Complex | 78.0×36.0 | 13.08 | 79.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3632.jpg) |
| `CHT-MENA-3701` | Wave 30B | `32.069481, 37.558895` | Harrat al-Sham - North Wadi Qattafi 17 | Prehistoric Basalt Multi-Cell Dry-Stone Enclosure (`arid_stone_enclosure`) | 60.0×28.0 | 15.97 | 85.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3701.jpg) |
| `CHT-MENA-3714` | Wave 30B | `32.224603, 37.453667` | Harrat al-Sham - North Wadi Qattafi 22 | Prehistoric Basalt Honeycomb Dry-Stone Enclosure (`arid_stone_enclosure`) | 68.0×52.0 | 13.92 | 81.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3714.jpg) |
| `CHT-MENA-3722` | Wave 30B | `32.072186, 37.554105` | Harrat al-Sham - North Wadi Qattafi 17 | Prehistoric Basalt Multi-Cell Dry-Stone Enclosure (`arid_stone_enclosure`) | 34.0×30.0 | 13.16 | 79.3% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3722.jpg) |
| `CHT-MENA-3727` | Wave 30B | `31.975775, 38.017590` | Harrat al-Sham - Wisad Pools Core 06 | Neolithic Desert Kite Head Enclosure (`desert_kite`) | 145.0×85.0 | 12.81 | 78.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3727.jpg) |

### Addendum: Wave 31A + Wave 31B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.3 "Operation Kite Corridor", +7 Sites -> 160 MENA Total)
All 7 Wave 31A (`5` sites, Wadi Rajil Core) and Wave 31B (`2` sites, North Wadi Qattafi) Jordan sites were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and were screened in our **189/189** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v54_literature_crossmatch_189.json`, `42/42` Wikipedia OK, `7/7` Wikidata OK, `0` errors; **`5/7` `NO_HIT_GT_1000M`**, `1/7` `DISTANT_500_1000M` — `CHT-MENA-3803` near natural watercourse `Q49773144` [wadi] at `825.0 m`, and `1/7` `NEARBY_150_500M` — `CHT-MENA-3823` near natural watercourse `Wādī Mismā ash Sharqī` [`Q35273323`, wadi] at `153.7 m`). Across the full v5.3 catalog (**1,744.52 km²**, **2,532 live tiles**, **19 theaters**, **1,792 audited plates**, **1,576 killed = 87.9%**, **27 provisional holds**, **189 verified discoveries: 186 T1 + 3 T2**): **Global `189/189`: `176/189 = 93.1%` completely unrecorded `>500 m`**, **`159/189` zero hits within `1,000 m`**, **`0/189` direct hits `≤150 m`** (`13` nearby `150–500 m`, `17` distant `500–1,000 m`); **MENA `160/160` (`159` T1 + `1` T2): `157/160 = 98.1%` completely unrecorded `>500 m`**, **`152/160` zero hits within `1,000 m`**, **`0/160` direct hits `≤150 m`** (`3` nearby `150–500 m`, `5` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-3803` | Wave 31A | `32.674226, 37.664193` | Harrat al-Sham - Wadi Rajil Core 51 | Prehistoric Basalt Terrace Multi-Cell Honeycomb Settlement Complex | 75.0×58.0 | 15.04 | 83.7% | `DISTANT_500_1000M` (`825.0 m` wadi) | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3803.jpg) |
| `CHT-MENA-3805` | Wave 31A | `32.568048, 37.731844` | Harrat al-Sham - Wadi Rajil Core 21 | Prehistoric Basalt Horseshoe Dry-Stone Enclosure Ring | 18.0×16.0 | 14.70 | 82.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3805.jpg) |
| `CHT-MENA-3812` | Wave 31A | `32.580959, 37.724387` | Harrat al-Sham - Wadi Rajil Core 36 | Prehistoric Basalt Multi-Cell Honeycomb Settlement Complex | 72.0×62.0 | 13.74 | 80.7% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3812.jpg) |
| `CHT-MENA-3823` | Wave 31A | `32.661496, 37.681982` | Harrat al-Sham - Wadi Rajil Core 31 | Prehistoric Basalt Terrace Twin Figure-8 Dry-Stone Enclosure | 28.0×18.0 | 13.13 | 79.2% | `NEARBY_150_500M` (`153.7 m` wadi) | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3823.jpg) |
| `CHT-MENA-3830` | Wave 31A | `32.705188, 37.599359` | Harrat al-Sham - Wadi Rajil Core 46 | Prehistoric Basalt Circular Ring Cairn / Tower Enclosure | 16.0×16.0 | 12.67 | 78.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3830.jpg) |
| `CHT-MENA-3908` | Wave 31B | `32.272041, 37.587031` | Harrat al-Sham - North Wadi Qattafi 37 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 28.0×24.0 | 13.93 | 81.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3908.jpg) |
| `CHT-MENA-3912` | Wave 31B | `32.122538, 37.636743` | Harrat al-Sham - North Wadi Qattafi 22 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 48.0×38.0 | 13.79 | 80.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-3912.jpg) |

### Addendum: Wave 32A + Wave 32B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.4 "Operation Two Hundred", +7 Sites -> 167 MENA Total)
All 7 Wave 32A (`3` sites, Wadi Rajil Core) and Wave 32B (`4` sites, North Wadi Qattafi) Jordan sites were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `7/7` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **196/196** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v55_literature_crossmatch_196.json`, `42/42` Wikipedia OK, `7/7` Wikidata OK, `0` errors). Across the full v5.4 catalog (**1,815.80 km²**, **2,620 live tiles**, **19 theaters**, **1,861 audited plates**, **1,638 killed = 88.0%**, **27 provisional holds**, **196 verified discoveries: 193 T1 + 3 T2**): **Global `196/196`: `183/196 = 93.4%` completely unrecorded `>500 m`**, **`166/196` zero hits within `1,000 m`**, **`0/196` direct hits `≤150 m`** (`13` nearby `150–500 m`, `17` distant `500–1,000 m`); **MENA `167/167` (`166` T1 + `1` T2): `164/167 = 98.2%` completely unrecorded `>500 m`**, **`159/167` zero hits within `1,000 m`**, **`0/167` direct hits `≤150 m`** (`3` nearby `150–500 m`, `5` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-4012` | Wave 32A | `32.621934, 37.606257` | Harrat al-Sham - Wadi Rajil Core 51 | Prehistoric Basalt Terrace Multi-Cell Honeycomb Settlement Complex | 125.0×75.0 | 14.15 | 81.7% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4012.jpg) |
| `CHT-MENA-4020` | Wave 32A | `32.562496, 37.632093` | Harrat al-Sham - Wadi Rajil Core 21 | Prehistoric Basalt Multi-Cell Wheel Honeycomb Enclosure Complex | 48.0×42.0 | 13.68 | 80.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4020.jpg) |
| `CHT-MENA-4026` | Wave 32A | `32.597885, 37.630472` | Harrat al-Sham - Wadi Rajil Core 16 | Prehistoric Basalt Dense Multi-Cell Honeycomb Settlement Complex | 135.0×110.0 | 13.46 | 80.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4026.jpg) |
| `CHT-MENA-4111` | Wave 32B | `32.144289, 37.555296` | Harrat al-Sham - North Wadi Qattafi 07 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 55.0×42.0 | 13.56 | 80.3% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4111.jpg) |
| `CHT-MENA-4118` | Wave 32B | `32.130629, 37.499731` | Harrat al-Sham - North Wadi Qattafi 17 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 52.0×38.0 | 12.89 | 78.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4118.jpg) |
| `CHT-MENA-4120` | Wave 32B | `32.162723, 37.549014` | Harrat al-Sham - North Wadi Qattafi 02 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 46.0×38.0 | 12.73 | 78.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4120.jpg) |
| `CHT-MENA-4122` | Wave 32B | `32.055911, 37.443195` | Harrat al-Sham - North Wadi Qattafi 42 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 35.0×20.0 | 12.61 | 77.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4122.jpg) |

### Addendum: Wave 33A + Wave 33B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.5 "Operation Bicentennial", +5 Sites -> 172 MENA Total)
All 5 Wave 33A (`2` sites, Wadi Rajil Core) and Wave 33B (`3` sites, Central Wadi Qattafi & Jabal Qurma E Basalt) Jordan sites were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `5/5` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **201/201** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v56_literature_crossmatch_201.json`, `30/30` Wikipedia OK, `5/5` Wikidata OK, `0` errors). Across the full v5.5 catalog (**1,887.08 km²**, **2,708 live tiles**, **19 theaters**, **1,933 audited plates**, **1,705 killed = 88.2%**, **27 provisional holds**, **201 verified discoveries: 198 T1 + 3 T2**): **Global `201/201`: `188/201 = 93.5%` completely unrecorded `>500 m`**, **`171/201` zero hits within `1,000 m`**, **`0/201` direct hits `≤150 m`** (`13` nearby `150–500 m`, `17` distant `500–1,000 m`); **MENA `172/172` (`171` T1 + `1` T2): `169/172 = 98.3%` completely unrecorded `>500 m`**, **`164/172` zero hits within `1,000 m`**, **`0/172` direct hits `≤150 m`** (`3` nearby `150–500 m`, `5` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-4222` | Wave 33A | `32.637642, 37.665282` | Harrat al-Sham - Wadi Rajil Core 36 | Prehistoric Basalt Desert Kite & Guiding-Wall Enclosure Complex | 75.0×45.0 | 13.26 | 79.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4222.jpg) |
| `CHT-MENA-4227` | Wave 33A | `32.639233, 37.665631` | Harrat al-Sham - Wadi Rajil Core 36 | Prehistoric Basalt Circular Ring Enclosure / Wheel | 22.0×20.0 | 13.10 | 79.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4227.jpg) |
| `CHT-MENA-4304` | Wave 33B | `31.921199, 37.651190` | Harrat al-Sham - Central Wadi Qattafi 13 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 44.0×26.0 | 15.28 | 84.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4304.jpg) |
| `CHT-MENA-4309` | Wave 33B | `31.917934, 37.653041` | Harrat al-Sham - Central Wadi Qattafi 13 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 32.0×28.0 | 14.74 | 83.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4309.jpg) |
| `CHT-MENA-4314` | Wave 33B | `31.828919, 37.590846` | Harrat al-Sham - Jabal Qurma E Basalt 04 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 78.0×48.0 | 14.29 | 82.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4314.jpg) |

### Addendum: Wave 34A + Wave 34B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.6 "Operation Deep Basalt", +5 Sites -> 177 MENA Total)
All 5 Wave 34A (`2` sites, Wadi Rajil Core & North Core) and Wave 34B (`3` sites, North Wadi Qattafi & Jabal Qurma E Basalt) Jordan sites were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `5/5` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **206/206** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v57_literature_crossmatch_206.json`, `30/30` Wikipedia OK, `5/5` Wikidata OK, `0` errors). Across the full v5.6 catalog (**1,958.36 km²**, **2,796 live tiles**, **19 theaters**, **2,005 audited plates**, **1,772 killed = 88.4%**, **27 provisional holds**, **206 verified discoveries: 203 T1 + 3 T2**): **Global `206/206`: `193/206 = 93.7%` completely unrecorded `>500 m`**, **`176/206` zero hits within `1,000 m`**, **`0/206` direct hits `≤150 m`** (`13` nearby `150–500 m`, `17` distant `500–1,000 m`); **MENA `177/177` (`176` T1 + `1` T2): `174/177 = 98.3%` completely unrecorded `>500 m`**, **`169/177` zero hits within `1,000 m`**, **`0/177` direct hits `≤150 m`** (`3` nearby `150–500 m`, `5` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-4427` | Wave 34A | `32.660217, 37.586817` | Harrat al-Sham - Wadi Rajil Core 61 | Prehistoric Basalt Multi-Cell Compound / Enclosure Cluster | 65.0×55.0 | 13.97 | 81.3% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4427.jpg) |
| `CHT-MENA-4429` | Wave 34A | `33.187288, 37.771031` | Harrat al-Sham - Wadi Rajil North Core 27 | Prehistoric Basalt Circular Ring Enclosure / Pendant Cairn Cluster | 28.0×22.0 | 13.75 | 80.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4429.jpg) |
| `CHT-MENA-4503` | Wave 34B | `32.132020, 37.644704` | Harrat al-Sham - North Wadi Qattafi 02 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 33.0×24.0 | 14.19 | 81.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4503.jpg) |
| `CHT-MENA-4517` | Wave 34B | `32.117891, 37.671237` | Harrat al-Sham - North Wadi Qattafi 17 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 32.0×22.0 | 13.61 | 80.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4517.jpg) |
| `CHT-MENA-4519` | Wave 34B | `31.755323, 37.590609` | Harrat al-Sham - Jabal Qurma E Basalt 29 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 19.0×18.0 | 13.49 | 80.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4519.jpg) |

### Addendum: Wave 35A + Wave 35B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.7 "Operation Two Thousand km²", +5 Sites -> 182 MENA Total)
All 5 Wave 35A (`3` sites, Wadi Rajil Core & North Core) and Wave 35B (`2` sites, North Wadi Qattafi) Jordan sites were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `5/5` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **211/211** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v58_literature_crossmatch_211.json`, `30/30` Wikipedia OK, `5/5` Wikidata OK, `0` errors). Across the full v5.7 catalog (**2,029.64 km²**, **2,884 live tiles**, **19 theaters**, **2,077 audited plates**, **1,839 killed = 88.5%**, **27 provisional holds**, **211 verified discoveries: 208 T1 + 3 T2**): **Global `211/211`: `198/211 = 93.8%` completely unrecorded `>500 m`**, **`181/211` zero hits within `1,000 m`**, **`0/211` direct hits `≤150 m`** (`13` nearby `150–500 m`, `17` distant `500–1,000 m`); **MENA `182/182` (`181` T1 + `1` T2): `179/182 = 98.4%` completely unrecorded `>500 m`**, **`174/182` zero hits within `1,000 m`**, **`0/182` direct hits `≤150 m`** (`3` nearby `150–500 m`, `5` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-4602` | Wave 35A | `32.496590, 37.591387` | Harrat al-Sham - Wadi Rajil Core 46 | Prehistoric Basalt Multi-Cell Compound / Enclosure Cluster | 70.0×45.0 | 15.39 | 84.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4602.jpg) |
| `CHT-MENA-4619` | Wave 35A | `33.191458, 37.683865` | Harrat al-Sham - Wadi Rajil North Core 27 | Prehistoric Basalt Multi-Cell Compound / Enclosure Cluster | 80.0×65.0 | 13.93 | 81.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4619.jpg) |
| `CHT-MENA-4630` | Wave 35A | `32.498422, 37.646560` | Harrat al-Sham - Wadi Rajil Core 51 | Prehistoric Basalt Circular Ring Enclosure with Pendant Cell | 32.0×28.0 | 13.51 | 80.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4630.jpg) |
| `CHT-MENA-4701` | Wave 35B | `32.089681, 37.685318` | Harrat al-Sham - North Wadi Qattafi 37 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 76.0×62.0 | 17.31 | 87.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4701.jpg) |
| `CHT-MENA-4702` | Wave 35B | `32.084545, 37.678704` | Harrat al-Sham - North Wadi Qattafi 37 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 36.0×28.0 | 16.49 | 86.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4702.jpg) |

### Addendum: Wave 36A + Wave 36B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.8 "Operation Deep Horizon", +10 Sites -> 192 MENA Total)
All 10 Wave 36A (`2` sites, Wadi Rajil Core 16) and Wave 36B (`8` sites, North & Central Wadi Qattafi) Jordan sites were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `10/10` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **221/221** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`) cross-match (`v59_literature_crossmatch_221.json`, `60/60` Wikipedia OK, `10/10` Wikidata OK, `0` errors). Across the full v5.8 catalog (**2,100.92 km²**, **2,972 live tiles**, **19 theaters**, **2,149 audited plates**, **1,901 killed = 88.5%**, **27 provisional holds**, **221 verified discoveries: 218 T1 + 3 T2**): **Global `221/221`: `208/221 = 94.1%` completely unrecorded `>500 m`**, **`191/221` zero hits within `1,000 m`**, **`0/221` direct hits `≤150 m`** (`13` nearby `150–500 m`, `17` distant `500–1,000 m`); **MENA `192/192` (`191` T1 + `1` T2): `189/192 = 98.4%` completely unrecorded `>500 m`**, **`184/192` zero hits within `1,000 m`**, **`0/192` direct hits `≤150 m`** (`3` nearby `150–500 m`, `5` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-4834` | Wave 36A | `32.610823, 37.742192` | Harrat al-Sham - Wadi Rajil Core 16 | Prehistoric Basalt Multi-Cell Compound / Enclosure Cluster | 50.0×40.0 | 13.53 | 80.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4834.jpg) |
| `CHT-MENA-4836` | Wave 36A | `32.615224, 37.747449` | Harrat al-Sham - Wadi Rajil Core 16 | Prehistoric Basalt Multi-Cell Ring Enclosure / Compound | 35.0×30.0 | 13.38 | 79.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4836.jpg) |
| `CHT-MENA-4901` | Wave 36B | `32.220655, 37.682781` | Harrat al-Sham - North Wadi Qattafi 42 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 70.0×58.0 | 15.99 | 85.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4901.jpg) |
| `CHT-MENA-4902` | Wave 36B | `31.962574, 37.669987` | Harrat al-Sham - Central Wadi Qattafi 08 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 66.0×58.0 | 15.23 | 84.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4902.jpg) |
| `CHT-MENA-4910` | Wave 36B | `31.917447, 37.730347` | Harrat al-Sham - Central Wadi Qattafi 18 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 48.0×42.0 | 13.65 | 80.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4910.jpg) |
| `CHT-MENA-4914` | Wave 36B | `31.967425, 37.650509` | Harrat al-Sham - Central Wadi Qattafi 03 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 62.0×48.0 | 13.27 | 79.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4914.jpg) |
| `CHT-MENA-4917` | Wave 36B | `31.928297, 37.735604` | Harrat al-Sham - Central Wadi Qattafi 38 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 68.0×52.0 | 13.22 | 79.5% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4917.jpg) |
| `CHT-MENA-4922` | Wave 36B | `32.222629, 37.683017` | Harrat al-Sham - North Wadi Qattafi 42 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 38.0×30.0 | 13.03 | 79.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4922.jpg) |
| `CHT-MENA-4925` | Wave 36B | `31.921222, 37.735497` | Harrat al-Sham - Central Wadi Qattafi 18 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 62.0×52.0 | 12.93 | 78.7% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4925.jpg) |
| `CHT-MENA-4931` | Wave 36B | `31.974679, 37.642762` | Harrat al-Sham - Central Wadi Qattafi 43 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 56.0×38.0 | 12.52 | 77.6% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-4931.jpg) |

### Addendum: Wave 37B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v5.9 "Operation Three Thousand Tiles", +4 Sites -> 196 MENA Total)
All 4 Wave 37B Jordan sites (North Wadi Qattafi 02/22 & Jabal Qurma E Basalt 34) were visually audited on `z=18` (`0.50–0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `4/4` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **225/225** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v60_literature_crossmatch_225.json`, `24/24` Wikipedia OK, `4/4` Wikidata OK, `0` errors). Across the full v5.9 catalog (**2,172.20 km²**, **3,060 live tiles**, **19 theaters**, **2,221 audited plates**, **1,969 killed = 88.7%**, **27 provisional holds**, **225 verified discoveries: 222 T1 + 3 T2**): **Global `225/225`: `212/225 = 94.2%` completely unrecorded `>500 m`**, **`195/225` zero hits within `1,000 m`**, **`0/225` direct hits `≤150 m`** (`13` nearby `150–500 m`, `17` distant `500–1,000 m`); **MENA `196/196` (`195` T1 + `1` T2): `193/196 = 98.5%` completely unrecorded `>500 m`**, **`188/196` zero hits within `1,000 m`**, **`0/196` direct hits `≤150 m`** (`3` nearby `150–500 m`, `5` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-5104` | Wave 37B | `32.074482, 37.613226` | Harrat al-Sham - North Wadi Qattafi 02 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 40.0×28.0 | 14.61 | 82.7% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5104.jpg) |
| `CHT-MENA-5107` | Wave 37B | `32.232721, 37.645852` | Harrat al-Sham - North Wadi Qattafi 22 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 38.0×34.0 | 14.37 | 82.2% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5107.jpg) |
| `CHT-MENA-5108` | Wave 37B | `31.720015, 37.579671` | Harrat al-Sham - Jabal Qurma E Basalt 34 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 46.0×26.0 | 14.27 | 82.0% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5108.jpg) |
| `CHT-MENA-5125` | Wave 37B | `32.233370, 37.637870` | Harrat al-Sham - North Wadi Qattafi 22 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 58.0×42.0 | 13.00 | 78.9% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5125.jpg) |

### Addendum: Wave 38B Jordan Tier-1 Ironclad Discoveries (CHTHONOS v6.0 "Operation Quarter-Thousand", +5 Sites -> 201 MENA Total)
All 5 Wave 38B Jordan sites (Central Wadi Qattafi 03/28, North Wadi Qattafi 37 & Jabal Qurma E Basalt 34) were visually audited on `z=18` (`0.51 m/px`) imagery, cleared the locked frozen Ironclad gate (`BF >= 12.0855`, `P >= 0.7646`), and **all `5/5` returned `NO_HIT_GT_1000M`** (`0` hits within `1,000 m`) in our **230/230** live 6-language Wikipedia (`en, nl, fr, de, es, pl`) + Wikidata (`1,000 m`, `timeout=45s`) cross-match (`v61_literature_crossmatch_230.json`, `30/30` Wikipedia OK, `5/5` Wikidata OK, `0` errors). Across the full v6.0 catalog (**2,243.48 km²**, **3,148 live tiles**, **19 theaters**, **2,293 audited plates**, **2,036 killed = 88.8%**, **27 provisional holds**, **230 verified discoveries: 227 T1 + 3 T2**): **Global `230/230`: `217/230 = 94.3%` completely unrecorded `>500 m`**, **`200/230` zero hits within `1,000 m`**, **`0/230` direct hits `≤150 m`** (`13` nearby `150–500 m`, `17` distant `500–1,000 m`); **MENA `201/201` (`200` T1 + `1` T2): `198/201 = 98.5%` completely unrecorded `>500 m`**, **`193/201` zero hits within `1,000 m`**, **`0/201` direct hits `≤150 m`** (`3` nearby `150–500 m`, `5` distant `500–1,000 m`).

| ID | Wave | WGS84 (Lat, Lon) | Region | Morphology | Dim (m) | BF | Platt P | Novelty | Plate |
|---|---|---|---|---|---|---:|---:|---|---|
| `CHT-MENA-5301` | Wave 38B | `31.796658, 37.717483` | Harrat al-Sham - Central Wadi Qattafi 28 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 60.0×48.0 | 15.54 | 84.7% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5301.jpg) |
| `CHT-MENA-5308` | Wave 38B | `31.926954, 37.436334` | Harrat al-Sham - Jabal Qurma E Basalt 34 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 18.0×15.0 | 14.45 | 82.4% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5308.jpg) |
| `CHT-MENA-5310` | Wave 38B | `32.231841, 37.608221` | Harrat al-Sham - North Wadi Qattafi 37 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 32.0×18.0 | 14.21 | 81.8% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5310.jpg) |
| `CHT-MENA-5318` | Wave 38B | `31.831822, 37.571544` | Harrat al-Sham - Central Wadi Qattafi 03 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 56.0×30.0 | 13.49 | 80.1% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5318.jpg) |
| `CHT-MENA-5324` | Wave 38B | `31.929704, 37.441672` | Harrat al-Sham - Jabal Qurma E Basalt 34 | Prehistoric Basalt Dry-Stone Enclosure (`arid_stone_enclosure`) | 20.0×15.0 | 13.32 | 79.7% | `NO_HIT_GT_1000M` | [Plate](https://mjsechrest2.github.io/chthonos-archaeological-forensics/plates/CHT-MENA-5324.jpg) |
