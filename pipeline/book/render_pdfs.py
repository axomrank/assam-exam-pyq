"""Print the online book (site/book/*.html) to PDF with headless Chrome and merge the volumes.

Writes book_pdf/ (git-ignored): one PDF per chapter plus the General, Specialist and
Complete volumes, each with a cover, a back cover, the page mark and the footer from book_style.py. Upload them as assets of a GitHub release; site/book links to
releases/latest/download/<file>.
Needs google-chrome, pdfinfo (poppler-utils), pymupdf and fonttools.
Run: python pipeline/book/render_pdfs.py
"""
import concurrent.futures
import json
import re
import subprocess
import tempfile
from pathlib import Path

import book_style as bs

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / 'site/book'
OUT = ROOT / 'book_pdf'


def pages(pdf):
    m = re.search(r'Pages:\s+(\d+)', subprocess.check_output(['pdfinfo', str(pdf)], text=True))
    return int(m.group(1)) if m else 0


EDITION = 'December 2026 edition'


def finish(name, title, cover, inside, back):
    """cover + pages + back cover, then the page mark and footer"""
    out = OUT / name
    bs.join([(None, cover), *inside, (None, back)], out, f'{title} | AxomRank question bank')
    n = bs.brand(out, (0, pages(out) - 1))
    print(f'{name:45s} {n:5d} pages {out.stat().st_size / 1048576:6.1f} MB', flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    meta = json.loads((BOOK / 'book.json').read_text())['subjects']
    with tempfile.TemporaryDirectory(prefix='axr_book_') as tmp:
        tmp = Path(tmp)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            raw = dict(zip([m['slug'] for m in meta], ex.map(lambda m: bs.print_pdf(BOOK / f"{m['slug']}.html", tmp / f"{m['slug']}-in.pdf"), meta)))
            covers = dict(zip(raw, ex.map(lambda m: bs.sheet(tmp, m['slug'], bs.cover(
                m['subject'], f"Assam Question Bank · Chapter {m['unit']}", f"Previous-year questions from Assam exams, {m['scope'].lower()} papers",
                [(f"{m['count']:,}", 'questions'), (f"{m['answered']:,}", 'with answers'), (len(m['topics']), 'topics' if len(m['topics']) > 1 else 'topic')], EDITION)), meta)))
        back = bs.sheet(tmp, 'back', bs.back())
        for m in meta:
            finish(f"{m['slug']}.pdf", m['subject'], covers[m['slug']], [(m['subject'], raw[m['slug']])], back)
        for name, title, sub, scopes in (
                ('General-Volume', 'General Papers', 'General studies, aptitude, languages and pedagogy, sorted by topic', ('General',)),
                ('Specialist-Volume', 'Specialist Papers', 'Subject papers for departmental and technical posts, sorted by topic', ('Specialist',)),
                ('Complete', 'Complete Book', 'Every past question we hold from Assam recruitment exams, sorted by topic', ('General', 'Specialist'))):
            ms = [m for s in scopes for m in meta if m['scope'] == s]
            c = bs.sheet(tmp, name, bs.cover(title, 'Assam Question Bank', sub, [(f"{sum(m['count'] for m in ms):,}", 'questions'), (f"{sum(m['answered'] for m in ms):,}", 'with answers'), (len(ms), 'subjects')], EDITION))
            finish(f'Assam-PYQ-Question-Bank-{name}.pdf', title, c, [(m['subject'], raw[m['slug']]) for m in ms], back)


if __name__ == '__main__':
    main()
