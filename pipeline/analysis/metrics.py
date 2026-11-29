"""Importance and depth metrics for every node of the taxonomy. Writes dataset/analysis/*.csv and report_data.json"""
import csv, json, re, math, collections
import numpy as np, pandas as pd

B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'; OUT = B + 'dataset/analysis/'
csv.field_size_limit(10**9)
df = pd.read_csv(OUT + 'classified.csv', dtype=str).fillna('')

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
df['family'] = df.exam.map(family)
df['year'] = pd.to_numeric(df.cycle, errors='coerce')
df['paper_key'] = df.exam + '/' + df.cycle + '/' + df.paper
txt = (df.question + ' ' + df.a + ' ' + df.b + ' ' + df.c + ' ' + df.d)

# per-question complexity features
stmt = txt.str.contains(r'(?i)consider the following|following statements?|which of the (above|following) (is|are) (correct|incorrect|not)|statement[s]? (i|1|I)\b|assertion|reason \(R\)')
match = txt.str.contains(r'(?i)\bmatch\b|list[- ]?i\b|list-ii|codes given below|correctly matched')
neg = df.question.str.contains(r'(?i)\bnot\b|incorrect|false|except|odd one')
nums = txt.str.count(r'\d+(?:\.\d+)?')
words = df.question.str.split().str.len().fillna(0)
quant = df.subject.isin(['Mathematics', 'Reasoning', 'Economics & Statistics', 'Physical Sciences']) & (nums >= 3)
df['f_statement'] = stmt.astype(int); df['f_match'] = match.astype(int); df['f_negative'] = neg.astype(int); df['f_multistep'] = quant.astype(int)
df['f_length'] = np.minimum(words / 35.0, 1.5)
df['complexity'] = 1 + 1.0 * df.f_statement + 1.0 * df.f_match + 0.3 * df.f_negative + 0.6 * df.f_multistep + df.f_length
df['assam'] = (df.topic.str.contains('Assam') | txt.str.contains(r'(?i)\bassam|ahom|kamarupa|brahmaputra|guwahati|bihu|sankardev|kaziranga|majuli|bodo|karbi|mishing|dimasa')).astype(int)

def metrics(d, levels, scope):
    d = d[d.scope == scope]
    papers = d.paper_key.unique(); fams = d.family.unique(); years = sorted(d.year.dropna().unique())
    pq = d.groupby('paper_key').size()
    rec = d.year >= 2023
    tot_rec = rec.sum(); tot = len(d)
    rows = []
    for key, g in d.groupby(levels):
        key = key if isinstance(key, tuple) else (key,)
        share_paper = (g.groupby('paper_key').size() / pq).reindex(papers).fillna(0)
        fam_share = g.groupby('family').size() / d.groupby('family').size()
        l4 = g.subsubtopic.value_counts(normalize=True)
        eff_l4 = float(math.exp(-(l4 * np.log(l4)).sum())) if len(l4) else 1.0
        r = dict(zip(levels, key))
        r.update(questions=len(g), share_pct=round(100 * len(g) / tot, 2),
                 per_100_per_paper=round(100 * share_paper.mean(), 2),
                 papers_present=int((share_paper > 0).sum()), papers_pct=round(100 * (share_paper > 0).mean(), 1),
                 families_present=int((fam_share >= 0.01).sum()), families_pct=round(100 * (fam_share >= 0.01).sum() / len(fams), 1),
                 years_present=int(g.year.dropna().nunique()), years_pct=round(100 * g.year.dropna().nunique() / max(1, len(years)), 1),
                 recent_ratio=round(((g.year >= 2023).sum() / max(1, tot_rec)) / max(1e-9, len(g) / tot), 2),
                 complexity=round(g.complexity.mean(), 3), statement_pct=round(100 * g.f_statement.mean(), 1), match_pct=round(100 * g.f_match.mean(), 1),
                 multistep_pct=round(100 * g.f_multistep.mean(), 1), distinct_l4=int(g.subsubtopic.nunique()), effective_l4=round(eff_l4, 1),
                 assam_pct=round(100 * g.assam.mean(), 1), answered_pct=round(100 * (g.answer != '').mean(), 1))
        rows.append(r)
    m = pd.DataFrame(rows)
    def norm(s):
        s = s.astype(float); return (s - s.min()) / (s.max() - s.min()) if s.max() > s.min() else s * 0
    m['importance'] = (100 * (0.45 * norm(np.log1p(m.per_100_per_paper)) + 0.25 * m.papers_pct / 100 + 0.15 * m.families_pct / 100 + 0.10 * m.years_pct / 100
                             + 0.05 * norm(np.minimum(m.recent_ratio, 2.5)))).round(1)
    m['depth'] = (100 * (0.5 * norm(m.complexity) + 0.5 * norm(np.log1p(m.effective_l4)))).round(1)
    return m.sort_values('importance', ascending=False)

L = ['subject', 'topic', 'subtopic', 'subsubtopic']
res = {}
for scope in ('General', 'Specialist'):
    for k in range(1, 5):
        m = metrics(df, L[:k], scope)
        if k == 4:
            m = m[m.questions >= 3]
        m.to_csv(OUT + f'{scope.lower()}_level{k}_{L[k-1]}.csv', index=False)
        res[f'{scope}_{k}'] = m
# subject x family heatmap (general), subject by year
g = df[df.scope == 'General']
heat = (pd.crosstab(g.subject, g.family, normalize='columns') * 100).round(1)
trend = (pd.crosstab(g.year, g.subject, normalize='index') * 100).round(1)
heat.to_csv(OUT + 'general_subject_by_family.csv'); trend.to_csv(OUT + 'general_subject_by_year.csv')
# repeated facts: same answer text + near-identical question across different papers
g2 = df.copy(); g2['k'] = g2.question.str.lower().str.replace(r'[^a-z ]', '', regex=True).str.split().str[:9].str.join(' ')
rep = g2[g2.k.str.len() > 25].groupby('k').agg(n=('id', 'size'), papers=('paper_key', 'nunique'), exams=('exam', lambda s: ', '.join(sorted(set(s)))[:120]),
                                                 years=('cycle', lambda s: ', '.join(sorted(set(s)))), subject=('subject', 'first'), topic=('topic', 'first'), q=('question', 'first'))
rep = rep[rep.papers >= 2].sort_values(['papers', 'n'], ascending=False)
rep.to_csv(OUT + 'repeated_questions.csv')
fam_sizes = df.groupby(['family', 'scope']).size().unstack(fill_value=0)
stats = json.load(open(OUT + 'classifier_stats.json'))
out = dict(n=len(df), n_general=int((df.scope == 'General').sum()), n_special=int((df.scope == 'Specialist').sum()), papers=int(df.paper_key.nunique()),
           exams=int(df.exam.nunique()), years=[int(y) for y in sorted(df.year.dropna().unique())], families=fam_sizes.reset_index().to_dict('records'),
           classifier=stats, repeated=int(len(rep)), repeated_q=int(rep.n.sum()))
for k, m in res.items():
    out[k] = m.head(400).to_dict('records')
out['heat'] = heat.reset_index().to_dict('records'); out['trend'] = trend.reset_index().to_dict('records')
out['rep_top'] = rep.head(40).reset_index(drop=True).to_dict('records')
out['complexity_by_family'] = df.groupby(['family', 'scope']).complexity.mean().round(3).reset_index().to_dict('records')
out['assam_by_family'] = (g.groupby('family').assam.mean() * 100).round(1).reset_index().to_dict('records')
json.dump(out, open(OUT + 'report_data.json', 'w'), default=float)
print(out['n'], out['n_general'], out['n_special'], out['papers'], 'repeated groups', out['repeated'])
for k in ('General_1', 'General_2', 'General_3'):
    m = res[k]; cols = [c for c in L if c in m.columns]
    print(k); print(m[cols + ['questions', 'per_100_per_paper', 'papers_pct', 'importance', 'complexity', 'effective_l4', 'depth']].head(12 if k != 'General_1' else 20).to_string(index=False))
