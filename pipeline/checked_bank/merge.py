"""One-off merge (Dec 2026) of the hand-checked 23-paper bank (old top-level exams/, questions.csv,
catalog.json, scripts/) into dataset/. Kept as the record of how the merge was decided.

For each of the 2,398 questions both copies existed. Answer letters agreed except two (resolved below).
Text: the copy with fewer faults wins, question by question (watermarks, stray option markers,
broken maths, shifted or empty options). Review fields from the checked bank are added:
checked, needs_review, review_notes, visual_in, visual_types, editorially_revised, revision_note,
classification_needs_review, classification_note. Paper notes, missing question numbers and booklet sources
were copied from the old catalog.json into papers.json. Paper details go to pipeline/checked_bank/papers.json.
usage: python3 pipeline/checked_bank/merge.py <old-exams-dir>  (needs the pre-merge commit 5f73aef checked out)"""
import json, glob, re, sys, os, collections, unicodedata
B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
OLD = sys.argv[1] if len(sys.argv) > 1 else B + 'exams'
WM = re.compile(r'freshers\s*now|freshersnow|www\.|\.com\b|assamcareer|sentinel|ssam\.in|\b[A-Z]\d[A-Z]/[A-Z]/', re.I)
MARK = re.compile(r'^\s*[|\[(]?\s*[A-Da-d]\s*[\])]\s|^\s*\(?\d\)\s|^\s*[|J]\s')
GARB = re.compile(r'[|■□©�]|[₀-₉][^A-Za-z]{0,3}[₀-₉]|(?:\b\S\b\s){5,}')
n = lambda s: re.sub(r'\s+', ' ', unicodedata.normalize('NFC', str(s or ''))).strip()

JUNK = re.compile(r'\s*(?:www\.\S+|freshers\s*now|\b[A-Z]\d[A-Z]/[A-Z]/[A-Z]+/\d{4}/\S+|\b[A-Z]{3,5}-[IVX]+-\d{2}/\d{2}-[A-Z]\s*\(\d\)(?:\s*\d+)?)', re.I)
CODE = re.compile(r'\b[A-Z]{3,5}-[IVX]+-\d{2}/\d{2}-[A-Z]|\b[A-Z]\d[A-Z]/[A-Z]/')
sim = lambda a, b: __import__('difflib').SequenceMatcher(None, n(a).lower(), n(b).lower()).ratio()

def clean(t):
    return None if t is None else JUNK.sub('', str(t)).strip()

def faults(q, other):
    o = {k: clean(v) for k, v in (q.get('options') or {}).items()}
    s = 5 * (len(o) != 4) + 6 * sum(not n(v) for v in o.values())
    for t in [clean(q.get('question')), clean(q.get('context')), *o.values()]:
        t = n(t); s += 5 * len(WM.findall(t)) + 5 * len(CODE.findall(t)) + 2 * len(GARB.findall(t))
    s += 3 * sum(bool(MARK.search(n(v))) for v in o.values())
    vals = [n(v).lower() for v in o.values()]
    s += 4 * (len(set(vals)) < len(vals))
    s += 4 * sum(1 for a in vals for b in vals if a is not b and len(b) > 2 and b in a and len(a) > len(b) + 3)  # merged options
    oo = other.get('options') or {}
    keys = 'ABCD'
    shifted = sum(sim(o.get(keys[i], ''), oo.get(keys[i + 1], '')) > .85 > sim(o.get(keys[i], ''), oo.get(keys[i], '')) for i in range(3))
    s += 10 * (shifted >= 2)
    ov = [n(clean(v)).lower() for v in oo.values() if n(clean(v))]
    s += 6 * sum(1 for a in vals if sum(1 for b in ov if b and b != a and re.search(r'(?<![\w.])' + re.escape(b) + r'(?![\w.])', a)) >= 2)  # holds two of the other copy's options
    s += 2 * sum(bool(re.match(r'^[,.;:)]', v)) for v in vals)
    s += 3 * sum(1 for a, b in zip(vals, [n(clean(oo.get(k))).lower() for k in o]) if len(a) <= 1 and len(b) >= 4)
    return s

OVERRIDE = {  # the two answers that differed
    'HS-TET-2021-Paper-I-Q057': dict(answer='A,B,D', answer_source='worked_solution'),  # checked bank; the other copy had an unchecked AI answer
    'DME-2025-G3-NonTechnical-Q005': dict(answer='C', answer_source='worked_solution',
        note_add=' The official provisional key prints B, which does not match the printed options; 800 sheets is option C.'),
}
old = {}
meta = {}
for f in glob.glob(OLD + '/*/*/data/*.json'):
    for q in json.load(open(f)):
        old[q['id']] = q
        meta.setdefault((q['exam'], str(q['year']), q['paper_code']), dict(exam=q['exam'], cycle=str(q['year']), paper=q['paper_code'],
            title=q.get('paper_title'), conducting_body=q.get('conducting_body'), booklet_set=q.get('booklet_set'), questions=0))['questions'] += 1
st = collections.Counter()
for f in sorted(glob.glob(B + 'dataset/exams/*/*/questions/*.json')):
    qs = json.load(open(f)); changed = False
    for q in qs:
        o = old.get(q['id'])
        if not o: continue
        changed = True; st['checked'] += 1
        latex = lambda x: '\\(' in json.dumps(x.get('options'))
        good = lambda x: len({n(clean(v)).lower() for v in (x.get('options') or {}).values() if n(clean(v))})
        if faults(o, q) < faults(q, o) and not (latex(q) and not latex(o)) and good(o) >= good(q):  # never trade typeset maths for flat text
            q['question'] = clean(o['question']); q['context'] = clean(o.get('context')) or q.get('context'); q['options'] = {k: clean(v) for k, v in o['options'].items()}
            q['text_source'] = o.get('text_source') or q['text_source']; st['text from checked bank'] += 1
        else:
            st['text kept'] += 1
            q['options'] = {k: clean(v) for k, v in q['options'].items()}; q['question'] = clean(q['question'])
        if q['id'] in OVERRIDE:
            ov = OVERRIDE[q['id']]; q['answer'] = ov['answer']; q['answer_source'] = ov['answer_source']
            q['answer_note'] = (o.get('answer_note') or q.get('answer_note') or '') + ov.get('note_add', ''); st['answer override'] += 1
        q['checked'] = True
        q['needs_review'] = bool(o.get('needs_review'))
        for k in ('review_notes', 'visual_in', 'visual_types', 'editorially_revised', 'revision_note', 'classification_needs_review', 'classification_note'):
            if o.get(k): q[k] = o[k]
    if changed:
        json.dump(qs, open(f, 'w'), ensure_ascii=False, indent=1)
json.dump(sorted(meta.values(), key=lambda m: (m['exam'], m['cycle'], m['paper'])), open(B + 'pipeline/checked_bank/papers.json', 'w'), ensure_ascii=False, indent=1)
print(dict(st))
