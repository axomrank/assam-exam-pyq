# Topic taxonomy

Every classified question carries a five-level path:

| Level | Column | Example |
|---|---|---|
| L1 | `subject` | History |
| L2 | `topic` | Assam History |
| L3 | `subtopic` | Ahom kingdom |
| L4 | `subsubtopic` | Ahom-Mughal wars and Saraighat |
| L5 | `microtopic` | Battle of Saraighat (1671) |

All labels come from the curated tree in `tree/*.txt`, one file per subject. Nothing is generated from question text, so there are no one-off labels.

- L1–L3 are always filled.
- L4 and L5 are filled where the tree defines them. A blank means the tree has no finer level there (for example, Mathematics > Arithmetic > Ages). L5 is defined only where named entities or concepts exist below L4 (kings, battles, parks, rivers, articles, amendments, festivals).
- `General` at L4 or L5 means the level exists but no rule matched the question. It is never a guess.

## Tree file grammar

```
# Subject = General|Specialist
## L2 label = text regex ~ old-label regex
### L3 label = ...
#### L4 label = ...
##### L5 label = ...
```

- The `= regex` part is matched against the question and its options. Matching ignores case and works on whole words: `stem\w*` matches a word stem, and `(?-i:...)` makes part of a rule case-sensitive. Options are wrapped as `<o>…</o>`, so `<o>(in|on|at)</o>` means "an option is exactly a preposition".
- The `~ regex` part is matched against the labels the first classifier gave the question (`prior_labels.csv`, frozen once), for continuity.
- `*` before a label marks the fallback child used when no sibling matches.
- `//` starts a comment.

## How a question is placed

For each node the classifier adds 3 points per distinct text match and 2 per old-label match, plus 0.8 of its best child's total, then walks down taking the best child at each level. A general-paper question moves to another subject only when its own subject has no text match and another subject has at least two.

## Commands

```bash
python pipeline/taxonomy/classify_tree.py --dry   # report only: dataset/analysis/taxonomy_report.txt
python pipeline/taxonomy/classify_tree.py         # writes dataset/analysis/classified.csv
python pipeline/taxonomy/check.py                 # integrity checks on the final table
```

`pipeline/build_all.sh` runs the whole chain, from labels to website.

## Accuracy (12 December 2026)

A model-graded random sample of 200 questions found 129 with L1–L3 correct before the competitive subject switch was added. Seven of the 71 misses were advanced maths that is deliberately filed under Economics & Statistics. Most remaining errors are wrong subjects inherited from the first classifier where no rule covers the topic (for example, a newspaper-history question kept under Science). Of the L4/L5 labels that were set, 54 of 75 were right. Improve accuracy by adding keywords to the tree, then rerun `pipeline/build_all.sh`.

## Question type

Besides its topic, every question has one `qtype` (`pipeline/taxonomy/qformat.py`): match the following, assertion and reason, matched pairs, multiple statements, chronology and sequence, passage based, figure based, fill in the blank, odd one out, series completion, numerical, definition and term, or direct question. The first rule that fits wins, in that order.

For the five structured types, `qformat.parse()` splits the text into a layout. Match questions and pairs become a two-column table, statements and sequences a list (labels renumbered when OCR damaged them), and assertion and reason two blocks. A parse is kept only when the labels run in order and every cell has text; otherwise the question shows as plain text. `pipeline/site/annotate_formats.py` writes the type and layout into the practice data (`y`, `st`), the book lays them out the same way, and the dashboard charts types by subject and year.
