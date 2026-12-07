# Experiment plan

Written before the runs (D47). One entry per experiment, `## E<n>. Title`, with
every field filled. Name the methods, metrics and datasets in backticks: the
runs use the same names. `Decides on` is the split that picks settings and
models: validation, never test. A change after a run of the experiment is a
dated line under the entry's `### Changes`, with the reason; never a silent edit.

Made and checked with `py <kit>/engine/experiments.py plan` and `... check`.

## E1. A small unsupervised detector against a byte-count threshold

- **Question:** RQ1 (how small a detector still finds the attacks) and RQ3 (how often it raises a false alarm), here on synthetic data only, as a pilot before the public datasets
- **Hypothesis:** a principal-component detector trained on benign flows finds more of the attacks than a threshold on bytes out, at a false positive rate no higher than 1%.
- **Data:** `synthetic-flows`
- **Split:** by time: the first 60% of the flows (benign only) trains, the next 20% is validation, the last 20% is test
- **Baselines:** `threshold`: a flow is an attack if its bytes out exceed the 99th percentile of the training flows' bytes out
- **Method:** `pca`: the reconstruction error from the first K principal components of the log-scaled, standardised features; a flow is an attack if its error exceeds the 99th percentile of the training errors. K is chosen on validation from 2 and 4.
- **Metrics:** `f1`, `precision`, `recall`, `fpr` (false positive rate on benign flows)
- **Seeds:** 0, 1, 2 (each run fits on a different 80% of the training flows)
- **Decides on:** validation
- **Answers the question if:** `pca`'s mean F1 on the test split is higher than `threshold`'s over the three seeds, with `fpr` at or below 0.01

### Changes

- 2026-12-07: K fixed at 2, chosen on validation with seed 0: F1 0.920 with K = 2 against 0.830 with K = 4 (runs `2026-12-07-e1-pca-k2-s0-validation` and `2026-12-07-e1-pca-k4-s0-validation`). A first try with K = 8 failed: the features allow at most 7 (`2026-12-07-e1-pca-k8-s0-validation`). The test split was run after this choice.

## E2. Throughput on the gateway board

- **Question:** RQ2
- **Hypothesis:** the detector of E1 scores at least 1,000 flows per second on a Raspberry Pi-class board, with the CPU below 50%.
- **Data:** `synthetic-flows`, replayed at increasing rates
- **Split:** the test split of E1, replayed; no training on the board
- **Baselines:** `threshold`: the same baseline as E1, on the same board
- **Method:** `pca`: the detector of E1 with the K it chose
- **Metrics:** `flows_per_s`, `cpu_percent`, `memory_mb`
- **Seeds:** 0, 1, 2 (three replays)
- **Decides on:** validation (no setting is chosen here: the settings come from E1)
- **Answers the question if:** `pca` keeps up with 1,000 flows per second below 50% CPU on all three replays

### Changes

- 2026-12-07: planned; it waits for the board, which the students have not chosen yet (see the note at the end of Chapter 1).
