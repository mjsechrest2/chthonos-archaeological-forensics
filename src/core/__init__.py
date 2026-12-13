"""CHTHONOS Core Engine — Real-data connectors, LiDAR viz, detectors, Bayesian fusion, and registry vetting."""

from .connectors import (
    fetch_uk_ea_dtm,
    fetch_nl_ahn4_dtm,
    fetch_ch_alti3d_dtm,
    fetch_ch_swissimage,
    fetch_us_3dep_dtm,
    fetch_cop_dem,
    fetch_esri_imagery,
    fetch_sentinel2_cropmark,
    fetch_sentinel1_sar,
    pixel_to_wgs84,
    wgs84_to_pixel,
)
from .lidar_viz import (
    compute_slrm,
    compute_multi_slrm,
    compute_svf,
    compute_openness,
    compute_vat_rgb,
    extract_profiles,
)
from .detectors import (
    detect_lidar_structures,
    detect_arid_optical_structures,
)
from .bayesian_fusion import (
    score_candidate,
    load_frozen_gates,
    apply_platt_calibration,
    extract_s2_features_at_point,
)
from .registry_vetting import (
    vet_candidate_registries,
    query_nhle,
    query_nrhp,
    query_wikidata_archaeology,
    query_osm_overpass,
)

__all__ = [
    "fetch_uk_ea_dtm",
    "fetch_nl_ahn4_dtm",
    "fetch_ch_alti3d_dtm",
    "fetch_ch_swissimage",
    "fetch_us_3dep_dtm",
    "fetch_cop_dem",
    "fetch_esri_imagery",
    "fetch_sentinel2_cropmark",
    "fetch_sentinel1_sar",
    "pixel_to_wgs84",
    "wgs84_to_pixel",
    "compute_slrm",
    "compute_multi_slrm",
    "compute_svf",
    "compute_openness",
    "compute_vat_rgb",
    "extract_profiles",
    "detect_lidar_structures",
    "detect_arid_optical_structures",
    "score_candidate",
    "load_frozen_gates",
    "apply_platt_calibration",
    "vet_candidate_registries",
    "query_nhle",
    "query_nrhp",
    "query_wikidata_archaeology",
    "query_osm_overpass",
]
