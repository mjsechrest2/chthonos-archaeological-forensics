# Theater 1: United Kingdom (England) — 1m Bare-Earth LiDAR Sub-Canopy Survey

**Pipeline:** CHTHONOS v3.3 (Operation Half-Thousand) Multi-Modal Archaeological Forensics  
**Generated (UTC):** 2026-12-14T15:13:45Z  
**Sensors:** UK Environment Agency 1m LiDAR DTM (2022 Composite), Sentinel-2 L2A Multi-Season Cropmarks, Esri 0.3m–0.6m Optical  
**Exclusion Registries:** Historic England NHLE (Scheduled Monuments & Listed Buildings), Wikidata SPARQL, OSM Overpass  

---

## 1. Theater Red-Team Screening Summary

| Metric | Value |
|---|---|
| Candidates Audited (Automated + Visual Red-Team) | **63** |
| **Ironclad Uncharted Survivors** | **3** |
| Provisional Holds | 2 |
| Red-Team Falsified Kills | 58 (92.1% kill rate) |
| Kills Breakdown (Modern / Natural / Known / Low-SNR) | 43 / 15 / 0 / 0 |

---

## 2. Ironclad Uncharted Candidate Catalog

| Candidate ID | Region | WGS84 (Lat, Lon) | Morphology | Size (m) | Relief (cm) | Cal Log-BF | Platt P | Nearest Known | Verification |
|---|---|---|---|---:|---:|---:|---:|---|---|
| **CHT-UK-034** | Hampshire - New Forest (Hatchet Moor / Beaulieu Heath) | `50.810713, -1.497348` | barrow mound | 34.0 × 34.0 | 82 | 1.70 | 0.845 | 378 m | [Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=50.810713,-1.497348&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@50.810713,-1.497348,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=50.810713&mlon=-1.497348#map=17/50.810713/-1.497348) · [NHLE Map](https://historicengland.org.uk/listing/the-list/map-search?clearresults=True) |
| **CHT-UK-036** | Dorset - Hartland / Stoborough Heath | `50.669936, -2.079835` | barrow mound | 22.0 × 22.0 | 95 | 1.49 | 0.817 | > 1,500 m | [Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=50.669936,-2.079835&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@50.669936,-2.079835,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=50.669936&mlon=-2.079835#map=17/50.669936/-2.079835) · [NHLE Map](https://historicengland.org.uk/listing/the-list/map-search?clearresults=True) |
| **CHT-UK-029** | Norfolk - Thetford Forest (Santon / Grimes Graves Fringe) | `52.453651, 0.676059` | rectilinear enclosure | 60.0 × 45.0 | 114 | 1.35 | 0.795 | 416 m | [Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=52.453651,0.676059&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@52.453651,0.676059,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=52.453651&mlon=0.676059#map=17/52.453651/0.676059) · [NHLE Map](https://historicengland.org.uk/listing/the-list/map-search?clearresults=True) |

### Individual Candidate Forensic Profiles

#### CHT-UK-034 — Barrow Mound (Hampshire - New Forest (Hatchet Moor / Beaulieu Heath))
- **Coordinates:** `50.810713, -1.497348` ([Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=50.810713,-1.497348&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@50.810713,-1.497348,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=50.810713&mlon=-1.497348#map=17/50.810713/-1.497348) · [NHLE Map](https://historicengland.org.uk/listing/the-list/map-search?clearresults=True))
- **Dimensions & Relief:** 34.0 m × 34.0 m; relief amplitude `82.2 cm`; canopy occluded: `False`
- **4-Family Evidence Log-BF:** A (LiDAR) `13.92` | B (S2 Cropmark) `0.72` | C (SAR/Optical) `0.00` | D (Context) `1.20` → Calibrated `1.70` (Platt `P = 0.845`)
- **Visual Red-Team Justification:** Visual audit (EA 1m VAT/SLRM/SVF/Optical): museum-textbook 34m Bronze Age bell/bowl barrow mound (+90cm smooth circular dome, Sym=0.96, SNR=12.8σ, P=0.845) surrounded by a razor-sharp continuous circular ring-ditch (-18cm) and subtle outer berm on New Forest Hatchet Moor, 378m from nearest NHLE Scheduled Monument with zero modern infrastructure or Wikidata/OSM heritage record.

![CHT-UK-034 Evidence Plate](../docs/plates/CHT-UK-034.jpg)

#### CHT-UK-036 — Barrow Mound (Dorset - Hartland / Stoborough Heath)
- **Coordinates:** `50.669936, -2.079835` ([Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=50.669936,-2.079835&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@50.669936,-2.079835,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=50.669936&mlon=-2.079835#map=17/50.669936/-2.079835) · [NHLE Map](https://historicengland.org.uk/listing/the-list/map-search?clearresults=True))
- **Dimensions & Relief:** 22.0 m × 22.0 m; relief amplitude `95.2 cm`; canopy occluded: `True`
- **4-Family Evidence Log-BF:** A (LiDAR) `13.20` | B (S2 Cropmark) `0.00` | C (SAR/Optical) `1.10` | D (Context) `0.00` → Calibrated `1.49` (Platt `P = 0.817`)
- **Visual Red-Team Justification:** Visual audit (EA 1m VAT/SLRM/SVF/Optical): crisp 22m circular positive barrow mound (+60cm dome, Sym=0.93, P=0.817) on Hartland/Stoborough Heath paired with a prominent 42m circular ring-barrow (+130cm rampart with central saucer) 60m due North, zero NHLE/Wikidata/OSM heritage record and zero modern buildings.

![CHT-UK-036 Evidence Plate](../docs/plates/CHT-UK-036.jpg)

#### CHT-UK-029 — Rectilinear Enclosure (Norfolk - Thetford Forest (Santon / Grimes Graves Fringe))
- **Coordinates:** `52.453651, 0.676059` ([Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=52.453651,0.676059&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@52.453651,0.676059,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=52.453651&mlon=0.676059#map=17/52.453651/0.676059) · [NHLE Map](https://historicengland.org.uk/listing/the-list/map-search?clearresults=True))
- **Dimensions & Relief:** 60.0 m × 45.0 m; relief amplitude `114.1 cm`; canopy occluded: `True`
- **4-Family Evidence Log-BF:** A (LiDAR) `11.40` | B (S2 Cropmark) `0.00` | C (SAR/Optical) `1.10` | D (Context) `1.20` → Calibrated `1.35` (Platt `P = 0.795`)
- **Visual Red-Team Justification:** Visual audit (EA 1m VAT/SLRM/SVF/Optical): crisp sub-canopy rectilinear double bank-and-ditch earthwork enclosure corner (+35..+55cm straight banks flanked by -35cm ditches, Sym=0.74, SNR=11.0σ) completely concealed beneath unbroken Thetford Forest canopy (zero tracks/roads in optical Panel 4, 416m from nearest NHLE monument — candidate ancient/medieval Breckland rectilinear enclosure or warren bank).

![CHT-UK-029 Evidence Plate](../docs/plates/CHT-UK-029.jpg)

---

## 3. Transparent Red-Team Falsification Kill Log

High kill rates are an intentional hallmark of CHTHONOS scientific rigor: every automated detection that visually resembled a modern structure, quarry, forestry track, natural landform, or already-recorded monument was ruthlessly falsified.

| Candidate ID | WGS84 (Lat, Lon) | Morphology | Verdict | Falsification Reason |
|---|---|---|---|---|
| CHT-UK-019 | `50.94706, -2.01016` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical) + H_agri_plow_fft (9.7x): straight modern agricultural hedgerow/field-boundary corner bend. |
| CHT-UK-018 | `50.94618, -2.00721` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical) + H_agri_plow_fft (48.6x): straight modern agricultural hedgerow/field-boundary corner bend. |
| CHT-UK-010 | `50.87694, -0.62952` | annular ringwork | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical) + H_agri_plow_fft (12.7x): straight modern farm track crossing narrow tree-lined lane/hedgerow. |
| CHT-UK-501 | `50.92999, -2.03606` | barrow mound | **KILLED_MODERN** | Visual audit (EA 1m DTM + Esri optical): historic/modern field hedgerow bank and farm track corner adjacent to Dorset cottage. |
| CHT-UK-007 | `54.89357, -2.04768` | annular ringwork | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): modern forestry track crossing parallel natural drainage gullies with heavy conifer TIN triangulation artifacts. |
| CHT-UK-004 | `50.95387, -2.05921` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): small mound at corner junction of modern woodland-edge agricultural field boundary hedge-bank. |
| CHT-UK-002 | `55.26784, -2.24140` | annular ringwork | **KILLED_NATURAL** | Visual audit (VAT/SLRM/SVF): deeply incised V-shaped natural woodland stream confluence/gully, not an annular ringwork. |
| CHT-UK-016 | `52.34234, 0.65365` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): irregular forestry-edge spoil heaps beside cleared agricultural plot road. |
| CHT-UK-801 | `50.90597, -1.63601` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (EA 1m VAT/SLRM + Esri optical): natural curving stream valley spur cut by a forestry track in the New Forest, Hampshire. |
| CHT-UK-017 | `50.92402, -1.67962` | barrow mound | **KILLED_NATURAL** | Visual audit (VAT/SLRM/Optical): irregular triangular heathland knoll bordered by straight modern drainage ditch and footpaths. |
| CHT-UK-802 | `51.24492, -1.82440` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (EA 1m VAT/SLRM + Esri optical): straight modern military trackway embankment on Salisbury Plain, Wiltshire. |
| CHT-UK-008 | `50.87654, -0.62090` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM): small hump along modern holloway/track embankment adjacent to heavy LiDAR conifer TIN dropout facets. |
| CHT-UK-014 | `54.63237, -2.66612` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): modern earthmoving/road embankment immediately adjacent to forestry lodge/buildings visible in optical Panel 4. |
| CHT-UK-011 | `51.82930, -2.63305` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): Forest of Dean post-medieval ironstone/coal bell-pit mine shaft cluster alongside road. |
| CHT-UK-001 | `55.20743, -1.97743` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (VAT/SLRM/Optical): winding natural moorland stream meander in open Harwood moorland, not a rectilinear enclosure. |
| CHT-UK-502 | `50.80168, -1.51801` | barrow mound | **KILLED_MODERN** | Visual audit (6-panel zoom, EA 1m DTM): offset trackside mound (-25m W of crosshair) amid LiDAR TIN water-triangulation artifacts and linear heathland ditch on Beaulieu Heath. |
| CHT-UK-003 | `55.20707, -1.97086` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (VAT/SLRM/Optical) + H_forestry_track (99% edge-to-edge): meandering natural moorland stream channel. |
| CHT-UK-201 | `50.74331, -2.17918` | annular ringwork | **KILLED_MODERN** | Visual inspection: paired deep extraction pits / bomb craters with irregular spoil rims in Wareham Forest, Dorset. |
| CHT-UK-803 | `51.21268, -1.91851` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (EA 1m VAT/SLRM + Esri optical): modern farm/military building compound clearly visible in Esri optical imagery on Salisbury Plain. |
| CHT-UK-013 | `55.27074, -2.24093` | annular ringwork | **KILLED_NATURAL** | Visual audit (VAT/SLRM/Optical): incised natural moorland burn/gully in Redesdale, not an annular ringwork. |
| CHT-UK-015 | `51.82863, -2.63169` | annular ringwork | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): deep -170cm Forest of Dean ironstone bell-pit shaft immediately adjacent to modern tarmac road and houses. |
| CHT-UK-005 | `54.16372, -1.09433` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/SVF): asymmetric woodland quarry/bell-pit spoil complex with deep crescent extraction scoops in Howardian Hills. |
| CHT-UK-037 | `51.21247, -1.94056` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): Salisbury Plain military vehicle track crossroads clearly visible in Panel 4. |
| CHT-UK-009 | `51.38909, -1.67147` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/SVF): 45m asymmetric deep extraction pit (-110cm) with single-sided spoil bank (+100cm) — classic historic Savernake chalk/clay marl quarry. |
| CHT-UK-503 | `50.66729, -2.03557` | barrow mound | **KILLED_MODERN** | Visual audit (EA 1m DTM + Esri optical): linear modern hedgerow/earthen bank segment immediately north of Purbeck farm buildings. |
| CHT-UK-202 | `51.24318, -1.97300` | barrow mound | **KILLED_MODERN** | Visual inspection: two small modern spoil heaps/pits immediately beside a straight military track on Salisbury Plain. |
| CHT-UK-020 | `51.18590, -1.42874` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM) + H_forestry_track (99%): straight WWII Harewood Forest railway/trackway cutting with rectangular ammunition-depot revetment bays. |
| CHT-UK-023 | `51.18320, -1.43160` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM): WWII Harewood Forest earthwork munition-store bunker/revetment next to rectangular borrow pit. |
| CHT-UK-026 | `51.76452, -0.71032` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): modern forestry gravel-track fork/junction clearly visible in Panel 4. |
| CHT-UK-504 | `50.80486, -1.50940` | barrow mound | **KILLED_MODERN** | Visual audit (6-panel zoom, EA 1m DTM + Esri optical + Sentinel-2): steep-sided +65cm berm sitting directly on the straight E-W WWII RAF Beaulieu Airfield perimeter/runway track. |
| CHT-UK-804 | `50.79530, -1.86884` | barrow mound | **KILLED_NATURAL** | Visual audit (EA 1m VAT/SLRM + Esri optical): natural heathland undulations and drainage gullies on Parley Common, Dorset. |
| CHT-UK-505 | `50.82390, -1.48176` | barrow mound | **KILLED_NATURAL** | Visual audit (EA 1m DTM): natural woodland stream and drainage channel confluence in New Forest. |
| CHT-UK-038 | `50.93078, -1.72625` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): straight forest trackway and drainage ditch embankment visible in Panel 4. |
| CHT-UK-028 | `50.73414, -2.14248` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): modern gravel forestry road crossing drainage ditch dead-center in Panel 4. |
| CHT-UK-035 | `50.67350, -2.07153` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): elongated heathland hummock immediately adjacent to straight diagonal firebreak/track visible in Panel 4. |
| CHT-UK-027 | `51.18327, -1.42612` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): forestry drainage track intersection immediately adjacent to modern building in Panel 4. |
| CHT-UK-205 | `50.74282, -2.17551` | barrow mound | **KILLED_MODERN** | Visual inspection: faceted pyramidal LiDAR interpolation artifact over a modern structure/bunker footprint beside a straight track in Wareham Forest. |
| CHT-UK-101 | `51.22378, -2.01551` | barrow mound | **KILLED_MODERN** | Visual audit (1m EA VAT/SLRM/SVF + Optical): modern Salisbury Plain military/agricultural dirt track junction and roadside earth bank directly south of concrete hardstanding. |
| CHT-UK-021 | `50.92470, -1.67559` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): hummocky New Forest gravel-extraction pits & spoil heaps beside gravel track/clearing. |
| CHT-UK-025 | `50.85755, -1.55451` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM): hummocky gravel extraction workings and irregular spoil heaps under Denny Wood. |
| CHT-UK-032 | `51.27811, -1.61852` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): straight woodland boundary trackway & ditch intersection along field edge. |
| CHT-UK-805 | `51.24615, -1.82821` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (EA 1m VAT/SLRM + Esri optical, full-plate zoom): sharp triangular MOD military training earthwork/berm wedged directly into an acute tank-track junction on Salisbury Plain. |
| CHT-UK-030 | `51.28051, -1.61946` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): modern woodland-edge boundary bank/ditch visible along arable field edge in Panel 4. |
| CHT-UK-024 | `50.79591, -1.61810` | barrow mound | **KILLED_NATURAL** | Visual audit (VAT/SLRM): natural wooded stream interfluve nose between incised drainage channels with conifer TIN facets. |
| CHT-UK-806 | `50.93450, -1.63586` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (EA 1m VAT/SLRM + Esri optical, full-plate zoom): deeply excavated multi-lobed -70cm depression with irregular outer spoil banks (+30 to +45cm) under New Forest canopy — classic historic marl/gravel extraction pit. |
| CHT-UK-506 | `51.23368, -2.01962` | barrow mound | **KILLED_MODERN** | Visual audit (EA 1m DTM + Esri optical): modern military/chalk vehicle track Y-junction on Salisbury Plain. |
| CHT-UK-033 | `51.27928, -1.62021` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical) + H_agri_plow_fft (24.5x): straight woodland-edge boundary bank/ditch. |
| CHT-UK-022 | `50.92167, -1.67311` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (VAT/SLRM): braided parallel woodland holloways/trackways, not a closed rectilinear enclosure. |
| CHT-UK-203 | `52.32678, 0.63829` | rectilinear enclosure | **KILLED_NATURAL** | Visual inspection: chaotic cluster of forestry stump-grubbing / periglacial hummocks across Breckland plantation. |
| CHT-UK-204 | `52.32871, 0.63896` | rectilinear enclosure | **KILLED_NATURAL** | Visual inspection: chaotic cluster of forestry stump-grubbing / periglacial hummocks across Breckland plantation. |
| CHT-UK-031 | `51.15482, -0.71196` | barrow mound | **KILLED_MODERN** | Visual audit (VAT/SLRM/Optical): military training heathland tracks and disturbed sand craters on Hankley/Thursley Common. |
| CHT-UK-807 | `50.83385, -1.91880` | barrow mound | **KILLED_MODERN** | Visual audit (EA 1m VAT/SLRM + Esri optical): modern heathland trackway and drainage ditch intersection on Holt Heath, Dorset. |
| CHT-UK-507 | `50.81501, -1.68014` | barrow mound | **KILLED_NATURAL** | Visual audit (EA 1m DTM): natural heathland stream gully and track crossing in West New Forest. |
| CHT-UK-508 | `50.80474, -1.70094` | barrow mound | **KILLED_NATURAL** | Visual audit (EA 1m DTM): natural valley-floor stream erosion lobe in West New Forest. |
| CHT-UK-808 | `50.83810, -1.91949` | barrow mound | **KILLED_NATURAL** | Visual audit (EA 1m VAT/SLRM + Esri optical): irregular heathland micro-topography and shallow natural/extraction hollows on Holt Heath, Dorset. |
| CHT-UK-102 | `52.46487, 0.62430` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (1m EA VAT/SLRM/SVF + Optical): irregular woodland chalk/marl extraction pits with crescentic spoil dumps under Weeting Heath trees, not a rectilinear enclosure. |
| CHT-UK-206 | `50.84477, -1.45223` | barrow mound | **KILLED_NATURAL** | Visual inspection: natural braided woodland stream / erosional gully next to a straight raised forest road in New Forest. |
| CHT-UK-103 | `52.46382, 0.62418` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (1m EA VAT/SLRM/SVF + Optical): adjacent woodland extraction pit complex with deep negative depressions (-50cm+) and irregular spoil heaps. |

---

## 4. Scientific Caveats & Ground-Truthing Protocol

- All surviving targets are strictly classified as **Candidate Uncharted Archaeological Structures**.
- Public national/international registries (NHLE, NRHP, Wikidata, OSM, Pleiades) do not always mirror local county Historic Environment Records (HERs), restricted SHPO files, or unpublished recent university surveys.
- Non-invasive field verification (walkover survey, magnetometry/GPR, and local HER archival cross-check) is required before formal archaeological designation.
