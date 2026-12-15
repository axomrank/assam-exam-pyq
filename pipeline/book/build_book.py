"""Build the online question-bank book (site/book/) from the classified dataset.

One page per subject. Inside, questions follow the curated five-level tree
(topic > subtopic > subsubtopic > microtopic) in the order the tree files give.
Each topic ends with its answers: letter, source and the worked reason.
The same pages print to the PDF volumes (pipeline/book/render_pdfs.py).

Reads  dataset/assam_pyq_all_questions.csv, site/practice/data/papers/*.js,
       pipeline/taxonomy/tree/*.txt
Writes site/book/index.html, site/book/<NN-subject>.html, site/book/book.css, site/book/book.json
Run:   python pipeline/book/build_book.py
"""
import collections
import csv
import json
import re
import sys
from html import escape
from pathlib import Path

from book_style import maths_text

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'pipeline/site'))
sys.path.insert(0, str(ROOT / 'pipeline/taxonomy'))
from frame import bar, foot, head  # noqa: E402
from classify_tree import load_tree  # noqa: E402
import qformat  # noqa: E402

OUT = ROOT / 'site/book'
RELEASE = 'https://github.com/axomrank/assam-exam-pyq/releases/latest/download/'
csv.field_size_limit(10**9)
SRC = {'official_final_key': ('Official final key', 'of'), 'official_provisional_key': ('Official provisional key', 'op'),
       'worked_solution': ('Worked solution', 'ws'), 'editorial_solution': ('Editorial revision', 'ed'),
       'ai_answer': ('Worked solution (AI)', 'ai'), 'third_party': ('Third-party key', 'tp')}
LEVELS = ('topic', 'subtopic', 'subsubtopic', 'microtopic')


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


KEEP = re.compile(r'^\s*(?:[ivxIVX]{1,4}[.)]|\([ivxIVX0-9a-dA-D]{1,4}\)|[0-9]{1,2}[.)]|[A-Za-z][.)]|List\s*[-–]?\s*[I12]+|'
                  r'Statement\s+[I12]+|Assertion|Reason|Codes?\s*:|Select\s+the\s+correct)', re.I)


def fmt(s):
    """Join soft line breaks from narrow PDF columns but keep list and statement lines."""
    out = []
    for line in (s or '').strip().splitlines():
        t = line.strip()
        if not t:
            continue
        if not out or KEEP.match(t):
            out.append(t)
        else:
            out[-1] += ' ' + t
    return maths_text('<br>'.join(escape(x) for x in out))


def paper_id(r):
    return re.sub(r'[^A-Za-z0-9-]+', '-', f"{r['exam']}-{r['cycle']}-{r['paper']}")


def load_explanations():
    """Worked reasons ('x') from the practice data, keyed by (paper id, question key)."""
    ex = {}
    for f in (ROOT / 'site/practice/data/papers').glob('*.js'):
        if f.name.startswith('T-'):
            continue
        s = f.read_text()
        m = re.match(r'PYQ_PAPER\("([^"]+)",(.*)\);?\s*$', s, re.S)
        if not m:
            continue
        for q in json.loads(m.group(2))['questions']:
            if q.get('x'):
                ex[(m.group(1), str(q.get('k')))] = q['x']
    return ex


def tree_order():
    """Position of every label path in the curated tree, so chapters follow the syllabus."""
    subjects, scope = load_tree()
    order = {}

    def walk(n, path):
        for i, c in enumerate(n.children):
            p = path + (c.label,)
            order[p] = i
            walk(c, p)
    for s, n in subjects.items():
        walk(n, (s,))
    return order, scope, list(subjects)


def key_for(order, r):
    k = []
    p = (r['subject'],)
    for lv in LEVELS:
        lab = r[lv]
        p = p + (lab,)
        k.append(order.get(p, 900 if lab in ('General', '') else 800))
    yr = int(r['cycle'][:4]) if r['cycle'][:4].isdigit() else 0
    return k + [-yr, r['exam'], int(r['q_no']) if r['q_no'].isdigit() else 0]


def show_image(r):
    imgs = [p.strip() for p in (r.get('images') or '').replace('|', ',').split(',') if p.strip()]
    if not imgs:
        return [], False
    opts_ok = all((r.get(k) or '').strip() for k in ('option_a', 'option_b', 'option_c', 'option_d'))
    fl = {x for x in (r.get('flags') or '').split('|') if x}
    scan_bad = r.get('text_source') == 'ocr' and bool(fl - {'layout', 'math'})
    show = r.get('has_visual') == '1' or not opts_ok or scan_bad
    hide_text = r.get('text_source') == 'ocr' and (scan_bad or not opts_ok)
    return (imgs if show else []), (hide_text if show else False)


def img_src(p):
    rel = p[len('images/'):] if p.startswith('images/') else p
    return '../practice/img/' + rel


def question_html(n, r, ex):
    imgs, hide = show_image(r)
    meta = f"{r['exam'].replace('-', ' ')} {r['cycle']} · {r['paper_title'] or r['paper']} · Q{r['q_no']}"
    h = [f'<div class="bq" id="q{n}"><div class="bq-h"><b>{n}.</b><span>{escape(meta)}</span></div>']
    if r['question'].strip() and not hide:
        h.append(layout_html(r))
    for p in imgs:
        h.append(f'<img class="bq-img" src="{escape(img_src(p))}" alt="Question {n} as printed" loading="lazy">')
    if not hide:
        opts = [(l, (r.get('option_' + l.lower()) or '').strip()) for l in 'ABCD']
        opts = [(l, v) for l, v in opts if v]
        if opts:
            two = all(len(v) <= 40 and '\n' not in v for _, v in opts)
            opts = [(l, qformat.code_option(v)) for l, v in opts]
            h.append(f'<ol class="bq-o{" two" if two else ""}">' + ''.join(f'<li><i>{l}</i>{fmt(v)}</li>' for l, v in opts) + '</ol>')
    h.append('</div>')
    return ''.join(h)


STRUCTURED = {'match', 'assertion_reason', 'pairs', 'statements', 'sequence'}


def layout_html(r):
    """Match as a two-column table, statements as a list, assertion and reason as two blocks."""
    kind = r.get('qtype') or qformat.qtype(r)
    st = qformat.parse(r, kind) if kind in STRUCTURED else None
    if not st:
        return f'<div class="bq-t">{fmt(r["question"])}</div>'
    e = escape
    out = [f'<div class="bq-t"><span class="bq-type">{e(qformat.LABEL[kind])}</span> {e(st["stem"])}</div>' if st.get('stem')
           else f'<div class="bq-t"><span class="bq-type">{e(qformat.LABEL[kind])}</span></div>']
    if st['t'] == 'match':
        rows = ''.join(
            '<tr><td>' + (f'<b>{e(L[0])}.</b> {e(L[1])}' if L else '') + '</td><td>' + (f'<b>{e(R[0])}.</b> {e(R[1])}' if R else '') + '</td></tr>'
            for L, R in ((st['l'][i] if i < len(st['l']) else None, st['r'][i] if i < len(st['r']) else None)
                         for i in range(max(len(st['l']), len(st['r'])))))
        out.append(f'<table class="bq-mt"><thead><tr><th>{e(st["h"][0])}</th><th>{e(st["h"][1])}</th></tr></thead><tbody>{rows}</tbody></table>')
    elif st['t'] == 'pairs':
        out.append('<table class="bq-mt pairs"><tbody>' + ''.join(
            f'<tr><td class="n">{i}.</td><td>{e(a)}</td><td>{e(b)}</td></tr>' for i, (a, b) in enumerate(st['items'], 1)) + '</tbody></table>')
    elif st['t'] == 'list':
        out.append('<ul class="bq-st">' + ''.join(f'<li><b>{e(l)}.</b> <span>{e(t)}</span></li>' for l, t in st['items']) + '</ul>')
    elif st['t'] == 'ar':
        out.append(f'<div class="bq-ar"><p><b>Assertion (A):</b> {e(st["a"])}</p><p><b>Reason (R):</b> {e(st["r"])}</p></div>')
    if st.get('ask'):
        out.append(f'<div class="bq-t bq-ask">{e(st["ask"])}</div>')
    return ''.join(out)


def answers_html(items, ex):
    rows = []
    for n, r in items:
        a = (r['answer'] or '').strip() or (r['answer_text'] or '').strip() or '—'
        label, code = SRC.get(r['answer_source'], (r['answer_source'] or 'No key', 'na'))
        why = ex.get((paper_id(r), str(int(r['q_no'])) if r['q_no'].isdigit() else r['q_no']), '')
        rows.append(f'<li><b>{n}.</b> <span class="ans">{escape(a)}</span> <abbr class="src src-{code}" title="{escape(label)}">{code.upper()}</abbr>'
                    + (f' <span class="why">{maths_text(escape(why), True)}</span>' if why else '') + '</li>')
    return '<details class="bk-ans" open><summary>Answers</summary><ol class="ans-list">' + ''.join(rows) + '</ol></details>'


def build():
    rows = [r for r in csv.DictReader(open(ROOT / 'dataset/assam_pyq_all_questions.csv')) if r['status'] == 'classified']
    order, scope, subj_order = tree_order()
    ex = load_explanations()
    by = collections.defaultdict(list)
    for r in rows:
        by[r['subject']].append(r)
    subjects = sorted(by, key=lambda s: (scope.get(s, 'Specialist') != 'General', -len(by[s])))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'book.css').write_text(BOOK_CSS)
    meta = []
    for i, s in enumerate(subjects, 1):
        qs = sorted(by[s], key=lambda r: key_for(order, r))
        slug = f'{i:02d}-{slugify(s)}'
        meta.append(write_subject(i, s, slug, scope.get(s, 'Specialist'), qs, ex))
    write_index(meta, len(rows))
    (OUT / 'book.json').write_text(json.dumps({'subjects': meta}, ensure_ascii=False, indent=1))
    for f in OUT.glob('*.html'):   # drop pages of subjects that no longer exist
        if f.name != 'index.html' and f.stem not in {m['slug'] for m in meta}:
            f.unlink()
    print('book:', len(meta), 'subjects,', len(rows), 'questions')


def write_subject(unit, subject, slug, scope, qs, ex):
    # counts per node for headings and the chapter contents
    cnt = collections.Counter()
    for r in qs:
        p = ()
        for lv in LEVELS:
            p += (r[lv],)
            cnt[p] += 1
    toc = collections.OrderedDict()
    for r in qs:
        toc.setdefault(r['topic'], collections.OrderedDict()).setdefault(r['subtopic'], 0)
        toc[r['topic']][r['subtopic']] += 1
    answered = sum(1 for r in qs if (r['answer'] or r['answer_text']).strip())
    body = []
    toc_html = ['<nav class="bk-toc" aria-label="Chapter contents"><ol>']
    for ti, (t, sts) in enumerate(toc.items(), 1):
        toc_html.append(f'<li><a href="#t{ti}">{escape(t)}</a> <span>{cnt[(t,)]}</span><ol>')
        for si, (st, n) in enumerate(sts.items(), 1):
            toc_html.append(f'<li><a href="#t{ti}-{si}">{escape(st)}</a> <span>{n}</span></li>')
        toc_html.append('</ol></li>')
    toc_html.append('</ol></nav>')

    prev = [None] * 4
    num = [0] * 4
    n = 0
    pending = []
    for r in qs:
        path = [r[lv] for lv in LEVELS]
        for lvl in range(4):
            if path[:lvl + 1] != prev[:lvl + 1]:
                if lvl == 0 and pending:
                    body.append(answers_html(pending, ex))
                    pending = []
                num[lvl] += 1
                for k in range(lvl + 1, 4):
                    num[k] = 0
                    prev[k] = None
                prev[lvl] = path[lvl]
                lab = path[lvl]
                if lvl >= 2 and lab in ('', ):
                    continue
                if lvl >= 2 and lab == 'General' and not any(path[lvl + 1:]):
                    lab = 'Other questions'
                elif lab == 'General':
                    lab = 'Other questions'
                c = cnt[tuple(path[:lvl + 1])]
                if lvl == 0:
                    if body:
                        body.append('</section>')
                    body.append(f'<section class="bk-topic"><h2 id="t{num[0]}"><span>{unit}.{num[0]}</span> {escape(lab)} <em>{c}</em></h2>')
                elif lvl == 1:
                    body.append(f'<h3 id="t{num[0]}-{num[1]}"><span>{unit}.{num[0]}.{num[1]}</span> {escape(lab)} <em>{c}</em></h3>')
                elif lvl == 2:
                    body.append(f'<h4>{escape(lab)} <em>{c}</em></h4>')
                else:
                    body.append(f'<h5>{escape(lab)} <em>{c}</em></h5>')
        n += 1
        ctx = (r.get('context') or '').strip()
        if ctx and (not pending or (pending[-1][1].get('context') or '').strip() != ctx):
            body.append(f'<div class="bq-ctx">{fmt(ctx)}</div>')
        body.append(question_html(n, r, ex))
        pending.append((n, r))
    if pending:
        body.append(answers_html(pending, ex))
    body.append('</section>')

    title = f'{subject} previous-year questions'
    page = [head(f'{title} | AxomRank PYQ book',
                 f'{len(qs):,} {subject} questions from Assam recruitment exams, arranged by topic with answers.',
                 f'book/{slug}.html', extra='<link rel="stylesheet" href="book.css">\n' + KATEX),
            bar('book'),
            '<main class="axr-main bk">',
            f'<p class="axr-eyebrow"><a href="./">Question bank</a> · Chapter {unit} · {escape(scope)} papers</p>',
            f'<h1 class="axr-display">{escape(subject)}</h1>',
            f'<p class="axr-lead">{len(qs):,} questions, {answered:,} with answers. Arranged topic → subtopic → subsubtopic → microtopic. '
            'Answers and reasons follow each topic.</p>',
            f'<p class="bk-tools"><a class="axr-btn" href="{RELEASE}{slug}.pdf" download>Download this chapter (PDF)</a> '
            '<a class="axr-btn axr-btn--ghost" href="../practice/#/t">Practise by topic</a></p>',
            ''.join(toc_html), ''.join(body), '</main>', foot(), '</body>\n</html>\n']
    (OUT / f'{slug}.html').write_text('\n'.join(page))
    return {'unit': unit, 'subject': subject, 'slug': slug, 'scope': scope, 'count': len(qs), 'answered': answered,
            'topics': [{'name': t, 'count': cnt[(t,)], 'subtopics': [{'name': st, 'count': c} for st, c in sts.items()]} for t, sts in toc.items()]}


def write_index(meta, total):
    vols = [('Assam-PYQ-Question-Bank-General-Volume.pdf', 'General papers volume', 'General studies, aptitude, languages and pedagogy'),
            ('Assam-PYQ-Question-Bank-Specialist-Volume.pdf', 'Specialist papers volume', 'Subject papers for departmental and technical posts'),
            ('Assam-PYQ-Question-Bank-Complete.pdf', 'Complete book', 'Both volumes in one file')]
    v = ''.join(f'<a class="axr-tile" href="{RELEASE}{f}" download><span class="axr-tile__label">PDF</span>'
                f'<h3 class="axr-tile__title">{escape(t)}</h3><span>{escape(d)}</span><span class="axr-tile__go">Download →</span></a>' for f, t, d in vols)
    parts = []
    for sc in ('General', 'Specialist'):
        ms = [m for m in meta if m['scope'] == sc]
        if not ms:
            continue
        parts.append(f'<h2 class="axr-h2">{sc} papers</h2><div class="bk-chapters">')
        for m in ms:
            tops = ''.join(f'<li>{escape(t["name"])} <span>{t["count"]}</span></li>' for t in m['topics'])
            parts.append(f'<details class="bk-ch"><summary><a href="{m["slug"]}.html"><span>{m["unit"]}</span> {escape(m["subject"])}</a>'
                         f'<em>{m["count"]:,} questions</em></summary><ol>{tops}</ol></details>')
        parts.append('</div>')
    page = [head('Assam PYQ question bank by topic | AxomRank PYQ',
                 f'{total:,} previous-year questions of Assam recruitment exams arranged by subject and topic, with answers. Read online or download the PDF.',
                 'book/', extra='<link rel="stylesheet" href="book.css">\n'),
            bar('book'), '<main class="axr-main">',
            '<p class="axr-eyebrow">Question bank</p>',
            '<h1 class="axr-display">The Assam PYQ book</h1>',
            f'<p class="axr-lead">{total:,} questions from every paper we hold, sorted into {len(meta)} subjects and a five-level topic tree, '
            'so you can read everything ever asked on one topic in one place. Each topic ends with its answers and their sources.</p>',
            f'<div class="axr-tiles">{v}</div>', ''.join(parts), '</main>', foot(), '</body>\n</html>\n']
    (OUT / 'index.html').write_text('\n'.join(page))


# formulas are stored as LaTeX between \( and \); KaTeX renders them on screen and in print
KATEX = ('<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">\n'
         '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>\n'
         '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" '
         'onload="renderMathInElement(document.body,{delimiters:[{left:\'\\\\(\',right:\'\\\\)\',display:false},'
         '{left:\'\\\\[\',right:\'\\\\]\',display:true}],throwOnError:false})"></script>\n')

BOOK_CSS = '''/* AxomRank PYQ book: screen and print */
.bk sup{font-size:.7em;line-height:0}
.bk-tools{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 24px}
.bk-toc{background:var(--surface-raised);border:2px solid var(--hairline);border-radius:var(--radius-card);padding:16px 24px;margin:0 0 32px;font-size:15px;line-height:24px}
.bk-toc>ol{columns:2 320px;column-gap:32px;margin:0;padding-left:20px}
.bk-toc>ol>li{break-inside:avoid;margin-bottom:8px;font-weight:700}
.bk-toc ol ol{font-weight:400;padding-left:16px;list-style:none}
.bk-toc span{color:var(--ink-muted);font-size:13px;font-weight:400}
.bk h2{font:700 28px/36px var(--font-sans);color:var(--brand-text);margin:48px 0 8px;padding-top:16px;border-top:2px solid var(--brand-fill)}
.bk h3{font:700 22px/30px var(--font-sans);color:var(--brand-text);margin:32px 0 8px}
.bk h4{font:700 18px/26px var(--font-sans);margin:24px 0 8px}
.bk h5{font:700 13px/18px var(--font-sans);letter-spacing:.06em;text-transform:uppercase;color:var(--ink-muted);margin:20px 0 8px}
.bk h2 span,.bk h3 span{color:var(--ink-muted);font-weight:400;margin-right:4px}
.bk em{font-style:normal;font-weight:400;font-size:13px;color:var(--ink-muted);margin-left:6px}
.bq{padding:12px 0;border-bottom:1px solid var(--hairline);break-inside:avoid}
.bq-h{display:flex;gap:8px;align-items:baseline;font-size:13px;color:var(--ink-muted)}
.bq-h b{color:var(--brand-text);font-size:16px}
.bq-t{margin:4px 0 8px;overflow-wrap:anywhere}
.bq-o{list-style:none;margin:0;padding:0;display:grid;gap:4px 24px}
.bq-o.two{grid-template-columns:repeat(2,minmax(0,1fr))}
.bq-o li{display:flex;gap:8px;overflow-wrap:anywhere}
.bq-o i{font-style:normal;font-weight:700;color:var(--brand-text);flex:0 0 auto}
.bq-img{display:block;max-width:100%;height:auto;background:#fff;border:1px solid var(--hairline);border-radius:12px;margin:8px 0}
.bq-ctx{background:var(--surface-raised);border-left:4px solid var(--accent);padding:12px 16px;margin:16px 0 4px;font-size:15px;border-radius:0 12px 12px 0}
.bk-ans{margin:16px 0 8px;background:var(--surface-raised);border:2px solid var(--hairline);border-radius:var(--radius-option);padding:12px 16px}
.bk-ans summary{font-weight:700;color:var(--brand-text);cursor:pointer}
.ans-list{list-style:none;margin:8px 0 0;padding:0;font-size:14px;line-height:21px;display:grid;gap:4px}
.ans-list .ans{font-weight:700;color:var(--success)}
.src{font:700 10px/16px var(--font-sans);text-decoration:none;border:1px solid var(--hairline);border-radius:8px;padding:0 5px;color:var(--ink-muted)}
.src-of,.src-op{color:var(--success);border-color:currentColor}
.why{color:var(--ink-muted)}
.bk-chapters{display:grid;gap:8px}
.bk-ch{background:var(--surface-raised);border:2px solid var(--hairline);border-radius:var(--radius-option);padding:12px 16px}
.bk-ch summary{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:baseline;cursor:pointer}
.bk-ch summary a{font-weight:700;font-size:18px;text-decoration:none}
.bk-ch summary a span{color:var(--ink-muted);font-weight:400;margin-right:6px}
.bk-ch summary em{font-style:normal;color:var(--ink-muted);font-size:14px}
.bk-ch ol{columns:2 260px;margin:8px 0 0;font-size:15px}
.bk-ch ol span{color:var(--ink-muted);font-size:13px}
.bq-type{display:inline-block;margin-right:6px;padding:0 8px;border:1px solid var(--hairline);border-radius:var(--radius-badge);color:var(--brand-text);font:700 11px/18px var(--font-sans);letter-spacing:.04em;text-transform:uppercase;vertical-align:1px}
.bq-mt{width:100%;border-collapse:collapse;margin:4px 0 8px;font-size:15px;break-inside:avoid}
.bq-mt th{text-align:left;padding:6px 10px;background:var(--brand-fill);color:var(--on-brand);font-size:13px}
.bq-mt td{padding:6px 10px;border:1px solid var(--hairline);vertical-align:top;width:50%;overflow-wrap:anywhere}
.bq-mt.pairs td{width:auto}.bq-mt td.n{width:2.5em}
.bq-mt b,.bq-st b,.bq-ar b{color:var(--brand-text)}
.bq-st{list-style:none;margin:4px 0 8px;padding:0;display:grid;gap:4px}
.bq-st li{display:flex;gap:8px;padding-left:4px;border-left:3px solid var(--accent);padding:2px 0 2px 10px}
.bq-st li b{flex:0 0 auto;min-width:1.8em}
.bq-ar p{margin:4px 0;padding-left:10px;border-left:3px solid var(--accent)}
.bq-ask{margin-top:6px}
@media print{.bq-mt th{background:#eee;color:#000}}
@media (max-width:560px){.bq-o.two{grid-template-columns:1fr}}
@media print{
 @page{size:A4;margin:14mm 14mm 18mm}
 :root{--surface:#fff;--surface-raised:#fff}
 body{font-size:11pt;line-height:1.45}
 .axr-bar,.axr-foot,.bk-tools{display:none}
 .axr-main{padding:0;max-width:none}
 .bk h2{break-before:page;border-top:0}
 .bk-topic:first-of-type h2{break-before:auto}
 .bk-ans{break-inside:auto}
 .bk-ans summary{list-style:none}
 a{color:inherit;text-decoration:none}
}
'''

if __name__ == '__main__':
    build()
