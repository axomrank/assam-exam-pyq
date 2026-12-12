"""Integrity checks for the question table and its topic labels. Exit code 1 on failure.

Run: python pipeline/taxonomy/check.py
"""
import collections
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify_tree import load_tree  # noqa: E402

csv.field_size_limit(10**9)
LEVELS = ('topic', 'subtopic', 'subsubtopic', 'microtopic')
ANSWER = re.compile(r'^([A-D](,[A-D])*|ALL)?$')


def main():
    subjects, scope = load_tree()
    vocab = set()

    def walk(n, path):
        for c in n.children:
            vocab.add(path + (c.label,))
            walk(c, path + (c.label,))
    for s, n in subjects.items():
        vocab.add((s,))
        walk(n, (s,))
    rows = list(csv.DictReader(open(ROOT / 'dataset/assam_pyq_all_questions.csv')))
    errs = collections.defaultdict(list)
    ids = collections.Counter(r['id'] for r in rows)
    for i, n in ids.items():
        if n > 1:
            errs['duplicate id'].append(i)
    for r in rows:
        if not ANSWER.match((r['answer'] or '').strip()):
            errs['answer not A-D/ALL'].append(f"{r['id']}={r['answer']}")
        if r['status'] != 'classified':
            continue
        if r['subject'] not in subjects:
            errs['subject not in tree'].append(f"{r['id']} {r['subject']}")
            continue
        if r['scope'] != scope[r['subject']]:
            errs['scope mismatch'].append(r['id'])
        path = (r['subject'],)
        for lv in LEVELS:
            lab = r[lv]
            if lab in ('', 'General'):
                break
            path += (lab,)
            if path not in vocab:
                errs['label not in tree'].append(f"{r['id']} {' > '.join(path)}")
                break
        if not r['topic'] or not r['subtopic']:
            errs['missing L2/L3'].append(r['id'])
        if any(re.match(r'(?i)other |unspecified', r[lv]) for lv in LEVELS):
            errs['catch-all label'].append(r['id'])
        opts = [r['option_' + k].strip().lower() for k in 'abcd' if r['option_' + k].strip()]
        if len(opts) != len(set(opts)) and len(opts) == 4:
            errs['duplicate options (warning)'].append(r['id'])
    hard = {k: v for k, v in errs.items() if '(warning)' not in k}
    for k, v in errs.items():
        print(f'{k}: {len(v)}' + (f'  e.g. {v[:3]}' if v else ''))
    n = sum(1 for r in rows if r['status'] == 'classified')
    print(f'{len(rows)} rows, {n} classified; ' + ('OK' if not hard else 'FAILED'))
    sys.exit(1 if hard else 0)


if __name__ == '__main__':
    main()
