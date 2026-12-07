# Chapter 7: Implementation and Results

<!--
Demo thesis, an excerpt of Chapter 7 (D56). Fictional thesis; the data is
synthetic, made by code/make_synthetic.py, so these results show the method,
not the detector's performance on real traffic.
Every result carries its run ([RUN: ...]) or comes from experiments.py table;
experiments.py check compares each one with experiments/runs/.
The [AUTHORS: ...] places are the students' to fill: the draft is not placed
until they are.
-->

## 7.1 Detection on Synthetic Data

This section reports the pilot experiment E1 of the experiment plan, run on synthetic home-network flows made for this demo, before the public datasets. The flows were split by time; the detectors were fitted on the benign flows of the first part, their settings were chosen on the validation part, and the test part was scored once those choices were fixed.

The number of principal components was chosen on the validation split: with two components the detector reached an F1 score of 0.920 [RUN: 2026-12-07-e1-pca-k2-s0-validation f1], against 0.830 [RUN: 2026-12-07-e1-pca-k4-s0-validation f1] with four. A first try with eight components failed, because the flows have only eight features; the run is kept in the record as failed.

[XREF: Table 7-1] lists the results on the test split. With two components, the detector reached an F1 score of 0.926 [RUN: E1/pca f1 mean] ± 0.022 [RUN: E1/pca f1 std] over 3 [RUN: E1/pca f1 n] seeds, against 0.706 [RUN: E1/threshold f1 mean] for the byte threshold. It found almost every attack in the test split: its recall was 0.987 [RUN: E1/pca recall mean]. The byte threshold gave the same result on every seed, because the same flows exceeded its percentile each time.

<!-- RUNTABLE: E1 split=test metrics=f1,precision,recall,fpr digits=3 -->
[TABLE 7-1: caption=Detection on the synthetic test split: mean ± standard deviation over three seeds]
| Method | f1 | precision | recall | fpr | Runs |
|---|---|---|---|---|---|
| threshold | 0.706 ± 0.000 | 0.774 ± 0.000 | 0.649 ± 0.000 | 0.012 ± 0.000 | 3 |
| pca | 0.926 ± 0.022 | 0.874 ± 0.041 | 0.987 ± 0.014 | 0.009 ± 0.004 | 3 |
[/TABLE]

The false positive rate matters as much as the F1 score on a home gateway, where every false alarm reaches the user. [XREF: Figure 7-1] compares both. The detector's false positive rate was 0.9% [RUN: E1/pca fpr mean] on average, below the one-percent target of the plan, but one of the three seeds reached 1.3% [RUN: 2026-12-07-e1-pca-s0 fpr]. The byte threshold's was 1.2% [RUN: E1/threshold fpr mean].

[FIGURE 7-1: file=drafts/figures/e1_results.svg | caption=The F1 score and the false positive rate of each method on the synthetic test split, with the standard deviation over three seeds.]

[AUTHORS: what these results mean for RQ1 and RQ3, given that the data is synthetic, and whether one seed above the target meets the plan's condition.]

[AUTHORS: the throughput on the gateway board (experiment E2, RQ2), once the board is chosen and E2 is run.]

## Changes

- 2026-12-07: written from the runs of E1 (experiments/runs/); every result checked with experiments.py check.

## Notes

- The data is synthetic (data/datasets.yaml): six fictional devices, with scans, floods and exfiltration injected.
- E2 is planned and has no runs yet.
