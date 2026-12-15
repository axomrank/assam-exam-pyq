"""Build the generated pages of pyq.axomrank.com: the hub (site/index.html) and the
original-paper downloads (site/download/index.html).

The PDFs are too large for GitHub Pages (about 1 GB), so download links point at the
files in this repository through raw.githubusercontent.com.
Run: python pipeline/site/build_site.py
"""
import collections
import csv
import json
import sys
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from frame import bar, foot, head  # noqa: E402

RAW = 'https://raw.githubusercontent.com/axomrank/assam-exam-pyq/main/'
SITE = ROOT / 'site'


def family(e):
    if e == 'ADRE': return 'ADRE (Grade III and IV)'
    if e.startswith('APSC-CCE'): return 'APSC Combined Competitive Exam'
    if e.startswith('Assam-Police'): return 'Assam Police'
    if e in ('TET', 'HS-TET', 'TET-cum-Recruitment', 'Secondary-TET', 'DElEd-PET'): return 'Teacher eligibility and D.El.Ed'
    if 'BEd' in e: return 'B.Ed entrance'
    if e.startswith(('DHS', 'DME')): return 'Health (DHS and DME)'
    if e in ('Gauhati-High-Court-JAA', 'Secretariat-JAA', 'APSC-Junior-Administrative-Assistant', 'APSC-Stenographer',
             'APSC-Computer-Operator', 'APSC-Grade-IV'): return 'Clerical and court'
    if e.startswith(('APSC-AEGCL', 'APSC-APDCL', 'APSC-APGCL', 'APDCL')): return 'Power utilities (AEGCL, APDCL, APGCL)'
    if e.startswith(('APSC-AE', 'APSC-JE')): return 'Engineering posts'
    if e.startswith('APSC-'): return 'APSC departmental posts'
    return 'Other state bodies'


FAMILY_ORDER = ['ADRE (Grade III and IV)', 'APSC Combined Competitive Exam', 'Assam Police', 'Teacher eligibility and D.El.Ed',
                'Clerical and court', 'APSC departmental posts', 'Engineering posts', 'Power utilities (AEGCL, APDCL, APGCL)',
                'Health (DHS and DME)', 'B.Ed entrance', 'Other state bodies']


def size(n):
    return f'{n / 1048576:.1f} MB' if n >= 1048576 else f'{max(1, round(n / 1024))} KB'


def nice(s):
    return s.replace('-', ' ').replace('_', ' ')


def collect():
    exams = collections.defaultdict(lambda: collections.defaultdict(lambda: {'papers': [], 'keys': []}))
    for f in sorted((ROOT / 'dataset/exams').glob('*/*/*/*')):
        exam, cycle, kind = f.parts[-4], f.parts[-3], f.parts[-2]
        if kind not in ('papers', 'answer_keys') or not f.is_file():
            continue
        if f.suffix.lower() not in ('.pdf', '.jpg', '.jpeg', '.png', '.html'):
            continue
        rel = f.relative_to(ROOT).as_posix()
        exams[exam][cycle]['papers' if kind == 'papers' else 'keys'].append(
            dict(name=nice(f.stem), url=RAW + quote(rel), size=f.stat().st_size, ext=f.suffix.lower().lstrip('.')))
    return exams


def stats():
    rows = list(csv.DictReader(open(ROOT / 'dataset/catalog.csv')))
    q = sum(int(r['usable'] or 0) for r in rows)
    exams = {r['exam'] for r in rows}
    years = sorted({r['cycle'][:4] for r in rows if r['cycle'][:4].isdigit()})
    return dict(papers=len(rows), questions=q, exams=len(exams), first=years[0], last=years[-1])


def build_download(exams):
    by_fam = collections.defaultdict(list)
    for e in exams:
        by_fam[family(e)].append(e)
    n_files = sum(len(c['papers']) + len(c['keys']) for e in exams.values() for c in e.values())
    total = sum(x['size'] for e in exams.values() for c in e.values() for x in c['papers'] + c['keys'])
    out = [head('Download original Assam exam papers | AxomRank PYQ',
                'Original question booklets and official answer keys of Assam recruitment exams (ADRE, APSC, Assam Police, TET and more) as PDF.',
                'download/', extra='<style>' + DL_CSS + '</style>\n'),
           bar('download'),
           '<main class="axr-main">',
           '<p class="axr-eyebrow">Original papers</p>',
           '<h1 class="axr-display">Download the question booklets</h1>',
           f'<p class="axr-lead">{n_files} files from {len(exams)} exams and posts: the booklets as the examining bodies printed them, '
           f'and their answer keys where one was published. {size(total)} in all. Each page carries a light AxomRank mark and footer; the papers themselves belong to the bodies that set them.</p>',
           '<input class="dl-search" type="search" id="dl-q" placeholder="Search an exam, post or year, e.g. ADRE 2024" aria-label="Search papers">',
           '<p class="axr-small" id="dl-none" hidden>No paper matches. Try fewer words.</p>']
    for fam in FAMILY_ORDER:
        if fam not in by_fam:
            continue
        out.append(f'<section class="dl-fam"><h2 class="axr-h2">{escape(fam)}</h2>')
        for e in sorted(by_fam[fam]):
            out.append(f'<div class="dl-exam" data-k="{escape(nice(e).lower())}"><h3 class="axr-h3">{escape(nice(e))}</h3><div class="dl-cycles">')
            for cyc in sorted(exams[e], reverse=True):
                c = exams[e][cyc]
                items = []
                for x in c['papers']:
                    items.append(f'<li><a href="{x["url"]}" download>{escape(x["name"])}</a> <span class="axr-small">{x["ext"].upper()} · {size(x["size"])}</span></li>')
                for x in c['keys']:
                    items.append(f'<li><a href="{x["url"]}" download>Answer key: {escape(x["name"])}</a> <span class="axr-small">{x["ext"].upper()} · {size(x["size"])}</span></li>')
                if items:
                    out.append(f'<div class="dl-cycle" data-k="{escape(nice(e).lower())} {cyc}"><b>{escape(cyc)}</b><ul>{"".join(items)}</ul></div>')
            out.append('</div></div>')
        out.append('</section>')
    out.append('</main>')
    out.append(foot())
    out.append('<script>' + DL_JS + '</script>\n</body>\n</html>\n')
    d = SITE / 'download'
    d.mkdir(exist_ok=True)
    (d / 'index.html').write_text('\n'.join(out))
    return n_files


DL_CSS = '''
.dl-search{width:100%;max-width:560px;padding:12px 16px;border:2px solid var(--hairline);border-radius:var(--radius-badge);background:var(--surface-raised);color:var(--ink);font:inherit;margin-bottom:8px}
.dl-exam{border-top:1px solid var(--hairline);padding-top:4px}
.dl-exam .axr-h3{margin:16px 0 8px}
.dl-cycles{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr))}
.dl-cycle{background:var(--surface-raised);border:2px solid var(--hairline);border-radius:var(--radius-option);padding:12px 16px}
.dl-cycle b{color:var(--brand-text)}
.dl-cycle ul{margin:6px 0 0;padding-left:18px;font-size:15px;line-height:24px}
.dl-cycle li{overflow-wrap:anywhere}
'''

DL_JS = '''
(function(){var q=document.getElementById('dl-q'),none=document.getElementById('dl-none');
q.addEventListener('input',function(){var w=q.value.toLowerCase().split(/\\s+/).filter(Boolean),any=false;
document.querySelectorAll('.dl-fam').forEach(function(f){var fv=false;
f.querySelectorAll('.dl-exam').forEach(function(e){var ev=false;
e.querySelectorAll('.dl-cycle').forEach(function(c){var k=c.getAttribute('data-k')+' '+c.textContent.toLowerCase();
var v=w.every(function(x){return k.indexOf(x)>=0});c.hidden=!v;ev=ev||v});e.hidden=!ev;fv=fv||ev});f.hidden=!fv;any=any||fv});
none.hidden=any;});})();
'''


def build_hub(st, n_files, book):
    tiles = [
        ('practice/', 'Practice', 'Attempt any paper', f'Take {st["papers"]} papers as timed tests, or practise one topic at a time. Answers and reasons appear as you go.'),
        ('book/', 'Book', 'Question bank by topic', f'Every question arranged subject → topic → subtopic, with answers. Read online or download the PDF volumes.'),
        ('download/', 'Download', 'Original booklets', f'{n_files} question booklets and answer keys, exactly as the examining bodies published them.'),
        ('dashboard/', 'Analysis', 'What is asked most', 'Weightage of every subject and topic by exam and year, with deep dives into History, Geography and Polity.'),
    ]
    t = ''.join(f'<a class="axr-tile" href="{u}"><span class="axr-tile__label">{escape(l)}</span><h2 class="axr-tile__title">{escape(h)}</h2>'
                f'<span>{escape(d)}</span><span class="axr-tile__go">Open →</span></a>' for u, l, h, d in tiles)
    subj = ''
    if book:
        subj = '<h2 class="axr-h2">Subjects in the bank</h2><p class="axr-lead">Each subject opens its chapter of the online book.</p><div class="hub-subj">' + ''.join(
            f'<a href="book/{s["slug"]}.html"><b>{escape(s["subject"])}</b><span>{s["count"]:,} questions</span></a>' for s in book) + '</div>'
    html = [head('Assam exam previous-year questions | AxomRank PYQ',
                 f'{st["questions"]:,} previous-year questions from {st["papers"]} Assam recruitment papers ({st["first"]}–{st["last"]}): practise, read by topic, or download the originals.',
                 '', root='', extra='<style>' + HUB_CSS + '</style>\n'),
            bar('', root=''),
            '<main class="axr-main">',
            '<div class="hub-hero"><div>',
            '<p class="axr-eyebrow">Assam previous-year questions</p>',
            '<h1 class="axr-display">Every Assam exam paper, solved and sorted by topic</h1>',
            f'<p class="axr-lead">ADRE, APSC, Assam Police, TET, Gauhati High Court and {st["exams"] - 5} more exams and posts. '
            'Try first. Then check your reasoning.</p>',
            f'<div class="axr-stats"><div class="axr-stat"><b>{st["questions"]:,}</b><span>questions</span></div>'
            f'<div class="axr-stat"><b>{st["papers"]}</b><span>papers</span></div>'
            f'<div class="axr-stat"><b>{st["exams"]}</b><span>exams and posts</span></div>'
            f'<div class="axr-stat"><b>{st["first"]}–{st["last"]}</b><span>years</span></div></div>',
            '</div><img class="hub-insignia" src="assets/insignia-antique.svg" alt="" width="260" height="182"></div>',
            f'<div class="axr-tiles">{t}</div>',
            subj,
            '<h2 class="axr-h2">How to read the answers</h2>',
            '<p class="axr-lead">Each answer says where it comes from: the official final or provisional key, or a worked solution with its reasoning. '
            'Worked solutions are AxomRank\'s own and are not official keys. Current-affairs questions are answered as at the exam date. '
            'The data is open: <a href="https://github.com/axomrank/assam-exam-pyq">github.com/axomrank/assam-exam-pyq</a>.</p>',
            '</main>', foot(root=''), '</body>\n</html>\n']
    (SITE / 'index.html').write_text('\n'.join(html))


HUB_CSS = '''
.hub-hero{display:grid;grid-template-columns:1fr auto;gap:24px;align-items:center;margin-bottom:32px}
.hub-insignia{width:220px;height:auto}
@media (max-width:720px){.hub-hero{grid-template-columns:1fr}.hub-insignia{display:none}}
.hub-subj{display:grid;gap:8px;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr))}
.hub-subj a{display:flex;justify-content:space-between;gap:8px;padding:12px 16px;border:2px solid var(--hairline);border-radius:var(--radius-option);background:var(--surface-raised);text-decoration:none;color:var(--ink)}
.hub-subj a:hover{border-color:var(--brand-text)}
.hub-subj b{color:var(--brand-text)}
.hub-subj span{color:var(--ink-muted);font-size:14px;white-space:nowrap}
'''


def main():
    exams = collect()
    n = build_download(exams)
    book = []
    bi = SITE / 'book/book.json'
    if bi.exists():
        book = json.loads(bi.read_text())['subjects']
    build_hub(stats(), n, book)
    print('hub and download built:', n, 'files,', len(exams), 'exams')


if __name__ == '__main__':
    main()
