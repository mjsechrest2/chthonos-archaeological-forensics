"""CHTHONOS v3.8 ("Operation Europe & Levant") new open European DEM/LiDAR connectors.

All live connectors follow the exact ``(dtm_float32, meta_dict)`` contract of
``src.core.connectors``, use strict TLS verification (``verify=True``), zero auth
hacks, ``np.nan`` nodata masking, and disk caching in ``data/raw/cache/``.

Verified live anonymous bare-earth elevation connectors:
- ``fetch_es_cnig_dtm``: Spain CNIG/IGN MDT 5.0 m native float32 via ``application/asc`` (WCS 2.0.1, EPSG:25830, ``Elevacion25830_5``; note ``image/tiff`` silently quantizes to ``int16``)
- ``fetch_pl_gugik_dtm``: Poland GUGiK NMT GRID1 1.0 m native float32 (WCS 2.0.1, EPSG:2180, ``DTM_PL-KRON86-NH_TIFF``)
- ``fetch_it_tinitaly_dtm``: Italy INGV Tinitaly 10.0 m native float32 (WCS 2.0.1, EPSG:32632, ``TINItaly_1_1__tinitaly_dem``)
  — substituted for Sweden Lantmäteriet STAC Höjd v1 (``dtm-cog``), whose STAC catalog/items
  are anonymous (HTTP 200) but whose elevation COG assets require HTTP Basic auth (HTTP 401).

Note on Iceland LMI GeoServer WCS (``https://gis.lmi.is/geoserver/ows``):
  Inspected live; only publishes derived products (``TRI_IslandsDEM``, ``TPI_IslandsDEM``,
  ``islandsdem_hillshade_10m``), not a raw bare-earth elevation DEM.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
from rasterio.enums import Resampling
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.transform import from_origin as transform_from_origin
from rasterio.warp import reproject

from src.core.connectors import (
    _extract_geotiff_bytes,
    _get_session,
    _get_transformer,
    _load_cache,
    _make_meta,
    _mask_nodata_float32,
    _save_cache,
)

# ---------------------------------------------------------------------------
# 1. Spain — CNIG/IGN MDT (WCS 2.0.1, EPSG:25830, 5.0 m native bare-earth)
# ---------------------------------------------------------------------------
ES_CNIG_WCS = "https://servicios.idee.es/wcs-inspire/mdt"
ES_CNIG_COVERAGE = "Elevacion25830_5"  # 5.0 m native bare-earth MDT (mainland Iberia & Balearics)
ES_CNIG_CRS = "EPSG:25830"


def _fetch_wcs201_dtm(
    *,
    cache_prefix: str,
    wcs_url: str,
    coverage_id: str,
    crs_str: str,
    axis_x: str,
    axis_y: str,
    label: str,
    source_name: str,
    theater: str,
    country: str,
    vertical_datum: str,
    license_str: str,
    lat: float,
    lon: float,
    half_size_m: float,
    target_res_m: float,
    use_cache: bool,
    timeout_s: int = 35,
    extra_meta: Dict[str, Any] | None = None,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Shared WCS 2.0.1 GetCoverage fetcher returning ``(float32_ndarray, meta_dict)``."""
    params_key = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "target_res_m": float(target_res_m),
    }
    if use_cache:
        cached = _load_cache(cache_prefix, params_key)
        if cached is not None:
            return cached

    tr = _get_transformer("EPSG:4326", crs_str)
    cx, cy = tr.transform(float(lon), float(lat))
    min_x, max_x = cx - half_size_m, cx + half_size_m
    min_y, max_y = cy - half_size_m, cy + half_size_m

    req_params = [
        ("SERVICE", "WCS"),
        ("VERSION", "2.0.1"),
        ("REQUEST", "GetCoverage"),
        ("COVERAGEID", coverage_id),
        ("FORMAT", "image/tiff"),
        ("SUBSET", f"{axis_x}({min_x:.2f},{max_x:.2f})"),
        ("SUBSET", f"{axis_y}({min_y:.2f},{max_y:.2f})"),
    ]
    sess = _get_session()
    resp = sess.get(wcs_url, params=req_params, timeout=timeout_s, verify=True)
    if resp.status_code != 200:
        raise RuntimeError(f"{label} WCS HTTP {resp.status_code}: {resp.text[:250]}")

    tif_bytes = _extract_geotiff_bytes(resp, label)
    with MemoryFile(tif_bytes) as mem:
        with mem.open() as ds:
            src_arr = _mask_nodata_float32(ds.read(1), ds.nodata)
            src_tf = ds.transform
            src_crs = ds.crs if ds.crs else crs_str
            native_res = float(abs(src_tf.a))
            src_dtype = str(ds.dtypes[0])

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
            dst_crs=crs_str,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )
        arr, tf, pix_m = dst_arr, dst_tf, float(target_res_m)
    else:
        arr, tf, pix_m = src_arr, src_tf, native_res

    if int(np.isfinite(arr).sum()) == 0:
        raise RuntimeError(f"{label} WCS returned all-nodata at ({lat}, {lon})")

    meta_extra: Dict[str, Any] = {
        "theater": theater,
        "country": country,
        "vertical_datum": vertical_datum,
        "native_res_m": native_res,
        "native_dtype": src_dtype,
        "coverage_id": coverage_id,
        "wcs_url": wcs_url,
        "license": license_str,
    }
    if extra_meta:
        meta_extra.update(extra_meta)

    meta = _make_meta(
        crs_str=crs_str,
        transform=tf,
        shape=arr.shape,
        pixel_size_m=pix_m,
        source=source_name,
        center_lat=lat,
        center_lon=lon,
        extra=meta_extra,
    )
    if use_cache:
        _save_cache(cache_prefix, params_key, arr, meta)
    return arr, meta


def _parse_wcs_asc_multipart(text: str, label: str) -> Tuple[np.ndarray, Any, float]:
    """Parse an OGC WCS 2.0.1 multipart ``application/asc`` (Esri AAIGrid) response.

    Returns ``(float32_array, affine_transform, cellsize_m)`` with ``NODATA_value``
    masked to ``np.nan``. Preserves full millimeter-precision floating-point values
    that MapServer's ``image/tiff`` format silently truncates to ``int16``.
    """
    asc_body: str | None = None
    for part in text.split("--wcs"):
        idx = part.find("ncols")
        if idx != -1:
            asc_body = part[idx:]
            break
    if asc_body is None:
        # Handle non-multipart direct ASCII response gracefully
        idx = text.find("ncols")
        if idx != -1:
            asc_body = text[idx:]
    if asc_body is None:
        raise RuntimeError(f"{label} WCS application/asc response missing AAIGrid header")

    lines = [ln.strip() for ln in asc_body.splitlines() if ln.strip() and ln.strip() != "--"]
    header: Dict[str, float] = {}
    data_start = 0
    for i, ln in enumerate(lines):
        tokens = ln.split()
        key = tokens[0].lower()
        if key in ("ncols", "nrows", "xllcorner", "yllcorner", "xllcenter", "yllcenter", "cellsize", "nodata_value") and len(tokens) >= 2:
            header[key] = float(tokens[1])
            data_start = i + 1
        else:
            break

    ncols = int(round(header["ncols"]))
    nrows = int(round(header["nrows"]))
    cellsize = float(header["cellsize"])
    if "xllcorner" in header and "yllcorner" in header:
        west = header["xllcorner"]
        north = header["yllcorner"] + nrows * cellsize
    else:
        west = header["xllcenter"] - 0.5 * cellsize
        north = header["yllcenter"] + (nrows - 0.5) * cellsize

    raw_vals: list[float] = []
    for ln in lines[data_start:]:
        if ln.startswith("--"):
            break
        raw_vals.extend(float(v) for v in ln.split())
    expected = nrows * ncols
    if len(raw_vals) != expected:
        raise RuntimeError(f"{label} AAIGrid size mismatch: expected {expected} values, got {len(raw_vals)}")

    arr = np.asarray(raw_vals, dtype=np.float32).reshape((nrows, ncols))
    nodata = header.get("nodata_value")
    if nodata is not None:
        arr = _mask_nodata_float32(arr, nodata)
    tf = transform_from_origin(west, north, cellsize, cellsize)
    return arr, tf, cellsize


def fetch_es_cnig_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    target_res_m: float = 2.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch bare-earth MDT from Spain CNIG/IGN WCS 2.0.1 (``Elevacion25830_5``).

    Native resolution is ``5.0 m`` in ``EPSG:25830`` (ETRS89 / UTM zone 30N), covering
    mainland Spain and the Balearic Islands.

    Requests ``FORMAT=application/asc`` (Esri AAIGrid) instead of ``image/tiff`` because
    the upstream IDEE MapServer silently encodes ``image/tiff`` as ``GEOTIFFINT16``
    (1 m integer quantization), whereas ``application/asc`` returns full millimeter-precision
    (0.001 m) floating-point elevations from the identical live anonymous endpoint.
    Note: ``Elevacion25830_2`` (MDT02 2 m) returns HTTP 404 on both ``wcs-inspire/mdt``
    and ``wcs-inspire/mdt02``; see ``data/processed/v40_spain_mdt_probe.json``.
    Resamples cleanly with bilinear interpolation when ``target_res_m != 5.0``.
    """
    cache_prefix = "es_cnig_dtm_f32"
    params_key = {
        "lat": round(float(lat), 6),
        "lon": round(float(lon), 6),
        "half_size_m": float(half_size_m),
        "target_res_m": float(target_res_m),
        "format": "application/asc",
    }
    if use_cache:
        cached = _load_cache(cache_prefix, params_key)
        if cached is not None:
            return cached

    tr = _get_transformer("EPSG:4326", ES_CNIG_CRS)
    cx, cy = tr.transform(float(lon), float(lat))
    min_x, max_x = cx - half_size_m, cx + half_size_m
    min_y, max_y = cy - half_size_m, cy + half_size_m

    req_params = [
        ("SERVICE", "WCS"),
        ("VERSION", "2.0.1"),
        ("REQUEST", "GetCoverage"),
        ("COVERAGEID", ES_CNIG_COVERAGE),
        ("FORMAT", "application/asc"),
        ("SUBSET", f"x({min_x:.2f},{max_x:.2f})"),
        ("SUBSET", f"y({min_y:.2f},{max_y:.2f})"),
    ]
    sess = _get_session()
    resp = sess.get(ES_CNIG_WCS, params=req_params, timeout=35, verify=True)
    if resp.status_code != 200:
        raise RuntimeError(f"Spain_CNIG_IGN_MDT5 WCS HTTP {resp.status_code}: {resp.text[:250]}")

    src_arr, src_tf, native_res = _parse_wcs_asc_multipart(resp.text, "Spain_CNIG_IGN_MDT5")

    if abs(target_res_m - native_res) > 1e-3:
        out_w = max(16, int(round((2.0 * half_size_m) / target_res_m)))
        out_h = max(16, int(round((2.0 * half_size_m) / target_res_m)))
        dst_tf = transform_from_bounds(min_x, min_y, max_x, max_y, out_w, out_h)
        dst_arr = np.full((out_h, out_w), np.nan, dtype=np.float32)
        reproject(
            source=src_arr,
            destination=dst_arr,
            src_transform=src_tf,
            src_crs=ES_CNIG_CRS,
            src_nodata=np.nan,
            dst_transform=dst_tf,
            dst_crs=ES_CNIG_CRS,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )
        arr, tf, pix_m = dst_arr, dst_tf, float(target_res_m)
    else:
        arr, tf, pix_m = src_arr, src_tf, native_res

    if int(np.isfinite(arr).sum()) == 0:
        raise RuntimeError(f"Spain_CNIG_IGN_MDT5 WCS returned all-nodata at ({lat}, {lon})")

    meta = _make_meta(
        crs_str=ES_CNIG_CRS,
        transform=tf,
        shape=arr.shape,
        pixel_size_m=pix_m,
        source=f"CNIG_IGN_{ES_CNIG_COVERAGE}_ASC_F32",
        center_lat=lat,
        center_lon=lon,
        extra={
            "theater": "SPAIN_CNIG_MDT_5M",
            "country": "Spain",
            "vertical_datum": "Alicante (EVRS/RETE)",
            "native_res_m": native_res,
            "native_dtype": "float32_ascii_grid",
            "wcs_format": "application/asc",
            "coverage_id": ES_CNIG_COVERAGE,
            "wcs_url": ES_CNIG_WCS,
            "license": "CC-BY-4.0 (CNIG / IGN Spain)",
            "axis_labels": "x y",
        },
    )
    if use_cache:
        _save_cache(cache_prefix, params_key, arr, meta)
    return arr, meta


# ---------------------------------------------------------------------------
# 2. Poland — GUGiK NMT GRID1 (WCS 2.0.1, EPSG:2180, 1.0 m native float32)
# ---------------------------------------------------------------------------
PL_GUGIK_WCS = "https://mapy.geoportal.gov.pl/wss/service/PZGIK/NMT/GRID1/WCS/DigitalTerrainModelFormatTIFF"
PL_GUGIK_COVERAGE = "DTM_PL-KRON86-NH_TIFF"
PL_GUGIK_CRS = "EPSG:2180"


def fetch_pl_gugik_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    target_res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch 1.0 m native bare-earth LiDAR DTM from Poland GUGiK NMT GRID1 WCS 2.0.1.

    Uses ``DTM_PL-KRON86-NH_TIFF`` in ``EPSG:2180`` (ETRF2000-PL / CS92).
    Note: ``DescribeCoverage`` advertises envelope ``axisLabels="y x"`` (Northing, Easting)
    but WCS 2.0.1 ``SUBSET`` accepts ``x(easting_min,easting_max)`` and ``y(northing_min,northing_max)``.
    """
    return _fetch_wcs201_dtm(
        cache_prefix="pl_gugik_dtm",
        wcs_url=PL_GUGIK_WCS,
        coverage_id=PL_GUGIK_COVERAGE,
        crs_str=PL_GUGIK_CRS,
        axis_x="x",
        axis_y="y",
        label="Poland_GUGiK_NMT_GRID1",
        source_name=f"GUGiK_{PL_GUGIK_COVERAGE}",
        theater="POLAND_GUGIK_NMT_1M",
        country="Poland",
        vertical_datum="PL-KRON86-NH",
        license_str="Open Data (GUGiK Geoportal Poland)",
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        target_res_m=target_res_m,
        use_cache=use_cache,
        timeout_s=45,
        extra_meta={"axis_labels": "x y (envelope y x)"},
    )


# ---------------------------------------------------------------------------
# 3. Italy — INGV Tinitaly 10 m DEM (WCS 2.0.1, EPSG:32632, float32)
#    (Anonymous bare-earth substitute for auth-gated Sweden Lantmäteriet STAC)
# ---------------------------------------------------------------------------
IT_TINITALY_WCS = "https://tinitaly.pi.ingv.it/TINItaly_1_1/wcs"
IT_TINITALY_COVERAGE = "TINItaly_1_1__tinitaly_dem"
IT_TINITALY_CRS = "EPSG:32632"


def fetch_it_tinitaly_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    target_res_m: float = 10.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Fetch 10.0 m native bare-earth DEM from Italy INGV Tinitaly v1.1 WCS 2.0.1.

    Uses ``TINItaly_1_1__tinitaly_dem`` in ``EPSG:32632`` (WGS 84 / UTM zone 32N)
    with ``nodata=-9999.0`` masked to ``np.nan``. Covers all of Italy (including
    Sicily and Sardinia). Note: ``SUBSET`` axes are ``E`` and ``N``.
    """
    return _fetch_wcs201_dtm(
        cache_prefix="it_tinitaly_dtm",
        wcs_url=IT_TINITALY_WCS,
        coverage_id=IT_TINITALY_COVERAGE,
        crs_str=IT_TINITALY_CRS,
        axis_x="E",
        axis_y="N",
        label="Italy_INGV_Tinitaly_10m",
        source_name=f"INGV_{IT_TINITALY_COVERAGE}",
        theater="ITALY_INGV_TINITALY_10M",
        country="Italy",
        vertical_datum="EGM96 / IGM",
        license_str="CC-BY-4.0 (INGV Tinitaly v1.1)",
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        target_res_m=target_res_m,
        use_cache=use_cache,
        extra_meta={"axis_labels": "E N"},
    )


# ---------------------------------------------------------------------------
# 4. Sweden — Lantmäteriet STAC Höjd v1 (auth check / documentation only)
# ---------------------------------------------------------------------------
SE_STAC_BASE = "https://api.lantmateriet.se/stac-hojd/v1"
SE_STAC_DTM_ITEMS = f"{SE_STAC_BASE}/collections/dtm-cog/items"


def probe_se_lantmateriet_stac_auth(
    lat: float = 59.8975,
    lon: float = 17.6335,
    timeout_s: int = 20,
) -> Dict[str, Any]:
    """Check anonymous access status for Sweden Lantmäteriet STAC Höjd v1 ``dtm-cog``.

    Does NOT bypass or spoof authentication. Returns structured diagnostics showing
    that STAC catalog/items are public (HTTP 200) while COG raster downloads require
    HTTP Basic auth (HTTP 401).
    """
    sess = _get_session()
    bbox = f"{lon - 0.03:.5f},{lat - 0.02:.5f},{lon + 0.03:.5f},{lat + 0.02:.5f}"
    r_items = sess.get(SE_STAC_DTM_ITEMS, params={"bbox": bbox, "limit": 1}, timeout=timeout_s, verify=True)
    result: Dict[str, Any] = {
        "endpoint": SE_STAC_DTM_ITEMS,
        "ssl_verified": True,
        "stac_items_status": r_items.status_code,
        "auth_required_for_cog": None,
    }
    if r_items.status_code == 200:
        feats = r_items.json().get("features", [])
        if feats:
            data_asset = feats[0].get("assets", {}).get("data", {})
            href = data_asset.get("href")
            result["sample_item_id"] = feats[0].get("id")
            result["sample_cog_href"] = href
            if href:
                r_head = sess.head(href, timeout=timeout_s, verify=True, allow_redirects=True)
                result["cog_head_status"] = r_head.status_code
                result["www_authenticate"] = r_head.headers.get("WWW-Authenticate")
                result["auth_required_for_cog"] = r_head.status_code in (401, 403)
    return result


def fetch_se_lantmateriet_dtm(
    lat: float,
    lon: float,
    half_size_m: float = 300.0,
    target_res_m: float = 1.0,
    use_cache: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Unavailable anonymously: Sweden Lantmäteriet STAC ``dtm-cog`` assets return HTTP 401.

    Raises ``PermissionError`` explaining the verified upstream auth requirement and
    directing callers to anonymous European substitutes (e.g. ``fetch_it_tinitaly_dtm``
    for Italy, or ``fetch_no_hoydedata_dtm`` in ``connectors_v34`` for Scandinavia).
    """
    raise PermissionError(
        "Sweden Lantmäteriet STAC Höjd v1 (dtm-cog) STAC metadata is public (HTTP 200), "
        "but elevation COG asset downloads (dl1.lantmateriet.se) return HTTP 401 "
        'Authorization Required (WWW-Authenticate: Basic realm="Authorization Server"). '
        "Use an anonymous connector such as fetch_it_tinitaly_dtm (Italy) or "
        "fetch_no_hoydedata_dtm (Norway) instead."
    )


__all__ = [
    "fetch_es_cnig_dtm",
    "fetch_pl_gugik_dtm",
    "fetch_it_tinitaly_dtm",
    "fetch_se_lantmateriet_dtm",
    "probe_se_lantmateriet_stac_auth",
]
