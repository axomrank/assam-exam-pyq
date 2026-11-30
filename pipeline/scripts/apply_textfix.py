"""Final text pass over dataset question JSON (run after apply_reparse / apply_reocr):
repair match lists (List-II items glued onto List-I lines), then drop the image of
non-maths, non-figure questions whose text passes every consistency check.
Low-confidence ones keep their flag, so the site marks them for review.
usage: python apply_textfix.py"""
import json, glob, os, sys, csv, re, collections
sys.path.insert(0, os.path.dirname(__file__))
import reparse_ocr as R
DS = R.DS; csv.field_size_limit(10 ** 9)
SUB = {r['id']: r['subject'] for r in csv.DictReader(open(DS + 'analysis/classified.csv'))} if os.path.exists(DS + 'analysis/classified.csv') else {}
def passes(q):
    st, O = q['question'], q['options']
    if not (len(O) == 4 and all(O.values()) and len(set(O.values())) == 4): return False
    if R.suspicious(st, O) or not R.labels_present(st, O) or any(len(v) > 160 for v in O.values()) or len(st) < 10: return False
    if 'List-I' in st or any(R.as_pairs(v) or R.PAIRISH.match(v) for v in O.values()):
        return R.match_valid(st, O)
    return True
c = collections.Counter()
for f in glob.glob(DS + 'exams/*/*/questions/*.json'):
    Q = json.load(open(f)); ch = False
    for q in Q:
        if 'List-I' in q['question']:
            t = R.fix_lists(q['question'])
            if t != q['question']: q['question'] = t; ch = True; c['lists_fixed'] += 1
        if q['images'] and not q['has_visual'] and q['text_source'] in ('ocr', 'pdf_text') and SUB.get(q['id']) not in ('Mathematics', 'Reasoning', 'Aptitude') \
                and not ({'math'} & set(q['flags']) and re.search(r'[√∫Σ∑]|\b[a-zA-Z]\d\b', q['question'])) and passes(q):
            q['images'] = []; q['flags'] = [x for x in q['flags'] if x != 'match_unverified'] + ['image_dropped_checked']; q['in_site'] = True
            ch = True; c['image_dropped'] += 1
    if ch: json.dump(Q, open(f, 'w'), ensure_ascii=False, indent=1)
print(dict(c))
