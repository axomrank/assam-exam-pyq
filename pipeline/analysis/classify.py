"""Classify every usable question into Subject > Topic > Subtopic > Sub-subtopic.
Writes dataset/analysis/classified.csv"""
import csv, json, re, os, collections, sys
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict, StratifiedKFold
from scipy.sparse import hstack

B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'
OUT = B + 'dataset/analysis/'
os.makedirs(OUT, exist_ok=True)
csv.field_size_limit(10**9)

def load_rules(path, special=False):
    R = []
    for line in open(path):
        if not line.strip() or line.startswith('#'):
            continue
        p = line.rstrip('\n').split('|')
        if special:
            grp, disc, sub, rx = p[0], p[1], p[2], '|'.join(p[3:])
            R.append((grp, disc, sub, re.compile(rx, re.I)))
        else:
            s, t, st, _, rx = p[0], p[1], p[2], p[3], '|'.join(p[4:])
            R.append((s, t, st, re.compile(rx, re.I)))
    return R

GR = load_rules(B + 'pipeline/analysis/rules_general.txt')
SR = load_rules(B + 'pipeline/analysis/rules_special.txt', True)

def term(m, text):
    a, b = m.start(), m.end()
    while a > 0 and text[a - 1].isalnum():
        a -= 1
    while b < len(text) and (text[b].isalnum() or text[b] in "-'"):
        b += 1
    t = re.sub(r'\s+', ' ', text[a:b]).strip(" -'").lower()
    return t[:40].title() if t else 'Unspecified'

def first_rule(text, rules, topic=None):
    for r in rules:
        if topic and (r[0], r[1]) != topic:
            continue
        m = r[3].search(text)
        if m:
            return r, term(m, text)
    return None, None

def rule_hits(text):
    h = collections.Counter()
    for r in GR:
        ms = {m.group(0).lower() for m in r[3].finditer(text)}
        if ms:
            h[(r[0], r[1])] += len(ms)
    return h

def best_special(text, disc):
    best = None
    for r in SR:
        if r[1] != disc:
            continue
        ms = list(r[3].finditer(text))
        if ms:
            sc = len({m.group(0).lower() for m in ms})
            if best is None or sc > best[0]:
                best = (sc, r, term(ms[0], text))
    return best

# paper titles from the site catalog
cat = json.loads(re.sub(r'^window.PYQ_CATALOG=|;\s*$', '', open(B + 'site/practice/data/catalog.js').read()))
TITLE = {(c['exam'], c['cycle'], c['id']): c['title'] for c in cat}
def pid(e, c, p):
    return re.sub(r'[^A-Za-z0-9-]+', '-', f'{e}-{c}-{p}')
title_of = {}
for c in cat:
    title_of[c['id']] = c['title']

SPECIAL = {  # paper title -> discipline
 'Agriculture': 'Agriculture', 'Botany': 'Botany', 'Zoology': 'Zoology', 'Chemistry': 'Chemistry', 'Physics': 'Physics',
 'Geology': 'Geology', 'Horticulture': 'Horticulture', 'Forestry': 'Forestry', 'Environmental Science': 'Environmental Science',
 'Veterinary Science': 'Veterinary Science', 'Computer Application': 'Computer Application', 'Mathematics': 'Mathematics',
 'Statistics': 'Statistics', 'Economics': 'Economics', 'Accountancy': 'Accountancy', 'Anthropology': 'Anthropology',
 'Child Development': 'Child Development', 'Criminology': 'Criminology', 'Education and Psychology': 'Education and Psychology',
 'Home Science': 'Home Science', 'Labour and Social Welfare': 'Labour and Social Welfare', 'Nutrition': 'Nutrition',
 'Philosophy': 'Philosophy', 'Social Work': 'Social Work', 'Sociology': 'Sociology', 'Law': 'Law', 'Human Resource': 'Human Resource Management',
 'Chemistry and Instruments': 'Chemistry', 'Questioned Documents': 'Questioned Documents',
}
FOREN = {'Biology': 'Forensic Biology and Serology', 'Serology': 'Forensic Biology and Serology', 'Toxicology': 'Forensic Toxicology and Drugs',
         'Drugs and Narcotics': 'Forensic Toxicology and Drugs', 'Explosives': 'Forensic Chemistry and Explosives',
         'Instrumentation': 'Forensic Physics and Ballistics', 'Chemistry': 'Chemistry', 'Physics': 'Physics', 'Regional Lab': 'Forensic Biology and Serology'}
GROUP = {r[1]: r[0] for r in SR}

def discipline(exam, title):
    base = re.sub(r'\s*\(\d+\)$', '', title)
    mixed = ' and General Studies' in base
    base = base.replace(' and General Studies', '')
    if exam == 'APSC-Forensic-Scientific-Officer' and base in FOREN:
        return FOREN[base], mixed
    if exam in ('APSC-Library-cum-Archive-Officer', 'APSC-District-Museum-Officer', 'APSC-Conservation-Officer') and 'General' not in base:
        return 'Library and Museum Studies', True
    if base in SPECIAL and exam not in ('TET', 'HS-TET', 'TET-cum-Recruitment'):
        return SPECIAL[base], mixed
    if exam == 'APSC-Inspector-of-Legal-Metrology' and base == 'General Science':
        return 'Physics', True
    return None, False

JUNK = re.compile(r'(?i)examination hall|mobile phone|electronic (communication )?device|OMR|rough work|test booklet|invigilator|candidates? (must|should|shall|will)|answer[- ]sheet|negative marking|ball ?point pen')
Q = [q for q in csv.DictReader(open(B + 'dataset/questions.csv')) if q['in_site'] == '1' and len(q['question'].strip()) > 8 and not JUNK.search(q['question'])]
def text_of(q):
    return ' '.join([q['context'] or '', q['question'], q['option_a'], q['option_b'], q['option_c'], q['option_d']])
X_text = [re.sub(r'\s+', ' ', text_of(q)) for q in Q]

# map repo topics onto the analysis taxonomy
def norm_topic(s, t):
    if s == 'Driving':
        return ('Driving', 'Traffic Rules & Motor Law')
    if s == 'General Awareness' and t == 'Miscellaneous':
        return ('General Awareness', 'Miscellaneous')
    return (s, t)

lab_idx = [i for i, q in enumerate(Q) if q['subject']]
y_lab = ['%s>%s' % norm_topic(Q[i]['subject'], Q[i]['topic']) for i in lab_idx]

wv = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_features=60000)
cv = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), min_df=2, sublinear_tf=True, max_features=120000)
Xall = hstack([wv.fit_transform(X_text), cv.fit_transform(X_text)]).tocsr()
Xl = Xall[lab_idx]
clf = LogisticRegression(max_iter=3000, C=8)
skf = StratifiedKFold(5, shuffle=True, random_state=1)
yc = collections.Counter(y_lab)
keep = [k for k, y in enumerate(y_lab) if yc[y] >= 5]
pred_cv = cross_val_predict(clf, Xl[keep], [y_lab[k] for k in keep], cv=skf)
acc_topic = float(np.mean([p == y_lab[k] for p, k in zip(pred_cv, keep)]))
acc_subj = float(np.mean([p.split('>')[0] == y_lab[k].split('>')[0] for p, k in zip(pred_cv, keep)]))
TEACH = {'TET', 'HS-TET', 'TET-cum-Recruitment', 'Dibrugarh-University-BEd-CET', 'Gauhati-University-BEd-CET'}
STRONG = {'English', 'Pedagogy'}
def combine(Pm, classes):
    out = []
    for i in range(len(Q)):
        sc = dict(zip(classes, Pm[i]))
        for (ss, tt), n in rule_hits(X_text[i]).items():
            k = ss + '>' + tt
            sc[k] = sc.get(k, 0) + (0.35 if ss in STRONG else 0.22) * min(n, 3)
        if Q[i]['exam'] in TEACH:
            for k in list(sc):
                if k.startswith('Pedagogy>'):
                    sc[k] += 0.12
        out.append(sc)
    return out
clf.fit(Xl, y_lab)
P0 = clf.predict_proba(Xall); c0 = clf.classes_
S0 = combine(P0, c0)
# self-training: add confident machine labels from the whole set, then refit
lab_set = set(lab_idx); pseudo_i, pseudo_y = [], []
for i, sc in enumerate(S0):
    if i in lab_set: continue
    best = max(sc, key=sc.get); mp = dict(zip(c0, P0[i])).get(best, 0)
    if sc[best] >= 0.75 and mp >= 0.3:
        pseudo_i.append(i); pseudo_y.append(best)
clf2 = LogisticRegression(max_iter=3000, C=8)
clf2.fit(Xall[lab_idx + pseudo_i], y_lab + pseudo_y)
P = clf2.predict_proba(Xall); classes = clf2.classes_
SC = combine(P, classes)
print('pseudo labels', len(pseudo_i))

rows = []
src = collections.Counter()
for i, q in enumerate(Q):
    tx = X_text[i]
    pt = title_of.get(pid(q['exam'], q['cycle'], q['paper']), q['paper'])
    disc, mixed = discipline(q['exam'], pt)
    j = int(np.argmax(P[i])); conf = float(P[i][j]); ptopic = classes[j]
    general = disc is None
    if disc and mixed:
        g_rule, _ = first_rule(tx, GR)
        sp = best_special(tx, disc)
        q_no = int(q['q_no']) if q['q_no'].isdigit() else 0
        general = (q_no > 50 and conf >= 0.25) or (sp is None and g_rule is not None and conf >= 0.4)
    if not general:
        sp = best_special(tx, disc)
        L1, L2 = GROUP.get(disc, 'Specialist'), disc
        L3, L4 = (sp[1][2], sp[2]) if sp else ('General ' + disc, 'Unspecified')
        how = 'specialist rule' if sp else 'specialist paper only'
    else:
        if q['subject']:
            s, t = norm_topic(q['subject'], q['topic']); how = 'hand label'
        else:
            sc = SC[i]; best = max(sc, key=sc.get); s, t = best.split('>')
            how = 'model' if best == ptopic else 'model+rules'
        r, tm = first_rule(tx, GR, (s, t))
        if r:
            L3, L4 = r[2], tm
        else:
            r2, tm2 = first_rule(tx, [x for x in GR if x[0] == s])
            L3, L4 = (r2[2], tm2) if r2 else ('Other ' + t, 'Unspecified')
        if q['subtopic']:
            L4 = q['subtopic']
        L1, L2 = s, t
    src[how] += 1
    yr = q['cycle'] if q['cycle'].isdigit() else ''
    rows.append(dict(id=q['id'], exam=q['exam'], cycle=yr, paper=q['paper'], paper_title=pt, q_no=q['q_no'],
                     scope='Specialist' if not general else 'General', subject=L1, topic=L2, subtopic=L3, subsubtopic=L4,
                     method=how, model_conf=round(conf, 3), question=q['question'][:600], a=q['option_a'][:120], b=q['option_b'][:120],
                     c=q['option_c'][:120], d=q['option_d'][:120], answer=q['answer'], answer_source=q['answer_source'], text_source=q['text_source']))

with open(OUT + 'classified.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
json.dump(dict(cv_topic_accuracy=acc_topic, cv_subject_accuracy=acc_subj, n_labelled=len(lab_idx), n_topics=len(classes), methods=src, n=len(rows)),
          open(OUT + 'classifier_stats.json', 'w'), indent=1)
print('rows', len(rows), 'cv topic acc', round(acc_topic, 3), 'cv subject acc', round(acc_subj, 3), dict(src))
c = collections.Counter((r['scope'], r['subject']) for r in rows)
print(c.most_common(40))
print('Other/Unspecified L3:', sum(r['subtopic'].startswith('Other') or r['subtopic'].startswith('General ') for r in rows))
