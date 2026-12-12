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
        st = re.sub(r'Column\s*[-–—]+\s*(II|I)\b', r'List-\1', st)
        st = re.sub(r'__(.+?)__', r"'\1'", st)  # underlined word
        if 'List-I' not in st and re.search(r'(?m)^\s*a[.)]\s', st) and re.search(r'(?m)^\s*1[.)]\s', st):
            L = st.split('\n'); ia = next(i for i, x in enumerate(L) if re.match(r'\s*a[.)]\s', x)); i1 = next((i for i, x in enumerate(L) if re.match(r'\s*1[.)]\s', x)), None)
            if i1 and i1 > ia:
                j = i1
                while j < len(L) and re.match(r'\s*\d[.)]\s', L[j]): j += 1
                L = L[:ia] + ['List-I:'] + ['  ' + x.strip() for x in L[ia:i1]] + ['List-II:'] + ['  ' + x.strip() for x in L[i1:j]] + L[j:]
                st = '\n'.join(L)
        O = {k: re.sub(r'\s+', ' ', str(v)).strip() for k, v in (t.get('options') or {}).items() if k in 'ABCD'}
        q = {'question': st, 'options': O}
        # same normalisation as the OCR path
        hdr = None
        P = [R.as_pairs(v) for v in O.values()]
        if len(P) == 4 and all(P): O = dict(zip('ABCD', P))
        if 'List-I' in st: st = R.fix_lists(st)
        # labels are checked only in code-like options ("I and III only", "(i), (ii)"), not in sentences that use the pronoun I
        CODE = {k: v for k, v in O.items() if re.fullmatch(r'(?i)[\s,()&IVXivx\d.]*(?:(?:and|or|only|both|all|none|neither|nor|of|the|above)[\s,()&IVXivx\d.]*)*', v)}
        ok = sorted(O) in (list('ABCD'), list('ABC')) and all(O.values()) and len(set(O.values())) == len(O)  # a few papers print only three options and len(st) >= 10 and not R.suspicious('', O) and R.labels_present(st, CODE)
        # list rows from a clean transcription may be long; the length guard is for OCR merges
        short = re.sub(r'(?m)^(  \S.{0,80}).*$', r'\1', st)
        if ok and ('List-I' in st or any(R.PAIRISH.match(v) for v in O.values())): ok = R.match_valid(short, O)
        if not O and len(st) >= 30: ok = True  # written-answer question: text only, no options
        allt = st + ' ' + ' '.join(O.values())
        # LaTeX is allowed only inside \( ... \) with balanced braces; outside it the usual symbol checks apply
        segs = re.findall(r'\\\((.*?)\\\)', allt, re.S)
        if allt.count('\\(') != allt.count('\\)') or any(x.count('{') != x.count('}') for x in segs): ok = False
        plain = re.sub(r'\\\(.*?\\\)', ' ', allt, flags=re.S)
        if ok and re.search(r'[$\\{}]', plain): ok = False
        if ok and re.search(r'\[figure|\bsqrt\b|\^|[A-Za-z]_[A-Za-z0-9{]|\[(?:diagram|image|structure)|\[[^\]]*(?:not transcribed|Bengali|Assamese|drawn|summary|passage)', plain, re.I): ok = False
        if not ok: c['failed_checks'] += 1; continue
        D[t['id']] = {'question': st, 'options': O, 'conf': 'vision'}; c['accepted'] += 1
json.dump(D, open(RO, 'w'), ensure_ascii=False, indent=0)
print(dict(c))
