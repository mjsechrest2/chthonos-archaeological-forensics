"""Render 6-panel forensic plates and 3x3 triage contact sheets for v3.4 Wave 12 MENA+US."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))
from src.vetting.plate_generator import render_candidate_plate

cands_path = PROJECT_ROOT / "data" / "processed" / "v34_mena_us_wave12_candidates.json"
cands = json.loads(cands_path.read_text(encoding="utf-8"))["candidates"]
out_dir = PROJECT_ROOT / "data" / "processed" / "v34_mena_us_triage_sheets"
out_dir.mkdir(parents=True, exist_ok=True)

for c in cands:
    cid = c["candidate_id"]
    npz = PROJECT_ROOT / c["tile_npz_path"]
    plate = PROJECT_ROOT / c["plate_path"]
    render_candidate_plate(c, npz, plate, dpi=150)
print(f"Rendered {len(cands)} 6-panel plates", flush=True)


def save_sheet(items, out_path, title):
    fig, axes = plt.subplots(3, 3, figsize=(13, 13), facecolor="#0c111b")
    fig.suptitle(title, color="#f1f5f9", fontsize=14, fontweight="bold", y=0.985)
    for idx, ax in enumerate(axes.flat):
        ax.set_facecolor("#131b2b")
        ax.set_xticks([])
        ax.set_yticks([])
        if idx >= len(items):
            ax.axis("off")
            continue
        c = items[idx]
        npz = np.load(PROJECT_ROOT / c["tile_npz_path"], allow_pickle=True)
        if c["theater"] == "MENA_ARID":
            rgb = npz["optical_rgb"]
            h, w = rgb.shape[:2]
            ch, cw = max(16, int(h * 0.58)), max(16, int(w * 0.58))
            y0, x0 = (h - ch) // 2, (w - cw) // 2
            ax.imshow(rgb[y0 : y0 + ch, x0 : x0 + cw])
            # subtle open crosshair
            cy, cx = ch / 2.0, cw / 2.0
            gap = min(ch, cw) * 0.22
            kw = dict(color="#38bdf8", ls="--", lw=0.8, alpha=0.65)
            ax.plot([cx, cx], [0, max(0, cy - gap)], **kw)
            ax.plot([cx, cx], [min(ch - 1, cy + gap), ch - 1], **kw)
            ax.plot([0, max(0, cx - gap)], [cy, cy], **kw)
            ax.plot([min(cw - 1, cx + gap), cw - 1], [cy, cy], **kw)
        else:
            slrm = npz["slrm"]
            lim = max(float(np.nanpercentile(np.abs(slrm), 97)), 0.15)
            ax.imshow(slrm, cmap="RdBu_r", vmin=-lim, vmax=lim)
            h, w = slrm.shape[:2]
            cy, cx = h / 2.0, w / 2.0
            gap = min(h, w) * 0.22
            kw = dict(color="#10b981", ls="--", lw=0.8, alpha=0.65)
            ax.plot([cx, cx], [0, max(0, cy - gap)], **kw)
            ax.plot([cx, cx], [min(h - 1, cy + gap), h - 1], **kw)
            ax.plot([0, max(0, cx - gap)], [cy, cy], **kw)
            ax.plot([min(w - 1, cx + gap), w - 1], [cy, cy], **kw)
        cc = c["country"][:2].upper()
        lbl = (
            f"{c['candidate_id']} | {cc} | {c['morphology']}\n"
            f"BF={c['raw_log_bf']:.2f}  P={c['posterior_prob']:.3f}  d={c['diameter_or_length_m']}m"
        )
        ax.set_title(lbl, color="#e2e8f0", fontsize=8.5, pad=4)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=140, facecolor="#0c111b")
    plt.close(fig)


for i in range(0, len(cands), 9):
    chunk = cands[i : i + 9]
    s_idx = i // 9 + 1
    first_id = chunk[0]["candidate_id"]
    last_id = chunk[-1]["candidate_id"]
    save_sheet(
        chunk,
        out_dir / f"sheet_{s_idx:02d}.jpg",
        f"CHTHONOS v3.4 Wave 12 Triage Sheet {s_idx} ({first_id}..{last_id})",
    )
print("Saved triage sheets:", sorted(p.name for p in out_dir.glob("*.jpg")), flush=True)
