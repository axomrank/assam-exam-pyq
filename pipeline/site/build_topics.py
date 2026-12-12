"""Topic practice sets for the practice site.

Every subtopic (L3) becomes a practice set; sets over 100 questions are split into
parts. A set is written like a paper (site/practice/data/papers/T-*.js), so the
existing quiz engine runs it unchanged, and site/practice/data/topics.js lists them.

Reads  dataset/assam_pyq_all_questions.csv, site/practice/data/papers/<paper>.js
Run:   python pipeline/site/build_topics.py
"""
import collections
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'site/practice/data'
PART = 100
csv.field_size_limit(10**9)


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:60]


def paper_id(r):
    return re.sub(r'[^A-Za-z0-9-]+', '-', f"{r['exam']}-{r['cycle']}-{r['paper']}")


def main():
    papers = {}
    for f in (DATA / 'papers').glob('*.js'):
        if f.name.startswith('T-'):
            f.unlink()           # rebuilt below
            continue
        m = re.match(r'PYQ_PAPER\("([^"]+)",(.*)\);?\s*$', f.read_text(), re.S)
        if m:
            papers[m.group(1)] = {str(q['k']): q for q in json.loads(m.group(2))['questions']}
    rows = [r for r in csv.DictReader(open(ROOT / 'dataset/assam_pyq_all_questions.csv')) if r['status'] == 'classified']
    groups = collections.OrderedDict()
    missing = 0
    rows.sort(key=lambda r: (r['scope'] != 'General', r['subject'], r['topic'], r['subtopic'], r['subsubtopic'], r['microtopic'], -int(r['cycle'][:4]) if r['cycle'][:4].isdigit() else 0))
    for r in rows:
        pid = paper_id(r)
        k = str(int(r['q_no'])) if r['q_no'].isdigit() else r['q_no']
        q = papers.get(pid, {}).get(k)
        if not q:
            missing += 1
            continue
        q = dict(q)
        q['src'] = f"{r['exam'].replace('-', ' ')} {r['cycle']} · {r['paper_title'] or r['paper']} · Q{r['q_no']}"
        q['k'] = pid + ':' + k
        groups.setdefault((r['scope'], r['subject'], r['topic'], r['subtopic']), []).append(q)

    index = collections.OrderedDict()
    for (scope, subj, topic, sub), qs in groups.items():
        parts = [qs[i:i + PART] for i in range(0, len(qs), PART)]
        for pi, part in enumerate(parts, 1):
            sid = 'T-' + slugify(f'{subj}-{topic}-{sub}') + (f'-{pi}' if len(parts) > 1 else '')
            for i, q in enumerate(part, 1):
                q['n'] = i
            answered = sum(1 for q in part if q.get('a'))
            (DATA / 'papers' / f'{sid}.js').write_text(
                f'PYQ_PAPER({json.dumps(sid)},' + json.dumps({'questions': part}, ensure_ascii=False, separators=(',', ':')) + ');\n')
            title = sub + (f' · part {pi} of {len(parts)}' if len(parts) > 1 else '')
            s = index.setdefault(subj, {'subject': subj, 'scope': scope, 'n': 0, 'topics': collections.OrderedDict()})
            s['n'] += len(part)
            t = s['topics'].setdefault(topic, {'name': topic, 'n': 0, 'sets': []})
            t['n'] += len(part)
            t['sets'].append({'id': sid, 'exam': 'Topic', 'cycle': '', 'title': title, 'subject': subj, 'topic': topic,
                              'n': len(part), 'answered': answered, 'key': 'mixed', 'topicSet': 1})
    out = []
    for s in index.values():
        s['topics'] = list(s['topics'].values())
        out.append(s)
    out.sort(key=lambda s: (s['scope'] != 'General', -s['n']))
    (DATA / 'topics.js').write_text('window.PYQ_TOPICS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    n_sets = sum(len(t['sets']) for s in out for t in s['topics'])
    print(f'topics: {len(out)} subjects, {n_sets} sets, {sum(s["n"] for s in out)} questions, {missing} not found in practice data')


if __name__ == '__main__':
    main()
