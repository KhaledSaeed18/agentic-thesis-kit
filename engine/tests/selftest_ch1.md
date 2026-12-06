# Chapter 1: Introduction

<!--
Self-test draft for engine/selftest.py. It uses every marker the placement
script reads. Its two citations are real papers (engine/tests/selftest.bib).
-->

This chapter tests the placement script: Section [XREF: 1.1] places text and a figure, and Section [XREF: 1.2] places a table.

## 1.1 First Section

A body paragraph cites one paper [@mirsky2018kitsune], then a group written in the wrong order [@meidan2018nbaiot], [@mirsky2018kitsune].

- A bullet item cites [@meidan2018nbaiot].

[FIGURE 1-1: file=selftest_figure.svg | caption=A test figure drawn for the self-test. | width=0.6]

As [XREF: Figure 1-1] shows, a figure is cross-referenced by its label and number.

## 1.2 Second Section

### 1.2.1 A Subsection

[TABLE 1-1: caption=A test table | widths=30,70]
| Item | Value |
|---|---|
| One | First row [@mirsky2018kitsune] |
| Two | Second row |
[/TABLE]

[XREF: Table 1-1] lists two rows.

## Abbreviations used

- IDS: Intrusion Detection System
- IoT: Internet of Things (a note for the authors, dropped)

## Changes

- 2026-12-06: written for the self-test.
