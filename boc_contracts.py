"""Contract changes and bidding, read from the Township's own papers and cited by page.

``change_orders``: one row per resolution that changes the price of a contract already awarded: contractor, the
amount added or taken off, the original contract price, the earlier change orders and the new total where they are
printed, the resolution that awarded the contract, and the sentence the amount was read from. Amounts are taken
from the resolution's own words and checked against the clerk's agenda line (``amount_basis`` says which of the two
printed them). ``percent_of_original`` is the running total of all change orders on that contract in percent of its
original price. Where a change order does not name its contract, ``reference/change_order_contracts.csv`` gives the
award and its price, looked up by hand, with the file and page (``award_basis`` 'matched by hand', ``award_source``).

``change_order_lists``: the "Annual List of Change Orders Approved Pursuant to N.J.A.C. 5:30-11" that every municipal
budget carries ("a complete list of all change orders which caused the originally awarded contract price to be
exceeded by more than 20 percent"). The pages differ in layout from year to year and two are pictures of a table, so
the rows filed so far are kept in ``reference/change_order_lists.csv``, copied from the pages (``read_from`` says
whether from the page's text or its picture; a test checks every text row against the page); a list in the layout
used since the 2025 budget is read by the program. ``change_order_list_pages`` has one row per copy of the form,
blank ones included.

``bid_actions``: bids or proposals the Board rejected, and contracts for which the Township's papers say only one bid
or proposal was received, with the reason and the sentence that says so.

Nothing here is a finding of wrongdoing: the State's rule itself exempts professional and consultant contracts from
the 20 percent limit (N.J.A.C. 5:30-11.6(d)), and emergencies are treated apart (N.J.S.A. 40A:11-6).

    python boc_contracts.py              # (re)build the tables
    python boc_contracts.py --show 2022  # print one year's change orders
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import logging
import re
import sqlite3
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from boc_db import connect

log = logging.getLogger("boc_contracts")

REFERENCE = Path(__file__).resolve().parent / "reference"
LISTS_CSV = REFERENCE / "change_order_lists.csv"
LIST_PAGES_CSV = REFERENCE / "change_order_list_pages.csv"
AWARDS_CSV = REFERENCE / "change_order_contracts.csv"
BIDS_CSV = REFERENCE / "bid_notes.csv"

SCHEMA = """
CREATE TABLE IF NOT EXISTS change_orders (
    measure_id TEXT PRIMARY KEY,       -- 'RES 270-16'
    meeting_date TEXT NOT NULL,
    contractor TEXT NOT NULL,          -- as the agenda or the resolution names it
    contractor_family TEXT NOT NULL,   -- one key per firm under its successive names ('INGLESINO')
    purpose TEXT NOT NULL,             -- what the contract is for (the papers' words)
    professional INTEGER NOT NULL,     -- 1: law, engineering, architecture, planning, appraisal, environmental or other consulting
                                       --    services; the State's 20 percent limit does not cover those (N.J.A.C. 5:30-11.6(d))
    order_no TEXT,                     -- '1', '1-11'; NULL when none is printed
    change_amount REAL,                -- signed: negative for a reduction
    amount_basis TEXT NOT NULL,        -- 'resolution and agenda' | 'resolution' | 'agenda' (no resolution text online)
    agenda_amount REAL,                -- the agenda line's figure, only when it differs from the resolution's
    award_measure TEXT,                -- the resolution that awarded the contract
    award_basis TEXT,                  -- 'cited' | 'matched by hand' | 'yearly list' | 'same firm and price'
    award_source TEXT,                 -- where the award and its price are printed (file and page)
    original_amount REAL,              -- the contract price before any change order
    original_basis TEXT,               -- 'award papers' | 'resolution' | 'new total less the change' | 'yearly list' | 'another change order'
    earlier_orders REAL,               -- sum of the earlier change orders on the contract
    earlier_basis TEXT,                -- 'resolution' | 'earlier resolutions' | 'yearly list' | 'matched by hand' | 'not found'
    new_total REAL,                    -- original + earlier + this change
    printed_total REAL,                -- the new contract total the resolution prints
    percent_this_order REAL,           -- this change alone, in percent of the original price
    percent_of_original REAL,          -- the running total of changes in percent of the original price; NULL when a figure is missing
    list_year INTEGER,                 -- the yearly list that has this order (change_order_lists); NULL: on none
    list_original REAL,                -- the original price that list prints, only when it differs
    after_term TEXT,                   -- the words saying the money pays for a period or work already past
    reason TEXT,                       -- what the resolution says the change was needed or made for (verbatim); NULL: it does not say
    term_ends TEXT,                    -- the contract's last day, as the award (or this resolution, when it was extended) prints it
    term_words TEXT,                   -- the words that say so
    replaced_by TEXT,                  -- a later resolution that rescinded or repeated this one (left out of running totals)
    approval TEXT NOT NULL,            -- 'voted' | 'resolution online, no vote read' | 'agenda only'
    note TEXT,                         -- what a reader should know about the figures
    quote TEXT NOT NULL,               -- verbatim words the amount was read from
    source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS change_order_lists (
    list_year INTEGER NOT NULL,        -- the year the list covers ("Year Ending: December 31, 2022")
    source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    row_no INTEGER NOT NULL,
    read_from TEXT NOT NULL,           -- 'text' | 'picture'
    contractor TEXT,
    project TEXT,
    order_no TEXT,
    measure_id TEXT,                   -- NULL where the list names no resolution (2007)
    change_amount REAL,
    original_amount REAL,
    earlier_orders REAL,
    adjusted_total REAL,
    percent_printed REAL,              -- the total percentage printed on the list
    award_measure TEXT,
    PRIMARY KEY (source_file, page_number, row_no)
);
CREATE TABLE IF NOT EXISTS change_order_list_pages (
    list_year INTEGER,
    source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    rows_listed INTEGER NOT NULL,
    state TEXT NOT NULL,               -- 'lists change orders' | 'blank' | 'says: See attached File'
    box TEXT,                          -- the "no change order exceeding the 20 percent threshold" box: 'ticked' | 'not ticked'; NULL: not read
    PRIMARY KEY (source_file, page_number)
);
CREATE TABLE IF NOT EXISTS bid_actions (
    measure_id TEXT NOT NULL,
    meeting_date TEXT NOT NULL,
    kind TEXT NOT NULL,                -- 'one bidder' (the papers say only one bid or proposal came in) | 'one bidder, rejected' | 'rejected'
                                       --    | 're-advertised' (bids came in too high; new ones sought, no words of rejection) | 'time to award expired'
    what TEXT NOT NULL,                -- 'contract' | 'contract extended' | 'negotiated contract' | 'sale of surplus property' | 'lease'
    subject TEXT NOT NULL,             -- what was put out to bid
    firm TEXT,                         -- the bidder the paper names
    amount REAL,                       -- the price of the award, where one is printed
    reason TEXT,                       -- for a rejection: 'over budget' | 'not as specified' | 'specifications or scope changed' | 'only one received'
                                       --    | 'bidder withdrew' | 'forms missing from the bid papers' | 'none stated'
    quote TEXT NOT NULL,               -- verbatim words, from source_file p. page_number
    source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL,
    said TEXT,                         -- what was said about it at the meeting (verbatim), from said_file p. said_page
    said_file TEXT,
    said_page INTEGER,
    approval TEXT NOT NULL,            -- as in change_orders
    PRIMARY KEY (measure_id)
);
"""


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


# ---------------------------------------------------------------- the words

@dataclass
class ResolutionText:
    """A resolution in its own words, and where they are printed."""
    measure_id: str
    meeting_date: str
    source_file: str
    page_number: int
    text: str
    kind: str          # 'packet' (posted resolutions) | 'form' (signed form filed with the minutes) | 'typed'


def resolution_texts(conn: sqlite3.Connection, like: str | None = None) -> dict[str, list[ResolutionText]]:
    """Every resolution's own words by measure id, best source first: the posted packets, the signed forms filed
    with the 2010-2015 minutes, and the clerk's typed minutes. ``like`` limits the files read to those with a page
    whose text matches the pattern."""
    from boc_ingest import filed_forms, packet_resolutions, typed_resolutions
    rows = conn.execute(
        "SELECT source_file, meeting_date, document_type FROM processed_files f WHERE document_type IN "
        "('resolution', 'minutes') AND meeting_date IS NOT NULL AND source_file NOT IN "
        "(SELECT source_file FROM document_copies) AND (document_type = 'resolution' OR meeting_date < '2016') "
        + ("AND EXISTS (SELECT 1 FROM pages p WHERE p.source_file = f.source_file AND p.text LIKE ?) " if like else "")
        + "ORDER BY meeting_date, source_file", (like,) if like else ()).fetchall()
    out: dict[str, list[ResolutionText]] = {}
    for src, day, dtype in rows:
        found: list[tuple[str, dict[str, tuple[int, str]]]] = []
        if dtype == "resolution":
            found.append(("packet", packet_resolutions(conn, src)))
        else:
            if day >= "2010":
                found.append(("form", filed_forms(conn, src)))
            if day < "2015":
                found.append(("typed", typed_resolutions(conn, src)))
        for kind, got in found:
            for mid, (page, text) in got.items():
                if not mid.startswith("?"):
                    out.setdefault(mid, []).append(ResolutionText(mid, day, src, page, text, kind))
    rank = {"packet": 0, "form": 1, "typed": 2}
    for texts in out.values():
        texts.sort(key=lambda r: (rank[r.kind], r.meeting_date))
    return out


_SPACED = re.compile(r"\s+")


def flat(text: str) -> str:
    return _SPACED.sub(" ", text or "").strip()


_BODY_START = re.compile(r"(?i)WHEREAS|WHERAS|BE\s*IT\s*RESOLVED")
_BODY_END = re.compile(r"(?i)hereby\s+cer|Township\s+Clerk\s+of|Record\s*(?:of|f)\s*Vote|true\s+copy\s+of\s+a\s+resolution")


def operative_words(text: str) -> str:
    """The resolution from its first WHEREAS to the clerk's certificate (what follows is the vote grid and, in some
    packets, the engineer's own change-order form)."""
    f = flat(text)
    a = _BODY_START.search(f)
    start = a.start() if a else 0
    b = _BODY_END.search(f, start + 200)
    return f[start:b.start()] if b else f[start:]


# ---------------------------------------------------------------- amounts

# '$5,000.00', '$(71,142.29)', '($3,026.40)', '$1,281,668.00', '$ 28 , 280 . 00' (spaced scan), '$50,000'. A figure
# the scan broke ('$198,21576', '$21 4759.07') is not read at all rather than read short.
_CENTS = r"\s?\.\s?\d{2}(?!\d)"
_FIGURE = (rf"\d{{1,3}}(?:\s?,\s?\d{{3}})+{_CENTS}|\d+{_CENTS}"
           r"|\d{1,3},\d{5}(?![\d.,])"                             # '$198,21576': the point is lost, no digit is
           r"|\d{1,3}\s\d{4,6}\.\d{2}(?!\d)"                       # '$21 4759.07': the comma is
           r"|(?:\d{1,3}(?:,\d{3})+|\d+)(?!\s?[.,]?\s?\d)")
MONEY = re.compile(rf"(?P<open>\(\s*-?\s*)?(?P<minus>-\s*)?\$\s*(?P<open2>\(\s*)?(?P<minus2>-\s*)?(?P<n>{_FIGURE})(?P<close>\s*\))?")


def amount(m: re.Match) -> float:
    """A printed dollar figure; negative when printed in parentheses or with a minus sign."""
    n = m.group("n")
    v = int(n.replace(",", "")) / 100 if re.fullmatch(r"\d{1,3},\d{5}", n) else float(re.sub(r"[\s,]", "", n))
    minus = m.group("minus") or m.group("minus2") or ((m.group("open") or m.group("open2")) and m.group("close"))
    return -v if minus else v


def _ocr_money(text: str) -> str:
    """Letters the scanner put in place of zeros inside a dollar figure ('$107,273.OO', '$252,870.1 O'), read as
    zeros. The text keeps its length, so an offset found here holds in the original words."""
    return re.sub(r"(\$\s?\(?[\d,. ]*\d[,.]\s?\d?)(\s?)([OoGCQ]{1,2})(?![A-Za-z])",
                  lambda m: m.group(1) + "0" * len(m.group(3)) + m.group(2), text)


_CO = r"(?:change|charge)r?\s*orders?"
CHANGE_ORDER = re.compile(rf"(?i)\b{_CO}\b")
_NUMBERED = (rf"{_CO}\s*[(\"']?\s*(?:N\s?[o0](?:\.|:|\s|,)*(?:'?s\.?\s*)?|#'?s?|number)\s*[#:.]*\s*"
             r"(\d{1,2}\s*(?:through|thru|to|-|–)\s*#?\s*\d{1,2}|\d{1,2}|[Il|L])(?![\d%]|[a-z])")
_ORDER_NO = re.compile(rf"(?i:\b{_NUMBERED})")
_DOWN = re.compile(r"(?i)\b(?:decreas\w*|reduc\w*|deduct\w*|less)\b")
_UP = re.compile(r"(?i)\b(?:increas\w*|additional|added)\b")
_RESOLVED = re.compile(r"(?i)NOW,?'?\s*THERE\s?FORE")


def _no(raw: str) -> str:
    no = re.sub(r"(?i)\s*(?:through|thru|to|–|-)\s*#?\s*", "-", raw.strip())
    return "1" if no in ("I", "l", "|", "L") else no


def order_number(text: str, agenda: str = "") -> str | None:
    """The number of the change order being approved: the one the resolved clause names, else the last one the
    preamble names (earlier change orders are recited first), else the agenda's. Where the resolved clause differs
    from both the preamble and the agenda, and those two agree, it is the clause that slipped (RES 282-24)."""
    at = _RESOLVED.search(text)
    preamble, clause = (text[:at.start()], text[at.start():]) if at else (text, "")
    first = [_no(f[pick]) if (f := _ORDER_NO.findall(part)) else None
             for part, pick in ((clause, 0), (preamble, -1), (agenda, 0))]
    if first[0] and first[1] and first[1] == first[2]:
        return first[1]
    return next((n for n in first if n), None)


# the original price, most explicit wording first; the figure follows directly
_ORIGINALS = [re.compile(r"(?i)" + p + r"\s*(?:not\s+to\s+exceed)?\s*(?:of|is|was|:|to)?\s*(?=\(?\s*-?\s*\$)") for p in (
    r"total\s+original\s+contract\s+(?:amount|price)",
    r"total\s+(?:contract\s+bid|bid\s+(?:amount|price))",
    r"original(?:ly)?\s+(?:contract(?:ed)?\s+)?(?:amount|price|sum)",
    r"(?:entered\s+into|awarded)\s+(?:a\s+|the\s+)?(?:one[- ]year\s+)?contract\b[^$;]{0,260}?(?:(?:for|in)\s+(?:the|an?)\s+amount|not\s+to\s+exceed)",
    r"original\s+contract\s+in\s+the\s+amount",
    r"initial\s+contract\s+amount(?:ed)?",
    r"contract\s+(?:was|has\s+been)\s+awarded\s+in\s+the\s+amount",
    r"exceed(?:ed)?\s+the\s+(?:original\s+)?contract(?:\s+in\s+the)?(?:\s+amount)?",
    r"(?:for\s+)?an?\s+amount\s+not\s+to\s+exceed",
    r"not\s+to\s+exceed")]
_TOTAL = re.compile(
    r"(?i)(?:(?:new|revised|adjusted|total|reduced|amended)\s+(?:reduced\s+|adjusted\s+|revised\s+)?contract\s+(?:price|amount|total|the\s+amount)"
    r"|total\s+contract|new\s+total(?:\s+contract)?(?:\s+amount)?|adjusted\s+contract\s+price|revised\s+not\s+to\s+exceed(?:\s+amount)?"
    r"|(?:increase|decrease|reduction)\s+to)"
    r"\s*(?:of|is|in\s+the\s+amount\s+of|to\s+be|not\s+to\s+exceed|:|the\s+amount\s+of)*\s*(?=\(?\s*-?\s*\$)")
_RES_CITED = re.compile(r"(?i)resolutions?\s*(?:number|no\.?|#|numbers?)?\s*[:#]?\s*(\d{1,3}[A-Z]?)\s*[-–]\s*(\d{2})\b")


@dataclass
class ParsedChange:
    """What one resolution's words say about a change order."""
    order_no: str | None = None
    change: float | None = None
    original: float | None = None
    earlier: float | None = None
    total: float | None = None
    cited: list[str] = field(default_factory=list)      # resolutions it cites, in order
    quote: str = ""
    figures: set[float] = field(default_factory=set)
    after_term: str | None = None
    derived: bool = False                               # the original price is worked out from the new total

    @property
    def adds_up(self) -> bool | None:
        if None in (self.original, self.total, self.change):
            return None
        return abs(self.original + (self.earlier or 0) + self.change - self.total) < 0.02


_PAST = re.compile(
    r"(?i)(?:for\s+the\s+remainder\s+of\s+(?:the\s+(?:calendar\s+)?(?:year\s+)?)?20\d\d|to\s+pay\s+for\s+the\s+(?:legal\s+)?services\s+provided\s+in\s+20\d\d|"
    r"for\s+the\s+contract\s+term\s+[A-Z][a-z]+\s+\d{1,2},\s+20\d\d\s*[-–]?\s*(?:through|to)?\s*[A-Z][a-z]+\s+\d{1,2},\s+20\d\d|"
    r"such\s+services\s+have\s+exceeded\s+the\s+(?:amount\s+of\s+the\s+)?(?:original\s+)?contract)")


_TWO_SUMS = re.compile(rf"(?i)increased\s+by\s+(?P<a>\$\s*(?:{_FIGURE}))\s+in\s+20\d\d\s+and\s+by\s+(?P<b>\$\s*(?:{_FIGURE}))\s+in\s+20\d\d")


def _key(v: float) -> float:
    return round(abs(v), 2)


def _directed(text: str, m: re.Match) -> float:
    """A printed figure with the sign its clause gives it: '... to be reduced by $4,730.93' and '($4,730.93)' are
    both reductions, 'a total increase amount of $(46,052.45)' an increase whatever the parentheses."""
    v = amount(m)
    before = text[max(0, m.start() - 110):m.start()]
    before = re.split(r"\$[^A-Za-z]*|;|\bWHEREAS\b", before)[-1]            # only the words since the last figure
    down = [x.end() for x in _DOWN.finditer(before)]
    up = [x.end() for x in _UP.finditer(before)]
    if down or up:
        return -abs(v) if max(down, default=-1) > max(up, default=-1) else abs(v)
    return v


def _sum_of_parts(target: float, parts: list[float]) -> bool:
    """Whether two to eight of the printed part amounts add up to the target."""
    sums = {0.0: 0}
    for v in [p for p in parts if _key(p) != _key(target)][:16]:
        for s, n in list(sums.items()):
            if n < 8:
                sums.setdefault(round(s + v, 2), n + 1)
    return sums.get(round(target, 2), 0) >= 2


def parse_change(text: str, agenda: str = "", day: str = "") -> ParsedChange:
    """Read a change-order resolution's own words (operative_words), with the agenda line beside them.

    The amount is settled by the printed arithmetic where there is any (new total - original price - earlier change
    orders), then by the agenda line's figure when the resolution prints it too, then by the figure the resolution
    puts under its own change order number."""
    t = _ocr_money(text)
    out = ParsedChange(order_no=order_number(t, agenda))
    marks = list(MONEY.finditer(t))
    signed = {m.start(): _directed(t, m) for m in marks}
    out.figures = {_key(amount(m)) for m in marks}
    out.cited = list(dict.fromkeys(f"RES {m.group(1).lstrip('0').upper()}-{m.group(2)}" for m in _RES_CITED.finditer(t)))
    by_start = {m.start(): m for m in marks}

    def after(pattern: re.Pattern) -> list[tuple[int, float]]:
        got = []
        for m in pattern.finditer(t):
            f = MONEY.match(t, m.end())
            if f:
                got.append((f.start(), amount(f)))
        return got
    originals: list[tuple[int, float]] = []
    for pat in _ORIGINALS:
        for at, v in after(pat):
            # '$25,275.00 including Change Order No. 1', '$50,000.00, as amended by Change Order No. 1' are not the original
            including = at in by_start and re.match(r"\s*\)?,?\s+(?:including|as\s+amended)\b", t[by_start[at].end():by_start[at].end() + 30])
            if v > 0 and not including and at not in [o[0] for o in originals]:
                originals.append((at, v))
    totals = [(at, v) for at, v in after(_TOTAL) if v > 0]

    # the amounts under each numbered change order
    own_no = out.order_no
    under: dict[str, list[tuple[int, float]]] = {}
    heads = [(m.start(), m.end(), _no(m.group(1))) for m in _ORDER_NO.finditer(t)]
    used = {at for at, _ in totals}
    for k, (_, end, no) in enumerate(heads):
        stop = min(heads[k + 1][0] if k + 1 < len(heads) else len(t), end + 330)
        for m in marks:
            if end <= m.start() < stop and m.start() not in used:
                under.setdefault(no, []).append((m.start(), signed[m.start()]))
                break
    earlier = [v[0][1] for no, v in under.items() if own_no and no != own_no and "-" not in no and no.isdigit()
               and own_no.split("-")[0].isdigit() and int(no) < int(own_no.split("-")[0])]
    line = agenda_change(agenda)

    at: int | None = None
    parts = [signed[m.start()] for m in marks if m.start() not in used and m.start() not in [o[0] for o in originals]]
    for total_at, total in reversed(totals):                                          # 1. the printed arithmetic
        for _, orig in originals:
            if abs(total - orig) < 0.005:
                continue
            for prior in ([round(sum(earlier), 2)] if earlier else []) + [0.0]:
                net = round(total - orig - prior, 2)
                printed = next((m.start() for m in marks if _key(amount(m)) == abs(net) and m.start() < len(t)), None)
                if net and (printed is not None or _sum_of_parts(net, parts)):
                    out.change, out.original, out.total = net, orig, total
                    out.earlier = prior or None
                    at = printed if printed is not None else total_at
                    break
            if out.change is not None:
                break
        if out.change is not None:
            break
    stated = next(iter(under.get(own_no or "", [])), None)
    if (out.change or 0) > 0 and stated and _key(stated[1]) == _key(out.original or 0) and _key(stated[1]) != _key(out.change or 0):
        out.change, out.original, at = stated[1], abs(out.change), stated[0]          # '... of $8,874.75 ... for a total of $76,118.25'
    if out.change is None:
        out.original = originals[0][1] if originals else None
        out.total = totals[-1][1] if totals else None
        out.earlier = round(sum(earlier), 2) if earlier else None
        own = stated
        if own and line is not None and _key(own[1]) > _key(line) and _sum_of_parts(abs(own[1]), [abs(v) for v in parts]):
            at, out.change = own                                                      # the agenda gives one of two funds only (28-11)
        elif own and line is not None and _key(own[1]) != _key(line) and any(
                _key(line) == _key(v) or abs(v - own[1] - abs(line)) < 0.01 for _, v in totals):
            at, out.change = own                                # the agenda gives the new total (86-26) or the old price (109-26)
        elif line is not None and _key(line) in out.figures:                          # 2. the agenda's figure, printed here too
            hits = [m.start() for m in marks if _key(amount(m)) == _key(line)]
            at = next((x for x in hits if x not in used), hits[0])
            out.change = line if line < 0 or _UP.search(agenda) or re.search(r"(?i)\bnet\b", agenda) else signed[at]
        elif line is not None and _sum_of_parts(line, parts):                         # 3. ... or its parts
            out.change, at = line, own[0] if own else None
        elif own:                                                                     # 4. the figure under its own number
            at, out.change = own
        else:                                                                         # 5. the figure nearest after 'change order'
            m = CHANGE_ORDER.search(t)
            taken = used | {o[0] for o in originals}
            free = [x for x in marks if m and x.start() > m.end() and x.start() not in taken and x.start() - m.end() < 400]
            if free:
                at, out.change = free[0].start(), signed[free[0].start()]
        if out.original is not None and out.change is not None and _key(out.original) == _key(out.change):
            rest = [v for _, v in originals if _key(v) != _key(out.change)]     # 'not to exceed $5,000' was the change itself
            same = sum(_key(v) == _key(out.original) for _, v in originals)
            out.original = rest[0] if rest else out.original if same > 1 or len([m for m in marks if _key(amount(m)) == _key(out.change)]) > 1 \
                and re.search(r"(?i)original|contract", t[max(0, originals[0][0] - 60):originals[0][0]]) else None
        if out.total is not None and out.change is not None:
            base = round(out.total - out.change - (out.earlier or 0), 2)
            if base > 0 and (out.original is None or _key(base) in out.figures
                             or _key(out.original) in (_key(out.change), _key(out.total))):
                out.original, out.derived = base, _key(base) not in out.figures
            elif base <= 0:
                out.total = None                                                  # not a contract total
    two = _TWO_SUMS.search(t)
    if two:                                                                           # '$15,000 in 2013 and by $60,000.00 in 2014' (66-14)
        first, second = MONEY.match(t, two.start("a")), MONEY.match(t, two.start("b"))
        out.change, at = round(amount(first) + amount(second), 2), first.start()
    out.quote = _clause(text, at) if at is not None else ""
    past = next((m for m in _PAST.finditer(t) if _is_past(m.group(0), day)), None)
    if past is None and day:            # 'Professional billing services from July 2, 2011 to July 29, 2011' (100-13)
        past = next((m for m in _SPAN.finditer(t) if re.search(r"(?i)\bservices\s+from\s*$", t[:m.start()])
                     and (_as_date(m, "b") or dt.date.max) < dt.date.fromisoformat(day)), None)
    if past:
        out.after_term = _clause(text, past.start(), 260)
    return out


def best_parse(texts: list[ResolutionText], agenda: str = "", day: str = "") -> tuple[ParsedChange, ResolutionText | None]:
    """The best reading among the copies of one resolution (posted packet, signed form, typed minutes): one whose
    printed figures add up, then one that agrees with the agenda line, then the one with most figures filled in."""
    line = agenda_change(agenda)
    best: tuple[tuple, ParsedChange, ResolutionText] | None = None
    for r in texts:
        words = operative_words(r.text)
        if not CHANGE_ORDER.search(words):
            continue
        got = parse_change(words, agenda, day)
        rank = (got.adds_up is True and not got.derived, line is not None and got.change is not None and _key(got.change) == _key(line),
                got.change is not None, got.adds_up is not False, sum(v is not None for v in (got.original, got.total)))
        if best is None or rank > best[0]:
            best = (rank, got, r)
    return (best[1], best[2]) if best else (ParsedChange(), None)


def _is_past(words: str, day: str) -> bool:
    """'for the remainder of 2025' in a resolution of January 2026; a term whose last day is before the meeting."""
    if re.match(r"(?i)such\s+services\s+have", words):
        return True
    years = re.findall(r"20\d\d", words)
    if not years or not day:
        return False
    end = re.findall(r"([A-Z][a-z]+)\s+(\d{1,2}),\s+(20\d\d)", words)
    if end:
        try:
            last = dt.datetime.strptime(" ".join(end[-1]), "%B %d %Y").date()
        except ValueError:
            return False
        return last < dt.date.fromisoformat(day)
    return int(years[-1]) < int(day[:4])


def agenda_change(line: str) -> float | None:
    """The change the clerk's agenda line prints ('Total increase: $45,000.00', 'Net Reduction -$13,957.10')."""
    t = _ocr_money(flat(line)).replace("$$", "$").replace("$$", "$")
    marks = [m for m in MONEY.finditer(t)
             # not 'For a Decrease of $11,426.83 to the Original Contract Amount $252,870.10 For a Total Contract Amount of ...'
             if not re.search(r"(?i)(?:original|total|final|new)\s+contract\s+(?:amount|price)\s*(?:of|is|:)?\s*$", t[:m.start()])]
    if not marks:
        m = re.search(r"(?i)total:?\s*(\d{1,3}(?:,\d{3})+\.\d\d)\b", t)      # 'Total: 125,476.95'
        return float(m.group(1).replace(",", "")) if m else None
    totals = [m for m in marks if re.search(r"(?i)\b(?:total|net)\b[^$]{0,40}$", t[:m.start()])]
    m = totals[-1] if totals else marks[0]
    v = amount(m)
    if v > 0:
        before = re.split(r"\$[^A-Za-z]*", t[max(0, m.start() - 70):m.start()])[-1]
        down = max((x.end() for x in _DOWN.finditer(before)), default=-1)
        if down > max((x.end() for x in _UP.finditer(before)), default=-1):
            v = -v
    return v


def _clause(text: str, at: int, limit: int = 420) -> str:
    """The clause around an offset, cut at 'WHEREAS' or a semicolon, verbatim."""
    lo = max((m.end() for m in re.finditer(r"(?i)WHEREAS,?\s*'?|;\s*(?:and\b)?\s*|NOW,?\s+THEREFORE,?\s*", text[:at])), default=0)
    lo = max(lo, at - limit)
    m = re.search(r"(?i);|\bWHEREAS\b|\bNOW,?\s*THEREFORE\b", text[at:])
    hi = min(at + (m.start() if m else limit), at + limit)
    return text[lo:hi].strip(" ,")


# ---------------------------------------------------------------- the contract's term

_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
_MONTH = "|".join(r"\s?".join(m) for m in _MONTHS)


def _date_rx(n: str) -> str:
    """'December 31, 2017' with the scan's stray spaces ('December 3 1, 2017', 'J anuary I, 2018')."""
    return rf"(?P<{n}m>{_MONTH})\s*(?P<{n}d>\d\s?\d|\d|[Il])\s*,?\s*(?P<{n}y>2\s?0\s?\d\s?\d)(?!\d)"


_SPAN = re.compile(rf"(?i){_date_rx('a')}\s*,?\s*\(?(?:through|thru|to|until|-|\u2013)\s*(?:and\s+including\s+)?{_date_rx('b')}")
_TWELVE_MONTHS = re.compile(r"(?i)(?:(?:twelve|1\s?2)\s*(?:\(\s*[1I]\s?2\s*\)\s*)?months?|one\s*(?:\(1\)\s*)?-?\s*year)\S{0,2}\s+"
                            r"(?:from|after)\s+the\s+(?:award\s+date|date\s+of\s+(?:the\s+)?(?:contract\s+)?award)")
_LASTS_UNTIL = re.compile(rf"(?i)\b(?:until|through|expir\w+(?:\s+on)?|terminat\w+(?:\s+on)?)\s+{_date_rx('b')}")
_FOR_THE_YEAR = re.compile(r"(?i)\bfor\s+the\s+(?:calendar\s+)?year\s+(?P<y>20\d\d)\b")
_TERM_WORDS = re.compile(r"(?i)\bterms?\b|\bte\wms?\s+of\s+this\b|\bperiod\b|\bbeginning\b|\bcontract\s+year\b|\bone-?\s?year\b|\bmonths\b")
_TERM_START = re.compile(r"(?i)\b(?:the\s+)?(?:anticipated\s+)?(?:continued\s+)?te\wms?\s+of\b|\bfor\s+(?:the|a|an)\s+(?:additional\s+)?(?:one-?\s?year\s+)?"
                         r"(?:period|term)\b|\bone-?\s?year\s+(?:contract|period)\b|\bcontract\s+(?:year|term|time)\b|\bfor\s+(?:one|twelve|six|seven)\b")
# a purchase through the county cooperative prints the cooperative's own contract period
_COOPERATIVE = re.compile(r"(?i)co-?\s?op\b|cooperative")


def _as_date(m: re.Match, n: str) -> dt.date | None:
    day = re.sub(r"\s", "", m[n + "d"])
    try:
        return dt.date(int(re.sub(r"\s", "", m[n + "y"])), _MONTHS.index(re.sub(r"\s", "", m[n + "m"]).lower()) + 1,
                       1 if day in ("I", "l") else int(day))
    except ValueError:
        return None


def printed_term(words: str, awarded: str | None = None) -> tuple[dt.date | None, dt.date, str] | None:
    """(first day, last day, the words) of the contract's term as a resolution prints it; the latest term when it names
    several (an extension). ``awarded``: the award's date, for a term of '12 months from the date of contract award'."""
    best: tuple[dt.date | None, dt.date, str] | None = None
    for m in _SPAN.finditer(words):
        before = words[max(0, m.start() - 130):m.start()]
        first, last = _as_date(m, "a"), _as_date(m, "b")
        if not last or not first or first >= last or not _TERM_WORDS.search(before) or _COOPERATIVE.search(words[max(0, m.start() - 420):m.start()]):
            continue
        if best is None or last > best[1]:
            opens = [x.start() for x in _TERM_START.finditer(before)]
            tail = re.match(r"\s*,?\s*(?:and|which)\s+may\s+be\s+extended\s+as\s+approved\s+by\s+this\s+governing\s+body", words[m.end():])
            best = first, last, words[m.start() - (len(before) - opens[-1] if opens else 0):m.end() + (tail.end() if tail else 0)]
    if best:
        return best
    m = _TWELVE_MONTHS.search(words)
    if m and awarded:
        first = dt.date.fromisoformat(awarded)
        last = first.replace(year=first.year + 1, day=min(first.day, 28) if first.month == 2 else first.day) - dt.timedelta(days=1)
        return first, last, _clause(words, m.start(), 260)
    for rx in (_LASTS_UNTIL, _FOR_THE_YEAR):
        for m in rx.finditer(words):
            if not _COOPERATIVE.search(words[max(0, m.start() - 420):m.start()]):
                last = _as_date(m, "b") if rx is _LASTS_UNTIL else dt.date(int(m["y"]), 12, 31)
                if last:
                    lead = re.split(r"(?i);|\bWHEREAS\b,?", words[max(0, m.start() - 160):m.start()])[-1]
                    return None, last, (lead + words[m.start():m.end()]).strip(" ,")
    return None


# ---------------------------------------------------------------- what the change was for

# In the resolution's words, the fullest statement first: the need the 20 percent rule asks for, services that ran
# over, further work of a named kind.
_NEEDED_FOR = tuple(re.compile(p, re.I) for p in (
    r"said\s+change\s+orders?\s+(?:is|are)\s+required\s",
    r"\bgiven\s+the\s+significant\s|\bdamage\s+done\b|\bdue\s+to\s+(?!the\s+fact|be\b)",
    r"\bsuch\s+services\s+(?:have|will)\s+exceed",
    r"\bthere\s+(?:was|were)\s+additional\s",
    r"change\s+order\s+(?:no\.?|#)?\s*[\dIl|]+\s+(?:in\s+the\s+amount\s+of\s+\S+\s+)?is\s+(?:needed|required)\s",
    r"\bas\s+a\s+result\s+of\s|\bto\s+account\s+for\s+changes\b|\bincrease\s+in\s+the\s+amount\s+of\s+work\b"
    r"|\bneed\s+for\s+additional\s|\bstaff\s+completed\b|\bbased\s+on\s+(?!the\s+foregoing)",
    r"change\s+order(?![^;]{0,40}\bpreviously\b)[^;]{0,170}?\bfor\s+additional\s"))
# else the item it names: 'CHANGE ORDER # 1 Emergency removal of contaminated soil $12,387.50'
_CHANGE_ITEM = re.compile(r"(?i:change\s+orders?\s*(?:no\.?|#|n)?\s*[\dIl|]+[A-Z]?)\s*[:.,-]?\s*"
                   r"(?!(?i:has|is|was|in|to|as|be|on|and|dated|the|attached|through)\b)(?:[A-Z(][A-Za-z]{3,}|\d[\d,]*\s+SF\b).{0,320}?"
                   r"(?=\s*(?:;|(?i:\bthe\s+money\b|\band\s+has\s+been\s+certified|\bWHEREAS\b|\bNOW\b)|$))")


def stated_reason(words: str) -> str | None:
    """What a change order was needed or made for, in the resolution's own words; None when it does not say."""
    for rx in _NEEDED_FOR:
        m = rx.search(words)
        if m:
            return _clause(words, m.end())
    m = _CHANGE_ITEM.search(words)
    return m.group(0).strip(" ,") if m else None


# ---------------------------------------------------------------- contractors

# firms that changed name or are spelt several ways: a key, the words that name the firm in all of them, and the
# name to print when the papers give it only in a form that cannot be cut out
_FAMILIES = (
    ("INGLESINO", r"[il1]n?ng?les[il1]no|lnglesino", "Inglesino, Webster, Wyciskala & Taylor, LLC"),
    ("PIRO ZINNA", r"\bpiro\b", "Piro, Zinna, Cifelli, Paris & Genitempo"), ("SCARINCI", r"scarinci|scarini", "Scarinci & Hollenbeck"),
    ("ANGELO CIFELLI", r"angelo\s+cifelli", "Angelo Cifelli, Jr., Esq."), ("CIFELLI & SON", r"cifelli\s*(?:&|and)\s*son", "Cifelli & Son General Contracting, Inc."),
    ("VIRIDIAN", r"v[ie]r[il]d[il]an", "Viridian Environmental Consultants"), ("O'TOOLE SCRIVO", r"o'?\s?toole", "O'Toole Scrivo, LLC"),
    ("MILLENNIUM", r"millenn?ium\s+strat", "Millennium Strategies, LLC"), ("AJM", r"\ba\.?\s?j\.?\s?m\b", "AJM Contractors, Inc."),
    ("D&L PAVING", r"\bd\s?&\s?l\b", "D&L Paving Contractors, Inc."), ("DLS", r"\bd\.?\s?l\.?\s?-?s\b", "DLS Contracting, Inc."),
    ("TOPOLOGY", r"topology", "Topology, LLC"), ("TILCON", r"tilcon", "Tilcon New York, Inc."), ("ROTONDI", r"rotondi", "S. Rotondi & Sons, Inc."),
    ("ADVANCED MECHANICAL", r"advanced\s+mech", "Advanced Mechanical Corp."), ("SAL ELECTRIC", r"sal\s+electric", "Sal Electric Co., Inc."),
    ("DUJETS", r"dujet", "Dujets Tree Experts, Inc."), ("DOWNES", r"downes", "Downes Tree Service Co., Inc."), ("NEGLIA", r"neglia", "Neglia Engineering"),
    ("DMR", r"\bdmr\b", "DMR Architects"), ("BANKER GROUP", r"banker\s+group", "The Banker Group, LLC"), ("SCHWARTZ", r"schwartz", "Sam Schwartz Consulting"),
    ("CME", r"\bcme\b", "CME Associates"), ("INTEGRITY RECYCLING", r"integrity\s+recyc", "Integrity Recycling and Waste Solutions, Inc."),
    ("PREMIER SECURITY", r"premier\s+security|security/electronics", "Premier Security/Electronics"),
    ("LIGHTPATH", r"light\s?path", "Cablevision Lightpath, Inc."), ("SMITH SONDY", r"smith\s+sond?[yr]|smith\s+sandy", "Smith Sondy"),
    ("STANZIALE", r"stanziale", "Stanziale Construction, LLC"), ("ZENITH", r"zenith", "Zenith Construction Services"),
    ("DASSA HAINES", r"dassa", "Dassa Haines Architectural Group, LLC"), ("ANTONELLI", r"antonelli", "Antonelli Kantor Rivera"),
    ("CROSSROADS", r"cross\s?roads", "Crossroads Pavement Maintenance, LLC"), ("GRANADA", r"granada", "Granada Construction Corp."),
    ("WAYNE DEFEO", r"defeo", "Wayne DeFeo (DeFeo Associates)"), ("SHADE TREE DEPARTMENT", r"linson|shade\s+tree\s+department", "The Shade Tree Department, LLC"),
    ("MAGIC TOUCH", r"magic\s+touch", "Magic Touch Construction Co., Inc."), ("CAP SERVICES", r"\bcap\s+services", "CAP Services, Inc."),
    ("KEYSTONE SPORTS", r"keystone\s+sports", "Keystone Sports Construction"), ("L/B WATER", r"L\s?[/I]\s?B\s+Water\s+Service", "L/B Water Service, Inc."),
    ("DM FERNANDES", r"[DO]M\s+Fernandes", "DM Fernandes"), ("MARINA PERNA", r"marina\s+c\.?\s+perna", "Marina C. Perna"),
    ("RICCI", r"\bricci\b", "Ricci Planning"), ("ARCHER & GREINER", r"archer\s*&\s*greiner", "Archer & Greiner, P.C."))


def family(name: str) -> str:
    """One key per firm under its successive names and spellings ('INGLESINO'), else its first two words."""
    for key, pat, _ in _FAMILIES:
        if re.search(pat, name, re.I):
            return key
    words = re.findall(r"[A-Z0-9&']+", re.sub(r"(?i)\b(?:the|inc|llc|corp|co|company|p\.?c)\b\.?", "", name).upper())
    return " ".join(words[:3])


_KNOWN = re.compile("(?i)" + "|".join(f"(?:{pat})" for _, pat, _ in _FAMILIES))
_COMPANY = re.compile(r"(?i)\b(?:inc|llc|l\.l\.c|corp|corporation|co|company|p\.c|esq|associates|p\.p|&\s+sons?|and\s+sons?|group|partnership|"
                      r"contractors?|construction|architects|tree\s+experts|technologies|industries)\b")
_WITH = re.compile(
    r"(?i)(?:contract|agreement)s?\s+(?:previously\s+made\s+by\s+the\s+Township\s+of\s+Nutley\s+)?with\s+(?:the\s+)?(.{4,90}?)"
    r"(?=,?\s*(?:P\.?\s?O\.?\s*Box|\b\d+\s?[A-Z]?\w*\s|\blocated|\bfor\b|\bto\s+(?:provide|act)|\bof\s?\d|\bin\s+(?:the|connection)|\bas\b|\("
    r"|\bvia\b|\bon\b|\bat\s+an?\b|;|\.\s(?!\d)|,\s*\d|,?\s+and\s+is\s+hereby))")
_AWARDED = re.compile(
    r"(?i)WHEREAS[,'.]?\s*(?:the\s+)?(?:law\s+firm\s*of\s*)?(.{4,90}?),?\s+(?:P\.?\s?O\.?\s*Box|\d+[A-Z]?\s)[^;]{0,140}?(?:has|have|was)\s+(?:been\s+)?(?:awarded|the\s+low)")
_AWARDED_TO = re.compile(r"(?i)\bawarded\s+(?:(?:a\s+)?(?:bid|contract)\s+to\s+)?([A-Z].{4,70}?),?\s+(?:P\.?\s?O\.?\s*Box|\d+[A-Z]?\s)")


def contractor(text: str, agenda: str) -> str:
    """The firm: as the clerk's agenda line names it (the agenda is typed, the forms are scans), else as the
    resolution does. Parts of the agenda line that describe the work are passed over."""
    named: list[str] = []
    parts = [p.strip(" .:-–") for p in re.split(r"\s*(?<!\bL)/(?!\s*Electronics)\s*", flat(agenda)) if p.strip()]
    for p in parts:
        tail = p
        if CHANGE_ORDER.search(p):
            tail = re.sub(rf"(?i)^.*?{_CO}\s*(?:\(s\))?\s*(?:N\s?o\.?'?s?|#'?s?|number)?\s*[#:.]?\s*[\d\-–& ]*\s*", "", p)
            tail = re.sub(r"(?i)^(?:has\s+been\s+|is\s+)?authorized\s+for\s+", "", tail)
        tail = re.sub(r"(?i)^.*?\b(?:contract\s+)?with\s+(?=[A-Z])", "", tail)
        tail = re.sub(r"(?i)^(?:for|to)\s+(?:the\s+)?", "", tail).strip(" ,.-\"")
        named.append(_clean_firm(tail))
    from_text = []
    for pat in (_WITH, _AWARDED, _AWARDED_TO):
        m = pat.search(text)
        if m:
            from_text.append(_clean_firm(m.group(1)))
    for group in (named, from_text):                                      # a firm known by name, wherever it is printed
        for v in group:
            if _KNOWN.search(v) and not re.match(r"(?i)professional|legal\s+(?:counsel|services)", v):
                return _display(v)
    for v in named:
        if _COMPANY.search(v) and not re.match(r"(?i)(?:a|an|in|the\s+amount|decrease|increase|bids?)\b", v):
            return v
    if from_text:
        return from_text[0]
    for key, pat, display in _FAMILIES:
        if re.search(pat, text[:700] + " " + agenda, re.I):
            return display
    return ""


def _display(name: str) -> str:
    """The printed name, or the firm's usual one where the papers print a person or a cut name instead."""
    usual = {key: display for key, _, display in _FAMILIES}
    key = family(name)
    return usual[key] if key in ("SHADE TREE DEPARTMENT", "MARINA PERNA", "DM FERNANDES", "PREMIER SECURITY") else name


def _clean_firm(name: str) -> str:
    v = re.sub(r"(?i)^(?:the\s+)?law\s+firm\s*of\s*|^1n\s+(?=CAP)", "", flat(name))
    v = re.split(r"(?i),?\s+(?:P\.?\s?O\.?\s*Box|located|\d{1,5}\s?[A-Z]?\s+[A-Z(]|\d{1,5}\s+\d|\d{1,3}-\d+\s|for\b|in\s+the\s+amount|to\s+(?:provide|reflect|act)|contract\s+for|is\s+a|"
                 r"and\s+is\s+hereby|township\s+forester|legal\s+services|attorneys\s+at\s+law|of\s+the\s+law\s+firm)|\s+of\s?\d", v)[0]
    v = re.split(r"\s*(?:\(|-\s*\$|\$|\")", v)[0]
    v = re.split(r"(?i),?\s+d$|,?\s+d\s*/\s*b\s*/\s*a\b", v)[0]
    v = re.sub(r"(?i),\s*L$", ", LLC", v)                                             # the agenda's 'L.L.C.' cut at its first dot
    v = re.sub(r"^(.{6,40}), \1$", r"\1", v)                                          # 'Advanced Mechanical Corp, Advanced Mechanical Corp'
    v = re.sub(r"\s+(?:G|Contract)$|^Morris\s+County\s+Co-?\s?op\s*-\s*", "", v)
    v = re.sub(r"(?i)^[l1](?=nglesino)", "I", v)
    return v.strip(" ,.;:-–'\"")[:90]


# ---------------------------------------------------------------- the contract behind a change order

_NOT_TO_EXCEED = re.compile(
    r"(?i)(?:(?:will|shall|is|sum|amount|total|price|contract|services|jurisdiction)\b[^$;]{0,40}?\bnot\s+(?:to\s+)?exceed|not\s+to\s+exceed|will\s+not\s+exceed|shall\s+not\s+exceed)"
    r"\s*(?:amount\s+of|the\s+sum\s+of|of)?\s*(?=\(?\s*\$)")
_BID_TOTAL = re.compile(r"(?i)(?:for\s+a\s+)?total\s+(?:bid(?:\s+(?:amount|price))?|contract\s+(?:amount|price))\s*(?:of|in\s+the\s+amount\s+of|is)?\s*(?=\$)")
_LOW_BID = re.compile(r"(?i)low(?:est)?\s+(?:responsible\s+)?(?:qualified\s+)?bidder\s*(?:at|with\s+a\s+(?:total\s+)?(?:bid|price)\s+(?:price\s+)?of|:)?\s*:?\s*(?=\$)")
_QUOTED = re.compile(r"(?i)(?:quote|proposal|bid|contract)\s+(?:price\s+)?(?:in\s+the\s+)?amount\s*(?:of|is)?\s*(?=\$)")


def award_price(words: str) -> float | None:
    """The price an award resolution's own words print: its 'not to exceed' figure, else the total bid, else the low
    bid. A limit that covers one of several accounts only is not the price ('from 2-01-508-200 ... not to exceed
    $40,000 and Capital Ordinance 3455A in the amount of $50,000.00'); then nothing is returned."""
    t = _ocr_money(words)
    for pat in (_NOT_TO_EXCEED, _BID_TOTAL, _LOW_BID, _QUOTED):
        got: dict[float, int] = {}
        for m in pat.finditer(t):
            f = MONEY.match(t, m.end())
            if not f:
                continue
            if re.search(r"(?i)cost\s+of\s+a\s+contract\s+does\s*$|does\s+not\s+exceed\s*$", t[:f.start()][-60:]):
                continue
            if pat is _NOT_TO_EXCEED and re.match(r"(?i)\s*(?:,?\s*(?:and|&)\s+(?:\w+\s+){0,3}(?:Ordinance|Account)|\s*from\s+Account)", t[f.end():f.end() + 60]):
                return None
            got[amount(f)] = got.get(amount(f), 0) + 1
        if got:
            return max(got, key=lambda v: (got[v], v))
    return None


_PRO_FIRMS = frozenset((
    "INGLESINO", "PIRO ZINNA", "SCARINCI", "ANGELO CIFELLI", "VIRIDIAN", "O'TOOLE SCRIVO", "MILLENNIUM", "TOPOLOGY", "NEGLIA", "DMR",
    "BANKER GROUP", "SCHWARTZ", "CME", "DASSA HAINES", "ANTONELLI", "WAYNE DEFEO", "MARINA PERNA", "RICCI", "ARCHER & GREINER"))
_PRO_WORDS = re.compile(
    r"(?i)professional\s+services?\s+(?:contract|agreement)|specialized\s+(?:and\s+)?professional|(?:as\s+a|as)\s+[\"“]?professional\s+service|"
    r"professional\s+(?:planning|planner|engineering|architectural|appraisal|legal|real\s+estate)|\blaw\s+(?:firm|offices?)\b|"
    r"special\s+(?:tax\s+)?counsel|services\s+of\s+an?\s+attorney|labor\s+counsel|licensed\s+(?:traffic\s+)?engineer|consulting\s+services|"
    r"re-?examination\s+of\s+the\s+master\s+plan|revaluation\s+services")


def is_professional(firm: str, *papers: str) -> bool:
    """Whether the contract is for professional or consulting services: a firm known for them, or the words the change
    order or the award uses for the work (not a road contract 'recommended' by the Township's engineer)."""
    return family(firm) in _PRO_FIRMS or any(_PRO_WORDS.search(p) for p in papers if p)


_PROJECT = re.compile(
    r"(?i)(?:for\s+(?:a|the)\s+project\s+known\s+as|for\s+the\s+Project\s+known\s+as|bids\s+for\s+(?:the\s+)?)\s*[\"“]?\s*(.{6,110}?)[\"”]?\s*"
    r"(?=,|;|\bfor\s+(?:an?\s+)?(?:original|the\s+(?:original\s+)?contract|a\s+total)|\bwere\s+received|\b(?:is|are|and\s+is)\s+hereby|\ban\s+original|\bwere\b)")
_SERVICE = re.compile(
    r"(?i)(?:for|to\s+provide|with\s+regard\s+to|concerning|as)\s+((?:the\s+|a\s+|an\s+)?[A-Z\"“]?[^;$]{6,120}?)"
    r"(?=;|,?\s+and\s+WHEREAS|,?\s+WHEREAS|\s+for\s+an?\s+(?:original|amount)|\s+(?:via|through|authorized|pursuant|in\s+the\s+amount)\b|\s+not\s+to\s+exceed|,\s+on\s+)")


def purpose(text: str, agenda: str, firm: str) -> str:
    """What the contract is for, in the papers' words: the agenda line without the firm, address and money, else the
    resolution's 'project known as ...' or 'for ...'."""
    agenda = re.split(r"\s*MEETING\s+OPEN(?:ED)?\s+TO\s+THE\s+PUBLIC", flat(agenda))[0]          # the heading after the last item
    parts = [p.strip(" .:-–\"“”,") for p in re.split(r"\s*(?<!\bL)/(?!\s*Electronics)\s*", agenda) if p.strip()]
    kept = []
    for p in parts:
        q = re.sub(rf"(?i)^(?:authorize\s+)?(?:to\s+award\s+)?{_CO}\s*(?:\(s\))?\s*(?:N\s?o\.?'?s?|#'?s?|number)?\s*[#:.]?\s*[\d\-–& ]*\s*", "", p)
        q = re.split(r"(?i)\s*(?:-|\bfor\s+a)?\s*(?:total|decrease|increase|reduction|amount|not\s+to\s+exceed|in\s+the\s+amount)\b[^$]*\$|\$", q)[0].strip(" .:-–\"“”,()#")
        if len(q) < 6 or family(q) == family(firm) and _KNOWN.search(q) or firm and firm.lower()[:14] in q.lower() and len(q) < len(firm) + 70:
            m = re.search(r"(?i)\b(?:for|to\s+provide)\s+(.{8,120})$", q) if len(q) > len(firm) + 12 else None
            if m:
                kept.append(m.group(1))
            continue
        if re.match(r"(?i)^(?:P\.?\s?O\.?\s*Box|\d{1,5}\s+[A-Z]|authorize|inc\b|total|increase|decrease|(?:has|have)\s+been|is\s+authorized|from\s+grant)", q):
            continue
        kept.append(re.sub(r"(?i)^(?:for|to\s+provide)\s+(?:the\s+)?", "", q))
    if kept:
        return max(kept, key=lambda v: min(len(v), 60))[:160]
    for pat in (_PROJECT, _SERVICE):
        m = pat.search(text)
        if m:
            return m.group(1).strip(" ,.\"“”")[:160]
    return ""


_POOR = re.compile(r"(?i)^(?:been\s+awarded|entered\s+into|authori[sz]|approve|change\s+order|the\s+lowest|awarded?\b|reduction\s+in|(?:money|funds)\s+avail"
                   r"|a\s+legal|an?\s+\w{0,3}$|via\b|total\b)")


def good_purpose(v: str | None, firm: str) -> bool:
    """Words that say what the work is, not the firm's name and address or the act of awarding."""
    return bool(v) and len(v) > 5 and not _POOR.match(v) and firm[:12].lower() not in v.lower()


# ---------------------------------------------------------------- building the tables

_LIST_WORDS = re.compile(r"(?i)list\s+of\s+change\s+orders|originally\s+awarded\s+contract\s+price\s+to\s+be\s+exceeded")
_RESCINDS = re.compile(r"(?i)\brescind")


def _about_change(words: str) -> bool:
    """A resolution that approves a change order, not one that only mentions them (a budget with the yearly list)."""
    if _LIST_WORDS.search(words):
        return False
    at = _RESOLVED.search(words)
    clause = words[at.start():] if at else words
    return bool(CHANGE_ORDER.search(clause) or re.search(rf"(?i)following\s+{_CO}|{_CO}\s+(?:pursuant|in\s+the\s+amount)", words))


def _num(v: str) -> float | None:
    return float(v) if v not in (None, "") else None


def _res_key(mid: str) -> tuple[int, int]:
    n, y = re.match(r"RES (\d+)[A-Z]?-(\d+)", mid).groups()
    return int(y), int(n)


def _page_of_quote(conn: sqlite3.Connection, src: str, first: int, quote: str) -> int:
    """The page the quoted words are printed on: resolutions often run over to a second page."""
    probe = flat(quote)
    for size in (len(probe), 60, 30):
        for page, text in conn.execute(
                "SELECT page_number, text FROM pages WHERE source_file=? AND page_number BETWEEN ? AND ? ORDER BY page_number",
                (src, first, first + 4)):
            if probe[:size] and probe[:size] in flat(text):
                return page
    return first


def read_lists(path: Path = LISTS_CSV) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for k in ("list_year", "page_number", "row_no"):
            r[k] = int(r[k])
        for k in ("change_amount", "original_amount", "earlier_orders", "adjusted_total", "percent_printed"):
            r[k] = _num(r[k])
        for k in ("contractor", "project", "order_no", "measure_id", "award_measure"):
            r[k] = r[k] or None
    return rows


# the layout used since the 2025 budget: 'Inglesino Taylor No. 1 / Reso No. 35-25 2.4.2025 Contract No. 10-2024 /
# Reso No. 264-23 / 11.9.2023 15000 30000'
_LIST_ROW = re.compile(
    r"(?im)^(?P<firm>.{3,80}?)\s*No\.?\s*(?P<no>\d{1,2})\s*/\s*Reso\.?\s*(?:No\.?)?\s*(?P<res>\d{1,3}-\d{2})\s+(?P<day>\d{1,2}[./]\d{1,2}[./]\d{2,4})"
    r"(?:\s+Contract\s+No\.?\s*(?P<contract>[\w-]+)\s*/\s*Reso\.?\s*(?:No\.?)?\s*(?P<award>\d{1,3}-\d{2})\s*/\s*[\d./]+)?"
    r"(?:\s+\$?(?P<orig>[\d,]+(?:\.\d\d)?)\s+\$?(?P<adj>[\d,]+(?:\.\d\d)?))?")
FORM_WORDS = ("%change orders which caused%", "%List of Change Orders Approved%", "%originally awarded contract price to be exceeded%")


def parse_list_page(text: str) -> list[dict]:
    out = []
    for m in _LIST_ROW.finditer(text):
        def res(v: str | None) -> str | None:
            return f"RES {int(v.split('-')[0])}-{v.split('-')[1]}" if v else None
        out.append({"contractor": m["firm"].strip(), "project": None, "order_no": m["no"], "measure_id": res(m["res"]), "change_amount": None,
                    "original_amount": _num((m["orig"] or "").replace(",", "")), "earlier_orders": None,
                    "adjusted_total": _num((m["adj"] or "").replace(",", "")), "percent_printed": None, "award_measure": res(m["award"])})
    return out


def _lists(conn: sqlite3.Connection) -> tuple[list[dict], list[dict]]:
    """(rows, pages): the copied yearly lists, plus any later budget's page read by the program."""
    rows = read_lists()
    with LIST_PAGES_CSV.open(newline="", encoding="utf-8") as fh:
        known = {(r["source_file"], int(r["page_number"])): r for r in csv.DictReader(fh)}
    pages = []
    listed = {(r["source_file"], r["page_number"]) for r in rows}
    seen: set[tuple[int, str]] = {(r["list_year"], r["measure_id"]) for r in rows if r["measure_id"]}
    for src, page, text in conn.execute(
            "SELECT source_file, page_number, text FROM pages WHERE " + " OR ".join(["text LIKE ?"] * len(FORM_WORDS)) +
            " ORDER BY source_file, page_number", FORM_WORDS).fetchall():
        k = known.get((src, page))
        if k:
            year, state, box = int(k["list_year"]), k["state"], k["box"] or None
        else:                                          # a budget filed after the table was copied
            y = re.search(r"(?i)year\s+ending:?\s*(?:december\s*31,?)?\s*(20\d\d)", flat(text)) or re.search(r"(20\d\d)", src)
            year = int(y.group(1)) - (0 if y.re.pattern.startswith("(?i)") else 1) if y else None
            got = parse_list_page(text)
            fresh = [r for r in got if (year, r["measure_id"]) not in seen]
            for n, r in enumerate(fresh, 1):
                seen.add((year, r["measure_id"]))
                rows.append({**r, "list_year": year, "source_file": src, "page_number": page, "row_no": n, "read_from": "text"})
            state = "lists change orders" if got else "no row read by the program"
            box = None
        n_rows = sum(r["source_file"] == src and r["page_number"] == page for r in rows)
        pages.append({"list_year": year, "source_file": src, "page_number": page, "rows_listed": n_rows, "state": state, "box": box,
                      "copied": (src, page) in listed})
    return rows, pages


def read_contracts(path: Path = AWARDS_CSV) -> dict[str, list[dict]]:
    """What a change order's own paper leaves out, looked up by hand and cited: the resolution that awarded the
    contract and its price, a figure to correct, the purpose in the award's words. One change order may cover two
    contracts (RES 128-18): one row each, with the ``part`` that falls on it."""
    out: dict[str, list[dict]] = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            for k in ("part", "original_amount", "earlier_orders"):
                r[k] = _num(r[k])
            r["quote_page"] = int(r["quote_page"]) if r["quote_page"] else None
            out[r["measure_id"]].append(r)
    return out


def _spoken_quote(conn: sqlite3.Connection, src: str, page: int, change: float | None) -> str:
    """The sentence in the minutes where a change order was read aloud (used when its resolution is not online)."""
    t = flat(conn.execute("SELECT text FROM pages WHERE source_file=? AND page_number=?", (src, page)).fetchone()[0])
    marks = [m.start() for m in CHANGE_ORDER.finditer(t)]
    named = [m.start() for m in MONEY.finditer(t) if change is not None and _key(amount(m)) == _key(change)]
    at = next((x for x in marks for y in named if 0 < y - x < 160), marks[0] if marks else 0)
    lo = max((m.end() for m in re.finditer(r"(?i)\bWHEREAS,?\s*|;\s*|\b[A-Z]+:\s|\.\s+(?=[A-Z])", t[:at])), default=0)
    end = re.search(r"\.(?=\s+[A-Z])|;", t[at:])
    return t[lo:min(at + (end.end() if end else 420), at + 420)].strip(" ,")


def _numbers(order_no: str | None) -> set[int]:
    """'14-17' -> {14, 15, 16, 17}"""
    n = [int(x) for x in re.findall(r"\d+", order_no or "")]
    return set(range(n[0], n[-1] + 1)) if n else set()


def _award_index(texts: dict[str, list[ResolutionText]]) -> dict[float, list[tuple[str, str, ResolutionText]]]:
    """Printed price -> the award resolutions that print it, to find the award behind a change order that names only
    the firm and the original price."""
    out: dict[float, list[tuple[str, str, ResolutionText]]] = defaultdict(list)
    for mid, ts in texts.items():
        for t in ts[:1]:
            words = operative_words(t.text)
            if re.search(r"(?i)\b(?:award|contract)", words) and not CHANGE_ORDER.search(words):
                for v in {_key(amount(m)) for m in MONEY.finditer(_ocr_money(words))}:
                    if v >= 1000:
                        out[v].append((mid, words, t))
    return out


def change_order_rows(conn: sqlite3.Connection, texts: dict[str, list[ResolutionText]], lists: list[dict]) -> list[dict]:
    """One row per change order: its own figures, the contract behind it and the running total."""
    agenda: dict[str, list[sqlite3.Row]] = defaultdict(list)
    for r in conn.execute("SELECT measure_id, meeting_date, source_file, page_number, description FROM agenda_items "
                          "WHERE item_type='resolution' ORDER BY meeting_date, source_file"):
        agenda[r["measure_id"]].append(r)
    voted = dict(conn.execute("SELECT measure_id, MIN(meeting_date) FROM votes WHERE measure_id LIKE 'RES %' GROUP BY measure_id").fetchall())
    by_list = {r["measure_id"]: r for r in lists if r["measure_id"]}
    hand = read_contracts()
    rows: dict[str, dict] = {}
    words_of: dict[str, str] = {}
    cited_by: dict[str, list[str]] = {}
    for mid in sorted({m for m, ts in texts.items() if any(CHANGE_ORDER.search(flat(t.text)) for t in ts)}
                      | {m for m, ls in agenda.items() if any(CHANGE_ORDER.search(flat(x["description"])) for x in ls)}, key=_res_key):
        lines = [x for x in agenda.get(mid, []) if CHANGE_ORDER.search(flat(x["description"]))]
        own = [t for t in texts.get(mid, []) if _about_change(operative_words(t.text))]
        if not own and (texts.get(mid) or not lines):
            continue                                                    # its text is online and approves no change order
        line = flat(lines[-1]["description"]) if lines else ""
        day = voted.get(mid) or (own[0].meeting_date if own else lines[0]["meeting_date"])
        got, src = best_parse(own, line, day)
        words = operative_words(src.text) if src else ""
        if _RESCINDS.search(words) or _RESCINDS.search(line):
            for c in got.cited:
                if c in rows and c != mid:
                    rows[c]["replaced_by"] = mid
            if not re.search(rf"(?i){_CO}[^;]{{0,200}}(?:has\s+been|is)\s+(?:hereby\s+)?(?:authorized|approved)", words):
                continue                                                # it only rescinds (RES 117-13)
        printed = agenda_change(line) if line else None
        change, basis = got.change, "resolution"
        if change is None and printed is not None and not src:
            change, basis = printed, "agenda"
        elif change is not None and printed is not None and _key(printed) == _key(change):
            basis = "resolution and agenda"
        link = (hand.get(mid) or [{}])[0]
        if src:
            quote, where, page = got.quote or words[:300], src.source_file, src.page_number
            page = _page_of_quote(conn, where, page, quote)
        elif link.get("quote_file"):
            where, page = link["quote_file"], link["quote_page"]
            quote = _spoken_quote(conn, where, page, change)
        else:
            quote, where, page = line, lines[-1]["source_file"], lines[-1]["page_number"]
        firm = contractor(words, line)
        listed = by_list.get(mid) or {}
        words_of[mid], cited_by[mid] = words, got.cited
        rows[mid] = {
            "measure_id": mid, "meeting_date": day, "contractor": firm,
            "contractor_family": family(firm + (" piro" if re.search(r"(?i)\bpiro\b", words[:700]) else "")),
            "purpose": link.get("purpose") or purpose(words, line, firm), "professional": 0, "order_no": got.order_no, "change_amount": change,
            "amount_basis": basis,
            "agenda_amount": printed if src and printed is not None and change is not None and _key(printed) != _key(change) else None,
            "award_measure": None, "award_basis": None, "award_source": None, "original_amount": got.original,
            "original_basis": None if got.original is None else "new total less the change" if got.derived else "resolution",
            "earlier_orders": got.earlier, "earlier_basis": "resolution" if got.earlier is not None else None, "new_total": None,
            "printed_total": got.total, "percent_this_order": None, "percent_of_original": None, "list_year": listed.get("list_year"),
            "list_original": None, "after_term": got.after_term, "reason": stated_reason(words),
            "term_ends": None, "term_words": None,
            "replaced_by": link.get("replaced_by") or None,
            "approval": "voted" if mid in voted else "resolution online, no vote read" if src else "agenda only",
            "note": link.get("note") or None, "quote": quote, "source_file": where, "page_number": page}
    ordered = sorted(rows.values(), key=lambda r: (r["meeting_date"], _res_key(r["measure_id"])))

    # the award behind each order and the original price
    prices = _award_index(texts)
    known: dict[str, float] = {}
    for r in ordered:
        mid, listed, links = r["measure_id"], by_list.get(r["measure_id"]) or {}, hand.get(r["measure_id"]) or []
        link = links[0] if links else {}
        cited = [c for c in cited_by[mid] if c not in rows and c != mid and _res_key(c) < _res_key(mid)]
        if link.get("award_measure") or link.get("original_amount"):
            r["award_measure"], r["award_basis"], r["award_source"] = link["award_measure"] or None, "matched by hand", link["why"] or None
        elif cited:
            r["award_measure"], r["award_basis"] = cited[0], "cited"
        elif listed.get("award_measure"):
            r["award_measure"], r["award_basis"] = listed["award_measure"], "yearly list"
        elif r["original_amount"] and r["original_basis"] == "resolution":
            same = {m: t for m, w, t in prices.get(_key(r["original_amount"]), [])
                    if _res_key(m) < _res_key(mid) and _res_key(m)[0] >= _res_key(mid)[0] - 4 and _names(r["contractor_family"], w)}
            if len(same) == 1:
                r["award_measure"], r["award_basis"] = next(iter(same)), "same firm and price"
        award = (texts.get(r["award_measure"] or "") or [None])[0]
        price = None
        if award:
            price = award_price(operative_words(award.text))
            r["award_source"] = r["award_source"] or f"{award.source_file} p.{award.page_number}"
        # the term in the award's words, or in this resolution's when it says the contract was extended
        terms = [t for t in (printed_term(operative_words(award.text), award.meeting_date) if award else None,
                             printed_term(words_of[mid]) if re.search(r"(?i)extend|contract\s+(?:year|term)", words_of[mid]) else None) if t]
        if terms:
            _, last, r["term_words"] = max(terms, key=lambda t: t[1])
            r["term_ends"] = last.isoformat()
        if link.get("original_amount"):
            r["original_amount"], r["original_basis"] = link["original_amount"], "award papers"
        elif r["original_amount"] is None and price is not None:
            r["original_amount"], r["original_basis"] = price, "award papers"
        elif r["original_amount"] is None and listed.get("original_amount"):
            r["original_amount"], r["original_basis"] = listed["original_amount"], "yearly list"
        if r["award_measure"] and r["original_amount"] is not None:
            known.setdefault(r["award_measure"], r["original_amount"])
    for r in ordered:
        if r["original_amount"] is None and r["award_measure"] in known:
            r["original_amount"], r["original_basis"] = known[r["award_measure"]], "another change order"
        listed = by_list.get(r["measure_id"]) or {}
        if listed.get("original_amount") and r["original_amount"] and abs(listed["original_amount"] - r["original_amount"]) >= 0.01:
            r["list_original"] = listed["original_amount"]
        award = (texts.get(r["award_measure"] or "") or [None])[0]
        if not good_purpose(r["purpose"], r["contractor"]):
            lines = [flat(x["description"]) for x in agenda.get(r["award_measure"] or "", [])]
            tries = [purpose("", x, r["contractor"]) for x in lines] + [listed.get("project")]
            r["purpose"] = next((v for v in tries if good_purpose(v, r["contractor"])), r["purpose"])
        r["professional"] = int(is_professional(r["contractor"], words_of[r["measure_id"]], r["purpose"], listed.get("project") or "",
                                                operative_words(award.text) if award else ""))

    # the same change approved twice counts once
    for i, r in enumerate(ordered):
        for later in ordered[i + 1:]:
            if (r["award_measure"] and later["award_measure"] == r["award_measure"] and r["order_no"] and later["order_no"] == r["order_no"]
                    and r["change_amount"] and later["change_amount"] == r["change_amount"] and _days(r, later) <= 120):
                r["replaced_by"] = r["replaced_by"] or later["measure_id"]

    # running totals, contract by contract
    parts: dict[str, list[tuple[dict, float]]] = defaultdict(list)        # award -> (change order, the part that falls on it)
    for r in ordered:
        if r["replaced_by"] or r["change_amount"] is None or (r["approval"] == "agenda only" and r["award_measure"]):
            continue
        shares = [(x["award_measure"], x["part"]) for x in hand.get(r["measure_id"]) or [] if x["part"]] or [(r["award_measure"], None)]
        for award_id, part in shares:
            if award_id:
                parts[award_id].append((r, part if part is not None else r["change_amount"]))
    for r in ordered:
        listed, link = by_list.get(r["measure_id"]) or {}, (hand.get(r["measure_id"]) or [{}])[0]
        own_numbers = _numbers(r["order_no"])
        chain = parts.get(r["award_measure"] or "", [])
        if not r["award_measure"] and r["original_amount"] and own_numbers and min(own_numbers) > 1:   # no award known: same firm, same price
            chain = [(x, x["change_amount"]) for x in ordered if x["contractor_family"] == r["contractor_family"] and x["replaced_by"] is None
                     and x["change_amount"] is not None and x["original_amount"] and abs(x["original_amount"] - r["original_amount"]) < 0.02
                     and _days(x, r) < 800]
        before = [(x, v) for x, v in chain if (x["meeting_date"], _res_key(x["measure_id"])) < (r["meeting_date"], _res_key(r["measure_id"]))]
        share = link.get("part") or r["change_amount"]
        closes = r["printed_total"] is not None and r["original_amount"] and share is not None and abs(r["original_amount"] + share - r["printed_total"]) < 0.02
        if link.get("earlier_orders") is not None:
            r["earlier_orders"], r["earlier_basis"] = link["earlier_orders"] or None, "matched by hand"
        elif r["earlier_orders"] is None and not closes:
            if before:
                r["earlier_orders"], r["earlier_basis"] = round(sum(v for _, v in before), 2), "earlier resolutions"
            elif listed.get("earlier_orders") is not None:
                r["earlier_orders"], r["earlier_basis"] = listed["earlier_orders"], "yearly list"
            elif own_numbers and min(own_numbers) > 1:
                r["earlier_basis"] = "not found"
        if not r["original_amount"] or share is None:
            continue
        r["percent_this_order"] = round(100 * share / r["original_amount"], 2)
        if r["earlier_basis"] != "not found":
            r["new_total"] = round(r["original_amount"] + (r["earlier_orders"] or 0) + share, 2)
            r["percent_of_original"] = round(100 * ((r["earlier_orders"] or 0) + share) / r["original_amount"], 2)
    return ordered


def _names(key: str, words: str) -> bool:
    """Whether a resolution's words name the firm behind a family key."""
    pat = next((p for k, p, _ in _FAMILIES if k == key), None)
    return bool(re.search(pat, words, re.I)) if pat else bool(key) and key.split()[0].lower() in words.lower()


def _days(a: dict, b: dict) -> int:
    return abs((dt.date.fromisoformat(b["meeting_date"]) - dt.date.fromisoformat(a["meeting_date"])).days)


# ---------------------------------------------------------------- bids

_BIDS = r"(?:bids?|proposals?|quotes?|quotations?|offers?|RFPs?)"
_REJECTS = re.compile(rf"(?i)\breject(?:s|ed|ing)?\b[^;]{{0,60}}?\b{_BIDS}\b|\b{_BIDS}\b[^;]{{0,220}}?\brejected\b")
_REJECTED_BEFORE = re.compile(r"(?i)\bha(?:s|ve)\s+rejected\b|\bsecond\s+rejected\s+bid\b")
_EXPIRED = re.compile(r"(?i)time\s+for\s+awarding\s+the\s+contract\s+or\s+rejecting\s+all\s+bids\s+has\s+expired")
_MAY_REJECT = re.compile(r"(?i)permits\s+the\s+rejection\s+of\s+all")
ONE_BIDDER = re.compile(
    rf"(?i)\bw?(?:as|is)\s+(?:the\s+)?(?:only|sole)\s+(?:\w+\s+){{0,2}}(?:bidder|proposer|respondent|contractor\s+to\s+return)\b|\bplaced\s+the\s+sole\s+bid\b"
    rf"|\bonly\s+one\s+(?:\(1\)\s+)?(?:request\s+for\s+proposals?|{_BIDS})\s+(?:was|were)\s+received\b|\bthe\s+only\s+bid\b"
    rf"|\breceived\s+(?:only\s+)?one\s+(?:\(1\)\s+)?(?:bid|proposal|quote)\b|\bthe\s+only\s+other\s+company\s+to\s+submit\s+a\s+bid\b")
_REASONS = (
    ("time to award expired", _EXPIRED),
    ("bidder withdrew", re.compile(r"(?i)requested\s+to\s+withdraw|bid\s+withdraw")),
    ("over budget", re.compile(r"(?i)[^,;]{0,160}?(?:(?:significantly|substantially)\s+)?(?:higher\s+than\s+the\s+costs?|exceed(?:s|ed)?\s+(?:the\s+)?(?:amount|cost\s+estimate|budget|"
                               r"engineer|contracting\s+unit'?s\s+appropriation)|funds\s+were\s+not\s+available)[^;]{0,90}")),
    ("not as specified", re.compile(r"(?i)[^,;]{0,120}?(?:non-?\s?complian|does\s+not\s+conform|non-?responsive|failure\s+to\s+submit|addendum\s+was\s+not\s+received)[^;]{0,120}")),
    ("specifications or scope changed", re.compile(r"(?i)[^;]{0,60}?(?:substantially\s+revise\s+the\s+specifications|change\s+(?:in|of)\s+scope)[^;]{0,60}")),
    ("forms missing from the bid papers", re.compile(r"(?i)specifications\s+did\s+not\s+contain\s+the\s+required\s+forms[^;]{0,80}")),
    ("only one received", re.compile(r"(?i)HUD\s+requires\s+that\s+3\s+bids|" + ONE_BIDDER.pattern[4:])),
)
_SURPLUS = re.compile(r"(?i)\bsurplus\b|no\s+longer\s+in\s+use|to\s+purchase\s+a\s+(?:19|20)\d\d|certain\s+municipal\s+vehicles|\bVIN\b")
_STOP = r"(?=\s*(?:,\s*(?:which|were|was|opened|received|at\b|have)|;|\bwere\b|\bwas\b|\bwhich\b|\bto\s+be\b|\bopened\b|\bheretofore\b|\bpursuant\b|\bhas\s+been\b|\bin\s+accordance\b|\bon\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\b|\.\s+[A-Z]|$))"
_BID_SUBJECT = (
    re.compile(r"(?i)\b(?:sealed\s+|public\s+)?(?:bids?|proposals?|RFP'?s?)\s+(?:submitted\s+|received\s+)?for\s+(?:the\s+)?(.{6,150}?)" + _STOP),
    re.compile(r"(?i)\b(?:project\s+known\s+as|for\s+(?:the\s+)?purchase\s+of|provision\s+of|need\s+to|for)\s+(?:the\s+)?(.{6,150}?)" + _STOP),
)
_BIDDER = re.compile(r"(?:\bbid\s+was\s+|\bproposal\s+from\s+|^(?:and\s+)?(?:WHEREAS,?\s+)?|\.\s+)([A-Z][A-Za-z&.'’-]*(?:,?\s+(?:&|and|of|[A-Z][A-Za-z&.'’-]*)){0,7}?)"
                     r"(?=,?\s+(?:\d|P\.?\s?O\b|is\s+the\b|was\s+the\b|for\s+the\b))")
_EXTENDED = re.compile(r"(?i)\b(?:should\s+be|is|be)\s+(?:hereby\s+)?extended\b|contract\s+extension|extend(?:ing)?\s+(?:the|their)\s+(?:existing\s+)?contract")


def bid_kind(words: str, agenda: str = "") -> str | None:
    """What a resolution does about competition, from its operative words (or the agenda line when it is not online)."""
    said = words or agenda
    one = bool(ONE_BIDDER.search(said))
    if _EXPIRED.search(said):
        return "time to award expired"
    current = _REJECTED_BEFORE.sub(" ", said)
    if _REJECTS.search(_MAY_REJECT.sub(" ", current)) or (not words and re.search(r"(?i)\breject", agenda)):
        return "one bidder, rejected" if one else "rejected"
    if one:
        return "one bidder"
    return "re-advertised" if _MAY_REJECT.search(said) else None


def _sentence(words: str, m: re.Match) -> str:
    """The WHEREAS or RESOLVED clause around a match."""
    lo = max((x.end() for x in re.finditer(r"(?i)\bWHEREAS,?\s*|;\s*(?:and;?)?\s*|RESOLVED,?\s*", words[:m.start()])), default=0)
    end = re.search(r";|\.(?=\s+(?:[A-Z][a-z]+\s+[a-z]|I\b))|\bWHEREAS\b|,?\s+(?:and\s+)?NOW,?\s+THEREFORE", words[m.end():])
    hi = m.end() + (end.start() if end else 160)
    said = words[lo:min(hi, max(m.end(), lo + 420))].strip(" ,;:")
    said = re.sub(r"\.\s+[^.]{0,16}$", "", said)                                                   # a signature's scan marks
    said = re.sub(r"(?i)^(?:and\s+)?(?:WHEREAS,?\s+)?(?:(?:by|that)\s+the\s+Board\s+of\s+Commissioners.{0,90}?New\s+Jersey,?\s+(?:that\s+)?)?", "", said)
    return re.sub(r"(?i)[\s:,;]+and$", "", said)


def read_bid_notes(path: Path = BIDS_CSV) -> dict[str, dict]:
    """Bids whose words are only in the minutes, and what was said about a rejection: copied by hand, cited."""
    with path.open(newline="", encoding="utf-8") as fh:
        rows = {r["measure_id"]: {k: v or None for k, v in r.items()} for r in csv.DictReader(fh)}
    for r in rows.values():
        r["amount"] = _num(r["amount"] or "")
        for k in ("page_number", "said_page"):
            r[k] = int(r[k]) if r[k] else None
    return rows


def bid_rows(conn: sqlite3.Connection, texts: dict[str, list[ResolutionText]]) -> list[dict]:
    """One row per resolution that rejects bids, lets the time to award them pass, or says only one came in."""
    notes = read_bid_notes()
    voted = dict(conn.execute("SELECT measure_id, MIN(meeting_date) FROM votes WHERE measure_id LIKE 'RES %' GROUP BY measure_id").fetchall())
    agenda: dict[str, sqlite3.Row] = {}
    for r in conn.execute("SELECT measure_id, meeting_date, source_file, page_number, description FROM agenda_items "
                          "WHERE item_type='resolution' ORDER BY meeting_date, source_file"):
        agenda.setdefault(r["measure_id"], r)
    out = []
    for mid in sorted(set(texts) | set(agenda) | set(notes), key=_res_key):
        note, line = notes.get(mid) or {}, flat(agenda[mid]["description"]) if mid in agenda else ""
        src = (texts.get(mid) or [None])[0]
        words = operative_words(src.text) if src else ""
        if not (src or note.get("quote")) and not re.search(r"(?i)\breject", line):
            continue
        kind = note.get("kind") or bid_kind(words, "" if src else line)
        if not kind:
            continue
        reason = note.get("reason")
        found = None
        if "reject" in kind or kind == "re-advertised":
            for name, pat in _REASONS:
                found = pat.search(words)
                if found:
                    reason = reason or name
                    break
            reason = reason or "none stated"
        clause = (ONE_BIDDER.search(words) if "one bidder" in kind else None) or found or _EXPIRED.search(words) or _REJECTS.search(words) or _MAY_REJECT.search(words)
        if note.get("quote"):
            quote, where, page = note["quote"], note["source_file"], note["page_number"]
        elif src and clause:
            quote, where = _sentence(words, clause), src.source_file
            page = _page_of_quote(conn, where, src.page_number, quote)
        else:
            quote, where, page = line, agenda[mid]["source_file"], agenda[mid]["page_number"]
        what = note.get("what") or ("sale of surplus property" if _SURPLUS.search(words or line) else "lease" if re.search(r"(?i)\blease\b", (words or line)[:300])
                else "contract extended" if kind == "one bidder" and _EXTENDED.search(words) else "contract")
        subject = note.get("subject")
        for pat in _BID_SUBJECT:
            if not subject and (m := pat.search(words) or pat.search(line.split("/")[0] if "/" in line and not src else line)):
                subject = re.sub(r"\s+", " ", m.group(1)).strip(" \"“”.,")
        named = _BIDDER.search(quote) if kind == "one bidder" else None
        firm = note.get("firm") or (_clean_firm(named.group(1)) if named else None)
        price = note.get("amount") or (award_price(words) if kind == "one bidder" and what != "sale of surplus property" else None)
        out.append({"measure_id": mid, "meeting_date": voted.get(mid) or (src.meeting_date if src else agenda[mid]["meeting_date"]), "kind": kind,
                    "what": what, "subject": subject or line or "not named", "firm": firm, "amount": price, "reason": reason, "quote": quote,
                    "source_file": where, "page_number": page, "said": note.get("said"), "said_file": note.get("said_file"),
                    "said_page": note.get("said_page"),
                    "approval": "voted" if mid in voted else "resolution online, no vote read" if src else "agenda only"})
    return sorted(out, key=lambda r: (r["meeting_date"], _res_key(r["measure_id"])))


def _insert(conn: sqlite3.Connection, table: str, rows: Iterable[dict]) -> int:
    rows = list(rows)
    if rows:
        cols = list(rows[0])
        conn.executemany(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", [[r[c] for c in cols] for r in rows])
    return len(rows)


def rebuild(conn: sqlite3.Connection, texts: dict[str, list[ResolutionText]] | None = None) -> dict[str, int]:
    """Recompute the tables from the stored pages and the reference files."""
    for table in ("change_orders", "change_order_lists", "change_order_list_pages", "bid_actions"):
        conn.execute(f"DROP TABLE IF EXISTS {table}")
    init_schema(conn)
    texts = texts if texts is not None else resolution_texts(conn)
    lists, pages = _lists(conn)
    for r in pages:
        r.pop("copied", None)
    stats = {"change_orders": _insert(conn, "change_orders", change_order_rows(conn, texts, lists)),
             "change_order_lists": _insert(conn, "change_order_lists", lists),
             "change_order_list_pages": _insert(conn, "change_order_list_pages", pages),
             "bid_actions": _insert(conn, "bid_actions", bid_rows(conn, texts))}
    conn.commit()
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--show", metavar="YEAR", help="print one year's change orders from the table instead of rebuilding it")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    conn = connect()
    if args.show:
        for r in conn.execute("SELECT * FROM change_orders WHERE meeting_date LIKE ? ORDER BY meeting_date, measure_id", (args.show + "%",)):
            total = "" if r["percent_of_original"] is None else f"{r['percent_of_original']:.2f}% of ${r['original_amount']:,.2f}"
            print(f"{r['meeting_date']} {r['measure_id']:<11} {r['contractor']} ({r['purpose']}): {r['change_amount'] or 0:+,.2f} {total}")
        return
    print(rebuild(conn))


if __name__ == "__main__":
    main()
