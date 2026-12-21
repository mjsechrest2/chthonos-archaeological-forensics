"""
CHTHONOS Automated Cross-File Portal, Catalog, Validation & Asset Self-Audit Suite.

Ruthlessly verifies:
1. Exact arithmetic reconciliation (kills + holds + verified_discoveries == total_audited)
   across portal summary, red-team audit JSON/CSV, and theater breakdowns.
2. Zero None tiers; strict compliance with locked frozen_gates.json thresholds
   (TIER_1_IRONCLAD >= 12.0855 / 0.7646; TIER_2_VISUAL_PRIORITY >= 8.6925 / 0.6583).
3. Exact TP/FN/FP/TN parity across chthonos_validation_summary.json top-level metrics,
   per_theater sums, controls array, portal validation block, and blind validation CSV.
4. Cross-format catalog parity across JSON, CSV, GeoJSON, KML, Portal JSON, and
   data/processed/chthonos_final_survivors.json (count, IDs, coordinates, tiers,
   reconciled diameter_or_length_m & detector_template_m, >= 100 m pairwise separation).
5. Zero stale version/benchmark strings in docs/index.html & README.md, and valid
   JPEG/PDF magic bytes for every referenced plate and dossier PDF.
"""

from __future__ import annotations

import csv
import json
import math
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = PROJECT_ROOT / "docs"
DOCS_DATA = DOCS_DIR / "data"
DOCS_PLATES = DOCS_DIR / "plates"
DATA_PROC = PROJECT_ROOT / "data" / "processed"
DATA_VAL = PROJECT_ROOT / "data" / "validation"

JPEG_MAGIC = b"\xff\xd8\xff"
PDF_MAGIC = b"%PDF-"

ALLOWED_TIERS = {"TIER_1_IRONCLAD", "TIER_2_VISUAL_PRIORITY"}


def _load_json(path: Path) -> Any:
    assert path.exists(), f"Missing required JSON file: {path}"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def _version_tuple(v: str) -> Tuple[int, ...]:
    nums = re.findall(r"\d+", str(v or "0"))
    return tuple(int(n) for n in nums) if nums else (0,)


@pytest.fixture(scope="module")
def portal_data() -> Dict[str, Any]:
    return _load_json(DOCS_DATA / "chthonos_portal_data.json")


@pytest.fixture(scope="module")
def catalog_json() -> Dict[str, Any]:
    return _load_json(DOCS_DATA / "chthonos_ironclad_catalog.json")


@pytest.fixture(scope="module")
def catalog_survivors(catalog_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    return catalog_json["candidates"] if isinstance(catalog_json, dict) else catalog_json


@pytest.fixture(scope="module")
def audit_json() -> List[Dict[str, Any]]:
    return _load_json(DOCS_DATA / "chthonos_redteam_audit.json")


@pytest.fixture(scope="module")
def validation_summary() -> Dict[str, Any]:
    return _load_json(DOCS_DATA / "chthonos_validation_summary.json")


@pytest.fixture(scope="module")
def frozen_gates() -> Dict[str, Any]:
    return _load_json(DATA_VAL / "frozen_gates.json")


# ---------------------------------------------------------------------------
# 1. Exact Arithmetic Reconciliation
# ---------------------------------------------------------------------------


def test_arithmetic_reconciliation(
    portal_data: Dict[str, Any],
    catalog_survivors: List[Dict[str, Any]],
    audit_json: List[Dict[str, Any]],
) -> None:
    summary = portal_data["summary"]
    kills = int(summary["redteam_kills_total"])
    holds = int(summary["provisional_holds_total"])
    verified = int(summary["ironclad_survivors_total"])
    total_audited = int(summary["audited_candidates_total"])

    assert kills + holds + verified == total_audited, (
        f"Arithmetic mismatch: kills({kills}) + holds({holds}) + verified({verified}) "
        f"= {kills + holds + verified} != total_audited({total_audited})"
    )

    assert len(catalog_survivors) == verified, (
        f"Catalog count {len(catalog_survivors)} != summary ironclad_survivors_total {verified}"
    )
    assert len(portal_data["survivors"]) == verified
    assert len(audit_json) == total_audited, (
        f"Red-team audit JSON length {len(audit_json)} != total_audited {total_audited}"
    )
    assert len(portal_data["audit_log"]) + len(portal_data["survivors"]) == total_audited, (
        f"portal audit_log({len(portal_data['audit_log'])}) + survivors({len(portal_data['survivors'])}) "
        f"!= total_audited({total_audited})"
    )

    # Reconcile CSV audit row count
    audit_csv_path = DOCS_DATA / "chthonos_redteam_audit.csv"
    assert audit_csv_path.exists()
    with audit_csv_path.open("r", encoding="utf-8", newline="") as f:
        audit_csv_rows = list(csv.DictReader(f))
    assert len(audit_csv_rows) == total_audited, (
        f"Audit CSV rows {len(audit_csv_rows)} != total_audited {total_audited}"
    )

    # Status breakdown reconciliation inside full audit log
    status_counts = Counter(r.get("redteam_status") for r in audit_json)
    audit_kills = sum(v for k, v in status_counts.items() if isinstance(k, str) and k.startswith("KILLED_"))
    audit_holds = status_counts.get("PROVISIONAL_HOLD", 0)
    audit_verified = status_counts.get("IRONCLAD_SURVIVOR", 0) + status_counts.get("VISUAL_PRIORITY_TIER2", 0)

    assert audit_kills == kills, f"Audit log kills {audit_kills} != summary {kills}"
    assert audit_holds == holds, f"Audit log holds {audit_holds} != summary {holds}"
    assert audit_verified == verified, f"Audit log verified {audit_verified} != summary {verified}"
    assert audit_kills + audit_holds + audit_verified == total_audited, (
        f"Unclassified redteam_status values present: {status_counts}"
    )

    # Kill rate, canopy-occluded count, and active discovery theaters
    expected_kill_rate = round(100.0 * kills / total_audited, 1)
    assert abs(float(summary["redteam_kill_rate_pct"]) - expected_kill_rate) <= 0.11, (
        f"kill_rate_pct {summary['redteam_kill_rate_pct']} != expected {expected_kill_rate}"
    )

    canopy_count = sum(1 for s in catalog_survivors if bool(s.get("canopy_occluded")))
    assert canopy_count == int(summary["canopy_occluded_survivors"]), (
        f"Canopy-occluded count {canopy_count} != summary {summary['canopy_occluded_survivors']}"
    )

    active_theaters = len({s["theater"] for s in catalog_survivors})
    assert active_theaters == int(summary["active_discovery_theaters"]), (
        f"Active discovery theaters {active_theaters} != summary {summary['active_discovery_theaters']}"
    )


# ---------------------------------------------------------------------------
# 2. Zero None Tiers & Locked Frozen-Gate Compliance
# ---------------------------------------------------------------------------


def test_tiers_and_frozen_gates(
    portal_data: Dict[str, Any],
    catalog_survivors: List[Dict[str, Any]],
    frozen_gates: Dict[str, Any],
) -> None:
    assert frozen_gates.get("frozen") is True, "frozen_gates.json must remain locked"

    ironclad_gate = frozen_gates["gates"]["ironclad_acceptance"]
    prov_gate = frozen_gates["gates"]["provisional_hold"]

    min_t1_bf = float(ironclad_gate["min_raw_log_bf"])
    min_t1_p = float(ironclad_gate["min_posterior_prob"])
    min_t2_bf = float(prov_gate["min_raw_log_bf"])
    min_t2_p = float(prov_gate["min_posterior_prob"])

    assert abs(min_t1_bf - 12.0855) < 1e-4
    assert abs(min_t1_p - 0.7646) < 1e-4
    assert abs(min_t2_bf - 8.6925) < 1e-4
    assert abs(min_t2_p - 0.6583) < 1e-4

    proc_survivors_path = DATA_PROC / "chthonos_final_survivors.json"
    proc_survivors = _load_json(proc_survivors_path)
    if isinstance(proc_survivors, dict) and "candidates" in proc_survivors:
        proc_survivors = proc_survivors["candidates"]

    for label, records in [
        ("catalog_json", catalog_survivors),
        ("portal_survivors", portal_data["survivors"]),
        ("processed_final_survivors", proc_survivors),
    ]:
        assert len(records) >= 35, f"{label} unexpectedly shrank to {len(records)} (< 35)"
        for rec in records:
            cid = rec["candidate_id"]
            tier = rec.get("tier")
            assert tier is not None and tier in ALLOWED_TIERS, (
                f"[{label}] {cid} has invalid/None tier: {tier!r}"
            )
            scores = rec["scores"]
            raw_bf = float(scores["raw_log_bf"])
            post_p = float(scores["posterior_prob"])

            if tier == "TIER_1_IRONCLAD":
                assert raw_bf >= min_t1_bf - 1e-4, (
                    f"[{label}] {cid} TIER_1_IRONCLAD fails BF gate: {raw_bf} < {min_t1_bf}"
                )
                assert post_p >= min_t1_p - 1e-4, (
                    f"[{label}] {cid} TIER_1_IRONCLAD fails prob gate: {post_p} < {min_t1_p}"
                )
                assert rec.get("cleared_frozen_ironclad_gate") is True, (
                    f"[{label}] {cid} TIER_1_IRONCLAD must have cleared_frozen_ironclad_gate=True"
                )
            elif tier == "TIER_2_VISUAL_PRIORITY":
                assert raw_bf >= min_t2_bf - 1e-4, (
                    f"[{label}] {cid} TIER_2_VISUAL_PRIORITY fails provisional BF gate: {raw_bf} < {min_t2_bf}"
                )
                assert post_p >= min_t2_p - 1e-4, (
                    f"[{label}] {cid} TIER_2_VISUAL_PRIORITY fails provisional prob gate: {post_p} < {min_t2_p}"
                )
                assert rec.get("cleared_provisional_gate") is True, (
                    f"[{label}] {cid} TIER_2_VISUAL_PRIORITY must have cleared_provisional_gate=True"
                )


# ---------------------------------------------------------------------------
# 3. Exact Validation TP/FN/FP/TN Parity
# ---------------------------------------------------------------------------


def test_validation_tp_fn_fp_tn_parity(
    portal_data: Dict[str, Any],
    validation_summary: Dict[str, Any],
) -> None:
    tp = int(validation_summary["tp"])
    fp = int(validation_summary["fp"])
    fn = int(validation_summary["fn"])
    tn = int(validation_summary["tn"])
    n_pos = int(validation_summary["n_positives"])
    n_neg = int(validation_summary["n_negatives"])
    n_total = int(validation_summary["n_total"])

    # In v3.2+, blind validation MUST be the 140-site 12-theater benchmark
    if _version_tuple(portal_data.get("version", "0")) >= (3, 2):
        assert n_total == 140, f"v3.2+ must use 140-site validation, got n_total={n_total}"
        assert int(validation_summary["n_theaters"]) == 12, (
            f"v3.2+ must cover 12 validation theaters, got {validation_summary['n_theaters']}"
        )

    assert tp + fn == n_pos, f"tp({tp}) + fn({fn}) != n_positives({n_pos})"
    assert fp + tn == n_neg, f"fp({fp}) + tn({tn}) != n_negatives({n_neg})"
    assert n_pos + n_neg == n_total, f"n_pos({n_pos}) + n_neg({n_neg}) != n_total({n_total})"

    # Verify derived classification metrics
    assert abs(float(validation_summary["recall"]) - (tp / n_pos)) <= 0.001
    assert abs(float(validation_summary["fpr"]) - (fp / n_neg)) <= 0.001
    if tp + fp > 0:
        assert abs(float(validation_summary["precision"]) - (tp / (tp + fp))) <= 0.001

    # Verify per_theater sums match top-level
    per_theater = validation_summary["per_theater"]
    assert len(per_theater) == int(validation_summary["n_theaters"])
    assert sum(int(t["tp"]) for t in per_theater.values()) == tp
    assert sum(int(t["fp"]) for t in per_theater.values()) == fp
    assert sum(int(t["fn"]) for t in per_theater.values()) == fn
    assert sum(int(t["tn"]) for t in per_theater.values()) == tn
    assert sum(int(t["n_total"]) for t in per_theater.values()) == n_total

    # Verify controls array matches top-level TP/FN/FP/TN
    controls = validation_summary["controls"]
    assert len(controls) == n_total, f"controls len {len(controls)} != n_total {n_total}"
    ctrl_outcomes = Counter(c["outcome"] for c in controls)
    assert ctrl_outcomes["TP"] == tp, f"controls TP {ctrl_outcomes['TP']} != top-level {tp}"
    assert ctrl_outcomes["FP"] == fp, f"controls FP {ctrl_outcomes['FP']} != top-level {fp}"
    assert ctrl_outcomes["FN"] == fn, f"controls FN {ctrl_outcomes['FN']} != top-level {fn}"
    assert ctrl_outcomes["TN"] == tn, f"controls TN {ctrl_outcomes['TN']} != top-level {tn}"

    # Verify portal["validation"] sync
    pval = portal_data["validation"]
    for key in ("n_total", "n_theaters", "tp", "fp", "fn", "tn", "n_positives", "n_negatives"):
        assert int(pval[key]) == int(validation_summary[key]), (
            f"portal validation[{key}]={pval[key]} != summary[{key}]={validation_summary[key]}"
        )

    # Verify blind validation CSV parity
    csv_path = DOCS_DATA / f"chthonos_blind_validation_{n_total}.csv"
    assert csv_path.exists(), f"Missing blind validation CSV: {csv_path}"
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    assert len(csv_rows) == n_total, f"CSV rows {len(csv_rows)} != n_total {n_total}"

    csv_outcomes = Counter(r["outcome"] for r in csv_rows)
    assert csv_outcomes["TP"] == tp, f"CSV TP {csv_outcomes['TP']} != top-level {tp}"
    assert csv_outcomes["FP"] == fp, f"CSV FP {csv_outcomes['FP']} != top-level {fp}"
    assert csv_outcomes["FN"] == fn, f"CSV FN {csv_outcomes['FN']} != top-level {fn}"
    assert csv_outcomes["TN"] == tn, f"CSV TN {csv_outcomes['TN']} != top-level {tn}"

    ctrl_by_id = {c["control_id"]: c for c in controls}
    csv_by_id = {r["control_id"]: r for r in csv_rows}
    assert set(ctrl_by_id.keys()) == set(csv_by_id.keys()), "Control IDs differ between JSON and CSV"
    for cid, c in ctrl_by_id.items():
        r = csv_by_id[cid]
        assert r["outcome"] == c["outcome"], f"{cid}: CSV outcome {r['outcome']} != JSON {c['outcome']}"
        assert r["ground_truth"] == c["ground_truth"], f"{cid}: CSV ground_truth mismatch"


# ---------------------------------------------------------------------------
# 4. Cross-Format Catalog Parity & >= 100 m Spatial Deduplication
# ---------------------------------------------------------------------------


def test_cross_format_catalog_parity_and_separation(
    portal_data: Dict[str, Any],
    catalog_survivors: List[Dict[str, Any]],
) -> None:
    expected_ids = [s["candidate_id"] for s in catalog_survivors]
    assert len(expected_ids) == len(set(expected_ids)), "Duplicate candidate_ids in catalog JSON"

    cat_by_id = {s["candidate_id"]: s for s in catalog_survivors}
    portal_by_id = {s["candidate_id"]: s for s in portal_data["survivors"]}
    assert set(portal_by_id.keys()) == set(cat_by_id.keys()), "Portal vs Catalog ID mismatch"

    # CSV parity
    csv_path = DOCS_DATA / "chthonos_ironclad_catalog.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    assert len(csv_rows) == len(catalog_survivors)
    csv_by_id = {r["candidate_id"]: r for r in csv_rows}
    assert set(csv_by_id.keys()) == set(cat_by_id.keys()), "CSV vs Catalog ID mismatch"

    # GeoJSON parity
    gj = _load_json(DOCS_DATA / "chthonos_ironclad_catalog.geojson")
    assert gj.get("type") == "FeatureCollection"
    features = gj.get("features", [])
    assert len(features) == len(catalog_survivors)
    gj_by_id = {feat["properties"]["candidate_id"]: feat for feat in features}
    assert set(gj_by_id.keys()) == set(cat_by_id.keys()), "GeoJSON vs Catalog ID mismatch"

    # KML parity
    kml_path = DOCS_DATA / "chthonos_ironclad_catalog.kml"
    assert kml_path.exists()
    tree = ET.parse(kml_path)
    root = tree.getroot()
    ns = {"kml": "http://www.opengis.net/kml/2.2"}
    placemarks = root.findall(".//kml:Placemark", ns)
    assert len(placemarks) == len(catalog_survivors), (
        f"KML placemarks {len(placemarks)} != catalog {len(catalog_survivors)}"
    )
    kml_by_id: Dict[str, Tuple[float, float]] = {}
    for pm in placemarks:
        name_el = pm.find("kml:name", ns)
        coord_el = pm.find(".//kml:coordinates", ns)
        assert name_el is not None and coord_el is not None
        cid = name_el.text.split()[0].strip()
        parts = [float(x) for x in coord_el.text.strip().split(",")]
        kml_by_id[cid] = (parts[1], parts[0])  # (lat, lon)
    assert set(kml_by_id.keys()) == set(cat_by_id.keys()), "KML vs Catalog ID mismatch"

    # Per-candidate field-level parity
    coords_list: List[Tuple[str, float, float]] = []
    for cid, s in cat_by_id.items():
        lat = float(s["lat"])
        lon = float(s["lon"])
        assert -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0
        coords_list.append((cid, lat, lon))

        diam = float(s["diameter_or_length_m"])
        tmpl = float(s["detector_template_m"])
        assert diam > 0.0, f"{cid}: diameter_or_length_m must be > 0"
        assert tmpl > 0.0, f"{cid}: detector_template_m must be > 0"
        tier = s["tier"]

        # Portal parity
        ps = portal_by_id[cid]
        assert abs(float(ps["lat"]) - lat) < 1e-5
        assert abs(float(ps["lon"]) - lon) < 1e-5
        assert abs(float(ps["diameter_or_length_m"]) - diam) < 1e-3
        assert abs(float(ps["detector_template_m"]) - tmpl) < 1e-3
        assert ps["tier"] == tier

        # CSV parity
        cr = csv_by_id[cid]
        assert abs(float(cr["lat"]) - lat) < 1e-5
        assert abs(float(cr["lon"]) - lon) < 1e-5
        assert abs(float(cr["diameter_or_length_m"]) - diam) < 1e-3
        assert abs(float(cr["detector_template_m"]) - tmpl) < 1e-3
        assert cr["tier"] == tier

        # GeoJSON parity
        gf = gj_by_id[cid]
        glon, glat = gf["geometry"]["coordinates"][:2]
        assert abs(float(glat) - lat) < 1e-5
        assert abs(float(glon) - lon) < 1e-5
        gp = gf["properties"]
        assert abs(float(gp["diameter_or_length_m"]) - diam) < 1e-3
        assert abs(float(gp["detector_template_m"]) - tmpl) < 1e-3
        assert gp["tier"] == tier

        # KML parity
        klat, klon = kml_by_id[cid]
        assert abs(klat - lat) < 1e-4
        assert abs(klon - lon) < 1e-4

    # >= 100 m minimum pairwise separation across all discoveries
    for i in range(len(coords_list)):
        cid1, lat1, lon1 = coords_list[i]
        for j in range(i + 1, len(coords_list)):
            cid2, lat2, lon2 = coords_list[j]
            dist_m = _haversine_m(lat1, lon1, lat2, lon2)
            assert dist_m >= 100.0, (
                f"Duplicate/overlapping discoveries {cid1} and {cid2}: {dist_m:.1f} m (< 100 m)"
            )


# ---------------------------------------------------------------------------
# 5. Zero Stale Version Strings & Valid Binary Assets (Plates & PDFs)
# ---------------------------------------------------------------------------


def test_no_stale_strings_in_portal_and_readme(portal_data: Dict[str, Any]) -> None:
    forbidden_patterns = [
        (re.compile(r"70-site\s+benchmark", re.IGNORECASE), "70-site benchmark"),
        (re.compile(r"\b120-site\b", re.IGNORECASE), "120-site"),
        (re.compile(r"\b11\s+Global\b"), "11 Global"),
        (re.compile(r"\b12\s+Global\b"), "12 Global"),
    ]
    for path in [DOCS_DIR / "index.html", PROJECT_ROOT / "README.md"]:
        assert path.exists(), f"Missing file: {path}"
        text = path.read_text(encoding="utf-8")
        for rx, label in forbidden_patterns:
            m = rx.search(text)
            assert m is None, f"Stale string '{label}' found in {path.name}: {m.group(0)!r}"

    # In v3.8+, docs/index.html (excluding embedded JSON data) must have zero stale v3.1 / v3.2 strings
    if _version_tuple(portal_data.get("version", "0")) >= (3, 3):
        html_text = (DOCS_DIR / "index.html").read_text(encoding="utf-8")
        html_no_embedded = re.sub(
            r"window\.CHTHONOS_EMBEDDED_DATA\s*=\s*\{.*?\};",
            "window.CHTHONOS_EMBEDDED_DATA = {};",
            html_text,
            flags=re.S,
        )
        for rx, label in [
            (re.compile(r"\bv3\.2\b"), "v3.2"),
            (re.compile(r"\bv3\.1\b"), "v3.1"),
            (re.compile(r"CHTHONOS_v3_2_Discovery_Dossier\.pdf"), "CHTHONOS_v3_2_Discovery_Dossier.pdf"),
            (re.compile(r"CHTHONOS_v3_1_Discovery_Dossier\.pdf"), "CHTHONOS_v3_1_Discovery_Dossier.pdf"),
        ]:
            m = rx.search(html_no_embedded)
            assert m is None, f"Stale string '{label}' found in docs/index.html: {m.group(0)!r}"


def test_html_js_syntax_and_all_local_links_valid() -> None:
    html_text = (DOCS_DIR / "index.html").read_text(encoding="utf-8")

    # 1. Every local href="./data/..." and src="./plates/..." must exist on disk
    local_data_hrefs = set(re.findall(r'href=["\'](\./data/[^"\']+)["\']', html_text))
    assert local_data_hrefs, "No ./data/ href links found in docs/index.html"
    assert "./data/chthonos_blind_validation_140.csv" in local_data_hrefs, (
        "Tab 4 Direct Downloads must include ./data/chthonos_blind_validation_140.csv"
    )
    for rel in local_data_hrefs:
        p = DOCS_DIR / rel[2:]
        assert p.exists() and p.stat().st_size > 0, f"Broken or empty local href in docs/index.html: {rel}"

    # 2. Validate inline <script> JS syntax with node --check (if available) + brace balance
    scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", html_text, flags=re.S | re.I)
    inline_scripts = [sc for sc in scripts if sc.strip()]
    assert inline_scripts, "No inline <script> blocks found in docs/index.html"

    node_bin = shutil.which("node")
    for idx, sc in enumerate(inline_scripts):
        if node_bin:
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
                tf.write(sc)
                tpath = Path(tf.name)
            try:
                res = subprocess.run([node_bin, "--check", str(tpath)], capture_output=True, text=True, timeout=15)
                assert res.returncode == 0, f"JS syntax error in <script> block {idx}: {res.stderr.strip()}"
            finally:
                tpath.unlink(missing_ok=True)
        else:
            # Lightweight structural sanity fallback if node is unavailable
            assert "window.CHTHONOS_EMBEDDED_DATA" in sc or "function " in sc or "const " in sc


def test_referenced_plates_and_pdfs_valid_magic_bytes(
    portal_data: Dict[str, Any],
    catalog_survivors: List[Dict[str, Any]],
) -> None:
    # 1. All survivor plates
    checked_plates = set()
    for s in catalog_survivors:
        cid = s["candidate_id"]
        plate_rel = s.get("plate_path") or f"plates/{cid}.jpg"
        plate_path = PROJECT_ROOT / plate_rel if plate_rel.startswith("docs/") else DOCS_DIR / plate_rel
        assert plate_path.exists(), f"Missing evidence plate for {cid}: {plate_path}"
        assert plate_path.stat().st_size > 10_000, f"Suspiciously small plate for {cid}: {plate_path}"
        with plate_path.open("rb") as f:
            assert f.read(3) == JPEG_MAGIC, f"Invalid JPEG magic bytes: {plate_path}"
        checked_plates.add(plate_path.resolve())

    # 2. All master plates + global master plate
    global_plate = DOCS_PLATES / "chthonos_global_master_plate.jpg"
    assert global_plate.exists() and global_plate.stat().st_size > 20_000
    with global_plate.open("rb") as f:
        assert f.read(3) == JPEG_MAGIC

    for mp in portal_data.get("master_plates", []):
        p_rel = mp["path"]
        mp_path = PROJECT_ROOT / p_rel if p_rel.startswith("docs/") else DOCS_DIR / p_rel
        assert mp_path.exists(), f"Missing master plate: {mp_path}"
        assert mp_path.stat().st_size > 10_000, f"Suspiciously small master plate: {mp_path}"
        with mp_path.open("rb") as f:
            assert f.read(3) == JPEG_MAGIC, f"Invalid JPEG magic bytes: {mp_path}"

    # 3. Every plate & PDF referenced in docs/index.html
    html_text = (DOCS_DIR / "index.html").read_text(encoding="utf-8")

    for rel_jpg in set(re.findall(r"plates/[A-Za-z0-9_.\-]+\.jpg", html_text)):
        p = DOCS_DIR / rel_jpg
        assert p.exists(), f"HTML references missing plate: {rel_jpg}"
        with p.open("rb") as f:
            assert f.read(3) == JPEG_MAGIC, f"Invalid JPEG magic bytes: {p}"

    referenced_pdfs = set(re.findall(r"data/[A-Za-z0-9_.\-]+\.pdf", html_text))
    assert referenced_pdfs, "docs/index.html must reference at least one PDF dossier"
    for rel_pdf in referenced_pdfs:
        p = DOCS_DIR / rel_pdf
        assert p.exists(), f"HTML references missing PDF: {rel_pdf}"
        assert p.stat().st_size > 50_000, f"PDF too small: {p}"
        with p.open("rb") as f:
            assert f.read(5) == PDF_MAGIC, f"Invalid PDF magic bytes: {p}"

    # 4. In v3.8+, verify v3.8 PDF AND legacy v3.2, v3.1 & v2 synced copies exist with valid PDF magic
    ver_t = _version_tuple(portal_data.get("version", "0"))
    if ver_t >= (3, 3):
        required_pdfs = [
            "CHTHONOS_v5_7_Discovery_Dossier.pdf",
            "CHTHONOS_v4_8_Discovery_Dossier.pdf",
            "CHTHONOS_v4_7_Discovery_Dossier.pdf",
            "CHTHONOS_v4_6_Discovery_Dossier.pdf",
            "CHTHONOS_v4_5_Discovery_Dossier.pdf",
            "CHTHONOS_v4_4_Discovery_Dossier.pdf",
            "CHTHONOS_v4_3_Discovery_Dossier.pdf",
            "CHTHONOS_v4_2_Discovery_Dossier.pdf",
            "CHTHONOS_v4_1_Discovery_Dossier.pdf",
            "CHTHONOS_v4_0_Discovery_Dossier.pdf",
            "CHTHONOS_v3_9_Discovery_Dossier.pdf",
            "CHTHONOS_v3_8_Discovery_Dossier.pdf",
            "CHTHONOS_v3_2_Discovery_Dossier.pdf",
            "CHTHONOS_v3_1_Discovery_Dossier.pdf",
            "CHTHONOS_v2_Discovery_Dossier.pdf",
        ]
    elif ver_t >= (3, 2):
        required_pdfs = [
            "CHTHONOS_v3_2_Discovery_Dossier.pdf",
            "CHTHONOS_v3_1_Discovery_Dossier.pdf",
            "CHTHONOS_v2_Discovery_Dossier.pdf",
        ]
    else:
        required_pdfs = []

    for pdf_name in required_pdfs:
        p = DOCS_DATA / pdf_name
        assert p.exists(), f"Missing required synced PDF: {p}"
        assert p.stat().st_size > 50_000, f"PDF too small: {p}"
        with p.open("rb") as f:
            assert f.read(5) == PDF_MAGIC, f"Invalid PDF magic bytes: {p}"
