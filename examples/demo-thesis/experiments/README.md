# Experiments

Made by agentic-thesis-kit (D47-D49). `plan.md` is the plan, written before the
runs. `runs/` has one folder per run, recorded by `experiments.py run` (on this
computer) or `experiments.py import` (a run made elsewhere):

- `run.yaml`: the experiment, method, seed, split and settings; the command; the
  code's commit and whether it had uncommitted changes; the datasets' hashes; the
  environment; when it ran and how long; its status (ok, failed or stopped).
- `metrics.json`: the numbers the command wrote, `{"f1": 0.91, ...}`.
- `log.txt`: what the command printed.
- `excluded.yaml`, only for a run that should not count, with the reason.

A run folder is read-only once recorded, and no run is ever deleted. A result in
a draft names its run: `0.94 [RUN: E1/pca f1 mean]`, and tables come from
`experiments.py table`. `experiments.py check` compares every one with the runs.
