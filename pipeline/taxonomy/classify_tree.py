"""Assign every classified question a five-level topic path from the curated tree.

    L1 subject > L2 topic > L3 subtopic > L4 subsubtopic > L5 microtopic

The tree lives in pipeline/taxonomy/tree/*.txt (one file per subject, see README.md).
Every label comes from that closed vocabulary: nothing is generated from the question
text. A question is placed by keyword rules on its text and options, helped by the
labels the earlier classifier gave it (frozen in prior_labels.csv). When no rule at a
level matches, the level is "General" rather than a guessed label.

Reads  dataset/analysis/classified.csv (+ pipeline/taxonomy/prior_labels.csv)
Writes dataset/analysis/classified.csv (subject..microtopic, tree_score)
       dataset/analysis/taxonomy_tree.json, dataset/analysis/taxonomy_report.txt
Run:   python pipeline/taxonomy/classify_tree.py [--dry]
"""
import collections
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CLS = ROOT / 'dataset/analysis/classified.csv'
PRIOR = HERE / 'prior_labels.csv'
GENERAL = 'General'
QUANT = {'Mathematics', 'Reasoning', 'English'}
csv.field_size_limit(10**9)


class Node:
    __slots__ = ('label', 'level', 'rx', 'alias', 'children', 'parent', 'default')

    def __init__(self, label, level, rx, alias, default):
        self.label, self.level, self.default = label, level, default
        # whole words by default; write stem\w* for a word stem
        self.rx = re.compile(r'(?<![a-z])(?:' + rx + r')(?![a-z])', re.I) if rx else None
        self.alias = re.compile(r'(?<![a-z])(?:' + alias + r')(?![a-z])', re.I) if alias else None
        self.children, self.parent = [], None

    def path(self):
        n, out = self, []
        while n:
            out.append(n.label); n = n.parent
        return out[::-1]


LINE = re.compile(r'^(#{1,5})\s+(\*?)([^=~]+?)\s*(?:=\s*([^~]*?))?\s*(?:~\s*(.*?))?\s*$')


def load_tree():
    """Parse tree files. Line grammar:  #..##### [*]Label [= text regex] [~ old-label regex]
    One '#' is the subject (L1) with '= General|Specialist'. '*' marks the fallback child."""
    subjects, scope = {}, {}
    for f in sorted((HERE / 'tree').glob('*.txt')):
        stack = []
        for ln, raw in enumerate(f.read_text().splitlines(), 1):
            s = raw.strip()
            if not s or s.startswith('//'):
                continue
            m = LINE.match(s)
            if not m:
                sys.exit(f'{f.name}:{ln}: cannot parse: {raw}')
            lvl, star, label, rx, alias = len(m[1]), m[2], m[3].strip(), (m[4] or '').strip(), (m[5] or '').strip()
            if lvl == 1:
                n = Node(label, 1, None, alias, False)
                subjects[label], scope[label] = n, rx or 'General'
                stack = [n]
                continue
            if lvl > len(stack) + 1:
                sys.exit(f'{f.name}:{ln}: level jump: {raw}')
            for part in (rx, alias):
                if part:
                    try:
                        re.compile(part)
                    except re.error as e:
                        sys.exit(f'{f.name}:{ln}: bad regex ({e}): {part}')
            n = Node(label, lvl, rx, alias, bool(star))
            stack = stack[:lvl - 1]
            n.parent = stack[-1]; stack[-1].children.append(n); stack.append(n)
    return subjects, scope


def hits(rx, text):
    """Number of distinct matched strings, capped so one repeated word cannot dominate."""
    if rx is None or not text:
        return 0
    return min(len({m.group(0).lower() for m in rx.finditer(text)}), 3)


def score_tree(node, text, prior):
    """Total evidence for node: own text hits, old-label agreement, and the best child."""
    own = 3 * hits(node.rx, text) + 2 * hits(node.alias or node.rx, prior)
    best, ranked = 0, []
    for c in node.children:
        t = score_tree(c, text, prior)
        ranked.append((t, c))
        best = max(best, t)
    node_scores[id(node)] = (own + 0.8 * best, ranked)
    return own + 0.8 * best


node_scores = {}


def pick(node, prior_names):
    """Walk down from node choosing the best-scoring child at each level."""
    path = []
    cur = node
    while cur.children:
        _, ranked = node_scores[id(cur)]
        ranked = sorted(ranked, key=lambda tc: (-tc[0], tc[1].label.lower() not in prior_names))
        top_score, top = ranked[0]
        if top_score <= 0:
            same = [c for c in cur.children if c.label.lower() in prior_names]
            dflt = [c for c in cur.children if c.default]
            if same:
                top = same[0]
            elif dflt:
                top = dflt[0]
            elif cur.level >= 2:
                path.append(GENERAL)   # L4/L5 with no evidence: say so instead of guessing
                return path, False
            else:
                top = cur.children[0]
        path.append(top.label)
        cur = top
    return path, True   # reached a leaf: deeper levels stay blank


def main():
    dry = '--dry' in sys.argv
    subjects, scope = load_tree()
    rows = list(csv.DictReader(open(CLS)))
    fields = list(rows[0].keys())
    for k in ('microtopic', 'tree_score'):
        if k not in fields:
            fields.append(k)
    if not PRIOR.exists():   # freeze the first classifier's labels once, so reruns stay stable
        with open(PRIOR, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['id', 'subject', 'topic', 'subtopic', 'subsubtopic'])
            for r in rows:
                w.writerow([r['id'], r['subject'], r['topic'], r['subtopic'], r['subsubtopic']])
    prior = {r['id']: r for r in csv.DictReader(open(PRIOR))}
    # whole papers filed under the wrong subject by the first classifier
    overrides = {}
    ov = HERE / 'paper_subjects.csv'
    if ov.exists():
        for o in csv.DictReader(open(ov)):
            overrides[(o['exam'], o['paper'], o['from_subject'])] = o['subject']
    alias_subject = {}
    for name, n in subjects.items():
        alias_subject[name.lower()] = name
    general_subjects = [s for s in subjects if scope[s] == 'General']

    moved, unknown, gen = collections.Counter(), collections.Counter(), collections.Counter()
    for r in rows:
        p = prior.get(r['id'], r)
        subj = p['subject']
        # options are wrapped as <o>..</o> so a rule can test what the options are
        # (e.g. four prepositions means a preposition question)
        text = r.get('question', '') + ' ' + ' '.join('<o>' + r.get(k, '').strip().rstrip('.').lower() + '</o>' for k in 'abcd' if r.get(k, '').strip())
        pr_text = ' | '.join(p.get(k, '') for k in ('topic', 'subtopic', 'subsubtopic'))
        prior_names = {p.get(k, '').lower() for k in ('topic', 'subtopic', 'subsubtopic')}
        remapped = (r['exam'], r['paper'], subj) in overrides
        subj = overrides.get((r['exam'], r['paper'], subj), subj)
        root = subjects.get(alias_subject.get(subj.lower(), ''))
        if root is None:
            unknown[subj] += 1
            continue
        s_own = score_tree(root, text, pr_text)
        # The first classifier's subject is a prior, not a fact. Move a question when another
        # general subject's rules clearly outscore its own: a general-paper question needs
        # twice the home evidence plus a margin; a question in a specialist paper (often its
        # general-studies part) moves only when its own subject has almost no evidence.
        home_text = score_tree(root, text, '')
        if scope[root.label] == 'General' or remapped or home_text <= 3:
            best = (0, None)
            for s in general_subjects:
                if s == root.label or (scope[root.label] == 'Specialist' and s in QUANT):
                    continue   # specialist maths and physics stay specialist
                t = score_tree(subjects[s], text, '')
                if t > best[0]:
                    best = (t, s)
            if best[0] >= 6 and best[0] >= 2 * home_text + 3:
                moved[(root.label, best[1])] += 1
                root = subjects[best[1]]
        s_own = score_tree(root, text, pr_text)
        path, leaf = pick(root, prior_names)
        path = (path + ['' if leaf else GENERAL] * 4)[:4]
        r['scope'] = scope[root.label]
        r['subject'] = root.label
        r['topic'], r['subtopic'], r['subsubtopic'], r['microtopic'] = path
        r['tree_score'] = round(s_own, 1)
        for i, lv in enumerate(('L2', 'L3', 'L4', 'L5')):
            gen[lv + (' General' if path[i] == GENERAL else ' blank' if not path[i] else '')] += 0 if path[i] and path[i] != GENERAL else 1

    # the tree as JSON, with counts, for the book and the sites
    tree = {}
    for r in rows:
        if r['subject'] not in subjects:
            continue
        s = tree.setdefault(r['subject'], {'scope': r['scope'], 'count': 0, 'children': {}})
        s['count'] += 1
        node = s
        for k in ('topic', 'subtopic', 'subsubtopic', 'microtopic'):
            node = node['children'].setdefault(r[k], {'count': 0, 'children': {}})
            node['count'] += 1
    out = ROOT / 'dataset/analysis/taxonomy_tree.json'
    rep = []
    rep.append(f'{len(rows)} rows; unknown subjects: {dict(unknown)}')
    rep.append(f'General (no rule matched) by level: {dict(gen)}')
    rep.append('Subject moves: ' + ', '.join(f'{a}->{b}: {n}' for (a, b), n in moved.most_common()))
    cnt = [0, 0, 0, 0]
    for s, sv in tree.items():
        rep.append(f'\n## {s} [{sv["scope"]}] {sv["count"]}')
        for t, tv in sv['children'].items():
            cnt[0] += 1
            rep.append(f'  {t} ({tv["count"]})')
            for st, stv in tv['children'].items():
                cnt[1] += 1
                l4 = ', '.join(f'{k} {v["count"]}' for k, v in sorted(stv['children'].items(), key=lambda kv: -kv[1]['count']))
                cnt[2] += len(stv['children'])
                cnt[3] += sum(len(v['children']) for v in stv['children'].values())
                rep.append(f'    {st} ({stv["count"]}): {l4}')
    rep.insert(3, f'Distinct labels in use: L2 {cnt[0]}, L3 {cnt[1]}, L4 {cnt[2]}, L5 {cnt[3]}')
    (ROOT / 'dataset/analysis/taxonomy_report.txt').write_text('\n'.join(rep) + '\n')
    print('\n'.join(rep[:4]))
    if dry:
        return
    out.write_text(json.dumps(tree, ensure_ascii=False, indent=1))
    with open(CLS, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print('wrote', CLS.relative_to(ROOT), out.relative_to(ROOT))


if __name__ == '__main__':
    main()
