"""Command line for the report: every change goes through Word itself.

Run it from anywhere inside a thesis workspace (the folder with thesis.yaml),
or pass --workspace PATH. PATH arguments default to the workspace's report.

    py engine/word.py check-template                       # the template's hash, from the profile
    py engine/word.py test-copy NAME [--from PATH]          # byte copy into .cache/word-tests/
    py engine/word.py find "TEXT" [PATH] [--how exact|startswith|contains]
    py engine/word.py replace --index N --expect OLD --text NEW [PATH]
    py engine/word.py update [PATH]                         # all fields, contents, lists; then save
    py engine/word.py place DRAFT --chapter N [PATH] [--replace-placed] [--dry-run]
    py engine/word.py cite --para N --after TEXT KEY [KEY ...] [--path PATH]
    py engine/word.py sync-refs [PATH]                      # rebuild the reference list, then update
    py engine/word.py tables [PATH]                         # chapter tables: header row, design, kept whole
    py engine/word.py sort-cites [PATH]                     # citation groups ascending, then update
    py engine/word.py audit [PATH] [--out FILE]             # read-only, see audit.py
    py engine/word.py xrefs [PATH] [--out FILE]             # read-only link check, see xrefs.py
    py engine/word.py check [PATH]                          # audit + xrefs, both must pass
    py engine/word.py pdf OUT.pdf [PATH] [--pages 1-3 | --chapter N] [--png DIR]
    py engine/word.py text OUT.txt [PATH]                   # main text, read-only (overlap check)
    py engine/word.py comments FILE [--out FILE]            # comments and tracked changes, read-only
    py engine/word.py snapshot --label ch1                  # dated read-only copy of the report

Every command checks the template's hash before and after, uses a Word
instance of its own (visible unless --hidden), and quits only that instance.
Commands that change a document save it only if they succeed. The template and
the snapshots are never opened for editing.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wordlib as wl  # noqa: E402
import workspace  # noqa: E402

wdActiveEndPageNumber = 3  # physical page, counted from the first page


def arg_path(proj, p) -> Path:
    """A path from the command line, from the current folder or else the workspace's root."""
    return workspace.file_arg(p, proj.root).resolve() if proj.root else Path(p).resolve()


def doc_path(proj, a) -> Path:
    p = getattr(a, "path", None)
    return arg_path(proj, p) if p else proj.paths["report"]


def cmd_check_template(proj, a) -> int:
    wl.check_template(proj)
    return 0


def cmd_test_copy(proj, a) -> int:
    dest = wl.make_test_copy(proj, a.name, arg_path(proj, a.source) if a.source else None)
    print(f"copied to {dest} (sha256 {wl.sha256(dest)[:12]}...)")
    return 0


def cmd_find(proj, a) -> int:
    with wl.WordSession(proj, visible=not a.hidden) as ws:
        doc = ws.open(doc_path(proj, a), read_only=True)
        hits = wl.find_paragraphs(doc, a.text, a.how)
        for i in hits:
            p = doc.Paragraphs(i)
            print(f"{i:5} [{p.Style.NameLocal}] {wl.para_text(p)[:90]!r}")
        if not hits:
            print("no matching paragraph")
    return 0


def cmd_replace(proj, a) -> int:
    with wl.edit(proj, doc_path(proj, a), visible=not a.hidden) as (ws, doc):
        res = wl.replace_paragraph_text(doc, a.index, a.text, expect_old=a.expect,
                                        clear_highlight=not a.keep_highlight)
        print(f"para {res['index']} [{res['style']}]: {res['old']!r} -> {res['new']!r}")
    return 0


def cmd_update(proj, a) -> int:
    with wl.edit(proj, doc_path(proj, a), visible=not a.hidden) as (ws, doc):
        res = wl.update_all(doc)
        for e in res["errors"]:
            print(f"  Error! field: {{{e['code']}}}")
    return 0


def cmd_place(proj, a) -> int:
    import place_draft
    if a.dry_run:
        return place_draft.dry_run(proj, arg_path(proj, a.draft))
    place_draft.place(proj, doc_path(proj, a), arg_path(proj, a.draft), a.chapter, not a.hidden, a.replace_placed)
    return 0


def cmd_pdf(proj, a) -> int:
    """Export the document, a page range or one chapter's pages to PDF (read-only)."""
    first = last = None
    if a.pages:
        first, _, last = a.pages.partition("-")
        first, last = int(first), int(last or first)
    with wl.WordSession(proj, visible=not a.hidden) as ws:
        doc = ws.open(doc_path(proj, a), read_only=True)
        if a.chapter:
            import place_draft
            h, nxt = place_draft.chapter_bounds(proj, doc, a.chapter)
            s, e = doc.Paragraphs(h).Range.Start, doc.Paragraphs(nxt).Range.Start
            first = doc.Range(s, s).Information(wdActiveEndPageNumber)
            last = max(first, doc.Range(e, e).Information(wdActiveEndPageNumber) - 1)
            print(f"[pdf] Chapter {a.chapter}: physical pages {first}-{last}")
        out = wl.export_pdf(doc, a.out, first, last)
    if a.png:
        for f in wl.pdf_pages_to_png(out, a.png):
            print(f"[png] {f}")
    return 0


def cmd_text(proj, a) -> int:
    """The document's main text through Word (read-only), for the overlap check."""
    with wl.WordSession(proj, visible=not a.hidden) as ws:
        doc = ws.open(doc_path(proj, a), read_only=True)
        text = doc.Content.Text
    text = text.replace("\r\x07", "\n").replace("\x07", "\t").replace("\r", "\n").replace("\x0b", "\n")
    text = text.replace("\x0c", "\n").replace("\x1e", "-").replace("\x1f", "").replace("‎", "")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(text, encoding="utf-8")
    print(f"[text] {len(text.split())} words -> {a.out}")
    return 0


def cmd_comments(proj, a) -> int:
    """List a Word file's comments and tracked changes, read-only (D41): for a report the
    supervisor sent back. Nothing is accepted or rejected; the file is never saved."""
    path = arg_path(proj, a.file)
    before = wl.sha256(path)
    with wl.WordSession(proj, visible=not a.hidden) as ws:
        doc = ws.open(path, read_only=True)
        items = wl.comments_and_changes(doc)
    if wl.sha256(path) != before:
        raise RuntimeError(f"{path.name} changed while it was read; restore it")
    n_c = sum(1 for x in items if x["kind"] == "comment")
    lines = [f"# Comments and tracked changes in {path.name}", "",
             f"{n_c} comment(s), {len(items) - n_c} tracked change(s); sha256 {before}. Read through Word; "
             "nothing was accepted, rejected or saved.", "",
             "| # | Kind | Under | Page | Who | Text | On |", "|---|---|---|---|---|---|---|"]
    for k, x in enumerate(items, 1):
        cells = [str(k), x["kind"], x["heading"], str(x["page"]), x["author"], x["text"][:300], x["on"][:120]]
        lines.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    text = "\n".join(lines) + "\n"
    print(text)
    if a.out:
        out = arg_path(proj, a.out)
        if proj.is_protected(out) or "meetings" in out.parts and out.parent.name != "meetings":
            raise PermissionError(f"{out} is in a read-only folder; write the list elsewhere (.cache/)")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"[comments] {len(items)} item(s) -> {out}")
    return 0


def cmd_cite(proj, a) -> int:
    """Cite one or more .bib keys after a text in a paragraph, then sync and update."""
    import refs
    with wl.edit(proj, doc_path(proj, a), visible=not a.hidden) as (ws, doc):
        refs.cite_after_text(proj, doc, a.para, a.after, a.keys)
        order = refs.sync_references(proj, doc)
        res = wl.update_all(doc)
        print(f"cited {', '.join(a.keys)} in paragraph {a.para}; reference list: {len(order)} entries")
        for e in res["errors"]:
            print(f"  Error! field: {{{e['code']}}}")
    return 0


def cmd_tables(proj, a) -> int:
    """Apply the workspace's table settings to every chapter table: the header row, the
    table design and keeping tables whole. The template's own sample tables are left alone."""
    import audit
    with wl.edit(proj, doc_path(proj, a), visible=not a.hidden) as (ws, doc):
        lines = audit.set_chapter_tables(proj, ws, doc)
        for line in lines:
            print(f"  {line}")
        print(f"{len(lines)} chapter table(s) checked and set to the workspace's table settings")
    return 1 if any("STILL:" in line for line in lines) else 0


def cmd_sync_refs(proj, a) -> int:
    import refs
    with wl.edit(proj, doc_path(proj, a), visible=not a.hidden) as (ws, doc):
        order = refs.sync_references(proj, doc)
        res = wl.update_all(doc)
        print(f"reference list rebuilt: {len(order)} entries, in order of first citation")
        for n, k in enumerate(order, 1):
            print(f"  [{n}] {k}")
        for e in res["errors"]:
            print(f"  Error! field: {{{e['code']}}}")
    return 0


def cmd_sort_cites(proj, a) -> int:
    import refs
    path = doc_path(proj, a)
    with wl.WordSession(proj, visible=not a.hidden) as ws:
        doc = ws.open(path, read_only=True)
        bad = refs.unsorted_groups(proj, doc)
        for g in bad:
            print(f"  out of order: {', '.join(g['shown'])} ({', '.join(g['keys'])})")
    if not bad:
        print("every citation group is already in ascending order; nothing changed")
        return 0
    with wl.edit(proj, path, visible=not a.hidden) as (ws, doc):
        log = refs.sort_citations(proj, doc, ws.word)
        res = wl.update_all(doc)
        for ln in log:
            print("  " + ln)
        if res["errors"]:
            raise RuntimeError(f"'Error!' fields after sorting: {res['errors']}; not saving")
        if refs.unsorted_groups(proj, doc):
            raise RuntimeError("a citation group is still out of order; not saving")
    print(f"sorted {len(bad)} citation group(s)")
    return 0


def _report(text: str, out: str | None) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")


def cmd_audit(proj, a) -> int:
    import audit
    text, code = audit.run_audit(proj, doc_path(proj, a), visible=not a.hidden)
    _report(text, a.out)
    return code


def cmd_xrefs(proj, a) -> int:
    import xrefs
    text, code = xrefs.run_check(proj, doc_path(proj, a), visible=not a.hidden)
    _report(text, a.out)
    return code


def cmd_check(proj, a) -> int:
    import audit
    import xrefs
    path = doc_path(proj, a)
    t1, c1 = audit.run_audit(proj, path, visible=not a.hidden)
    t2, c2 = xrefs.run_check(proj, path, visible=not a.hidden)
    out = proj.paths["cache"] / "checks"
    out.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    (out / f"audit_{stamp}.txt").write_text(t1, encoding="utf-8")
    (out / f"xrefs_{stamp}.txt").write_text(t2, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(t1.split("SUMMARY")[-1].strip())
    print(t2.split("## Violations")[-1].strip())
    print(f"\nfull reports: {out / f'audit_{stamp}.txt'} and {out / f'xrefs_{stamp}.txt'}")
    print("CHECK: " + ("PASS" if c1 == 0 and c2 == 0 else "FAIL"))
    return 1 if (c1 or c2) else 0


def cmd_snapshot(proj, a) -> int:
    """A read-only copy of the report in the snapshots folder, named
    thesis_vNN_<label>.docx, with its hash recorded in the versions log."""
    src = proj.paths["report"]
    if wl.own_lock_files(src):
        raise SystemExit("the report seems to be open in Word (a ~$ lock file is next to it): "
                         "save and close it, then take the snapshot")
    label = re.sub(r"[^A-Za-z0-9_-]+", "-", a.label).strip("-")
    snaps = proj.paths["snapshots"]
    snaps.mkdir(parents=True, exist_ok=True)
    nums = [int(m.group(1)) for f in snaps.glob("*.docx") if (m := re.search(r"_v(\d+)", f.stem))]
    n = max(nums, default=0) + 1
    dest = snaps / f"{src.stem}_v{n:02d}_{label}.docx"
    data = src.read_bytes()
    dest.write_bytes(data)
    os.chmod(dest, stat.S_IREAD)
    digest = wl.sha256(dest)
    log = proj.paths["versions_log"]
    if not log.exists():
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("# Report versions\n\nRead-only snapshots of the report, newest last. Never edit one; "
                       "to go back, copy it over the report and say so in the log.\n\n"
                       "| Version | Date | File | SHA-256 | What it holds |\n|---|---|---|---|---|\n",
                       encoding="utf-8")
    rel = dest.relative_to(proj.root) if proj.root else dest
    with log.open("a", encoding="utf-8") as f:
        f.write(f"| v{n:02d} | {dt.date.today().isoformat()} | `{rel.as_posix()}` | `{digest[:16]}…` | "
                f"{a.note or label} |\n")
    print(f"snapshot v{n:02d}: {dest} (read-only, sha256 {digest[:12]}...), recorded in {log.name}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hidden", action="store_true", help="do not show the Word window")
    ap.add_argument("--workspace", type=Path, help="the thesis workspace (default: the one around this folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check-template").set_defaults(fn=cmd_check_template)

    s = sub.add_parser("test-copy")
    s.add_argument("name")
    s.add_argument("--from", dest="source")
    s.set_defaults(fn=cmd_test_copy)

    s = sub.add_parser("find")
    s.add_argument("text")
    s.add_argument("path", nargs="?")
    s.add_argument("--how", default="contains", choices=["exact", "startswith", "contains"])
    s.set_defaults(fn=cmd_find)

    s = sub.add_parser("replace")
    s.add_argument("path", nargs="?")
    s.add_argument("--index", type=int, required=True)
    s.add_argument("--expect", required=True, help="the paragraph's current text (guard)")
    s.add_argument("--text", required=True)
    s.add_argument("--keep-highlight", action="store_true")
    s.set_defaults(fn=cmd_replace)

    s = sub.add_parser("update")
    s.add_argument("path", nargs="?")
    s.set_defaults(fn=cmd_update)

    s = sub.add_parser("place", help="place a Markdown chapter draft (see place_draft.py)")
    s.add_argument("draft")
    s.add_argument("path", nargs="?")
    s.add_argument("--chapter", type=int, required=True)
    s.add_argument("--replace-placed", action="store_true")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_place)

    s = sub.add_parser("pdf")
    s.add_argument("out")
    s.add_argument("path", nargs="?")
    s.add_argument("--pages", help="physical pages, e.g. 1-1 or 3-5")
    s.add_argument("--chapter", type=int, help="only this chapter's pages")
    s.add_argument("--png", help="also render the PDF pages to PNG in this folder")
    s.set_defaults(fn=cmd_pdf)

    s = sub.add_parser("text")
    s.add_argument("out")
    s.add_argument("path", nargs="?")
    s.set_defaults(fn=cmd_text)

    s = sub.add_parser("comments", help="list a Word file's comments and tracked changes (read-only)")
    s.add_argument("file")
    s.add_argument("--out", help="also write the list here (for example .cache/comments.md)")
    s.set_defaults(fn=cmd_comments)

    s = sub.add_parser("cite", help="cite .bib keys after a text in a paragraph, then sync and update")
    s.add_argument("--path")
    s.add_argument("--para", type=int, required=True, help="paragraph index (see `find`)")
    s.add_argument("--after", required=True, help="text the citation goes right after")
    s.add_argument("keys", nargs="+")
    s.set_defaults(fn=cmd_cite)

    for name, fn in (("sync-refs", cmd_sync_refs), ("sort-cites", cmd_sort_cites)):
        s = sub.add_parser(name)
        s.add_argument("path", nargs="?")
        s.set_defaults(fn=fn)

    for name, fn in (("audit", cmd_audit), ("xrefs", cmd_xrefs)):
        s = sub.add_parser(name)
        s.add_argument("path", nargs="?")
        s.add_argument("--out")
        s.set_defaults(fn=fn)

    s = sub.add_parser("tables", help="set every chapter table to the workspace's table settings "
                                      "(header row, table design, kept whole)")
    s.add_argument("path", nargs="?")
    s.set_defaults(fn=cmd_tables)

    s = sub.add_parser("check", help="audit and link check together; both must pass")
    s.add_argument("path", nargs="?")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("snapshot", help="a dated read-only copy of the report")
    s.add_argument("--label", required=True, help="what it holds, e.g. ch1")
    s.add_argument("--note", help="a longer note for the versions log")
    s.set_defaults(fn=cmd_snapshot)

    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    proj = workspace.load(a.workspace)
    return a.fn(proj, a)


if __name__ == "__main__":
    sys.exit(main())
