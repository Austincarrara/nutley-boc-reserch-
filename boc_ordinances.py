"""Ordinance histories from the ordinances' own headers (posted ordinance PDFs, 2016 onward).

Every ordinance PDF the Township posts opens with the same block::

    ORDINANCE NO. 3407
    INTRODUCED BY: COMMISSIONER THOMAS J. EVANS
    INTRODUCED ON: DECEMBER 4, 2018
    PUBLISHED: DECEMBER 6, 2018
    PUBLIC HEARING: DECEMBER 18, 2018 /ADOPTED DECEMBER 20, 2018
    PUBLISHED: DECEMBER 27, 2018

In an *introduction* copy the hearing and second publication dates are the dates *scheduled* at
introduction; only an *adoption* copy shows that the hearing was held. Final passage is the hearing date
unless the header names a separate ADOPTED date. The vote itself is in the ``votes`` table.

Each row keeps the header text verbatim, so any date it gives can be quoted with its page.
"""

from __future__ import annotations

import datetime as dt
import difflib
import re
import sqlite3

from pydantic import BaseModel

from boc_models import PageText

_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]
_DATE = r"([A-Za-z]{3,9})\.?\s*(\d{1,2})\s*[.,]?\s*(\d{4})"
_ORD_NO = re.compile(r"(?i)O\s?RDINANCE\s*(?:NO\.?|#|NUMBER)\s*[:.]?\s*_?\s*(\d{3,4})")
# OCR drops letters from the labels ('INTRODUCED B :', 'PUB IC HEARING'): match loosely, label by label.
_BY = re.compile(r"(?im)^[ \t]*INTRODUCED[ \t]*B[ \t]*Y?[ \t]*[:;][ \t]*(\S.*?)[ \t]*$")
_READ_BY = re.compile(r"(?im)^[ \t]*READ[ \t]+BY[ \t]+(\S.*?)[ \t]*$")
_ON = re.compile(r"(?im)^\s*INTRODUCED\s*O\s*N\s*[:;]\s*" + _DATE)
_PUB = re.compile(r"(?im)^[ \t]*PUBLISHED[ \t]*[:;][ \t]*(.*?)[ \t]*$")       # may be blank in an intro copy
_HEARING = re.compile(r"(?im)^\s*PUB\s*L?\s*IC\s+HEARING(?:\s+AND\s+ADOPTION)?\s*[:;]\s*" + _DATE + r"(?:\s*/\s*ADOPTED\s*(?:ON)?\s*:?\s*" + _DATE + ")?")
_LABEL = re.compile(r"(?i)^[ \t]*(?:PUBLISHED|PUB\s*L?\s*IC\s+HEARING|INTRODUCED[ \t]*(?:B[ \t]*Y?|O[ \t]*N)|READ\s+BY)[ \t]*[:;]?")
_BOILERPLATE = re.compile(r"(?i)^\s*(?:O\s?RDINANCE\s*(?:NO|#|NUMBER)\S*\s*[:.]?\s*_?\s*\d{3,4}|TOWNSHIP\s+OF\s+NUTLEY|"
                          r"(?:ESSEX\s+COUNTY|COUNTY\s+OF\s+ESSEX)[, ]*(?:NEW\s+JERSEY)?)\s*$|^\s*$")
_TITLE_START = re.compile(r"(?i)\b(AN\s+ORDINANCE|ORDINANCE\s+OF\s+THE\s+TOWNSHIP|BOND\s+ORDINANCE|ORDINANCE\s+(?:TO|AUTHORIZING|PROVIDING|AMENDING|"
                          r"ESTABLISHING|FIXING|APPROPRIATING|ADOPTING|REPEALING|GRANTING|REQUIRING|CREATING|"
                          r"VACATING|EXCEEDING|SUPPLEMENTING|DESIGNATING)|CAPITAL\s+ORDINANCE|REFUNDING\s+BOND)")
_TITLE_END = re.compile(r"(?i)\bWHEREAS\b|\bBE\s+IT\s+(?:ORDAINED|ENACTED)\b|\bNOW,?\s+THEREFORE\b|\bSECTION\s+1\b|"
                        r"\bThe\s+Board\s+of\s+Commissioners\s+of\s+the\s+Township\s+of\s+Nutley\s+do(?:es)?\s+hereby")


class OrdinanceHeader(BaseModel):
    ord_no: str                          # '3407'
    source_file: str
    page_number: int
    file_kind: str                       # 'intro' | 'adopt' | '' (from the posted file's title)
    introduced_by: str | None = None
    introduced_on: dt.date | None = None
    published_intro: dt.date | None = None
    public_hearing: dt.date | None = None    # scheduled (intro copy) or held (adopt copy)
    adopted_on: dt.date | None = None        # adopt copy only: the hearing date, or the header's ADOPTED date
    published_final: dt.date | None = None
    title: str = ""
    header_text: str                     # the header lines, verbatim


def _date(mon: str, day: str, year: str) -> dt.date | None:
    m = difflib.get_close_matches(mon.lower(), _MONTHS, n=1, cutoff=0.7)
    if not m:
        return None
    try:
        return dt.date(int(year), _MONTHS.index(m[0]) + 1, int(day))
    except ValueError:
        return None


def _date_in(text: str) -> dt.date | None:
    m = re.search(_DATE, text)
    return _date(*m.groups()) if m else None


def file_kind(title_or_name: str) -> str:
    if re.search(r"(?i)adopt", title_or_name):
        return "adopt"
    if re.search(r"(?i)intro", title_or_name):
        return "intro"
    return ""


def parse_ordinance_header(source_file: str, pages: list[PageText], title_or_name: str = "") -> OrdinanceHeader | None:
    """The header block of an ordinance PDF (the first one), or None."""
    found = parse_ordinance_headers(source_file, pages, title_or_name)
    return found[0] if found else None


def parse_ordinance_headers(source_file: str, pages: list[PageText], title_or_name: str = "") -> list[OrdinanceHeader]:
    """Every ordinance header block in a PDF (one file sometimes holds two ordinances); each ordinance once,
    from the first page that carries its header (the header repeats on every page)."""
    out: list[OrdinanceHeader] = []
    seen: set[str] = set()
    for p in pages:
        h = _header_on_page(source_file, p, title_or_name)
        if h and h.ord_no not in seen:
            seen.add(h.ord_no)
            out.append(h)
    return out


def _header_on_page(source_file: str, p: PageText, title_or_name: str) -> OrdinanceHeader | None:
    lines = p.text.splitlines()
    head_lines = lines[:16]
    head = "\n".join(head_lines)
    m_no = _ORD_NO.search(head)
    on = _ON.search(head)
    hear = _HEARING.search(head)
    if not m_no or not (on or hear):
        return None
    kind = file_kind(title_or_name or source_file)
    by = _BY.search(head) or _READ_BY.search(head)
    by_text = by.group(1).strip() if by else None
    if by_text:                       # 'COMMISSIONER THOMAS J. EVANS ON BEHALF OF THE BOARD OF' + 'COMMISSIONERS'
        i = next((k for k, ln in enumerate(head_lines) if by.group(1) in ln), None)
        if i is not None and re.search(r"(?i)BOARD\s+OF\s*$", by_text) and i + 1 < len(head_lines):
            by_text = f"{by_text} {head_lines[i + 1].strip()}"
    pubs = [m.group(1) for m in _PUB.finditer(head)]
    intro_on = _date(*on.groups()) if on else None
    hearing = _date(*hear.groups()[:3]) if hear else None
    explicit = _date(*hear.groups()[3:6]) if hear and hear.group(4) else None
    # The header block ends at the last label line; the title follows the repeated 'ORDINANCE NO.'.
    last = max((k for k, ln in enumerate(head_lines) if _LABEL.match(ln)), default=0)
    header_text = "\n".join(head_lines[: last + 1]).strip()
    body = [ln for ln in lines[last + 1:] if not _BOILERPLATE.match(ln)]
    rest = re.sub(r"\s+", " ", "\n".join(body))
    tm = _TITLE_START.search(rest[:1500])
    start = tm.start() if tm else 0          # else the first line after the header and the repeated number
    tail = rest[start:start + 700]
    em = _TITLE_END.search(tail)
    title = (tail[: em.start()] if em else tail[:400]).strip().rstrip(".,;:")
    return OrdinanceHeader(
        ord_no=m_no.group(1), source_file=source_file, page_number=p.page_number, file_kind=kind,
        introduced_by=by_text, introduced_on=intro_on,
        published_intro=_date_in(pubs[0]) if pubs else None,
        public_hearing=hearing,
        adopted_on=(explicit or hearing) if kind == "adopt" else None,
        published_final=_date_in(pubs[1]) if len(pubs) > 1 else None,
        title=title[:500], header_text=header_text)


SCHEMA = """
CREATE TABLE IF NOT EXISTS ordinance_headers (
    ord_no          TEXT NOT NULL,     -- '3407'
    source_file     TEXT NOT NULL,
    page_number     INTEGER NOT NULL,
    file_kind       TEXT NOT NULL,     -- intro | adopt | ''
    introduced_by   TEXT,
    introduced_on   TEXT,
    published_intro TEXT,
    public_hearing  TEXT,              -- scheduled in an intro copy; held in an adopt copy
    adopted_on      TEXT,              -- adopt copies only
    published_final TEXT,
    title           TEXT NOT NULL DEFAULT '',
    header_text     TEXT NOT NULL,     -- verbatim header lines (quote these)
    PRIMARY KEY (source_file, ord_no)
);
CREATE INDEX IF NOT EXISTS ix_ord_headers_no ON ordinance_headers(ord_no);
"""


def _iso(d: dt.date | None) -> str | None:
    return d.isoformat() if d else None


def store_ordinance_headers(conn: sqlite3.Connection, headers: list[OrdinanceHeader], source_file: str) -> int:
    conn.executescript(SCHEMA)
    conn.execute("DELETE FROM ordinance_headers WHERE source_file = ?", (source_file,))
    conn.executemany("INSERT INTO ordinance_headers VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                     [(h.ord_no, h.source_file, h.page_number, h.file_kind, h.introduced_by, _iso(h.introduced_on),
                       _iso(h.published_intro), _iso(h.public_hearing), _iso(h.adopted_on), _iso(h.published_final),
                       h.title, h.header_text) for h in headers])
    return len(headers)
