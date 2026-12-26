#!/usr/bin/env python3
"""
Phase 9A -- HDOCK Result Analysis
==================================
Parses HDOCK docking output files and generates a structured report
with binding scores, confidence levels, and interface assessment.

After HDOCK submissions complete, place results in:
  results/docking/run1_TLR4/hdock.out
  results/docking/run2_MHC_I/hdock.out
  results/docking/run3_MHC_II/hdock.out
  results/docking/run4_IgG/hdock.out

Then run: python src/docking_analysis.py
"""

import json
import math
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

ROOT = Path(__file__).parent.parent
DOCKING_DIR = ROOT / "results" / "docking"

RUNS = {
    "run1_TLR4":  {"label": "TLR4/MD-2",     "target_score": -200.0, "epitope": "RS09 adjuvant"},
    "run2_MHC_I": {"label": "HLA-A*02:01",   "target_score": -200.0, "epitope": "RLFRKSNLK / LPFNDGVYF"},
    "run3_MHC_II":{"label": "HLA-DR1",       "target_score": -200.0, "epitope": "QTLLALHRSYLTPGD"},
    "run4_IgG":   {"label": "IgG2a Fab",     "target_score": -200.0, "epitope": "Surface epitopes"},
}

# HDOCKlite standalone output format (9 float columns per line):
#   alpha beta gamma  tx ty tz  score  rmsd  <constant>
#
# The 9th column is the literal value 1.00 in every row of every run (checked
# across 4,392 rows x 8 local runs and the four HDOCK web-server runs). It is
# NOT a confidence score; HDOCKlite emits none. Reading it as one is what put
# "best_confidence": 1.0 into every docking report. Confidence is derived from
# the score instead, by the formula below.
#
# Column 8 (rmsd) is the ligand's displacement from its input coordinates --
# the same value createpl writes as REMARK RMSD. It is NOT the spread between
# docked poses, and must not be reported as pose convergence.
# e.g.:  2.87182  1.17712  0.31091  31.018  10.622  21.873  -287.59  57.51  1.00
HDOCK_LINE = re.compile(
    r"^\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*$",
    re.MULTILINE,
)

# HDOCK confidence score, as defined by the HDOCK authors:
#   confidence = 1 / (1 + exp(0.02 * (score + 150)))
# Above 0.7 the two molecules are very likely to bind, 0.5-0.7 is possible,
# below 0.5 is unlikely. The docking score is in arbitrary units from a
# knowledge-based statistical potential and is not a free energy: do not
# convert it to kcal/mol.
def hdock_confidence(score: float) -> float:
    return round(1.0 / (1.0 + math.exp(0.02 * (score + 150.0))), 3)


def parse_hdock_out(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    models = []
    for rank, m in enumerate(HDOCK_LINE.finditer(text), start=1):
        cols = m.groups()
        score = float(cols[6])
        rmsd = float(cols[7])
        models.append({
            "rank":                   rank,
            "score":                  score,
            "confidence":             hdock_confidence(score),
            "ligand_rmsd_from_input": rmsd,
        })
    return models


def assess_binding(models: list[dict], target_score: float) -> dict:
    if not models:
        return {"status": "NO_DATA", "best_score": None, "verdict": "No results found"}

    best = models[0]
    top5 = [m["score"] for m in models[:5]]
    mean_top5 = round(float(np.mean(top5)), 2)

    # HDOCK guidance: a score below -200 suggests a plausible binding mode.
    # -150 is where the confidence score crosses 0.5 ("unlikely" below that).
    if best["score"] <= target_score:
        verdict = "BINDING_PREDICTED"
    elif best["score"] <= -150.0:
        verdict = "MARGINAL_BINDING"
    else:
        verdict = "WEAK_BINDING"

    return {
        "status":           verdict,
        "best_score":       best["score"],
        "best_confidence":  best["confidence"],
        "mean_top5_score":  mean_top5,
        "target_score":     target_score,
        "n_models":         len(models),
    }


def plot_docking_summary(results: dict, out_path: Path):
    labels = [cfg["label"] for cfg in RUNS.values()]
    best_dgs = []
    colors = []

    for run_key, cfg in RUNS.items():
        r = results.get(run_key, {})
        sc = r.get("best_score")
        best_dgs.append(sc if sc is not None else 0)
        if r.get("status") == "BINDING_PREDICTED":
            colors.append("#4ade80")
        elif r.get("status") == "MARGINAL_BINDING":
            colors.append("#facc15")
        else:
            colors.append("#f87171")

    fig, ax = plt.subplots(figsize=(9, 5), facecolor="#0d0d0d")
    ax.set_facecolor("#0d0d0d")

    x = np.arange(len(labels))
    bars = ax.bar(x, best_dgs, color=colors, alpha=0.85, width=0.5)

    for bar, val in zip(bars, best_dgs):
        if val:
            ax.text(bar.get_x() + bar.get_width() / 2, val - 6,
                    f"{val:.2f}", ha="center", va="top",
                    color="#f1f5f9", fontsize=10, fontweight="bold")

    thresholds = [cfg["target_score"] for cfg in RUNS.values()]
    for xi, thr in zip(x, thresholds):
        ax.hlines(thr, xi - 0.3, xi + 0.3, colors="#f87171",
                  linestyle="--", linewidth=1.2, alpha=0.7)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, color="#cbd5e1", fontsize=10)
    ax.set_ylabel("HDOCK docking score (arbitrary units)", color="#cbd5e1", fontsize=11)
    ax.set_title("v3.1 Vaccine Construct -- HDOCK Binding Summary",
                 color="#f1f5f9", fontsize=12, fontweight="bold")
    ax.tick_params(colors="#94a3b8")
    for spine in ax.spines.values():
        spine.set_edgecolor("#334155")

    from matplotlib.patches import Patch
    legend = [
        Patch(color="#4ade80", alpha=0.85, label="Binding predicted"),
        Patch(color="#facc15", alpha=0.85, label="Marginal"),
        Patch(color="#f87171", alpha=0.85, label="Weak / no data"),
    ]
    ax.legend(handles=legend, facecolor="#1e293b", edgecolor="#334155",
              labelcolor="#cbd5e1", fontsize=9)

    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="#0d0d0d")
    plt.close()
    print(f"Figure: {out_path}")


def run_docking_analysis():
    print("=" * 55)
    print("PHASE 9A -- HDOCK RESULT ANALYSIS")
    print("=" * 55)

    results = {}
    missing = []

    for run_key, cfg in RUNS.items():
        hdock_out = DOCKING_DIR / run_key / "hdock.out"
        if not hdock_out.exists():
            print(f"\n  [{run_key}] hdock.out not found -- submit via HDOCK first")
            missing.append(run_key)
            continue

        models = parse_hdock_out(hdock_out)
        assessment = assess_binding(models, cfg["target_score"])
        results[run_key] = {**assessment, "label": cfg["label"], "epitope": cfg["epitope"]}

        print(f"\n  {cfg['label']} ({cfg['epitope']})")
        print(f"    Best score:       {assessment['best_score']} "
              f"(target: <= {cfg['target_score']})")
        print(f"    Confidence:       {assessment['best_confidence']}")
        print(f"    Mean top-5 score: {assessment['mean_top5_score']}")
        print(f"    Verdict:          {assessment['status']}")

    if missing:
        print(f"\n  Missing runs: {missing}")
        print("  See results/docking/SUBMISSION_GUIDE.md")
        if not results:
            return

    out_json = DOCKING_DIR / "docking_report.json"
    out_json.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nReport: {out_json}")

    plot_docking_summary(results, DOCKING_DIR / "docking_summary.png")

    cleared = [k for k, v in results.items() if v.get("status") == "BINDING_PREDICTED"]
    print(f"\nBinding predicted: {len(cleared)}/{len(results)} targets")
    if len(cleared) == len(RUNS):
        print("ALL TARGETS: structural docking support confirmed -- add to manuscript methods.")
    elif len(cleared) >= 2:
        print("PARTIAL: report successful targets; discuss failures in limitations.")
    else:
        print("WEAK: review poses in ChimeraX before reporting.")

    return results


if __name__ == "__main__":
    run_docking_analysis()
