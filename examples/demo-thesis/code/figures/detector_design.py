"""The detector's design on the home gateway: from packets to an alarm (Chapter 6).

Made with `py <kit>/engine/figures.py make detector_design --kind diagram`."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

plt.style.use(os.environ.get("THESIS_FIGURE_STYLE", "code/figures/thesis.mplstyle"))
out = os.environ.get("THESIS_FIGURE_OUT", "drafts/figures/detector_design.svg")

w, h = plt.rcParams["figure.figsize"]
fig, ax = plt.subplots(figsize=(w, w * 0.32))
ax.set_xlim(0, 10)
ax.set_ylim(0, 3.2)
ax.axis("off")
steps = [("Packets", 0.1), ("Flow\nfeatures", 2.1), ("Log-scale,\nstandardise", 4.1), ("PCA\nerror", 6.1),
         ("Alarm above\nthreshold", 8.1)]
for text, x in steps:
    ax.add_patch(FancyBboxPatch((x, 1.6), 1.7, 1.2, boxstyle="round,pad=0.05", facecolor="white",
                                edgecolor="black", linewidth=0.8))
    ax.text(x + 0.85, 2.2, text, ha="center", va="center")
for (_, x1), (_, x2) in zip(steps, steps[1:]):
    ax.annotate("", xy=(x2 - 0.08, 2.2), xytext=(x1 + 1.78, 2.2),
                arrowprops={"arrowstyle": "->", "linewidth": 0.8})
for x in (4.95, 6.95, 8.95):
    ax.annotate("", xy=(x, 1.5), xytext=(x, 0.95), arrowprops={"arrowstyle": "->", "linewidth": 0.6})
ax.text(6.95, 0.45, "Fitted on benign flows only: the scaling,\nthe components and the threshold",
        ha="center", va="center", style="italic")
fig.savefig(out)
