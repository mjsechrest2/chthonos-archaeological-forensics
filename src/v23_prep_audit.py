"""Prepare CHTHONOS v2.3 visual red-team audit:
1. Check >=100m dedup against all 29 existing survivors + pairwise among v2.3 candidates.
2. Render 6-panel plates (docs/plates/CHT-*-3*.jpg) for all 27 v2.3 candidates.
3. Render 3 compact 3x3 contact sheets (VAT | SLRM | Optical) for fast 100% visual triage.
"""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.vetting.plate_generator import load_patch_npz, render_candidate_plate

PROC = ROOT / "data" / "processed"
PLATES_DIR = ROOT / "docs" / "plates"
SHEETS_DIR = PROC / "v23_audit_sheets"
SHEETS_DIR.mkdir(parents=True, exist_ok=True)


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(min(1.0, math.sqrt(a)))


def norm_img(arr, p_lo=2, p_hi=98):
    a = np.asarray(arr, dtype=np.float32)
    if a.ndim == 3:
        if a.max() > 1.5:
            a = a / 255.0
        return np.clip(a, 0.0, 1.0)
    finite = a[np.isfinite(a)]
    if finite.size == 0:
        return np.zeros_like(a)
    lo, hi = np.percentile(finite, [p_lo, p_hi])
    if hi - lo < 1e-6:
        return np.zeros_like(a)
    return np.clip((a - lo) / (hi - lo), 0.0, 1.0)


def render_3x3_sheet(cands, out_path, title):
    # 3 rows x 3 candidates per row; each candidate gets 3 panels (VAT, SLRM, Optical) => 3 rows x 9 cols
    fig, axes = plt.subplots(3, 9, figsize=(27, 10.5), dpi=130)
    fig.patch.set_facecolor("#0b0f17")
    fig.suptitle(title, color="#e6edf3", fontsize=16, fontweight="bold", y=0.985)

    for idx in range(9):
        r = idx // 3
        c_base = (idx % 3) * 3
        ax_vat, ax_slrm, ax_opt = axes[r, c_base], axes[r, c_base + 1], axes[r, c_base + 2]
        if idx >= len(cands):
            for ax in (ax_vat, ax_slrm, ax_opt):
                ax.axis("off")
                ax.set_facecolor("#0b0f17")
            continue

        cand = cands[idx]
        cid = cand["candidate_id"]
        patch = load_patch_npz(ROOT / cand["tile_npz_path"])
        vat = patch.get("vat")
        slrm = patch.get("slrm")
        opt = patch.get("optical_rgb")
        morph = cand["morphology"].replace("_", " ")
        bf = cand["scores"]["raw_log_bf"]
        diam = cand["diameter_or_length_m"]
        rel = cand["relief_amplitude_cm"]

        if vat is not None:
            ax_vat.imshow(norm_img(vat), cmap="gray")
            h, w = vat.shape[:2]
            ax_vat.axhline(h / 2, color="#00e5ff", lw=0.6, alpha=0.55)
            ax_vat.axvline(w / 2, color="#00e5ff", lw=0.6, alpha=0.55)
        ax_vat.set_title(f"{cid} | VAT\n{morph} ({diam:.0f}m, {rel:.0f}cm)", color="#58a6ff", fontsize=9, fontweight="bold", pad=3)

        if slrm is not None:
            vmax = np.percentile(np.abs(slrm[np.isfinite(slrm)]), 98) if np.isfinite(slrm).any() else 1.0
            vmax = max(vmax, 0.1)
            ax_slrm.imshow(slrm, cmap="RdBu_r", vmin=-vmax, vmax=vmax)
            h, w = slrm.shape[:2]
            ax_slrm.axhline(h / 2, color="#00e5ff", lw=0.6, alpha=0.55)
            ax_slrm.axvline(w / 2, color="#00e5ff", lw=0.6, alpha=0.55)
        ax_slrm.set_title(f"SLRM | BF={bf:.2f}\nP={cand['scores']['posterior_prob']:.3f} SNR={cand['scores']['snr_sigma']:.1f}", color="#e6edf3", fontsize=9, pad=3)

        if opt is not None:
            ax_opt.imshow(norm_img(opt))
            h, w = opt.shape[:2]
            ax_opt.axhline(h / 2, color="#ffeb3b", lw=0.6, alpha=0.6)
            ax_opt.axvline(w / 2, color="#ffeb3b", lw=0.6, alpha=0.6)
        ax_opt.set_title(f"Optical | {cand['region'][:22]}\ncanopy={cand['canopy_fraction']:.0%}", color="#a5d6a7", fontsize=9, pad=3)

        for ax in (ax_vat, ax_slrm, ax_opt):
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_edgecolor("#30363d")
                sp.set_linewidth(1.0)

    plt.subplots_adjust(left=0.01, right=0.99, top=0.92, bottom=0.02, wspace=0.08, hspace=0.26)
    fig.savefig(out_path, dpi=130, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    existing = json.loads((PROC / "chthonos_final_survivors.json").read_text(encoding="utf-8"))["candidates"]
    v23 = json.loads((PROC / "v23_goldmine_candidates.json").read_text(encoding="utf-8"))["candidates"]

    print(f"Existing survivors: {len(existing)} | v2.3 candidates: {len(v23)}")
    print("-" * 125)
    print(f"{'ID':<11} {'Theater':<16} {'Morphology':<21} {'Scale':<6} {'Rel':<5} {'BF':<6} {'P':<6} {'SNR':<5} {'Can':<5} {'ExDist':<8} {'SelfDist':<10} {'Reg'}")
    print("-" * 125)

    for i, c in enumerate(v23):
        ex_dists = [(haversine_m(c["lat"], c["lon"], e["lat"], e["lon"]), e["candidate_id"]) for e in existing]
        min_ex, min_ex_id = min(ex_dists, key=lambda x: x[0])

        self_dists = [
            (haversine_m(c["lat"], c["lon"], o["lat"], o["lon"]), o["candidate_id"])
            for j, o in enumerate(v23) if j != i
        ]
        min_self, min_self_id = min(self_dists, key=lambda x: x[0])

        reg = c.get("registry_vetting", {})
        reg_str = f"wd={reg.get('wikidata_nearest_m')} osm={reg.get('osm_historic_nearest_m')}"
        print(
            f"{c['candidate_id']:<11} {c['theater'][:15]:<16} {c['morphology']:<21} "
            f"{c['diameter_or_length_m']:<6.0f} {c['relief_amplitude_cm']:<5.0f} "
            f"{c['scores']['raw_log_bf']:<6.2f} {c['scores']['posterior_prob']:<6.3f} "
            f"{c['scores']['snr_sigma']:<5.1f} {c['canopy_fraction']:<5.2f} "
            f"{min_ex:<7.0f}m {min_self:<6.0f}m({min_self_id[-3:]}) {reg_str}"
        )

    # Render all 27 6-panel plates
    print("\nRendering 27 6-panel plates...")
    for c in v23:
        cid = c["candidate_id"]
        npz = ROOT / c["tile_npz_path"]
        out = PLATES_DIR / f"{cid}.jpg"
        render_candidate_plate(c, npz, out, dpi=150)
    print("Done rendering 27 6-panel plates.")

    # Render 3 compact 3x3 contact sheets
    for s_idx in range(3):
        chunk = v23[s_idx * 9 : (s_idx + 1) * 9]
        out_sheet = SHEETS_DIR / f"v23_sheet_{s_idx + 1}.jpg"
        render_3x3_sheet(chunk, out_sheet, f"CHTHONOS v2.3 VISUAL RED-TEAM TRIAGE — SHEET {s_idx + 1}/3 ({len(chunk)} candidates)")
        print(f"Wrote {out_sheet}")


if __name__ == "__main__":
    main()
