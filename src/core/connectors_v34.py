"""CHTHONOS v3.4 ("Operation Frontier Expansion") open bare-earth LiDAR DTM connectors.

All connectors return the exact ``(dtm_float32, meta_dict)`` contract of
``src.core.connectors`` and fetch 100% live, anonymous, open-government
float32 elevation rasters (zero auth hacks, zero SSL bypasses).

Verified live frontier theaters:
- ``fetch_no_hoydedata_dtm``: Norway Kartverket Høydedata 1.0 m DTM (WCS 1.0.0, EPSG:25833/25832)
- ``fetch_at_tirol_dtm``: Austria Land Tirol 0.5 m bare-earth DGM (WCS 2.0.1, EPSG:31254, Coverage7)
- ``fetch_ca_hrdem_dtm``: Canada NRCan HRDEM 1.0 m DTM (STAC API -> AWS S3 COG, EPSG:3979)
- ``fetch_nz_linz_dtm``: New Zealand LINZ Open Elevation 1.0 m DEM (S3 STAC -> COG, EPSG:2193)
"""

from __future__ import annotations

import json
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import rasterio
from affine import Affine
from rasterio.enums import Resampling
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.warp import reproject
from rasterio.windows import from_bounds as window_from_bounds

from src.core.connectors import (
    CACHE_DIR,
    GDAL_COG_ENV,
    _extract_geotiff_bytes,
    _get_session,
    _get_transformer,
    _load_cache,
    _make_meta,
    _mask_nodata_float32,
    _save_cache,
)

# ---------------------------------------------------------------------------
# 1. Norway — Kartverket Høydedata (Nasjonal detaljert høydemodell, 1.0 m DTM)
# ---------------------------------------------------------------------------
NO_WCS_25833 = "https://wcs.geonorge.no/skwms1/wcs.hoyde-dtm-nhm-25833"
NO_WCS_25832 = "https://wcs.geonorge.no/skwms1/wcs.hoyde-dtm-nhm-25832"


def fetch_no_hoydedata_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 200.0,
    target_res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch 1.0 m bare-earth LiDAR DTM from Norway Kartverket Høydedata WCS 1.0.0.

    Selects EPSG:25832 west of 12.0°E (southern/western Norway) or EPSG:25833
    east of 12.0°E (eastern/northern Norway). Falls back to the alternate zone
    if the primary request returns nodata or HTTP error.
    """
    params_key = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "target_res_m": float(target_res_m),
    }
    if use_cache:
        cached = _load_cache("no_hoydedata_dtm", params_key)
        if cached is not None:
            return cached

    primary = (
        ("EPSG:25832", NO_WCS_25832, "nhm_dtm_topo_25832")
        if lon < 9.0
        else ("EPSG:25833", NO_WCS_25833, "nhm_dtm_topo_25833")
    )
    fallback = (
        ("EPSG:25833", NO_WCS_25833, "nhm_dtm_topo_25833")
        if primary[0] == "EPSG:25832"
        else ("EPSG:25832", NO_WCS_25832, "nhm_dtm_topo_25832")
    )

    sess = _get_session()
    last_err: Optional[Exception] = None
    for crs_str, wcs_url, coverage_id in (primary, fallback):
        try:
            tr = _get_transformer("EPSG:4326", crs_str)
            cx, cy = tr.transform(float(lon), float(lat))
            min_x, max_x = cx - half_size_m, cx + half_size_m
            min_y, max_y = cy - half_size_m, cy + half_size_m
            width = max(16, int(round((2.0 * half_size_m) / target_res_m)))
            height = max(16, int(round((2.0 * half_size_m) / target_res_m)))

            req_params = {
                "service": "WCS",
                "version": "1.0.0",
                "request": "GetCoverage",
                "coverage": coverage_id,
                "crs": crs_str,
                "format": "GeoTIFF",
                "bbox": f"{min_x:.3f},{min_y:.3f},{max_x:.3f},{max_y:.3f}",
                "width": str(width),
                "height": str(height),
            }
            resp = sess.get(wcs_url, params=req_params, timeout=30)
            if resp.status_code != 200:
                raise RuntimeError(f"Norway WCS HTTP {resp.status_code}: {resp.text[:200]}")
            tif_bytes = _extract_geotiff_bytes(resp, "Norway_Kartverket_NHM_DTM")
            with MemoryFile(tif_bytes) as mem:
                with mem.open() as ds:
                    raw = ds.read(1)
                    arr = _mask_nodata_float32(raw, ds.nodata)
                    tf = ds.transform
                    out_crs = str(ds.crs) if ds.crs else crs_str
            if int(np.isfinite(arr).sum()) == 0:
                raise RuntimeError(f"Norway WCS returned all-nodata tile for {crs_str}")

            meta = _make_meta(
                crs_str=out_crs,
                transform=tf,
                shape=arr.shape,
                pixel_size_m=float(abs(tf.a)),
                source=f"Kartverket_Hoydedata_{coverage_id}",
                center_lat=lat,
                center_lon=lon,
                extra={
                    "theater": "NORWAY_HOYDEDATA_1M",
                    "country": "Norway",
                    "vertical_datum": "NN2000",
                    "license": "CC-BY-4.0 (Kartverket)",
                },
            )
            if use_cache:
                _save_cache("no_hoydedata_dtm", params_key, arr, meta)
            return arr, meta
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Norway Kartverket Høydedata fetch failed at ({lat}, {lon}): {last_err}")


# ---------------------------------------------------------------------------
# 2. Austria — Land Tirol Terrain DGM (0.5 m native float32, WCS 2.0.1)
# ---------------------------------------------------------------------------
AT_TIROL_WCS = "https://gis.tirol.gv.at/arcgis/services/Service_Public/terrain/MapServer/WCSServer"
AT_TIROL_DGM_COVERAGE = "Coverage7"  # 0.5 m native float32 bare-earth DGM (EPSG:31254)
AT_TIROL_CRS = "EPSG:31254"


def fetch_at_tirol_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 200.0,
    target_res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch 0.5 m native bare-earth LiDAR DGM from Austria Land Tirol WCS 2.0.1.

    Uses ``Coverage7`` (verified float32 bare-earth DGM in EPSG:31254, MGI / Austria
    GK West, vs ``Coverage8`` which is the DOM surface model). Resamples cleanly to
    ``target_res_m`` (pass ``0.5`` for native 50 cm resolution).
    """
    params_key = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "target_res_m": float(target_res_m),
    }
    if use_cache:
        cached = _load_cache("at_tirol_dtm", params_key)
        if cached is not None:
            return cached

    tr = _get_transformer("EPSG:4326", AT_TIROL_CRS)
    cx, cy = tr.transform(float(lon), float(lat))
    min_x, max_x = cx - half_size_m, cx + half_size_m
    min_y, max_y = cy - half_size_m, cy + half_size_m

    req_params = [
        ("service", "WCS"),
        ("version", "2.0.1"),
        ("request", "GetCoverage"),
        ("coverageId", AT_TIROL_DGM_COVERAGE),
        ("format", "image/tiff"),
        ("subset", f"X({min_x:.2f},{max_x:.2f})"),
        ("subset", f"Y({min_y:.2f},{max_y:.2f})"),
    ]
    sess = _get_session()
    resp = sess.get(AT_TIROL_WCS, params=req_params, timeout=35)
    if resp.status_code != 200:
        raise RuntimeError(f"Austria Tirol WCS HTTP {resp.status_code}: {resp.text[:250]}")

    tif_bytes = _extract_geotiff_bytes(resp, "Austria_Tirol_DGM_0.5m")
    with MemoryFile(tif_bytes) as mem:
        with mem.open() as ds:
            src_arr = _mask_nodata_float32(ds.read(1), ds.nodata)
            src_tf = ds.transform
            src_crs = ds.crs if ds.crs else AT_TIROL_CRS
            native_res = float(abs(src_tf.a))

    if abs(target_res_m - native_res) > 1e-3:
        out_w = max(16, int(round((2.0 * half_size_m) / target_res_m)))
        out_h = max(16, int(round((2.0 * half_size_m) / target_res_m)))
        dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, out_w, out_h)
        dst_arr = np.full((out_h, out_w), np.nan, dtype=np.float32)
        reproject(
            source=src_arr,
            destination=dst_arr,
            src_transform=src_tf,
            src_crs=src_crs,
            src_nodata=np.nan,
            dst_transform=dst_tf,
            dst_crs=AT_TIROL_CRS,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )
        arr, tf, pix_m = dst_arr, dst_tf, float(target_res_m)
    else:
        arr, tf, pix_m = src_arr, src_tf, native_res

    if int(np.isfinite(arr).sum()) == 0:
        raise RuntimeError(f"Austria Tirol DGM returned all-nodata at ({lat}, {lon})")

    meta = _make_meta(
        crs_str=AT_TIROL_CRS,
        transform=tf,
        shape=arr.shape,
        pixel_size_m=pix_m,
        source="Land_Tirol_ALS_DGM_0.5m_Coverage7",
        center_lat=lat,
        center_lon=lon,
        extra={
            "theater": "AUSTRIA_TIROL_DGM_0.5M",
            "country": "Austria",
            "native_res_m": native_res,
            "license": "CC-BY-4.0 (Land Tirol / data.gv.at)",
        },
    )
    if use_cache:
        _save_cache("at_tirol_dtm", params_key, arr, meta)
    return arr, meta


# ---------------------------------------------------------------------------
# 3. Canada — NRCan HRDEM 1.0 m DTM (STAC API -> AWS S3 COG, EPSG:3979)
# ---------------------------------------------------------------------------
CA_HRDEM_STAC_ITEMS = "https://datacube.services.geo.ca/stac/api/collections/hrdem-mosaic-1m/items"


def fetch_ca_hrdem_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 200.0,
    target_res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch 1.0 m bare-earth LiDAR DTM from Canada NRCan HRDEM STAC (COG window read)."""
    params_key = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "target_res_m": float(target_res_m),
    }
    if use_cache:
        cached = _load_cache("ca_hrdem_dtm", params_key)
        if cached is not None:
            return cached

    pad_deg = max(0.01, half_size_m / 60000.0)
    bbox_str = f"{lon - pad_deg:.5f},{lat - pad_deg:.5f},{lon + pad_deg:.5f},{lat + pad_deg:.5f}"
    sess = _get_session()
    resp = sess.get(CA_HRDEM_STAC_ITEMS, params={"bbox": bbox_str, "limit": 5}, timeout=25)
    if resp.status_code != 200:
        raise RuntimeError(f"NRCan HRDEM STAC HTTP {resp.status_code}: {resp.text[:250]}")
    features = resp.json().get("features", [])
    if not features:
        raise RuntimeError(f"No NRCan HRDEM 1m mosaic item covers ({lat}, {lon})")

    out_w = max(16, int(round((2.0 * half_size_m) / target_res_m)))
    out_h = max(16, int(round((2.0 * half_size_m) / target_res_m)))
    dst_crs_str = "EPSG:3979"
    tr = _get_transformer("EPSG:4326", dst_crs_str)
    cx, cy = tr.transform(float(lon), float(lat))
    min_x, max_x = cx - half_size_m, cx + half_size_m
    min_y, max_y = cy - half_size_m, cy + half_size_m
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, out_w, out_h)
    dst_arr = np.full((out_h, out_w), np.nan, dtype=np.float32)
    used_items: List[str] = []

    with rasterio.Env(**GDAL_COG_ENV):
        for feat in features:
            href = feat.get("assets", {}).get("dtm", {}).get("href")
            if not href:
                continue
            try:
                with rasterio.open(href) as ds:
                    tr_src = _get_transformer("EPSG:4326", str(ds.crs))
                    sx, sy = tr_src.transform(float(lon), float(lat))
                    pad = half_size_m * 1.25
                    win = window_from_bounds(
                        sx - pad, sy - pad, sx + pad, sy + pad, ds.transform
                    )
                    win = win.round_offsets().round_lengths()
                    # Clip window to raster bounds
                    full_win = rasterio.windows.Window(0, 0, ds.width, ds.height)
                    try:
                        win = win.intersection(full_win)
                    except Exception:
                        continue
                    if win.width < 2 or win.height < 2:
                        continue
                    raw = ds.read(1, window=win)
                    src_arr = _mask_nodata_float32(raw, ds.nodata)
                    src_tf = ds.window_transform(win)
                    tmp = np.full((out_h, out_w), np.nan, dtype=np.float32)
                    reproject(
                        source=src_arr,
                        destination=tmp,
                        src_transform=src_tf,
                        src_crs=ds.crs,
                        src_nodata=np.nan,
                        dst_transform=dst_tf,
                        dst_crs=dst_crs_str,
                        dst_nodata=np.nan,
                        resampling=Resampling.bilinear,
                    )
                    mask = np.isnan(dst_arr) & np.isfinite(tmp)
                    if mask.any():
                        dst_arr[mask] = tmp[mask]
                        used_items.append(feat.get("id", href.rsplit("/", 1)[-1]))
                    if float(np.isfinite(dst_arr).mean()) > 0.995:
                        break
            except Exception:
                continue

    if int(np.isfinite(dst_arr).sum()) == 0:
        raise RuntimeError(f"NRCan HRDEM COGs returned all-nodata at ({lat}, {lon})")

    meta = _make_meta(
        crs_str=dst_crs_str,
        transform=dst_tf,
        shape=dst_arr.shape,
        pixel_size_m=float(target_res_m),
        source="NRCan_HRDEM_1m_DTM_COG",
        center_lat=lat,
        center_lon=lon,
        extra={
            "theater": "CANADA_HRDEM_1M",
            "country": "Canada",
            "vertical_datum": "CGVD2013",
            "stac_items": used_items,
            "license": "Open Government Licence - Canada",
        },
    )
    if use_cache:
        _save_cache("ca_hrdem_dtm", params_key, dst_arr, meta)
    return dst_arr, meta


# ---------------------------------------------------------------------------
# 4. New Zealand — LINZ Open Elevation 1.0 m DEM (AWS S3 STAC -> COG)
# ---------------------------------------------------------------------------
NZ_LINZ_ROOT = "https://nz-elevation.s3-ap-southeast-2.amazonaws.com/catalog.json"
NZ_LINZ_INDEX_CACHE = CACHE_DIR / "nz_linz_dem1m_index.json"
_NZ_INDEX_LOCK = threading.Lock()
_NZ_INDEX_MEM: Optional[List[Dict[str, Any]]] = None


def _load_nz_dem1m_index(max_age_days: int = 30) -> List[Dict[str, Any]]:
    """Build or load cached spatial index of LINZ 1 m DEM STAC collections."""
    global _NZ_INDEX_MEM
    if _NZ_INDEX_MEM is not None:
        return _NZ_INDEX_MEM
    with _NZ_INDEX_LOCK:
        if _NZ_INDEX_MEM is not None:
            return _NZ_INDEX_MEM
        if NZ_LINZ_INDEX_CACHE.exists():
            age_days = (time.time() - NZ_LINZ_INDEX_CACHE.stat().st_mtime) / 86400.0
            if age_days < max_age_days:
                try:
                    data = json.load(open(NZ_LINZ_INDEX_CACHE, "r", encoding="utf-8"))
                    if data:
                        _NZ_INDEX_MEM = data
                        return data
                except Exception:
                    pass

        sess = _get_session()
        cat = sess.get(NZ_LINZ_ROOT, timeout=25).json()
        base = NZ_LINZ_ROOT.rsplit("/", 1)[0]
        dem_links = [
            l["href"]
            for l in cat.get("links", [])
            if l.get("rel") == "child"
            and "dem_1m" in l.get("href", "").lower()
            and "/2193/" in l.get("href", "").lower()
        ]
        index: List[Dict[str, Any]] = []
        for href in dem_links:
            col_url = href if href.startswith("http") else f"{base}/{href.lstrip('./')}"
            try:
                col = sess.get(col_url, timeout=15).json()
                bboxes = col.get("extent", {}).get("spatial", {}).get("bbox", [])
                if not bboxes:
                    continue
                index.append({
                    "id": col.get("id"),
                    "title": col.get("title", ""),
                    "url": col_url,
                    "bbox": bboxes[0],
                })
            except Exception:
                continue
        NZ_LINZ_INDEX_CACHE.parent.mkdir(parents=True, exist_ok=True)
        with open(NZ_LINZ_INDEX_CACHE, "w", encoding="utf-8") as f:
            json.dump(index, f)
        _NZ_INDEX_MEM = index
        return index


def fetch_nz_linz_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 200.0,
    target_res_m: float = 1.0,
    collection_url: Optional[str] = None,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch 1.0 m bare-earth LiDAR DEM from New Zealand LINZ S3 open data COGs.

    Uses ``EPSG:2193`` (NZTM2000) and NZVD2016 vertical datum. Pass ``collection_url``
    to skip building the nationwide collection spatial index on first cold call.
    """
    params_key = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "target_res_m": float(target_res_m),
        "collection_url": collection_url or "auto",
    }
    if use_cache:
        cached = _load_cache("nz_linz_dtm", params_key)
        if cached is not None:
            return cached

    sess = _get_session()
    candidate_cols: List[str] = []
    if collection_url:
        candidate_cols = [collection_url]
    else:
        for entry in _load_nz_dem1m_index():
            b = entry.get("bbox", [])
            if len(b) == 4 and b[0] <= lon <= b[2] and b[1] <= lat <= b[3]:
                candidate_cols.append(entry["url"])
    if not candidate_cols:
        raise RuntimeError(f"No LINZ 1m DEM collection covers ({lat}, {lon})")

    dst_crs_str = "EPSG:2193"
    tr = _get_transformer("EPSG:4326", dst_crs_str)
    cx, cy = tr.transform(float(lon), float(lat))
    min_x, max_x = cx - half_size_m, cx + half_size_m
    min_y, max_y = cy - half_size_m, cy + half_size_m
    out_w = max(16, int(round((2.0 * half_size_m) / target_res_m)))
    out_h = max(16, int(round((2.0 * half_size_m) / target_res_m)))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, out_w, out_h)
    dst_arr = np.full((out_h, out_w), np.nan, dtype=np.float32)
    used_items: List[str] = []

    with rasterio.Env(**GDAL_COG_ENV):
        for col_url in candidate_cols:
            col = sess.get(col_url, timeout=20).json()
            col_dir = col_url.rsplit("/", 1)[0]
            # Find STAC item links whose tile bounds or metadata match (check quick bbox via item JSONs)
            item_links = [l["href"] for l in col.get("links", []) if l.get("rel") == "item"]
            # Prefer exact LINZ collection.json; check items in parallel or via quick prefix filter
            for href in item_links:
                it_url = href if href.startswith("http") else f"{col_dir}/{href.lstrip('./')}"
                it = sess.get(it_url, timeout=15).json()
                b = it.get("bbox", [])
                if len(b) == 4 and not (b[0] <= lon + 0.01 and b[2] >= lon - 0.01 and b[1] <= lat + 0.01 and b[3] >= lat - 0.01):
                    continue
                asset = it.get("assets", {}).get("data") or next(iter(it.get("assets", {}).values()), None)
                if not asset:
                    continue
                cog_href = asset["href"]
                if cog_href.startswith("./"):
                    cog_href = f"{it_url.rsplit('/', 1)[0]}/{cog_href[2:]}"
                with rasterio.open(cog_href) as ds:
                    win = window_from_bounds(min_x, min_y, max_x, max_y, ds.transform)
                    win = win.round_offsets().round_lengths()
                    full_win = rasterio.windows.Window(0, 0, ds.width, ds.height)
                    try:
                        win = win.intersection(full_win)
                    except Exception:
                        continue
                    if win.width < 2 or win.height < 2:
                        continue
                    raw = ds.read(1, window=win)
                    src_arr = _mask_nodata_float32(raw, ds.nodata)
                    src_tf = ds.window_transform(win)
                    tmp = np.full((out_h, out_w), np.nan, dtype=np.float32)
                    reproject(
                        source=src_arr,
                        destination=tmp,
                        src_transform=src_tf,
                        src_crs=ds.crs,
                        src_nodata=np.nan,
                        dst_transform=dst_tf,
                        dst_crs=dst_crs_str,
                        dst_nodata=np.nan,
                        resampling=Resampling.bilinear,
                    )
                    mask = np.isnan(dst_arr) & np.isfinite(tmp)
                    if mask.any():
                        dst_arr[mask] = tmp[mask]
                        used_items.append(it.get("id", cog_href.rsplit("/", 1)[-1]))
                if float(np.isfinite(dst_arr).mean()) > 0.995:
                    break
            if float(np.isfinite(dst_arr).mean()) > 0.995:
                break

    if int(np.isfinite(dst_arr).sum()) == 0:
        raise RuntimeError(f"LINZ 1m DEM COGs returned all-nodata at ({lat}, {lon})")

    meta = _make_meta(
        crs_str=dst_crs_str,
        transform=dst_tf,
        shape=dst_arr.shape,
        pixel_size_m=float(target_res_m),
        source="LINZ_NZ_Elevation_1m_DEM_COG",
        center_lat=lat,
        center_lon=lon,
        extra={
            "theater": "NZ_LINZ_DEM_1M",
            "country": "New Zealand",
            "vertical_datum": "NZVD2016",
            "stac_items": used_items,
            "license": "CC-BY-4.0 (Toitū Te Whenua LINZ)",
        },
    )
    if use_cache:
        _save_cache("nz_linz_dtm", params_key, dst_arr, meta)
    return dst_arr, meta


__all__ = [
    "fetch_no_hoydedata_dtm",
    "fetch_at_tirol_dtm",
    "fetch_ca_hrdem_dtm",
    "fetch_nz_linz_dtm",
]
