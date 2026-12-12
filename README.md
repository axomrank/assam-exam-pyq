# Assam Exam PYQ: 2,398 previous-year questions with answers (ADRE, APSC, TET, HS TET, Police)

> 2,398 previous-year questions from 23 Assam recruitment papers (ADRE, APSC CCE, TET, HS TET, Assam Police, DME), with answers, topic tags and source PDFs.

**[Live site](https://blog.axomrank.com/adre-previous-year-questions-analysis/)** · [Part of AxomRank](https://github.com/axomrank)

## At a glance

- **2,398 questions** from **23 papers** across seven exams: ADRE 2022 and 2024, APSC CCE Prelims 2023–2025, Assam Police SI and Constable 2025, Assam Special TET 2021, Assam HS TET 2021, DME 2025
- **Every question has an answer.** The source is stated: official final key, official provisional key, or a worked solution with its reasoning
- **Three-level topic tags** (subject → topic → subtopic) for analysis and practice sets
- **Start with [`questions.csv`](questions.csv).** Per-paper JSON files are the canonical data
- Analysis built from this data: [ADRE](https://blog.axomrank.com/adre-previous-year-questions-analysis/) and [APSC](https://blog.axomrank.com/apsc-cce-prelims-previous-year-questions-analysis/)

## Full dataset: 194 papers, 18,853 questions, and the website

Alongside the curated bank above, this repository holds a wider set built from every Assam paper that could be found, and the website built from it:

- **[`dataset/`](dataset/)**: 194 MCQ papers from 77 exams and posts (2012–2026), with original PDFs, official keys, extracted text and one JSON file per paper. See [`dataset/README.md`](dataset/README.md)
- **[`dataset/assam_pyq_all_questions.csv`](dataset/assam_pyq_all_questions.csv)** and **[`dataset/assam_pyq.sqlite`](dataset/assam_pyq.sqlite)**: every question in one table, with a five-level topic path (`subject > topic > subtopic > subsubtopic > microtopic`), question-format flags, complexity, and importance and depth scores
- **[`site/`](site/)**: the whole of [pyq.axomrank.com](https://pyq.axomrank.com/), in AxomRank's brand (maroon and ivory, Rang Ghar wordmark, gold winged insignia):
  - [`/practice`](https://pyq.axomrank.com/practice/): attempt any paper as a timed test, or practise by topic (592 topic sets)
  - [`/book`](https://pyq.axomrank.com/book/): the question bank as a book, one chapter per subject, ordered by the topic tree, with answers and reasons. PDF volumes are release assets
  - [`/download`](https://pyq.axomrank.com/download/): every original booklet and answer key, linked from this repository
  - [`/dashboard`](https://pyq.axomrank.com/dashboard/): what is asked most and how deeply, with deep dives into History, Geography and Polity
- **[`pipeline/`](pipeline/)**: the scripts that built the dataset, the taxonomy ([`pipeline/taxonomy/`](pipeline/taxonomy/README.md)), the book and the site. `pipeline/build_all.sh` rebuilds everything after the data

Topic labels come from a curated tree with a closed vocabulary (`pipeline/taxonomy/tree/`), assigned by keyword rules and checked by `pipeline/taxonomy/check.py`. L1–L3 are always filled. L4 and L5 are filled where the tree has a finer level, and say `General` when no rule matched. About 80% of the wider set's text is OCR. Match-the-following questions are text, with options as pairs (`a-3, b-1, ...`); page images are kept only where text cannot carry the question. Where no official key was found, answers were written by Claude and are marked `ai_answer`. The curated 23-paper bank above remains the checked reference.

## Quick start

```bash
python scripts/taxonomy.py --check
python -m unittest discover -s scripts -p 'test_*.py'
```

## Overview

Previous-year question papers (PYQs) of Assam recruitment exams: the original PDFs
plus machine-readable JSON/CSV. Every question has its four options, the answer
key where one is available, and an image of the question whenever it cannot be
represented as plain text. English only.

**Start with [questions.csv](questions.csv)** — all 2,398 extracted questions from
23 papers across seven exams, with subject/topic/subtopic hierarchy, answer keys,
review flags, and paths to the source PDFs and question images. Filter `exam`,
`year`, and `paper_code` to select a paper. CSV booleans use `0`/`1`; list fields
use `|` separators (`review_notes` uses ` ; `). A blank answer means no unique
validated letter could be assigned; read `answer_note` for the specific issue.

## Answer provenance and question issues

All 2,398 questions now have an answer. Of the 949 previously unanswered records,
935 have worked solutions and 14 were editorially revised to resolve defective
wording, missing options, or ambiguous assumptions. These 14 are practice
adaptations, marked `editorially_revised=1` with `answer_source=editorial_solution`.
Their `revision_note` distinguishes them from the original examination questions.
Original questions and options, the identified issue, and the revised versions
are preserved together in `scripts/editorial_revisions.json`.

`answer_source: worked_solution` identifies a worked answer rather than an
official examination-board key. Its reasoning is recorded in `answer_note`;
multiple valid options use comma-separated letters. Historical factual questions
are interpreted at the examination date. These worked solutions have not been
independently moderated or certified by the examining bodies.

`scripts/solutions/` stores the per-paper answer letters and reasoning.
`scripts/question_corrections.json` preserves image-checked repairs to merged OCR
question text and option labels. `scripts/answer_issues.json` records the original
14 defects. Revised items are self-contained text questions; original diagram
paths are retained in the revision log, and PDF/page references still point to
the original booklet. Original PDFs and image files are preserved. Refresh the data
with `python scripts/answers.py`; PDF extraction reapplies these annotations too.

| Exam | Papers | Source of the booklets | Answer key |
|------|--------|------------------------|------------|
| ADRE (SLRC Grade III & IV) | 2022, 2024: 10 papers | SLRC booklets | 2024 official final; 2022 none |
| APSC CCE Prelims | 2023–2025: GS-I and GS-II | apsc.nic.in (scanned, OCR) | official provisional |
| Assam Police Constable | CWT-2025 Paper II | slprbassam.in | official provisional |
| Assam Police SI | CWT-2025 Paper I | slprbassam.in | official final |
| Assam HS TET (Higher Secondary) | 2021 Paper I (GHT-21), Paper II Option A Commerce (OHT-21) | AglaSem Docs (unofficial copies) | none |
| Assam TET | 2021 Special TET Paper I | AglaSem Docs (unofficial copies) | none |
| DME (Grade III) | 2025 Technical, Non-Technical (partial scans: Q1–50 with gaps) | third-party copies (scanned, OCR) | none |

`catalog.json` lists every extracted paper with its counts and any question numbers that could not be read (`missing_q_nos`); `scripts/booklets.json`
records each paper's title, conducting body, source URL and key status.

## Layout

```
exams/<EXAM>/
  <YEAR>/source/<paper>.pdf                 question booklet
  <YEAR>/source/answer_keys/<paper>_key.pdf official key (or a hand-made <paper>_key.csv)
  <YEAR>/data/<paper>.json                 canonical records for one paper
  <YEAR>/figures/<paper>/qNNN.png           images of questions (see below)
questions.csv         unified export of all papers; one row per question ID
scripts/extract.py     extractor (text PDFs and, via scripts/ocr.py, scanned PDFs)
scripts/booklets.json  per-paper metadata
catalog.json
```

## Question record

| Field | Meaning |
|-------|---------|
| `id` | `<EXAM>-<YEAR>-<paper_code>-Q<NNN>` |
| `exam`, `year`, `conducting_body`, `paper_code`, `paper_title`, `booklet_set`, `q_no` | identity; `q_no` is the number in the booklet set stored here |
| `context` | shared instruction or reading passage for this question (e.g. "Q. 71-80 : Read the passage…"), else null |
| `question`, `options` (`A`–`D`) | English text; lowercase `(a)`–`(d)` labels are normalised to A–D |
| `answer` | `A`–`D`; `A,C` when the key accepts several; `ALL` when the key graced the question; null without a key |
| `answer_note`, `answer_source` | why an answer is not a single letter; `official_final_key`, `official_provisional_key` or a key CSV's source |
| `has_visual`, `visual_types`, `visual_in`, `images` | see below |
| `text_source` | `pdf_text` (PDF text), `ocr` (read from a scan), or `editorial_revision` (revised practice wording) |
| `source_pdf`, `page` | where the question is in the PDF (1-based page) |
| `needs_review`, `review_notes` | the extractor was unsure |
| `subject`, `topic`, `subtopic` | broad subject → subject area → specific question category |
| `topic_path` | the complete hierarchy joined with ` > `, e.g. `History > Assam History > Ahom rulers` |
| `classification_needs_review`, `classification_note` | classification needs checking against the question image or context; separate from extraction review |

## Subject hierarchy

Every extracted question has a curated three-level classification in the unified
CSV and per-paper JSON. For example:

| Subject | Topic | Subtopic |
|---------|-------|----------|
| History | Assam History | Ahom rulers |
| Mathematics | Arithmetic | Percentage |
| English | Grammar | Tenses |
| Pedagogy | Child Development | Adolescence |

`scripts/taxonomy.json` defines the subject/topic pairs. Files under
`scripts/labels/` assign a topic code and descriptive subtopic to each booklet
question number, using `q_no|code|subtopic` (inclusive ranges such as `61-64` are
supported). An optional fourth field records a classification review note.
Labels describe the tested subject rather than asserting the answer or updating
historical current-affairs facts. They are content annotations, not official
exam-board subject labels. Image-dependent, incomplete, or merged extractions may
need a classification check; see `classification_needs_review` and its note.

After editing labels, refresh all existing exports without PDF/OCR dependencies:

```bash
python scripts/taxonomy.py
python scripts/taxonomy.py --check
python -m unittest discover -s scripts -p 'test_*.py'
```

The exporter also attaches the labels on future extraction runs. Questions added
without a curated label receive empty hierarchy fields and a classification
review note; the coverage check fails until labels have been supplied.

The per-paper JSON files are the canonical data. `questions.csv` is the only
question CSV; redundant per-paper CSVs and per-exam combined exports are omitted.
`catalog.json` points each paper to its JSON and to the unified CSV. Rebuilding the
CSV reads only canonical records, so combined copies cannot duplicate questions.

## Questions with visual content

Figures, equations, symbol pictures and tables cannot be stored as text.

* **Text PDFs** (ADRE, Police, TET): figures are detected from the PDF itself
  (embedded images, vector drawings, equation fonts, picture options, columnar
  layout). Such questions get `has_visual: true`, their `visual_types`, and a PNG
  crop of the whole question in `images`.
* **Scanned PDFs** (APSC, DME): a page is a single picture, so figures cannot be
  told apart from text reliably and OCR may misread words. **Every** question from
  a scanned paper therefore has its image in `images`; `has_visual` and
  `figure_gap` mark the ones where a figure was detected (a tall blank band
  inside the question).

Text fields always hold whatever text exists. Show the image whenever
`has_visual` is true, and use it to verify any `ocr` question.

## Notes

* Multilingual booklets (ADRE, Police, TET) print each question in several
  languages; only the English version, the authoritative one, is extracted.
  Language-subject questions with no English version (e.g. Special TET Part V,
  Q121–150) are left out.
* Answer keys: add `exams/<EXAM>/<YEAR>/source/answer_keys/<paper>_key.csv` with
  columns `q_no,answer[,source]` to fill missing answers, then re-run.

## Regenerating

```bash
uv venv .venv && uv pip install -r scripts/requirements.txt
.venv/bin/python scripts/extract.py exams/*/*/source/*.pdf
```

OCR results are cached in `.ocr_cache/` (not committed); the first OCR run takes
about 15 s per scanned page.

## Roadmap: future improvements

- [ ] Add more papers: ADRE 2025/2026, APSC 2026, Assam TET 2023+, Gauhati High Court, APDCL and DHS
- [ ] Add Assamese versions of the questions, where the booklets print them
- [ ] Add official keys for the 2022 ADRE papers if SLRC publishes them
- [ ] Publish a JSON API (static files) for the app and the blog's per-paper pages
- [ ] Choose a data license, and record the copyright status of the source booklets

## For AI agents and contributors

Read [AGENTS.md](AGENTS.md). Per-paper JSON is canonical. Never hand-edit `questions.csv`; regenerate it.

Commit as the `axomrank` account. Keep changes small and reviewable, and run the repository's checks before pushing.

## Part of AxomRank

[AxomRank](https://axomrank.pages.dev) offers free, bilingual preparation for Assam government exams. Related repositories:

- **Learn:** [AxomRank app](https://axomrank.pages.dev) (the learning app; private code), [axomrank.github.io](https://github.com/axomrank/axomrank.github.io) (the home page), [floor-test-simulator](https://github.com/axomrank/floor-test-simulator) (parliamentary majority simulator)
- **Explore Assam history:** [ahom-kingdom-history](https://github.com/axomrank/ahom-kingdom-history) (illustrated Ahom kingdom website and 41 reign lessons), [assam-history-map](https://github.com/axomrank/assam-history-map) (year-by-year historical map), [assam-history-characters](https://github.com/axomrank/assam-history-characters) (character sheets for Assam's history), [assam-visual-archive](https://github.com/axomrank/assam-visual-archive) (gallery of Assam scenes and photographs), [assam-heritage-ai-art](https://github.com/axomrank/assam-heritage-ai-art) (AI art gallery of Assamese heritage)
- **Open data:** [assam-exam-syllabus](https://github.com/axomrank/assam-exam-syllabus) (syllabi for 12 recruitment boards), [assam-maps](https://github.com/axomrank/assam-maps) (map portal and GIS layers), [assam-history-sources](https://github.com/axomrank/assam-history-sources) (Kamarupa inscriptions and primary sources)
- **Publishing and brand:** [axomrank-blog](https://github.com/axomrank/axomrank-blog) (exam guides built from real papers), [assam-history-books](https://github.com/axomrank/assam-history-books) (13-book history of Assam), [axomrank-brand-assets](https://github.com/axomrank/axomrank-brand-assets) (brand kit and social media library)

## License and contact

No license file yet. Question booklets are published by the examining bodies. Answers marked `worked_solution` are AxomRank's own, not official.

Corrections and questions: open an issue in this repository. AxomRank is run by Angsuman Das (sole proprietor).
