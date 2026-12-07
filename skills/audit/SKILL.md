---
name: audit
description: Check a thesis's sources and claims, in a workspace made by agentic-thesis-kit. Use before a draft is handed in or placed in the report, when a student asks whether their references are right, whether a source really exists or says what the text claims, whether a paper was retracted, or how well their sources cover the field. Checks each bib entry against its registered record, every number in the drafts against the cited sources, the notes and the gap list, and the coverage of the field. Reports only; changes nothing without the students' agreement.
---

# Audit the sources and claims

The kit's folder is `${CLAUDE_PLUGIN_ROOT}`. The engine is `py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py"` (written `LIT` below). Run it with plain `py`, never `py -I`, from inside the workspace. Write each command out in full, one per call.

The audit **reports and never edits** (decision D27). Every check writes its report to `.cache/audit/`. A fix is made only after the students agree to it, and a cited key never changes.

First read the rules about sources and claims: `py "${CLAUDE_PLUGIN_ROOT}/engine/supervisor.py" rules --for audit`. A supervisor's rule (only peer-reviewed sources, no sources older than a given year) is checked with the rest, and its findings are reported like the others.

Run the checks in this order. Each one ends with a `RESULT:` line.

## 1. Every source exists and its entry is right

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" verify
```

For each bib entry it fetches the registered record again (by DOI or arXiv ID, or by title for an entry with neither) and compares the title, authors, year, venue, type, volume and pages. It also checks the drafts, the bib and the catalogue against each other.

| Finding | What to do |
|---|---|
| `FAIL ... NOT FOUND` | The work could not be found. Search for it (`LIT search "TITLE"`). If it does not exist, the citation must go: tell the students at once. |
| `FAIL title does not match` / `first author differs` | The entry names the wrong work, or the DOI is wrong. Find the right record; never just copy the record's title over the entry. |
| `FAIL ... RETRACTED` | The work was retracted. It must not be cited as evidence. Tell the students which sentences cite it. |
| `WARN year / venue / pages / volume` | Correct the entry from the record, after the students agree. |
| `WARN cited as a preprint, but it is published` | Offer to cite the published version (add its DOI with `LIT add`). The key stays. |
| `FAIL ... cited in ... but is not in the bib` | A draft cites a key with no entry: find and add the source, or remove the citation. |
| `WARN ... the catalogue excludes it` | The students excluded a source they cite: ask which is right. |
| `INFO a web page or software` | No registry holds it. Open the URL and check it by hand. |

## 2. Every number in the drafts is in a cited source

First bring the sources' text up to date:

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" text
```

It extracts the text of every PDF in `sources/papers/` that has none, and extracts again any text whose pages do not match its PDF (text made by an older kit). Then, for each draft in `drafts/`:

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" claims drafts/chN_name.md
```

It checks every number in each cited sentence and table row against the cited sources' text (`.cache/papers_text/`, made by `LIT fetch` and `LIT text`) and their notes, and gives the page where each number was found (`--verbose` lists them all).
- **Not found in any cited source:** read the sentence and the source (`LIT read KEY --find "WORDS"` shows each place a phrase occurs, with its page). Either the number is wrong, the citation points to the wrong source, or the source writes it differently (a percentage as a fraction, say). Report which, with the page.
- **Not checked (no text and no note):** get the paper's text (`LIT fetch`, or a PDF the students download), or write its note, then run the check again.
- **Numbers in sentences without a citation:** each is either the students' own result, or it needs a citation. A result must carry its run (`[RUN: ...]`) or come from a generated results table: the claims check counts those as traced to runs.
- **Results:** if the workspace has experiments, run `py "${CLAUDE_PLUGIN_ROOT}/engine/experiments.py" check`. It compares every `[RUN: ...]` result and every generated table cell with the recorded runs, and checks the plan, the datasets' hashes and the runs' records. Report each `!!` line, and the notes: experiments planned with no runs, runs whose code had uncommitted changes, and test runs made before the last validation run (a choice made after seeing test results makes them optimistic). Also run `py "${CLAUDE_PLUGIN_ROOT}/engine/figures.py" check`: a plot made before its runs changed shows old results.
- **Rounded:** fine, unless the rounding changes the meaning.

A found number does not prove the sentence right. Then check the claims themselves:

## 3. Every cited sentence says what its source says

The `claims` report counts the cited sentences with no number. Read each cited sentence against its note, or against the source's text where the note is silent. Check:
- the source says it, at the same scope: the dataset, the setting, the model size, the year;
- a preprint is named as a preprint where the claim depends on it;
- motivation sources (articles, vendor pages) are not used for research claims.

**Many sentences:** in Claude Code, give each chapter (or each source) to a subagent, with the draft, the notes and the text paths. Ask it to return, for each cited sentence, "supported", "partly supported" or "not supported", with the page. Read every "partly" and "not supported" yourself before you report it.

## 4. The notes and the gap list

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" check-notes
```

It checks that each note's facts have IDs and a location, that their numbers are in the source's text, and that every `key:ID` in `notes/gaps.md` exists. It does not check the page a fact gives: to check one, run `LIT read KEY --find "WORDS"`, which gives the PDF page. Report a wrong page; do not change a note without the students' agreement.

## 5. Coverage of the field

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" coverage
```

It lists the included sources by year and kind, the works that several included sources cite but the catalogue lacks, and the most cited works that cite the set. These are leads, not proof of a gap. Say which ones the students should look at, and why. Adding them is the `literature` skill's work.

## 6. Report

Tell the students, in one short message:
- the results of the four checks (FAIL, WARN and OK counts), and of the supervisor's rules for the audit;
- every FAIL, with the sentence or entry and what must happen;
- the WARNs worth their time, and the fixes you propose;
- what the audit could not check: sources without text or notes, web pages, paraphrase.

Then, only for the fixes they accept, change the bib entry, note or draft, run the check again, and add a dated line to `log/CHANGELOG.md`.
