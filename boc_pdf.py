"""PDF hashing, text extraction with per-page OCR fallback, and text cleanup.

Nutley PDFs are frequently *mixed*: a minutes transcript can have 40 scanned
pages followed by 30 pages with a text layer. OCR is therefore decided page by
page, not per file.

Page numbers everywhere in this project are 1-based **physical PDF pages**, so a
reader can open the PDF and jump straight to the cited page.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pdfplumber

from boc_config import get_settings
from boc_models import DocumentMeta, ExtractedDocument, PageText

log = logging.getLogger(__name__)

# One Tesseract thread per process; parallelism comes from our own pool.
os.environ.setdefault("OMP_THREAD_LIMIT", "1")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def ocr_available() -> bool:
    return shutil.which("tesseract") is not None and shutil.which("pdftoppm") is not None


def _ocr_page(path: Path, page_number: int, dpi: int) -> str:
    import pytesseract
    from pdf2image import convert_from_path

    images = convert_from_path(
        str(path), dpi=dpi, first_page=page_number, last_page=page_number, grayscale=True
    )
    if not images:
        return ""
    # psm 6 = assume a uniform block of text; works well for transcripts and resolutions.
    return pytesseract.image_to_string(images[0], config="--psm 6")


def squeezed_chars(chars: list[dict], min_advance: float = 0.6) -> set[tuple]:
    """Characters a corrupted OCR text layer slipped between two real ones.

    Some 2008-2012 transcripts carry an Acrobat OCR layer with stray letters ('Ayee.',
    '$2,a760,a719.a33', 'COCCaHIOLA'). A stray glyph is followed by the next glyph after much
    less than its own width ('e' 9.3pt wide, '.' starts 3.0pt later); real type, monospace or
    proportional, advances about one glyph width. Returns keys of the characters to drop."""
    rows: dict[int, list[dict]] = {}
    for c in chars:
        if c.get("upright", True):
            rows.setdefault(round(c["top"] / 3), []).append(c)
    drop: set[tuple] = set()
    for row in rows.values():
        row.sort(key=lambda c: c["x0"])
        for a, b in zip(row, row[1:]):
            w = a["x1"] - a["x0"]
            if w > 1 and a["text"].strip() and abs(a["top"] - b["top"]) < 3 and (b["x0"] - a["x0"]) / w < min_advance:
                drop.add((a["x0"], a["top"], a["text"]))
    return drop


def page_text(page) -> tuple[str, int]:
    """Text of one pdfplumber page with squeezed stray characters removed; returns (text, dropped)."""
    drop = squeezed_chars(page.chars)
    if drop:
        page = page.filter(lambda o: o.get("object_type") != "char"
                           or (o["x0"], o["top"], o["text"]) not in drop)
    return page.extract_text() or "", len(drop)


def extract_pages(path: Path) -> list[PageText]:
    """Extract raw text for every page, OCR'ing pages without a usable text layer."""
    s = get_settings()
    pages: list[PageText] = []
    dropped = 0
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text, n = page_text(page)
            dropped += n
            pages.append(PageText(page_number=i, text=text))
    if dropped:
        log.info("%s: removed %d stray characters from a corrupted text layer", path.name, dropped)

    needs_ocr = [p.page_number for p in pages if len(p.text.strip()) < s.ocr_min_chars]
    if needs_ocr:
        if not ocr_available():
            log.warning("%s: %d pages need OCR but tesseract is not installed", path.name, len(needs_ocr))
        else:
            log.info("%s: OCR on %d/%d pages", path.name, len(needs_ocr), len(pages))
            workers = s.ocr_workers or max(1, (os.cpu_count() or 2))
            with ThreadPoolExecutor(max_workers=workers) as pool:
                results = pool.map(lambda n: (n, _ocr_page(path, n, s.ocr_dpi)), needs_ocr)
                for n, text in results:
                    pages[n - 1] = PageText(page_number=n, text=text, ocr=True)
    return pages


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

_FOOTER_PATTERNS = [
    re.compile(r"^\s*Rizman\s+Rappaport.*$", re.I),
    re.compile(r"^\s*[\"“”']*\s*When every word counts\s*[\"“”']*\s*$", re.I),
    re.compile(r"^\s*Min-U-Script.*$", re.I),
    re.compile(r"^\s*Page\s*\|?\s*\d+\s*$", re.I),                 # 'Page 12' / 'Page | 3'
    re.compile(r"^.*\bVeritext\b.*$", re.I),                          # court-reporter firm footers
    re.compile(r"^.*Doerner\s*&\s*Goldberg.*$", re.I),
    re.compile(r"^\s*\(?\d{3}\)?[-. ]\d{3}-\d{4}(\s+\(?\d{3}\)?[-. ]\d{3}-\d{4})?\s*$"),  # phone-number footers
    re.compile(r"^\s*Job No\.?.*$", re.I),
    re.compile(r"^\s*(Comment|ed|Commented)\s*$"),                   # PDF annotation stamp text
]
_TRANSCRIPT_LINE_NO = re.compile(r"^\s*([1-9]|1\d|2[0-5])\s{1,}(?=\S)")
_LONE_NUMBER = re.compile(r"^\s*\d{1,3}\s*$")
_BLANK_NUMBERED = re.compile(r"^\s*([1-9]|1\d|2[0-5])\s*$")


def page_is_transcript(text: str) -> bool:
    """Court-reporter pages number their lines 1..25."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 8:
        return False
    numbered = sum(1 for ln in lines if _TRANSCRIPT_LINE_NO.match(ln) or _BLANK_NUMBERED.match(ln))
    return numbered / len(lines) > 0.5


def is_transcript(raw_pages: list[PageText]) -> bool:
    """A document is a transcript if at least 30% of its pages are numbered transcript pages
    (some files start with typed workshop minutes and then the transcript), or if it opens with a run of
    at least five transcript pages: a court reporter's transcript followed by many filed attachments
    (reports, certified resolutions), as in the 2011-2016 minutes packets."""
    pages = [p for p in raw_pages if p.text.strip()]
    if not pages:
        return False
    flags = [page_is_transcript(p.text) for p in pages]
    if sum(flags) / len(flags) >= 0.3:
        return True
    start = next((i for i, f in enumerate(flags[:4]) if f), None)
    if start is None:
        return False
    run, gap = 0, 0
    for f in flags[start:]:              # a single odd page (an exhibit, a garbled page) does not end the run
        if f:
            run, gap = run + 1, 0
        else:
            gap += 1
            if gap > 1:
                break
    return run >= 5


def normalize_chars(text: str) -> str:
    return (
        text.replace("\u2019", "'").replace("\u2018", "'")
        .replace("\u201c", '"').replace("\u201d", '"')
        .replace("\u2013", "-").replace("\u2014", "--")
        .replace("\u00a0", " ").replace("\ufb01", "fi").replace("\ufb02", "fl")
    )


_MONEY_SPACED = re.compile(r"\$\s?\d{1,3}(?:(?:\s?[,.]\s?|\s)\d{1,3})+")
_MONEY_OK = re.compile(r"^\$\d{1,3}(?:,\d{3})*(?:\.\d{2})?$")


def fix_money_spacing(text: str) -> str:
    """'$2, 760, 719. 33' -> '$2,760,719.33' (text layers split amounts). Only rejoined when
    the result is a well-formed dollar amount, so '$500 25 years' is left alone."""
    def join(m: re.Match) -> str:
        raw = m.group(0)
        if not re.search(r"\d\s*[,.]\s*\d", raw):
            return raw            # digits separated only by spaces: not provably one amount
        j = re.sub(r"\s+", "", raw)
        return j if _MONEY_OK.match(j) else raw
    return _MONEY_SPACED.sub(join, text)


def clean_page_text(text: str, transcript: bool) -> str:
    """Remove footers/page furniture; for transcript pages also strip the 1-25 line numbers.
    `transcript` enables per-page detection; a page is only de-numbered if it looks numbered."""
    numbered = transcript and page_is_transcript(text)
    out: list[str] = []
    for line in normalize_chars(text).splitlines():
        if numbered:
            if _LONE_NUMBER.match(line):  # transcript page number
                continue
            line = _TRANSCRIPT_LINE_NO.sub("", line, count=1)
        if any(p.match(line) for p in _FOOTER_PATTERNS):
            continue
        line = re.sub(r"[ \t]+", " ", line).strip()
        if line:
            out.append(line)
    return fix_money_spacing("\n".join(out))


_SPEAKER_LIKE = re.compile(r"^[A-Z][A-Z .'-]{1,40}:")


def _norm_line(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip().lower())


def running_lines(texts: list[str], edge: int = 2, min_pages: int = 4, min_frac: float = 0.4) -> set[str]:
    """Lines repeated at the top or bottom of many pages (court-reporter running headers and
    footers such as 'Township of Nutley Public Meeting 1/20/09' or 'Florham Park, NJ --
    Shrewsbury, NJ (973) 740-1100'). Compared exactly (case/space-insensitive). A header that heads
    only part of a bundled file (a continued meeting's own transcript) is kept: it dates that part
    (see boc_votes.session_bounds) and the transcript parser skips it."""
    counts: dict[str, int] = {}
    pages = [t for t in texts if t.strip()]
    for t in pages:
        lines = [ln for ln in t.splitlines() if ln.strip()]
        for k in {_norm_line(ln) for ln in lines[:edge] + lines[-edge:]}:
            counts[k] = counts.get(k, 0) + 1
    return {k for k, c in counts.items()
            if len(k) > 3 and c >= min_pages and c / max(len(pages), 1) >= min_frac and not _SPEAKER_LIKE.match(k.upper())}


def strip_running_lines(texts: list[str]) -> list[str]:
    """Remove running headers/footers from every page of one document (minutes only: other
    record types repeat meaningful lines, e.g. the certification on every resolution page)."""
    rl = running_lines(texts)
    if not rl:
        return texts
    return ["\n".join(ln for ln in t.splitlines() if _norm_line(ln) not in rl) for t in texts]


def extract_document(path: Path, meta: DocumentMeta) -> ExtractedDocument:
    raw = extract_pages(path)
    transcript = is_transcript(raw)
    pages = [
        PageText(page_number=p.page_number, text=clean_page_text(p.text, transcript), ocr=p.ocr)
        for p in raw
    ]
    return ExtractedDocument(meta=meta, sha256=sha256_file(path), pages=pages)


def normalize_for_match(text: str) -> str:
    """Canonical form used to verify a quote is verbatim on a page (whitespace/quotes only)."""
    t = normalize_chars(text)
    t = re.sub(r"\s+", " ", t)
    return t.strip().strip('"').strip()
