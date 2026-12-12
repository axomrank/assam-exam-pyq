"""Re-parse scanned papers from the RapidOCR cache using line geometry.

The first pass read questions from flattened OCR text, so when OCR dropped the
(A)-(D) markers the options were lost and the question fell back to an image.
Here option boundaries come from layout instead: each option starts at the body
margin after a vertical gap, continuation lines are indented or tight.
Match-the-following lists are rebuilt as List-I / List-II and grid options
("a b c d / 3 1 4 2") become pairs ("a-3, b-1, c-4, d-2").

usage: reparse_ocr.py            # all scanned papers in dataset/
       reparse_ocr.py --show EXAM/CYCLE/PAPER [Q ...]   # print parsed questions, write nothing
"""
import json, re, os, sys, glob, hashlib, statistics, collections
B = str(__import__('pathlib').Path(__file__).resolve().parents[2]) + '/'
CACHE = B + 'pipeline/ocr_cache/'
DS = B + 'dataset/'

# ---------- geometry ----------
class Row:
    __slots__ = ('segs', 'x0', 'x1', 'y0', 'y1', 'conf', 'page', 'col')
    def __init__(s, boxes, page, col):
        boxes = sorted(boxes, key=lambda b: b[0])
        s.segs = boxes; s.x0 = boxes[0][0]; s.x1 = max(b[2] for b in boxes)
        s.y0 = min(b[1] for b in boxes); s.y1 = max(b[3] for b in boxes)
        s.conf = min(b[5] for b in boxes); s.page = page; s.col = col
    @property
    def h(s): return s.y1 - s.y0
    def text(s, tab=None):
        """Join boxes; a gap wider than `tab` px becomes a tab."""
        out = ''; prev = None
        for b in s.segs:
            t = b[4].strip()
            if not t: continue
            if prev is not None:
                out += '\t' if tab and b[0] - prev > tab else ' '
            out += t; prev = b[2]
        return out

def group_rows(L, page, col):
    L = sorted(L, key=lambda l: ((l[1] + l[3]) / 2, l[0])); R = []
    for l in L:
        y = (l[1] + l[3]) / 2
        if R and abs(y - R[-1][0]) < 0.5 * (l[3] - l[1]): R[-1][1].append(l)
        else: R.append([y, [l]])
    return [Row(r[1], page, col) for r in R]

def _split(L, depth):
    if len(L) <= 14 or depth > 2: return [L]
    lo = min(l[0] for l in L); hi = max(l[2] for l in L); W = hi - lo
    best = None
    for x in range(int(lo + .3 * W), int(lo + .7 * W), max(1, int(W) // 200)):
        c = sum(1 for l in L if l[0] < x < l[2])
        if best is None or c < best[0]: best = (c, x)
    if best is None: return [L]
    c, m = best
    le = [l for l in L if l[2] <= m]; ri = [l for l in L if l[0] >= m]
    if c > .12 * len(L) or len(le) < .2 * len(L) or len(ri) < .2 * len(L): return [L]
    # the gutter must be real white space, not just a ragged edge
    gap = min((l[0] for l in ri), default=m) - max((l[2] for l in le), default=m)
    if gap < -5 and c: return [L]
    cross = [l for l in L if l[0] < m < l[2]]
    for l in cross: (le if m - l[0] > l[2] - m else ri).append(l)
    return _split(le, depth + 1) + _split(ri, depth + 1)

def columns(o):
    L = [l for l in o['lines'] if not re.search(r'(?i)adda ?247|get it on|g?o+g?le play|lh2eppa|freshers ?now', l[4])]
    W = o.get('w', 1)
    if not L: return []
    if len(L) <= 14: return [L]
    # full-width header lines above the body
    body = [l for l in L if (l[2] - l[0]) < .45 * W]
    top = min((l[1] for l in body), default=0)
    head = [l for l in L if (l[2] - l[0]) >= .45 * W and l[3] <= top + 20]
    rest = [l for l in L if l not in head]
    return ([head] if head else []) + _split(rest, 0)

# ---------- text patterns ----------
NUM = re.compile(r'^\W{0,2}(?:Q\.?\s*(?:No\.?)?\s*)?(\d{1,3})\s*[.):,\-]{0,2}(?:\s+|(?=[A-Z‘“"\'(]))(.*)$')
FOOT = re.compile(r'(?i)^(\W*p\.?\s?t\.?\s?o\W*$|\d{1,3}\s*[\[(]?\s*p\.?\s?t\.?\s?o\W*$|.*scanned with camscanner|\(?\s*\d{1,3}\s*\)?$|.*rough work|.*space for|\[?\s*contd|turn over|page[\s-]*\d*$|www\.|seal$|'
                  r'[A-Z][A-Za-z]{1,12}(?:[-/][A-Za-z0-9.()]{1,14}){2,}(?:\s+\d{1,3})?$)')
INSTR = re.compile(r'(?i)test booklet|answer[- ]?sheet|invigilator|blacken|booklet series|do not open|candidates? (?:should|must)|roll no')
MK = re.compile(r'^\s*(?:\[([A-D])\?\]\s*|[\(\[{]\s*([A-Da-d])\s*[\)\]}|]?\s*|([A-D])\s*[\).:]\s*|([A-D])\s+(?=\S))')
BRK = re.compile(r'^\s*(?:\(\s*\)|[\)\(](?![ivxIVX]{1,4}\)|\d{1,2}\)|[a-zA-Z]\))|[\(\[{]\)?(?=[A-Za-z0-9]))\s*')
LEFT_LBL = re.compile(r'^\s*(?:\(?[a-hA-H]\)?[.)]|\(?[ivx]{1,4}\)[.]?|\(?[PQRS]\)?[.)])\s*')
RIGHT_LBL = re.compile(r'^\s*(?:\(?[1-8]\)?[.)]?(?=\s|[A-Z])|\(?[IVX]{1,4}\)?[.)]|\([ivx]{1,4}\)|\(?[pqrs]\)?[.)])\s*')
VISUAL = re.compile(r'(?i)\b(figure|diagram|graph|chart|picture|shown below|shown above|adjoining|mirror image|water image|map\b)')
SUFFIX = re.compile(r'^(ment|ments|tion|tions|sion|ing|ings|ed|ity|ance|ence|ness|al|ally|ly|ous|ive|ist|ism|ize|ise|ure|ary|ory|ical|ic|able|ible|er|ers|est|ful|less|ship|ate|ates|ated|ent|ant|logy|graphy)\b')

def join_lines(parts):
    """Join wrapped OCR lines into running text."""
    out = ''
    for p in parts:
        p = p.strip()
        if not p: continue
        if not out: out = p; continue
        if out.endswith('-') and p[:1].islower():
            out = out[:-1] + p if SUFFIX.match(p) else out + p
        else: out += ' ' + p
    return re.sub(r'\s+', ' ', out).strip()

def strip_marker(t):
    m = MK.match(t)
    if m: return t[m.end():], (m[1] or m[2] or m[3] or m[4]).upper()
    m = BRK.match(t)
    if m and m.end(): return t[m.end():], '?'
    return t, None

# ---------- block -> question ----------
GRID = re.compile(r'^(?:[A-D](?=[a-f]\b))?((?:[a-fA-F][.)]?\s+){2,5}[a-fA-F][.)]?)\s+((?:(?:\d|[ivxIVX]{1,4}|[pqrsPQRS])[.)]?\s+){2,5}(?:\d|[ivxIVX]{1,4}|[pqrsPQRS])[.)]?)$')
GRID_V = re.compile(r'^((?:(?:\d|[ivxIVX]{1,4}|[pqrsPQRS])[.)]?\s+){2,5}(?:\d|[ivxIVX]{1,4}|[pqrsPQRS])[.)]?)$')
HDR = re.compile(r'^((?:[a-fA-F][.)]?\s+){2,5}[a-fA-F][.)]?)$')

def as_pairs(opt, header=None):
    t = opt.strip()
    m = GRID.match(t)
    if m: L, R = m[1].split(), m[2].split()
    elif header and GRID_V.match(t): L, R = header.split(), t.split()
    else: return None
    L = [x.strip('.)') for x in L]; R = [x.strip('.)') for x in R]
    if len(L) != len(R): return None
    return ', '.join(f'{a}-{b}' for a, b in zip(L, R))

def two_lists(rows, h):
    """Rows of a match list -> (left items, right items, header) or None."""
    lab = [r for r in rows if LEFT_LBL.match(r.text())]
    if len(lab) < 3: return None
    # x where column II starts: first box in a labelled row whose text starts with a right label
    xs = []
    for r in lab:
        for b in r.segs[1:]:
            if RIGHT_LBL.match(b[4]) and b[0] - r.x0 > 3 * h: xs.append(b[0]); break
        else:
            m = re.match(r'^(.*?\S)\s+(\(?(?:[1-8]|[IVX]{1,4}|[ivx]{1,4})\)?[.)]?\s*\S.*)$', r.text())
            if m and RIGHT_LBL.match(m[2]): xs.append(None)
    if len(xs) < max(3, len(lab) - 1): return None
    xv = [x for x in xs if x]
    split = statistics.median(xv) - h if xv else None
    first = rows.index(lab[0])
    head, left, right = [], [], []
    for i, r in enumerate(rows):
        if split is None:
            m = re.match(r'^(.*?\S)\s+(\(?(?:[1-8]|[IVX]{1,4}|[ivx]{1,4})\)?[.)]?\s*\S.*)$', r.text())
            lt, rt = (m[1], m[2]) if (m and LEFT_LBL.match(r.text())) else (r.text(), '')
        else:
            lt = ' '.join(b[4] for b in r.segs if b[0] < split); rt = ' '.join(b[4] for b in r.segs if b[0] >= split)
        if i < first:
            head.append((lt, rt)); continue
        for txt, col in ((lt, left), (rt, right)):
            if not txt.strip(): continue
            lbl = LEFT_LBL if col is left else RIGHT_LBL
            if lbl.match(txt) or not col: col.append([txt])
            else: col[-1].append(txt)
    if len(left) < 3 or len(right) < 3: return None
    hl = join_lines([a for a, _ in head]); hr = join_lines([b for _, b in head])
    return [join_lines(x) for x in left], [join_lines(x) for x in right], (hl, hr)

def fmt_stem(rows, h):
    """Stem rows -> text, rebuilding a match list if present."""
    if not rows: return ''
    # locate a run of labelled rows (match list / pairs)
    idx = [i for i, r in enumerate(rows) if LEFT_LBL.match(r.text()) or re.match(r'(?i)^\s*(list|column)\s*[-—–]?\s*(i|1|l)\b', r.text())]
    out = []
    if len(idx) >= 3:
        a = idx[0]
        # run ends at the first later row that is clearly an instruction line
        b = len(rows)
        for j in range(idx[-1] + 1, len(rows)):
            if re.match(r'(?i)^\s*(choose|select|codes?\b|which|mark|identify|the correct)', rows[j].text()): b = j; break
        else:
            b = idx[-1] + 1
            while b < len(rows) and not LEFT_LBL.match(rows[b].text()) and rows[b].x0 > rows[idx[-1]].x0 + .5 * h: b += 1
        tl = two_lists(rows[a:b], h)
        if tl:
            left, right, (hl, hr) = tl
            pre = join_lines([r.text() for r in rows[:a]])
            hl = re.sub(r'(?i)list\s*[-—–]?\s*(i|l|1)\b', 'List-I', hl).strip(' :'); hr = re.sub(r'(?i)list\s*[-—–]?\s*(ii|il|ll|2|ⅱ|ⅰi)\w*', 'List-II', hr).strip(' :')
            hl = hl if hl else 'List-I'; hr = hr if hr else 'List-II'
            if 'List' not in hl: hl = f'List-I ({hl})'
            if 'List' not in hr: hr = f'List-II ({hr})'
            post = join_lines([r.text() for r in rows[b:]])
            out = [pre, hl + ':'] + ['  ' + x for x in left] + [hr + ':'] + ['  ' + x for x in right]
            if post: out.append(post)
            return '\n'.join(x for x in out if x), True
    # plain: paragraphs; numbered statements on their own lines
    paras = []; prev = None
    for r in rows:
        t = r.text(tab=3 * h)
        t = re.sub(r'\t+', ' : ', t) if '\t' in t and LEFT_LBL.match(t) else t.replace('\t', ' ')
        new = prev is None or LEFT_LBL.match(t) or re.match(r'^\s*\(?\d{1,2}[.)]\s', t) or (r.y0 - prev.y1 > .6 * h and r.x0 <= prev.x0 + .5 * h) \
            or re.match(r'(?i)^\s*(choose|select|codes?\b|which of the|statement[s]?\s*[-–]?\s*(?:[1-4IV]+\b)|assertion|reason)', t)
        if new: paras.append([t])
        else: paras[-1].append(t)
        prev = r
    return '\n'.join(join_lines(p) for p in paras), False

def parse_block(rows, h):
    """rows[0] holds 'NN. text'. Returns stem, options dict, ok, info."""
    body = rows[1:]
    if not body: return join_lines([rows[0].text()]), {}, False, {}
    xs = sorted(r.x0 for r in body if r.col == body[-1].col and r.page == body[-1].page) or sorted(r.x0 for r in body)
    bx = xs[min(len(xs) - 1, len(xs) // 5)]
    def start(i):
        r = rows[i]; t = r.text()
        if MK.match(t) and (MK.match(t)[1] or MK.match(t)[2] or MK.match(t)[3] or (r.x0 <= bx + h)): return True
        if BRK.match(t) and BRK.match(t).end() and r.x0 <= bx + h: return True
        p = rows[i - 1]
        gap = r.y0 - p.y1 if (r.page, r.col) == (p.page, p.col) else 99
        return r.x0 <= bx + .8 * h and gap > .3 * h
    starts = [i for i in range(1, len(rows)) if start(i)]
    if len(starts) < 4:
        # tight layouts: after the first marked/gapped option every unindented row starts an option
        flat_rows = [i for i in range(1, len(rows)) if rows[i].x0 <= bx + .8 * h]
        if starts:
            alt = sorted(set(starts) | {i for i in flat_rows if i > starts[0]})
        else:
            alt = flat_rows
        stem_end = rows[alt[-4] - 1].text().rstrip() if len(alt) >= 4 else ''
        if len(alt) >= 4 and (starts or re.search(r'[?:\-–—_]$|\b(is|are|was|were|of|the|by|in|to|for|from|as|called|known)$', stem_end)):
            starts = alt
    # a row carrying two options side by side, e.g. "(A) Delhi    (B) Agra"
    cells = []  # (row index, x-split or None)
    for i in starts:
        r = rows[i]
        inner = [b for b in r.segs[1:] if MK.match(b[4]) and (MK.match(b[4])[2] or MK.match(b[4])[3]) and b[0] - r.x0 > 2 * h]
        cells.append((i, [r.segs[0][0]] + [b[0] for b in inner]))
    flat = [(i, k, xs_) for i, xs_ in cells for k in range(len(xs_))]
    # also two options per row without markers: last two start rows each split by a wide gap
    if len(flat) >= 2 and len(flat) < 4 or (len(flat) >= 4 and flat[-4][0] == 1 and False):
        pass
    if len(flat) < 4:
        tail = starts[-2:]
        if len(tail) == 2:
            sp = []
            for i in tail:
                r = rows[i]; g = [(b2[0] - b1[2], b2[0]) for b1, b2 in zip(r.segs, r.segs[1:])]
                big = [x for d, x in g if d > 2.5 * h]
                sp.append(big[0] if big else None)
            if all(sp) and abs(sp[0] - sp[1]) < 3 * h:
                flat = [(i, k, [rows[i].x0, s]) for i, s in zip(tail, sp) for k in range(2)]
    if len(flat) < 4: return fmt_stem(rows_text(rows, 1), h)[0], {}, False, {'starts': len(flat)}
    flat = flat[-4:]
    first = flat[0][0]
    opts = []
    for j, (i, k, xs_) in enumerate(flat):
        end = flat[j + 1][0] if j + 1 < len(flat) and flat[j + 1][0] != i else (len(rows) if j == len(flat) - 1 else flat[j + 1][0])
        if j + 1 < len(flat) and flat[j + 1][0] == i: end = None
        lo = xs_[k] - h; hi = xs_[k + 1] - h if k + 1 < len(xs_) else 1e9
        parts = []
        nxt = next((f[0] for f in flat[j + 1:] if f[0] != i), len(rows))
        for r in rows[i:nxt]:
            parts.append(' '.join(b[4] for b in r.segs if lo <= b[0] < hi) if len(xs_) > 1 else r.text())
        txt, lab = strip_marker(join_lines(parts))
        opts.append(txt)
    stem_rows = rows_text(rows[:first], 1)
    stem, matched = fmt_stem(stem_rows, h)
    hdr = None
    if stem_rows and HDR.match(stem_rows[-1].text().strip()):
        hdr = stem_rows[-1].text().strip()
    pairs = [as_pairs(o, hdr) for o in opts]
    grid = all(pairs)
    if grid:
        opts = pairs
        if hdr: stem = re.sub(r'\s*' + re.escape(hdr) + r'\s*$', '', stem)
    elif any(as_pairs(o) for o in opts):
        # one option garbled: keep raw, flag
        pass
    O = dict(zip('ABCD', [o.strip() for o in opts]))
    ok = all(O.values()) and len(set(O.values())) == 4
    return stem, O, ok, {'match': matched, 'grid': grid}

class _R:  # stand-in row with text replaced (first row minus its number)
    def __init__(s, r, t): s.__dict__.update({k: getattr(r, k) for k in ('x0', 'x1', 'y0', 'y1', 'conf', 'page', 'col')}); s.segs = r.segs; s._t = t
    def text(s, tab=None): return s._t if s._t is not None else Row.text(s, tab)
    @property
    def h(s): return s.y1 - s.y0

def rows_text(rows, _):
    return rows

def match_valid(stem, opts):
    """True when a rebuilt match list is internally consistent with its pair options."""
    m = re.search(r'(?s)\n(List-I[^\n]*):\n(.*?)\n(List-II[^\n]*):\n(.*?)(?:\n(?!  )|$)', stem + '\n')
    pairs = [re.findall(r'([a-fA-F]|[ivx]{1,4}|[IVX]{1,4})-(\w+)', o) for o in opts.values()]
    if not m: return False
    L = [x.strip() for x in m[2].split('\n') if x.strip()]; Rr = [x.strip() for x in m[4].split('\n') if x.strip()]
    lab = lambda x: re.match(r'^\(?([A-Za-z]{1,4}|\d)\)?[.)]?', x)
    ll = [lab(x)[1].lower() if lab(x) else None for x in L]; rl = [lab(x)[1].lower() if lab(x) else None for x in Rr]
    if None in ll or None in rl or len(L) < 3 or len(Rr) < len(L) or len(Rr) > len(L) + 2: return False
    seqs = ['abcdef', ['i', 'ii', 'iii', 'iv', 'v', 'vi'], 'pqrs']
    okseq = lambda xs: any(list(xs) == list(sq[:len(xs)]) for sq in seqs) or xs == [str(i + 1) for i in range(len(xs))]
    if not okseq(ll) or not okseq(rl): return False
    if any(len(x) > 90 for x in L + Rr): return False
    if any(GRID.match(x) or GRID_V.match(x) for x in L + Rr): return False
    if pairs and all(pairs):
        for p in pairs:
            if [a.lower() for a, _ in p] != ll or any(b.lower() not in rl for _, b in p): return False
    return True

PAIRISH = re.compile(r'^[a-fA-F]\s*[-–−]\s*\w+(?:\s*,\s*[a-fA-F]\s*[-–−]?\s*\w+){2,}$')
def suspicious(stem, opts):
    """Signs that neighbouring questions or list rows were merged into this one."""
    V = [re.sub(r'\s+', ' ', v or '').strip() for v in opts.values()]
    if not V: return False
    for v in V:
        if re.search(r'(?i)\bp\.\s?t\.\s?o\b|\bPTO\b|select the correct|choose the correct|codes? given|[A-Z]{2,}/[A-Z]+/', v): return True
        if re.match(r'^\(?[a-f]\)?[.)]\s*\S+.*\s\(?(?:[1-8]|[ivx]{1,4})\)?[.)]?\s', v) and len(V) == 4: return True
        if len(re.findall(r'(?:^|\s|\))[a-fA-F]\s*[-–−]\s*\w', v)) > 6 or len(re.findall(r'\ba b c d\b', v)) > 1: return True
    kinds = [bool(PAIRISH.match(v) or GRID.match(v)) for v in V]
    if any(kinds) and not all(kinds): return True
    if any(re.match(r'^(?:[a-fA-F]\s+){1,5}(?:\d\s*){2,}$', v) and not GRID.match(v) for v in V): return True
    if re.search(r'\n\s*\d{1,3}\.\s+[A-Z]', stem) and re.search(r'(?i)\n\s*\d{1,3}\.\s+(?:which|what|who|match|consider|list|the|in|choose|select|find)', stem):
        # a numbered line that reads like a new question rather than a statement
        if len(re.findall(r'\(A\)|\bA\)', stem)) or len(re.findall(r'(?i)select the correct|choose the correct', stem)) > 1: return True
    st1 = re.sub(r'\s+', ' ', stem)
    if len(re.findall(r'(?i)(?:select|choose|mark) the correct', st1)) > 1 or len(re.findall(r'(?i)codes given below', st1)) > 1: return True
    return False

def labels_present(stem, opts):
    """Statement labels used in the options (I-IV, 1-6, (i)-(iv)) must appear as labels in the stem."""
    txt = ' '.join(opts.values())
    if re.search(r'[a-fA-F]\s*-\s*\w', txt) and 'List-I' in stem: return True  # pairs: checked by match_valid
    if not re.search(r'(?i)statement|following|pairs|given above|codes|consider|listed', stem): return True
    want = set(re.findall(r'(?<![A-Za-z])(I{1,3}|IV|VI?)(?![A-Za-z])', txt)) | {f'({x})' for x in re.findall(r'\(([ivx]{1,4})\)', txt)}
    if re.search(r'(?i)statement|following|pairs|given above|codes', stem):
        want |= set(re.findall(r'(?<![\d.])([1-6])(?![\d.%])', txt)) if re.search(r'(?i)\b(only|and|both|all|neither)\b', txt) else set()
    for w in want:
        if w.startswith('('):
            if w not in stem and w[1:] + ')' not in stem: return False
        elif not re.search(r'(?:^|\n|\s)\(?' + re.escape(w) + r'[.)]\s', stem): return False
    return True

def fix_lists(stem):
    """Move List-II items that OCR glued onto List-I lines back into List-II; drop 'Codes' debris."""
    m = re.search(r'(?s)^(.*?\n)(List-I[^\n]*:)\n(.*?)\n(List-II[^\n]*:)\n(.*?)(\n(?!  ).*)?$', stem)
    if not m: return stem
    pre, h1, L, h2, Rr, post = m[1], m[2], m[3].split('\n'), m[4], m[5].split('\n'), m[6] or ''
    junk = re.compile(r'\s*:?\s*\b(?:c[o0]?p[o0]?s|codes?|cpos|cops)\s*:?\s*$', re.I)
    L = [junk.sub('', x) for x in L]; Rr = [junk.sub('', x) for x in Rr]
    lab = lambda x: (re.match(r'^\s*\(?([1-8]|[IVX]{1,4}|[ivx]{1,4})\)?[.)]', x) or [None, None])[1]
    have = {lab(x) for x in Rr}
    for i, x in enumerate(L):
        g = re.search(r'\s(\(?([1-8]|[IVX]{1,4})\)?[.)]\s*\S.*)$', x)
        if g and g[2] not in have:
            L[i] = x[:g.start()].rstrip(); Rr.append('  ' + g[1].strip()); have.add(g[2])
    key = lambda x: (lambda v: int(v) if v and v.isdigit() else ['i', 'ii', 'iii', 'iv', 'v', 'vi'].index(v.lower()) + 1 if v and v.lower() in ['i', 'ii', 'iii', 'iv', 'v', 'vi'] else 99)(lab(x))
    Rr = sorted(Rr, key=key)
    return pre + h1 + '\n' + '\n'.join(L) + '\n' + h2 + '\n' + '\n'.join(Rr) + post

# ---------- paper ----------
def load(pdf):
    h = hashlib.sha256(open(pdf, 'rb').read()).hexdigest()[:16]
    d = CACHE + h
    if not os.path.isdir(d): return None
    return [json.load(open(f)) | {'n': int(f[-8:-5])} for f in sorted(glob.glob(d + '/p*.json'))]

WM = re.compile(r'(?i)^(?:\s|[a-z]{0,4}cation|educa|edu|for|[a-z]{0,2}ssam|sam|assam|ation|adda ?247|aglasem\.com|lh2epp\w*)+$')
def clean_page(o, wm):
    L = []
    for l in o['lines']:
        t = l[4]
        if wm and WM.match(t): continue
        if wm: t = re.sub(r'(?i)\b(education for assam|education for|for assam)\b', ' ', t)
        t = re.sub(r'(?i)\baglasem\.com\b', ' ', t)
        if re.search(r'[ঀ-৿]', t) and re.search(r'[A-Za-z]{3,}', t):
            t = re.sub(r'[ঀ-৿][ঀ-৿\s।,]*', ' ', t)
        elif re.search(r'[ঀ-৿]', t): continue
        t = re.sub(r'\s+', ' ', t).strip()
        if t: L.append(l[:4] + [t] + l[5:])
    return dict(o, lines=L)

def parse_paper(pdf):
    P = load(pdf)
    if P is None: return None
    wm = sum(len(re.findall(r'(?i)education for assam', l[4])) for o in P for l in o['lines']) > 20
    P = [clean_page(o, wm) for o in P]
    stream = []
    for o in P:
        txt = ' '.join(l[4] for l in o['lines'])
        if len(INSTR.findall(txt)) >= 3: continue
        for ci, col in enumerate(columns(o)):
            for r in group_rows(col, o['n'], ci):
                stream.append(r)
    hs = [r.h for r in stream] or [30]
    H = statistics.median(hs)
    # question-number column per page/col
    blocks = []; cur = None; last = 0
    qx = {}
    for r in stream:
        m = NUM.match(r.text())
        if m: qx.setdefault((r.page, r.col), []).append(r.x0)
    def dense(v):
        need = min(2, len(v))
        return next((x for x in sorted(v) if sum(x - .3 * H <= y <= x + 1.2 * H for y in v) >= need), min(v))
    qx = {k: dense(v) for k, v in qx.items()}
    keep = []
    for r in stream:
        t = r.text()
        if FOOT.match(t.strip()) and not (NUM.match(t) and len(re.findall(r'[A-Za-z]{3,}', NUM.match(t)[2])) >= 3): continue
        keep.append(r)
    cand = []
    for i, r in enumerate(keep):
        m = NUM.match(r.text())
        if m and (len(m[2].strip()) > 1 or re.match(r'^\W{0,2}Q\.?\s*\d{1,3}\W{0,2}$', r.text())) and qx.get((r.page, r.col), 0) - .5 * H <= r.x0 <= qx.get((r.page, r.col), 0) + 1.2 * H and 0 < int(m[1]) <= 250:
            cand.append((i, int(m[1]), m[2]))
    # longest chain of increasing question numbers (small jumps only)
    best = [1] * len(cand); prev = [-1] * len(cand)
    for j in range(len(cand)):
        for k in range(j):
            if cand[k][1] < cand[j][1] <= cand[k][1] + 8 and best[k] + 1 > best[j]:
                best[j] = best[k] + 1; prev[j] = k
    chain = []
    if cand:
        j = max(range(len(cand)), key=lambda j: best[j])
        while j >= 0: chain.append(cand[j]); j = prev[j]
    chain.reverse()
    blocks = []
    for (i, n, t), nx in zip(chain, chain[1:] + [(len(keep), 0, '')]):
        blocks.append([n, [_R(keep[i], t)] + keep[i + 1:nx[0]]])
    out = {}
    nums = [b[0] for b in blocks]
    for bi, (n, rows) in enumerate(blocks):
        stem, O, ok, info = parse_block(rows, H)
        if bi + 1 < len(nums) and nums[bi + 1] != n + 1: ok = False; info['skip'] = True
        if ok and (info.get('match') or info.get('grid')): info['match_ok'] = match_valid(stem, O)
        if ok and any(GRID.match(x.strip()) or GRID_V.match(x.strip()) for x in stem.split('\n')[-3:]): ok = False
        if not ok:
            m = re.match(r'(?s)^(.*?\S)\s*\bAns(?:wer)?\s*[.:-]\s*(.+)$', join_lines([r.text() for r in rows]))
            if m: stem, O, ok, info = m[1], {}, True, {'answer_text': m[2].strip()}
        conf = min(r.conf for r in rows)
        allb = [b for r in rows for b in r.segs]
        cmean = sum(b[5] * len(b[4]) for b in allb) / max(1, sum(len(b[4]) for b in allb))
        cbad = sum(1 for b in allb if b[5] < .6 and len(b[4].strip()) > 3)
        out[n] = dict(q_no=n, question=stem, options=O, ok=ok, conf=conf, cmean=cmean, cbad=cbad, page=rows[0].page, info=info,
                      boxes=[(r.page, r.x0, r.y0, r.x1, r.y1) for r in rows])
    return out, {o['n']: (o['w'], o['h']) for o in P}

if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == '--show':
    e, c, p = sys.argv[2].split('/')
    pdf = glob.glob(f'{DS}exams/{e}/{c}/papers/{p}.pdf')[0]
    Q, _ = parse_paper(pdf)
    want = [int(x) for x in sys.argv[3:]] or sorted(Q)
    for n in want:
        q = Q.get(n)
        if not q: print('MISSING', n); continue
        print(f"--- {n} ok={q['ok']} conf={q['conf']:.2f} {q['info']}\n{q['question']}")
        for k, v in q['options'].items(): print(f'  ({k}) {v}')
    print('parsed', len(Q), 'ok', sum(q['ok'] for q in Q.values()), 'max', max(Q))
