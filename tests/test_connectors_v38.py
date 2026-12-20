"""Live verification tests for CHTHONOS v3.8 European DEM/LiDAR connectors."""

from __future__ import annotations

import numpy as np
import pytest

from src.core.connectors_v38 import (
    fetch_es_cnig_dtm,
    fetch_it_tinitaly_dtm,
    fetch_pl_gugik_dtm,
    fetch_se_lantmateriet_dtm,
    probe_se_lantmateriet_stac_auth,
)


def _assert_dtm_contract(arr: np.ndarray, meta: dict, expected_crs: str) -> None:
    assert isinstance(arr, np.ndarray)
    assert arr.ndim == 2
    assert arr.dtype == np.float32
    assert arr.shape[0] >= 16 and arr.shape[1] >= 16
    finite_frac = float(np.isfinite(arr).mean())
    assert finite_frac > 0.90, f"Expected >90% finite pixels, got {finite_frac:.3f}"
    assert meta["crs"] == expected_crs
    for key in (
        "transform",
        "transform_tuple",
        "pixel_size_m",
        "bbox_wgs84",
        "bbox_native",
        "center_lat",
        "center_lon",
        "source",
        "shape",
    ):
        assert key in meta, f"Missing metadata key: {key}"
    assert meta["shape"] == list(arr.shape)


def test_es_cnig_dtm_numantia_live() -> None:
    """Spain CNIG/IGN MDT 5 m native float32 (via application/asc) over Numantia."""
    # Native 5.0 m check: proves upstream delivers true sub-meter floating-point values
    # rather than int16 1 m integer quantization (which image/tiff silently returns).
    arr_nat, meta_nat = fetch_es_cnig_dtm(
        lat=41.8097, lon=-2.4442, half_size_m=300.0, target_res_m=5.0, use_cache=True
    )
    _assert_dtm_contract(arr_nat, meta_nat, "EPSG:25830")
    assert meta_nat["native_res_m"] == pytest.approx(5.0, abs=1e-3)
    assert meta_nat["coverage_id"] == "Elevacion25830_5"
    assert meta_nat["native_dtype"] == "float32_ascii_grid"
    assert meta_nat["wcs_format"] == "application/asc"
    finite_nat = arr_nat[np.isfinite(arr_nat)]
    frac_nonzero_pct = 100.0 * float(np.mean(np.abs(finite_nat - np.round(finite_nat)) > 1e-4))
    assert frac_nonzero_pct > 80.0, (
        f"Expected >80% fractional sub-meter elevations at native 5m, got {frac_nonzero_pct:.1f}%"
    )
    assert len(np.unique(finite_nat)) > 1000, "Expected rich continuous elevation precision"

    # Resampled 2.0 m check
    arr, meta = fetch_es_cnig_dtm(
        lat=41.8097, lon=-2.4442, half_size_m=300.0, target_res_m=2.0, use_cache=True
    )
    _assert_dtm_contract(arr, meta, "EPSG:25830")
    assert arr.shape == (300, 300)
    assert meta["pixel_size_m"] == pytest.approx(2.0, abs=1e-3)
    assert meta["native_res_m"] == pytest.approx(5.0, abs=1e-3)
    assert meta["coverage_id"] == "Elevacion25830_5"
    assert meta["native_dtype"] == "float32_ascii_grid"
    mean_elev = float(np.nanmean(arr))
    assert 980.0 < mean_elev < 1120.0, f"Unexpected Numantia elevation: {mean_elev}"

    # Verify disk cache hit matches identically
    arr2, meta2 = fetch_es_cnig_dtm(
        lat=41.8097, lon=-2.4442, half_size_m=300.0, target_res_m=2.0, use_cache=True
    )
    assert meta2["source"] == meta["source"]
    np.testing.assert_allclose(arr, arr2, equal_nan=True)


def test_pl_gugik_dtm_biskupin_live() -> None:
    """Poland GUGiK NMT GRID1 1.0 m native float32 LiDAR DTM over Biskupin."""
    arr, meta = fetch_pl_gugik_dtm(
        lat=52.7897, lon=17.7436, half_size_m=300.0, target_res_m=1.0, use_cache=True
    )
    _assert_dtm_contract(arr, meta, "EPSG:2180")
    assert arr.shape == (600, 600)
    assert meta["pixel_size_m"] == pytest.approx(1.0, abs=1e-3)
    assert meta["native_res_m"] == pytest.approx(1.0, abs=1e-3)
    assert meta["coverage_id"] == "DTM_PL-KRON86-NH_TIFF"
    mean_elev = float(np.nanmean(arr))
    assert 70.0 < mean_elev < 100.0, f"Unexpected Biskupin elevation: {mean_elev}"

    arr2, _ = fetch_pl_gugik_dtm(
        lat=52.7897, lon=17.7436, half_size_m=300.0, target_res_m=1.0, use_cache=True
    )
    np.testing.assert_allclose(arr, arr2, equal_nan=True)


def test_it_tinitaly_dtm_pompeii_live() -> None:
    """Italy INGV Tinitaly 10.0 m native float32 bare-earth DEM over Pompeii."""
    arr, meta = fetch_it_tinitaly_dtm(
        lat=40.7494, lon=14.4848, half_size_m=300.0, target_res_m=10.0, use_cache=True
    )
    _assert_dtm_contract(arr, meta, "EPSG:32632")
    assert arr.shape == (60, 60)
    assert meta["pixel_size_m"] == pytest.approx(10.0, abs=1e-3)
    assert meta["native_res_m"] == pytest.approx(10.0, abs=1e-3)
    assert meta["coverage_id"] == "TINItaly_1_1__tinitaly_dem"
    mean_elev = float(np.nanmean(arr))
    assert 5.0 < mean_elev < 80.0, f"Unexpected Pompeii elevation: {mean_elev}"

    arr2, _ = fetch_it_tinitaly_dtm(
        lat=40.7494, lon=14.4848, half_size_m=300.0, target_res_m=10.0, use_cache=True
    )
    np.testing.assert_allclose(arr, arr2, equal_nan=True)


def test_se_lantmateriet_auth_required_documented() -> None:
    """Sweden Lantmäteriet STAC catalog is public (200), COG assets require auth (401)."""
    diag = probe_se_lantmateriet_stac_auth(lat=59.8975, lon=17.6335)
    assert diag["stac_items_status"] == 200
    assert diag["cog_head_status"] == 401
    assert diag["auth_required_for_cog"] is True

    with pytest.raises(PermissionError, match="401"):
        fetch_se_lantmateriet_dtm(lat=59.8975, lon=17.6335)
