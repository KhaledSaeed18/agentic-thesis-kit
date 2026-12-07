"""Experiments: the plan, the datasets, one read-only folder per run, result tables, and the check (D46-D50).

Run it inside a workspace (the folder with thesis.yaml), with `py` on Windows:

  plan "TITLE" [--question RQ]   an experiment's skeleton E<n> in experiments/plan.md (never overwrites)
  dataset add NAME FILE... --source T --licence T --personal yes|no [--version V] [--get T]
                                 register a dataset in data/datasets.yaml, with its files' SHA-256
  run E1 --method M [--seed N] [--split validation|test] [--set K=V ...] [--slug S] -- COMMAND ...
                                 run a command on this computer and record it in experiments/runs/
                                 (the command writes metrics.json into $THESIS_RUN_DIR)
  import E1 --method M --metrics FILE [--seed N] [--split S] [--log FILE] [--command T]
         [--commit SHA] [--where T] [--date D] [--set K=V ...] [--slug S]
                                 record a run made elsewhere; what is not given is `unknown`
  exclude RUN --reason TEXT      mark a run that should not count (it is never deleted)
  runs [E1]                      list the runs
  table E1 --metrics M,M [--split test] [--digits 3] [--id N-M] [--caption T]
                                 a result table from the runs, as a [TABLE] block for a draft
  check                          check the plan, the datasets, the runs and every result in the drafts
                                 (never edits)

A result in a draft carries its source: `0.94 [RUN: E1/pca f1 mean]` (the group's
mean on the test split; also std, min, max, n; `E1/pca@validation` for another
split) or `0.94 [RUN: 2026-12-10-e1-pca-s0 f1]` (one run). A table made by
`table` keeps a `<!-- RUNTABLE: ... -->` line above it, so `check` can recompute
every cell. Every command that edits adds a dated line to log/CHANGELOG.md.
Exit status: 0 done, 1 something to check (listed), 2 the command could not run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.metadata as md
import json
import math
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

from supervisor import FILL, FIELD, COMMENT, norm, open_workspace, sha256, slug  # noqa: E402

PLAN_FIELDS = ["Question", "Hypothesis", "Data", "Split", "Baselines", "Method", "Metrics", "Seeds",
               "Decides on", "Answers the question if"]
SPLITS = ("validation", "test", "train", "all")
STATUSES = ("ok", "failed", "stopped")
STATS = ("mean", "std", "min", "max", "n")
UNKNOWN = "unknown"
PACKAGES = ("numpy", "scipy", "pandas", "scikit-learn", "torch", "tensorflow", "xgboost", "lightgbm",
            "matplotlib")

ENTRY = re.compile(r"^## (E\d+)\.\s*(.*)$")
NAME = re.compile(r"`([^`]+)`")
RUN_DIR = re.compile(r"^\d{4}-\d{2}-\d{2}-e\d+-[a-z0-9][a-z0-9-]*$")
NUM = r"(-?\d+(?:\.\d+)?)"
RUN_MARK = re.compile(NUM + r"\s*(%?)\s*\[RUN:\s*([^\]]+?)\s*\]")
ANY_RUN_MARK = re.compile(r"\[RUN:[^\]]*\]")
RUNTABLE = re.compile(r"<!--\s*RUNTABLE:\s*(.+?)\s*-->")
CELL = re.compile(r"^\s*" + NUM + r"(?:\s*±\s*" + NUM + r")?\s*$")

PLAN_HEAD = """# Experiment plan

Written before the runs (D47). One entry per experiment, `## E<n>. Title`, with
every field filled. Name the methods, metrics and datasets in backticks: the
runs use the same names. `Decides on` is the split that picks settings and
models: validation, never test. A change after a run of the experiment is a
dated line under the entry's `### Changes`, with the reason; never a silent edit.

Made and checked with `py <kit>/engine/experiments.py plan` and `... check`.
"""

ENTRY_TEXT = """
## {eid}. {title}

- **Question:** {question}
- **Hypothesis:** (fill in)
- **Data:** (fill in: datasets from data/datasets.yaml, in backticks)
- **Split:** (fill in: how the data is split into train, validation and test)
- **Baselines:** (fill in: each baseline in backticks, with its settings)
- **Method:** (fill in: the method in backticks, with its settings)
- **Metrics:** (fill in: in backticks, for example `f1`)
- **Seeds:** (fill in: for example 0, 1, 2)
- **Decides on:** validation
- **Answers the question if:** (fill in)

### Changes

"""

DATASETS_HEAD = """# Datasets (D46): where each comes from, its licence, its files' SHA-256, and
# whether it holds personal data. The data itself stays in data/, out of git.
# Add one with `py <kit>/engine/experiments.py dataset add`.
"""

README = """# Experiments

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
"""


# ---------------------------------------------------------------- helpers
def fmt(x: float, digits: int) -> str:
    return f"{x:.{digits}f}"


def decimals(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def matches(printed: str, value: float) -> bool:
    """A printed number matches a value when the value rounds to it."""
    d = decimals(printed)
    return abs(float(printed) - value) <= 0.5 * 10 ** -d + 1e-9


def stats(values: list[float]) -> dict:
    n = len(values)
    mean = sum(values) / n
    std = math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1)) if n > 1 else 0.0
    return {"mean": mean, "std": std, "min": min(values), "max": max(values), "n": float(n)}


def names(text: str) -> list[str]:
    return [n.strip() for n in NAME.findall(text or "")]


def git(args: list[str], cwd: Path) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def set_pairs(items: list[str] | None) -> dict:
    out = {}
    for it in items or []:
        if "=" not in it:
            raise ValueError(f"--set needs KEY=VALUE, not {it!r}")
        k, v = it.split("=", 1)
        try:
            out[k.strip()] = yaml.safe_load(v)
        except yaml.YAMLError:
            out[k.strip()] = v
    return out


def lf_endings(path: Path) -> None:
    """Store a text record with LF line endings, as Git keeps it, so it reads the same on every computer."""
    if path.is_file():
        b = path.read_bytes()
        if b"\0" not in b and b"\r\n" in b:
            path.write_bytes(b.replace(b"\r\n", b"\n"))


def read_only(folder: Path) -> None:
    for p in folder.rglob("*"):
        if p.is_file():
            os.chmod(p, stat.S_IREAD)


def environment() -> dict:
    pk = {}
    for name in PACKAGES:
        try:
            pk[name] = md.version(name)
        except md.PackageNotFoundError:
            pass
    gpu = UNKNOWN
    if shutil.which("nvidia-smi"):
        try:
            r = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                               capture_output=True, text=True, timeout=10)
            gpu = r.stdout.strip().splitlines()[0] if r.returncode == 0 and r.stdout.strip() else "none"
        except (OSError, subprocess.SubprocessError, IndexError):
            pass
    else:
        gpu = "none found"
    return {"python": platform.python_version(), "packages": pk, "os": platform.platform(),
            "processor": platform.processor() or platform.machine(), "cpus": os.cpu_count(), "gpu": gpu}


# ---------------------------------------------------------------- the plan
@dataclass
class Entry:
    eid: str
    title: str
    fields: dict = field(default_factory=dict)
    changes: list = field(default_factory=list)

    def get(self, key: str) -> str:
        return self.fields.get(norm(key), "")

    @property
    def methods(self) -> list[str]:
        """The backticked names in Baselines and Method, less any that name a metric or a dataset
        (a sentence such as "chosen by its `accuracy`" names no method)."""
        other = set(self.metrics) | set(self.datasets)
        found = []
        for n in names(self.get("Baselines")) + names(self.get("Method")):
            if n not in other and n not in found:
                found.append(n)
        return found

    @property
    def metrics(self) -> list[str]:
        return names(self.get("Metrics"))

    @property
    def datasets(self) -> list[str]:
        return names(self.get("Data"))

    @property
    def seeds(self) -> list[int]:
        return [int(x) for x in re.findall(r"-?\d+", self.get("Seeds"))]


def read_plan(path: Path) -> list[Entry]:
    if not path.exists():
        return []
    entries: list[Entry] = []
    cur: Entry | None = None
    in_changes = False
    for ln in COMMENT.sub("", path.read_text(encoding="utf-8")).splitlines():
        if m := ENTRY.match(ln):
            cur = Entry(m.group(1), m.group(2).strip())
            entries.append(cur)
            in_changes = False
        elif cur and ln.startswith("### "):
            in_changes = norm(ln[4:]) == "changes"
        elif cur and in_changes and ln.strip().startswith("- "):
            cur.changes.append(ln.strip()[2:])
        elif cur and (m := FIELD.match(ln)):
            cur.fields[norm(m.group(1))] = m.group(2).strip()
    return entries


# ---------------------------------------------------------------- runs
@dataclass
class Run:
    name: str
    folder: Path
    info: dict
    metrics: dict
    excluded: dict | None

    @property
    def experiment(self) -> str:
        return str(self.info.get("experiment", ""))

    @property
    def method(self) -> str:
        return str(self.info.get("method", ""))

    @property
    def split(self) -> str:
        return str(self.info.get("split", ""))

    @property
    def status(self) -> str:
        return str(self.info.get("status", ""))

    @property
    def counted(self) -> bool:
        return self.status == "ok" and not self.excluded

    @property
    def started(self) -> str:
        return str(self.info.get("started", ""))


def read_run(folder: Path) -> Run:
    info, metrics, excl = {}, {}, None
    p = folder / "run.yaml"
    if p.exists():
        info = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    m = folder / "metrics.json"
    if m.exists():
        try:
            metrics = json.loads(m.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            metrics = {"__error__": "metrics.json is not valid JSON"}
    e = folder / "excluded.yaml"
    if e.exists():
        excl = yaml.safe_load(e.read_text(encoding="utf-8")) or {}
    return Run(folder.name, folder, info, metrics, excl)


class Experiments:
    def __init__(self, ws):
        self.ws = ws
        self.root = ws.root
        p = ws.paths
        self.dir = p.get("experiments") or (ws.root / "experiments")
        self.plan_path = p.get("plan") or (self.dir / "plan.md")
        self.runs_dir = p.get("runs") or (self.dir / "runs")
        self.data_dir = p.get("data") or (ws.root / "data")
        self.datasets_path = p.get("datasets") or (self.data_dir / "datasets.yaml")
        self.code_dir = p.get("code") or (ws.root / "code")
        self.out = ws.out

    rel = property(lambda self: self.ws.rel)

    # ------------------------------------------------ reading
    def plan(self) -> list[Entry]:
        return read_plan(self.plan_path)

    def entry(self, eid: str) -> Entry:
        e = next((e for e in self.plan() if e.eid == eid.upper()), None)
        if not e:
            raise ValueError(f"no experiment {eid} in {self.rel(self.plan_path)}")
        return e

    def datasets(self) -> list[dict]:
        if not self.datasets_path.exists():
            return []
        d = yaml.safe_load(self.datasets_path.read_text(encoding="utf-8")) or {}
        return list(d.get("datasets") or [])

    def runs(self, eid: str = "") -> list[Run]:
        if not self.runs_dir.exists():
            return []
        out = [read_run(f) for f in sorted(self.runs_dir.iterdir()) if f.is_dir()]
        return [r for r in out if not eid or r.experiment == eid.upper()]

    def run_by_name(self, name: str) -> Run | None:
        f = self.runs_dir / name
        return read_run(f) if f.is_dir() else None

    # ------------------------------------------------ plan
    def add_plan(self, title: str, question: str = "") -> int:
        entries = self.plan()
        n = max([int(e.eid[1:]) for e in entries] or [0]) + 1
        if not self.plan_path.exists():
            self.plan_path.parent.mkdir(parents=True, exist_ok=True)
            self.plan_path.write_text(PLAN_HEAD, encoding="utf-8", newline="\n")
        text = self.plan_path.read_text(encoding="utf-8").rstrip("\n") + "\n"
        text += ENTRY_TEXT.format(eid=f"E{n}", title=title.strip(), question=question.strip() or FILL)
        self.plan_path.write_text(text.rstrip("\n") + "\n", encoding="utf-8", newline="\n")
        self.ws.log(f"Experiment E{n} planned: {title.strip()} (`{self.rel(self.plan_path)}`).")
        self.out(f"E{n} added to {self.rel(self.plan_path)}: fill in every field before the first run")
        return 0

    # ------------------------------------------------ datasets
    def dataset_add(self, name: str, files: list[Path], source: str, licence: str, personal: str,
                    version: str = "", get: str = "") -> int:
        import workspace
        if any(d.get("name") == name for d in self.datasets()):
            raise ValueError(f"a dataset named {name!r} is already registered; give a new version its own "
                             f"name (for example {name}-v2)")
        if personal not in ("yes", "no"):
            raise ValueError("--personal must be yes or no")
        recs = []
        for f in files:
            p = workspace.file_arg(f, self.root)
            if not p.is_file():
                raise FileNotFoundError(f"no file {f}")
            recs.append({"path": self.rel(p), "sha256": sha256(p)})
        entry = {"name": name, "source": source, "licence": licence, "version": version or UNKNOWN,
                 "personal_data": personal == "yes", "get": get or UNKNOWN, "files": recs,
                 "registered": self.ws.today.isoformat()}
        data = {"datasets": self.datasets() + [entry]}
        self.datasets_path.parent.mkdir(parents=True, exist_ok=True)
        self.datasets_path.write_text(DATASETS_HEAD + yaml.safe_dump(data, sort_keys=False, allow_unicode=True),
                                      encoding="utf-8", newline="\n")
        self.ws.log(f"Dataset `{name}` registered ({len(recs)} file(s), licence: {licence}).")
        self.out(f"registered {name}: {len(recs)} file(s) in {self.rel(self.datasets_path)}")
        if personal == "yes":
            self.out("  note: it holds personal data: say how it is protected in Chapter 5 (ethics)")
        return 0

    def data_hashes(self, entry: Entry) -> tuple[dict, list[str]]:
        reg = {d.get("name"): d for d in self.datasets()}
        out, notes = {}, []
        for name in entry.datasets:
            d = reg.get(name)
            if not d:
                notes.append(f"dataset `{name}` is not in {self.rel(self.datasets_path)}")
                continue
            for f in d.get("files") or []:
                p = self.root / f["path"]
                if not p.is_file():
                    out[f["path"]] = UNKNOWN
                    notes.append(f"{f['path']} is not on this computer")
                    continue
                h = sha256(p)
                out[f["path"]] = h
                if h != f.get("sha256"):
                    notes.append(f"{f['path']} changed since `{name}` was registered")
        return out, notes

    # ------------------------------------------------ recording
    def code_state(self) -> tuple[str, bool | str]:
        if not self.code_dir.exists():
            return UNKNOWN, UNKNOWN
        commit = git(["rev-parse", "HEAD"], self.code_dir)
        if commit is None:
            return "not a git repository", UNKNOWN
        status = git(["status", "--porcelain", "--", "."], self.code_dir)
        return commit, bool(status)

    def new_folder(self, entry: Entry, method: str, seed, split: str, slug_: str | None, date: str) -> Path:
        if slug_ is None:  # an imported run
            slug_ = (f"{method}-s{seed}" if seed is not None else f"{method}-imported") \
                + ("" if split == "test" else f"-{split}")
        base = slug_ or ((f"{method}-s{seed}" if seed is not None else method)
                         + ("" if split == "test" else f"-{split}"))
        base = slug(f"{entry.eid}-{base}")
        name = f"{date}-{base}"
        folder, k = self.runs_dir / name, 2
        while folder.exists():
            folder, k = self.runs_dir / f"{name}-{k}", k + 1
        return folder

    def check_args(self, entry: Entry, method: str, split: str) -> None:
        if method not in entry.methods:
            raise ValueError(f"{entry.eid} has no method `{method}`; the plan names: "
                             f"{', '.join(entry.methods) or 'none yet'}")
        if split not in SPLITS:
            raise ValueError(f"--split must be one of {', '.join(SPLITS)}")

    def run(self, eid: str, method: str, command: list[str], seed=None, split: str = "test",
            settings: dict | None = None, slug_: str = "") -> int:
        entry = self.entry(eid)
        self.check_args(entry, method, split)
        if not command:
            raise ValueError("give the command after --")
        hashes, notes = self.data_hashes(entry)
        commit, dirty = self.code_state()
        folder = self.new_folder(entry, method, seed, split, slug_, self.ws.today.isoformat())
        folder.mkdir(parents=True)
        env = dict(os.environ, THESIS_RUN_DIR=str(folder), THESIS_SPLIT=split, THESIS_METHOD=method,
                   THESIS_EXPERIMENT=entry.eid)
        if seed is not None:
            env["THESIS_SEED"] = str(seed)
        start = dt.datetime.now()
        status, code = "ok", None
        with open(folder / "log.txt", "w", encoding="utf-8", newline="\n") as log:
            try:
                r = subprocess.run(command, cwd=self.root, env=env, stdout=log, stderr=subprocess.STDOUT,
                                   text=True)
                code = r.returncode
                status = "ok" if code == 0 else "failed"
            except KeyboardInterrupt:
                status = "stopped"
            except OSError as e:
                log.write(f"could not start the command: {e}\n")
                status = "failed"
        end = dt.datetime.now()
        metrics_ok = (folder / "metrics.json").exists()
        if status == "ok" and not metrics_ok:
            status = "failed"
            notes.append("the command wrote no metrics.json into $THESIS_RUN_DIR")
        info = {
            "experiment": entry.eid, "method": method, "seed": seed if seed is not None else UNKNOWN,
            "split": split, "settings": settings or {}, "command": subprocess.list2cmdline(command),
            "exit_code": code, "status": status,
            "code": {"folder": self.rel(self.code_dir), "commit": commit, "uncommitted_changes": dirty},
            "data": hashes or UNKNOWN, "environment": environment(),
            "started": start.isoformat(timespec="seconds"), "ended": end.isoformat(timespec="seconds"),
            "duration_s": round((end - start).total_seconds(), 1),
            "where": "this computer", "recorded_by": "experiments.py run",
        }
        return self.finish(folder, info, notes)

    def import_run(self, eid: str, method: str, metrics: Path, seed=None, split: str = "test",
                   log: Path | None = None, command: str = "", commit: str = "", where: str = "",
                   date: str = "", settings: dict | None = None, slug_: str = "") -> int:
        import workspace
        entry = self.entry(eid)
        self.check_args(entry, method, split)
        src = workspace.file_arg(metrics, self.root)
        data = json.loads(src.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("the metrics file must hold one JSON object, {\"metric\": number, ...}")
        folder = self.new_folder(entry, method, seed, split, slug_ or None,
                                 date or self.ws.today.isoformat())
        folder.mkdir(parents=True)
        shutil.copy2(src, folder / "metrics.json")
        if log:
            shutil.copy2(workspace.file_arg(log, self.root), folder / "log.txt")
        info = {
            "experiment": entry.eid, "method": method, "seed": seed if seed is not None else UNKNOWN,
            "split": split, "settings": settings or {}, "command": command or UNKNOWN, "exit_code": UNKNOWN,
            "status": "ok", "code": {"folder": UNKNOWN, "commit": commit or UNKNOWN,
                                     "uncommitted_changes": UNKNOWN},
            "data": UNKNOWN, "environment": UNKNOWN, "started": date or UNKNOWN, "ended": UNKNOWN,
            "duration_s": UNKNOWN, "where": where or UNKNOWN, "recorded_by": "experiments.py import",
            "imported": self.ws.today.isoformat(), "metrics_from": src.name,
        }
        return self.finish(folder, info, [])

    def finish(self, folder: Path, info: dict, notes: list[str]) -> int:
        for name in ("log.txt", "metrics.json"):
            lf_endings(folder / name)
        (folder / "run.yaml").write_text(yaml.safe_dump(info, sort_keys=False, allow_unicode=True),
                                         encoding="utf-8", newline="\n")
        read_only(folder)
        run = read_run(folder)
        shown = ", ".join(f"{k} {v}" for k, v in run.metrics.items() if isinstance(v, (int, float)))
        self.ws.log(f"Run `{folder.name}` recorded ({info['experiment']}, {info['method']}, "
                    f"split {info['split']}, {info['status']}).")
        self.out(f"recorded {self.rel(folder)}: {info['status']}" + (f"; {shown}" if shown else ""))
        if info["code"].get("uncommitted_changes") is True:
            notes.append("the code had uncommitted changes: commit them, so the run can be repeated")
        for n in notes:
            self.out(f"  note: {n}")
        return 0 if info["status"] == "ok" else 1

    def exclude(self, name: str, reason: str) -> int:
        run = self.run_by_name(name)
        if not run:
            raise ValueError(f"no run {name} in {self.rel(self.runs_dir)}")
        if run.excluded:
            self.out(f"{name} is already excluded ({run.excluded.get('reason')}); nothing changed")
            return 1
        if not reason.strip():
            raise ValueError("give the reason with --reason")
        p = run.folder / "excluded.yaml"
        p.write_text(yaml.safe_dump({"excluded": self.ws.today.isoformat(), "reason": reason.strip()},
                                    sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
        os.chmod(p, stat.S_IREAD)
        self.ws.log(f"Run `{name}` excluded: {reason.strip()}")
        self.out(f"excluded {name}; it stays recorded")
        return 0

    def list_runs(self, eid: str = "") -> int:
        runs = self.runs(eid)
        if not runs:
            self.out("no runs recorded")
            return 0
        for r in runs:
            m = ", ".join(f"{k} {v}" for k, v in r.metrics.items() if isinstance(v, (int, float)))
            flag = " EXCLUDED" if r.excluded else ""
            self.out(f"{r.name}: {r.experiment} {r.method} seed {r.info.get('seed')} {r.split} "
                     f"{r.status}{flag}" + (f"; {m}" if m else ""))
        return 0

    # ------------------------------------------------ results
    def group(self, eid: str, method: str, split: str) -> list[Run]:
        return [r for r in self.runs(eid) if r.method == method and r.split == split and r.counted]

    def value(self, ref: str) -> tuple[float | None, str]:
        """Resolve a RUN marker's text to a value, or (None, why)."""
        parts = ref.split()
        if len(parts) < 2:
            return None, "needs a run or group and a metric"
        src, metric = parts[0], parts[1]
        stat_ = parts[2] if len(parts) > 2 else "mean"
        if "/" in src:
            if stat_ not in STATS:
                return None, f"unknown statistic {stat_!r} (use {', '.join(STATS)})"
            eid, rest = src.split("/", 1)
            method, _, split = rest.partition("@")
            runs = self.group(eid, method, split or "test")
            if not runs:
                return None, f"no counted runs of {eid.upper()} `{method}` on the {split or 'test'} split"
            vals = [r.metrics.get(metric) for r in runs]
            if any(not isinstance(v, (int, float)) for v in vals):
                return None, f"a run of {src} has no number for `{metric}`"
            return stats([float(v) for v in vals])[stat_], ""
        run = self.run_by_name(src)
        if not run:
            return None, f"no run {src}"
        if run.excluded:
            return None, f"run {src} is excluded ({run.excluded.get('reason')})"
        if run.status != "ok":
            return None, f"run {src} {run.status}"
        v = run.metrics.get(metric)
        if not isinstance(v, (int, float)):
            return None, f"run {src} has no number for `{metric}`"
        return float(v), ""

    def table(self, eid: str, metrics: list[str], split: str = "test", digits: int = 3, tid: str = "",
              caption: str = "") -> int:
        entry = self.entry(eid)
        metrics = metrics or entry.metrics
        if not metrics:
            raise ValueError("name the metrics with --metrics, or list them in the plan")
        rows, missing = self.table_rows(entry, metrics, split, digits)
        spec = f"{entry.eid} split={split} metrics={','.join(metrics)} digits={digits}"
        cap = caption or f"Results of {entry.eid} on the {split} split: mean ± standard deviation over the runs"
        lines = [f"<!-- RUNTABLE: {spec} -->", f"[TABLE {tid or 'N-M'}: caption={cap}]",
                 "| " + " | ".join(["Method", *metrics, "Runs"]) + " |",
                 "|" + "---|" * (len(metrics) + 2)]
        lines += ["| " + " | ".join(r) + " |" for r in rows]
        lines.append("[/TABLE]")
        self.out("\n".join(lines))
        for m in missing:
            self.out(f"  note: {m}")
        return 0 if rows else 1

    def table_rows(self, entry: Entry, metrics: list[str], split: str, digits: int) -> tuple[list, list]:
        rows, missing = [], []
        for method in entry.methods:
            runs = self.group(entry.eid, method, split)
            if not runs:
                missing.append(f"`{method}` has no counted runs on the {split} split")
                continue
            row = [method]
            for m in metrics:
                vals = [r.metrics.get(m) for r in runs]
                if any(not isinstance(v, (int, float)) for v in vals):
                    row.append("—")
                    missing.append(f"a run of `{method}` has no number for `{m}`")
                    continue
                s = stats([float(v) for v in vals])
                row.append(fmt(s["mean"], digits) + (f" ± {fmt(s['std'], digits)}" if len(vals) > 1 else ""))
            row.append(str(len(runs)))
            rows.append(row)
        return rows, missing

    # ------------------------------------------------ check
    def drafts(self) -> list[Path]:
        d = self.ws.paths.get("drafts") or (self.root / "drafts")
        return sorted(p for p in d.glob("*.md") if p.name.lower() != "readme.md") if d.exists() else []

    def check_drafts(self, problems: list, notes: list) -> int:
        n = 0
        for p in self.drafts():
            lines = p.read_text(encoding="utf-8").splitlines()
            in_comment = False
            for i, ln in enumerate(lines, 1):
                s = ln.strip()
                if m := RUNTABLE.search(s):
                    n += self.check_table(p, i, m.group(1), lines[i:], problems)
                    continue
                if in_comment or s.startswith("<!--"):
                    in_comment = "-->" not in s
                    continue
                where = f"{self.rel(p)}:{i}"
                for m in RUN_MARK.finditer(ln):
                    n += 1
                    v, why = self.value(m.group(3))
                    if v is None:
                        problems.append(f"{where}: [RUN: {m.group(3)}]: {why}")
                        continue
                    shown = v * 100 if m.group(2) == "%" else v
                    if not matches(m.group(1), shown):
                        problems.append(f"{where}: {m.group(1)}{m.group(2)} does not match [RUN: {m.group(3)}] "
                                        f"= {shown:.{decimals(m.group(1)) + 2}f}")
                    src = m.group(3).split()[0]
                    if "/" not in src and (r := self.run_by_name(src)) and \
                            (r.info.get("code") or {}).get("uncommitted_changes") is True:
                        notes.append(f"{where}: run {src} had uncommitted code changes")
                bare = len(ANY_RUN_MARK.findall(ln)) - len(RUN_MARK.findall(ln))
                if bare > 0:
                    problems.append(f"{where}: a [RUN: ...] marker with no number right before it")
        return n

    def check_table(self, p: Path, at: int, spec: str, after: list[str], problems: list) -> int:
        where = f"{self.rel(p)}:{at}"
        kv = dict(x.split("=", 1) for x in spec.split()[1:] if "=" in x)
        eid = spec.split()[0]
        try:
            entry = self.entry(eid)
        except ValueError as e:
            problems.append(f"{where}: {e}")
            return 0
        metrics = [m for m in kv.get("metrics", "").split(",") if m]
        split, digits = kv.get("split", "test"), int(kv.get("digits", "3"))
        rows = []
        for ln in after:
            s = ln.strip()
            if s.startswith("[TABLE"):
                continue
            if s == "[/TABLE]" or not s:
                break
            if s.startswith("|"):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                    continue
                rows.append(cells)
        if len(rows) < 2:
            problems.append(f"{where}: the RUNTABLE line has no table under it")
            return 0
        want = {r[0]: r for r in self.table_rows(entry, metrics, split, digits)[0]}
        n = 0
        for cells in rows[1:]:
            method = cells[0].strip("`* ")
            if method not in want:
                problems.append(f"{where}: row `{method}` has no counted runs of {eid} on the {split} split")
                continue
            exp = want.pop(method)
            for got, w, head in zip(cells[1:], exp[1:], rows[0][1:]):
                n += 1
                if not same_cell(got, w):
                    problems.append(f"{where}: `{method}` {head}: the table says {got!r}, the runs give {w!r}")
        for method in want:
            problems.append(f"{where}: `{method}` has runs but no row in the table (every method is reported)")
        return n

    def check(self) -> int:
        problems: list[str] = []
        notes: list[str] = []
        plan = self.plan()
        reg = {d.get("name"): d for d in self.datasets()}
        if not self.plan_path.exists():
            notes.append(f"no plan yet ({self.rel(self.plan_path)}); start one with `experiments.py plan`")
        ids = [e.eid for e in plan]
        for d in sorted({x for x in ids if ids.count(x) > 1}):
            problems.append(f"plan: {d} is used twice")
        runs = self.runs()
        for e in plan:
            for f in PLAN_FIELDS:
                v = e.get(f)
                if not v or FILL in v or "(fill in" in v:
                    problems.append(f"plan {e.eid}: `{f}` is not filled in")
            for name in e.datasets:
                if name not in reg:
                    problems.append(f"plan {e.eid}: dataset `{name}` is not in {self.rel(self.datasets_path)}")
            dec = e.get("Decides on").lower()
            if "test" in dec:
                problems.append(f"plan {e.eid}: choices are made on the test split (`Decides on`: {dec}); "
                                f"use validation")
            if not [r for r in runs if r.experiment == e.eid]:
                notes.append(f"plan {e.eid}: planned, no runs yet")
        for name, d in reg.items():
            for key in ("source", "licence", "files"):
                if not d.get(key) or d.get(key) == UNKNOWN:
                    problems.append(f"dataset `{name}`: `{key}` is missing")
            if "personal_data" not in d:
                problems.append(f"dataset `{name}`: say whether it holds personal data")
            elif d.get("personal_data"):
                notes.append(f"dataset `{name}` holds personal data: Chapter 5 must say how it is protected")
            for f in d.get("files") or []:
                p = self.root / f.get("path", "")
                if not p.is_file():
                    notes.append(f"dataset `{name}`: {f.get('path')} is not on this computer")
                elif sha256(p) != f.get("sha256"):
                    problems.append(f"dataset `{name}`: {f.get('path')} changed since it was registered")
        planned = {e.eid: e for e in plan}
        for r in runs:
            where = f"run {r.name}"
            if not RUN_DIR.match(r.name):
                notes.append(f"{where}: the folder name is not DATE-E<n>-slug")
            if not r.info:
                problems.append(f"{where}: no run.yaml")
                continue
            e = planned.get(r.experiment)
            if not e:
                problems.append(f"{where}: experiment {r.experiment or '?'} is not in the plan")
            elif r.method not in e.methods:
                problems.append(f"{where}: method `{r.method}` is not in {e.eid}'s plan")
            elif e.seeds and isinstance(r.info.get("seed"), int) and r.info["seed"] not in e.seeds:
                notes.append(f"{where}: seed {r.info['seed']} is not one of the plan's seeds")
            if r.status not in STATUSES:
                problems.append(f"{where}: status {r.status!r} is not one of {', '.join(STATUSES)}")
            if r.status == "ok" and not r.metrics:
                problems.append(f"{where}: status ok but no metrics.json")
            if "__error__" in r.metrics:
                problems.append(f"{where}: {r.metrics['__error__']}")
            code = r.info.get("code") or {}
            if code.get("uncommitted_changes") is True and r.counted:
                notes.append(f"{where}: the code had uncommitted changes, so this run cannot be repeated exactly")
            data = r.info.get("data")
            if isinstance(data, dict):
                for path, h in data.items():
                    want = next((f.get("sha256") for d in reg.values() for f in d.get("files") or []
                                 if f.get("path") == path), None)
                    if want and h not in (want, UNKNOWN):
                        notes.append(f"{where}: used a different {path} than the one registered now")
            if r.excluded and not str(r.excluded.get("reason", "")).strip():
                problems.append(f"{where}: excluded with no reason")
        for eid in planned:
            ers = [r for r in runs if r.experiment == eid and r.counted and r.started not in ("", UNKNOWN)]
            val = [r.started for r in ers if r.split == "validation"]
            tests = [r for r in ers if r.split == "test" and val and r.started < max(val)]
            if tests:
                notes.append(f"{eid}: {len(tests)} test-split run(s) came before the last validation run; "
                             f"settings must not be chosen after looking at test results (D50)")
        n = self.check_drafts(problems, notes)
        self.out(f"experiments check: {len(plan)} planned, {len(runs)} run(s) "
                 f"({sum(r.counted for r in runs)} counted), {len(reg)} dataset(s), {n} result(s) in the drafts")
        for p in problems:
            self.out(f"!! {p}")
        for n_ in notes:
            self.out(f"   {n_}")
        self.out("PASS" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0


def same_cell(got: str, want: str) -> bool:
    g, w = CELL.match(got.replace("−", "-")), CELL.match(want)
    if not g or not w:
        return got.strip() == want.strip()
    if not matches(g.group(1), float(w.group(1))):
        return False
    if (g.group(2) is None) != (w.group(2) is None):
        return False
    return g.group(2) is None or matches(g.group(2), float(w.group(2)))


def make_files(root: Path, paths: dict) -> list[tuple[Path, str]]:
    """The files `kit.py init` and `update` make for experiments (D46-D48)."""
    exp = paths.get("experiments") or (root / "experiments")
    data = paths.get("data") or (root / "data")
    return [(paths.get("plan") or (exp / "plan.md"), PLAN_HEAD),
            (exp / "README.md", README),
            (paths.get("datasets") or (data / "datasets.yaml"), DATASETS_HEAD + "datasets: []\n")]


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    argv = list(sys.argv[1:] if argv is None else argv)
    command: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, command = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", type=Path, help="the workspace folder (default: this folder or one above)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan", help="a new experiment's skeleton in the plan")
    s.add_argument("title")
    s.add_argument("--question", default="")
    s = sub.add_parser("dataset", help="register a dataset")
    ds = s.add_subparsers(dest="action", required=True)
    s = ds.add_parser("add")
    s.add_argument("name")
    s.add_argument("files", nargs="+", type=Path)
    s.add_argument("--source", required=True)
    s.add_argument("--licence", "--license", dest="licence", required=True)
    s.add_argument("--personal", required=True, choices=("yes", "no"))
    s.add_argument("--version", default="")
    s.add_argument("--get", default="", help="how to get the data again")
    for name in ("run", "import"):
        s = sub.add_parser(name)
        s.add_argument("experiment")
        s.add_argument("--method", required=True)
        s.add_argument("--seed", type=int)
        s.add_argument("--split", default="test", choices=SPLITS)
        s.add_argument("--set", action="append", dest="settings", metavar="KEY=VALUE")
        s.add_argument("--slug", default="")
        if name == "import":
            s.add_argument("--metrics", required=True, type=Path)
            s.add_argument("--log", type=Path)
            s.add_argument("--command", default="")
            s.add_argument("--commit", default="")
            s.add_argument("--where", default="")
            s.add_argument("--date", default="")
    s = sub.add_parser("exclude")
    s.add_argument("run")
    s.add_argument("--reason", required=True)
    s = sub.add_parser("runs")
    s.add_argument("experiment", nargs="?", default="")
    s = sub.add_parser("table")
    s.add_argument("experiment")
    s.add_argument("--metrics", default="")
    s.add_argument("--split", default="test", choices=SPLITS)
    s.add_argument("--digits", type=int, default=3)
    s.add_argument("--id", default="")
    s.add_argument("--caption", default="")
    sub.add_parser("check")
    a = ap.parse_args(argv)
    try:
        ex = Experiments(open_workspace(a.workspace))
    except Exception as e:  # noqa: BLE001
        print(f"!! {e}")
        return 2
    try:
        if a.cmd == "plan":
            return ex.add_plan(a.title, a.question)
        if a.cmd == "dataset":
            return ex.dataset_add(a.name, a.files, a.source, a.licence, a.personal, a.version, a.get)
        if a.cmd == "run":
            return ex.run(a.experiment, a.method, command, a.seed, a.split, set_pairs(a.settings), a.slug)
        if a.cmd == "import":
            return ex.import_run(a.experiment, a.method, a.metrics, a.seed, a.split, a.log, a.command, a.commit,
                                 a.where, a.date, set_pairs(a.settings), a.slug)
        if a.cmd == "exclude":
            return ex.exclude(a.run, a.reason)
        if a.cmd == "runs":
            return ex.list_runs(a.experiment)
        if a.cmd == "table":
            return ex.table(a.experiment, [m for m in a.metrics.split(",") if m], a.split, a.digits, a.id,
                            a.caption)
        if a.cmd == "check":
            return ex.check()
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as e:
        print(f"!! {e}")
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
