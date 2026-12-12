"""Written-answer papers (small, no answer key) whose questions were parsed as four options:
fold the 'options' back into the question text. Text with broken maths gets its image back
when the crop exists.
usage: python fix_written.py"""
import json, glob, os, re, collections
B = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
DS = B + 'dataset/'; c = collections.Counter()
JUNK = re.compile(r'[$\\{}]|\bsqrt\b')
def image_of(f, q):
    base = os.path.dirname(os.path.dirname(f)); p = re.sub(r'-Q\d+$', '', q['id'])
    for nm in (f"q{q['q_no']:03d}.webp", f"Q{q['q_no']:03d}.webp"):
        if os.path.exists(f'{base}/images/{p}/{nm}'): return f'images/{p}/{nm}'
for f in glob.glob(DS + 'exams/*/*/questions/*.json'):
    Q = json.load(open(f)); ch = False
    written = len(Q) <= 20 and not any(q.get('answer') for q in Q)
    maths = re.search(r'(?i)math|stat', os.path.basename(f)) and not any('\\(' in q['question'] for q in Q)
    for q in Q:
        if q['images'] or not q.get('options') or q.get('answer'): continue
        txt = re.sub(r'\\\(.*?\\\)', ' ', q['question'] + ' ' + ' '.join(q['options'].values()), flags=re.S)
        if JUNK.search(txt) or (written and maths):
            im = image_of(f, q)
            if im: q['images'] = [im]; q['flags'] = sorted(set(q.get('flags') or []) | {'symbols'}); ch = True; c['image_back'] += 1
            continue
        if written:
            q['question'] = q['question'].rstrip() + '\n' + '\n'.join(v for v in q['options'].values() if v)
            q['options'] = {}; ch = True; c['folded'] += 1
    if ch: json.dump(Q, open(f, 'w'), ensure_ascii=False, indent=1)
print(dict(c))
