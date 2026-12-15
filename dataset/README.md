# Assam PYQ dataset

`exams/<Exam>/<Cycle>/` holds one exam cycle:

| Folder | Contents |
| --- | --- |
| `papers/` | Original question papers (PDF), one booklet set per paper |
| `answer_keys/` | Official keys where available |
| `text/` | Full text of papers and keys (Markdown) |
| `questions/` | One JSON file per paper |
| `images/` | Crops of printed questions that text cannot represent reliably |

`questions.csv` has every question; `catalog.csv` has one row per paper.

## Fields to know
- `answer_source`: `official_final_key`, `official_provisional_key`, `worked_solution`, `editorial_solution`, `third_party_memory_based`, `printed_in_copy`, `ai_answer`, or empty. Never treat anything after the first two as official. `printed_in_copy` means the answer was printed in a third-party copy of the paper. `ai_answer` means Claude answered from general knowledge where no official key could be matched; it has not been checked by a person.
- An official key is used only when its subject matches the paper and the booklet series could be read.
- `text_source`: `ocr` text is machine-read and not proofread; `transcribed` text was read from page images by a model (papers whose layout the OCR parser could not handle). `flags` lists what looked wrong; `match_unverified` and `low_confidence` mean the question keeps an image of the printed version.
- Formulas: maths, physics and chemistry expressions are LaTeX between `\(` and `\)` (e.g. `\(\frac{x+1}{2}\)`); the practice site and the book render them with KaTeX. Questions with the `vision` flag in `pipeline/reocr.json` were transcribed from page images by a model and checked (four distinct options, consistent match lists, balanced LaTeX).
- Match-the-following questions are stored as text: the lists as `List-I:` / `List-II:` lines in `question`, and the code-grid options as pairs (`a-3, b-1, c-4, d-2`), as the papers print them.
- Written-answer papers (25) keep only their PDF: see [`pdf-only.md`](pdf-only.md).
- `images` is filled only where text cannot carry the question (121 of 18,702): figures, diagrams, charts and chemical structures. Questions printed only in Assamese, Bengali, Bodo, Garo or Hmar were removed in December 2026, as were 42 whose image was not a diagram and could not be read as text (see `pipeline/language_cleanup_2026-12.json`).
- `in_site`: 1 if the question is usable on the website.
- For APSC posts the cycle is the advertisement year, not the exam date.
- 54 of the PDFs reached us with stamps, adverts or scanner-app footers from coaching and job sites. These were removed, and stamps were also removed from the question pictures and from about 190 question records whose text had picked them up (before and after in `pipeline/stamp_text_fixes_2026-12.json`): [`stamps-removed.csv`](stamps-removed.csv) lists each file with its original checksum, the advert pages deleted, and the site that typed up the paper where one did.
- Every PDF carries a light AxomRank mark and a small footer, "Study copy from AxomRank". The papers belong to the bodies that set them. Copies without the mark are in the release [`pyq-original-pdfs-v1`](https://github.com/axomrank/assam-exam-pyq/releases/tag/pyq-original-pdfs-v1) and in git history at `7d9b781`.

## All questions in one table
- `assam_pyq_all_questions.csv` and `assam_pyq.sqlite` (table `questions`): all 18,699 items, one row each. `status` is `classified` for the 18,622 real questions; the rest are exam instructions or blank items.
- Classification columns: `scope` (General or Specialist), `subject`, `topic`, `subtopic`, `subsubtopic`, `method` (hand label, model, rules), `model_conf`.
- History, Geography and Polity also have `theme_group`, `theme`, `key_terms`, `entities` (Articles, amendments, schedules) and `years_mentioned`.
- Analysis columns: `is_statement_type`, `is_match_type`, `is_negative`, `is_multistep`, `complexity`, `assam_related`, `subtopic_importance`, `subtopic_depth`.
- `analysis/` holds the per-level importance and depth tables (`general_level1_subject.csv` … `specialist_level4_subsubtopic.csv`), subject-by-exam-group and by-year shares, and repeated questions.

## Rebuilding
Scanned papers are parsed from OCR line geometry kept in `pipeline/ocr_cache/` (one JSON per page with box coordinates; local only, rebuilt with `ocr_cache.py`). Needs `pymupdf`, `pillow`, `rapidocr`, `onnxruntime`, `pandas`, `scikit-learn`.

```
python pipeline/scripts/ocr_cache.py dataset/exams/<Exam>/<Cycle>/papers/<paper>.pdf   # text layer or OCR lines
python pipeline/scripts/apply_reparse.py --new    # questions/*.json from the cache, keys and transcriptions
python pipeline/scripts/reocr.py                  # re-OCR image-only questions at high resolution (pipeline/reocr.json)
python pipeline/scripts/apply_reocr.py            # use the recovered text, drop those images
python pipeline/scripts/apply_textfix.py          # repair match lists, drop images whose text passes every check
python pipeline/scripts/merge_ai_answers.py F.ans # optional: model answers (id<TAB>letter) as ai_answer
python pipeline/scripts/rebuild.py                # questions.csv, catalog.csv, practice/data, practice/img
```
Then `pipeline/analysis/`: `classify.py`, `metrics.py`, `build_db.py`, `deepdive.py`, `dashboard_data.py`.
