"""Apply pipeline/reocr.json (high-resolution re-OCR) to dataset question JSON: replace the text,
drop the image, clear the image-only flags. Answers are kept.
usage: python apply_reocr.py"""
import json, glob, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
from apply_reparse import flag, text_pairs, B, DS
RO = json.load(open(B + 'pipeline/reocr.json'))
def override(rec):
    o = RO.get(rec['id'])
    if not o: return False
    rec['question'] = o['question']; rec['options'] = o['options']; rec['images'] = []
    text_pairs(rec)
    rec['flags'] = [f for f in flag(rec) if f not in ('symbols', 'math', 'layout')] + ['reocr']
    rec['in_site'] = True
    if rec.get('answer') and rec['answer'] not in rec['options']: rec['answer'] = None; rec['answer_source'] = None
    return True
if __name__ == '__main__':
    c = collections.Counter()
    for f in glob.glob(DS + 'exams/*/*/questions/*.json'):
        Q = json.load(open(f)); ch = [override(q) for q in Q]
        if any(ch): json.dump(Q, open(f, 'w'), ensure_ascii=False, indent=1); c['applied'] += sum(ch)
    print(dict(c))
