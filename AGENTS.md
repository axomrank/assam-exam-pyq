# Working on assam-exam-pyq

Previous-year question bank for Assam recruitment exams. Part of AxomRank: see README.md for the overview and roadmap.

## Layout

- `dataset/exams/<Exam>/<Cycle>/{papers,answer_keys,text,questions,images}`: one JSON file per paper in `questions/` holds the canonical records
- `dataset/assam_pyq_all_questions.csv`, `dataset/assam_pyq.sqlite`, `dataset/questions.csv`, `dataset/catalog.csv`, `dataset/analysis/`: generated (do not hand-edit)
- Records with `checked: true` are the 23 hand-checked papers; keep their `needs_review` and `review_notes` accurate
- `pipeline/checked_bank/`: editorial record of the hand-checked papers (revisions, worked solutions, corrections) and the merge script
- `site/`: the whole of pyq.axomrank.com, deployed as-is by `.github/workflows/pages.yml`. `site/assets/brand.css` holds the AxomRank tokens; `practice/` and `dashboard/` are hand-written apps, while `index.html`, `book/`, `download/`, `practice/data/` and `dashboard/data.js` are generated
- `pipeline/`: scripts that built `dataset/`; `pipeline/taxonomy/` (curated five-level tree, classifier, checks), `pipeline/book/`, `pipeline/site/`

## Commands

- `pipeline/scripts/rebuild.py` after editing question JSON, then `pipeline/build_all.sh` (uses `PY`, e.g. `PY=.venv/bin/python`; needs pandas and numpy)
- `python pipeline/taxonomy/check.py`

## Rules

- Never present a worked solution as an official key. Keep `answer_source` accurate
- Keep original PDFs and images byte-for-byte
- Topic labels only come from `pipeline/taxonomy/tree/*.txt`; fix a label by editing the tree, never the CSV
- Record every editorial change in `pipeline/checked_bank/editorial_revisions.json`, with the original wording
- Historical current-affairs questions are answered as at the exam date
- Commit as the `axomrank` account, in small reviewable commits.
