# Supervisor rules

Rules the supervisor set (D39), kept by `/thesis:supervisor` (the kit's `supervisor.py`).
They narrow the template and the program rules; they never change the template.
If one would, ask the supervisor and the students before applying it.

- **Applies to:** the kit's skills that follow the rule (`write, report`), or `all`.
- **Check:** `people`; a `thesis.yaml` setting and its value (`report.keep_tables_whole = true`);
  or a kit check (`audit`, `xrefs`, `claims`, `verify`, `check-notes`, `ideas check`).
  Several are separated by `;`.
- **Source:** the record in `log/meetings/` the rule came from, by its file name.
- **Status:** `active`, `replaced by S9 (2026-12-14)` or `withdrawn (2026-12-14)`.
  A rule is never deleted, and an ID is never reused.

| ID | Rule | Applies to | Check | Source | Status |
|---|---|---|---|---|---|
| S1 | Every number in the text comes with its source, and the source's note says where it is. | write, proposal, audit | claims; check-notes | 2026-12-06-first-meeting | active |
| S2 | Figures are drawn for the thesis; none is copied from a paper. | write, report | people | 2026-12-06-first-meeting | active |
| S3 | Chapter 1 stays within eight pages. | write, report | people | 2026-12-06-first-meeting | replaced by S6 (2026-12-07) |
| S4 | Part A trains and tests the first detector on one dataset; Part B measures it on both. | proposal, write | people | 2026-12-07-comments-on-the-proposal | active |
| S5 | Every table uses Word's Grid Table 4 - Accent 1 design, the same on every table. | report | report.table_design.style = Grid Table 4 - Accent 1 | 2026-12-07-comments-on-the-proposal | active |
| S6 | Chapter 1 stays within nine pages. | write, report | people | 2026-12-07-comments-on-the-proposal | active |
