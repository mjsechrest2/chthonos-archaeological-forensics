"""CHTHONOS v3.4 ("Operation Frontier Expansion") — Wave 12 European Sub-Canopy LiDAR Sweep.

Sweeps ~64 fresh European bare-earth LiDAR tiles strictly >= 500 m from ALL prior v1.0-v3.3
tiles & candidates (>= 1050 m tile centers), using 900-series IDs (`CHT-{NL,FR,SC,DE,BE}-901..`),
locked `data/validation/frozen_gates.json` strict Tier-1 Ironclad pre-filter:
    raw_log_bf >= 12.0855, posterior_prob >= 0.7646, snr_sigma >= 3.5,
    radial_or_ortho_score >= 0.51, osm_modern_kill == False, UNCHARTED_CANDIDATE.

Theaters (64 target tiles, max 32 Tier-1 candidates):
  1. NETHERLANDS_AHN4      (16 dead-flat 0.5m tiles, slope <= 5.0°, cap 8 Tier-1, CHT-NL-901..)
     - Veluwe, Drenthe, Noord-Brabant, Utrechtse Heuvelrug, Sallandse Heuvelrug
  2. FRANCE_LIDAR_HD       (16 dead-flat 0.5m tiles, slope <= 5.5°, tile_mad <= 10cm, cap 8 Tier-1, CHT-FR-901..)
     - Burgundy Chatillonais/Langres, Alsace Haguenau, Lorraine Haye/Reine (NO WWI Compiegne!)
  3. SCOTLAND_LIDAR_1M     (12 fresh 1m tiles, cap 6 Tier-1, CHT-SC-901..)
     - Scottish Borders, Dumfries & Galloway, East Lothian, Perthshire/Strathmore, Aberdeenshire
  4. GERMANY_NRW_DGM       (10 fresh 1m deep-interior forest tiles, cap 5 Tier-1, CHT-DE-901..)
     - Wahner Heide, Senne, Kottenforst, Haard, Hohe Mark
  5. BELGIUM_FLANDERS_DHMV (10 fresh 1m deep Campine/Brabant forest tiles, cap 5 Tier-1, CHT-BE-901..)
     - Ravels, Postel, Bosland, Hoge Kempen, Meerdaalwoud

Strict ownership:
  - src/theaters/v34_eu_wave12_sweep.py
  - data/processed/v34_eu_wave12_*
  - data/processed/v34_eu_triage_sheets/*
  - data/processed/v34_eu_verdicts.json
  - data/processed/patches/CHT-{NL,FR,SC,DE,BE,WA}-9*.npz
  - docs/plates/CHT-{NL,FR,SC,DE,BE,WA}-9*.jpg
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.bayesian_fusion import (
    extract_s2_features_at_point,
    load_frozen_gates,
    score_candidate,
)
from src.core.connectors import (
    fetch_be_flanders_dtm,
    fetch_de_nrw_dtm,
    fetch_fr_lidarhd_dtm,
    fetch_nl_ahn4_dtm,
    fetch_scotland_dtm,
    fetch_sentinel2_cropmark,
)
from src.core.detectors import (
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
)
from src.core.lidar_viz import compute_slrm
from src.core.registry_vetting import haversine_m, vet_candidate_registries
from src.theaters.global_sweep import _clean_registry_block
from src.theaters.v21_deep_eu_sweep import (
    _compute_canopy_metrics,
    _crop_s2_patch,
    _extract_lidar_patch,
    _fetch_candidate_optical,
    _passes_v21_gate,
    _priority_rank,
)

DATA_DIR = PROJECT_ROOT / "data" / "processed"
PATCHES_DIR = DATA_DIR / "patches"
PLATES_DIR = PROJECT_ROOT / "docs" / "plates"
RUNS_DIR = DATA_DIR / "v34_eu_wave12_runs"
TRIAGE_DIR = DATA_DIR / "v34_eu_triage_sheets"
OUT_CANDS_JSON = DATA_DIR / "v34_eu_wave12_candidates.json"
OUT_CANDS_CSV = DATA_DIR / "v34_eu_wave12_candidates.csv"
OUT_STATS_JSON = DATA_DIR / "v34_eu_wave12_stats.json"

WAVE_TAG = "v3.4_frontier_wave12_eu"
IRONCLAD_MIN_BF = 12.0855
IRONCLAD_MIN_PROB = 0.7646
IRONCLAD_MIN_SNR = 3.5
IRONCLAD_MIN_SYM = 0.51
MIN_CLEARANCE_M = 500.0
MIN_TILE_CLEARANCE_M = 1050.0

ALL_THEATERS = (
    "NETHERLANDS_AHN4",
    "FRANCE_LIDAR_HD",
    "SCOTLAND_LIDAR_1M",
    "GERMANY_NRW_DGM",
    "BELGIUM_FLANDERS_DHMV",
)

THEATER_PREFIX = {
    "NETHERLANDS_AHN4": "CHT-NL",
    "FRANCE_LIDAR_HD": "CHT-FR",
    "SCOTLAND_LIDAR_1M": "CHT-SC",
    "GERMANY_NRW_DGM": "CHT-DE",
    "BELGIUM_FLANDERS_DHMV": "CHT-BE",
}

THEATER_CAP = {
    "NETHERLANDS_AHN4": 8,
    "FRANCE_LIDAR_HD": 8,
    "SCOTLAND_LIDAR_1M": 6,
    "GERMANY_NRW_DGM": 5,
    "BELGIUM_FLANDERS_DHMV": 5,
}

THEATER_TARGET_TILES = {
    "NETHERLANDS_AHN4": 16,
    "FRANCE_LIDAR_HD": 16,
    "SCOTLAND_LIDAR_1M": 12,
    "GERMANY_NRW_DGM": 10,
    "BELGIUM_FLANDERS_DHMV": 10,
}

THEATER_LIDAR_SOURCE = {
    "NETHERLANDS_AHN4": "PDOK_AHN4_0.5m_DTM",
    "FRANCE_LIDAR_HD": "FR_IGN_LIDAR_HD_05m",
    "SCOTLAND_LIDAR_1M": "SCOTLAND_LIDAR_1m",
    "GERMANY_NRW_DGM": "NRW_1m_DGM",
    "BELGIUM_FLANDERS_DHMV": "Flanders_DHMV_II_1m_DTM",
}


def _log(msg: str) -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# Comprehensive Prior Exclusion Index (>= 500 m Hard Guard across v1.0-v3.3)
# ---------------------------------------------------------------------------

def load_all_prior_points() -> List[Tuple[float, float]]:
    """Collect EVERY lat/lon from all prior v1.0-v3.3 JSON files."""
    pts: List[Tuple[float, float]] = []
    seen = set()

    def _add(lat: float, lon: float) -> None:
        if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
            k = (round(lat, 5), round(lon, 5))
            if k not in seen:
                seen.add(k)
                pts.append((lat, lon))

    def _walk(obj: Any) -> None:
        if isinstance(obj, list):
            for item in obj:
                _walk(item)
        elif isinstance(obj, dict):
            if "lat" in obj and "lon" in obj:
                try:
                    _add(float(obj["lat"]), float(obj["lon"]))
                except Exception:
                    pass
            for v in obj.values():
                if isinstance(v, (list, dict)):
                    _walk(v)

    for fp in sorted(DATA_DIR.rglob("*.json")):
        if fp.name.startswith("v34_") or any(p.startswith("v34_") for p in fp.parts):
            continue
        try:
            _walk(json.loads(fp.read_text(encoding="utf-8")))
        except Exception:
            pass

    return pts


def min_dist_m(lat: float, lon: float, pts: List[Tuple[float, float]]) -> float:
    best = 1e9
    for plat, plon in pts:
        if abs(lat - plat) > 0.08 or abs(lon - plon) > 0.14:
            continue
        d = haversine_m(lat, lon, plat, plon)
        if d < best:
            best = d
    return best


def _save_patch_npz(cid: str, arrays: Dict[str, Any]) -> str:
    PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    out = PATCHES_DIR / f"{cid}.npz"
    save_dict = {k: v for k, v in arrays.items() if v is not None}
    np.savez_compressed(out, **save_dict)
    return f"data/processed/patches/{cid}.npz"


# ---------------------------------------------------------------------------
# 1. NETHERLANDS_AHN4 Pool (16 dead-flat 0.5m tiles, slope <= 5.0°, cap 8)
#    Veluwe / Drenthe / Noord-Brabant / Utrechtse Heuvelrug / Sallandse Heuvelrug
# ---------------------------------------------------------------------------

def build_nl_wave12_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: 5 corridors interleaved
        ("W12-NL01", "Overijssel — Sallandse Heuvelrug (Holterberg North)", "Sallandse Heuvelrug", 52.325, 6.425),
        ("W12-NL02", "Gelderland — Veluwe (Kroondomein Het Loo / Gortel)", "Veluwe Deep Beech & Pine", 52.295, 5.865),
        ("W12-NL03", "Drenthe — Boswachterij Grolloo / Elp", "Drenthe Glacial Plateau", 52.915, 6.665),
        ("W12-NL04", "Utrecht — Utrechtse Heuvelrug (Hoge Vuursche / Soest)", "Utrechtse Heuvelrug Pine", 52.185, 5.285),
        ("W12-NL05", "Noord-Brabant — Alphen / Baarle-Nassau Woods", "Noord-Brabant Coversand Woods", 51.455, 4.945),
        # Round 2
        ("W12-NL06", "Overijssel — Sallandse Heuvelrug (Nijverdal South-West)", "Sallandse Heuvelrug", 52.345, 6.435),
        ("W12-NL07", "Gelderland — Veluwe (Wolfheze / Oosterbeek Woods)", "Veluwe Deep Beech & Pine", 52.008, 5.795),
        ("W12-NL08", "Drenthe — Boswachterij Veenhuizen / Bakkeveen", "Drenthe Glacial Plateau", 53.045, 6.325),
        ("W12-NL09", "Utrecht — Utrechtse Heuvelrug (Driebergen / Darthuizen)", "Utrechtse Heuvelrug Pine", 52.038, 5.395),
        ("W12-NL10", "Noord-Brabant — Landgoed De Utrecht South (Lage Mierde)", "Noord-Brabant Coversand Woods", 51.415, 5.115),
        # Round 3
        ("W12-NL11", "Overijssel — Sallandse Heuvelrug (Haarle / Hellendoorn)", "Sallandse Heuvelrug", 52.375, 6.385),
        ("W12-NL12", "Gelderland — Veluwe (Putten / Voorthuizen Woods)", "Veluwe Deep Beech & Pine", 52.245, 5.625),
        ("W12-NL13", "Drenthe — Boswachterij Zuidwolde / Hoogeveen", "Drenthe Glacial Plateau", 52.695, 6.445),
        ("W12-NL14", "Utrecht — Utrechtse Heuvelrug (Renswoude / Scherpenzeel Fringe)", "Utrechtse Heuvelrug Pine", 52.065, 5.475),
        ("W12-NL15", "Noord-Brabant — Liesbos / Etten-Leur Woods", "Noord-Brabant Coversand Woods", 51.575, 4.695),
        # Round 4
        ("W12-NL16", "Overijssel — Sallandse Heuvelrug (Noetsele / Lemele)", "Sallandse Heuvelrug", 52.455, 6.415),
        ("W12-NL17", "Gelderland — Veluwe (Niersen / Vaassen Woods)", "Veluwe Deep Beech & Pine", 52.295, 5.935),
        ("W12-NL18", "Drenthe — Boswachterij Oosterhesselen West", "Drenthe Glacial Plateau", 52.745, 6.685),
        ("W12-NL19", "Utrecht — Utrechtse Heuvelrug (Baarn / Groeneveld)", "Utrechtse Heuvelrug Pine", 52.205, 5.265),
        ("W12-NL20", "Noord-Brabant — Ulvenhoutse Bos South / Strijbeek", "Noord-Brabant Coversand Woods", 51.515, 4.785),
        # Round 5 (Reserves)
        ("W12-NL21", "Overijssel — Sallandse Heuvelrug (Sprengenberg East)", "Sallandse Heuvelrug", 52.355, 6.375),
        ("W12-NL22", "Gelderland — Veluwe (Otterlo / Harskamp North)", "Veluwe Deep Beech & Pine", 52.135, 5.795),
        ("W12-NL23", "Drenthe — Boswachterij Gasselte / Drouwen", "Drenthe Glacial Plateau", 52.965, 6.805),
        ("W12-NL24", "Utrecht — Utrechtse Heuvelrug (De Bilt / Groenekan Woods)", "Utrechtse Heuvelrug Pine", 52.125, 5.225),
        ("W12-NL25", "Noord-Brabant — Bladel / Hapert Woods", "Noord-Brabant Coversand Woods", 51.345, 5.205),
        ("W12-NL26", "Overijssel — Sallandse Heuvelrug (Holten North-West)", "Sallandse Heuvelrug", 52.305, 6.405),
        ("W12-NL27", "Gelderland — Veluwe (Heerde / Epe West)", "Veluwe Deep Beech & Pine", 52.375, 5.955),
        ("W12-NL28", "Drenthe — Boswachterij Diever North", "Drenthe Glacial Plateau", 52.885, 6.335),
        ("W12-NL29", "Noord-Brabant — Luyksgestel / Bergeijk Woods", "Noord-Brabant Coversand Woods", 51.285, 5.345),
        ("W12-NL30", "Gelderland — Veluwe (Rozendaal / Velp Woods)", "Veluwe Deep Beech & Pine", 52.035, 5.965),
        ("W12-NL31", "Drenthe — Boswachterij Orvelte / Schoonloo", "Drenthe Glacial Plateau", 52.865, 6.665),
        ("W12-NL32", "Noord-Brabant — Dongen / Rijen Woods", "Noord-Brabant Coversand Woods", 51.605, 4.915),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "NETHERLANDS_AHN4",
            "country": "Netherlands",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 288.0,
            "res_m": 0.5,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_pine_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# 2. FRANCE_LIDAR_HD Pool (16 dead-flat 0.5m tiles, slope <= 5.5°, mad <= 10cm, cap 8)
#    Burgundy Chatillonais/Langres, Alsace Haguenau, Lorraine Haye/Reine (NO WWI Compiegne!)
# ---------------------------------------------------------------------------

def build_fr_wave12_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: Interleaved across Alsace Haguenau, Burgundy Chatillonais/Langres, Lorraine Haye/Reine
        ("W12-FR01", "Alsace — Foret de Haguenau (Schwabwiller Interior)", "Haguenau Alluvial Terrace", 48.892, 7.875),
        ("W12-FR02", "Burgundy — Chatillonais (Recey-sur-Ource Plateau)", "Chatillonais Limestone Plateau", 47.765, 4.865),
        ("W12-FR03", "Lorraine — Foret de Haye (Marbache / Liverdun Plateau)", "Lorraine Haye Limestone Plateau", 48.725, 6.035),
        ("W12-FR04", "Lorraine — Foret de la Reine (Bouconville / Broussey)", "Lorraine Reine Plain Forest", 48.815, 5.715),
        # Round 2
        ("W12-FR05", "Alsace — Foret de Haguenau (Oberhoffen North Woods)", "Haguenau Alluvial Terrace", 48.808, 7.915),
        ("W12-FR06", "Burgundy — Langres (Foret d'Auberive Far-West)", "Langres Limestone Plateau", 47.772, 4.945),
        ("W12-FR07", "Lorraine — Foret de Haye (Gondreville Interior)", "Lorraine Haye Limestone Plateau", 48.695, 5.995),
        ("W12-FR08", "Lorraine — Foret de la Reine (Rambucourt / Beaumont)", "Lorraine Reine Plain Forest", 48.835, 5.775),
        # Round 3
        ("W12-FR09", "Alsace — Foret de Haguenau (Dauendorf / Neubourg E)", "Haguenau Alluvial Terrace", 48.842, 7.755),
        ("W12-FR10", "Burgundy — Chatillonais (Foret de Chaugey)", "Chatillonais Limestone Plateau", 47.758, 4.815),
        ("W12-FR11", "Lorraine — Foret de Haye (Velaine-en-Haye North)", "Lorraine Haye Limestone Plateau", 48.708, 6.055),
        ("W12-FR12", "Lorraine — Foret de la Reine (Mandres-aux-Quatre-Tours)", "Lorraine Reine Plain Forest", 48.845, 5.815),
        # Round 4
        ("W12-FR13", "Alsace — Foret de Haguenau (Sessenheim / Stattmatten W)", "Haguenau Alluvial Terrace", 48.812, 7.955),
        ("W12-FR14", "Burgundy — Langres (Foret de Dancevoir / Latrecey)", "Langres Limestone Plateau", 47.955, 4.895),
        ("W12-FR15", "Lorraine — Foret de Haye (Maron / Chaligny Plateau)", "Lorraine Haye Limestone Plateau", 48.645, 6.045),
        ("W12-FR16", "Lorraine — Foret de la Reine (Hamonville / Sanzey)", "Lorraine Reine Plain Forest", 48.805, 5.825),
        # Round 5 (Reserves)
        ("W12-FR17", "Alsace — Foret de Haguenau (Kutzenhausen / Soultz S)", "Haguenau Alluvial Terrace", 48.908, 7.835),
        ("W12-FR18", "Burgundy — Chatillonais (Foret de Villiers-le-Duc W)", "Chatillonais Limestone Plateau", 47.842, 4.665),
        ("W12-FR19", "Lorraine — Foret de Haye (Sexey-les-Bois Interior)", "Lorraine Haye Limestone Plateau", 48.718, 5.955),
        ("W12-FR20", "Lorraine — Foret de la Reine (Gironville / Loupmont)", "Lorraine Reine Plain Forest", 48.828, 5.665),
        ("W12-FR21", "Alsace — Foret de Haguenau (Schirrhoffen North-West)", "Haguenau Alluvial Terrace", 48.845, 7.905),
        ("W12-FR22", "Burgundy — Langres (Foret de Coublanc / Maatz)", "Langres Limestone Plateau", 47.715, 5.385),
        ("W12-FR23", "Lorraine — Foret de Haye (Champigneulles West Plateau)", "Lorraine Haye Limestone Plateau", 48.738, 6.085),
        ("W12-FR24", "Lorraine — Foret de la Reine (Boucq / Royaumeix)", "Lorraine Reine Plain Forest", 48.775, 5.795),
        ("W12-FR25", "Alsace — Foret de Haguenau (Niederschaeffolsheim E)", "Haguenau Alluvial Terrace", 48.792, 7.775),
        ("W12-FR26", "Burgundy — Chatillonais (Foret de Coulmier-le-Sec)", "Chatillonais Limestone Plateau", 47.768, 4.505),
        ("W12-FR27", "Burgundy — Langres (Foret de Richebourg)", "Langres Limestone Plateau", 47.995, 4.995),
        ("W12-FR28", "Lorraine — Foret de Haye (Villers-les-Nancy West)", "Lorraine Haye Limestone Plateau", 48.672, 6.095),
        ("W12-FR29", "Alsace — Foret de Haguenau (Soufflenheim North)", "Haguenau Alluvial Terrace", 48.875, 7.975),
        ("W12-FR30", "Burgundy — Chatillonais (Foret de Minots / Beneuvre)", "Chatillonais Limestone Plateau", 47.695, 4.925),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "FRANCE_LIDAR_HD",
            "country": "France",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 300.0,
            "res_m": 0.5,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_oak_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# 3. SCOTLAND_LIDAR_1M Pool (12 fresh 1m tiles, cap 6, avoiding coal districts)
#    Scottish Borders, Dumfries & Galloway, East Lothian, Perthshire/Strathmore, Aberdeenshire
# ---------------------------------------------------------------------------

def build_scotland_wave12_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: 5 corridors interleaved
        ("W12-SC01", "Scottish Borders", "Teviotdale - Jedburgh / Crailing terrace", 55.505, -2.515, True, True, "woodland_plateau"),
        ("W12-SC02", "Perthshire / Strathmore", "Strathmore - Coupar Angus / Cargill plain", 56.515, -3.315, False, True, "strath_plain"),
        ("W12-SC03", "East Lothian", "Tyne Valley - East Linton / Prestonkirk plateau", 55.988, -2.665, False, True, "pastoral_plateau"),
        ("W12-SC04", "Dumfries & Galloway", "Annandale - Lockerbie / Dryfe terrace", 55.145, -3.365, False, True, "fluvial_terrace"),
        ("W12-SC05", "Aberdeenshire", "Donside - Inverurie / Kintore Roman camp terrace", 57.235, -2.365, False, True, "rolling_plateau"),
        # Round 2
        ("W12-SC06", "Scottish Borders", "Tweed Valley - Kelso / Makerstoun terrace", 55.595, -2.475, True, True, "estate_woodland"),
        ("W12-SC07", "Perthshire / Strathmore", "Gask Ridge - Dupplin / Forgandenny woodland", 56.375, -3.545, True, True, "roman_ridge_woodland"),
        ("W12-SC08", "East Lothian", "Lammermuir - Gifford / Yester estate woodland", 55.895, -2.745, True, True, "foothill_woodland"),
        ("W12-SC09", "Dumfries & Galloway", "Nithsdale - Thornhill / Closeburn terrace", 55.235, -3.745, False, True, "fluvial_terrace"),
        ("W12-SC10", "Aberdeenshire", "Deeside - Banchory / Crathes woodland terrace", 57.065, -2.425, True, True, "deeside_woodland"),
        # Round 3
        ("W12-SC11", "Scottish Borders", "Dere Street - Morebattle / Eckford terrace", 55.545, -2.385, False, True, "pastoral_plateau"),
        ("W12-SC12", "Perthshire / Strathmore", "Strathmore - Blairgowrie / Rattray terrace", 56.585, -3.325, False, True, "strath_plain"),
        ("W12-SC13", "East Lothian", "Coastal - Aberlady / Longniddry plain", 56.005, -2.865, False, True, "coastal_plateau"),
        ("W12-SC14", "Dumfries & Galloway", "Galloway - Castle Douglas / Crossmichael terrace", 54.965, -3.965, False, True, "coastal_pasture"),
        ("W12-SC15", "Aberdeenshire", "Ythan Valley - Ellon / Haddo estate woods", 57.405, -2.215, True, True, "estate_woodland"),
        # Round 4 (Reserves)
        ("W12-SC16", "Scottish Borders", "Tweed Valley - St Boswells / Maxton plateau", 55.575, -2.625, False, True, "fluvial_terrace"),
        ("W12-SC17", "Perthshire / Strathmore", "Strathearn - Comrie / Cultybraggan terrace", 56.355, -3.965, False, True, "roman_camp_terrace"),
        ("W12-SC18", "East Lothian", "East Lothian - Pencaitland / Ormiston (east fringe)", 55.915, -2.865, False, True, "pastoral_terrace"),
        ("W12-SC19", "Dumfries & Galloway", "Annandale - Ecclefechan / Birrens Roman hinterland", 55.065, -3.255, False, True, "roman_camp_terrace"),
        ("W12-SC20", "Aberdeenshire", "Donside - Kemnay / Monymusk estate woodland", 57.235, -2.515, True, True, "foothill_woodland"),
        ("W12-SC21", "Scottish Borders", "Leader Water - Lauder / Channelkirk terrace", 55.725, -2.745, False, True, "pastoral_plateau"),
        ("W12-SC22", "Perthshire / Strathmore", "Strathmore - Kirriemuir / Cortachy plain", 56.695, -3.025, False, True, "strath_plain"),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "SCOTLAND_LIDAR_1M",
            "country": "Scotland (UK)",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 400.0,
            "res_m": 1.0,
            "deep_woodland_interior": wood,
            "open_plateau": plat,
            "landcover": lc,
        }
        for zid, reg, corr, lat, lon, wood, plat, lc in specs
    ]


# ---------------------------------------------------------------------------
# 4. GERMANY_NRW_DGM Pool (10 fresh 1m deep-interior forest tiles, cap 5)
#    Wahner Heide, Senne, Kottenforst, Haard, Hohe Mark
# ---------------------------------------------------------------------------

def build_de_wave12_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: 5 deep forest interiors interleaved
        ("W12-DE01", "NRW — Wahner Heide (Altenrath / Troisdorf Woods)", "Wahner Heide", 50.855, 7.185),
        ("W12-DE02", "NRW — Senne (Augustdorf / Stukenbrock Pine)", "Senne Sand Plain", 51.895, 8.715),
        ("W12-DE03", "NRW — Kottenforst (Rottgen / Ippendorf Interior)", "Kottenforst Beech", 50.675, 7.055),
        ("W12-DE04", "NRW — Haard (Haltern / Oer-Erkenschwick Woods)", "Haard Forest", 51.695, 7.215),
        ("W12-DE05", "NRW — Hohe Mark (Rekener / Halterner Forest)", "Hohe Mark Forest", 51.785, 7.125),
        # Round 2
        ("W12-DE06", "NRW — Wahner Heide (Rath / Forsbach East Woods)", "Wahner Heide", 50.905, 7.155),
        ("W12-DE07", "NRW — Senne (Sennelager / Hövelhof North)", "Senne Sand Plain", 51.845, 8.695),
        ("W12-DE08", "NRW — Kottenforst (Witterschlick / Buschhoven)", "Kottenforst Beech", 50.685, 6.975),
        ("W12-DE09", "NRW — Haard (Flaesheim / Hamm-Bossendorf Woods)", "Haard Forest", 51.725, 7.255),
        ("W12-DE10", "NRW — Hohe Mark (Lembeck / Klein Reken Woods)", "Hohe Mark Forest", 51.775, 7.025),
        # Round 3 (Reserves)
        ("W12-DE11", "NRW — Wahner Heide (Spich / Wahn Interior)", "Wahner Heide", 50.845, 7.145),
        ("W12-DE12", "NRW — Senne (Schlangen / Oesterholz Pine)", "Senne Sand Plain", 51.825, 8.815),
        ("W12-DE13", "NRW — Kottenforst (Meckenheim / Merl Beech)", "Kottenforst Beech", 50.645, 7.045),
        ("W12-DE14", "NRW — Haard (Sinsener / Marl-Sinsen Woods)", "Haard Forest", 51.675, 7.175),
        ("W12-DE15", "NRW — Hohe Mark (Lavesum / Hullern Interior)", "Hohe Mark Forest", 51.765, 7.175),
        ("W12-DE16", "NRW — Kottenforst (Heimerzheim / Dünstekoven)", "Kottenforst Beech", 50.705, 6.935),
        ("W12-DE17", "NRW — Senne (Kohlstädt / Lippspringe Woods)", "Senne Sand Plain", 51.795, 8.845),
        ("W12-DE18", "NRW — Haard (Ahsen / Datteln West Woods)", "Haard Forest", 51.705, 7.315),
        ("W12-DE19", "NRW — Hohe Mark (Wulfen / Deuten North Woods)", "Hohe Mark Forest", 51.745, 6.985),
        ("W12-DE20", "NRW — Wahner Heide (Lohmar / Donrath Woods)", "Wahner Heide", 50.875, 7.225),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "GERMANY_NRW_DGM",
            "country": "Germany",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 320.0,
            "res_m": 1.0,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_pine_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# 5. BELGIUM_FLANDERS_DHMV Pool (10 fresh 1m deep Campine/Brabant forest tiles, cap 5)
#    Ravels, Postel, Bosland, Hoge Kempen, Meerdaalwoud
# ---------------------------------------------------------------------------

def build_be_wave12_pool() -> List[Dict[str, Any]]:
    specs = [
        # Round 1: 5 deep Campine/Brabant forests interleaved
        ("W12-BE01", "Antwerp — Ravels (Gewestbos Ravels Interior)", "Campine Gewestbos Ravels", 51.395, 5.015),
        ("W12-BE02", "Antwerp — Postel (Postel Abbey Pine Forest)", "Campine Postel Woods", 51.285, 5.185),
        ("W12-BE03", "Limburg — Bosland (Pijnven / Hechtel Pine)", "Limburg Bosland", 51.175, 5.345),
        ("W12-BE04", "Limburg — Hoge Kempen (Zutendaal / Mechelse Heide)", "Hoge Kempen National Park", 50.955, 5.635),
        ("W12-BE05", "Flemish Brabant — Meerdaalwoud (Oud-Heverlee Interior)", "Meerdaalwoud Beech", 50.795, 4.685),
        # Round 2
        ("W12-BE06", "Antwerp — Ravels (Weelde / Poppel Woods)", "Campine Gewestbos Ravels", 51.425, 5.045),
        ("W12-BE07", "Antwerp — Postel (Mol / Witgoor Pine)", "Campine Postel Woods", 51.255, 5.165),
        ("W12-BE08", "Limburg — Bosland (Kattenbos / Lommel Woods)", "Limburg Bosland", 51.205, 5.315),
        ("W12-BE09", "Limburg — Hoge Kempen (As / Opglabbeek Pine)", "Hoge Kempen National Park", 51.015, 5.595),
        ("W12-BE10", "Flemish Brabant — Meerdaalwoud (Bierbeek / Haasrode)", "Meerdaalwoud Beech", 50.815, 4.725),
        # Round 3 (Reserves)
        ("W12-BE11", "Antwerp — Ravels (Arendonk North Woods)", "Campine Gewestbos Ravels", 51.365, 5.075),
        ("W12-BE12", "Antwerp — Postel (Dessel / Retie Pine)", "Campine Postel Woods", 51.275, 5.115),
        ("W12-BE13", "Limburg — Bosland (Eksel / Hechtel East)", "Limburg Bosland", 51.155, 5.405),
        ("W12-BE14", "Limburg — Hoge Kempen (Maasmechelen / Vallei Zijpbeek)", "Hoge Kempen National Park", 50.945, 5.685),
        ("W12-BE15", "Flemish Brabant — Meerdaalwoud (Nethen / Hamme-Mille N)", "Meerdaalwoud Beech", 50.785, 4.715),
        ("W12-BE16", "Limburg — Bosland (Overpelt / Pelt Pine)", "Limburg Bosland", 51.215, 5.385),
        ("W12-BE17", "Limburg — Hoge Kempen (Dilsen-Stokkem / Lanklaar)", "Hoge Kempen National Park", 51.005, 5.675),
        ("W12-BE18", "Antwerp — Ravels (Oud-Turnhout / Liereman Woods)", "Campine Gewestbos Ravels", 51.335, 5.025),
        ("W12-BE19", "Flemish Brabant — Meerdaalwoud (Blanden / Vaalbeek)", "Meerdaalwoud Beech", 50.825, 4.665),
        ("W12-BE20", "Antwerp — Postel (Balen / Keiheuvel Woods)", "Campine Postel Woods", 51.185, 5.225),
    ]
    return [
        {
            "zone_id": zid,
            "theater": "BELGIUM_FLANDERS_DHMV",
            "country": "Belgium",
            "region": reg,
            "corridor": corr,
            "lat": lat,
            "lon": lon,
            "half_size_m": 320.0,
            "res_m": 1.0,
            "deep_woodland_interior": True,
            "open_plateau": False,
            "landcover": "deep_beech_pine_forest",
        }
        for zid, reg, corr, lat, lon in specs
    ]


# ---------------------------------------------------------------------------
# Bare-Earth LiDAR Fetcher + Terrain Flatness Helper
# ---------------------------------------------------------------------------

def _fetch_lidar_dtm(theater: str, zone: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
    lat, lon = float(zone["lat"]), float(zone["lon"])
    half_m = float(zone["half_size_m"])
    res_m = float(zone["res_m"])
    if theater == "NETHERLANDS_AHN4":
        return fetch_nl_ahn4_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "FRANCE_LIDAR_HD":
        return fetch_fr_lidarhd_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "SCOTLAND_LIDAR_1M":
        return fetch_scotland_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "GERMANY_NRW_DGM":
        return fetch_de_nrw_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    if theater == "BELGIUM_FLANDERS_DHMV":
        return fetch_be_flanders_dtm(lat, lon, half_size_m=half_m, res_m=res_m, use_cache=True)
    raise ValueError(f"Unknown LiDAR theater: {theater}")


def _compute_tile_flatness(dtm: np.ndarray, slrm: np.ndarray, px_m: float) -> Tuple[float, float]:
    valid_slrm = slrm[np.isfinite(slrm)]
    if valid_slrm.size < 100:
        return 99.0, 999.0
    med_s = float(np.median(valid_slrm))
    tile_mad_cm = float(1.4826 * np.median(np.abs(valid_slrm - med_s)) * 100.0)

    dtm_fill = np.where(np.isfinite(dtm), dtm, np.nanmedian(dtm))
    gy, gx = np.gradient(dtm_fill.astype(np.float32), px_m)
    slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
    med_slope = float(np.nanmedian(slope_deg[np.isfinite(dtm)]))
    return round(med_slope, 2), round(tile_mad_cm, 2)


# ---------------------------------------------------------------------------
# Generic Wave 12 EU Bare-Earth LiDAR Runner
# ---------------------------------------------------------------------------

def run_lidar_theater_wave12(
    theater: str,
    pool: List[Dict[str, Any]],
    cal: Dict[str, Any],
    prior_pts: List[Tuple[float, float]],
    workers: int = 4,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    t0 = time.time()
    target_tiles = THEATER_TARGET_TILES[theater]
    cap = THEATER_CAP[theater]
    prefix = THEATER_PREFIX[theater]
    lidar_src = THEATER_LIDAR_SOURCE[theater]

    # Strict per-theater terrain pre-gates matching mission brief
    if theater == "NETHERLANDS_AHN4":
        max_cand_slope = 5.0
        max_tile_slope = 5.0
        max_tile_mad_cm = 14.0
    elif theater == "FRANCE_LIDAR_HD":
        max_cand_slope = 5.5
        max_tile_slope = 5.5
        max_tile_mad_cm = 10.0
    elif theater == "SCOTLAND_LIDAR_1M":
        max_cand_slope = 12.0
        max_tile_slope = 14.0
        max_tile_mad_cm = 22.0
    elif theater == "GERMANY_NRW_DGM":
        max_cand_slope = 8.0
        max_tile_slope = 9.0
        max_tile_mad_cm = 16.0
    else:  # BELGIUM_FLANDERS_DHMV
        max_cand_slope = 6.5
        max_tile_slope = 7.0
        max_tile_mad_cm = 15.0

    # Pre-filter pool for >= MIN_TILE_CLEARANCE_M from all prior points & >= 900m mutual spacing
    fresh_pool: List[Dict[str, Any]] = []
    sel_pts: List[Tuple[float, float]] = []
    for z in pool:
        lat, lon = float(z["lat"]), float(z["lon"])
        if min_dist_m(lat, lon, prior_pts) < MIN_TILE_CLEARANCE_M:
            continue
        if sel_pts and min_dist_m(lat, lon, sel_pts) < 900.0:
            continue
        fresh_pool.append(z)
        sel_pts.append((lat, lon))

    _log(
        f"\n=== [W12 {theater}] {len(fresh_pool)} fresh pool zones (target={target_tiles}, cap={cap}, "
        f"max_slope={max_cand_slope}°, max_mad={max_tile_mad_cm}cm) ==="
    )

    def _stage1_one(zone: Dict[str, Any]):
        ts = time.time()
        zid = zone["zone_id"]
        deep_wood = bool(zone.get("deep_woodland_interior", False))
        open_plat = bool(zone.get("open_plateau", False))
        allow_rect_v2 = deep_wood or open_plat
        zstat: Dict[str, Any] = {
            "zone_id": zid,
            "theater": theater,
            "region": zone["region"],
            "corridor": zone.get("corridor", ""),
            "lat": zone["lat"],
            "lon": zone["lon"],
            "ok": False,
            "area_km2": 0.0,
            "valid_frac": 0.0,
            "tile_median_slope_deg": None,
            "tile_mad_cm": None,
            "raw_detections": 0,
            "rect_v2_detections": 0,
            "edge_or_quality_filtered": 0,
            "overlap_prior_filtered": 0,
            "vetted_count": 0,
            "auto_killed_modern": 0,
            "auto_killed_known": 0,
            "auto_killed_nonqual_rect": 0,
            "error": None,
        }

        try:
            dtm, meta = _fetch_lidar_dtm(theater, zone)
        except Exception as exc:
            zstat["error"] = f"DTM fetch failed: {exc}"
            _log(f"  [ERR]  {zid}: {zstat['error']}")
            return zstat, [], None

        px_m = float(meta.get("pixel_size_m", zone["res_m"]))
        valid_mask = np.isfinite(dtm)
        valid_frac = float(np.mean(valid_mask))
        area_km2 = float(np.sum(valid_mask) * (px_m ** 2) / 1e6)
        zstat["valid_frac"] = round(valid_frac, 4)
        zstat["area_km2"] = round(area_km2, 4)
        if valid_frac < 0.65:
            zstat["error"] = f"Low valid coverage ({valid_frac:.1%})"
            _log(f"  [SKIP] {zid}: {zstat['error']}")
            return zstat, [], None

        tile_slrm = compute_slrm(dtm.astype(np.float32), px_m, radius_m=15.0)
        med_slope, tile_mad_cm = _compute_tile_flatness(dtm, tile_slrm, px_m)
        zstat["tile_median_slope_deg"] = med_slope
        zstat["tile_mad_cm"] = tile_mad_cm

        if med_slope > max_tile_slope or tile_mad_cm > max_tile_mad_cm:
            zstat["error"] = (
                f"Terrain gate reject (med_slope={med_slope}°>{max_tile_slope}° "
                f"or tile_mad={tile_mad_cm}cm>{max_tile_mad_cm}cm)"
            )
            _log(f"  [SKIP-TERRAIN] {zid}: {zstat['error']}")
            return zstat, [], None

        zstat["ok"] = True
        raw_dets = detect_lidar_structures(dtm, px_m, meta, min_snr=3.3, max_candidates=28)
        rect_dets: List[Dict[str, Any]] = []
        if allow_rect_v2:
            try:
                rect_dets = detect_rectilinear_earthworks_v2(dtm, px_m, meta, min_snr=3.3, max_candidates=10)
                for rd in rect_dets:
                    rd["_from_rect_v2"] = True
            except Exception:
                pass
        zstat["rect_v2_detections"] = len(rect_dets)
        combined = list(raw_dets) + list(rect_dets)
        zstat["raw_detections"] = len(combined)

        h, w = dtm.shape
        filtered: List[Dict[str, Any]] = []
        for d in combined:
            r, c = int(d["row"]), int(d["col"])
            diam = float(d.get("diameter_or_length_m", 30.0))
            is_r2 = bool(d.get("_from_rect_v2", False))
            margin_m = max(120.0, 0.72 * diam) if is_r2 else max(44.0, 0.92 * diam)
            margin_px = int(round(margin_m / px_m))
            if r < margin_px or r >= h - margin_px or c < margin_px or c >= w - margin_px:
                zstat["edge_or_quality_filtered"] += 1
                continue

            lat, lon = float(d["lat"]), float(d["lon"])
            if min_dist_m(lat, lon, prior_pts) < MIN_CLEARANCE_M:
                zstat["overlap_prior_filtered"] += 1
                continue

            slope = float(d.get("mean_slope_deg", 0.0))
            plow = float(d.get("plow_fft_score", 0.0))
            relief = float(d.get("relief_amplitude_cm", 0.0))
            sym = float(d.get("radial_or_ortho_score", 0.0))
            snr = float(d.get("snr_sigma", 0.0))
            dmad = float(d.get("tile_mad_cm", tile_mad_cm))

            if (
                slope > max_cand_slope
                or dmad > max_tile_mad_cm
                or plow > 0.58
                or relief < 14.0
                or relief > 350.0
                or sym < 0.48
                or snr < 3.3
            ):
                zstat["edge_or_quality_filtered"] += 1
                continue
            if is_r2 and (plow > 0.50 or sym < IRONCLAD_MIN_SYM):
                zstat["edge_or_quality_filtered"] += 1
                continue

            if not _passes_v21_gate(
                d,
                dtm,
                tile_slrm,
                px_m,
                flat_isolated=True,
                barrow_strict=True,
                allow_deep_rect_v2=allow_rect_v2,
            ):
                zstat["edge_or_quality_filtered"] += 1
                continue

            d["_zone"] = zone
            d["_zone_id"] = zid
            d["_priority"] = _priority_rank(d)
            d["_tile_mad_cm"] = tile_mad_cm
            filtered.append(d)

        filtered.sort(key=lambda x: x["_priority"], reverse=True)
        selected: List[Dict[str, Any]] = []
        morph_cnt: Dict[str, int] = {}
        for d in filtered:
            lat, lon = float(d["lat"]), float(d["lon"])
            if any(haversine_m(lat, lon, float(s["lat"]), float(s["lon"])) < 40.0 for s in selected):
                continue
            m = d["morphology"]
            if morph_cnt.get(m, 0) >= 3:
                continue
            selected.append(d)
            morph_cnt[m] = morph_cnt.get(m, 0) + 1
            if len(selected) >= 6:
                break

        zstat["vetted_count"] = len(selected)
        _log(
            f"  [S1 {theater[:2]}] {zid:8s} | {area_km2:.2f} km2 | slp={med_slope:4.1f}° mad={tile_mad_cm:4.1f}cm | "
            f"raw={len(raw_dets):2d}+r2={len(rect_dets):2d} pass={len(filtered):2d} vet={len(selected)} ({time.time()-ts:.1f}s)"
        )
        return zstat, selected, (dtm, meta)

    zone_logs_map: Dict[str, Dict[str, Any]] = {}
    dtm_store: Dict[str, Tuple[np.ndarray, Dict[str, Any]]] = {}
    all_to_vet: List[Dict[str, Any]] = []

    cursor = 0
    while sum(1 for s in zone_logs_map.values() if s["ok"]) < target_tiles and cursor < len(fresh_pool):
        need = target_tiles - sum(1 for s in zone_logs_map.values() if s["ok"])
        batch = fresh_pool[cursor : cursor + max(need, workers)]
        cursor += len(batch)
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for zstat, dets, dtm_pair in ex.map(_stage1_one, batch):
                zid = zstat["zone_id"]
                zone_logs_map[zid] = zstat
                if dtm_pair is not None and dets:
                    dtm_store[zid] = dtm_pair
                all_to_vet.extend(dets)
                if sum(1 for s in zone_logs_map.values() if s["ok"]) >= target_tiles:
                    break

    # Stage 2: Parallel Registry Vetting
    def _stage2_one(det: Dict[str, Any]):
        diam = float(det.get("diameter_or_length_m", 30.0))
        fp_rad = max(32.0, min(62.0, 0.55 * diam))
        try:
            reg = vet_candidate_registries(
                float(det["lat"]),
                float(det["lon"]),
                radius_m=500.0,
                footprint_radius_m=fp_rad,
                known_match_threshold_m=150.0,
                use_cache=True,
            )
        except Exception:
            reg = {
                "nhle_nearest_m": None,
                "nrhp_nearest_m": None,
                "wikidata_nearest_m": None,
                "osm_historic_nearest_m": None,
                "osm_modern_kill": False,
                "osm_modern_tags": [],
                "novelty_status": "UNCHARTED_CANDIDATE",
                "details": {},
            }
        pre_sc = score_candidate(
            det, s2_features=None, sar_features=None, registry_vetting=reg, canopy_occluded=False, calibration_params=cal
        )
        return det, reg, pre_sc

    uncharted: List[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, float]]] = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for det, reg, pre_sc in ex.map(_stage2_one, all_to_vet):
            zid = det["_zone_id"]
            st = reg.get("novelty_status", "UNCHARTED_CANDIDATE")
            if reg.get("osm_modern_kill", False) or st == "MUNDANE_MODERN_KILL":
                zone_logs_map[zid]["auto_killed_modern"] += 1
                continue
            if st in ("KNOWN_REGISTRY_MATCH", "KNOWN_MONUMENT"):
                zone_logs_map[zid]["auto_killed_known"] += 1
                continue
            uncharted.append((det, reg, pre_sc))

    uncharted.sort(
        key=lambda t: (float(t[2]["raw_log_bf"]) * 0.7 + float(t[0]["_priority"]) * 0.3, float(t[0]["radial_or_ortho_score"])),
        reverse=True,
    )
    deduped = []
    for item in uncharted:
        lat, lon = float(item[0]["lat"]), float(item[0]["lon"])
        if any(haversine_m(lat, lon, float(p[0]["lat"]), float(p[0]["lon"])) < 85.0 for p in deduped):
            continue
        deduped.append(item)

    gated = [it for it in deduped if float(it[2]["raw_log_bf"]) >= (IRONCLAD_MIN_BF - 1.8)]
    zcnt: Dict[str, int] = {}
    chosen = []
    for it in gated:
        zid = it[0]["_zone_id"]
        if zcnt.get(zid, 0) >= 2:
            continue
        chosen.append(it)
        zcnt[zid] = zcnt.get(zid, 0) + 1
        if len(chosen) >= cap + 12:
            break

    _log(f"  [S2 {theater[:2]}] uncharted={len(deduped)} pregate={len(gated)} enriching={len(chosen)} ({time.time()-t0:.1f}s)")

    # Fetch Sentinel-2 per needed zone
    needed_zones = {it[0]["_zone_id"]: it[0]["_zone"] for it in chosen}
    s2_store: Dict[str, Optional[Tuple[Dict[str, np.ndarray], Dict[str, Any]]]] = {}

    def _fetch_s2(z: Dict[str, Any]):
        try:
            d, m = fetch_sentinel2_cropmark(
                float(z["lat"]), float(z["lon"]), half_size_m=float(z["half_size_m"]) + 80.0, res_m=10.0, use_cache=True
            )
            return z["zone_id"], (d, m)
        except Exception:
            return z["zone_id"], None

    if needed_zones:
        with ThreadPoolExecutor(max_workers=min(4, len(needed_zones))) as ex:
            for zid, b in ex.map(_fetch_s2, needed_zones.values()):
                s2_store[zid] = b

    # Stage 3: Enrich + Strict Ironclad Gate
    def _stage3_one(item):
        det, reg, _ = item
        zone = det["_zone"]
        zid = zone["zone_id"]
        dtm, dtm_meta = dtm_store[zid]
        lat, lon = float(det["lat"]), float(det["lon"])
        diam = float(det.get("diameter_or_length_m", 30.0))
        px_m = float(dtm_meta.get("pixel_size_m", zone["res_m"]))
        patch_half_m = max(95.0, min(155.0, round(diam * 1.45 / 5.0) * 5.0))
        is_r2 = bool(det.get("_from_rect_v2", False))

        opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(
            lat, lon, half_size_m=max(patch_half_m, 155.0) if is_r2 else patch_half_m
        )
        canopy_occ, canopy_frac, full_canopy_frac = _compute_canopy_metrics(opt_rgb, zone.get("landcover", ""))

        if is_r2:
            is_deep = canopy_occ and full_canopy_frac >= 0.42 and canopy_frac >= 0.45
            is_open = bool(zone.get("open_plateau", False)) and float(det.get("plow_fft_score", 0.0)) <= 0.48
            if not (is_deep or is_open):
                return None, None, zid, "nonqual_rect"

        if opt_rgb is not None and is_r2 and max(patch_half_m, 155.0) > patch_half_m + 5.0:
            opt_rgb, opt_meta, opt_src = _fetch_candidate_optical(lat, lon, half_size_m=patch_half_m)

        lpatch = _extract_lidar_patch(dtm, px_m, int(det["row"]), int(det["col"]), patch_half_m)
        if lpatch is None:
            return None, None, zid, "patch_fail"

        s2_b = s2_store.get(zid)
        s2_d, s2_m = s2_b if s2_b is not None else (None, None)
        s2_feats = extract_s2_features_at_point(lat, lon, s2_d, s2_m)
        s2_dndvi, s2_swir = _crop_s2_patch(s2_d, s2_m, lat, lon, patch_half_m)

        scores = score_candidate(
            det, s2_features=s2_feats, sar_features=None, registry_vetting=reg, canopy_occluded=canopy_occ, calibration_params=cal
        )
        raw_bf = float(scores.get("raw_log_bf", 0.0))
        post_p = float(scores.get("posterior_prob", 0.0))
        snr_v = float(det.get("snr_sigma", 0.0))
        sym_v = float(det.get("radial_or_ortho_score", 0.0))

        if raw_bf < IRONCLAD_MIN_BF or post_p < IRONCLAD_MIN_PROB or snr_v < IRONCLAD_MIN_SNR or sym_v < IRONCLAD_MIN_SYM:
            return None, None, zid, "below_ironclad"

        sources = [lidar_src]
        if s2_d is not None:
            sources.append("Sentinel2_L2A")
        if opt_src:
            sources.append(opt_src)

        patch_arrays = {
            "dtm": lpatch["dtm"],
            "slrm": lpatch["slrm"],
            "svf": lpatch["svf"],
            "openness_pos": lpatch["openness_pos"],
            "vat": lpatch["vat"],
            "optical_rgb": opt_rgb,
            "s2_delta_ndvi": s2_dndvi,
            "s2_swir": s2_swir,
            "meta": json.dumps(
                {
                    "pixel_size_m": px_m,
                    "optical_pixel_size_m": float(opt_meta.get("pixel_size_m", 0.35)) if opt_meta else 0.35,
                    "patch_half_m": patch_half_m,
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "zone_id": zid,
                    "theater": theater,
                    "source": dtm_meta.get("source", lidar_src),
                    "optical_source": opt_src,
                    "canopy_fraction": canopy_frac,
                    "full_window_canopy_fraction": full_canopy_frac,
                    "wave": WAVE_TAG,
                }
            ),
        }

        cand = {
            "candidate_id": "",
            "theater": theater,
            "country": zone["country"],
            "region": zone["region"],
            "zone_id": zid,
            "corridor": zone.get("corridor", ""),
            "wave": WAVE_TAG,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "morphology": det["morphology"],
            "archetype": det["morphology"],
            "diameter_or_length_m": round(diam, 1),
            "diameter_m": round(diam, 1),
            "width_m": round(float(det.get("width_m", diam)), 1),
            "detector_template_m": round(diam, 1),
            "relief_amplitude_cm": round(float(det.get("relief_amplitude_cm", 0.0)), 1),
            "snr_sigma": round(snr_v, 2),
            "radial_or_ortho_score": round(sym_v, 3),
            "mean_slope_deg": round(float(det.get("mean_slope_deg", 0.0)), 2),
            "tile_mad_cm": round(float(det.get("_tile_mad_cm", 0.0)), 2),
            "canopy_occluded": bool(canopy_occ),
            "canopy_fraction": canopy_frac,
            "data_sources": sources,
            "scores": scores,
            "raw_log_bf": round(raw_bf, 4),
            "posterior_prob": round(post_p, 4),
            "detector_metrics": {
                "bank_ditch_contrast_cm": float(det.get("bank_ditch_contrast_cm", 0.0)),
                "azimuth_coverage": float(det.get("azimuth_coverage", 0.0)),
                "compactness": float(det.get("compactness", 0.0)),
                "plow_fft_score": float(det.get("plow_fft_score", 0.0)),
                "mean_slope_deg": float(det.get("mean_slope_deg", 0.0)),
                "tile_mad_cm": float(det.get("_tile_mad_cm", 0.0)),
                "from_rect_v2": is_r2,
                "full_window_canopy_fraction": full_canopy_frac,
                "s2_features": s2_feats,
            },
            "registry_vetting": _clean_registry_block(reg),
            "redteam_status": "PENDING",
            "redteam_reason": "",
            "plate_path": "",
            "tile_npz_path": "",
            "patch_path": "",
        }
        return cand, patch_arrays, zid, "ok"

    enriched = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for cand, parrays, zid, reason in ex.map(_stage3_one, chosen):
            if reason == "nonqual_rect":
                zone_logs_map[zid]["auto_killed_nonqual_rect"] += 1
            elif cand is not None and parrays is not None:
                enriched.append((cand, parrays))

    enriched.sort(key=lambda t: (-float(t[0]["raw_log_bf"]), -float(t[0]["posterior_prob"])))
    top_pairs = enriched[:cap]

    final_cands: List[Dict[str, Any]] = []
    for idx, (cand, parrays) in enumerate(top_pairs):
        cid = f"{prefix}-{901 + idx:03d}"
        cand["candidate_id"] = cid
        cand["plate_path"] = f"docs/plates/{cid}.jpg"
        npz_rel = _save_patch_npz(cid, parrays)
        cand["tile_npz_path"] = npz_rel
        cand["patch_path"] = npz_rel
        final_cands.append(cand)

    zone_logs = [zone_logs_map[z["zone_id"]] for z in fresh_pool if z["zone_id"] in zone_logs_map]
    stats = {
        "theater": theater,
        "wave": WAVE_TAG,
        "tiles_requested": len(zone_logs),
        "tiles_ok": sum(1 for s in zone_logs if s["ok"]),
        "area_km2": round(sum(s["area_km2"] for s in zone_logs if s["ok"]), 3),
        "raw_detections": sum(s["raw_detections"] for s in zone_logs),
        "rect_v2_detections": sum(s["rect_v2_detections"] for s in zone_logs),
        "auto_killed_modern": sum(s["auto_killed_modern"] for s in zone_logs),
        "auto_killed_known": sum(s["auto_killed_known"] for s in zone_logs),
        "auto_killed_nonqual_rect": sum(s["auto_killed_nonqual_rect"] for s in zone_logs),
        "uncharted_before_gate": len(deduped),
        "stage3_ironclad_pass": len(enriched),
        "final_ironclad_candidates": len(final_cands),
        "elapsed_s": round(time.time() - t0, 1),
        "zones": zone_logs,
    }
    _log(
        f"=== [W12 {theater} DONE] {stats['tiles_ok']}/{stats['tiles_requested']} tiles "
        f"({stats['area_km2']:.2f} km²), ironclad={len(final_cands)}/{len(enriched)} in {stats['elapsed_s']:.1f}s ==="
    )
    return final_cands, stats


# ---------------------------------------------------------------------------
# Export & Merge
# ---------------------------------------------------------------------------

def merge_and_export() -> List[Dict[str, Any]]:
    all_cands: List[Dict[str, Any]] = []
    by_theater: Dict[str, Any] = {}
    for th in ALL_THEATERS:
        fp = RUNS_DIR / f"{th}.json"
        if not fp.exists():
            _log(f"[WARN] Missing theater run file: {fp}")
            continue
        doc = json.loads(fp.read_text(encoding="utf-8"))
        all_cands.extend(doc.get("candidates", []))
        by_theater[th] = doc.get("stats", {})

    all_cands.sort(key=lambda c: (ALL_THEATERS.index(c["theater"]), c["candidate_id"]))

    OUT_CANDS_JSON.write_text(
        json.dumps(
            {
                "version": WAVE_TAG,
                "campaign": "CHTHONOS v3.4 Operation Frontier Expansion - Wave 12 EU Sub-Canopy LiDAR Sweep",
                "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "ironclad_gate": {
                    "min_raw_log_bf": IRONCLAD_MIN_BF,
                    "min_posterior_prob": IRONCLAD_MIN_PROB,
                    "min_snr_sigma": IRONCLAD_MIN_SNR,
                    "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
                },
                "total_candidates": len(all_cands),
                "candidates": all_cands,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    csv_fields = [
        "candidate_id",
        "theater",
        "country",
        "region",
        "zone_id",
        "lat",
        "lon",
        "morphology",
        "diameter_or_length_m",
        "width_m",
        "relief_amplitude_cm",
        "mean_slope_deg",
        "snr_sigma",
        "radial_or_ortho_score",
        "canopy_occluded",
        "raw_log_bf",
        "posterior_prob",
        "novelty_status",
        "osm_modern_kill",
        "plate_path",
        "tile_npz_path",
    ]
    with OUT_CANDS_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for c in all_cands:
            rv = c.get("registry_vetting", {})
            row = dict(c)
            row["novelty_status"] = rv.get("novelty_status", "UNCHARTED_CANDIDATE")
            row["osm_modern_kill"] = rv.get("osm_modern_kill", False)
            w.writerow(row)

    total_tiles = sum(int(s.get("tiles_ok", 0)) for s in by_theater.values())
    total_area = round(sum(float(s.get("area_km2", 0.0)) for s in by_theater.values()), 3)
    total_raw = sum(int(s.get("raw_detections", 0)) for s in by_theater.values())

    stats = {
        "version": WAVE_TAG,
        "campaign": "CHTHONOS v3.4 Operation Frontier Expansion - Wave 12 EU Sub-Canopy LiDAR Sweep",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ironclad_gate": {
            "min_raw_log_bf": IRONCLAD_MIN_BF,
            "min_posterior_prob": IRONCLAD_MIN_PROB,
            "min_snr_sigma": IRONCLAD_MIN_SNR,
            "min_radial_or_ortho_score": IRONCLAD_MIN_SYM,
        },
        "total_tiles_ok": total_tiles,
        "total_area_km2": total_area,
        "total_raw_detections": total_raw,
        "total_candidates": len(all_cands),
        "by_theater_counts": {th: sum(1 for c in all_cands if c["theater"] == th) for th in ALL_THEATERS},
        "theaters": by_theater,
    }
    OUT_STATS_JSON.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    _log(
        f"\n[MERGED WAVE 12 EU] {total_tiles} tiles ({total_area:.2f} km²), "
        f"{len(all_cands)} Tier-1 Ironclad candidates -> {stats['by_theater_counts']}"
    )
    return all_cands


# ---------------------------------------------------------------------------
# Plate Rendering & 3x3 Visual Triage Contact Sheets
# ---------------------------------------------------------------------------

def render_plates_and_sheets() -> None:
    from PIL import Image, ImageDraw
    from src.vetting.plate_generator import render_candidate_plate

    doc = json.loads(OUT_CANDS_JSON.read_text(encoding="utf-8"))
    cands = doc.get("candidates", [])
    if not cands:
        _log("[PLATES] No candidates to render.")
        return

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    TRIAGE_DIR.mkdir(parents=True, exist_ok=True)

    rendered_paths: List[Tuple[Dict[str, Any], Path]] = []
    for c in cands:
        cid = c["candidate_id"]
        npz_path = PROJECT_ROOT / c["tile_npz_path"]
        plate_path = PLATES_DIR / f"{cid}.jpg"
        try:
            render_candidate_plate(c, npz_path, plate_path)
            rendered_paths.append((c, plate_path))
            _log(f"  [PLATE] {cid} -> {plate_path.name}")
        except Exception as exc:
            _log(f"  [PLATE-ERR] {cid}: {exc}")

    # Build compact 3x3 contact sheets
    cell_w, cell_h = 640, 420
    pad = 12
    sheet_idx = 1
    for i in range(0, len(rendered_paths), 9):
        chunk = rendered_paths[i : i + 9]
        cols, rows = 3, 3
        canvas = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * cell_h + (rows + 1) * pad), (18, 18, 22))
        draw = ImageDraw.Draw(canvas)
        for j, (c, ppath) in enumerate(chunk):
            r, col = divmod(j, cols)
            x0 = pad + col * (cell_w + pad)
            y0 = pad + r * (cell_h + pad)
            try:
                im = Image.open(ppath).convert("RGB")
                im.thumbnail((cell_w, cell_h - 26))
                canvas.paste(im, (x0 + (cell_w - im.width) // 2, y0 + 24))
            except Exception:
                pass
            lbl = (
                f"{c['candidate_id']} | {c['morphology']} | {c['diameter_or_length_m']}m | "
                f"BF={c['raw_log_bf']:.1f} P={c['posterior_prob']:.2f} | {c['country']}"
            )
            draw.text((x0 + 6, y0 + 4), lbl, fill=(240, 230, 190))
        out_sheet = TRIAGE_DIR / f"eu_triage_sheet_{sheet_idx:02d}.jpg"
        canvas.save(out_sheet, quality=88)
        _log(f"  [SHEET] {out_sheet.name} ({len(chunk)} candidates)")
        sheet_idx += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="CHTHONOS v3.4 Wave 12 EU Sub-Canopy LiDAR Sweep")
    parser.add_argument("--theater", choices=list(ALL_THEATERS) + ["ALL"], default="ALL")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--merge-only", action="store_true")
    parser.add_argument("--render-plates", action="store_true")
    args = parser.parse_args()

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    if args.merge_only:
        merge_and_export()
        if args.render_plates:
            render_plates_and_sheets()
        return

    if args.render_plates and not args.merge_only and args.theater == "ALL" and OUT_CANDS_JSON.exists():
        # Allow standalone --render-plates
        pass

    cal = load_frozen_gates()
    prior_pts = load_all_prior_points()
    _log(
        f"[v3.4 Wave 12 EU] Loaded {len(prior_pts)} prior exclusion points "
        f"(clearance >= {MIN_CLEARANCE_M}m) | frozen={cal.get('frozen')}"
    )

    pools = {
        "NETHERLANDS_AHN4": build_nl_wave12_pool,
        "FRANCE_LIDAR_HD": build_fr_wave12_pool,
        "SCOTLAND_LIDAR_1M": build_scotland_wave12_pool,
        "GERMANY_NRW_DGM": build_de_wave12_pool,
        "BELGIUM_FLANDERS_DHMV": build_be_wave12_pool,
    }

    theaters = list(ALL_THEATERS) if args.theater == "ALL" else [args.theater]
    for th in theaters:
        cands, stats = run_lidar_theater_wave12(th, pools[th](), cal, prior_pts, workers=args.workers)
        (RUNS_DIR / f"{th}.json").write_text(
            json.dumps({"stats": stats, "candidates": cands}, indent=2),
            encoding="utf-8",
        )

    if args.theater == "ALL":
        merge_and_export()
        if args.render_plates:
            render_plates_and_sheets()


if __name__ == "__main__":
    main()
