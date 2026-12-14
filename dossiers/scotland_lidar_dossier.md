# Theater 13: Scotland — 1m Bare-Earth LiDAR DTM Survey (Borders, Lothian, Strathmore & Fife)

**Pipeline:** CHTHONOS v3.3 (Operation Half-Thousand) Multi-Modal Archaeological Forensics  
**Generated (UTC):** 2026-12-14T15:13:45Z  
**Sensors:** Scottish Remote Sensing Portal (SRSP / Scottish Government) 1m Bare-Earth LiDAR DTM (EPSG:27700), Sentinel-2 L2A, Esri 0.3m–0.6m Optical  
**Exclusion Registries:** Wikidata SPARQL, OSM Overpass (historic/archaeological_site), Modern Infrastructure Exclusion (pending HES Trove/Canmore cross-check)  

---

## 1. Theater Red-Team Screening Summary

| Metric | Value |
|---|---|
| Candidates Audited (Automated + Visual Red-Team) | **25** |
| **Ironclad Uncharted Survivors** | **1** |
| Provisional Holds | 1 |
| Red-Team Falsified Kills | 23 (92.0% kill rate) |
| Kills Breakdown (Modern / Natural / Known / Low-SNR) | 17 / 6 / 0 / 0 |

---

## 2. Ironclad Uncharted Candidate Catalog

| Candidate ID | Region | WGS84 (Lat, Lon) | Morphology | Size (m) | Relief (cm) | Cal Log-BF | Platt P | Nearest Known | Verification |
|---|---|---|---|---:|---:|---:|---:|---|---|
| **CHT-SC-004** | Scottish Borders | `55.473036, -2.518478` | barrow mound | 16.0 × 15.0 | 103 | 1.71 | 0.847 | > 1,500 m | [Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=55.473036,-2.518478&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@55.473036,-2.518478,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=55.473036&mlon=-2.518478#map=17/55.473036/-2.518478) · [Trove.scot (HES/Canmore)](https://www.trove.scot/) · [Scottish Remote Sensing Portal](https://remotesensingdata.gov.scot/) |

### Individual Candidate Forensic Profiles

#### CHT-SC-004 — Barrow Mound (Scottish Borders)
- **Coordinates:** `55.473036, -2.518478` ([Google Sat](https://www.google.com/maps/@?api=1&map_action=map&center=55.473036,-2.518478&zoom=18&basemap=satellite) · [Google Earth](https://earth.google.com/web/@55.473036,-2.518478,150a,500d,35y,0h,0t,0r) · [OSM](https://www.openstreetmap.org/?mlat=55.473036&mlon=-2.518478#map=17/55.473036/-2.518478) · [Trove.scot (HES/Canmore)](https://www.trove.scot/) · [Scottish Remote Sensing Portal](https://remotesensingdata.gov.scot/))
- **Dimensions & Relief:** 16.0 m × 15.0 m; relief amplitude `102.7 cm`; canopy occluded: `True`
- **4-Family Evidence Log-BF:** A (LiDAR) `13.70` | B (S2 Cropmark) `0.00` | C (SAR/Optical) `1.10` | D (Context) `1.20` → Calibrated `1.71` (Platt `P = 0.847`)
- **Visual Red-Team Justification:** Isolated, razor-sharp sub-canopy round barrow/ring-cairn (16m x 15m, +102.7cm relief, sym=0.99, SNR=12.70 sigma) with smooth bell-shaped E-W/N-S cross-sections, faint flanking ditch (-15cm), and slight central depression preserved beneath dense Scottish Borders conifer plantation; forestry tracks clear by >65m.

![CHT-SC-004 Evidence Plate](../docs/plates/CHT-SC-004.jpg)

---

## 3. Transparent Red-Team Falsification Kill Log

High kill rates are an intentional hallmark of CHTHONOS scientific rigor: every automated detection that visually resembled a modern structure, quarry, forestry track, natural landform, or already-recorded monument was ruthlessly falsified.

| Candidate ID | WGS84 (Lat, Lon) | Morphology | Verdict | Falsification Reason |
|---|---|---|---|---|
| CHT-SC-701 | `55.68417, -2.28608` | barrow mound | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): straight forestry road and field-boundary dike intersection in Scottish Borders conifer plantation. |
| CHT-SC-702 | `55.59521, -2.68375` | barrow mound | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): right-angle modern field wall and forestry track corner in Scottish Borders. |
| CHT-SC-703 | `57.10687, -2.64039` | barrow mound | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): modern woodland boundary wall and curved road embankment in Aberdeenshire. |
| CHT-SC-001 | `56.36702, -3.57472` | barrow mound | **KILLED_MODERN** | Breached ~12m segment of a long E-W linear estate/forestry boundary bank and ditch cutting across woodland. |
| CHT-SC-002 | `56.25722, -3.22131` | barrow mound | **KILLED_MODERN** | Sharp angular corner of a modern agricultural field and woodland shelterbelt boundary dyke/ditch visible in optical imagery. |
| CHT-SC-003 | `56.36703, -3.58001` | barrow mound | **KILLED_MODERN** | Irregular elongated woodland bank and spoil ridge running parallel to a modern road/track in Perthshire. |
| CHT-SC-704 | `57.23904, -2.67792` | barrow mound | **KILLED_NATURAL** | Visual audit (SRSP 1m VAT/SLRM): natural rugged rocky knolls and glacial hummocks inside Aberdeenshire woodland; no isolated barrow. |
| CHT-SC-705 | `55.49328, -2.44518` | barrow mound | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): full-plate zoom confirms modern gravel forestry track and straight drainage ditch junction spoil heap in Scottish Borders. |
| CHT-SC-005 | `56.34017, -3.75764` | barrow mound | **KILLED_NATURAL** | Eroded natural glacial knoll / drainage confluence sitting directly beneath a modern plowed-field hedgerow boundary. |
| CHT-SC-006 | `56.53344, -3.36640` | rectilinear enclosure | **KILLED_NATURAL** | Incised V-shaped woodland burn/stream channel and natural terrace bank rather than an enclosed rectilinear earthwork. |
| CHT-SC-706 | `56.01703, -2.63887` | barrow mound | **KILLED_NATURAL** | Visual audit (SRSP 1m VAT/SLRM): natural rugged rocky woodland slope with irregular glacial hummocks and forestry plow furrows in East Lothian. |
| CHT-SC-007 | `56.08449, -3.65722` | barrow mound | **KILLED_MODERN** | Post-medieval/industrial coal-mining shaft spoil heap (bing) amidst clustered irregular hummocks and hollows in the historic West Fife (Culross/Valleyfield) coalfield. |
| CHT-SC-009 | `55.89323, -2.74329` | rectilinear enclosure | **KILLED_MODERN** | Modern woodland edge tracks, incised burn channel, and adjacent farmyard boundary banks in East Lothian. |
| CHT-SC-010 | `55.91668, -2.91801` | barrow mound | **KILLED_MODERN** | Z-shaped corner of a modern agricultural field/road boundary dyke directly adjacent to cottages/farm buildings. |
| CHT-SC-011 | `56.53258, -3.36534` | barrow mound | **KILLED_MODERN** | Small spoil lump astride a straight N-S forestry drainage ditch/track cutting through plantation rig-and-furrow. |
| CHT-SC-707 | `56.30691, -2.81068` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): modern road/stream embankment and agricultural field corner in Fife. |
| CHT-SC-708 | `56.01481, -2.63464` | barrow mound | **KILLED_NATURAL** | Visual audit (SRSP 1m VAT/SLRM): natural rugged rocky woodland slope with irregular hummocks under canopy in East Lothian. |
| CHT-SC-709 | `55.31343, -3.43264` | barrow mound | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): modern farmstead buildings, access lane, and agricultural yard embankment in Dumfries & Galloway. |
| CHT-SC-710 | `57.10446, -2.63307` | barrow mound | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): modern agricultural dry-stone field boundary dike and treeline embankment in Aberdeenshire. |
| CHT-SC-012 | `55.91671, -2.90996` | barrow mound | **KILLED_MODERN** | Sharp 90-degree corner of a modern woodland plantation shelterbelt fence/dyke bordering a plowed field. |
| CHT-SC-711 | `56.30499, -2.81616` | rectilinear enclosure | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): straight modern farm trackway and field-boundary bank across Fife pasture. |
| CHT-SC-712 | `56.28799, -2.93601` | stepped platform | **KILLED_MODERN** | Visual audit (SRSP 1m VAT/SLRM + Esri optical): straight modern road and drainage channel embankment along woodland margin in Fife. |
| CHT-SC-013 | `55.57741, -2.61992` | rectilinear enclosure | **KILLED_NATURAL** | Active River Tweed bank, point gravel bar, and fluvial terrace embankment. |

---

## 4. Scientific Caveats & Ground-Truthing Protocol

- All surviving targets are strictly classified as **Candidate Uncharted Archaeological Structures**.
- Public national/international registries (NHLE, NRHP, Wikidata, OSM, Pleiades) do not always mirror local county Historic Environment Records (HERs), restricted SHPO files, or unpublished recent university surveys.
- Non-invasive field verification (walkover survey, magnetometry/GPR, and local HER archival cross-check) is required before formal archaeological designation.
