"""Live end-to-end integration test suite for CHTHONOS Core Engine (100% real open data)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.connectors import (
    fetch_uk_ea_dtm,
    fetch_nl_ahn4_dtm,
    fetch_ch_alti3d_dtm,
    fetch_ch_swissimage,
    fetch_us_3dep_dtm,
    fetch_de_nrw_dtm,
    fetch_be_flanders_dtm,
    fetch_wales_dtm,
    fetch_ee_maaamet_dtm,
    fetch_esri_imagery,
    fetch_sentinel2_cropmark,
    fetch_sentinel1_sar,
    pixel_to_wgs84,
    wgs84_to_pixel,
)
from src.core.lidar_viz import (
    compute_slrm,
    compute_multi_slrm,
    compute_svf,
    compute_openness,
    compute_vat_rgb,
    extract_profiles,
)
from src.core.detectors import (
    detect_lidar_structures,
    detect_rectilinear_earthworks_v2,
    detect_arid_optical_structures,
)
from src.core.bayesian_fusion import (
    score_candidate,
    load_frozen_gates,
    apply_platt_calibration,
    extract_s2_features_at_point,
)
from src.core.registry_vetting import (
    vet_candidate_registries,
    query_nhle,
    query_nrhp,
    query_wikidata_archaeology,
    query_osm_overpass,
)


def _check(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(f"FAILED: {msg}")


def test_uk_ea_dtm_and_lidar_pipeline() -> dict:
    t0 = time.time()
    # Stonehenge & Cursus Barrows, Wiltshire, England
    lat, lon = 51.1789, -1.8262
    dtm, meta = fetch_uk_ea_dtm(lat, lon, half_size_m=400, res_m=1.0)
    dt_fetch = time.time() - t0

    _check(dtm.ndim == 2 and dtm.shape[0] >= 750 and dtm.shape[1] >= 750, f"UK EA shape {dtm.shape}")
    _check(meta["crs"] == "EPSG:27700", f"UK CRS {meta['crs']}")
    _check(np.mean(np.isfinite(dtm)) > 0.90, "UK EA valid fraction > 0.90")
    _check(50.0 < float(np.nanmedian(dtm)) < 150.0, f"UK elevation plausible: {np.nanmedian(dtm)}")

    # Roundtrip pixel <-> WGS84 check
    r_c, c_c = wgs84_to_pixel(lat, lon, meta)
    lat2, lon2 = pixel_to_wgs84(r_c, c_c, meta)
    _check(abs(lat2 - lat) < 1e-4 and abs(lon2 - lon) < 1e-4, "pixel_to_wgs84 roundtrip")

    # LiDAR visualizations
    t1 = time.time()
    slrm = compute_slrm(dtm, meta["pixel_size_m"], radius_m=15.0)
    mslrm = compute_multi_slrm(dtm, meta["pixel_size_m"])
    svf = compute_svf(dtm, meta["pixel_size_m"], n_dirs=16, max_radius_px=18)
    pos_o, neg_o = compute_openness(dtm, meta["pixel_size_m"], n_dirs=8, max_radius_px=14)
    vat = compute_vat_rgb(dtm, meta["pixel_size_m"])
    prof = extract_profiles(slrm, dtm.shape[1] // 2, dtm.shape[0] // 2, half_len_px=80, pixel_size_m=meta["pixel_size_m"])
    dt_viz = time.time() - t1

    _check(slrm.shape == dtm.shape and np.isfinite(np.nanstd(slrm)), "SLRM valid")
    _check(all(k in mslrm for k in ("slrm_8m", "slrm_18m", "slrm_35m", "composite")), "multi-SLRM keys")
    _check(0.5 < float(np.nanmedian(svf)) <= 1.0, f"SVF range {np.nanmedian(svf)}")
    _check(60.0 < float(np.nanmedian(pos_o)) < 100.0, f"Pos openness {np.nanmedian(pos_o)}")
    _check(60.0 < float(np.nanmedian(neg_o)) < 100.0, f"Neg openness {np.nanmedian(neg_o)}")
    _check(vat.shape == (dtm.shape[0], dtm.shape[1], 3) and vat.dtype == np.uint8, f"VAT shape {vat.shape}")
    _check(len(prof["dist_m"]) == 161 and prof["peak_to_trough_cm"] > 10.0, f"Profile pt={prof['peak_to_trough_cm']}")

    # Structure detection on real Stonehenge / barrow landscape
    t2 = time.time()
    cands = detect_lidar_structures(dtm, meta["pixel_size_m"], meta, min_snr=3.2)
    dt_det = time.time() - t2
    _check(len(cands) >= 1, f"Expected >=1 real earthwork detection near Stonehenge, got {len(cands)}")
    top = cands[0]
    _check("lat" in top and "lon" in top and "morphology" in top and top["snr_sigma"] >= 3.2, "Candidate schema")

    print(
        f"[PASS] UK EA 1m DTM + Viz + Detect | fetch={dt_fetch:.2f}s viz={dt_viz:.2f}s det={dt_det:.2f}s "
        f"| shape={dtm.shape} cands={len(cands)} top={top['morphology']} (SNR={top['snr_sigma']}, R={top['radial_or_ortho_score']}, {top['relief_amplitude_cm']}cm)"
    )
    return {"top_cand": top, "meta": meta}


def test_nl_ahn4_dtm() -> None:
    t0 = time.time()
    # Ermelo Roman Marching Camp, Veluwe, Netherlands
    dtm, meta = fetch_nl_ahn4_dtm(52.2756, 5.6911, half_size_m=250, res_m=0.5)
    dt = time.time() - t0
    _check(dtm.ndim == 2 and min(dtm.shape) >= 800, f"NL AHN4 shape {dtm.shape}")
    _check(meta["crs"] == "EPSG:28992", f"NL CRS {meta['crs']}")
    _check(abs(meta["pixel_size_m"] - 0.5) < 0.05, f"NL res {meta['pixel_size_m']}")
    _check(np.mean(np.isfinite(dtm)) > 0.85, "NL AHN4 valid fraction")
    cands = detect_lidar_structures(dtm, meta["pixel_size_m"], meta, min_snr=3.2)
    print(f"[PASS] NL PDOK AHN4 0.5m DTM | {dt:.2f}s | shape={dtm.shape} cov={meta['coverage_id']} cands={len(cands)}")


def test_ch_swisstopo() -> None:
    t0 = time.time()
    # Avenches / Bois de Chatel (Roman Aventicum region, Switzerland)
    lat, lon = 46.8805, 7.0432
    dtm, meta = fetch_ch_alti3d_dtm(lat, lon, half_size_m=250, res_m=0.5)
    rgb, meta_rgb = fetch_ch_swissimage(lat, lon, half_size_m=120, res_m=0.2)
    dt = time.time() - t0
    _check(dtm.ndim == 2 and min(dtm.shape) >= 900, f"CH ALTI3D shape {dtm.shape}")
    _check(meta["crs"] == "EPSG:2056", f"CH CRS {meta['crs']}")
    _check(np.mean(np.isfinite(dtm)) > 0.90, "CH ALTI3D valid fraction")
    _check(rgb.ndim == 3 and rgb.shape[2] == 3 and rgb.dtype == np.uint8, f"SWISSIMAGE shape {rgb.shape}")
    _check(float(np.mean(rgb)) > 5.0, "SWISSIMAGE non-black")
    print(f"[PASS] CH swisstopo ALTI3D 0.5m + SWISSIMAGE | {dt:.2f}s | dtm={dtm.shape} rgb={rgb.shape}")


def test_us_3dep_dtm() -> None:
    t0 = time.time()
    # 1) Cahokia Mounds, IL (verified live 3dep-lidar-dtm COG)
    dtm_c, meta_c = fetch_us_3dep_dtm(38.6606, -90.0621, half_size_m=350, res_m=1.0)
    _check(dtm_c.ndim == 2 and min(dtm_c.shape) >= 650, f"US 3DEP Cahokia shape {dtm_c.shape}")
    _check(meta_c["collection"] == "3dep-lidar-dtm", f"Expected 3dep-lidar-dtm at Cahokia, got {meta_c['collection']}")
    _check(np.mean(np.isfinite(dtm_c)) > 0.90, "US 3DEP Cahokia valid fraction")
    cands_c = detect_lidar_structures(dtm_c, meta_c["pixel_size_m"], meta_c, min_snr=3.2)
    _check(len(cands_c) >= 1, f"Expected >=1 real mound detection at Cahokia, got {len(cands_c)}")

    # 2) Newark Earthworks, OH (verifies graceful seamless fallback when outside 3dep-lidar-dtm)
    dtm_n, meta_n = fetch_us_3dep_dtm(40.0472, -82.4300, half_size_m=350, res_m=1.0)
    dt = time.time() - t0
    _check(dtm_n.ndim == 2 and np.mean(np.isfinite(dtm_n)) > 0.90, "US 3DEP Newark valid")
    print(
        f"[PASS] US 3DEP DTM | {dt:.2f}s | Cahokia={dtm_c.shape} ({meta_c['source']}, cands={len(cands_c)}) "
        f"| Newark={dtm_n.shape} ({meta_n['source']})"
    )


def test_esri_sentinel1_and_arid_detector() -> dict:
    t0 = time.time()
    # Jordanian Black Desert (Harrat al-Sham prehistoric basalt structures)
    lat, lon = 31.8390, 37.3860
    rgb, meta_rgb = fetch_esri_imagery(lat, lon, half_size_m=280, zoom=17)
    sar, meta_sar = fetch_sentinel1_sar(lat, lon, half_size_m=350, n_scenes=3)
    dt_fetch = time.time() - t0

    _check(rgb.ndim == 3 and rgb.shape[2] == 3 and rgb.dtype == np.uint8, f"Esri shape {rgb.shape}")
    _check(0.2 < meta_rgb["pixel_size_m"] < 2.0, f"Esri pixel_size {meta_rgb['pixel_size_m']}")
    _check(all(k in sar for k in ("vv", "vh", "vv_vh_ratio")), "S1 keys")
    _check(np.mean(np.isfinite(sar["vv"])) > 0.80, "S1 VV finite fraction")
    _check(-35.0 < float(np.nanmedian(sar["vv"])) < 5.0, f"S1 VV dB plausible: {np.nanmedian(sar['vv'])}")

    cands = detect_arid_optical_structures(
        rgb, meta_rgb["pixel_size_m"], meta_rgb, sar_dict=sar, sar_meta=meta_sar, min_snr=3.0
    )
    print(
        f"[PASS] Esri RGB + Sentinel-1 SAR + Arid Detector | {dt_fetch:.2f}s | rgb={rgb.shape} "
        f"({meta_rgb['pixel_size_m']:.2f}m/px) | S1={sar['vv'].shape} (VV med={np.nanmedian(sar['vv']):.1f}dB) | cands={len(cands)}"
    )
    return {"sar": sar, "meta_sar": meta_sar, "cands": cands}


def test_sentinel2_cropmark() -> dict:
    t0 = time.time()
    lat, lon = 51.1789, -1.8262
    s2, meta_s2 = fetch_sentinel2_cropmark(lat, lon, half_size_m=400, years=(2022, 2023, 2024))
    dt = time.time() - t0
    req_keys = ("ndvi_dry", "ndvi_wet", "delta_ndvi", "ndre", "swir_soil_idx", "persistence_map")
    _check(all(k in s2 for k in req_keys), "S2 keys")
    _check(np.mean(np.isfinite(s2["ndvi_dry"])) > 0.75, "S2 ndvi_dry finite")
    _check(np.mean(np.isfinite(s2["delta_ndvi"])) > 0.75, "S2 delta_ndvi finite")
    _check(meta_s2["n_dry_scenes"] >= 1, f"S2 dry scenes={meta_s2['n_dry_scenes']}")
    feats = extract_s2_features_at_point(lat, lon, s2, meta_s2)
    print(
        f"[PASS] Sentinel-2 Cropmark | {dt:.2f}s | shape={s2['delta_ndvi'].shape} "
        f"| dry={meta_s2['n_dry_scenes']} wet={meta_s2['n_wet_scenes']} | center_z={feats['delta_ndvi_z']}"
    )
    return {"s2": s2, "meta_s2": meta_s2}


def test_registries_and_bayesian_fusion(uk_info: dict, s2_info: dict) -> None:
    t0 = time.time()
    # 1) Stonehenge: MUST match NHLE + Wikidata + OSM historic!
    vet_sh = vet_candidate_registries(51.1789, -1.8262, radius_m=500)
    _check(vet_sh["nhle_nearest_m"] is not None and vet_sh["nhle_nearest_m"] < 150.0, f"NHLE Stonehenge: {vet_sh}")
    _check(vet_sh["wikidata_nearest_m"] is not None and vet_sh["wikidata_nearest_m"] < 250.0, f"Wikidata Stonehenge: {vet_sh}")
    _check(vet_sh["osm_historic_nearest_m"] is not None and vet_sh["osm_historic_nearest_m"] < 250.0, f"OSM Stonehenge: {vet_sh}")
    _check(vet_sh["novelty_status"] == "KNOWN_REGISTRY_MATCH", f"Stonehenge status: {vet_sh['novelty_status']}")

    # 2) US NRHP live check at Cahokia Mounds, IL
    nrhp_c = query_nrhp(38.6551, -90.0619, radius_m=1000)
    _check(nrhp_c["in_coverage"] and nrhp_c["nearest_m"] is not None, f"NRHP Cahokia: {nrhp_c}")

    # 3) Real modern mundane-null trap: Countess Roundabout (A303/A345 Amesbury, UK)
    vet_mod = vet_candidate_registries(51.1783, -1.7819, radius_m=300, footprint_radius_m=55)
    _check(vet_mod["osm_modern_kill"] is True, f"Expected modern kill at Countess Roundabout, got {vet_mod}")
    _check(vet_mod["novelty_status"] == "MUNDANE_MODERN_KILL", f"Expected MUNDANE_MODERN_KILL: {vet_mod}")

    # 4) Bayesian Fusion & Platt calibration
    gates = load_frozen_gates()
    top_cand = uk_info["top_cand"]
    s2_feats = extract_s2_features_at_point(top_cand["lat"], top_cand["lon"], s2_info["s2"], s2_info["meta_s2"])
    # Clean archaeological score vs modern-kill score
    from src.core.bayesian_fusion import DEFAULT_CALIBRATION
    sc_clean = score_candidate(top_cand, s2_features=s2_feats, registry_vetting={"osm_modern_kill": False, "osm_modern_tags": [], "details": {}}, calibration_params=gates)
    sc_killed = score_candidate(top_cand, s2_features=s2_feats, registry_vetting=vet_mod, calibration_params=gates)
    _check(sc_clean["raw_log_bf"] > sc_killed["raw_log_bf"] + 12.0, f"Modern kill drop: {sc_clean} vs {sc_killed}")
    _check(0.0 < sc_killed["posterior_prob"] < sc_clean["posterior_prob"] < 1.0, "Platt posterior monotonicity")
    _check(sc_clean["posterior_prob"] - sc_killed["posterior_prob"] > 0.30, "Platt posterior separation")
    cal_def = apply_platt_calibration(sc_killed["raw_log_bf"], DEFAULT_CALIBRATION)
    _check(cal_def["posterior_prob"] < 0.05, f"Default Platt modern kill P={cal_def['posterior_prob']}")
    cal = apply_platt_calibration(sc_clean["raw_log_bf"], gates)
    _check(abs(cal["posterior_prob"] - sc_clean["posterior_prob"]) < 1e-6, "Platt helper consistency")

    dt = time.time() - t0
    print(
        f"[PASS] Registries + Bayesian Fusion | {dt:.2f}s | NHLE_SH={vet_sh['nhle_nearest_m']}m "
        f"| WD_SH={vet_sh['wikidata_nearest_m']}m | NRHP_Cahokia={nrhp_c['nearest_m']}m "
        f"| Roundabout_kill={vet_mod['osm_modern_tags'][:3]} | clean_BF={sc_clean['raw_log_bf']} (P={sc_clean['posterior_prob']}) "
        f"vs killed_BF={sc_killed['raw_log_bf']} (P={sc_killed['posterior_prob']})"
    )


def test_v2_new_nations_dtm_connectors() -> None:
    """Live end-to-end tests for CHTHONOS v2.0 4 national 1m bare-earth LiDAR DTM connectors."""
    cases = [
        # Germany NRW 1m DGM (Haltern / Xanten Roman frontier forest, EPSG:25832)
        ("DE_NRW", fetch_de_nrw_dtm, 51.7445, 7.1670, "EPSG:25832", "DE_NRW_DGM_1m", (15.0, 180.0)),
        # Belgium Flanders 1m DHMV II (Hallerbos forest, EPSG:31370)
        ("BE_FLANDERS", fetch_be_flanders_dtm, 50.7030, 4.2870, "EPSG:31370", "BE_FLANDERS_DHMVII_1m", (40.0, 180.0)),
        # Wales 1m LiDAR DTM COG (Brecon / Powys upland, EPSG:27700)
        ("WALES", fetch_wales_dtm, 51.9500, -3.4500, "EPSG:27700", "WALES_LIDAR_1m_COG", (50.0, 600.0)),
        # Estonia 1m Bare-Earth DTM (Harjumaa / Jagala, EPSG:3301)
        ("EE_MAAAMET", fetch_ee_maaamet_dtm, 59.4500, 25.1780, "EPSG:3301", "EE_MAAAMET_DTM_1m", (5.0, 120.0)),
    ]
    req_meta_keys = ("crs", "transform", "pixel_size_m", "bbox_wgs84", "source", "shape")
    t_all = time.time()
    summaries = []
    for label, fn, lat, lon, expected_crs, expected_src, elev_rng in cases:
        t0 = time.time()
        dtm, meta = fn(lat, lon, half_size_m=350, res_m=1.0, use_cache=True)
        dt = time.time() - t0
        _check(dtm.ndim == 2 and dtm.dtype == np.float32, f"{label} array dtype/ndim")
        _check(min(dtm.shape) >= 650, f"{label} shape {dtm.shape}")
        _check(all(k in meta for k in req_meta_keys), f"{label} meta keys")
        _check(meta["crs"] == expected_crs, f"{label} CRS {meta['crs']} != {expected_crs}")
        _check(meta["source"] == expected_src, f"{label} source {meta['source']}")
        _check(abs(meta["pixel_size_m"] - 1.0) < 0.05, f"{label} pixel_size {meta['pixel_size_m']}")
        _check(float(np.mean(np.isfinite(dtm))) > 0.85, f"{label} valid fraction")
        med_elev = float(np.nanmedian(dtm))
        _check(elev_rng[0] < med_elev < elev_rng[1], f"{label} elevation plausible: {med_elev}")
        r_c, c_c = wgs84_to_pixel(lat, lon, meta)
        lat2, lon2 = pixel_to_wgs84(r_c, c_c, meta)
        _check(abs(lat2 - lat) < 1e-4 and abs(lon2 - lon) < 1e-4, f"{label} WGS84 roundtrip")
        summaries.append(f"{label}={dtm.shape}({med_elev:.1f}m,{dt:.2f}s)")
    print(f"[PASS] v2.0 4 New National 1m DTM Connectors | {time.time() - t_all:.2f}s | " + " | ".join(summaries))


def test_rectilinear_earthworks_v2() -> None:
    """Live test of detect_rectilinear_earthworks_v2 on real Roman camps (Chew Green UK & Ermelo NL)."""
    t0 = time.time()
    # 1) Chew Green Roman Camps & Fortlets, Northumberland, UK (playing-card camps + enclosures)
    dtm_cg, meta_cg = fetch_uk_ea_dtm(55.3747, -2.3133, half_size_m=400, res_m=1.0, use_cache=True)
    t_cg = time.time()
    cands_cg = detect_rectilinear_earthworks_v2(dtm_cg, meta_cg["pixel_size_m"], meta_cg, min_snr=3.2, max_candidates=15)
    dt_cg = time.time() - t_cg
    _check(len(cands_cg) >= 1, f"Expected >=1 rectilinear detection at Chew Green Roman Camps, got {len(cands_cg)}")
    top_cg = cands_cg[0]
    _check(top_cg["morphology"] in ("rectilinear_enclosure", "stepped_platform"), f"Unexpected morph {top_cg['morphology']}")
    _check(top_cg["meta_features"]["sides_verified"] >= 3, f"Expected >=3 verified sides: {top_cg}")
    _check(top_cg["meta_features"]["isolation_score"] >= 0.32, f"Isolation check failed: {top_cg}")
    _check(28.0 <= top_cg["diameter_or_length_m"] <= 180.0, f"Length out of range: {top_cg['diameter_or_length_m']}")

    # 2) Ermelo Roman Marching Camp, Veluwe, Netherlands (0.5m AHN4)
    dtm_er, meta_er = fetch_nl_ahn4_dtm(52.2756, 5.6911, half_size_m=350, res_m=0.5, use_cache=True)
    t_er = time.time()
    cands_er = detect_rectilinear_earthworks_v2(dtm_er, meta_er["pixel_size_m"], meta_er, min_snr=3.2, max_candidates=15)
    dt_er = time.time() - t_er
    _check(len(cands_er) >= 1, f"Expected >=1 rectilinear detection at Ermelo Roman Camp, got {len(cands_er)}")

    # 3) Verify optional include_rectilinear_v2 flag in detect_lidar_structures preserves v1.0 default
    cands_v1 = detect_lidar_structures(dtm_cg, meta_cg["pixel_size_m"], meta_cg, min_snr=3.2, max_candidates=15)
    cands_v2 = detect_lidar_structures(
        dtm_cg, meta_cg["pixel_size_m"], meta_cg, min_snr=3.2, max_candidates=20, include_rectilinear_v2=True
    )
    _check(len(cands_v1) >= 1 and len(cands_v2) >= 1, "detect_lidar_structures v1/v2 flag check")
    _check(
        any(c.get("meta_features", {}).get("detector_version") == "rectilinear_v2" for c in cands_v2),
        "Expected rectilinear_v2 candidates when include_rectilinear_v2=True",
    )
    _check(
        not any(c.get("meta_features", {}).get("detector_version") == "rectilinear_v2" for c in cands_v1),
        "Expected zero rectilinear_v2 candidates when include_rectilinear_v2=False (v1.0 default)",
    )
    print(
        f"[PASS] Rectilinear Earthworks v2 | {time.time() - t0:.2f}s "
        f"| ChewGreen={len(cands_cg)} ({dt_cg:.2f}s, top={top_cg['diameter_or_length_m']}x{top_cg['width_m']}m "
        f"SNR={top_cg['snr_sigma']} sides={top_cg['meta_features']['sides_verified']}/4 iso={top_cg['meta_features']['isolation_score']}) "
        f"| Ermelo={len(cands_er)} ({dt_er:.2f}s)"
    )


def main() -> None:
    t_all = time.time()
    print("=== CHTHONOS CORE ENGINE — 100% LIVE OPEN-DATA TEST SUITE ===")
    uk_info = test_uk_ea_dtm_and_lidar_pipeline()
    test_nl_ahn4_dtm()
    test_ch_swisstopo()
    test_us_3dep_dtm()
    test_v2_new_nations_dtm_connectors()
    test_rectilinear_earthworks_v2()
    test_esri_sentinel1_and_arid_detector()
    s2_info = test_sentinel2_cropmark()
    test_registries_and_bayesian_fusion(uk_info, s2_info)
    print(f"=== ALL 9 LIVE CORE ENGINE TESTS PASSED 100% in {time.time() - t_all:.1f}s ===")


if __name__ == "__main__":
    main()
