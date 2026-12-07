"""Train a detector on benign flows and score one split (the demo's E1).

    py code/detect.py [--components K] [--percentile P]

Run through `experiments.py run`, which sets THESIS_METHOD (threshold or pca),
THESIS_SEED, THESIS_SPLIT (validation or test) and THESIS_RUN_DIR, where this
writes metrics.json. The data is split by time: the first 60% of the flows
(benign only) trains, the next 20% is validation, the last 20% is test. The
seed draws the 80% of the training flows each run fits on.

- threshold (the baseline): a flow is an attack if its bytes out exceed the
  given percentile of the training flows' bytes out.
- pca: the features are log-scaled and standardised on the training flows; a
  flow's score is its reconstruction error from the first K principal
  components, and a flow is an attack if its score exceeds the given
  percentile of the training scores.
"""
import argparse
import csv
import json
import os
from pathlib import Path

import numpy as np

FEATURES = ["bytes_out", "bytes_in", "packets", "duration_s", "dst_ports", "syn_ratio", "mean_iat_ms",
            "dns_queries"]


def load():
    with open(Path("data") / "synthetic-flows.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    x = np.array([[float(r[k]) for k in FEATURES] for r in rows])
    y = np.array([int(r["attack"]) for r in rows])
    n = len(rows)
    a, b = int(0.6 * n), int(0.8 * n)
    return {"train": (x[:a], y[:a]), "validation": (x[a:b], y[a:b]), "test": (x[b:], y[b:])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--components", type=int, default=4)
    ap.add_argument("--percentile", type=float, default=99.0)
    a = ap.parse_args()
    method, split = os.environ["THESIS_METHOD"], os.environ["THESIS_SPLIT"]
    rng = np.random.default_rng(int(os.environ.get("THESIS_SEED", "0")))
    data = load()
    xtr, _ = data["train"]
    xtr = xtr[rng.choice(len(xtr), int(0.8 * len(xtr)), replace=False)]
    x, y = data[split]
    if method == "threshold":
        train_score, score = xtr[:, 0], x[:, 0]
    elif method == "pca":
        if not 1 <= a.components < len(FEATURES):
            raise ValueError(f"--components must be between 1 and {len(FEATURES) - 1}, not {a.components}")
        ltr, lx = np.log1p(xtr), np.log1p(x)
        mu, sd = ltr.mean(axis=0), ltr.std(axis=0) + 1e-9
        ztr, zx = (ltr - mu) / sd, (lx - mu) / sd
        _, _, vt = np.linalg.svd(ztr, full_matrices=False)
        p = vt[:a.components].T

        def err(z):
            return ((z - z @ p @ p.T) ** 2).sum(axis=1)
        train_score, score = err(ztr), err(zx)
    else:
        raise ValueError(f"unknown method {method}")
    flag = score > np.percentile(train_score, a.percentile)
    tp = int((flag & (y == 1)).sum())
    fp = int((flag & (y == 0)).sum())
    fn = int((~flag & (y == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    fpr = fp / int((y == 0).sum())
    metrics = {"f1": round(f1, 4), "precision": round(precision, 4), "recall": round(recall, 4),
               "fpr": round(fpr, 5), "flows": int(len(y)), "attacks": int(y.sum())}
    print(f"{method} on {split}: " + ", ".join(f"{k} {v}" for k, v in metrics.items()))
    Path(os.environ["THESIS_RUN_DIR"], "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n",
                                                                  encoding="utf-8")


if __name__ == "__main__":
    main()
