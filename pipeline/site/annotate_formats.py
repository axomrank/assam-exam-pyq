"""Add question format to the practice data: 'y' (qtype) and 'st' (parsed structure) on
every question of site/practice/data/papers/<paper>.js, so the app can show match
questions as two columns and statements as a list. Flattened match codes in options
("a b c d 2 4 1 3") become "a-2, b-4, c-1, d-3".

Run after pipeline/scripts/rebuild.py and build_db.py, before build_topics.py.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'pipeline/taxonomy'))
import qformat  # noqa: E402

csv.field_size_limit(10**9)


def paper_id(r):
    return re.sub(r'[^A-Za-z0-9-]+', '-', f"{r['exam']}-{r['cycle']}-{r['paper']}")


def main():
    rows = {}
    for r in csv.DictReader(open(ROOT / 'dataset/assam_pyq_all_questions.csv')):
        k = str(int(r['q_no'])) if r['q_no'].isdigit() else r['q_no']
        rows[(paper_id(r), k)] = r
    n = st = 0
    for f in sorted((ROOT / 'site/practice/data/papers').glob('*.js')):
        if f.name.startswith('T-'):
            continue
        m = re.match(r'PYQ_PAPER\("([^"]+)",(.*)\);?\s*$', f.read_text(), re.S)
        if not m:
            continue
        pid, d = m.group(1), json.loads(m.group(2))
        for q in d['questions']:
            r = rows.get((pid, str(q.get('k'))))
            if r is None:
                continue
            kind = r.get('qtype') or qformat.qtype(r)
            q['y'] = kind
            q.pop('st', None)
            s = qformat.parse(r, kind)
            if s:
                q['st'] = s
                st += 1
            if q.get('o'):
                q['o'] = {l: qformat.code_option(v) for l, v in q['o'].items()}
            n += 1
        f.write_text(f'PYQ_PAPER({json.dumps(pid)},' + json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ');\n')
    print(f'formats: {n} questions typed, {st} with a parsed layout')


if __name__ == '__main__':
    main()
