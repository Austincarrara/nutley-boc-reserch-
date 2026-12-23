"""Ingestion pipeline: PDF -> pages, agenda items, certified votes, transcript votes,
statute citations, and search chunks. Every file is ingested once (SHA-256 in
``processed_files``); re-running is safe and skips what is already done.

Usage::

    python boc_ingest.py --all [--workers 3]          # everything downloaded by boc_scrape / sync_boc
    python boc_ingest.py FILE.pdf --date 2026-10-20 --type minutes
    python boc_ingest.py --refresh-text               # re-read text layers (and transcript detection)
    python boc_ingest.py --rederive [--chunks]        # recompute votes/citations/chunks from stored text
    python boc_ingest.py --minutes-grids              # read certified grids filed with the minutes
"""

from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import logging
import os
import re
import sqlite3
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

import boc_dedupe
from boc_config import get_settings
from boc_db import connect
from boc_law import LawCitation, extract_citations, store_citations
from boc_members import ALL_KEYS, grid_roster, sync_member_tables
from boc_models import Chunk, DocumentMeta, DocumentType, ExtractedDocument, PageText
from boc_pdf import clean_page_text, extract_pages, is_transcript, sha256_file, strip_running_lines
from boc_rag import build_chunks, index_chunks
from boc_ordinances import parse_minutes_ordinance_headers, parse_ordinance_headers, store_ordinance_headers
from boc_payments import BillList, apply_corrections, parse_bill_list, store_bill_list
from boc_votes import (_GENERIC_AGENDA_WORDS, GRID_TRIGGER, TYPED_RES_NUMBER, AgendaItem, CertifiedResult, KnownMeasures,
                       MeasureTexts, _resolution_title, _tokens, attachment_measures, build_transcript_votes,
                       build_typed_minutes_votes, certified_attachment_start, continued_sitting_date, filed_page_kind,
                       form_number, is_form_start, known_measure_ids, load_agenda, merge_typed_sections,
                       minutes_body_pages,
                       misnumbered_agenda, ordinance_adopted_date, page_measures, parse_agenda,
                       parse_certified_document, parse_minutes_attachments, printed_first, renumbered_agenda, res_id,
                       resolve_grid_columns, shingle_hashes, store_agenda, store_bound_agenda, store_certified,
                       store_transcript,
                       title_session_date, typed_sections)

log = logging.getLogger(__name__)

TYPE_PRIORITY = {"agenda": 0, "resolution": 1, "ordinance": 1, "minutes": 2}


@dataclass
class Analysis:
    """Everything computed from one PDF without touching the database (picklable)."""
    doc: ExtractedDocument
    transcript: bool
    page_measure: dict[int, str] = field(default_factory=dict)
    agenda: list[AgendaItem] = field(default_factory=list)
    certified: CertifiedResult | None = None
    citations: list[LawCitation] = field(default_factory=list)
    chunks: list[Chunk] = field(default_factory=list)
    bill_list: BillList | None = None
    seconds: float = 0.0


_MINUTES_HEADING = re.compile(r"(?i)\bmeeting\s+minutes\b|\btranscript\s+of\s+proceedings\b")
_AGENDA_HEADING = re.compile(r"(?i)^\W*agenda\b")
_HEADING_DATE = re.compile(r"(?i)\b(January|February|March|April|May|June|July|August|September|October|November|December)"
                           r"\s*(\d{1,2}),?\s*((?:19|20)\d\d)\b")


def own_identity(meta: DocumentMeta, pages: list[PageText], transcript: bool) -> DocumentMeta:
    """What an agenda or minutes file says it is, when the Township's link says otherwise. The links for August 20,
    2013 are swapped ('Agenda' serves the 104-page transcript, 'Minutes' the two-page agenda), and the 'Agenda' of
    February 16, 2010 is the minutes of February 2, 2010. The file name keeps the link's label."""
    if meta.document_type not in (DocumentType.AGENDA, DocumentType.MINUTES) or not pages:
        return meta
    head = re.sub(r"\s+", " ", pages[0].text)[:400]
    minutes_heading = _MINUTES_HEADING.search(head)
    if meta.document_type == DocumentType.AGENDA and (minutes_heading or transcript):
        own = DocumentType.MINUTES
    elif (meta.document_type == DocumentType.MINUTES and not transcript and not minutes_heading and len(pages) <= 12
          and _AGENDA_HEADING.match(head)):
        own = DocumentType.AGENDA
    else:
        return meta
    day = meta.meeting_date
    m = _HEADING_DATE.search(head)
    if m:
        try:
            day = dt.datetime.strptime(f"{m[1][:3].title()} {m[2]} {m[3]}", "%b %d %Y").date()
        except ValueError:
            pass
    log.warning("%s: posted as %s of %s, but it is the %s of %s", meta.source_file, meta.document_type.value,
                meta.meeting_date, own.value, day)
    return meta.model_copy(update={"document_type": own, "meeting_date": day})


def _meetings_filed_with(known: KnownMeasures, day: dt.date) -> KnownMeasures:
    """The meetings whose signed forms a file of ``day`` can hold: those just around it, and those of the two years
    before, whose change orders the clerk filed again as backup to the budget's yearly list (Resolution 287-10 of
    December 21, 2010 with the minutes of May 3, 2011; 308-10 of December 30, 2010 with those of May 15, 2012)."""
    return known.between(day - dt.timedelta(days=800), day + dt.timedelta(days=70))


def _known_near(day: dt.date) -> KnownMeasures | None:
    """Measures the meetings around ``day`` are known to have taken up (read-only; None without a database)."""
    db = Path(get_settings().sqlite_path)
    if not db.exists():
        return None
    ro = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=60)
    try:
        return _meetings_filed_with(known_measure_ids(ro, day.year, back=2), day)
    finally:
        ro.close()


def analyze(path: Path, meta: DocumentMeta) -> Analysis:
    """CPU-heavy part: text extraction with OCR fallback, grid reading, chunking."""
    t0 = time.time()
    raw = extract_pages(path)
    transcript = is_transcript(raw)
    meta = own_identity(meta, raw, transcript)
    texts = [clean_page_text(p.text, transcript) for p in raw]
    if meta.document_type == DocumentType.MINUTES:
        texts = strip_running_lines(texts)  # court-reporter running headers/footers
    pages = [PageText(page_number=p.page_number, text=t, ocr=p.ocr) for p, t in zip(raw, texts)]
    doc = ExtractedDocument(meta=meta, sha256=sha256_file(path), pages=pages)
    year = meta.meeting_date.year if meta.meeting_date else None
    a = Analysis(doc=doc, transcript=transcript)
    if meta.document_type in (DocumentType.RESOLUTION, DocumentType.ORDINANCE):
        # a form number that needed OCR repairs is confirmed against the meeting's agenda and minutes
        known = (_known_near(meta.meeting_date) if meta.meeting_date
                 and meta.document_type == DocumentType.RESOLUTION else None)
        a.page_measure, _ = page_measures(pages, meta.document_type, year, known=known,
                                          packet_date=meta.meeting_date)
        a.certified = parse_certified_document(path, pages, meta.document_type, roster=None,
                                               dpi=get_settings().grid_dpi, year=year,
                                               meeting_date=meta.meeting_date, known=known)
    elif meta.document_type == DocumentType.AGENDA:
        a.agenda = parse_agenda(pages)
    elif meta.document_type == DocumentType.BILL_LIST:
        a.bill_list = parse_bill_list(path, meta.source_file)
    elif meta.document_type == DocumentType.MINUTES:
        known = None
        if meta.meeting_date and certified_attachment_start(pages) is not None:
            known = _known_near(meta.meeting_date)
        a.certified = parse_minutes_attachments(path, pages, year, dpi=get_settings().grid_dpi,
                                                packet_date=meta.meeting_date, known=known)
    a.citations = extract_citations(pages)
    a.chunks = build_chunks(doc, a.page_measure)
    a.seconds = time.time() - t0
    return a


def _date(s: str | None) -> dt.date | None:
    return dt.date.fromisoformat(s) if s else None


def _pages_from_db(conn: sqlite3.Connection, source_file: str) -> list[PageText]:
    """A file's stored pages, without those that are another meeting's transcript again (``repeated_pages``)."""
    not_its_own = boc_dedupe.pages_repeated(conn, source_file)
    return [PageText(page_number=r[0], text=r[1], ocr=bool(r[2])) for r in conn.execute(
        "SELECT page_number, text, ocr FROM pages WHERE source_file = ? ORDER BY page_number", (source_file,))
        if r[0] not in not_its_own]


def reindex_file(conn: sqlite3.Connection, src: str) -> str:
    """Rebuild one minutes file's search chunks and law citations from its own pages; returns its meeting date."""
    md, title, sha = conn.execute("SELECT meeting_date, title, sha256 FROM processed_files WHERE source_file = ?", (src,)).fetchone()
    pages = _pages_from_db(conn, src)
    meta = DocumentMeta(source_file=src, meeting_date=_date(md), document_type=DocumentType.MINUTES, title=title or "")
    store_citations(conn, src, md, extract_citations(pages), {})
    index_chunks(conn, src, build_chunks(ExtractedDocument(meta=meta, sha256=sha, pages=pages), {}))
    return md


_RES_HEAD = re.compile(r"BOARD\s+OF\s+COMMISSIONERS\s+TOWNSHIP\s+OF\s+NUTLEY", re.I)
_RES_NO = re.compile(r"\bNo\.?\s*(\d{1,3})\s*-\s*(\d{2})\b")


_SECONDED_NO = re.compile(r"Second\w*\b[^\n]{0,160}?\bNo\.?\s*(\d{1,3})\s*-\s*(\d{2})\b", re.I)
_INTRODUCED = re.compile(r"Introduc\w*", re.I)


_FORM_BODY = re.compile(r"WHEREAS|BE\s+IT\s+RESOLVED|NOW,?\s+THEREFORE", re.I)


def _header_number(seg: str, year: str) -> re.Match | None:
    """A form number whose labels the scan scrambled ('No. Seconded by: 56-13', 'Seconded Commissioner Steven
    Rogers 55-13'): the first NNN-YY of the form's own year in its header, before the first WHEREAS or RESOLVED, and
    not part of a date."""
    body = _FORM_BODY.search(seg, 0, 900)
    head = seg[:body.start() if body else 600]
    for m in re.finditer(rf"(?<![-/\d])(\d{{1,3}})\s*-\s*({year})(?![-/\d])", head):
        # not the tail of a number the scan split ('No. 17 6-15' is 176-15, 2015-06-16; see _garbled_number), though
        # a number may follow the date ('Date: August 16, 2011 166-11', 2011-08-16)
        if not re.search(r"\bNo\s*\.?\s*\d{1,2}\s$", head[max(0, m.start() - 10):m.start()]):
            return m
    return None


# A form number the scan garbled ('No. 160-l 5', 2015-05-19 p.64; 'No. 17 6-15', 2015-06-16), or printed only in the
# stamp after the vote grid ('Resolution #160-15', p.66).
_RES_NO_GARBLED = re.compile(r"\bNo\s*\.?\s*(\d{1,3})\s*-\s*([\dlI|]\s?[\dlI|])(?![0-9A-Za-z-])")
_RES_NO_SPLIT = re.compile(r"\bNo\s*\.?\s*(\d{1,2})\s(\d{1,2})\s*-\s*(\d{2})(?![0-9A-Za-z-])")
_RES_STAMP = re.compile(r"\bResolution\s*#\s*(\d{1,3})\s*-\s*(\d{2})\b")
# A lettered form, added to the meeting's run after the numbers were set: 'No. 57A-14' (the zoning escrow refund to
# Mr. Michael Russ, 2014-03-04 p.227; No. 57-14 is the DiGiacomo leave of absence), 'No. 256A-14' (2014-10-21 p.87),
# 'No. 244A-l4' (2014-10-21 p.83). The vote ledger already reads these numbers from the forms' grids.
_RES_NO_LETTER = re.compile(r"\bNo\s*\.?\s*(\d{1,3})\s?([A-H])\s*-\s*([\dlI|]{2})(?![0-9A-Za-z-])")


def _lettered_number(seg: str, year: str | None) -> tuple[int, str] | None:
    """The position and number of a lettered form's 'No. 57A-14' line in its header, if it has one."""
    m = _RES_NO_LETTER.search(seg[:900])
    if not m:
        return None
    yy = re.sub(r"[lI|]", "1", m.group(3))
    if not yy.isdigit() or (year is not None and yy != year):
        return None
    return m.start(), f"RES {int(m.group(1))}{m.group(2)}-{yy}"


def _garbled_number(seg: str, year: str | None) -> str | None:
    """The number of a form whose 'No.' line the scan garbled, read with l/I/| as 1 in its header, else from the
    one stamp of its own year after its vote grid."""
    m = _RES_NO_GARBLED.search(seg[:900])
    if m:
        yy = re.sub(r"[lI|]", "1", m.group(2).replace(" ", ""))
        if yy.isdigit() and (year is None or yy == year):
            return f"RES {int(m.group(1))}-{yy}"
    m = _RES_NO_SPLIT.search(seg[:900])
    if m and len(m.group(1) + m.group(2)) <= 3 and (year is None or m.group(3) == year):
        return f"RES {int(m.group(1) + m.group(2))}-{m.group(3)}"
    stamps = {(int(n), yy) for n, yy in _RES_STAMP.findall(seg) if year is None or yy == year}
    if len(stamps) == 1:
        n, yy = stamps.pop()
        return f"RES {n}-{yy}"
    return None


def split_resolution_packet(text: str, year: str | None = None, keep_unnumbered: bool = False) -> dict[str, str]:
    """A packet's text cut into resolutions, each with its own words and not its neighbours'. A resolution starts at
    its form's heading ('BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY ... Resolution') or, where the scan garbled that
    heading ('BOann or CoIIMISSIoNERS') or a continuation page repeats only the form's lines, at its
    'Introduced by ... Seconded by ... No. 94-19' lines. With `year` ('13'), a number whose labels the scan scrambled
    is read from the header. Unnumbered pieces are dropped, or with `keep_unnumbered` kept under '?1', '?2', ...: a
    reading that matches one of them best is left unidentified rather than given a neighbour's number."""
    starts = {m.start() for m in _RES_HEAD.finditer(text)}
    for m in _SECONDED_NO.finditer(text):
        intro = [i.start() for i in _INTRODUCED.finditer(text, max(0, m.start() - 400), m.start())]
        starts.add(intro[-1] if intro else text.rfind("\n", 0, m.start()) + 1)
    cuts = sorted(starts)
    out: dict[str, str] = {}
    for a, b in zip(cuts, cuts[1:] + [len(text)]):
        seg = text[a:b]
        m = _SECONDED_NO.search(seg[:900]) or _RES_NO.search(seg[:900]) or (_header_number(seg, year) if year else None)
        mid = f"RES {int(m.group(1))}-{m.group(2)}" if m else _garbled_number(seg, year)
        lettered = _lettered_number(seg, year)
        if lettered and (m is None or lettered[0] < m.start()):
            mid = lettered[1]
        if mid:
            out[mid] = out.get(mid, "") + "\n" + seg
        elif keep_unnumbered and _RES_HEAD.search(seg[:300]) and len(seg) >= 300:   # not a heading on its own
            out[f"?{sum(k.startswith('?') for k in out) + 1}"] = seg
    return out


def _named_that_year(conn: sqlite3.Connection, year: int) -> KnownMeasures:
    """known_measure_ids without the transcript votes (which are what these texts help to work out), once a year."""
    key = (id(conn), year)
    if key not in _NAMED:
        _NAMED[key] = known_measure_ids(conn, year, votes=False)
    return _NAMED[key]


def packet_resolutions(conn: sqlite3.Connection, src: str) -> dict[str, tuple[int, str]]:
    """Each resolution of a posted packet: the page its form starts on and its own words, numbered as the vote ledger
    numbers the form (page_measures). The packet's text alone can mislead: where the scan spoilt a form's number
    ('No. 282-2]', 2021-11-04 p.1; 'Now 89-22', 2022-07-05 p.1) the first number after it is one the body cites (No.
    59-21, the contract being amended) or a raffle licence's. A form whose number is not settled is left out."""
    md = conn.execute("SELECT meeting_date FROM processed_files WHERE source_file = ?", (src,)).fetchone()
    day = dt.date.fromisoformat(md[0]) if md and md[0] else None
    pages = _pages_from_db(conn, src)
    if day is None:
        text = "\n".join(p.text for p in pages)
        return {mid: (_page_of(pages, text.find(t.strip("\n")[:300])), t)
                for mid, t in split_resolution_packet(text).items()}
    settled, _ = page_measures(pages, DocumentType.RESOLUTION, day.year, known=_named_that_year(conn, day.year),
                               packet_date=day)
    forms: list[tuple[int, list[PageText]]] = []
    for p in pages:
        if is_form_start(p.text) or not forms:
            forms.append((p.page_number, [p]))
        else:
            forms[-1][1].append(p)
    out: dict[str, tuple[int, str]] = {}
    for first, own in forms:
        text = "\n".join(p.text for p in own)
        parts = split_resolution_packet(text, f"{day.year % 100:02d}", keep_unnumbered=True)
        mid = settled.get(first)
        if len(parts) <= 1:            # one form: its settled number, else one printed in its heading
            got = next(iter(parts), None)
            if mid is None and got and not got.startswith("?") and _in_heading(text, got):
                mid = got
            parts = {mid: "\n" + text} if mid else {}
        elif mid and mid not in parts:  # more forms on its pages (two to a page): the first is the settled one
            parts = {(mid if k == 0 else got): t for k, (got, t) in enumerate(parts.items())}
        for got, t in parts.items():
            if got.startswith("?"):
                continue
            page = _page_of(own, text.find(t.strip("\n")[:300]))
            out[got] = (out[got][0], out[got][1] + t) if got in out else (page, t)
    return out


def _page_of(pages: list[PageText], at: int) -> int:
    """The page an offset into the pages' joined text falls on (the first page when the text was not found)."""
    for p in pages:
        if at <= len(p.text):
            return p.page_number
        at -= len(p.text) + 1
    return pages[-1].page_number


def _in_heading(text: str, mid: str) -> bool:
    """Whether a form prints this number above its first WHEREAS or RESOLVED, not only in its words."""
    body = _FORM_BODY.search(text)
    num, yy = mid.split()[-1].split("-")
    return bool(re.search(rf"(?<!\d)0*{num}\s*-\s*{yy}(?!\d)", text[:body.start() if body else 900]))


_SPEAKER_LINE = re.compile(r"^(?:COMMISSIONER|MAYOR|MADAM CLERK|THE CLERK|MR\.|MS\.|MRS\.)[A-Z .'\-]*:", re.M)
# the vote table that closes a form, or its label lost to the scan: 'Record f Vote' (2011-12-06 p.122, after which the
# Mayor's farewell statement was taken for the resolution's words), 'Not Voting', 'Absent/Excused'
_VOTE_GRID = re.compile(r"Record\s*(?:of|o|f|0f)?\s*Vote|\bNot\s+Voting\b|\bAbsent\s*/\s*Excused\b", re.I)
_OTHER_DOCUMENT = re.compile(r"\A\s*(?:Ordinance\s+No\b|AN\s+ORDINANCE\b)", re.I)


def bound_in_forms(conn: sqlite3.Connection, src: str) -> dict[str, str]:
    """The words of each signed resolution form bound into a minutes file (filed_forms, without the pages)."""
    return {mid: t for mid, (_, t) in filed_forms(conn, src).items()}


def filed_forms(conn: sqlite3.Connection, src: str) -> dict[str, tuple[int, str]]:
    """The signed resolution forms bound into a minutes file (2010-2015, before the Township posted resolution
    packets), each cut from its heading to its vote grid, so that a resolution read aloud without its number can be
    matched to its own text: the page it starts on and its words. Transcript pages (three or more speaker lines) and
    a page that starts another document (an ordinance) belong to no form, nor does a page after a form's grid unless
    it opens the next form."""
    forms: list[tuple[int, list[str]]] = []              # (page the form starts on, its pages' text)
    open_form = False
    md = conn.execute("SELECT meeting_date FROM processed_files WHERE source_file = ?", (src,)).fetchone()
    year = md[0][2:4] if md and md[0] else None
    pages = _pages_from_db(conn, src)
    kinds = {p.page_number: filed_page_kind(p) for p in pages}
    for p in pages:
        t = p.text
        heading = _RES_HEAD.search(t) or _SECONDED_NO.search(t)
        if len(_SPEAKER_LINE.findall(t)) >= 3 or kinds[p.page_number] == "other":
            open_form = False
        elif heading or kinds[p.page_number] == "form":
            forms.append((p.page_number, [t]))
            open_form = not _VOTE_GRID.search(t, heading.start() if heading else 0)
        elif open_form and not _OTHER_DOCUMENT.search(t):
            forms[-1][1].append(t)
            open_form = not _VOTE_GRID.search(t)
        else:
            open_form = False
    if not forms:
        return {}
    # a number the scan garbled, settled by the forms filed around it (attachment_measures)
    settled: dict[int, str] = {}
    start = certified_attachment_start(pages)
    if start is not None and md and md[0]:
        day = dt.date.fromisoformat(md[0])
        settled, _, _ = attachment_measures(pages[start:], day.year, day, _named_that_year(conn, day.year))
    out: dict[str, tuple[int, str]] = {}
    for first, texts in forms:
        text = "\n".join(texts)
        got = split_resolution_packet(text, year, keep_unnumbered=True)
        if len(got) <= 1 and kinds[first] == "form" and first in settled:
            got = {settled[first]: text}
        own = [PageText(page_number=first + k, text=t) for k, t in enumerate(texts)]    # a form's pages follow on
        for mid, seg in got.items():
            if mid.startswith("?"):
                mid = f"?{sum(k.startswith('?') for k in out) + 1}"
            page, before = out.get(mid) or (_page_of(own, text.find(seg.strip("\n")[:300])), "")
            out[mid] = (page, before + "\n" + seg)
    return out


def typed_resolutions(conn: sqlite3.Connection, src: str) -> dict[str, tuple[int, str]]:
    """The resolutions printed in full in the clerk's typed minutes (2008-2009 and later continued sittings): the
    page each starts on and its words, from its number to 'Introduced by Commissioner ...'."""
    md = conn.execute("SELECT meeting_date FROM processed_files WHERE source_file = ?", (src,)).fetchone()
    if not md or not md[0]:
        return {}
    pages = minutes_body_pages(_pages_from_db(conn, src))
    text = "\n".join(p.text for p in pages)
    heads = []
    for line in re.finditer(r"(?m)^", text):
        m = TYPED_RES_NUMBER.match(text, line.start())
        if m and (m.group(1) or m.group(4) == md[0][2:4]):       # a bare '136-08' must carry the meeting's year
            heads.append((m.start(), res_id(m.group(1) or m.group(3), m.group(2) or m.group(4))))
    out: dict[str, tuple[int, str]] = {}
    for (start, mid), end in zip(heads, [h[0] for h in heads[1:]] + [len(text)]):
        seg = text[start:min(end, start + 6000)]
        close = _TYPED_CLOSE.search(seg)
        if close and re.search(r"(?i)WHEREAS|RESOLVED", seg[:close.start()]):
            out.setdefault(mid, (_page_of(pages, start), seg[:close.start()]))
    return out


_TYPED_CLOSE = re.compile(r"(?i)\bIntroduced\s+by\s+(?:Commissioner|Mayor|Deputy)")


_NAMED: dict[tuple[int, int], KnownMeasures] = {}     # known_measure_ids by connection and year


_COMMON: dict[str, frozenset[int]] = {}


def common_resolution_wording(conn: sqlite3.Connection) -> frozenset[int]:
    """5-grams found in three or more different resolutions of the same year (each resolution counted once, however
    many copies of it were posted). Computed once per process."""
    if "all" not in _COMMON:
        per_measure: dict[str, set[int]] = {}
        for (src,) in conn.execute("SELECT source_file FROM processed_files WHERE document_type = 'resolution'"):
            for mid, (_, t) in packet_resolutions(conn, src).items():
                per_measure.setdefault(mid, set()).update(shingle_hashes(t))
        # Counted within each year: a proclamation re-adopted every year (Organ Donor Month, Bike to Work Day) keeps
        # its own wording, while contract boilerplate that three resolutions of one year share is dropped.
        by_year: dict[str, dict[int, int]] = {}
        for mid, v in per_measure.items():
            df = by_year.setdefault(mid.rsplit("-", 1)[-1], {})
            for g in v:
                df[g] = df.get(g, 0) + 1
        _COMMON["all"] = frozenset(g for df in by_year.values() for g, n in df.items() if n >= 3)
    return _COMMON["all"]


_FORM_COMMON: dict[str, dict[str, frozenset[int]]] = {}


def form_wording_by_year(conn: sqlite3.Connection) -> dict[str, frozenset[int]]:
    """For each year ('15'), the 5-grams found in three or more of the signed forms bound into that year's minutes.
    Kept apart from the packets' list: it applies only where bound-in forms are a meeting's resolution texts
    (2010-2015), so that boilerplate common in 2012 does not erase wording that tells two 2025 resolutions apart."""
    if "all" not in _FORM_COMMON:
        per_measure: dict[str, set[int]] = {}
        for (src,) in conn.execute("SELECT DISTINCT v.source_file FROM votes v JOIN processed_files f USING "
                                   "(source_file) WHERE v.vote_basis = 'certified_grid' AND f.document_type = "
                                   "'minutes' AND v.source_file NOT IN (SELECT source_file FROM document_copies)"):
            for mid, t in bound_in_forms(conn, src).items():
                if not mid.startswith("?"):
                    per_measure.setdefault(mid, set()).update(shingle_hashes(t))
        by_year: dict[str, dict[int, int]] = {}
        for mid, v in per_measure.items():
            df = by_year.setdefault(mid.rsplit("-", 1)[-1], {})
            for g in v:
                df[g] = df.get(g, 0) + 1
        _FORM_COMMON["all"] = {y: frozenset(g for g, n in df.items() if n >= 3) for y, df in by_year.items()}
    return _FORM_COMMON["all"]


def reorganization_agenda(conn: sqlite3.Connection, meeting_date: dt.date) -> list[AgendaItem]:
    """The items of the day's own agenda for a reorganization meeting, where one is online beside the regular
    session's: 'Reorganization Meeting / May 17, 2016 / 12:00 PM' (Resolutions 124-16 to 143-16) and 'PUBLIC MEETING /
    TUESDAY, MAY 17, 2016 / 7:00 P.M.' (Resolutions 144-16 to 152-16)."""
    ids = {r[0] for r in conn.execute(
        "SELECT a.measure_id FROM agenda_items a JOIN pages g ON g.source_file = a.source_file AND g.page_number = 1 "
        "WHERE a.meeting_date = ? AND g.text LIKE '%reorganization%meeting%'", (meeting_date.isoformat(),))}
    return [a for a in load_agenda(conn, meeting_date) if a.measure_id in ids]


def reorganization_inputs(conn: sqlite3.Connection, src: str, pages: list[PageText], meeting_date: dt.date,
                          ) -> tuple[list[AgendaItem], MeasureTexts | None] | None:
    """What identifies the measures of a reorganization meeting held on the same day as a regular session, or None if
    this file is not the minutes of one. The day's agenda belongs to the regular session, so only the reorganization's
    own agenda (2016-05-17), the signed forms filed with its minutes (2012-05-15) and numbers read aloud count."""
    if not pages or "REORGANIZATION MEETING" not in pages[0].text.upper() or not conn.execute(
            "SELECT COUNT(*) FROM processed_files WHERE meeting_date = ? AND document_type = 'minutes' AND "
            "source_file <> ? AND source_file NOT IN (SELECT source_file FROM document_copies)",
            (meeting_date.isoformat(), src)).fetchone()[0]:
        return None
    items = reorganization_agenda(conn, meeting_date)
    if items:
        return items, measure_texts(conn, meeting_date, items, frozenset(a.measure_id for a in items))
    own = bound_in_forms(conn, src)
    return [], MeasureTexts(own) if own else None


def measure_texts(conn: sqlite3.Connection, meeting_date: dt.date, agenda: list[AgendaItem],
                  only: frozenset[str] | None = None) -> MeasureTexts:
    """Each resolution's own text: the meeting's resolution packets, the signed forms bound into its minutes (2010-
    2015, when no packets were posted), plus any agenda resolution filed elsewhere. ``only``: just these measures."""
    texts: dict[str, str] = {}
    for (src,) in conn.execute("SELECT source_file FROM processed_files WHERE document_type = 'resolution' AND "
                               "meeting_date = ?", (meeting_date.isoformat(),)):
        for mid, (_, t) in packet_resolutions(conn, src).items():
            texts[mid] = texts.get(mid, "") + t
    common = common_resolution_wording(conn)
    for (src,) in conn.execute("SELECT source_file FROM processed_files WHERE document_type = 'minutes' AND "
                               "meeting_date = ? AND source_file NOT IN (SELECT source_file FROM document_copies)",
                               (meeting_date.isoformat(),)):
        forms = {mid: t for mid, t in bound_in_forms(conn, src).items() if mid not in texts}
        if forms:      # the forms' own year's boilerplate: the packets' list has nothing from 2010-2015
            texts.update(forms)
            common = common | form_wording_by_year(conn).get(f"{meeting_date.year % 100:02d}", frozenset())
    for a in agenda:
        if a.item_type == "resolution" and a.measure_id not in texts:
            for (src,) in conn.execute("SELECT DISTINCT source_file FROM chunks WHERE document_type = 'resolution' "
                                       "AND measure_id = ? LIMIT 2", (a.measure_id,)):
                own = packet_resolutions(conn, src).get(a.measure_id)
                if own:
                    texts[a.measure_id] = own[1]
                    break
    return MeasureTexts({m: t for m, t in texts.items() if only is None or m in only}, common)


def plausible_ordinances(conn: sqlite3.Connection, meeting_date: dt.date) -> Callable[[str], bool]:
    """Whether an ordinance number read aloud at a meeting can be the measure on the floor. Ordinances are
    numbered in the order they are introduced, and an ordinance is voted on only between its introduction and its
    adoption, so a number is out of place when the ordinance itself (or, if its own dates are not on file, the three
    nearest numbers on each side) was last seen more than 180 days before the meeting or first seen more than 120
    days after it. Dates come from the agendas, the ordinances' own headers and the signed vote forms.

    Out-of-place numbers are slips or citations: 'This is Ordinance Number 34-43' introducing the 2021 cap-bank
    ordinance (No. 3469; No. 3443 was the 2020 one, adopted 2020-06-04), 'I have Ordinance Number 33-23' moving
    Resolution 33-23 (2023-02-07), and 'Ordinance Number 3592, August 14th, 2025' read from a 2026 resolution
    cancelling that ordinance's unspent balance."""
    seen: dict[int, list[str]] = {}
    rows = list(conn.execute("SELECT measure_id, meeting_date FROM agenda_items WHERE item_type LIKE 'ordinance%'"))
    rows += conn.execute("SELECT DISTINCT measure_id, meeting_date FROM votes WHERE vote_basis = 'certified_grid' "
                         "AND measure_id LIKE 'ORD %'").fetchall()
    for ord_no, *dates in conn.execute("SELECT ord_no, introduced_on, public_hearing, adopted_on FROM ordinance_headers"):
        rows += [(f"ORD {ord_no}", d) for d in dates]
    for mid, d in rows:
        num = mid.split()[-1] if mid else ""
        if num.isdigit() and d and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
            seen.setdefault(int(num), []).append(d)
    known = sorted(seen)
    first = {n: min(seen[n]) for n in known}
    last = {n: max(seen[n]) for n in known}
    earliest = (meeting_date - dt.timedelta(days=180)).isoformat()   # last seen before this: already adopted
    latest = (meeting_date + dt.timedelta(days=120)).isoformat()     # first seen after this: not yet introduced

    def ok(number: str) -> bool:
        if not number.isdigit():
            return True
        n = int(number)
        if n in seen:
            return last[n] >= earliest and first[n] <= latest
        i = bisect.bisect_left(known, n)
        below, above = known[max(0, i - 3):i], known[i:i + 3]
        if len(below) == 3 and sorted(first[k] for k in below)[1] > latest:
            return False
        if len(above) == 3 and sorted(last[k] for k in above)[1] < earliest:
            return False
        return True
    return ok


def ordinance_file_items(conn: sqlite3.Connection, first: dt.date, last: dt.date) -> dict[str, list[AgendaItem]]:
    """The ordinances whose own files name a meeting day from `first` to `last`, keyed by ISO date: introduced that
    day, or up for public hearing and adoption that day (an adoption copy's hearing or adoption date, or the hearing
    an introduction copy schedules). Each is an ordinance item of that day's list, its description the file's
    title: 'ordinance_intro', 'ordinance_adopt', or 'ordinance' when the files name the day for both (Ordinance
    3577's adoption copies name 2025-03-18 as its adoption and as its re-introduction).

    Agendas parsed from the packets miss ordinances (the 2016-04-19 agenda lists none; on 2018-12-04 it has
    Ordinances 3401-3403 but not 3407-3412, introduced that night), so an ordinance moved by its title alone would
    otherwise go unidentified. Like an agenda line, a file's date is the plan for that meeting, not proof of a vote."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'ordinance_headers'").fetchone():
        return {}                  # no ordinance file ingested yet
    lo, hi = first.isoformat(), last.isoformat()
    kinds: dict[tuple[str, str], set[str]] = {}
    about: dict[str, tuple[str, str, int]] = {}
    for no, kind, by, intro, hearing, adopted, title, page in conn.execute(
            "SELECT ord_no, file_kind, COALESCE(introduced_by, ''), introduced_on, public_hearing, adopted_on, title, "
            "page_number FROM ordinance_headers ORDER BY file_kind = 'adopt', source_file"):
        if not no.isdigit():
            continue
        if title:
            about[no] = (title, by, page)
        if intro and lo <= intro <= hi:
            kinds.setdefault((intro, no), set()).add("ordinance_intro")
        for day in {hearing, adopted} - {None, ""}:
            if lo <= day <= hi:
                kinds.setdefault((day, no), set()).add("ordinance_adopt")
    out: dict[str, list[AgendaItem]] = {}
    for (day, no), types in sorted(kinds.items()):
        if no in about:
            title, by, page = about[no]
            out.setdefault(day, []).append(
                AgendaItem(f"ORD {no}", types.pop() if len(types) == 1 else "ordinance", by, title, page))
    return out


# A reorganization resolution says whom it appoints; the agenda's line may not ('RESOLUTION: APPOINTMENT OF THE MAYOR OF THE
# TOWNSHIP OF NUTLEY', No. 90-20) or may name the sponsor instead ('Appointment of the Mayor/ Commissioner Mauro G. Tucci' is
# No. 141-22, by which Commissioner Scarpelli became Mayor)
_APPOINTS = re.compile(r"(?i)\bbe\s+appointed\s+(?:as\s+)?(?:the\s+)?(?:Deputy\s+)?(?:Mayor|Director)\s+of\b")


def describe_signed_forms(conn: sqlite3.Connection, meeting_date: dt.date, agenda: list[AgendaItem],
                          texts: MeasureTexts) -> int:
    """Describe each signed form's votes by the agenda's line for its number, the clearest short description there is,
    unless the form's own words show that the agenda gave the number to something else.

    The March 7, 2017 agenda gave the PBA settlement No. 70-17, the number of the signed form that closed the meeting to
    the public; the January 15, 2019 agenda swapped Nos. 11-19 and 12-19; the October 21, 2014 agenda printed No.
    256-14 for two items; and on June 15, 2021 No. 140-21, the rescue squad's dissolution on the agenda, went to the
    closed session instead. Such a form takes the other line printed with its number, or the line printed under
    another number, whichever its words bear out; else what the form itself resolves. Returns how many forms were
    described anew."""
    rows = conn.execute("SELECT DISTINCT measure_id, source_file, measure_summary FROM votes WHERE meeting_date = ? AND "
                        "vote_basis = 'certified_grid'", (meeting_date.isoformat(),)).fetchall()
    if not rows:
        return 0
    mis = misnumbered_agenda(agenda, texts)
    lines = {a.measure_id: a.description for a in agenda if a.description}
    moved = {to: lines[was] for was, to in renumbered_agenda(agenda, texts, mis).items()}
    first = printed_first(conn, meeting_date)
    for mid, line in first.items():
        # Of two items printed with one number, the one that is not on its form can be another form's: 'Award of Fair
        # and Open Contract to Turnout Uniforms ... $60,500.00', printed No. 34-21 like the prosecutor's appointment
        # (2021-02-16), is the signed form No. 32-21
        form = texts.words.get(mid, set())
        spare = min((line, lines.get(mid, "")), key=lambda x: _share_read(x, form))
        item = AgendaItem(measure_id=mid, item_type="resolution", sponsor="", description=spare, page_number=0)
        for to in renumbered_agenda([item], texts, frozenset({mid})).values():
            moved.setdefault(to, spare)
    n = 0
    for mid, src, stored in rows:
        summary, form = "" if mid in mis else lines.get(mid, ""), texts.words.get(mid, set())
        if first.get(mid) and _share_read(first[mid], form) > _share_read(summary, form):
            summary = first[mid]
        own = texts.text.get(mid, "")
        if summary and (_another_matter(summary, own) or _APPOINTS.search(own[:2500]) or _BUDGET_TRANSFER.search(summary)
                        and _INSERTS_ITEM.search(own) and not _TRANSFERS.search(own)):
            summary = ""
        if not summary and _share_read(moved.get(mid, ""), form) >= 0.5:
            summary = moved[mid]
        if not summary and mid.startswith("ORD "):
            title = conn.execute("SELECT title FROM ordinance_headers WHERE ord_no = ? AND title <> '' LIMIT 1",
                                 (mid[4:],)).fetchone()
            summary = title[0] if title else ""
        if not summary and mid in texts.text:
            summary = _resolution_title(texts.text[mid])
        if summary and summary != stored:
            conn.execute("UPDATE votes SET measure_summary = ? WHERE source_file = ? AND measure_id = ? AND "
                         "meeting_date = ? AND vote_basis = 'certified_grid'", (summary, src, mid, meeting_date.isoformat()))
            n += 1
    return n


# '2020 Budget Transfer / Department of Public Safety / Total: $6,000.00' (RES 294-20) is the agenda's line for a grant put
# into the budget (N.J.S.A. 40A:4-87); a transfer moves money already in it (40A:4-58, 40A:4-59)
_BUDGET_TRANSFER = re.compile(r"(?i)\bbudget\s+transfer")
_INSERTS_ITEM = re.compile(r"(?i)40A:?\s*4\s*-\s*87|\binsertion\s+of\s+an?y?\s+(?:special\s+)?item\b")
_TRANSFERS = re.compile(r"(?i)40A:?\s*4\s*-\s*5[89]\b")


def _share_read(line: str, form: set[str]) -> float:
    """The share of an agenda line's particular words that are among a signed form's."""
    words = _tokens(line) - _GENERIC_AGENDA_WORDS
    return len(words & form) / len(words) if words else 0.0


def _another_matter(line: str, form: str) -> bool:
    """Whether a signed form is plainly about something other than an agenda line: a form of 25 or more content words
    with fewer than a quarter of the line's, and with neither a dollar amount nor another resolution's number in common
    ('Rescind Resolution No. 289-16 / Petty Cash Account' is No. 315-16, whose form does not say petty cash)."""
    words, own = _tokens(line) - _GENERIC_AGENDA_WORDS, _tokens(form)
    if len(own) < 25 or len(words) < 3 or len(words & own) * 4 >= len(words):
        return False
    return not {w for w in words & own if w.startswith("$") or re.fullmatch(r"\d+-\d\d", w)}


def rebuild_minutes_votes(conn: sqlite3.Connection, meeting_date: dt.date) -> int:
    """Recompute minutes-derived votes for a date (after its agenda or certified records arrive):
    court-reporter transcripts (spoken responses) and typed minutes (the clerk's summaries)."""
    agenda = load_agenda(conn, meeting_date)
    texts = measure_texts(conn, meeting_date, agenda)
    describe_signed_forms(conn, meeting_date, agenda, texts)
    # the ordinances whose own files name this day or a day the meeting continued to (within 60 days)
    ord_files = ordinance_file_items(conn, meeting_date, meeting_date + dt.timedelta(days=60))
    # resolutions a certified form or the typed minutes record as adopted at an earlier meeting: a later reading
    # that names one is referring to it
    adopted_before = frozenset(r[0] for r in conn.execute(
        "SELECT DISTINCT measure_id FROM votes WHERE measure_id LIKE 'RES %' AND vote_basis IN "
        "('certified_grid', 'minutes_summary') AND meeting_date < ? AND meeting_date >= ?",
        (meeting_date.isoformat(), f"{meeting_date.year - 1}-01-01")))
    n = 0
    for src, fmt, title in conn.execute(
            "SELECT source_file, doc_format, COALESCE(title, '') FROM processed_files WHERE meeting_date = ? "
            "AND document_type = 'minutes' AND source_file NOT IN (SELECT source_file FROM document_copies) "
            "ORDER BY doc_format = 'text'", (meeting_date.isoformat(),)).fetchall():
        pages = _pages_from_db(conn, src)
        if fmt == "transcript":
            reorg = reorganization_inputs(conn, src, pages, meeting_date)
            items, own_texts = reorg if reorg is not None else (agenda, texts)
            ledger = build_transcript_votes(src, pages, meeting_date, items, title, own_texts, adopted_before,
                                            plausible_ordinances(conn, meeting_date),
                                            ordinance_files=None if reorg is not None else ord_files)
            # the clerk's typed minutes bound into the same file (workshop session, continued meeting)
            for k, sec in enumerate(typed_sections(pages), start=1):
                typed = build_typed_minutes_votes(src, sec, title_session_date(title, meeting_date), agenda)
                ledger = merge_typed_sections(ledger, typed, meeting_date, seq_offset=1000 * k)
            n += store_transcript(conn, src, meeting_date, ledger)
        else:
            day = title_session_date(title, meeting_date)      # 'Minutes - 9/20' filed under 9/18
            ledger = build_typed_minutes_votes(src, pages, day, agenda)
            n += store_transcript(conn, src, day, ledger)
    return n


def _refresh_one(path: str, source_file: str, transcript: bool, minutes: bool,
                 stored: dict[int, tuple[str, bool]]) -> tuple[str, dict[int, str], int, bool]:
    """Worker: re-read the text layer of one PDF with the current extraction and cleaning, and decide
    again whether it is a court-reporter transcript. OCR'd pages are kept (re-cleaned only); returns the
    pages whose text changed and the transcript flag."""
    import pdfplumber
    from boc_pdf import page_text
    raw: dict[int, tuple[str, bool]] = {}
    dropped = 0
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            old, ocr = stored.get(i, ("", False))
            if ocr:
                raw[i] = (old, True)
            else:
                t, n = page_text(page)
                dropped += n
                raw[i] = (t, False)
    nums = sorted(raw)
    transcript = transcript or is_transcript([PageText(page_number=n, text=raw[n][0], ocr=raw[n][1]) for n in nums])
    texts = [clean_page_text(raw[n][0], transcript) for n in nums]
    if minutes:
        texts = strip_running_lines(texts)
    changed = {n: t for n, t in zip(nums, texts) if t != stored.get(n, ("", False))[0]}
    return source_file, changed, dropped, transcript


def refresh_text(conn: sqlite3.Connection | None = None, workers: int = 3,
                 typed_minutes_only: bool = False) -> dict[str, int]:
    """Re-extract stored text-layer pages with the current extractor (stray-character filter,
    money-amount joining, running-header removal) without OCR. Follow with ``rederive``.
    ``typed_minutes_only``: just the minutes still stored as typed text (to re-check transcript detection)."""
    conn = conn or connect()
    pdf_dir = Path(get_settings().pdf_dir)
    rows = conn.execute("SELECT source_file, document_type, doc_format FROM processed_files "
                        "WHERE document_type != 'law'" +
                        (" AND document_type = 'minutes' AND doc_format = 'text'" if typed_minutes_only else "")
                        ).fetchall()
    stats = {"files": 0, "files_changed": 0, "pages_changed": 0, "stray_chars_removed": 0, "missing_pdf": 0}
    jobs = []
    for src, dtype, fmt in rows:
        path = pdf_dir / src
        if not path.exists():
            stats["missing_pdf"] += 1
            continue
        stored = {r[0]: (r[1], bool(r[2])) for r in conn.execute(
            "SELECT page_number, text, ocr FROM pages WHERE source_file = ?", (src,))}
        jobs.append((str(path), src, fmt == "transcript", dtype == "minutes", stored))
    with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init, max_tasks_per_child=50) as pool:
        futs = [pool.submit(_refresh_one, *j) for j in jobs]
        fmt_of = {j[1]: ("transcript" if j[2] else "text") for j in jobs}
        stats["now_transcript"] = 0
        for fut in as_completed(futs):
            src, changed, dropped, transcript = fut.result()
            stats["files"] += 1
            stats["stray_chars_removed"] += dropped
            if transcript and fmt_of[src] != "transcript":
                stats["now_transcript"] += 1
                conn.execute("UPDATE processed_files SET doc_format = 'transcript' WHERE source_file = ?", (src,))
                conn.commit()
            if changed:
                stats["files_changed"] += 1
                stats["pages_changed"] += len(changed)
                conn.executemany("UPDATE pages SET text = ? WHERE source_file = ? AND page_number = ?",
                                 [(t, src, n) for n, t in changed.items()])
                conn.commit()
            if stats["files"] % 200 == 0:
                log.warning("refresh-text progress %d/%d %s", stats["files"], len(jobs), stats)
    return stats


def _minutes_grids_one(path: str, source_file: str, meeting_date: str | None, pages: list[PageText],
                       known: dict[dt.date, set[str]] | None) -> tuple[str, CertifiedResult]:
    d = _date(meeting_date)
    return source_file, parse_minutes_attachments(Path(path), pages, d.year if d else None,
                                                  dpi=get_settings().grid_dpi, packet_date=d, known=known)


def minutes_grids(conn: sqlite3.Connection | None = None, workers: int = 3) -> dict[str, int]:
    """Read the certified Record-of-Vote grids filed with already-ingested minutes (2010-2016 packets),
    store them, and recompute the minutes-derived votes of those dates (a measure with a certified vote
    is then taken from the grid, and a disagreeing transcript reading is reported)."""
    conn = conn or connect()
    pdf_dir = Path(get_settings().pdf_dir)
    rows = conn.execute("SELECT source_file, meeting_date FROM processed_files WHERE document_type = 'minutes' "
                        "ORDER BY meeting_date").fetchall()
    stats = {"files": 0, "with_attachments": 0, "certified_votes": 0, "exceptions": 0, "missing_pdf": 0}
    jobs = []
    known_by_year: dict[int, KnownMeasures] = {}
    for src, md in rows:
        path = pdf_dir / src
        if not path.exists():
            stats["missing_pdf"] += 1
            continue
        pages = _pages_from_db(conn, src)
        if certified_attachment_start(pages) is None:
            continue                                   # no forms filed with these minutes
        d = _date(md)
        known = None
        if d:
            if d.year not in known_by_year:
                known_by_year[d.year] = known_measure_ids(conn, d.year, back=2)
            known = _meetings_filed_with(known_by_year[d.year], d)
        jobs.append((str(path), src, md, pages, known))
    dates: set[dt.date] = set()
    with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init, max_tasks_per_child=20) as pool:
        futs = {pool.submit(_minutes_grids_one, *j): j for j in jobs}
        for fut in as_completed(futs):
            src, res = fut.result()
            md = _date(futs[fut][2])
            stats["files"] += 1
            if res.votes or res.exceptions:
                stats["with_attachments"] += 1
            stats["certified_votes"] += store_certified(conn, src, md, res, load_agenda(conn, md) if md else [],
                                                        "adoption", primary=False)
            stats["exceptions"] += len(res.exceptions)
            dates |= set(res.cert_dates.values()) | ({md} if md else set())
            conn.commit()
            if stats["files"] % 25 == 0:
                log.warning("minutes-grids progress %d/%d %s", stats["files"], len(jobs), stats)
    stats["copies_reconciled"] = boc_dedupe.dedupe_certified_votes(conn)["rows_removed"]
    for d in sorted(dates):
        rebuild_minutes_votes(conn, d)
    conn.commit()
    return stats


def _regrid_one(path: str, source_file: str, doc_type: str, meeting_date: str | None, pages: list[PageText],
                known: dict[dt.date, set[str]] | None) -> tuple[str, CertifiedResult]:
    d = _date(meeting_date)
    year = d.year if d else None
    if doc_type == DocumentType.MINUTES.value:
        return source_file, parse_minutes_attachments(Path(path), pages, year, dpi=get_settings().grid_dpi,
                                                      packet_date=d, known=known)
    return source_file, parse_certified_document(Path(path), pages, DocumentType(doc_type), roster=None,
                                                 dpi=get_settings().grid_dpi, year=year, meeting_date=d,
                                                 known=known if doc_type == DocumentType.RESOLUTION.value else None)


def regrid_candidates(conn: sqlite3.Connection) -> list[str]:
    """Files whose Record-of-Vote reading looks incomplete: a roll call with fewer than five members, or a grid
    reported unreadable, unassigned or with a column that could not be named."""
    rows = conn.execute(
        "SELECT source_file FROM votes WHERE vote_basis = 'certified_grid' "
        "GROUP BY source_file, roll_call_seq, measure_id HAVING COUNT(*) < 5 "
        "UNION SELECT source_file FROM vote_exceptions WHERE basis = 'certified_grid' AND reason IN "
        "('grid_unreadable', 'grid_unassigned', 'grid_column_unidentified', 'grid_column_blank', "
        "'grid_column_missing', 'grid_column_ambiguous')").fetchall()
    return sorted(r[0] for r in rows)


def regrid(conn: sqlite3.Connection | None = None, files: list[str] | None = None, workers: int = 3) -> dict[str, int]:
    """Read the Record-of-Vote grids of already-ingested files again, as ingestion does, and store them (by
    default every file ``regrid_candidates`` lists). Use after a fix to the grid reader; afterwards run
    ``--rederive --chunks`` so dates, copies and the transcript votes of the touched meetings follow."""
    conn = conn or connect()
    pdf_dir = Path(get_settings().pdf_dir)
    files = files if files is not None else regrid_candidates(conn)
    stats = {"files": 0, "missing_pdf": 0, "certified_votes_before": 0, "certified_votes": 0, "exceptions": 0}
    jobs, info = [], {}
    known_by_year: dict[int, KnownMeasures] = {}
    for src in files:
        row = conn.execute("SELECT document_type, meeting_date, title FROM processed_files WHERE source_file = ?",
                           (src,)).fetchone()
        if row is None or row[0] not in ("minutes", "resolution", "ordinance"):
            continue
        if not (pdf_dir / src).exists():
            stats["missing_pdf"] += 1
            continue
        dtype, md, title = row
        stats["certified_votes_before"] += conn.execute(
            "SELECT COUNT(*) FROM votes WHERE source_file = ? AND vote_basis = 'certified_grid'", (src,)).fetchone()[0]
        d = _date(md)
        known = None
        if dtype in ("minutes", "resolution") and d:
            if d.year not in known_by_year:
                known_by_year[d.year] = known_measure_ids(conn, d.year, back=2)
            known = _meetings_filed_with(known_by_year[d.year], d)
        info[src] = (dtype, d, title or "")
        jobs.append((str(pdf_dir / src), src, dtype, md, _pages_from_db(conn, src), known))
    with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init, max_tasks_per_child=20) as pool:
        futs = [pool.submit(_regrid_one, *j) for j in jobs]
        for fut in as_completed(futs):
            src, res = fut.result()
            dtype, d, title = info[src]
            action = "introduction" if dtype == "ordinance" and re.search(r"intro", title, re.I) else "adoption"
            stats["certified_votes"] += store_certified(conn, src, d, res, load_agenda(conn, d) if d else [], action,
                                                        primary=dtype != "minutes")
            stats["exceptions"] += len(res.exceptions)
            stats["files"] += 1
            conn.commit()
            if stats["files"] % 25 == 0:
                log.warning("regrid progress %d/%d %s", stats["files"], len(jobs), stats)
    return stats


def repair_grid_names(conn: sqlite3.Connection | None = None) -> dict[str, int]:
    """Re-attribute certified grid votes whose column header was misread ('HI' for 'Kelly, III', 'TUCEI',
    'ZOOM'), using the Board that sat on the vote's date (boc_members): a close OCR match is that member,
    and a single unreadable column is the one sitting member not otherwise read. A column that still names
    no member is moved to vote_exceptions; nothing is guessed."""
    conn = conn or connect()
    stats = {"grids": 0, "renamed": 0, "moved_to_exceptions": 0}
    groups = conn.execute(
        "SELECT source_file, page_number, measure_id, meeting_date, roll_call_seq, group_concat(commissioner, '|') "
        "FROM votes WHERE vote_basis = 'certified_grid' GROUP BY source_file, page_number, measure_id, roll_call_seq "
        "HAVING sum(commissioner NOT IN (%s)) > 0" % ",".join("?" * len(ALL_KEYS)), sorted(ALL_KEYS)).fetchall()
    for src, page, mid, md, seq, names in groups:
        stats["grids"] += 1
        cols = names.split("|")
        roster, exact = grid_roster(_date(md))
        fixed = resolve_grid_columns(cols, roster, exact)
        for old, new in zip(cols, fixed):
            if new == old:
                continue
            row = conn.execute("SELECT id, vote FROM votes WHERE source_file = ? AND page_number = ? AND measure_id = ? "
                               "AND roll_call_seq = ? AND commissioner = ?", (src, page, mid, seq, old)).fetchone()
            if new.startswith("?") or new not in ALL_KEYS:
                conn.execute("DELETE FROM votes WHERE id = ?", (row[0],))
                conn.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id,"
                             " commissioner, raw_text, reason, basis) VALUES (?,?,?,?,?,?,?, 'certified_grid')",
                             (src, page, md, mid, None, f"grid column read as {old!r} (mark {row[1]}) is not a "
                              f"member of the Board", "grid_column_unidentified"))
                stats["moved_to_exceptions"] += 1
            else:
                twin = conn.execute("SELECT id, vote, page_number FROM votes WHERE source_file = ? AND roll_call_seq = ? "
                                    "AND measure_id = ? AND commissioner = ?", (src, seq, mid, new)).fetchone()
                if twin is None:
                    conn.execute("UPDATE votes SET commissioner = ? WHERE id = ?", (new, row[0]))
                    stats["renamed"] += 1
                    continue
                # the same form's grid read on another page: keep one row; report a disagreement
                conn.execute("DELETE FROM votes WHERE id = ?", (row[0],))
                stats["duplicate_dropped"] = stats.get("duplicate_dropped", 0) + 1
                if twin[1] != row[1]:
                    conn.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id,"
                                 " commissioner, raw_text, reason, basis) VALUES (?,?,?,?,?,?,?, 'certified_grid')",
                                 (src, page, md, mid, new, f"grid on page {page} marks {row[1]} (column read as "
                                  f"{old!r}); page {twin[2]} marks {twin[1]}", "grid_conflict"))
    conn.commit()
    return stats


def redate_certified_ordinances(conn: sqlite3.Connection) -> int:
    """Certified ordinance votes whose header says final passage was at a later (continued) meeting
    ('PUBLIC HEARING: DECEMBER 18, 2018 /ADOPTED DECEMBER 20, 2018') are dated by that header, as a fresh
    ingest would date them. Only moves a vote 1-60 days forward; returns the number of rows moved."""
    moved = 0
    rows = conn.execute(
        "SELECT DISTINCT v.source_file, v.page_number, v.meeting_date, v.measure_id FROM votes v "
        "JOIN processed_files f USING (source_file) WHERE f.document_type = 'ordinance' "
        "AND v.vote_basis = 'certified_grid'").fetchall()
    for src, page, md, mid in rows:
        text = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?", (src, page)).fetchone()
        adopted = ordinance_adopted_date(text[0]) if text else None
        if not adopted or not md or adopted.isoformat() == md:
            continue
        if 0 < (adopted - dt.date.fromisoformat(md)).days <= 60:
            moved += conn.execute("UPDATE votes SET meeting_date = ? WHERE source_file = ? AND measure_id = ? "
                                  "AND vote_basis = 'certified_grid' AND meeting_date = ?",
                                  (adopted.isoformat(), src, mid, md)).rowcount
    return moved


_FORM_HEADER_DATE = re.compile(r"(?is)Introduced\s+by.{0,120}?Date\s*[:;]?\s*(January|February|March|April|May|June|"
                               r"July|August|September|October|November|December)\s+(\d{1,2})\s*,?\s*(\d{4})")


def _signed_form_text(conn: sqlite3.Connection, src: str, page: int, mid: str) -> str | None:
    """A signed form's text from its first page to the page with its Record of Vote. A long resolution's header
    ('Date: March 13, 2017 / Continued from March 7, 2017 Meeting ... No. 69-17', the PBA settlement) is on an
    earlier page than its vote grid (the 2017-03-07 packet, pp.1-2)."""
    def page_text(n: int) -> str | None:
        row = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?", (src, n)).fetchone()
        return row[0] if row else None

    head = re.compile(r"(?i)Introduced\s+by|Seconded\s+by")
    text = page_text(page)
    if text is None or head.search(text[:900]):
        return text
    parts = [text]
    for n in range(page - 1, max(0, page - 4), -1):
        t = page_text(n)
        if t is None or GRID_TRIGGER.search(t):     # another form's vote grid: this form starts after it
            break
        if head.search(t[:900]):
            return "\n".join([t] + parts) if form_number(t, {mid.rsplit("-", 1)[-1]})[0] == mid else text
        parts.insert(0, t)
    return text


def redate_certified_resolutions(conn: sqlite3.Connection) -> set[str]:
    """Correct the meeting date of a certified resolution where the form's other evidence outweighs the date used.

    A form is dated by its certification line ('... adopted by the Board of Commissioners at a regular meeting
    held <date>'), else by its packet. These cases are corrected, resolutions only (an ordinance's header gives its
    introduction):
    - dated by its packet, but the form says it was adopted at a continued meeting held days later (see
      continued_sitting_date): RES 88-13, the 2013 budget introduction, 'Continued Meeting of Tuesday, March 19,
      2013 ... Date: March 22, 2013', is a March 22 vote;
    - dated by its packet, but the form's own header ('Introduced by: ... Date: January 7, 2025') names another
      meeting whose agenda lists it: the '2-4-25' resolutions file holds the January 7, 2025 forms;
    - the certification line names an earlier meeting while the header and the packet agree on the packet's
      meeting: a certification left from an old form (No. 71-20, 'Date: March 17, 2020', in the March 17 packet
      and on its agenda, certifies adoption 'at a regular meeting held January 14, 2020');
    - dated in another year than its number ('No. 49-14' certified 'October 1, 2013'), the packet being in the
      number's year;
    - no header date, but the packet's meeting has it on its agenda and the meeting it was dated to does not
      (RES 124-21, in the May 18, 2021 packet whose page certifies 'the 18th day of May, 2021', was dated May 4).
    Returns the dates touched."""
    touched: set[str] = set()
    rows = conn.execute(
        "SELECT DISTINCT v.source_file, v.page_number, v.meeting_date, v.measure_id, f.meeting_date FROM votes v "
        "JOIN processed_files f USING (source_file) WHERE v.vote_basis = 'certified_grid' "
        "AND v.measure_id LIKE 'RES %-%' AND f.meeting_date IS NOT NULL AND v.meeting_date IS NOT NULL").fetchall()
    for src, page, stored, mid, packet in rows:
        form = _signed_form_text(conn, src, page, mid)
        text = (form,) if form is not None else None
        m = _FORM_HEADER_DATE.search(text[0][:600]) if text else None
        header = None
        if m:
            try:
                header = dt.datetime.strptime(" ".join(m.groups()), "%B %d %Y").date().isoformat()
            except ValueError:
                header = None
        yy = mid.rsplit("-", 1)[1]
        target = None
        sitting = continued_sitting_date(text[0], dt.date.fromisoformat(packet)) if text else None
        if sitting and stored in (packet, sitting.isoformat()):
            # (once moved, a form stays with its sitting when the step runs again)
            target = sitting.isoformat()
        elif stored == packet:
            if header and header != packet and conn.execute(
                    "SELECT 1 FROM agenda_items WHERE meeting_date = ? AND measure_id = ?", (header, mid)).fetchone():
                target = header
        elif header == packet or (stored[2:4] != yy and packet[2:4] == yy and header in (None, packet)):
            target = packet
        elif header is None and conn.execute(
                "SELECT 1 FROM agenda_items WHERE meeting_date = ? AND measure_id = ?", (packet, mid)).fetchone() \
                and not conn.execute("SELECT 1 FROM agenda_items WHERE meeting_date = ? AND measure_id = ?",
                                     (stored, mid)).fetchone():
            target = packet
        if target and target != stored and conn.execute(
                "UPDATE votes SET meeting_date = ? WHERE source_file = ? AND measure_id = ? "
                "AND vote_basis = 'certified_grid' AND meeting_date = ?", (target, src, mid, stored)).rowcount:
            touched |= {stored, target}
            # (what was noted on the form goes with its votes: RES 71-20's 'Via Telephone' is of March 17, 2020)
            conn.execute("UPDATE vote_exceptions SET meeting_date = ? WHERE source_file = ? AND measure_id = ? "
                         "AND basis = 'certified_grid' AND meeting_date = ?", (target, src, mid, stored))
        if sitting and (target or stored) == sitting.isoformat():
            # the date certified is that continued sitting, so the note that it 'is not a known meeting date' no
            # longer holds (RES 261-11, certified 'December 9, 2011', the meeting of December 6 continued)
            conn.execute("DELETE FROM vote_exceptions WHERE source_file = ? AND measure_id = ? "
                         "AND reason = 'certification_date_conflict'", (src, mid))
    return touched


# The code that turns stored page text into derived rows (agenda items, citations, ordinance headers, votes,
# chunks). rederive(chunks=True) records its fingerprint; the weekly sync re-derives when the fingerprint differs,
# so a parser fix also reaches the cached database. Text extraction itself (boc_pdf.py) needs the PDFs, which the
# sync does not keep: re-reading them is a local --refresh-text run.
DERIVE_SOURCES = ("boc_boards.py", "boc_dedupe.py", "boc_ingest.py", "boc_law.py", "boc_members.py", "boc_models.py",
                  "boc_notices.py", "boc_ordinances.py", "boc_planning.py", "boc_rag.py", "boc_site.py", "boc_votes.py",
                  "boc_words.py", "reference/bill_list_corrections.csv", "reference/roll_call_labels.csv",
                  "reference/signed_forms_read_by_eye.csv")


def derive_fingerprint() -> str:
    """SHA-256 over the derivation code, file by file."""
    here = Path(__file__).resolve().parent
    h = hashlib.sha256()
    for name in DERIVE_SOURCES:
        h.update(name.encode() + b"\0" + (here / name).read_bytes() + b"\0")
    return h.hexdigest()


def stored_fingerprint(conn: sqlite3.Connection) -> str | None:
    """The fingerprint recorded by the last full rederive, or None if there was none."""
    conn.execute("CREATE TABLE IF NOT EXISTS kb_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    row = conn.execute("SELECT value FROM kb_meta WHERE key = 'derive_fingerprint'").fetchone()
    return row[0] if row else None


def rederive(conn: sqlite3.Connection | None = None, chunks: bool = False) -> dict[str, int]:
    """Recompute everything that is derived from stored page text, without OCR or grid reading:
    agenda items, law citations, transcript votes (and, with ``chunks``, the search chunks).

    Run after a parser fix. Certified grid votes are image-derived and are left as they are."""
    conn = conn or connect()
    stats = {"agendas": 0, "citation_files": 0, "minutes_dates": 0, "transcript_votes": 0, "chunk_files": 0}
    from boc_notices import clear_votes, rebuild as rebuild_notices
    clear_votes(conn)                                        # added again below, once the other votes are in place
    stats["ordinance_votes_redated"] = redate_certified_ordinances(conn)
    stats["member_rows"] = sync_member_tables(conn)
    # re-posted copies (portal + archive, "Adopt" = "Intro" again): count and search each document once
    dedupe = boc_dedupe.run(conn, rebuild_dates=False)       # minutes votes are rebuilt below for every date
    stats.update({f"dedupe_{k}": v for k, v in dedupe.items()})
    copies = boc_dedupe.copy_files(conn)
    rows = conn.execute("SELECT source_file, meeting_date, document_type, title, sha256 FROM processed_files "
                        "WHERE document_type != 'law' ORDER BY meeting_date").fetchall()
    known_by_year: dict[int, KnownMeasures] = {}
    for src, md, dtype, title, sha in rows:
        pages = _pages_from_db(conn, src)
        mdate = _date(md)
        year = mdate.year if mdate else None
        page_measure: dict[int, str] = {}
        if dtype in ("resolution", "ordinance"):
            known = None
            if dtype == "resolution" and mdate:
                if mdate.year not in known_by_year:
                    known_by_year[mdate.year] = known_measure_ids(conn, mdate.year)
                known = known_by_year[mdate.year]
            page_measure, _ = page_measures(pages, DocumentType(dtype), year, known=known, packet_date=mdate)
        if src in copies:      # a copy keeps its pages and ordinance header, never a second set of derived rows
            if dtype == "ordinance":
                store_ordinance_headers(conn, parse_ordinance_headers(src, pages, title or src), src)
            conn.commit()
            continue
        if dtype == "agenda":
            store_agenda(conn, src, mdate, parse_agenda(pages))
            stats["agendas"] += 1
        if dtype == "ordinance":
            stats["ordinance_headers"] = stats.get("ordinance_headers", 0) + store_ordinance_headers(
                conn, parse_ordinance_headers(src, pages, title or src), src)
        elif dtype == "minutes":      # ordinances printed in full inside the minutes (2010-2015)
            stats["minutes_ordinance_headers"] = stats.get("minutes_ordinance_headers", 0) + store_ordinance_headers(
                conn, parse_minutes_ordinance_headers(src, pages), src)
        store_citations(conn, src, md, extract_citations(pages), page_measure)
        stats["citation_files"] += 1
        if chunks:
            meta = DocumentMeta(source_file=src, meeting_date=mdate, document_type=DocumentType(dtype), title=title or "")
            doc = ExtractedDocument(meta=meta, sha256=sha, pages=pages)  # chunk ids derive from the file hash
            index_chunks(conn, src, build_chunks(doc, page_measure))
            stats["chunk_files"] += 1
        conn.commit()
    # the final agendas filed with the minutes (2014-2016): what the posted agendas, all stored by now, do not list
    for src, md, dtype, *_ in rows:
        if dtype == "minutes" and src not in copies:
            stats["bound_agenda_items"] = stats.get("bound_agenda_items", 0) + store_bound_agenda(conn, src, _date(md), _pages_from_db(conn, src))
    conn.commit()
    stats["resolution_dates_redated"] = len(redate_certified_resolutions(conn))   # after the agendas, before the
    conn.commit()                                                                  # minutes votes that defer to them
    # every date with minutes or signed forms (a form's votes are dated by its certification: 2018-12-20's ordinances)
    for (md,) in conn.execute("SELECT meeting_date FROM processed_files WHERE document_type IN ('minutes', 'resolution') "
                              "AND meeting_date IS NOT NULL UNION SELECT meeting_date FROM votes WHERE "
                              "vote_basis = 'certified_grid' AND meeting_date IS NOT NULL ORDER BY 1").fetchall():
        stats["transcript_votes"] += rebuild_minutes_votes(conn, dt.date.fromisoformat(md))
        stats["minutes_dates"] += 1
        conn.commit()
    # the Clerk's legal notices: ordinances introduced and adopted, contracts awarded, and the roll calls only they print
    stats.update({f"notices_{k}": v for k, v in rebuild_notices(conn).items()})
    stats.update({f"bill_lines_{k}": v for k, v in apply_corrections(conn).items()})
    # what was said and written at each abstention and each vote against
    from boc_words import rebuild as rebuild_words
    stats.update({f"words_{k}": v for k, v in rebuild_words(conn).items()})
    # the Mayor's and commissioner's lines in the Planning Board's minutes (their own table, never the vote ledger)
    from boc_planning import build_member_records
    stats["planning_board_member_records"] = build_member_records(conn)
    # sentences in the other boards' records naming the Board or one of its members (their own table)
    from boc_boards import build_mentions
    stats["other_board_mentions"] = build_mentions(conn)
    # the Township website's roster of commissioners and list of mayors since 1912 (their own table)
    from boc_site import rebuild_roster
    stats["township_roster"] = rebuild_roster(conn)
    if chunks:   # everything derivable from page text is now current with the code
        stored_fingerprint(conn)
        conn.execute("INSERT OR REPLACE INTO kb_meta (key, value) VALUES ('derive_fingerprint', ?)",
                     (derive_fingerprint(),))
        conn.commit()
    return stats


def persist(conn: sqlite3.Connection, a: Analysis, source_url: str | None = None) -> dict[str, int]:
    """Write one analysed document. Idempotent per source_file."""
    m, doc = a.doc.meta, a.doc
    src, mdate = m.source_file, m.meeting_date
    stats = {"pages": len(doc.pages), "ocr_pages": sum(p.ocr for p in doc.pages)}
    conn.execute("DELETE FROM pages WHERE source_file = ?", (src,))
    conn.executemany("INSERT INTO pages VALUES (?,?,?,?)",
                     [(src, p.page_number, p.text, int(p.ocr)) for p in doc.pages])
    affected_dates: set[dt.date] = set()
    if m.document_type == DocumentType.MINUTES:
        stats["agenda_items"] = store_bound_agenda(conn, src, mdate, doc.pages)
    if m.document_type == DocumentType.AGENDA:
        store_agenda(conn, src, mdate, a.agenda)
        stats["agenda_items"] = len(a.agenda)
        for (minutes,) in conn.execute("SELECT source_file FROM processed_files WHERE document_type = 'minutes' AND meeting_date = ? "
                                       "AND source_file NOT IN (SELECT source_file FROM document_copies)", (mdate.isoformat() if mdate else None,)).fetchall():
            store_bound_agenda(conn, minutes, mdate, _pages_from_db(conn, minutes))      # against the agenda just stored
        if mdate:
            affected_dates.add(mdate)
    elif a.certified is not None:
        action = "adoption"
        if m.document_type == DocumentType.ORDINANCE and re.search(r"intro", m.title, re.I):
            action = "introduction"
        stats["certified_votes"] = store_certified(conn, src, mdate, a.certified, load_agenda(conn, mdate), action,
                                                   primary=m.document_type != DocumentType.MINUTES)
        affected_dates |= set(a.certified.cert_dates.values()) | ({mdate} if mdate else set())
    if a.bill_list is not None:
        stats["payments"] = store_bill_list(conn, src, mdate, a.bill_list)
    if m.document_type == DocumentType.ORDINANCE:
        stats["ordinance_headers"] = store_ordinance_headers(conn, parse_ordinance_headers(src, doc.pages, m.title or src), src)
    elif m.document_type == DocumentType.MINUTES:
        stats["ordinance_headers"] = store_ordinance_headers(conn, parse_minutes_ordinance_headers(src, doc.pages), src)
    stats["citations"] = store_citations(conn, src, mdate.isoformat() if mdate else None, a.citations, a.page_measure)
    index_chunks(conn, src, a.chunks)
    stats["chunks"] = len(a.chunks)
    fmt = "transcript" if a.transcript else "text"
    conn.execute(
        "INSERT OR REPLACE INTO processed_files (sha256, source_file, source_url, meeting_date, document_type, title,"
        " page_count, ocr_pages, doc_format) VALUES (?,?,?,?,?,?,?,?,?)",
        (doc.sha256, src, source_url, mdate.isoformat() if mdate else None, m.document_type.value, m.title,
         len(doc.pages), stats["ocr_pages"], fmt))
    if m.document_type == DocumentType.MINUTES and mdate:
        affected_dates.add(mdate)
    for d in affected_dates:
        stats["transcript_votes"] = stats.get("transcript_votes", 0) + rebuild_minutes_votes(conn, d)
    conn.commit()
    return stats


def already_processed(conn: sqlite3.Connection, sha: str) -> bool:
    return conn.execute("SELECT 1 FROM processed_files WHERE sha256 = ?", (sha,)).fetchone() is not None


def ingest_file(path: Path, meta: DocumentMeta, conn: sqlite3.Connection | None = None,
                source_url: str | None = None) -> dict[str, int] | None:
    """Ingest a single PDF unless an identical file (same SHA-256) was already ingested."""
    conn = conn or connect()
    if already_processed(conn, sha256_file(path)):
        log.info("skip (already ingested): %s", path.name)
        return None
    return persist(conn, analyze(path, meta), source_url)


def reread(files: list[str], conn: sqlite3.Connection | None = None) -> dict[str, dict[str, int]]:
    """Read ingested files again from their PDFs with the current code (text, OCR, grids, type) and replace
    everything derived from them. For an extraction fix; parser fixes only need ``--rederive``."""
    conn = conn or connect()
    out = {}
    for src in files:
        row = conn.execute("SELECT meeting_date, document_type, title, source_url FROM processed_files WHERE "
                           "source_file = ?", (src,)).fetchone()
        path = Path(get_settings().pdf_dir) / src
        if row is None or not path.exists():
            raise FileNotFoundError(f"{src}: not ingested, or its PDF is not in {get_settings().pdf_dir}")
        label = src.split("_")[1]          # the link's own label, which the file name keeps
        dtype = label if label in {t.value for t in DocumentType} else row[1]
        a = analyze(path, DocumentMeta(source_file=src, meeting_date=_date(row[0]), document_type=DocumentType(dtype),
                                       title=row[2] or ""))
        # what the file gave under its old type or date
        conn.execute("DELETE FROM agenda_items WHERE source_file = ?", (src,))
        conn.execute("DELETE FROM votes WHERE source_file = ?", (src,))
        conn.execute("DELETE FROM vote_exceptions WHERE source_file = ?", (src,))
        conn.execute("DELETE FROM spoken_votes WHERE source_file = ?", (src,))
        out[src] = persist(conn, a, row[3])
        if row[0] and _date(row[0]) != a.doc.meta.meeting_date:
            rebuild_minutes_votes(conn, _date(row[0]))
            conn.commit()
    return out


# ---------------------------------------------------------------------------
# Bulk
# ---------------------------------------------------------------------------

def _worker_init() -> None:
    os.environ["OMP_THREAD_LIMIT"] = "1"
    os.environ["BOC_OCR_WORKERS"] = "1"
    get_settings.cache_clear()  # forked workers must re-read settings with 1 OCR thread each


def pending_documents(conn: sqlite3.Connection) -> list[tuple[Path, DocumentMeta, str]]:
    s = get_settings()
    rows = conn.execute(
        "SELECT r.url, r.local_file, r.meeting_date, r.doc_type, r.title, r.meeting_id, r.sha256 "
        "FROM remote_documents r WHERE r.status = 'downloaded' "
        "AND r.sha256 NOT IN (SELECT sha256 FROM processed_files)").fetchall()
    out = []
    for url, local, mdate, dtype, title, mid, sha in rows:
        meta = DocumentMeta(source_file=local, meeting_date=_date(mdate), document_type=DocumentType(dtype),
                            title=title or "", source_url=url, meeting_id=mid)
        out.append((Path(s.pdf_dir) / local, meta, url))
    out.sort(key=lambda x: (x[1].meeting_date or dt.date.min, TYPE_PRIORITY.get(x[1].document_type.value, 3)))
    return out


def ingest_all(workers: int = 3, limit: int | None = None, types: set[str] | None = None) -> dict[str, int]:
    """Ingest every downloaded, not-yet-ingested document (optionally only some types).
    Workers are recycled every 20 documents so long OCR runs keep a flat memory profile."""
    conn = connect()
    todo = [t for t in pending_documents(conn) if not types or t[1].document_type.value in types][: limit or None]
    totals = {"documents": 0, "failed": 0}
    log.warning("ingesting %d documents with %d workers", len(todo), workers)
    with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init, max_tasks_per_child=20) as pool:
        futs = {pool.submit(analyze, p, m): (p, m, u) for p, m, u in todo}
        for fut in as_completed(futs):
            p, m, u = futs[fut]
            try:
                stats = persist(conn, fut.result(), u)
                totals["documents"] += 1
                for k, v in stats.items():
                    totals[k] = totals.get(k, 0) + v
            except Exception as e:
                totals["failed"] += 1
                conn.rollback()
                conn.execute("CREATE TABLE IF NOT EXISTS ingest_failures (source_file TEXT PRIMARY KEY, error TEXT, at TEXT)")
                conn.execute("INSERT OR REPLACE INTO ingest_failures VALUES (?,?,datetime('now'))", (m.source_file, str(e)[:500]))
                conn.commit()
                log.error("failed %s: %s", m.source_file, e)
            if totals["documents"] % 25 == 0:
                log.warning("progress %d/%d %s", totals["documents"], len(todo), totals)
    if totals["documents"]:
        # a newly posted file may repeat one already stored under another name
        totals["dedupe_rows_removed"] = boc_dedupe.run(conn)["votes_rows_removed"]
    return totals


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", type=Path)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--types", help="comma-separated document types to ingest (default: all)")
    ap.add_argument("--rederive", action="store_true",
                    help="recompute agenda items, citations and transcript votes from stored text (no OCR)")
    ap.add_argument("--chunks", action="store_true", help="with --rederive, also rebuild search chunks")
    ap.add_argument("--refresh-text", action="store_true",
                    help="re-read text layers with the current extractor (no OCR); then run --rederive --chunks")
    ap.add_argument("--repair-grid-names", action="store_true",
                    help="re-attribute certified grid votes whose column header OCR is not a member's name")
    ap.add_argument("--typed-minutes-only", action="store_true",
                    help="with --refresh-text, only minutes stored as typed text")
    ap.add_argument("--minutes-grids", action="store_true",
                    help="read the certified vote grids filed with already-ingested minutes")
    ap.add_argument("--regrid", nargs="*", metavar="SOURCE_FILE",
                    help="read the vote grids of these ingested files again (none named: every file whose grid "
                         "reading looks incomplete); then run --rederive --chunks")
    ap.add_argument("--reread", nargs="+", metavar="SOURCE_FILE",
                    help="read these ingested files again from their PDFs (after an extraction fix)")
    ap.add_argument("--date", type=dt.date.fromisoformat)
    ap.add_argument("--type", default="other", choices=[t.value for t in DocumentType])
    ap.add_argument("--title", default="")
    args = ap.parse_args()
    if args.repair_grid_names:
        print(repair_grid_names())
    elif args.refresh_text:
        print(refresh_text(workers=args.workers, typed_minutes_only=args.typed_minutes_only))
    elif args.minutes_grids:
        print(minutes_grids(workers=args.workers))
    elif args.reread:
        print(reread(args.reread))
    elif args.regrid is not None:
        print(regrid(files=args.regrid or None, workers=args.workers))
    elif args.rederive:
        print(rederive(chunks=args.chunks))
    elif args.all:
        print(ingest_all(args.workers, args.limit, set(args.types.split(",")) if args.types else None))
    elif args.file:
        meta = DocumentMeta(source_file=args.file.name, meeting_date=args.date,
                            document_type=DocumentType(args.type), title=args.title or args.file.stem)
        print(ingest_file(args.file, meta))
    else:
        ap.print_help()
