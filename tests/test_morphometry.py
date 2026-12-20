"""Unit and real-patch tests for src.core.morphometry."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.morphometry import (
    check_elongation_flag,
    measure_lidar_footprint,
    measure_optical_footprint,
)

PATCH_DIR = PROJECT_ROOT / "data" / "processed" / "patches"


def test_lidar_synthetic_gaussian_mound():
    """Synthetic Gaussian mound with known 2-sigma footprint & +1.20 m relief."""
    rng = np.random.default_rng(42)
    h, w = 160, 160
    px_m = 1.0
    yy, xx = np.mgrid[0:h, 0:w]
    cy, cx = 80.0, 80.0
    sigma_m = 10.0  # Gaussian mound
    noise = rng.normal(0.0, 0.04, size=(h, w))  # 4 cm background noise
    amp_m = 1.20  # +120 cm peak relief
    mound = amp_m * np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2.0 * (sigma_m / px_m) ** 2))
    slrm = mound + noise

    # Expected footprint radius where A * exp(-r^2/(2*sigma^2)) = 1.5 * noise_sigma
    r_expected_m = sigma_m * np.sqrt(2.0 * np.log(amp_m / (1.5 * 0.04)))
    d_expected_m = 2.0 * r_expected_m

    res = measure_lidar_footprint(slrm, pixel_size_m=px_m, center_rc=(cy, cx), polarity="positive", z_thresh=1.5)
    assert res["found"] is True
    assert res["polarity_used"] == "positive"
    assert abs(res["equivalent_diameter_m"] - d_expected_m) / d_expected_m <= 0.20
    assert abs(res["length_m"] - d_expected_m) / d_expected_m <= 0.20
    assert abs(res["width_m"] - d_expected_m) / d_expected_m <= 0.20
    assert 0.85 <= res["aspect_ratio"] <= 1.25
    assert res["solidity"] >= 0.88
    assert abs(res["peak_relief_cm"] - 120.0) <= 20.0


def test_lidar_synthetic_elliptical_wall():
    """Synthetic filled/raised elliptical wall earthwork (60m x 30m, 30 deg rotation)."""
    h, w = 180, 180
    px_m = 0.5
    yy, xx = np.mgrid[0:h, 0:w]
    cy, cx = 90.0, 90.0
    a_m, b_m = 20.0, 10.0  # 40m x 20m full axes (aspect ratio 2.0)
    theta = np.deg2rad(30.0)
    dx = (xx - cx) * px_m
    dy = (yy - cy) * px_m
    xr = dx * np.cos(theta) + dy * np.sin(theta)
    yr = -dx * np.sin(theta) + dy * np.cos(theta)

    slrm = np.zeros((h, w), dtype=np.float64)
    inside = (xr / a_m) ** 2 + (yr / b_m) ** 2 <= 1.0
    slrm[inside] = 0.85
    # Add subtle background noise so MAD is well-behaved
    rng = np.random.default_rng(7)
    slrm += rng.normal(0.0, 0.03, size=(h, w))

    res = measure_lidar_footprint(slrm, pixel_size_m=px_m, center_rc=(cy, cx), polarity="positive", z_thresh=1.5)
    assert res["found"] is True
    assert abs(res["length_m"] - 2.0 * a_m) / (2.0 * a_m) <= 0.20
    assert abs(res["width_m"] - 2.0 * b_m) / (2.0 * b_m) <= 0.20
    assert abs(res["aspect_ratio"] - 2.0) / 2.0 <= 0.20
    expected_area = np.pi * a_m * b_m
    assert abs(res["area_m2"] - expected_area) / expected_area <= 0.20
    assert res["solidity"] >= 0.90
    assert abs(res["orientation_deg"] - 30.0) <= 10.0
    assert abs(res["peak_relief_cm"] - 85.0) <= 20.0


def test_lidar_negative_and_auto_polarity():
    """Verify negative polarity (ditch/pit) and auto polarity detection."""
    rng = np.random.default_rng(11)
    h, w = 120, 120
    yy, xx = np.mgrid[0:h, 0:w]
    pit = -0.9 * np.exp(-((yy - 60.0) ** 2 + (xx - 60.0) ** 2) / (2.0 * 7.0 ** 2))
    slrm = pit + rng.normal(0.0, 0.03, size=(h, w))

    res_neg = measure_lidar_footprint(slrm, pixel_size_m=1.0, center_rc=(60, 60), polarity="negative", z_thresh=1.5)
    res_auto = measure_lidar_footprint(slrm, pixel_size_m=1.0, center_rc=(60, 60), polarity="auto", z_thresh=1.5)
    assert res_neg["found"] is True
    assert res_auto["found"] is True
    assert res_auto["polarity_used"] == "negative"
    assert abs(res_neg["peak_relief_cm"] - 90.0) <= 20.0
    assert res_auto["area_m2"] == res_neg["area_m2"]


def test_optical_synthetic_elliptical_wall():
    """Synthetic bright elliptical stone wall in RGB imagery."""
    rng = np.random.default_rng(123)
    h, w = 200, 200
    px_m = 0.5
    yy, xx = np.mgrid[0:h, 0:w]
    cy, cx = 100.0, 100.0
    a_m, b_m = 18.0, 10.0  # 36m x 20m
    dx = (xx - cx) * px_m
    dy = (yy - cy) * px_m
    ellipse = (dx / a_m) ** 2 + (dy / b_m) ** 2 <= 1.0

    rgb = np.full((h, w, 3), 90.0, dtype=np.float64) + rng.normal(0.0, 5.0, size=(h, w, 3))
    rgb[ellipse] += 65.0
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)

    res = measure_optical_footprint(rgb, pixel_size_m=px_m, center_rc=(cy, cx), mode="auto")
    assert res["found"] is True
    assert res["mode_used"] == "bright"
    assert abs(res["length_m"] - 2.0 * a_m) / (2.0 * a_m) <= 0.20
    assert abs(res["width_m"] - 2.0 * b_m) / (2.0 * b_m) <= 0.20
    assert abs(res["aspect_ratio"] - (a_m / b_m)) / (a_m / b_m) <= 0.20
    expected_area = np.pi * a_m * b_m
    assert abs(res["area_m2"] - expected_area) / expected_area <= 0.20
    assert res["solidity"] >= 0.90


def test_real_patch_cht_uk_034():
    """Real EA 1m bare-earth LiDAR + optical patch: CHT-UK-034."""
    p = PATCH_DIR / "CHT-UK-034.npz"
    assert p.exists(), f"Missing real patch {p}"
    d = np.load(p, allow_pickle=True)
    meta = json.loads(str(d["meta"]))
    px_m = float(meta["pixel_size_m"])
    opt_px_m = float(meta["optical_pixel_size_m"])

    lidar_res = measure_lidar_footprint(d["slrm"], pixel_size_m=px_m, polarity="positive", z_thresh=1.5)
    assert lidar_res["found"] is True
    assert 5.0 <= lidar_res["equivalent_diameter_m"] <= 120.0
    assert lidar_res["length_m"] >= lidar_res["width_m"] > 0.0
    assert lidar_res["area_m2"] > 0.0
    assert 0.0 < lidar_res["solidity"] <= 1.0
    assert lidar_res["peak_relief_cm"] >= 10.0

    opt_res = measure_optical_footprint(d["optical_rgb"], pixel_size_m=opt_px_m, mode="auto")
    assert opt_res["found"] is True
    assert opt_res["length_m"] >= opt_res["width_m"] > 0.0
    assert opt_res["area_m2"] > 0.0
    assert 0.0 < opt_res["solidity"] <= 1.0


def test_real_patch_cht_mena_1001():
    """Real high-res arid MENA optical patch: CHT-MENA-1001."""
    p = PATCH_DIR / "CHT-MENA-1001.npz"
    assert p.exists(), f"Missing real patch {p}"
    d = np.load(p, allow_pickle=True)
    opt_px_m = float(d["optical_pixel_size_m"])

    res = measure_optical_footprint(d["optical_rgb"], pixel_size_m=opt_px_m, mode="auto")
    assert res["found"] is True
    assert res["length_m"] >= res["width_m"] > 0.0
    assert res["equivalent_diameter_m"] > 0.0
    assert res["aspect_ratio"] >= 1.0
    assert res["area_m2"] > 0.0
    assert 0.0 < res["solidity"] <= 1.0


def test_edge_cases():
    """Flat array returns found=False; invalid args raise ValueError."""
    flat = np.full((32, 32), 5.0, dtype=np.float64)
    r_l = measure_lidar_footprint(flat, pixel_size_m=1.0)
    assert r_l["found"] is False and r_l["area_m2"] == 0.0

    flat_rgb = np.full((32, 32, 3), 128, dtype=np.uint8)
    r_o = measure_optical_footprint(flat_rgb, pixel_size_m=0.5)
    assert r_o["found"] is False and r_o["area_m2"] == 0.0

    with pytest.raises(ValueError):
        measure_lidar_footprint(flat, pixel_size_m=0.0)
    with pytest.raises(ValueError):
        measure_lidar_footprint(flat, pixel_size_m=1.0, polarity="invalid")
    with pytest.raises(ValueError):
        measure_optical_footprint(flat_rgb, pixel_size_m=0.5, mode="invalid")


def test_check_elongation_flag():
    """Elongated non-linear features are flagged; linear morphologies are exempted."""
    compact = check_elongation_flag(1.8, morphology="barrow_mound")
    assert compact["flagged"] is False
    assert compact["exempt"] is False

    boundary = check_elongation_flag(3.5, morphology="enclosure")
    assert boundary["flagged"] is False

    elongated = check_elongation_flag(4.2, morphology="enclosure")
    assert elongated["flagged"] is True
    assert elongated["exempt"] is False
    assert "stream" in elongated["reason"].lower()

    recti = check_elongation_flag(4.13, morphology="rectilinear_enclosure")
    assert recti["flagged"] is True
    assert recti["exempt"] is False

    for morph in ("desert_kite", "stone_wall", "funerary_avenue", "linear_bank", "post_alignment"):
        exempt = check_elongation_flag(5.0, morphology=morph)
        assert exempt["flagged"] is False
        assert exempt["exempt"] is True

    custom_thresh = check_elongation_flag(2.8, morphology="mound", max_aspect_ratio=2.5)
    assert custom_thresh["flagged"] is True
