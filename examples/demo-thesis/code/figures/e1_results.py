"""F1 and false positive rate of each method of E1 on the synthetic test split, with the spread over seeds.

Made with `py <kit>/engine/figures.py make e1_results`, which records its inputs (the runs of E1)."""
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402

plt.style.use(os.environ.get("THESIS_FIGURE_STYLE", "code/figures/thesis.mplstyle"))
out = os.environ.get("THESIS_FIGURE_OUT", "drafts/figures/e1_results.svg")

# The counted runs of E1 on the test split: status ok, not excluded.
runs = {}
for d in sorted(Path("experiments/runs").glob("*-e1-*")):
    info = yaml.safe_load((d / "run.yaml").read_text(encoding="utf-8"))
    if info["status"] != "ok" or info["split"] != "test" or (d / "excluded.yaml").exists():
        continue
    m = json.loads((d / "metrics.json").read_text(encoding="utf-8"))
    runs.setdefault(info["method"], []).append(m)

methods = ["threshold", "pca"]
labels = {"threshold": "Byte threshold\n(baseline)", "pca": "PCA, K = 2"}
fig, axes = plt.subplots(1, 2)
for ax, metric, title in ((axes[0], "f1", "F1 score"), (axes[1], "fpr", "False positive rate (%)")):
    scale = 100 if metric == "fpr" else 1          # the false positive rate in percent
    vals = [[r[metric] * scale for r in runs[m]] for m in methods]
    mean = [np.mean(v) for v in vals]
    std = [np.std(v, ddof=1) for v in vals]
    ax.bar(range(len(methods)), mean, yerr=std, capsize=3, color=["#E69F00", "#0072B2"],
           edgecolor="black", linewidth=0.6)
    ax.set_xticks(range(len(methods)), [labels[m] for m in methods])
    ax.set_title(title)
    ax.set_ylim(0, 1.0 if metric == "f1" else 2.0)
    ax.grid(axis="x", visible=False)
axes[1].axhline(1.0, color="black", linestyle=(0, (2, 2)), linewidth=1)
axes[1].text(1.45, 1.03, "1% target", ha="right", va="bottom")
fig.savefig(out)
