# Theater 13: Scotland — 1m Bare-Earth LiDAR DTM Survey (Borders, Lothian, Strathmore & Fife)

**Pipeline:** CHTHONOS v3.1 (Operation New Horizons) Multi-Modal Archaeological Forensics  
**Generated (UTC):** 2026-12-14T04:03:58Z  
**Sensors:** Scottish Remote Sensing Portal (SRSP / Scottish Government) 1m Bare-Earth LiDAR DTM (EPSG:27700), Sentinel-2 L2A, Esri 0.3m–0.6m Optical  
**Exclusion Registries:** Wikidata SPARQL, OSM Overpass (historic/archaeological_site), Modern Infrastructure Exclusion (pending HES Trove/Canmore cross-check)  

---

## 1. Theater Red-Team Screening Summary

| Metric | Value |
|---|---|
| Candidates Audited (Automated + Visual Red-Team) | **13** |
| **Ironclad Uncharted Survivors** | **1** |
| Provisional Holds | 1 |
| Red-Team Falsified Kills | 11 (84.6% kill rate) |
| Kills Breakdown (Modern / Natural / Known / Low-SNR) | 8 / 3 / 0 / 0 |

### Theater Master Composite Evidence Plate

![SCOTLAND_LIDAR_1M Master Plate](../docs/plates/theater_scotland_lidar_plate.jpg)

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
| CHT-SC-001 | `56.36702, -3.57472` | barrow mound | **KILLED_MODERN** | Breached ~12m segment of a long E-W linear estate/forestry boundary bank and ditch cutting across woodland. |
| CHT-SC-002 | `56.25722, -3.22131` | barrow mound | **KILLED_MODERN** | Sharp angular corner of a modern agricultural field and woodland shelterbelt boundary dyke/ditch visible in optical imagery. |
| CHT-SC-003 | `56.36703, -3.58001` | barrow mound | **KILLED_MODERN** | Irregular elongated woodland bank and spoil ridge running parallel to a modern road/track in Perthshire. |
| CHT-SC-005 | `56.34017, -3.75764` | barrow mound | **KILLED_NATURAL** | Eroded natural glacial knoll / drainage confluence sitting directly beneath a modern plowed-field hedgerow boundary. |
| CHT-SC-006 | `56.53344, -3.36640` | rectilinear enclosure | **KILLED_NATURAL** | Incised V-shaped woodland burn/stream channel and natural terrace bank rather than an enclosed rectilinear earthwork. |
| CHT-SC-007 | `56.08449, -3.65722` | barrow mound | **KILLED_MODERN** | Post-medieval/industrial coal-mining shaft spoil heap (bing) amidst clustered irregular hummocks and hollows in the historic West Fife (Culross/Valleyfield) coalfield. |
| CHT-SC-009 | `55.89323, -2.74329` | rectilinear enclosure | **KILLED_MODERN** | Modern woodland edge tracks, incised burn channel, and adjacent farmyard boundary banks in East Lothian. |
| CHT-SC-010 | `55.91668, -2.91801` | barrow mound | **KILLED_MODERN** | Z-shaped corner of a modern agricultural field/road boundary dyke directly adjacent to cottages/farm buildings. |
| CHT-SC-011 | `56.53258, -3.36534` | barrow mound | **KILLED_MODERN** | Small spoil lump astride a straight N-S forestry drainage ditch/track cutting through plantation rig-and-furrow. |
| CHT-SC-012 | `55.91671, -2.90996` | barrow mound | **KILLED_MODERN** | Sharp 90-degree corner of a modern woodland plantation shelterbelt fence/dyke bordering a plowed field. |
| CHT-SC-013 | `55.57741, -2.61992` | rectilinear enclosure | **KILLED_NATURAL** | Active River Tweed bank, point gravel bar, and fluvial terrace embankment. |

---

## 4. Scientific Caveats & Ground-Truthing Protocol

- All surviving targets are strictly classified as **Candidate Uncharted Archaeological Structures**.
- Public national/international registries (NHLE, NRHP, Wikidata, OSM, Pleiades) do not always mirror local county Historic Environment Records (HERs), restricted SHPO files, or unpublished recent university surveys.
- Non-invasive field verification (walkover survey, magnetometry/GPR, and local HER archival cross-check) is required before formal archaeological designation.
