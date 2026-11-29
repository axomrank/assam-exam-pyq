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
- `answer_source`: `official_final_key`, `official_provisional_key`, `worked_solution`, `editorial_solution`, `third_party_memory_based`, `ai_answer`, or empty. Never treat the last five as official. `ai_answer` means Claude answered from general knowledge where no official key could be matched; it has not been checked by a person.
- An official key is used only when its subject matches the paper and the booklet series could be read.
- `text_source`: `ocr` text is machine-read and not proofread. `flags` lists what looked wrong.
- `in_site`: 1 if the question is usable on the website.
- For APSC posts the cycle is the advertisement year, not the exam date.

## All questions in one table
- `assam_pyq_all_questions.csv` and `assam_pyq.sqlite` (table `questions`): all 16,944 items, one row each. `status` is `classified` for the 15,878 real questions; the rest are exam instructions or blank items.
- Classification columns: `scope` (General or Specialist), `subject`, `topic`, `subtopic`, `subsubtopic`, `method` (hand label, model, rules), `model_conf`.
- History, Geography and Polity also have `theme_group`, `theme`, `key_terms`, `entities` (Articles, amendments, schedules) and `years_mentioned`.
- Analysis columns: `is_statement_type`, `is_match_type`, `is_negative`, `is_multistep`, `complexity`, `assam_related`, `subtopic_importance`, `subtopic_depth`.
- `analysis/` holds the per-level importance and depth tables (`general_level1_subject.csv` … `specialist_level4_subsubtopic.csv`), subject-by-exam-group and by-year shares, and repeated questions.
