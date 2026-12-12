"""Print the online book (site/book/*.html) to PDF with headless Chrome and merge the volumes.

Writes book_pdf/ (git-ignored): one PDF per chapter plus the General, Specialist and
Complete volumes. Upload them as assets of a GitHub release; site/book links to
releases/latest/download/<file>.
Needs google-chrome and pdfunite (poppler-utils).
Run: python pipeline/book/render_pdfs.py
"""
import concurrent.futures
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / 'site/book'
OUT = ROOT / 'book_pdf'


def pages(pdf):
    m = re.search(r'Pages:\s+(\d+)', subprocess.check_output(['pdfinfo', str(pdf)], text=True))
    return int(m.group(1)) if m else 0


def render(task):
    html, pdf = task
    prof = tempfile.mkdtemp(prefix='chrome_pdf_')
    try:
        subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox', '--no-pdf-header-footer',
                        '--virtual-time-budget=30000', f'--user-data-dir={prof}', f'--print-to-pdf={pdf}', html.as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return pdf
    finally:
        shutil.rmtree(prof, ignore_errors=True)


def main():
    OUT.mkdir(exist_ok=True)
    meta = json.loads((BOOK / 'book.json').read_text())['subjects']
    tasks = [(BOOK / f"{m['slug']}.html", OUT / f"{m['slug']}.pdf") for m in meta]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for pdf in ex.map(render, tasks):
            print(f'{pdf.name:45s} {pages(pdf):5d} pages {pdf.stat().st_size / 1048576:6.1f} MB', flush=True)
    gen = [str(OUT / f"{m['slug']}.pdf") for m in meta if m['scope'] == 'General']
    spec = [str(OUT / f"{m['slug']}.pdf") for m in meta if m['scope'] == 'Specialist']
    for name, srcs in (('Assam-PYQ-Question-Bank-General-Volume.pdf', gen),
                       ('Assam-PYQ-Question-Bank-Specialist-Volume.pdf', spec),
                       ('Assam-PYQ-Question-Bank-Complete.pdf', gen + spec)):
        subprocess.run(['pdfunite', *srcs, str(OUT / name)], check=True)
        print(f'{name:45s} {pages(OUT / name):5d} pages')


if __name__ == '__main__':
    main()
