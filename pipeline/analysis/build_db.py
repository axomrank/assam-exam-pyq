"""One table with every question and its 4-level classification.
Writes dataset/assam_pyq.sqlite (table `questions`) and dataset/assam_pyq_all_questions.csv"""
import csv, json, re, sqlite3
import pandas as pd, numpy as np

B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'
csv.field_size_limit(10**9)
q = pd.read_csv(B + 'dataset/questions.csv', dtype=str).fillna('')
c = pd.read_csv(B + 'dataset/analysis/classified.csv', dtype=str).fillna('')
cat = json.loads(re.sub(r'^window.PYQ_CATALOG=|;\s*$', '', open(B + 'site/practice/data/catalog.js').read()))
title = {c_['id']: c_['title'] for c_ in cat}
pid = lambda r: re.sub(r'[^A-Za-z0-9-]+', '-', f"{r.exam}-{r.cycle}-{r.paper}")

def family(e):
    if e == 'ADRE': return 'ADRE (Grade III/IV)'
    if e == 'APSC-CCE-Prelims': return 'APSC CCE Prelims'
    if e.startswith('Assam-Police'): return 'Assam Police'
    if e in ('TET', 'HS-TET', 'TET-cum-Recruitment'): return 'Teacher eligibility'
    if 'BEd' in e: return 'B.Ed entrance'
    if e in ('DHS-Grade-III', 'DME'): return 'Health (DHS/DME)'
    if e in ('Gauhati-High-Court-JAA', 'Secretariat-JAA', 'APSC-Junior-Administrative-Assistant', 'APSC-Stenographer', 'APSC-Computer-Operator', 'APSC-Grade-IV'): return 'Clerical & court'
    if e.startswith('APSC-'): return 'APSC departmental posts'
    return 'Other state bodies'

JUNK = re.compile(r'(?i)examination hall|mobile phone|electronic (communication )?device|OMR|rough work|test booklet|invigilator|candidates? (must|should|shall|will)|answer[- ]sheet|negative marking|ball ?point pen')
cl = c.set_index('id')[['scope', 'subject', 'topic', 'subtopic', 'subsubtopic', 'microtopic', 'method', 'model_conf']]
q = q.rename(columns={'subject': 'repo_subject', 'topic': 'repo_topic', 'subtopic': 'repo_subtopic'}).join(cl, on='id')

def status(r):
    if isinstance(r.scope, str) and r.scope: return 'classified'
    if r.in_site != '1': return 'excluded: not usable on site'
    if len(r.question.strip()) <= 8: return 'excluded: question text missing'
    if JUNK.search(r.question): return 'excluded: exam instructions'
    return 'excluded'
q['status'] = q.apply(status, axis=1)
for k in ('scope', 'subject', 'topic', 'subtopic', 'subsubtopic', 'microtopic', 'method', 'model_conf'):
    q[k] = q[k].fillna('')
# excluded rows that still carry a hand label keep it
m = (q.status != 'classified') & (q.repo_subject != '')
q.loc[m, 'subject'] = q.repo_subject; q.loc[m, 'topic'] = q.repo_topic; q.loc[m, 'method'] = 'hand label'
q.loc[q.subject == '', 'subject'] = 'Unclassified'

q['paper_title'] = [title.get(pid(r), r.paper) for r in q.itertuples()]
q['family'] = q.exam.map(family)
q['year'] = pd.to_numeric(q.cycle, errors='coerce').astype('Int64')
txt = q.question + ' ' + q.option_a + ' ' + q.option_b + ' ' + q.option_c + ' ' + q.option_d
q['is_statement_type'] = txt.str.contains(r'(?i)consider the following|following statements?|which of the (above|following) (is|are) (correct|incorrect|not)|statement[s]? (i|1|I)\b|assertion|reason \(R\)').astype(int)
q['is_match_type'] = txt.str.contains(r'(?i)\bmatch\b|list[- ]?i\b|list-ii|codes given below|correctly matched').astype(int)
q['is_negative'] = q.question.str.contains(r'(?i)\bnot\b|incorrect|false|except|odd one').astype(int)
quant = q.subject.isin(['Mathematics', 'Reasoning', 'Statistics', 'Physics']) & (txt.str.count(r'\d+(?:\.\d+)?') >= 3)
q['is_multistep'] = quant.astype(int)
q['complexity'] = (1 + q.is_statement_type + q.is_match_type + 0.3 * q.is_negative + 0.6 * q.is_multistep
                   + np.minimum(q.question.str.split().str.len().fillna(0) / 35.0, 1.5)).round(2)
q['assam_related'] = (q.topic.str.contains('Assam') | txt.str.contains(r'(?i)\bassam|ahom|kamarupa|brahmaputra|guwahati|bihu|sankardev|kaziranga|majuli|bodo|karbi|mishing|dimasa')).astype(int)
q['q_num'] = pd.to_numeric(q.q_no, errors='coerce').astype('Int64')
# question format (match, statements, assertion-reason ...): pipeline/taxonomy/qformat.py
import sys; sys.path.insert(0, B + 'pipeline/taxonomy'); import qformat
q['qtype'] = [qformat.qtype(r) for r in q[['question', 'option_a', 'option_b', 'option_c', 'option_d', 'context', 'has_visual']].to_dict('records')]
# join the subtopic importance/depth scores
sc = []
for scope, f in (('General', 'general'), ('Specialist', 'specialist')):
    s = pd.read_csv(B + f'dataset/analysis/{f}_level3_subtopic.csv')
    s['scope'] = scope; sc.append(s[['scope', 'subject', 'topic', 'subtopic', 'importance', 'depth']])
sc = pd.concat(sc).rename(columns={'importance': 'subtopic_importance', 'depth': 'subtopic_depth'})
q = q.merge(sc, on=['scope', 'subject', 'topic', 'subtopic'], how='left')

cols = ['id', 'exam', 'family', 'cycle', 'year', 'paper', 'paper_title', 'q_no', 'status', 'scope',
        'subject', 'topic', 'subtopic', 'subsubtopic', 'microtopic', 'method', 'model_conf',
        'context', 'question', 'option_a', 'option_b', 'option_c', 'option_d', 'answer', 'answer_text', 'answer_source',
        'qtype', 'is_statement_type', 'is_match_type', 'is_negative', 'is_multistep', 'complexity', 'assam_related',
        'subtopic_importance', 'subtopic_depth', 'has_visual', 'images', 'page', 'text_source', 'flags',
        'repo_subject', 'repo_topic', 'repo_subtopic']
q = q.sort_values(['exam', 'cycle', 'paper', 'q_num'])[cols]
q.to_csv(B + 'dataset/assam_pyq_all_questions.csv', index=False)
db = B + 'dataset/assam_pyq.sqlite'
con = sqlite3.connect(db); con.execute('DROP TABLE IF EXISTS questions')
q.to_sql('questions', con, index=False)
for ix in ('exam', 'year', 'subject', 'topic', 'subtopic', 'status', 'qtype'):
    con.execute(f'CREATE INDEX ix_{ix} ON questions({ix})')
con.commit(); con.close()
print(len(q), q.status.value_counts().to_dict())
