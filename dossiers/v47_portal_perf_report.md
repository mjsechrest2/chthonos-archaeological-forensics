# CHTHONOS v4.7 — Read-Only Portal Performance Audit

- **Audit Scope:** `docs/index.html` and `docs/data/chthonos_portal_data.json` (**read-only**; zero modifications to `docs/` or `src/build_v2_portal.py`)
- **Catalog Snapshot:** v4.6 (`125` verified discoveries, `1,151` `audit_log` entries, `140` blind validation controls, `19` theaters)

## 1. Current Payload Footprint

| Artifact | On-Disk Raw Bytes | Raw Size (KiB) | Gzip (lvl 6) Bytes | Gzip Size (KiB) | Notes |
|---|---:|---:|---:|---:|---|
| `docs/index.html` | `1,002,120` | `978.6` | `175,792` | `171.7` | Inline JSON in `script[3]` is `885,783 B` (**88.4%** of HTML); app JS in `script[4]` is `61,855 B`; HTML+CSS shell is `~52.7 KiB` |
| `docs/data/chthonos_portal_data.json` | `885,783` | `865.0` | `147,440` | `144.0` | Identical minified JSON embedded inline in `docs/index.html` |

> **Key Bottleneck:** Every visitor currently downloads and parses **`885.8 KiB` of minified JSON synchronously inside `docs/index.html`** before the page completes initial script execution — even if they only inspect the map, summary KPIs, and verified discoveries.

## 2. Top-Level JSON Key Breakdown (`docs/data/chthonos_portal_data.json`)

| Key | Type | Count | Compact Bytes | Share (%) | Pretty Bytes | Dominant Sub-Fields |
|---|---|---:|---:|---:|---:|---|
| `audit_log` | `list` | `1,151` | `464,607` | **52.5%** | `555,537` | `redteam_reason` (`147,895 B`), `region` (`46,952 B`), `scores` (`24,016 B`), `morphology` (`20,243 B`), `redteam_status` (`17,929 B`), `theater` (`17,513 B`), `candidate_id` (`15,300 B`), `country` (`11,688 B`), `lat` (`10,261 B`), `lon` (`10,085 B`) |
| `survivors` | `list` | `125` | `300,260` | **33.9%** | `377,660` | `mundane_null_audit` (`50,059 B`), `redteam_reason` (`46,815 B`), `scores` (`28,596 B`), `registry_vetting` (`23,132 B`), `morphometry` (`12,979 B`), `detector_metrics` (`9,428 B`), `data_sources` (`7,514 B`), `region` (`5,587 B`) |
| `validation` | `dict` | `38` | `74,318` | **8.4%** | `111,691` | `controls` (`42,880 B`, 140 items), `oos_70_total` (`7,555 B`), `roc_curve` (`6,286 B`), `out_of_sample_50` (`5,919 B`), `oos_20_v32` (`3,780 B`) |
| `outreach_theaters` | `list` | `19` | `38,949` | **4.4%** | `47,005` | Theater metadata & contact records |
| `theater_breakdown` | `dict` | `19` | `2,806` | `0.3%` | `3,852` | Aggregate theater counts |
| `master_plates` | `list` | `12` | `2,428` | `0.3%` | `2,789` | Master montage references |
| `summary` | `dict` | `13` | `1,512` | `0.2%` | `1,783` | Headline KPI block |
| `v20_baseline` / `v1_baseline` / meta | `dict/str` | — | `721` | `0.1%` | `819` | Historical baselines & version metadata |
| **Total (key sum)** | — | — | **`885,601`** | **100.0%** | — | `audit_log` + `survivors` = **86.4%** of payload |

`audit_log` breakdown by status: `KILLED_NATURAL` (`555`), `KILLED_MODERN` (`513`), `KILLED_LOW_SNR` (`44`), `PROVISIONAL_HOLD` (`26`), `KILLED_KNOWN` (`13`).

## 3. Scaling Projection (`1,500–2,000+` Audited Records)

Using current average compact record sizes (`audit_log`: **`403.7 B/rec`**, `survivors`: **`2,402.1 B/rec`**):
- **At `1,500` audit records + `150` survivors:** `~1,058 KiB` JSON (`~1.14 MiB` raw `index.html`).
- **At `2,000` audit records + `200` survivors:** `~1,373 KiB` JSON (`~1.45 MiB` raw `index.html`).

## 4. Three Concrete, Safe Optimizations

1. **Lazy-Load `audit_log` (and `validation.controls`) Outside `index.html` (`~507 KiB` immediate cut, ~57% smaller initial payload)**
   - Keep `summary`, `theater_breakdown`, `survivors`, `master_plates`, `outreach_theaters`, and pre-computed `validation` curves inline in `index.html` (or in a small `portal_core.json`), and split `audit_log` (`464.6 KiB`) + `validation.controls` (`42.9 KiB`) into static JSON files (`docs/data/audit_log.json`, `docs/data/validation_controls.json`) fetched on-demand only when the user opens the **Red-Team Audit** or **Validation** tab.
   - **Risk:** Low. Keeps zero-backend GitHub Pages compatibility and preserves full auditability and download links.

2. **Compact / Intern Repeated Fields in `audit_log` (`~35–45%` smaller `audit_log.json` before gzip)**
   - Replace verbose repeated strings (`redteam_status`, `theater`, `country`, `region`) and nested `scores` objects with compact integer dictionary indices or short keys (e.g., `id, r, t, c, g, s, m, bf, p, lat, lon`), expanding them lazily in JS only for the visible table page.
   - **Risk:** Low. Pure serialization change in `build_v2_portal.py` with a 10-line decoder helper; human-readable `chthonos_redteam_audit.json` stays untouched in `data/processed/`.

3. **Trim Duplicate/Verbose Forensic Fields from Initial `survivors` List & Paginate/Virtualize the Audit Table**
   - In `survivors`, `mundane_null_audit` (`50.1 KiB`), `redteam_reason` (`46.8 KiB`), and `registry_vetting` (`23.1 KiB`) total **`120.0 KiB` (40% of `survivors`)** and are only needed inside a candidate's detail drawer — not for map pins or summary cards. Pair this with client-side pagination (e.g., 50 rows/page) on the Red-Team Audit table so the browser never creates `1,500+` DOM `<tr>` nodes at once.
   - **Risk:** Low. Eliminates main-thread layout thrash as the catalog scales past `1,500–2,000+` audited records.
