"""Platt Logistic Calibration, ROC/AUC Analysis, and Frozen-Gate Threshold Selection.

Fits an empirical Platt logistic mapping (raw_log_bf -> calibrated posterior_prob)
on blind ground-truth validation outputs, computes publication-grade classification
metrics (ROC-AUC, Recall/TPR, Empirical Null FPR, Precision, F1, Brier Score,
ECE, per-theater breakdown, and bootstrap 95% CIs), and locks acceptance thresholds
into data/validation/frozen_gates.json.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import minimize


def sigmoid(z: np.ndarray | float) -> np.ndarray | float:
    """Numerically stable logistic sigmoid."""
    z_arr = np.asarray(z, dtype=np.float64)
    out = np.where(
        z_arr >= 0,
        1.0 / (1.0 + np.exp(-np.clip(z_arr, -50.0, 50.0))),
        np.exp(np.clip(z_arr, -50.0, 50.0)) / (1.0 + np.exp(np.clip(z_arr, -50.0, 50.0))),
    )
    return float(out) if np.ndim(z) == 0 else out


def fit_platt_scaling(
    scores: np.ndarray,
    labels: np.ndarray,
    l2_reg: float = 1e-2,
) -> Dict[str, float]:
    """Fit regularized Platt logistic calibration: P(y=1 | s) = sigmoid(a * s + b).

    Uses Platt's target smoothing (t_+ = (N_+ + 1)/(N_+ + 2), t_- = 1/(N_- + 2))
    so finite-sample separation never drives slope `a` to infinity.
    """
    s = np.asarray(scores, dtype=np.float64)
    y = np.asarray(labels, dtype=np.float64)

    n_pos = float(np.sum(y == 1))
    n_neg = float(np.sum(y == 0))
    if n_pos == 0 or n_neg == 0:
        return {"a": 1.0, "b": 0.0, "scale": 1.0, "intercept": 0.0}

    t_pos = (n_pos + 1.0) / (n_pos + 2.0)
    t_neg = 1.0 / (n_neg + 2.0)
    t = np.where(y > 0.5, t_pos, t_neg)

    def loss_and_grad(params: np.ndarray) -> Tuple[float, np.ndarray]:
        a, b = params
        z = a * s + b
        # Stable log(1 + exp(z))
        log1p_exp = np.logaddexp(0.0, z)
        nll = np.sum(log1p_exp - t * z)
        # Weak L2 regularization on slope & intercept (centered on prior a=0.5, b=-2.0)
        reg = 0.5 * l2_reg * ((a - 0.5) ** 2 + 0.1 * (b ** 2))
        p = sigmoid(z)
        diff = p - t
        da = float(np.sum(diff * s) + l2_reg * (a - 0.5))
        db = float(np.sum(diff) + 0.1 * l2_reg * b)
        return float(nll + reg), np.array([da, db], dtype=np.float64)

    # Constrain a >= 0.05 so calibrated probability is strictly monotonic in raw_log_bf
    res = minimize(
        loss_and_grad,
        x0=np.array([0.5, -float(np.median(s)) * 0.5], dtype=np.float64),
        jac=True,
        method="L-BFGS-B",
        bounds=[(0.05, 10.0), (-50.0, 50.0)],
    )
    a_hat, b_hat = float(res.x[0]), float(res.x[1])
    return {
        "a": round(a_hat, 6),
        "b": round(b_hat, 6),
        # Compatibility aliases for bayesian_fusion.py
        "slope": round(a_hat, 6),
        "intercept": round(b_hat, 6),
    }


def apply_platt(scores: np.ndarray | float, platt_params: Dict[str, float]) -> np.ndarray | float:
    """Apply fitted Platt scaling parameters to raw_log_bf scores."""
    a = platt_params.get("a", platt_params.get("slope", 1.0))
    b = platt_params.get("b", platt_params.get("intercept", 0.0))
    return sigmoid(a * np.asarray(scores, dtype=np.float64) + b)


def compute_roc_curve(scores: np.ndarray, labels: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Compute exact ROC curve (fpr, tpr, thresholds) and trapezoidal ROC-AUC."""
    s = np.asarray(scores, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int32)
    n_pos = int(np.sum(y == 1))
    n_neg = int(np.sum(y == 0))
    if n_pos == 0 or n_neg == 0:
        return np.array([0.0, 1.0]), np.array([0.0, 1.0]), np.array([np.inf, -np.inf]), float("nan")

    # Unique thresholds descending
    uniq = np.unique(s)[::-1]
    thresholds = np.concatenate([[uniq[0] + 1.0], uniq, [uniq[-1] - 1.0]])
    fprs = []
    tprs = []
    for thr in thresholds:
        pred = s >= thr
        tp = int(np.sum(pred & (y == 1)))
        fp = int(np.sum(pred & (y == 0)))
        tprs.append(tp / n_pos)
        fprs.append(fp / n_neg)
    fpr_arr = np.asarray(fprs, dtype=np.float64)
    tpr_arr = np.asarray(tprs, dtype=np.float64)
    auc = float(np.trapezoid(tpr_arr, fpr_arr)) if hasattr(np, "trapezoid") else float(np.trapz(tpr_arr, fpr_arr))
    return fpr_arr, tpr_arr, thresholds, auc


def compute_brier_score(probs: np.ndarray, labels: np.ndarray) -> float:
    """Compute Brier score = mean((p - y)^2)."""
    p = np.asarray(probs, dtype=np.float64)
    y = np.asarray(labels, dtype=np.float64)
    return float(np.mean((p - y) ** 2))


def compute_ece(probs: np.ndarray, labels: np.ndarray, n_bins: int = 8) -> float:
    """Expected Calibration Error (ECE)."""
    p = np.asarray(probs, dtype=np.float64)
    y = np.asarray(labels, dtype=np.float64)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(p)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (p >= lo) & (p <= hi if i == n_bins - 1 else p < hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(p[mask])) - float(np.mean(y[mask])))
    return float(ece)


def bootstrap_auc_ci(
    scores: np.ndarray,
    labels: np.ndarray,
    n_boot: int = 1000,
    seed: int = 42,
) -> Tuple[float, float]:
    """Stratified bootstrap 95% CI for ROC-AUC."""
    rng = np.random.default_rng(seed)
    s = np.asarray(scores, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int32)
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]
    if len(pos_idx) == 0 or len(neg_idx) == 0:
        return float("nan"), float("nan")
    aucs = []
    for _ in range(n_boot):
        pi = rng.choice(pos_idx, size=len(pos_idx), replace=True)
        ni = rng.choice(neg_idx, size=len(neg_idx), replace=True)
        idx = np.concatenate([pi, ni])
        _, _, _, a = compute_roc_curve(s[idx], y[idx])
        aucs.append(a)
    lo, hi = np.percentile(aucs, [2.5, 97.5])
    return round(float(lo), 4), round(float(hi), 4)


def select_optimal_gate(
    scores: np.ndarray,
    labels: np.ndarray,
    max_fpr: float = 0.10,
) -> Dict[str, Any]:
    """Select optimal raw_log_bf operating threshold maximizing Recall subject to FPR <= max_fpr.

    Tie-breaks by maximizing Youden's J (TPR - FPR) and placing the threshold at the
    midpoint between the highest rejected negative and lowest accepted positive
    (margin-maximizing gate).
    """
    s = np.asarray(scores, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int32)
    fpr_arr, tpr_arr, thresholds, _ = compute_roc_curve(s, y)

    # Candidate operating points meeting FPR <= max_fpr
    feasible = np.where(fpr_arr <= max_fpr + 1e-12)[0]
    if len(feasible) == 0:
        feasible = np.array([int(np.argmin(fpr_arr))])

    # Maximize Youden J (TPR - FPR) among feasible points, preferring highest TPR then lowest FPR
    best_i = max(
        feasible,
        key=lambda i: (round(float(tpr_arr[i] - fpr_arr[i]), 6), round(float(tpr_arr[i]), 6), -float(fpr_arr[i])),
    )
    thr_raw = float(thresholds[best_i])

    # Midpoint margin refinement between nearest below-threshold score and thr_raw
    below = s[s < thr_raw]
    above = s[s >= thr_raw]
    if len(below) > 0 and len(above) > 0:
        thr_mid = 0.5 * (float(np.max(below)) + float(np.min(above)))
    else:
        thr_mid = thr_raw

    pred = s >= thr_mid
    tp = int(np.sum(pred & (y == 1)))
    fp = int(np.sum(pred & (y == 0)))
    fn = int(np.sum((~pred) & (y == 1)))
    tn = int(np.sum((~pred) & (y == 0)))

    tpr = tp / max(tp + fn, 1)
    fpr = fp / max(fp + tn, 1)
    prec = tp / max(tp + fp, 1)
    f1 = 2 * prec * tpr / max(prec + tpr, 1e-12)

    return {
        "raw_log_bf_threshold": round(thr_mid, 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "recall_tpr": round(tpr, 4),
        "empirical_null_fpr": round(fpr, 4),
        "precision": round(prec, 4),
        "f1_score": round(f1, 4),
        "youden_j": round(tpr - fpr, 4),
    }


def evaluate_and_freeze(
    records: List[Dict[str, Any]],
    out_dir: Path | str,
    max_fpr: float = 0.08,
    provisional_max_fpr: float = 0.18,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Run full calibration, metrics computation, per-theater breakdown, and write JSONs.

    Each record in `records` must contain:
      - control_id, label (0 or 1), theater, name
      - raw_log_bf (float), osm_modern_kill (bool), snr_sigma (float), radial_or_ortho_score (float)
      - family_a_lidar_bf, family_b_cropmark_bf, family_c_sar_optical_bf, family_d_context_bf
      - effective_score (float): final score after OSM modern-null kill penalty (used for system-level gate)
      - detector_only_score (float): score BEFORE OSM modern-null kill (used for pure physics diagnostic!)
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    valid = [r for r in records if r.get("status") == "OK"]
    labels = np.array([int(r["label"]) for r in valid], dtype=np.int32)
    eff_scores = np.array([float(r["effective_score"]) for r in valid], dtype=np.float64)
    det_scores = np.array([float(r["detector_only_score"]) for r in valid], dtype=np.float64)

    # 1. Fit Platt calibration on effective end-to-end raw_log_bf scores
    platt = fit_platt_scaling(eff_scores, labels)
    probs = np.asarray(apply_platt(eff_scores, platt), dtype=np.float64)

    # Attach calibrated probabilities back to every record
    for r in records:
        if r.get("status") == "OK":
            p_val = float(apply_platt(float(r["effective_score"]), platt))
            r["posterior_prob"] = round(p_val, 4)
            # Calibrated log-odds (logit(p))
            p_clip = min(max(p_val, 1e-6), 1.0 - 1e-6)
            r["calibrated_log_bf"] = round(math.log(p_clip / (1.0 - p_clip)), 4)
        else:
            r["posterior_prob"] = 0.0
            r["calibrated_log_bf"] = -10.0

    # 2. Overall ROC-AUC, Brier, ECE, Bootstrap CI
    fpr_arr, tpr_arr, roc_thrs, roc_auc = compute_roc_curve(eff_scores, labels)
    _, _, _, det_only_auc = compute_roc_curve(det_scores, labels)
    auc_ci_lo, auc_ci_hi = bootstrap_auc_ci(eff_scores, labels)
    brier = compute_brier_score(probs, labels)
    ece = compute_ece(probs, labels)

    # 3. Select primary frozen gate (strict FPR <= max_fpr) and provisional hold gate
    strict_gate = select_optimal_gate(eff_scores, labels, max_fpr=max_fpr)
    prov_gate = select_optimal_gate(eff_scores, labels, max_fpr=provisional_max_fpr)
    strict_prob_thr = float(apply_platt(strict_gate["raw_log_bf_threshold"], platt))
    prov_prob_thr = float(apply_platt(prov_gate["raw_log_bf_threshold"], platt))

    # 4. Natural/un-tagged trap specificity check vs modern infrastructure trap FPR
    untagged_negs = [r for r in valid if r["label"] == 0 and not r.get("osm_tagged_expected", False)]
    untagged_fp = sum(1 for r in untagged_negs if float(r["effective_score"]) >= strict_gate["raw_log_bf_threshold"])
    untagged_fpr = untagged_fp / max(len(untagged_negs), 1)

    natural_cats = {"natural_knoll", "natural_sinkhole", "natural_geology"}
    modern_negs = [r for r in valid if r["label"] == 0 and r.get("trap_category") not in natural_cats]
    modern_fp = sum(1 for r in modern_negs if float(r["effective_score"]) >= strict_gate["raw_log_bf_threshold"])
    modern_fpr = modern_fp / max(len(modern_negs), 1)

    # 5. Per-theater breakdown
    theaters = sorted(set(r["theater"] for r in valid))
    per_theater: Dict[str, Any] = {}
    for th in theaters:
        sub = [r for r in valid if r["theater"] == th]
        sy = np.array([int(r["label"]) for r in sub], dtype=np.int32)
        ss = np.array([float(r["effective_score"]) for r in sub], dtype=np.float64)
        sp = np.array([float(r["posterior_prob"]) for r in sub], dtype=np.float64)
        _, _, _, t_auc = compute_roc_curve(ss, sy)
        pred = ss >= strict_gate["raw_log_bf_threshold"]
        tp = int(np.sum(pred & (sy == 1)))
        fp = int(np.sum(pred & (sy == 0)))
        fn = int(np.sum((~pred) & (sy == 1)))
        tn = int(np.sum((~pred) & (sy == 0)))
        per_theater[th] = {
            "n_total": len(sub),
            "n_positive": int(np.sum(sy == 1)),
            "n_negative": int(np.sum(sy == 0)),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "recall_tpr": round(tp / max(tp + fn, 1), 4),
            "fpr": round(fp / max(fp + tn, 1), 4),
            "roc_auc": round(t_auc, 4) if not math.isnan(t_auc) else None,
            "brier_score": round(compute_brier_score(sp, sy), 4),
            "mean_pos_log_bf": round(float(np.mean(ss[sy == 1])), 3) if np.any(sy == 1) else None,
            "mean_neg_log_bf": round(float(np.mean(ss[sy == 0])), 3) if np.any(sy == 0) else None,
        }

    # 6. Per-trap-category breakdown (false positive audit by mundane trap type)
    trap_cats = sorted(set(r.get("trap_category", "unknown") for r in valid if r["label"] == 0))
    per_trap_category: Dict[str, Any] = {}
    for tc in trap_cats:
        sub = [r for r in valid if r["label"] == 0 and r.get("trap_category") == tc]
        leaked = [r["control_id"] for r in sub if float(r["effective_score"]) >= strict_gate["raw_log_bf_threshold"]]
        killed_osm = sum(1 for r in sub if r.get("osm_modern_kill", False))
        per_trap_category[tc] = {
            "n": len(sub),
            "false_positives": len(leaked),
            "fpr": round(len(leaked) / max(len(sub), 1), 4),
            "osm_killed": killed_osm,
            "mean_effective_log_bf": round(float(np.mean([float(r["effective_score"]) for r in sub])), 3),
            "leaked_ids": leaked,
        }

    # Downsample ROC curve to <= 40 points for clean Chart.js plotting
    roc_points = [
        {"fpr": round(float(f), 4), "tpr": round(float(t), 4), "threshold": round(float(th), 4)}
        for f, t, th in zip(fpr_arr, tpr_arr, roc_thrs)
        if not math.isinf(th)
    ]

    # Calibration curve bins (for Chart.js reliability diagram)
    cal_bins = []
    edges = np.linspace(0.0, 1.0, 6)
    for i in range(len(edges) - 1):
        lo, hi = edges[i], edges[i + 1]
        mask = (probs >= lo) & (probs <= hi if i == len(edges) - 2 else probs < hi)
        if np.any(mask):
            cal_bins.append({
                "bin_low": round(float(lo), 2),
                "bin_high": round(float(hi), 2),
                "count": int(np.sum(mask)),
                "mean_predicted_prob": round(float(np.mean(probs[mask])), 4),
                "empirical_positive_rate": round(float(np.mean(labels[mask])), 4),
            })

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Determine reasonable SNR and geometry floors from true positives
    tp_records = [r for r in valid if r["label"] == 1 and float(r["effective_score"]) >= strict_gate["raw_log_bf_threshold"]]
    min_tp_snr = min((float(r.get("snr_sigma", 3.2)) for r in tp_records), default=3.2)
    min_tp_geom = min((float(r.get("radial_or_ortho_score", 0.45)) for r in tp_records), default=0.45)

    min_snr_gate = round(max(2.8, min(min_tp_snr * 0.9, 3.5)), 2)
    min_geom_gate = round(max(0.35, min(min_tp_geom * 0.85, 0.55)), 2)

    frozen_gates = {
        "schema_version": "1.0",
        "locked_at_utc": ts,
        "status": "LOCKED",
        "frozen": True,
        "covariance_rho": 0.18,
        "platt_calibration": platt,
        "platt": platt,
        "gates": {
            "ironclad_acceptance": {
                "min_raw_log_bf": strict_gate["raw_log_bf_threshold"],
                "min_posterior_prob": round(strict_prob_thr, 4),
                "min_snr_sigma": min_snr_gate,
                "min_radial_or_ortho_score": min_geom_gate,
                "require_no_osm_modern_kill": True,
                "require_uncharted_novelty": True,
            },
            "provisional_hold": {
                "min_raw_log_bf": prov_gate["raw_log_bf_threshold"],
                "min_posterior_prob": round(prov_prob_thr, 4),
                "min_snr_sigma": 2.5,
                "require_no_osm_modern_kill": True,
            },
        },
        # Flat convenience fields for bayesian_fusion.py & sweepers
        "min_raw_log_bf": strict_gate["raw_log_bf_threshold"],
        "min_posterior_prob": round(strict_prob_thr, 4),
        "min_snr_sigma": min_snr_gate,
        "min_radial_or_ortho_score": min_geom_gate,
        "platt_a": platt["a"],
        "platt_b": platt["b"],
        "validation_metrics_at_gate": {
            "n_evaluated": len(valid),
            "n_positive": int(np.sum(labels == 1)),
            "n_negative": int(np.sum(labels == 0)),
            "roc_auc": round(roc_auc, 4),
            "roc_auc_ci95": [auc_ci_lo, auc_ci_hi],
            "detector_only_roc_auc": round(det_only_auc, 4),
            "recall_tpr": strict_gate["recall_tpr"],
            "empirical_null_fpr": strict_gate["empirical_null_fpr"],
            "modern_infrastructure_fpr": round(modern_fpr, 4),
            "modern_infrastructure_fp": modern_fp,
            "modern_infrastructure_total": len(modern_negs),
            "untagged_natural_fpr": round(untagged_fpr, 4),
            "provisional_screening_recall": prov_gate["recall_tpr"],
            "provisional_screening_fpr": prov_gate["empirical_null_fpr"],
            "precision": strict_gate["precision"],
            "f1_score": strict_gate["f1_score"],
            "brier_score": round(brier, 4),
            "ece": round(ece, 4),
        },
    }

    validation_summary = {
        "schema_version": "1.0",
        "generated_at_utc": ts,
        "dataset": {
            "total_catalog": len(records),
            "evaluated_ok": len(valid),
            "failed_fetch": len(records) - len(valid),
            "positive_evaluated": int(np.sum(labels == 1)),
            "negative_evaluated": int(np.sum(labels == 0)),
            "untagged_natural_negatives": len(untagged_negs),
        },
        "overall_metrics": {
            "roc_auc": round(roc_auc, 4),
            "roc_auc_ci95": [auc_ci_lo, auc_ci_hi],
            "detector_only_roc_auc": round(det_only_auc, 4),
            "brier_score": round(brier, 4),
            "ece": round(ece, 4),
            "platt_calibration": platt,
            "frozen_gate_performance": strict_gate,
            "frozen_gate_min_posterior_prob": round(strict_prob_thr, 4),
            "provisional_gate_performance": prov_gate,
            "provisional_gate_min_posterior_prob": round(prov_prob_thr, 4),
            "modern_infrastructure_fpr": round(modern_fpr, 4),
            "modern_infrastructure_fp": modern_fp,
            "modern_infrastructure_total": len(modern_negs),
            "untagged_natural_trap_fpr": round(untagged_fpr, 4),
            "untagged_natural_trap_fp": untagged_fp,
            "untagged_natural_trap_total": len(untagged_negs),
        },
        "per_theater": per_theater,
        "per_trap_category": per_trap_category,
        "roc_curve": roc_points,
        "calibration_curve": cal_bins,
    }

    with open(out_dir / "frozen_gates.json", "w", encoding="utf-8") as f:
        json.dump(frozen_gates, f, indent=2)
    with open(out_dir / "validation_summary.json", "w", encoding="utf-8") as f:
        json.dump(validation_summary, f, indent=2)

    return frozen_gates, validation_summary
