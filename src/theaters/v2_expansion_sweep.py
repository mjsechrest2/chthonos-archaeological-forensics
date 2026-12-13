"""CHTHONOS v2.0 ("Operation Stratigraphy") — Wave 4 High-Yield Expansion Sweeper.

Executes Wave 4 expansion across all 6 proven v1.0 theaters using locked
`data/validation/frozen_gates.json`, strict >=500m exclusion from all v1.0 tiles
and candidates, and the winning `--flat-isolated` morphology filter:

  1. NETHERLANDS_AHN4    (CHT-NL-101..): 22 fresh Veluwe/Heuvelrug/Drenthe/Salland 0.5m tiles
  2. UK_ENGLAND_LIDAR    (CHT-UK-101..): 22 fresh New Forest/Dorset/NYM/Salisbury/Ashdown/Breckland/Northumberland 1m tiles
  3. SWITZERLAND_ALTI3D  (CHT-CH-101..): 16 fresh dead-flat (<5.5 deg) Bern/Zurich/Aargau/Thurgau/Vaud 0.5m tiles
  4. US_3DEP_LIDAR       (CHT-US-101..): 18 fresh AL/IN/IL/TN/MS/WI/NM 3DEP flat terrace/mesa tiles
  5. MENA_ARID           (CHT-MENA-101..): 20 fresh Jordan/Saudi/North Africa (Libya/Egypt/Morocco) arid tiles
  6. SOUTH_AMERICA_ANDEAN (CHT-SA-101..): z=18-ONLY pre-probed (placeholder_frac==0, slope<=6, ExG<=0.005) arid pampa tiles

Strict ownership:
  - src/theaters/v2_expansion_sweep.py
  - data/processed/v2_expansion_runs/{theater}.json
  - data/processed/v2_expansion_candidates.json / .csv
  - data/processed/v2_expansion_stats.json
  - data/processed/patches/CHT-*-1*.npz
"""

from __future__ import annotations

import argparse
import csv
import glob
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

import src.core.detectors as detectors_mod
from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    _esri_placeholder_fraction,
    fetch_ch_alti3d_dtm,
    fetch_ch_swissimage,
    fetch_cop_dem,
    fetch_esri_imagery,
    fetch_nl_ahn4_dtm,
    fetch_sentinel1_sar,
    fetch_sentinel2_cropmark,
    fetch_uk_ea_dtm,
    fetch_us_3dep_dtm,
    wgs84_to_pixel,
)
from src.core.detectors import detect_arid_optical_structures, detect_lidar_structures
from src.core.lidar_viz import compute_openness, compute_slrm, compute_svf, compute_vat_rgb
from src.core.registry_vetting import haversine_m, vet_candidate_registries

from src.theaters.europe_sweep import (
    _estimate_canopy_occlusion,
    _extract_lidar_patch,
    _fetch_candidate_optical,
    _passes_positive_archaeological_gate,
    _priority_rank,
    _crop_s2_patch,
)
from src.theaters.global_sweep import (
    _clean_registry_block,
    _crop_centered_2d,
    _estimate_canopy_fraction,
    _estimate_cop_dem_slope_deg,
    _estimate_green_crop_fraction,
    _fetch_valid_optical,
    _has_water_body,
    _is_esri_placeholder,
)

DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_PROCESSED / "patches"
RUNS_DIR = DATA_PROCESSED / "v2_expansion_runs"
OUT_CANDS_JSON = DATA_PROCESSED / "v2_expansion_candidates.json"
OUT_CANDS_CSV = DATA_PROCESSED / "v2_expansion_candidates.csv"
OUT_STATS_JSON = DATA_PROCESSED / "v2_expansion_stats.json"

THEATER_PREFIX = {
    "NETHERLANDS_AHN4": "CHT-NL",
    "UK_ENGLAND_LIDAR": "CHT-UK",
    "SWITZERLAND_ALTI3D": "CHT-CH",
    "US_3DEP_LIDAR": "CHT-US",
    "MENA_ARID": "CHT-MENA",
    "SOUTH_AMERICA_ANDEAN": "CHT-SA",
}

THEATER_LIDAR_SOURCE = {
    "NETHERLANDS_AHN4": "PDOK_AHN4_0.5m_DTM",
    "UK_ENGLAND_LIDAR": "EA_1m_DTM",
    "SWITZERLAND_ALTI3D": "swisstopo_ALTI3D_0.5m_DTM",
    "US_3DEP_LIDAR": "USGS_3DEP_1m_DTM",
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Load v1.0 Exclusion Coordinates (>=500m non-overlap guarantee)
# ---------------------------------------------------------------------------

def load_v1_exclusion_points() -> List[Tuple[float, float, str]]:
    pts: List[Tuple[float, float, str]] = []
    for p in glob.glob(str(DATA_PROCESSED / "*survey_zones*.json")):
        if "v2_" in Path(p).name:
            continue
        try:
            doc = json.loads(Path(p).read_text(encoding="utf-8"))
            for z in doc.get("zones", []):
                pts.append((float(z["lat"]), float(z["lon"]), str(z.get("zone_id", ""))))
        except Exception:
            pass
    for fname in ("europe_candidates.json", "global_candidates.json", "chthonos_final_survivors.json"):
        fp = DATA_PROCESSED / fname
        if not fp.exists():
            continue
        try:
            doc = json.loads(fp.read_text(encoding="utf-8"))
            items = doc.get("candidates", doc) if isinstance(doc, dict) else doc
            for c in items:
                pts.append((float(c["lat"]), float(c["lon"]), str(c.get("candidate_id", ""))))
        except Exception:
            pass
    return pts


def is_clear_of_v1(lat: float, lon: float, excl_pts: List[Tuple[float, float, str]], min_dist_m: float = 500.0) -> bool:
    for elat, elon, _ in excl_pts:
        if abs(lat - elat) > 0.02 or abs(lon - elon) > 0.03:
            continue
        if haversine_m(lat, lon, elat, elon) < min_dist_m:
            return False
    return True


# ---------------------------------------------------------------------------
# Wave 4 Fresh Zone Catalogs (All >= 500m from v1.0 tiles)
# ---------------------------------------------------------------------------

def get_nl_wave4_zones() -> List[Dict[str, Any]]:
    raw = [
        ("NLW4-01", "Gelderland - Veluwe (Ermelosche Heide / Drie Woods)", 52.278, 5.665, "dense_forest_heath"),
        ("NLW4-02", "Gelderland - Veluwe (Garderen / Solsche Gat Woods)", 52.226, 5.695, "dense_beech_forest"),
        ("NLW4-03", "Gelderland - Veluwe (Kootwijkerveld / Assel Woods)", 52.192, 5.812, "dense_forest_heath"),
        ("NLW4-04", "Gelderland - Veluwe (Hoog Soeren North / Berg en Dal)", 52.256, 5.875, "dense_forest_canopy"),
        ("NLW4-05", "Gelderland - Veluwe (Vaassen / Gortelsche Bosch)", 52.295, 5.915, "dense_forest_canopy"),
        ("NLW4-06", "Gelderland - Veluwe (Epe / Renderklippen Woods)", 52.368, 5.978, "heath_woodland_mosaic"),
        ("NLW4-07", "Gelderland - Veluwe (Tongeren / Wisselsche Bosch)", 52.345, 5.912, "dense_forest_canopy"),
        ("NLW4-08", "Gelderland - Veluwe (Elspeet / Stakenberg Heath Woods)", 52.298, 5.765, "dense_forest_heath"),
        ("NLW4-09", "Gelderland - Veluwe (Harskamp / Otterlosche Bosch)", 52.118, 5.758, "dense_forest_canopy"),
        ("NLW4-10", "Gelderland - Veluwe (Planken Wambuis / Reemst Woods)", 52.042, 5.818, "dense_forest_heath"),
        ("NLW4-11", "Gelderland - Veluwe (Wolfheze / Bilderberg Woods)", 52.008, 5.802, "dense_forest_canopy"),
        ("NLW4-12", "Gelderland - Veluwe (Deelerwoud / Hoenderloo South)", 52.088, 5.912, "heath_woodland_mosaic"),
        ("NLW4-13", "Utrecht - Utrechtse Heuvelrug (Leersumse Veld Woods)", 52.025, 5.418, "dense_forest_heath"),
        ("NLW4-14", "Utrecht - Utrechtse Heuvelrug (Doorn / Kaapse Bossen)", 52.042, 5.362, "dense_forest_canopy"),
        ("NLW4-15", "Utrecht - Utrechtse Heuvelrug (Soesterduinen / Den Treek)", 52.115, 5.335, "dense_forest_heath"),
        ("NLW4-16", "Utrecht - Utrechtse Heuvelrug (Rhenen / Kwintelooijen Woods)", 51.982, 5.535, "dense_forest_canopy"),
        ("NLW4-17", "Overijssel - Sallandse Heuvelrug (Holterberg Woods)", 52.312, 6.425, "heath_woodland_mosaic"),
        ("NLW4-18", "Overijssel - Sallandse Heuvelrug (Haarlerberg / Nijverdal)", 52.352, 6.418, "heath_woodland_mosaic"),
        ("NLW4-19", "Drenthe - Boswachterij Anloo / Kniphorstbosch", 53.048, 6.678, "dense_forest_heath"),
        ("NLW4-20", "Drenthe - Boswachterij Exloo / Odoorn Hondsrug", 52.872, 6.845, "dense_forest_canopy"),
        ("NLW4-21", "Drenthe - Boswachterij Hooghalen / Hijkerveld Woods", 52.905, 6.512, "dense_forest_heath"),
        ("NLW4-22", "Drenthe - Dwingelderveld / Lhee Woods", 52.815, 6.395, "heath_woodland_mosaic"),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "NETHERLANDS_AHN4",
            "country": "Netherlands",
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300,
            "res_m": 0.5,
            "area_km2": 0.36,
            "landcover": lc,
        }
        for zid, reg, lat, lon, lc in raw
    ]


def get_uk_wave4_zones() -> List[Dict[str, Any]]:
    raw = [
        ("UKW4-01", "Hampshire - New Forest (Bratley / Ridley Plain Heath)", 50.875, -1.695, "open_heath"),
        ("UKW4-06", "Dorset - Purbeck (Studland / Godlingston Heath)", 50.648, -1.975, "open_heath"),
        ("UKW4-13", "North Yorkshire - North York Moors (Westerdale Moor)", 54.428, -0.965, "open_moor"),
        ("UKW4-10", "Wiltshire - Salisbury Plain (Tilshead / Chitterne Down)", 51.225, -2.015, "chalk_downland"),
        ("UKW4-18", "East Sussex - Ashdown Forest (Wych Cross / Chelwood Heath)", 51.068, 0.032, "open_heath"),
        ("UKW4-19", "Norfolk - Breckland (Weeting Heath / Santon Downham)", 52.465, 0.622, "heath_woodland"),
        ("UKW4-21", "Northumberland - Roman Frontier (Simonside / Harwood Forest)", 55.265, -2.025, "moor_woodland"),
        ("UKW4-02", "Hampshire - New Forest (Ibsley Common / Rockford Heath)", 50.895, -1.755, "open_heath"),
        ("UKW4-08", "Dorset - Wareham (Morden Bog / Decoy Heath)", 50.748, -2.118, "heath_woodland"),
        ("UKW4-14", "North Yorkshire - North York Moors (Glaisdale Rigg Moor)", 54.432, -0.825, "open_moor"),
        ("UKW4-09", "Dorset - Cranborne Chase (Pentridge / Oakley Down)", 50.945, -1.935, "chalk_downland"),
        ("UKW4-15", "North Yorkshire - North York Moors (Lockton High Moor)", 54.342, -0.662, "open_moor"),
        ("UKW4-03", "Hampshire - New Forest (Hinchelsea Moor / Wilverley)", 50.802, -1.648, "open_heath"),
        ("UKW4-11", "Wiltshire - Salisbury Plain (Bulford / Silk Hill Down)", 51.208, -1.725, "chalk_downland"),
        ("UKW4-22", "Northumberland - Roman Frontier (Wark Forest / Chirdon Moor)", 55.105, -2.355, "open_moor"),
        ("UKW4-07", "Dorset - Purbeck (Povington / Lulworth Heath)", 50.642, -2.165, "open_heath"),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "UK_ENGLAND_LIDAR",
            "country": "United Kingdom",
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 400,
            "res_m": 1.0,
            "area_km2": 0.64,
            "landcover": lc,
        }
        for zid, reg, lat, lon, lc in raw
    ]


def get_ch_wave4_zones() -> List[Dict[str, Any]]:
    raw = [
        ("CHW4-01", "Bern - Forst / Bottigen Flat Plateau Forest", 46.932, 7.342, "flat_plateau_forest"),
        ("CHW4-06", "Zurich - Hardwald / Dietlikon Flat Gravel Forest", 47.438, 8.602, "flat_plateau_forest"),
        ("CHW4-10", "Aargau - Unterlunkhofen / Birmensdorf Moraine Woods", 47.318, 8.402, "flat_plateau_forest"),
        ("CHW4-13", "Thurgau - Seerucken / Mullheim Flat Plateau Woods", 47.628, 9.015, "flat_plateau_forest"),
        ("CHW4-15", "Vaud - Jorat / Froideville Flat Plateau Forest", 46.605, 6.705, "flat_plateau_forest"),
        ("CHW4-02", "Bern - Grauholz / Moosseedorf Flat Terrace Woods", 47.008, 7.515, "flat_plateau_forest"),
        ("CHW4-07", "Zurich - Rafzerfeld / Eglisau Rhine Terrace Woods", 47.588, 8.515, "flat_plateau_forest"),
        ("CHW4-11", "Aargau - Lenzburg / Staufen Flat Forest Plateau", 47.382, 8.155, "flat_plateau_forest"),
        ("CHW4-03", "Bern - Ins / Erlach Moraine Plateau Woods", 47.022, 7.115, "flat_plateau_forest"),
        ("CHW4-08", "Zurich - Bulach / Hochfelden Flat Moraine Woods", 47.528, 8.508, "flat_plateau_forest"),
        ("CHW4-12", "Aargau - Mohlin / Wallbach Rhine Terrace Forest", 47.568, 7.875, "flat_plateau_forest"),
        ("CHW4-16", "Vaud - Cossonay / La Sarraz Flat Moraine Woods", 46.638, 6.495, "flat_plateau_forest"),
        ("CHW4-04", "Bern - Oberbalm / Konizberg Flat Plateau Woods", 46.908, 7.395, "flat_plateau_forest"),
        ("CHW4-14", "Thurgau - Seerucken / Ermatingen Flat Plateau Woods", 47.652, 9.095, "flat_plateau_forest"),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "SWITZERLAND_ALTI3D",
            "country": "Switzerland",
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300,
            "res_m": 0.5,
            "area_km2": 0.36,
            "landcover": lc,
        }
        for zid, reg, lat, lon, lc in raw
    ]


def get_us_wave4_zones() -> List[Dict[str, Any]]:
    raw = [
        ("USW4-01", "Alabama - Black Warrior River / Moundville East Terrace", 33.012, -87.585),
        ("USW4-04", "Indiana - Wabash / Angel Mounds East Wooded Terrace", 37.945, -87.415),
        ("USW4-07", "Illinois - American Bottom / Cahokia Bluff North", 38.755, -89.945),
        ("USW4-10", "Tennessee - Pinson / South Fork Forked Deer Terrace", 35.485, -88.655),
        ("USW4-13", "Mississippi - Emerald Mound / Coles Creek Loess Bluff", 31.642, -91.245),
        ("USW4-15", "Wisconsin - Aztalan / Crawfish River North Terrace", 43.118, -88.858),
        ("USW4-17", "New Mexico - Chaco / Fajada Mesa North Bench", 35.965, -107.515),
        ("USW4-02", "Alabama - Black Warrior River / Fosters Wooded Terrace", 33.078, -87.645),
        ("USW4-05", "Indiana - Mounds SP / White River North Terrace", 40.145, -85.595),
        ("USW4-09", "Illinois - Kincaid / Massac Creek Wooded Terrace", 37.095, -88.495),
        ("USW4-11", "Tennessee - Shiloh / Lick Creek Wooded Terrace", 35.125, -88.325),
        ("USW4-18", "New Mexico - Aztec / Animas River Mesa Top", 36.855, -107.915),
        ("USW4-03", "Alabama - Black Warrior River / Havana Wooded Terrace", 32.915, -87.635),
        ("USW4-14", "Mississippi - Natchez / St. Catherine Creek Terrace", 31.595, -91.285),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "US_3DEP_LIDAR",
            "country": "United States",
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 500,
            "res_m": 1.0,
            "area_km2": 1.0,
        }
        for zid, reg, lat, lon in raw
    ]


def get_mena_wave4_zones() -> List[Dict[str, Any]]:
    raw = [
        # Interleaved Jordan + Saudi Mustatils/Kites + North Africa (Libya/Egypt/Morocco)
        ("MENAW4-01", "Jordan", "Harrat al-Sham - Burqu North Basalt Plain", 32.635, 37.915),
        ("MENAW4-07", "Saudi Arabia", "Harrat Khaybar - Central West Mustatil Plain", 25.835, 39.915),
        ("MENAW4-15", "Libya", "Fezzan - Wadi al-Ajal / Germa Escarpment Tumuli", 26.525, 13.065),
        ("MENAW4-02", "Jordan", "Harrat al-Sham - Burqu East Kite Field", 32.575, 37.985),
        ("MENAW4-08", "Saudi Arabia", "Harrat Khaybar - South Mustatil & Kite Field", 25.645, 40.065),
        ("MENAW4-17", "Egypt", "Western Desert - Kharga Oasis North Escarpment", 25.565, 30.615),
        ("MENAW4-03", "Jordan", "Harrat al-Sham - Wisad Pools West Lava Plateau", 31.935, 37.495),
        ("MENAW4-10", "Saudi Arabia", "Harrat Uwayrid - South Plateau Mustatil Zone", 26.615, 37.655),
        ("MENAW4-19", "Morocco", "Anti-Atlas South - Tata / Akka Prehistoric Tumuli Plain", 29.425, -8.185),
        ("MENAW4-04", "Jordan", "Harrat al-Sham - Wadi al-Qattafi North Mesas", 31.915, 37.385),
        ("MENAW4-11", "Saudi Arabia", "AlUla North - Sandstone & Basalt Funerary Plain", 26.915, 38.125),
        ("MENAW4-16", "Libya", "Fezzan - Messak Settafet Stone Enclosure Plateau", 26.285, 12.645),
        ("MENAW4-12", "Saudi Arabia", "AlUla East - Tayma Approach Mustatil Corridor", 26.875, 38.345),
        ("MENAW4-20", "Morocco", "Draa Valley East - Zagora / Tazzarine Stone Enclosures", 30.685, -5.545),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "MENA_ARID",
            "country": country,
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 450,
            "area_km2": 0.81,
        }
        for zid, country, reg, lat, lon in raw
    ]


def get_sa_probe_candidates() -> List[Dict[str, Any]]:
    """Targeted Peru/Chile arid desert-margin strips where Esri serves crisp real z=18 imagery."""
    raw = [
        # Verified & nearby Trujillo / Moche / Huanchaco / Salaverry arid desert pampas (Peru)
        ("SAW4-01", "Peru", "La Libertad - Moche East Desert Pampa", -8.110, -78.950),
        ("SAW4-02", "Peru", "La Libertad - Moche Pampa La Esperanza North", -8.045, -79.015),
        ("SAW4-03", "Peru", "La Libertad - Moche Huanchaco Arid Terrace", -8.065, -79.085),
        ("SAW4-04", "Peru", "La Libertad - Moche Cerro Blanco Dry Bench", -8.145, -78.965),
        ("SAW4-05", "Peru", "La Libertad - Salaverry / Alto Moche Desert Pampa", -8.185, -78.955),
        ("SAW4-06", "Peru", "La Libertad - Chicama / El Brujo South Pampa", -7.955, -79.185),
        # Arica / Lluta / Azapa / Chaca arid geoglyph & desert pampa terraces (Chile)
        ("SAW4-07", "Chile", "Arica - Lluta / Azapa North Arid Terrace", -18.440, -70.270),
        ("SAW4-08", "Chile", "Arica - Azapa South High Desert Pampa", -18.520, -70.270),
        ("SAW4-09", "Chile", "Arica - Lluta East Geoglyph Pampa", -18.415, -70.215),
        ("SAW4-10", "Chile", "Arica - Azapa East Dry Pampa Bench", -18.515, -70.205),
        ("SAW4-11", "Chile", "Arica - Pampa Chacalluta Arid Plain", -18.375, -70.295),
        ("SAW4-12", "Chile", "Arica - Cerro Sombrero South Dry Pampa", -18.555, -70.245),
        # Calama / Rio Loa / Topater / Lasana Atacama arid pampas (Chile)
        ("SAW4-13", "Chile", "Antofagasta - Calama / Topater Arid Pampa", -22.485, -68.895),
        ("SAW4-14", "Chile", "Antofagasta - Calama North / Rio Loa Pampa", -22.420, -68.890),
        ("SAW4-15", "Chile", "Antofagasta - Calama SW Atacama Desert Plain", -22.500, -68.970),
        ("SAW4-16", "Chile", "Antofagasta - Calama East / Yalquincha Dry Bench", -22.445, -68.855),
        ("SAW4-17", "Chile", "Antofagasta - Calama South Desert Terrace", -22.525, -68.915),
        ("SAW4-18", "Chile", "Antofagasta - Calama West Pampa Margin", -22.465, -68.985),
        # Antofagasta / Mejillones / Iquique / Alto Hospicio arid pampas (Chile)
        ("SAW4-19", "Chile", "Antofagasta - La Chimba North Arid Pampa", -23.610, -70.360),
        ("SAW4-20", "Chile", "Antofagasta - Coloso East Desert Pampa", -23.690, -70.360),
        ("SAW4-21", "Chile", "Antofagasta - La Negra Arid Desert Bench", -23.745, -70.325),
        ("SAW4-22", "Chile", "Tarapaca - Alto Hospicio East Desert Pampa", -20.265, -70.055),
        ("SAW4-23", "Chile", "Tarapaca - Santa Rosa / Molle Arid Pampa", -20.305, -70.065),
        # Tacna / Arequipa / Ica / Nazca / Lima desert margins (Peru)
        ("SAW4-24", "Peru", "Tacna - Pampa Los Palos North Arid Plain", -18.065, -70.295),
        ("SAW4-25", "Peru", "Tacna - Pocollay East Arid Terrace", -17.985, -70.185),
        ("SAW4-26", "Peru", "Arequipa - La Joya East Arid Desert Bench", -16.445, -71.665),
        ("SAW4-27", "Peru", "Ica - Paracas / Pampa Villacuri Arid Plain", -13.985, -75.815),
        ("SAW4-28", "Peru", "Ica - Nazca East / Paredones Arid Bench", -14.845, -74.915),
        ("SAW4-29", "Peru", "Lima - Pachacamac / Lurin South Arid Terrace", -12.245, -76.865),
        ("SAW4-30", "Peru", "Lambayeque - Chiclayo / Pomalca Arid Margin", -6.785, -79.765),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "SOUTH_AMERICA_ANDEAN",
            "country": country,
            "region": reg,
            "lat": lat,
            "lon": lon,
            "half_size_m": 400,
            "area_km2": 0.64,
        }
        for zid, country, reg, lat, lon in raw
    ]


# ---------------------------------------------------------------------------
# Optional v2 Rectilinear Detector Hook
# ---------------------------------------------------------------------------

def _detect_lidar_with_v2(dtm: np.ndarray, px_m: float, meta: Dict[str, Any], min_snr: float = 3.2, max_candidates: int = 28) -> List[Dict[str, Any]]:
    dets = detect_lidar_structures(dtm, px_m, meta, min_snr=min_snr, max_candidates=max_candidates)
    v2_fn = getattr(detectors_mod, "detect_rectilinear_earthworks_v2", None)
    if callable(v2_fn):
        try:
            v2_dets = v2_fn(dtm, px_m, meta)
            if isinstance(v2_dets, list):
                dets.extend(v2_dets)
        except Exception:
            pass
    return dets


# ---------------------------------------------------------------------------
# Patch Saving Helper
# ---------------------------------------------------------------------------

def _save_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


# ---------------------------------------------------------------------------
# European LiDAR Theater Runner (NL / UK / CH) with --flat-isolated
# ---------------------------------------------------------------------------

def _fetch_eu_dtm(zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    th = zone["theater"]
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone.get("half_size_m", 300))
    res_m = float(zone.get("res_m", 0.5))
    if th == "NETHERLANDS_AHN4":
        return fetch_nl_ahn4_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if th == "UK_ENGLAND_LIDAR":
        return fetch_uk_ea_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if th == "SWITZERLAND_ALTI3D":
        return fetch_ch_alti3d_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    raise ValueError(th)


def run_eu_lidar_theater(
    theater: str,
    zones: List[Dict[str, Any]],
    cal: Dict[str, Any],
    excl_pts: List[Tuple[float, float, str]],
    max_forward: int = 18,
    max_per_zone: int = 2,
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    clean_zones = [z for z in zones if is_clear_of_v1(float(z["lat"]), float(z["lon"]), excl_pts, 500.0)]
    _log(f"\n=== [V2 WAVE 4] {theater}: {len(clean_zones)}/{len(zones)} fresh tiles (>500m from v1.0) ===")

    max_slope_ch = 5.5 if theater == "SWITZERLAND_ALTI3D" else 7.8

    def _screen_one(z: Dict[str, Any]):
        zid = z["zone_id"]
        zstat = {
            "zone_id": zid, "theater": theater, "region": z["region"],
            "lat": z["lat"], "lon": z["lon"], "ok": False, "area_km2": 0.0,
            "raw_detections": 0, "vetted_count": 0, "auto_killed_modern": 0,
            "auto_killed_known": 0, "uncharted_hits": 0, "error": None,
        }
        try:
            dtm, meta = _fetch_eu_dtm(z)
        except Exception as exc:
            zstat["error"] = str(exc)
            return zstat, [], None
        px_m = float(meta.get("pixel_size_m", z.get("res_m", 0.5)))
        valid_mask = np.isfinite(dtm)
        if float(np.mean(valid_mask)) < 0.50:
            zstat["error"] = "low_valid_frac"
            return zstat, [], None
        zstat["ok"] = True
        zstat["area_km2"] = round(float(np.sum(valid_mask) * (px_m ** 2) / 1e6), 4)
        raw_dets = _detect_lidar_with_v2(dtm, px_m, meta, min_snr=3.2, max_candidates=28)
        zstat["raw_detections"] = len(raw_dets)
        tile_slrm = compute_slrm(dtm.astype(np.float32), px_m, radius_m=15.0)

        h, w = dtm.shape
        filtered = []
        for d in raw_dets:
            r, c = int(d["row"]), int(d["col"])
            diam = float(d.get("diameter_or_length_m", 30.0))
            margin_px = int(round(max(46.0, 0.95 * diam) / px_m))
            if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
                continue
            if float(d.get("mean_slope_deg", 0.0)) > max_slope_ch:
                continue
            if not is_clear_of_v1(float(d["lat"]), float(d["lon"]), excl_pts, 500.0):
                continue
            if not _passes_positive_archaeological_gate(d, dtm, tile_slrm, px_m, flat_isolated=True):
                continue
            d["_zone"] = z
            d["_zone_id"] = zid
            d["_priority"] = _priority_rank(d)
            filtered.append(d)

        filtered.sort(key=lambda x: x["_priority"], reverse=True)
        selected = filtered[:6]
        zstat["vetted_count"] = len(selected)
        _log(f"  [S1] {zid:7s} | {zstat['area_km2']:.2f} km² | raw={len(raw_dets):2d} pass_flat_iso={len(selected)}")
        return zstat, selected, (dtm, meta)

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for zstat, dets, dtm_pair in ex.map(_screen_one, clean_zones):
            zid = zstat["zone_id"]
            zone_logs_map[zid] = zstat
            if dtm_pair is not None and dets:
                dtm_store[zid] = dtm_pair
            all_to_vet.extend(dets)

    def _vet_one(det: Dict[str, Any]):
        diam = float(det.get("diameter_or_length_m", 30.0))
        fp_rad = max(32.0, min(62.0, 0.55 * diam))
        try:
            reg = vet_candidate_registries(
                float(det["lat"]), float(det["lon"]),
                radius_m=500.0, footprint_radius_m=fp_rad,
                known_match_threshold_m=150.0, use_cache=True,
            )
        except Exception:
            reg = {"nhle_nearest_m": None, "nrhp_nearest_m": None, "wikidata_nearest_m": None,
                   "osm_historic_nearest_m": None, "osm_modern_kill": False,
                   "osm_modern_tags": [], "novelty_status": "UNCHARTED_CANDIDATE"}
        pre = score_candidate(det, s2_features=None, sar_features=None, registry_vetting=reg,
                              canopy_occluded=False, calibration_params=cal)
        return det, reg, pre

    uncharted: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for det, reg, pre in ex.map(_vet_one, all_to_vet):
            zid = det["_zone_id"]
            st = reg.get("novelty_status", "UNCHARTED_CANDIDATE")
            if reg.get("osm_modern_kill") or st == "MUNDANE_MODERN_KILL":
                zone_logs_map[zid]["auto_killed_modern"] += 1
                continue
            if st in ("KNOWN_REGISTRY_MATCH", "KNOWN_MONUMENT"):
                zone_logs_map[zid]["auto_killed_known"] += 1
                continue
            zone_logs_map[zid]["uncharted_hits"] += 1
            uncharted.append((det, reg, pre))

    uncharted.sort(key=lambda t: float(t[2]["raw_log_bf"]) * 0.7 + float(t[0]["_priority"]) * 0.3, reverse=True)
    deduped = []
    zcounts: Dict[str, int] = {}
    for item in uncharted:
        lat, lon = float(item[0]["lat"]), float(item[0]["lon"])
        if any(haversine_m(lat, lon, float(p[0]["lat"]), float(p[0]["lon"])) < 80.0 for p in deduped):
            continue
        zid = item[0]["_zone_id"]
        if zcounts.get(zid, 0) >= max_per_zone:
            continue
        if float(item[2]["raw_log_bf"]) < 10.0:
            continue
        deduped.append(item)
        zcounts[zid] = zcounts.get(zid, 0) + 1
        if len(deduped) >= max_forward:
            break

    # Fetch S2 once per needed zone
    needed_zones = {item[0]["_zone_id"]: item[0]["_zone"] for item in deduped}
    s2_store: Dict[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]] = {}

    def _fetch_s2(z: Dict[str, Any]):
        try:
            d, m = fetch_sentinel2_cropmark(float(z["lat"]), float(z["lon"]), half_size_m=float(z.get("half_size_m", 300)) + 80.0, res_m=10.0, use_cache=True)
            return z["zone_id"], (d, m)
        except Exception:
            return z["zone_id"], None

    if needed_zones:
        with ThreadPoolExecutor(max_workers=min(4, len(needed_zones))) as ex:
            for zid, b in ex.map(_fetch_s2, needed_zones.values()):
                s2_store[zid] = b

    prefix = THEATER_PREFIX[theater]
    final_cands: List[Dict[str, Any]] = []

    def _enrich(args_tup):
        cid, det, reg = args_tup
        z = det["_zone"]
        zid = z["zone_id"]
        dtm, dtm_meta = dtm_store[zid]
        lat, lon = float(det["lat"]), float(det["lon"])
        diam = float(det.get("diameter_or_length_m", 30.0))
        px_m = float(dtm_meta.get("pixel_size_m", z.get("res_m", 0.5)))
        patch_half_m = max(95.0, min(160.0, round(diam * 1.45 / 5.0) * 5.0))
        lpatch = _extract_lidar_patch(dtm, px_m, int(det["row"]), int(det["col"]), patch_half_m)
        if lpatch is None:
            return None
        opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(theater, lat, lon, half_size_m=patch_half_m)
        canopy_occ, canopy_frac = _estimate_canopy_occlusion(opt_rgb, z.get("landcover", ""))
        s2_b = s2_store.get(zid)
        s2_d, s2_m = s2_b if s2_b else (None, None)
        s2_feats = extract_s2_features_at_point(lat, lon, s2_d, s2_m)
        s2_dn, s2_sw = _crop_s2_patch(s2_d, s2_m, lat, lon, patch_half_m)
        scores = score_candidate(det, s2_features=s2_feats, sar_features=None, registry_vetting=reg,
                                 canopy_occluded=canopy_occ, calibration_params=cal)
        if float(scores["raw_log_bf"]) < 10.5:
            return None
        sources = [THEATER_LIDAR_SOURCE[theater]]
        if s2_d is not None:
            sources.append("Sentinel2_L2A")
        if opt_src:
            sources.append(opt_src)
        npz_rel = _save_npz(cid, {
            "dtm": lpatch["dtm"], "slrm": lpatch["slrm"], "svf": lpatch["svf"],
            "openness_pos": lpatch["openness_pos"], "vat": lpatch["vat"],
            "optical_rgb": opt_rgb, "s2_delta_ndvi": s2_dn, "s2_swir": s2_sw,
            "meta": json.dumps({
                "candidate_id": cid, "pixel_size_m": px_m,
                "optical_pixel_size_m": float(opt_meta.get("pixel_size_m", 0.35)) if opt_meta else 0.35,
                "patch_half_m": patch_half_m, "lat": round(lat, 6), "lon": round(lon, 6),
                "zone_id": zid, "theater": theater, "optical_source": opt_src,
                "canopy_fraction": canopy_frac, "s2_features": s2_feats,
            }),
        })
        return {
            "candidate_id": cid, "theater": theater, "country": z["country"],
            "region": z["region"], "zone_id": zid,
            "lat": round(lat, 6), "lon": round(lon, 6),
            "morphology": det["morphology"],
            "diameter_or_length_m": round(float(det["diameter_or_length_m"]), 1),
            "width_m": round(float(det["width_m"]), 1),
            "relief_amplitude_cm": round(float(det["relief_amplitude_cm"]), 1),
            "canopy_occluded": bool(canopy_occ),
            "data_sources": sources, "scores": scores,
            "registry_vetting": _clean_registry_block(reg),
            "redteam_status": "PENDING", "redteam_reason": "",
            "plate_path": f"docs/plates/{cid}.jpg", "tile_npz_path": npz_rel,
        }

    tasks = [(f"{prefix}-{idx:03d}", det, reg) for idx, (det, reg, _) in enumerate(deduped, start=101)]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(_enrich, tasks):
            if res is not None:
                final_cands.append(res)

    final_cands.sort(key=lambda c: c["candidate_id"])
    zlogs = list(zone_logs_map.values())
    stats = {
        "theater": theater, "wave": "v2_expansion_wave4",
        "tiles_attempted": len(clean_zones),
        "tiles_screened": sum(1 for s in zlogs if s["ok"]),
        "total_area_km2": round(sum(s["area_km2"] for s in zlogs), 3),
        "raw_detections": sum(s["raw_detections"] for s in zlogs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zlogs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zlogs),
        "forwarded_to_redteam": len(final_cands),
        "elapsed_s": round(time.time() - t0, 1),
    }
    _write_theater_run(theater, final_cands, stats)
    return final_cands, stats


# ---------------------------------------------------------------------------
# US 3DEP Theater Runner (Flat-isolated + water exclusion + no Mima mounds)
# ---------------------------------------------------------------------------

def run_us_theater(
    zones: List[Dict[str, Any]],
    cal: Dict[str, Any],
    excl_pts: List[Tuple[float, float, str]],
    max_forward: int = 16,
    workers: int = 3,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    clean_zones = [z for z in zones if is_clear_of_v1(float(z["lat"]), float(z["lon"]), excl_pts, 500.0)]
    _log(f"\n=== [V2 WAVE 4] US_3DEP_LIDAR: {len(clean_zones)}/{len(zones)} fresh tiles (>500m from v1.0) ===")

    stats = {
        "theater": "US_3DEP_LIDAR", "wave": "v2_expansion_wave4",
        "tiles_attempted": len(clean_zones), "tiles_screened": 0,
        "total_area_km2": 0.0, "raw_detections": 0,
        "auto_killed_modern": 0, "auto_killed_known": 0,
        "forwarded_to_redteam": 0, "elapsed_s": 0.0,
    }

    def _run_one_us(z: Dict[str, Any]):
        zid = z["zone_id"]
        lat, lon = float(z["lat"]), float(z["lon"])
        half_m = float(z.get("half_size_m", 500))
        try:
            dtm, dtm_meta = fetch_us_3dep_dtm(lat, lon, half_size_m=half_m, res_m=1.0, use_cache=True)
        except Exception as exc:
            _log(f"  [ERR] {zid}: {exc}")
            return [], False, 0.0, 0, 0, 0
        valid_mask = np.isfinite(dtm)
        if float(np.mean(valid_mask)) < 0.45:
            return [], False, 0.0, 0, 0, 0
        pix_m = float(dtm_meta.get("pixel_size_m", 1.0))
        area_km2 = round(float(np.sum(valid_mask) * (pix_m ** 2) / 1e6), 4)
        raw_cands = _detect_lidar_with_v2(dtm, pix_m, dtm_meta, min_snr=3.3, max_candidates=20)
        tile_slrm = compute_slrm(dtm.astype(np.float32), pix_m, radius_m=15.0)
        small_cnt = sum(1 for c in raw_cands if c.get("morphology") == "barrow_mound" and float(c.get("diameter_or_length_m", 0)) <= 16.0)

        promising = []
        for c in raw_cands:
            if not is_clear_of_v1(float(c["lat"]), float(c["lon"]), excl_pts, 500.0):
                continue
            morph = str(c.get("morphology", ""))
            if morph == "linear_earthwork":
                continue
            if float(c.get("mean_slope_deg", 0.0)) > 8.5 or float(c.get("tile_mad_cm", 8.0)) > 14.5:
                continue
            if morph == "barrow_mound" and (float(c.get("diameter_or_length_m", 0)) < 18.0 or (small_cnt >= 8 and float(c.get("diameter_or_length_m", 0)) <= 20.0)):
                continue
            if not _passes_positive_archaeological_gate(c, dtm, tile_slrm, pix_m, flat_isolated=True):
                continue
            promising.append(c)

        promising.sort(key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.4 + 0.6 * float(c.get("radial_or_ortho_score", 0.0))), reverse=True)
        promising = promising[:4]
        _log(f"  [US] {zid:7s} | {area_km2:.2f} km² | raw={len(raw_cands):2d} pass_flat_iso={len(promising)}")
        if not promising:
            return [], True, area_km2, len(raw_cands), 0, 0

        s2_d, s2_m = None, None
        try:
            s2_d, s2_m = fetch_sentinel2_cropmark(lat, lon, half_size_m=half_m, res_m=10.0, years=(2023, 2024), use_cache=True)
        except Exception:
            pass

        out = []
        mk = kk = 0
        for cand in promising:
            clat, clon = float(cand["lat"]), float(cand["lon"])
            diam_m = float(cand.get("diameter_or_length_m", 40.0))
            reg = vet_candidate_registries(clat, clon, radius_m=500.0, footprint_radius_m=max(42.0, min(75.0, diam_m * 0.65)), known_match_threshold_m=150.0, use_cache=True)
            if reg.get("osm_modern_kill"):
                mk += 1
                continue
            if reg.get("novelty_status") in ("KNOWN_MONUMENT", "KNOWN_REGISTRY_MATCH"):
                kk += 1
                continue
            patch_half_m = max(135.0, min(200.0, diam_m * 2.2))
            dtm_crop = _crop_centered_2d(dtm, dtm_meta, clat, clon, half_size_m=patch_half_m, min_px=64)
            if dtm_crop is None or min(dtm_crop.shape) < 64:
                continue
            opt_rgb, opt_meta = _fetch_valid_optical(clat, clon, half_size_m=patch_half_m, prefer_z18=False)
            if _has_water_body(dtm_crop, opt_rgb, pixel_size_m=pix_m):
                mk += 1
                continue
            canopy_frac = _estimate_canopy_fraction(opt_rgb)
            canopy_occ = canopy_frac >= 0.32
            s2_feat = extract_s2_features_at_point(clat, clon, s2_d, s2_m) if s2_d else None
            scores = score_candidate(cand, s2_features=s2_feat, sar_features=None, registry_vetting=reg, canopy_occluded=canopy_occ, calibration_params=cal)
            if float(scores["raw_log_bf"]) < 10.0:
                continue
            slrm = compute_slrm(dtm_crop, pix_m, radius_m=15.0)
            svf = compute_svf(dtm_crop, pix_m, n_dirs=16, max_radius_px=20)
            open_pos, _ = compute_openness(dtm_crop, pix_m, n_dirs=8, max_radius_px=15)
            vat = compute_vat_rgb(dtm_crop, pix_m)
            s2_dn = _crop_centered_2d(s2_d.get("delta_ndvi") if s2_d else None, s2_m, clat, clon, patch_half_m, min_px=8)
            s2_sw = _crop_centered_2d(s2_d.get("swir_soil_idx") if s2_d else None, s2_m, clat, clon, patch_half_m, min_px=8)
            sources = ["USGS_3DEP_1m_DTM"]
            if s2_d is not None:
                sources.append("Sentinel2_L2A")
            if opt_rgb is not None:
                sources.append(f"Esri_z{opt_meta.get('zoom', 17) if opt_meta else 17}_Optical")
            out.append({
                "theater": "US_3DEP_LIDAR", "country": "United States", "region": z["region"], "zone_id": zid,
                "lat": round(clat, 6), "lon": round(clon, 6), "morphology": str(cand["morphology"]),
                "diameter_or_length_m": round(diam_m, 1),
                "width_m": round(float(cand.get("width_m", diam_m)), 1),
                "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                "canopy_occluded": bool(canopy_occ), "data_sources": sources, "scores": scores,
                "registry_vetting": _clean_registry_block(reg),
                "redteam_status": "PENDING", "redteam_reason": "",
                "_patch_arrays": {
                    "dtm": dtm_crop.astype(np.float32), "slrm": slrm.astype(np.float32),
                    "svf": svf.astype(np.float32), "openness_pos": open_pos.astype(np.float32),
                    "vat": vat.astype(np.float32),
                    "optical_rgb": opt_rgb if opt_rgb is not None else np.zeros((1, 1, 3), dtype=np.uint8),
                    "s2_delta_ndvi": s2_dn if s2_dn is not None else np.zeros((1, 1), dtype=np.float32),
                    "s2_swir": s2_sw if s2_sw is not None else np.zeros((1, 1), dtype=np.float32),
                    "pixel_size_m": np.float32(pix_m),
                    "meta": json.dumps({"zone_id": zid, "theater": "US_3DEP_LIDAR", "lat": round(clat, 6), "lon": round(clon, 6), "pixel_size_m": round(pix_m, 3), "canopy_fraction": round(canopy_frac, 3)}),
                },
            })
        return out, True, area_km2, len(raw_cands), mk, kk

    pool_cands: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for out, ok, area, raw_n, mk, kk in ex.map(_run_one_us, clean_zones):
            if ok:
                stats["tiles_screened"] += 1
                stats["total_area_km2"] = round(stats["total_area_km2"] + area, 3)
            stats["raw_detections"] += raw_n
            stats["auto_killed_modern"] += mk
            stats["auto_killed_known"] += kk
            pool_cands.extend(out)

    pool_cands.sort(key=lambda x: float(x["scores"]["raw_log_bf"]), reverse=True)
    final_cands = []
    zcnt: Dict[str, int] = {}
    for item in pool_cands:
        if any(haversine_m(item["lat"], item["lon"], p["lat"], p["lon"]) < 80.0 for p in final_cands):
            continue
        if zcnt.get(item["zone_id"], 0) >= 2:
            continue
        idx = 101 + len(final_cands)
        cid = f"CHT-US-{idx:03d}"
        arrays = item.pop("_patch_arrays")
        item["candidate_id"] = cid
        item["plate_path"] = f"docs/plates/{cid}.jpg"
        item["tile_npz_path"] = _save_npz(cid, arrays)
        final_cands.append(item)
        zcnt[item["zone_id"]] = zcnt.get(item["zone_id"], 0) + 1
        if len(final_cands) >= max_forward:
            break

    stats["forwarded_to_redteam"] = len(final_cands)
    stats["elapsed_s"] = round(time.time() - t0, 1)
    _write_theater_run("US_3DEP_LIDAR", final_cands, stats)
    return final_cands, stats


# ---------------------------------------------------------------------------
# Arid Theater Runner (MENA + North Africa, and SA z=18-ONLY)
# ---------------------------------------------------------------------------

def _exg_mean(rgb: np.ndarray) -> float:
    f = rgb[..., :3].astype(np.float32) / 255.0
    exg = 2.0 * f[..., 1] - f[..., 0] - f[..., 2]
    return float(np.mean(exg))


def probe_sa_z18_zones(candidates: List[Dict[str, Any]], excl_pts: List[Tuple[float, float, str]], workers: int = 6) -> List[Dict[str, Any]]:
    _log(f"\n=== [SA z=18 PROBE] Probing {len(candidates)} South America desert corridors for real z=18 pixels ===")

    def _probe_one(z: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        lat, lon = float(z["lat"]), float(z["lon"])
        if not is_clear_of_v1(lat, lon, excl_pts, 500.0):
            return None
        try:
            rgb, meta = fetch_esri_imagery(lat, lon, half_size_m=150.0, zoom=18, min_zoom=18, use_cache=True)
        except Exception:
            return None
        pfrac = float(_esri_placeholder_fraction(rgb))
        if pfrac > 0.001 or _is_esri_placeholder(rgb):
            return None
        exg = _exg_mean(rgb)
        if exg > 0.005:
            return None
        slope = 0.0
        try:
            dem, dmeta = fetch_cop_dem(lat, lon, half_size_m=300.0, res_m=30.0, use_cache=True)
            slope = _estimate_cop_dem_slope_deg(dem, dmeta, lat, lon)
        except Exception:
            pass
        if slope > 6.0:
            return None
        z_ok = dict(z)
        z_ok["verified_zoom"] = 18
        z_ok["placeholder_frac"] = round(pfrac, 4)
        z_ok["exg_mean"] = round(exg, 4)
        z_ok["slope_deg"] = slope
        _log(f"  [SA z=18 OK] {z['zone_id']} | {z['region']} | slope={slope:.1f}° ExG={exg:.4f}")
        return z_ok

    verified = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in ex.map(_probe_one, candidates):
            if r is not None:
                verified.append(r)
    _log(f"=== [SA z=18 PROBE DONE] {len(verified)}/{len(candidates)} tiles passed strict z=18 + slope<=6° + ExG<=0.005 ===")
    return verified


def run_arid_theater(
    theater: str,
    zones: List[Dict[str, Any]],
    cal: Dict[str, Any],
    excl_pts: List[Tuple[float, float, str]],
    max_forward: int = 18,
    require_z18: bool = False,
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    clean_zones = [z for z in zones if is_clear_of_v1(float(z["lat"]), float(z["lon"]), excl_pts, 500.0)]
    _log(f"\n=== [V2 WAVE 4] {theater}: {len(clean_zones)} fresh tiles (require_z18={require_z18}) ===")

    stats = {
        "theater": theater, "wave": "v2_expansion_wave4",
        "tiles_attempted": len(clean_zones), "tiles_screened": 0,
        "total_area_km2": 0.0, "raw_detections": 0,
        "auto_killed_modern": 0, "auto_killed_known": 0,
        "forwarded_to_redteam": 0, "elapsed_s": 0.0,
    }

    def _run_one_arid(z: Dict[str, Any]):
        zid = z["zone_id"]
        lat, lon = float(z["lat"]), float(z["lon"])
        half_m = float(z.get("half_size_m", 450))
        if require_z18:
            try:
                rgb, rgb_meta = fetch_esri_imagery(lat, lon, half_size_m=half_m, zoom=18, min_zoom=18, use_cache=True)
                if _esri_placeholder_fraction(rgb) > 0.001 or _is_esri_placeholder(rgb):
                    return [], False, 0.0, 0, 0, 0
            except Exception:
                return [], False, 0.0, 0, 0, 0
        else:
            rgb, rgb_meta = _fetch_valid_optical(lat, lon, half_size_m=half_m, prefer_z18=True)
            if rgb is None or rgb_meta is None:
                return [], False, 0.0, 0, 0, 0

        sar_d, sar_m = None, None
        try:
            sar_d, sar_m = fetch_sentinel1_sar(lat, lon, half_size_m=half_m, res_m=10.0, n_scenes=2, use_cache=True)
        except Exception:
            pass
        cop_dem, cop_m = None, None
        try:
            cop_dem, cop_m = fetch_cop_dem(lat, lon, half_size_m=half_m + 180.0, res_m=30.0, use_cache=True)
        except Exception:
            pass

        pix_m = float(rgb_meta.get("pixel_size_m", 0.6))
        raw_cands = detect_arid_optical_structures(rgb, pix_m, rgb_meta, sar_dict=sar_d, sar_meta=sar_m, min_snr=3.4, max_candidates=14)

        max_slope = 6.0 if theater == "SOUTH_AMERICA_ANDEAN" else 10.0
        min_sym = 0.55 if theater == "SOUTH_AMERICA_ANDEAN" else 0.52
        min_diam = 24.0 if theater == "SOUTH_AMERICA_ANDEAN" else 20.0
        max_grn = 0.015 if theater == "SOUTH_AMERICA_ANDEAN" else 0.10

        promising = []
        for c in raw_cands:
            if not is_clear_of_v1(float(c["lat"]), float(c["lon"]), excl_pts, 500.0):
                continue
            slp = _estimate_cop_dem_slope_deg(cop_dem, cop_m, float(c["lat"]), float(c["lon"]))
            c["mean_slope_deg"] = slp
            if slp > max_slope or float(c.get("radial_or_ortho_score", 0.0)) < min_sym or float(c.get("diameter_or_length_m", 0.0)) < min_diam:
                continue
            if float(c.get("plow_fft_score", 0.0)) > 0.52:
                continue
            promising.append(c)

        promising.sort(key=lambda c: float(c.get("snr_sigma", 0.0)) * (0.45 + 0.55 * float(c.get("radial_or_ortho_score", 0.0))), reverse=True)
        promising = promising[:4]
        _log(f"  [{theater[:4]}] {zid:9s} | z={rgb_meta.get('zoom')} | raw={len(raw_cands):2d} pass={len(promising)}")

        out = []
        mk = kk = 0
        for cand in promising:
            clat, clon = float(cand["lat"]), float(cand["lon"])
            diam_m = float(cand.get("diameter_or_length_m", 40.0))
            reg = vet_candidate_registries(clat, clon, radius_m=500.0, footprint_radius_m=max(42.0, min(75.0, diam_m * 0.65)), known_match_threshold_m=150.0, use_cache=True)
            if reg.get("osm_modern_kill"):
                mk += 1
                continue
            if reg.get("novelty_status") in ("KNOWN_MONUMENT", "KNOWN_REGISTRY_MATCH"):
                kk += 1
                continue
            patch_half_m = max(130.0, min(200.0, diam_m * 2.2))
            if require_z18:
                try:
                    opt_rgb, opt_meta = fetch_esri_imagery(clat, clon, half_size_m=patch_half_m, zoom=18, min_zoom=18, use_cache=True)
                    if _esri_placeholder_fraction(opt_rgb) > 0.001 or _is_esri_placeholder(opt_rgb):
                        continue
                except Exception:
                    continue
            else:
                opt_rgb, opt_meta = _fetch_valid_optical(clat, clon, half_size_m=patch_half_m, prefer_z18=True)
                if opt_rgb is None or opt_meta is None or _is_esri_placeholder(opt_rgb):
                    continue
            if _estimate_green_crop_fraction(opt_rgb) > max_grn:
                continue
            if theater == "SOUTH_AMERICA_ANDEAN" and _exg_mean(opt_rgb) > 0.005:
                continue
            scores = score_candidate(cand, s2_features=None, sar_features=cand.get("meta_features", {}), registry_vetting=reg, canopy_occluded=False, calibration_params=cal)
            if float(scores["raw_log_bf"]) < 9.5:
                continue
            opt_px = float(opt_meta.get("pixel_size_m", 0.6))
            opt_z = opt_meta.get("zoom", 18)
            sar_vv = _crop_centered_2d(sar_d.get("vv") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            sar_vh = _crop_centered_2d(sar_d.get("vh") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            sar_rat = _crop_centered_2d(sar_d.get("vv_vh_ratio") if sar_d else None, sar_m, clat, clon, patch_half_m, min_px=8)
            dem_c = _crop_centered_2d(cop_dem, cop_m, clat, clon, max(patch_half_m, 240.0), min_px=6)
            sources = [f"Esri_z{opt_z}_{opt_px:.2f}m_Optical"]
            if sar_d is not None:
                sources.append("Sentinel1_RTC_SAR")
            if cop_dem is not None:
                sources.append("COP_DEM_GLO30")
            morph = str(cand["morphology"])
            if theater == "SOUTH_AMERICA_ANDEAN" and morph == "desert_kite":
                morph = "arid_stone_enclosure"
            out.append({
                "theater": theater, "country": z["country"], "region": z["region"], "zone_id": zid,
                "lat": round(clat, 6), "lon": round(clon, 6), "morphology": morph,
                "diameter_or_length_m": round(diam_m, 1),
                "width_m": round(float(cand.get("width_m", diam_m)), 1),
                "relief_amplitude_cm": round(float(cand.get("relief_amplitude_cm", 0.0)), 1),
                "canopy_occluded": False, "data_sources": sources, "scores": scores,
                "registry_vetting": _clean_registry_block(reg),
                "redteam_status": "PENDING", "redteam_reason": "",
                "_patch_arrays": {
                    "optical_rgb": opt_rgb.astype(np.uint8),
                    "sar_vv": sar_vv if sar_vv is not None else np.zeros((1, 1), dtype=np.float32),
                    "sar_vh": sar_vh if sar_vh is not None else np.zeros((1, 1), dtype=np.float32),
                    "sar_ratio": sar_rat if sar_rat is not None else np.zeros((1, 1), dtype=np.float32),
                    "cop_dem": dem_c if dem_c is not None else np.zeros((1, 1), dtype=np.float32),
                    "pixel_size_m": np.float32(opt_px), "optical_pixel_size_m": np.float32(opt_px),
                    "meta": json.dumps({"zone_id": zid, "theater": theater, "lat": round(clat, 6), "lon": round(clon, 6), "pixel_size_m": round(opt_px, 3), "esri_zoom": opt_z}),
                },
            })
        return out, True, float(z.get("area_km2", 0.81)), len(raw_cands), mk, kk

    pool_cands: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for out, ok, area, raw_n, mk, kk in ex.map(_run_one_arid, clean_zones):
            if ok:
                stats["tiles_screened"] += 1
                stats["total_area_km2"] = round(stats["total_area_km2"] + area, 3)
            stats["raw_detections"] += raw_n
            stats["auto_killed_modern"] += mk
            stats["auto_killed_known"] += kk
            pool_cands.extend(out)

    pool_cands.sort(key=lambda x: float(x["scores"]["raw_log_bf"]), reverse=True)
    prefix = THEATER_PREFIX[theater]
    final_cands = []
    zcnt: Dict[str, int] = {}
    for item in pool_cands:
        if any(haversine_m(item["lat"], item["lon"], p["lat"], p["lon"]) < 80.0 for p in final_cands):
            continue
        if zcnt.get(item["zone_id"], 0) >= 2:
            continue
        idx = 101 + len(final_cands)
        cid = f"{prefix}-{idx:03d}"
        arrays = item.pop("_patch_arrays")
        item["candidate_id"] = cid
        item["plate_path"] = f"docs/plates/{cid}.jpg"
        item["tile_npz_path"] = _save_npz(cid, arrays)
        final_cands.append(item)
        zcnt[item["zone_id"]] = zcnt.get(item["zone_id"], 0) + 1
        if len(final_cands) >= max_forward:
            break

    stats["forwarded_to_redteam"] = len(final_cands)
    stats["elapsed_s"] = round(time.time() - t0, 1)
    _write_theater_run(theater, final_cands, stats)
    return final_cands, stats


# ---------------------------------------------------------------------------
# Output Writers
# ---------------------------------------------------------------------------

def _write_theater_run(theater: str, cands: List[Dict[str, Any]], stats: Dict[str, Any]) -> None:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    out = RUNS_DIR / f"{theater}.json"
    out.write_text(json.dumps({"stats": stats, "candidates": cands}, indent=2), encoding="utf-8")
    _log(
        f"=== SAVED {theater}: {stats['tiles_screened']}/{stats['tiles_attempted']} tiles, "
        f"{stats['total_area_km2']:.2f} km², raw={stats['raw_detections']}, "
        f"mod_kill={stats['auto_killed_modern']}, known_kill={stats['auto_killed_known']}, "
        f"forwarded={stats['forwarded_to_redteam']} ({stats['elapsed_s']:.1f}s) ==="
    )


def merge_all_outputs(cal: Dict[str, Any]) -> Dict[str, Any]:
    all_cands: List[Dict[str, Any]] = []
    by_theater: Dict[str, Any] = {}
    for th in ("NETHERLANDS_AHN4", "UK_ENGLAND_LIDAR", "SWITZERLAND_ALTI3D", "US_3DEP_LIDAR", "MENA_ARID", "SOUTH_AMERICA_ANDEAN"):
        p = RUNS_DIR / f"{th}.json"
        if not p.exists():
            continue
        doc = json.loads(p.read_text(encoding="utf-8"))
        by_theater[th] = doc["stats"]
        all_cands.extend(doc["candidates"])

    OUT_CANDS_JSON.write_text(json.dumps(all_cands, indent=2), encoding="utf-8")

    fields = [
        "candidate_id", "theater", "country", "region", "zone_id",
        "lat", "lon", "morphology", "diameter_or_length_m", "width_m",
        "relief_amplitude_cm", "canopy_occluded", "data_sources",
        "family_a_lidar_bf", "family_b_cropmark_bf", "family_c_sar_optical_bf",
        "family_d_context_bf", "raw_log_bf", "calibrated_log_bf", "posterior_prob",
        "radial_or_ortho_score", "snr_sigma", "osm_modern_kill", "novelty_status",
        "redteam_status", "plate_path", "tile_npz_path",
    ]
    with open(OUT_CANDS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for c in all_cands:
            sc = c["scores"]
            rv = c["registry_vetting"]
            w.writerow({
                "candidate_id": c["candidate_id"], "theater": c["theater"], "country": c["country"],
                "region": c["region"], "zone_id": c.get("zone_id", ""),
                "lat": c["lat"], "lon": c["lon"], "morphology": c["morphology"],
                "diameter_or_length_m": c["diameter_or_length_m"], "width_m": c["width_m"],
                "relief_amplitude_cm": c["relief_amplitude_cm"], "canopy_occluded": c["canopy_occluded"],
                "data_sources": ";".join(c["data_sources"]),
                "family_a_lidar_bf": sc["family_a_lidar_bf"], "family_b_cropmark_bf": sc["family_b_cropmark_bf"],
                "family_c_sar_optical_bf": sc["family_c_sar_optical_bf"], "family_d_context_bf": sc["family_d_context_bf"],
                "raw_log_bf": sc["raw_log_bf"], "calibrated_log_bf": sc["calibrated_log_bf"],
                "posterior_prob": sc["posterior_prob"], "radial_or_ortho_score": sc["radial_or_ortho_score"],
                "snr_sigma": sc["snr_sigma"], "osm_modern_kill": rv["osm_modern_kill"],
                "novelty_status": rv["novelty_status"], "redteam_status": c["redteam_status"],
                "plate_path": c["plate_path"], "tile_npz_path": c["tile_npz_path"],
            })

    summary = {
        "campaign": "CHTHONOS v2.0 Wave 4 Expansion",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "calibration_frozen": bool(cal.get("frozen", False)),
        "totals": {
            "tiles_attempted": sum(s["tiles_attempted"] for s in by_theater.values()),
            "tiles_screened": sum(s["tiles_screened"] for s in by_theater.values()),
            "total_area_km2": round(sum(s["total_area_km2"] for s in by_theater.values()), 3),
            "raw_detections": sum(s["raw_detections"] for s in by_theater.values()),
            "auto_killed_modern": sum(s["auto_killed_modern"] for s in by_theater.values()),
            "auto_killed_known": sum(s["auto_killed_known"] for s in by_theater.values()),
            "forwarded_to_redteam": len(all_cands),
        },
        "theaters": by_theater,
    }
    OUT_STATS_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v2.0 Wave 4 Expansion Sweeper")
    parser.add_argument(
        "--theater",
        choices=["NETHERLANDS_AHN4", "UK_ENGLAND_LIDAR", "SWITZERLAND_ALTI3D", "US_3DEP_LIDAR", "MENA_ARID", "SOUTH_AMERICA_ANDEAN", "ALL", "MERGE"],
        required=True,
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit-zones", type=int, default=0)
    parser.add_argument("--no-merge", action="store_true")
    args = parser.parse_args()

    cal = load_frozen_gates()
    if args.theater == "MERGE":
        summary = merge_all_outputs(cal)
        _log(json.dumps(summary["totals"], indent=2))
        return

    excl_pts = load_v1_exclusion_points()
    _log(f"Loaded {len(excl_pts)} v1.0 exclusion points (>=500m clearance enforced) | frozen={cal.get('frozen')}")

    def _cap(zs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return zs[: args.limit_zones] if args.limit_zones > 0 else zs

    order = (
        ["NETHERLANDS_AHN4", "UK_ENGLAND_LIDAR", "SWITZERLAND_ALTI3D", "US_3DEP_LIDAR", "MENA_ARID", "SOUTH_AMERICA_ANDEAN"]
        if args.theater == "ALL"
        else [args.theater]
    )
    for th in order:
        if th == "NETHERLANDS_AHN4":
            run_eu_lidar_theater(th, _cap(get_nl_wave4_zones()), cal, excl_pts, max_forward=18, max_per_zone=2, workers=args.workers)
        elif th == "UK_ENGLAND_LIDAR":
            run_eu_lidar_theater(th, _cap(get_uk_wave4_zones()), cal, excl_pts, max_forward=16, max_per_zone=2, workers=args.workers)
        elif th == "SWITZERLAND_ALTI3D":
            run_eu_lidar_theater(th, _cap(get_ch_wave4_zones()), cal, excl_pts, max_forward=14, max_per_zone=2, workers=args.workers)
        elif th == "US_3DEP_LIDAR":
            run_us_theater(_cap(get_us_wave4_zones()), cal, excl_pts, max_forward=14, workers=min(3, args.workers))
        elif th == "MENA_ARID":
            run_arid_theater(th, _cap(get_mena_wave4_zones()), cal, excl_pts, max_forward=16, require_z18=False, workers=args.workers)
        elif th == "SOUTH_AMERICA_ANDEAN":
            verified_sa = probe_sa_z18_zones(get_sa_probe_candidates(), excl_pts, workers=6)
            sa_cap = args.limit_zones if args.limit_zones > 0 else 12
            run_arid_theater(th, verified_sa[:sa_cap], cal, excl_pts, max_forward=14, require_z18=True, workers=args.workers)

    if not args.no_merge:
        summary = merge_all_outputs(cal)
        _log("\n=== MERGED V2 EXPANSION TOTALS ===")
        _log(json.dumps(summary["totals"], indent=2))


if __name__ == "__main__":
    main()
