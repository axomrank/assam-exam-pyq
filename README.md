# Assam Exam PYQ: 18,741 previous-year questions from 194 Assam recruitment papers

> Previous-year questions from 194 papers of 77 Assam exams and posts (ADRE, APSC, Assam Police, TET, HS TET, DME, DHS, Gauhati High Court and more, 2012–2026), with answers, five-level topic tags, the original PDFs and the website [pyq.axomrank.com](https://pyq.axomrank.com/).

## At a glance

- **[`dataset/assam_pyq_all_questions.csv`](dataset/assam_pyq_all_questions.csv)** and **[`dataset/assam_pyq.sqlite`](dataset/assam_pyq.sqlite)**: every question in one table, with a five-level topic path (`subject > topic > subtopic > subsubtopic > microtopic`), question-format flags, complexity, and importance and depth scores. Start here
- **[`dataset/`](dataset/)**: one folder per exam and cycle with the original booklets (`papers/`), official keys (`answer_keys/`), extracted text, question images and one JSON file per paper (`questions/`, the canonical records). See [`dataset/README.md`](dataset/README.md)
- **[`site/`](site/)**: the whole of [pyq.axomrank.com](https://pyq.axomrank.com/), in AxomRank's brand:
  - [`/practice`](https://pyq.axomrank.com/practice/): attempt any paper as a timed test, or practise by topic
  - [`/book`](https://pyq.axomrank.com/book/): the question bank as a book, one chapter per subject, with answers and reasons. PDF volumes are release assets
  - [`/download`](https://pyq.axomrank.com/download/): every original booklet and answer key
  - [`/dashboard`](https://pyq.axomrank.com/dashboard/): what is asked most and how deeply
- **[`pipeline/`](pipeline/)**: the scripts that built the dataset, the taxonomy ([`pipeline/taxonomy/`](pipeline/taxonomy/README.md)), the book and the site. `pipeline/build_all.sh` rebuilds everything after a data change

Topic labels come from a curated tree with a closed vocabulary (`pipeline/taxonomy/tree/`), assigned by keyword rules and checked by `pipeline/taxonomy/check.py`. About 80% of the text is OCR. Match-the-following questions are text, with options as pairs (`a-3, b-1, ...`); page images are kept only where text cannot carry the question.

## Hand-checked papers

2,398 questions from 23 papers were checked by hand: ADRE 2022 and 2024, APSC CCE Prelims 2023–2025, Assam Police SI and Constable 2025, Assam Special TET 2021, Assam HS TET 2021 and DME 2025. In their JSON records they carry `checked: true`, `needs_review`, `review_notes`, `visual_in` and `visual_types`; the 14 revised for practice also carry `editorially_revised` and `revision_note`, and 344 whose topic label is uncertain carry `classification_needs_review`. These used to be a separate bank in `exams/`; in December 2026 it was merged into `dataset/` (see [`pipeline/checked_bank/`](pipeline/checked_bank/)) and removed. The old layout is in the git history at commit `5f73aef`.

[`pipeline/checked_bank/`](pipeline/checked_bank/) keeps the editorial record:

- `editorial_revisions.json`: the 14 questions revised for practice, with the original wording, the issue and the revision
- `solutions/`: per-paper worked answers with reasoning
- `question_corrections.json`: image-checked repairs to OCR text; `answer_issues.json`: questions whose printed version had a problem
- `papers.json` and `booklets.json`: paper titles, conducting body and booklet sets
- `merge.py`: how the merge was decided

## Answer provenance

`answer_source` says where each answer comes from: `official_final_key`, `official_provisional_key`, `worked_solution` (AxomRank's own reasoning, in `answer_note`), `editorial_solution` (a question revised for practice, not the original), `third_party_memory_based`, `printed_in_copy`, and `ai_answer` (written by Claude from general knowledge where no official key was found). Multiple valid options use comma-separated letters. Historical factual questions are answered as at the exam date. Worked solutions and AI answers are not certified by the examining bodies.

## Roadmap: future improvements

- [ ] Add more papers: ADRE 2025/2026, APSC 2026, Assam TET 2023+, Gauhati High Court, APDCL and DHS
- [ ] Add Assamese versions of the questions, where the booklets print them
- [ ] Add official keys for the 2022 ADRE papers if SLRC publishes them
- [ ] Publish a JSON API (static files) for the app and the blog's per-paper pages
- [ ] Choose a data license, and record the copyright status of the source booklets

## For AI agents and contributors

Read [AGENTS.md](AGENTS.md). Per-paper JSON under `dataset/exams/*/*/questions/` is canonical. Never hand-edit the CSVs or SQLite; regenerate them with `pipeline/build_all.sh`.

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
