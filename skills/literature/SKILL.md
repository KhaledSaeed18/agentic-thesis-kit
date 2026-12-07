---
name: literature
description: Find, check, file and read a thesis's sources, in a workspace made by agentic-thesis-kit. Use when a student wants to find papers on a topic, review the literature, add a source or a DOI, bring in a folder of PDFs or a BibTeX or Zotero export, download open-access copies, take notes from papers, or find the gaps in the field. Every source is checked against its registered record before it gets a bib entry; only legal open-access copies are downloaded. Ends with filed papers, a catalogue, notes with exact numbers and pages, a gap list and a survey report.
---

# Literature

The kit's folder is `${CLAUDE_PLUGIN_ROOT}`. The engine is `py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py"` (written `LIT` below). Run it with plain `py`, never `py -I`, from inside the workspace (the folder with `thesis.yaml`). Write the command out in full every time, one command per call: do not put it in a shell variable or chain several commands. Each command's result decides the next step.

## Rules that are never broken

1. **No invented sources, identifiers, numbers or quotations.** A bib entry is written only by `LIT add` or `LIT import-bib`, from the source's registered record (Crossref, DataCite, doi.org or arXiv). Never type an entry from memory.
2. **Legal copies only.** Download only what `LIT fetch` finds open. When a server refuses, the student downloads the paper in a browser or through the library. Never use a shadow library, and never work around a sign-in or robot check.
3. **No personal data leaves the machine.** Never send a student's name or email anywhere, and never get an API key for them. If OpenAlex's free daily budget runs out, tell the student how to get their own key (the message says how). The key goes only in the environment variable `OPENALEX_API_KEY`.
4. **A cited key never changes.** Drafts and the report cite it.
5. **Every source considered gets a catalogue row** (`sources/catalogue.csv`): included or excluded, each with a one-line reason. Every search is logged in `sources/searches.md`. This is how the students show the committee how they found their sources. Only the engine writes these two files: never edit them by hand.

## 0. Read first

1. `thesis.yaml`, and the rules about sources (peer review, years, how many, where kept): `py "${CLAUDE_PLUGIN_ROOT}/engine/supervisor.py" rules --for literature`. These win over anything below.
2. What exists already: run `LIT list`, and read `sources/searches.md`, `notes/gaps.md` and `notes/survey.md` if they exist.
3. The topic and the research questions: `drafts/proposal.md` (its RQ1, RQ2, ...) if it exists, the chosen candidate in `ideas/candidates.md`, and any draft that states them. Sources the proposal included are already in the catalogue, with notes, and `notes/gaps.md` may hold the first gap: build on them.

## 1. Agree the scope

Write the scope at the top of `notes/survey.md` and show it to the students before searching:
- **Research questions:** two to four, each one sentence. Take the proposal's RQ1, RQ2, ... when there is one.
- **Criteria:** years, kinds of work (peer-reviewed papers, preprints, datasets), language, and what puts a work out of scope.
- **Subjects:** three to six short folder names (`detection`, `datasets`, `background`). Each included paper is filed under one.

Wait for the students' go. If they changed something, update the file.

## 2. Search

For each research question, run two or three searches with different words:

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" search "unsupervised intrusion detection IoT autoencoder" --years 2018-2026 -n 25
```

- Options: `--sort cited` (the most cited first) or `--sort recent`, `--type article|preprint|dataset|review`, `--oa` (only works with an open copy), `--abstracts` (show abstracts: use with `-n 10`).
- Where the words are looked for: `--in all` (titles, abstracts and full texts: the default), `--in abstracts` (titles and abstracts: the default with `--sort`) or `--in titles`. Use `--in titles` when the words have other senses: "device identification" also matches papers that identify attacks.
- Each search costs $0.001 of OpenAlex's free daily budget (about 100 searches a day without a key). Every command prints what is left. One work looked up by its DOI costs nothing.
- Results already in the catalogue are marked `[included: key]` or `[excluded: key]`.

## 3. Screen

Read the titles, then the abstracts (`--abstracts`) of the possible ones, against the criteria.
- A work worth reading: `LIT add ID --candidate --why "REASON"` (the ID is the DOI, `arXiv:NNNN.NNNNN` or the OpenAlex `W...` that the search shows). Candidates get a row but no bib entry yet.
- A work you read and reject: `LIT exclude ID --why "REASON"`. You do not need to record every result you skip by its title alone.

## 4. Include

For each candidate the students' questions need, after reading its abstract and, if possible, its text:

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" add KEY_OR_ID --subject detection --why "first unsupervised NIDS run on a Raspberry Pi"
```

It resolves the identifier to the registered record, writes the bib entry, and marks the row included with the date and service it was checked against. Read its output:
- **"published as DOI ..."**: a preprint whose published version is known. The published version is added instead, and its arXiv copy is kept for `fetch`. Cite the published version.
- **"a published version seems to exist"**: check the DOI it gives. If it is the same work, add that DOI and exclude the preprint.
- **"no registry holds this work (no DOI)"**: the entry comes from OpenAlex. Open the paper's first page (after `fetch`) and correct the entry by hand: title capitals, authors, venue, pages, URL. Tell the students you did.
- **"RETRACTED"**: the work is recorded as excluded. Never cite it as evidence.
- **Not found**: say so. Never guess another identifier.

**Follow the references.** Once five or more sources are included, run `LIT coverage`. It lists works that several included sources cite but the catalogue lacks, and the most cited works that cite the set. Treat each as a lead: screen it like a search result.

**Bring in what the students have:**
- A folder of PDFs: `LIT import-pdfs FOLDER --subject SUBJECT`. Each PDF is identified by the DOI or arXiv ID on its first pages, checked against its title, added, and copied (never moved) into `sources/papers/<subject>/<key>.pdf`. PDFs it cannot identify are listed: find their DOI with `LIT search` and add them.
- A BibTeX file, or a Zotero library exported as BibTeX: `LIT import-bib FILE --subject SUBJECT`. Each entry is checked against its record and keeps its key. An entry that does not match its record is left out and listed. If the entries belong to different subjects, import the file once without `--subject`, then file each source with `LIT add KEY --subject SUBJECT` (it writes no second entry). Never split the file.

## 5. Fetch and extract

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" fetch
```

It downloads the open copies of the included sources into `sources/papers/<subject>/<key>.pdf` and extracts their text into `.cache/papers_text/<key>.txt`. A PDF the students already have, named after its key anywhere under `sources/papers/`, is used where it is and not downloaded again. Give the students its list of papers to download by hand, each with the path to save it to. Once they have, run `LIT text`. Datasets have no paper; their notes quote their record.

## 6. Take notes

One note per included source, `notes/<key>.md`. The format is in `notes/README.md`. Start them with `LIT note KEY [KEY ...]` (one command for several keys), which never overwrites a note.

- Read the source's text, `.cache/papers_text/<key>.txt`. To find where a fact is, run `LIT read KEY --find "EXACT WORDS"`: it gives the PDF page (or the section, for Europe PMC text, which has no pages) of every match. `LIT read KEY --page N` shows one page. Do not count page breaks yourself. Say in the note's second line which copy the page numbers belong to (the publisher's PDF, the arXiv copy); if the copy prints its own page numbers (proceedings, journals), give those, and check one against the page's footer.
- One fact per row, with the source's exact numbers and units, and where it is: section, table or figure, and page. Quote exact words in quotation marks.
- Note what the thesis needs: the method, the data and setting, the main results with their numbers, and the limits the authors state. End with "Use for:" (which chapter and claim) and "Limits:".
- **Many papers:** in Claude Code, give each paper (or a batch of three) to a subagent with the paper's text path and the note format. Ask it to return the note's rows. Read every row it returns against the text before you write the note.

Then check them:

```
py "${CLAUDE_PLUGIN_ROOT}/engine/lit.py" check-notes
```

Fix every FAIL and WARN. A number "not in the source's text" means the fact must be read again in the source, not that the check is wrong.

## 7. The gap list

Write `notes/gaps.md`, in the format of `notes/README.md`. Each gap is a `##` section that:
- states the gap with its scope: "among the N included studies, none measured X on Y", never "no one has studied X";
- cites the facts it rests on as `key:ID` (for example `mirsky2018kitsune:K4`);
- says why it matters for this thesis, in one sentence.

Run `LIT check-notes` again: it checks that every gap cites facts that exist.

## 8. The survey report

Finish `notes/survey.md` under the scope:
- **How the sources were found:** the number of searches and their dates (from `sources/searches.md`), the service (OpenAlex), and the counts: works considered, included and excluded, with the main reasons for excluding.
- **One section per subject:** what its sources show, in the students' terms, citing `[@key]` and fact IDs.
- **The gaps:** one line each, pointing to `notes/gaps.md`.
- **Limits of the search:** one index, the languages and years searched, and what the student downloaded by hand or could not get.

## 9. Check and hand over

1. Run the `audit` skill's source check: `LIT verify`. Every FAIL is fixed before the students cite the source.
2. Add a dated line to `log/CHANGELOG.md`: what was searched, how many sources were included, which notes were written.
3. If the work moved the thesis on, suggest setting `stage: literature` (or the next stage) in `thesis.yaml`. Change it only after the students agree.
4. Tell the students, briefly: how many sources were included and excluded, the gaps, the papers they must download by hand, the entries you corrected by hand, and anything you could not check.
