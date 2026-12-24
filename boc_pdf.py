"""PDF hashing, text extraction with per-page OCR fallback, and text cleanup.

Nutley PDFs are frequently *mixed*: a minutes transcript can have 40 scanned
pages followed by 30 pages with a text layer. OCR is therefore decided page by
page, not per file.

Page numbers everywhere in this project are 1-based **physical PDF pages**, so a
reader can open the PDF and jump straight to the cited page.
"""

from __future__ import annotations

import bisect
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


def text_layer_fixes(chars: list[dict], min_advance: float = 0.6) -> tuple[set[tuple], dict[tuple, float]]:
    """Repairs to a page's text layer: (keys of characters to drop, {key of a space to move: its new x0}).

    Stray glyphs. Some 2008-2012 transcripts carry an Acrobat OCR layer with stray letters ('Ayee.',
    '$2,a760,a719.a33', 'COCCaHIOLA'). A stray glyph is followed by the next glyph after much less than its own
    width ('e' 9.3pt wide, '.' starts 3.0pt later); real type, monospace or proportional, advances about one glyph
    width. Spaces are never compared as glyphs: a space laid over a digit would make the digit look squeezed.

    Spaces drawn on top of a glyph: the space starts in the first half of the glyph and the next glyph follows
    that glyph with no gap. Two kinds, told apart by the order the PDF writes them in:
    - padding: forms write it after the figure ('$ 1 30,907' for $130,907, 'NJSHBP-RETIREE 4 09,441.80'). It is
      not a word break, so it is dropped.
    - a word space: OCR layers write it immediately before the first letter of the next word but place it a
      hair to the right of that letter, so sorting by position put it inside the word ('Township ofN utley').
      It is moved to just before that letter."""
    order = {id(c): i for i, c in enumerate(chars)}
    rows: dict[int, list[dict]] = {}
    for c in chars:
        if c.get("upright", True):
            rows.setdefault(round(c["top"] / 3), []).append(c)
    drop: set[tuple] = set()
    move: dict[tuple, float] = {}
    for row in rows.values():
        glyphs = sorted((c for c in row if c["text"].strip()), key=lambda c: c["x0"])
        for a, b in zip(glyphs, glyphs[1:]):
            w = a["x1"] - a["x0"]
            if w > 1 and abs(a["top"] - b["top"]) < 3 and (b["x0"] - a["x0"]) / w < min_advance:
                drop.add((a["x0"], a["top"], a["text"]))
        starts = [g["x0"] for g in glyphs]
        for sp in row:
            if sp["text"].strip():
                continue
            i = bisect.bisect_right(starts, sp["x0"])
            if not 0 < i < len(glyphs):
                continue
            a, b = glyphs[i - 1], glyphs[i]
            w = a["x1"] - a["x0"]
            if not (w > 1 and sp["x0"] - a["x0"] < 0.5 * w and b["x0"] - a["x1"] < 1.0
                    and abs(a["top"] - sp["top"]) < 3 and abs(b["top"] - sp["top"]) < 3):
                continue
            key = (sp["x0"], sp["top"], sp["text"])
            if order[id(a)] == order[id(sp)] + 1:
                if sp["x0"] >= a["x0"]:
                    move[key] = a["x0"] - 0.01
            else:
                drop.add(key)
    return drop, move


def squeezed_chars(chars: list[dict], min_advance: float = 0.6) -> set[tuple]:
    """Keys of the characters ``text_layer_fixes`` drops: stray glyphs and padding spaces."""
    return text_layer_fixes(chars, min_advance)[0]


def second_column_at(words: list[dict]) -> float | None:
    """Where the second column starts on a sheet that prints transcript pages side by side, each with its own column
    of line numbers 1-25 ('Page 2 Page 4' over 'P R O C E E D I N G S 1 An Ordinance to Amend ...', the 2016-01-05
    minutes, four pages to a sheet); None for an ordinary page. Read straight across, such a sheet mixes the pages
    line by line."""
    columns: dict[int, list[tuple[float, int, float]]] = {}
    for w in words:
        if w["text"].isdigit() and len(w["text"]) <= 2 and 1 <= int(w["text"]) <= 25:
            key = next((k for k in columns if abs(k - w["x1"]) <= 3), round(w["x1"]))
            columns.setdefault(key, []).append((w["top"], int(w["text"]), w["x0"]))
    numbered = []
    for key, got in columns.items():
        nums = [n for _, n, _ in sorted(got)]
        # (four pages to a sheet: the numbers start again halfway down each column)
        if len(set(nums)) >= 10 and all(b > a or b == 1 for a, b in zip(nums, nums[1:])):
            numbered.append((key, min(x for _, _, x in got)))
    numbered.sort()
    if len(numbered) == 2 and numbered[1][0] - numbered[0][0] > 150:
        return numbered[1][1] - 1
    return None


def _blacked_out(page) -> list[dict]:
    """Where the publisher blacked text out with thick black pen strokes laid over the page (Ink annotations 8 points wide
    or more): bidders' identification numbers in the 'Bid tally - Tree Removal Services' file, p.3-13. The text layer
    still holds what is under them. It was withheld, so it is not read."""
    return [a for a in page.annots if "Ink" in str(a["data"].get("Subtype")) and list(a["data"].get("C") or [1]) in ([0], [0, 0, 0])
            and float((a["data"].get("BS") or {}).get("W", 1)) >= 8]


def page_text(page) -> tuple[str, int]:
    """Text of one pdfplumber page with the text layer repaired (``text_layer_fixes``); returns (text, repairs).
    A sheet with two transcript pages side by side is read one page after the other; what is blacked out is left out."""
    if covers := _blacked_out(page):
        page = page.filter(lambda o: o["object_type"] != "char" or not any(
            a["x0"] <= (o["x0"] + o["x1"]) / 2 <= a["x1"] and a["top"] <= (o["top"] + o["bottom"]) / 2 <= a["bottom"]
            for a in covers))
    split = second_column_at(page.extract_words())
    if split is not None:
        halves = [page.crop((page.bbox[0], page.bbox[1], split, page.bbox[3])),
                  page.crop((split, page.bbox[1], page.bbox[2], page.bbox[3]))]
        got = [page_text(h) for h in halves]
        return "\n".join(t for t, _ in got), sum(n for _, n in got)
    drop, move = text_layer_fixes(page.chars)
    if not drop and not move:
        return page.extract_text() or "", 0
    chars = []
    for c in page.chars:
        key = (c["x0"], c["top"], c["text"])
        if key in drop:
            continue
        if key in move:
            c = {**c, "x0": move[key], "x1": move[key] + (c["x1"] - c["x0"])}
        chars.append(c)
    # what page.extract_text() does, on the repaired characters
    text = pdfplumber.utils.chars_to_textmap(chars, layout_bbox=page.bbox, layout_width=page.width,
                                             layout_height=page.height).as_string
    return text or "", len(drop) + len(move)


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
    """Court-reporter pages number their lines 1..25. Scan specks the text layer turns into lines of their own
    ('f', '~', 'I!': fewer than three letters or digits) are not counted either way."""
    lines = [ln for ln in text.splitlines() if _TRANSCRIPT_LINE_NO.match(ln) or _BLANK_NUMBERED.match(ln)
             or len(re.findall(r"[A-Za-z0-9]", ln)) >= 3]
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


# Spaces only, never a line break: an amount at the end of a line must not run on into the next line's
# item number ("$ 129,559,221.88\n3." would join to "$129,559,221.883" and be rejected).
_MONEY_SPACED = re.compile(r"\$[ \t]?\d{1,3}(?:(?:[ \t]?[,.][ \t]?|[ \t])\d{1,3})+")
_MONEY_OK = re.compile(r"^\$\d{1,3}(?:,\d{3})*(?:\.\d{2})?$")


def fix_money_spacing(text: str) -> str:
    """'$2, 760, 719. 33' -> '$2,760,719.33' (text layers split amounts). Only rejoined when
    the result is a well-formed dollar amount, so '$500 25 years' is left alone."""
    def join(m: re.Match) -> str:
        raw = m.group(0)
        if not re.search(r"\d[ \t]*[,.][ \t]*\d", raw):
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
