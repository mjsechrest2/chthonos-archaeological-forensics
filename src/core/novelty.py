"""CHTHONOS Core Novelty Module — Secondary literature cross-matching.

Provides reusable geospatial proximity helpers, live Wikipedia GeoSearch and
Wikidata SPARQL ``wikibase:around`` clients, and summary aggregation for
archaeological novelty audits.
"""

from __future__ import annotations

import math
from typing import Any

import requests

EARTH_RADIUS_M = 6_371_000.0
WIKIDATA_SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
DEFAULT_WIKI_LANGS = ("en", "nl", "fr", "de", "es", "pl")
DEFAULT_USER_AGENT = (
    "CHTHONOS-Archaeological-Forensics/4.2 "
    "(https://github.com/mjsechrest2/chthonos-archaeological-forensics)"
)

DIRECT_HIT_LE_150M = "DIRECT_HIT_LE_150M"
NEARBY_150_500M = "NEARBY_150_500M"
DISTANT_500_1000M = "DISTANT_500_1000M"
NO_HIT_GT_1000M = "NO_HIT_GT_1000M"


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in meters between two WGS84 points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    a = min(1.0, max(0.0, a))
    return 2.0 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def classify_novelty_distance(nearest_hit_m: float | None) -> str:
    """Classify nearest secondary-literature hit distance into novelty bands."""
    if nearest_hit_m is None or nearest_hit_m > 1000.0:
        return NO_HIT_GT_1000M
    if nearest_hit_m <= 150.0:
        return DIRECT_HIT_LE_150M
    if nearest_hit_m <= 500.0:
        return NEARBY_150_500M
    return DISTANT_500_1000M


def query_wikipedia_geosearch(
    lat: float,
    lon: float,
    lang: str = "en",
    radius_m: int = 1000,
    timeout: int = 15,
) -> list[dict[str, Any]]:
    """Query Wikipedia GeoSearch API for articles within ``radius_m`` meters."""
    url = f"https://{lang}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "geosearch",
        "gscoord": f"{lat}|{lon}",
        "gsradius": int(min(10000, max(10, radius_m))),
        "gslimit": 50,
        "format": "json",
    }
    headers = {"User-Agent": DEFAULT_USER_AGENT}
    resp = requests.get(url, params=params, headers=headers, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()
    raw_hits = payload.get("query", {}).get("geosearch", [])

    hits: list[dict[str, Any]] = []
    for item in raw_hits:
        hlat = float(item["lat"])
        hlon = float(item["lon"])
        dist = haversine_m(lat, lon, hlat, hlon)
        if dist > float(radius_m):
            continue
        pageid = item.get("pageid")
        hits.append(
            {
                "source": f"wikipedia:{lang}",
                "lang": lang,
                "title": item.get("title", ""),
                "qid": None,
                "pageid": pageid,
                "instance_of": None,
                "lat": hlat,
                "lon": hlon,
                "distance_m": round(dist, 1),
                "url": f"https://{lang}.wikipedia.org/?curid={pageid}" if pageid else None,
            }
        )
    hits.sort(key=lambda h: h["distance_m"])
    return hits


def _parse_wkt_point(wkt: str) -> tuple[float, float] | None:
    """Parse ``Point(lon lat)`` WKT returned by Wikidata SPARQL."""
    if not wkt or not wkt.startswith("Point(") or not wkt.endswith(")"):
        return None
    parts = wkt[6:-1].strip().split()
    if len(parts) != 2:
        return None
    try:
        lon = float(parts[0])
        lat = float(parts[1])
        return lat, lon
    except ValueError:
        return None


def query_wikidata_around(
    lat: float,
    lon: float,
    radius_m: int = 1000,
    timeout: int = 20,
) -> list[dict[str, Any]]:
    """Query Wikidata SPARQL ``wikibase:around`` for items within ``radius_m`` meters."""
    radius_km = max(0.05, float(radius_m) / 1000.0)
    sparql = f"""
SELECT ?item ?itemLabel ?coord (GROUP_CONCAT(DISTINCT ?typeLabel; separator=", ") AS ?types) WHERE {{
  SERVICE wikibase:around {{
    ?item wdt:P625 ?coord .
    bd:serviceParam wikibase:center "Point({lon:.6f} {lat:.6f})"^^geo:wktLiteral .
    bd:serviceParam wikibase:radius "{radius_km:.3f}" .
  }}
  OPTIONAL {{
    ?item wdt:P31 ?type .
    ?type rdfs:label ?typeLabel .
    FILTER(LANG(?typeLabel) = "en")
  }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en,nl,fr,de,es,pl,ar" . }}
}}
GROUP BY ?item ?itemLabel ?coord
LIMIT 100
""".strip()

    headers = {
        "User-Agent": DEFAULT_USER_AGENT,
        "Accept": "application/sparql-results+json",
    }
    resp = requests.get(
        WIKIDATA_SPARQL_ENDPOINT,
        params={"query": sparql, "format": "json"},
        headers=headers,
        timeout=timeout,
    )
    resp.raise_for_status()
    bindings = resp.json().get("results", {}).get("bindings", [])

    hits: list[dict[str, Any]] = []
    seen_qids: set[str] = set()
    for row in bindings:
        item_uri = row.get("item", {}).get("value", "")
        qid = item_uri.rsplit("/", 1)[-1] if item_uri else ""
        if not qid or qid in seen_qids:
            continue
        parsed = _parse_wkt_point(row.get("coord", {}).get("value", ""))
        if parsed is None:
            continue
        hlat, hlon = parsed
        dist = haversine_m(lat, lon, hlat, hlon)
        if dist > float(radius_m):
            continue
        seen_qids.add(qid)
        label = row.get("itemLabel", {}).get("value", qid)
        types = row.get("types", {}).get("value", "") or None
        hits.append(
            {
                "source": "wikidata",
                "lang": "multi",
                "title": label,
                "qid": qid,
                "pageid": None,
                "instance_of": types,
                "lat": hlat,
                "lon": hlon,
                "distance_m": round(dist, 1),
                "url": f"https://www.wikidata.org/wiki/{qid}",
            }
        )
    hits.sort(key=lambda h: h["distance_m"])
    return hits


def summarize_novelty_results(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-site novelty records into band counts and percentages."""
    total = len(records)
    counts = {
        DIRECT_HIT_LE_150M: 0,
        NEARBY_150_500M: 0,
        DISTANT_500_1000M: 0,
        NO_HIT_GT_1000M: 0,
    }
    for rec in records:
        cls = rec.get("classification")
        if cls not in counts:
            cls = classify_novelty_distance(rec.get("nearest_hit_m"))
        counts[cls] += 1

    unrecorded_gt_500 = counts[DISTANT_500_1000M] + counts[NO_HIT_GT_1000M]
    pct_unrecorded = round((100.0 * unrecorded_gt_500 / total), 1) if total else 0.0
    pct_direct = round((100.0 * counts[DIRECT_HIT_LE_150M] / total), 1) if total else 0.0

    return {
        "total_sites": total,
        "direct_hits_le_150m": counts[DIRECT_HIT_LE_150M],
        "nearby_context_150_500m": counts[NEARBY_150_500M],
        "context_500_1000m": counts[DISTANT_500_1000M],
        "no_hit_gt_1000m": counts[NO_HIT_GT_1000M],
        "completely_unrecorded_gt_500m": unrecorded_gt_500,
        "pct_unrecorded_gt_500m": pct_unrecorded,
        "pct_direct_le_150m": pct_direct,
    }
