"""Real multi-registry archaeological & mundane-null vetting for CHTHONOS.

Live spatial cross-matching with local JSON caching (`data/raw/registry_cache/`):
  1. Historic England NHLE (auto-discovers Scheduled Monuments, Listed Buildings,
     Battlefields, Parks & Gardens, World Heritage Sites on official ArcGIS FeatureServer)
  2. US NPS National Register of Historic Places (NRHP Points & Polygons MapServer)
  3. Wikidata SPARQL geo-query (archaeological sites, monuments, earthworks, forts, ruins)
  4. OSM Overpass (fast primary `maps.mail.ru` + fallback `overpass-api.de`) checking BOTH:
     - Existing `historic` / `archaeological_site` / `ruins` tags within search radius
     - Modern mundane-null infrastructure kills (`building`, `landuse=quarry/industrial/...`,
       `highway`, `junction=roundabout`, `power`, `man_made=storage_tank/silo/...`,
       `leisure=golf_course/pitch`, `water=pond/reservoir`) including `is_in` enclosing polygons!
"""

from __future__ import annotations

import hashlib
import json
import math
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REG_CACHE_DIR = PROJECT_ROOT / "data" / "raw" / "registry_cache"
REG_CACHE_DIR.mkdir(parents=True, exist_ok=True)

USER_AGENT = "CHTHONOS-Archaeological-Forensics/1.0 (scientific research)"

NHLE_BASE_URL = (
    "https://services-eu1.arcgis.com/ZOdPfBS3aqqDYPUQ/arcgis/rest/services/"
    "National_Heritage_List_for_England_NHLE_v02_VIEW/FeatureServer"
)
NRHP_BASE_URL = "https://mapservices.nps.gov/arcgis/rest/services/cultural_resources/nrhp_locations/MapServer"
WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"
OVERPASS_ENDPOINTS = (
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
)

_SESSION_LOCAL = threading.local()
_NHLE_LAYERS_CACHE: Optional[Dict[int, str]] = None
_NHLE_LOCK = threading.Lock()


def _get_session() -> requests.Session:
    sess = getattr(_SESSION_LOCAL, "session", None)
    if sess is None:
        sess = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.7,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET", "POST"),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=8, pool_maxsize=8)
        sess.mount("https://", adapter)
        sess.mount("http://", adapter)
        sess.headers.update({"User-Agent": USER_AGENT})
        _SESSION_LOCAL.session = sess
    return sess


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in meters between two WGS84 points."""
    r = 6371008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp * 0.5) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl * 0.5) ** 2
    return float(2.0 * r * math.asin(min(1.0, math.sqrt(a))))


def _cache_file(prefix: str, key_dict: Dict[str, Any]) -> Path:
    digest = hashlib.sha256(json.dumps(key_dict, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return REG_CACHE_DIR / f"{prefix}_{digest}.json"


def _read_json_cache(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _write_json_cache(path: Path, payload: Dict[str, Any]) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except Exception:
        pass


def _ring_min_distance_m(lat: float, lon: float, rings: List[List[List[float]]]) -> float:
    """Compute distance in meters from (lat, lon) to polygon rings (0.0 if point is inside)."""
    best = float("inf")
    # Ray-casting point-in-polygon on exterior ring
    for ring in rings:
        if len(ring) < 3:
            continue
        inside = False
        n = len(ring)
        j = n - 1
        for i in range(n):
            xi, yi = float(ring[i][0]), float(ring[i][1])
            xj, yj = float(ring[j][0]), float(ring[j][1])
            d = haversine_m(lat, lon, yi, xi)
            if d < best:
                best = d
            if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / ((yj - yi) + 1e-15) + xi):
                inside = not inside
            j = i
        if inside:
            return 0.0
    return best


# ---------------------------------------------------------------------------
# 1. Historic England NHLE (Official England Heritage Registry)
# ---------------------------------------------------------------------------

def _discover_nhle_layers() -> Dict[int, str]:
    global _NHLE_LAYERS_CACHE
    with _NHLE_LOCK:
        if _NHLE_LAYERS_CACHE is not None:
            return _NHLE_LAYERS_CACHE
    try:
        r = _get_session().get(f"{NHLE_BASE_URL}?f=json", timeout=15)
        if r.ok:
            layers = {int(l["id"]): str(l["name"]) for l in r.json().get("layers", [])}
            if layers:
                with _NHLE_LOCK:
                    _NHLE_LAYERS_CACHE = layers
                return layers
    except Exception:
        pass
    fallback = {
        0: "Listed Building points",
        3: "Listed Building polygons",
        6: "Scheduled Monuments",
        7: "Parks and Gardens",
        8: "Battlefields",
        10: "World Heritage Sites",
    }
    with _NHLE_LOCK:
        _NHLE_LAYERS_CACHE = fallback
    return fallback


def query_nhle(
    lat: float,
    lon: float,
    radius_m: float = 500.0,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """Query Historic England NHLE (Scheduled Monuments, Listed Buildings, etc.) within radius_m."""
    # Fast geographic guard: England bounds
    if not (49.8 <= lat <= 55.9 and -6.5 <= lon <= 2.1):
        return {"in_coverage": False, "nearest_m": None, "nearest_name": None, "nearest_layer": None, "hits": []}

    cpath = _cache_file("nhle", {"lat": round(lat, 4), "lon": round(lon, 4), "r": int(radius_m)})
    if use_cache:
        cached = _read_json_cache(cpath)
        if cached is not None:
            return cached

    layers = _discover_nhle_layers()
    # Query monument-level designations only (exclude multi-km World Heritage landscape polygons)
    target_ids = [
        lid for lid, name in layers.items()
        if any(k in name.lower() for k in ("scheduled", "listed building", "battlefield"))
    ]
    if not target_ids:
        target_ids = [6, 0, 3]

    dlat = radius_m / 111320.0
    dlon = radius_m / (111320.0 * max(0.2, math.cos(math.radians(lat))))
    geom = json.dumps({
        "xmin": lon - dlon,
        "ymin": lat - dlat,
        "xmax": lon + dlon,
        "ymax": lat + dlat,
        "spatialReference": {"wkid": 4326},
    })

    hits: List[Dict[str, Any]] = []
    sess = _get_session()
    for lid in target_ids:
        try:
            resp = sess.get(
                f"{NHLE_BASE_URL}/{lid}/query",
                params={
                    "geometry": geom,
                    "geometryType": "esriGeometryEnvelope",
                    "inSR": "4326",
                    "spatialRel": "esriSpatialRelIntersects",
                    "outFields": "*",
                    "returnGeometry": "true",
                    "outSR": "4326",
                    "resultRecordCount": 25,
                    "f": "json",
                },
                timeout=20,
            )
            if not resp.ok:
                continue
            feats = resp.json().get("features", [])
            lname = layers.get(lid, f"layer_{lid}")
            for feat in feats:
                attrs = feat.get("attributes", {}) or {}
                g = feat.get("geometry", {}) or {}
                name = attrs.get("Name") or attrs.get("NAME") or attrs.get("ListEntry") or "NHLE Entry"
                entry_id = attrs.get("ListEntry") or attrs.get("OBJECTID")
                dist = None
                if "x" in g and "y" in g:
                    dist = haversine_m(lat, lon, float(g["y"]), float(g["x"]))
                elif "rings" in g and g["rings"]:
                    dist = _ring_min_distance_m(lat, lon, g["rings"])
                if dist is not None and dist <= radius_m * 1.35:
                    hits.append({
                        "name": str(name),
                        "list_entry": str(entry_id) if entry_id is not None else None,
                        "layer": lname,
                        "layer_id": lid,
                        "distance_m": round(float(dist), 1),
                    })
        except Exception:
            continue

    hits.sort(key=lambda h: h["distance_m"])
    result = {
        "in_coverage": True,
        "nearest_m": hits[0]["distance_m"] if hits else None,
        "nearest_name": hits[0]["name"] if hits else None,
        "nearest_layer": hits[0]["layer"] if hits else None,
        "hits": hits[:10],
    }
    if use_cache:
        _write_json_cache(cpath, result)
    return result


# ---------------------------------------------------------------------------
# 2. US NPS National Register of Historic Places (NRHP)
# ---------------------------------------------------------------------------

def query_nrhp(
    lat: float,
    lon: float,
    radius_m: float = 500.0,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """Query US NPS NRHP Points & Polygons MapServer within radius_m."""
    if not (24.0 <= lat <= 72.0 and -170.0 <= lon <= -65.0):
        return {"in_coverage": False, "nearest_m": None, "nearest_name": None, "hits": []}

    cpath = _cache_file("nrhp", {"lat": round(lat, 4), "lon": round(lon, 4), "r": int(radius_m)})
    if use_cache:
        cached = _read_json_cache(cpath)
        if cached is not None:
            return cached

    dlat = radius_m / 111320.0
    dlon = radius_m / (111320.0 * max(0.2, math.cos(math.radians(lat))))
    geom = json.dumps({
        "xmin": lon - dlon,
        "ymin": lat - dlat,
        "xmax": lon + dlon,
        "ymax": lat + dlat,
        "spatialReference": {"wkid": 4326},
    })

    hits: List[Dict[str, Any]] = []
    sess = _get_session()
    for lid, lname in ((0, "NRHP Points"), (1, "NRHP Polygons")):
        try:
            resp = sess.get(
                f"{NRHP_BASE_URL}/{lid}/query",
                params={
                    "geometry": geom,
                    "geometryType": "esriGeometryEnvelope",
                    "inSR": "4326",
                    "spatialRel": "esriSpatialRelIntersects",
                    "outFields": "*",
                    "returnGeometry": "true",
                    "outSR": "4326",
                    "resultRecordCount": 25,
                    "f": "json",
                },
                timeout=20,
            )
            if not resp.ok:
                continue
            for feat in resp.json().get("features", []):
                attrs = feat.get("attributes", {}) or {}
                g = feat.get("geometry", {}) or {}
                refnum = attrs.get("NRIS_Refnum") or attrs.get("REFNUM")
                name = attrs.get("RESNAME") or refnum or "NRHP Site"
                dist = None
                if "x" in g and "y" in g:
                    dist = haversine_m(lat, lon, float(g["y"]), float(g["x"]))
                elif "rings" in g and g["rings"]:
                    dist = _ring_min_distance_m(lat, lon, g["rings"])
                if dist is not None and dist <= radius_m * 1.35:
                    hits.append({
                        "name": str(name),
                        "refnum": refnum,
                        "layer": lname,
                        "distance_m": round(float(dist), 1),
                    })
        except Exception:
            continue

    hits.sort(key=lambda h: h["distance_m"])
    result = {
        "in_coverage": True,
        "nearest_m": hits[0]["distance_m"] if hits else None,
        "nearest_name": hits[0]["name"] if hits else None,
        "hits": hits[:10],
    }
    if use_cache:
        _write_json_cache(cpath, result)
    return result


# ---------------------------------------------------------------------------
# 3. Wikidata SPARQL Archaeological Geo-Query
# ---------------------------------------------------------------------------

def query_wikidata_archaeology(
    lat: float,
    lon: float,
    radius_m: float = 500.0,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """Query Wikidata SPARQL for archaeological sites, monuments, earthworks, forts, ruins within radius_m."""
    cpath = _cache_file("wikidata", {"lat": round(lat, 4), "lon": round(lon, 4), "r": int(radius_m)})
    if use_cache:
        cached = _read_json_cache(cpath)
        if cached is not None:
            return cached

    radius_km = max(0.1, float(radius_m) / 1000.0)
    # Fast bounded wikibase:around query matching archaeological/monument classes OR heritage designation (P1435)
    sparql = f"""
SELECT DISTINCT ?item ?itemLabel ?dist ?typeLabel WHERE {{
  SERVICE wikibase:around {{
    ?item wdt:P625 ?loc .
    bd:serviceParam wikibase:center "Point({lon:.6f} {lat:.6f})"^^geo:wktLiteral .
    bd:serviceParam wikibase:radius "{radius_km:.3f}" .
    bd:serviceParam wikibase:distance ?dist .
  }}
  {{
    ?item wdt:P31 ?type .
    VALUES ?type {{
      wd:Q839954 wd:Q34023 wd:Q744099 wd:Q88205 wd:Q109607 wd:Q164240
      wd:Q1200660 wd:Q4989906 wd:Q21010817 wd:Q57821 wd:Q23413
      wd:Q1303167 wd:Q192611 wd:Q2882276 wd:Q1076486 wd:Q15243209
      wd:Q3947 wd:Q655686 wd:Q16999091 wd:Q267596 wd:Q13424466
      wd:Q811979 wd:Q12280 wd:Q207694
    }}
  }} UNION {{
    ?item wdt:P1435 ?heritage .
    OPTIONAL {{ ?item wdt:P31 ?type . }}
  }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,de,fr,nl,es". }}
}}
ORDER BY ?dist
LIMIT 15
"""
    hits: List[Dict[str, Any]] = []
    ok = False
    try:
        resp = _get_session().get(
            WIKIDATA_SPARQL_URL,
            params={"format": "json", "query": sparql},
            headers={"Accept": "application/sparql-results+json", "User-Agent": USER_AGENT},
            timeout=25,
        )
        if resp.ok:
            ok = True
            seen_qids = set()
            for row in resp.json().get("results", {}).get("bindings", []):
                uri = row.get("item", {}).get("value", "")
                qid = uri.rsplit("/", 1)[-1]
                if qid in seen_qids:
                    continue
                seen_qids.add(qid)
                dist_km = float(row.get("dist", {}).get("value", 999.0))
                hits.append({
                    "qid": qid,
                    "name": row.get("itemLabel", {}).get("value", qid),
                    "type": row.get("typeLabel", {}).get("value", ""),
                    "distance_m": round(dist_km * 1000.0, 1),
                })
    except Exception:
        pass

    hits.sort(key=lambda h: h["distance_m"])
    result = {
        "ok": ok,
        "nearest_m": hits[0]["distance_m"] if hits else None,
        "nearest_name": hits[0]["name"] if hits else None,
        "hits": hits[:10],
    }
    if use_cache and ok:
        _write_json_cache(cpath, result)
    return result


# ---------------------------------------------------------------------------
# 4. OSM Overpass (Historic + Mundane-Null Modern Infrastructure Kills)
# ---------------------------------------------------------------------------

def _classify_osm_modern(tags: Dict[str, str]) -> Optional[Tuple[str, bool]]:
    """Return `(modern_tag, is_tight_only)` if OSM tags denote modern mundane infrastructure.

    `is_tight_only=True` applies to linear roads (`highway=*`, excluding roundabouts) and
    natural/lake water bodies so a nearby road 35m away or an adjacent oxbow lake does not
    falsely kill an ancient monument, while still killing roads/ponds intersecting the footprint
    (<= 22m or enclosing polygon).
    """
    if not tags:
        return None
    # Do not flag genuine historic ruins/monuments as modern buildings
    if tags.get("historic") in ("archaeological_site", "ruins", "tumulus", "earthworks", "fort", "castle", "monument", "roman_road"):
        return None
    if tags.get("ruins") in ("yes", "ancient", "roman"):
        return None

    if tags.get("junction") == "roundabout":
        return ("junction=roundabout", False)
    if "building" in tags and tags["building"] not in ("no", "ruins"):
        return (f"building={tags['building']}", False)
    lu = tags.get("landuse", "")
    # Note: landuse=military excluded from hard kills (military heaths like Veluwe & Salisbury Plain preserve prime ancient monuments)
    if lu in ("quarry", "industrial", "residential", "commercial", "retail", "farmyard", "reservoir", "basin", "landfill", "construction", "allotments", "cemetery", "railway"):
        return (f"landuse={lu}", False)
    pw = tags.get("power", "")
    if pw in ("plant", "substation", "generator", "tower"):
        return (f"power={pw}", False)
    mm = tags.get("man_made", "")
    if mm in ("storage_tank", "silo", "water_tower", "wastewater_plant", "works", "mast", "reservoir_covered", "bunker_silo", "water_works", "petroleum_well"):
        return (f"man_made={mm}", False)
    ls = tags.get("leisure", "")
    # Note: leisure=park excluded (historic state parks like Mounds SP, Moundville, Toltec Mounds carry leisure=park)
    if ls in ("golf_course", "pitch", "stadium", "sports_centre", "track", "swimming_pool", "marina"):
        return (f"leisure={ls}", False)
    wt = tags.get("water", "")
    if wt in ("reservoir", "basin", "wastewater"):
        return (f"water={wt}", False)
    if wt in ("pond", "lake"):
        return (f"water={wt}", True)
    if tags.get("natural") == "water":
        return ("natural=water", True)
    if tags.get("amenity") in ("parking", "fuel", "school", "hospital", "waste_disposal", "recycling"):
        return (f"amenity={tags['amenity']}", False)
    if tags.get("aeroway") in ("runway", "taxiway", "apron", "aerodrome"):
        return (f"aeroway={tags['aeroway']}", False)
    hw = tags.get("highway", "")
    if hw in ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "service", "motorway_link", "trunk_link", "primary_link", "secondary_link"):
        return (f"highway={hw}", True)
    return None


def _point_to_segment_m(
    lat: float, lon: float, lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """Fast local equirectangular point-to-segment distance in meters."""
    cos_lat = max(0.1, math.cos(math.radians(lat)))
    scale_x = 111320.0 * cos_lat
    scale_y = 111320.0
    x1, y1 = (lon1 - lon) * scale_x, (lat1 - lat) * scale_y
    x2, y2 = (lon2 - lon) * scale_x, (lat2 - lat) * scale_y
    dx, dy = x2 - x1, y2 - y1
    seg_len2 = dx * dx + dy * dy
    if seg_len2 <= 1e-9:
        return math.hypot(x1, y1)
    t = max(0.0, min(1.0, -(x1 * dx + y1 * dy) / seg_len2))
    px = x1 + t * dx
    py = y1 + t * dy
    return float(math.hypot(px, py))


def _way_distance_m(lat: float, lon: float, coords: List[Tuple[float, float]]) -> float:
    """Exact minimum distance in meters from (lat, lon) to a polyline or closed polygon (0.0 if inside)."""
    if not coords:
        return float("inf")
    if len(coords) == 1:
        return haversine_m(lat, lon, coords[0][0], coords[0][1])
    # Point-in-polygon check if closed way
    if len(coords) >= 4 and coords[0] == coords[-1]:
        inside = False
        n = len(coords)
        j = n - 1
        for i in range(n):
            yi, xi = coords[i]
            yj, xj = coords[j]
            if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / ((yj - yi) + 1e-15) + xi):
                inside = not inside
            j = i
        if inside:
            return 0.0
    best = float("inf")
    for i in range(len(coords) - 1):
        d = _point_to_segment_m(lat, lon, coords[i][0], coords[i][1], coords[i + 1][0], coords[i + 1][1])
        if d < best:
            best = d
    return best


def query_osm_overpass(
    lat: float,
    lon: float,
    radius_m: float = 350.0,
    footprint_radius_m: float = 48.0,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """Query OpenStreetMap for BOTH known historic/archaeological sites and modern
    mundane-null infrastructure kills with exact point-to-segment / point-in-polygon geometry.

    Primary fast backend: Official OSM API v0.6 `/api/0.6/map.json` (~0.3–1.2s, exact vertex geometry).
    Fallback: Overpass (`maps.mail.ru`, then `overpass-api.de`).
    """
    cpath = _cache_file(
        "osm_v2",
        {"lat": round(lat, 5), "lon": round(lon, 5), "r": int(radius_m), "fp": int(footprint_radius_m)},
    )
    if use_cache:
        cached = _read_json_cache(cpath)
        if cached is not None:
            return cached

    elements: List[Dict[str, Any]] = []
    ok = False
    endpoint_used = None
    sess = _get_session()

    # 1) Ultra-fast primary: OSM v0.6 map.json (exact nodes + ways + enclosing polygons)
    q_rad = min(float(radius_m), 350.0)
    dlat = q_rad / 111320.0
    dlon = q_rad / (111320.0 * max(0.2, math.cos(math.radians(lat))))
    bbox_str = f"{lon - dlon:.6f},{lat - dlat:.6f},{lon + dlon:.6f},{lat + dlat:.6f}"
    try:
        r_osm = sess.get(
            f"https://api.openstreetmap.org/api/0.6/map.json?bbox={bbox_str}",
            timeout=15,
        )
        if r_osm.status_code == 200:
            elements = r_osm.json().get("elements", [])
            ok = True
            endpoint_used = "https://api.openstreetmap.org/api/0.6/map.json"
        elif r_osm.status_code == 400 and "too many" in r_osm.text.lower():
            # Dense urban center (>50,000 nodes in 350m box!) -> retry tighter 90m box
            dlat_s = 90.0 / 111320.0
            dlon_s = 90.0 / (111320.0 * max(0.2, math.cos(math.radians(lat))))
            bbox_s = f"{lon - dlon_s:.6f},{lat - dlat_s:.6f},{lon + dlon_s:.6f},{lat + dlat_s:.6f}"
            r_osm2 = sess.get(f"https://api.openstreetmap.org/api/0.6/map.json?bbox={bbox_s}", timeout=15)
            if r_osm2.status_code == 200:
                elements = r_osm2.json().get("elements", [])
                ok = True
                endpoint_used = "https://api.openstreetmap.org/api/0.6/map.json(90m)"
    except Exception:
        pass

    # 2) Fallback: Overpass bbox-indexed query (maps.mail.ru -> overpass-api.de)
    if not ok:
        dlat_h = q_rad / 111320.0
        dlon_h = q_rad / (111320.0 * max(0.2, math.cos(math.radians(lat))))
        dlat_m = float(footprint_radius_m) / 111320.0
        dlon_m = float(footprint_radius_m) / (111320.0 * max(0.2, math.cos(math.radians(lat))))
        bh = f"{lat - dlat_h:.6f},{lon - dlon_h:.6f},{lat + dlat_h:.6f},{lon + dlon_h:.6f}"
        bm = f"{lat - dlat_m:.6f},{lon - dlon_m:.6f},{lat + dlat_m:.6f},{lon + dlon_m:.6f}"
        ql = f"""[out:json][timeout:10];
(node["historic"]({bh});way["historic"]({bh});node["archaeological_site"]({bh});way["archaeological_site"]({bh}););
out center tags;
(way["building"]({bm});way["landuse"]({bm});way["highway"]({bm});way["leisure"]({bm});way["natural"="water"]({bm});way["water"]({bm});node["power"]({bm});way["power"]({bm});node["man_made"]({bm});way["man_made"]({bm});way["amenity"]({bm}););
out tags;"""
        for ep in OVERPASS_ENDPOINTS:
            try:
                resp = sess.post(ep, data={"data": ql}, timeout=12)
                if resp.status_code == 200:
                    elements = resp.json().get("elements", [])
                    ok = True
                    endpoint_used = ep
                    break
            except Exception:
                continue

    # Index node coordinates for exact way geometry distance calculations
    node_coords: Dict[int, Tuple[float, float]] = {}
    for el in elements:
        if el.get("type") == "node" and "id" in el and "lat" in el and "lon" in el:
            node_coords[int(el["id"])] = (float(el["lat"]), float(el["lon"]))

    historic_hits: List[Dict[str, Any]] = []
    modern_hits: List[Dict[str, Any]] = []
    modern_kill_tags: List[str] = []

    for el in elements:
        tags = el.get("tags", {}) or {}
        if not tags:
            continue
        etype = el.get("type")
        if etype == "node" and "lat" in el and "lon" in el:
            dist = haversine_m(lat, lon, float(el["lat"]), float(el["lon"]))
        elif etype == "way" and "nodes" in el:
            wcoords = [node_coords[nid] for nid in el["nodes"] if nid in node_coords]
            dist = _way_distance_m(lat, lon, wcoords) if wcoords else 0.0
        elif "center" in el and "lat" in el["center"]:
            dist = haversine_m(lat, lon, float(el["center"]["lat"]), float(el["center"]["lon"]))
        elif etype == "relation":
            # Relation without direct coords: estimate from member ways if available
            continue
        else:
            dist = 0.0

        # Historic / archaeological check
        if any(k in tags for k in ("historic", "archaeological_site", "site_type")):
            htype = tags.get("archaeological_site") or tags.get("site_type") or tags.get("historic")
            if htype not in ("wayside_cross", "wayside_shrine", "milestone", "boundary_stone", "memorial"):
                if dist <= float(radius_m):
                    historic_hits.append({
                        "name": tags.get("name") or f"OSM {htype}",
                        "historic": str(htype),
                        "distance_m": round(float(dist), 1),
                    })

        # Modern mundane-null kill check (tight 22m threshold for roads/lakes, full footprint_radius_m for buildings/quarries/roundabouts)
        mod_cls = _classify_osm_modern(tags)
        if mod_cls is not None:
            mod_tag, is_tight = mod_cls
            modern_hits.append({
                "tag": mod_tag,
                "name": tags.get("name", ""),
                "distance_m": round(float(dist), 1),
            })
            kill_thresh = min(float(footprint_radius_m), 22.0) if is_tight else float(footprint_radius_m)
            if dist <= kill_thresh:
                if mod_tag not in modern_kill_tags:
                    modern_kill_tags.append(mod_tag)

    historic_hits.sort(key=lambda h: h["distance_m"])
    modern_hits.sort(key=lambda h: h["distance_m"])

    result = {
        "ok": ok,
        "endpoint": endpoint_used,
        "osm_historic_nearest_m": historic_hits[0]["distance_m"] if historic_hits else None,
        "osm_historic_name": historic_hits[0]["name"] if historic_hits else None,
        "osm_modern_kill": len(modern_kill_tags) > 0,
        "osm_modern_tags": modern_kill_tags,
        "osm_modern_nearest_m": modern_hits[0]["distance_m"] if modern_hits else None,
        "historic_hits": historic_hits[:8],
        "modern_hits": modern_hits[:10],
    }
    if use_cache and ok:
        _write_json_cache(cpath, result)
    return result


# ---------------------------------------------------------------------------
# 5. Unified Multi-Registry Vetting Entry Point
# ---------------------------------------------------------------------------

def vet_candidate_registries(
    lat: float,
    lon: float,
    radius_m: float = 500.0,
    footprint_radius_m: float = 48.0,
    known_match_threshold_m: float = 150.0,
    use_cache: bool = True,
) -> Dict[str, Any]:
    """Run full multi-registry spatial cross-match (NHLE + NRHP + Wikidata + OSM Overpass).

    Returns a dict matching the `registry_vetting` contract in `ARCHITECTURE.md`.
    """
    nhle = query_nhle(lat, lon, radius_m=radius_m, use_cache=use_cache)
    nrhp = query_nrhp(lat, lon, radius_m=radius_m, use_cache=use_cache)
    wd = query_wikidata_archaeology(lat, lon, radius_m=radius_m, use_cache=use_cache)
    osm = query_osm_overpass(
        lat,
        lon,
        radius_m=min(radius_m, 400.0),
        footprint_radius_m=footprint_radius_m,
        use_cache=use_cache,
    )

    known_dists: List[Tuple[float, str, str]] = []
    if nhle.get("nearest_m") is not None:
        known_dists.append((float(nhle["nearest_m"]), str(nhle.get("nearest_name") or "NHLE"), "NHLE"))
    if nrhp.get("nearest_m") is not None:
        known_dists.append((float(nrhp["nearest_m"]), str(nrhp.get("nearest_name") or "NRHP"), "NRHP"))
    if wd.get("nearest_m") is not None:
        known_dists.append((float(wd["nearest_m"]), str(wd.get("nearest_name") or "Wikidata"), "Wikidata"))
    if osm.get("osm_historic_nearest_m") is not None:
        known_dists.append((float(osm["osm_historic_nearest_m"]), str(osm.get("osm_historic_name") or "OSM"), "OSM"))

    known_dists.sort(key=lambda t: t[0])
    nearest_known_m = known_dists[0][0] if known_dists else None
    nearest_known_name = f"{known_dists[0][2]}: {known_dists[0][1]}" if known_dists else None

    if osm.get("osm_modern_kill", False):
        novelty_status = "MUNDANE_MODERN_KILL"
    elif nearest_known_m is not None and nearest_known_m <= float(known_match_threshold_m):
        novelty_status = "KNOWN_REGISTRY_MATCH"
    else:
        novelty_status = "UNCHARTED_CANDIDATE"

    return {
        "nhle_nearest_m": nhle.get("nearest_m"),
        "nrhp_nearest_m": nrhp.get("nearest_m"),
        "wikidata_nearest_m": wd.get("nearest_m"),
        "osm_historic_nearest_m": osm.get("osm_historic_nearest_m"),
        "osm_modern_kill": bool(osm.get("osm_modern_kill", False)),
        "osm_modern_tags": list(osm.get("osm_modern_tags", [])),
        "nearest_known_m": nearest_known_m,
        "nearest_known_name": nearest_known_name,
        "novelty_status": novelty_status,
        "details": {
            "nhle_name": nhle.get("nearest_name"),
            "nhle_layer": nhle.get("nearest_layer"),
            "nrhp_name": nrhp.get("nearest_name"),
            "wikidata_name": wd.get("nearest_name"),
            "osm_historic_name": osm.get("osm_historic_name"),
            "osm_modern_nearest_m": osm.get("osm_modern_nearest_m"),
            "osm_ok": osm.get("ok", False),
            "wikidata_ok": wd.get("ok", False),
        },
    }
