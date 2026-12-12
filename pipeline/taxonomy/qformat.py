"""Question format: what kind of question it is (qtype) and its parsed structure.

qtype is one closed label per question (QTYPES, in priority order). parse() turns the
flat question text into a structure the book and the practice site lay out properly:

  {"t": "match", "stem", "h": [title I, title II], "l": [[label, text]..], "r": [[label, text]..], "ask"}
  {"t": "list",  "stem", "items": [[label, text]..], "ask"}      statements, sequences
  {"t": "pairs", "stem", "items": [[left, right]..], "ask"}      matched pairs
  {"t": "ar",    "stem", "a", "r", "ask"}                        assertion and reason

parse() returns None when the text does not split cleanly; the plain text is shown then.
"""
import re

QTYPES = [
    ('match', 'Match the following'),
    ('assertion_reason', 'Assertion and reason'),
    ('pairs', 'Matched pairs'),
    ('statements', 'Multiple statements'),
    ('sequence', 'Chronology and sequence'),
    ('passage', 'Passage based'),
    ('figure', 'Figure based'),
    ('fill_blank', 'Fill in the blank'),
    ('odd_one_out', 'Odd one out'),
    ('series', 'Series completion'),
    ('numerical', 'Numerical'),
    ('definition', 'Definition and term'),
    ('direct', 'Direct question'),
]
LABEL = dict(QTYPES)

ITEM = re.compile(r'^\s*(?:\(?\s*([ivx]{1,4}j?|[IVX]{1,4}|\d{1,2}|[a-hA-H])\s*[.):]|\(\s*([ivx]{1,4}j?|\d{1,2}|[a-hA-H])\s*\)|\(([ivx]{1,4})(?=[A-Z])|((?:ii|iii|iv|vi|vii))(?=[A-Z]))\s*(.*)$')
ASK = re.compile(r'(?i)^\s*(which|select|choose|how many|what|identify|pick|mark|find|codes?\s*:|using the codes|the correct)')
LIST_HDR = re.compile(r'(?i)^\s*list\s*[-–—]?\s*(i{1,2}|1|2)\b\s*(\([^)]*\))?\s*[:.\-–—]?\s*(.*)$')
AR = re.compile(r'(?is)assertion\s*\(?a\)?\s*[:.\-–]\s*(.*?)\s*reason\s*\(?r\)?\s*[:.\-–]\s*(.*)$')
CODE_OPT = re.compile(r'^\s*a\s+b\s+c\s+d\s+(\d)\s+(\d)\s+(\d)\s+(\d)\s*$', re.I)


def _lines(q):
    return [x.rstrip() for x in (q or '').replace('\r', '').split('\n') if x.strip()]


SPLIT = re.compile(r'\s+(?=\(?(?:\d{1,2}|[ivx]{1,4})[.)]\s+[A-Z])')


def _unflatten(lines):
    """Two-column booklets put two items on one line ("1. Dharwar  2. Vindhyan"): split them."""
    out = []
    for ln in lines:
        out.extend(SPLIT.split(ln) if ITEM.match(ln) else [ln])
    return out


def _items(lines):
    """Split lines into (stem lines, [[label, text]], ask lines). Unlabelled lines after an
    item continue that item until an ask line starts."""
    stem, items, ask = [], [], []
    for ln in lines:
        m = ITEM.match(ln)
        if ask:
            ask.append(ln.strip())
        elif m and m.group(5).strip():
            items.append([next(g for g in m.groups()[:4] if g), m.group(5).strip()])
        elif items and ASK.match(ln):
            ask.append(ln.strip())
        elif items:
            items[-1][1] += ' ' + ln.strip()
        else:
            stem.append(ln.strip())
    return ' '.join(stem), items, ' '.join(ask)


ROMAN = ['i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii']


def _family(lab):
    lab = lab.lower().rstrip('j')
    if lab.isdigit():
        return 'num'
    if lab in ROMAN or re.fullmatch(r'[ivx]+', lab):
        return 'roman'
    return 'alpha'


def _seq_labels(items):
    """One label family for all items (OCR may damage or repeat a label); then renumber
    them in order so the printed list reads i, ii, iii or 1, 2, 3."""
    if not items or len(items) > 8:
        return False
    fams = {_family(x[0]) for x in items}
    if 'alpha' in fams and fams != {'alpha'}:
        # single letters i/v/x look roman: accept a, b, c ... runs as alpha
        if not all(len(x[0]) == 1 for x in items):
            return False
        fams = {'alpha'}
    if len(fams) != 1:
        return False
    f = fams.pop()
    seq = {'num': [str(i) for i in range(1, 9)], 'roman': ROMAN, 'alpha': list('abcdefgh')}[f]
    if f == 'alpha' and [x[0].lower() for x in items] != seq[:len(items)]:
        return False
    for i, x in enumerate(items):
        x[0] = seq[i]
    return True


def _ok_match(st):
    """Both columns: 2-8 items, real text, one label family each, not the same labels."""
    if not st:
        return None
    L, R = st['l'], st['r']
    if not (2 <= len(L) <= 8 and 2 <= len(R) <= 8):
        return None
    if any(len(re.sub(r'\W', '', t)) < 2 for _, t in L + R):
        return None
    fl, fr = {_family(x[0]) for x in L}, {_family(x[0]) for x in R}
    if len(fl) != 1 or len(fr) != 1:
        return None
    if [x[0].lower() for x in L] == [x[0].lower() for x in R]:
        return None
    seqs = (['1', '2', '3', '4', '5', '6', '7', '8'], list('abcdefgh'), ROMAN)
    for side in (L, R):
        labs = [x[0].lower().rstrip('j') for x in side]
        if not any(labs == q[:len(labs)] for q in seqs):
            return None
    # an instruction glued to the last cell belongs after the table
    for side in (L, R):
        m = re.search(r'\s+((?:pick|select|choose|codes?|which|mark)\b.*)$', side[-1][1], re.I)
        if m:
            side[-1][1] = side[-1][1][:m.start()].strip()
            st['ask'] = (m.group(1) + ' ' + st.get('ask', '')).strip()
    # a cell that itself starts with another label means the columns were misread
    if any(re.match(r'^\(?[a-d1-8ivx]{1,3}[.)]\s', t) for _, t in L + R):
        return None
    return st


def parse_match(q):
    return _ok_match(_parse_match(q))


def _parse_match(q):
    lines = _lines(q)
    hdr = [i for i, ln in enumerate(lines) if LIST_HDR.match(ln)]
    cols = []
    if len(hdr) >= 2:
        h1, h2 = hdr[0], hdr[-1]
        stem = ' '.join(x.strip() for x in lines[:h1])
        def title(ln, n):
            m = LIST_HDR.match(ln)
            t = (m.group(2) or '').strip('() ')
            return t or f'List-{n}'
        left = lines[h1 + 1:h2]
        # a header line "List-I List-II:" before the real List-II header carries no items
        if LIST_HDR.match(lines[h1]) and re.search(r'(?i)list\s*[-–—]?\s*ii', lines[h1]) and len(hdr) > 2:
            left = lines[hdr[1] + 1:h2]
        _, litems, _ = _items(left)
        _, ritems, ask = _items(lines[h2 + 1:])
        if 2 <= len(litems) <= 8 and 2 <= len(ritems) <= 8 and all(t for _, t in litems + ritems):
            return {'t': 'match', 'stem': stem, 'h': [title(lines[h1], 'I'), title(lines[h2], 'II')],
                    'l': litems, 'r': ritems, 'ask': ask}
    # paired lines with bracketed labels: "(i) Sales force    (A) Salesmanship"
    pl, st2, ak2 = [], [], []
    for ln in lines:
        m = re.match(r'^\s*\(?([ivx]{1,4}|\d|[a-d])[.)]\s*(.+?)\s*\(([A-Da-d1-4]|[ivx]{1,4})\)\s*(.+)$', ln)
        if m and not ak2:
            pl.append(m.groups())
        elif pl:
            ak2.append(ln.strip())
        else:
            st2.append(ln.strip())
    if 3 <= len(pl) <= 8:
        return {'t': 'match', 'stem': ' '.join(st2), 'h': ['List-I', 'List-II'],
                'l': [[a, b.strip()] for a, b, _, _ in pl], 'r': [[c, d.strip()] for _, _, c, d in pl], 'ask': ' '.join(ak2)}
    # paired lines: "1. Jallianwala Bagh   b. 1919"
    pairs, stem, ask = [], [], []
    for ln in lines:
        m = re.match(r'^\s*\.?\s*(\d)?\s*[.)]?\s*(.+?)\s+([a-d])[.)]\s*(.+)$', ln)
        if m and not ask:
            pairs.append((m.group(1) or str(len(pairs) + 1), m.group(2).strip(), m.group(3), m.group(4).strip()))
        elif pairs and not ASK.match(ln) and not ask:
            continue
        elif pairs:
            ask.append(ln.strip())
        else:
            stem.append(ln.strip())
    if 3 <= len(pairs) <= 6:
        return {'t': 'match', 'stem': ' '.join(stem), 'h': ['List-I', 'List-II'],
                'l': [[a, b] for a, b, _, _ in pairs], 'r': [[c, d] for _, _, c, d in pairs], 'ask': ' '.join(ask)}
    return None


def parse_list(q):
    stem, items, ask = _items(_unflatten(_lines(q)))
    if len(items) >= 2 and _seq_labels(items) and all(len(t) >= 2 for _, t in items):
        return {'t': 'list', 'stem': stem, 'items': items, 'ask': ask}
    return None


def parse_pairs(q):
    s = parse_list(q)
    if not s:
        return None
    out = []
    for lab, t in s['items']:
        m = re.match(r'^(.+?)\s*(?:\s[:–—-]\s|\s*:\s|\s{2,}|\t)\s*(.+)$', t)
        if not m:
            return None
        out.append([m.group(1).strip(), re.sub(r'^\d+[.)]\s*', '', m.group(2).strip())])
    return {'t': 'pairs', 'stem': s['stem'], 'items': out, 'ask': s['ask']}


def parse_ar(q):
    m = AR.search(q or '')
    if not m:
        return None
    stem = (q[:m.start()] or '').strip()
    r = m.group(2).strip()
    ask = ''
    k = re.search(r'(?i)\n\s*(in the context|which|select|choose|codes?)', r)
    if k:
        r, ask = r[:k.start()].strip(), r[k.start():].strip()
    return {'t': 'ar', 'stem': ' '.join(stem.split()), 'a': ' '.join(m.group(1).split()), 'r': ' '.join(r.split()), 'ask': ' '.join(ask.split())}


def qtype(r):
    """r: dict with question, option_a..d (or a..d), context, has_visual, images, subject."""
    q = r.get('question', '') or ''
    o = ' '.join(r.get(k, '') or '' for k in ('option_a', 'option_b', 'option_c', 'option_d', 'a', 'b', 'c', 'd'))
    t = q + ' ' + o
    if re.search(r'(?i)(correctly|incorrectly|properly|wrongly|not correctly) matched|following pairs|pairs? (is|are) (correctly|not)', q) and not re.search(r'(?im)^\s*list\s*[-–—]?\s*ii', q):
        return 'pairs'
    if re.search(r'(?i)\bmatch\b.*\blist|\bmatch the following|\bmatch (column|list)|\bmatch\b.*\bwith\b', q, re.S) or re.search(r'(?im)^\s*list\s*[-–—]?\s*i\b.*?^\s*list\s*[-–—]?\s*ii', q, re.S) or CODE_OPT.match(r.get('option_a', '') or ''):
        return 'match'
    if re.search(r'(?i)assertion\s*\(?a\)?', q) and re.search(r'(?i)reason\s*\(?r\)?', q):
        return 'assertion_reason'
    if re.search(r'(?i)consider the following statements?|following statements?|statements? (given )?(above|below)|which of the (above|following) (is|are) (correct|incorrect|true|false|not correct)|which of the statements|statement[s]? (i|1|I)\b', q):
        return 'statements'
    if re.search(r'(?i)chronological|ascending order|descending order|correct (order|sequence)|arrange\w* (the following|in)|proper sequence|from (north|south|east|west) to', q):
        return 'sequence'
    if (r.get('context') or '').strip() and re.search(r'(?i)passage|para|poem|read', (r.get('context') or '') + q):
        return 'passage'
    if str(r.get('has_visual', '')) in ('1', 'True', 'true'):
        return 'figure'
    if re.search(r'_{2,}|\(\s*\.{2,}\s*\)|\.{4,}|fill in the blank|blank', q, re.I):
        return 'fill_blank'
    if re.search(r'(?i)odd one|odd man|does not belong|different from the (other|rest)|not of (the )?same', q):
        return 'odd_one_out'
    if re.search(r'(?i)\bseries\b|next (term|number|letter)|missing (term|number)|comes next', q) or re.match(r'^\s*[\w\d]+\s*,\s*[\w\d]+\s*,\s*[\w\d]+\s*,', q):
        return 'series'
    nums = len(re.findall(r'\d+(?:\.\d+)?', q))
    if (nums >= 2 and re.search(r'(?i)\bfind\b|\bwhat is the (value|number|area|volume|speed|time|ratio|cost|price|sum|average|percentage|length|distance)|\bcalculate|how (many|much|long|far)|\bthen\b.*\?', q)) or '\\frac' in q or '\\sqrt' in q:
        return 'numerical'
    if re.search(r'(?i)\bis (called|known as|termed)\b|\brefers? to\b|\bmeans?\b\s*[:\-–]?\s*$|\bstands for\b|\bfull form\b|\bdefined as\b|\bmeaning of\b|\bterm (used )?for\b', q):
        return 'definition'
    return 'direct'


def parse(r, kind=None):
    kind = kind or qtype(r)
    q = r.get('question', '') or ''
    if kind == 'match':
        return parse_match(q)
    if kind == 'assertion_reason':
        return parse_ar(q)
    if kind == 'pairs':
        return parse_pairs(q) or parse_list(q)
    if kind in ('statements', 'sequence'):
        return parse_list(q)
    return None


def code_option(text):
    """'a b c d 2 4 1 3' -> 'a-2, b-4, c-1, d-3' (columns flattened by the extractor)."""
    m = CODE_OPT.match(text or '')
    return ', '.join(f'{k}-{v}' for k, v in zip('abcd', m.groups())) if m else text
