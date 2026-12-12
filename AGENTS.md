# Working on assam-exam-pyq

Previous-year question bank for Assam recruitment exams. Part of AxomRank: see README.md for the overview and roadmap.

## Layout

- `exams/<EXAM>/<YEAR>/data/<paper>.json`: canonical records
- `questions.csv`: generated unified export (do not hand-edit)
- `scripts/labels/`: topic labels per question number. `scripts/taxonomy.json`: allowed subject/topic pairs
- `scripts/solutions/`: worked answers with reasoning. `scripts/question_corrections.json`: OCR repairs
- `dataset/`: the wider 194-paper set (`exams/<Exam>/<Cycle>/{papers,answer_keys,text,questions,images}`), the all-questions CSV/SQLite and `analysis/`. Separate from `exams/` and not covered by the tests
- `site/`: the whole of pyq.axomrank.com, deployed as-is by `.github/workflows/pages.yml`. `site/assets/brand.css` holds the AxomRank tokens; `practice/` and `dashboard/` are hand-written apps, while `index.html`, `book/`, `download/`, `practice/data/topics.js` and `dashboard/data.js` are generated
- `pipeline/`: scripts that built `dataset/`; `pipeline/taxonomy/` (curated five-level tree, classifier, checks), `pipeline/book/`, `pipeline/site/`. Run `pipeline/build_all.sh` after any data or tree change

## Commands

- `pipeline/build_all.sh` (uses `PY`, e.g. `PY=.venv/bin/python`), then `python pipeline/taxonomy/check.py`

- `python scripts/taxonomy.py && python scripts/taxonomy.py --check`
- `python -m unittest discover -s scripts -p 'test_*.py'`

## Rules

- Never present a worked solution as an official key. Keep `answer_source` accurate
- Keep original PDFs and images byte-for-byte
- Topic labels only come from `pipeline/taxonomy/tree/*.txt`; fix a label by editing the tree, never the CSV
- Record every editorial change in `scripts/editorial_revisions.json`, with the original wording
- Historical current-affairs questions are answered as at the exam date
- Commit as the `axomrank` account, in small reviewable commits.
