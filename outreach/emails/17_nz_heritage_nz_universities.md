To: information@heritage.org.nz; infonorthern@heritage.org.nz; infosouthern@heritage.org.nz; tim.thomas@otago.ac.nz; rebecca.phillipps@auckland.ac.nz
Cc: infocentral@heritage.org.nz; infodeepsouth@heritage.org.nz; anthropology@otago.ac.nz; sj.holdaway@auckland.ac.nz
Subject: Open LINZ 1m Bare-Earth LiDAR Benchmark & Zero-FP Null Report — New Zealand (CHTHONOS v3.5)

Dear Heritage New Zealand Pouhere Taonga (National, Northern, Central, Southern & Deep South Offices), Assoc. Prof. Tim Thomas (University of Otago), and Assoc. Prof. Rebecca Phillipps & Prof. Simon Holdaway (University of Auckland),

I am writing to share an openly reproducible remote-sensing screening report from **CHTHONOS v3.5**, an open-source multi-modal archaeological forensics engine combining national bare-earth LiDAR DTMs with optical and SAR imagery. In our latest expansion wave, we integrated **LINZ 1m bare-earth DEM (`NZ_LINZ_DEM_1M`)** across pilot North Island corridors (Northland, Waikato, Bay of Plenty, Taranaki, and Hawke's Bay) and are sharing our transparent **zero-false-positive (0-FP) scientific null** openly with Aotearoa New Zealand heritage agencies and university archaeology programmes.

- **Live Interactive Discovery Portal & Evidence Plates:** https://mjsechrest2.github.io/chthonos-archaeological-forensics/
- **Illustrated Executive PDF Dossier (v3.5):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/CHTHONOS_v3_5_Discovery_Dossier.pdf
- **Direct GIS Downloads (GeoJSON / KML / CSV):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_ironclad_catalog.geojson
- **Open Red-Team Falsification Audit (JSON):** https://mjsechrest2.github.io/chthonos-archaeological-forensics/data/chthonos_redteam_audit.json

### Summary of LINZ 1m Bare-Earth DEM Screening (`NZ_LINZ_DEM_1M`)
- **Coverage:** 24 tiles requested, **8 tiles passed the steep-terrain slope/MAD gate** (**2.876 km²** screened at 1 m GSD; 16 steep-relief ridge tiles automatically gated out before scoring)
- **Automated Detections:** 275 raw local-relief anomalies; 72 rectilinear v2 detections; 1 auto-killed as modern infrastructure; 3 uncharted prior to Stage-3 scoring gate
- **Stage-3 Survivors Audited Visually:** **2 candidates** — **2 / 2 rejected (`100%` kill rate, 0 Ironclad survivors)**:
  1. `CHT-NZ-001` (*Bay of Plenty — Katikati / Tauranga Harbour Ridge*, `-37.564379, 175.935525`) — **KILLED_MODERN**: modern coastal residential homestead (house roof, curved driveway/turnaround pad, mown lawn terrace cut above the tidal shoreline, and orchard shelterbelt).
  2. `CHT-NZ-002` (*Waikato — Te Awamutu / Pirongia Lower Spur*, `-37.983259, 175.236262`) — **KILLED_NATURAL**: incised natural stream gully/meander curving around a low grazed pasture spur with a straight farm fence line; no pā ring-ditch, terracing, or storage-pit morphology.

### Respectful Heritage Framing & Next Steps
We recognize both the **high steepness** of classic North Island pā ridgelines (which triggered our conservative `med_slope > 13°` / `tile_mad > 24 cm` terrain gate on 16 of 24 pilot tiles) and the **profound cultural sensitivity** of Māori heritage sites (*wāhi tapu* and *pā*). We publish this null result openly so researchers can inspect our terrain gating and modern-infrastructure rejection performance without exposing any sensitive sites. If your team or students would like to test our open-source LINZ 1m LiDAR connector internally on ridge-adapted curvature/SVF metrics—or offer guidance on responsible, community-led protocols for automated remote sensing in Aotearoa New Zealand—I would welcome the conversation.

Best regards,  
Michael Sechrest  
Investigator, CHTHONOS Archaeological Forensics  
https://mjsechrest2.github.io/chthonos-archaeological-forensics/
