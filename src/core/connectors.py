"""Real-data geospatial connectors for CHTHONOS Archaeological Forensics.

All downloaders fetch 100% live open geospatial data with local disk caching,
exponential-backoff retries, nodata masking, and clean (array_or_dict, meta) outputs.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
import threading
import time
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import rasterio
from affine import Affine
from PIL import Image
from pyproj import CRS, Transformer
from rasterio.enums import Resampling
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.warp import reproject
from rasterio.windows import from_bounds as window_from_bounds
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = PROJECT_ROOT / "data" / "raw" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

USER_AGENT = "CHTHONOS-Archaeological-Forensics/1.0 (scientific research)"

GDAL_COG_ENV = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "GDAL_HTTP_MULTIRANGE": "YES",
    "GDAL_HTTP_MERGE_CONSECUTIVE_RANGES": "YES",
    "GDAL_HTTP_TIMEOUT": "30",
    "GDAL_HTTP_MAX_RETRY": "3",
    "GDAL_HTTP_RETRY_DELAY": "1",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif,.tiff",
}

_SESSION_LOCAL = threading.local()
_SAS_CACHE: Dict[str, Tuple[str, float]] = {}
_SAS_LOCK = threading.Lock()
_PDOK_DTM_COV_ID: Optional[str] = None
_TRANSFORMER_CACHE: Dict[Tuple[str, str], Transformer] = {}


def _get_session() -> requests.Session:
    sess = getattr(_SESSION_LOCAL, "session", None)
    if sess is None:
        sess = requests.Session()
        retry = Retry(
            total=4,
            backoff_factor=0.8,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET", "POST"),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=16, pool_maxsize=16)
        sess.mount("https://", adapter)
        sess.mount("http://", adapter)
        sess.headers.update({"User-Agent": USER_AGENT})
        _SESSION_LOCAL.session = sess
    return sess


def _get_transformer(src_crs: str, dst_crs: str) -> Transformer:
    key = (str(src_crs), str(dst_crs))
    tr = _TRANSFORMER_CACHE.get(key)
    if tr is None:
        tr = Transformer.from_crs(CRS.from_user_input(src_crs), CRS.from_user_input(dst_crs), always_xy=True)
        _TRANSFORMER_CACHE[key] = tr
    return tr


def _utm_epsg_for_latlon(lat: float, lon: float) -> str:
    zone = int(math.floor((lon + 180.0) / 6.0)) + 1
    zone = max(1, min(60, zone))
    return f"EPSG:{32600 + zone if lat >= 0 else 32700 + zone}"


def _bbox_native_to_wgs84(
    min_x: float, min_y: float, max_x: float, max_y: float, crs_str: str
) -> List[float]:
    tr = _get_transformer(crs_str, "EPSG:4326")
    xs = [min_x, max_x, max_x, min_x]
    ys = [min_y, min_y, max_y, max_y]
    lons, lats = tr.transform(xs, ys)
    return [float(min(lons)), float(min(lats)), float(max(lons)), float(max(lats))]


def _make_meta(
    crs_str: str,
    transform: Affine,
    shape: Tuple[int, ...],
    pixel_size_m: float,
    source: str,
    center_lat: float,
    center_lon: float,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    h, w = int(shape[0]), int(shape[1])
    x0, y0 = transform * (0, 0)
    x1, y1 = transform * (w, h)
    min_x, max_x = min(x0, x1), max(x0, x1)
    min_y, max_y = min(y0, y1), max(y0, y1)
    bbox_wgs84 = _bbox_native_to_wgs84(min_x, min_y, max_x, max_y, crs_str)
    meta: Dict[str, Any] = {
        "crs": str(crs_str),
        "transform": transform,
        "transform_tuple": tuple(float(v) for v in transform[:6]),
        "pixel_size_m": float(pixel_size_m),
        "bbox_wgs84": bbox_wgs84,
        "bbox_native": [float(min_x), float(min_y), float(max_x), float(max_y)],
        "center_lat": float(center_lat),
        "center_lon": float(center_lon),
        "source": str(source),
        "shape": [h, w],
    }
    if extra:
        meta.update(extra)
    return meta


def pixel_to_wgs84(row: float, col: float, meta: Dict[str, Any]) -> Tuple[float, float]:
    """Convert (row, col) pixel center in a raster described by meta to WGS84 (lat, lon)."""
    tf = meta["transform"]
    if not isinstance(tf, Affine):
        tf = Affine(*tf[:6])
    x, y = tf * (float(col) + 0.5, float(row) + 0.5)
    tr = _get_transformer(meta["crs"], "EPSG:4326")
    lon, lat = tr.transform(x, y)
    return float(lat), float(lon)


def wgs84_to_pixel(lat: float, lon: float, meta: Dict[str, Any]) -> Tuple[float, float]:
    """Convert WGS84 (lat, lon) to floating-point (row, col) in a raster described by meta."""
    tf = meta["transform"]
    if not isinstance(tf, Affine):
        tf = Affine(*tf[:6])
    tr = _get_transformer("EPSG:4326", meta["crs"])
    x, y = tr.transform(float(lon), float(lat))
    col, row = (~tf) * (x, y)
    return float(row - 0.5), float(col - 0.5)


def _cache_paths(prefix: str, params: Dict[str, Any]) -> Tuple[Path, Path]:
    key_str = json.dumps(params, sort_keys=True)
    digest = hashlib.sha256(key_str.encode("utf-8")).hexdigest()[:16]
    base = CACHE_DIR / f"{prefix}_{digest}"
    return base.with_suffix(".npz"), base.with_suffix(".json")


def _load_cache(prefix: str, params: Dict[str, Any], is_dict: bool = False):
    npz_path, json_path = _cache_paths(prefix, params)
    if not (npz_path.exists() and json_path.exists()):
        return None
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        if "transform_tuple" in meta:
            meta["transform"] = Affine(*meta["transform_tuple"])
        with np.load(npz_path, allow_pickle=False) as z:
            if is_dict:
                data = {k: z[k] for k in z.files}
            else:
                data = z["data"]
        return data, meta
    except Exception:
        return None


def _save_cache(prefix: str, params: Dict[str, Any], data: Any, meta: Dict[str, Any], is_dict: bool = False) -> None:
    npz_path, json_path = _cache_paths(prefix, params)
    try:
        if is_dict:
            arrays = {k: np.asarray(v) for k, v in data.items() if isinstance(v, np.ndarray)}
            np.savez_compressed(npz_path, **arrays)
        else:
            np.savez_compressed(npz_path, data=np.asarray(data))
        meta_ser = dict(meta)
        if isinstance(meta_ser.get("transform"), Affine):
            meta_ser["transform_tuple"] = tuple(float(v) for v in meta_ser["transform"][:6])
            meta_ser.pop("transform", None)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(meta_ser, f, indent=2)
    except Exception:
        pass


def _mask_nodata_float32(arr: np.ndarray, nodata: Optional[float] = None) -> np.ndarray:
    out = arr.astype(np.float32, copy=True)
    if nodata is not None and np.isfinite(nodata):
        if abs(nodata) > 1e10:
            out[np.abs(out) > 1e10] = np.nan
        else:
            out[np.isclose(out, nodata, rtol=1e-5, atol=1e-5)] = np.nan
    out[np.abs(out) > 1e6] = np.nan
    out[out < -500.0] = np.nan
    out[out > 9000.0] = np.nan
    return out


# ---------------------------------------------------------------------------
# 1. UK Environment Agency 1m Bare-Earth LiDAR DTM (EPSG:27700)
# ---------------------------------------------------------------------------

_OSGB_LETTERS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"


def _osgb_5km_tile_name(easting: float, northing: float) -> Optional[str]:
    """Deterministically compute OSGB 5km grid square name (e.g. 'SU14sw') from EPSG:27700 (E, N)."""
    if easting < 0 or northing < 0 or easting >= 700000 or northing >= 1300000:
        return None
    e100 = int(easting // 100000)
    n100 = int(northing // 100000)
    l1_row = 3 - (n100 // 5)
    l1_col = 2 + (e100 // 5)
    if not (0 <= l1_row < 5 and 0 <= l1_col < 5):
        return None
    l1 = _OSGB_LETTERS[l1_row * 5 + l1_col]
    l2 = _OSGB_LETTERS[(4 - (n100 % 5)) * 5 + (e100 % 5)]
    e10 = int((easting % 100000) // 10000)
    n10 = int((northing % 100000) // 10000)
    ew = "e" if (easting % 10000) >= 5000 else "w"
    ns = "n" if (northing % 10000) >= 5000 else "s"
    return f"{l1}{l2}{e10}{n10}{ns}{ew}"


def fetch_uk_ea_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 400.0,
    res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch UK Environment Agency 1m Bare-Earth LiDAR DTM (EPSG:27700).

    Primary source: Official EA 1m DTM Composite hosted as Cloud-Optimized GeoTIFFs
    (OGL v3.0) on Source Cooperative (`rebalance-earth/ea-dem`), supporting seamless
    multi-tile stitching across 5km OS grid boundaries. Falls back to EA WCS 2.0.1.
    """
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("uk_ea_dtm", params)
        if cached is not None:
            return cached

    tr = _get_transformer("EPSG:4326", "EPSG:27700")
    cx, cy = tr.transform(float(lon), float(lat))
    res_m = float(res_m)
    min_x = math.floor((cx - half_size_m) / res_m) * res_m
    max_x = math.ceil((cx + half_size_m) / res_m) * res_m
    min_y = math.floor((cy - half_size_m) / res_m) * res_m
    max_y = math.ceil((cy + half_size_m) / res_m) * res_m
    width = int(round((max_x - min_x) / res_m))
    height = int(round((max_y - min_y) / res_m))
    dst_transform = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
    dst_arr = np.full((height, width), np.nan, dtype=np.float32)

    # Identify all 5km OS tiles intersecting [min_x, max_x] x [min_y, max_y]
    tile_names = set()
    e_start = int(math.floor(min_x / 5000.0) * 5000)
    n_start = int(math.floor(min_y / 5000.0) * 5000)
    e_val = e_start
    while e_val < max_x:
        n_val = n_start
        while n_val < max_y:
            tname = _osgb_5km_tile_name(e_val + 100.0, n_val + 100.0)
            if tname:
                tile_names.add(tname)
            n_val += 5000
        e_val += 5000

    loaded_tiles: List[str] = []
    cog_base = "https://data.source.coop/rebalance-earth/ea-dem/DTM/DEFLATE"

    with rasterio.Env(**GDAL_COG_ENV):
        for tname in sorted(tile_names):
            url = f"{cog_base}/{tname}_DTM_1m.tif"
            try:
                with rasterio.open(url) as src:
                    # Intersect bounds with src
                    ix0 = max(min_x, src.bounds.left)
                    iy0 = max(min_y, src.bounds.bottom)
                    ix1 = min(max_x, src.bounds.right)
                    iy1 = min(max_y, src.bounds.top)
                    if ix1 <= ix0 or iy1 <= iy0:
                        continue
                    win = window_from_bounds(ix0, iy0, ix1, iy1, src.transform)
                    src_data = src.read(1, window=win, boundless=False)
                    src_tf = src.window_transform(win)
                    src_data = _mask_nodata_float32(src_data, src.nodata)
                    tmp = np.full((height, width), np.nan, dtype=np.float32)
                    reproject(
                        source=src_data,
                        destination=tmp,
                        src_transform=src_tf,
                        src_crs=src.crs,
                        src_nodata=np.nan,
                        dst_transform=dst_transform,
                        dst_crs="EPSG:27700",
                        dst_nodata=np.nan,
                        resampling=Resampling.bilinear,
                    )
                    valid = np.isfinite(tmp)
                    dst_arr[valid] = tmp[valid]
                    loaded_tiles.append(tname)
            except Exception:
                continue

    source_tag = "EA_1m_DTM_COG"
    if not loaded_tiles or np.mean(np.isfinite(dst_arr)) < 0.05:
        # Fallback to official EA WCS 2.0.1
        wcs_url = "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m/wcs"
        cov_id = "13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m"
        wcs_params = {
            "service": "WCS",
            "version": "2.0.1",
            "request": "GetCoverage",
            "coverageId": cov_id,
            "format": "image/tiff",
            "subset": [f"E({min_x},{max_x})", f"N({min_y},{max_y})"],
            "subsettingcrs": "http://www.opengis.net/def/crs/EPSG/0/27700",
        }
        sess = _get_session()
        resp = sess.get(wcs_url, params=wcs_params, timeout=45)
        if resp.status_code == 200 and "tiff" in resp.headers.get("Content-Type", "").lower():
            with MemoryFile(resp.content) as mem:
                with mem.open() as src:
                    raw = _mask_nodata_float32(src.read(1), src.nodata)
                    reproject(
                        source=raw,
                        destination=dst_arr,
                        src_transform=src.transform,
                        src_crs=src.crs or "EPSG:27700",
                        src_nodata=np.nan,
                        dst_transform=dst_transform,
                        dst_crs="EPSG:27700",
                        dst_nodata=np.nan,
                        resampling=Resampling.bilinear,
                    )
            source_tag = "EA_1m_DTM_WCS"
        else:
            raise RuntimeError(
                f"UK EA 1m DTM unavailable at ({lat:.5f}, {lon:.5f}); "
                f"attempted tiles={sorted(tile_names)}, WCS status={resp.status_code}"
            )

    valid_frac = float(np.mean(np.isfinite(dst_arr)))
    meta = _make_meta(
        crs_str="EPSG:27700",
        transform=dst_transform,
        shape=dst_arr.shape,
        pixel_size_m=res_m,
        source=source_tag,
        center_lat=lat,
        center_lon=lon,
        extra={"tiles": loaded_tiles, "valid_fraction": valid_frac},
    )
    if use_cache:
        _save_cache("uk_ea_dtm", params, dst_arr, meta)
    return dst_arr, meta


# ---------------------------------------------------------------------------
# 2. Netherlands PDOK AHN4 0.5m Bare-Earth LiDAR DTM (EPSG:28992)
# ---------------------------------------------------------------------------

def _discover_pdok_ahn4_coverage_id() -> str:
    global _PDOK_DTM_COV_ID
    if _PDOK_DTM_COV_ID:
        return _PDOK_DTM_COV_ID
    url = "https://service.pdok.nl/rws/ahn/wcs/v1_0"
    try:
        resp = _get_session().get(
            url,
            params={"SERVICE": "WCS", "VERSION": "2.0.1", "REQUEST": "GetCapabilities"},
            timeout=20,
        )
        if resp.ok:
            root = ET.fromstring(resp.content)
            cids = [el.text.strip() for el in root.iter() if el.tag.endswith("CoverageId") and el.text]
            for preferred in ("dtm_05m", "ahn4_05m_dtm"):
                if preferred in cids:
                    _PDOK_DTM_COV_ID = preferred
                    return _PDOK_DTM_COV_ID
            for c in cids:
                if "dtm" in c.lower():
                    _PDOK_DTM_COV_ID = c
                    return _PDOK_DTM_COV_ID
    except Exception:
        pass
    _PDOK_DTM_COV_ID = "dtm_05m"
    return _PDOK_DTM_COV_ID


def fetch_nl_ahn4_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    res_m: float = 0.5,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Netherlands PDOK AHN4 0.5m Bare-Earth LiDAR DTM via WCS 2.0.1 (EPSG:28992)."""
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("nl_ahn4_dtm", params)
        if cached is not None:
            return cached

    cov_id = _discover_pdok_ahn4_coverage_id()
    tr = _get_transformer("EPSG:4326", "EPSG:28992")
    cx, cy = tr.transform(float(lon), float(lat))
    min_x = math.floor((cx - half_size_m) / 0.5) * 0.5
    max_x = math.ceil((cx + half_size_m) / 0.5) * 0.5
    min_y = math.floor((cy - half_size_m) / 0.5) * 0.5
    max_y = math.ceil((cy + half_size_m) / 0.5) * 0.5

    wcs_url = "https://service.pdok.nl/rws/ahn/wcs/v1_0"
    query = [
        ("SERVICE", "WCS"),
        ("VERSION", "2.0.1"),
        ("REQUEST", "GetCoverage"),
        ("COVERAGEID", cov_id),
        ("FORMAT", "image/tiff"),
        ("SUBSET", f"x({min_x},{max_x})"),
        ("SUBSET", f"y({min_y},{max_y})"),
    ]
    resp = _get_session().get(wcs_url, params=query, timeout=45)
    if resp.status_code != 200 or "tiff" not in resp.headers.get("Content-Type", "").lower():
        raise RuntimeError(
            f"PDOK AHN4 WCS failed ({resp.status_code}): {resp.text[:250]}"
        )

    with MemoryFile(resp.content) as mem:
        with mem.open() as src:
            raw = _mask_nodata_float32(src.read(1), src.nodata)
            native_res = float(abs(src.res[0]))
            if abs(float(res_m) - native_res) > 0.05:
                width = int(round((max_x - min_x) / res_m))
                height = int(round((max_y - min_y) / res_m))
                dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
                out = np.full((height, width), np.nan, dtype=np.float32)
                reproject(
                    source=raw,
                    destination=out,
                    src_transform=src.transform,
                    src_crs="EPSG:28992",
                    src_nodata=np.nan,
                    dst_transform=dst_tf,
                    dst_crs="EPSG:28992",
                    dst_nodata=np.nan,
                    resampling=Resampling.bilinear,
                )
                arr, tf, pix_m = out, dst_tf, float(res_m)
            else:
                arr, tf, pix_m = raw, src.transform, native_res

    meta = _make_meta(
        crs_str="EPSG:28992",
        transform=tf,
        shape=arr.shape,
        pixel_size_m=pix_m,
        source=f"PDOK_AHN4_{cov_id}",
        center_lat=lat,
        center_lon=lon,
        extra={"coverage_id": cov_id, "valid_fraction": float(np.mean(np.isfinite(arr)))},
    )
    if use_cache:
        _save_cache("nl_ahn4_dtm", params, arr, meta)
    return arr, meta


# ---------------------------------------------------------------------------
# 3. Switzerland swisstopo swissALTI3D 0.5m DTM & SWISSIMAGE 0.1m (EPSG:2056)
# ---------------------------------------------------------------------------

def _fetch_swisstopo_stac_mosaic(
    collection: str,
    asset_substr: str,
    lat: float,
    lon: float,
    half_size_m: float,
    res_m: float,
    bands: int,
    dtype: Any,
    nodata_val: Any,
) -> Tuple[np.ndarray, Affine, List[str]]:
    tr = _get_transformer("EPSG:4326", "EPSG:2056")
    cx, cy = tr.transform(float(lon), float(lat))
    min_x = math.floor((cx - half_size_m) / res_m) * res_m
    max_x = math.ceil((cx + half_size_m) / res_m) * res_m
    min_y = math.floor((cy - half_size_m) / res_m) * res_m
    max_y = math.ceil((cy + half_size_m) / res_m) * res_m
    width = int(round((max_x - min_x) / res_m))
    height = int(round((max_y - min_y) / res_m))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)

    bbox_wgs = _bbox_native_to_wgs84(min_x, min_y, max_x, max_y, "EPSG:2056")
    stac_url = f"https://data.geo.admin.ch/api/stac/v0.9/collections/{collection}/items"
    resp = _get_session().get(
        stac_url,
        params={"bbox": ",".join(f"{v:.6f}" for v in bbox_wgs), "limit": 20},
        timeout=25,
    )
    if not resp.ok:
        raise RuntimeError(f"swisstopo STAC {collection} failed: {resp.status_code}")
    feats = resp.json().get("features", [])
    if not feats:
        raise RuntimeError(f"No swisstopo {collection} items found at ({lat:.5f}, {lon:.5f})")

    # Sort newest first per tile footprint (prefer latest year if overlapping)
    feats.sort(key=lambda f: f.get("properties", {}).get("datetime", ""), reverse=True)

    if bands == 1:
        dst_arr = np.full((height, width), np.nan, dtype=np.float32)
    else:
        dst_arr = np.zeros((bands, height, width), dtype=np.uint8)
        filled_mask = np.zeros((height, width), dtype=bool)

    loaded_ids: List[str] = []
    with rasterio.Env(**GDAL_COG_ENV):
        for feat in feats:
            href = None
            for k, v in feat.get("assets", {}).items():
                if asset_substr in k and k.endswith(".tif"):
                    href = v.get("href")
                    break
            if not href:
                continue
            try:
                with rasterio.open(href) as src:
                    ix0 = max(min_x, src.bounds.left)
                    iy0 = max(min_y, src.bounds.bottom)
                    ix1 = min(max_x, src.bounds.right)
                    iy1 = min(max_y, src.bounds.top)
                    if ix1 <= ix0 or iy1 <= iy0:
                        continue
                    win = window_from_bounds(ix0, iy0, ix1, iy1, src.transform)
                    src_tf = src.window_transform(win)
                    if bands == 1:
                        raw = _mask_nodata_float32(src.read(1, window=win), src.nodata)
                        tmp = np.full((height, width), np.nan, dtype=np.float32)
                        reproject(
                            source=raw,
                            destination=tmp,
                            src_transform=src_tf,
                            src_crs=src.crs or "EPSG:2056",
                            src_nodata=np.nan,
                            dst_transform=dst_tf,
                            dst_crs="EPSG:2056",
                            dst_nodata=np.nan,
                            resampling=Resampling.bilinear,
                        )
                        need = np.isnan(dst_arr) & np.isfinite(tmp)
                        dst_arr[need] = tmp[need]
                        loaded_ids.append(feat["id"])
                        if np.all(np.isfinite(dst_arr)):
                            break
                    else:
                        raw = src.read(list(range(1, bands + 1)), window=win)
                        tmp = np.zeros((bands, height, width), dtype=np.uint8)
                        reproject(
                            source=raw,
                            destination=tmp,
                            src_transform=src_tf,
                            src_crs=src.crs or "EPSG:2056",
                            src_nodata=0,
                            dst_transform=dst_tf,
                            dst_crs="EPSG:2056",
                            dst_nodata=0,
                            resampling=Resampling.bilinear,
                        )
                        valid = (np.sum(tmp, axis=0) > 0) & (~filled_mask)
                        for b in range(bands):
                            dst_arr[b][valid] = tmp[b][valid]
                        filled_mask |= valid
                        loaded_ids.append(feat["id"])
                        if np.all(filled_mask):
                            break
            except Exception:
                continue

    if not loaded_ids:
        raise RuntimeError(f"Failed to read any {collection} COG at ({lat:.5f}, {lon:.5f})")
    return dst_arr, dst_tf, loaded_ids


def fetch_ch_alti3d_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    res_m: float = 0.5,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Switzerland swisstopo swissALTI3D 0.5m Bare-Earth LiDAR DTM via STAC + COG read (EPSG:2056)."""
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("ch_alti3d_dtm", params)
        if cached is not None:
            return cached

    substr = "_0.5_" if res_m <= 1.0 else "_2_"
    arr, tf, ids = _fetch_swisstopo_stac_mosaic(
        collection="ch.swisstopo.swissalti3d",
        asset_substr=substr,
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        res_m=float(res_m),
        bands=1,
        dtype=np.float32,
        nodata_val=np.nan,
    )
    meta = _make_meta(
        crs_str="EPSG:2056",
        transform=tf,
        shape=arr.shape,
        pixel_size_m=float(res_m),
        source="Swisstopo_swissALTI3D_0.5m",
        center_lat=lat,
        center_lon=lon,
        extra={"stac_items": ids, "valid_fraction": float(np.mean(np.isfinite(arr)))},
    )
    if use_cache:
        _save_cache("ch_alti3d_dtm", params, arr, meta)
    return arr, meta


def fetch_ch_swissimage(
    lat: float,
    lon: float,
    half_size_m: float = 150.0,
    res_m: float = 0.2,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Switzerland swisstopo SWISSIMAGE ultra-high-res RGB orthophoto (0.1m native, EPSG:2056)."""
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("ch_swissimage", params)
        if cached is not None:
            return cached

    chw, tf, ids = _fetch_swisstopo_stac_mosaic(
        collection="ch.swisstopo.swissimage-dop10",
        asset_substr="_0.1_",
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        res_m=float(res_m),
        bands=3,
        dtype=np.uint8,
        nodata_val=0,
    )
    rgb = np.transpose(chw, (1, 2, 0)).copy()
    meta = _make_meta(
        crs_str="EPSG:2056",
        transform=tf,
        shape=rgb.shape,
        pixel_size_m=float(res_m),
        source="Swisstopo_SWISSIMAGE_0.1m",
        center_lat=lat,
        center_lon=lon,
        extra={"stac_items": ids},
    )
    if use_cache:
        _save_cache("ch_swissimage", params, rgb, meta)
    return rgb, meta


# ---------------------------------------------------------------------------
# 4. Planetary Computer SAS helper + US 3DEP DTM + COP-DEM
# ---------------------------------------------------------------------------

def _get_pc_sas_token(collection: str) -> str:
    now = time.time()
    with _SAS_LOCK:
        cached = _SAS_CACHE.get(collection)
        if cached and cached[1] > now + 120:
            return cached[0]
    resp = _get_session().get(
        f"https://planetarycomputer.microsoft.com/api/sas/v1/token/{collection}",
        timeout=20,
    )
    resp.raise_for_status()
    token = resp.json()["token"]
    with _SAS_LOCK:
        _SAS_CACHE[collection] = (token, now + 1800.0)
    return token


def _sign_pc_href(href: str, token: str) -> str:
    sep = "&" if "?" in href else "?"
    return f"{href}{sep}{token}"


def _pc_stac_search(
    collections: List[str],
    bbox: List[float],
    datetime_range: Optional[str] = None,
    query: Optional[Dict[str, Any]] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    payload: Dict[str, Any] = {
        "collections": collections,
        "bbox": [float(v) for v in bbox],
        "limit": int(limit),
    }
    if datetime_range:
        payload["datetime"] = datetime_range
    if query:
        payload["query"] = query
    resp = _get_session().post(
        "https://planetarycomputer.microsoft.com/api/stac/v1/search",
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("features", [])


def fetch_us_3dep_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 400.0,
    res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch US USGS 3DEP Bare-Earth LiDAR DTM via Planetary Computer STAC + live SAS token.

    Prefers `3dep-lidar-dtm` (high-resolution 1m–2m bare-earth LiDAR COGs with automatic
    multi-tile edge stitching). If a coordinate falls outside the `3dep-lidar-dtm` catalog,
    gracefully falls back to `3dep-seamless` (preferring highest resolution asset) and records
    the exact collection & native GSD in `meta['source']` and `meta['native_gsd_m']`.
    """
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("us_3dep_dtm", params)
        if cached is not None:
            return cached

    dst_crs = _utm_epsg_for_latlon(lat, lon)
    tr = _get_transformer("EPSG:4326", dst_crs)
    cx, cy = tr.transform(float(lon), float(lat))
    res_m = float(res_m)
    min_x = math.floor((cx - half_size_m) / res_m) * res_m
    max_x = math.ceil((cx + half_size_m) / res_m) * res_m
    min_y = math.floor((cy - half_size_m) / res_m) * res_m
    max_y = math.ceil((cy + half_size_m) / res_m) * res_m
    width = int(round((max_x - min_x) / res_m))
    height = int(round((max_y - min_y) / res_m))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
    bbox_wgs = _bbox_native_to_wgs84(min_x, min_y, max_x, max_y, dst_crs)

    collection = "3dep-lidar-dtm"
    feats = _pc_stac_search([collection], bbox_wgs, limit=25)
    if not feats:
        collection = "3dep-seamless"
        feats = _pc_stac_search([collection], bbox_wgs, limit=15)
        # Prefer finest resolution (lowest gsd, e.g., 10m nXXwYYY-13 over 30m nXXwYYY-1)
        feats.sort(key=lambda f: float(f.get("properties", {}).get("gsd", 999.0)))

    if not feats:
        raise RuntimeError(f"No Planetary Computer 3DEP coverage found at ({lat:.5f}, {lon:.5f})")

    token = _get_pc_sas_token(collection)
    dst_arr = np.full((height, width), np.nan, dtype=np.float32)
    loaded_ids: List[str] = []
    native_gsds: List[float] = []

    with rasterio.Env(**GDAL_COG_ENV):
        for feat in feats:
            asset = feat.get("assets", {}).get("data")
            if not asset or not asset.get("href"):
                continue
            signed = _sign_pc_href(asset["href"], token)
            try:
                with rasterio.open(signed) as src:
                    # Transform requested UTM bbox to src CRS
                    tr_to_src = _get_transformer(dst_crs, str(src.crs))
                    xs, ys = tr_to_src.transform(
                        [min_x, max_x, max_x, min_x],
                        [min_y, min_y, max_y, max_y],
                    )
                    pad_x = abs(src.res[0]) * 4.0
                    pad_y = abs(src.res[1]) * 4.0
                    sx0 = max(min(xs) - pad_x, src.bounds.left)
                    sy0 = max(min(ys) - pad_y, src.bounds.bottom)
                    sx1 = min(max(xs) + pad_x, src.bounds.right)
                    sy1 = min(max(ys) + pad_y, src.bounds.top)
                    if sx1 <= sx0 or sy1 <= sy0:
                        continue
                    win = window_from_bounds(sx0, sy0, sx1, sy1, src.transform)
                    raw = _mask_nodata_float32(src.read(1, window=win), src.nodata)
                    src_tf = src.window_transform(win)
                    tmp = np.full((height, width), np.nan, dtype=np.float32)
                    reproject(
                        source=raw,
                        destination=tmp,
                        src_transform=src_tf,
                        src_crs=src.crs,
                        src_nodata=np.nan,
                        dst_transform=dst_tf,
                        dst_crs=dst_crs,
                        dst_nodata=np.nan,
                        resampling=Resampling.bilinear,
                    )
                    need = np.isnan(dst_arr) & np.isfinite(tmp)
                    if np.any(need):
                        dst_arr[need] = tmp[need]
                        loaded_ids.append(feat["id"])
                        gsd = feat.get("properties", {}).get("gsd")
                        if gsd is not None:
                            native_gsds.append(float(gsd))
                    if np.mean(np.isfinite(dst_arr)) > 0.995:
                        break
            except Exception:
                continue

    if not loaded_ids or np.mean(np.isfinite(dst_arr)) < 0.05:
        raise RuntimeError(f"Failed to read 3DEP raster window at ({lat:.5f}, {lon:.5f}) from {collection}")

    native_gsd = float(min(native_gsds)) if native_gsds else (2.0 if collection == "3dep-lidar-dtm" else 10.0)
    source_tag = "USGS_3DEP_LiDAR_DTM" if collection == "3dep-lidar-dtm" else f"USGS_3DEP_Seamless_{int(round(native_gsd))}m"
    meta = _make_meta(
        crs_str=dst_crs,
        transform=dst_tf,
        shape=dst_arr.shape,
        pixel_size_m=res_m,
        source=source_tag,
        center_lat=lat,
        center_lon=lon,
        extra={
            "collection": collection,
            "stac_items": loaded_ids,
            "native_gsd_m": native_gsd,
            "valid_fraction": float(np.mean(np.isfinite(dst_arr))),
        },
    )
    if use_cache:
        _save_cache("us_3dep_dtm", params, dst_arr, meta)
    return dst_arr, meta


def fetch_cop_dem(
    lat: float,
    lon: float,
    half_size_m: float = 600.0,
    res_m: float = 30.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Copernicus GLO-30 DEM via Planetary Computer STAC for global slope/topography context."""
    params = {
        "lat": round(float(lat), 5),
        "lon": round(float(lon), 5),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("cop_dem", params)
        if cached is not None:
            return cached

    dst_crs = _utm_epsg_for_latlon(lat, lon)
    tr = _get_transformer("EPSG:4326", dst_crs)
    cx, cy = tr.transform(float(lon), float(lat))
    min_x, max_x = cx - half_size_m, cx + half_size_m
    min_y, max_y = cy - half_size_m, cy + half_size_m
    width = max(8, int(round((max_x - min_x) / res_m)))
    height = max(8, int(round((max_y - min_y) / res_m)))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
    bbox_wgs = _bbox_native_to_wgs84(min_x, min_y, max_x, max_y, dst_crs)

    feats = _pc_stac_search(["cop-dem-glo-30"], bbox_wgs, limit=6)
    if not feats:
        raise RuntimeError(f"No COP-DEM-GLO-30 coverage at ({lat:.5f}, {lon:.5f})")
    token = _get_pc_sas_token("cop-dem-glo-30")
    dst_arr = np.full((height, width), np.nan, dtype=np.float32)

    with rasterio.Env(**GDAL_COG_ENV):
        for feat in feats:
            href = feat.get("assets", {}).get("data", {}).get("href")
            if not href:
                continue
            try:
                with rasterio.open(_sign_pc_href(href, token)) as src:
                    sx0 = max(bbox_wgs[0] - 0.005, src.bounds.left)
                    sy0 = max(bbox_wgs[1] - 0.005, src.bounds.bottom)
                    sx1 = min(bbox_wgs[2] + 0.005, src.bounds.right)
                    sy1 = min(bbox_wgs[3] + 0.005, src.bounds.top)
                    if sx1 <= sx0 or sy1 <= sy0:
                        continue
                    win = window_from_bounds(sx0, sy0, sx1, sy1, src.transform)
                    raw = _mask_nodata_float32(src.read(1, window=win), src.nodata)
                    tmp = np.full((height, width), np.nan, dtype=np.float32)
                    reproject(
                        source=raw,
                        destination=tmp,
                        src_transform=src.window_transform(win),
                        src_crs=src.crs or "EPSG:4326",
                        src_nodata=np.nan,
                        dst_transform=dst_tf,
                        dst_crs=dst_crs,
                        dst_nodata=np.nan,
                        resampling=Resampling.bilinear,
                    )
                    need = np.isnan(dst_arr) & np.isfinite(tmp)
                    dst_arr[need] = tmp[need]
            except Exception:
                continue

    meta = _make_meta(
        crs_str=dst_crs,
        transform=dst_tf,
        shape=dst_arr.shape,
        pixel_size_m=float(res_m),
        source="COP_DEM_GLO30",
        center_lat=lat,
        center_lon=lon,
        extra={"valid_fraction": float(np.mean(np.isfinite(dst_arr)))},
    )
    if use_cache:
        _save_cache("cop_dem", params, dst_arr, meta)
    return dst_arr, meta


# ---------------------------------------------------------------------------
# 5. Esri World Imagery XYZ Tile Stitcher (0.3m–0.6m/px RGB, EPSG:3857)
# ---------------------------------------------------------------------------

_WEB_MERCATOR_HALF_WORLD = 20037508.342789244


def _mercator_to_tile(x: float, y: float, zoom: int) -> Tuple[int, int]:
    n = 2 ** zoom
    tx = int(math.floor((x + _WEB_MERCATOR_HALF_WORLD) / (2.0 * _WEB_MERCATOR_HALF_WORLD) * n))
    ty = int(math.floor((_WEB_MERCATOR_HALF_WORLD - y) / (2.0 * _WEB_MERCATOR_HALF_WORLD) * n))
    return max(0, min(n - 1, tx)), max(0, min(n - 1, ty))


def _tile_bounds_mercator(tx: int, ty: int, zoom: int) -> Tuple[float, float, float, float]:
    n = 2 ** zoom
    tile_span = (2.0 * _WEB_MERCATOR_HALF_WORLD) / n
    min_x = -_WEB_MERCATOR_HALF_WORLD + tx * tile_span
    max_x = min_x + tile_span
    max_y = _WEB_MERCATOR_HALF_WORLD - ty * tile_span
    min_y = max_y - tile_span
    return min_x, min_y, max_x, max_y


def _esri_placeholder_fraction(rgb: np.ndarray) -> float:
    """Fraction of pixels matching Esri's grey 'Map data not yet available' tile (~RGB 204,204,204)."""
    if rgb.ndim != 3 or rgb.shape[2] < 3 or rgb.size == 0:
        return 1.0
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    gray_mask = (np.abs(r - g) <= 2) & (np.abs(g - b) <= 2) & (r > 185) & (r < 220)
    return float(np.mean(gray_mask))


def fetch_esri_imagery(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    zoom: int = 17,
    use_cache: bool = True,
    min_zoom: int = 15,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch & stitch georeferenced Esri World Imagery XYZ tiles into a clean RGB numpy array.

    Automatically detects Esri grey 'Map data not yet available' placeholder tiles (>20% grey
    pixels with |R-G|<=2, |G-B|<=2, 185<R<220) and falls back recursively to `zoom - 1` down to
    `min_zoom` so no downstream detector or forensic plate ever sees placeholder tiles.
    """
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "zoom": int(zoom),
    }
    if use_cache:
        cached = _load_cache("esri_rgb", params)
        if cached is not None:
            c_rgb, c_meta = cached
            if _esri_placeholder_fraction(c_rgb) <= 0.20 or int(zoom) <= int(min_zoom):
                return c_rgb, c_meta
            # Cached tile was an Esri placeholder -> transparently fall back to zoom - 1
            return fetch_esri_imagery(
                lat, lon, half_size_m=half_size_m, zoom=int(zoom) - 1, use_cache=use_cache, min_zoom=min_zoom
            )

    tr = _get_transformer("EPSG:4326", "EPSG:3857")
    cx, cy = tr.transform(float(lon), float(lat))
    # Web Mercator scale correction at latitude
    scale = 1.0 / max(0.15, math.cos(math.radians(float(lat))))
    half_merc = float(half_size_m) * scale
    req_min_x, req_max_x = cx - half_merc, cx + half_merc
    req_min_y, req_max_y = cy - half_merc, cy + half_merc

    tx0, ty0 = _mercator_to_tile(req_min_x, req_max_y, zoom)
    tx1, ty1 = _mercator_to_tile(req_max_x, req_min_y, zoom)
    nx = tx1 - tx0 + 1
    ny = ty1 - ty0 + 1
    mosaic = np.zeros((ny * 256, nx * 256, 3), dtype=np.uint8)

    def _download_tile(args: Tuple[int, int]) -> Tuple[int, int, Optional[np.ndarray]]:
        tx, ty = args
        url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{zoom}/{ty}/{tx}"
        try:
            r = _get_session().get(url, timeout=20)
            if r.status_code == 200 and len(r.content) > 200:
                img = Image.open(io.BytesIO(r.content)).convert("RGB")
                return tx, ty, np.asarray(img, dtype=np.uint8)
        except Exception:
            pass
        return tx, ty, None

    coords = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    ok_tiles = 0
    with ThreadPoolExecutor(max_workers=min(8, len(coords))) as ex:
        for tx, ty, arr in ex.map(_download_tile, coords):
            if arr is not None:
                iy = (ty - ty0) * 256
                ix = (tx - tx0) * 256
                mosaic[iy : iy + 256, ix : ix + 256] = arr
                ok_tiles += 1

    if ok_tiles == 0:
        if int(zoom) > int(min_zoom):
            return fetch_esri_imagery(
                lat, lon, half_size_m=half_size_m, zoom=int(zoom) - 1, use_cache=use_cache, min_zoom=min_zoom
            )
        raise RuntimeError(f"Failed to download Esri World Imagery tiles at ({lat:.5f}, {lon:.5f}) z={zoom}")

    m_min_x, _, _, m_max_y = _tile_bounds_mercator(tx0, ty0, zoom)
    _, m_min_y, m_max_x, _ = _tile_bounds_mercator(tx1, ty1, zoom)
    px_merc = (m_max_x - m_min_x) / (nx * 256.0)

    c0 = max(0, int(math.floor((req_min_x - m_min_x) / px_merc)))
    c1 = min(nx * 256, int(math.ceil((req_max_x - m_min_x) / px_merc)))
    r0 = max(0, int(math.floor((m_max_y - req_max_y) / px_merc)))
    r1 = min(ny * 256, int(math.ceil((m_max_y - req_min_y) / px_merc)))
    cropped = mosaic[r0:r1, c0:c1].copy()

    placeholder_frac = _esri_placeholder_fraction(cropped)
    if placeholder_frac > 0.20 and int(zoom) > int(min_zoom):
        return fetch_esri_imagery(
            lat, lon, half_size_m=half_size_m, zoom=int(zoom) - 1, use_cache=use_cache, min_zoom=min_zoom
        )

    crop_min_x = m_min_x + c0 * px_merc
    crop_max_y = m_max_y - r0 * px_merc
    tf = Affine(px_merc, 0.0, crop_min_x, 0.0, -px_merc, crop_max_y)
    ground_pixel_m = px_merc * math.cos(math.radians(float(lat)))

    meta = _make_meta(
        crs_str="EPSG:3857",
        transform=tf,
        shape=cropped.shape,
        pixel_size_m=ground_pixel_m,
        source=f"Esri_World_Imagery_z{zoom}",
        center_lat=lat,
        center_lon=lon,
        extra={
            "zoom": int(zoom),
            "mercator_pixel_size": float(px_merc),
            "tiles_fetched": ok_tiles,
            "placeholder_fraction": round(placeholder_frac, 4),
        },
    )
    if use_cache:
        _save_cache("esri_rgb", params, cropped, meta)
    return cropped, meta


# ---------------------------------------------------------------------------
# 6. Sentinel-2 L2A Multi-Season Cropmark & Soilmark Persistence
# ---------------------------------------------------------------------------

def _read_pc_band_to_grid(
    href: str,
    token: str,
    dst_crs: str,
    dst_tf: Affine,
    height: int,
    width: int,
    resampling: Resampling = Resampling.bilinear,
) -> Optional[np.ndarray]:
    signed = _sign_pc_href(href, token)
    try:
        with rasterio.open(signed) as src:
            tr_to_src = _get_transformer(dst_crs, str(src.crs))
            x0, y0 = dst_tf * (0, 0)
            x1, y1 = dst_tf * (width, height)
            xs, ys = tr_to_src.transform([x0, x1, x1, x0], [y0, y0, y1, y1])
            pad = max(abs(src.res[0]), abs(src.res[1])) * 4.0
            sx0 = max(min(xs) - pad, src.bounds.left)
            sy0 = max(min(ys) - pad, src.bounds.bottom)
            sx1 = min(max(xs) + pad, src.bounds.right)
            sy1 = min(max(ys) + pad, src.bounds.top)
            if sx1 <= sx0 or sy1 <= sy0:
                return None
            win = window_from_bounds(sx0, sy0, sx1, sy1, src.transform)
            raw = src.read(1, window=win).astype(np.float32)
            out = np.full((height, width), np.nan, dtype=np.float32)
            reproject(
                source=raw,
                destination=out,
                src_transform=src.window_transform(win),
                src_crs=src.crs,
                src_nodata=0.0 if src.nodata is None else float(src.nodata),
                dst_transform=dst_tf,
                dst_crs=dst_crs,
                dst_nodata=np.nan,
                resampling=resampling,
            )
            return out
    except Exception:
        return None


def fetch_sentinel2_cropmark(
    lat: float,
    lon: float,
    half_size_m: float = 400.0,
    res_m: float = 10.0,
    years: Tuple[int, ...] = (2022, 2023, 2024, 2025),
    use_cache: bool = True,
) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    """Fetch multi-season Sentinel-2 L2A (wet spring vs dry summer across 2022–2025)
    from Planetary Computer STAC and compute archaeological cropmark & soilmark layers:
    `ndvi_dry`, `ndvi_wet`, `delta_ndvi`, `ndre`, `swir_soil_idx`, `persistence_map`.
    """
    params = {
        "lat": round(float(lat), 5),
        "lon": round(float(lon), 5),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
        "years": list(years),
    }
    if use_cache:
        cached = _load_cache("s2_cropmark", params, is_dict=True)
        if cached is not None:
            return cached

    dst_crs = _utm_epsg_for_latlon(lat, lon)
    tr = _get_transformer("EPSG:4326", dst_crs)
    cx, cy = tr.transform(float(lon), float(lat))
    res_m = float(res_m)
    min_x = math.floor((cx - half_size_m) / res_m) * res_m
    max_x = math.ceil((cx + half_size_m) / res_m) * res_m
    min_y = math.floor((cy - half_size_m) / res_m) * res_m
    max_y = math.ceil((cy + half_size_m) / res_m) * res_m
    width = int(round((max_x - min_x) / res_m))
    height = int(round((max_y - min_y) / res_m))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
    bbox_wgs = _bbox_native_to_wgs84(min_x, min_y, max_x, max_y, dst_crs)

    # Flip seasons for Southern Hemisphere
    if lat >= 0:
        wet_months = ("03-01", "05-15")
        dry_months = ("06-20", "08-31")
    else:
        wet_months = ("09-01", "11-15")
        dry_months = ("01-01", "03-15")

    token = _get_pc_sas_token("sentinel-2-l2a")

    def _pick_best_scene(dt_range: str) -> Optional[Dict[str, Any]]:
        feats = _pc_stac_search(
            ["sentinel-2-l2a"],
            bbox_wgs,
            datetime_range=dt_range,
            query={"eo:cloud_cover": {"lt": 25}},
            limit=12,
        )
        if not feats:
            feats = _pc_stac_search(
                ["sentinel-2-l2a"],
                bbox_wgs,
                datetime_range=dt_range,
                query={"eo:cloud_cover": {"lt": 60}},
                limit=8,
            )
        if not feats:
            return None
        feats.sort(key=lambda f: float(f.get("properties", {}).get("eo:cloud_cover", 100.0)))
        return feats[0]

    def _extract_indices(feat: Dict[str, Any]) -> Optional[Dict[str, np.ndarray]]:
        assets = feat.get("assets", {})
        need = ("B04", "B05", "B08", "B11", "B12")
        if not all(b in assets for b in need):
            return None
        to_read = [(b, assets[b]["href"], Resampling.bilinear) for b in need]
        if "SCL" in assets:
            to_read.append(("SCL", assets["SCL"]["href"], Resampling.nearest))

        def _read_one(item: Tuple[str, str, Resampling]) -> Tuple[str, Optional[np.ndarray]]:
            bname, href, resamp = item
            with rasterio.Env(**GDAL_COG_ENV):
                return bname, _read_pc_band_to_grid(href, token, dst_crs, dst_tf, height, width, resamp)

        bands: Dict[str, np.ndarray] = {}
        with ThreadPoolExecutor(max_workers=len(to_read)) as ex:
            for bname, arr in ex.map(_read_one, to_read):
                if arr is not None:
                    bands[bname] = arr
        if not all(b in bands for b in need):
            return None
        scl = bands.get("SCL")

        # Mask clouds/shadows/nodata using Scene Classification Layer (3=shadow, 8/9/10=cloud, 0=nodata)
        cloud_mask = np.zeros((height, width), dtype=bool)
        if scl is not None:
            cloud_mask = np.isin(np.round(np.nan_to_num(scl, nan=0.0)).astype(int), [0, 1, 3, 8, 9, 10])
        if np.mean(cloud_mask) > 0.7:
            return None

        b4, b5, b8, b11, b12 = bands["B04"], bands["B05"], bands["B08"], bands["B11"], bands["B12"]
        eps = 1e-6
        ndvi = (b8 - b4) / (b8 + b4 + eps)
        ndre = (b8 - b5) / (b8 + b5 + eps)
        swir_soil = (b11 - b12) / (b11 + b12 + eps)
        for arr in (ndvi, ndre, swir_soil):
            arr[cloud_mask] = np.nan
            arr[~np.isfinite(arr)] = np.nan
        return {"ndvi": ndvi.astype(np.float32), "ndre": ndre.astype(np.float32), "swir": swir_soil.astype(np.float32)}

    dry_ndvis, wet_ndvis, dry_ndres, dry_swirs, delta_list = [], [], [], [], []
    used_scenes: List[str] = []

    for yr in years:
        dry_feat = _pick_best_scene(f"{yr}-{dry_months[0]}/{yr}-{dry_months[1]}")
        wet_feat = _pick_best_scene(f"{yr}-{wet_months[0]}/{yr}-{wet_months[1]}")
        dry_idx = _extract_indices(dry_feat) if dry_feat else None
        wet_idx = _extract_indices(wet_feat) if wet_feat else None
        if dry_idx is not None:
            dry_ndvis.append(dry_idx["ndvi"])
            dry_ndres.append(dry_idx["ndre"])
            dry_swirs.append(dry_idx["swir"])
            used_scenes.append(dry_feat["id"])
        if wet_idx is not None:
            wet_ndvis.append(wet_idx["ndvi"])
            used_scenes.append(wet_feat["id"])
        if dry_idx is not None and wet_idx is not None:
            delta_list.append((dry_idx["ndvi"] - wet_idx["ndvi"]).astype(np.float32))

    if not dry_ndvis and not wet_ndvis:
        raise RuntimeError(f"No usable cloud-free Sentinel-2 L2A scenes at ({lat:.5f}, {lon:.5f})")

    def _nanmedian_stack(lst: List[np.ndarray]) -> np.ndarray:
        if not lst:
            return np.full((height, width), np.nan, dtype=np.float32)
        stack = np.stack(lst, axis=0)
        with np.errstate(all="ignore"):
            return np.nanmedian(stack, axis=0).astype(np.float32)

    ndvi_dry = _nanmedian_stack(dry_ndvis) if dry_ndvis else _nanmedian_stack(wet_ndvis)
    ndvi_wet = _nanmedian_stack(wet_ndvis) if wet_ndvis else ndvi_dry.copy()
    delta_ndvi = _nanmedian_stack(delta_list) if delta_list else (ndvi_dry - ndvi_wet).astype(np.float32)
    ndre = _nanmedian_stack(dry_ndres) if dry_ndres else np.full((height, width), np.nan, dtype=np.float32)
    swir_soil = _nanmedian_stack(dry_swirs) if dry_swirs else np.full((height, width), np.nan, dtype=np.float32)

    # Multi-year anomaly persistence: fraction of dry scenes where local z-score |z| >= 1.5
    if len(dry_ndvis) >= 2:
        from scipy.ndimage import gaussian_filter

        z_hits = np.zeros((height, width), dtype=np.float32)
        z_counts = np.zeros((height, width), dtype=np.float32)
        for d in dry_ndvis:
            valid = np.isfinite(d)
            if np.mean(valid) < 0.2:
                continue
            med = float(np.nanmedian(d))
            filled = np.where(valid, d, med)
            bg = gaussian_filter(filled, sigma=4.0)
            resid = filled - bg
            mad = float(np.nanmedian(np.abs(resid[valid]))) * 1.4826 + 1e-5
            z = resid / mad
            z_hits += ((np.abs(z) >= 1.5) & valid).astype(np.float32)
            z_counts += valid.astype(np.float32)
        persistence_map = np.where(z_counts > 0, z_hits / np.maximum(z_counts, 1.0), 0.0).astype(np.float32)
    else:
        persistence_map = np.zeros((height, width), dtype=np.float32)

    result = {
        "ndvi_dry": ndvi_dry,
        "ndvi_wet": ndvi_wet,
        "delta_ndvi": delta_ndvi,
        "ndre": ndre,
        "swir_soil_idx": swir_soil,
        "persistence_map": persistence_map,
    }
    meta = _make_meta(
        crs_str=dst_crs,
        transform=dst_tf,
        shape=(height, width),
        pixel_size_m=res_m,
        source="Sentinel2_L2A",
        center_lat=lat,
        center_lon=lon,
        extra={
            "n_dry_scenes": len(dry_ndvis),
            "n_wet_scenes": len(wet_ndvis),
            "scenes": used_scenes,
        },
    )
    if use_cache:
        _save_cache("s2_cropmark", params, result, meta, is_dict=True)
    return result, meta


# ---------------------------------------------------------------------------
# 7. Sentinel-1 RTC C-Band SAR (VV, VH, VV/VH dB)
# ---------------------------------------------------------------------------

def fetch_sentinel1_sar(
    lat: float,
    lon: float,
    half_size_m: float = 400.0,
    res_m: float = 10.0,
    n_scenes: int = 4,
    use_cache: bool = True,
) -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    """Fetch multi-temporal Sentinel-1 RTC C-Band SAR from Planetary Computer STAC.

    Returns `(sar_dict, meta)` where `sar_dict` has `vv`, `vh`, and `vv_vh_ratio` in dB
    (temporal median speckle-reduced stack).
    """
    params = {
        "lat": round(float(lat), 5),
        "lon": round(float(lon), 5),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
        "n_scenes": int(n_scenes),
    }
    if use_cache:
        cached = _load_cache("s1_sar", params, is_dict=True)
        if cached is not None:
            return cached

    dst_crs = _utm_epsg_for_latlon(lat, lon)
    tr = _get_transformer("EPSG:4326", dst_crs)
    cx, cy = tr.transform(float(lon), float(lat))
    res_m = float(res_m)
    min_x = math.floor((cx - half_size_m) / res_m) * res_m
    max_x = math.ceil((cx + half_size_m) / res_m) * res_m
    min_y = math.floor((cy - half_size_m) / res_m) * res_m
    max_y = math.ceil((cy + half_size_m) / res_m) * res_m
    width = int(round((max_x - min_x) / res_m))
    height = int(round((max_y - min_y) / res_m))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
    bbox_wgs = _bbox_native_to_wgs84(min_x, min_y, max_x, max_y, dst_crs)

    feats = _pc_stac_search(
        ["sentinel-1-rtc"],
        bbox_wgs,
        datetime_range="2023-01-01/2026-12-31",
        limit=16,
    )
    if not feats:
        feats = _pc_stac_search(["sentinel-1-rtc"], bbox_wgs, limit=12)
    if not feats:
        raise RuntimeError(f"No Sentinel-1 RTC scenes found at ({lat:.5f}, {lon:.5f})")

    token = _get_pc_sas_token("sentinel-1-rtc")
    vv_list, vh_list, used_ids = [], [], []

    with rasterio.Env(**GDAL_COG_ENV):
        for feat in feats:
            assets = feat.get("assets", {})
            if "vv" not in assets or "vh" not in assets:
                continue
            vv_lin = _read_pc_band_to_grid(assets["vv"]["href"], token, dst_crs, dst_tf, height, width)
            vh_lin = _read_pc_band_to_grid(assets["vh"]["href"], token, dst_crs, dst_tf, height, width)
            if vv_lin is None or vh_lin is None:
                continue
            valid_vv = np.isfinite(vv_lin) & (vv_lin > 0)
            valid_vh = np.isfinite(vh_lin) & (vh_lin > 0)
            if np.mean(valid_vv) < 0.2:
                continue
            with np.errstate(divide="ignore", invalid="ignore"):
                vv_db = np.where(valid_vv, 10.0 * np.log10(np.maximum(vv_lin, 1e-6)), np.nan).astype(np.float32)
                vh_db = np.where(valid_vh, 10.0 * np.log10(np.maximum(vh_lin, 1e-6)), np.nan).astype(np.float32)
            vv_list.append(vv_db)
            vh_list.append(vh_db)
            used_ids.append(feat["id"])
            if len(vv_list) >= n_scenes:
                break

    if not vv_list:
        raise RuntimeError(f"Failed to read Sentinel-1 RTC bands at ({lat:.5f}, {lon:.5f})")

    with np.errstate(all="ignore"):
        vv = np.nanmedian(np.stack(vv_list, axis=0), axis=0).astype(np.float32)
        vh = np.nanmedian(np.stack(vh_list, axis=0), axis=0).astype(np.float32)
    vv_vh_ratio = (vv - vh).astype(np.float32)  # dB difference == 10*log10(VV/VH)

    result = {"vv": vv, "vh": vh, "vv_vh_ratio": vv_vh_ratio}
    meta = _make_meta(
        crs_str=dst_crs,
        transform=dst_tf,
        shape=(height, width),
        pixel_size_m=res_m,
        source="Sentinel1_RTC",
        center_lat=lat,
        center_lon=lon,
        extra={"n_scenes": len(vv_list), "scenes": used_ids},
    )
    if use_cache:
        _save_cache("s1_sar", params, result, meta, is_dict=True)
    return result, meta


# ---------------------------------------------------------------------------
# 8. CHTHONOS v2.0 National Bare-Earth 1m LiDAR DTM Connectors
#    - Germany NRW 1m DGM (EPSG:25832)
#    - Belgium Flanders 1m DHMV II (EPSG:31370)
#    - Wales 1m LiDAR DTM (EPSG:27700)
#    - Estonia Maa-amet 1m Bare-Earth DTM (EPSG:3301)
# ---------------------------------------------------------------------------

def _extract_geotiff_bytes(resp: requests.Response, service_label: str) -> bytes:
    """Extract GeoTIFF bytes from either a direct image/tiff or multipart/related WCS response."""
    ct = resp.headers.get("Content-Type", "").lower()
    if "tiff" in ct:
        return resp.content
    if "multipart" in ct:
        from email.parser import BytesParser
        from email.policy import default as email_default_policy

        raw_msg = (
            f"Content-Type: {resp.headers.get('Content-Type')}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin1")
            + resp.content
        )
        msg = BytesParser(policy=email_default_policy).parsebytes(raw_msg)
        for part in msg.walk():
            pct = (part.get_content_type() or "").lower()
            if "tiff" in pct or "octet-stream" in pct:
                payload = part.get_payload(decode=True)
                if payload and (payload[:4] in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")):
                    return payload
        # Fallback: scan for TIFF magic header inside multipart payload
        for magic in (b"II*\x00", b"MM\x00*"):
            idx = resp.content.find(magic)
            if idx != -1:
                return resp.content[idx:]
    raise RuntimeError(
        f"{service_label} did not return GeoTIFF (status={resp.status_code}, ct={ct}): {resp.text[:240]}"
    )


def _fetch_wcs2_dtm(
    *,
    cache_prefix: str,
    wcs_url: str,
    coverage_id: str,
    crs_str: str,
    source_tag: str,
    lat: float,
    lon: float,
    half_size_m: float = 350.0,
    res_m: float = 1.0,
    use_cache: bool = True,
    timeout: int = 45,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Shared WCS 2.0.1 GetCoverage helper returning (dtm_float32, meta_dict)."""
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache(cache_prefix, params)
        if cached is not None:
            return cached

    tr = _get_transformer("EPSG:4326", crs_str)
    cx, cy = tr.transform(float(lon), float(lat))
    res_f = float(res_m)
    min_x = math.floor((cx - half_size_m) / 1.0) * 1.0
    max_x = math.ceil((cx + half_size_m) / 1.0) * 1.0
    min_y = math.floor((cy - half_size_m) / 1.0) * 1.0
    max_y = math.ceil((cy + half_size_m) / 1.0) * 1.0

    query = [
        ("SERVICE", "WCS"),
        ("VERSION", "2.0.1"),
        ("REQUEST", "GetCoverage"),
        ("COVERAGEID", coverage_id),
        ("FORMAT", "image/tiff"),
        ("SUBSET", f"x({min_x},{max_x})"),
        ("SUBSET", f"y({min_y},{max_y})"),
    ]
    last_err: Optional[Exception] = None
    tiff_bytes: Optional[bytes] = None
    for attempt in range(4):
        try:
            resp = _get_session().get(wcs_url, params=query, timeout=timeout)
            if resp.status_code == 200:
                tiff_bytes = _extract_geotiff_bytes(resp, source_tag)
                break
            last_err = RuntimeError(f"{source_tag} WCS failed ({resp.status_code}): {resp.text[:250]}")
        except Exception as exc:
            last_err = exc
        if attempt < 3:
            time.sleep(1.5 * (attempt + 1))

    if tiff_bytes is None:
        raise last_err or RuntimeError(f"{source_tag} WCS failed after retries")
    with MemoryFile(tiff_bytes) as mem:
        with mem.open() as src:
            raw = _mask_nodata_float32(src.read(1), src.nodata)
            native_res = float(abs(src.res[0]))
            if abs(res_f - native_res) > 0.05:
                width = max(1, int(round((max_x - min_x) / res_f)))
                height = max(1, int(round((max_y - min_y) / res_f)))
                dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
                out = np.full((height, width), np.nan, dtype=np.float32)
                reproject(
                    source=raw,
                    destination=out,
                    src_transform=src.transform,
                    src_crs=src.crs or crs_str,
                    src_nodata=np.nan,
                    dst_transform=dst_tf,
                    dst_crs=crs_str,
                    dst_nodata=np.nan,
                    resampling=Resampling.bilinear,
                )
                arr, tf, pix_m = out, dst_tf, res_f
            else:
                arr, tf, pix_m = raw, src.transform, native_res

    meta = _make_meta(
        crs_str=crs_str,
        transform=tf,
        shape=arr.shape,
        pixel_size_m=pix_m,
        source=source_tag,
        center_lat=lat,
        center_lon=lon,
        extra={
            "coverage_id": coverage_id,
            "native_res_m": native_res,
            "valid_fraction": float(np.mean(np.isfinite(arr))),
        },
    )
    if use_cache:
        _save_cache(cache_prefix, params, arr, meta)
    return arr, meta


def fetch_de_nrw_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 350.0,
    res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Germany NRW 1m Bare-Earth LiDAR DGM via Geobasis NRW WCS 2.0.1 (EPSG:25832)."""
    return _fetch_wcs2_dtm(
        cache_prefix="de_nrw_dtm",
        wcs_url="https://www.wcs.nrw.de/geobasis/wcs_nw_dgm",
        coverage_id="nw_dgm",
        crs_str="EPSG:25832",
        source_tag="DE_NRW_DGM_1m",
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        res_m=res_m,
        use_cache=use_cache,
    )


def fetch_de_brandenburg_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 350.0,
    res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Germany Brandenburg 1m Bare-Earth LiDAR DGM via GeoBasis-BB WCS 2.0.1 (EPSG:25833)."""
    return _fetch_wcs2_dtm(
        cache_prefix="de_brandenburg_dtm",
        wcs_url="https://isk.geobasis-bb.de/ows/dgm_wcs",
        coverage_id="bb_dgm",
        crs_str="EPSG:25833",
        source_tag="DE_BRANDENBURG_DGM_1m",
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        res_m=res_m,
        use_cache=use_cache,
    )


def fetch_be_flanders_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 350.0,
    res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Belgium Flanders 1m Bare-Earth LiDAR DHMV II DTM via Digitaal Vlaanderen WCS 2.0.1 (EPSG:31370)."""
    return _fetch_wcs2_dtm(
        cache_prefix="be_flanders_dtm",
        wcs_url="https://geo.api.vlaanderen.be/DHMV/wcs",
        coverage_id="DHMVII_DTM_1m",
        crs_str="EPSG:31370",
        source_tag="BE_FLANDERS_DHMVII_1m",
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        res_m=res_m,
        use_cache=use_cache,
    )


def fetch_wales_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 350.0,
    res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Wales 1m Bare-Earth LiDAR DTM via DataMapWales national 32-bit COG (EPSG:27700)."""
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("wales_dtm", params)
        if cached is not None:
            return cached

    tr = _get_transformer("EPSG:4326", "EPSG:27700")
    cx, cy = tr.transform(float(lon), float(lat))
    res_f = float(res_m)
    min_x = math.floor((cx - half_size_m) / res_f) * res_f
    max_x = math.ceil((cx + half_size_m) / res_f) * res_f
    min_y = math.floor((cy - half_size_m) / res_f) * res_f
    max_y = math.ceil((cy + half_size_m) / res_f) * res_f
    width = max(1, int(round((max_x - min_x) / res_f)))
    height = max(1, int(round((max_y - min_y) / res_f)))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
    dst_arr = np.full((height, width), np.nan, dtype=np.float32)

    cog_url = "https://dmwproductionblob.blob.core.windows.net/cogs/lidar/wales_dtm_32bit_cog.tif"
    with rasterio.Env(**GDAL_COG_ENV):
        with rasterio.open(cog_url) as src:
            ix0 = max(min_x, src.bounds.left)
            iy0 = max(min_y, src.bounds.bottom)
            ix1 = min(max_x, src.bounds.right)
            iy1 = min(max_y, src.bounds.top)
            if ix1 <= ix0 or iy1 <= iy0:
                raise RuntimeError(f"Wales 1m DTM COG does not cover ({lat:.5f}, {lon:.5f})")
            win = window_from_bounds(ix0, iy0, ix1, iy1, src.transform)
            raw = _mask_nodata_float32(src.read(1, window=win, boundless=False), src.nodata)
            src_tf = src.window_transform(win)
            native_res = float(abs(src.res[0]))
            reproject(
                source=raw,
                destination=dst_arr,
                src_transform=src_tf,
                src_crs=src.crs or "EPSG:27700",
                src_nodata=np.nan,
                dst_transform=dst_tf,
                dst_crs="EPSG:27700",
                dst_nodata=np.nan,
                resampling=Resampling.bilinear,
            )

    if float(np.mean(np.isfinite(dst_arr))) < 0.05:
        raise RuntimeError(f"Wales 1m DTM has <5% valid pixels at ({lat:.5f}, {lon:.5f})")

    meta = _make_meta(
        crs_str="EPSG:27700",
        transform=dst_tf,
        shape=dst_arr.shape,
        pixel_size_m=res_f,
        source="WALES_LIDAR_1m_COG",
        center_lat=lat,
        center_lon=lon,
        extra={
            "cog_url": cog_url,
            "native_res_m": native_res,
            "valid_fraction": float(np.mean(np.isfinite(dst_arr))),
        },
    )
    if use_cache:
        _save_cache("wales_dtm", params, dst_arr, meta)
    return dst_arr, meta


def fetch_ee_maaamet_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 350.0,
    res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Estonia 1m Bare-Earth LiDAR DTM via Maa-amet WCS 2.0.1 (EPSG:3301)."""
    return _fetch_wcs2_dtm(
        cache_prefix="ee_maaamet_dtm",
        wcs_url="https://teenus.maaamet.ee/ows/wcs-dtm",
        coverage_id="dtm-1",
        crs_str="EPSG:3301",
        source_tag="EE_MAAAMET_DTM_1m",
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        res_m=res_m,
        use_cache=use_cache,
    )


# ---------------------------------------------------------------------------
# 9. CHTHONOS v2.1 France IGN LiDAR HD 0.5m Bare-Earth DTM (EPSG:2154)
# ---------------------------------------------------------------------------

def fetch_fr_lidarhd_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    res_m: float = 0.5,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch France IGN LiDAR HD 0.5m Bare-Earth DTM via Geoplateforme WMS-R 1.3.0 (EPSG:2154)."""
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("fr_lidarhd_dtm", params)
        if cached is not None:
            return cached

    tr = _get_transformer("EPSG:4326", "EPSG:2154")
    cx, cy = tr.transform(float(lon), float(lat))
    res_f = float(res_m)
    min_x = math.floor((cx - half_size_m) / res_f) * res_f
    max_x = math.ceil((cx + half_size_m) / res_f) * res_f
    min_y = math.floor((cy - half_size_m) / res_f) * res_f
    max_y = math.ceil((cy + half_size_m) / res_f) * res_f
    width = max(1, int(round((max_x - min_x) / res_f)))
    height = max(1, int(round((max_y - min_y) / res_f)))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)

    wms_url = "https://data.geopf.fr/wms-r/wms"
    layer_id = "IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.LAMB93"
    query = {
        "SERVICE": "WMS",
        "VERSION": "1.3.0",
        "REQUEST": "GetMap",
        "LAYERS": layer_id,
        "STYLES": "",
        "CRS": "EPSG:2154",
        "BBOX": f"{min_x:.3f},{min_y:.3f},{max_x:.3f},{max_y:.3f}",
        "WIDTH": str(width),
        "HEIGHT": str(height),
        "FORMAT": "image/geotiff",
    }

    last_err: Optional[Exception] = None
    tiff_bytes: Optional[bytes] = None
    for attempt in range(4):
        try:
            resp = _get_session().get(wms_url, params=query, timeout=45)
            if resp.status_code == 200:
                ct = resp.headers.get("Content-Type", "").lower()
                if (
                    "tiff" in ct
                    or resp.content[:4] in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")
                ):
                    tiff_bytes = resp.content
                    break
                last_err = RuntimeError(
                    f"FR_IGN_LIDAR_HD_05m WMS returned non-GeoTIFF (ct={ct}): {resp.text[:250]}"
                )
            else:
                last_err = RuntimeError(
                    f"FR_IGN_LIDAR_HD_05m WMS failed ({resp.status_code}): {resp.text[:250]}"
                )
        except Exception as exc:
            last_err = exc
        if attempt < 3:
            time.sleep(1.5 * (attempt + 1))

    if tiff_bytes is None:
        raise last_err or RuntimeError("FR_IGN_LIDAR_HD_05m WMS failed after retries")

    with MemoryFile(tiff_bytes) as mem:
        with mem.open() as src:
            raw = src.read(1).astype(np.float32)
            raw[~np.isfinite(raw)] = np.nan
            raw[raw < -1000.0] = np.nan
            raw[np.isclose(raw, -99999.0, rtol=1e-5, atol=1e-3)] = np.nan
            arr = _mask_nodata_float32(raw, src.nodata)
            tf = src.transform if (src.transform is not None and src.transform != Affine.identity()) else dst_tf
            pix_m = float(abs(src.res[0])) if src.res and src.res[0] > 0 else res_f

    valid_frac = float(np.mean(np.isfinite(arr)))
    meta = _make_meta(
        crs_str="EPSG:2154",
        transform=tf,
        shape=arr.shape,
        pixel_size_m=pix_m,
        source="FR_IGN_LIDAR_HD_05m",
        center_lat=lat,
        center_lon=lon,
        extra={
            "layer_id": layer_id,
            "requested_res_m": res_f,
            "valid_fraction": valid_frac,
        },
    )
    if use_cache:
        _save_cache("fr_lidarhd_dtm", params, arr, meta)
    return arr, meta


# ---------------------------------------------------------------------------
# 10. CHTHONOS v3.1 Scotland 1m Bare-Earth LiDAR DTM (EPSG:27700, AWS Open Data COGs)
# ---------------------------------------------------------------------------

_SCOTLAND_S3_BASE = "https://srsp-open-data.s3.eu-west-2.amazonaws.com"
_SCOTLAND_PHASES_5KM = ("phase-6", "phase-5", "phase-4", "phase-3")
_SCOTLAND_PHASES_10KM = ("phase-2", "phase-1")
_SCOTLAND_INDEX_LOCK = threading.Lock()
_SCOTLAND_TILE_INDEX: Optional[Dict[str, Dict[str, str]]] = None


def _get_scotland_tile_index() -> Dict[str, Dict[str, str]]:
    """Fetch and cache the Scottish Public Sector LiDAR Phases 1-6 S3 COG index.

    Returns dict mapping phase -> {tile_code_upper: s3_key}.
    Cached on disk in CACHE_DIR/scotland_s3_tile_index.json for instant reuse.
    """
    global _SCOTLAND_TILE_INDEX
    if _SCOTLAND_TILE_INDEX is not None:
        return _SCOTLAND_TILE_INDEX
    with _SCOTLAND_INDEX_LOCK:
        if _SCOTLAND_TILE_INDEX is not None:
            return _SCOTLAND_TILE_INDEX
        idx_path = CACHE_DIR / "scotland_s3_tile_index.json"
        if idx_path.exists():
            try:
                loaded = json.loads(idx_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and loaded.get("phase-3"):
                    _SCOTLAND_TILE_INDEX = loaded
                    return _SCOTLAND_TILE_INDEX
            except Exception:
                pass

        sess = _get_session()
        ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
        index: Dict[str, Dict[str, str]] = {}
        for phase in (*_SCOTLAND_PHASES_5KM, *_SCOTLAND_PHASES_10KM):
            prefix = f"lidar/{phase}/dtm/27700/gridded/"
            phase_map: Dict[str, str] = {}
            token: Optional[str] = None
            while True:
                q: Dict[str, str] = {"list-type": "2", "prefix": prefix, "max-keys": "1000"}
                if token:
                    q["continuation-token"] = token
                resp = sess.get(_SCOTLAND_S3_BASE + "/", params=q, timeout=30)
                if resp.status_code != 200:
                    break
                root = ET.fromstring(resp.content)
                for k_el in root.findall(".//s3:Contents/s3:Key", ns):
                    key = k_el.text or ""
                    if not key.lower().endswith(".tif"):
                        continue
                    fname = key.rsplit("/", 1)[-1]
                    code = fname.split("_", 1)[0].upper()
                    phase_map[code] = key
                trunc = root.find(".//s3:IsTruncated", ns)
                if trunc is not None and trunc.text == "true":
                    nxt = root.find(".//s3:NextContinuationToken", ns)
                    token = nxt.text if nxt is not None else None
                    if not token:
                        break
                else:
                    break
            index[phase] = phase_map

        try:
            idx_path.write_text(json.dumps(index), encoding="utf-8")
        except Exception:
            pass
        _SCOTLAND_TILE_INDEX = index
        return _SCOTLAND_TILE_INDEX


def fetch_scotland_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 350.0,
    res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch Scotland 1m Bare-Earth LiDAR DTM via Scottish Remote Sensing Portal AWS Open Data COGs (EPSG:27700).

    Streams true 32-bit float elevation windows directly from `s3://srsp-open-data`
    (Phases 6->3 50cm COGs prioritized over Phases 2->1 1m COGs), seamlessly compositing
    across OSGB 5km/10km grid boundaries and phase overlaps.
    """
    params = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "res_m": float(res_m),
    }
    if use_cache:
        cached = _load_cache("scotland_dtm", params)
        if cached is not None:
            return cached

    tr = _get_transformer("EPSG:4326", "EPSG:27700")
    cx, cy = tr.transform(float(lon), float(lat))
    res_f = float(res_m)
    min_x = math.floor((cx - half_size_m) / res_f) * res_f
    max_x = math.ceil((cx + half_size_m) / res_f) * res_f
    min_y = math.floor((cy - half_size_m) / res_f) * res_f
    max_y = math.ceil((cy + half_size_m) / res_f) * res_f
    width = max(1, int(round((max_x - min_x) / res_f)))
    height = max(1, int(round((max_y - min_y) / res_f)))
    dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, width, height)
    dst_arr = np.full((height, width), np.nan, dtype=np.float32)

    # Enumerate all OSGB 5km quadrants & 10km squares intersecting [min_x, max_x] x [min_y, max_y]
    xs_5k = list(range(int(math.floor(min_x / 5000.0)) * 5000, int(math.floor(max_x / 5000.0)) * 5000 + 1, 5000))
    ys_5k = list(range(int(math.floor(min_y / 5000.0)) * 5000, int(math.floor(max_y / 5000.0)) * 5000 + 1, 5000))
    tiles_5k: List[str] = []
    tiles_10k: List[str] = []
    for x0 in xs_5k:
        for y0 in ys_5k:
            t5 = _osgb_5km_tile_name(x0 + 2500.0, y0 + 2500.0)
            if t5:
                t5u = t5.upper()
                if t5u not in tiles_5k:
                    tiles_5k.append(t5u)
                t10u = t5u[:4]
                if t10u not in tiles_10k:
                    tiles_10k.append(t10u)

    index = _get_scotland_tile_index()
    used_sources: List[str] = []
    native_res = res_f

    # Composite in priority order: Phases 6->3 (50cm native) then Phases 2->1 (1m native)
    phase_plan: List[Tuple[str, List[str]]] = [
        *[(p, tiles_5k) for p in _SCOTLAND_PHASES_5KM],
        *[(p, tiles_10k) for p in _SCOTLAND_PHASES_10KM],
    ]

    with rasterio.Env(**GDAL_COG_ENV):
        for phase, codes in phase_plan:
            if float(np.mean(np.isfinite(dst_arr))) >= 0.995:
                break
            pmap = index.get(phase, {})
            for code in codes:
                s3_key = pmap.get(code)
                if not s3_key:
                    continue
                cog_url = f"{_SCOTLAND_S3_BASE}/{s3_key}"
                try:
                    with rasterio.open(cog_url) as src:
                        ix0 = max(min_x, float(src.bounds.left))
                        iy0 = max(min_y, float(src.bounds.bottom))
                        ix1 = min(max_x, float(src.bounds.right))
                        iy1 = min(max_y, float(src.bounds.top))
                        if ix1 <= ix0 or iy1 <= iy0:
                            continue
                        win = window_from_bounds(ix0, iy0, ix1, iy1, src.transform)
                        raw = _mask_nodata_float32(src.read(1, window=win, boundless=False), src.nodata)
                        if not np.any(np.isfinite(raw)):
                            continue
                        src_tf = src.window_transform(win)
                        buf = np.full((height, width), np.nan, dtype=np.float32)
                        reproject(
                            source=raw,
                            destination=buf,
                            src_transform=src_tf,
                            src_crs=src.crs or "EPSG:27700",
                            src_nodata=np.nan,
                            dst_transform=dst_tf,
                            dst_crs="EPSG:27700",
                            dst_nodata=np.nan,
                            resampling=Resampling.bilinear,
                        )
                        fill_mask = ~np.isfinite(dst_arr) & np.isfinite(buf)
                        if np.any(fill_mask):
                            dst_arr[fill_mask] = buf[fill_mask]
                            used_sources.append(f"{phase}:{code}")
                            native_res = min(native_res, float(abs(src.res[0])))
                except Exception:
                    continue

    valid_frac = float(np.mean(np.isfinite(dst_arr)))
    if valid_frac < 0.05:
        raise RuntimeError(
            f"Scotland 1m DTM has <5% valid pixels at ({lat:.5f}, {lon:.5f}) [tiles_5k={tiles_5k}, tiles_10k={tiles_10k}]"
        )

    meta = _make_meta(
        crs_str="EPSG:27700",
        transform=dst_tf,
        shape=dst_arr.shape,
        pixel_size_m=res_f,
        source="SCOTLAND_LIDAR_1m",
        center_lat=lat,
        center_lon=lon,
        extra={
            "used_sources": used_sources,
            "native_res_m": native_res,
            "valid_fraction": valid_frac,
        },
    )
    if use_cache:
        _save_cache("scotland_dtm", params, dst_arr, meta)
    return dst_arr, meta
