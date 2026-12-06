# The Word engine

Python helpers that drive the installed desktop Microsoft Word through COM (pywin32), so that a thesis report is built inside the university's own Word template. The `report` skill calls them; a student never needs to run them by hand.

**They never touch a `.docx` file's internals.** Every change is made by Word itself, through its object model (styles, ranges, fields, Find, export), as through Word's menus. The only file-level operation is a plain byte copy (a test copy, or the workspace's copy of the template).

**Nothing in here is specific to one university.** Style names, caption formats, chapter titles, list titles and the template's hash come from the pack's template profile (`packs/<pack>/templates/<id>/profile.yaml`). Paths and report settings come from the workspace's `thesis.yaml`. Built-in Word styles are found by Word's built-in style constants, so the engine works in any Word display language.

## Requirements

- Windows with desktop Microsoft Word (Microsoft 365 or Office 2016 or later).
- Python 3.11 or later, run as `py`. Install the packages once:
  `py -m pip install --user -r engine/requirements.txt`
- Run the engine with plain `py`, **not** `py -I`: isolated mode hides the user's site-packages, where pywin32 is installed.

## Safety built in

- **The template never changes.** Every run checks the SHA-256 of the pack's template, and of the workspace's read-only copy, against the profile, before and after. It stops if either differs. The helpers refuse to open the template or a snapshot for editing, or to save over one.
- **Our own Word instance.** Each run starts a new Word process (`DispatchEx`), records its process ID and quits only that process. The student's own Word windows are never touched. Alerts are off in that instance, so no dialog can block it.
- **No half-saved files.** `edit()` saves only when the whole block succeeds. On any error the document is closed without saving.
- **Lock files.** A document is not opened for editing while a `~$` lock file sits next to it (it may be open in Word). Close it first.
- **Placed chapters are Word's.** Placing a draft replaces a chapter only while it still holds the template's sample content. After that, changes are made in Word (or deliberately, with `--replace-placed`, on a test copy first).

## Files

| File | What it is |
|---|---|
| `workspace.py` | Finds the workspace (`thesis.yaml`), loads the pack and the template profile, resolves style names in an open document. `for_pack()` gives a project with no workspace, for the self-test |
| `wordlib.py` | The library: `check_template`, `make_test_copy`, `WordSession`, `edit`, `find_paragraphs`, `replace_paragraph_text`, `apply_table_settings`, `update_all`, `field_errors`, `export_pdf`, `pdf_pages_to_png` |
| `word.py` | The command line (below) |
| `bib.py` | Reads the workspace's `.bib` and formats entries in the citation style (IEEE in v0.1) |
| `refs.py` | Citations and the reference list: a numbered `references` list with a `ref_<key>` bookmark per entry, and citations as cross-references to those numbers. Syncs the list in order of first citation and sorts citation groups |
| `place_draft.py` | Places a Markdown chapter draft into the report (see its docstring for the markers) |
| `audit.py` | The read-only audit against the template (below) |
| `xrefs.py` | The read-only link check (below) |
| `selftest.py` | Checks on copies of a pack's template; run after any change here, and for every new template |
| `tests/` | The self-test's bibliography (two real papers), figure and test drafts |

## Commands

Run them from inside a thesis workspace, or pass `--workspace PATH`. `PATH` defaults to the workspace's report (`report/thesis.docx`).

```powershell
py engine/word.py check-template
py engine/word.py test-copy NAME [--from PATH]          # byte copy into .cache/word-tests/
py engine/word.py find "TEXT" [PATH] [--how exact|startswith|contains]
py engine/word.py replace --index N --expect "OLD" --text "NEW" [PATH]
py engine/word.py update [PATH]                         # every field, the contents and the lists; save
py engine/word.py place DRAFT --chapter N [PATH] [--replace-placed] [--dry-run]
py engine/word.py cite --para N --after "TEXT" KEY [KEY ...] [--path PATH]
py engine/word.py sync-refs [PATH]                      # the list in order of first citation, then update
py engine/word.py sort-cites [PATH]                     # every citation group ascending, then update
py engine/word.py audit [PATH] [--out FILE]
py engine/word.py xrefs [PATH] [--out FILE]
py engine/word.py check [PATH]                          # audit and link check; both must pass
py engine/word.py pdf OUT.pdf [PATH] [--pages 3-5 | --chapter N] [--png DIR]
py engine/word.py text OUT.txt [PATH]                   # the main text, read-only (overlap check)
py engine/word.py snapshot --label ch1 [--note "..."]   # a read-only copy in report/versions/
py engine/selftest.py --pack PACK [--template ID] [--hidden] [--only 1,9]
```

Put `--hidden` before the command (`word.py --hidden check`) to run without showing the Word window. `pdf --pages` counts physical pages from the title page, not the printed page numbers.

## The audit

`audit.py` opens the document and a fresh copy of the template, both read-only, and prints a report. It changes nothing. Exit code 1 means at least one violation.

It aligns the document's paragraphs with the template's (by style and text, with field codes rather than results) and classes each one: **template** (unchanged sample text, counted, not checked), **edited** (a template paragraph whose text was replaced in place), **ours** (new) and **generated** (the contents and the lists, Word's own output).

| Section | Checks |
|---|---|
| 1 | Every style's definition, styles added or removed, page setup, headers and footers, document settings |
| 2 | Each new or edited paragraph uses a style the profile allows; the profile's `never` styles are named with the reason |
| 3–4 | The profile's justified styles are justified; no direct paragraph or font formatting on top of the style (bold and italic are warnings). Keeping a table's caption and rows together is allowed when the workspace keeps tables whole |
| 4b | Chapter tables follow the workspace's table settings (kept whole; the optional table design) |
| 5 | The heading outline with Word's numbers, skipped levels, typed heading numbers, headings in capitals, fake headings |
| 6 | Highlighted text: expected in unchanged template placeholders, a violation in new text |
| 7 | Fields showing "Error!": the template's own expected ones are listed as expected |
| 8 | New captions have a SEQ field; no typed figure, table, section, chapter or citation numbers |

It cannot judge how pages look (export a PDF and look), whether a figure is explained in the text, or whether a cross-reference points to the right item.

## The link check (`xrefs`)

`xrefs.py` opens the document read-only and checks, for the whole document:

1. Every cross-reference and citation points to a bookmark that exists and shows what its target shows now ("Chapter 4", "1.4.2", "Figure 1-1", "[3]"). No field shows "Error!".
2. Every figure and table caption is referred to at least once (the template's own sample captions are expected).
3. Every reference entry is cited, and the list is in order of first citation (if not: `sync-refs`).
4. The table of contents and the lists of figures and tables match the headings and captions.
5. Every citation group is in ascending order (if not: `sort-cites`).

It also prints which chapter refers to which, for a review by eye. It changes nothing.

## Things Word does that the engine works around

- Paragraph indices shift after any insertion: look paragraphs up again by text after changing the document.
- Read text with field codes (`TextRetrievalMode.IncludeFieldCodes`) when comparing, so updating fields does not change the result.
- A new paragraph can inherit a placeholder's highlight, and after a heading Word starts a Normal paragraph: both are reset.
- A heading's `_Ref` bookmark starts at the heading's first character: insert before deleting, never the other way round.
- Smart Cut and Paste deletes a space next to a deleted field: it is off in our instance while citation groups are re-inserted.
- Bookmark names compare without case.
