# Theater 4: United States — 1m USGS 3DEP Bare-Earth LiDAR Woodland & Mesa Survey

**Pipeline:** CHTHONOS v3.3 (Operation Half-Thousand) Multi-Modal Archaeological Forensics  
**Generated (UTC):** 2026-12-14T15:13:45Z  
**Sensors:** USGS 3DEP 1m LiDAR DTM (Planetary Computer), Sentinel-2 L2A, Esri 0.3m–0.6m Optical  
**Exclusion Registries:** NPS National Register of Historic Places (NRHP), Wikidata SPARQL, OSM Overpass  

---

## 1. Theater Red-Team Screening Summary

| Metric | Value |
|---|---|
| Candidates Audited (Automated + Visual Red-Team) | **55** |
| **Ironclad Uncharted Survivors** | **2** |
| Provisional Holds | 0 |
| Red-Team Falsified Kills | 53 (96.4% kill rate) |
| Kills Breakdown (Modern / Natural / Known / Low-SNR) | 23 / 30 / 0 / 0 |

---

## 2. Ironclad Uncharted Candidate Catalog

| Candidate ID | Region | WGS84 (Lat, Lon) | Morphology | Size (m) | Relief (cm) | Cal Log-BF | Platt P | Nearest Known | Verification |
|---|---|---|---|---:|---:|---:|---:|---|---|
| **CHT-US-024** | Alabama — Black Warrior River Wooded Terrace (Hale Co.) | `33.042228, -87.602188` | barrow mound | 22.0 × 22.0 | 118 | 1.70 | 0.845 | > 1,500 m | [Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=33.042228,-87.602188&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@33.042228,-87.602188,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=33.042228&mlon=-87.602188#map=17/33.042228/-87.602188) |
| **CHT-US-019** | New Mexico — Chaco East / Torreon Bench (Sandoval Co.) | `35.935006, -107.485351` | rectilinear enclosure | 35.0 × 35.0 | 113 | 1.47 | 0.813 | > 1,500 m | [Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=35.935006,-107.485351&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@35.935006,-107.485351,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=35.935006&mlon=-107.485351#map=17/35.935006/-107.485351) |

### Individual Candidate Forensic Profiles

#### CHT-US-024 — Barrow Mound (Alabama — Black Warrior River Wooded Terrace (Hale Co.))
- **Coordinates:** `33.042228, -87.602188` ([Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=33.042228,-87.602188&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@33.042228,-87.602188,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=33.042228&mlon=-87.602188#map=17/33.042228/-87.602188))
- **Dimensions & Relief:** 22.0 m × 22.0 m; relief amplitude `117.5 cm`; canopy occluded: `True`
- **4-Family Evidence Log-BF:** A (LiDAR) `13.63` | B (S2 Cropmark) `0.00` | C (SAR/Optical) `1.10` | D (Context) `1.20` → Calibrated `1.70` (Platt `P = 0.845`)
- **Visual Red-Team Justification:** Visual audit (3DEP VAT/SLRM/SVF/Optical): razor-sharp ~22m sub-canopy conical mound (+78cm symmetrical smooth dome with shallow -25cm ring moat/borrow ditch, Sym=0.91, SNR=13.4σ, P=0.845) on Black Warrior River wooded terrace (~5km N of Moundville), 100% invisible under unbroken forest canopy with zero NRHP/Wikidata/OSM record.

![CHT-US-024 Evidence Plate](../docs/plates/CHT-US-024.jpg)

#### CHT-US-019 — Rectilinear Enclosure (New Mexico — Chaco East / Torreon Bench (Sandoval Co.))
- **Coordinates:** `35.935006, -107.485351` ([Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=35.935006,-107.485351&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@35.935006,-107.485351,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=35.935006&mlon=-107.485351#map=17/35.935006/-107.485351))
- **Dimensions & Relief:** 35.0 m × 35.0 m; relief amplitude `113.4 cm`; canopy occluded: `False`
- **4-Family Evidence Log-BF:** A (LiDAR) `13.02` | B (S2 Cropmark) `0.27` | C (SAR/Optical) `0.00` | D (Context) `0.88` → Calibrated `1.47` (Platt `P = 0.813`)
- **Visual Red-Team Justification:** Visual audit (3DEP VAT/SLRM/SVF/Optical): crisp ~35m×35m horseshoe/rectilinear rubble-mound enclosure (+45cm raised perimeter walls on W/N/SE enclosing a sunken -30cm circular central depression, Sym=0.78, SNR=13.8σ) on flat San Juan Basin sagebrush bench (Chaco East), isolated from washes/roads with zero NRHP/Wikidata/OSM record — classic Ancestral Puebloan small-house roomblock + kiva morphology.

![CHT-US-019 Evidence Plate](../docs/plates/CHT-US-019.jpg)

---

## 3. Transparent Red-Team Falsification Kill Log

High kill rates are an intentional hallmark of CHTHONOS scientific rigor: every automated detection that visually resembled a modern structure, quarry, forestry track, natural landform, or already-recorded monument was ruthlessly falsified.

| Candidate ID | WGS84 (Lat, Lon) | Morphology | Verdict | Falsification Reason |
|---|---|---|---|---|
| CHT-US-001 | `34.86788, -91.50380` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): winding natural bayou water channel (Wattensaw Bayou) with LiDAR water-surface speckle. |
| CHT-US-002 | `34.86634, -91.50379` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): winding natural bayou water channel (Wattensaw Bayou). |
| CHT-US-003 | `39.38248, -83.91300` | barrow mound | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): modern reservoir shoreline bluff next to boat docks with moored boats visible in Panel 4 (Cowan Lake). |
| CHT-US-004 | `39.38471, -83.91298` | barrow mound | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): wooded peninsula headland on modern Cowan Lake reservoir beside boat docks. |
| CHT-US-201 | `32.99426, -87.65639` | rectilinear enclosure | **KILLED_NATURAL** | Visual inspection: natural forested wetland slough / swamp depression along Black Warrior River terrace, Alabama. |
| CHT-US-005 | `39.38412, -83.91234` | barrow mound | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): wooded shoreline bluff on modern Cowan Lake reservoir immediately above boat docks. |
| CHT-US-006 | `34.86923, -91.50607` | barrow mound | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural bayou shoreline tree-line and water-surface LiDAR speckle. |
| CHT-US-007 | `33.13676, -91.52503` | barrow mound | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical) + H_agri_plow_fft (10.9x): natural Bayou Bartholomew meander bank beside plowed cropland. |
| CHT-US-008 | `33.13584, -91.52443` | barrow mound | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural Bayou Bartholomew meander bank beside plowed cropland. |
| CHT-US-009 | `35.93279, -107.48559` | stepped platform | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): eroded San Juan Basin sandstone outcrop/knoll with pinyon-juniper trees beside pipeline road. |
| CHT-US-021 | `33.04227, -87.60997` | barrow mound | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): linear marshy oxbow water slough with irregular tree-root hummocks. |
| CHT-US-010 | `35.93325, -107.48862` | linear earthwork | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural incised desert arroyo/dry wash. |
| CHT-US-202 | `40.11981, -85.51093` | barrow mound | **KILLED_NATURAL** | Visual inspection: natural incised wooded creek bank bordering a modern plowed field along White River, Indiana. |
| CHT-US-022 | `33.04321, -87.60340` | barrow mound | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): pointed triangular tip of modern agricultural field clearing/levee jutting into bottomland woods. |
| CHT-US-023 | `35.91158, -107.45995` | stepped platform | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural linear sandstone escarpment/cliff rim in San Juan Basin. |
| CHT-US-011 | `36.52093, -107.51950` | barrow mound | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural eroded sandstone canyon rim knoll in Largo Canyon. |
| CHT-US-025 | `43.09087, -88.83954` | barrow mound | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): modern red-roofed farmhouse/barn and straight gravel road dead-center in Panel 4. |
| CHT-US-101 | `40.14669, -85.59435` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (USGS 3DEP VAT/SLRM/SVF + Optical): modern excavated rectangular farm pond with standing water and curved SE spoil levee at agricultural field corner. |
| CHT-US-026 | `35.91405, -107.45684` | stepped platform | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): modern desert dirt-road Y-junction clearly visible in Panel 4. |
| CHT-US-203 | `35.98173, -107.56893` | rectilinear enclosure | **KILLED_NATURAL** | Visual inspection: natural dendritic erosional arroyo gully cutting into a sandstone mesa edge in Chaco East, New Mexico. |
| CHT-US-801 | `40.10501, -85.75894` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): modern farm road, pond embankment, and creek bend along White River, Indiana. |
| CHT-US-012 | `36.82354, -107.93989` | annular ringwork | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural eroded badlands mesa spurs and arroyos. |
| CHT-US-802 | `37.94739, -87.98423` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural sinuous creek meander channel and alluvial terrace bank along Wabash River, Indiana. |
| CHT-US-102 | `33.07770, -87.63988` | barrow mound | **KILLED_MODERN** | Visual audit (USGS 3DEP VAT/SLRM/SVF + Optical): irregular logging/clearcut spoil hummocks along straight forestry access road in cutover pine stand; off-center peak. |
| CHT-US-027 | `35.91233, -107.45320` | stepped platform | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural irregular pinyon-covered sandstone mesa knob/outlier. |
| CHT-US-803 | `38.79246, -90.02384` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural creek meander loop crossed by a modern road bridge in American Bottom, Illinois. |
| CHT-US-804 | `33.06871, -88.16052` | barrow mound | **KILLED_NATURAL** | Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural river oxbow/meander terrace spur under forest canopy along Tombigbee River, Alabama. |
| CHT-US-103 | `33.07843, -87.64128` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (USGS 3DEP VAT/SLRM/SVF + Optical): linear cluster of modern forestry excavation/slash spoil mounds directly bordering straight E-W logging road. |
| CHT-US-013 | `33.10636, -91.67996` | barrow mound | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): modern pine-plantation logging road beside natural pimple-mound terrain. |
| CHT-US-014 | `36.52314, -107.52428` | annular ringwork | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): incised arroyo immediately adjacent to modern oil/gas well pad and gravel access road. |
| CHT-US-204 | `43.14855, -88.84691` | barrow mound | **KILLED_MODERN** | Visual inspection: plowed modern agricultural field with linear drainage/tillage stripes near Crawfish River, Wisconsin. |
| CHT-US-015 | `36.52410, -107.51502` | annular ringwork | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural sandstone mesa cliff rim overlooking modern oil/gas pad. |
| CHT-US-205 | `40.11531, -85.51439` | barrow mound | **KILLED_MODERN** | Visual inspection: right-angle modern agricultural field drainage ditch corner along White River, Indiana. |
| CHT-US-104 | `40.14650, -85.59613` | barrow mound | **KILLED_MODERN** | Visual audit (USGS 3DEP VAT/SLRM/SVF + Optical): modern rural residence/homestead yard, driveway, and rectangular property fencing clearly visible in optical imagery. |
| CHT-US-206 | `40.11580, -85.94623` | barrow mound | **KILLED_MODERN** | Visual inspection: modern excavated farm pond ringed by trees in the middle of a plowed field, Indiana. |
| CHT-US-805 | `33.08291, -87.66689` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural meandering floodplain creek channel along Black Warrior River, Alabama. |
| CHT-US-207 | `32.99372, -87.65453` | stepped platform | **KILLED_NATURAL** | Visual inspection: natural winding swamp/stream channel bank along Black Warrior River, Alabama. |
| CHT-US-016 | `33.10766, -91.68801` | barrow mound | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural Lower Mississippi Valley Mima / prairie pimple-mound field (35+ identical 14m geological mounds across pine plantation). |
| CHT-US-017 | `38.66682, -84.08604` | annular ringwork | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural dendritic erosional hillside ravines and gullies. |
| CHT-US-208 | `35.98332, -107.56403` | rectilinear enclosure | **KILLED_NATURAL** | Visual inspection: natural dendritic erosional arroyo gully in Chaco East, New Mexico. |
| CHT-US-018 | `36.82728, -107.94875` | annular ringwork | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural dendritic badlands arroyo drainage. |
| CHT-US-020 | `33.10558, -91.68397` | barrow mound | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): natural Mima/pimple-mound field beside pine-plantation drainage ditch and logging road. |
| CHT-US-806 | `33.08482, -87.66793` | barrow mound | **KILLED_NATURAL** | Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): natural floodplain meander bank along Black Warrior River, Alabama. |
| CHT-US-807 | `40.10118, -85.75240` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): modern residential buildings, driveways, and road grid clearly visible in optical imagery along White River, Indiana. |
| CHT-US-808 | `43.11231, -88.76968` | barrow mound | **KILLED_NATURAL** | Visual audit (USGS 3DEP 1m VAT/SLRM + Esri optical): irregular natural wetland depression/pond margin along Rock River, Wisconsin. |
| CHT-US-105 | `43.11836, -88.85629` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (USGS 3DEP VAT/SLRM/SVF + Optical): modern Wisconsin farmstead with white-roofed barn, outbuildings, and gravel access driveway. |
| CHT-US-209 | `40.11199, -85.94765` | barrow mound | **KILLED_NATURAL** | Visual inspection: meandering natural stream valley and incised terrace bank along White River, Indiana. |
| CHT-US-106 | `43.11641, -88.85606` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (USGS 3DEP VAT/SLRM/SVF + Optical): modern rural homestead, county road embankment, and rectangular tree-lined pasture fenceline. |
| CHT-US-028 | `43.09602, -88.84307` | barrow mound | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): modern agricultural retention pond and straight drainage ditch bank in Panel 4. |
| CHT-US-029 | `40.07164, -85.67526` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): modern suburban residential housing subdivision and paved streets visible in Panel 4. |
| CHT-US-030 | `43.09759, -88.84043` | rectilinear enclosure | **KILLED_NATURAL** | Visual audit (3DEP VAT/SLRM/Optical): linear farm pond/oxbow shoreline beside plowed field. |
| CHT-US-210 | `42.96192, -88.82927` | rectilinear enclosure | **KILLED_MODERN** | Visual inspection: modern divided highway embankment bordering plowed fields near Rock River, Wisconsin. |
| CHT-US-031 | `40.07437, -85.66949` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (3DEP VAT/SLRM/Optical): modern suburban residential street and houses visible in Panel 4. |

---

## 4. Scientific Caveats & Ground-Truthing Protocol

- All surviving targets are strictly classified as **Candidate Uncharted Archaeological Structures**.
- Public national/international registries (NHLE, NRHP, Wikidata, OSM, Pleiades) do not always mirror local county Historic Environment Records (HERs), restricted SHPO files, or unpublished recent university surveys.
- Non-invasive field verification (walkover survey, magnetometry/GPR, and local HER archival cross-check) is required before formal archaeological designation.
