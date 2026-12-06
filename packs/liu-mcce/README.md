# Pack: LIU MCCE

For students of the M.S. in Computer and Communication Engineering (MCCE) at Lebanese International University (LIU), writing the thesis courses CENG695A (Part A) and CENG695B (Part B).

This pack is part of agentic-thesis-kit, an independent project. It is not an official LIU tool.

## What is in it

| File | What it holds |
|---|---|
| `pack.yaml` | The program: courses, parts, deliverables, grading, chapters per part, topic domains. Taken only from the public MCCE thesis guide, <https://mcce.khaledsaeed.tech/thesis> (read 2026-12-06). |
| `rules.md` | The template's rules (T) and the program's rules (P), each with an ID and a source. |
| `templates/cce-2025-2026/template.docx` | The CCE 2025–2026 Word template, unchanged. |
| `templates/cce-2025-2026/profile.yaml` | What the kit's engine needs to know about the template: styles, captions, chapters, page setup, and the file's SHA-256. |
| `templates/cce-2025-2026/guide.md` | What each part of the template asks for, for students and agents. |

## Where the template comes from

`template.docx` is the thesis template of the CCE program at LIU, as shared by the thesis coordinator in the program's thesis Classroom at the start of Part A (2025–2026 cohort). It is included byte for byte, so that students can start without looking for the file. Its SHA-256 is:

```
94b7903b2c65a670e1ee586d460896a39c715ceabd33fc90081c092232ad3bcd
```

**The template belongs to Lebanese International University.** It is not covered by the kit's Apache License (see the repository's `NOTICE`). The university can ask for its removal by opening an issue on the repository.

## Replacing the template

When the department publishes a new template:

1. Make a new folder under `templates/`, for example `templates/cce-2026-2027/`, and put the new file in it as `template.docx`, unchanged.
2. Copy `profile.yaml` from the previous template, then check every value against the new file: style names, caption samples, chapter titles, anchors for the self-test, and the number of expected field errors. Write the new file's SHA-256 in `sha256`. Copy and update `guide.md` the same way.
3. Run the engine's self-test on it: `py engine/selftest.py --pack liu-mcce --template cce-2026-2027`. Every check must pass.
4. Add the template to `templates.available` in `pack.yaml`, and make it the `default` when it is the current one.

A student switches a workspace to another template by setting `template:` in their `thesis.yaml`. Moving a report that is already placed into a new template is not supported yet.
