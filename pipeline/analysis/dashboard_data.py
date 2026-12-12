"""Compact export of the classified questions for the interactive dashboard (site/dashboard/data.js)."""
import json, sqlite3, sys
import pandas as pd

B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'
OUT = sys.argv[1] if len(sys.argv) > 1 else B + 'site/dashboard/data.js'
con = sqlite3.connect(B + 'dataset/assam_pyq.sqlite')
q = pd.read_sql("select * from questions where status='classified'", con).fillna('')

dicts = {}
def code(col):
    vals = sorted(q[col].astype(str).unique())
    dicts[col] = vals
    ix = {v: i for i, v in enumerate(vals)}
    return q[col].astype(str).map(ix)

q['paper_key'] = q.exam + '|' + q.cycle + '|' + q.paper
papers = q.groupby('paper_key').agg(exam=('exam', 'first'), year=('cycle', 'first'), title=('paper_title', 'first'), family=('family', 'first'), n=('id', 'size')).reset_index()
pix = {k: i for i, k in enumerate(papers.paper_key)}
sys.path.insert(0, B + 'pipeline/taxonomy'); import qformat
q['qtype'] = q.qtype.map(qformat.LABEL)
cols = {c: code(c) for c in ('subject', 'topic', 'subtopic', 'subsubtopic', 'theme', 'answer_source', 'qtype')}
flags = (q.is_statement_type.astype(int) + 2 * q.is_match_type.astype(int) + 4 * q.is_negative.astype(int)
         + 8 * q.is_multistep.astype(int) + 16 * q.assam_related.astype(int))
def opt(r):
    o = [r.option_a, r.option_b, r.option_c, r.option_d]
    return [x[:90] for x in o] if any(o) else []
rows = []
for i, r in enumerate(q.itertuples()):
    rows.append([pix[r.paper_key], 0 if r.scope == 'General' else 1, int(cols['subject'][i]), int(cols['topic'][i]), int(cols['subtopic'][i]),
                 int(cols['subsubtopic'][i]), int(cols['theme'][i]), round(float(r.complexity), 2), int(flags.iloc[i]), int(cols['answer_source'][i]),
                 r.q_no, r.question.replace('\n', ' ')[:260], opt(r), r.answer, r.key_terms, r.entities, r.years_mentioned, int(cols['qtype'][i])])
meta = dict(generated=pd.Timestamp.now().strftime('%Y-%m-%d'), n=len(rows),
            fields=['paper', 'scope', 'subject', 'topic', 'subtopic', 'subsubtopic', 'theme', 'complexity', 'flags', 'answer_source',
                    'q_no', 'question', 'options', 'answer', 'key_terms', 'entities', 'years_mentioned', 'qtype'],
            flags=['statement', 'match', 'negative', 'multistep', 'assam'])
papers_out = [[r.exam, int(r.year) if str(r.year).isdigit() else None, r.title, r.family, int(r.n)] for r in papers.itertuples()]
with open(OUT, 'w') as f:
    f.write('window.PYQ=' + json.dumps(dict(meta=meta, dicts=dicts, papers=papers_out, q=rows), ensure_ascii=False, separators=(',', ':')) + ';\n')
print(OUT, len(rows), 'papers', len(papers_out))
