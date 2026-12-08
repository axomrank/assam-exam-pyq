"""Merge model transcriptions of question images (JSON Lines: id, question, options, complete)
into pipeline/reocr.json, after the same checks the OCR parse must pass. apply_reocr.py then
replaces the text and drops the image.
usage: python merge_vision.py OUT.jsonl [...]"""
import json, os, sys, collections, re
sys.path.insert(0, os.path.dirname(__file__))
import reparse_ocr as R
B = R.B; RO = B + 'pipeline/reocr.json'
D = json.load(open(RO)) if os.path.exists(RO) else {}
c = collections.Counter()
for f in sys.argv[1:]:
    for line in open(f):
        line = line.strip()
        if not line: continue
        try: t = json.loads(line)
        except ValueError: c['bad_json'] += 1; continue
        if t.get('missing') or not t.get('complete'): c['incomplete_or_missing'] += 1; continue
        st = (t.get('question') or '').strip()
        st = re.sub(r'(?m)^(List\s*[-–—]\s*(?:I|II)\b[^:\n]*?)\s*$', lambda m: re.sub(r'List\s*[-–—]\s*', 'List-', m[1]) + ':', st)
        O = {k: re.sub(r'\s+', ' ', str(v)).strip() for k, v in (t.get('options') or {}).items() if k in 'ABCD'}
        q = {'question': st, 'options': O}
        # same normalisation as the OCR path
        hdr = None
        P = [R.as_pairs(v) for v in O.values()]
        if len(P) == 4 and all(P): O = dict(zip('ABCD', P))
        if 'List-I' in st: st = R.fix_lists(st)
        ok = len(O) == 4 and all(O.values()) and len(set(O.values())) == 4 and len(st) >= 10 and not R.suspicious(st, O) and R.labels_present(st, O)
        if ok and ('List-I' in st or any(R.PAIRISH.match(v) for v in O.values())): ok = R.match_valid(st, O)
        if not O and len(st) >= 30: ok = True  # written-answer question: text only, no options
        if ok and re.search(r'\[figure|\bsqrt\b|\^|[A-Za-z]_[A-Za-z0-9{]|\[(?:diagram|image|structure)', st + ' '.join(O.values()), re.I): ok = False
        if re.search(r'-(Math|Mathematics|Stats|Statistics)-', t['id']): ok = False
        if not ok: c['failed_checks'] += 1; continue
        D[t['id']] = {'question': st, 'options': O, 'conf': 'vision'}; c['accepted'] += 1
json.dump(D, open(RO, 'w'), ensure_ascii=False, indent=0)
print(dict(c))
