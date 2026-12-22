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
# 'ANORDINANCE ToAMEND' (OCR without spaces, 2014-02-18 minutes p.44); an upper-case 'ORDINANCE DISSOLVING THE NUTLEY
# VOLUNTEER EMERGENCY RESCUE SQUAD' (No. 3449, 2020) names no verb from the list
_TITLE_START = re.compile(r"(?i)\b(AN\s*ORDINANCE|(?-i:ORDINANCE\s+[A-Z]{3,}ING)\b|ORDINANCE\s+OF\s+THE\s+TOWNSHIP|BOND\s+ORDINANCE|ORDINANCE\s+(?:TO|AUTHORIZING|PROVIDING|AMENDING|"
                          r"ESTABLISHING|FIXING|APPROPRIATING|ADOPTING|REPEALING|GRANTING|REQUIRING|CREATING|"
                          r"VACATING|EXCEEDING|SUPPLEMENTING|DESIGNATING)|CAPITAL\s+ORDINANCE|REFUNDING\s+BOND)")
_TITLE_END = re.compile(r"(?i)\bWHEREAS\b|\bBE\s+IT\s+(?:ORDAINED|ENACTED)\b|\bNOW,?\s+THEREFORE\b|\bSECTION\s+1\b|"
                        r"\bThe\s+Board\s+of\s+Commissioners\s+of\s+the\s+Township\s+of\s+Nutley\s+do(?:es)?\s+hereby")


class OrdinanceHeader(BaseModel):
    ord_no: str                          # '3407'
    source_file: str
    page_number: int
    file_kind: str                       # 'intro' | 'adopt' | '' (from the posted file's title) | 'minutes'
                                         # (the ordinance printed inside a meeting's minutes)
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


# Ordinances printed inside a meeting's minutes (2010-2015, before the Township posted ordinance files). The
# header comes in several layouts, labels with or without colons and sometimes on one line:
#   'ORDINANCE # 3289 / INTRODUCED BY: MAYOR ALPHONSE PETRACCO / INTRODUCED ON: JUNE 17, 2014 / PUBLIC HEARING: ...'
#   'Ordinance No. 3238, Introduced by Mayor Alphonse Petracco, Introduced on May 7, 2013 / Public Hearing & Adoption:
#    Tuesday, June 4, 2013'
#   'ORDINANCE No. 3148 / INTRODUCED BY COMMISSIONER EV ANS / INTRODUCED OCTOBER 5, 2010 / ADVERTISED IN ... /
#    PUBLIC HEARING TUESDAY, NOVEMBER 9, 2010 (PREVIOUSLY SCHEDULED FOR ...) / ADOPTED NOVEMBER9,2010'
# A list of ordinances for hearing ('ORDINANCE NO. 3325 / "AN ORDINANCE ..." (INTRODUCED ON OCTOBER 20, 2015)')
# carries no header and is skipped: the title starts before any label.
# not 'Ordinance No. 3105) (Public Hearing December 15, 2009)', the wrapped end of an agenda-style line
_M_NO_LINE = re.compile(r"(?i)^\s*O\s?RDINANCE\s*(?:NO\.?|#|NUMBER)\s*[:.]?\s*_?\s*(\d{4})\b(?!\s*\))[\s,.:;'\"]*(.*)$")
# 'PULLED NOT INTRODUCED AT THIS ( MEETING TUESDAY, MAY 7, 2013)' over a printed header: its dates were only planned.
# The clerk's stamp is in capitals; 'It's been pulled tonight' in a transcript is about the ordinance before.
_M_NOT_HELD = re.compile(r"\bPULLED\b|\bNOT\s+INTRODUCED\b")
_WEEKDAY = r"(?:(?:MON|TUES|WEDNES|THURS|FRI|SATUR|SUN)DAY,?\s*)?"
_M_BY = re.compile(r"(?im)\bINTRODUCED\s*B\s*Y\s*:?\s*(.+?)\s*(?:,\s*(?=INTRODUCED)|$)")
_M_TITLE_END = re.compile(_TITLE_END.pattern + r"|\bSection\s+\d+[-\u2011]\d+\s+of\s+the\s+Code\b", re.I)
_M_ON = re.compile(r"(?i)\bINTRODUCED\s*(?:O\s*N\s*)?:?\s*(?!B\s*Y)" + _WEEKDAY + _DATE)
_M_HEARING = re.compile(r"(?i)\bPUB\s*L?\s*IC\s+HEARING(?:\s*(?:&|AND)\s*ADOPTION)?\s*(?:ON\s*)?:?\s*" + _WEEKDAY + _DATE)
_M_ADOPTED = re.compile(r"(?i)^\s*(?:FINALLY\s+)?ADOPTED\s*(?:ON)?\s*:?\s*" + _WEEKDAY + _DATE)
_M_LABEL = re.compile(r"(?i)\b(?:INTRODUCED|PUB\s*L?\s*IC\s+HEARING|ADVERTISE|PUBLISHED|ADOPTED|READ\s+BY)")  # 'HearingFebruary


def _year_fix(line: str) -> str:
    """'January 4, 201 1' -> 'January 4, 2011' (a digit OCR set apart)."""
    return re.sub(r"\b(20[0-2])\s(\d)\b", r"\1\2", line)


def parse_minutes_ordinance_headers(source_file: str, pages: list[PageText]) -> list[OrdinanceHeader]:
    """The header blocks of ordinances printed in full inside a meeting's minutes (file_kind 'minutes'): number,
    sponsor and dates exactly as printed there, and the title that follows. The hearing date is the one printed:
    scheduled, unless the block also says ADOPTED with a date (kept as adopted_on). Each ordinance once per file."""
    out: list[OrdinanceHeader] = []
    seen: set[str] = set()
    for p in pages:
        lines = p.text.splitlines()
        for i, line in enumerate(lines):
            m_no = _M_NO_LINE.match(line)
            if not m_no or m_no.group(1) in seen:
                continue
            block = [_year_fix(m_no.group(2))] if m_no.group(2).strip() else []
            raw = [line]
            for nxt in lines[i + 1:i + 9]:
                if _M_NO_LINE.match(nxt) or _TITLE_START.match(nxt.strip(" \"'“”")):
                    break
                if not _M_LABEL.search(nxt) and block and not re.match(r"(?i)^\s*\(", nxt):
                    break                     # the labels have ended
                block.append(_year_fix(nxt))
                raw.append(nxt)
            text = "\n".join(block)
            on, by = _M_ON.search(text), _M_BY.search(text)
            # the last hearing printed: 'Initial Public Hearing: March 19, 2013 (Tabled) New Public Hearing &
            # Adoption: Thursday April 25, 2013' (No. 3230, 2013-04-25 minutes p.168)
            hear = ([None] + list(_M_HEARING.finditer(text)))[-1]
            # a header gives the introduction date, or the sponsor and the hearing date; a sentence in a transcript
            # ('ORDINANCE NO. 3368. ... the first one was introduced by myself on September 5th') gives neither
            if not (on or (by and hear)) or _M_NOT_HELD.search("\n".join(lines[max(0, i - 4):i] + raw)):
                continue
            adopted = next((_date(*a.groups()) for ln in block if (a := _M_ADOPTED.match(ln))), None)
            rest_lines = [ln for ln in lines[i + len(raw):] if not _BOILERPLATE.match(ln)
                          and len(re.sub(r"\W", "", ln)) > 2]          # OCR specks ('[', 'I', '..')
            rest = re.sub(r"\s+", " ", "\n".join(rest_lines))
            tm = _TITLE_START.search(rest[:1500])
            title = ""
            if tm:
                tail = rest[tm.start():tm.start() + 700]
                em = _M_TITLE_END.search(tail)
                title = (tail[: em.start()] if em else tail[:400]).strip().rstrip(".,;:\"'” ")
            seen.add(m_no.group(1))
            out.append(OrdinanceHeader(
                ord_no=m_no.group(1), source_file=source_file, page_number=p.page_number, file_kind="minutes",
                introduced_by=by.group(1).strip(" ,.") if by else None,
                introduced_on=_date(*on.groups()[-3:]) if on else None,
                public_hearing=_date(*hear.groups()[-3:]) if hear else None,
                adopted_on=adopted, title=title[:500], header_text="\n".join(raw).strip()))
    return out


def pulled_ordinances(pages: list[PageText]) -> list[tuple[str, int, str]]:
    """(ord_no, page, words) for each ordinance the minutes print under 'PULLED' or 'NOT INTRODUCED' (its header,
    skipped by parse_minutes_ordinance_headers): the words are the stamp and the header's first line, verbatim."""
    out: list[tuple[str, int, str]] = []
    for p in pages:
        lines = p.text.splitlines()
        for i, line in enumerate(lines):
            m_no = _M_NO_LINE.match(line)
            if not m_no or any(o == m_no.group(1) and pg == p.page_number for o, pg, _ in out):
                continue
            before = [ln.strip() for ln in lines[max(0, i - 4):i] if ln.strip()]
            stamp = next((k for k, ln in enumerate(before) if _M_NOT_HELD.search(ln)), None)
            if stamp is not None:
                out.append((m_no.group(1), p.page_number, " ".join(before[stamp:] + [line.strip()])))
    return out


SCHEMA = """
CREATE TABLE IF NOT EXISTS ordinance_headers (
    ord_no          TEXT NOT NULL,     -- '3407'
    source_file     TEXT NOT NULL,
    page_number     INTEGER NOT NULL,
    file_kind       TEXT NOT NULL,     -- intro | adopt | '' | minutes (printed inside a meeting's minutes)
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
