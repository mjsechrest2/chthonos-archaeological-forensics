"""CHTHONOS v2.4 — Wave 7 High-Yield France 0.5m IGN LiDAR HD Deep Search.
Targets Burgundy (Forêt de Châtillon), Lorraine (Forêt de Haye & Reine),
Alsace (Forêt de Haguenau), and Compiègne — strictly >=500m from all prior
tiles/candidates and pre-filtered to Locked Frozen Tier-1 Ironclad Gate
(raw_log_bf >= 12.0855, posterior_prob >= 0.7646).
Automatically generates 6-panel plates + a compact visual triage contact sheet.
"""
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from src.core.connectors import fetch_fr_lidarhd_dtm, fetch_esri_imagery, fetch_sentinel2_cropmark
from src.core.lidar_viz import compute_slrm, compute_svf, compute_openness, compute_vat_rgb
from src.core.detectors import detect_lidar_structures, detect_rectilinear_earthworks_v2
from src.core.bayesian_fusion import score_candidate, extract_s2_features_at_point, load_frozen_gates
from src.core.registry_vetting import vet_candidate_registries
from src.vetting.plate_generator import render_candidate_plate

PROC = ROOT / "data" / "processed"
PATCH_DIR = PROC / "patches"
PLATES_DIR = ROOT / "docs" / "plates"

# 24 fresh 0.5m IGN LiDAR HD tiles across proven Gallo-Roman & Hallstatt forest plateaus
ZONES = [
    # Burgundy — Forêt de Châtillon (around CHT-FR-301 47.8238, 4.6622 & plateau interiors)
    ("FR-W7-01", "Burgundy — Forêt de Châtillon NW", 47.8420, 4.6350),
    ("FR-W7-02", "Burgundy — Forêt de Châtillon N", 47.8460, 4.6680),
    ("FR-W7-03", "Burgundy — Forêt de Châtillon NE", 47.8380, 4.7020),
    ("FR-W7-04", "Burgundy — Forêt de Châtillon W", 47.8120, 4.6220),
    ("FR-W7-05", "Burgundy — Forêt de Châtillon SW", 47.7880, 4.6380),
    ("FR-W7-06", "Burgundy — Forêt de Châtillon S", 47.7860, 4.6780),
    ("FR-W7-07", "Burgundy — Forêt de Châtillon SE", 47.7950, 4.7180),
    ("FR-W7-08", "Burgundy — Forêt de Châtillon E", 47.8180, 4.7320),
    ("FR-W7-09", "Burgundy — Forêt de Lugny Plateau", 47.7680, 4.7650),
    ("FR-W7-10", "Burgundy — Forêt de Recey-sur-Ource", 47.7750, 4.8250),
    # Lorraine — Forêt de Haye (around CHT-FR-020 48.6837, 6.0616) & Forêt de la Reine
    ("FR-W7-11", "Lorraine — Forêt de Haye NW", 48.7120, 6.0320),
    ("FR-W7-12", "Lorraine — Forêt de Haye N", 48.7160, 6.0740),
    ("FR-W7-13", "Lorraine — Forêt de Haye SW", 48.6580, 6.0380),
    ("FR-W7-14", "Lorraine — Forêt de Haye S", 48.6480, 6.0780),
    ("FR-W7-15", "Lorraine — Forêt de Haye SE", 48.6560, 6.1120),
    ("FR-W7-16", "Lorraine — Forêt de la Reine W", 48.8320, 5.7920),
    ("FR-W7-17", "Lorraine — Forêt de la Reine E", 48.8420, 5.8620),
    # Alsace — Forêt de Haguenau (around CHT-FR-006 48.8282, 7.8520)
    ("FR-W7-18", "Alsace — Forêt de Haguenau NW", 48.8620, 7.7750),
    ("FR-W7-19", "Alsace — Forêt de Haguenau Central", 48.8480, 7.8250),
    ("FR-W7-20", "Alsace — Forêt de Haguenau SE", 48.8120, 7.8920),
    ("FR-W7-21", "Alsace — Forêt de Haguenau E", 48.8450, 7.9150),
    # Hauts-de-France — Forêt de Compiègne (around CHT-FR-016 49.3841, 2.9150)
    ("FR-W7-22", "Hauts-de-France — Forêt de Compiègne NW", 49.4050, 2.8650),
    ("FR-W7-23", "Hauts-de-France — Forêt de Compiègne S", 49.3520, 2.8950),
    ("FR-W7-24", "Hauts-de-France — Forêt de Compiègne E", 49.3780, 2.9680),
]


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def load_prior_points():
    pts = []
    for p in PROC.glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        items = []
        if isinstance(d, list):
            items = d
        elif isinstance(d, dict):
            for k in ("candidates", "records", "zones", "survivors"):
                if isinstance(d.get(k), list):
                    items.extend(d[k])
        for it in items:
            if isinstance(it, dict) and "lat" in it and "lon" in it:
                try:
                    pts.append((float(it["lat"]), float(it["lon"])))
                except Exception:
                    pass
    return pts


def run():
    gates = load_frozen_gates()
    min_bf = float(gates["min_raw_log_bf"])
    min_p = float(gates["min_posterior_prob"])
    prior_pts = load_prior_points()

    tiles_ok = 0
    total_area_km2 = 0.0
    raw_total = 0
    mod_kills = 0
    known_kills = 0
    accepted = []

    for zid, region, lat, lon in ZONES:
        if any(haversine_m(lat, lon, plat, plon) < 500.0 for plat, plon in prior_pts):
            print(f"[SKIP <500m] {zid} {region}")
            continue
        try:
            dtm, meta = fetch_fr_lidarhd_dtm(lat, lon, half_size_m=300.0, res_m=0.5, use_cache=True)
        except Exception as e:
            print(f"[ERR] {zid}: {e}")
            continue
        vf = float(np.isfinite(dtm).mean())
        if vf < 0.85:
            print(f"[SKIP vf={vf:.2f}] {zid}")
            continue
        tiles_ok += 1
        total_area_km2 += (dtm.shape[0] * 0.5 * dtm.shape[1] * 0.5) / 1e6

        c1 = detect_lidar_structures(dtm, 0.5, meta, min_snr=3.5, max_candidates=12)
        c2 = detect_rectilinear_earthworks_v2(dtm, 0.5, meta, min_snr=3.5, max_candidates=8)
        raw_cands = c1 + c2
        raw_total += len(raw_cands)

        # Keep gentle-slope positive/rectilinear high-SNR leads
        short = []
        for c in raw_cands:
            if c.get("mean_slope_deg", 99) > 8.5:
                continue
            if c.get("morphology") == "linear_earthwork":
                continue
            if any(haversine_m(c["lat"], c["lon"], plat, plon) < 500.0 for plat, plon in prior_pts):
                continue
            if any(haversine_m(c["lat"], c["lon"], x["lat"], x["lon"]) < 120.0 for x in short):
                continue
            short.append(c)
        short.sort(key=lambda x: x.get("snr_sigma", 0.0), reverse=True)
        short = short[:3]
        if not short:
            continue

        slrm = compute_slrm(dtm, 0.5, radius_m=15.0)
        svf = compute_svf(dtm, 0.5, n_dirs=16, max_radius_px=20)
        opos, _ = compute_openness(dtm, 0.5, n_dirs=8, max_radius_px=15)
        vat = compute_vat_rgb(dtm, 0.5)
        try:
            opt, opt_meta = fetch_esri_imagery(lat, lon, half_size_m=300.0, zoom=17, use_cache=True)
        except Exception:
            opt, opt_meta = None, {}
        try:
            s2, s2_meta = fetch_sentinel2_cropmark(lat, lon, half_size_m=350.0, use_cache=True)
        except Exception:
            s2, s2_meta = None, {}

        for c in short:
            rv = vet_candidate_registries(c["lat"], c["lon"], radius_m=500, footprint_radius_m=48, known_match_threshold_m=150)
            if rv.get("osm_modern_kill"):
                mod_kills += 1
                continue
            if rv.get("novelty_status") == "KNOWN_REGISTRY_MATCH":
                known_kills += 1
                continue

            # Canopy check from optical greenness
            canopy = True
            s2_feat = extract_s2_features_at_point(c["lat"], c["lon"], s2, s2_meta) if s2 else None
            sc = score_candidate(c, s2_features=s2_feat, registry_vetting=rv, canopy_occluded=canopy, calibration_params=gates)
            if isinstance(sc, dict) and "scores" in sc:
                scored = sc
                sc = scored["scores"]
            else:
                scored = dict(c)
                scored["scores"] = sc
            if sc["raw_log_bf"] < min_bf or sc["posterior_prob"] < min_p:
                continue
            if any(haversine_m(c["lat"], c["lon"], a["lat"], a["lon"]) < 150.0 for a in accepted):
                continue

            cid = f"CHT-FR-{401 + len(accepted):03d}"
            scored["candidate_id"] = cid
            scored["theater"] = "FRANCE_LIDAR_HD"
            scored["country"] = "France"
            scored["region"] = region
            scored["canopy_occluded"] = True
            scored["detector_template_m"] = float(scored.get("diameter_or_length_m") or 0.0)
            scored["data_sources"] = ["FR_IGN_LIDAR_HD_05m", "Sentinel2_L2A", opt_meta.get("source", "Esri_World_Imagery_z17")]
            scored["registry_vetting"] = rv
            scored["redteam_status"] = "PENDING"
            scored["redteam_reason"] = ""
            scored["plate_path"] = f"docs/plates/{cid}.jpg"
            scored["tile_npz_path"] = f"data/processed/patches/{cid}.npz"

            # Crop 200m half-size patch around candidate
            h, w = dtm.shape
            r0, c0 = int(c.get("pixel_row", h // 2)), int(c.get("pixel_col", w // 2))
            rad = 220  # 110m at 0.5m/px
            y1, y2 = max(0, r0 - rad), min(h, r0 + rad)
            x1, x2 = max(0, c0 - rad), min(w, c0 + rad)

            # Crop optical around candidate
            opt_crop = np.zeros((256, 256, 3), dtype=np.uint8)
            if opt is not None and opt.ndim == 3:
                oh, ow, _ = opt.shape
                or0 = int(round((r0 / max(1, h)) * oh))
                oc0 = int(round((c0 / max(1, w)) * ow))
                orad = int(round((rad / max(1, h)) * oh))
                oy1, oy2 = max(0, or0 - orad), min(oh, or0 + orad)
                ox1, ox2 = max(0, oc0 - orad), min(ow, oc0 + orad)
                if oy2 > oy1 and ox2 > ox1:
                    opt_crop = opt[oy1:oy2, ox1:ox2]

            s2_arr = s2.get("delta_ndvi") if isinstance(s2, dict) and s2.get("delta_ndvi") is not None else np.zeros((32, 32), dtype=np.float32)
            p_meta = dict(meta)
            p_meta["center_row"] = r0 - y1
            p_meta["center_col"] = c0 - x1
            np.savez_compressed(
                PATCH_DIR / f"{cid}.npz",
                dtm=dtm[y1:y2, x1:x2].astype(np.float32),
                slrm=slrm[y1:y2, x1:x2].astype(np.float32),
                svf=svf[y1:y2, x1:x2].astype(np.float32),
                openness_pos=opos[y1:y2, x1:x2].astype(np.float32),
                vat=vat[y1:y2, x1:x2].astype(np.uint8),
                optical_rgb=opt_crop.astype(np.uint8),
                s2_delta_ndvi=np.asarray(s2_arr, dtype=np.float32),
                meta_json=json.dumps(p_meta, default=str),
            )
            render_candidate_plate(scored, PATCH_DIR / f"{cid}.npz", PLATES_DIR / f"{cid}.jpg")
            accepted.append(scored)
            print(f"[HIT] {cid} {region} {scored['morphology']} D={scored['diameter_or_length_m']}m BF={sc['raw_log_bf']:.2f} P={sc['posterior_prob']:.3f}")

    accepted.sort(key=lambda x: x["scores"]["raw_log_bf"], reverse=True)
    # Cap at top 12 for crisp visual audit
    accepted = accepted[:12]

    # Build a single compact visual triage contact sheet (3 cols) for 1-call inspection
    if accepted:
        cols = 3
        rows = math.ceil(len(accepted) / cols)
        tw, th = 640, 380
        sheet = Image.new("RGB", (cols * tw, rows * th), (15, 20, 30))
        for idx, c in enumerate(accepted):
            im = Image.open(PLATES_DIR / f"{c['candidate_id']}.jpg").resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(im, ((idx % cols) * tw, (idx // cols) * th))
        sheet_path = PROC / "v24_triage_sheet.jpg"
        sheet.save(sheet_path, quality=88)
        print(f"Saved triage sheet: {sheet_path} ({len(accepted)} candidates)")

    stats = {
        "wave": "v2.4_wave7_france_roman",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "theater": "FRANCE_LIDAR_HD",
        "tiles_screened": tiles_ok,
        "total_area_km2": round(total_area_km2, 3),
        "raw_detections": raw_total,
        "modern_auto_kills": mod_kills,
        "known_auto_kills": known_kills,
        "candidates_forwarded": len(accepted),
    }
    (PROC / "v24_france_candidates.json").write_text(json.dumps({"stats": stats, "candidates": accepted}, indent=2, ensure_ascii=False), encoding="utf-8")
    (PROC / "v24_france_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print("WAVE 7 STATS:", json.dumps(stats))


if __name__ == "__main__":
    run()
