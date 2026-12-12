"""Structured vote ledger: extracts every roll-call vote into SQLite.

Three evidence sources, in order of authority:

1. **Certified "Record of Vote" grids** printed on adopted resolutions and ordinances
   (a table of Yes / No / Not Voting / Absent-Excused rows by commissioner columns).
   The X marks are read from the rendered page image by locating the table's ruled
   lines and measuring ink in each cell, so it works for scanned and digital PDFs.
2. **Transcript roll calls** in the minutes ("MADAM CLERK: Commissioner Evans?" /
   "COMMISSIONER EVANS: Aye."). Used for ordinances, minutes approvals, and any
   measure without a certified grid.
3. Anything that cannot be normalized with certainty goes to ``vote_exceptions``
   (e.g. "(No audible response)", a blank grid column, or a transcript/grid conflict)
   and is never counted as a vote.

Votes are normalized strictly to AYE / NAY / ABSTAIN / ABSENT.
"""

from __future__ import annotations

import datetime as dt
import difflib
import logging
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from boc_members import ALL_KEYS, SUFFIXED, grid_roster, snap_member
from boc_models import DocumentType, PageText, VoteRecord, VoteValue

log = logging.getLogger(__name__)

STOPWORDS = set(
    """the and for with from that this into upon under over their there which while where
    township nutley county essex state jersey board commissioners commissioner mayor resolution
    resolutions authorize authorizing contract award total exceed through january february march
    april may june july august september october november december services service""".split()
)

# ---------------------------------------------------------------------------
# Names
# ---------------------------------------------------------------------------

_SUFFIXES = {"III", "II", "IV", "JR", "SR", "ILL", "LLL", "Ill".upper()}
_TITLES = {"COMMISSIONER", "MAYOR", "DEPUTY", "MR", "MRS", "MS", "DR"}


# Words after a name that are not part of it: how the member attended ('(Zoom)', '(Teleconference)').
_ATTENDANCE_WORDS = {"ZOOM", "TELECONFERENCE", "TELECANFERENCE", "TELEPHONE", "TELEPHONIC", "TELEPHONICALLY",
                     "PHONE", "VIA", "REMOTE", "REMOTELY", "VIRTUAL", "VIRTUALLY", "WEBINAR", "CONFERENCE", "CALL"}
# An OCR'd 'III' after 'Kelly,': 'HI', 'HIT', 'TIT', 'IIT', 'LIT', 'Hl' ...
_SUFFIX_OCR = re.compile(r"^[IHTLFEUYJ1]{1,4}$")


def surname(text: str) -> str:
    """'Mayor John V. Kelly, III' -> 'KELLY'; 'Commissioner Thomas J. Evans' -> 'EVANS';
    'Commissioner Tucci (Zoom)' -> 'TUCCI'; an OCR'd suffix ('Kelly, HIT') is dropped."""
    t = re.sub(r"[^A-Za-z,.' -]", " ", text).upper()
    t = re.sub(r",\s*(I{1,3}|IV|ILL|LLL|JR|SR)\.?\s*$", "", t.strip())   # 'Kelly, III' -> 'Kelly'
    t = t.replace(",", " ").replace(".", ". ")                           # 'G.TUCCI' -> 'G. TUCCI'
    toks = [re.sub(r"'S$", "", w.strip(".'")) for w in t.split()]          # possessive: "Tucci's absent"
    toks = [w for w in toks if w and w not in _SUFFIXES and w not in _TITLES and len(w) > 1]
    while len(toks) > 1 and (toks[-1] in _ATTENDANCE_WORDS or (len(toks[-1]) <= 4 and _SUFFIX_OCR.match(toks[-1]))):
        toks.pop()
    return toks[-1] if toks else ""


def resolve_grid_columns(cols: list[str], roster: set[str], exact: bool) -> list[str]:
    """Member for each column header read from a Record of Vote table. An OCR'd name close to a possible
    member is that member; when exactly one header is unreadable and exactly one member of the sitting
    Board (``exact``) is otherwise unaccounted for, that column is theirs. A header still unknown, or two
    columns read as the same member, become '?<text>': reported, never stored as a member's vote."""
    if not roster:
        return cols
    out = []
    for c in cols:
        if not c or c in roster:
            out.append(c)
            continue
        best = difflib.get_close_matches(c, sorted(roster), n=2, cutoff=0.6)
        out.append(best[0] if len(best) == 1 or (best and difflib.SequenceMatcher(None, c, best[0]).ratio() >= 0.75)
                   else c)
    for i, c in enumerate(out):                    # 'Kelly, III' read as just 'HIT': the suffix names him
        if c and c not in roster and _SUFFIX_OCR.match(c):
            cand = [k for k in SUFFIXED if k in roster and k not in out]
            if len(cand) == 1:
                out[i] = cand[0]
    named = [c for c in out if c]
    dup = {c for c in named if named.count(c) > 1}
    out = [("?" + c if c in dup else c) for c in out]
    unknown = [i for i, c in enumerate(out) if c and c not in roster]
    missing = roster - {c for c in out if c in roster}
    if exact and len(unknown) == 1 and len(missing) == 1:
        out[unknown[0]] = next(iter(missing))
    return [c if not c or c in roster or c.startswith("?") else "?" + c for c in out]


def match_roster(name: str, roster: set[str]) -> str:
    """Snap an OCR'd surname onto a known roster name when it is a close match."""
    if not roster or name in roster:
        return name
    best = difflib.get_close_matches(name, sorted(roster), n=1, cutoff=0.75)
    return best[0] if best else name


# ---------------------------------------------------------------------------
# Agenda parsing
# ---------------------------------------------------------------------------

@dataclass
class AgendaItem:
    measure_id: str          # 'RES 275-26' | 'ORD 3626'
    item_type: str           # resolution | ordinance_intro | ordinance_adopt
    sponsor: str
    description: str
    page_number: int


_AGENDA_NOISE = re.compile(r"^(EP/RMC.*|Agenda\s*[-–].*|Page\s*\|.*|=== PAGE.*)$", re.I)
_SECTION = re.compile(r"^[A-Z][A-Z ()'/&,.-]{3,}:\s*(\([^)]*\))?\s*$")
_RES_ITEM = re.compile(r"^No\.?\s*(\d{1,3}[A-Z]?)\s*-\s*(\d{2})\s*/?\s*(.*)$", re.I)
_ORD_ITEM = re.compile(r"^ORDINANCE\s+NO\.?\s*(\d{3,5})\s*/?\s*(.*)$", re.I)
_SPONSOR = re.compile(r"^(Commissioner|Mayor|Deputy Mayor)\s+([A-Z][A-Za-z.' ]+?(?:,\s*I{1,3})?)\s*:?\s*\(\d*\)\s*$")
_SPONSOR_BARE = re.compile(r"^(Commissioner|Mayor|Deputy Mayor)\s+((?:[A-Z][a-z.']+\s+){0,2}[A-Z][a-z']+(?:,\s*I{1,3})?)\s*:?\s*$")


def res_id(num: str, yy: str) -> str:
    """'RES 91A-08' from '091a' and '08': leading zeros dropped, a late-addition letter kept."""
    n = num.strip().upper()
    return f"RES {n.lstrip('0') or '0'}-{yy}" if n[:1].isdigit() else f"RES {n}-{yy}"


def parse_agenda(pages: list[PageText]) -> list[AgendaItem]:
    lines: list[tuple[int, str]] = []
    for p in pages:
        for ln in p.text.splitlines():
            ln = ln.strip().lstrip("❖•▪").strip()
            if ln and not _AGENDA_NOISE.match(ln):
                lines.append((p.page_number, ln))

    items: list[AgendaItem] = []
    section = ""
    sponsor = ""
    cur: AgendaItem | None = None

    def flush() -> None:
        nonlocal cur
        if cur:
            cur.description = re.sub(r"\s+", " ", cur.description).strip(" /")
            items.append(cur)
        cur = None

    for page, ln in lines:
        up = ln.upper()
        if _SECTION.match(ln) and not _ORD_ITEM.match(ln):
            flush()
            if "INTRODUCTION" in up:
                section = "ordinance_intro"
            elif "SECOND READING" in up:
                section = "ordinance_adopt"
            elif up.startswith("RESOLUTION"):
                section = "resolution"
            else:
                section = ""
            continue
        m = _SPONSOR.match(ln) or _SPONSOR_BARE.match(ln)
        if m and section == "resolution":
            flush()
            sponsor = surname(m.group(2))
            continue
        if section == "resolution" and re.fullmatch(r"none\.?", ln, re.I):
            flush()
            continue
        if section == "resolution":
            m = _RES_ITEM.match(ln)
            if m:
                flush()
                cur = AgendaItem(res_id(m.group(1), m.group(2)), "resolution", sponsor, m.group(3), page)
                continue
        if section.startswith("ordinance"):
            m = _ORD_ITEM.match(ln)
            if m:
                flush()
                spons = ", ".join(surname(s) for s in re.split(r"\bAND\b|ALONG WITH", m.group(2), flags=re.I) if surname(s))
                cur = AgendaItem(f"ORD {m.group(1)}", section, spons, "", page)
                continue
        if cur:
            cur.description += " " + ln
    flush()
    return items


# ---------------------------------------------------------------------------
# Certified Record-of-Vote grid reader
# ---------------------------------------------------------------------------

GRID_TRIGGER = re.compile(r"Record of|Absent\s*/\s*Excused|Not Voting", re.I)
INK_THRESHOLD = 0.0025


@dataclass
class GridRead:
    page_number: int
    columns: list[str]                       # surnames, left to right
    marks: dict[str, list[VoteValue]]        # surname -> values marked
    blank: bool


def _runs(idx: np.ndarray, gap: int = 3) -> list[int]:
    out: list[list[int]] = []
    for i in idx.tolist():
        if out and i - out[-1][1] <= gap:
            out[-1][1] = i
        else:
            out.append([i, i])
    return [(a + b) // 2 for a, b in out]


def _dilate(mask: np.ndarray, k: int, axis: int) -> np.ndarray:
    out = mask.copy()
    for s in range(1, k + 1):
        if axis == 0:
            out[s:] |= mask[:-s]
            out[:-s] |= mask[s:]
        else:
            out[:, s:] |= mask[:, :-s]
            out[:, :-s] |= mask[:, s:]
    return out


def _ink_threshold(gray: np.ndarray) -> int:
    """Otsu threshold, clamped so faint scans still register ruled lines and marks."""
    hist = np.bincount(gray.ravel(), minlength=256).astype(float)
    total = hist.sum()
    sum_all = (np.arange(256) * hist).sum()
    w0 = sum0 = 0.0
    best, best_t = -1.0, 150
    for t in range(256):
        w0 += hist[t]
        if w0 == 0 or w0 == total:
            continue
        sum0 += t * hist[t]
        m0, m1 = sum0 / w0, (sum_all - sum0) / (total - w0)
        between = w0 * (total - w0) * (m0 - m1) ** 2
        if between > best:
            best, best_t = between, t
    return int(min(200, max(130, best_t)))


def _longest_run(mask: np.ndarray) -> np.ndarray:
    """Length of the longest run of True values in each row of a 2-D boolean array."""
    m = np.pad(mask.astype(np.int8), ((0, 0), (1, 1)))
    d = np.diff(m, axis=1)
    out = np.zeros(mask.shape[0], dtype=int)
    rows_s, cols_s = np.where(d == 1)
    rows_e, cols_e = np.where(d == -1)
    if len(rows_s):
        lengths = cols_e - cols_s
        np.maximum.at(out, rows_s, lengths)
    return out


def _label_value(text: str) -> VoteValue | None:
    t = re.sub(r"[^a-z/ ]", "", text.lower()).strip()
    if t.startswith("yes") or t.startswith("aye"):
        return VoteValue.AYE
    if t.startswith("not") or "abstain" in t:
        return VoteValue.ABSTAIN
    if t.startswith("absent") or "excused" in t:
        return VoteValue.ABSENT
    if t.startswith("no") or t.startswith("nay"):
        return VoteValue.NAY
    return None


def read_vote_grid(image, roster: set[str] | None = None, page_number: int = 0,
                   exact_roster: bool = False) -> GridRead | None:
    """Locate a Record-of-Vote table in a page image and read its marks.

    Returns None if no table that passes validation is found.
    """
    import pytesseract

    gray = np.asarray(image.convert("L"))
    dark = gray < _ink_threshold(gray)
    H, W = dark.shape

    # Ruled lines are long continuous dark runs (text never is). A small dilation
    # tolerates scan skew and broken strokes.
    hrun = _longest_run(_dilate(_dilate(dark, 2, axis=0), 3, axis=1))
    hlines = _runs(np.where(hrun > 0.45 * W)[0], gap=max(3, H // 400))
    # Find runs of >=5 horizontal lines with plausible row spacing; take the lowest one.
    seqs: list[list[int]] = []
    cur: list[int] = []
    for y in hlines:
        if cur and not (25 <= y - cur[-1] <= 0.15 * H):
            if len(cur) >= 5:
                seqs.append(cur)
            cur = []
        cur.append(y)
    if len(cur) >= 5:
        seqs.append(cur)
    for hl in reversed(seqs):
        top, bot = hl[0], hl[-1]
        band = _dilate(_dilate(dark[top:bot], 2, axis=1), 3, axis=0)
        vrun = _longest_run(band.T)
        vl = _runs(np.where(vrun > 0.8 * (bot - top))[0], gap=max(3, W // 400))
        if len(vl) < 3:
            continue

        def crop(x0: int, y0: int, x1: int, y1: int, pad: int = 6):
            return image.crop((x0 + pad, y0 + pad, max(x0 + pad + 1, x1 - pad), max(y0 + pad + 1, y1 - pad)))

        # Row labels (first column) must read as Yes / No / Not Voting / Absent.
        row_values: list[VoteValue | None] = []
        for r in range(1, len(hl) - 1):
            txt = pytesseract.image_to_string(crop(vl[0], hl[r], vl[1], hl[r + 1]), config="--psm 7")
            row_values.append(_label_value(txt))
        known = [v for v in row_values if v]
        if len(known) < 2:
            if len(hl) - 2 == 4:  # standard 4-row layout but labels unreadable
                row_values = [VoteValue.AYE, VoteValue.NAY, VoteValue.ABSTAIN, VoteValue.ABSENT]
            else:
                continue

        cols: list[str] = []
        for c in range(1, len(vl) - 1):
            txt = pytesseract.image_to_string(crop(vl[c], hl[0], vl[c + 1], hl[1]), config="--psm 6")
            if not re.search(r"commiss|mayor", txt, re.I):
                cols.append("")
                continue
            cols.append(surname(txt.replace("\n", " ")) or "?")
        if sum(1 for c in cols if c) < 3:
            continue
        cols = resolve_grid_columns(cols, roster or set(), exact_roster)

        marks: dict[str, list[VoteValue]] = {}
        any_mark = False
        for ci, name in enumerate(cols, start=1):
            if not name:
                continue
            vals: list[VoteValue] = []
            for ri in range(1, len(hl) - 1):
                y0, y1, x0, x1 = hl[ri], hl[ri + 1], vl[ci], vl[ci + 1]
                # Marks are centred; measuring only the middle of the cell keeps skewed
                # borders and stray signature strokes out.
                my, mx = (y1 - y0) // 5, (x1 - x0) // 4
                cell = dark[y0 + my : y1 - my, x0 + mx : x1 - mx]
                if cell.size and cell.mean() > INK_THRESHOLD and row_values[ri - 1]:
                    vals.append(row_values[ri - 1])  # type: ignore[arg-type]
            marks[name] = vals
            any_mark = any_mark or bool(vals)
        return GridRead(page_number, [c for c in cols if c], marks, blank=not any_mark)
    return None


# ---------------------------------------------------------------------------
# Certified documents (resolutions / adopted ordinances)
# ---------------------------------------------------------------------------

_RES_HEADER = re.compile(r"\bNo\.?\s*[:#]?\s*(\d{1,3}[A-Z]?)\s*-\s*(\d{2})\b")
_ORD_HEADER = re.compile(r"ORDINANCE\s*(?:NO\.?|#)\s*_*\s*(\d{3,5})", re.I)


@dataclass
class CertifiedVote:
    measure_id: str
    page_number: int
    commissioner: str
    vote: VoteValue


@dataclass
class Exception_:
    page_number: int
    measure_id: str | None
    commissioner: str | None
    raw_text: str
    reason: str
    meeting_date: dt.date | None = None     # the sitting, when not the file's own meeting date


@dataclass
class CertifiedResult:
    votes: list[CertifiedVote] = field(default_factory=list)
    exceptions: list[Exception_] = field(default_factory=list)
    titles: dict[str, str] = field(default_factory=dict)
    cert_dates: dict[str, dt.date] = field(default_factory=dict)   # measure -> "meeting held" date
    continued: set[str] = field(default_factory=set)               # certified at a continued meeting


def _resolution_title(text_after_header: str) -> str:
    t = re.sub(r"\s+", " ", text_after_header).strip()
    m = re.search(r"(RESOLUTION [A-Z][A-Z ,'&()-]{10,200})", t)
    if m:
        return m.group(1).strip()[:240]
    m = re.search(r"((?:NOW, THEREFORE, )?BE IT (?:FURTHER )?RESOLVED.{20,240}?[.;])", t, re.I)
    if m:
        return m.group(1)[:240]
    return t[:200]


_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"], start=1)}
_CERT_DATE = re.compile(r"meeting\s+held\s*(?:on\s+)?[:,]?\s*([A-Za-z]{3,9})\.?\s*(\d{1,2})\s*[.,]?\s*(\d{4})", re.I)
_CERT_CONTINUED = re.compile(r"(?:continued|adjourned|reconvened)\s+meeting\s+held", re.I)
_CERT_PHRASE = re.compile(r"hereby\s+certify|Record\s+of|Absent\s*/\s*Excused|Not\s+Voting", re.I)


# An ordinance's running header when final passage was on a later day than the hearing:
# 'PUBLIC HEARING: DECEMBER 18, 2018 /ADOPTED DECEMBER 20, 2018' (ORD 3407-3409, continued meeting).
_ORD_ADOPTED = re.compile(r"(?im)^[^\n]{0,60}?(?:/|^)\s*ADOPTED\s*(?:ON)?\s*:?\s*([A-Za-z]{3,9})\.?\s*(\d{1,2})\s*[.,]?\s*(\d{4})")


def ordinance_adopted_date(text: str) -> dt.date | None:
    """The 'ADOPTED <date>' an ordinance's header gives (only the header form, never a reference to an
    earlier ordinance 'adopted February 1, 2022' in the body)."""
    head = "\n".join(text.splitlines()[:12])
    return parse_certification_date(head, _ORD_ADOPTED)


def parse_certification_date(text: str, pattern: re.Pattern[str] | None = None) -> dt.date | None:
    """'... at a regular meeting held October 6. 2026' -> date(2026, 10, 6)."""
    m = (pattern or _CERT_DATE).search(text)
    if not m:
        return None
    month = difflib.get_close_matches(m.group(1).lower(), list(_MONTHS), n=1, cutoff=0.7)
    if not month:
        return None
    try:
        return dt.date(int(m.group(3)), _MONTHS[month[0]], int(m.group(2)))
    except ValueError:
        return None


def page_measures(pages: list[PageText], doc_type: DocumentType, year: int | None = None,
                  attachments: bool = False) -> tuple[dict[int, str], dict[str, str]]:
    """Map each page of a resolutions/ordinance PDF to the measure printed on it.

    A resolution starts on a page whose header has "Introduced by / Seconded by ... No. NNN-YY";
    following pages belong to it until the next header. Returns (page -> measure_id, measure -> title).
    With ``attachments`` (forms filed after the minutes), a page that starts a new form but whose number
    cannot be read starts an unknown item instead of continuing the previous one, so its vote grid is
    never credited to the resolution before it.
    """
    out: dict[int, str] = {}
    titles: dict[str, str] = {}
    current: str | None = None
    yy = f"{year % 100:02d}" if year else None
    for p in pages:
        if attachments and _is_attachment_page(p):
            current = None
        if doc_type == DocumentType.ORDINANCE:
            m = _ORD_HEADER.search(p.text)
            if m:
                current = f"ORD {m.group(1)}"
                titles.setdefault(current, re.sub(r"\s+", " ", p.text[m.end():m.end() + 400]).strip()[:300])
        elif doc_type == DocumentType.RESOLUTION:
            head = p.text[:900]
            for m in _RES_HEADER.finditer(head):
                if yy and m.group(2) != yy:
                    continue
                if re.search(r"Seconded|Introduced", head, re.I):
                    current = res_id(m.group(1), m.group(2))
                    titles.setdefault(current, _resolution_title(head[m.end():] + p.text[900:1500]))
                break
        if current:
            out[p.page_number] = current
    return out, titles


def parse_certified_document(
    pdf_path: Path, pages: list[PageText], doc_type: DocumentType, roster: set[str] | None = None,
    dpi: int = 200, year: int | None = None, attachments: bool = False, render: set[int] | None = None,
    page_measure: tuple[dict[int, str], dict[str, str]] | None = None,
    meeting_date: dt.date | None = None,
) -> CertifiedResult:
    """Read every Record-of-Vote grid in a resolutions or ordinance PDF.

    Every page is checked for a ruled vote table (cheap line detection; OCR only runs on
    tables found), because OCR'd scans often garble the words "Record of Vote". ``render`` limits
    the image check to those page numbers (minutes packets: pages whose text shows a grid).
    """
    from pdf2image import convert_from_path

    res = CertifiedResult()
    pm, res.titles = page_measure or page_measures(pages, doc_type, year, attachments=attachments)
    for p in pages:
        if render is not None and p.page_number not in render:
            continue
        current = pm.get(p.page_number)
        if roster is None:                  # the Board that certified this page (its own date, else the packet's)
            page_roster, exact = grid_roster(parse_certification_date(p.text) or meeting_date)
        else:
            page_roster, exact = roster, True
        imgs = convert_from_path(str(pdf_path), dpi=dpi, first_page=p.page_number,
                                 last_page=p.page_number, grayscale=True)
        grid = read_vote_grid(imgs[0], page_roster, p.page_number, exact) if imgs else None
        if grid is None:
            if GRID_TRIGGER.search(p.text):
                res.exceptions.append(Exception_(p.page_number, current, None,
                                                 "Record of Vote table not readable", "grid_unreadable"))
            continue
        if current is None:
            res.exceptions.append(Exception_(p.page_number, None, None,
                                             "Vote grid found but measure number not identified", "grid_unassigned"))
            continue
        cert = parse_certification_date(p.text)
        if cert:
            res.cert_dates[current] = cert
            if _CERT_CONTINUED.search(p.text):
                res.continued.add(current)
        elif doc_type == DocumentType.ORDINANCE and (adopted := ordinance_adopted_date(p.text)):
            res.cert_dates[current] = adopted        # final passage at a continued meeting
            res.continued.add(current)
        if grid.blank:
            res.exceptions.append(Exception_(p.page_number, current, None,
                                             "Record of Vote table is blank (posted before certification)", "grid_blank"))
            continue
        for name, vals in grid.marks.items():
            if name.startswith("?"):
                res.exceptions.append(Exception_(p.page_number, current, None,
                                                 f"column header read as {name[1:]!r} is not a member of the Board "
                                                 f"(marks: {[v.value for v in vals]})", "grid_column_unidentified"))
                continue
            if len(vals) == 1:
                res.votes.append(CertifiedVote(current, p.page_number, name, vals[0]))
            else:
                res.exceptions.append(Exception_(p.page_number, current, name,
                                                 f"{len(vals)} marks in column: {[v.value for v in vals]}",
                                                 "grid_column_ambiguous" if vals else "grid_column_blank"))
    return res


_GRID_TEXT = re.compile(r"record\s*of\s*vot|not\s*voting|absent\s*[/!l1|]?\s*e?x?cused|abs\w*\s*/\s*ex\w*", re.I)
_OCR_DIGIT = "0-9OoIl|"
# The form's number field: 'No. 40-11_oo_oo', 'N o. _98-11_', 'No. 306-10_o', 'No 241-1 O', 'No. 31 3-10' (OCR'd scans).
_FORM_NUMBER = re.compile(r"(?<![A-Za-z0-9])(?P<num>[0-9](?:[ ]?[" + _OCR_DIGIT + r"]){0,2}[A-H]?)[\s_]*[-–][\s_]*"
                          r"(?P<yy>[" + _OCR_DIGIT + r"][ ]?[" + _OCR_DIGIT + r"])(?![0-9])")
_FORM_CLEAN = re.compile(r"\bNo\.?\s*(\d{1,3}[A-H]?)-(\d{2})(?=[\s_]|$)")
_FORM_BODY = re.compile(r"WHEREAS|BE\s+IT\b|NOW,?\s+THEREFORE|\bRESOLUTION\b", re.I)
_BODY_RES_NO = re.compile(r"(?im)(?:\bResolution\s*(?:No\.?|Number|#)\s*|^\s*No\.?\s*)(\d{1,3}[A-H]?)\s*-\s*(\d{2})(?!\d)")


def _ocr_digits(s: str) -> str:
    return re.sub(r"\s", "", s).translate(str.maketrans("OoIl|", "00111"))


def form_number(text: str, yys: set[str]) -> tuple[str | None, bool]:
    """The resolution number in a filed form's 'Seconded by: ... No. NNN-YY' field, and whether it was
    read cleanly (plain digits right after 'No.'). Only the header line is read, never the body, and the
    two-digit year must be one of ``yys``."""
    head = text[:900]
    sec = re.search(r"Seconded", head, re.I)
    if not sec:
        return None, False
    seg = head[sec.start(): sec.start() + 260]
    stop = _FORM_BODY.search(seg)
    if stop:
        seg = seg[: stop.start()]
    clean = _FORM_CLEAN.search(seg)
    if clean and clean.group(2) in yys:
        return res_id(clean.group(1), clean.group(2)), True
    no = re.search(r"\bN\s?[o0]\b\s?\.?", seg)
    for m in _FORM_NUMBER.finditer(seg[no.end():] if no else seg):
        num, y2 = _ocr_digits(m.group("num")), _ocr_digits(m.group("yy"))
        if re.fullmatch(r"\d{1,3}[A-H]?", num) and y2 in yys:
            return res_id(num, y2), False
    return None, False


def known_measure_ids(conn: sqlite3.Connection, year: int) -> dict[dt.date, set[str]]:
    """Measures each meeting of ``year`` (and the year before) is known to have taken up, from records other
    than the filed forms: the agenda, the votes read from the minutes text, and resolution numbers the
    minutes text names."""
    lo, hi = f"{year - 1}-01-01", f"{year}-12-31"
    out: dict[dt.date, set[str]] = {}
    for d, mid in conn.execute("SELECT meeting_date, measure_id FROM agenda_items WHERE meeting_date BETWEEN ? AND ? "
                               "AND measure_id IS NOT NULL", (lo, hi)):
        out.setdefault(dt.date.fromisoformat(d), set()).add(mid)
    for d, mid in conn.execute("SELECT DISTINCT meeting_date, measure_id FROM votes WHERE meeting_date BETWEEN ? AND ? "
                               "AND vote_basis != 'certified_grid'", (lo, hi)):
        out.setdefault(dt.date.fromisoformat(d), set()).add(mid)
    for src, d in conn.execute("SELECT source_file, meeting_date FROM processed_files WHERE document_type = 'minutes' "
                               "AND meeting_date BETWEEN ? AND ?", (lo, hi)).fetchall():
        pages = [PageText(page_number=r[0], text=r[1], ocr=bool(r[2])) for r in conn.execute(
            "SELECT page_number, text, ocr FROM pages WHERE source_file = ? ORDER BY page_number", (src,))]
        ids = out.setdefault(dt.date.fromisoformat(d), set())
        for p in minutes_body_pages(pages):
            ids.update(res_id(m.group(1), m.group(2)) for m in _BODY_RES_NO.finditer(p.text))
    return out


def attachment_measures(pages: list[PageText], year: int | None, packet_date: dt.date | None = None,
                        known: dict[dt.date, set[str]] | None = None
                        ) -> tuple[dict[int, str], dict[str, str], list[Exception_]]:
    """Which resolution each filed form page belongs to. The number is read from the form's header
    (allowing for the underscores and OCR slips of the scans) and must carry the meeting's year (or its
    certification's). A clean reading is taken as printed; a reading that needed OCR repairs must also be
    a measure the agenda or minutes of the certified meeting (or of the packet's meeting) name. A form
    whose number is not confirmed starts an unknown item: its grid is reported, never credited to the
    resolution before it."""
    yys = {f"{year % 100:02d}"} if year else set()
    starts = [i for i, p in enumerate(pages) if _is_attachment_page(p)]
    out: dict[int, str] = {}
    titles: dict[str, str] = {}
    notes: list[Exception_] = []
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(pages)
        seg = pages[i:end]
        cert = next((d for q in seg if (d := parse_certification_date(q.text))), None)
        allowed = yys | ({f"{cert.year % 100:02d}"} if cert else set())
        mid, clean = form_number(seg[0].text, allowed) if allowed else (None, False)
        if mid and not clean and known is not None:
            ok_ids = known.get(cert, set()) | known.get(packet_date, set()) if (cert or packet_date) else set()
            if ok_ids and mid not in ok_ids:
                notes.append(Exception_(seg[0].page_number, None, None,
                                        f"form number read as {mid.split()[1]} (OCR-repaired) but not named by the "
                                        f"agenda or minutes of this meeting", "grid_number_unconfirmed"))
                mid = None
        if mid:
            titles.setdefault(mid, _resolution_title(seg[0].text[:1500]))
            for q in seg:
                out[q.page_number] = mid
    return out, titles, notes


def parse_minutes_attachments(pdf_path: Path, pages: list[PageText], year: int | None,
                              roster: set[str] | None = None, dpi: int = 200,
                              packet_date: dt.date | None = None,
                              known: dict[dt.date, set[str]] | None = None) -> CertifiedResult:
    """Certified resolutions filed with the minutes (2010-2016 packets: "Attach To Official Minutes"
    forms, each with the clerk's Record of Vote grid). Only pages after the minutes themselves are read,
    and only those whose text shows a grid (or that were OCR'd) are rendered. A measure whose grid
    appears on two pages with different marks is reported, not stored."""
    start = certified_attachment_start(pages)
    if start is None:
        return CertifiedResult()
    att = pages[start:]
    render = {p.page_number for p in att if p.ocr or _GRID_TEXT.search(p.text)}
    pm, titles, notes = attachment_measures(att, year, packet_date, known)
    res = parse_certified_document(pdf_path, att, DocumentType.RESOLUTION, roster=roster, dpi=dpi, year=year,
                                   render=render, page_measure=(pm, titles), meeting_date=packet_date)
    res.exceptions.extend(n for n in notes if n.page_number in render)
    by_measure: dict[str, dict[int, dict[str, VoteValue]]] = {}
    for v in res.votes:
        by_measure.setdefault(v.measure_id, {}).setdefault(v.page_number, {})[v.commissioner] = v.vote
    drop: set[tuple[str, int]] = set()
    for mid, grids in by_measure.items():
        if len(grids) < 2:
            continue
        first_page = min(grids)
        for pg, marks in grids.items():
            if pg == first_page:
                continue
            if marks == grids[first_page]:
                drop.add((mid, pg))                       # the same form filed twice
            else:
                drop |= {(mid, x) for x in grids}
                res.exceptions.append(Exception_(pg, mid, None, f"vote grids for {mid} on pages "
                                                 f"{sorted(grids)} disagree", "grid_conflict"))
    res.votes = [v for v in res.votes if (v.measure_id, v.page_number) not in drop]
    return res


# ---------------------------------------------------------------------------
# Transcript roll calls
# ---------------------------------------------------------------------------

# A member's surname may come in up to three pieces the text layer split ('MAYOR COCCH I OLA');
# normalize_speaker rejoins them.
_SPEAKER = re.compile(
    r"^(MADAM CLERK|THE CLERK|MR\. CLERK|MS\. CLERK|CLERK|(?:DEPUTY )?MAYOR [A-Z][A-Z'-]*(?: [A-Z][A-Z'-]*){0,2}|"
    r"COMMISSIONER [A-Z][A-Z'-]*(?: [A-Z][A-Z'-]*){0,2}|ATTORNEY [A-Z][A-Z'-]+|M(?:R|S|RS) ?\.? [A-Z][A-Z'-]+|"
    r"[A-Z][A-Z'.-]+(?: [A-Z][A-Z'.-]+){0,2})\s*[:;]\s*(.*)$"
)
_NOT_SPEAKER = re.compile(r"\b(WHEREAS|RESOLVED|SECTION|NOTE|ORDINANCE|ARTICLE|TOTAL|TERM|RE|BLOCK|LOT|DATE|ADDRESS)\b")
_TITLE = r"(Commissioner|Mayor|Deputy Mayor|Mr\.?|Mrs\.?|Ms\.?)"
_CALL = re.compile(_TITLE + r"\s+([A-Z][A-Za-z'-]+)\s*[?.]?\s*$")
_CALL_ONLY = re.compile(r"^(?:(?:Thank you|Okay|OK)[,.]?\s*)?" + _TITLE + r"\s+([A-Z][A-Za-z'-]+)\s*[?.]?\s*$")
_MEMBER = re.compile(r"^(?:COMMISSIONER|MAYOR|DEPUTY MAYOR)\s+([A-Z][A-Z'-]+)$")


@dataclass
class Turn:
    speaker: str
    text: str
    page: int


@dataclass
class RollEntry:
    name: str
    raw: str
    value: VoteValue | None
    page: int
    issue: str = ""       # '', unrecognized_response, no_response, speaker_mismatch


@dataclass
class RollCall:
    seq: int
    entries: list[RollEntry]
    window: str           # text between the previous roll call and this one
    window_page: int
    page: int
    attendance: bool


_SPLIT_MEMBER = re.compile(r"^(COMMISSIONER|MAYOR|DEPUTY MAYOR) ([A-Z][A-Z'-]*(?: [A-Z'-]+)+)$")


# Reporter's typos of the title: 'COMMISIONER TUCCI', 'COMMISSONER', 'COMMMISSIONER'.
_TITLE_TYPO = re.compile(r"^C[O0]M{1,3}[I1]?S{1,3}[I1]?[O0]?N{1,2}E?R{1,2}(?= )")
# A member labelled by courtesy title ('MR. ROGERS: Yes.') where the clerk called 'Commissioner Rogers?'.
_COURTESY = re.compile(r"^M(?:R|RS|S)\.? ([A-Z][A-Z'-]+)$")
# A bare vote said without the clerk's call being transcribed ('COMMISSIONER TUCCI: Aye.').
_BARE_VOTE = re.compile(r"^\s*(?:aye|yes|yea|nay|no|abstain|present|here)\b[.!,]?\s*$", re.I)


def normalize_speaker(label: str) -> str:
    """Rejoin a surname the text layer split: 'COMMISSIONER SCAR PELLI' -> 'COMMISSIONER SCARPELLI'
    ('MAYOR KELLY III' -> 'MAYOR KELLY'); fix a misspelt title ('COMMISIONER TUCCI')."""
    label = re.sub(r"\s+", " ", label).strip()
    label = re.sub(r"^(MRS?|MS) \.", r"\1.", label)   # 'MR . SCARPELLI'
    label = _TITLE_TYPO.sub("COMMISSIONER", label)
    m = _SPLIT_MEMBER.match(label)
    if not m:
        return label
    toks = m.group(2).split()
    while len(toks) > 1 and toks[-1].strip(".,") in ("I", "II", "III", "IV", "JR", "SR"):
        toks.pop()   # a suffix; an 'I' inside the name is a letter the scan split off ('COCCH I OLA')
    return f"{m.group(1)} {''.join(toks)}"


# A court reporter's page header left in the text ('NUTLEY BOARD OF COMMISSIONERS 1-17-2012'): it must not
# be read as part of the turn it interrupts (a clerk's call 'Commissioner Evans?' then no longer ends the turn).
_PAGE_HEADER = re.compile(r"(?i)^\s*(?:(?:the\s+)?township\s+of\s+nutley|nutley|board\s+of\s+commissioners)\b[\w ,.'-]{0,60}?"
                          r"\b\d{1,2}\s?[-/.]\s?\d{1,2}\s?[-/.]\s?\d{2,4}\s*$")


# The court reporter's footer, which the text layer can splice into a line of testimony:
# 'THE CLERK: Commissioner Petracco? Florham Park, NJ -- Shrewsb , NJ (973) 740-1100 ury' (2009 transcripts).
_REPORTER_FOOTER = re.compile(r"\s*(?:[A-Z][A-Za-z]+\s+)?[A-Z][A-Za-z]+,\s*NJ\s*-+\s*[A-Za-z ]{0,20},?\s*NJ\s*"
                              r"\(\d{3}\)\s*[\d ]{1,4}-?\s*[\d ]{2,6}(?:\s*ury\b)?")


# A court reporter's line number the page clean-up left in place because most of the page's numbers were lost
# to the scan ('6 COMMISSIONER PETRACCO: Aye.'): removed when a clerk's or member's label follows it.
_LEADING_LINE_NO = re.compile(r"^\s*\d{1,2}\s+(?=(?:(?:MADAM CLERK|THE CLERK|CLERK|COMMISSIONER|(?:DEPUTY )?MAYOR|"
                              r"ATTORNEY|UNIDENTIFIED)\b|M(?:R|S|RS) ?\. )[^:;]{0,40}[:;])")


def to_turns(pages: list[PageText]) -> list[Turn]:
    turns: list[Turn] = []
    for p in pages:
        for ln in p.text.splitlines():
            if _PAGE_HEADER.match(ln):
                continue
            ln = _LEADING_LINE_NO.sub("", _REPORTER_FOOTER.sub("", ln), count=1)
            if not ln.strip():
                continue
            m = _SPEAKER.match(ln)
            if m and not _NOT_SPEAKER.search(m.group(1)):
                turns.append(Turn(normalize_speaker(m.group(1)), m.group(2).strip(), p.page_number))
            elif turns:
                turns[-1].text += " " + ln.strip()
            else:
                turns.append(Turn("", ln.strip(), p.page_number))
    return turns


# Words that can follow a title but are never a surname ("Commissioner Absent", "Mayor is").
_NOT_NAMES = frozenset("""IS WAS ARE BE BEEN WILL HAS HAVE AND OR THE OF FOR TO AT IN ON BY WITH
ABSENT EXCUSED PRESENT HERE YES NO AYE NAY ABSTAIN VOTE VOTING MOTION SECOND SECONDED MOVED
COMMISSIONER COMMISSIONERS MAYOR DEPUTY BOARD CLERK TOWNSHIP CALL ROLL RECORD DATE OFFICE
DEPARTMENT PUBLIC AFFAIRS SAFETY WORKS REVENUE FINANCE PARKS PUBLIC PROPERTY ALL ABSTAINED
ABSTAINING ABSTAINS RECUSED DELAYED LATE ENTERED ARRIVED LEFT READ SUBMITTED REPORTED STATED""".split())

_TITLE_WORD = r"(?i:\b(?:deputy\s+mayor|commissioner|mayor))"
# Name on the same line after a title: 'Commissioner Thomas J. Evans', 'Mayor John V. Kelly, III'.
_TITLED_NAME = re.compile(_TITLE_WORD + r"[ \t]+([A-Z][A-Za-z'.-]*(?:,?[ \t]+[A-Z][A-Za-z'.-]*){0,3})")
# The same, but only when 'absent'/'excused' follows (the lookahead lets the name grow to its end).
_ABSENT_NAME = re.compile(
    _TITLE_WORD + r"\s+((?:[A-Z][A-Za-z'.-]*,?\s+){0,3}?[A-Z][a-z][A-Za-z'-]+(?:,\s*(?:I{1,3}|IV|Jr\.?|Sr\.?))?)"
    r"(?=(?:\s+(?i:is|was|has\s+been|will\s+be|are))?\s*[(\-–:,]?\s*(?i:absent|excused))")


def _clean_surname(raw: str) -> str:
    """Surname from a captured name, ignoring trailing words such as 'Absent' or 'Present'.
    A word ending a sentence ('Scarpelli. All ayes') ends the name; initials ('J.') do not."""
    toks = raw.replace(",", " , ").split()
    for i, t in enumerate(toks):
        if t.endswith(".") and len(t.strip(".")) > 1 and i + 1 < len(toks):
            toks = toks[: i + 1]
            break
    def junk(t: str) -> bool:
        parts = [re.sub(r"[^A-Za-z]", "", p).upper() for p in t.split("-")]
        return not parts[0] or parts[0] in _NOT_NAMES
    while toks and junk(toks[-1]):
        toks.pop()
    n = surname(" ".join(toks))
    return "" if len(n) < 3 or n in _NOT_NAMES else n


def document_roster(pages: list[PageText]) -> set[str]:
    """Members named in this record: speaker labels ('COMMISSIONER EVANS:') plus surnames that
    follow a title at least twice ('Commissioner Mauro Tucci ... Commissioner Tucci')."""
    names = {m.group(1) for p in pages for m in re.finditer(
        r"^(?:COMMISSIONER|MAYOR|DEPUTY MAYOR) ([A-Z][A-Z'-]+)\s*:", p.text, re.M)}
    counts: dict[str, int] = {}
    for p in pages:
        for m in _TITLED_NAME.finditer(p.text):
            n = _clean_surname(m.group(1))
            if n:
                counts[n] = counts.get(n, 0) + 1
    return names | {n for n, c in counts.items() if c >= 2}


def cover_page_absences(pages: list[PageText], known: set[str] | None = None) -> set[str]:
    """Members recorded absent near the start of a record, e.g. 'Commissioner Thomas J. Evans
    (absent/excused)', 'Mayor Petracco -Absent/Excused', or the clerk's 'Commissioner Tucci is
    absent, excused at this time'. Names are case-sensitive and must belong to ``known`` (an OCR
    slip such as 'Petracoo' is snapped to PETRACCO only when the match is close); anything else
    is ignored rather than guessed."""
    out: set[str] = set()
    for p in pages[:3]:
        for m in _ABSENT_NAME.finditer(p.text):
            name = _clean_surname(m.group(1))
            if not name:
                continue
            if known:
                name = match_roster(name, known)
                if name not in known:
                    continue
            out.add(name)
    return out


def classify_response(text: str) -> VoteValue | str | None:
    """Return a VoteValue, 'ATTENDANCE' for here/present, or None if unrecognized.

    Bracketed reporter notes such as "(No audible response)" are never votes.
    """
    raw = text.strip()
    if not raw or raw[0] in "([{":
        return None
    t = re.sub(r"[^a-z' ]", " ", raw.lower()).strip()
    first = " ".join(t.split()[:4])
    words = set(t.split())
    if re.match(r"^(aye|yes|yea|i vote yes|vote yes|approve)\b", first):
        if words & {"nay"} or re.search(r"\bi vote no\b", t):
            return None           # says both: leave it for review
        return VoteValue.AYE
    if re.match(r"^(no vote|not voting|did not vote)\b", first):
        return None               # a non-vote while present fits none of the four values
    if re.match(r"^(nay|no|i vote no|vote no|opposed)\b", first):
        if words & {"aye", "yes", "yea"}:
            return None           # "No, ... aye" is ambiguous: never guess a NAY
        return VoteValue.NAY
    if re.match(r"^(abstain|i abstain|abstaining|recuse|i recuse|i'?ll abstain|i will abstain|i'?m going to abstain|i'?m abstaining)", first):
        return VoteValue.ABSTAIN
    if re.match(r"^absent\b", first):
        return VoteValue.ABSENT
    if re.match(r"^(here|present)\b", first):
        return "ATTENDANCE"
    if re.fullmatch(r"ave", t):            # OCR misread of a bare 'Aye.'
        return VoteValue.AYE
    # Remarks first, vote stated explicitly: "I'll vote aye and ...", "I said aye."
    m = re.search(r"\b(?:i vote|i'?ll vote|i will vote|i said|my vote is|i'?m voting|i am voting)\s+(aye|yes|no|nay)\b", t)
    if m:
        return VoteValue.AYE if m.group(1) in ("aye", "yes") else VoteValue.NAY
    if re.search(r"\b(?:i abstain|i'?ll abstain|i will abstain|i'?m abstaining|i recuse)\b", t):
        return VoteValue.ABSTAIN
    # "Deputy Chief, good luck in your retirement. Yes." -> the closing word is the vote.
    if len(raw) < 1500:
        last = re.split(r"(?<=[.!?])\s+", raw.strip())[-1].strip().lower().rstrip(".! ")
        if last in ("aye", "yes", "yea", "i vote yes", "i vote aye") and not words & {"no", "nay"}:
            return VoteValue.AYE
    return None


def _first_clause_rest(text: str) -> str:
    """Text after the vote word, e.g. 'Aye. The next one is ...' -> 'The next one is ...'."""
    m = re.match(r"^\s*\S+?[.!,]\s+(.*)$", text)
    return m.group(1) if m else ""


def _is_call(t: Turn) -> re.Match | None:
    """A clerk calling a member's name. The clerk may be labelled MADAM CLERK, MS PETTAS, etc.;
    any non-member speaker whose whole turn is a name call counts."""
    if _MEMBER.match(t.speaker):
        return None
    if "CLERK" in t.speaker:
        return _CALL.search(t.text)
    return _CALL_ONLY.match(t.text)


def _same_member(a: str, b: str) -> bool:
    """The clerk's 'Commissioner Rogers?' answered by 'COMMISSIONER RODGERS:' is the same member."""
    return a == b or (snap_member(a) == snap_member(b) and snap_member(a) in ALL_KEYS)


# Words that start a new motion: a roll call never continues across them.
_NEW_MOTION = re.compile(r"(?i)\b(?:so\s+mov|move\s+(?:it|the|to|that)|i\s+move|second(?:ed)?\b|resolution\s+no|"
                         r"be\s+it\s+(?:further\s+)?resolved|ordinance\s+(?:no|number)|whereas)")


def _is_question(t: Turn) -> bool:
    """A member's question during a roll call ('Could you read that again, Mayor?'), not the clerk calling a name."""
    return t.text.rstrip().endswith("?") and not _is_call(t)


def _resume_index(turns: list[Turn], i: int, called: list[str], limit: int = 6) -> int | None:
    """After an interjection inside a roll call, the index of the clerk's next call of a member not yet called,
    if it comes within ``limit`` turns and no new motion intervenes. None: the roll call has ended."""
    for j in range(i, min(i + limit, len(turns))):
        m = _is_call(turns[j])
        if m:
            name = m.group(2).upper()
            return None if any(_same_member(name, n) for n in called) else j
        if _NEW_MOTION.search(turns[j].text):
            return None
    return None


def _vote_after_remark(entries: list[RollEntry], t: Turn) -> bool:
    """'COMMISSIONER KELLY: Could you read that again?' ... 'COMMISSIONER KELLY: Aye.': the bare vote a member
    gives after a remark replaces the unreadable first reply. True if an entry was updated."""
    um = _MEMBER.match(t.speaker)
    if not um or not _BARE_VOTE.match(t.text):
        return False
    ex = next((e for e in entries if _same_member(e.name, um.group(1))), None)
    if ex is None or ex.issue or isinstance(classify_response(ex.raw), VoteValue):
        return False
    ex.raw, ex.page = t.text[:300], t.page
    return True


def parse_transcript_rollcalls(pages: list[PageText]) -> list[RollCall]:
    turns = to_turns(pages)
    calls: list[RollCall] = []
    i = 0
    window_start = 0
    carry = ""
    while i < len(turns):
        if not _is_call(turns[i]):
            i += 1
            continue
        start = i
        entries: list[RollEntry] = []
        while i < len(turns):
            m = _is_call(turns[i])
            if not m:
                um = _MEMBER.match(turns[i].speaker)
                nxt_call = i + 1 < len(turns) and _is_call(turns[i + 1])
                after_question = _is_question(turns[i - 1])
                if entries and _vote_after_remark(entries, turns[i]):
                    i += 1
                    continue
                # a member's reply whose call the reporter did not take down, inside the roll call
                # (never an answer to a question just asked: 'Could you read that again, Mayor?' 'No.')
                if (entries and um and not after_question
                        and not any(_same_member(um.group(1), e.name) for e in entries)
                        and (_BARE_VOTE.match(turns[i].text) or (len(turns[i].text) <= 40 and nxt_call))
                        and classify_response(turns[i].text) is not None):
                    entries.append(RollEntry(um.group(1), turns[i].text[:300], None, turns[i].page))
                    i += 1
                    continue
                # an exchange in the middle of the roll call: resume at the clerk's next call
                j = _resume_index(turns, i, [e.name for e in entries]) if entries else None
                if j is not None:
                    for t_x in turns[i:j]:
                        _vote_after_remark(entries, t_x)
                    i = j
                    continue
                break
            t = turns[i]
            name = m.group(2).upper()
            prev = next((e for e in entries if _same_member(name, e.name)), None)
            if prev is not None:
                # The clerk calls a member a second time: after an answer, that is the next roll call (the
                # reading of the next resolution was not taken down as a turn of its own); after no answer,
                # the call is repeated and the first one is dropped.
                if not prev.issue and classify_response(prev.raw) is not None:
                    break
                entries.remove(prev)
            nxt = turns[i + 1] if i + 1 < len(turns) else None
            nm = _MEMBER.match(nxt.speaker) if nxt else None
            if nxt and not nm:
                cm = _COURTESY.match(nxt.speaker)
                nm = cm if cm and _same_member(cm.group(1), name) and snap_member(name) in ALL_KEYS else None
            if nxt and nm and _same_member(nm.group(1), name):
                entries.append(RollEntry(name, nxt.text[:300], None, nxt.page))
                i += 2
            elif nxt and nm:
                # The transcript attributes the reply to a different member than the one called.
                entries.append(RollEntry(name, f"{nxt.speaker}: {nxt.text[:200]}", None, nxt.page, "speaker_mismatch"))
                i += 2
            else:
                trailing = t.text[m.end():].strip()
                entries.append(RollEntry(name, trailing or "(no response recorded)", None, t.page, "no_response"))
                i += 1
        if len(entries) < 2:
            continue
        values = []
        for e in entries:
            v = classify_response(e.raw) if not e.issue else None
            values.append(v)
            if isinstance(v, VoteValue):
                e.value = v
            elif v is None and not e.issue:
                e.issue = "no_response" if re.search(r"no (audible )?response|inaudible", e.raw, re.I) else "unrecognized_response"
        attendance = sum(1 for v in values if v == "ATTENDANCE") >= len(values) / 2
        window_turns = turns[window_start:start]
        window = (carry + "\n" if carry else "") + "\n".join(
            f"{w.speaker}: {w.text}" if w.speaker else w.text for w in window_turns)
        calls.append(RollCall(len(calls) + 1, entries, window,
                              window_turns[0].page if window_turns else turns[start].page,
                              turns[start].page, attendance))
        last = turns[i - 1]
        carry = _first_clause_rest(last.text) if _MEMBER.match(last.speaker) else ""
        window_start = i
    return calls


# ---------------------------------------------------------------------------
# Measure identification for transcript roll calls
# ---------------------------------------------------------------------------

# A motion that can only be procedural, said as the motion itself ('Move the bills.', 'Motion to adjourn.').
_PROCEDURAL_MOTION = re.compile(r"(?i)\b(?:i\s+)?(?:move|motion\s+(?:to|for))\s+(?:to\s+)?(?:approve\s+|accept\s+|pay\s+)?"
                                r"(?:the\s+)?(?:bills|bill\s+list|minutes|adjourn)\b")


_CLOSED_SESSION_ITEM = re.compile(r"executive|closed\s+session|private\s+session", re.I)


_PROCEDURAL = [
    ("MINUTES", re.compile(r"\bminutes\b", re.I)),
    ("BILLS", re.compile(r"\bbill list|\bbills\b", re.I)),
    ("COMMUNICATIONS", re.compile(r"\bcommunications?\b|event application", re.I)),
    ("REPORTS", re.compile(r"\breports?\b", re.I)),
    ("EXEC SESSION", re.compile(r"executive session", re.I)),
    ("ADJOURN", re.compile(r"\badjourn", re.I)),
    ("PUBLIC COMMENT", re.compile(r"open (?:up )?(?:the )?(?:meeting|it) to the public|public (?:comment|portion)|close (?:the )?public", re.I)),
]


def _tokens(text: str) -> set[str]:
    """Content words (lightly stemmed), dollar amounts and numbers used for agenda matching."""
    t = text.lower()
    words = {re.sub(r"(ies|es|s)$", "", w) for w in re.findall(r"[a-z][a-z'-]{3,}", t) if w not in STOPWORDS}
    amounts = {"$" + a.replace(",", "") for a in re.findall(r"\$\s?([\d,]+\.\d{2})", t)}
    nums = set(re.findall(r"\b\d{2,}(?:-\d+)?\b", t))
    return words | amounts | nums


@dataclass
class MeasureMatch:
    measure_id: str
    summary: str
    action: str
    how: str


_MOVE = re.compile(r"\b(i move|so move|move it|move the|moved)\b", re.I)


def _mover(window: str) -> str:
    """Surname of the member who moved the measure (last member turn containing 'move')."""
    who = ""
    for line in window.splitlines():
        m = re.match(r"^(?:COMMISSIONER|MAYOR|DEPUTY MAYOR) ([A-Z'-]+):(.*)$", line)
        if m and _MOVE.search(m.group(2)):
            who = m.group(1)
    return who


# 'And, Resolution 176-12 is going to be tabled tonight.' (2012-07-03): a resolution tabled, withdrawn or pulled
# in the same sentence is not voted on, so the number names no vote.
_SET_ASIDE = re.compile(r"(?i)[^.?!]{0,50}?\b(?:tabled|withdrawn|pulled)\b(?![^.?!]*\b(?:untabled|off the table)\b)")


# A raffle licence number is written like a resolution number and, like it, starts again at 1 each January:
# 'Spring Garden School PTO, License Number 01-26' was read out with Resolution 4-26 on 2026-01-06. Only licence
# numbers are skipped. A typed list writes '<title> No. 297-15/', and titles end in words such as 'Bid', 'Lots'
# or 'Schedule'; 'Ordinance Number 208-20' (2020-10-06) is Resolution 208-20 misspoken (ordinances have four
# digits).
_OTHER_SERIES = re.compile(r"(?i)\blicen[cs]es?\s*(?:numbers?|nos?\.?|#)?\s*"
                           r"(?:\d{1,3}\s*-\s*\d{2}\s*(?:,|and|&)\s*)*$")   # ... and the rest of a list: 'No. 11-09, 12-09'


def _spoken_resolutions(w: str, yy: str) -> list[str]:
    """Resolution numbers read aloud, including combined forms ('combine 281 and 282-26',
    '286 through 289-26'). References such as 'per Resolution 204-26' are ignored, and so are raffle licence
    numbers ('License Number 01-26')."""
    out: list[str] = []
    rx = re.compile(r"(\b\w+\s+)?(?:resolution\s+)?(?:numbers?\s+|nos?\.?\s*)?\b(\d{1,3})(?:-(%s))?\s*(and|&|through|thru|to)\s*(\d{1,3})-(%s)\b" % (yy, yy), re.I)
    for m in rx.finditer(w):
        pre = (m.group(1) or "").lower()
        if re.match(r"(per|rescind|amend|amending|pursuant|by|under|of)\s", pre):
            continue
        if _OTHER_SERIES.search(w[max(0, m.start(2) - 80):m.start(2)]):
            continue
        a, b, y = int(m.group(2)), int(m.group(5)), m.group(6)
        if m.group(4).lower() in ("through", "thru", "to") and 0 < b - a <= 30:
            out += [f"RES {n}-{y}" for n in range(a, b + 1)]
        else:
            out += [f"RES {a}-{y}", f"RES {b}-{y}"]
    single = re.compile(r"(\b\w+\s+)?(?:resolution\s+)?(?:number\s+|no\.?\s*)?\b(\d{1,3})-(%s)\b" % yy, re.I)
    for m in single.finditer(w):
        pre = (m.group(1) or "").lower()
        if re.match(r"(per|rescind|amend|amending|pursuant|by|under|of)\s", pre):
            continue
        if _SET_ASIDE.match(w[m.end():m.end() + 80]) or _OTHER_SERIES.search(w[max(0, m.start(2) - 80):m.start(2)]):
            continue
        rid = f"RES {int(m.group(2))}-{m.group(3)}"
        if rid not in out:
            out.append(rid)
    return out


_HEARING = re.compile(r"(open|close)\w*\s+(?:up\s+)?(?:the\s+)?public hearing", re.I)


# What the last motion before a roll call was about. Resolution text often cites ordinances
# ("funds are available in ... Capital Ordinance 3029L"), so an ordinance number alone does not
# make a vote an ordinance vote: the motion closest to the roll call decides.
_RES_MOTION = re.compile(r"\b(?:move|moved|offer|offered|adopt)\w*\s+(?:the\s+|this\s+|that\s+|a\s+)?"
                         r"(?:following\s+)?resolution|\bresolution\s+(?:no\.?|number|#)?\s*\d{1,3}\s*-\s*\d{2}\b"
                         r"|be\s+it\s+(?:further\s+)?resolved", re.I)
_ORD_MOTION = re.compile(r"\b(?:move|moved|introduce|introduced|adopt|adopted|pass|passed)\w*\s+(?:the\s+|this\s+|that\s+|an?\s+)?"
                         r"(?:following\s+|bond\s+)?ordinance|\b(?:first|second|final)\s+reading|\bfinal\s+passage"
                         r"|ordinance\s+(?:on|for)\s+(?:first|second|final)", re.I)
# An ordinance number cited as a funding source or account, not as the measure voted on.
_ORD_REFERENCE_CONTEXT = re.compile(
    r"(?:(?:appropriat\w*|accounts?|fund\w*|monies|certified|charged?|chargeable|authoriz\w*\s+by|pursuant\s+to|"
    r"amend\w*|supplement\w*|repeal\w*|available|described|provided|financed)\W+(?:\w+\W+){0,4}"
    r"|\b(?:from|under|in)\s+(?:the\s+)?)$", re.I)
# 'Bond Ordinance No. 3055' / 'Capital Ordinance No. 3104' name the measure itself; the adjective is part of the name
_BUDGET_AMENDMENT = re.compile(r"\s*amend\w*\s+(?:the\s+)?introduced\b.*\bbudget\b", re.I)
_PARTIAL_ABSTAIN = re.compile(r"\b(?:abstain\w*|recus\w*)\b", re.I)
_BARE_ORD_NUMBER = re.compile(r"\b(?:number|no\.?|#)\s*(\d{4})(?![0-9A-Za-z])", re.I)
# A motion with no measure named: "I'll move it." / "So moved." / "Move to adopt." / "Motion."
_BARE_MOTION = re.compile(r"\bmove\s+(?:it|that)\b|\bso\s+moved?\b|\bmove\s+(?:to\s+)?adopt\w*|\bmotion\b", re.I)
_NOT_AN_ADOPTION = re.compile(r"resolution|minutes|\bbills?\b|adjourn|executive|closed\s+session|public\s+"
                              r"comment|consent|table\b|\bclose\b|\bopen\b|hearing|amend", re.I)
_ORD_MENTION = re.compile(r"(?:(?:capital|bond|general)\s+)?ordinance\s+(?:number|no\.?|#)?\s*(\d{4})(?![0-9A-Za-z])", re.I)


# After an ordinance is read, the motion put to a roll call may be about its hearing or about the meeting, not the
# ordinance: 'Anybody like to be heard on Ordinance Number 3519? Seeing none.' 'Move to close.' closes the hearing,
# and the ordinance itself is voted on at the next roll call ('Move the ordinance.'). Counting both as votes on the
# ordinance would record the same vote twice.
_HEARING_STEP = re.compile(
    r"\b(?:heard|comment)\s+(?:on|about)\b|\bstep\s+forward\b|\bbe\s+heard\b"
    r"|\b(?:move[ds]?|motion)\s+(?:to\s+|that\s+we\s+|we\s+|this\s+|it\s+)?(?:open|close)\b"
    r"|\b(?:open|close)\w*\s+(?:up\s+)?(?:the\s+|this\s+|it\s+)?(?:public\s+(?:portion|hearing)|hearing|to\s+(?:the\s+)?public)"
    r"|\bclosure\s+of\s+the\s+(?:public\s+)?(?:hearing|portion)",
    re.I)
_PUBLIC_COMMENT_STEP = re.compile(r"public\s+comment|agenda\s+items", re.I)
_MEETING_STEP = (("EXEC SESSION", re.compile(r"executive\s+session|\b(?:go|going)\s+(?:in)?to\s+(?:an?\s+)?executive"
                                             r"|closed\s+session", re.I)),
                 ("ADJOURN", re.compile(r"\badjourn", re.I)))
_AMEND_STEP = re.compile(r"\b(?:motion|move\w*)\s+to\s+amend\b", re.I)
# an explicit motion on an ordinance ('I move that this ordinance be passed to second reading', 'Move the ordinance');
# 'final passage' alone is not one: resolutions say 'This Resolution shall take effect immediately upon final passage'
_ORD_MOVED = re.compile(r"\b(?:move|moved|introduce)\s+(?:that\s+)?(?:the\s+|this\s+|said\s+|an?\s+)?(?:following\s+|bond\s+)?"
                        r"ordinance\b|\bordinance\s+be\s+(?:passed|adopted|introduced)\b", re.I)
_ORD_TITLE_READ = re.compile(r"\ban\s+ordinance\s+(?!number\b|no\b|#)[a-z]", re.I)


def _ordinance_step(w: str, ords_at: list[tuple[int, str]], fallback: str | None) -> MeasureMatch | None:
    """The hearing, amendment or meeting motion that came after the last motion on the ordinance, if any."""
    o_pos = max((m.end() for m in _ORD_MOTION.finditer(w)), default=-1)
    steps = [(m.start(), "hearing", m.group(0)) for m in _HEARING_STEP.finditer(w)]
    steps += [(m.start(), "amend", m.group(0)) for m in _AMEND_STEP.finditer(w)]
    for mid, rx in _MEETING_STEP:
        steps += [(m.start(), mid, m.group(0)) for m in rx.finditer(w)]
    if not steps:
        return None
    pos, kind, said = max(steps)
    if pos < o_pos or len(w) - pos > 700:
        return None
    if kind in ("EXEC SESSION", "ADJOURN"):
        return MeasureMatch(kind, _first_sentence(w[pos:]), "approval", "procedural")
    before = [n for p, n in ords_at if p < pos]
    num = (before or [n for _, n in ords_at] or [fallback])[-1]
    if not num:
        return None
    if kind == "amend":
        return MeasureMatch(f"AMEND ORD {num}", f"Motion to amend Ordinance {num}: {_first_sentence(w[pos:], 200)}",
                            "approval", "procedural")
    # 'close the public comment (on agenda items only)': the residents' comment period, not the hearing. Only the
    # words after the last ordinance number count ('this is the public hearing ... Ordinance Number 3421? Close.')
    last_mention = max((p for p, _ in ords_at), default=max(0, len(w) - 300))
    if _PUBLIC_COMMENT_STEP.search(w[last_mention:]):
        return MeasureMatch("PUBLIC COMMENT", _first_sentence(w[pos:]), "approval", "procedural")
    verb = "open" if re.search(r"\bopen", said, re.I) else "close"
    return MeasureMatch(f"HEARING ORD {num}", f"Motion to {verb} the public hearing on Ordinance {num}",
                        "approval", "procedural")


def _agenda_ordinance(w: str, agenda: list[AgendaItem], used: set[str]) -> AgendaItem | None:
    """The one agenda ordinance (not yet voted on at this sitting) whose title was read, when no number was."""
    wt = _tokens(w)
    scored = []
    for a in agenda:
        if not a.item_type.startswith("ordinance") or a.measure_id in used:
            continue
        at = _tokens(a.description)
        if at:
            scored.append((len(at & wt) / len(at), a))
    scored.sort(key=lambda x: -x[0])
    if scored and scored[0][0] >= 0.6 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.15):
        return scored[0][1]
    return None


def _motion_object(window: str) -> str | None:
    """'resolution' or 'ordinance': whichever kind of motion was made last in the window."""
    r = [m.start() for m in _RES_MOTION.finditer(window)]
    o = [m.start() for m in _ORD_MOTION.finditer(window)]
    if not r and not o:
        return None
    return "ordinance" if (o[-1] if o else -1) > (r[-1] if r else -1) else "resolution"


def _ordinance_mentions_at(window: str) -> list[tuple[int, str]]:
    """(position, number) of each ordinance named as the measure itself ('Ordinance No. 3626',
    'Bond Ordinance No. 3055'), skipping account codes ('Ordinance 3029L') and funding/amendment
    references ('available from Bond Ordinance #3055', 'amending Bond Ordinance #2869')."""
    out = []
    for m in _ORD_MENTION.finditer(window):
        if _ORD_REFERENCE_CONTEXT.search(window[max(0, m.start() - 120):m.start()]):
            continue
        out.append((m.start(), m.group(1)))
    return out


def _ordinance_mentions(window: str) -> list[str]:
    return [n for _, n in _ordinance_mentions_at(window)]


def shingle_hashes(text: str, n: int = 5) -> set[int]:
    """Word 5-grams of a text, hashed (consistent within one process)."""
    w = re.findall(r"[a-z0-9]+", text.lower())
    return {hash(tuple(w[i:i + n])) for i in range(len(w) - n + 1)}


class MeasureTexts:
    """The resolutions' own text (each cut from its packet at its own heading), for matching a resolution read
    aloud when its number was not. Wording that three or more resolutions of one year share (the 'non-fair
    and open contract pursuant to N.J.S.A. 19:44A-20.4' and 'be it resolved' boilerplate) is passed in as
    ``common`` and dropped, as is wording two of this meeting's resolutions share; only what is particular to one
    resolution counts."""

    MIN_SHARED = 12        # particular 5-grams the reading must share with the resolution's text
    MARGIN = 3             # ... and at least 3 times as many as with any other resolution

    def __init__(self, texts: dict[str, str], common: frozenset[int] = frozenset()):
        sh = {m: shingle_hashes(t) - common for m, t in texts.items() if t}
        counts: dict[int, int] = {}
        for v in sh.values():
            for g in v:
                counts[g] = counts.get(g, 0) + 1
        self.shingles = {m: {g for g in v if counts[g] < 2} for m, v in sh.items()}

    def match(self, window: str, used: set[str], exclude: set[str] = frozenset()) -> tuple[str, int] | None:
        ws = shingle_hashes(window[-6000:])
        scored = sorted(((len(ws & v), m) for m, v in self.shingles.items()
                         if m not in used and m not in exclude and v), reverse=True)
        if not scored or scored[0][0] < self.MIN_SHARED:
            return None
        if len(scored) > 1 and scored[1][0] * self.MARGIN > scored[0][0]:
            return None
        return scored[0][1], scored[0][0]


_GENERIC_AGENDA_WORDS = {"approve", "approval", "amend", "amendment", "agreement", "appoint", "appointment",
                         "certif", "change", "contract", "fund", "grant", "period", "program", "public", "purchase",
                         "renewal", "request", "year", "month", "week", "2008", "2009", "2010", "2011", "2012", "2013",
                         "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024",
                         "2025", "2026", "2027"}


def _agenda_words_read(description: str, window: str) -> bool:
    """Whether the distinctive words of the agenda's description of a resolution (a vendor, a subject: 'Topology',
    'Liquor', 'Plenary') are in what was read before the vote: two of them, or one when the description has no more
    than three. True when the description has none."""
    words = _tokens(description) - _GENERIC_AGENDA_WORDS
    return not words or len(words & _tokens(window[-4000:])) >= (1 if len(words) <= 3 else 2)


def _agenda_number_mentions_at(window: str, agenda_ords: set[str]) -> list[tuple[int, str]]:
    """'... one more ordinance on for this evening? -- Yes, Mayor. Number 3576.': a bare number read within
    120 characters after the word 'ordinance' (no 'resolution' between) that is an ordinance on this meeting's
    agenda."""
    out = []
    for m in _BARE_ORD_NUMBER.finditer(window):
        if m.group(1) not in agenda_ords:
            continue
        before = window[max(0, m.start() - 120):m.start()]
        k = before.lower().rfind("ordinance")
        if k >= 0 and "resolution" not in before[k:].lower() and not _ORD_REFERENCE_CONTEXT.search(before):
            out.append((m.start(), m.group(1)))
    return out


def identify_measures(rc: RollCall, agenda: list[AgendaItem], used: set[str],
                      meeting_date: dt.date | None, last_ordinance: str | None = None,
                      closed_ordinance: str | None = None,
                      measure_texts: MeasureTexts | None = None,
                      spoken_elsewhere: set[str] = frozenset()) -> list[MeasureMatch]:
    """closed_ordinance: the ordinance whose public hearing was closed (or which was amended) by the previous
    roll call; a bare 'I'll move it. -- Second.' right after that is the vote on the ordinance itself."""
    w = rc.window
    tail = w[-900:]
    by_id = {a.measure_id: a for a in agenda}
    yy = f"{meeting_date.year % 100:02d}" if meeting_date else r"\d{2}"
    obj = _motion_object(w)

    # Ordinances: a number read aloud, or "move the ordinance" right after its hearing (last_ordinance is the
    # ordinance whose hearing or amendment was the previous roll call). Skipped when the last motion was on a
    # resolution (its text may cite ordinances).
    ords_at = _ordinance_mentions_at(w) if obj != "resolution" else []
    if not ords_at and obj != "resolution" and agenda:
        ords_at = _agenda_number_mentions_at(w, {a.measure_id.split()[-1] for a in agenda
                                                 if a.measure_id.startswith("ORD ")})
    ords = [n for _, n in ords_at]
    if not ords and obj != "resolution" and last_ordinance and (
            re.search(r"\b(move|adopt)\w*\s+(?:the\s+)?ordinance", tail, re.I) or _HEARING_STEP.search(tail)):
        ords = [last_ordinance]
    if (not ords and closed_ordinance and f"ORD {closed_ordinance}" not in used and len(w.strip()) < 300
            and _BARE_MOTION.search(w) and not _NOT_AN_ADOPTION.search(w)):
        a = by_id.get(f"ORD {closed_ordinance}")
        action = "adoption" if a is None or a.item_type == "ordinance_adopt" else "introduction"
        summary = (a.description if a else "") or f"Ordinance {closed_ordinance}"
        return [MeasureMatch(f"ORD {closed_ordinance}", f"{summary} ({action})", action, "after_hearing")]
    if ords:
        step = _ordinance_step(w, ords_at, last_ordinance)
        if step:
            return [step]
        last_motion = w[-350:]
        hearing = _HEARING.findall(last_motion)
        if hearing:
            num = ords[-1]
            verb = hearing[-1].lower()
            return [MeasureMatch(f"HEARING ORD {num}", f"Motion to {verb} the public hearing on Ordinance {num}",
                                 "approval", "procedural")]
        # An ordinance already voted on at this sitting is not voted on again: a number still in the window then
        # belongs to the earlier vote, and the ordinance moved now is the one whose title was read, if any.
        fresh = [o for o in ords if f"ORD {o}" not in used]
        if not fresh:
            a = _agenda_ordinance(w, agenda, used) if _ORD_TITLE_READ.search(w) else None
            if a is None:
                date = meeting_date.isoformat() if meeting_date else "unknown"
                return [MeasureMatch(f"UNIDENTIFIED {date}#{rc.seq}",
                                     _first_sentence(tail[-400:]) + " (ordinance; the number read refers to an "
                                     "ordinance already voted on at this meeting)", "", "unidentified")]
            fresh = [a.measure_id.split()[-1]]
        on_agenda = [o for o in fresh if f"ORD {o}" in by_id]
        num = (on_agenda or fresh)[-1 if _MOVE.search(tail) else 0]
        mid = f"ORD {num}"
        a = by_id.get(mid)
        if a:
            action = "adoption" if a.item_type == "ordinance_adopt" else "introduction"
        else:
            action = "adoption" if re.search(r"second reading|public hearing|final", w, re.I) else (
                "introduction" if re.search(r"first reading|introduc", w, re.I) else "")
        summary = (a.description if a else "") or f"Ordinance {num}"
        return [MeasureMatch(mid, f"{summary} ({action})" if action else summary, action,
                             "spoken" if a or not agenda else "spoken_not_on_agenda")]

    # An ordinance moved without its number: the agenda ordinance whose title was read, else unidentified
    # (never the resolution list, and never the previous ordinance once it has been voted on).
    o_end = max((m.end() for m in _ORD_MOVED.finditer(w)), default=-1)
    r_end = max((m.end() for rx in (_RES_MOTION, re.compile(r"\bresolution\b", re.I)) for m in rx.finditer(w)),
                default=-1)
    p_end = max((m.end() for _, rx in _PROCEDURAL for m in rx.finditer(w)), default=-1)
    if o_end > max(r_end, p_end) and len(w) - o_end < 600:
        a = _agenda_ordinance(w, agenda, used)
        if a is not None:
            action = "adoption" if a.item_type == "ordinance_adopt" else "introduction"
            return [MeasureMatch(a.measure_id, f"{a.description} ({action})", action, "agenda_match")]
        date = meeting_date.isoformat() if meeting_date else "unknown"
        return [MeasureMatch(f"UNIDENTIFIED {date}#{rc.seq}", _first_sentence(tail[-400:]) + " (ordinance)", "",
                             "unidentified")]

    # Resolutions read aloud.
    spoken = [s for s in _spoken_resolutions(w, yy) if s not in used]
    if agenda:
        cands = [s for s in spoken if s in by_id]
        if cands:
            # Combined motions name several numbers in one breath; otherwise take the first.
            combined = re.search(r"\bcombin|\btogether\b|\bthrough\b", w, re.I)
            picks = cands if combined else cands[:1]
            return [MeasureMatch(c, by_id[c].description, "adoption", "spoken") for c in picks]
    elif spoken:
        return [MeasureMatch(spoken[0], _first_sentence(w), "adoption", "spoken")]

    # An explicit procedural motion just before the vote ('Move the bills.') decides it, however well the talk
    # before it matches an agenda item: on 2024-03-05 a resident spoke about cancer screening, then 'Move the
    # bills.' -- that roll call is the bills, not Resolution 54-24 (Multiple Myeloma Awareness Month).
    explicit_procedural = bool(_PROCEDURAL_MOTION.search(w[-300:]))
    # Likewise a motion to go into executive session: what is announced for after it does not make the vote that
    # item. On 2022-04-05: 'we do require an executive session this evening. Upon return from the executive session
    # we will have our budget introduction ... I'll entertain that motion.' -- not Resolution 100-22 (2022 Municipal
    # Budget Introduction). Only an agenda item for the closed session itself may then match.
    last_proc = max(((m.start(), mid) for mid, rx in _PROCEDURAL for m in rx.finditer(w)), default=None)
    exec_motion = last_proc is not None and last_proc[1] == "EXEC SESSION" and len(w) - last_proc[0] < 400

    # Agenda content match among unused resolutions, favouring the mover's next item.
    wt = _tokens(w)
    mover = _mover(w)
    pending = [a for a in agenda if a.item_type == "resolution" and a.measure_id not in used
               and not (exec_motion and not _CLOSED_SESSION_ITEM.search(a.description))]
    next_for_mover = next((a for a in pending if a.sponsor == mover), None)
    scored = []
    for a in pending:
        at = _tokens(a.description)
        if not at:
            continue
        score = len(at & wt) / len(at)
        if any(t.startswith("$") for t in at & wt):
            score += 0.3            # matching dollar amount is strong evidence
        if mover and a.sponsor == mover:
            score += 0.1
        if a is next_for_mover:
            score += 0.15
        scored.append((score, a))
    scored.sort(key=lambda x: -x[0])
    if not explicit_procedural and scored and scored[0][0] >= 0.6 and (
            len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.15):
        a = scored[0][1]
        # 'Amend Introduced 2016 Municipal Budget' shares its words with the budget hearing and the budget
        # adoption that follow it; it is the motion only when the amendment is what was moved.
        if not (_BUDGET_AMENDMENT.match(a.description) and not re.search(r"\bamend", w[-600:], re.I)):
            return [MeasureMatch(a.measure_id, a.description, "adoption", "agenda_match")]

    # The resolution was read aloud but not by number: match the reading to the resolutions' own text -- unless
    # the motion put to the vote is a procedural one ('Move the bills.', minutes, reports), which wins. (Going into
    # executive session is itself a numbered resolution, so that one may match.)
    procedural_motion = last_proc is not None and len(w) - last_proc[0] < 400 and last_proc[1] != "EXEC SESSION"
    if measure_texts is not None and obj != "ordinance" and not procedural_motion and not explicit_procedural:
        hit = measure_texts.match(w, used, spoken_elsewhere)   # a number read aloud at another vote is that vote's
        # A packet sometimes runs one resolution into the next without new form lines, so the matched text can
        # belong to a neighbour: where the agenda describes the resolution, its own words must also be in the reading.
        if hit and (hit[0] not in by_id or _agenda_words_read(by_id[hit[0]].description, w)):
            mid = hit[0]
            desc = by_id[mid].description if mid in by_id else _first_sentence(w[-400:])
            return [MeasureMatch(mid, desc, "adoption", "text_match")]

    # Procedural motions: the keyword mentioned last before the vote wins.
    best: tuple[int, str] | None = None
    for mid, rx in _PROCEDURAL:
        for m in rx.finditer(w):
            if best is None or m.start() > best[0]:
                best = (m.start(), mid)
    if best and len(w) - best[0] < 2500:
        return [MeasureMatch(best[1], _first_sentence(w[best[0]:]), "approval", "procedural")]

    date = meeting_date.isoformat() if meeting_date else "unknown"
    # Best available description: the operative 'resolved ... that ...' clause, if one was read.
    # ('... be it resolved by the Board of Commissioners of the Township of Nutley, County of Essex, New Jersey
    # that a contract ... be and is hereby awarded to Sirchie Acquisition Company LLC ...')
    resolved = list(re.finditer(r"(?:be\s+it\s+(?:further\s+)?resolved|now,?\s+therefore)[^.]{0,170}?\bthat\s+(.{20,400}?)(?:[.;\"]|$)",
                                w, re.I | re.S))
    summary = _first_sentence(resolved[-1].group(1), 300) if resolved else _first_sentence(tail[-400:])
    kind = f" ({obj})" if obj else ""
    return [MeasureMatch(f"UNIDENTIFIED {date}#{rc.seq}", summary + kind, "adoption" if obj == "resolution" else "",
                         "unidentified")]


def _first_sentence(text: str, limit: int = 220) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    return t[:limit]


# ---------------------------------------------------------------------------
# Ledger build
# ---------------------------------------------------------------------------

@dataclass
class TranscriptLedger:
    votes: list[VoteRecord]
    exceptions: list[Exception_]
    roster: set[str]


_MONTH_RE = "january|february|march|april|may|june|july|august|september|october|november|december"
_LONG_DATE = (r"(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+)?(" + _MONTH_RE +
              r")\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})")
# Where a later sitting begins inside a minutes file:
#   cover page  'March 13, 2017 / Continued Meeting of / March 7, 2017'
#   marker      '(JUNE 11, 2020 PROCEEDINGS COMMENCE)'
#   the clerk   'this is the continued meeting of June 4th, 2020. Today is Thursday, June 11th, 2020.'
#   header      'Board of Commissioners Public Meeting 3/23/10' (a court reporter's running header)
_SESSION_COVER = re.compile(r"(?i)" + _LONG_DATE + r"\s*(?:\d{1,2}:\d{2}\s*[ap]\.?\s*m\.?\s*)?\(?\s*"
                            r"continued\s+meeting\s+of\s+" + _LONG_DATE)
_SESSION_COMMENCE = re.compile(r"(?i)\(\s*" + _LONG_DATE + r"\s+proceedings\s+(?:commence|resume)\w*\s*\)")
_SESSION_TODAY = re.compile(r"(?is)continued\s+meeting\s+of\s+" + _LONG_DATE + r".{0,200}?\btoday\s+is\s+" + _LONG_DATE)
# 'This is a continued meeting of a regular meeting held Tuesday, March 19th. Today is Friday, March 22, 2013.'
# 'it's Friday, August 8, 2014. It is 11:10 a.m. This is a continued meeting of Tuesday, August 5th, 2014.'
_SESSION_TODAY2 = re.compile(r"(?is)\b(?:today\s+is|it'?s|it\s+is)\s+" + _LONG_DATE + r".{0,300}?\bcontinued\s+meeting\b"
                             r"|\bcontinued\s+meeting\b.{0,300}?\b(?:today\s+is|it'?s|it\s+is)\s+" + _LONG_DATE)
# A court reporter's cover page for a later sitting: 'PUBLIC MEETING TRANSCRIPT OF PROCEEDINGS: March 22, 2013'
_SESSION_COVER2 = re.compile(r"(?i)transcript\s+of\s+proceedings|public\s+meeting|special\s+meeting")
_CONTINUED_WORDS = re.compile(r"(?i)\b(?:continued|adjourned|reconvened)\s+meeting\b")
_SESSION_HEADER = re.compile(r"(?i)^\s*(?:the\s+)?(?:township|twp|nutley|l?\s*board|c\w*mm?issioners|public\s+meeting)\b"
                             r"[^\n]{0,70}?\b(\d{1,2})\s?[-/.]\s?(\d{1,2})\s?[-/.]\s?(\d{2,4})\s*$")
_TITLE_DATE = re.compile(r"(?<!\d)(\d{1,2})\s?[-/_.]\s?(\d{1,2})(?:\s?[-/_.]\s?(\d{2,4}))?(?!\d)")


def _mkdate(y: int | str, m: int | str, d: int | str) -> dt.date | None:
    y = int(y)
    try:
        return dt.date(y + 2000 if y < 100 else y, int(m), int(d))
    except ValueError:
        return None


def _long(m: re.Match, k: int) -> dt.date | None:
    return _mkdate(m.group(k + 2), _MONTHS[m.group(k).lower()], m.group(k + 1))


def title_session_date(title: str, file_date: dt.date | None) -> dt.date | None:
    """A file listed under one meeting but titled with a later day ('Minutes - 9/20 M' under 9/18/18,
    a continued meeting) belongs to that day. Only a date 1-60 days after the listing counts."""
    if not file_date:
        return file_date
    for m in _TITLE_DATE.finditer(title or ""):
        d = _mkdate(m.group(3) or file_date.year, m.group(1), m.group(2))
        if d and 0 < (d - file_date).days <= 60:
            return d
    return file_date


_SESSION_MARKER = re.compile(r"(?i)\(\s*(?:recording|audio|proceedings|transcript)\s+of\s+(\d{1,2})\s?/\s?(\d{1,2})\s?/\s?(\d{2,4})"
                             r"\s+(?:meeting\s+|session\s+)?(?:begins|commences?|resumes|starts)\s*\)")
# A transcriber's note where one recording ends and another starts.
_SESSION_BREAK = re.compile(r"(?im)^[ \t]*\((?:additional\s+audio|end\s+of\s+recording|recording\s+[^)]{0,40}?(?:begins|resumes|starts)"
                            r"|meeting\s+(?:was\s+)?continued[^)]*|whereupon[^)]*|recess[^)]*|break\s+in\s+(?:the\s+)?"
                            r"(?:recording|proceedings))\)[ \t]*$")


def session_bounds(pages: list[PageText], file_date: dt.date | None, title: str = ""
                   ) -> list[tuple[int, int, dt.date | None]]:
    """Where each sitting recorded in a minutes file starts: (page index, character offset, date).
    Court-reporter files often bundle a meeting with its continuation(s) on later days; each vote is dated
    by the day it was cast. The file's own date holds unless the record itself names a later sitting
    (1-60 days later): a cover 'Continued Meeting of', a '(Recording of 12/20/18 meeting begins)' or
    '(... PROCEEDINGS COMMENCE)' note, the clerk's 'Today is ... continued meeting', a dated running
    header, or a cover dated later that the clerk then calls a continued meeting. Sittings only move
    forward. A cover date alone is not used: covers are sometimes dated the day of transcription."""
    cur = title_session_date(title, file_date)
    bounds: list[tuple[int, int, dt.date | None]] = [(0, 0, cur)]

    def later(d: dt.date | None) -> bool:
        return (d is not None and file_date is not None and 0 <= (d - file_date).days <= 60
                and (cur is None or d > cur))

    def line_start(text: str, off: int) -> int:
        return text.rfind("\n", 0, off) + 1

    for i, p in enumerate(pages):
        lines = [ln for ln in p.text.splitlines() if ln.strip()]
        found: tuple[int, dt.date] | None = None
        for ln in lines[:3] + lines[-3:]:
            m = _SESSION_HEADER.match(ln)
            if m and later(d := _mkdate(m.group(3), m.group(1), m.group(2))):
                found = (0, d)
                break
        if found is None:
            m = _SESSION_COVER.search("\n".join(lines[:25]))
            if m and later(d := _long(m, 1)):
                found = (0, d)
        if found is None:
            m = _SESSION_MARKER.search(p.text)
            if m and later(d := _mkdate(m.group(3), m.group(1), m.group(2))):
                found = (line_start(p.text, m.start()), d)
        if found is None:
            m = _SESSION_COMMENCE.search(p.text)
            if m and later(d := _long(m, 1)):
                found = (line_start(p.text, m.start()), d)
        if found is None and _SESSION_COVER2.search("\n".join(lines[:12])):
            # a cover dated a later day, followed by the clerk calling it a continued meeting
            m = re.search(r"(?i)" + _LONG_DATE, "\n".join(lines[:25]))
            if m and later(d := _long(m, 1)) and any(_CONTINUED_WORDS.search(q.text) for q in pages[i:i + 3]):
                found = (0, d)
        if found is None:
            m = _SESSION_TODAY.search(p.text)
            d = _long(m, 4) if m else None
            if not m:
                m = _SESSION_TODAY2.search(p.text)
                d = (_long(m, 1) if m.group(1) else _long(m, 4)) if m else None
            if m and later(d):
                # The clerk may state the date after the sitting began: start at the transcriber's
                # break note just before the statement (this page or the two before), else at it.
                start = (i, line_start(p.text, m.start()))
                for j in range(i, max(i - 3, -1), -1):
                    text = pages[j].text if j != i else p.text[:m.start()]
                    brk = list(_SESSION_BREAK.finditer(text))
                    if brk:
                        start = (j, brk[-1].start())
                        break
                if start[0] < bounds[-1][0] or (start[0] == bounds[-1][0] and start[1] < bounds[-1][1]):
                    start = (bounds[-1][0], bounds[-1][1])
                bounds.append((start[0], start[1], d))
                cur = d
                continue
        if found is not None:
            bounds.append((i, found[0], found[1]))
            cur = found[1]
    return bounds


def session_dates(pages: list[PageText], file_date: dt.date | None, title: str = "") -> dict[int, dt.date | None]:
    """The sitting each page starts in (see session_bounds)."""
    bounds = session_bounds(pages, file_date, title)
    out: dict[int, dt.date | None] = {}
    k = 0
    for i, p in enumerate(pages):
        while k + 1 < len(bounds) and (bounds[k + 1][0] < i or (bounds[k + 1][0] == i and bounds[k + 1][1] == 0)):
            k += 1
        out[p.page_number] = bounds[k][2]
    return out


def split_sittings(pages: list[PageText], file_date: dt.date | None, title: str = ""
                   ) -> list[tuple[dt.date | None, list[PageText]]]:
    """The file's pages grouped by sitting; a page where a sitting starts part-way is split in two
    (both parts keep the page number, so citations still point at the printed page)."""
    bounds = sorted(session_bounds(pages, file_date, title), key=lambda b: (b[0], b[1]))
    segs: list[tuple[dt.date | None, list[PageText]]] = [(bounds[0][2], [])]
    k = 1
    for i, p in enumerate(pages):
        cuts = []
        while k < len(bounds) and bounds[k][0] == i:
            cuts.append(bounds[k])
            k += 1
        pos = 0
        for _, off, d in cuts:
            if off > pos:
                segs[-1][1].append(PageText(page_number=p.page_number, text=p.text[pos:off], ocr=p.ocr))
            pos = off
            if segs[-1][1] or segs[-1][0] != d:
                segs.append((d, []))
        segs[-1][1].append(PageText(page_number=p.page_number, text=p.text[pos:], ocr=p.ocr))
    return [(d, ps) for d, ps in segs if ps]


def build_transcript_votes(
    source_file: str, pages: list[PageText], meeting_date: dt.date | None, agenda: list[AgendaItem],
    title: str = "", measure_texts: MeasureTexts | None = None, adopted_before: frozenset[str] = frozenset(),
) -> TranscriptLedger:
    """Votes from a court-reporter transcript, each sitting (meeting, continued meeting) on its own:
    its own attendance roll call and its own date.

    ``adopted_before``: resolutions a certified form or the typed minutes record as adopted at an earlier meeting.
    A resolution is voted on once, so a later reading that names one ('WHEREAS, Resolution 224-15 was adopted ...
    on Tuesday, August 4th; ... that Resolution No. 224-15 be and is hereby rescinded') is a reference to it, and
    the roll call is about the new resolution."""
    votes: list[VoteRecord] = []
    excs: list[Exception_] = []
    roster: set[str] = set()
    for d, seg in split_sittings(pages, meeting_date, title):
        led = _build_transcript_sitting(source_file, seg, d, agenda, measure_texts if d == meeting_date else None,
                                        adopted_before)
        votes += led.votes
        roster |= led.roster
        excs += [e if d == meeting_date else
                 Exception_(e.page_number, e.measure_id, e.commissioner, e.raw_text, e.reason, d)
                 for e in led.exceptions]
    return TranscriptLedger(votes, excs, roster)


_PRESENT_REPLY = re.compile(r"(?i)^\W*(?:here|present|yes)\b")


def _build_transcript_sitting(
    source_file: str, pages: list[PageText], meeting_date: dt.date | None, agenda: list[AgendaItem],
    measure_texts: MeasureTexts | None = None, adopted_before: frozenset[str] = frozenset(),
) -> TranscriptLedger:
    calls = parse_transcript_rollcalls(pages)
    for rc in calls:               # the reporter's spelling ('RODGERS', 'SCARPELI') -> the member
        for e in rc.entries:
            e.name = snap_member(e.name, meeting_date)
        # a resident at the microphone ('MR. MOORE:') or an OCR fragment ('SEA') is not a Board member
        rc.entries = [e for e in rc.entries if e.name in ALL_KEYS]
    calls = [rc for rc in calls if len(rc.entries) >= 2]
    roster: set[str] = set()       # everyone on the board (called at attendance)
    speakers = {snap_member(m.group(1), meeting_date) for p in pages for m in re.finditer(
        r"^(?:COMMISSIONER|MAYOR|DEPUTY MAYOR) ([A-Z'-]+)\s*:", p.text, re.M)}
    known = {snap_member(n, meeting_date) for n in document_roster(pages)} | {e.name for rc in calls for e in rc.entries}
    known = {n for n in known if n in ALL_KEYS}
    absent_at_start = {n for n in (snap_member(a, meeting_date) for a in cover_page_absences(pages, known))
                       if n in ALL_KEYS}
    for rc in calls:
        if rc.attendance:
            roster |= {e.name for e in rc.entries}
            for e in rc.entries:
                # 'Here. All present, Mayor, with the exception of Commissioner Rogers who is absent': the clerk's
                # next words can run on into the member's reply; a reply that starts 'Here' means present.
                if e.value == VoteValue.ABSENT or (not _PRESENT_REPLY.match(e.raw)
                                                   and re.search(r"\babsent\b|excused", e.raw, re.I)):
                    absent_at_start.add(e.name)
                elif e.issue == "no_response" and e.name not in speakers:
                    # called at attendance, never answered and never speaks all meeting
                    absent_at_start.add(e.name)
            break
    roster |= absent_at_start
    if not roster:
        for rc in calls:
            roster |= {e.name for e in rc.entries}

    votes: list[VoteRecord] = []
    excs: list[Exception_] = []
    used: set[str] = {m for m in adopted_before if m.startswith("RES ")}   # ordinances are voted on twice
    last_ord: str | None = None
    closed_ord: str | None = None
    yy = f"{meeting_date.year % 100:02d}" if meeting_date else r"\d{2}"
    spoken_all = {r for rc in calls for r in _spoken_resolutions(rc.window, yy)} if measure_texts else set()
    for rc in calls:
        if rc.attendance:
            continue
        matches = identify_measures(rc, agenda, used, meeting_date, last_ord, closed_ord, measure_texts,
                                    spoken_all - set(_spoken_resolutions(rc.window, yy)))
        for mm in matches:
            # 'Move the ordinance.' names the ordinance whose hearing (or amendment) was just voted on; once the
            # ordinance itself has been voted on, a later unnumbered motion is about something else
            om = re.match(r"(?:HEARING|AMEND|READING) ORD (\d+)$", mm.measure_id)
            last_ord = om.group(1) if om else None
            closed_ord = last_ord if om and (mm.measure_id.startswith("AMEND")
                                             or "to close" in mm.summary.lower()) else None
            if mm.measure_id.startswith(("RES ", "ORD ")):
                used.add(mm.measure_id)
            called = set()
            for e in rc.entries:
                called.add(e.name)
                if e.value is None:
                    excs.append(Exception_(e.page, mm.measure_id, e.name, e.raw, e.issue or "unrecognized_response"))
                    continue
                votes.append(VoteRecord(source_file=source_file, page_number=e.page, meeting_date=meeting_date,
                                        measure_id=mm.measure_id, measure_summary=mm.summary, commissioner=e.name,
                                        vote=e.value, action=mm.action, roll_call_seq=rc.seq, measure_match=mm.how))
                if e.value in (VoteValue.AYE, VoteValue.NAY) and _PARTIAL_ABSTAIN.search(e.raw):
                    # 'Aye, with the exception of Item Number 25-00890, which I abstain on.' The vote on the
                    # measure stands; the abstention on part of it is kept, word for word, as an exception.
                    excs.append(Exception_(e.page, mm.measure_id, e.name, e.raw, "partial_abstention"))
            # Members not captured on this roll call: ABSENT only when they were recorded absent
            # at the attendance roll call. Otherwise the record is silent -> exception, not a guess.
            for name in sorted(roster - called):
                if name in absent_at_start:
                    votes.append(VoteRecord(source_file=source_file, page_number=rc.page, meeting_date=meeting_date,
                                            measure_id=mm.measure_id, measure_summary=mm.summary, commissioner=name,
                                            vote=VoteValue.ABSENT, action=mm.action, roll_call_seq=rc.seq,
                                            measure_match=mm.how))
                else:
                    excs.append(Exception_(rc.page, mm.measure_id, name,
                                           "Member present at roll call but no response captured for this vote",
                                           "not_recorded"))
    return TranscriptLedger(votes, excs, roster)


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def _iso(d: dt.date | None) -> str | None:
    return d.isoformat() if d else None


def agenda_year_typos(items: list[AgendaItem], meeting_date: dt.date | None) -> list[AgendaItem]:
    """An agenda numbers its resolutions in the meeting's year (numbering starts again at 1 each January), so a
    resolution numbered in another year is a typo: the January 7, 2025 agenda lists '8-24', '9-24' and '11-24'
    for the resolutions whose certified forms are 8-25, 9-25 and 11-25; the September 16, 2025 agenda has
    '234-35'. The number is put in the meeting's year unless the agenda already lists that number."""
    if not meeting_date:
        return items
    yy = f"{meeting_date.year % 100:02d}"
    ids = {a.measure_id for a in items}
    out = []
    for a in items:
        m = re.fullmatch(r"RES (\d{1,3})-(\d{2})", a.measure_id or "")
        if m and m.group(2) != yy and f"RES {m.group(1)}-{yy}" not in ids:
            a = AgendaItem(f"RES {m.group(1)}-{yy}", a.item_type, a.sponsor, a.description, a.page_number)
        out.append(a)
    return out


def store_agenda(conn: sqlite3.Connection, source_file: str, meeting_date: dt.date | None, items: list[AgendaItem]) -> None:
    items = agenda_year_typos(items, meeting_date)
    conn.execute("DELETE FROM agenda_items WHERE source_file = ?", (source_file,))
    conn.executemany(
        "INSERT OR REPLACE INTO agenda_items VALUES (?,?,?,?,?,?,?)",
        [(source_file, a.page_number, _iso(meeting_date), a.measure_id, a.item_type, a.sponsor, a.description)
         for a in items],
    )


def load_agenda(conn: sqlite3.Connection, meeting_date: dt.date | None) -> list[AgendaItem]:
    if not meeting_date:
        return []
    rows = conn.execute(
        "SELECT measure_id, item_type, sponsor, description, page_number FROM agenda_items "
        "WHERE meeting_date = ? ORDER BY rowid", (meeting_date.isoformat(),)).fetchall()
    return [AgendaItem(r[0], r[1], r[2] or "", r[3], r[4]) for r in rows]


def _known_meeting(conn: sqlite3.Connection, day: dt.date) -> bool:
    """True if `day` is a scheduled BoC meeting (portal/archive listing) or the date of an ingested file."""
    iso = day.isoformat()
    has_meetings = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meetings'").fetchone()
    if has_meetings and conn.execute("SELECT 1 FROM meetings WHERE meeting_date = ? LIMIT 1", (iso,)).fetchone():
        return True
    return conn.execute("SELECT 1 FROM processed_files WHERE meeting_date = ? LIMIT 1", (iso,)).fetchone() is not None


def resolve_measure_date(conn: sqlite3.Connection, cert: dt.date | None,
                         packet: dt.date | None, continued: bool = False) -> tuple[dt.date | None, str | None]:
    """Choose the meeting date for a certified measure.

    The certification line ("adopted ... at a meeting held <date>") wins when it equals the
    packet's date or names another real meeting (packets sometimes bundle earlier items).
    A certification date that matches no meeting is treated as a clerical/OCR error in the
    source: the packet's date is used and the conflict is returned so it can be logged
    (e.g. RES 261-26 is certified "October 6, 2025" inside the Oct 6, 2026 packet)."""
    if cert is None or packet is None or cert == packet:
        return cert or packet, None
    if _known_meeting(conn, cert):
        return cert, None
    if continued and 0 < (cert - packet).days <= 60:
        return cert, None           # 'adopted ... at a continued meeting held January 20, 2012'

    return packet, (f"Certification line says {cert:%B} {cert.day}, {cert.year}, which is not a known meeting "
                    f"date; using the packet's meeting date {packet.isoformat()}")


def store_certified(conn: sqlite3.Connection, source_file: str, meeting_date: dt.date | None,
                    result: CertifiedResult, agenda: list[AgendaItem], action: str, primary: bool = True) -> int:
    """Store certified grid votes. Each measure is dated by its own certification line
    ("adopted ... at a regular meeting held <date>") when present, else the file's meeting date.
    A resolution number already certified on a different date is flagged, never merged.

    ``primary`` is a resolutions/ordinance packet; otherwise the grids were filed with the minutes. The
    same certified form can be in both: one copy is kept (the packet's), and a copy whose marks differ
    is reported as a source_conflict. Only this file's certified rows are replaced, so votes read from
    the minutes text of the same file are kept."""
    by_id = {a.measure_id: a for a in agenda}
    conn.execute("DELETE FROM votes WHERE source_file = ? AND vote_basis = 'certified_grid'", (source_file,))
    conn.execute("DELETE FROM vote_exceptions WHERE source_file = ? AND basis = 'certified_grid'", (source_file,))

    def exc(page: int, day: dt.date | None, mid: str | None, who: str | None, raw: str, reason: str) -> None:
        conn.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id,"
                     " commissioner, raw_text, reason, basis) VALUES (?,?,?,?,?,?,?, 'certified_grid')",
                     (source_file, page, _iso(day), mid, who, raw, reason))

    seq_of: dict[str, int] = {}
    flagged: set[str] = set()
    elsewhere: dict[str, dict[str, str] | None] = {}    # measure -> the other file's marks, when certified there
    n = 0
    for v in result.votes:
        if v.commissioner not in ALL_KEYS:            # never a member's vote under a name no member had
            exc(v.page_number, meeting_date, v.measure_id, None,
                f"grid column read as {v.commissioner!r} (mark {v.vote.value}) is not a member of the Board",
                "grid_column_unidentified")
            continue
        seq = seq_of.setdefault(v.measure_id, len(seq_of) + 1)
        a = by_id.get(v.measure_id)
        mdate, conflict = resolve_measure_date(conn, result.cert_dates.get(v.measure_id), meeting_date,
                                               v.measure_id in result.continued)
        if v.measure_id not in elsewhere:
            rows = conn.execute(
                "SELECT v.source_file, v.commissioner, v.vote, pf.document_type FROM votes v JOIN processed_files pf "
                "USING (source_file) WHERE v.measure_id = ? AND v.meeting_date IS ? AND v.vote_basis = 'certified_grid' "
                "AND v.source_file != ?", (v.measure_id, _iso(mdate), source_file)).fetchall()
            if rows and primary and all(r[3] == "minutes" for r in rows):
                # the packet replaces copies read from minutes attachments
                conn.execute("DELETE FROM votes WHERE measure_id = ? AND meeting_date IS ? AND vote_basis = "
                             "'certified_grid' AND source_file IN (SELECT source_file FROM processed_files "
                             "WHERE document_type = 'minutes')", (v.measure_id, _iso(mdate)))
                rows = []
            elsewhere[v.measure_id] = {r[1]: r[2] for r in rows} if rows else None
            if rows:
                other = {r[1]: r[2] for r in rows}
                mine = {x.commissioner: x.vote.value for x in result.votes if x.measure_id == v.measure_id}
                if any(other.get(k) not in (None, val) for k, val in mine.items()):
                    exc(v.page_number, mdate, v.measure_id, None,
                        f"certified grid differs from {rows[0][0]}: here {mine}, there {other}", "source_conflict")
        if elsewhere[v.measure_id] is not None:
            continue                                     # already certified from another copy of this form
        if conflict and v.measure_id not in flagged:
            exc(v.page_number, mdate, v.measure_id, None, conflict, "certification_date_conflict")
        summary = result.titles.get(v.measure_id, "") or (a.description if a else "") or v.measure_id
        if a and result.titles.get(v.measure_id):
            summary = a.description  # agenda wording is the clearest one-line summary
        if v.measure_id not in flagged:
            other = conn.execute(
                "SELECT DISTINCT meeting_date, source_file FROM votes WHERE measure_id = ? AND measure_match = "
                "'certified_record' AND meeting_date IS NOT ? AND source_file != ?",
                (v.measure_id, _iso(mdate), source_file)).fetchall()
            for od, of in other:
                exc(v.page_number, mdate, v.measure_id, None,
                    f"Number {v.measure_id} also certified on {od} in {of}", "duplicate_measure_number")
            flagged.add(v.measure_id)
        conn.execute(
            "INSERT OR REPLACE INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary,"
            " commissioner, vote, action, roll_call_seq, measure_match, vote_basis) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (source_file, v.page_number, _iso(mdate), v.measure_id, summary, v.commissioner,
             v.vote.value, action, seq, "certified_record", "certified_grid"))
        n += 1
    for e in result.exceptions:
        exc(e.page_number, resolve_measure_date(conn, result.cert_dates.get(e.measure_id or ""), meeting_date,
                                                (e.measure_id or "") in result.continued)[0],
            e.measure_id, e.commissioner, e.raw_text, e.reason)
    return n


def ordinance_stage_dates(conn: sqlite3.Connection, measure_ids: set[str]) -> dict[str, tuple[set[str], set[str]]]:
    """{'ORD 3407': ({'2018-12-04'}, {'2018-12-20'})}: introduction and final-adoption dates printed in the
    ordinances' headers (adoption copies only for the adoption date). Empty when the table is absent."""
    ords = sorted(m.split()[1] for m in measure_ids if re.fullmatch(r"ORD \d{3,4}", m))
    if not ords or not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'ordinance_headers'").fetchone():
        return {}
    out: dict[str, tuple[set[str], set[str]]] = {}
    for no, intro, adopted in conn.execute(
            "SELECT ord_no, introduced_on, adopted_on FROM ordinance_headers WHERE ord_no IN (%s)" % ",".join("?" * len(ords)),
            ords):
        i, a = out.setdefault(f"ORD {no}", (set(), set()))
        if intro:
            i.add(intro)
        if adopted:
            a.add(adopted)
    # a day named as both (re-introduced and adopted the same night) decides nothing
    return {k: (i - a, a - i) for k, (i, a) in out.items()}


def _pair_closed_sessions(day: str, exec_res: list[str], ledger: TranscriptLedger, meeting_date: dt.date | None,
                          certified: dict[tuple[str, str, str], str]) -> dict[tuple[str, int], str]:
    """Pair a day's transcript EXEC SESSION roll calls with its certified closed-session resolutions.

    The Board often closes the meeting twice (before and after the public business), each time by a numbered
    resolution on a signed Record of Vote; the transcript's roll calls on going into executive session are the
    same votes. With as many roll calls as resolutions or fewer, each roll call (in the order held) is paired with
    the first unpaired resolution (in number order) whose recorded votes agree with every vote in the roll call,
    so it is not counted twice. A roll call no resolution agrees with stays as it is; with more roll calls than
    resolutions nothing is paired (one of them is something else)."""
    def member(v: VoteRecord) -> str:
        return v.commissioner if v.commissioner in ALL_KEYS else snap_member(v.commissioner, v.meeting_date or meeting_date)

    calls: dict[int, dict[str, str]] = {}
    for v in ledger.votes:
        if v.measure_id == "EXEC SESSION" and _iso(v.meeting_date or meeting_date) == day:
            calls.setdefault(v.roll_call_seq, {})[member(v)] = v.vote.value
    if not calls or len(calls) > len(exec_res):
        return {}
    free = sorted(exec_res, key=lambda m: [int(x) for x in re.findall(r"\d+", m)][::-1])   # 'RES 47-18' -> (18, 47)
    out: dict[tuple[str, int], str] = {}
    for seq in sorted(calls):
        agree = [r for r in free if all(certified.get((day, r, who)) == vote for who, vote in calls[seq].items())]
        if agree:
            out[(day, seq)] = agree[0]
            free.remove(agree[0])
    return out


def store_transcript(conn: sqlite3.Connection, source_file: str, meeting_date: dt.date | None,
                     ledger: TranscriptLedger) -> int:
    """Insert transcript votes, skipping roll calls already covered by a certified record
    (recording a source_conflict exception if they disagree)."""
    conn.execute("DELETE FROM votes WHERE source_file = ? AND vote_basis != 'certified_grid'", (source_file,))
    conn.execute("DELETE FROM vote_exceptions WHERE source_file = ? AND basis != 'certified_grid'", (source_file,))
    certified: dict[tuple[str, str, str], str] = {}
    days = {d for d in [meeting_date] + [v.meeting_date for v in ledger.votes] if d}
    for d in days:
        for mid, name, vote in conn.execute(
            "SELECT measure_id, commissioner, vote FROM votes WHERE meeting_date = ? AND measure_match = 'certified_record'",
            (d.isoformat(),)):
            certified[(d.isoformat(), mid, name)] = vote
    certified_measures = {(k[0], k[1]) for k in certified}
    # A transcript "EXEC SESSION" roll call is the same vote as a certified closed-session
    # resolution of that date (often not on the agenda); map it so it is not counted twice.
    alias: dict[tuple[str, str], str] = {}
    seq_alias: dict[tuple[str, int], str] = {}      # two closed sessions at one meeting: see _pair_closed_sessions
    for d in days | {e.meeting_date for e in ledger.exceptions if e.meeting_date}:
        exec_res = [r[0] for r in conn.execute(
            "SELECT DISTINCT measure_id FROM votes WHERE meeting_date = ? AND measure_match = 'certified_record' "
            "AND (measure_summary LIKE '%executive session%' OR measure_summary LIKE '%closed session%')",
            (d.isoformat(),))]
        if len(exec_res) == 1:
            alias[(d.isoformat(), "EXEC SESSION")] = exec_res[0]
        elif exec_res:
            seq_alias.update(_pair_closed_sessions(d.isoformat(), exec_res, ledger, meeting_date, certified))
    n = 0
    stage = ordinance_stage_dates(conn, {v.measure_id for v in ledger.votes})
    for v in ledger.votes:
        day = _iso(v.meeting_date or meeting_date)
        if v.measure_id in stage and day:
            # the ordinance's own header says which reading this day was (2016+): intro day -> first reading
            intro, adopted = stage[v.measure_id]
            act = "introduction" if day in intro else "adoption" if day in adopted else None
            if act and act != v.action:
                v = v.model_copy(update={"action": act})
        if v.commissioner not in ALL_KEYS:
            v = v.model_copy(update={"commissioner": snap_member(v.commissioner, v.meeting_date or meeting_date)})
        if v.commissioner not in ALL_KEYS:            # a misread name ('IS', "HE'S"): report, never store
            conn.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id,"
                         " commissioner, raw_text, reason, basis) VALUES (?,?,?,?,?,?,?, 'minutes')",
                         (source_file, v.page_number, day, v.measure_id, None,
                          f"vote {v.vote.value} attributed to {v.commissioner!r}, not a member of the Board",
                          "unknown_member"))
            continue
        if (day, v.measure_id) in alias:
            v = v.model_copy(update={"measure_id": alias[(day, v.measure_id)]})
        elif v.measure_id == "EXEC SESSION" and (day, v.roll_call_seq) in seq_alias:
            v = v.model_copy(update={"measure_id": seq_alias[(day, v.roll_call_seq)]})
        if (day, v.measure_id) in certified_measures:
            cv = certified.get((day, v.measure_id, v.commissioner))
            if cv and cv != v.vote.value:
                conn.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id,"
                             " commissioner, raw_text, reason, basis) VALUES (?,?,?,?,?,?,?, 'minutes')",
                             (source_file, v.page_number, day, v.measure_id, v.commissioner,
                              f"{v.vote_basis or 'transcript'}={v.vote.value} certified={cv}", "source_conflict"))
            continue
        conn.execute(
            "INSERT OR REPLACE INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary,"
            " commissioner, vote, action, roll_call_seq, measure_match, vote_basis) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (source_file, v.page_number, _iso(v.meeting_date or meeting_date), v.measure_id, v.measure_summary,
             v.commissioner, v.vote.value, v.action, v.roll_call_seq, v.measure_match, v.vote_basis or "transcript"))
        n += 1
    for e in ledger.exceptions:
        day = _iso(e.meeting_date or meeting_date)
        conn.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id, commissioner,"
                     " raw_text, reason, basis) VALUES (?,?,?,?,?,?,?, 'minutes')",
                     (source_file, e.page_number, day, alias.get((day or "", e.measure_id or ""), e.measure_id),
                      e.commissioner, e.raw_text, e.reason))
    return n


# ---------------------------------------------------------------------------
# Typed minutes (2008-2012): the clerk's summary of each motion
# ---------------------------------------------------------------------------
#
#   ROLL CALL:
#   Commissioner Tucci - Absent/Excused
#   ...
#   No. 302-09
#   ... Introduced by Commissioner Petracco, seconded by Commissioner Scarpelli. All ayes
#   on a roll call vote. Commissioner Evans "NAY"
#
# 'All ayes' is applied to the members the roll call lists as present; a member named with
# NAY / abstained / absent overrides it. Anything less explicit becomes an exception.

_TM_TITLE = r"(?:commissioners?|mayor|deputy\s+mayor)"
_TM_TITLE_OCR = r"(?:commissioners?|mayor|deputy\s+mayor|c\S{2,10}?sioners?)"    # 'C'0(!'1missioner' in scans
_TM_NAME = r"(?-i:[A-Z][A-Za-z'-]+)"
# Who moved: 'Commissioner Mayor Cocchiola', 'Commissioner Joseph P. Scarpelli', 'Commissioner Tucci FOR
# Commissioner Evans', 'Commissioner Evans (Via Telephone Conference)', 'the Board of Commissioners; read by Mayor X'
_TM_MOVER = (r"(?:the\s+Board\s+of\s+Commissioners\s*[;,]?\s*read\s+by\s+)?"
             r"(?:" + _TM_TITLE_OCR + r"\s*)+(?:" + _TM_NAME + r"(?:\s+(?:" + _TM_NAME + r"|[A-Z]\.))*)?"
             r"(?:\s*\([^)]{0,60}\)|\s+for\s+(?:" + _TM_TITLE + r"\s*)+" + _TM_NAME + r")?")
_TM_SECOND = r"(?:" + _TM_TITLE_OCR + r"\s*)+(?:" + _TM_NAME + r")?(?:\s*\([^)]{0,60}\))?"
_TM_MOTION = re.compile(
    r"(?:(?:on\s+)?(?:a\s+)?motion(?P<what>\s+to\s+[^.]{2,160}?)?\s*(?:was\s+made\s+)?by"
    r"|(?:was\s+)?(?:re-?)?[il1|]?\s?n\s?troduced(?:\s+for\s+(?:first|second)(?:\s+and\s+final)?\s+reading)?\s*by"
    r"|moved\s+by|offered\s+by)\s*"
    r"(?P<mover>" + _TM_MOVER + r")?\s*[,.;]?\s*(?:and\s+)?seconded\s+by\s*"
    r"(?P<second>" + _TM_SECOND + r")?", re.I)
# 'Commissioner Evans made a motion that this ordinance be introduced ... . Motion was seconded by Commissioner
# Tucci.' and the bare 'Motion was seconded by ...' after a mover sentence.
_TM_MOTION_ALT = re.compile(
    r"(?:(?P<mover>" + _TM_TITLE + r"\s+" + _TM_NAME + r")\s+made\s+a\s+motion(?P<what>\s+(?:to|that)\s+[^.]{2,220}?)"
    r"\.?\s*,?\s*(?:and\s+)?(?:the\s+)?motion\s+(?:was\s+)?seconded\s+by\s*"
    r"|\bmotion\s+was\s+seconded\s+by\s*)"
    r"(?P<second>" + _TM_SECOND + r")?", re.I)
_TM_SECTION = re.compile(r"^(?-i:[A-Z][A-Z /&'-]{3,}?)\s*(?:\(\d+\))?\s*:\s*(.*)$", re.I)
_TM_RES = re.compile(
    r"[ \t]*(?:(?:(?:Resolution\s+)?N[O0]\.?|Resolution\s*#)\s*[#:]?\s*[a-z]?\s*(\d{1,3}[A-Z]?)\s*-\s*(\d{2})\b"   # No. 129-08 / N0. / No.e215-11 / 91A-08 / Resolution# 211-11
    r"|(\d{1,3}[A-Z]?)\s*-\s*(\d{2})\s+(?=WHEREAS|BE\s+IT|RESOLVED|NOW\b))", re.I)   # '136-08 WHEREAS' / '189-09' + newline
_TM_RESOLVED = re.compile(r"(?:NOW,?\s+THEREFORE,?\s+)?BE\s+IT\s+(?:FURTHER\s+)?RESOLVED", re.I)


def _tm_resolution_summary(body: str, limit: int = 300) -> str:
    """What a typed resolution is about: its first sentence, plus its resolving clause when that differs."""
    t = re.sub(r"\s+", " ", body).strip()
    first = re.split(r";|\.\s+(?=WHEREAS|NOW\b|BE\s+IT)", t, maxsplit=1)[0][:160]   # clauses end '; and'; 'J.' doesn't
    rm = None
    for rm in _TM_RESOLVED.finditer(t):
        break                                         # the first resolving clause names the action
    if rm and rm.start() > len(first):
        return f"{first} … {t[rm.start(): rm.start() + limit]}"[:limit]
    return t[:limit]
_TM_ALL_AYES = re.compile(r"(?:\ball?|(?<![A-Za-z])\W?[Aa]?[lI1|i]{2})\s*[\"“”']?\s*(?:ayes?|yeas?|in\s+favou?r)\b"
                          r"|\bunanimous\w*|\ball\s+voted\s+(?:aye|yes|in\s+favou?r)"
                          r"|(?:^|[.;]\s+)ayes\s+on\s+a\s+roll\s+call",      # 'All' lost in the scan: '... Petracco. ayes on a roll call vote'
                          re.I | re.M)
_TM_VOTE_WORDS = re.compile(r"\bayes?\b|\bnays?\b|roll\s+call\s+vote|\bvoted\b|\babstain|\bcarried\b|\bunanimous", re.I)
_TM_OVERRIDE = re.compile(
    r"(?P<names>" + _TM_TITLE + r"\s+" + _TM_NAME + r"(?:\s*(?:,|&|\band\b)\s*(?:" + _TM_TITLE + r"\s+)?" + _TM_NAME + r")*)"
    r"(?:\s*\(?\s*(?:via|by)\s+tele\w*(?:\s+conference)?(?:\s+call)?\s*\)?)?"     # 'Commissioner Evans Via Telephone Conference Call "Aye"'
    r"\s*[-–:,]?\s*[\"“”'(]*\s*(?P<val>no\s+vote[^.]{0,60}?not\s+present|no\s+vote|not\s+voting|did\s+not\s+vote|"
    r"nay|no\b(?!\s+vote)|voted\s+no|voting\s+no|opposed|abstain\w*|recus\w*|absent(?:\s*/\s*excused)?|excused|"
    r"(?:voted\s+|voting\s+)?(?:aye|yea|yes)\b)",       # explicit per-member 'Commissioner Scarpelli "Aye"'
    re.I)
_TM_PAREN_OVERRIDE = re.compile(
    r"\(\s*(?P<val>abstain\w*|nay|no|absent)\s*[-–:]\s*(?P<names>" + _TM_TITLE + r"\s+" + _TM_NAME
    + r"(?:\s*(?:,|&|\band\b)\s*(?:" + _TM_TITLE + r"\s+)?" + _TM_NAME + r")*)", re.I)
_TM_ROLL_LINE = re.compile(r"(?:commissioner|mayor|deputy\s+mayor)\s+((?-i:(?:[A-Z][A-Za-z'-]*\.?\s*){0,3}?)" + _TM_NAME
                           + r"(?:,?\s*(?-i:I{1,3}|IV|Jr\.?|Sr\.?))?)\s*[-–:,]?\s*"
                           r"(presen\w*|absent\s*/\s*excused|absent\s*-\s*excused|absent|excused)", re.I)   # 'PresenWia' = 'Present/Via'
_TM_MOVEMENT = re.compile(r"(?:commissioner|mayor|deputy\s+mayor)\s+(" + _TM_NAME + r")\s+(?P<how>arrived|entered|returned|"
                          r"joined\s+the\s+meeting|took\s+(?:his|her)\s+seat|left|departed|was\s+excused|"
                          r"excused\s+(?:himself|herself)|stepped\s+(?:out|down\s+from\s+the\s+d\w+)|exited)", re.I)
_TM_ROLL_HEADER = re.compile(r"(?im)^\s*ROLL\s+CALL\s*:")
# 'Meeting continued to Tuesday, February 9, 2010 ... A continued meeting was held on Tuesday, February 9, 2010':
# what follows happened on that day.
# Also 'Continued Meeting of Tuesday, July 15, 2008 held on Wednesday, July 16 2008' and 'A continued meeting
# of January 26, 2010 was held on Friday, January 29, 2010' (the second date is the sitting); a bare
# 'continued meeting of <date>' names the original meeting and is not a sitting, nor is 'will be held on'.
_TM_CONTINUED = re.compile(r"(?i)(?:continued|reconvened|adjourned)\s+meeting\s+"
                           r"(?:of\s+(?:[A-Z][a-z]+day,?\s+)?[A-Z][a-z]+\s+\d{1,2},?\s+\d{4}\s+)?"
                           r"(?:(?:was\s+)?held\s+on\s+)?(?:[A-Z][a-z]+day,?\s+)?"
                           r"([A-Z][a-z]+\s+\d{1,2},?\s+\d{4})")
# 'All Ayes on a roll call vote. Commissioner Scarpelli, Commissioner Petracco, Commissioner Evans, Commissioner
# Tucci and Mayor Cocchiola': the clerk lists who voted (2008 reorganization, after new members took office).
_TM_VOTER_LIST = re.compile(
    r"roll\s+call\s+vote\s*[.:]?\s*(?P<names>" + _TM_TITLE + r"\s+" + _TM_NAME
    + r"(?:\s*(?:,|&|\band\b)\s*(?:" + _TM_TITLE + r"\s+)?" + _TM_NAME + r"){2,})(?![A-Za-z'-])"
    # not when the names are the subject of something else ('Commissioners Scarpelli, Petracco & Tucci via
    # telephone conference', '... were absent')
    r"(?!\s*[-–:,]?\s*[\"“”'(]*\s*(?:nay|no\b|abstain|absent|excused|aye|yes|yea|voted|recus|opposed|present|"
    r"via\b|by\s+tele|on\s+the\s+(?:tele)?phone|participat|attend|joined|left|arrived|entered|were\b|was\b|are\b|is\b))",
    re.I)
_TM_SENT_END = re.compile(r"\.(?=\s+[A-Z(\"“]|\s*$)")


def _tm_tail(text: str, m: re.Match) -> str:
    """The rest of the motion's own sentence after 'seconded by X': what the motion did
    ('... the December 4, 2007 meeting minutes were approved.'). It ends at the sentence end, at the
    vote result ('All ayes') or at a section heading, whichever comes first."""
    tail = text[m.end(): m.end() + 400]
    cuts = [len(tail)]
    for rx in (_TM_SENT_END, _TM_VOTE_WORDS, re.compile(r"\n\s*[A-Z][A-Z /&'-]{3,}\s*(?:\(\d+\))?\s*:")):
        hit = rx.search(tail)
        if hit:
            cuts.append(hit.start() + (1 if rx is _TM_SENT_END else 0))
    cut = min(cuts)
    out = tail[:cut] if cut < len(tail) else tail[:200]
    return re.sub(r"(?i)[\s,]*\ball\s*$", "", out)


def _tm_value(word: str) -> VoteValue | None:
    """Normalised value of an explicit per-member note; None when it fits no allowed value
    ('No Vote' / 'not voting' while present is neither NAY nor ABSTAIN): recorded as an exception."""
    w = re.sub(r"\s+", " ", word.lower())
    if re.search(r"not present", w):
        return VoteValue.ABSENT                      # "No Vote, was not present during roll call"
    if re.match(r"no vote|not voting|did not vote", w):
        return None
    if w.startswith(("abstain", "recus")):
        return VoteValue.ABSTAIN
    if w.startswith(("absent", "excused")):
        return VoteValue.ABSENT
    if re.match(r"(?:vot\w+ )?(?:aye|yea|yes)\b", w):
        return VoteValue.AYE
    return VoteValue.NAY


def _tm_names(names: str, known: set[str]) -> list[str]:
    toks = re.findall(_TM_NAME, re.sub(r"(?i)\b(?:commissioners?|mayor|deputy|and)\b", " ", names))
    out = []
    for t in toks:
        n = match_roster(t.upper(), known) if known else t.upper()
        if n in known and n not in out:
            out.append(n)
    return out


def typed_attendance(text: str, known: set[str]) -> tuple[set[str], set[str], set[str]]:
    """(present, absent, uncertain) from the last ROLL CALL block before the first motion. A line that
    says both ('Commissioner Evans -Present- Absent/Excused') leaves that member uncertain."""
    first_motion = _TM_MOTION.search(text)
    head = text[: first_motion.start()] if first_motion else text
    blocks = [m.end() for m in _TM_ROLL_HEADER.finditer(head)]
    if not blocks:
        return set(), set(), set()
    return _roll_block(head[blocks[-1]: blocks[-1] + 700], known)


def typed_attendance_blocks(text: str, known: set[str]) -> list[tuple[int, set[str], set[str], set[str]]]:
    """Every attendance taken in the record, in order: the opening one (the last ROLL CALL before the first
    motion) at position 0, then each later ROLL CALL (after an executive session, or at a continued
    meeting on another day) at its own position."""
    first_motion = _TM_MOTION.search(text)
    fm = first_motion.start() if first_motion else len(text)
    out = [(0, *typed_attendance(text, known))]
    for m in _TM_ROLL_HEADER.finditer(text):
        if m.start() > fm:
            present, absent, uncertain = _roll_block(text[m.end(): m.end() + 700], known)
            if present | absent | uncertain:
                out.append((m.start(), present, absent, uncertain))
    return out


def _roll_block(block: str, known: set[str]) -> tuple[set[str], set[str], set[str]]:
    present, absent, uncertain = set(), set(), set()
    for m in _TM_ROLL_LINE.finditer(block):
        rest = block[m.end(): block.find("\n", m.end()) if "\n" in block[m.end():] else len(block)]
        both = bool(re.search(r"absent|excused", rest, re.I)) if m.group(2).lower().startswith("presen") else \
            bool(re.search(r"present", rest, re.I))
        full = m.group(1)               # 'Thomas J. Evans' / 'Mauro G.Tucci' / 'John V. Kelly, III'
        up = surname(full)
        if not up:
            continue
        raw = next((t for t in reversed(re.findall(r"[A-Za-z'-]+", full)) if t.upper() == up), up.title())
        name = match_roster(up, known) if known else up
        if known and name not in known:
            # listed in the roll call itself: enough, if the name is cleanly written (not an OCR fragment)
            if not re.fullmatch(r"(?:Mc|Mac|O'|De|Di|Del|La|Le)?[A-Z][a-z']{2,}", raw) or raw.upper() in _NOT_NAMES:
                continue
            name = raw.upper()
        if both:
            uncertain.add(name)
            continue
        (absent if re.match(r"absent|excused", m.group(2), re.I) else present).add(name)
    return present - uncertain, absent - present - uncertain, uncertain


_TM_ADOPT = re.compile(r"second\s+(?:and\s+final\s+)?reading|final\s+(?:reading|adoption|passage)|\badopt", re.I)
_TM_INTRO = re.compile(r"first\s+reading|introduced\s+and\s+passed|\bintroduc", re.I)
_TM_PROCEDURAL = (("BUDGET HEARING", r"public\s+hearing\s+(?:for|on)\s+the\s+(?:\d{4}\s+)?(?:municipal\s+)?budget"
                                    r"|budget\s+public\s+hearing"),
                  ("BILLS", r"\bbills?\b"), ("MINUTES", r"\bminutes\b"), ("ADJOURN", r"\badjourn"),
                  ("EXEC SESSION", r"executive\s+session|closed\s+session"),
                  ("COMMUNICATIONS", r"communication|correspondence"), ("REPORTS", r"\breports?\b"),
                  ("PUBLIC COMMENT", r"public\s+(?:comment|portion)"))


# An ordinance item's own header line: 'Ordinance No. 3202', 'Commissioner Evans/Ordinance No. 3077',
# 'Commissioner Evans Ordinance No. 3079', 'Bond Ordinance No. 3055 was introduced for second reading'
_TM_ORD_HDR = re.compile(r"(?im)^[^A-Za-z0-9\n]{0,3}"                       # OCR specks before the line
                         r"(?:(?:commissioner|mayor|deputy\s+mayor)\s+[A-Z][A-Za-z'-]+\s*(?:/\s*)?(?:for\s+)?){0,3}"
                         r"(?:(?:bond|capital|general)\s+)?ordinance\s+(?:number|no\.?|#)?\s*(\d{4})(?![0-9A-Za-z])")
_TM_ORD_SECTION = re.compile(r"ORDINANCE|HEARING|READING|INTRODUCTION")
# Headings that start a new part of the meeting (not 'FROM:' inside a transfer table, nor 'PUBLIC
# COMMENT:' inside an ordinance hearing).
_TM_MAJOR = re.compile(r"(?:MINUTES|COMMUNICATIONS?|CORRESPONDENCE|REPORTS?|BILLS|ORDINANCE|PUBLIC\s+HEARING|"
                       r"RESOLUTION|MEETING\s+OPEN|PUBLIC\s+COMMENT|ADJOURN|OLD\s+BUSINESS|NEW\s+BUSINESS|"
                       r"PROCLAMATION|PRESENTATION|EXECUTIVE\s+SESSION|CLOSED\s+SESSION)")


def _tm_object(own: str, section: str, sec_at: int, res_at: int, ord_hdr_at: int, ord_at: int) -> str | None:
    """Is this motion about a resolution or an ordinance? The motion's own words decide first; then the
    nearest item header before it (a resolution number line or an ordinance header line), unless a new
    section of the other kind began after that header. A number named inside an item's text never decides."""
    lo = own.lower()
    if re.search(r"\bordinance\b", lo) and ord_at >= 0:
        return "ordinance"
    if re.search(r"\bresolution\b", lo) and res_at >= 0:
        return "resolution"
    pos, obj = max((res_at, "resolution"), (ord_hdr_at, "ordinance"))
    if pos < 0:
        return "ordinance" if _TM_ORD_SECTION.search(section) and ord_at >= 0 else None
    if sec_at > pos and _TM_MAJOR.match(section):   # a new part of the meeting began after the item header
        if obj == "resolution" and "RESOLUTION" not in section:
            return "ordinance" if _TM_ORD_SECTION.search(section) and ord_at > sec_at else None
        if obj == "ordinance" and not _TM_ORD_SECTION.search(section) and not section.startswith("PUBLIC COMMENT"):
            return None
    return obj


def _tm_measure(own: str, context: str, section: str, res: str | None, ordn: str | None,
                obj: str | None) -> tuple[str, str, str, str]:
    """(measure_id, action, measure_match, summary) for one typed-minutes motion.
    own: the motion's own sentence; context: the text before it."""
    lo = own.lower()
    for mid, rx in _TM_PROCEDURAL:                  # what the motion says it is for
        if re.search(rx, lo) and not re.search(r"\b(?:ordinance|resolution)\b", lo):
            return mid, "approval", "procedural", ""
    if obj == "ordinance" and ordn:
        if re.search(r"\btabl(?:e|ed|ing)\b", lo):
            return f"ORD {ordn}", "tabled", "minutes_record", f"Motion to table Ordinance {ordn}"
        if re.search(r"(?:open|close)\w*\s+(?:the\s+)?public\s+hearing", lo):
            verb = "open" if "open" in lo else "close"
            return f"HEARING ORD {ordn}", "approval", "minutes_record", f"Motion to {verb} the public hearing on Ordinance {ordn}"
        if _TM_ADOPT.search(lo):
            action = "adoption"
        elif re.search(r"first\s+reading|introduced\s+and\s+passed", lo):
            action = "introduction"
        elif re.search(r"HEARING|SECOND|FINAL|ADOPTION", section):
            action = "adoption"
        elif re.search(r"INTRODUCTION|FIRST", section):
            action = "introduction"
        elif _TM_ADOPT.search(context[-300:]):
            action = "adoption"
        elif _TM_INTRO.search(context[-300:]):
            action = "introduction"
        else:
            if re.match(r"\W*[il1|]?\s?n\s?troduced\s+by", own, re.I):
                return "", "", "unidentified", ""   # resolution-style motion under a stale ordinance header
            action = ""                             # the record doesn't say which reading
        return f"ORD {ordn}", action, "minutes_record", f"Ordinance {ordn}" + (f" ({action})" if action else "")
    if obj == "resolution" and res:
        return res, "adoption", "minutes_record", ""
    for mid, rx in _TM_PROCEDURAL:                  # otherwise the section it sits in
        if re.search(rx, section.lower()):
            return mid, "approval", "procedural", ""
    return "", "", "unidentified", ""


_ADJOURN = re.compile(r"motion\s+to\s+adjourn(?!\s+(?:to|into)\s+(?:an?\s+)?(?:executive|closed))|\bADJOURNMENT\s*:", re.I)
# A certified document filed after the minutes opens with the clerk's form heading: 'BOARD OF COMMISSIONERS
# / TOWNSHIP OF NUTLEY, NEW JERSEY / Attach To Official Minutes' (often OCR-damaged: 'Auach To Offic',
# 'A.Hach 'fo Offic') or an 'Introduced by: / Seconded by:' block. A Record of Vote table alone is not
# enough: the clerk sometimes pastes one into the minutes text itself.
# The certified form's heading stands on a line of its own ("BOARD OF COMMISSIONERS"); body text such
# as "BE IT RESOLVED by the BOARD OF COMMISSIONERS" or a transcript's running header must not match.
_ATTACH_FORM = re.compile(r"(?m)^\W{0,3}[BH]OARD\s+OF\s+C\S{0,3}MM?ISSIONERS\W{0,3}$")
_ATTACH_NOTE = re.compile(r"\bA\S{0,4}ch\b\W{0,4}\S{1,3}\s+Offi\w*\s+Minutes")
_ATTACH_BLOCK = re.compile(r"(?:Introduced|Seconded)\s*by\s*:", re.I)
_RECORD_OF_VOTE = re.compile(r"Record\s+of\s+Vote", re.I)


def _is_attachment_page(p: PageText) -> bool:
    top = p.text[:300]
    return bool(_ATTACH_NOTE.search(top) or _ATTACH_BLOCK.search(top)
                or (_ATTACH_FORM.search(top) and re.search(r"Offi\w*\s+Minutes|Introduced|Seconded", p.text[:700], re.I)))


def certified_attachment_start(pages: list[PageText]) -> int | None:
    """Index of the first page of certified resolutions/ordinances filed after the minutes text."""
    for i, p in enumerate(pages):
        if i and _is_attachment_page(p):
            return i
    return None


def minutes_body_pages(pages: list[PageText]) -> list[PageText]:
    """The minutes themselves: through the last adjournment before any attached certified documents
    (reports and certified resolutions filed after the minutes are not motions)."""
    first = certified_attachment_start(pages)
    limit = first if first is not None else len(pages)
    adj = [i for i, p in enumerate(pages[:limit]) if _ADJOURN.search(p.text)]
    return pages[: adj[-1] + 1] if adj else pages[:limit]


@dataclass
class _TMRollCall:
    seq: int
    start: int
    page: int
    mid: str
    action: str
    how: str
    summary: str
    own: str
    outcome: str
    raw: str
    res_at: int = -1
    note: str = ""


# A line that continues a sentence ('... for the base bid and\nOrdinance #3183 in the amount of') is a
# reference inside an item's text, not the item's own header.
_TM_WRAPPED_REF = re.compile(r"(?i)\b(?:and|or|the|of|from|by|to|under|per|with|in|for|pursuant|see|said|via)\s*$")
# 'the Municipal Clerk read the following executive session resolution. Motion to introduce by ...
# All Ayes on a roll call vote.\nResolution# 211-11\nWHEREAS ...': the number is printed after the vote.
_TM_FOLLOWING = re.compile(r"(?i)\bfollowing\s+(?:[\w-]+\s+){0,3}resolution\b[^.]{0,40}\.?\s*$")


def _tm_roll_calls(text: str, page_at, date: str, by_id: dict[str, AgendaItem]) -> list[_TMRollCall]:
    """Pass 1: every motion that records a vote, with the measure it is about."""
    yy = date[2:4] if date[:2] in ("19", "20") else None
    motions = list(_TM_MOTION.finditer(text))
    motions = sorted(motions + [a for a in _TM_MOTION_ALT.finditer(text)
                                if not any(b.start() < a.end() and a.start() < b.end() for b in motions)],
                     key=lambda x: x.start())
    out: list[_TMRollCall] = []
    # Item headers and section headings anywhere before a motion (a public hearing or a long resolution
    # can run for pages between its header and its vote).
    res_hdrs: list[tuple[int, str]] = []
    for lm in re.finditer(r"(?m)^", text):
        rm = _TM_RES.match(text, lm.start())
        if rm and (rm.group(1) or (yy is None or rm.group(4) == yy)):   # a bare number must carry this year
            res_hdrs.append((rm.end(), res_id(rm.group(1) or rm.group(3), rm.group(2) or rm.group(4))))
    # An item's header line, not a wrapped reference such as '(Amend/Correct\nOrdinance No. 3105)'.
    ord_hdrs = [(h.start(), h.group(1)) for h in _TM_ORD_HDR.finditer(text)
                if not re.match(r"\s*\)", text[h.end():])
                and not _TM_WRAPPED_REF.search(text[max(0, h.start() - 40):h.start()])
                and not _ORD_REFERENCE_CONTEXT.search(text[max(0, h.start() - 120):h.start()])
                and text[max(0, h.start() - 120):h.start()].count("(") <= text[max(0, h.start() - 120):h.start()].count(")")]
    sections: list[tuple[int, str]] = []
    for lm in re.finditer(r"[^\n]+", text):
        line = lm.group(0).strip()
        if _TM_SECTION.match(line) and line[:1].isupper() and line.split(":")[0].isupper():
            sections.append((lm.start(), line.split(":")[0].upper()))

    def last_before(items: list[tuple[int, str]], pos: int) -> tuple[int, str | None]:
        best: tuple[int, str | None] = (-1, None)
        for p, val in items:
            if p >= pos:
                break
            best = (p, val)
        return best

    for k, m in enumerate(motions, start=1):
        end = motions[k].start() if k < len(motions) else len(text)
        outcome = text[m.end(): min(end, m.end() + 420)]
        nxt = re.search(r"\n\s*(?:No\.?\s*\d{1,3}[A-Z]?\s*-\s*\d{2}\b|[A-Z][A-Z /&'-]{3,}\s*(?:\(\d+\))?\s*:)", outcome)
        if nxt:
            outcome = outcome[: nxt.start()]
        if not _TM_VOTE_WORDS.search(outcome):
            continue                                   # a reading or a second, not a vote
        before = text[max(0, m.start() - 3000): m.start()]
        sec_at, section = last_before(sections, m.start())
        section = section or ""
        res_at, res = last_before(res_hdrs, m.start() + 1)
        ord_hdr_at, ord_hdr_n = last_before(ord_hdrs, m.start())
        tail = _tm_tail(text, m)
        own = re.sub(r"\s+", " ", text[m.start(): m.end()] + tail).strip()
        own_ords = _ordinance_mentions_at(own)
        if own_ords:                                   # the motion names its ordinance itself
            ord_at, ordn = m.start(), own_ords[-1][1]
        elif ord_hdr_at >= 0:                          # the item's header line
            ord_at, ordn = ord_hdr_at, ord_hdr_n
        else:                                          # an ordinance named just before the motion
            w0 = max(0, m.start() - 1500)
            mentions = [(w0 + p, n) for p, n in _ordinance_mentions_at(text[w0: m.start()])]
            ord_at, ordn = mentions[-1] if mentions else (-1, None)
        obj = _tm_object(own, section, sec_at, res_at if res else -1, ord_hdr_at, ord_at if ordn else -1)
        mid, action, how, summary = _tm_measure(own, before, section, res, ordn, obj)
        prev_end = motions[k - 2].end() if k > 1 else 0
        if mid and mid == res:
            num = mid.split()[1]
            if res_at < prev_end and not re.search(rf"\b{re.escape(num.split('-')[0])}\s*-\s*{num.split('-')[1]}\b", own, re.I):
                mid = ""          # its header was already used by an earlier vote: an unnumbered item, not this one
            else:
                summary = _tm_resolution_summary(text[res_at: m.start()])
        if how == "procedural":                        # which minutes, which bills: the motion says
            kw = dict(_TM_PROCEDURAL).get(mid, "")
            if kw and re.search(kw, own, re.I):
                summary = own
            else:                                      # known only from its section: say what came before
                ctx = text[max(prev_end, sec_at if sec_at >= 0 else 0, m.start() - 300): m.start()]
                ctx = re.sub(r"^\s*[A-Z][A-Z /&'-]{3,}\s*(?:\(\d+\))?\s*:", "", ctx)
                summary = re.sub(r"\s+", " ", f"{section}: {ctx} {own}").strip()
        if not mid and _TM_FOLLOWING.search(text[max(0, m.start() - 300): m.start()]):
            nxt_res = [(p, r) for p, r in res_hdrs if m.end() < p <= min(end, m.end() + 700)]
            if nxt_res:
                mid, action, how = nxt_res[0][1], "adoption", "minutes_record"
                summary = _tm_resolution_summary(text[nxt_res[0][0]: nxt_res[0][0] + 1500])
            elif re.search(r"executive\s+session|closed\s+session", text[max(0, m.start() - 300): m.start()], re.I):
                mid, action, how = "EXEC SESSION", "approval", "procedural"
                summary = re.sub(r"\s+", " ", text[max(0, m.start() - 200): m.start()] + own).strip()
        if not mid:
            mid, how = f"UNIDENTIFIED {date}#{k}", "unidentified"
            seg = text[prev_end: m.start()]
            w = re.search(r"WHEREAS|BE\s+IT\s+RESOLVED|ORDINANCE", seg, re.I)
            summary = own if len(tail.strip()) > 15 else (
                _tm_resolution_summary(seg[w.start():]) if w else _first_sentence(seg[-300:]))
        raw = re.sub(r"\s+", " ", text[m.start(): m.end()] + outcome).strip()[:300]
        out.append(_TMRollCall(k, m.start(), page_at(m.start()), mid, action, how, summary, own, outcome, raw,
                               res_at if mid == res else -1))
    return out


def _tm_resolve_steps(rcs: list[_TMRollCall], date: str, text: str) -> None:
    """Pass 2, per ordinance: 'Ordinance No. N was introduced for second reading by ..., seconded by ...
    All ayes.' takes the ordinance up for its hearing; when the minutes also record a 'Motion to adopt on
    second and final reading', that motion is the adoption and the first is relabelled READING ORD N.
    Then a second vote on the same step of the same ordinance that does not itself name the number is not
    identifiable (its own number was not recognised), and resolution numbers printed twice are flagged."""
    takeup = re.compile(r"introduced\s+for\s+second", re.I)
    explicit = {r.mid for r in rcs if r.mid.startswith("ORD ") and r.action == "adoption" and not takeup.search(r.own)}
    for r in rcs:
        if r.mid in explicit and r.action == "adoption" and takeup.search(r.own):
            n = r.mid.split()[1]
            r.mid, r.action, r.how = f"READING ORD {n}", "approval", "minutes_record"
            r.summary = f"Motion to take up Ordinance {n} on second reading"
    mentions = _ordinance_mentions_at(text)
    # An ordinance introduced at this meeting cannot also be heard or adopted at it (N.J.S.A. 40:49-2
    # requires publication and a later hearing): such a vote belongs to the one other ordinance named
    # since the introduction, or is not identifiable.
    intro_at: dict[str, int] = {}
    for r in rcs:
        if r.mid.startswith("ORD ") and r.action == "introduction":
            intro_at.setdefault(r.mid.split()[1], r.start)
    for r in rcs:
        if not r.mid.startswith(("ORD ", "HEARING ORD ", "READING ORD ")) or r.action == "introduction":
            continue
        cur = r.mid.split()[-1]
        if cur in intro_at and intro_at[cur] < r.start and cur not in r.own:
            cands = {n for pos, n in mentions if intro_at[cur] < pos < r.start and n != cur and n not in intro_at}
            if len(cands) == 1:
                (n,) = cands
                r.mid, r.summary = r.mid.replace(cur, n), r.summary.replace(cur, n)
            else:
                r.mid, r.how = f"UNIDENTIFIED {date}#{r.seq}", "unidentified"
                r.note = f"Ordinance {cur} was introduced at this meeting, so this vote is not its hearing or adoption"
    seen: dict[tuple[str, ...], int] = {}
    for r in rcs:
        if not r.mid.startswith(("ORD ", "HEARING ORD ", "READING ORD ")):
            continue
        step = "open" if "open" in r.summary.lower() else "close" if "close" in r.summary.lower() else ""
        key = (r.mid, r.action, step)
        cur = r.mid.split()[-1]
        if key in seen and cur not in r.own:
            between = {n for pos, n in mentions if seen[key] < pos < r.start and n != cur
                       and (r.mid.replace(cur, n), r.action, step) not in seen}
            if len(between) == 1:                      # the item's own header names another ordinance
                (n,) = between
                if any(seen[key] < pos < r.start and x == cur for pos, x in mentions):
                    r.note = (f"number_conflict: this item is headed Ordinance {n}, but the minutes text "
                              f"before the vote says Ordinance {cur}")
                r.mid, r.summary = r.mid.replace(cur, n), r.summary.replace(cur, n)
                seen[(r.mid, r.action, step)] = r.start
            else:
                r.mid, r.how = f"UNIDENTIFIED {date}#{r.seq}", "unidentified"
                r.note = "second vote on the same step of the same ordinance; its own number not recognised"
        else:
            seen[key] = r.start
    firsts: dict[str, int] = {}
    for r in rcs:
        if r.mid.startswith("RES ") and r.res_at >= 0:
            if r.mid in firsts and firsts[r.mid] != r.res_at:
                r.note = f"{r.mid} is printed on two different resolutions in these minutes"
            firsts.setdefault(r.mid, r.res_at)


def drop_repeated_pages(pages: list[PageText]) -> list[PageText]:
    """Skip a page that repeats an earlier one (files often carry an unsigned and a signed copy of the
    last page): its motions would be counted twice."""
    out: list[PageText] = []
    seen: list[str] = []
    for p in pages:
        key = re.sub(r"[^a-z]", "", p.text.lower())
        if len(key) > 300 and any(
                difflib.SequenceMatcher(None, key, k).quick_ratio() > 0.9
                and difflib.SequenceMatcher(None, key, k, autojunk=False).ratio() > 0.9 for k in seen):
            continue
        seen.append(key)
        out.append(p)
    return out


_TM_SECTION_HEAD = re.compile(r"(?i)meeting\s+minutes|minutes\s+of\s+the")
_SPEAKER_LINE = re.compile(r"(?m)^(?:MADAM CLERK|THE CLERK|CLERK|(?:DEPUTY )?MAYOR [A-Z'-]+|COMMISSIONER [A-Z'-]+|"
                           r"M[RS]S?\.? [A-Z'-]+)\s*:")
_REPORTER_CERT = re.compile(r"C\s?E\s?R\s?T\s?I\s?F\s?I\s?C\s?A\s?T\s?I\s?O\s?N|P\s?R\s?O\s?C\s?E\s?E\s?D\s?I\s?N\s?G\s?S")


def typed_sections(pages: list[PageText]) -> list[list[PageText]]:
    """The clerk's typed minutes inside a court-reporter file: the workshop session held before the
    public meeting, or a continued meeting the reporter did not attend. Each starts on a 'Meeting
    Minutes' page with a ROLL CALL and runs through the following pages that are neither transcript
    (speaker labels), a reporter's cover or certificate, nor filed resolution forms."""
    out: list[list[PageText]] = []
    cur: list[PageText] | None = None
    for p in pages:
        spk = len(_SPEAKER_LINE.findall(p.text))
        head = "\n".join(p.text.splitlines()[:14])
        if _TM_SECTION_HEAD.search(head) and _TM_ROLL_HEADER.search(p.text) and spk < 2:
            cur = [p]
            out.append(cur)
            continue
        if cur is not None:
            if spk >= 2 or _is_attachment_page(p) or _REPORTER_CERT.search(p.text[:300]):
                cur = None
            else:
                cur.append(p)
    return out


def merge_typed_sections(transcript: TranscriptLedger, typed: TranscriptLedger, file_date: dt.date | None,
                         seq_offset: int = 1000) -> TranscriptLedger:
    """Add the votes of a typed-minutes section to a transcript's: those the reporter did not record (a
    workshop session before the public meeting, a continued meeting). A measure the transcript already
    has on the same day is the same vote and is not taken twice."""
    have = {(v.meeting_date or file_date, v.measure_id) for v in transcript.votes}
    have |= {(e.meeting_date or file_date, e.measure_id) for e in transcript.exceptions if e.measure_id}
    votes = list(transcript.votes) + [
        v.model_copy(update={"roll_call_seq": v.roll_call_seq + seq_offset}) for v in typed.votes
        if (v.meeting_date or file_date, v.measure_id) not in have]
    excs = list(transcript.exceptions) + [
        e for e in typed.exceptions if (e.meeting_date or file_date, e.measure_id) not in have]
    return TranscriptLedger(votes, excs, transcript.roster | typed.roster)


def build_typed_minutes_votes(source_file: str, pages: list[PageText], meeting_date: dt.date | None,
                              agenda: list[AgendaItem]) -> TranscriptLedger:
    pages = drop_repeated_pages(minutes_body_pages(pages))
    known = document_roster(pages)
    offsets, text = [], ""
    for p in pages:
        offsets.append((len(text), p.page_number))
        text += p.text + "\n"

    def page_at(i: int) -> int:
        pg = offsets[0][1] if offsets else 1
        for off, n in offsets:
            if off > i:
                break
            pg = n
        return pg

    blocks = typed_attendance_blocks(text, known)
    present, absent, uncertain = blocks[0][1:]
    roster = set().union(*(b[1] | b[2] | b[3] for b in blocks))
    sittings: list[tuple[int, dt.date]] = []
    for cm in _TM_CONTINUED.finditer(text):
        try:
            day = dt.datetime.strptime(re.sub(r",", "", cm.group(1)), "%B %d %Y").date()
        except ValueError:
            continue
        if meeting_date and 0 < (day - meeting_date).days <= 60:
            sittings.append((cm.start(), day))
    # Arrivals and departures during the meeting, in order: who was in the room at each motion.
    events = []
    for mv in _TM_MOVEMENT.finditer(text):
        name = match_roster(mv.group(1).upper(), roster or known)
        if name in (roster or known):
            arriving = re.match(r"arrived|entered|returned|joined|took", mv.group("how"), re.I) is not None
            events.append((mv.start(), name, arriving))
    by_id = {a.measure_id: a for a in agenda}
    date = meeting_date.isoformat() if meeting_date else "unknown"
    rcs = _tm_roll_calls(text, page_at, date, by_id)
    _tm_resolve_steps(rcs, date, text)
    votes: list[VoteRecord] = []
    excs: list[Exception_] = []
    notes: list[dict[str, VoteValue | None]] = []
    listed: list[set[str] | None] = []          # the clerk's own list of who voted, when given
    for r in rcs:
        overrides: dict[str, VoteValue | None] = {}
        for rx in (_TM_OVERRIDE, _TM_PAREN_OVERRIDE):
            for om in rx.finditer(r.outcome):
                for n in _tm_names(om.group("names"), known | roster):
                    overrides[n] = _tm_value(om.group("val"))
        voters: set[str] | None = None
        vl = _TM_VOTER_LIST.search(r.outcome) if _TM_ALL_AYES.search(r.outcome) else None
        if vl:
            voters = set()
            for t in re.findall(_TM_NAME, re.sub(r"(?i)\b(?:commissioners?|mayor|deputy|and)\b", " ", vl.group("names"))):
                n = match_roster(t.upper(), known | roster) if (known | roster) else t.upper()
                if n not in (known | roster):
                    if not re.fullmatch(r"(?:Mc|Mac|O'|De|Di|Del|La|Le)?[A-Z][a-z']{2,}", t) or t.upper() in _NOT_NAMES:
                        continue
                    n = t.upper()
                voters.add(n)
                overrides.setdefault(n, VoteValue.AYE)
        notes.append(overrides)
        listed.append(voters)

    def noted_absent(i: int, name: str) -> bool:
        return 0 <= i < len(notes) and notes[i].get(name) == VoteValue.ABSENT

    for i, r in enumerate(rcs):
        a = by_id.get(r.mid)
        day = max(((p, d) for p, d in sittings if p < r.start), default=(0, meeting_date))[1]

        def _exc(page: int, mid: str | None, name: str | None, raw: str, reason: str,
                 day: dt.date | None = day) -> Exception_:
            return Exception_(page, mid, name, raw, reason, day if day != meeting_date else None)

        summary = r.summary if r.note else ((a.description if a else "") or r.summary or r.mid)
        if "printed on two" in r.note:
            excs.append(_exc(r.page, r.mid, None, f"{r.note}: {r.raw}"[:300], "duplicate_measure_number"))
        elif r.note.startswith("number_conflict"):
            excs.append(_exc(r.page, r.mid, None, f"{r.note}: {r.raw}"[:300], "number_conflict"))
        overrides = notes[i]
        all_ayes = bool(_TM_ALL_AYES.search(r.outcome))
        if not roster and not overrides:
            excs.append(_exc(r.page, r.mid, None, r.raw, "summary_unattributed"))
            continue
        bpos, b_present, b_absent, b_uncertain = max((b for b in blocks if b[0] <= r.start), key=lambda b: b[0])
        here, away, uncertain = set(b_present), set(b_absent), set(b_uncertain)
        for pos, name, arriving in events:
            if bpos <= pos < r.start:
                (here.add if arriving else away.add)(name)
                (away.discard if arriving else here.discard)(name)
        for name in sorted(roster | set(overrides)):
            if listed[i] is not None and name not in listed[i] and name not in overrides:
                continue        # the clerk listed who voted; not on it (e.g. left the Board at the reorganization)
            if name in overrides and overrides[name] is None:
                excs.append(_exc(r.page, r.mid, name, r.raw, "unrecognized_response"))
                continue
            if name in overrides:
                val = overrides[name]
            elif name in away:
                val = VoteValue.ABSENT
            elif name in uncertain and name not in here:
                # the roll call says both present and absent: 'All ayes' cannot place them
                excs.append(_exc(r.page, r.mid, name, r.raw, "attendance_uncertain"))
                continue
            elif noted_absent(i - 1, name) and noted_absent(i + 1, name):
                # noted absent/excused on the votes just before and after, not on this one: 'All ayes'
                # does not show whether they were back in the room
                excs.append(_exc(r.page, r.mid, name, r.raw, "attendance_uncertain"))
                continue
            elif all_ayes and name in here:
                val = VoteValue.AYE
            else:
                excs.append(_exc(r.page, r.mid, name, r.raw, "summary_unattributed"))
                continue
            votes.append(VoteRecord(source_file=source_file, page_number=r.page, meeting_date=day,
                                    measure_id=r.mid, measure_summary=summary[:300], commissioner=name, vote=val,
                                    action=r.action, roll_call_seq=r.seq, measure_match=r.how,
                                    vote_basis="minutes_summary"))
    return TranscriptLedger(votes=votes, exceptions=excs, roster=roster)
