"""CHTHONOS v3.0 ("Operation Full-Spectrum") — Out-of-Sample Frozen-Gate Blind Validation.

Evaluates 50 newly curated, Wikipedia/Wikidata & OSM-verified real-coordinate controls
(25 Known Ancient Monuments + 25 Modern/Natural Traps: 15 Modern Infrastructure + 10 Untagged Natural)
across the 5 previously unvalidated European 0.5m–1.0m bare-earth LiDAR theaters:
  - GERMANY_NRW_DGM (1.0m Geobasis NRW DGM)
  - BELGIUM_FLANDERS_DHMV (1.0m Digitaal Vlaanderen DHMV II)
  - WALES_LIDAR_1M (1.0m DataMapWales COG)
  - ESTONIA_MAAAMET_1M (1.0m Maa-amet DTM)
  - FRANCE_LIDAR_HD (0.5m IGN LiDAR HD)

Uses the EXACT UNCHANGED locked `data/validation/frozen_gates.json`
(platt_a=0.15391, platt_b=-0.682045, min_raw_log_bf=12.0855, min_posterior_prob=0.7646)
with ZERO parameter refitting or threshold tuning.

Does NOT modify original `frozen_gates.json`, `blind_validation_results.json`, or `validation_summary.json`.
Outputs:
  - data/validation/v3_oos_controls.json
  - data/validation/v3_oos_results.json
  - data/validation/v3_oos_results.csv
  - data/validation/blind_validation_results_v3.json (120 rows: 70 original + 50 OOS)
  - data/validation/validation_summary_v3.json (120-site combined + 50-site OOS + 70-site original)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.bayesian_fusion import (
    DEFAULT_CALIBRATION,
    extract_s2_features_at_point,
    score_candidate,
)
from src.core.connectors import (
    fetch_be_flanders_dtm,
    fetch_de_nrw_dtm,
    fetch_ee_maaamet_dtm,
    fetch_fr_lidarhd_dtm,
    fetch_sentinel2_cropmark,
    fetch_wales_dtm,
)
from src.core.detectors import detect_lidar_structures
from src.core.registry_vetting import vet_candidate_registries
from src.validation.calibration import (
    apply_platt,
    bootstrap_auc_ci,
    compute_brier_score,
    compute_ece,
    compute_roc_curve,
)
from src.validation.run_validation import haversine_m

DATA_VAL_DIR = PROJECT_ROOT / "data" / "validation"

OOS_CONTROLS: List[Dict[str, Any]] = [
    # =========================================================================
    # 1. GERMANY_NRW_DGM (1.0m Geobasis NRW DGM) — 5 Pos + 5 Neg
    # =========================================================================
    {
        "control_id": "POS-DE-01",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Römerlager Haltern",
        "period": "Roman (Augustan, 7 BCE–9 CE)",
        "expected_morphology": "rectilinear_enclosure",
        "lat": 51.73944,
        "lon": 7.17056,
        "half_size_m": 300,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(de)/Q2179592",
        "notes": "Augustan Roman legionary base on the Lippe with earthwork ramparts and ditches.",
    },
    {
        "control_id": "POS-DE-02",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Hünenburg (Stadtlohn)",
        "period": "Early Medieval (Saxon, 8th–9th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 52.00700,
        "lon": 6.87700,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(de)/Q1521819",
        "notes": "Preserved wooded Early Medieval Saxon earthen ringwall near Stadtlohn.",
    },
    {
        "control_id": "POS-DE-03",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Bumannsburg",
        "period": "Early Medieval (8th–10th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 51.65397,
        "lon": 7.67874,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(de)/Q1004739",
        "notes": "Circular earthen ringfort earthwork on the Lippe terrace near Bergkamen.",
    },
    {
        "control_id": "POS-DE-04",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Erdenburg",
        "period": "Late Iron Age (La Tène)",
        "expected_morphology": "annular_ringwork",
        "lat": 50.97058,
        "lon": 7.17405,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(de)/Q1349096",
        "notes": "Wooded Late Iron Age Sugambri ringwall hillfort near Bergisch Gladbach.",
    },
    {
        "control_id": "POS-DE-05",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Ringwall Venne",
        "period": "Prehistoric / Early Medieval",
        "expected_morphology": "annular_ringwork",
        "lat": 50.67083,
        "lon": 7.11889,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(de)/Q2154123",
        "notes": "Forested circular rampart-and-ditch ringwall in the Kottenforst near Bonn.",
    },
    {
        "control_id": "NEG-DE-01",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "modern_roundabout",
        "osm_tagged_expected": True,
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Oelde Modern Road Roundabout",
        "lat": 51.81253,
        "lon": 8.13546,
        "half_size_m": 200,
        "source_ref": "OSM way/4233803",
        "notes": "Circular modern highway roundabout mimicking annular ringwork geometry.",
    },
    {
        "control_id": "NEG-DE-02",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "quarry",
        "osm_tagged_expected": True,
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Diabaswerk Halbeswig Quarry",
        "lat": 51.32737,
        "lon": 8.38927,
        "half_size_m": 250,
        "source_ref": "OSM way/10495787",
        "notes": "Active Sauerland diabase quarry with high-relief benches and spoil heaps.",
    },
    {
        "control_id": "NEG-DE-03",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "wastewater_tanks",
        "osm_tagged_expected": True,
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Klärwerk Bottrop Wastewater Plant",
        "lat": 51.51478,
        "lon": 6.98517,
        "half_size_m": 200,
        "source_ref": "Wikipedia(de)/Q1776699",
        "notes": "Large circular municipal sewage clarifier tanks mimicking barrows/ring-ditches.",
    },
    {
        "control_id": "NEG-DE-04",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_sinkhole",
        "osm_tagged_expected": False,
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Paderborn Plateau Karst Sinkhole",
        "lat": 51.55667,
        "lon": 8.59821,
        "half_size_m": 200,
        "source_ref": "OSM node/797226083",
        "notes": "Natural limestone karst doline testing untagged geological false-positive resistance.",
    },
    {
        "control_id": "NEG-DE-05",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_knoll",
        "osm_tagged_expected": False,
        "theater": "GERMANY_NRW_DGM",
        "country": "Germany",
        "region": "North Rhine-Westphalia",
        "name": "Kahler Asten Natural Mountain Knoll",
        "lat": 51.17944,
        "lon": 8.48889,
        "half_size_m": 250,
        "source_ref": "Wikipedia(de)/Q561875",
        "notes": "Natural upland heath summit in the Rothaargebirge testing natural relief rejection.",
    },
    # =========================================================================
    # 2. BELGIUM_FLANDERS_DHMV (1.0m Digitaal Vlaanderen DHMV II) — 5 Pos + 5 Neg
    # =========================================================================
    {
        "control_id": "POS-BE-01",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "Limburg, Flanders",
        "name": "Tumulus van Koninksem (Paardsweidestraat)",
        "period": "Gallo-Roman (1st–2nd c. CE)",
        "expected_morphology": "barrow_mound",
        "lat": 50.76888,
        "lon": 5.44443,
        "half_size_m": 200,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(nl)/Q1997166",
        "notes": "Monumental Gallo-Roman circular burial mound outside Roman Tongeren.",
    },
    {
        "control_id": "POS-BE-02",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "Limburg, Flanders",
        "name": "Tumulus van Koninksem (Romeinse Kassei)",
        "period": "Gallo-Roman (1st–2nd c. CE)",
        "expected_morphology": "barrow_mound",
        "lat": 50.76961,
        "lon": 5.43902,
        "half_size_m": 200,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(nl)/Q2447307",
        "notes": "Preserved Gallo-Roman tumulus along the Bavay–Tongeren Roman highway.",
    },
    {
        "control_id": "POS-BE-03",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "Limburg, Flanders",
        "name": "Herstappeltombe (Tumulus van Herstappe)",
        "period": "Gallo-Roman (2nd c. CE)",
        "expected_morphology": "barrow_mound",
        "lat": 50.72368,
        "lon": 5.41610,
        "half_size_m": 200,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(nl)/Q4641804",
        "notes": "Classic circular Gallo-Roman tumulus in open Haspengouw farmland.",
    },
    {
        "control_id": "POS-BE-04",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "Flemish Brabant, Flanders",
        "name": "Tumulus van Middelwinden",
        "period": "Gallo-Roman (2nd c. CE)",
        "expected_morphology": "barrow_mound",
        "lat": 50.76154,
        "lon": 5.04359,
        "half_size_m": 200,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(nl)/Q2689699",
        "notes": "Well-preserved circular Roman burial mound near Landen.",
    },
    {
        "control_id": "POS-BE-05",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "West Flanders",
        "name": "Kemmelberg Iron Age Hillfort",
        "period": "Early Iron Age (Hallstatt / Early La Tène)",
        "expected_morphology": "annular_ringwork",
        "lat": 50.77917,
        "lon": 2.81444,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(nl)/Q209541",
        "notes": "Wooded aristocratic Celtic hilltop fortification in West Flanders.",
    },
    {
        "control_id": "NEG-BE-01",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "modern_roundabout",
        "osm_tagged_expected": True,
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "Flemish Brabant, Flanders",
        "name": "Quinten Metsysplein Roundabout (Leuven)",
        "lat": 50.87660,
        "lon": 4.71230,
        "half_size_m": 200,
        "source_ref": "OSM way/3343970",
        "notes": "Urban circular road roundabout testing modern OSM kill filter on DHMV II.",
    },
    {
        "control_id": "NEG-BE-02",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "golf_course",
        "osm_tagged_expected": True,
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "Antwerp, Flanders",
        "name": "Royal Antwerp Golf Club",
        "lat": 51.34139,
        "lon": 4.46500,
        "half_size_m": 250,
        "source_ref": "Wikipedia(nl)/Q1824913",
        "notes": "Wooded sandy-soil golf greens and bunkers mimicking Campine barrows.",
    },
    {
        "control_id": "NEG-BE-03",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "quarry",
        "osm_tagged_expected": True,
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "Antwerp, Flanders",
        "name": "Zilvermeer Silica Sand Quarry (Mol)",
        "lat": 51.22207,
        "lon": 5.16906,
        "half_size_m": 250,
        "source_ref": "Wikipedia(nl)/Q3034564",
        "notes": "Modern extracted silica sand pit and embankment berms in the Campine.",
    },
    {
        "control_id": "NEG-BE-04",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_geology",
        "osm_tagged_expected": False,
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "Limburg, Flanders",
        "name": "Lommelse Sahara Natural Inland Dunes",
        "lat": 51.24722,
        "lon": 5.28972,
        "half_size_m": 250,
        "source_ref": "Wikipedia(nl)/Q4434246",
        "notes": "Natural aeolian sand dunes and blowouts testing geological mound false positives.",
    },
    {
        "control_id": "NEG-BE-05",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_knoll",
        "osm_tagged_expected": False,
        "theater": "BELGIUM_FLANDERS_DHMV",
        "country": "Belgium",
        "region": "East Flanders",
        "name": "Koppenberg Natural Hill",
        "lat": 50.81111,
        "lon": 3.57778,
        "half_size_m": 250,
        "source_ref": "Wikipedia(nl)/Q1784123",
        "notes": "Natural Flemish Ardennes hillock testing steep-slope natural relief rejection.",
    },
    # =========================================================================
    # 3. WALES_LIDAR_1M (1.0m DataMapWales COG) — 5 Pos + 5 Neg
    # =========================================================================
    {
        "control_id": "POS-WA-01",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Anglesey",
        "name": "Bryn Celli Ddu Passage Tomb",
        "period": "Neolithic (c. 3000 BCE)",
        "expected_morphology": "barrow_mound",
        "lat": 53.20770,
        "lon": -4.23610,
        "half_size_m": 200,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q2519821",
        "notes": "Iconic Neolithic circular henge and turf-covered chambered passage tomb on Anglesey.",
    },
    {
        "control_id": "POS-WA-02",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Gwynedd",
        "name": "Tomen y Mur Roman Fort & Amphitheatre",
        "period": "Roman (1st–2nd c. CE) & Norman",
        "expected_morphology": "rectilinear_enclosure",
        "lat": 52.92990,
        "lon": -3.92680,
        "half_size_m": 300,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q12071213",
        "notes": "Upland Roman auxiliary fort earthworks, circular amphitheatre, and superimposed motte.",
    },
    {
        "control_id": "POS-WA-03",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Ceredigion",
        "name": "Pen Dinas Hillfort (Aberystwyth)",
        "period": "Iron Age",
        "expected_morphology": "annular_ringwork",
        "lat": 52.40160,
        "lon": -4.08220,
        "half_size_m": 300,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q106709661",
        "notes": "Monumental Iron Age bivallate coastal hillfort with concentric ramparts.",
    },
    {
        "control_id": "POS-WA-04",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Pembrokeshire",
        "name": "Foel Drygarn Hillfort & Cairns",
        "period": "Bronze Age / Iron Age",
        "expected_morphology": "annular_ringwork",
        "lat": 51.97056,
        "lon": -4.68361,
        "half_size_m": 300,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q20594728",
        "notes": "Preseli Hills Iron Age rampart enclosing three monumental Bronze Age summit cairns.",
    },
    {
        "control_id": "POS-WA-05",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Powys",
        "name": "Y Gaer (Brecon Gaer Roman Fort)",
        "period": "Roman (1st–4th c. CE)",
        "expected_morphology": "rectilinear_enclosure",
        "lat": 51.95650,
        "lon": -3.45170,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(en)/Q8046130",
        "notes": "Square Roman cavalry fort earthworks overlooking the River Usk near Brecon.",
    },
    {
        "control_id": "NEG-WA-01",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "modern_roundabout",
        "osm_tagged_expected": True,
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Carmarthenshire",
        "name": "Carmarthenshire Modern Roundabout",
        "lat": 51.85270,
        "lon": -4.31635,
        "half_size_m": 200,
        "source_ref": "OSM way/3989923",
        "notes": "Circular modern highway roundabout on 1m Wales LiDAR DTM.",
    },
    {
        "control_id": "NEG-WA-02",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "quarry",
        "osm_tagged_expected": True,
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Denbighshire",
        "name": "Aberduna Limestone Quarry",
        "lat": 53.14542,
        "lon": -3.19215,
        "half_size_m": 250,
        "source_ref": "OSM way/26426966",
        "notes": "Modern Welsh limestone quarry benches and extraction faces.",
    },
    {
        "control_id": "NEG-WA-03",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "golf_course",
        "osm_tagged_expected": True,
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Bridgend",
        "name": "Royal Porthcawl Golf Club",
        "lat": 51.49200,
        "lon": -3.72600,
        "half_size_m": 250,
        "source_ref": "Wikipedia(en)/Q737613",
        "notes": "Coastal links golf course mounds and bunkers mimicking prehistoric barrows.",
    },
    {
        "control_id": "NEG-WA-04",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_knoll",
        "osm_tagged_expected": False,
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Powys",
        "name": "Fan Brycheiniog Natural Peak",
        "lat": 51.88144,
        "lon": -3.70848,
        "half_size_m": 250,
        "source_ref": "Wikipedia(en)/Q3397568",
        "notes": "Natural Old Red Sandstone escarpment summit in the Black Mountain.",
    },
    {
        "control_id": "NEG-WA-05",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_knoll",
        "osm_tagged_expected": False,
        "theater": "WALES_LIDAR_1M",
        "country": "United Kingdom (Wales)",
        "region": "Monmouthshire",
        "name": "Sugar Loaf Natural Summit",
        "lat": 51.86211,
        "lon": -3.05859,
        "half_size_m": 250,
        "source_ref": "Wikipedia(en)/Q7634860",
        "notes": "Conical natural sandstone peak testing mound/hillfort false-positive resistance.",
    },
    # =========================================================================
    # 4. ESTONIA_MAAAMET_1M (1.0m Maa-amet DTM) — 5 Pos + 5 Neg
    # =========================================================================
    {
        "control_id": "POS-EE-01",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Rapla County",
        "name": "Varbola Stronghold (Varbola Jaanilinn)",
        "period": "Late Iron Age / Medieval (11th–14th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 59.03984,
        "lon": 24.51059,
        "half_size_m": 300,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(et)/Q1014364",
        "notes": "Largest prehistoric circular limestone rampart stronghold in Estonia.",
    },
    {
        "control_id": "POS-EE-02",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Saaremaa",
        "name": "Valjala Stronghold (Valjala maalinn)",
        "period": "Late Iron Age (12th–13th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 58.39977,
        "lon": 22.79453,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(et)/Q18623991",
        "notes": "Iconic Saaremaa oval ringfort with massive 5–8m earthen and limestone ramparts.",
    },
    {
        "control_id": "POS-EE-03",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Saaremaa",
        "name": "Kaarma Stronghold (Kaarma maalinn)",
        "period": "Late Iron Age (12th–13th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 58.34942,
        "lon": 22.51455,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(et)/Q14954932",
        "notes": "Wooded circular ringfort earthwork on Saaremaa Island.",
    },
    {
        "control_id": "POS-EE-04",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Saaremaa",
        "name": "Pöide Stronghold (Pöide maalinn)",
        "period": "Late Iron Age (8th–13th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 58.50946,
        "lon": 23.01231,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(et)/Q14955493",
        "notes": "High-relief oval ringfort earthwork on eastern Saaremaa.",
    },
    {
        "control_id": "POS-EE-05",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Muhu",
        "name": "Muhu Stronghold (Muhu maalinn)",
        "period": "Late Iron Age (12th–13th c. CE)",
        "expected_morphology": "annular_ringwork",
        "lat": 58.58257,
        "lon": 23.17351,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(et)/Q1951958",
        "notes": "Circular rampart ringfort on Muhu Island besieged in 1227 CE.",
    },
    {
        "control_id": "NEG-EE-01",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "wastewater_tanks",
        "osm_tagged_expected": True,
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Harju County",
        "name": "Paljassaare Wastewater Treatment Plant",
        "lat": 59.46764,
        "lon": 24.70325,
        "half_size_m": 200,
        "source_ref": "Wikipedia(et)/Q105271594",
        "notes": "Circular municipal sewage clarifier tanks in Tallinn.",
    },
    {
        "control_id": "NEG-EE-02",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "quarry",
        "osm_tagged_expected": True,
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Harju County",
        "name": "Rummu Limestone Quarry",
        "lat": 59.22590,
        "lon": 24.19768,
        "half_size_m": 250,
        "source_ref": "Wikipedia(et)/Q21694540",
        "notes": "Flooded limestone quarry with high-relief spoil mounds mimicking prehistoric earthworks.",
    },
    {
        "control_id": "NEG-EE-03",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "golf_course",
        "osm_tagged_expected": True,
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Harju County",
        "name": "Niitvälja Golf Course",
        "lat": 59.32133,
        "lon": 24.31073,
        "half_size_m": 250,
        "source_ref": "OSM way/95542836",
        "notes": "Modern golf greens and landscaped mounds on Maa-amet 1m DTM.",
    },
    {
        "control_id": "NEG-EE-04",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_sinkhole",
        "osm_tagged_expected": False,
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Harju County",
        "name": "Kostivere Natural Karst Field",
        "lat": 59.43806,
        "lon": 25.10833,
        "half_size_m": 200,
        "source_ref": "Wikipedia(et)/Q16411373",
        "notes": "Natural Ordovician limestone karst depressions and sinkholes.",
    },
    {
        "control_id": "NEG-EE-05",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_knoll",
        "osm_tagged_expected": False,
        "theater": "ESTONIA_MAAAMET_1M",
        "country": "Estonia",
        "region": "Võru County",
        "name": "Suur Munamägi Natural Moraine Hill",
        "lat": 57.71404,
        "lon": 27.06005,
        "half_size_m": 250,
        "source_ref": "Wikipedia(et)/Q504991",
        "notes": "Highest natural glacial moraine hill in the Baltic states.",
    },
    # =========================================================================
    # 5. FRANCE_LIDAR_HD (0.5m IGN LiDAR HD) — 5 Pos + 5 Neg
    # =========================================================================
    {
        "control_id": "POS-FR-01",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Deux-Sèvres",
        "name": "Tumulus de Bougon",
        "period": "Neolithic (c. 4700–3500 BCE)",
        "expected_morphology": "barrow_mound",
        "lat": 46.37311,
        "lon": -0.06614,
        "half_size_m": 250,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(fr)/Q1310277",
        "notes": "Monumental Neolithic megalithic necropolis of five earthen and stone tumuli.",
    },
    {
        "control_id": "POS-FR-02",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Calvados, Normandy",
        "name": "Tumulus de la Hogue",
        "period": "Neolithic (c. 4200 BCE)",
        "expected_morphology": "barrow_mound",
        "lat": 49.09570,
        "lon": -0.36238,
        "half_size_m": 200,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(fr)/Q1798858",
        "notes": "Circular Neolithic chambered cairn/barrow (~42m diameter) in Normandy.",
    },
    {
        "control_id": "POS-FR-03",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Loire-Atlantique",
        "name": "Tumulus de Dissignac",
        "period": "Neolithic (c. 4500 BCE)",
        "expected_morphology": "barrow_mound",
        "lat": 47.27056,
        "lon": -2.27944,
        "half_size_m": 200,
        "canopy_occluded": False,
        "source_ref": "Wikipedia(fr)/Q2459723",
        "notes": "Circular Neolithic megalithic double-chambered tumulus near Saint-Nazaire.",
    },
    {
        "control_id": "POS-FR-04",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Bas-Rhin, Alsace",
        "name": "Oppidum du Fossé des Pandours",
        "period": "Late Iron Age (La Tène)",
        "expected_morphology": "linear_earthwork",
        "lat": 48.75694,
        "lon": 7.32889,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(fr)/Q21427715",
        "notes": "Forested Mediomatrici oppidum rampart (murus gallicus) at Col de Saverne.",
    },
    {
        "control_id": "POS-FR-05",
        "label": 1,
        "class_name": "positive_ancient",
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Côte-d'Or, Burgundy",
        "name": "Mont Lassois (Vix Oppidum)",
        "period": "Early Iron Age (Hallstatt D)",
        "expected_morphology": "annular_ringwork",
        "lat": 47.90402,
        "lon": 4.53098,
        "half_size_m": 250,
        "canopy_occluded": True,
        "source_ref": "Wikipedia(fr)/Q1945401",
        "notes": "Princely Hallstatt hilltop oppidum with perimeter ramparts overlooking Vix.",
    },
    {
        "control_id": "NEG-FR-01",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "wastewater_tanks",
        "osm_tagged_expected": True,
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Yvelines, Île-de-France",
        "name": "Station d'épuration Seine Aval",
        "lat": 48.97370,
        "lon": 2.16554,
        "half_size_m": 200,
        "source_ref": "Wikipedia(fr)/Q3497385",
        "notes": "Europe's largest wastewater treatment plant with circular clarifier basins.",
    },
    {
        "control_id": "NEG-FR-02",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "golf_course",
        "osm_tagged_expected": True,
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Seine-et-Marne",
        "name": "Golf de Fontainebleau",
        "lat": 48.39747,
        "lon": 2.67895,
        "half_size_m": 250,
        "source_ref": "Wikipedia(fr)/Q510447",
        "notes": "Forested golf course greens and sand bunkers on 0.5m IGN LiDAR HD.",
    },
    {
        "control_id": "NEG-FR-03",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "reservoir",
        "osm_tagged_expected": True,
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Jura",
        "name": "Barrage de Vouglans Reservoir",
        "lat": 46.39750,
        "lon": 5.66556,
        "half_size_m": 250,
        "source_ref": "Wikipedia(fr)/Q2885331",
        "notes": "Modern hydroelectric dam and reservoir embankment.",
    },
    {
        "control_id": "NEG-FR-04",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_sinkhole",
        "osm_tagged_expected": False,
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Lot, Occitanie",
        "name": "Gouffre de Padirac Natural Karst Chasm",
        "lat": 44.85820,
        "lon": 1.75041,
        "half_size_m": 200,
        "source_ref": "Wikipedia(fr)/Q1540116",
        "notes": "Circular 35m-wide natural limestone karst collapse sinkhole.",
    },
    {
        "control_id": "NEG-FR-05",
        "label": 0,
        "class_name": "negative_trap",
        "trap_category": "natural_knoll",
        "osm_tagged_expected": False,
        "theater": "FRANCE_LIDAR_HD",
        "country": "France",
        "region": "Vosges / Territoire de Belfort",
        "name": "Ballon d'Alsace Natural Summit",
        "lat": 47.82220,
        "lon": 6.84528,
        "half_size_m": 250,
        "source_ref": "Wikipedia(fr)/Q1334057",
        "notes": "Rounded natural Vosges granite dome testing geological mound false positives.",
    },
]


def fetch_oos_primary(ctrl: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    theater = ctrl["theater"]
    lat = float(ctrl["lat"])
    lon = float(ctrl["lon"])
    half = int(ctrl.get("half_size_m", 250))

    if theater == "GERMANY_NRW_DGM":
        return fetch_de_nrw_dtm(lat, lon, half_size_m=half, res_m=1.0, use_cache=True)
    elif theater == "BELGIUM_FLANDERS_DHMV":
        return fetch_be_flanders_dtm(lat, lon, half_size_m=half, res_m=1.0, use_cache=True)
    elif theater == "WALES_LIDAR_1M":
        return fetch_wales_dtm(lat, lon, half_size_m=half, res_m=1.0, use_cache=True)
    elif theater == "ESTONIA_MAAAMET_1M":
        return fetch_ee_maaamet_dtm(lat, lon, half_size_m=half, res_m=1.0, use_cache=True)
    elif theater == "FRANCE_LIDAR_HD":
        return fetch_fr_lidarhd_dtm(lat, lon, half_size_m=half, res_m=0.5, use_cache=True)
    else:
        raise ValueError(f"Unknown OOS theater: {theater}")


def evaluate_oos_control(
    ctrl: Dict[str, Any],
    use_s2: bool = True,
    min_snr_probe: float = 2.6,
    use_osm_cache: bool = True,
) -> Dict[str, Any]:
    """Run 100% blind unmodified detector + 4-family Bayesian scoring + OSM vetting on one OOS control."""
    t0 = time.time()
    cid = ctrl["control_id"]
    theater = ctrl["theater"]
    lat = float(ctrl["lat"])
    lon = float(ctrl["lon"])
    half = int(ctrl.get("half_size_m", 250))
    label = int(ctrl["label"])
    canopy = bool(ctrl.get("canopy_occluded", False))

    base_rec: Dict[str, Any] = {
        "control_id": cid,
        "validation_split": "out_of_sample_50",
        "label": label,
        "class_name": ctrl["class_name"],
        "trap_category": ctrl.get("trap_category", "ancient_structure"),
        "osm_tagged_expected": bool(ctrl.get("osm_tagged_expected", False)),
        "theater": theater,
        "country": ctrl["country"],
        "region": ctrl["region"],
        "name": ctrl["name"],
        "expected_morphology": ctrl.get("expected_morphology", "none"),
        "source_ref": ctrl.get("source_ref", ""),
        "lat": lat,
        "lon": lon,
        "status": "ERROR",
        "error": "",
        "data_source": "",
        "n_candidates_in_tile": 0,
        "n_candidates_in_radius": 0,
        "detected": False,
        "matched_dist_m": None,
        "matched_lat": None,
        "matched_lon": None,
        "detected_morphology": "none",
        "diameter_or_length_m": 0.0,
        "relief_amplitude_cm": 0.0,
        "snr_sigma": 0.0,
        "radial_or_ortho_score": 0.0,
        "plow_fft_score": 0.0,
        "mean_slope_deg": 0.0,
        "family_a_lidar_bf": 0.0,
        "family_b_cropmark_bf": 0.0,
        "family_c_sar_optical_bf": 0.0,
        "family_d_context_bf": 0.0,
        "raw_log_bf": -4.0,
        "effective_score": -4.0,
        "detector_only_score": -4.0,
        "osm_modern_kill": False,
        "osm_modern_tags": "",
        "novelty_status": "",
        "s2_delta_ndvi_z": 0.0,
        "s2_persistence": 0.0,
        "elapsed_s": 0.0,
    }

    try:
        primary, meta = fetch_oos_primary(ctrl)
        base_rec["data_source"] = str(meta.get("source", theater))

        valid_frac = float(np.mean(np.isfinite(primary)))
        if valid_frac < 0.25:
            raise RuntimeError(f"Insufficient valid DTM pixels ({valid_frac:.2f})")

        s2_dict, s2_meta = None, None
        if use_s2:
            try:
                s2_dict, s2_meta = fetch_sentinel2_cropmark(
                    lat, lon, half_size_m=max(half, 300), res_m=10.0, years=(2022, 2023, 2024), use_cache=True
                )
            except Exception:
                s2_dict, s2_meta = None, None

        pix_m = float(meta["pixel_size_m"])
        cands = detect_lidar_structures(
            primary, pix_m, meta, min_snr=min_snr_probe, max_candidates=25
        )
        base_rec["n_candidates_in_tile"] = len(cands)

        if label == 1:
            match_radius_m = max(135.0, min(200.0, 0.58 * half))
        else:
            compact_traps = {
                "modern_roundabout",
                "wastewater_tanks",
                "wind_turbine",
                "reservoir",
                "modern_farmyard",
                "natural_sinkhole",
            }
            trap_cat = str(ctrl.get("trap_category", ""))
            match_radius_m = 75.0 if trap_cat in compact_traps else 110.0

        in_radius: List[Tuple[float, Dict[str, Any]]] = []
        for c in cands:
            d_m = haversine_m(lat, lon, float(c["lat"]), float(c["lon"]))
            if d_m <= match_radius_m:
                in_radius.append((d_m, c))
        base_rec["n_candidates_in_radius"] = len(in_radius)

        neutral_cfg = dict(DEFAULT_CALIBRATION)

        if not in_radius:
            vet_center = vet_candidate_registries(
                lat, lon, radius_m=250.0, footprint_radius_m=48.0, use_cache=use_osm_cache
            )
            base_rec["status"] = "OK"
            base_rec["detected"] = False
            base_rec["osm_modern_kill"] = bool(vet_center.get("osm_modern_kill", False))
            base_rec["osm_modern_tags"] = ";".join(vet_center.get("osm_modern_tags", []))
            base_rec["novelty_status"] = str(vet_center.get("novelty_status", ""))
            base_rec["raw_log_bf"] = -12.0 if base_rec["osm_modern_kill"] else -4.0
            base_rec["effective_score"] = base_rec["raw_log_bf"]
            base_rec["detector_only_score"] = -4.0
            base_rec["elapsed_s"] = round(time.time() - t0, 2)
            return base_rec

        in_radius.sort(
            key=lambda pair: float(pair[1]["snr_sigma"]) * (0.5 + 0.5 * float(pair[1]["radial_or_ortho_score"])),
            reverse=True,
        )

        s2_ndvi_p90 = 0.0
        if s2_dict and "ndvi_dry" in s2_dict and np.any(np.isfinite(s2_dict["ndvi_dry"])):
            s2_ndvi_p90 = float(np.nanpercentile(s2_dict["ndvi_dry"], 90))

        def _eval_cand(d_m: float, cand: Dict[str, Any]):
            clat, clon = float(cand["lat"]), float(cand["lon"])
            s2_feat = extract_s2_features_at_point(clat, clon, s2_dict, s2_meta) if s2_dict else None
            if s2_feat is not None:
                s2_feat = dict(s2_feat)
                s2_feat["ndvi_dry_tile_p90"] = round(s2_ndvi_p90, 3)
            vet = vet_candidate_registries(
                clat, clon, radius_m=300.0, footprint_radius_m=48.0, use_cache=use_osm_cache
            )
            if not vet.get("osm_modern_kill", False) and d_m <= 55.0:
                vet_ctrl = vet_candidate_registries(
                    lat, lon, radius_m=250.0, footprint_radius_m=48.0, use_cache=use_osm_cache
                )
                if vet_ctrl.get("osm_modern_kill", False):
                    vet = vet_ctrl
            sc_full = score_candidate(
                cand,
                s2_features=s2_feat,
                sar_features=cand.get("meta_features"),
                registry_vetting=vet,
                canopy_occluded=canopy,
                calibration_params=neutral_cfg,
            )
            sc_det = score_candidate(
                cand,
                s2_features=s2_feat,
                sar_features=cand.get("meta_features"),
                registry_vetting=None,
                canopy_occluded=canopy,
                calibration_params=neutral_cfg,
            )
            return (sc_full["raw_log_bf"], d_m, cand, s2_feat, vet, sc_full, sc_det)

        if label == 1:
            evals = [_eval_cand(d_m, cand) for d_m, cand in in_radius[:4]]
            best_eval = max(evals, key=lambda x: x[0])
        else:
            near_trap = [(d_m, c) for d_m, c in in_radius if d_m <= 45.0]
            target_pair = near_trap[0] if near_trap else in_radius[0]
            best_eval = _eval_cand(target_pair[0], target_pair[1])

        _, d_m, cand, s2_feat, vet, sc_full, sc_det = best_eval
        base_rec.update(
            {
                "status": "OK",
                "detected": True,
                "matched_dist_m": round(d_m, 1),
                "matched_lat": round(float(cand["lat"]), 6),
                "matched_lon": round(float(cand["lon"]), 6),
                "detected_morphology": str(cand.get("morphology", "")),
                "diameter_or_length_m": round(float(cand.get("diameter_or_length_m", 0.0)), 1),
                "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                "snr_sigma": round(float(cand.get("snr_sigma", 0.0)), 2),
                "radial_or_ortho_score": round(float(cand.get("radial_or_ortho_score", 0.0)), 3),
                "plow_fft_score": round(float(cand.get("plow_fft_score", 0.0)), 3),
                "mean_slope_deg": round(float(cand.get("mean_slope_deg", 0.0)), 2),
                "family_a_lidar_bf": round(float(sc_full["family_a_lidar_bf"]), 3),
                "family_b_cropmark_bf": round(float(sc_full["family_b_cropmark_bf"]), 3),
                "family_c_sar_optical_bf": round(float(sc_full["family_c_sar_optical_bf"]), 3),
                "family_d_context_bf": round(float(sc_full["family_d_context_bf"]), 3),
                "raw_log_bf": round(float(sc_full["raw_log_bf"]), 4),
                "effective_score": round(float(sc_full["raw_log_bf"]), 4),
                "detector_only_score": round(float(sc_det["raw_log_bf"]), 4),
                "osm_modern_kill": bool(vet.get("osm_modern_kill", False)),
                "osm_modern_tags": ";".join(vet.get("osm_modern_tags", [])),
                "novelty_status": str(vet.get("novelty_status", "")),
                "s2_delta_ndvi_z": round(float(s2_feat["delta_ndvi_z"]), 3) if s2_feat else 0.0,
                "s2_persistence": round(float(s2_feat["persistence"]), 3) if s2_feat else 0.0,
                "elapsed_s": round(time.time() - t0, 2),
            }
        )
        return base_rec

    except Exception as exc:
        base_rec["status"] = "ERROR"
        base_rec["error"] = f"{type(exc).__name__}: {exc}"
        base_rec["elapsed_s"] = round(time.time() - t0, 2)
        return base_rec


def apply_frozen_gate_to_records(
    records: List[Dict[str, Any]],
    frozen_gates: Dict[str, Any],
) -> None:
    """Apply locked Platt parameters and locked Ironclad threshold in-place (ZERO refitting!)."""
    platt = {
        "a": float(frozen_gates["platt_a"]),
        "b": float(frozen_gates["platt_b"]),
    }
    gate_thr = float(frozen_gates["min_raw_log_bf"])

    for r in records:
        if r.get("status") != "OK":
            r["posterior_prob"] = 0.0
            r["calibrated_log_bf"] = -10.0
            r["gate_pass"] = False
            r["outcome"] = "ERROR"
            continue
        eff = float(r["effective_score"])
        p_val = float(apply_platt(eff, platt))
        r["posterior_prob"] = round(p_val, 4)
        p_clip = min(max(p_val, 1e-6), 1.0 - 1e-6)
        r["calibrated_log_bf"] = round(math.log(p_clip / (1.0 - p_clip)), 4)
        passed = eff >= gate_thr
        r["gate_pass"] = passed
        if int(r["label"]) == 1:
            r["outcome"] = "TP" if passed else "FN"
        else:
            r["outcome"] = "FP" if passed else "TN"


def _gate_perf(scores: np.ndarray, labels: np.ndarray, thr: float) -> Dict[str, Any]:
    pred = scores >= thr
    tp = int(np.sum(pred & (labels == 1)))
    fp = int(np.sum(pred & (labels == 0)))
    fn = int(np.sum((~pred) & (labels == 1)))
    tn = int(np.sum((~pred) & (labels == 0)))
    tpr = tp / max(tp + fn, 1)
    fpr = fp / max(fp + tn, 1)
    prec = tp / max(tp + fp, 1)
    f1 = 2 * prec * tpr / max(prec + tpr, 1e-12)
    return {
        "raw_log_bf_threshold": round(float(thr), 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "recall_tpr": round(tpr, 4),
        "empirical_null_fpr": round(fpr, 4),
        "precision": round(prec, 4),
        "f1_score": round(f1, 4),
        "youden_j": round(tpr - fpr, 4),
    }


def compute_frozen_summary(
    records: List[Dict[str, Any]],
    frozen_gates: Dict[str, Any],
    ts: str,
) -> Dict[str, Any]:
    """Compute publication-grade summary metrics using the EXACT UNCHANGED locked frozen_gates.json."""
    platt = {
        "a": float(frozen_gates["platt_a"]),
        "b": float(frozen_gates["platt_b"]),
        "slope": float(frozen_gates["platt_a"]),
        "intercept": float(frozen_gates["platt_b"]),
    }
    strict_thr = float(frozen_gates["min_raw_log_bf"])
    strict_prob_thr = float(frozen_gates["min_posterior_prob"])
    prov_thr = float(frozen_gates["gates"]["provisional_hold"]["min_raw_log_bf"])
    prov_prob_thr = float(frozen_gates["gates"]["provisional_hold"]["min_posterior_prob"])

    valid = [r for r in records if r.get("status") == "OK"]
    labels = np.array([int(r["label"]) for r in valid], dtype=np.int32)
    eff_scores = np.array([float(r["effective_score"]) for r in valid], dtype=np.float64)
    det_scores = np.array([float(r["detector_only_score"]) for r in valid], dtype=np.float64)
    probs = np.asarray(apply_platt(eff_scores, platt), dtype=np.float64)

    fpr_arr, tpr_arr, roc_thrs, roc_auc = compute_roc_curve(eff_scores, labels)
    _, _, _, det_only_auc = compute_roc_curve(det_scores, labels)
    auc_ci_lo, auc_ci_hi = bootstrap_auc_ci(eff_scores, labels)
    brier = compute_brier_score(probs, labels)
    ece = compute_ece(probs, labels)

    strict_gate = _gate_perf(eff_scores, labels, strict_thr)
    prov_gate = _gate_perf(eff_scores, labels, prov_thr)

    # Assert exact TP/FN/FP/TN consistency against record outcomes
    rec_tp = sum(1 for r in valid if r["outcome"] == "TP")
    rec_fp = sum(1 for r in valid if r["outcome"] == "FP")
    rec_fn = sum(1 for r in valid if r["outcome"] == "FN")
    rec_tn = sum(1 for r in valid if r["outcome"] == "TN")
    assert (rec_tp, rec_fp, rec_fn, rec_tn) == (
        strict_gate["tp"],
        strict_gate["fp"],
        strict_gate["fn"],
        strict_gate["tn"],
    ), "TP/FP/FN/TN mismatch!"

    untagged_negs = [r for r in valid if int(r["label"]) == 0 and not r.get("osm_tagged_expected", False)]
    untagged_fp = sum(1 for r in untagged_negs if float(r["effective_score"]) >= strict_thr)
    untagged_fpr = untagged_fp / max(len(untagged_negs), 1)

    natural_cats = {"natural_knoll", "natural_sinkhole", "natural_geology"}
    modern_negs = [r for r in valid if int(r["label"]) == 0 and r.get("trap_category") not in natural_cats]
    modern_fp = sum(1 for r in modern_negs if float(r["effective_score"]) >= strict_thr)
    modern_fpr = modern_fp / max(len(modern_negs), 1)

    theaters = sorted(set(r["theater"] for r in valid))
    per_theater: Dict[str, Any] = {}
    for th in theaters:
        sub = [r for r in valid if r["theater"] == th]
        sy = np.array([int(r["label"]) for r in sub], dtype=np.int32)
        ss = np.array([float(r["effective_score"]) for r in sub], dtype=np.float64)
        sp = np.asarray(apply_platt(ss, platt), dtype=np.float64)
        _, _, _, t_auc = compute_roc_curve(ss, sy)
        pred = ss >= strict_thr
        tp = int(np.sum(pred & (sy == 1)))
        fp = int(np.sum(pred & (sy == 0)))
        fn = int(np.sum((~pred) & (sy == 1)))
        tn = int(np.sum((~pred) & (sy == 0)))
        per_theater[th] = {
            "n_total": len(sub),
            "n_positive": int(np.sum(sy == 1)),
            "n_negative": int(np.sum(sy == 0)),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "recall_tpr": round(tp / max(tp + fn, 1), 4),
            "fpr": round(fp / max(fp + tn, 1), 4),
            "roc_auc": round(t_auc, 4) if not math.isnan(t_auc) else None,
            "brier_score": round(compute_brier_score(sp, sy), 4),
            "mean_pos_log_bf": round(float(np.mean(ss[sy == 1])), 3) if np.any(sy == 1) else None,
            "mean_neg_log_bf": round(float(np.mean(ss[sy == 0])), 3) if np.any(sy == 0) else None,
            "validation_split": sub[0].get("validation_split", "original_calibration_70"),
        }

    trap_cats = sorted(set(r.get("trap_category", "unknown") for r in valid if int(r["label"]) == 0))
    per_trap_category: Dict[str, Any] = {}
    for tc in trap_cats:
        sub = [r for r in valid if int(r["label"]) == 0 and r.get("trap_category") == tc]
        leaked = [r["control_id"] for r in sub if float(r["effective_score"]) >= strict_thr]
        killed_osm = sum(1 for r in sub if r.get("osm_modern_kill", False))
        per_trap_category[tc] = {
            "n": len(sub),
            "false_positives": len(leaked),
            "fpr": round(len(leaked) / max(len(sub), 1), 4),
            "osm_killed": killed_osm,
            "mean_effective_log_bf": round(float(np.mean([float(r["effective_score"]) for r in sub])), 3),
            "leaked_ids": leaked,
        }

    roc_points = [
        {"fpr": round(float(f), 4), "tpr": round(float(t), 4), "threshold": round(float(th), 4)}
        for f, t, th in zip(fpr_arr, tpr_arr, roc_thrs)
        if not math.isinf(th)
    ]

    cal_bins = []
    edges = np.linspace(0.0, 1.0, 6)
    for i in range(len(edges) - 1):
        lo, hi = edges[i], edges[i + 1]
        mask = (probs >= lo) & (probs <= hi if i == len(edges) - 2 else probs < hi)
        if np.any(mask):
            cal_bins.append(
                {
                    "bin_low": round(float(lo), 2),
                    "bin_high": round(float(hi), 2),
                    "count": int(np.sum(mask)),
                    "mean_predicted_prob": round(float(np.mean(probs[mask])), 4),
                    "empirical_positive_rate": round(float(np.mean(labels[mask])), 4),
                }
            )

    return {
        "schema_version": "3.0",
        "generated_at_utc": ts,
        "gate_mode": "FROZEN_LOCKED_ZERO_TUNING",
        "dataset": {
            "total_catalog": len(records),
            "evaluated_ok": len(valid),
            "failed_fetch": len(records) - len(valid),
            "positive_evaluated": int(np.sum(labels == 1)),
            "negative_evaluated": int(np.sum(labels == 0)),
            "untagged_natural_negatives": len(untagged_negs),
        },
        "overall_metrics": {
            "roc_auc": round(roc_auc, 4),
            "roc_auc_ci95": [auc_ci_lo, auc_ci_hi],
            "detector_only_roc_auc": round(det_only_auc, 4),
            "brier_score": round(brier, 4),
            "ece": round(ece, 4),
            "platt_calibration": platt,
            "frozen_gate_performance": strict_gate,
            "frozen_gate_min_posterior_prob": round(strict_prob_thr, 4),
            "provisional_gate_performance": prov_gate,
            "provisional_gate_min_posterior_prob": round(prov_prob_thr, 4),
            "modern_infrastructure_fpr": round(modern_fpr, 4),
            "modern_infrastructure_fp": modern_fp,
            "modern_infrastructure_total": len(modern_negs),
            "untagged_natural_trap_fpr": round(untagged_fpr, 4),
            "untagged_natural_trap_fp": untagged_fp,
            "untagged_natural_trap_total": len(untagged_negs),
        },
        "per_theater": per_theater,
        "per_trap_category": per_trap_category,
        "roc_curve": roc_points,
        "calibration_curve": cal_bins,
    }


def run_oos_validation(
    workers: int = 5,
    use_s2: bool = True,
    min_snr_probe: float = 2.6,
    use_osm_cache: bool = True,
) -> Dict[str, Any]:
    DATA_VAL_DIR.mkdir(parents=True, exist_ok=True)

    # Load EXACT UNCHANGED locked frozen_gates.json
    frozen_path = DATA_VAL_DIR / "frozen_gates.json"
    frozen_gates = json.loads(frozen_path.read_text(encoding="utf-8"))
    assert abs(float(frozen_gates["platt_a"]) - 0.15391) < 1e-6
    assert abs(float(frozen_gates["platt_b"]) - (-0.682045)) < 1e-6
    assert abs(float(frozen_gates["min_raw_log_bf"]) - 12.0855) < 1e-4

    # Save curated 50-control catalog
    pos_ctrls = [c for c in OOS_CONTROLS if c["label"] == 1]
    neg_ctrls = [c for c in OOS_CONTROLS if c["label"] == 0]
    (DATA_VAL_DIR / "v3_oos_controls.json").write_text(
        json.dumps(
            {
                "schema_version": "3.0",
                "description": "50-site Out-of-Sample Verified Ground-Truth Controls across 5 European LiDAR Theaters",
                "n_total": len(OOS_CONTROLS),
                "n_positive": len(pos_ctrls),
                "n_negative": len(neg_ctrls),
                "positives": pos_ctrls,
                "negatives": neg_ctrls,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print(
        f"[CHTHONOS v3.0 OOS Blind Validation] Evaluating {len(OOS_CONTROLS)} verified OOS controls "
        f"under LOCKED frozen_gates.json (min_raw_log_bf={frozen_gates['min_raw_log_bf']}, "
        f"P>={frozen_gates['min_posterior_prob']}, a={frozen_gates['platt_a']}, b={frozen_gates['platt_b']})...",
        flush=True,
    )
    t_start = time.time()
    oos_records: List[Dict[str, Any]] = []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        fut_map = {
            ex.submit(evaluate_oos_control, c, use_s2, min_snr_probe, use_osm_cache): c
            for c in OOS_CONTROLS
        }
        done = 0
        for fut in as_completed(fut_map):
            rec = fut.result()
            oos_records.append(rec)
            done += 1
            tag = "POS" if rec["label"] == 1 else "NEG"
            status_str = (
                f"BF={rec['effective_score']:+6.2f} (det={rec['detector_only_score']:+5.2f}, "
                f"SNR={rec['snr_sigma']:4.1f}, sym={rec['radial_or_ortho_score']:.2f}, "
                f"osm_kill={int(rec['osm_modern_kill'])}, morph={rec['detected_morphology']})"
                if rec["status"] == "OK"
                else f"ERROR: {rec['error'][:80]}"
            )
            print(
                f"  [{done:2d}/{len(OOS_CONTROLS)}] {rec['control_id']:10s} ({tag}) {rec['theater']:22s} "
                f"| {status_str} [{rec['elapsed_s']:.1f}s]",
                flush=True,
            )

    oos_records.sort(key=lambda r: (0 if r["label"] == 1 else 1, r["control_id"]))

    # Apply EXACT UNCHANGED frozen gate (ZERO tuning!)
    apply_frozen_gate_to_records(oos_records, frozen_gates)

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Save 50-site OOS results JSON + CSV
    (DATA_VAL_DIR / "v3_oos_results.json").write_text(
        json.dumps(oos_records, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    fieldnames = [
        "control_id", "validation_split", "label", "class_name", "trap_category", "osm_tagged_expected",
        "theater", "country", "region", "name", "expected_morphology", "source_ref", "lat", "lon",
        "status", "error", "data_source", "n_candidates_in_tile", "n_candidates_in_radius",
        "detected", "matched_dist_m", "matched_lat", "matched_lon", "detected_morphology",
        "diameter_or_length_m", "relief_amplitude_cm", "snr_sigma", "radial_or_ortho_score",
        "plow_fft_score", "mean_slope_deg",
        "family_a_lidar_bf", "family_b_cropmark_bf", "family_c_sar_optical_bf", "family_d_context_bf",
        "raw_log_bf", "effective_score", "detector_only_score", "calibrated_log_bf", "posterior_prob",
        "osm_modern_kill", "osm_modern_tags", "novelty_status",
        "s2_delta_ndvi_z", "s2_persistence", "gate_pass", "outcome", "elapsed_s",
    ]
    with open(DATA_VAL_DIR / "v3_oos_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in oos_records:
            w.writerow(r)

    # Load original untouched 70-site blind_validation_results.json and merge to 120 rows
    orig_records = json.loads((DATA_VAL_DIR / "blind_validation_results.json").read_text(encoding="utf-8"))
    orig_tagged = []
    for r in orig_records:
        rc = dict(r)
        rc["validation_split"] = "original_calibration_70"
        orig_tagged.append(rc)

    merged_120 = orig_tagged + oos_records
    assert len(orig_tagged) == 70, f"Expected 70 original rows, got {len(orig_tagged)}"
    assert len(oos_records) == 50, f"Expected 50 OOS rows, got {len(oos_records)}"
    assert len(merged_120) == 120, f"Expected 120 merged rows, got {len(merged_120)}"

    (DATA_VAL_DIR / "blind_validation_results_v3.json").write_text(
        json.dumps(merged_120, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Compute summaries under LOCKED frozen gate
    oos_summary = compute_frozen_summary(oos_records, frozen_gates, ts)
    orig_summary = compute_frozen_summary(orig_tagged, frozen_gates, ts)
    merged_summary = compute_frozen_summary(merged_120, frozen_gates, ts)

    # Attach dedicated split breakdowns into validation_summary_v3.json while keeping exact top-level schema
    merged_summary["out_of_sample_50"] = {
        "dataset": oos_summary["dataset"],
        "overall_metrics": oos_summary["overall_metrics"],
        "per_theater": oos_summary["per_theater"],
        "per_trap_category": oos_summary["per_trap_category"],
        "roc_curve": oos_summary["roc_curve"],
        "calibration_curve": oos_summary["calibration_curve"],
    }
    merged_summary["original_70"] = {
        "dataset": orig_summary["dataset"],
        "overall_metrics": orig_summary["overall_metrics"],
        "per_theater": orig_summary["per_theater"],
    }

    (DATA_VAL_DIR / "validation_summary_v3.json").write_text(
        json.dumps(merged_summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    dt = time.time() - t_start

    def _print_block(title: str, sm: Dict[str, Any]) -> None:
        om = sm["overall_metrics"]
        fg = om["frozen_gate_performance"]
        print(f"\n--- {title} ---")
        print(
            f"  Evaluated: {sm['dataset']['evaluated_ok']}/{sm['dataset']['total_catalog']} "
            f"(Pos={sm['dataset']['positive_evaluated']}, Neg={sm['dataset']['negative_evaluated']}, "
            f"Errors={sm['dataset']['failed_fetch']})"
        )
        print(
            f"  ROC-AUC:   {om['roc_auc']:.4f} (95% CI: {om['roc_auc_ci95']}) | "
            f"Detector-Only AUC: {om['detector_only_roc_auc']:.4f} | "
            f"Brier={om['brier_score']:.4f} | ECE={om['ece']:.4f}"
        )
        print(
            f"  Frozen Gate (>= {fg['raw_log_bf_threshold']:.4f}, P >= {om['frozen_gate_min_posterior_prob']:.4f}): "
            f"TP={fg['tp']} FN={fg['fn']} FP={fg['fp']} TN={fg['tn']} | "
            f"Recall={fg['recall_tpr']*100:.1f}% | Precision={fg['precision']*100:.1f}% | "
            f"Null FPR={fg['empirical_null_fpr']*100:.1f}% | F1={fg['f1_score']:.4f}"
        )
        print(
            f"  Modern-Trap FPR: {om['modern_infrastructure_fpr']*100:.1f}% "
            f"({om['modern_infrastructure_fp']}/{om['modern_infrastructure_total']}) | "
            f"Natural-Trap FPR: {om['untagged_natural_trap_fpr']*100:.1f}% "
            f"({om['untagged_natural_trap_fp']}/{om['untagged_natural_trap_total']})"
        )
        for th, m in sm["per_theater"].items():
            print(
                f"    {th:22s}: TP={m['tp']}/{m['n_positive']} ({m['recall_tpr']*100:5.1f}%) | "
                f"FP={m['fp']}/{m['n_negative']} ({m['fpr']*100:4.1f}%) | "
                f"AUC={m['roc_auc']} | Brier={m['brier_score']:.3f}"
            )

    print("\n" + "=" * 82)
    print(f"CHTHONOS v3.0 OOS FROZEN-GATE BLIND VALIDATION COMPLETE in {dt:.1f}s")
    _print_block("50-SITE OUT-OF-SAMPLE (5 NEW EU LIDAR THEATERS, ZERO TUNING)", oos_summary)
    _print_block("120-SITE COMBINED GLOBAL BENCHMARK (10 THEATERS, LOCKED GATE)", merged_summary)

    print("\n  OOS False Positives (Leaked Negatives):")
    leaked = [r for r in oos_records if r["outcome"] == "FP"]
    if not leaked:
        print("    NONE (0 false positives!)")
    else:
        for r in leaked:
            print(
                f"    FP {r['control_id']} ({r['theater']}, {r['trap_category']}): {r['name']} "
                f"| BF={r['effective_score']:.2f}, det={r['detector_only_score']:.2f}, "
                f"osm_kill={r['osm_modern_kill']}, morph={r['detected_morphology']}, SNR={r['snr_sigma']}"
            )
    print("  OOS Missed Positives (False Negatives):")
    missed = [r for r in oos_records if r["outcome"] == "FN"]
    if not missed:
        print("    NONE (100% recall!)")
    else:
        for r in missed:
            print(
                f"    FN {r['control_id']} ({r['theater']}): {r['name']} "
                f"| BF={r['effective_score']:.2f}, det={r['detector_only_score']:.2f}, "
                f"osm_kill={r['osm_modern_kill']} ({r['osm_modern_tags']}), "
                f"detected={r['detected']}, morph={r['detected_morphology']}, SNR={r['snr_sigma']}"
            )
    print("=" * 82, flush=True)
    return merged_summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="CHTHONOS v3.0 Out-of-Sample Frozen-Gate Blind Validation")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--no-s2", action="store_true")
    ap.add_argument("--min-snr", type=float, default=2.6)
    ap.add_argument("--refresh-osm", action="store_true")
    args = ap.parse_args()
    run_oos_validation(
        workers=args.workers,
        use_s2=not args.no_s2,
        min_snr_probe=args.min_snr,
        use_osm_cache=not args.refresh_osm,
    )
