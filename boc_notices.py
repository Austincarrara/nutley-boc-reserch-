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
from collections import Counter

from pydantic import BaseModel, Field

from boc_members import ALL_KEYS, roster_on, snap_member
from boc_models import PageText, VoteValue
from boc_votes import surname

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
    votes        TEXT NOT NULL DEFAULT '',   -- adoption notices: the roll call it prints, 'EVANS AYE, TUCCI ABSENT, ...'
    vote_page    INTEGER,              -- the page that roll call is on
    bound        INTEGER NOT NULL DEFAULT 0, -- 1 = the copy bound in the meeting's minutes (2010-2015)
    note         TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (source_file, page_number, ord_no, step)
);
CREATE INDEX IF NOT EXISTS ix_ord_notices_no ON ordinance_notices(ord_no);
CREATE TABLE IF NOT EXISTS contract_notices (
    source_file      TEXT NOT NULL,
    page_number      INTEGER NOT NULL,
    measure_id       TEXT NOT NULL,    -- the resolution, 'RES 363-26'
    printed_id       TEXT NOT NULL,    -- the number the notice prints (differs only where it misprints it)
    meeting_date     TEXT,
    kind             TEXT NOT NULL,    -- contract | change order | extension | amendment | agreement | sale | resolution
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
    note             TEXT NOT NULL DEFAULT '',   -- a misprint, stated: the number, the meeting day or the posting day
    PRIMARY KEY (source_file, measure_id)        -- an award printed on both pages of a notice is one row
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
    """One line of words; a year the scan split is closed up ('January 4, 2 011', 'May 3, 20 11')."""
    return re.sub(r"(,\s*)2\s?0\s?([012])\s?(\d)(?!\d)", r"\g<1>20\2\3", re.sub(r"\s+", " ", text)).strip()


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
    printed_id: str = ""             # '' = the notice prints measure_id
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
    note: str = ""


# --------------------------------------------------------------------------- where and when the notice ran

_NUTLEY_SUN = re.compile(r"(?i)Nutley\s+Sun\s+Issue(?:\s+of)?\s*/?\s*(?:" + _DAY + r",?\s*)?" + _DATE)
_HERALD = re.compile(r"(?i)Herald\s+News\s+Issue(?:\s+of)?\s*/?\s*(?:" + _DAY + r",?\s*)?" + _DATE)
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
    m = _HERALD.search(one)
    if m:
        return "Herald News", _day(*m.groups())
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
_TO_BE_HEARD = re.compile(r"(?i)\bto\s+be\s+held\s+(?:(?:at|in)\s+.{0,140}?)?on\s+(?:the\s+)?(?:" + _DAY_OF + r"|(?:" + _DAY + r",?\s*)?" +
                          _DATE + r")")
# the ordinance's own header on a copy posted as its notice ('PUBLIC HEARING: DECEMBER 15, 2026')
_HEADER_HEARING = re.compile(r"(?i)\bPUBLIC\s+HEARING\s*:\s*" + _DATE)
_HEADER_PUBLISHED = re.compile(r"(?i)\bPUBLIC\s+HEARING\s*:.{0,40}?\bPUBLISHED\s*:\s*" + _DATE)
_COPY_VOTES = re.compile(r"(?i)\bRecord\s+of\s+Vote\b(?P<who>.{0,400}?)\bYes\b(?P<yes>(?:\s+X\b)*)\s+No\b(?P<no>(?:\s+X\b)*)\s+"
                         r"Not\s+Voting\b(?P<nv>(?:\s+X\b)*)\s+Absent")
_ORD_TITLE = re.compile(r"(?i)\b(?:AN?\s+ORDI?NANCE\b|BOND\s+ORDINANCE\s+(?:APPROPRIATING|PROVIDING|AUTHORIZING|AMENDING)|"
                        r"ORDI?NANCE\s+(?:TO|PROVIDING|AUTHORIZING|AMENDING|ESTABLISHING|ADOPTING|APPROPRIATING|"
                        r"DISSOLVING|FIXING|CREATING|REPEALING|EXCEED\w*|OF\s+THE)\b|CALENDAR\s+YEAR)")
_AFTER_TITLE = re.compile(r"(?i)\s*(?:\bROLL\s+CALL\b|\bCommissioner\s+(?:Thomas|John|Mauro|Joseph|Alphonse)|\bMayor\s+"
                          r"(?:Thomas|John|Mauro|Joseph|Alphonse)|\bEleni\s+Pettas|\bWHEREAS\b|\bSECTION\s+1\b|"
                          r"\bBE\s+IT\s+(?:ORDAINED|ENACTED)|\bNOW,?\s+THEREFORE|\bORDINANCE\s+NO\b|\bPurpose\(s\)|"
                          r"\bNutley\s+Sun\s+Issue|\bNOTICE\s+IS\s+HEREBY|\bPLEASE\s+TAKE\s+(?:FURTHER\s+)?NOTICE)")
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


def copy_votes(text: str, day: dt.date | None) -> tuple[dict[str, VoteValue], dict[str, str]]:
    """The votes of an adopted copy posted as its own notice, where the X marks under the Record of Vote's names all
    stand in one row ('Yes X X X X X'): that row is every member's. Marks in two rows cannot be told apart in the text."""
    m = _COPY_VOTES.search(_flat(text))
    if not m:
        return {}, {}
    who = [k for k in roster_on(day) if re.search(rf"(?i)\b{k}\b", m.group("who"))]
    marks = {row: len(re.findall(r"(?i)\bX\b", m.group(row))) for row in ("yes", "no", "nv")}
    if len(who) < 3 or marks["yes"] != len(who) or marks["no"] or marks["nv"]:
        return {}, {}
    return {k: VoteValue.AYE for k in who}, {k: f"Record of Vote: Yes{m.group('yes')}" for k in who}


_CITES = re.compile(r"(?i)\b(?:repeal|amend|supplement)(?:ing|s)?\s*(?:bond\s+)?$|\bamendment\s+(?:to|of)\s*$")


def _title_stop(tail: str) -> re.Match | None:
    """Where the words after a title begin; an ordinance number the title itself cites does not end it."""
    return next((m for m in _AFTER_TITLE.finditer(tail, 12)
                 if not (m.group(0).strip().lower().startswith("ordinance") and _CITES.search(tail[: m.start()]))), None)


def _titles(text: str, printed: list[re.Match]) -> dict[str, str]:
    """{ordinance number: its title as the notice prints it}. A notice of two ordinances prints each title under its
    own number; a notice of one may print the title anywhere below the number."""
    out: dict[str, str] = {}
    for i, m in enumerate(printed):
        no = m.group(1).upper()
        # up to the next ordinance's heading; a number the title itself cites ('TO REPEAL ORDINANCE NO. 3403') is no heading
        end = next((n.start() for n in printed[i + 1:] if n.group(1).upper() != no and not _CITES.search(text[:n.start()])), len(text))
        t = _ORD_TITLE.search(text, m.end(), end)
        if not t:
            continue
        tail = text[t.start():min(end, t.start() + 1200)]
        stop = _title_stop(tail)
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
    step, day, hearing, words, copy = "", None, None, "", False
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
                step, day, words, copy = "adoption", _day(*m.groups()), m.group(0), True
    if not step:
        return []
    where, when = publication("\n".join(p.text for p in pages))
    notes = []
    if copy:
        ran = _HEADER_PUBLISHED.search(one)
        where, when = where or "Township website", _day(*ran.groups()) if ran else when
        notes.append("The adopted ordinance itself, posted as the notice; the certification below its Record of Vote is unsigned."
                     if not re.search(r"/s/", one) else "The adopted ordinance itself, posted as the notice.")
    if when and day and when < day:                  # 'Thursday, February 10, 2021' for an adoption of February 1, 2022
        notes.append(f"The notice prints {when:%B} {when.day}, {when.year}, before the meeting, as the day it ran.")
        when = None
    elif where and not when:
        printed_on = re.search(r"(?i)" + _DAY + r",?\s+\d{1,2},?\s+20\d\d", one[-260:])
        if printed_on:
            notes.append(f"The day it ran is printed as \"{printed_on.group(0)}\".")
    printed = list(_ORD_NO.finditer(one))
    titles = _titles(one, printed)
    if m and not titles and len({x.group(1).upper() for x in printed}) == 1:   # a title not opening 'AN ORDINANCE' (3467)
        tail = one[m.end(): m.end() + 1200]
        stop = _title_stop(tail)
        if stop and len(_words(tail[: stop.start()])) >= 5:
            titles[printed[0].group(1).upper()] = tail[: stop.start()].strip(" .,;:\"“”")
    # the ordinances the notice is about: the numbers it prints as a heading; a number inside a title ('AMENDING
    # ORDINANCE NO. 3620') or in the text of a copy is another ordinance
    heads = [x.group(1).upper() for x in _HEADING_NO.finditer("\n".join(p.text for p in pages))]
    numbers = list(dict.fromkeys(heads)) or [printed[0].group(1).upper()] if printed or heads else []
    votes, vote_words = (copy_votes if copy else printed_votes)(one, day) if step == "adoption" else ({}, {})
    in_page = _COPY_VOTES if copy else _VOTE_LINE
    vote_page = next((p.page_number for p, t in zip(pages, texts) if in_page.search(t)), pages[0].page_number)
    out = []
    for no in numbers:
        title = titles.get(no, "")
        actual, own = no, list(notes)
        if known_titles and title:
            better = _title_owner(title, no, known_titles)
            if better and better != no:
                actual = better
                own.append(f"The notice prints Ordinance No. {no}; the title it prints is Ordinance {better}'s.")
        page = next((p.page_number for p, t in zip(pages, texts) if re.search(rf"\b{no}\b", t)), pages[0].page_number)
        out.append(OrdinanceNotice(source_file=source_file, page_number=page, ord_no=actual, printed_no=no, step=step,
                                   meeting_date=day, hearing_date=hearing, posted_in=where, posted_on=when,
                                   title=title[:600], words=words, note=" ".join(own), votes=dict(votes),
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
    # all but word for word one other ordinance's title, and no second one's (yearly salary ordinances share theirs)
    if near and near[0][0] >= 0.95 and (len(near) == 1 or near[1][0] < 0.95):
        return near[0][1]
    return None


# --------------------------------------------------------------------------- contracts and change orders

_RES_ID = r"(\d{1,3}[A-Z]?)\s*[-–]\s*(\d{2})\b"
_LABELS: tuple[tuple[str, str], ...] = (
    ("original_no", r"Original\s+(?:Contract\s+)?(?:Award\s+)?Resolution(?:\s+(?:Number|No\.?))?"),
    ("number", r"Resolution\s+(?:Number|No\.?|#)(?:\s*\(\s*s\s*\))?"),
    ("date", r"Award(?:ed)?\s+Date|Date\s+of\s+Award"),
    ("type", r"(?:Contract\s+Award|Contract|Agreement|Award)\s+Type"),
    ("original_term", r"Original\s+(?:Contract\s+|Award\s+)?(?:Award\s+)?(?:Date|Term)"),
    ("to", r"(?:Originally\s+|Renewal\s+)?Awarded\s+(?:to|between)|Extension\s+Given\s+To|Agreement\s+With|Contractor|Vendor"),
    ("extension", r"Duration\s+of\s+Extension"),
    ("term", r"Duration|Term\s+of\s+Contract"),
    ("work", r"Nature\s+(?:and\s+Type\s+)?of\s+(?:Contract|Change\s+Order|Agreement|Services?)|Service|Services|Type\s+of\s+Contract"),
    ("sale", r"Amount\s+to\s+be\s+Received(?:\s+from\s+Bidder)?"),
    ("amount", r"Amount\s+of\s+(?:Contract|Agreement|Extension|Change\s+Order)|Total\s+Increase|(?:Contract|Renewal)\s+Amount|Cost|Amount"),
    ("amendment", r"Amendment"),
)
_LABEL = re.compile(r"(?i)^[ \t]*(?:" + "|".join(f"(?P<{k}>{rx})" for k, rx in _LABELS) + r")[ \t]*:[ \t]*(?P<value>.*)$")
_ORDER_LINE = re.compile(r"(?i)^[ \t]*Change\s+Order\s+(?:No\.?|Number|#)\s*(\d{1,2})\s*:?\s*$")
_ENDS = re.compile(r"(?i)^\s*(?:Eleni\s+Pettas|Municipal\s+Clerk|Township\s+Clerk|cc\s*:|Contract\s+File|Post\s*:|Nutley\s+Sun|"
                   r"Page\s+\d+\s+of\s+\d+|/s/|PLEASE\s+TAKE\s+NOTICE|The\s+contract\s+and\s+resolution|_{4,})")
_MET = re.compile(r"(?i)\b(?:at\s+(?:their|its|a|the)\s+(?:regular\s+|special\s+)?meeting\s+held\s+on|"
                  r"at\s+the\s+meeting\s+of)\s+(?:" + _DAY + r",?\s*)?" + _DATE)
_MONEY = re.compile(r"\$\s*(\d{1,3}(?:,\d{3})+|\d+)(\.\d{2,3})?(?!\d)")
_AWARD_NOTICE = re.compile(r"(?i)\bhas\s+(?:awarded|extended|amended|entered\s+into|authorized\s+payment)\b|"
                           r"\bCONTRACTS?\s+(?:AND\s+[A-Z ]+\s+)?AWARDED\b|\bAWARD\s+OF\b|\bCHANGE\s+ORDER\b|\bAWARDED\s+TO\b")
# 'PUBLIC NOTICE OF RESOLUTION NO. 58-22 ... entitled "..." was adopted by the Board ... on February 15, 2022';
# 'Resolution No. 271-21 was introduced and passed upon first reading ... on the 19th day of October, 2021'
_RES_NOTICE = re.compile(r"(?i)\bResolution\s+No\.?\s*(\d{1,3}[A-Z]?\s*-\s*\d\d)\s+(?:entitled\s+[\"“”]?(?P<title>.{10,400}?)[\"“”]?,?\s+was\s+"
                         r"adopted\s+by\b.{0,140}?|was\s+introduced\s+and\s+passed\b.{0,170}?)\bon\s+(?:the\s+)?(?:" + _DAY_OF + r"|(?:" +
                         _DAY + r",?\s*)?" + _DATE + r")")
# whom an agreement is with, where the notice has no 'Awarded to' line: 'with Arbor Hills, 1 River Road'
_AGREED_WITH = re.compile(r"(?i:\b(?:agreement|contract)\b(?:\s+for\s+[\"“”][^\"“”]{3,40}[\"“”])?\s+(?:with|between\s+the\s+Township\s+of\s+Nutley\s+and|"
                          r"to\s+provide\s+municipal\s+services\s+to))\s+(?i:the\s+)?(?i:firm\s+of\s+)?"
                          r"([A-Z][A-Za-z&.'’\- ]{3,80}?(?:,\s+(?:Inc|LLC|L\.L\.C|Corp)\b\.?)?)(?=,|\s+\(|\.\s|\s+(?:to|for|One|in)\b|\s+\d)")
_AMOUNT_OF = re.compile(r"(?i)\b(?:in\s+(?:the|an)\s+(?:total\s+)?amount\s+(?:of|not\s+to\s+exceed)|not\s+to\s+exceed|for\s+(?:a|the)\s+(?:fee|cost|sum)\s+(?:of|not\s+to\s+exceed))"
                        r"\s+\$\s*[\d,]+(?:\.\d\d)?")
_FIRM = r"([A-Z0-9][\w&.'’\- ]{2,70}?(?:,?\s+(?:Inc|LLC|L\.L\.C|LLP|Corp)\b\.?))"
# the other party of a resolution advertised by itself: '... with the Banker Group, LLC for professional services'
# (the sentence below the title spells it right: the title prints 'BANKER GRUP'), 'designates ORO NJ LLC. as
# Redeveloper', '..., as seller, to CF ON3 Lifesciences Urban Renewal, LLC, as purchaser', 'in the amount of
# $107,550.00 MUSCO Sports Lighting, LLC, who is an approved ... vendor'
_RES_PARTY = (re.compile(r"(?i:\bcontract\s+with\s+(?:the\s+)?)" + _FIRM + r"(?i:\s+for\b)"),
              re.compile(r"(?i:\bdesignat(?:es|ing)\s+)" + _FIRM + r"(?i:\s+as\s+(?:the\s+)?redeveloper\b)"),
              re.compile(r"(?i:\bas\s+seller,\s+to\s+)" + _FIRM + r"(?i:,?\s+as\s+purchaser\b)"),
              re.compile(r"(?i:\bin\s+the\s+amount\s+of\s+\$[\d,.]+\s+(?:to\s+|from\s+)?)" + _FIRM + r"(?i:,?\s+who\s+is\b)"))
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
    if re.match(r"(?i)\s*No\s+cost\b", words):    # 'No cost to the Township of Nutley $35.00 application fee paid by ... applicants'
        return None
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
    if not (_AWARD_NOTICE.search(one) or _RES_NOTICE.search(one)) or _NOT_AN_AWARD.search(one) or _ADOPTED.search(one) \
            or _INTRODUCED_ORD.search(one):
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
        body = "\n".join(x for _, x in block)
        kind = ("change order" if order is not None else "sale" if "sale" in f else "amendment" if "amendment" in f else
                "extension" if "extension" in f or re.search(r"(?im)^\s*Renewal\s+(?:Awarded|Amount)", body)
                or re.search(r"(?i)CONTRACTS?\s+EXTENDED\b", heading[:300]) and "original_term" in f else
                "agreement" if re.search(r"(?im)^\s*Agreement\s+(?:With|Type)|^\s*Nature\s+(?:and\s+Type\s+)?of\s+Agreement", body)
                or "to" not in f and _AGREED_WITH.search(heading) else "contract")
        amount_words = f.get("amount") or f.get("sale") or f.get("amendment", "")
        if "to" not in f and len(blocks) == 1 and (party := _AGREED_WITH.search(one)):
            f["to"] = party.group(1).strip(" ,.")
        out.append(ContractNotice(
            source_file=source_file, page_number=page, measure_id=measure,
            meeting_date=_day(*date.groups()) if date else day, kind=kind,
            process=_process(f.get("type", "")) or ("" if len(blocks) > 3 else _process(heading)),
            award_type=f.get("type", ""), awarded_to=f.get("to", ""),
            term=f.get("extension") or f.get("term", ""), work=f.get("work", ""), amount_words=amount_words,
            amount=_money(amount_words) if kind != "amendment" else None,
            original_measure=_measure(f.get("original_no", "")), order_no=order, posted_in=where, posted_on=when))
    if not out and (own := _RES_NOTICE.search(one)):
        g = own.groups()
        resolved = re.search(r"(?i)\bBE\s+IT\s+RESOLVED\b.{40,700}", one)
        words = own.group("title") or (resolved.group(0) if resolved else "")
        body = one[own.end():]           # below the title: its own words spell the firm right and give the figure
        party = next((x for rx in _RES_PARTY if (x := rx.search(body))), None)
        out.append(ContractNotice(
            source_file=source_file, page_number=pages[0].page_number, measure_id=_measure(g[0]) or "",
            meeting_date=_day(g[3], g[2], g[4]) if g[2] else _day(*g[5:8]), kind="resolution", process=_process(one),
            awarded_to=party.group(1).strip(" ,.") if party else "", work=_flat(words)[:600],
            amount_words=(money.group(0) if (money := _AMOUNT_OF.search(body)) else ""),
            amount=_money(money.group(0)) if money else None, posted_in=where, posted_on=when))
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


# --------------------------------------------------------------------------- the tables, and the votes only a notice records

BASIS = "legal_notice"
# words of a firm's name that do not tell it from another
_PLAIN = frozenset("the and for inc llc llp corp corporation company group services service associates association township "
                   "nutley new jersey professional law firm office offices esq attorney attorneys counsel street road avenue "
                   "suite floor esquire consultants consulting engineering engineers department dba".split())
_COMPANY = re.compile(r"(?i)\b(?:Inc|LLC|L\.L\.C|LLP|Corp|Company|Co|Associates|Group|Township|County|Club|Church|School)\b")
_BOUND_NOTICE = re.compile(r"(?i)NOTICE\s+IS\s+HEREBY\s+GIVEN")


def _firm_words(name: str) -> list[str]:
    head = re.split(r"[,(]|\s\d", name)[0].lower()
    return [w for w in re.findall(r"[a-z]{3,}", head) if w not in _PLAIN] or re.findall(r"[a-z]{3,}", head)


def _naming(text: str, firm: str) -> float:
    """The share of the firm's own words found in a resolution (0-1)."""
    run, words = re.sub(r"[^a-z]", "", text.lower()), _firm_words(firm)
    return sum(w in run for w in words) / len(words) if words else 0.0


def _long_date(d: dt.date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def settle_day(n: OrdinanceNotice | ContractNotice, measure: str, on_file: dict[str, set[dt.date]],
               meetings: set[dt.date]) -> OrdinanceNotice | ContractNotice:
    """The notice with a misprinted meeting day put right, and said so in its note: only where the Board did not meet on
    the day printed and the measure is on file for exactly one meeting within a week of it (the notices of Ordinances
    3627 and 3628 print 'the 6th day of November, 2026'; the Board met on the 5th)."""
    if not n.meeting_date or n.meeting_date in meetings:
        return n
    days = [d for d in on_file.get(measure, ()) if d in meetings and abs((d - n.meeting_date).days) <= 7]
    if len(days) != 1:
        return n
    return n.model_copy(update={"meeting_date": days[0], "note": " ".join(filter(None, [
        n.note, f"The notice prints {_long_date(n.meeting_date)}; the Board met on {_long_date(days[0])}."]))})


def check_posting(n: ContractNotice) -> ContractNotice:
    """The notice without a day of publication that comes before the meeting ('July 25, 2024' under a contract awarded on
    August 20, 2024), and said so in its note."""
    if not (n.posted_on and n.meeting_date and n.posted_on < n.meeting_date):
        return n
    return n.model_copy(update={"posted_on": None, "note": " ".join(filter(None, [
        n.note, f"The notice prints {_long_date(n.posted_on)}, before the meeting, as the day it ran."]))})


_TERM_DATES = re.compile(_DATE + r"\s*(?:through|thru|to|until|[-\u2013])\s*(?:and\s+including\s+)?" + _DATE, re.I)


def check_term(n: ContractNotice) -> ContractNotice:
    """The notice, with a note where the term it prints ends before it begins ('November 1, 2026 through October 31,
    2026', Resolution 351-26)."""
    m = _TERM_DATES.search(n.term)
    if not m:
        return n
    first, last = _day(*m.groups()[:3]), _day(*m.groups()[3:])
    if not (first and last and last < first):
        return n
    return n.model_copy(update={"note": " ".join(filter(None, [
        n.note, f"The notice prints a term from {_long_date(first)} through {_long_date(last)}, which ends before it begins."]))})


def settle_number(n: ContractNotice, today: dict[str, str]) -> ContractNotice:
    """The notice with a misprinted resolution number put right, and said so in its note: only where the resolution of
    the number printed does not name the firm (or no such resolution was before the Board that day) and exactly one
    other resolution of that day does. ``today`` holds that day's resolutions by number."""
    if not n.awarded_to:
        return n
    own = today.get(n.measure_id)
    if own is not None and _naming(own, n.awarded_to) > 0:
        return n
    if today:
        named = [mid for mid, text in today.items() if _naming(text, n.awarded_to) >= 0.99]
        if len(named) == 1:
            return n.model_copy(update={"measure_id": named[0], "printed_id": n.measure_id, "note": " ".join(filter(None, [
                n.note, f"The notice prints Resolution No. {n.measure_id[4:]}; the resolution of that day naming the firm is "
                        f"No. {named[0][4:]}."]))})
    return n


_FIGURE = re.compile(r"\$\s*(\d{1,3}(?:,\s?\d{3})+|\d+)(\.\s?\d{2})?(?!\d)")


def _figures(text: str) -> list[float]:
    """The money figures a resolution prints, in order; a stated saving ('reflecting a Cost savings of $15,600 per
    year') is not a price."""
    out = []
    for m in _FIGURE.finditer(text):
        if not re.search(r"(?i)\bsavings?\s+of\s*$", text[max(0, m.start() - 24): m.start()]):
            out.append(round(float(re.sub(r"[,\s]", "", m.group(1)) + re.sub(r"\s", "", m.group(2) or "")), 2))
    return out


def check_amount(n: ContractNotice, source: str, page: int, text: str) -> ContractNotice:
    """The notice, with a note where the amount it prints is none of the resolution's own: not one of its figures, a
    run of them added up, nor twelve of a monthly one."""
    figures = _figures(_flat(text))
    if n.amount is None or not figures:
        return n
    sums = {round(sum(figures[i:j]), 2) for i in range(len(figures)) for j in range(i + 2, min(len(figures), i + 8) + 1)}
    if n.amount in figures or n.amount in sums or n.amount in {round(12 * f, 2) for f in figures}:
        return n
    own = ", ".join(f"${f:,.2f}" for f in list(dict.fromkeys(figures))[:4])
    return n.model_copy(update={"note": " ".join(filter(None, [
        n.note, f"The notice prints ${n.amount:,.2f}; the resolution prints {own} ({source} p.{page})."]))})


def _pages(conn: sqlite3.Connection, src: str) -> list[PageText]:
    return [PageText(page_number=r[0], text=r[1], ocr=bool(r[2])) for r in conn.execute(
        "SELECT page_number, text, ocr FROM pages WHERE source_file = ? ORDER BY page_number", (src,))]


def read_all(conn: sqlite3.Connection) -> tuple[list[tuple[OrdinanceNotice, bool]], list[ContractNotice]]:
    """Every ordinance notice (with whether it is a copy bound in the minutes) and every contract notice on file; the
    same file posted twice is read once."""
    titles: dict[str, str] = {}
    for no, title in conn.execute("SELECT ord_no, title FROM ordinance_headers WHERE title <> '' "
                                  "ORDER BY file_kind = 'adopt' DESC, source_file"):
        titles.setdefault(no, title)
    ordinances: list[tuple[OrdinanceNotice, bool]] = []
    contracts: list[ContractNotice] = []
    for src, name in conn.execute("SELECT source_file, title FROM processed_files WHERE document_type = 'public_notice' AND "
                                  "source_file NOT IN (SELECT source_file FROM document_copies) ORDER BY source_file").fetchall():
        pages = _pages(conn, src)
        found = parse_ordinance_notice(src, pages, name or "", titles)
        ordinances += [(n, False) for n in found]
        if not found:
            contracts += parse_contract_notice(src, pages)
    # the affidavit copies the clerk bound in the minutes of 2010-2015, one notice to a page
    for src, pg, text, ocr in conn.execute(
            "SELECT p.source_file, p.page_number, p.text, p.ocr FROM pages p JOIN processed_files f USING (source_file) "
            "WHERE f.document_type = 'minutes' AND p.text LIKE '%NOTICE%HEREBY%' AND p.source_file NOT IN "
            "(SELECT source_file FROM document_copies) AND NOT EXISTS (SELECT 1 FROM repeated_pages r WHERE r.source_file = "
            "p.source_file AND r.page_number = p.page_number) ORDER BY 1, 2").fetchall():
        if _BOUND_NOTICE.search(_flat(text)[:420]):
            ordinances += [(n, True) for n in parse_ordinance_notice(
                src, [PageText(page_number=pg, text=text, ocr=bool(ocr))], "", titles)]
    return ordinances, contracts


def clear_votes(conn: sqlite3.Connection) -> None:
    """Take the notices' votes out of the ledger, before the votes of the minutes and signed forms are read again."""
    conn.execute("DELETE FROM votes WHERE vote_basis = ?", (BASIS,))
    conn.execute("DELETE FROM vote_exceptions WHERE basis = ?", (BASIS,))


def _printed(votes: dict[str, VoteValue]) -> str:
    return ", ".join(f"{k} {votes[k].value}" for k in ALL_KEYS if k in votes)


def store_adoption_votes(conn: sqlite3.Connection, notices: list[OrdinanceNotice]) -> dict[str, int]:
    """Compare the roll calls the adoption notices print with the ledger; add those of an adoption the ledger has no vote
    on (its minutes are not online, or the transcript goes on without the vote). Returns counts.

    A member whose spoken answer the transcript lost is not given the notice's vote: the notices print 'AYE' for
    Commissioner Tucci on January 4, 2011, whom the clerk had not called that night. The notice's line is logged."""
    stats: Counter = Counter()
    seen: set[tuple[str, str]] = set()
    for seq, n in enumerate(notices, start=1):
        if n.step != "adoption" or not n.meeting_date or not n.votes:
            continue
        day, mid = n.meeting_date.isoformat(), f"ORD {n.ord_no}"
        cast = conn.execute("SELECT commissioner, vote, vote_basis, source_file, page_number FROM votes WHERE measure_id = ? "
                            "AND meeting_date = ? AND action <> 'introduction' AND vote_basis <> ? "
                            "ORDER BY vote_basis = 'certified_grid' DESC", (mid, day, BASIS)).fetchall()
        if (mid, day) in seen:
            continue                                        # the same notice posted again
        seen.add((mid, day))
        if not cast:
            for who, vote in sorted(n.votes.items()):
                conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, "
                             "commissioner, vote, action, roll_call_seq, measure_match, vote_basis) "
                             "VALUES (?,?,?,?,?,?,?, 'adoption', ?, 'printed_in_notice', ?)",
                             (n.source_file, n.vote_page or n.page_number, day, mid, n.title or mid, who, vote.value, seq, BASIS))
            stats["adoptions_added"] += 1
            stats["votes_added"] += len(n.votes)
            continue
        ledger = {}
        for who, vote, basis, src, pg in cast:
            ledger.setdefault(who, (vote, basis, src, pg))
        for who, vote in sorted(n.votes.items()):
            line = n.vote_words.get(who) or f"{who} {vote.value}"
            if who not in ledger:
                raw = (f"The Clerk's adoption notice prints: {line}. The roll call on file records no answer from this "
                       f"member ({cast[0][3]} p.{cast[0][4]}).")
                reason = "notice_only"
            elif ledger[who][0] != vote.value:
                raw = (f"The Clerk's adoption notice prints: {line}; the {ledger[who][1].replace('_', ' ')} has "
                       f"{ledger[who][0]} ({ledger[who][2]} p.{ledger[who][3]}).")
                reason = "source_conflict"
            else:
                stats["votes_agree"] += 1
                continue
            conn.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id, commissioner, "
                         "raw_text, reason, basis) VALUES (?,?,?,?,?,?,?,?)",
                         (n.source_file, n.vote_page or n.page_number, day, mid, who, raw, reason, BASIS))
            stats[reason] += 1
    return dict(stats)


def rebuild(conn: sqlite3.Connection) -> dict[str, int]:
    """Read every notice again and fill ``ordinance_notices``, ``contract_notices`` and the ledger's ``legal_notice``
    votes. Run after the votes of the minutes and signed forms are in place."""
    from boc_ingest import packet_resolutions

    conn.executescript("DROP TABLE IF EXISTS ordinance_notices; DROP TABLE IF EXISTS contract_notices;" + SCHEMA)
    clear_votes(conn)
    ordinances, contracts = read_all(conn)
    meetings = {dt.date.fromisoformat(r[0]) for r in conn.execute(
        "SELECT meeting_date FROM meetings WHERE cancelled = 0 AND meeting_date IS NOT NULL UNION SELECT meeting_date FROM "
        "processed_files WHERE document_type IN ('minutes', 'agenda', 'resolution') AND meeting_date IS NOT NULL")}
    on_file: dict[str, set[dt.date]] = {}
    for mid, day in conn.execute("SELECT measure_id, meeting_date FROM votes WHERE meeting_date IS NOT NULL UNION SELECT measure_id, "
                                 "meeting_date FROM agenda_items WHERE meeting_date IS NOT NULL UNION SELECT 'ORD ' || ord_no, "
                                 "introduced_on FROM ordinance_headers WHERE introduced_on IS NOT NULL"):
        on_file.setdefault(mid, set()).add(dt.date.fromisoformat(day))
    ordinances = [(settle_day(n, f"ORD {n.ord_no}", on_file, meetings), bound) for n, bound in ordinances]
    contracts = [settle_day(n, n.measure_id, on_file, meetings) for n in contracts]
    texts: dict[dt.date | None, dict[str, tuple[str, int, str]]] = {}
    for day in sorted({n.meeting_date for n in contracts if n.meeting_date}):
        for (src,) in conn.execute("SELECT source_file FROM processed_files WHERE document_type = 'resolution' AND meeting_date = ? "
                                   "AND source_file NOT IN (SELECT source_file FROM document_copies)", (day.isoformat(),)).fetchall():
            for mid, (page, text) in packet_resolutions(conn, src).items():
                if not mid.startswith("?"):
                    texts.setdefault(day, {}).setdefault(mid, (src, page, text))
    for n, bound in ordinances:
        conn.execute("INSERT OR IGNORE INTO ordinance_notices (source_file, page_number, ord_no, printed_no, step, meeting_date, "
                     "hearing_date, posted_in, posted_on, title, words, votes, vote_page, bound, note) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (n.source_file, n.page_number, n.ord_no, n.printed_no, n.step, n.meeting_date and n.meeting_date.isoformat(),
                      n.hearing_date and n.hearing_date.isoformat(), n.posted_in, n.posted_on and n.posted_on.isoformat(),
                      n.title, n.words, _printed(n.votes), n.vote_page or None, int(bound), n.note))
    for c in contracts:
        today = texts.get(c.meeting_date, {})
        c = check_term(check_posting(settle_number(c, {mid: t[2] for mid, t in today.items()})))
        if c.measure_id in today:
            c = check_amount(c, *today[c.measure_id])
        if c.kind == "sale" and not _COMPANY.search(c.awarded_to):
            c = c.model_copy(update={"awarded_to": "[private bidder]"})     # surplus sold to a resident
        conn.execute("INSERT OR IGNORE INTO contract_notices (source_file, page_number, measure_id, printed_id, meeting_date, kind, "
                     "process, award_type, awarded_to, term, work, amount_words, amount, original_measure, order_no, posted_in, "
                     "posted_on, note) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (c.source_file, c.page_number, c.measure_id, c.printed_id or c.measure_id, c.meeting_date and
                      c.meeting_date.isoformat(), c.kind, c.process, c.award_type, c.awarded_to, c.term, c.work, c.amount_words,
                      c.amount, c.original_measure, c.order_no, c.posted_in, c.posted_on and c.posted_on.isoformat(), c.note))
    stats = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("ordinance_notices", "contract_notices")}
    stats.update(store_adoption_votes(conn, [n for n, _ in ordinances]))
    conn.commit()
    return stats
