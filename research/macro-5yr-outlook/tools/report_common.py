#!/usr/bin/env python3
"""Shared print stylesheet + PDF renderer for the BDCR documents. Lives in the repo so a scratchpad wipe
cannot lose it. render_pdf(html_path, pdf_path, header_text) uses the pre-installed Chromium."""
import asyncio, glob, os
from pathlib import Path

CSS = """
@page { size: Letter; margin: 0; }
:root { --ink:#1b1b1b; --muted:#5c5c5c; --rule:#d9d4c7; --accent:#8a6d1f; --band:#f3efe4; --good:#2f7d4f; --warn:#b8860b; --serious:#c05621; --critical:#9b1c1c; }
* { box-sizing: border-box; }
html, body { margin:0; padding:0; color:var(--ink); font-family: "Helvetica Neue", Arial, sans-serif; font-size:10.2pt; line-height:1.42; background:#fff; }
section { padding: 18mm 18mm 10mm 18mm; page-break-after: always; }
section:last-of-type { page-break-after: auto; }
.cover { min-height: 100vh; display:flex; flex-direction:column; justify-content:space-between; padding:24mm 18mm; background: linear-gradient(180deg,#fbf9f3 0%, #fff 60%); page-break-after: always; }
.cover h1 { font-family: Georgia, "Times New Roman", serif; font-size:34pt; line-height:1.08; margin:8pt 0 12pt; }
.cover .sub { font-size:12.5pt; color:var(--muted); max-width: 150mm; }
.cover .meta { font-size:8.5pt; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); line-height:1.8; border-top:1px solid var(--rule); padding-top:10pt; }
.eyebrow { font-size:8pt; letter-spacing:.14em; text-transform:uppercase; color:var(--accent); border-bottom:1px solid var(--accent); padding-bottom:4pt; margin:0 0 8pt; }
h2 { font-family: Georgia, "Times New Roman", serif; font-size:17pt; line-height:1.2; margin:4pt 0 10pt; }
h3 { font-family: Georgia, serif; font-size:12pt; margin:14pt 0 6pt; }
p { margin:0 0 7pt; }
ul, ol { margin:0 0 8pt 16pt; padding:0; } li { margin-bottom:4pt; }
table { width:100%; border-collapse:collapse; margin:6pt 0 10pt; font-size:8.6pt; page-break-inside:auto; }
thead th { text-align:left; font-size:7.4pt; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); background:var(--band); padding:5pt 6pt; border-bottom:1px solid var(--rule); }
tbody td { padding:5pt 6pt; border-bottom:1px solid var(--rule); vertical-align:top; }
tr { page-break-inside:avoid; }
td.c, th.c { text-align:center; } td.r { text-align:right; }
.kpi { display:grid; grid-template-columns: repeat(4,1fr); gap:8pt; margin:6pt 0 12pt; }
.kpi > div { border:1px solid var(--rule); border-radius:4pt; padding:8pt 10pt; background:#fcfbf7; }
.kpi .l { font-size:7.4pt; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); }
.kpi .v { font-family: Georgia, serif; font-size:19pt; margin:2pt 0; }
.kpi .n { font-size:8pt; color:var(--muted); }
.callout { border-left:3px solid var(--accent); background:#fcfbf7; padding:8pt 10pt; margin:8pt 0 10pt; }
.two { display:grid; grid-template-columns:1fr 1fr; gap:10pt; }
.small { font-size:8.4pt; color:var(--muted); }
.note { font-size:8.2pt; color:var(--muted); }
.toc li { margin-bottom:3pt; }
.chip { display:inline-block; font-size:7.2pt; letter-spacing:.06em; text-transform:uppercase; padding:1pt 5pt; border-radius:3pt; color:#fff; background:#777; white-space:nowrap; }
.chip.s0 { background:var(--good); } .chip.s1 { background:var(--warn); } .chip.s2 { background:var(--serious); } .chip.s3 { background:var(--critical); }
.pb { display:flex; height:16pt; border-radius:3pt; overflow:hidden; font-size:7.5pt; color:#fff; margin:4pt 0; }
.pb > div { display:flex; align-items:center; justify-content:center; }
.ind td:first-child { width:38%; }
.pagebreak { page-break-before: always; }
"""

def find_chrome():
    for pat in ("/opt/pw-browsers/chromium-*/chrome-linux64/chrome", "/opt/pw-browsers/chromium-*/chrome-linux/chrome"):
        hits = sorted(glob.glob(pat))
        if hits: return hits[-1]
    return None

async def _render(html_path, pdf_path, header_text):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        kw = dict(args=["--no-sandbox"]); ch = find_chrome()
        if ch: kw["executable_path"] = ch
        b = await p.chromium.launch(**kw)
        pg = await b.new_page(); await pg.goto(Path(html_path).resolve().as_uri()); await pg.emulate_media(media="print")
        await pg.pdf(path=str(pdf_path), format="Letter", print_background=True, display_header_footer=True,
                     header_template=f'<div style="font-size:7px;color:#888;width:100%;padding:0 18mm;font-family:sans-serif;">{header_text}</div>',
                     footer_template='<div style="font-size:7px;color:#888;width:100%;padding:0 18mm;font-family:sans-serif;text-align:right;">Page <span class="pageNumber"></span> of <span class="totalPages"></span></div>',
                     margin={"top": "16mm", "bottom": "14mm", "left": "0", "right": "0"})
        await b.close()

def render_pdf(html_path, pdf_path, header_text):
    asyncio.run(_render(html_path, pdf_path, header_text))
    return pdf_path
