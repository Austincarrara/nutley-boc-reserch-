"""What the Clerk's legal notices say the Board did.

The Township Clerk advertises every ordinance when it is introduced and again when it is adopted, and every contract
and change order the Board approves: in the Nutley Sun, and on the Township's Public Notices page (which posts the
notices from 2021 on; since March 2026 the page itself is the place of publication, N.J.S.A. 35:3-2). The files are
stored like any other document (``public_notice``); this module reads what they state:

* ``ordinance_notices``: the ordinance, the step (introduction or adoption), the meeting named, the hearing date
  announced, and where and when the notice ran;
* ``contract_notices``: the resolution, the kind of award, who it went to, the term, the work and the amount, as
  printed; for a change order also its number and the resolution of the original contract;
* the roll call an adoption notice prints ('Commissioner Thomas J. Evans "AYE"', or the X marks in the Record of
  Vote of the copy posted). Where the ledger has no vote on that adoption (the minutes of the meeting are not
  online), those votes are added with ``vote_basis = 'legal_notice'``; where it has one, the two are compared and a
  difference is logged as a ``source_conflict``. A vote is never counted twice.

Notices are the Clerk's own statements, but not the signed record: a misprint (a wrong ordinance number, a date) is
kept as printed and noted, never corrected silently.
"""

from __future__ import annotations

import datetime as dt
import difflib
import logging
import re
import sqlite3
from pathlib import Path

from pydantic import BaseModel, Field

from boc_config import get_settings
from boc_members import ALL_KEYS, roster_on, snap_member
from boc_models import PageText, VoteValue
from boc_votes import read_vote_grid, surname

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS ordinance_notices (
    source_file  TEXT NOT NULL,
    page_number  INTEGER NOT NULL,     -- the page the ordinance's number is printed on
    ord_no       TEXT NOT NULL,        -- the ordinance the notice is about
    printed_no   TEXT NOT NULL,        -- the number the notice prints (differs from ord_no only where it misprints it)
    step         TEXT NOT NULL,        -- introduction | adoption
    meeting_date TEXT,                 -- the meeting the notice says it was introduced or adopted at
    hearing_date TEXT,                 -- introduction notices: the date set for the public hearing
    posted_in    TEXT NOT NULL,        -- 'Nutley Sun' | 'Township website' | ''
    posted_on    TEXT,
    title        TEXT NOT NULL,
    words        TEXT NOT NULL,        -- the notice's own statement, verbatim
    note         TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (source_file, ord_no, step)
);
CREATE INDEX IF NOT EXISTS ix_ord_notices_no ON ordinance_notices(ord_no);
CREATE TABLE IF NOT EXISTS contract_notices (
    source_file      TEXT NOT NULL,
    page_number      INTEGER NOT NULL,
    measure_id       TEXT NOT NULL,    -- the resolution, 'RES 363-26'
    meeting_date     TEXT,
    kind             TEXT NOT NULL,    -- contract | change order | extension | amendment | agreement
    process          TEXT NOT NULL,    -- 'fair and open' | 'non-fair and open' | 'cooperative' | 'emergency' | ''
    award_type       TEXT NOT NULL,    -- as printed
    awarded_to       TEXT NOT NULL,
    term             TEXT NOT NULL,
    work             TEXT NOT NULL,
    amount_words     TEXT NOT NULL,
    amount           REAL,             -- the one figure printed, or NULL (a rate, several figures, no cost)
    original_measure TEXT,             -- the original contract's resolution (change orders and amendments)
    order_no         INTEGER,          -- change orders
    posted_in        TEXT NOT NULL,
    posted_on        TEXT,
    PRIMARY KEY (source_file, measure_id)
);
CREATE INDEX IF NOT EXISTS ix_contract_notices_measure ON contract_notices(measure_id);
"""

_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December")
_MONTH = r"(?:" + "|".join(_MONTHS) + r")"
_DAY = r"(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day"
_DATE = r"(" + _MONTH + r")\s+(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*(20\d\d)"
# 'on the 1st day of December, 2026', 'on the 5th day of March 2024'
_DAY_OF = r"(\d{1,2})\s*(?:st|nd|rd|th)?\s+day\s+of\s+(" + _MONTH + r")\s*,?\s*(20\d\d)"


def _day(month: str, day: str, year: str) -> dt.date | None:
    try:
        return dt.date(int(year), [m.lower() for m in _MONTHS].index(month.lower()) + 1, int(day))
    except ValueError:
        return None


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class OrdinanceNotice(BaseModel):
    source_file: str
    page_number: int
    ord_no: str
    printed_no: str
    step: str
    meeting_date: dt.date | None = None
    hearing_date: dt.date | None = None
    posted_in: str = ""
    posted_on: dt.date | None = None
    title: str = ""
    words: str = ""
    note: str = ""
    votes: dict[str, VoteValue] = Field(default_factory=dict)
    vote_words: dict[str, str] = Field(default_factory=dict)      # the line printed for each member
    vote_page: int = 0


class ContractNotice(BaseModel):
    source_file: str
    page_number: int
    measure_id: str
    meeting_date: dt.date | None = None
    kind: str = "contract"
    process: str = ""
    award_type: str = ""
    awarded_to: str = ""
    term: str = ""
    work: str = ""
    amount_words: str = ""
    amount: float | None = None
    original_measure: str | None = None
    order_no: int | None = None
    posted_in: str = ""
    posted_on: dt.date | None = None


# --------------------------------------------------------------------------- where and when the notice ran

_NUTLEY_SUN = re.compile(r"(?i)Nutley\s+Sun\s+Issue(?:\s+of)?\s*/?\s*(?:" + _DAY + r",?\s*)?" + _DATE)
_POSTED = re.compile(r"(?i)(?:Bulletin\s+Board|publicnotices|Township\s+Website)[\s/]*(?:" + _DAY + r",?\s*)?" + _DATE)
_LAST_DATE = re.compile(r"(?i)^\s*(?:" + _DAY + r",?\s*)?" + _DATE + r"\s*$")


def publication(text: str) -> tuple[str, dt.date | None]:
    """('Nutley Sun', 2024-01-25) or ('Township website', 2026-12-02): where the notice says it ran, and when."""
    one = _flat(text)
    m = _NUTLEY_SUN.search(one)
    if m:
        return "Nutley Sun", _day(*m.groups())
    if re.search(r"(?i)Nutley\s+Sun\s+Issue", one):
        return "Nutley Sun", None
    if re.search(r"(?i)\bPost\s*:|publicnotices", one):
        m = _POSTED.search(one)
        if m:
            return "Township website", _day(*m.groups())
        for line in reversed([x for x in text.splitlines() if x.strip()][-6:]):   # a bare date under 'Post: ...'
            m = _LAST_DATE.match(line)
            if m:
                return "Township website", _day(*m.groups())
        return "Township website", None
    return "", None


# --------------------------------------------------------------------------- ordinances

# 'ORDINANCE NO. 3620', 'ORDNANCE NO. 3627' (as printed), 'BOND ORDINANCE NO. 3615'
_ORD_NO = re.compile(r"(?i)\bORDI?NANCE\s+NO\.?\s*[:#]?\s*(\d{4}[A-Z]?)\b")
_ADOPTED = re.compile(r"(?i)(?:approved|passed)\s+for\s+final\s+adoption\s+by\s+the\s+Board.{0,120}?\bheld\s+on\s+(?:" +
                      _DAY + r",?\s*)?" + _DATE)
_BOND_ADOPTED = re.compile(r"(?i)has\s+been\s+finally\s+adopted\s+by\s+the\s+Township\s+of\s+Nutley.{0,60}?\bon\s+" + _DATE)
_INTRODUCED = re.compile(r"(?i)introduced\s+and\s+passed\s+upon\s+first\s+reading.{0,160}?\bon\s+(?:the\s+)?(?:" + _DAY_OF +
                         r"|(?:" + _DAY + r",?\s*)?" + _DATE + r")")
_TO_BE_HEARD = re.compile(r"(?i)\bto\s+be\s+held\s+(?:at\s+.{0,80}?)?on\s+(?:the\s+)?(?:" + _DAY_OF + r"|(?:" + _DAY + r",?\s*)?" +
                          _DATE + r")")
# the ordinance's own header on a copy posted as its notice ('PUBLIC HEARING: DECEMBER 15, 2026')
_HEADER_HEARING = re.compile(r"(?i)\bPUBLIC\s+HEARING\s*:\s*" + _DATE)
_HEADER_INTRO = re.compile(r"(?i)\bINTRODUCED\s+ON\s*:\s*" + _DATE)
_ORD_TITLE = re.compile(r"(?i)\b(?:AN?\s+ORDI?NANCE\b|BOND\s+ORDINANCE\s+(?:APPROPRIATING|PROVIDING|AUTHORIZING|AMENDING)|"
                        r"ORDI?NANCE\s+(?:TO|PROVIDING|AUTHORIZING|AMENDING|ESTABLISHING|ADOPTING|APPROPRIATING|"
                        r"DISSOLVING|FIXING|CREATING|REPEALING|EXCEED\w*|OF\s+THE)\b|CALENDAR\s+YEAR)")
_AFTER_TITLE = re.compile(r"(?i)\s*(?:\bROLL\s+CALL\b|\bCommissioner\s+(?:Thomas|John|Mauro|Joseph|Alphonse)|\bMayor\s+"
                          r"(?:Thomas|John|Mauro|Joseph|Alphonse)|\bEleni\s+Pettas|\bWHEREAS\b|\bSECTION\s+1\b|"
                          r"\bBE\s+IT\s+(?:ORDAINED|ENACTED)|\bNOW,?\s+THEREFORE|\bORDINANCE\s+NO\b|\bPurpose\(s\)|"
                          r"\bNutley\s+Sun\s+Issue|\bNOTICE\s+IS\s+HEREBY)")
_VOTE_LINE = re.compile(r"(?i)\b(?:Commissioner|(?:Deputy\s+)?Mayor)\s+((?:(?!\bCommissioner\b|\bMayor\b|\bEleni\b)"
                        r"[A-Za-z.,'’\s]){4,34}?)\s*[-–—]*\s*[\"“”]*\s*(AYE|NAY|YES|NO|ABSENT(?:\s*/?\s*EXCUSED)?|"
                        r"ABSTAIN(?:ED|S)?|RECUSED?|NOT\s+VOTING)\b[\"“”]*")
_VALUE = {"AYE": VoteValue.AYE, "YES": VoteValue.AYE, "NAY": VoteValue.NAY, "NO": VoteValue.NAY,
          "ABS": VoteValue.ABSENT, "REC": VoteValue.ABSTAIN, "NOT": VoteValue.ABSTAIN}


def printed_votes(text: str, day: dt.date | None) -> tuple[dict[str, VoteValue], dict[str, str]]:
    """({'EVANS': AYE, ...}, {'EVANS': 'Commissioner Thomas J. Evans "AYE"', ...}) from the roll call an adoption
    notice prints. Only members who served on the day; a member printed twice with two answers is left out."""
    votes: dict[str, VoteValue] = {}
    words: dict[str, str] = {}
    roster = roster_on(day)
    for m in _VOTE_LINE.finditer(_flat(text)):
        key = snap_member(surname(m.group(1)), day)
        if key not in ALL_KEYS or (roster and key not in roster):
            continue
        said = m.group(2).upper()
        value = VoteValue.ABSTAIN if said.startswith("ABST") else _VALUE.get(said[:3]) or _VALUE.get(said[:2] if
                                                                                                     said == "NO" else "")
        if value is None:
            continue
        if votes.get(key, value) is not value:
            votes.pop(key)
            words.pop(key, None)
            continue
        votes[key] = value
        words[key] = _flat(m.group(0))
    return votes, words


def _titles(text: str, printed: list[re.Match]) -> dict[str, str]:
    """{ordinance number: its title as the notice prints it}. A notice of two ordinances prints each title under its
    own number; a notice of one may print the title anywhere below the number."""
    out: dict[str, str] = {}
    for i, m in enumerate(printed):
        no = m.group(1).upper()
        end = next((n.start() for n in printed[i + 1:] if n.group(1).upper() != no), len(text))
        t = _ORD_TITLE.search(text, m.end(), end)
        if not t:
            continue
        tail = text[t.start():min(end, t.start() + 1200)]
        stop = _AFTER_TITLE.search(tail, 12)
        out.setdefault(no, tail[: stop.start()].strip(" .,;:\"“”") if stop else tail[:500])
    return out


def parse_ordinance_notice(source_file: str, pages: list[PageText], file_title: str = "",
                           known_titles: dict[str, str] | None = None) -> list[OrdinanceNotice]:
    """The ordinances a notice says were introduced or adopted; [] for any other notice.

    ``known_titles`` maps ordinance numbers to the titles in the ordinances' own files. Where the title printed is
    another ordinance's than the number printed (the notice of the Diamond Spring redevelopment plan's adoption
    prints 'ORDINANCE NO. 3498'; the plan is No. 3497, 3498 is a parking space), the title decides and the misprint
    is noted."""
    if not pages:
        return []
    # page headers repeat on a second page and would cut a sentence in two: read each page's words, joined
    texts = [_flat(p.text) for p in pages]
    one = " ".join(texts)
    step, day, hearing, words = "", None, None, ""
    m = _ADOPTED.search(one) or _BOND_ADOPTED.search(one)
    if m:
        step, day, words = "adoption", _day(*m.groups()[-3:]), m.group(0)
    else:
        m = _INTRODUCED.search(one)
        if m:
            g = m.groups()
            step, words = "introduction", m.group(0)
            day = _day(g[1], g[0], g[2]) if g[0] else _day(*g[3:6])
            h = _TO_BE_HEARD.search(one, m.end())
            if h:
                g = h.groups()
                hearing = _day(g[1], g[0], g[2]) if g[0] else _day(*g[3:6])
        elif re.search(r"(?i)\badopt", file_title) and re.search(r"(?i)record\s+of\s+vote", one):
            m = _HEADER_HEARING.search(one)          # the adopted copy itself, posted as the notice
            if m:
                step, day, words = "adoption", _day(*m.groups()), m.group(0)
    if not step:
        return []
    where, when = publication("\n".join(p.text for p in pages))
    printed = list(_ORD_NO.finditer(one))
    titles = _titles(one, printed)
    # the ordinances the notice is about: the numbers it prints as a heading; a number inside a title ('AMENDING
    # ORDINANCE NO. 3620') or in the text of a copy is another ordinance
    heads = [x.group(1).upper() for x in _HEADING_NO.finditer("\n".join(p.text for p in pages))]
    numbers = list(dict.fromkeys(heads)) or [printed[0].group(1).upper()] if printed or heads else []
    votes, vote_words = printed_votes(one, day) if step == "adoption" else ({}, {})
    vote_page = next((p.page_number for p, t in zip(pages, texts) if _VOTE_LINE.search(t)), pages[0].page_number)
    out = []
    for no in numbers:
        title = titles.get(no, "")
        actual, note = no, ""
        if known_titles and title:
            better = _title_owner(title, no, known_titles)
            if better and better != no:
                actual = better
                note = f"The notice prints Ordinance No. {no}; the title it prints is Ordinance {better}'s."
        page = next((p.page_number for p, t in zip(pages, texts) if re.search(rf"\b{no}\b", t)), pages[0].page_number)
        out.append(OrdinanceNotice(source_file=source_file, page_number=page, ord_no=actual, printed_no=no, step=step,
                                   meeting_date=day, hearing_date=hearing, posted_in=where, posted_on=when,
                                   title=title[:600], words=words, note=note, votes=dict(votes),
                                   vote_words=dict(vote_words), vote_page=vote_page))
    return out


# a line that is, or opens with, the ordinance's number: 'ORDINANCE NO. 3589', 'FINAL ADOPTION OF ORDINANCE NO. 3620',
# 'BOND ORDINANCE NO. 3615', 'ORDINANCE INTRODUCTION ORDINANCE NO. 3545'
_HEADING_NO = re.compile(r"(?im)^[ \t]*(?:(?:FINAL\s+ADOPTION(?:\s+OF)?|ORDINANCE\s+INTRODUCTION|BOND)[ \t]+)?"
                         r"ORDI?NANCE[ \t]+NO\.?[ \t]*[:#]?[ \t]*(\d{4}[A-Z]?)[ \t]*$")


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]{3,}", text.lower())


def _title_owner(title: str, printed: str, known: dict[str, str]) -> str | None:
    """The ordinance whose own title the notice prints, when it is plainly not the printed number's: the printed
    number's title must be unlike it and one other ordinance's (within ten numbers) all but the same."""
    def like(no: str) -> float:
        a, b = _words(title)[:60], _words(known[no])[:60]
        n = min(len(a), len(b))
        return difflib.SequenceMatcher(None, a[:n], b[:n], autojunk=False).ratio() if n >= 6 else 0.0
    if printed in known and like(printed) >= 0.6:
        return printed
    base = int(re.match(r"\d+", printed).group(0))
    near = sorted(((like(no), no) for no in known if no != printed and abs(int(re.match(r"\d+", no).group(0)) - base) <= 10),
                  reverse=True)
    if near and near[0][0] >= 0.85 and (len(near) == 1 or near[1][0] < 0.7):
        return near[0][1]
    return None


# --------------------------------------------------------------------------- contracts and change orders

_RES_ID = r"(\d{1,3}[A-Z]?)\s*[-–]\s*(\d{2})\b"
_LABELS: tuple[tuple[str, str], ...] = (
    ("original_no", r"Original\s+Contract\s+(?:Award\s+)?Resolution\s+(?:Number|No\.?)"),
    ("number", r"Resolution\s+(?:Number|No\.?|#)"),
    ("date", r"Award(?:ed)?\s+Date|Date\s+of\s+Award"),
    ("type", r"(?:Contract\s+Award|Contract|Agreement|Award)\s+Type"),
    ("original_term", r"Original\s+(?:Contract\s+|Award\s+)?(?:Award\s+)?(?:Date|Term)"),
    ("to", r"(?:Originally\s+)?Awarded\s+(?:to|between)|Extension\s+Given\s+To|Agreement\s+With|Contractor|Vendor"),
    ("extension", r"Duration\s+of\s+Extension"),
    ("term", r"Duration|Term\s+of\s+Contract"),
    ("work", r"Nature\s+(?:and\s+Type\s+)?of\s+(?:Contract|Change\s+Order|Agreement|Services?)|Service|Services|Type\s+of\s+Contract"),
    ("amount", r"Amount\s+of\s+(?:Contract|Agreement|Extension|Change\s+Order)|Total\s+Increase|Contract\s+Amount|Cost|Amount"),
    ("amendment", r"Amendment"),
)
_LABEL = re.compile(r"(?i)^[ \t]*(?:" + "|".join(f"(?P<{k}>{rx})" for k, rx in _LABELS) + r")[ \t]*:[ \t]*(?P<value>.*)$")
_ORDER_LINE = re.compile(r"(?i)^[ \t]*Change\s+Order\s+(?:No\.?|Number|#)\s*(\d{1,2})\s*:?\s*$")
_ENDS = re.compile(r"(?i)^\s*(?:Eleni\s+Pettas|Municipal\s+Clerk|Township\s+Clerk|cc\s*:|Contract\s+File|Post\s*:|Nutley\s+Sun|"
                   r"Page\s+\d+\s+of\s+\d+|/s/|PLEASE\s+TAKE\s+NOTICE|The\s+contract\s+and\s+resolution|_{4,})")
_MET = re.compile(r"(?i)\b(?:at\s+(?:their|its|a|the)\s+(?:regular\s+|special\s+)?meeting\s+held\s+on|"
                  r"at\s+the\s+meeting\s+of)\s+(?:" + _DAY + r",?\s*)?" + _DATE)
_MONEY = re.compile(r"\$\s*(\d{1,3}(?:,\d{3})+|\d+)(\.\d{2,3})?(?!\d)")
_AWARD_NOTICE = re.compile(r"(?i)\bhas\s+(?:awarded|extended|amended|entered\s+into)\b|\bCONTRACTS?\s+(?:AND\s+[A-Z ]+\s+)?AWARDED\b|"
                           r"\bAWARD\s+OF\b|\bCHANGE\s+ORDER\b|\bAWARDED\s+TO\b")
# notices that look alike but award nothing
_NOT_AN_AWARD = re.compile(r"(?i)NOTICE\s+(?:TO\s+BIDDERS|OF\s+INTENT)|INTENT\s+TO\s+AWARD|sealed\s+(?:bids|proposals)\s+will\s+be\s+"
                           r"received|INVITATION\s+(?:TO|FOR)\s+BID|REQUEST\s+FOR\s+PROPOSALS")


def _process(words: str) -> str:
    """How the contract was awarded, from the notice's own words: 'non-fair and open', 'fair and open',
    'cooperative' or 'emergency' ('' when it says none of these)."""
    w = _flat(words).lower()
    if re.search(r"non[- ]?\s*fair|no[tn][- ]fair|without\s+competitive\s+bidding", w):
        return "non-fair and open"
    if re.search(r"\bfair[- ]*(?:and|&)[- ]*open", w):
        return "fair and open"
    if re.search(r"co-?operative|sourcewell|state\s+contract|escnj", w):
        return "cooperative"
    if "emergency" in w:
        return "emergency"
    return ""


def _money(words: str) -> float | None:
    """The one amount printed. '$42,000.000' (as printed) reads as 42,000; a rate ('$150.00 per hour') or two
    different figures give None."""
    found = []
    for m in _MONEY.finditer(words):
        after = words[m.end(): m.end() + 14].lower()
        if re.match(r"\s*(?:/|per\s|an?\s+hour|hourly|each|monthly)", after):
            continue
        found.append(round(float(m.group(1).replace(",", "")) + (float(m.group(2)) if m.group(2) else 0.0), 2))
    total = re.search(r"(?i)\btotal\s+(?:amount\s+)?of\s+\$\s*([\d,]+(?:\.\d\d)?)", words)
    if total:
        return round(float(total.group(1).replace(",", "")), 2)
    return found[0] if len(set(found)) == 1 else None


def _measure(text: str) -> str | None:
    m = re.search(_RES_ID, text)
    return f"RES {int(re.match(r'[0-9]+', m.group(1)).group(0))}{re.sub(r'[0-9]', '', m.group(1)).upper()}-{m.group(2)}" if m else None


def _entry(lines: list[tuple[int, str]]) -> tuple[dict[str, str], int | None, int]:
    """({label: value}, change order number, page) of one award's lines; a value runs on over the lines below it
    until the next label."""
    fields: dict[str, str] = {}
    order, page, open_label = None, lines[0][0] if lines else 1, None
    for pg, line in lines:
        m = _LABEL.match(line)
        if m:
            open_label = next(k for k, _ in _LABELS if m.group(k))
            if open_label == "number" and "number" not in fields:
                page = pg
            if open_label in fields:
                open_label = f"{open_label}+"
            fields[open_label] = m.group("value").strip()
            continue
        o = _ORDER_LINE.match(line)
        if o:
            order, open_label = int(o.group(1)), None
            continue
        if _ENDS.match(line):
            open_label = None
            continue
        if open_label and line.strip():
            fields[open_label] = f"{fields[open_label]} {line.strip()}".strip()
    return fields, order, page


def parse_contract_notice(source_file: str, pages: list[PageText]) -> list[ContractNotice]:
    """Every contract, agreement, extension, amendment and change order a notice says the Board approved; [] for any
    other notice."""
    text = "\n".join(p.text for p in pages)
    one = _flat(text)
    if not _AWARD_NOTICE.search(one) or _NOT_AN_AWARD.search(one) or _ADOPTED.search(one) or _INTRODUCED_ORD.search(one):
        return []
    where, when = publication(text)
    met = _MET.search(one)
    day = _day(*met.groups()) if met else None
    lines = [(p.page_number, ln) for p in pages for ln in p.text.splitlines()]
    starts = [i for i, (_, ln) in enumerate(lines) if (m := _LABEL.match(ln)) and m.group("number")]
    heading = _flat(" ".join(ln for _, ln in lines[: starts[0]])) if starts else one[:900]
    out: list[ContractNotice] = []
    if len(starts) > 1:
        blocks = [lines[a:b] for a, b in zip(starts, starts[1:] + [len(lines)])]
    elif starts:
        blocks = [lines]                 # one award: its labels may stand above the number ('Awarded to: ...')
    else:
        blocks = []
    for block in blocks:
        f, order, page = _entry(block)
        measure = _measure(f.get("number", ""))
        if not measure:
            continue
        date = re.search(r"(?i)" + _DATE, f.get("date", ""))
        kind = ("change order" if order is not None else "amendment" if "amendment" in f else
                "extension" if "extension" in f or re.search(r"(?i)CONTRACTS?\s+EXTENDED\b", heading[:300])
                and "original_term" in f else
                "agreement" if re.search(r"(?i)^\s*Agreement\s+(?:With|Type)", "\n".join(x for _, x in block), re.M)
                else "contract")
        amount_words = f.get("amount") or f.get("amendment", "")
        out.append(ContractNotice(
            source_file=source_file, page_number=page, measure_id=measure,
            meeting_date=_day(*date.groups()) if date else day, kind=kind,
            process=_process(f.get("type", "")) or ("" if len(blocks) > 3 else _process(heading)),
            award_type=f.get("type", ""), awarded_to=f.get("to", ""),
            term=f.get("extension") or f.get("term", ""), work=f.get("work", ""), amount_words=amount_words,
            amount=_money(amount_words) if kind != "amendment" else None,
            original_measure=_measure(f.get("original_no", "")), order_no=order, posted_in=where, posted_on=when))
    if not out:
        c = _prose_change_order(source_file, pages, one, where, when)
        if c:
            out.append(c)
    return out


_INTRODUCED_ORD = re.compile(r"(?i)following\s+Ordinances?\s+(?:was|were)\s+introduced")
# 'Change Order No. 1 has been authorized via Resolution Number 270-21, adopted by the Board ... on Tuesday, October 19,
# 2021'; '... authorized by the Board of Commissioners ... on September 17, 2024 via Resolution Number 244- 24'
_CO_BY = re.compile(r"(?i)Change\s+Order\s+(?:No\.?|Number|#)\s*(\d{1,2}),?\s+has\s+been\s+authorized\b(.{0,330})")
_CO_AWARD = re.compile(r"(?i)\b(?:awarded|adopted|authorized|approved)\b.{0,120}?\bResolution\s+(?:Number|No\.?|#)\s*" + _RES_ID)
_CO_LINE = re.compile(r"(?i)\bChange\s+Order\s+(?:No\.?|Number|#)\s*\d{1,2}\s*[:/]?\s*(?!has\b|is\b)(.{0,420}?)"
                      r"(?:_{3,}|PLEASE\s+TAKE\s+NOTICE|New\s+Total)")
_CO_WITH = re.compile(r"(?i)\b(?:contract\s+(?:for\s+\$[\d,.]+\s+)?with|Township\s+of\s+Nutley\s+and)\s+(.{4,110}?)(?:,\s+(?:for\b|to\b|located|\d|P\.?\s?O\.?)|"
                      r"\s+(?:for\b|to\s+provide|entered\s+into))")


def _prose_change_order(source_file: str, pages: list[PageText], one: str, where: str,
                        when: dt.date | None) -> ContractNotice | None:
    """A change order notice written as sentences ('PLEASE TAKE NOTICE, Change Order No. 1 has been authorized via
    Resolution Number 270-21 ...'), the form used from 2021 to 2025."""
    by = _CO_BY.search(one)
    if not by:
        return None
    measure = _measure(by.group(2))
    if not measure:
        return None
    day = re.search(r"(?i)" + _DATE, by.group(2))
    before = one[: by.start()]
    award = next((m for m in _CO_AWARD.finditer(before) if _measure(m.group(0)) != measure), None)
    line = _CO_LINE.search(before)
    with_ = _CO_WITH.search(before)
    words = _flat(line.group(1)) if line else ""
    money = _MONEY.findall(words)
    amount = float((money[-1][0] + money[-1][1]).replace(",", "")) if len(money) == 1 else None
    page = next((p.page_number for p in pages if re.search(r"(?i)has\s+been\s+authorized", _flat(p.text))), pages[0].page_number)
    return ContractNotice(
        source_file=source_file, page_number=page, measure_id=measure, meeting_date=_day(*day.groups()) if day else None,
        kind="change order", awarded_to=with_.group(1).strip(" ,") if with_ else "", work=words, amount_words=words,
        amount=amount, original_measure=_measure(award.group(0)[-12:]) if award else None, order_no=int(by.group(1)),
        posted_in=where, posted_on=when)
