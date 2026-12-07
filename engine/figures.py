"""Figures: a plotting style from the pack, figures made by scripts or drawn, and the check (D51-D54).

Run it inside a workspace (the folder with thesis.yaml), with `py` on Windows:

  style                          write code/figures/thesis.mplstyle from the pack's `figures:` block,
                                 thesis.yaml (figure_width, figure_palette) and the template's text width
  make NAME [--inputs GLOB ...] [--kind plot|diagram|adapted] [--description T]
       [--adapted-from KEY] [--permission T]
                                 run code/figures/NAME.py, which writes the picture to $THESIS_FIGURE_OUT
                                 (drafts/figures/NAME.svg), and write its sidecar NAME.fig.yaml with the
                                 script's and the inputs' SHA-256; later runs reuse the sidecar's answers
  import FILE --name NAME --kind K --description T [--source EDITABLE] [--drawn-by T]
         [--adapted-from KEY] [--permission T] [--replace]
                                 bring in a figure drawn or taken by the students, with its editable source
  list                           the figures and whether each is up to date
  check                          check every figure in the drafts and in drafts/figures (never edits)

A figure's sidecar (`drafts/figures/NAME.fig.yaml`) says what it is, where it came
from and what it was made from; `place_draft` uses its description as the
picture's alternative text. Exit status: 0 done, 1 something to check (listed),
2 the command could not run.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

from supervisor import content_sha256, open_workspace  # noqa: E402

KINDS = ("plot", "diagram", "photo", "screenshot", "adapted")
PICTURES = (".svg", ".png", ".jpg", ".jpeg", ".emf", ".gif", ".bmp", ".tif", ".tiff")
RASTER = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff")
DEFAULTS = {"font": None, "min_text_pt": 8, "min_dpi": 300,
            "formats": {"plot": "svg", "diagram": "svg", "photo": "png", "screenshot": "png", "adapted": "svg"}}
# Okabe and Ito's colour-blind-safe palette; lines also differ by dash and marker, so they read in grayscale.
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#F0E442", "#000000"]
DASHES = ["-", "--", "-.", ":", "-", "--", "-.", ":"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "*"]
PAPER_IN = {"a4": (8.27, 11.69), "letter": (8.5, 11.0)}
FIGURE = re.compile(r"^\[FIGURE ([^:]+): file=(.+?) \| caption=(.+?)(?: \| width=([\d.]+))?\]$")
BIB_KEY = re.compile(r"^@\w+\s*\{\s*([^,\s]+)\s*,", re.M)

STYLE_HEAD = """# Made by figures.py style (D52) from the pack's `figures:` block, thesis.yaml
# and the template's text width. Run `figures.py style` again after changing them.
# In a figure script:  plt.style.use(os.environ.get("THESIS_FIGURE_STYLE", "code/figures/thesis.mplstyle"))
"""

SCRIPT_TEMPLATE = '''"""{description}

Made with `py <kit>/engine/figures.py make {name}`, which records its inputs."""
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.style.use(os.environ.get("THESIS_FIGURE_STYLE", "code/figures/thesis.mplstyle"))
out = os.environ.get("THESIS_FIGURE_OUT", "drafts/figures/{name}.svg")

fig, ax = plt.subplots()
# ... draw from the recorded runs, for example json.loads(Path(run, "metrics.json").read_text())
fig.savefig(out)
'''


# ---------------------------------------------------------------- reading pictures
def png_size(p: Path) -> tuple[int, int] | None:
    b = p.read_bytes()[:32]
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", b[16:24])


def jpeg_size(p: Path) -> tuple[int, int] | None:
    b = p.read_bytes()
    if b[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        marker = b[i + 1]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def pixels(p: Path) -> tuple[int, int] | None:
    s = p.suffix.lower()
    if s == ".png":
        return png_size(p)
    if s in (".jpg", ".jpeg"):
        return jpeg_size(p)
    return None


UNITS = {"pt": 1.0, "px": 0.75, "in": 72.0, "cm": 72 / 2.54, "mm": 72 / 25.4, "": 0.75}


def svg_text_sizes(p: Path) -> tuple[list[float], float | None, bool]:
    """(font sizes in user units, the drawing's width in user units, whether text is drawn as paths)."""
    t = p.read_text(encoding="utf-8", errors="replace")
    head = re.search(r"<svg\b[^>]*>", t, re.S)
    width = None
    if head:
        vb = re.search(r'viewBox\s*=\s*"\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)', head.group(0))
        w = re.search(r'\bwidth\s*=\s*"([\d.]+)\s*(pt|px|in|cm|mm)?"', head.group(0))
        width = float(vb.group(1)) if vb else (float(w.group(1)) if w else None)
    sizes = [float(x) for x in re.findall(r'font-size\s*[:=]\s*"?\s*([\d.]+)', t)]
    sizes += [float(x) for x in re.findall(r"font:\s*(?:[a-z]+\s+|\d00\s+)*([\d.]+)px", t)]
    paths = not sizes and "<text" not in t and ("glyph" in t or "<use" in t)
    return sizes, width, paths


def text_width_in(pack_cfg: dict, profile) -> float:
    if profile is None:
        return 6.0
    paper = str(profile.get("page_setup.paper", "A4")).lower()
    w = PAPER_IN.get(paper, PAPER_IN["a4"])[0]
    m = profile.get("page_setup.margins_in", {}) or {}
    return round(w - float(m.get("left", 1.0)) - float(m.get("right", 1.0)), 2)


def expand(root: Path, patterns: list[str]) -> dict:
    files = {}
    for pat in patterns:
        for p in sorted(root.glob(pat)):
            for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())):
                files[f.relative_to(root).as_posix()] = content_sha256(f)
    return files


class Figures:
    def __init__(self, ws):
        self.ws = ws
        self.root = ws.root
        self.out = ws.out
        self.dir = ws.paths.get("figures") or (ws.root / "drafts" / "figures")
        self.code = ws.paths.get("figure_code") or (ws.root / "code" / "figures")
        self.cfg = {**DEFAULTS, **(ws.pack.get("figures") or {})}
        self.cfg["formats"] = {**DEFAULTS["formats"], **(self.cfg.get("formats") or {})}
        self.profile = None
        if ws.config.get("pack") and ws.config.get("template"):
            try:
                import workspace
                folder = workspace.pack_folder(ws.config["pack"], ws.root)
                self.profile = workspace.load_profile(folder, ws.config["template"])
            except Exception:  # noqa: BLE001  (the defaults still work)
                pass
        rep = ws.config.get("report") or {}
        self.width_share = float(rep.get("figure_width") or 0.95)
        self.palette = rep.get("figure_palette") or PALETTE

    rel = property(lambda self: self.ws.rel)

    @property
    def text_width(self) -> float:
        return text_width_in(self.cfg, self.profile)

    def sidecar(self, picture: Path) -> Path:
        return picture.with_name(picture.stem + ".fig.yaml")

    def read_sidecar(self, picture: Path) -> dict | None:
        p = self.sidecar(picture)
        return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else None

    def write_sidecar(self, picture: Path, data: dict) -> None:
        self.sidecar(picture).write_text(
            "# Made by figures.py (D51); `figures.py check` compares it with the files.\n"
            + yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")

    # ------------------------------------------------ style
    def style(self) -> int:
        font, pt = self.cfg.get("font"), float(self.cfg.get("min_text_pt") or 8)
        w = round(self.text_width * self.width_share, 2)
        cols = ", ".join(f"'{c.lstrip('#')}'" for c in self.palette)
        n = len(self.palette)
        dashes = ", ".join(f"'{d}'" for d in (DASHES * 2)[:n])
        marks = ", ".join(f"'{m}'" for m in (MARKERS * 2)[:n])
        lines = [STYLE_HEAD,
                 f"# The placed width: {self.width_share} x the text width {self.text_width} in = {w} in, so a "
                 f"figure made at this size is placed unscaled.",
                 f"figure.figsize: {w}, {round(w * 0.62, 2)}",
                 "figure.dpi: 100", f"savefig.dpi: {max(int(self.cfg.get('min_dpi') or 300), 300)}",
                 "savefig.format: svg", "svg.fonttype: none", "figure.constrained_layout.use: True",
                 "font.family: serif" if font else "font.family: sans-serif"]
        if font:
            lines.append(f"font.serif: {font}, DejaVu Serif")
        lines += [f"font.size: {pt + 1:g}", f"axes.titlesize: {pt + 1:g}", f"axes.labelsize: {pt + 1:g}",
                  f"xtick.labelsize: {pt:g}", f"ytick.labelsize: {pt:g}", f"legend.fontsize: {pt:g}",
                  "lines.linewidth: 1.2", "lines.markersize: 4", "axes.grid: True", "grid.alpha: 0.3",
                  "axes.spines.top: False", "axes.spines.right: False",
                  f"axes.prop_cycle: cycler('color', [{cols}]) + cycler('linestyle', [{dashes}]) "
                  f"+ cycler('marker', [{marks}])"]
        self.code.mkdir(parents=True, exist_ok=True)
        p = self.code / "thesis.mplstyle"
        old = p.read_text(encoding="utf-8") if p.exists() else None
        text = "\n".join(lines) + "\n"
        if old == text:
            self.out(f"{self.rel(p)} is up to date")
            return 0
        p.write_text(text, encoding="utf-8", newline="\n")
        self.ws.log(f"Figure style written (`{self.rel(p)}`, {w} in wide, text from {pt:g} pt).")
        self.out(f"wrote {self.rel(p)}: figures {w} in wide, text {pt:g} pt or more"
                 + (f", {font}" if font else ""))
        return 0

    # ------------------------------------------------ make and import
    def make(self, name: str, inputs: list[str] | None = None, kind: str = "", description: str = "",
             adapted_from: str = "", permission: str = "") -> int:
        script = self.code / f"{name}.py"
        if not script.exists():
            self.code.mkdir(parents=True, exist_ok=True)
            script.write_text(SCRIPT_TEMPLATE.format(name=name, description=description or f"Figure {name}."),
                              encoding="utf-8", newline="\n")
            self.out(f"wrote a skeleton {self.rel(script)}: draw the figure in it, then run `make {name}` again")
            return 1
        old = next((self.read_sidecar(p) for p in self.pictures(name) if self.read_sidecar(p)), None) or {}
        kind = kind or old.get("kind") or "plot"
        if kind not in ("plot", "diagram", "adapted"):
            raise ValueError("a made figure's kind is plot, diagram or adapted (photos and screenshots are imported)")
        patterns = inputs if inputs else list((old.get("inputs") or {}).get("patterns") or [])
        description = description or old.get("description") or ""
        fmt = self.cfg["formats"].get(kind, "svg")
        self.dir.mkdir(parents=True, exist_ok=True)
        out = self.dir / f"{name}.{fmt}"
        style = self.code / "thesis.mplstyle"
        if not style.exists():
            self.style()
        env = dict(os.environ, THESIS_FIGURE_OUT=str(out), THESIS_FIGURE_STYLE=str(style),
                   MPLBACKEND="Agg")
        start = dt.datetime.now().timestamp() - 1
        r = subprocess.run([sys.executable, str(script)], cwd=self.root, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            self.out(f"!! {self.rel(script)} failed:\n{(r.stdout + r.stderr).strip()[-2000:]}")
            return 1
        made = [p for p in self.pictures(name) if p.stat().st_mtime >= start]
        if not made:
            self.out(f"!! {self.rel(script)} ran but wrote no picture to $THESIS_FIGURE_OUT ({self.rel(out)})")
            return 1
        pic = made[0]
        missing = [p for p in patterns if not list(self.root.glob(p))]
        data = {"figure": self.rel(pic), "sha256": content_sha256(pic), "kind": kind,
                "description": description or "(fill in: one sentence on what the figure shows)",
                "script": {"path": self.rel(script), "sha256": content_sha256(script)},
                "inputs": {"patterns": patterns, "files": expand(self.root, patterns)},
                "made": dt.datetime.now().isoformat(timespec="seconds"), "made_by": "figures.py make"}
        if kind == "adapted" or adapted_from or old.get("adapted_from"):
            data["adapted_from"] = adapted_from or old.get("adapted_from") or "(fill in: the source's bib key)"
            data["permission"] = permission or old.get("permission") or "not needed (redrawn and cited)"
        self.write_sidecar(pic, data)
        self.ws.log(f"Figure `{self.rel(pic)}` made by `{self.rel(script)}` "
                    f"({len(data['inputs']['files'])} input file(s)).")
        self.out(f"made {self.rel(pic)} from {len(data['inputs']['files'])} input file(s); "
                 f"sidecar {self.rel(self.sidecar(pic))}")
        if not description:
            self.out("  note: give a --description: it becomes the picture's alternative text")
        for p in missing:
            self.out(f"  note: the input pattern {p!r} matches no file")
        return 0

    def import_(self, file: Path, name: str, kind: str, description: str, source: Path | None = None,
                drawn_by: str = "", adapted_from: str = "", permission: str = "", replace: bool = False) -> int:
        import workspace
        if kind not in KINDS:
            raise ValueError(f"--kind must be one of {', '.join(KINDS)}")
        src = workspace.file_arg(file, self.root)
        if not src.is_file() or src.suffix.lower() not in PICTURES:
            raise ValueError(f"{file} is not a picture ({', '.join(PICTURES)})")
        self.dir.mkdir(parents=True, exist_ok=True)
        dest = self.dir / f"{name}{src.suffix.lower()}"
        if src.resolve() != dest.resolve():
            if dest.exists() and not replace:
                raise ValueError(f"{self.rel(dest)} exists; choose another --name, or --replace it with a new "
                                 f"export of the same figure")
            for old in self.pictures(name):          # a new export may change the format
                old.unlink()
            shutil.copy2(src, dest)
        data = {"figure": self.rel(dest), "sha256": content_sha256(dest), "kind": kind, "description": description,
                "drawn_by": drawn_by or "unknown", "imported": self.ws.today.isoformat(),
                "made_by": "figures.py import"}
        if source:
            s = workspace.file_arg(source, self.root)
            if not s.is_file():
                raise FileNotFoundError(f"no file {source}")
            keep = self.code / "drawn" / f"{name}{s.suffix.lower()}"
            if s.resolve() != keep.resolve():
                keep.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s, keep)
            data["source"] = {"path": self.rel(keep), "sha256": content_sha256(keep)}
        if kind == "adapted" or adapted_from:
            data["adapted_from"] = adapted_from or "(fill in: the source's bib key)"
            data["permission"] = permission or "not needed (redrawn and cited)"
        self.write_sidecar(dest, data)
        self.ws.log(f"Figure `{self.rel(dest)}` imported ({kind}" + (f", drawn by {drawn_by}" if drawn_by else "")
                    + ").")
        self.out(f"imported {self.rel(dest)}" + (f" with its source {data['source']['path']}" if source else ""))
        want = self.cfg["formats"].get(kind)
        if want and dest.suffix.lower().lstrip(".") != want:
            self.out(f"  note: the pack asks for {want} for a {kind}")
        return 0

    def pictures(self, name: str = "") -> list[Path]:
        if not self.dir.exists():
            return []
        return sorted(p for p in self.dir.iterdir()
                      if p.is_file() and p.suffix.lower() in PICTURES and (not name or p.stem == name))

    # ------------------------------------------------ checking
    def stale(self, pic: Path, side: dict) -> list[str]:
        why = []
        if side.get("sha256") and content_sha256(pic) != side["sha256"]:
            why.append("the picture changed after it was made or imported")
        s = side.get("script") or {}
        if s.get("path"):
            sp = self.root / s["path"]
            if not sp.exists():
                why.append(f"its script {s['path']} is gone")
            elif content_sha256(sp) != s.get("sha256"):
                why.append(f"its script {s['path']} changed")
        inp = side.get("inputs") or {}
        if inp.get("patterns") is not None:
            now = expand(self.root, inp.get("patterns") or [])
            was = inp.get("files") or {}
            changed = [k for k in now if k in was and now[k] != was[k]]
            added = [k for k in now if k not in was]
            gone = [k for k in was if k not in now]
            for label, items in (("changed", changed), ("new", added), ("gone", gone)):
                if items:
                    why.append(f"{len(items)} input file(s) {label}: {', '.join(items[:3])}"
                               + (" ..." if len(items) > 3 else ""))
        src = side.get("source") or {}
        if src.get("path"):
            sp = self.root / src["path"]
            if not sp.exists():
                why.append(f"its editable source {src['path']} is gone")
            elif content_sha256(sp) != src.get("sha256"):
                why.append(f"its editable source {src['path']} changed: export it again and import it")
        return why

    def placed(self) -> list[tuple[Path, int, str, str, float | None]]:
        d = self.ws.paths.get("drafts") or (self.root / "drafts")
        out = []
        for p in (sorted(x for x in d.glob("*.md") if x.name.lower() != "readme.md") if d.exists() else []):
            in_comment = False
            for i, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                s = ln.strip()
                if in_comment or s.startswith("<!--"):
                    in_comment = "-->" not in s
                    continue
                if m := FIGURE.match(s):
                    out.append((p, i, m.group(2).strip(), m.group(3), float(m.group(4)) if m.group(4) else None))
        return out

    def resolve(self, draft: Path, file: str) -> Path | None:
        for base in (self.root, draft.parent):
            q = (base / file).resolve()
            if q.exists():
                return q
        return None

    def bib_keys(self) -> set[str]:
        b = self.ws.paths.get("bib")
        if b and b.exists():
            return set(BIB_KEY.findall(b.read_text(encoding="utf-8", errors="replace")))
        return set()

    def size_problems(self, pic: Path, share: float | None) -> list[str]:
        placed_in = self.text_width * (share or self.width_share)
        out = []
        if pic.suffix.lower() in RASTER:
            px = pixels(pic)
            if px:
                dpi = px[0] / placed_in
                if dpi < float(self.cfg.get("min_dpi") or 300):
                    out.append(f"{px[0]} px wide is {dpi:.0f} dpi at its placed width of {placed_in:.2f} in "
                               f"(the pack asks for {self.cfg.get('min_dpi')})")
        elif pic.suffix.lower() == ".svg":
            sizes, width, _ = svg_text_sizes(pic)
            if sizes and width:
                smallest = min(sizes) * placed_in * 72 / width
                if smallest < float(self.cfg.get("min_text_pt") or 8) - 0.05:
                    out.append(f"its smallest text is {smallest:.1f} pt at its placed width of {placed_in:.2f} in "
                               f"(the pack asks for {self.cfg.get('min_text_pt')} pt or more)")
        return out

    def check(self) -> int:
        problems: list[str] = []
        notes: list[str] = []
        used: set[Path] = set()
        keys = self.bib_keys()
        placed = self.placed()
        for draft, line, file, caption, share in placed:
            where = f"{self.rel(draft)}:{line}"
            pic = self.resolve(draft, file)
            if not pic:
                problems.append(f"{where}: no picture {file}")
                continue
            used.add(pic)
            side = self.read_sidecar(pic)
            if side is None:
                problems.append(f"{where}: {file} has no sidecar; run `figures.py make` or `import` for it")
            else:
                for why in self.stale(pic, side):
                    problems.append(f"{where}: {file} is stale: {why}; make it again")
                desc = str(side.get("description") or "")
                if not desc or "(fill in" in desc:
                    problems.append(f"{where}: {file} has no description (its alternative text)")
                if side.get("kind") == "adapted":
                    key = str(side.get("adapted_from") or "")
                    if "[@" not in caption:
                        problems.append(f"{where}: {file} is adapted from another work, but its caption cites "
                                        f"nothing (end it with 'Adapted from [@{key or 'key'}].')")
                    if keys and key and key not in keys:
                        problems.append(f"{where}: {file} is adapted from `{key}`, which is not in the bib")
                want = self.cfg["formats"].get(str(side.get("kind")))
                if want and pic.suffix.lower().lstrip(".") != want:
                    notes.append(f"{where}: {file} is {pic.suffix.lstrip('.')}; the pack asks for {want} "
                                 f"for a {side.get('kind')}")
            for why in self.size_problems(pic, share):
                problems.append(f"{where}: {file}: {why}")
        for pic in self.pictures():
            if pic.resolve() not in {u.resolve() for u in used}:
                notes.append(f"{self.rel(pic)} is in no draft")
            if self.read_sidecar(pic) is not None and pic.resolve() not in {u.resolve() for u in used}:
                for why in self.stale(pic, self.read_sidecar(pic)):
                    notes.append(f"{self.rel(pic)} is stale: {why}")
        if self.dir.exists():
            for side in sorted(self.dir.glob("*.fig.yaml")):
                if not any(p.stem + ".fig.yaml" == side.name for p in self.pictures()):
                    problems.append(f"{self.rel(side)} has no picture next to it")
        self.out(f"figures check: {len(placed)} figure(s) in the drafts, {len(self.pictures())} picture(s) in "
                 f"{self.rel(self.dir)}")
        for p in problems:
            self.out(f"!! {p}")
        for n in notes:
            self.out(f"   {n}")
        self.out("PASS" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0

    def list_(self) -> int:
        pics = self.pictures()
        if not pics:
            self.out(f"no figures in {self.rel(self.dir)}")
        for p in pics:
            side = self.read_sidecar(p)
            if side is None:
                self.out(f"{self.rel(p)}: no sidecar")
                continue
            why = self.stale(p, side)
            self.out(f"{self.rel(p)}: {side.get('kind')}, " + ("STALE: " + "; ".join(why) if why else "up to date")
                     + f" - {side.get('description', '')}")
        return 0


def alt_text(picture: Path) -> str:
    """The description in a picture's sidecar, for place_draft's alternative text ('' if none)."""
    side = picture.with_name(picture.stem + ".fig.yaml")
    if not side.exists():
        return ""
    try:
        d = yaml.safe_load(side.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError:
        return ""
    desc = str(d.get("description") or "")
    return "" if "(fill in" in desc else desc


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", type=Path, help="the workspace folder (default: this folder or one above)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("style")
    s = sub.add_parser("make")
    s.add_argument("name")
    s.add_argument("--inputs", nargs="+", default=None, help="globs of the files the figure is made from")
    s.add_argument("--kind", default="", choices=("", "plot", "diagram", "adapted"))
    s.add_argument("--description", default="")
    s.add_argument("--adapted-from", default="")
    s.add_argument("--permission", default="")
    s = sub.add_parser("import")
    s.add_argument("file", type=Path)
    s.add_argument("--name", required=True)
    s.add_argument("--kind", required=True, choices=KINDS)
    s.add_argument("--description", required=True)
    s.add_argument("--source", type=Path)
    s.add_argument("--drawn-by", default="")
    s.add_argument("--adapted-from", default="")
    s.add_argument("--permission", default="")
    s.add_argument("--replace", action="store_true", help="replace the picture of the same name (a new export)")
    sub.add_parser("list")
    sub.add_parser("check")
    a = ap.parse_args(argv)
    try:
        f = Figures(open_workspace(a.workspace))
    except Exception as e:  # noqa: BLE001
        print(f"!! {e}")
        return 2
    try:
        if a.cmd == "style":
            return f.style()
        if a.cmd == "make":
            return f.make(a.name, a.inputs, a.kind, a.description, a.adapted_from, a.permission)
        if a.cmd == "import":
            return f.import_(a.file, a.name, a.kind, a.description, a.source, a.drawn_by, a.adapted_from,
                             a.permission, a.replace)
        if a.cmd == "list":
            return f.list_()
        if a.cmd == "check":
            return f.check()
    except (ValueError, FileNotFoundError) as e:
        print(f"!! {e}")
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
