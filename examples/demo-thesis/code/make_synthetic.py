"""Make the demo's synthetic home-network flow dataset (D56).

    py code/make_synthetic.py        writes data/synthetic-flows.csv

The data is made up: no capture, no download, no licence, no personal data.
Six fictional devices send flows for two weeks; scans, floods and data
exfiltration are injected after the first eight days. The rows are in time
order, so the plan can split them by time. The same seed gives the same file.
"""
import csv
from pathlib import Path

import numpy as np

SEED = 7
N = 6000                  # flows, in time order
CLEAN = 3600              # the first 60%: benign only, the detectors' training data
ATTACK_SHARE = 0.06       # of the flows after CLEAN
FEATURES = ["bytes_out", "bytes_in", "packets", "duration_s", "dst_ports", "syn_ratio", "mean_iat_ms",
            "dns_queries"]
# (median bytes out, median bytes in, median packets) per fictional device
DEVICES = {"camera": (90_000, 4_000, 120), "speaker": (6_000, 40_000, 60), "plug": (800, 600, 8),
           "thermostat": (1_200, 900, 12), "tv": (15_000, 300_000, 400), "hub": (3_000, 2_500, 30)}


def benign(rng, n):
    names = list(DEVICES)
    dev = rng.integers(0, len(names), n)
    rows = []
    for d in dev:
        bo, bi, pk = DEVICES[names[d]]
        rows.append([bo * rng.lognormal(0, 0.35), bi * rng.lognormal(0, 0.35), pk * rng.lognormal(0, 0.25),
                     rng.gamma(2.0, 4.0), rng.integers(1, 4), rng.beta(2, 30), rng.gamma(3.0, 40.0),
                     rng.poisson(1.5)])
    return rows


def attack(rng, kind):
    if kind == "scan":        # many ports, mostly SYNs, small and fast
        return [rng.normal(2_500, 400), rng.normal(300, 80), rng.normal(180, 30), rng.gamma(2.0, 1.5),
                rng.integers(40, 300), rng.beta(30, 4), rng.gamma(2.0, 3.0), rng.poisson(0.2)]
    if kind == "flood":       # many packets out, few ports
        return [rng.normal(400_000, 60_000), rng.normal(1_000, 200), rng.normal(6_000, 900), rng.gamma(2.0, 6.0),
                rng.integers(1, 3), rng.beta(20, 6), rng.gamma(1.5, 1.0), rng.poisson(0.5)]
    # exfiltration: a device sends far more than it receives, over a long flow, near its normal size
    return [rng.normal(220_000, 50_000), rng.normal(3_000, 600), rng.normal(260, 40), rng.gamma(6.0, 20.0),
            rng.integers(1, 3), rng.beta(2, 30), rng.gamma(3.0, 45.0), rng.poisson(2.0)]


def main():
    rng = np.random.default_rng(SEED)
    rows = [r + [0, "benign"] for r in benign(rng, N)]
    late = np.arange(CLEAN, N)
    hit = rng.choice(late, int(ATTACK_SHARE * len(late)), replace=False)
    kinds = rng.choice(["scan", "flood", "exfiltration"], len(hit), p=[0.4, 0.3, 0.3])
    for i, k in zip(hit, kinds):
        rows[i] = attack(rng, k) + [1, k]
    out = Path("data") / "synthetic-flows.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["flow"] + FEATURES + ["attack", "kind"])
        for n, r in enumerate(rows):
            vals = [max(0.0, float(x)) for x in r[:8]]
            w.writerow([n] + [f"{v:.3f}" for v in vals] + r[8:])
    print(f"wrote {out}: {N} flows, {len(hit)} attacks after flow {CLEAN}")


if __name__ == "__main__":
    main()
