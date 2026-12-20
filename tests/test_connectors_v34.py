"""Live integration tests for CHTHONOS v3.4 new open bare-earth LiDAR connectors."""

from __future__ import annotations

import numpy as np

from src.core.connectors_v34 import (
    fetch_at_tirol_dtm,
    fetch_ca_hrdem_dtm,
    fetch_no_hoydedata_dtm,
    fetch_nz_linz_dtm,
)

REQUIRED_META_KEYS = {
    "crs",
    "transform",
    "transform_tuple",
    "pixel_size_m",
    "bbox_wgs84",
    "bbox_native",
    "center_lat",
    "center_lon",
    "source",
    "shape",
}


def _assert_contract(dtm: np.ndarray, meta: dict, min_med: float, max_med: float) -> None:
    assert isinstance(dtm, np.ndarray)
    assert dtm.dtype == np.float32
    assert dtm.ndim == 2
    assert REQUIRED_META_KEYS.issubset(meta.keys())
    assert list(dtm.shape) == meta["shape"]
    valid = np.isfinite(dtm)
    assert float(valid.mean()) > 0.90, f"Too many nodata pixels: valid={valid.mean():.3f}"
    med = float(np.nanmedian(dtm))
    assert min_med <= med <= max_med, f"Median elevation {med:.2f}m outside [{min_med}, {max_med}]"


def test_fetch_no_hoydedata_dtm_borre() -> None:
    # Borre burial mounds, Vestfold, Norway
    dtm, meta = fetch_no_hoydedata_dtm(59.3830, 10.4690, half_size_m=150.0, target_res_m=1.0)
    _assert_contract(dtm, meta, 2.0, 60.0)
    assert meta["theater"] == "NORWAY_HOYDEDATA_1M"
    assert meta["crs"] == "EPSG:25833"


def test_fetch_at_tirol_dtm_innsbruck() -> None:
    # Innsbruck Inn Valley, Tirol, Austria (native 0.5 m DGM Coverage7)
    dtm, meta = fetch_at_tirol_dtm(47.2690, 11.4040, half_size_m=100.0, target_res_m=0.5)
    _assert_contract(dtm, meta, 500.0, 700.0)
    assert meta["theater"] == "AUSTRIA_TIROL_DGM_0.5M"
    assert meta["crs"] == "EPSG:31254"
    assert abs(meta["pixel_size_m"] - 0.5) < 0.05


def test_fetch_ca_hrdem_dtm_ottawa() -> None:
    # Ottawa Valley, Ontario, Canada (NRCan HRDEM 1.0 m COG)
    dtm, meta = fetch_ca_hrdem_dtm(45.4200, -75.7000, half_size_m=150.0, target_res_m=1.0)
    _assert_contract(dtm, meta, 40.0, 120.0)
    assert meta["theater"] == "CANADA_HRDEM_1M"
    assert meta["crs"] == "EPSG:3979"


def test_fetch_nz_linz_dtm_auckland() -> None:
    # One Tree Hill / Maungakiekie area, Auckland, New Zealand (LINZ 1.0 m DEM COG)
    col_url = (
        "https://nz-elevation.s3-ap-southeast-2.amazonaws.com/"
        "auckland/auckland-north_2016-2018/dem_1m/2193/collection.json"
    )
    dtm, meta = fetch_nz_linz_dtm(
        -36.9000,
        174.7830,
        half_size_m=150.0,
        target_res_m=1.0,
        collection_url=col_url,
    )
    _assert_contract(dtm, meta, 0.0, 200.0)
    assert meta["theater"] == "NZ_LINZ_DEM_1M"
    assert meta["crs"] == "EPSG:2193"


if __name__ == "__main__":
    for fn in (
        test_fetch_no_hoydedata_dtm_borre,
        test_fetch_at_tirol_dtm_innsbruck,
        test_fetch_ca_hrdem_dtm_ottawa,
        test_fetch_nz_linz_dtm_auckland,
    ):
        print(f"Running {fn.__name__}...", end=" ", flush=True)
        fn()
        print("PASS")
