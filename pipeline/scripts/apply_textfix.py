"""Final text pass over dataset question JSON (run after apply_reparse / apply_reocr):
repair match lists (List-II items glued onto List-I lines), then drop the image of
non-maths, non-figure questions (options left inline with broken labels are split first).
Questions whose text still fails a check keep their image.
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
LM = re.compile(r"(?:(?<=\s)|^)(?:\[\s*([A-D])\??\s*\]|\(\s*([A-Da-d])\s*\)?|([A-D])\s*\)|\(\s*\)|\)(?=\s?\S)|'(?=\s))\s*")
def split_inline(q):
    """Options left inside the stem with broken labels: '(A) 105 (B) 108 () 114 (D) 120'."""
    t = q['question']
    cut = max(t.rfind('?'), t.rfind(':'), t.rfind(' is'), t.rfind(' are'))
    body = t[cut + 1:] if cut > 0 and len(t) - cut > 4 else t
    off = len(t) - len(body)
    M = [m for m in LM.finditer(body)]
    if len(M) < 4: return False
    M = M[-4:]
    labs = [(m[1] or m[2] or m[3] or '').upper() for m in M]
    if any(l and l != 'ABCD'[i] for i, l in enumerate(labs)) or sum(bool(l) for l in labs) < 1: return False
    ends = [m.start() for m in M[1:]] + [len(body)]
    O = {k: re.sub(r'\s+', ' ', body[m.end():e]).strip(" ,;") for k, m, e in zip('ABCD', M, ends)}
    if not all(O.values()) or len(set(O.values())) < 4 or any(len(v) > 160 for v in O.values()): return False
    q['question'] = t[:off + M[0].start()].rstrip(); q['options'] = O
    return True

KEEP_SUBJ = ('Mathematics', 'Reasoning', 'Aptitude')
def keeps_image(q):
    """Images stay only for maths/reasoning, real figures, and maths-symbol loss."""
    if q['has_visual'] or SUB.get(q['id']) in KEEP_SUBJ: return True
    if 'math' in q['flags'] and re.search(r'[√∫Σ∑]|\b[a-zA-Z]\d\b', q['question'] + ' '.join(q['options'].values())): return True
    return False

c = collections.Counter()
for f in glob.glob(DS + 'exams/*/*/questions/*.json'):
    Q = json.load(open(f)); ch = False
    for q in Q:
        if 'List-I' in q['question']:
            t = R.fix_lists(q['question'])
            if t != q['question']: q['question'] = t; ch = True; c['lists_fixed'] += 1
        if not q['images'] or keeps_image(q): continue
        full = len(q['options']) == 4 and all(q['options'].values())
        if not full and split_inline(q): c['options_split'] += 1; full = True
        if full and passes(q):
            if q.get('answer') and q['answer'] not in q['options']: q['answer'] = None; q['answer_source'] = None
            q['images'] = []; ch = True; q['in_site'] = True
            q['flags'] = [x for x in q['flags'] if x != 'match_unverified'] + ['image_dropped_checked']; c['image_dropped_checked'] += 1
        else: c['kept_image_text_unreliable'] += 1
    if ch: json.dump(Q, open(f, 'w'), ensure_ascii=False, indent=1)
print(dict(c))
