#!/usr/bin/env bash
# Rebuild everything downstream of the question data: labels, tables, analysis, website.
# Needs python3 with pandas and numpy. Book PDFs are separate: pipeline/book/render_pdfs.py.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-python3}
$PY pipeline/taxonomy/classify_tree.py      # five-level topics -> dataset/analysis/classified.csv
$PY pipeline/analysis/metrics.py            # importance and depth per topic
$PY pipeline/analysis/build_db.py           # all-questions CSV and SQLite
$PY pipeline/analysis/deepdive.py           # themes for History, Geography, Polity
$PY pipeline/taxonomy/check.py              # integrity checks
$PY pipeline/analysis/dashboard_data.py     # site/dashboard/data.js
$PY pipeline/site/annotate_formats.py      # question type and layout into practice data
$PY pipeline/site/build_topics.py           # site/practice topic sets
$PY pipeline/book/build_book.py             # site/book
$PY pipeline/site/build_site.py             # site/index.html, site/download
