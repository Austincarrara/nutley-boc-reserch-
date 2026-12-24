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

import csv
import datetime as dt
import difflib
import logging
import os
import re
import sqlite3
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from dataclasses import replace as dc_replace
from functools import lru_cache
from pathlib import Path

import numpy as np

from boc_members import ALL_KEYS, SUFFIXED, grid_roster, roster_on, snap_member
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


def _former_member(name: str, roster: set[str]) -> str:
    """The commissioner of another Board than this one whom a column header names, or ''."""
    got = difflib.get_close_matches(name.lstrip("?"), sorted(set(ALL_KEYS) - set(roster)), n=1, cutoff=0.8)
    return got[0] if got else ""


def resolve_grid_columns(cols: list[str], roster: set[str], exact: bool) -> list[str]:
    """Member for each column header read from a Record of Vote table. An OCR'd name close to a possible
    member is that member; when exactly one header is unreadable and exactly one member of the sitting
    Board (``exact``) is otherwise unaccounted for, that column is theirs -- unless it can be read as somebody who
    sat on another Board. A header still unknown, or two columns read as the same member, become '?<text>':
    reported, never stored as a member's vote."""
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
    if exact and len(unknown) == 1 and len(missing) == 1 and not _former_member(out[unknown[0]], roster):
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


# page headers repeated on every page ('Agenda - Tuesday, February 3, 2015', 'Page 2/Agenda February 19, 2008', 'Page
# Two/Agenda/February 3, 2009', 'Page 2 of 4'), a section's continuation heading ('RESOLUTIONS (CONTINUED)',
# 'ORDINANCE INTRODUCTIONS/CONTINUED'), and the advertisement notes printed before each ordinance up for adoption
# in 2008-2009 ('Advertised in the Nutley Sun Issue of Thursday, January 8, 2009')
_AGENDA_NOISE = re.compile(
    r"^(EP/RMC.*|Agenda\s*[-–].*|Page\s*\|.*|Page\s+I\s+\d+|Page\s*(?:\d+|One|Two|Three|Four|Five|Six|Seven|Eight)\s*(?:/\s*Agenda\b|of\s+\d)"
    r".*|(?:RESOLUTIONS?|ORDINANCE\s+INTRODUCTIONS?|ORDINANCE\s+PUBLIC\s+HEARINGS?)\s*(?:/\s*|\(\s*)?CONTINUED\)?:?"
    r"|(?:All\s+)?Advertised\s+in\s+the\s+Nutley\s+Sun\b.*|=== PAGE.*)$", re.I)
# 'RESOLUTIONS: (14)', and with the count before the colon, 'RESOLUTIONS (17):' (the 2015 agendas)
# ('ORDINANCE PUBLIC HEARINGS: ADOPTION OF ORDINANCE', 2014-03-04 p.2)
_SECTION = re.compile(r"^[A-Z][A-Z ()'/&,.-]{3,}?\s*(?:\(\d+\))?\s*:\s*(\([^)]*\))?\s*(?:ADOPTION OF ORDINANCES?)?\s*$")
# headings without a colon: 'ORDINANCE INTRODUCTIONS (4)', 'Ordinance Public Hearings(4)' (2009-02-03), 'Ordinance
# for Public Hearing (0)' (2008-12-31), 'RESOLUTIONS (12)' (2016-05-03). Not a bare 'Public Hearing:', which heads
# a budget or Green Acres hearing (2012-05-15, 2014-05-20).
_ORD_SECTION_BARE = re.compile(r"^ORDINANCES?\s*(?:\(\s*S\s*\))?\s+(?:FOR\s+|ON\s+)?(?:INTRODUCTIONS?|PUBLIC\s+HEARINGS?"
                               r"|SECOND\s+READING\b[A-Z ()]*?)\s*(?:\(\d*\))?\s*$", re.I)
_RES_SECTION_BARE = re.compile(r"^RESOLUTIONS\s*\(\d*\)\s*$")
# ('o. 254-14/Refund Payment ...': the scan dropped the N, 2014-10-21 p.2; then the '/' must follow the number)
_RES_ITEM = re.compile(r"^(?:No\.{0,2}|o\.(?=\s*\d{1,3}[A-Z]?\s*-\s*\d{2}\s*/))\s*(\d{1,3}[A-Z]?)\s*-\s*(\d{2})\s*/?\s*(.*)$",
                       re.I)
# 'ORDINANCE NO. 3554/COMMISSIONERS THOMAS J. EVANS', 'BON ORDINANCE NO. 3480 / COMMISSIONER THOMAS J. EVAN' (OCR)
# (only a line the number ends, or that goes on with '/', '(' or ':' -- not the note 'Ordinance No. 3275 was duly
# introduced by Mayor Petracco at the Board of Commissioners meeting held on Tuesday, January 7, 2014', 2014-01-24;
# a '/' the scan read as 'I' is one too: 'ORDINANCE NO. 3594 I COMMISSIONER THOMAS J. EVANS', 2025-07-01 p.2)
_ORD_ITEM = re.compile(r"^(?:BOND?\s+)?ORDINANCE\s+NO\.?\s*(\d{3,5}[A-Z]?)\b\s*"
                       r"(?=$|[/(:]|[I|l]\s+(?:COMMIS+IONERS?|MAYOR|DEPUTY\s+MAYOR|BOARD\s+OF)\b"
                       r"|(?:COMMIS+IONERS?|MAYOR|DEPUTY\s+MAYOR|BOARD\s+OF)\b)(?:[/:]|[I|l](?=\s))?\s*(.*)$", re.I)
# the first words of an ordinance's title; lines before them are the sponsor's, run on from the item line:
# 'ORDINANCE NO. 3536 / MAYOR JOSEPH P. SCARPELLI AND COMMISSIONER' + 'THOMAS J. EVANS ON BEHALF OF THE BOARD OF
# COMMISSIONERS' + 'AN ORDINANCE OF THE BOARD ...' (2023-12-19). Two titles are a sentence about the Board: 'THE BOARD
# OF COMMISSIONERS BELIEVES IT IS IN ...' (3368), 'The Board of Commissioners for the Township of Nutley adopted' (3467)
_ORD_TITLE_START = re.compile(r"^[\"“']?\s*(?:AN?\s+(?:BOND\s+|CAPITAL\s+)?ORDINANCE|(?:BOND\s+|CAPITAL\s+)?ORDINANCE\b|A\s+BOND\b"
                              r"|THE\s+BOARD\s+OF\s+COMMISSIONERS\s+(?:BELIEVES|FOR\s+THE\s+TOWNSHIP)\b)", re.I)
_SPONSOR_RUN_ON = re.compile(r"\b(?:COMMIS+IONERS?|MAYOR|ON\s+BEHALF|BOARD)\b", re.I)
# the sponsor first, as the agendas printed it until 2019: 'Commissioner Evans/Bond Ordinance No. 3171', 'Mayor
# Petracco AND Commissioner Evans/Ordinance No. 3232', 'COMMISSIONER THOMAS J. EVANS/ ORDINANCE NO. 3416', 'BOARD OF
# COMMISSIONERS / READ BY MAYOR JOSEPH P. SCARPELLI / ORDINANCE NO. ...', 'Mayor Cocchiola/Ordinance No. 3087A'; the
# title or a starred note can follow on the same line: 'Commissioner Evans/Ordinance No. 3300 "AN ORDINANCE TO AMEND'
# (2014-11-06 p.1), 'Mayor Cocchiola/ Ordinance No. 3070 *(PUBLIC HEARING WILL BE HELD AT THE NEXT' (2008-08-19)
_ORD_ITEM_SPONSOR_FIRST = re.compile(
    r"^(?P<who>(?:COMMIS+IONERS?|MAYOR|DEPUTY\s+MAYOR|BOARD\s+OF\s+COMMIS+IONERS)\b[^/]{0,80}?"
    r"(?:\s*/\s*READ\s+BY\b[^/]{0,60}?)?)\s*/\s*(?:BOND?\s+)?ORDINANCE\s+(?:NO\.?|#)\s*(?P<no>\d{3,5}[A-Z]?)\b\s*"
    r"(?=$|[(:\"\u201c*])[:*]?\s*(?P<rest>.*)$", re.I)
# a budget item printed under the ordinance hearings ends the ordinance before it: 'Budget Resolution No. 138-11 /
# PUBLIC HEARING "2011Municipal Budget"' (2011-06-07, after Ordinance 3166)
_ORD_SECTION_OTHER = re.compile(r"^(?:BUDGET\s+)?RESOLUTION\s+NO\.?\s*\d|^PUBLIC\s+HEARING\s+[\"“]", re.I)
# A resolution printed with its full label outside the resolutions list: the budget's under the hearings ('Resolution
# No. 141-23 Final Adoption of the 2023 Municipal Budget as amended', 2023-06-20 p.2; 'Resolution # 121-14 "2014
# Municipal Budget Adoption"', 2014-05-20; 'Budget Resolution No. 138-11 / PUBLIC HEARING "2011Municipal Budget"',
# 2011-06-07) and a reorganization's ('Resolution No. 96-20 / Introduction by Commissioner Evans' under 'Department
# of Public Affairs / Commissioner John V. Kelly, III', 2020-05-19 p.2). Not a reference inside a description
# ('(Resolution No. 100-19 introduced April 2, 2019', which does not start the line).
_RES_LINE_ANY = re.compile(r"^(?:BUDGET\s+)?RESOLUTION\s*(?:NO\.?|#|NUMBER)\s*(\d{1,3}[A-Z]?)\s*-\s*(\d{2})\b\s*[/:]?\s*(.*)$",
                           re.I)
# the sponsor first: 'COMMISSIONER THOMAS J. EVANS / RESOLUTION NO. 73-17' (2017-04-18), 'Commissioner Evans/ Resolution
# No. 86-15' (2015-04-21), 'COMMISSIONER THOMAS J. EVANS / RESOLUTION NO 100-22' (2022-05-03)
_RES_LINE_SPONSOR_FIRST = re.compile(
    r"(?i)^(?P<who>(?:COMMISSIONER|MAYOR|DEPUTY\s+MAYOR)\b[^/]{1,60}?)\s*/\s*(?:BUDGET\s+)?RESOLUTION\s*(?:NO\.?|#|NUMBER)\s*"
    r"(?P<n>\d{1,3}[A-Z]?)\s*-\s*(?P<y>\d{2})\b\s*[/:]?\s*(?P<rest>.*)$")
# a budget resolution whose number ends the line: 'Final Adoption of the 2021 Municipal Budget, Resolution No. 204-21'
# (2021-08-17 p.2), 'Final Adoption of the 2022 Municipal Budget as amended, Resolution No. 141-22' (2022-05-03 p.2)
_RES_LABEL_AT_END = re.compile(r"(?i)^(?P<desc>(?!No\.)[A-Z][^/]{8,}?\bbudget\b[^/]*?)[,;]?\s+Resolution\s+(?:No\.?|#|Number)\s*"
                               r"(?P<n>\d{1,3}[A-Z]?)\s*-\s*(?P<y>\d{2})\s*\.?$")
# the 2016-2019 agendas' budget introductions, printed between the ordinances with the number last: '2016 BUDGET
# INTRODUCTION/RESOLUTION NO. 100-16' (2016-04-19 p.2), '2018 BUDGET INTRODUCTION/COMMISSIONER THOMAS J. EVANS
# /RESOLUTION NO. 75-18' (2018-03-20), '... / COMMISSIONER THOMAS J. EVAIIS / RESOLUTION NO. 100.19' (2019-04-02)
_BUDGET_INTRO_LABEL = re.compile(
    r"(?i)^(?P<desc>(?:19|20)\d\d\s+(?:MUNICIPAL\s+)?BUDGET\s+INTRODUCTION)\s*/\s*(?:(?P<who>(?:COMMISSIONER|MAYOR|DEPUTY\s+"
    r"MAYOR)\b[^/]{1,60}?)\s*/\s*)?RESOLUTION\s*(?:NO\.?|#|NUMBER)\s*(?P<n>\d{1,3}[A-Z]?)\s*[-.]\s*(?P<y>\d{2})\s*$")
_MEMBER_NAMED = re.compile(r"(?i)\b(?:COMMISSIONER|MAYOR)\s+((?:[A-Z][A-Za-z.']*\s+){0,3}[A-Z][A-Za-z']+(?:,\s*I{1,3})?)")
_INTRODUCED_BY = re.compile(r"(?i)\bIntroduc\w*\s+by\s+(.+)$")
# a line that only names sponsors: 'COMMISSIONER THOMAS J. EVANS' (2025-04-01), 'Mayor Mauro G. Tucci & Commissioner
# Joseph P. Scarpelli' (2021-03-02)
_SPONSORS_ONLY = re.compile(r"(?i)^(?:(?:and|&|,)?\s*(?:COMMISSIONERS?|MAYOR|DEPUTY\s+MAYOR)\s+[A-Z][A-Za-z.']*(?:\s+[A-Z][A-Za-z.']*){0,3}"
                            r"(?:,\s*I{1,3})?\s*)+$")
# a sponsor heading over budget resolutions: 'Commissioner Thomas J. Evans' (2019-09-17), 'COMMISSIONER THOMAS J.
# EVANS / MUNICIPAL BUDGET' (2023-06-20)
_SPONSOR_BUDGET = re.compile(r"(?i)^(?:COMMISSIONER|MAYOR|DEPUTY\s+MAYOR)\s+([A-Z][A-Za-z.' ]+?(?:,\s*I{1,3})?)\s*/\s*"
                             r"(?:\d{4}\s+)?MUNICIPAL\s+BUDGET\b")
# a line that wraps on to the next: '... confirming that all terms and conditions of' + 'Resolution No. 286-12 remain
# in full force and effect' (2026-08-04 p.4) is one resolution's words, not a second resolution
_WRAPS_ON = re.compile(r"(?i)(?:\b(?:of|the|and|to|by|for|in|under|with|per|from|on|at|as|an?|said|its|that|be)|,)\s*$")
_ROLL_LINE = re.compile(r"(?i)^(?:ROLL\s+CALL\b|At\s+this\s+point\b|(?:Commissioner|Mayor)\s+[\w.' ]+?\s*-\s*(?:Present|Absent))")
_PUBLIC_HEARING_LINE = re.compile(r"(?i)^Public\s+Hearing\b")


def _labelled_resolutions(lines: list[tuple[int, str]]) -> tuple[dict[int, AgendaItem], set[int]]:
    """Items for the lines that print a resolution with its full label, wherever on the agenda they stand ('Resolution
    No. 141-23 Final Adoption of the 2023 Municipal Budget as amended' under the budget hearing, 2023-06-20 p.2;
    'Resolution No. 96-20 / Introduction by Commissioner Evans' under 'Department of Public Affairs / Commissioner
    John V. Kelly, III', 2020-05-19 p.2), keyed by line, and the lines taken as their words.

    The words are the line's own; where the line names only who introduces it, they are the heading above it (a
    reorganization's) or, where that is the roll call or a section heading, the lines below it (2010-07-06: 'Mayor
    Cocchiola' / 'Resolution No. 180-10 Introduction by Mayor Cocchiola & Commissioner Tucci' / '"Congratulating The
    Nutley High School Varsity Softball Team"'). The sponsor is the one the line names, or a sponsor heading printed
    directly over the run of such lines -- never the roll call's last name."""
    def kind(ln: str) -> str:
        if any(rx.match(ln) for rx in (_RES_LINE_ANY, _RES_LINE_SPONSOR_FIRST, _RES_LABEL_AT_END, _BUDGET_INTRO_LABEL)):
            return "label"
        if (_RES_ITEM.match(ln) or _ORD_ITEM.match(ln) or _ORD_ITEM_SPONSOR_FIRST.match(ln) or _SECTION.match(ln)
                or _ORD_SECTION_BARE.match(ln) or _RES_SECTION_BARE.match(ln) or _ROLL_LINE.match(ln)
                or _PUBLIC_HEARING_LINE.match(ln) or re.fullmatch(r"none\.?", ln, re.I)):
            return "stop"
        if _SPONSOR.match(ln) or _SPONSOR_BARE.match(ln) or _SPONSOR_BUDGET.match(ln):
            return "sponsor"
        return "text"

    def balanced(t: str) -> bool:
        return t.count("(") <= t.count(")") and (t.count('"') + t.count("\u201c") + t.count("\u201d")) % 2 == 0

    out: dict[int, AgendaItem] = {}
    taken: set[int] = set()
    group_head = ""           # the heading a run of reorganization lines hangs from
    run_sponsor = ""          # a sponsor heading over the run
    for i, (page, ln) in enumerate(lines):
        k = kind(ln)
        before = lines[i - 1][1] if i else ""
        in_run = i > 0 and (i - 1 in out or i - 1 in taken)
        if k != "label":
            if i in taken:
                continue
            if k == "sponsor":
                # a heading, not the roll call: neither the line before nor the line after names a member too
                nxt = lines[i + 1][1] if i + 1 < len(lines) else ""
                lone = kind(before) != "sponsor" and not _ROLL_LINE.match(before) and kind(nxt) != "sponsor"
                sm = _SPONSOR_BUDGET.match(ln)
                name = sm.group(1) if sm else (_SPONSOR.match(ln) or _SPONSOR_BARE.match(ln)).group(2)
                run_sponsor = surname(name) if lone else ""
            elif not (k == "text" and ln.startswith("(")):      # '(INTRODUCED ON APRIL 4, 2023)' keeps it
                run_sponsor = ""
            continue
        m = _RES_LINE_ANY.match(ln)
        sf = None if m else _RES_LINE_SPONSOR_FIRST.match(ln)
        end = None if m or sf else _RES_LABEL_AT_END.match(ln) or _BUDGET_INTRO_LABEL.match(ln)
        if m:
            mid, rest = res_id(m.group(1), m.group(2)), m.group(3).strip(" /:")
        elif sf:
            mid, rest = res_id(sf.group("n"), sf.group("y")), sf.group("rest").strip(" /:")
        else:
            mid, rest = res_id(end.group("n"), end.group("y")), end.group("desc").strip(" ,;")
        if before and _WRAPS_ON.search(before) and kind(before) in ("text", "stop") and not sf and not end:
            # 'Public Hearing and Adoption for the Amendment to 2021 Municipal Budget,' + 'Resolution No. 186-21'
            # (2021-08-17 p.2) is the resolution's own label run over two lines; any other line wrapping on to a
            # resolution's number refers to it
            if rest or not before.rstrip().endswith(",") or not re.search(r"(?i)\bbudget\b", before):
                continue
            rest = before.rstrip(" ,")
        by_name = (sf or end).groupdict().get("who") if sf or end else None
        sponsor = _sponsor_names(by_name) if by_name else run_sponsor
        by = _INTRODUCED_BY.search(rest)
        if by:
            sponsor = _sponsor_names(by.group(1))
            rest = rest[:by.start()].strip(" /")
        elif _SPONSORS_ONLY.match(rest):
            sponsor, rest = _sponsor_names(rest), ""
        head = before if kind(before) == "text" and i - 1 not in taken else ""
        if by and head:
            group_head = head
        elif not in_run:
            group_head = ""
        if by and (head or group_head):
            desc = f"{head or group_head} / {rest}".strip(" /") if rest else (head or group_head)
        else:
            desc, last = rest, ln
            j = i + 1
            while not end and j < len(lines) and j - i <= 3 and (     # a number ending the line ends the label
                    # a line that wraps: 'RESOLUTION NO. 168-24/ AUTHORIZE AN AMENDMENT TO THE 2024' + 'INTRODUCED
                    # MUNICIPAL BUDGET (PUBLIC HEARING ON THE' + ... (2024-06-18 p.3)
                    kind(lines[j][1]) == "text" and (not desc or not balanced(desc) or len(last) >= 50
                                                     or _WRAPS_ON.search(last) or lines[j][1].startswith("("))
                    # 'Budget Resolution No. 138-11' + 'PUBLIC HEARING "2011Municipal Budget"' (2011-06-07 p.2)
                    or not desc and _PUBLIC_HEARING_LINE.match(lines[j][1])):
                desc = f"{desc} {lines[j][1]}".strip()
                last = lines[j][1]
                taken.add(j)
                j += 1
            # the heading above, where it is one: '2025 MUNICIPAL BUDGET INTRODUCTION' (2025-04-01), '2020 BUDGET
            # INTRODUCTION / COMMISSIONER THOMAS J. EVANS /' (2020-05-05), 'COMMISSIONER MAURO G. TUCCI /PUBLIC
            # HEARING FOR DEMURO PARK' (2019-02-19) -- not the last line of an ordinance's title (2011-06-07)
            above = lines[i - 2][1] if i > 1 else ""
            if not desc and head and (re.search(r"(?i)\bbudget\b|\bpublic\s+hearing\b|/\s*$", head) or (
                    not re.search(r"[a-z\"\u201d]", head) and kind(above) != "text")):
                desc = head
                named = _MEMBER_NAMED.search(head)
                if named and not sponsor:
                    sponsor = surname(named.group(1))
        out[i] = AgendaItem(mid, "resolution", sponsor, desc, page)
    return out, taken


_SPONSOR = re.compile(r"^(Commissioner|Mayor|Deputy Mayor)\s+([A-Z][A-Za-z.' ]+?(?:,\s*I{1,3})?)\s*:?\s*\(\d*\)\s*:?\s*$")
_SPONSOR_BARE = re.compile(r"^(Commissioner|Mayor|Deputy Mayor)\s+((?:[A-Z][a-z.']+\s+){0,2}[A-Z][a-z']+(?:,\s*I{1,3})?)\s*:?\s*$")


def _sponsor_names(text: str) -> str:
    """'Mayor Petracco AND Commissioner Evans' -> 'PETRACCO, EVANS'; 'MAYOR MAURO G. TUCCI ON BEHALF OF THE BOARD OF'
    -> 'TUCCI'; the whole Board ('COMMISSIONERS') names no one."""
    text = re.split(r"(?i)\bON\s+BEHALF\b", text)[0]      # 'MAYOR MAURO G. TUCCI ON BEHALF OF THE BOARD OF'
    text = re.sub(r"\([^)]*\)?", " ", text)                    # '(TABLED)', '(J. Cocchiola Introduced on January 17, 2012)'
    names = (surname(x) for x in re.split(r"\bAND\b|ALONG WITH|&", text, flags=re.I))
    return ", ".join(_sponsor(n) for n in names if n and n not in {"COMMISSIONERS", "COMMISSIONER", "MAYOR", "BOARD"})


# a sponsor whose surname the agenda left out or put on the next line: 'COMMISSIONER THOMAS J.' (2025-07-01)
_GIVEN_NAMES = {"THOMAS": "EVANS", "MAURO": "TUCCI", "ALPHONSE": "PETRACCO", "STEVEN": "ROGERS", "JOANNE": "COCCHIOLA",
                "JOSEPH": "SCARPELLI"}


def _sponsor(name: str) -> str:
    """A sponsor's surname as the members spell it: 'Petraco' (2020-02-04), 'Petrraco' (2012-01-17) and 'Evaiis'
    (2019-04-02) as printed on the agendas."""
    member = snap_member(name, cutoff=0.7)
    return member if member in ALL_KEYS else _GIVEN_NAMES.get(name, name)


def res_id(num: str, yy: str) -> str:
    """'RES 91A-08' from '091a' and '08': leading zeros dropped, a late-addition letter kept."""
    n = num.strip().upper()
    return f"RES {n.lstrip('0') or '0'}-{yy}" if n[:1].isdigit() else f"RES {n}-{yy}"


_BULLETS = re.compile("^[\\s\ue000-\uf8ff\u2756\u2022\u25aa\u27a2\u00b7]+")
_SLASHED_NUMBER = re.compile(r"(?i)^((?:Resolution\s+)?No\.?\s*\d{1,3})/(\d{2})(?=\s*/)")
_SMUDGED_ITEM = re.compile(r"^\W{0,2}N?[oO0]\W{1,4}(\d[\dIl.,~\s]{0,7}[A-Z]?)\s*-\s*([\dIlL][~.\s]{0,2}\d)\s*(?=/)")
# an item that starts in the middle of a line, after the note or heading before it: '(TABLED) No. 83-26 / Authorize and
# approve 2025 appropriation reserves' (2026-04-07 p.3), 'Public Hearing: No. 100-16 / Budget Adoption' (2016-05-17
# p.2). ('Amend Resolution No. 99-15 to ...' and 'Raffle License No. 3-10/Nutley Music Boosters' name another number.)
_ITEM_MIDLINE = re.compile(r"(?<=[):])\s+(?=No\.\s*\d{1,3}[A-Z]?\s*-\s*\d{2}\s*/\s*[A-Z])")


_BARE_ITEM = re.compile(r"^(?:Resolution\s+)?(\d{1,3}[A-Z]?)\s*-\s*(\d{2})\s*/\s*(?=[A-Z])")


def _clean_item_number(ln: str) -> str:
    """An agenda item's number the scan smudged: ',o. 118-I 4/Honor & Congratulate' and 'No~. 112 -1~4/Award o f
    Pro.-f' (2014-05-20 p.2), 'No.. 27.2 -14/Authorize Issue of Duplicate Tax Sale Certificates' (2014-11-25 p.2)."""
    m = _SMUDGED_ITEM.match(ln)
    if not m or _RES_ITEM.match(ln):
        return ln
    num, yy = (re.sub(r"[.,~\s]", "", g).replace("I", "1").replace("l", "1") for g in m.groups())
    return f"No. {num}-{yy}{ln[m.end():]}" if re.fullmatch(r"\d{1,3}[A-Z]?", num) else ln


_SMUDGED_SPONSOR = re.compile(r"(comm?iss?ioner|mayor|deputymayor)([a-z]{0,8})"
                              r"(cocchiola|evans|kelly|orechio|petracco|rogers|scarpelli|tucci)(iii)?")


def _clean_sponsor_heading(ln: str) -> str:
    """The heading over a commissioner's resolutions where the scan broke it: 'Com.i sioner Scarpelli (5):' (2014-10-21),
    'Commissioner Tu cci: (2) ~ ~' (2016-09-20), 'Commissioner Evans :( 3)' (2016-02-02), 'Commissioner Thomas Evans:
    5)' (2025-07-01). The line must hold nothing else."""
    if len(ln) > 60 or ln == ln.upper() or _SPONSOR.match(ln) or _SPONSOR_BARE.match(ln):
        return ln
    m = _SMUDGED_SPONSOR.fullmatch(re.sub(r"[^A-Za-z]", "", ln).lower())
    title = {"mayor": "Mayor", "deputymayor": "Deputy Mayor"}.get(m.group(1), "Commissioner") if m else ""
    return f"{title} {m.group(3).title()}: ({''.join(re.findall(r'[0-9]', ln))})" if m else ln


def _broken_resolutions_heading(ln: str) -> bool:
    """'ESO UTIONS: \u00b7 \u00b7 \u00b7' (2015-11-23_minutes_Minutes_4ac7be.pdf p.97)."""
    letters = re.sub(r"[^A-Za-z]", "", ln)
    return (":" in ln and len(ln) < 40 and letters.isupper() and 9 <= len(letters) <= 11 and letters != "RESOLUTIONS"
            and difflib.SequenceMatcher(None, letters, "RESOLUTIONS").ratio() >= 0.85)


def parse_agenda(pages: list[PageText]) -> list[AgendaItem]:
    lines: list[tuple[int, str]] = []
    for p in pages:
        for ln in p.text.splitlines():
            # bullets, including the symbol fonts' private-use ones (U+F076 starts 1,521 lines of the 2016-2026
            # agendas: '\uf076 Resolution No. 90-20 / Introduction by Commissioner Joseph P. Scarpelli', 2020-05-19 p.2)
            ln = _BULLETS.sub("", ln.strip()).strip()
            # 'No. 58/12/Authorize Award of Contract/Reliance Graphics, Inc.' (2012-02-21), 'No. 31/14/Award
            # Professional Services Contract' (2014-02-04): a slash for the number's hyphen
            ln = _clean_item_number(_SLASHED_NUMBER.sub(r"\1-\2", ln))
            # a heading's count in a bracket the scan bent: 'RESOLUTIONS: (23}' (2025-12-02), 'Commissioner Mauro G.
            # Tucci: (3}' (2025-07-01), 'ORDINANCE PUBLIC HEARINGS: {1)' (2014-04-01)
            ln = re.sub(r"[({\[](\d{1,2})[)}\]](?=:?\s*$)", r"(\1)", ln)
            ln = re.sub(r"(?i)^(RESOLUTIONS\s*:?)\s*[({\[]\s*\d{1,3}\W?$", r"\1 (0)", ln)      # '{111' for '(11)', 2014-04-01
            ln = _clean_sponsor_heading(ln)
            lines += [(p.page_number, part) for part in _ITEM_MIDLINE.split(ln) if part and not _AGENDA_NOISE.match(part)]

    # the year of the agenda's own numbers; an item whose 'No.' was left off has it too: '49-18 / Special Ruling to
    # Permit Renewal ...' (2018-02-20 p.3), 'Resolution 185-21/ Rescind Resolution No. 173-21' (2021-08-03 p.2)
    years = [m.group(2) for _, ln in lines if (m := _RES_ITEM.match(ln))]
    year = max(set(years), key=years.count) if years else ""
    said = ""                    # the last line with words on it
    for k, (pg, ln) in enumerate(lines):
        # (not '... Opened on August 12,' + '20-15/Authorize Rebid for Said Project', the year 2015 split by the scan,
        # 2015-08-18_minutes_Minutes_8459d9.pdf p.22)
        if (m := _BARE_ITEM.match(ln)) and m.group(2) == year and not said.endswith(","):
            lines[k] = (pg, f"No. {m.group(1)}-{year} / {ln[m.end():]}")
        said = ln if re.search(r"\w", ln) else said

    items: list[AgendaItem] = []
    section = ""
    sponsor = ""
    cur: AgendaItem | None = None
    who = ""                     # the sponsor words of the current ordinance item, which may run on to the next line

    def flush() -> None:
        nonlocal cur
        # 'No. 000-25 / Authorize the payment of $50,000 ... TABLED' (2025-12-02 p.4): an item not yet given a number
        if cur and not re.match(r"RES 0[A-Z]?-", cur.measure_id):
            cur.description = re.sub(r"\s+", " ", cur.description).strip(" /")
            # specks the scan read as marks after the last word: '... Basketball Team , ~. : ~~~' (2014-05-20)
            cur.description = re.sub(r"(?:\s+[^\w\s\"”)$]+|[,~]{2,})+$", "", cur.description)
            items.append(cur)
        cur = None

    labelled, taken = _labelled_resolutions(lines)
    for idx, (page, ln) in enumerate(lines):
        up = ln.upper()
        if idx in labelled:
            flush()
            if labelled[idx].measure_id not in {i.measure_id for i in items if i.item_type == "resolution"}:
                cur = labelled[idx]
                flush()
            continue
        if idx in taken:
            continue
        if re.match(r"(?i)MEETING\s+OPEN(?:ED)?\s+TO\s+THE\s+PUBLIC\b", ln):      # '... (5 MINUTES):'
            flush()
            section = ""
            continue
        if _broken_resolutions_heading(ln):
            flush()
            section = "resolution"
            continue
        if (_SECTION.match(ln) or _ORD_SECTION_BARE.match(ln) or _RES_SECTION_BARE.match(ln)) and not _ORD_ITEM.match(ln):
            flush()
            if "INTRODUCTION" in up:
                section = "ordinance_intro"
            elif "SECOND READING" in up or ("PUBLIC HEARING" in up and not up.startswith("RESOLUTION")):
                # 'PUBLIC HEARINGS: (1)' (2008-2009) and 'ORDINANCE PUBLIC HEARINGS: (4)' (2011-2015) are the
                # ordinances up for second reading, public hearing and adoption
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
        elif (m := _RES_ITEM.match(ln)) and "/" in ln[:m.start(3)] and m.group(2) == year:
            # listed elsewhere: the budget's adoption with the public hearings (2018-04-17) or under '2026 MUNICIPAL
            # BUDGET' (2026-06-04), a special meeting's 'BOARD OF COMMISSIONERS RESOLUTIONS:' (2015-09-23)
            flush()
            cur = AgendaItem(res_id(m.group(1), m.group(2)), "resolution", "", m.group(3), page)
            continue
        if section.startswith("ordinance"):
            m = _ORD_ITEM.match(ln)
            if m:
                flush()
                # a note on the line ('(TABLED)', '(ORDINANCE NOT INTRODUCED)') says what became of the ordinance
                notes = " ".join(re.findall(r"\([^)]*\)", m.group(2)))
                who = m.group(2)
                cur = AgendaItem(f"ORD {m.group(1)}", section, _sponsor_names(who), notes, page)
                continue
            m = _ORD_ITEM_SPONSOR_FIRST.match(ln)
            if m:
                flush()
                who = re.sub(r"(?i)^BOARD\s+OF\s+COMMIS+IONERS\s*(?:/\s*READ\s+BY\b)?", "", m.group("who"))
                cur = AgendaItem(f"ORD {m.group('no')}", section, _sponsor_names(who), m.group("rest"), page)
                continue
            if _ORD_SECTION_OTHER.match(ln):
                flush()
                continue
            if (cur and not _ORD_TITLE_START.match(ln) and not re.sub(r"\([^)]*\)", "", cur.description).strip()
                    and (_SPONSOR_RUN_ON.search(ln) or re.search(r"(?:\bAND|,|&)\s*$", who, re.I))):
                who += " " + ln
                cur.sponsor = _sponsor_names(who)
                continue
        if cur:
            cur.description += " " + ln
    flush()
    return items


# ---------------------------------------------------------------------------
# Certified Record-of-Vote grid reader
# ---------------------------------------------------------------------------

GRID_TRIGGER = re.compile(r"Record of|Absent\s*/\s*Excused|Not Voting", re.I)
# The words of the vote table itself: 'Absent/Excused' alone is also said at roll calls and printed in the adoption notices
_GRID_ON_PAGE = re.compile(r"Record\s*of\s*Vote|\bNot\s+Voting\b", re.I)
INK_THRESHOLD = 0.0025


@dataclass
class GridRead:
    page_number: int
    columns: list[str]                       # surnames, left to right
    marks: dict[str, list[VoteValue]]        # surname -> values marked
    blank: bool
    notes: dict[str, str] = field(default_factory=dict)    # surname -> what the clerk typed beside the mark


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


def _longest_span(mask: np.ndarray) -> tuple[int, int] | None:
    """First and last index of the longest run of True values in a 1-D boolean array."""
    d = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
    if not len(starts):
        return None
    i = int(np.argmax(ends - starts))
    return int(starts[i]), int(ends[i]) - 1


_MEMBER_HEADER = re.compile(r"commiss|\bmay[eo]r\b", re.I)


def _headed_by_member(text: str, roster: frozenset[str] | set[str] = frozenset()) -> bool:
    """Whether a column's heading is a member's: 'Commissioner' or 'Mayor' as printed, or as the scans' heavy or thin
    type is misread ('Conunissioner Evans', 'Cormnissioner Tucci', 'Comiussio ner Evans': 2010-2012 forms); or it
    holds the surname of someone on the Board, whatever became of the title ('Ivkayor John V. Kelly, IIT (Via Zoom)',
    2026-05-19: the Mayor's column had been left out of eight forms)."""
    if _MEMBER_HEADER.search(text):
        return True
    words = re.findall(r"[A-Za-z]+", text.lower())
    if any(len(w) >= 8 and difflib.SequenceMatcher(None, w, "commissioner").ratio() >= 0.7
           for w in words + [a + b for a, b in zip(words, words[1:])]):
        return True
    names = [n.lower() for n in roster]
    return any(len(w) >= 4 and difflib.get_close_matches(w, names, n=1, cutoff=0.8) for w in words)


def _outer_borders(image, dark: np.ndarray, hl: list[int], vl: list[int],
                   roster: frozenset[str] | set[str] = frozenset()) -> list[int]:
    """Add a table's outer border where it was printed too faintly to be found as a ruled line.

    On the 2012-2014 forms the left border is broken (later ones by a hole punch), so the first column found was a
    member's ('Commissioner Rogers', 'Commissioner John V. Kelly, III'), which was then read as the row labels and
    that member's votes were lost. The top rule still runs
    from edge to edge: its end stands in for the border, but only when the cell between it and the first (or
    last) line found is headed by a member -- never for an empty margin or the 'Record of Vote' label column."""
    import pytesseract

    if len(vl) < 2 or len(hl) < 2:
        return vl
    # a band, not a row: a scan tilted by a few pixels across the page splits the rule between rows
    band = max(15, dark.shape[0] // 150)
    span = _longest_span(_dilate(dark[max(0, hl[0] - band): hl[0] + band + 1].any(axis=0)[None, :], 3, axis=1)[0])
    if span is None:
        return vl
    left, right = span

    def headed_by_member(x0: int, x1: int) -> bool:
        cell = image.crop((x0 + 6, hl[0] + 6, max(x0 + 7, x1 - 6), max(hl[0] + 7, hl[1] - 6)))
        return _headed_by_member(pytesseract.image_to_string(cell, config="--psm 6"), roster)

    out = list(vl)
    if out[0] - left > 40 and headed_by_member(out[0], out[1]):
        out.insert(0, left)
    if right - out[-1] > 40 and headed_by_member(out[-1], right):
        out.append(right)
    return out


def _lost_lines(band: np.ndarray, vl: list[int]) -> list[int]:
    """The columns' ruled lines with one that the scan broke put back. A hole punch or the clerk's signature through
    the line right of the row labels had left that line out, so 'Commissioner Rogers' and his mark were read as part
    of the labels (2013-02-05 p.81, 2013-06-04 p.77, 2014-08-05 p.211, 2014-11-25 p.75). The members' columns are
    of one width: a gap of nearly two of them holds a line, which stands where its longest traces are."""
    if len(vl) < 5:
        return vl
    wide = float(np.median(np.diff(vl)[1:]))
    out = [vl[0]]
    for a, b in zip(vl, vl[1:]):
        if 1.7 * wide < b - a < 2.6 * wide:
            near = int(b - wide)
            lo, hi = max(a + 10, near - int(0.2 * wide)), min(b - 10, near + int(0.2 * wide))
            runs = _longest_run(band.T[lo:hi])
            out.append(lo + int(np.argmax(runs)) if runs.max() > 0.25 * band.shape[0] else near)
        out.append(b)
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


_VOTE_ROWS = (VoteValue.AYE, VoteValue.NAY, VoteValue.ABSTAIN, VoteValue.ABSENT)      # as the forms print them
_ROW_LABELS = dict(zip(_VOTE_ROWS, ("Yes", "No", "Not Voting", "Absent/Excused")))


def _ruled_rows(dark: np.ndarray) -> list[list[int]]:
    """Runs of five or more ruled lines with a table's row spacing, top to bottom of the page.

    Ruled lines are long continuous dark runs (text never is). A small dilation tolerates scan skew and broken
    strokes."""
    H, W = dark.shape
    hrun = _longest_run(_dilate(_dilate(dark, 2, axis=0), 3, axis=1))
    seqs: list[list[int]] = []
    cur: list[int] = []
    for y in _runs(np.where(hrun > 0.45 * W)[0], gap=max(3, H // 400)):
        if cur and not (25 <= y - cur[-1] <= 0.15 * H):
            seqs.append(cur)
            cur = []
        cur.append(y)
    seqs.append(cur)
    return [q for q in seqs if len(q) >= 5]


def _vote_rows(seqs: list[list[int]], height: int) -> Iterator[tuple[list[int], bool, bool]]:
    """The lines a vote table may stand on, most likely first; whether they must prove it by their row labels, and
    whether the last of those must read Absent/Excused.

    Each run of lines as found, the lowest first. A run of just five may be a table whose bottom rule the scan lost:
    the row below it is part of the table when it is labelled Absent/Excused. (67 forms of 2010-2013 had been read
    without that row, and the members marked absent in it reported as columns left blank.) Then any six lines in a
    row: a table just above (a raffle list, a budget transfer, the licences on 2026-06-16 p.13) or a rule of the page
    heading runs on into the vote table's lines. Then five lines with the outer one put back that the scan lost: the
    bottom rule cut off at the foot of the page (2010-09-07 p.42) or a faint top rule (2021-04-20 p.1)."""
    def with_bottom(five: list[int]) -> list[int] | None:
        row = int(np.median(np.diff(five[1:])))
        return five + [min(height - 1, five[-1] + row)] if five[-1] + row // 2 < height else None

    for hl in reversed(seqs):
        if len(hl) == 5 and (six := with_bottom(hl)):
            yield six, True, True
        yield hl, False, False
    for hl in reversed(seqs):
        if len(hl) > 6:
            for k in range(len(hl) - 6, -1, -1):
                yield hl[k:k + 6], True, False
    for hl in reversed(seqs):
        for five in ([hl] if len(hl) == 5 else [hl[-5:], hl[:5]]):
            if six := with_bottom(five):
                yield six, True, False
            row = int(np.median(np.diff(five)))
            yield [max(0, five[0] - int(1.6 * row))] + five, True, False


# What the clerk types beside a member's mark: 'Via Phone', 'Exited at 7:50 PM', 'ABSTAINED DUE TO CONFLICT', 'RECUSED',
# 'Stepped Away', 'NOT PRESENT IN EXECUTIVE SESSION', 'Excused from 8:45PM to 8:52PM', '(From 7:11 to 7:18 PM)'
_NOTE_WORDS = re.compile(r"(?i)\bvia\b|phone|video|zoom|conf|abst|recus|exit|\bleft\b|excused|arriv|stepped|away|"
                         r"present|session|\d[:.]\s?\d\d")
_NOTE_ABSTAINED = re.compile(r"(?i)\babst|recus|\bconfl\w*ct")
_NOTE_AWAY = re.compile(r"(?i)stepped|\bleft\b|\bexit|excused|\babsent")


def _cell_note(image, dark: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> str:
    """The words typed in a cell of the vote table beside or instead of the X ('' when there are none)."""
    import pytesseract

    ink = np.where(dark[y0 + 8: y1 - 8, x0 + 10: x1 - 10].any(axis=0))[0]
    if not len(ink) or ink[-1] - ink[0] < 0.25 * (x1 - x0):
        return ""                                                    # an X alone
    cell = image.crop((x0 + 5, y0 + 4, x1 - 5, y1 - 3))
    text = pytesseract.image_to_string(cell.resize((cell.width * 2, cell.height * 2)), config="--psm 6")
    text = re.sub(r"\s+", " ", re.sub(r"[|_~\[\]{}]", " ", text)).strip(" .,:;'\"-")
    text = _tidy_note(text)
    return text if _NOTE_WORDS.search(text) else ""


def _tidy_note(text: str) -> str:
    """A cell's note without the X beside it, however the X was read: 'XX Via Phone', '»¢ Via Video Conference'."""
    text = re.sub(r"(?i)^(?:(?:[xo]+|[^\sA-Za-z(]+|[a-z](?=\s+via\b))(?:\s+|$))+(?=\S)", "", text.strip())
    text = re.sub(r"(?i)(?<=\S)\s+(?:x+|[^\sA-Za-z0-9).]+\s*\d?)$", "", text)
    text = re.sub(r"(?i)\bmeeting\S?@+", "meeting @", re.sub(r"(?i)^x+(?=\s*\()", "", text))
    return re.sub(r"(?i)\babst\s+ained\b", "ABSTAINED", text).strip(" -")


# A note under the vote table: '* Mayor Kelly abstained to license numbers 0716-31-030-002 and 0716-31-035-002.'
_GRID_FOOTNOTE = re.compile(r"\*\s*(?P<said>(?P<who>(?:Mayor|Commissioner)\s+[A-Z][A-Za-z. ]{2,30}?)\s+(?:abstain|recus)ed\b"
                            r"[^*]{0,300}?\.)(?=\s|$)")


def _noted_vote(value: VoteValue, note: str) -> VoteValue:
    """A mark as the clerk's note beside it explains it. 'ABSTAINED DUE TO CONFLICT' and 'X (Due to Conflict)', typed
    in the Absent/Excused row for a member who was at the meeting (Cocchiola, 2010-12-30 p.62 and 2011-10-18 p.69),
    are abstentions; 'Stepped Away', typed in the Not Voting row (Tucci, 2017-08-15 p.3), is an absence."""
    if value in (VoteValue.ABSTAIN, VoteValue.ABSENT) and _NOTE_ABSTAINED.search(note):
        return VoteValue.ABSTAIN
    if value == VoteValue.ABSTAIN and _NOTE_AWAY.search(note):
        return VoteValue.ABSENT
    return value


def _off_centre_mark(dark: np.ndarray, x0: int, x1: int, rows: list[tuple[int, int]]) -> int | None:
    """The one row of a member's column with an X typed off the middle of its cell, where the usual look at the middle
    finds nothing (Mayor Cocchiola's stands against the left border, 2010-11-23 p.217 and 218)."""
    found = []
    for i, (y0, y1) in enumerate(rows):
        cell = dark[y0 + 7: y1 - 6, x0 + 7: x1 - 7]
        if not cell.size:
            continue
        ink = _runs(np.where(cell.any(axis=0))[0], gap=3)
        for c in ink:                                               # the centres of the runs of inked columns
            part = cell[:, max(0, c - 14): c + 15]
            high = np.where(part.any(axis=1))[0]
            if part.sum() >= 60 and len(high) and high[-1] - high[0] >= 10:
                found.append(i)
                break
    return found[0] if len(found) == 1 else None


def _read_table(image, dark: np.ndarray, hl: list[int], proved: bool, roster: set[str], page_number: int,
                exact_roster: bool, last_row: bool = False) -> GridRead | None:
    """The vote table standing on the ruled lines ``hl``, or None when they are not a vote table's. ``proved``: at
    least two row labels must read as the form's own, in its order, and none as anything else; ``last_row``: the last
    of them must read Absent/Excused."""
    import pytesseract

    H, W = dark.shape
    top, bot = hl[0], hl[-1]
    band = _dilate(_dilate(dark[top:bot], 2, axis=1), 3, axis=0)
    vl = _runs(np.where(_longest_run(band.T) > 0.8 * (bot - top))[0], gap=max(3, W // 400))
    if proved and not 5 <= len(vl) <= 9:
        return None
    vl = _lost_lines(band, _outer_borders(image, dark, hl, vl, roster))
    if len(vl) < 3:
        return None

    def crop(x0: int, y0: int, x1: int, y1: int, pad: int = 6):
        return image.crop((x0 + pad, y0 + pad, max(x0 + pad + 1, x1 - pad), max(y0 + pad + 1, y1 - pad)))

    # Row labels (first column) must read as Yes / No / Not Voting / Absent.
    row_values: list[VoteValue | None] = []
    for r in range(1, len(hl) - 1):
        txt = pytesseract.image_to_string(crop(vl[0], hl[r], vl[1], hl[r + 1]), config="--psm 7")
        row_values.append(_label_value(txt))
    known = [v for v in row_values if v]
    if proved:
        if len(known) < 2 or len(row_values) != 4 or any(v and v != w for v, w in zip(row_values, _VOTE_ROWS)):
            return None
        if last_row and row_values[-1] is None:
            return None
        row_values = list(_VOTE_ROWS)
    elif len(known) < 2:
        if len(hl) - 2 != 4:
            return None
        row_values = list(_VOTE_ROWS)          # standard 4-row layout but labels unreadable
    elif len(row_values) == 4 and all(v in (None, w) for v, w in zip(row_values, _VOTE_ROWS)):
        row_values = list(_VOTE_ROWS)          # one label lost in the scan: 'Yes', 2013-02-19 p.74 and 79

    cols: list[str] = []
    for c in range(1, len(vl) - 1):
        txt = pytesseract.image_to_string(crop(vl[c], hl[0], vl[c + 1], hl[1]), config="--psm 6")
        cols.append((surname(txt.replace("\n", " ")) or "?") if _headed_by_member(txt, roster) else "")
    if sum(1 for c in cols if c) < 3:
        return None
    cols = resolve_grid_columns(cols, roster, exact_roster)

    marks: dict[str, list[VoteValue]] = {}
    notes: dict[str, str] = {}
    for ci, name in enumerate(cols, start=1):
        if not name:
            continue
        vals: list[VoteValue] = []
        for ri in range(1, len(hl) - 1):
            y0, y1, x0, x1 = hl[ri], hl[ri + 1], vl[ci], vl[ci + 1]
            # Marks are centred; measuring only the middle of the cell keeps skewed
            # borders and stray signature strokes out.
            my, mx = (y1 - y0) // 5, (x1 - x0) // 4
            cell = dark[y0 + my: y1 - my, x0 + mx: x1 - mx]
            value = row_values[ri - 1]
            if cell.size and cell.mean() > INK_THRESHOLD and value:
                if note := _cell_note(image, dark, x0, y0, x1, y1):
                    notes[name] = f"{notes[name]} {note}" if name in notes else note
                    value = _noted_vote(value, note)
                vals.append(value)
        marks[name] = vals
    if sum(1 for v in marks.values() if len(v) == 1) >= 3:
        for ci, name in enumerate(cols, start=1):
            if name and not marks[name]:
                row = _off_centre_mark(dark, vl[ci], vl[ci + 1], list(zip(hl[1:], hl[2:])))
                if row is not None and row_values[row]:
                    marks[name] = [row_values[row]]
    return GridRead(page_number, [c for c in cols if c], marks, not any(marks.values()), notes)


def _levelled(image, dark: np.ndarray):
    """A tilted scan turned until its ruled lines run level (the 2018-2025 packets are up to two degrees off, so
    that no row of pixels follows a line far enough to show it), or None when it shows no table or no tilt."""
    small = dark[: dark.shape[0] // 4 * 4, : dark.shape[1] // 4 * 4]
    small = _dilate(small.reshape(small.shape[0] // 4, 4, -1, 4).any(axis=(1, 3)), 1, axis=0)
    h, w = small.shape
    rows, cols = np.arange(h)[:, None], np.arange(w)[None, :]

    def dark_runs(angle: float) -> np.ndarray:
        """The longest dark run in each row of pixels when the page is turned by this angle."""
        y = rows + np.round(np.tan(np.radians(angle)) * (cols - w / 2)).astype(int)
        return _longest_run(small[y.clip(0, h - 1), cols])

    runs = {float(a): dark_runs(a) for a in np.arange(-2.4, 2.41, 0.15)}
    best = max(runs, key=lambda a: np.sort(runs[a])[-24:].sum())
    if abs(best) < 0.1 or len(_runs(np.where(runs[best] > 0.45 * w)[0], gap=3)) < 5:
        return None
    return image.convert("L").rotate(best, resample=2, fillcolor=255)                # 2: bilinear


def read_vote_grid(image, roster: set[str] | None = None, page_number: int = 0,
                   exact_roster: bool = False) -> GridRead | None:
    """Locate a Record-of-Vote table in a page image and read its marks and the clerk's notes in its cells.

    Returns None if no table that passes validation is found.
    """
    for turned in (False, True):
        gray = np.asarray(image.convert("L"))
        dark = gray < _ink_threshold(gray)
        for hl, proved, last_row in _vote_rows(_ruled_rows(dark), dark.shape[0]):
            grid = _read_table(image, dark, hl, proved, roster or set(), page_number, exact_roster, last_row)
            if grid is not None:
                return grid
        if turned or (image := _levelled(image, dark)) is None:
            return None
    return None


# ---------------------------------------------------------------------------
# Certified documents (resolutions / adopted ordinances)
# ---------------------------------------------------------------------------

_RES_HEADER = re.compile(r"\bNo\.?\s*[:#]?\s*(\d{1,3}[A-Z]?)\s*-\s*(\d{2})\b")
# OCR reads a form number's ones and zeros as letters, sometimes with a space between: 'No. I I0-18' is
# No. 110-18 (2018-04-17 packet p.12), which had been filed under the resolution before it. Only a number with
# at least one real digit is read this way.
_OCR_RES_NO = re.compile(r"(\bNo\.?\s*[:#]?\s*)((?=[0-9Il|Oo ]*\d)[0-9Il|Oo](?:[0-9Il|Oo]| (?=[0-9Il|Oo]))*)(\s*-\s*\d{2}\b)")
_OCR_DIGITS = str.maketrans("Il|Oo", "11100")


def fix_ocr_form_number(text: str) -> str:
    """'No. I I0-18' -> 'No. 110-18'; anything else unchanged."""
    return _OCR_RES_NO.sub(lambda m: m.group(1) + m.group(2).translate(_OCR_DIGITS).replace(" ", "") + m.group(3), text)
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
    roll_call_seq: int | None = None        # the transcript roll call it belongs to, where there is one


@dataclass
class CertifiedResult:
    votes: list[CertifiedVote] = field(default_factory=list)
    exceptions: list[Exception_] = field(default_factory=list)
    titles: dict[str, str] = field(default_factory=dict)
    cert_dates: dict[str, dt.date] = field(default_factory=dict)   # measure -> "meeting held" date
    continued: set[str] = field(default_factory=set)               # certified at a continued meeting


_FORM_START = re.compile(r"\bRESOLUTION\s+(?!INTRODUCED)[A-Z][A-Z]+\s+[A-Z]|(?i:\bWHEREAS\b|\bBE\s+IT\b"
                         r"|\bTHAT\s+it\s+is\s+hereby\b)")
# a sentence's end: not the '.' of 'Total: $18,718.70', a list's '1.', an initial ('Joseph P. Scarpelli') or an
# abbreviation ('refunded to Mr. ...', 'the provision of R.S. 40A:4-58'); or the start of the next clause
_SENTENCE_END = re.compile(r"(?<!\s[A-Za-z0-9])(?<!\sMr)(?<!\sMrs)(?<!\sMs)(?<!\sDr)(?<!\sNo)(?<!\sSt)(?<!\sCo)(?<!\sInc)"
                           r"(?<!\sEsq)(?<!\.[A-Z])[.;](?!\d)|\s+(?=(?:NOW,? THEREFORE,? )?BE IT FURTHER)"
                           r"|\s+(?=I,[^.]{0,40}Township Clerk)")


def _resolution_title(text_after_header: str) -> str:
    """What a signed form says it is about: its title in capitals, else what it resolves, else its first words."""
    t = re.sub(r"\s+", " ", text_after_header).strip()
    start = _FORM_START.search(t)
    t = t[start.start():] if start else t
    m = re.match(r"(RESOLUTION [A-Z][A-Z ,'&()-]{10,200}?)(?=\s+(?:WHEREAS|BE IT|NOW|THIS|I)\b|[^A-Z ,'&()-]|$)", t)
    if m:
        return m.group(1).strip()[:240]
    m = re.search(r"(?:NOW,? THEREFORE,? )?BE IT\.? RESOLVED.{20,}|^THAT it is hereby.{20,}", t, re.I)
    if m:
        clause = m.group(0)[:240]
        end = _SENTENCE_END.search(clause, 40)
        if end:
            return clause[:end.end()].strip()
        return clause if len(m.group(0)) <= 240 else clause.rsplit(" ", 1)[0]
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


_CERT_LEAD = re.compile(r"(?i)hereby\s+certif|\bforegoing\b|\btru\w{0,2}\W{0,3}co\W?p?\W?y\b")


def parse_certification_date(text: str, pattern: re.Pattern[str] | None = None) -> dt.date | None:
    """'I, ... do hereby certify that the foregoing is a true copy of a resolution adopted ... at a regular meeting
    held October 6. 2026' -> date(2026, 10, 6). A meeting the resolution itself cites is never the certification's:
    RES 23-13 (Jan 15, 2013), whose own date is unreadable, renews a contract awarded 'at a meeting held May 4,
    2010', and had been read as voted by the Board of 2010."""
    rx = pattern or _CERT_DATE
    # a filled-in blank the scan reads with its rule: 'meeting held __ M_ar_c_h_1_3 ,~2_0_1_7 __' (RES 69-17, 2017)
    m = None
    for t in (text, re.sub(r"[_~]+", "", text)):
        found = list(rx.finditer(t))
        if pattern is None and _CERT_LEAD.search(t):
            found = [f for f in found if _CERT_LEAD.search(t[max(0, f.start() - 260): f.start()])][-1:]
        if found:
            m = found[0]
            break
    if not m:
        return None
    month = difflib.get_close_matches(m.group(1).lower(), list(_MONTHS), n=1, cutoff=0.7)
    if not month:
        return None
    try:
        return dt.date(int(m.group(3)), _MONTHS[month[0]], int(m.group(2)))
    except ValueError:
        return None


# A resolution form's own number is the last one on its "Seconded by" line:
#   'Seconded by: Commissioner Mauro G. Tucci No. 168-25'.
# Scans garble the label ('econded by:', 'S econ ded by:', 'Secoryded by:', 2017-2019) and the number: a stray mark
# after the year ('168-258', 2025-07-01 p.5), ones read as letters or brackets ('No. 145-2]', 'No I 69-l 9',
# 'No. r 27-1 8'), '&5-25' for 85-25, the hyphen lost ('Now 2926'), or no 'No.' at all ('Tucci 239-16').
# Numbers further down a form are never taken for its own: 'WHEREAS, Resolution No. 216-16 ...' (2016-10-04
# p.9) and a raffle licence's 'License No. 17-21' (2021-06-15 p.22) both had been, filing the form's votes
# under another resolution.
# (letters lost or changed at its start: '0econded by:', 'Jconded by:', 'LJeconded by:', 2013-02-19 p.79, 2014-03-18 p.105)
_SECONDED_LINE = re.compile(r"(?im)^[^\n]{0,24}?(?:\bs?\s?e|\w{0,2}e?)\s?c\s?o\s?(?:n|ry|rn)\s?d\s?e\s?d"
                            r"(?=\s*(?:b\s?y\b|:|C\w*\s*o\s*m|Mayor|Deputy))([^\n]*)")
_INTRODUCED_LINE = re.compile(r"(?im)^[\W_]{0,15}Introduced\s*by\b")
_FORM_ONE = "Il|!])}trJji"                          # what a scan makes of a printed 1
_FORM_OCR = str.maketrans(_FORM_ONE + "OoBZz&", "1" * len(_FORM_ONE) + "00822" + "8")
_FORM_AMBIG = {"s": "35", "S": "35"}                # 'I s6-I 9' is 156-19, '3s0-18' is 330-18
_FORM_CH = r"[0-9" + re.escape(_FORM_ONE) + r"OoBZz&sS]"
_FORM_NO = re.compile(r"(?<![A-Za-z0-9])(?P<num>" + _FORM_CH + r"(?:[ ]?" + _FORM_CH + r"){0,2}[A-H]?)"
                      r"(?P<sep>[\s_]*(?:[-\u2013\u2014~]|[.,:;\u00b7]{1,3})[\s_]*)"
                      r"(?P<yy>" + _FORM_CH + r"(?:[ ]?" + _FORM_CH + r")?)(?P<extra>[0-9])?(?![0-9])")
_FORM_NO_GLUED = re.compile(r"\bN[ow.,]{1,3}\s*(\d{1,3})(\d{2})(?![0-9])")
_NOW_BEFORE = re.compile(r"\bN[o0]?w\s*$")
_FIELD_LINE = re.compile(r"(?i)\bN\s?[o0]\b|\bN[o0]?w\b|\b[lIi1]\s?/?\s?[Vv]?\s?[oa0]\s?\.|Commission|Mayor")


def _seconded_lines(text: str) -> list[str]:
    """The rest of a form's "Seconded by" line, then the lines below it up to the form's body (at most six):
    a scan can put the seconder and number several lines down ('Seconded by:' / rules and specks /
    'Commissioner Joseph P. Scarpelli No. 42-16', 2016-02-02 p.9)."""
    m = _SECONDED_LINE.search(text[:900])
    if not m:
        return []
    lines = [m.group(1)]
    for ln in text[m.end():m.end() + 400].split("\n")[1:7]:
        if _FORM_BODY.search(ln):
            break
        lines.append(ln)
    return lines


def _seconded_line(text: str) -> str | None:
    """The form's "Seconded by" field as read: its line, or the first line below it that carries a number."""
    lines = _seconded_lines(text)
    if not lines:
        return None
    return next((ln for ln in lines if re.search(r"\d", ln)), lines[0])


def is_form_start(text: str) -> bool:
    """A page that begins a resolution form: its 'Introduced by' or 'Seconded by' line near the top."""
    return bool(_INTRODUCED_LINE.search(text[:700]) or _SECONDED_LINE.search(text[:900]))


def form_number_reading(text: str, yy: str) -> tuple[list[str], str]:
    """Candidate ids for a form's own number, read from its "Seconded by" line, and how the number reads:
    'printed' (plain digits and the meeting's year: taken as printed), 'repaired' (OCR slips mended; one
    reading or two where a scan's 's' may be a 3 or a 5), 'off_year' (printed with the year before the
    meeting's: 'No. 04-23' on a January 2024 form, 'No. 87-20' in April 2021), or '' (no number)."""
    lines = _seconded_lines(text)
    if not lines:
        return [], ""
    for k, line in enumerate(lines):
        if k and not _FIELD_LINE.search(line):      # a line below the label must still be the seconder's field
            continue
        ids, how = _form_number_on(line, yy)
        if how:
            return ids, how
    return [], ""


_FULL_YEAR = re.compile(r"(?<=\d)([A-H]?\s*-\s*)20(?=\d\d(?!\d))")          # 'No. 280-2015' (2015-09-23 p.20)


def _form_number_on(line: str, yy: str) -> tuple[list[str], str]:
    """form_number_reading for one line of the "Seconded by" field."""
    line = _FULL_YEAR.sub(r"\1", line)
    # Matches may overlap ('o. 53-18' would otherwise read 'o. 53' and lose the number): every start is tried, and
    # the reading that ends last, and among those starts first ('I 39-19', not '39-19'), is the form's number.
    last, pos = None, 0
    while (m := _FORM_NO.search(line, pos)) is not None:
        pos = m.start() + 1
        y2 = re.sub(r"\s", "", m.group("yy")).translate(_FORM_OCR)
        if not re.search(r"\d", m.group("num")):
            continue
        if y2 == yy or (len(y2) == 1 and yy.startswith(y2)) or (y2.isdigit() and int(y2) == (int(yy) - 1) % 100):
            if last is None or m.end() > last[0].end():
                last = (m, y2)
    if last is None:
        g = _FORM_NO_GLUED.search(line)
        if g and g.group(2) == yy:
            return [res_id(g.group(1), yy)], "repaired"
        return [], ""
    m, y2 = last
    raw = re.sub(r"\s", "", m.group("num"))
    nums = [""]
    for ch in raw:
        nums = [n + d for n in nums for d in _FORM_AMBIG.get(ch, ch.translate(_FORM_OCR))]
    nums = [n for n in dict.fromkeys(nums) if re.fullmatch(r"\d{1,3}[A-H]?", n)]
    if not nums:
        return [], ""
    # 'No. 259-19' scanned as 'Now 59-19' (2019-11-07 p.5), 'No. 177-26' as 'Now 77-26': the period and the first
    # digit can become one 'w'. A short number after 'Now'/'Nw' may have lost a leading digit.
    swallowed = bool(_NOW_BEFORE.search(line[:m.start()])) and all(len(n.rstrip("ABCDEFGH")) <= 2 for n in nums)
    if swallowed:
        nums = nums + [d + n for n in nums for d in "123"]
    ids = [res_id(n, yy) for n in nums]
    if y2 != yy and not (len(y2) == 1 and yy.startswith(y2)):
        return ids, "off_year"
    printed = (not swallowed and re.fullmatch(r"\d{1,3}[A-H]?", m.group("num")) and m.group("sep").strip(" _") == "-"
               and re.fullmatch(r"\d ?\d", m.group("yy")) and not m.group("extra"))        # ('No. 222-1 1')
    return ids, "printed" if printed else "repaired"


def _digits_shown(text: str) -> str:
    """The digits a form's number field shows, in order, whatever else the scan made of it: '1484' from 'No. -14-8--4'
    (148-14), '1114' from 'No. f.!11-14' (211-14), '56' from 'No 56-}]' (56-12)."""
    for line in _seconded_lines(text):
        label = list(re.finditer(r"\bN\s?[o0aw]\w?\b\W?", line))
        if label and (digits := re.sub(r"\D", "", _FULL_YEAR.sub(r"\1", line[label[-1].end():][:40]))):
            return digits
    return ""


def _shows(digits: str, mid: str) -> bool:
    """Whether a number's own digits, in order, include those a scan left of it, or begin what it shows ('No.
    -242-S1-2ep tem -- be - r 1 8, 201 -- 2', where the date is run into 242-12)."""
    own = re.sub(r"\D", "", mid)
    left = iter(own)
    return len(own) >= 4 and digits.startswith(own) or all(d in left for d in digits)


# words of every form's heading: they say nothing about what the form is
_BOARD_WORDS = frozenset("mayor deputy commissioner commissioners board joanne cocchiola thomas evans john kelly carmen "
                         "orechio alphonse petracco steven rogers joseph peter scarpelli mauro tucci".split())


def numbered_by_words(form: str, digits: str, known: Mapping[dt.date, set[str]] | None, days: list[dt.date | None],
                      taken: set[str], before: int | None = None, after: int | None = None) -> str | None:
    """The resolution a signed form is, by the agenda's words, when a scan spoilt its number; None when they do not
    settle it.

    'WHEREAS, James Wojtowicz was hired as the Township of Nutley's Superintendent of Buildings ...' (2014-04-01 p.76)
    is what the agenda lists as No. 73-14. The line's particular words must be in the form: three in four, and clearly
    more than any other line's; or half of them where the number fits the ``digits`` shown (_digits_shown) as no
    other line's does, or where the forms filed ``before`` and ``after`` it leave that number. Two or more digits
    that the number does not have rule it out: 'No 56-}]' (2013-04-25 p.151), a 2012 form filed again, is not that
    day's budget. ``taken``: numbers other forms of the packet have; a form that says as much of what one of those
    is about may be a second copy of it."""
    if not isinstance(known, KnownMeasures):
        return None
    shown = digits if len(digits) >= 2 else ""
    if shown and days[0] and before is not None and after is not None and 1 < after - before <= 6:
        # 'Now 8I9-DG' (2023-04-04 p.5) between Nos. 87-23 and 90-23: of 88 and 89, it can only be 89
        fits = [f"RES {n}-{days[0].year % 100:02d}" for n in range(before + 1, after)]
        fits = [m for m in fits if _shows(shown, m)]
        if len(fits) == 1 and fits[0] not in taken:
            return fits[0]
    lines: dict[str, str] = {}
    for day in days:
        lines |= known.lines.get(day, {}) if day else {}
    said = _tokens(form)
    share: dict[str, float] = {}
    for mid, line in lines.items():
        words = _tokens(line) - _GENERIC_AGENDA_WORDS - _BOARD_WORDS
        words -= {p for w in words if w.startswith("$") for p in re.findall(r"\d+", w)} | {"00", "000"}    # its parts
        if len(words & said) >= 2:
            share[mid] = len(words & said) / len(words)
    free = sorted((m for m in share if m not in taken and _shows(shown, m)), key=lambda m: share[m], reverse=True)
    if not free:
        return None
    best = free[0]
    if any(share[m] >= share[best] and _shows(shown, m) for m in taken if m in share):
        return None
    lead = share[best] - (share[free[1]] if len(free) > 1 else 0.0)
    if share[best] >= 0.75 and lead >= 0.2:
        return best
    n = _number_of(best)
    left = n is not None and before is not None and after is not None and before < n < after and after - before <= 4
    alone = bool(shown) and not any(_shows(shown, m) for m in lines if m != best)
    return best if share[best] >= 0.5 and (alone or left and lead >= 0.3) else None


def _number_of(mid: str | None) -> int | None:
    m = re.match(r"RES (\d+)-", mid or "")
    return int(m.group(1)) if m else None


# 'RESOLUTION: 377-25 / CERTIFICATION OF AVAILABILITY OF FUNDS', filed behind a resolution that spends money
_FUNDS_CERTIFICATION = re.compile(r"(?i)\bRESOLUTION\s*:?\s*(?:NO\.?|#)?\s*(\d{1,3})\s*-\s*(\d{2})\b\s*"
                                  r"CERTIFICATION\s+OF\s+(?:THE\s+)?AVAILABILITY")


def page_measures(pages: list[PageText], doc_type: DocumentType, year: int | None = None,
                  attachments: bool = False, known: Mapping[dt.date, set[str]] | None = None,
                  packet_date: dt.date | None = None) -> tuple[dict[int, str], dict[str, str]]:
    """Map each page of a resolutions/ordinance PDF to the measure printed on it.

    A resolution starts on a page whose header has "Introduced by / Seconded by ... No. NNN-YY";
    following pages belong to it until the next form. Returns (page -> measure_id, measure -> title).
    The number is read from the form's "Seconded by" line only, with the packet's year or that of the
    form's own certification line. A number printed plainly is taken as printed. One that needed OCR
    repairs is confirmed by being one of the measures the agenda or minutes of the packet's meeting (or of
    the form's certified meeting) name, or the number next to a plainly printed form before or after it;
    without any such record for the meeting a single repaired reading is taken. A number printed with the
    year before the meeting's must always be confirmed. A form whose number is not confirmed starts an
    unknown item: its vote grid is reported, never credited to the resolution before it.
    """
    out: dict[int, str] = {}
    titles: dict[str, str] = {}
    if doc_type == DocumentType.ORDINANCE or not year or doc_type != DocumentType.RESOLUTION:
        current: str | None = None
        for p in pages:
            if attachments and _is_attachment_page(p):
                current = None
            if doc_type == DocumentType.ORDINANCE:
                m = _ORD_HEADER.search(p.text)
                if m:
                    current = f"ORD {m.group(1)}"
                    titles.setdefault(current, re.sub(r"\s+", " ", p.text[m.end():m.end() + 400]).strip()[:300])
            elif doc_type == DocumentType.RESOLUTION:
                head = fix_ocr_form_number(p.text[:900])
                m = _RES_HEADER.search(head)
                if m and re.search(r"Seconded|Introduced", head, re.I):
                    current = res_id(m.group(1), m.group(2))
                    titles.setdefault(current, _resolution_title(head[m.end():] + p.text[900:1500]))
            if current:
                out[p.page_number] = current
        return out, titles

    yy = f"{year % 100:02d}"
    starts = [i for i, p in enumerate(pages) if is_form_start(p.text) or (attachments and _is_attachment_page(p))]
    forms = []                                  # (first index, end index, candidate ids, how, certified date)
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(pages)
        cert = next((d for q in pages[i:end] if (d := parse_certification_date(q.text))), None)
        ids, how = form_number_reading(pages[i].text, yy)
        cy = f"{cert.year % 100:02d}" if cert else None
        if cy and cy != yy and how in ("", "off_year"):
            ids, how = form_number_reading(pages[i].text, cy)   # a form certified in another year
        if how == "":                           # unreadable: its funds certification repeats the number (to be confirmed)
            got = {res_id(m.group(1), m.group(2)) for q in pages[i:end] if (m := _FUNDS_CERTIFICATION.search(q.text[:700]))}
            if len(got) == 1:
                ids, how = sorted(got), "repaired"
        forms.append((i, end, ids, how, cert))
    def records(cert: dt.date | None) -> set[str]:
        if known is None:
            return set()
        ids = set(known.get(packet_date, set())) if packet_date else set()
        ids |= known.get(cert, set()) if cert else set()
        return {x for x in ids if x.startswith("RES ")}

    chosen: dict[int, str | None] = {k: (f[2][0] if f[3] == "printed" else None) for k, f in enumerate(forms)}
    # A repaired reading is confirmed by the meeting's records or by sitting next to a confirmed number (the form
    # before it one lower, or the one after it one higher); each confirmation can confirm its neighbour in turn.
    changed = True
    while changed:
        changed = False
        for k, (i, end, ids, how, cert) in enumerate(forms):
            if chosen[k] or how in ("", "printed"):
                continue
            named = records(cert)
            before = next((_number_of(chosen[j]) for j in range(k - 1, -1, -1) if chosen[j]), None)
            after = next((_number_of(chosen[j]) for j in range(k + 1, len(forms)) if chosen[j]), None)
            ok = [x for x in ids if x in named or (n := _number_of(x)) is not None
                  and (before is not None and n == before + 1 or after is not None and n == after - 1)]
            if len(ok) == 1 or (how == "repaired" and not named and len(ids) == 1 and not ok):
                chosen[k] = ok[0] if ok else ids[0]
                changed = True
    for k, (i, end, ids, how, cert) in enumerate(forms):
        if chosen[k] is None and is_form_start(pages[i].text):
            chosen[k] = numbered_by_words(
                "\n".join(q.text for q in pages[i:end]), _digits_shown(pages[i].text), known,
                [cert] if cert else [packet_date], {m for m in chosen.values() if m},
                next((_number_of(chosen[j]) for j in range(k - 1, -1, -1) if chosen[j]), None),
                next((_number_of(chosen[j]) for j in range(k + 1, len(forms)) if chosen[j]), None))
    for k, (i, end, ids, how, cert) in enumerate(forms):
        mid = chosen[k]
        if mid:
            sec = _SECONDED_LINE.search(pages[i].text[:900])
            titles.setdefault(mid, _resolution_title(pages[i].text[sec.end() if sec else 0:1500]))
            for q in pages[i:end]:
                out[q.page_number] = mid
    return out, titles


def parse_certified_document(
    pdf_path: Path, pages: list[PageText], doc_type: DocumentType, roster: set[str] | None = None,
    dpi: int = 200, year: int | None = None, attachments: bool = False, render: set[int] | None = None,
    page_measure: tuple[dict[int, str], dict[str, str]] | None = None,
    meeting_date: dt.date | None = None, known: Mapping[dt.date, set[str]] | None = None,
    form_days: Mapping[int, tuple[dt.date, bool]] | None = None,
) -> CertifiedResult:
    """Read every Record-of-Vote grid in a resolutions or ordinance PDF.

    Every page is checked for a ruled vote table (cheap line detection; OCR only runs on
    tables found), because OCR'd scans often garble the words "Record of Vote". ``render`` limits
    the image check to those page numbers (minutes packets: pages whose text shows a grid).
    ``form_days``: the sitting that adopted the form a page belongs to, when not the packet's own, and whether it is
    the packet's meeting continued.
    """
    from pdf2image import convert_from_path

    res = CertifiedResult()
    by_eye = forms_read_by_eye().get(pdf_path.name, {})
    pm, res.titles = page_measure or page_measures(pages, doc_type, year, attachments=attachments, known=known,
                                                   packet_date=meeting_date)
    form_line: dict[int, str] = {}          # page -> the "Seconded by" line of the form it belongs to
    line = None
    for p in pages:
        if is_form_start(p.text):
            line = _seconded_line(p.text)
        if line:
            form_line[p.page_number] = re.sub(r"\s+", " ", line).strip(" :_-")[-70:]
    for p in pages:
        if p.page_number in by_eye:
            _store_form_read_by_eye(res, p.page_number, by_eye[p.page_number], meeting_date)
            continue
        if render is not None and p.page_number not in render:
            continue
        current = pm.get(p.page_number)
        cert, continued = (form_days or {}).get(p.page_number) or (
            parse_certification_date(p.text), bool(_CERT_CONTINUED.search(p.text)))
        if cert and meeting_date and abs((cert - meeting_date).days) > 5 * 366:
            cert = None                     # misread: 'October 18, 1011' (2012-04-03 p.162)
        certified = cert
        if cert and meeting_date and current and (yy := re.search(r"-(\d\d)$", current)) and (
                cert.year % 100 != int(yy[1]) == meeting_date.year % 100):
            cert = None                     # a year mistyped, or an older form's page: this form's number is of the packet's year
        other_year = certified if certified != cert else None
        if roster is None:                  # the Board that certified this page (its own date, else the packet's)
            page_roster, exact = grid_roster(cert or meeting_date)
        else:
            page_roster, exact = roster, True
        imgs = convert_from_path(str(pdf_path), dpi=dpi, first_page=p.page_number,
                                 last_page=p.page_number, grayscale=True)
        grid = read_vote_grid(imgs[0], page_roster, p.page_number, exact) if imgs else None
        if grid is None:
            if _GRID_ON_PAGE.search(p.text):
                res.exceptions.append(Exception_(p.page_number, current, None,
                                                 "Record of Vote table not readable", "grid_unreadable"))
            continue
        if current is None:
            seen = f" (the form's number line reads: {form_line[p.page_number]})" if p.page_number in form_line else ""
            res.exceptions.append(Exception_(p.page_number, None, None,
                                             "Vote grid found but measure number not identified" + seen,
                                             "grid_unassigned"))
            continue
        if exact and (gone := sorted({k for n in grid.marks if n.startswith("?") and (k := _former_member(n, page_roster))})):
            # RES 130-21 (2021-06-01 p.14) ends with the last page of a resolution of 2019, vote table and all
            dated = f", certified {certified:%B} {certified.day}, {certified.year}" if certified else ""
            res.exceptions.append(Exception_(
                p.page_number, current, None, f"The vote table is an older form's{dated}: it has a column for "
                f"{', '.join(gone)}, who did not sit on this Board. It does not record this vote.", "grid_of_older_form"))
            continue
        if cert:
            res.cert_dates[current] = cert
            if continued:
                res.continued.add(current)
        elif other_year and meeting_date:
            res.exceptions.append(Exception_(
                p.page_number, current, None, f"Certification line says {other_year:%B} {other_year.day}, {other_year.year}, "
                f"but the form's number is of {meeting_date.year}; using the packet's meeting date {meeting_date.isoformat()}",
                "certification_date_conflict"))
        elif doc_type == DocumentType.ORDINANCE and (adopted := ordinance_adopted_date(p.text)):
            res.cert_dates[current] = adopted        # final passage at a continued meeting
            res.continued.add(current)
        if grid.blank:
            res.exceptions.append(Exception_(p.page_number, current, None,
                                             "Record of Vote table is blank (posted before certification)", "grid_blank"))
            continue
        marked = {n: vals for n, vals in grid.marks.items() if vals}
        if len(marked) < 3 and len(grid.marks) - len(marked) >= 3:
            # filled in ahead of the vote for one member only ('ABSTAIN' for the member a resolution appoints, 2024-05-21;
            # 'Via Zoom teleconference', 2025-09-16 p.17): no record of how anyone voted
            typed = "; ".join(f"{n.lstrip('?')}: " + (f"'{grid.notes[n]}' " if n in grid.notes else "")
                              + f"in the row {_ROW_LABELS[vals[0]]}" for n, vals in marked.items())
            res.exceptions.append(Exception_(p.page_number, current, None, "Record of Vote table filled in for "
                                             f"{typed}; every other column is blank (posted before certification)",
                                             "grid_incomplete"))
            continue
        for name, note in grid.notes.items():
            res.exceptions.append(Exception_(p.page_number, current, name.lstrip("?"), note, "clerk_note"))
        for m in _GRID_FOOTNOTE.finditer(p.text):       # '* Mayor Kelly abstained to license numbers 0716-31-...'
            who = resolve_grid_columns([surname(m.group("who"))], page_roster, False)[0]
            res.exceptions.append(Exception_(p.page_number, current, who if who in page_roster else None,
                                             re.sub(r"\s+", " ", m.group("said")).strip(), "partial_abstention"))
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
        if exact and not any(n.startswith("?") for n in grid.marks):
            for name in sorted(page_roster - set(grid.marks)):
                res.exceptions.append(Exception_(p.page_number, current, name,
                                                 "no column read for this member in the Record of Vote table",
                                                 "grid_column_missing"))
    if page_measure is None:
        _merge_repeated_forms(res)
    return res


# Signed vote tables the reader cannot read, or that are not laid out as the Clerk's usual form (the state's budget
# notice), read from the page's picture: one row each, with each member's mark as "ROGERS AYE; TUCCI ABSENT; ...", what
# is typed beside a mark as "PETRACCO: Exit at 10:16 PM; ...", and what is peculiar about the form.
FORMS_READ_BY_EYE = Path(__file__).resolve().parent / "reference" / "signed_forms_read_by_eye.csv"


@lru_cache(maxsize=4)
def forms_read_by_eye(path: Path = FORMS_READ_BY_EYE) -> dict[str, dict[int, dict[str, str]]]:
    """reference/signed_forms_read_by_eye.csv by source file and page."""
    out: dict[str, dict[int, dict[str, str]]] = {}
    if path.exists():
        with path.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                out.setdefault(row["source_file"], {})[int(row["page_number"])] = row
    return out


def _store_form_read_by_eye(res: CertifiedResult, page: int, row: Mapping[str, str], packet: dt.date | None) -> None:
    """The marks of a form in reference/signed_forms_read_by_eye.csv, as parse_certified_document stores the others."""
    mid, day = row["measure_id"], dt.date.fromisoformat(row["meeting_date"])
    if packet and day != packet:
        res.cert_dates[mid] = day
        res.continued.add(mid)
    if row["title"]:
        res.titles.setdefault(mid, row["title"])
    for part in filter(None, (x.strip() for x in row["marks"].split(";"))):
        name, value = part.rsplit(" ", 1)
        res.votes.append(CertifiedVote(mid, page, name, VoteValue(value)))
    for part in filter(None, (x.strip() for x in row["typed"].split(";"))):
        name, note = part.split(": ", 1)
        res.exceptions.append(Exception_(page, mid, name, note, "clerk_note"))
    if row["peculiar"]:
        res.exceptions.append(Exception_(page, mid, None, row["peculiar"], "form_peculiar"))


def _merge_repeated_forms(res: CertifiedResult) -> None:
    """A packet can carry the same form more than once (2021-09-21: RES 244-21 on p.17 and again on p.32 and
    p.33). Each member's mark is kept once, from the first copy that shows it. A member marked differently on
    two copies is a disagreement: that measure's grids are reported as a grid_conflict and none is stored."""
    pages: dict[str, set[int]] = {}
    for v in res.votes:
        pages.setdefault(v.measure_id, set()).add(v.page_number)
    keep: set[tuple[str, int, str]] = set()
    for mid, pgs in pages.items():
        first: dict[str, CertifiedVote] = {}
        clash = None
        for v in sorted((v for v in res.votes if v.measure_id == mid), key=lambda v: v.page_number):
            if v.commissioner in first and first[v.commissioner].vote != v.vote:
                clash = v
                break
            first.setdefault(v.commissioner, v)
        if clash is not None:
            res.exceptions.append(Exception_(clash.page_number, mid, clash.commissioner,
                                             f"vote grids for {mid} on pages {sorted(pgs)} disagree", "grid_conflict"))
            continue
        keep |= {(mid, v.page_number, v.commissioner) for v in first.values()}
    res.votes = [v for v in res.votes if (v.measure_id, v.page_number, v.commissioner) in keep]


_GRID_TEXT = re.compile(r"record\s*of\s*vot|not\s*voting|absent\s*[/!l1|]?\s*e?x?cused|abs\w*\s*/\s*ex\w*", re.I)
_OCR_DIGIT = "0-9OoIl|"
# The form's number field: 'No. 40-11_oo_oo', 'N o. _98-11_', 'No. 306-10_o', 'No 241-1 O', 'No. 31 3-10' (OCR'd scans).
_FORM_NUMBER = re.compile(r"(?<![A-Za-z0-9])(?P<num>[0-9](?:[ ]?[" + _OCR_DIGIT + r"]){0,2}[A-H]?)[\s_]*[-–][\s_]*"
                          r"(?P<yy>[/" + _OCR_DIGIT + r"][ ]?[" + _OCR_DIGIT + r"])(?![0-9])")   # 'No. 201-/3'
_FORM_CLEAN = re.compile(r"\bNo\.?\s*(\d{1,3}[A-H]?)-(\d{2})(?=[\s_]|$)")
_FORM_BODY = re.compile(r"WHEREAS|BE\s+IT\b|NOW,?\s+THEREFORE|\bRESOLUTION\b", re.I)
_BODY_RES_NO = re.compile(r"(?im)(?:\bResolution\s*(?:No\.?|Number|#)\s*|^\s*No\.?\s*)(\d{1,3}[A-H]?)\s*-\s*(\d{2})(?!\d)")


def _ocr_digits(s: str) -> str:
    return re.sub(r"\s", "", s).translate(str.maketrans("OoIl|/", "001111"))


def form_number(text: str, yys: set[str]) -> tuple[str | None, bool]:
    """The resolution number in a filed form's 'Seconded by: ... No. NNN-YY' field, and whether it was
    read cleanly (plain digits right after 'No.'). Only the header line is read, never the body, and the
    two-digit year must be one of ``yys``."""
    head = text[:900]
    sec = re.search(r"Seconded|conded\s+[bh]y\b", head, re.I)
    if not sec:
        return None, False
    seg = head[sec.start(): sec.start() + 260]
    stop = _FORM_BODY.search(seg)
    if stop:
        seg = seg[: stop.start()]
    seg = _FULL_YEAR.sub(r"\1", seg)
    clean = _FORM_CLEAN.search(seg)
    if clean and clean.group(2) in yys:
        return res_id(clean.group(1), clean.group(2)), True
    no = re.search(r"\bN\s?[o0]\b\s?\.?", seg)
    for m in _FORM_NUMBER.finditer(seg[no.end():] if no else seg):
        num, y2 = _ocr_digits(m.group("num")), _ocr_digits(m.group("yy"))
        if re.fullmatch(r"\d{1,3}[A-H]?", num) and y2 in yys:
            return res_id(num, y2), False
    return None, False


class KnownMeasures(dict[dt.date, set[str]]):
    """The measures each meeting is known to have taken up, by date, from records other than its signed forms.
    ``lines``: by date, what the agenda says each of its resolutions is about."""

    def __init__(self, ids: Mapping[dt.date, set[str]] | None = None,
                 lines: Mapping[dt.date, Mapping[str, str]] | None = None) -> None:
        super().__init__(ids or {})
        self.lines = dict(lines or {})

    def between(self, first: dt.date, last: dt.date) -> KnownMeasures:
        """The meetings from ``first`` to ``last``."""
        return KnownMeasures({d: v for d, v in self.items() if first <= d <= last},
                             {d: v for d, v in self.lines.items() if first <= d <= last})

    def _numbers(self, day: dt.date) -> list[int]:
        """The numbers on a day's agenda, less any far from the rest (a misprint)."""
        ns = sorted(int(m[1]) for x in self.lines.get(day, {})
                    if (m := re.fullmatch(rf"RES (\d+)[A-H]?-{day.year % 100:02d}", x)))
        return [n for n in ns if abs(n - ns[len(ns) // 2]) <= 45]

    def has_room_for(self, mid: str, day: dt.date) -> bool:
        """Whether a resolution number is one the meeting of ``day`` could have given to a resolution its agenda does
        not list: past the agenda before it, short of the agenda after it. Resolution 222-11, the closed session of
        October 18, 2011, follows an agenda that ends at 221-11."""
        m = re.fullmatch(rf"RES (\d+)[A-H]?-{day.year % 100:02d}", mid)
        own = self._numbers(day)
        if not m or not own:
            return False
        others = {d: ns for d in self.lines if d.year == day.year and d != day and (ns := self._numbers(d))}
        low = max((max(ns) for d, ns in others.items() if d < day), default=0)
        high = min((min(ns) for d, ns in others.items() if d > day), default=max(own) + 30)
        return low < int(m[1]) < high


def known_measure_ids(conn: sqlite3.Connection, year: int, votes: bool = True, back: int = 1) -> KnownMeasures:
    """Measures each meeting of ``year`` (and the ``back`` years before) is known to have taken up, from records
    other than the filed forms: the agenda, the votes read from the minutes text (left out with ``votes=False``, when
    those votes are what is being worked out), and resolution numbers the minutes text names."""
    lo, hi = f"{year - back}-01-01", f"{year}-12-31"
    out = KnownMeasures()
    for (d,) in conn.execute("SELECT DISTINCT meeting_date FROM agenda_items WHERE meeting_date BETWEEN ? AND ?", (lo, hi)):
        day = dt.date.fromisoformat(d)
        out.lines[day] = {a.measure_id: a.description for a in load_agenda(conn, day)
                          if a.item_type == "resolution" and a.description}
    for d, mid in conn.execute("SELECT meeting_date, measure_id FROM agenda_items WHERE meeting_date BETWEEN ? AND ? "
                               "AND measure_id IS NOT NULL", (lo, hi)):
        out.setdefault(dt.date.fromisoformat(d), set()).add(mid)
    if votes:
        for d, mid in conn.execute("SELECT DISTINCT meeting_date, measure_id FROM votes WHERE meeting_date BETWEEN ? "
                                   "AND ? AND vote_basis != 'certified_grid'", (lo, hi)):
            out.setdefault(dt.date.fromisoformat(d), set()).add(mid)
    for src, d in conn.execute("SELECT source_file, meeting_date FROM processed_files WHERE document_type = 'minutes' "
                               "AND meeting_date BETWEEN ? AND ?", (lo, hi)).fetchall():
        pages = [PageText(page_number=r[0], text=r[1], ocr=bool(r[2])) for r in conn.execute(
            "SELECT page_number, text, ocr FROM pages WHERE source_file = ? ORDER BY page_number", (src,))]
        ids = out.setdefault(dt.date.fromisoformat(d), set())
        for p in minutes_body_pages(pages):
            ids.update(res_id(m.group(1), m.group(2)) for m in _BODY_RES_NO.finditer(p.text))
    return out


_FORM_DATE = re.compile(r"(?i)\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*(\d{1,2})\s*[,.]?\s*"
                        r"((?:19|20)\s?\d\s?\d)(?!\d)")
# also 'Continued from March 7, 2017 Meeting' (RES 69-17) and the two-column header 'Date: March 13, 2017 Continued /
# Commissioner Alphonse Petracco Meeting of March 7, 2017' (RES 72-17)
_FORM_CONTINUED = re.compile(r"(?is)\b(?:continued|adjourned|reconvened)\s*meeting|\bcontinuation\s+of\b"
                             r"|\bcontinued\s+from\b|\bcontinued\b.{0,60}?\bmeeting\s+of\b"
                             r"|\bconti\S{2,8}d\s+mee\S{2,5}\b")      # '(Conti1111ed Meering of Ja111wry 3, 2012)'
_FORM_SITTING_DATE = re.compile(r"(?i)(?:\bDa[tl]e[\W_]{0,4}|\bmeeting\s+held\W{0,3})(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|"
                                r"Oct|Nov|Dec)\S{0,8}\s+(\d{1,2})(?:st|nd|rd|th)?\b")     # 'Date: _JanuaJ)' 6, 2012_'


def continued_sitting_date(text: str, packet: dt.date) -> dt.date | None:
    """The later day a signed form says it was adopted, when that was a continued meeting of its packet's meeting:
    'Date: January 7, 2011 ... (Continued meeting of January 4, 2011)', or the certification '... adopted ... at a
    regular meeting held December 9, 2011 (Continued Meeting of December 6, 2011)'. The year is taken from the
    packet, because scans garble it ('20 I J', '201 l'); only days 1-60 after the packet count, and every such
    date on the form must agree."""
    if not _FORM_CONTINUED.search(text):
        return None
    later: set[dt.date] = set()
    for m in _FORM_SITTING_DATE.finditer(text):
        month = dt.datetime.strptime(m.group(1).title(), "%b").month
        for year in (packet.year, packet.year + 1):
            try:
                d = dt.date(year, month, int(m.group(2)))
            except ValueError:
                continue
            if 0 < (d - packet).days <= 60:
                later.add(d)
    return later.pop() if len(later) == 1 else None


def _form_dated(text: str) -> dt.date | None:
    """The date typed in a form's heading ('Introduced by: ... Date: May 15, 2012'), not the one of the meeting it
    says it continues ('(Continued meeting of January 4, 2011) ... Date: January 7, 2011')."""
    head = re.sub(r"(?i)\bconti\S{2,8}d\s+mee\S{2,5}\b(?:\s+(?:of|on|from|f)\b[^\n)]{0,40})?", " ",
                  text[:700].replace("_", " "))
    m = _FORM_DATE.search(head)
    if not m:
        return None
    try:
        return dt.datetime.strptime(f"{m[1].title()} {m[2]} " + re.sub(r"\s", "", m[3]), "%b %d %Y").date()
    except ValueError:
        return None


@dataclass
class _FiledForm:
    pages: list[PageText]
    cert: dt.date | None
    read: list[str]                     # the numbers its heading may read as
    measure: str | None                 # settled
    ours: bool                          # not dated or certified another day than the packet's meeting
    dated: bool                         # dated or certified the day of the packet's meeting
    others: list[dt.date] = field(default_factory=list)     # other meeting days it is typed or certified with
    later: dt.date | None = None        # the day its heading says the packet's meeting was continued on
    undated: bool = False               # headed as a continued meeting's, on a day that cannot be read

    def day(self, packet_date: dt.date | None, known: Mapping[dt.date, set[str]] | None) -> dt.date | None:
        """The sitting that adopted it, when that is not the packet's own: the continued meeting its heading names,
        or the earlier meeting whose number it carries. A clerk can type an old date on a form of the day (69-13,
        typed February 5, is on the agenda of March 5, 2013), so the number decides."""
        if self.later or not (self.measure and packet_date and known):
            return self.later
        if self.measure in known.get(packet_date, set()):
            return None
        return next((d for d in self.others if self.measure in known.get(d, set())), None)


def _could_read_as(text: str, number: int, yy: str) -> bool:
    """Whether a form's number field could be this number once each character that is no digit is taken for an
    unreadable one: 'No. 11t-12_t' (2012-05-15 p.82) could be 116-12."""
    for line in _seconded_lines(text):
        for m in _FORM_NO.finditer(line):
            raw = re.sub(r"\s", "", m.group("num"))
            if re.sub(r"\s", "", m.group("yy")).translate(_FORM_OCR) == yy and re.search(r"\d", raw) and re.fullmatch(
                    "".join(ch if ch.isdigit() else r"\d" for ch in raw), str(number)):
                return True
    return False


def _by_sequence(forms: list[_FiledForm], yy: str) -> None:
    """Number the forms a scan left unreadable from the forms filed next to them. The clerk filed a meeting's forms
    in number order (112-12 to 132-12 on 2012-05-15), so a form between 118-12 and 120-12 is 119-12. Both
    neighbours must give the same number, or one of them with the digits that were read ('I 12-12' after 111-12 is
    112-12); a reading that contradicts the count settles nothing. A lettered number (116A-12) repeats its base."""
    # (a scan can misread the date of a form whose number is plain, 2013-10-01 p.57)
    mine = [f for f in forms if f.ours or (f.measure or "").endswith(f"-{yy}")]

    def base(mid: str | None) -> int | None:
        m = re.fullmatch(rf"RES (\d+)[A-H]?-{yy}", mid or "")
        return int(m[1]) if m else None

    def letter(f: _FiledForm) -> str:
        got = {m[1] for x in ([f.measure] if f.measure else f.read) if (m := re.search(r"\d([A-H])-", x))}
        return got.pop() if len(got) == 1 else ""

    changed = True
    while changed:
        changed = False
        for k, f in enumerate(mine):
            if f.measure:
                continue
            own = letter(f)
            expected = []
            for side in (range(k - 1, -1, -1), range(k + 1, len(mine))):
                steps = 0
                for j in side:
                    if j < k:                       # numbers rise by one for each unlettered form after the settled one
                        steps += not letter(mine[j + 1])
                    else:
                        steps += not letter(mine[j])
                    if (n := base(mine[j].measure)) is not None:
                        expected.append((n + steps if j < k else n - steps, abs(j - k)))
                        break
            digits = {re.match(r"RES (\d+)", x)[1] for x in f.read}
            values = {e for e, _ in expected}
            for e in values - {base(o.measure) for o in mine if not letter(o) and not own}:
                fits = any(str(e).endswith(d) or str(e).startswith(d) for d in digits)
                agreed = len(expected) == 2 and len(values) == 1
                if agreed and f.dated:
                    fits = fits or not digits or _could_read_as(f.pages[0].text, e, yy)
                if e > 0 and fits and (agreed or any(x == e and d == 1 for x, d in expected)):
                    f.measure = f"RES {e}{own}-{yy}"
                    changed = True
                    break


def number_filed_forms(pages: list[PageText], year: int | None, packet_date: dt.date | None = None,
                       known: Mapping[dt.date, set[str]] | None = None) -> tuple[list[_FiledForm], list[Exception_]]:
    """The signed forms filed with a meeting's minutes, each with its resolution number where it can be settled.

    The number is read from the form's heading (allowing for the underscores and OCR slips of the scans) and must
    carry the meeting's year, or that of another meeting day the form is typed or certified with: the change orders
    of earlier years are filed again as backup to the budget's yearly list (287-10, typed 'December 21 2010', with
    the minutes of May 3, 2011). A clean reading is taken as printed. One that needed OCR repairs must be a measure
    the agenda or minutes of its meeting name, or one the meeting's numbering has room for
    (KnownMeasures.has_room_for), or the number the forms filed around it leave for it (_by_sequence). Failing all of
    these, the agenda's words for its items can say which one the form is (numbered_by_words)."""
    yys = {f"{year % 100:02d}"} if year else set()
    starts = [i for i, p in enumerate(pages) if filed_page_kind(p)]
    forms: list[_FiledForm] = []
    repaired: dict[int, str] = {}
    for k, i in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(pages)
        seg = pages[i:end]
        text = seg[0].text
        cert = next((d for q in seg if (d := parse_certification_date(q.text))), None)
        typed = _form_dated(text)
        later = continued_sitting_date(text[:700], packet_date) if packet_date else None
        others = [d for d in dict.fromkeys((cert, typed)) if d and d != packet_date and known and d in known]
        allowed = yys | {f"{d.year % 100:02d}" for d in [cert, *others] if d}
        mid, clean = form_number(text, allowed) if allowed else (None, False)
        if mid is None and allowed:
            mid, clean = _number_above_label(text, allowed)
        read = [mid] if mid else []
        if mid and mid.startswith("RES 0-"):
            mid = None
        if not clean:
            for yy in sorted(allowed):
                ids, how = form_number_reading(text, yy)
                read += [x for x in ids if how in ("printed", "repaired") and x not in read]
        ok_ids = set().union(*(known.get(d, set()) for d in [cert, packet_date, *others] if d)) if known else set()
        if not clean and ok_ids:
            shown = _digits_shown(text)             # 'No.e137-11' (2011-06-07 p.123) shows all of 137-11
            named = [x for x in read if x in ok_ids] or [
                x for x in ok_ids if len(shown) >= 4 and x.startswith("RES ") and re.sub(r"\D", "", x) == shown
                and not any(re.search(r"\d[A-H]-", r) for r in read)]
            if not named and isinstance(known, KnownMeasures) and packet_date and (
                    later or packet_date in (typed, cert)):
                named = [x for x in read if known.has_room_for(x, packet_date)]
            if len(named) != 1 and mid:
                repaired[len(forms)] = mid
            mid = mid if mid in ok_ids else named[0] if len(named) == 1 else None
        undated = later is None and cert is None and bool(_FORM_CONTINUED.search(text[:400]))
        if undated:
            mid, read = None, []                    # its votes were cast on a day that cannot be read
        ours = packet_date is not None and (later is not None or {typed, cert} <= {None, packet_date}) and not undated
        forms.append(_FiledForm(seg, cert, read, mid, ours,
                                ours and (later is not None or packet_date in (typed, cert)), others, later, undated))
    if year and packet_date:
        _by_sequence(forms, f"{year % 100:02d}")
    for k, f in enumerate(forms):
        if f.measure or f.undated:
            continue
        # (a meeting day typed or certified on the form: the agenda of that day may be the one that lists it)
        days = [packet_date, *f.others]
        lettered = [x for x in f.read if re.fullmatch(r"RES \d+[A-H]-\d\d", x)]
        if len(lettered) == 1 and known and any(
                re.sub(r"[A-H]-", "-", lettered[0]) in known.get(d, set()) for d in days if d):
            f.measure = lettered[0]                 # 'No. 78A-14', put in beside the agenda's 78-14
        elif filed_page_kind(f.pages[0]) == "form":
            f.measure = numbered_by_words(
                "\n".join(q.text for q in f.pages), _digits_shown(f.pages[0].text), known, days,
                {x.measure for x in forms if x.measure},
                next((_number_of(x.measure) for x in reversed(forms[:k]) if x.measure), None),
                next((_number_of(x.measure) for x in forms[k + 1:] if x.measure), None))
    notes = [Exception_(f.pages[0].page_number, None, None,
                        f"form number read as {repaired[k].split()[1]} (OCR-repaired) but not named by the agenda or "
                        f"minutes of this meeting", "grid_number_unconfirmed")
             for k, f in enumerate(forms) if f.measure is None and k in repaired]
    return forms, notes


def attachment_measures(pages: list[PageText], year: int | None, packet_date: dt.date | None = None,
                        known: Mapping[dt.date, set[str]] | None = None
                        ) -> tuple[dict[int, str], dict[str, str], list[Exception_]]:
    """Which resolution each filed form page belongs to (page -> measure), each measure's title, and the forms
    whose number is reported as unconfirmed (number_filed_forms). A form whose number is not settled starts an
    unknown item: its grid is reported, never credited to the resolution before it."""
    forms, notes = number_filed_forms(pages, year, packet_date, known)
    out: dict[int, str] = {}
    titles: dict[str, str] = {}
    for f in forms:
        if f.measure:
            titles.setdefault(f.measure, _resolution_title(f.pages[0].text[:1500]))
            out.update({q.page_number: f.measure for q in f.pages})
    return out, titles, notes


def parse_minutes_attachments(pdf_path: Path, pages: list[PageText], year: int | None,
                              roster: set[str] | None = None, dpi: int = 200,
                              packet_date: dt.date | None = None,
                              known: Mapping[dt.date, set[str]] | None = None) -> CertifiedResult:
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
    days = {q.page_number: (day, f.later is not None) for f in number_filed_forms(att, year, packet_date, known)[0]
            if (day := f.day(packet_date, known)) for q in f.pages}
    res = parse_certified_document(pdf_path, att, DocumentType.RESOLUTION, roster=roster, dpi=dpi, year=year,
                                   render=render, page_measure=(pm, titles), meeting_date=packet_date, form_days=days)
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
# A member's whole answer with the colon after the name left out: 'MAYOR KELLY Aye.' (every one of the Mayor's
# answers on 2025-09-16). Only a line that is nothing but title, surname and a vote word is read this way.
_SPEAKER_NO_COLON = re.compile(r"^((?:DEPUTY )?MAYOR [A-Z][A-Z'-]+|COMMISSIONER [A-Z][A-Z'-]+)[ \t]+"
                               r"((?i:aye|yes|no|nay|abstain|present|here)[.!]?)\s*$")
# 'Commissioner' as a scan can misread it in a clerk's call: 'Corrunissioner Evans?', 'Corrnnissioner', 'Conunissioner',
# 'Cornmissioner Tucci?' (169 calls in 38 transcripts, 2012-2014)
# ('Commis sioner Petracco?': the text layer can also split the word, 2011-12-06 p.58)
_COMMISSIONER_OCR = r"C\s?[o0a]\s?(?:(?:m|rn|rr|ru|n|u)\s?){1,4}[il1!.]{0,2}\s?s\s?s?\s?[il1!.]{0,2}\s?[o0]\s?n\s?e\s?r"
_TITLE = r"(" + _COMMISSIONER_OCR + r"|Mayor|Deputy Mayor|Mr\.?|Mrs\.?|Ms\.?)"
# Stray marks a scan leaves after a call, the page's margin rule read as letters, or a transcript line number:
# 'Commissioner Rogers? I', 'Commissioner Tucci? I !' (2014-09-16 p.20), 'Mayor Petracco. 9' (2012-12-04 p.13)
_SCAN_MARKS = r"(?:[Il1|!i~{}\[\]'\"`,.:;_-]{1,3}|\d{1,2})"
# (a transcript line number can fall between title and name: 'Commissioner 4 Scarpelli?' on 2011-12-06 p.47)
# 'Commissioner Tucci?'; also 'Commissioner Tucci, I'm sorry.' (the clerk returning to a member she skipped) and
# 'So, Commissioner Tucci, you're voting no, correct?' (confirming a muddled answer, 2019-02-19 p.39)
_CALL = re.compile(_TITLE + r"\s+(?:\d{1,2}\s+)?([A-Z][A-Za-z'-]+)"
                   r"(?:,\s*(?:I'?m\s+)?sorry|,?\s+(?:you'?re|you\s+are)\s+voting\s+(?:aye|yes|no|nay),?\s+(?:correct|right))?"
                   r"\s*(?:[?.]{1,3}(?:\s+" + _SCAN_MARKS + r"){0,8})?\s*$")
# ("I'm sorry. Commissioner Rogers?", 2012-05-15 p.35)
_CALL_ONLY = re.compile(r"^(?:(?:Thank you|Okay|OK|I'm sorry|Sorry)[,.]?\s*)?" + _TITLE + r"\s+(?:\d{1,2}\s+)?([A-Z][A-Za-z'-]+)\s*[?.]{0,3}\s*$")
# A clerk's turn that is only a member's surname: 'MADAM CLERK: -- Scarpelli?' (2010-03-16 p.158)
_SURNAME_CALL = re.compile(r"(?i)^\W*()(ROD?GERS|TUCCI|EVANS|SCARPELLI|PETRACCO|COCCHIOLA|KELLY|ORECHIO)\s*\?+\s*$")
# The clerk acknowledging a reply and calling the same member again: one roll call, the later answer counts
# ('COMMISSIONER TUCCI: And personnel, aye.' 'MADAM CLERK: And personnel, thank you. Commissioner Tucci.' 2023-12-05)
_ACK_RECALL = re.compile(r"(?i)^(?=[^.?!]{0,40}[.?!,]?\s*(?:thank\s+you|okay|ok|all\s+right|got\s+it|noted)\b)"
                         r"[\w\s,'-]{0,40}[.?!,]?\s*(?:thank\s+you|okay|ok|all\s+right|got\s+it|noted)[.,!]?\s*$")
# A member's reply that goes on into the reading of the next item ends the roll call:
# 'MAYOR COCCHIOLA: Ayee. 4 Whereas pursuant to NJSA 40:e67-23 ...' (2011-12-06 p.47)
_READING = re.compile(r"(?i)\b(?:whereas|be\s+it\s+(?:further\s+)?resolved|resolution\s+(?:no|number)|"
                      r"ordinance\s+(?:no|number))\b")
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
    issue: str = ""       # '', unrecognized_response, no_response, speaker_mismatch, stepped_out
    full: str = ""        # the whole reply when raw (what is quoted) is cut at 300 characters
    uncalled: bool = False  # a reply whose call the reporter did not take down
    corrected: str = ""   # the member's first answer, when the member then gave a different one
    part: str = ""        # words said later in the roll call that abstain on a part of what is voted on
    same_as: str = ""     # 'I'll vote the same way': the member whose vote this repeats
    out_of_turn: bool = False  # called before their turn; the clerk apologised and called them again in turn
    at: int = -1          # index of the turn that holds the answer (of the call, when there is none)


@dataclass
class RollCall:
    seq: int
    entries: list[RollEntry]
    window: str           # text between the previous roll call and this one
    window_page: int
    page: int
    attendance: bool
    start: int = -1       # index of the turn it begins with, and of the first turn after it
    end: int = -1


_SPLIT_MEMBER = re.compile(r"^(COMMISSIONER|MAYOR|DEPUTY MAYOR) ([A-Z][A-Z'-]*(?: [A-Z'-]+)+)$")


# Reporter's typos of the title: 'COMMISIONER TUCCI', 'COMMISSONER', 'COMMMISSIONER'.
_TITLE_TYPO = re.compile(r"^C[O0]M{1,3}[I1]?S{1,3}[I1]?[O0]?N{1,2}E?R{1,2}(?= )")
# A member labelled by courtesy title ('MR. ROGERS: Yes.') where the clerk called 'Commissioner Rogers?'.
_COURTESY = re.compile(r"^M(?:R|RS|S)\.? ([A-Z][A-Z'-]+)$")
# A bare vote said without the clerk's call being transcribed ('COMMISSIONER TUCCI: Aye.').
_BARE_VOTE = re.compile(r"^\s*(?:aye|yes|yea|nay|no|abstain|present|here)\b[.!,]{0,3}\s*$", re.I)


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


# A member's label with the title split by the text layer: 'COMMIS SIONER EVANS:', 'C OMMISSIONER TUCCI:' (33 labels)
_SPLIT_TITLE_LABEL = re.compile(r"^\s*C\s?O\s?M{1,3}\s?I?\s?S\s?S?\s?I?\s?O\s?N\s?E\s?R(?=\s+[A-Z][A-Z'-]*(?:\s+[A-Z][A-Z'-]*){0,2}\s*[:;])")


# 'Commissioner' as the scans garble it, before a member's surname: 'Cormnissioner Tucci?', 'Corn.missioner Evans?',
# 'COMf'J'.ISSICNER TUCCI:', "COM1':'ISSIONER EVANS:", 'COPMMISSIONER', 'Co11111issioner'. Whole roll calls went unread
# for it (Ordinance 3210 on 2012-06-05 p.17, Ordinance 3248 on 2013-09-03 p.13).
_GARBLED_TITLE = re.compile(r"(?<![A-Za-z0-9])([Cc][^\s:?]{6,18})(?=\s+(?:ROD?GERS|TUCCI|EVANS|SCARPELLI|PETRACCO|COCCHIOLA"
                            r"|KELLY|ORECHIO)\b)", re.I)


# A label printed after a margin mark and the line's number: '( 25 MADAM CLERK: Commissioner Evans?', '. /.--.... 14
# MADAM CLERK: Commissioner Rogers?' (2012-07-03 p.34), '7 I MADAM CLERK: Commissioner Scarpelli?' (2011-12-06 p.38).
# Only before a clerk's call or a member's one-word answer.
_MARGIN_BEFORE_LABEL = re.compile(
    r"^\W*(?:\w{1,2}\W+){0,2}?(?:\d{1,2}\s+)?(?:[IlrLJ]\s+)?(?=(?:MADAM CLERK|THE CLERK)\s*:\s*(?:Deputy\s+)?"
    r"(?:Commissioner|Mayor)\b|(?:COMMISSIONER|(?:DEPUTY )?MAYOR) [A-Z'-]+\s*:\s*[\"\u201c]?(?:Aye|Yes|No|Nay|Abstain)\b)")
# 'MADAM CLER!,: Commissioner Tucci?', 'MADAM CL: ;::RK: Commissioner Evans?' (2014-11-25 p.28)
_GARBLED_CLERK = re.compile(r"^\s*\S{3,8}\s+CL(?:ER\S{0,3}|[^\sA-Za-z]{0,3}\s?[^\sA-Za-z]{0,4}RK)\s*:(?=\s*(?:Commissioner|(?:Deputy\s+)?Mayor)\b)")
# The clerk's label and call run into the turn before: 'COMMISSIONER EVANS: Second. MADAM C LERK: Commissioner Scarpelli?'
# (2009-01-20 p.42), 'Aye. / 25 MADAM CLERK: Corrunissioner Scarpelli?' (2014-06-10 p.14), "Abstain. MADAM CLERK'
# Commissioner Tucci?" (2014-10-07 p.45), "Second. MADk'1 CLERK: Corrunissioner Rogers?" (2014-11-25 p.38)
_CLERK_RUN_IN = re.compile(r"^(?P<said>.*?\S)[\s/|]+(?:\d{1,2}\s+)?(?:M\S{2,8}|THE|\S{2,4}ADA\S{0,4})\s+C\s?LERK\s?[:.;']\s*"
                           r"(?P<call>[^?]{4,40}\?\W{0,6})$", re.S)


def _mend_title(m: re.Match) -> str:
    word = m.group(1)
    if re.fullmatch(_COMMISSIONER_OCR, word, re.I):
        return word
    letters = re.sub(r"[^a-z]", "", word.lower())
    if difflib.SequenceMatcher(None, letters, "commissioner").ratio() < 0.7:
        return word
    return "COMMISSIONER" if sum(ch.isupper() for ch in word) * 2 > len(letters) else "Commissioner"


# A member's name the scan broke with spaces: 'MADAM CLERK: Commissioner Tuc ci?' 'MADAM CLERK: Mayor Coc chiola?'
# (2010-01-26 p.52), 'MAYOR COCC HIOLA: Aye.' (2009-01-20 p.26)
_BROKEN_NAME = re.compile(r"(?i)\b(?:" + "|".join(" {0,2}".join(k) for k in sorted(ALL_KEYS)) + r")\b")


def to_turns(pages: list[PageText]) -> list[Turn]:
    turns: list[Turn] = []
    for p in pages:
        for ln in p.text.splitlines():
            if _PAGE_HEADER.match(ln):
                continue
            ln = _LEADING_LINE_NO.sub("", _REPORTER_FOOTER.sub("", ln), count=1)
            if not ln.strip():
                continue
            ln = _BROKEN_NAME.sub(lambda b: b.group(0).replace(" ", ""), ln)
            ln = _GARBLED_TITLE.sub(_mend_title, _SPLIT_TITLE_LABEL.sub("COMMISSIONER", ln, count=1))
            ln = _MARGIN_BEFORE_LABEL.sub("", _GARBLED_CLERK.sub("MADAM CLERK:", ln, count=1), count=1)
            m = _SPEAKER.match(ln) or _SPEAKER_NO_COLON.match(ln)
            if m and not _NOT_SPEAKER.search(m.group(1)):
                turns.append(Turn(normalize_speaker(m.group(1)), m.group(2).strip(), p.page_number))
            elif turns:
                turns[-1].text += " " + ln.strip()
            else:
                turns.append(Turn("", ln.strip(), p.page_number))
    return _split_run_in_answers(_mend_calls(_split_clerk_labels(turns)))


def _split_clerk_labels(turns: list[Turn]) -> list[Turn]:
    """Give the clerk's call its own turn where her label was run into a member's (see _CLERK_RUN_IN)."""
    out: list[Turn] = []
    for t in turns:
        m = _CLERK_RUN_IN.match(t.text) if _MEMBER.match(t.speaker) and "LERK" in t.text else None
        if m:
            out += [Turn(t.speaker, m.group("said"), t.page), Turn("MADAM CLERK", m.group("call").strip(), t.page)]
        else:
            out.append(t)
    return out


# The foot of one page and the head of the next, left in the text between a clerk's call and the answer: the
# reporter's name, telephone and slogan, the running header, the page number
_PAGE_MARKS = re.compile(
    r"(?i)\bVe\S{3,8}/\s?NJ\s+Rep\S+\s+Company\b|\b(?:800|973)\s?-\s?[\dt]{2,4}[\s\d-]{4,10}|\bFlorham\b\W*(?:ury\b)?"
    r"|\b(?:Township\s+of\s?Nutley|(?:Nutley\s+(?:Twp\.?\s+)?)?Board\s+of\s+Commissioners)\b(?:\s+Public\s+Meeting\b)?"
    r"|\bPage\b|\bConference\s+Session\b|\"\s*Whe\s?n\s+every\s+word\s+count\s?s\s*\"|[(\[]\s*sic\s*[)\]]"
    r"|\b(?:Thank\s+you|Excuse\s+me)\b|\bCommiss(?:ioner)?\s*--")


def _only_page_marks(text: str) -> bool:
    """True when nothing is left of the text but scan marks, once a page's foot and head are taken out."""
    return re.search(r"[^\W\d_]{3,}", _PAGE_MARKS.sub(" ", text)) is None


def _garbled_call(text: str, surname_: str) -> bool:
    """True if the text is the clerk's call of this member as a scan garbled it: the title and the name, in broken or
    wrong letters, and nothing else ('Corrmissioner ';'\u00b7Jcci?', 'Commission e r Evans?', 'Cammi Evans?', 'Commissioner
    Eva --- ?', 'Commissiener Scarpelli? f'). A question to the member has words of its own and is none."""
    head, _, tail = _PAGE_MARKS.sub(" ", text).partition("?")
    if len(head) > 45 or re.search(r"[^\W\d_]{4,}", tail) or re.search(r"(?i)\b(?:by|from|second\w*|motion|are|is|was|did)\b", head):
        return False
    said = re.sub(r"[^a-z]", "", head.lower())
    for title in ("commissioner", "mayor", "deputymayor"):
        want = title + surname_.lower()
        same = sum(b.size for b in difflib.SequenceMatcher(None, said, want, autojunk=False).get_matching_blocks())
        if len(said) - same <= 4 and same >= max(8, 0.5 * len(want)):
            return True
    return False


def _mend_calls(turns: list[Turn]) -> list[Turn]:
    """Take a page's foot and head out of a clerk's call the page turn cut from its answer: 'MADAM CLERK: Commissioner
    Petracco? --- ------' 'COMMISSIONER PETRACCO: Abstain (indiscernible).' (Ordinance 3156, 2011-01-04 p.26-27),
    'Mayor Cocchiola? Ve1itext/NJ Rep01iing Company', 'Commissioner 800-227 -8440 973-410-4040 Scarpelli?'. Only where
    the member called answers next; about 60 answers were lost to these marks. A call the scan garbled is put right in the
    same way, by the member who answers it (see _garbled_call)."""
    for t, nxt in zip(turns, turns[1:]):
        nm = _MEMBER.match(nxt.speaker)
        if not nm or _MEMBER.match(t.speaker) or classify_response(nxt.text) is None:
            continue
        who, call = snap_member(nm.group(1)), _is_call(t)
        called = snap_member(call.group(2).upper()) if call else ""
        if called in ALL_KEYS:
            # 'MADAM CLERK: Commissioner Scarpelli?' 'COMMISSIONER SCAR-L: - -Aye ---' (2014-02-18 p.14)
            if who not in ALL_KEYS and len(os.path.commonprefix([who, called])) >= 3:
                nxt.speaker = f"{nxt.speaker[: nm.start(1)]}{called}"
            continue
        # the last sentence: 'By Commissioner Evans. r Commissioner Sca pelli?' (2012-03-20 p.6)
        cut = max((x.end() for x in re.finditer(r"[.!]\s+(?:[a-z]\s+)?(?=C|Mayor|Deputy)", t.text)), default=0)
        if who in ALL_KEYS and (_garbled_call(t.text, who) or cut and _garbled_call(t.text[cut:], who)):
            title = "Mayor" if nxt.speaker.startswith("MAYOR") else "Commissioner"
            before = "" if _garbled_call(t.text, who) else t.text[:cut]
            t.speaker, t.text = "MADAM CLERK", f"{before}{title} {who.title()}?"
            continue
        if call or "CLERK" not in t.speaker:
            continue
        names = "|".join(re.escape(w) for w in dict.fromkeys((nm.group(1), who)))
        calls = list(re.finditer(rf"(?i)\b(?P<title>{_COMMISSIONER_OCR}|Deputy\s+Mayor|Mayor)\b(?P<mid>[^?]{{0,90}}?)\s(?P<who>{names})\b"
                                 r"\s*[?.]{0,3}", t.text))
        if calls and _only_page_marks(calls[-1].group("mid")) and _only_page_marks(t.text[calls[-1].end():]):
            m = calls[-1]
            mended = f"{t.text[:m.start()]}{m.group('title')} {m.group('who')}?"
            if _is_call(Turn(t.speaker, mended, t.page)):       # (not 'That's seconded by Deputy Mayor Evans.')
                t.text = mended
    return turns


# A member's answer run into the clerk's call, because it was printed before the member's label or the scan
# garbled the label: 'MADAM CLERK: Mayor Petracco? "AYE.' 'MAYOR PETRACCO: II (Pause)' (2013-04-25 p.15);
# 'MADAM CLERK: Commissioner Rogers? COMMISSION3:R ROGERS: Aye.' (2014-11-25 p.3);
# 'Commissioner Tucci? Aye. COMMISSIOclZR TUCCI: MA8AM CLERK: Commissioner Evans? Aye .' (2014-11-25 p.29)
# (2017-06-26 p.29 prints the label in small letters: 'MADAM CLERK: Commissioner Petracco? Commissioner Petracco: Aye.';
# 2022-09-06 p.15 the call without its question mark: 'MADAM CLERK: Commissioner Evans. Evans. COMMISSIONER EVANS: Aye.')
_CALL_Q = re.compile(r"\b(" + _COMMISSIONER_OCR + r"|Deputy Mayor|Mayor)\s+(?:\d{1,2}\s+)?([A-Z][A-Za-z'-]+)\s*"
                     r"(?:\?|\.(?=\s+(?:[A-Z][A-Za-z'-]+\.\s+)?(?:COMMISSIONER|(?:DEPUTY )?MAYOR)\s+[A-Z'-]+\s*:))")
_RUN_IN_LABEL = re.compile(r"(?:[^\s?]{2,14}\s+)?([A-Z](?:[A-Z'-]{2,}|[a-z'-]{2,}))\s*:")
_RUN_IN_VOTE = re.compile(r"(?i)(?:aye|yes|yea|no|nay|abstain|present|here)")
# what is left of a member's label turn whose answer was run into the clerk's call: '', 'II (Pause)', 'I'
_EMPTY_LABEL_TEXT = re.compile(r"[\s\"\u201c\u201d'.,!|Il\d]*")


def _run_in_answer(seg: str, name: str) -> str | None:
    """The answer in the text between a clerk's call and the next call (or the end of the turn), when that text
    is nothing but the answer, the called member's label and the clerk's label; else None."""
    def drop(m: re.Match) -> str:
        return " " if m.group(1).upper() == "CLERK" or _same_member(m.group(1).upper(), name) else m.group(0)
    # ('Commissioner Tucci? 7 "AYE". (Via Telephone' with 'Conference)' on the next line: 2013-04-25 p.4)
    # the label in letters the scan garbled: 'Commissioner Scarpelli? CO!".:'-:IISSIONER SCARPE\ufffdLI: Aye.' (2014-11-25 p.34)
    gm = re.fullmatch(r"\s*(?P<label>\S[^?]{6,40}):\s*(?P<said>[A-Za-z]{2,7})\W*", seg)
    if gm and _RUN_IN_VOTE.fullmatch(gm.group("said")) and difflib.SequenceMatcher(
            None, re.sub(r"[^a-z]", "", gm.group("label").lower()), "commissioner" + name.lower(), autojunk=False).ratio() >= 0.7:
        return gm.group("said") + "."
    s = re.sub(r"\([^)]*(?:\)|$)", " ", _RUN_IN_LABEL.sub(drop, seg))
    s = re.sub(rf"(?i)^\s*{re.escape(name)}[.?]", " ", s)                  # the name called twice
    s = re.sub(r"(?<!\S)" + _SCAN_MARKS + r"(?!\S)", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    core = re.sub(r"[\s\"\u201c\u201d'.,!]+", " ", s).strip()
    return s if _RUN_IN_VOTE.fullmatch(core) else None


def _is_scan_tail(tail: str) -> bool:
    """A few short marks after a call, none of them an answer and the whole not a question: ' it I~', ',, H u'."""
    toks = tail.split()
    return (bool(toks) and len(toks) <= 6 and len(tail.strip()) <= 20 and all(len(x) <= 3 for x in toks)
            and not tail.rstrip().endswith("?")
            and not any(re.sub(r"[^a-z]", "", x.lower()) in ("aye", "yes", "yea", "no", "nay", "here") for x in toks))


# The clerk's next call run into a member's answer: 'COMMISSIONER TUCCI: Aye. MS. ROSARI-0: Mayor Cocchiola?' (2009-02-03
# p.82), 'COMMISSIONER TUCCI: Aye. THE CLER K : Mayor Scarpelli.' (2022-09-06 p.15)
_CALL_RUN_IN = re.compile(r"^(?P<said>\W*(?i:aye|yes|no|nay|abstain)\W{1,4})(?P<who>(?:MADAM|THE)\s+C\s?L\s?E\s?R\s?K|"
                          r"M[SR]S?\.?\s+[A-Z][A-Z0-9'-]+)\s*:\s*(?P<call>(?:Commissioner|(?:Deputy\s+)?Mayor)\s+"
                          r"[A-Z][A-Za-z'-]+\s*[?.]*)\s*$")


def _split_run_in_answers(turns: list[Turn]) -> list[Turn]:
    """Give each answer run into a clerk's call its own turn, under the member called, and drop the member's
    empty label turn that follows it; and give a clerk's call run into a member's answer its own turn."""
    parted: list[Turn] = []
    for t in turns:
        m = _CALL_RUN_IN.match(t.text) if _MEMBER.match(t.speaker) else None
        if m:
            parted += [Turn(t.speaker, m.group("said").strip(), t.page), Turn("THE CLERK", m.group("call"), t.page)]
        else:
            parted.append(t)
    turns = parted
    out: list[Turn] = []
    k = 0
    while k < len(turns):
        t = turns[k]
        k += 1
        if "CLERK" not in t.speaker or _MEMBER.match(t.speaker):
            out.append(t)
            continue
        calls = [m for m in _CALL_Q.finditer(t.text) if _is_call(Turn(t.speaker, t.text[:m.end()], t.page))]
        cursor, last = 0, None
        for j, m in enumerate(calls):
            seg = t.text[m.end(): calls[j + 1].start() if j + 1 < len(calls) else len(t.text)]
            ans = _run_in_answer(seg, m.group(2).upper()) if seg.strip() else None
            if ans is None:
                continue
            out.append(Turn(t.speaker, t.text[cursor: m.end()].strip(), t.page))
            title = "COMMISSIONER" if m.group(1)[0] == "C" else m.group(1).upper()
            last = Turn(f"{title} {m.group(2).upper()}", ans, t.page)
            out.append(last)
            cursor = calls[j + 1].start() if j + 1 < len(calls) else len(t.text)
        rest = t.text[cursor:].strip()
        if last is None:
            # 'MADAM CLERK: Commissioner Rogers? it I~' 'COMMISSIONER ROGERS: Aye.' (2014-10-21 p.6): marks the scan
            # left after the call, confirmed as a call by the member called answering next
            nm = _MEMBER.match(turns[k].speaker) if calls and k < len(turns) else None
            tail = t.text[calls[-1].end():] if calls else ""
            if (nm and _same_member(nm.group(1), calls[-1].group(2).upper()) and _is_scan_tail(tail)):
                t = Turn(t.speaker, t.text[: calls[-1].end()], t.page)
            out.append(t)
            continue
        if rest:
            out.append(Turn(t.speaker, rest, t.page))
            last = None
        nm = _MEMBER.match(turns[k].speaker) if last is not None and k < len(turns) else None
        if (nm and _same_member(nm.group(1), _MEMBER.match(last.speaker).group(1))
                and _EMPTY_LABEL_TEXT.fullmatch(re.sub(r"\([^)]*\)|^[^()]*\)", "", turns[k].text))):
            k += 1
    return out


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


_AFFIRMING_WORDS = {"here", "present", "absolutely", "gladly", "certainly", "definitely", "reluctantly", "proudly",
                    "happily", "sorry", "i'm", "oh", "okay", "ok", "yes", "aye", "very", "most", "and"}


# A vote stated in the member's own words after remarks. Adverbs may come between the words ('I very happily vote yes',
# 'I vote proudly yes', 'I gladly, gladly, vote yes'); intentions count when stated as the vote ('I'm going to vote
# aye, but ...', 'I too will be voting aye'), as do 'it's my privilege to vote yes', 'I say aye' and 'I'm an Aye'.
# ('So I vote -- gladly, vote yes.', 2022-02-15 p.64; 'I very proudly by vote aye', 2012-04-03 p.41; 'So I vote very, very
# proudly aye.', 2015-09-01 p.16; "it's certainly an honor for me to vote yes", 2015-05-05 p.21; 'So I too say Aye.' and 'So
# I proudy vote Aye.', 2023-04-18 p.6 and 8; 'I get an aye as well.', 2013-07-02 p.10)
_VOTE_ADV = (r"(?:(?:very|so|again|also|too|just|really|most|truly|absolutely|wholeheartedly|gladly|happily|proudl?y|"
             r"reluctantly|enthusiastically|certainly|definitely|do|still|hereby|once|by)\s+)")
_VOTE_WORD = r"(aye|yes|yea|no|nay)\b"
_STATED_VOTE = re.compile(
    r"\bi\s+" + _VOTE_ADV + r"{0,4}vote\s+(?:" + _VOTE_ADV + r"{1,3}vote\s+)?" + _VOTE_ADV + r"{0,4}" + _VOTE_WORD
    + r"|\b(?:i'm|i\s+am|i\s+will|i'll|i\s+too\s+will)\s+" + _VOTE_ADV + r"{0,3}(?:going\s+to\s+)?(?:be\s+)?"
      r"vot(?:e|ing)\s+" + _VOTE_ADV + r"{0,2}" + _VOTE_WORD
    + r"|\b(?:proud|privilege|pleasure|honou?r|honou?red|happy|pleased|glad|delighted)\s+(?:for\s+me\s+)?to\s+vote\s+" + _VOTE_WORD
    + r"|\bi(?:'d|\s+would)\s+(?:just\s+)?like\s+to\s+vote\s+" + _VOTE_WORD
    + r"|\b(?:i\s+said|i\s+(?:(?:too|also)\s+)?say|i\s+get\s+an|my\s+vote\s+is|i'm\s+an?|i\s+am\s+an?)\s+" + _VOTE_WORD)
_STATED_ABSTAIN = re.compile(
    r"\bi\s+(?:(?:only|just|also|simply|should|must|shall|will|have\s+to|need\s+to)\s+){0,2}(?:abstain|recuse)\b"
    r"|\bi(?:'m|\s+am)\s+(?:(?:just|also|simply|still|now|really|only)\s+)?(?:going\s+to\s+)?(?:have\s+to\s+)?"
    r"(?:abstain(?:ing)?|recus(?:e|ing))\b"
    r"|\bi(?:'ll|\s+will)\s+(?:(?:just|also|only)\s+)?(?:have\s+to\s+)?(?:abstain|recuse)\b"
    r"|\bi(?:'d|\s+would)\s+(?:just\s+)?like\s+to\s+(?:abstain|recuse)\b"
    r"|\bi\s+(?:have|need|must|want)\s+to\s+(?:have\s+to\s+)?(?:abstain|recuse)\b")
# Courtesies that begin with 'No' and are no vote
_NO_COURTESY = re.compile(r"(?i)^\W*no\s*,?\s*(?:worries|problems?|doubt|questions?(?:\s+about\s+it)?|comment|kidding)\b\W*")
# 'I am not currently in a position to vote yes', 'I'm only going to vote yes for this if you teach me ...'
_VOTE_NEGATED = re.compile(r"\b(?:not|never|don't|won't|can't|cannot|wouldn't|couldn't|shouldn't|didn't|reserving)\b")
_VOTE_CONDITION = re.compile(r"^\s*(?:\w+\s+){0,2}(?:if|unless)\b")
# the vote given for the measure as a whole when another is given for part of it: 'I vote aye for all except May
# 5th ... So I abstain on those two.', 'I'll vote "no" -- I vote "yes" on all of them except for the Huddle'
_VOTE_SCOPE_ALL = re.compile(r"^\s*(?:(?:on|for)\s+(?:all|everything|the\s+rest|the\s+others?)\b|(?:with\s+the\s+)?except)")


# A vote for all of a measure but part of it, said without 'I vote': 'Yes on all except Huddle', 'vote "yes" for
# the rest of the ordinance', and 'I'm voting on all but the Huddle Sports Bar, which I will vote "no"' (a vote for
# the rest is a yes) (2017-06-20 p.43-45)
_VOTE_FOR_ALL = re.compile(r"\b(aye|yes|yea)\s+(?:on|for)\s+(?:all|everything|the\s+rest)\b"
                           r"|\bvot(?:e|ing)\s+(?:on|for)\s+(?:all|everything)(?:\s+of\s+them)?\s+(?:but|except)\b")


def _stated_votes(raw: str) -> tuple[set[VoteValue], set[VoteValue]]:
    """Every vote the member states in so many words (see _STATED_VOTE), and those of them stated for the measure
    as a whole ('aye for all except ...'). A negated or conditional statement is skipped; a negation counts only in
    the same clause ('... and they did not fall on deaf ears, I'm voting aye tonight.', 2022-11-01 p.133)."""
    low = raw.lower()
    t = re.sub(r"[^a-z' ]", " ", low)        # letter for letter, so positions in t are positions in low
    t = re.sub(r"(?<![a-z])'+|'+(?![a-z])", lambda q: " " * len(q.group()), t)

    def before(i: int) -> str:
        clause = re.split(r"[,;:.!?]|--|\u2014", low[:i])[-1]
        return " ".join(re.sub(r"[^a-z' ]", " ", clause).split()[-5:])

    out: set[VoteValue] = set()
    whole: set[VoteValue] = set()
    for m in _VOTE_FOR_ALL.finditer(t):
        if not _VOTE_NEGATED.search(before(m.start())):
            out.add(VoteValue.AYE)
            whole.add(VoteValue.AYE)
    for m in _STATED_VOTE.finditer(t):
        if _VOTE_NEGATED.search(before(m.start())) or _VOTE_CONDITION.match(t[m.end():]):
            continue
        word = next(g for g in m.groups() if g)
        v = VoteValue.AYE if word in ("aye", "yes", "yea") else VoteValue.NAY
        out.add(v)
        if _VOTE_SCOPE_ALL.match(t[m.end():]):
            whole.add(v)
    for m in _STATED_ABSTAIN.finditer(t):
        if not _VOTE_NEGATED.search(before(m.start()) + " " + m.group(0)):
            out.add(VoteValue.ABSTAIN)
    return out, whole


# 'no' that says no vote: 'No one knows the burden that you carry ...' (Commissioner Rogers before abstaining on the
# PBA settlement, Resolution 69-17, 2017-03-13 p.9: '... I would have to abstain. As that, I abstain.')
_NO_IDIOM = re.compile(r"\bno\s+(?:one|longer|matter|doubt|problem|question|way|less|more|further|other|secret|reason"
                       r"|need|idea|surprise)\b")


# A member correcting their answer in the same breath: 'Aye. Oh, I'm sorry. I abstain.' (Tucci on Resolution 290-20,
# 2020-12-01 p.23; the signed form records the abstention). The last answer is the vote; the first is reported. The
# first answer must be finished ('Aye.'): 'No, I'm sorry -- aye.' may be no answer at all and is left for review.
_SAME_TURN_CORRECTION = re.compile(
    r"(?i)^\W*(aye|yes|yea|nay|no|abstain)\s*[.!]\s+(?:(?:oh|wait|um|uh),?\s+)?"
    r"(?:i'?m\s+sorry|sorry|i\s+mean|correction|my\s+mistake)\b[\s.,!-]+(?:i\s+)?(abstain|aye|yes|yea|nay|no)\b[\s.!]*$")


def same_turn_correction(text: str) -> VoteValue | None:
    """The corrected vote when a member's answer takes back its first word ('Aye. Oh, I'm sorry. I abstain.')."""
    m = _SAME_TURN_CORRECTION.match(text.strip())
    if not m:
        return None

    def value(w: str) -> VoteValue:
        w = w.lower()
        return VoteValue.AYE if w in ("aye", "yes", "yea") else VoteValue.ABSTAIN if w == "abstain" else VoteValue.NAY
    first, last = value(m.group(1)), value(m.group(2))
    return last if last != first else None


# The reporter's note before a reply ('(Inaudible.)Aye', 2016-11-21 p.23; '(Indiscernible - 7:22:48 ) Mr. Biondi ... And I
# vote yes.', 2013-08-06 p.6), and what a scan leaves around a short one: 'e\u00b7 Aye.' (2009-03-03 p.13), 'A ye .e'
# (2010-01-26 p.49), '- -Aye ---------' (2014-02-18 p.14), 'Absolutely, aye. I! ll' (2014-10-07 p.19), "So I' d just
# like to vote yes" (2009-04-20 p.15)
_NOTE_FIRST = re.compile(r"^\s*\([^()]{0,80}\)[\s.,]*(?=[A-Za-z\"'\u201c])")
_SCAN_TAIL = re.compile(r"(?<=[.!?])(?:\s+(?:[Il1|!i]{1,3}))(?:\s*[Il1|!i]{1,3})*\s*$|(?<=[a-z])\s*-{4,}\s*$")
_SCAN_AYE = re.compile(r"(?i)^\W*(?:[a-z]\W+)?a ?y ?e\s?[.,!]*\s?[a-z]?\W*$")
_SPLIT_CONTRACTION = re.compile(r"(?i)\b(I)'\s+(d|m|ll|ve)\b")


def _mend_reply(text: str) -> str:
    """A member's reply without the reporter's note before it and the marks a scan left around it."""
    raw = _NOTE_FIRST.sub("", text.strip(), count=1)
    raw = _SPLIT_CONTRACTION.sub(r"\1'\2", _SCAN_TAIL.sub("", raw)).strip()
    return "Aye." if len(raw) <= 12 and _SCAN_AYE.match(raw) else raw


# The vote as a sentence of its own that opens or closes a reply: 'Absolutely, yes. Congratulations to everyone.'
# (2016-01-19 p.15), '... I've been told by counsel I have no conflict. Yes.' (2010-04-06 p.24), 'No, this was in Tom's
# River. Aye.' (2019-11-07 p.7), 'It was 299, not 229. But aye.' (2023-12-19 p.25)
_LEAD_INS = {"but", "so", "then", "well", "with", "that", "again", "all", "right", "for", "me"}


def _sentence_vote(raw: str) -> VoteValue | None:
    """AYE when the first or the last sentence of the reply is nothing but the vote, and nothing else in the reply
    states another ('No. Aye.', 'I abstain ... Yes.' are left for review)."""
    said = [re.sub(r"[^a-z' ]", " ", x.lower()).split() for x in re.split(r"(?<=[.!?])\s+", raw)]
    said = [x for x in said if x]
    if len(said) < 2:
        return None

    def bare(words: list[str]) -> bool:
        lead = set(words[:-1]) - ({"it"} if set(words[:-1]) & _AFFIRMING_WORDS else set())     # a margin mark read as 'it'
        return words[-1] in ("aye", "yes", "yea") and lead <= _AFFIRMING_WORDS | _LEAD_INS

    opens = bare(said[0]) and set(said[0][:-1]) & _AFFIRMING_WORDS - {"okay", "ok", "oh", "sorry", "i'm", "and"}
    if not (opens or bare(said[-1])):
        return None
    if any(set(x) <= {"no", "nay", "not", "i", "abstain", "vote"} and set(x) & {"no", "nay", "abstain"} for x in said):
        return None
    return VoteValue.AYE if _stated_votes(raw)[0] <= {VoteValue.AYE} else None


def classify_response(text: str) -> VoteValue | str | None:
    """Return a VoteValue, 'ATTENDANCE' for here/present, or None if unrecognized.

    Bracketed reporter notes such as "(No audible response)" are never votes.
    """
    raw = _mend_reply(text)
    if not raw or raw[0] in "([{":
        return None
    if _NOTE_FIRST.match(text) and _yes_then_talk(raw):     # '(Inaudible.) Yes, I am. This is a public hearing.'
        raw = re.sub(r"(?i)^\W*(?:yes|yeah|yep|okay|ok|sure)\b\W*", "", raw)      # (2012-10-02 p.14) answers someone
    # The reporter's notes after the reply are not part of it: 'Happy holidays. Aye. (Whereupon, the meeting was
    # adjourned.) C E R T I F I C A T I O N ...', 'The flu shot didn't hurt that much. Aye. (Pause)'.
    raw = re.split(r"(?i)\((?:whereupon|meeting\s+(?:was\s+)?adjourned|end\s+of\s+(?:the\s+)?(?:recording|audio))"
                   r"|(?-i:C\s?E\s?R\s?T\s?I\s?F\s?I\s?C\s?A\s?T\s?I\s?O\s?N)", raw)[0]
    raw = re.sub(r"(?:\s*\([^()]{0,60}\)[.,]?)+\s*$", "", raw).strip()
    if not raw:
        return None
    corrected = same_turn_correction(raw)
    if corrected is not None:
        return corrected
    # 'No worries. Thank you.' (Mayor Kelly to the Deputy Mayor during the roll call, 2025-10-21 p.36) is no vote;
    # what follows it may be
    cm = _NO_COURTESY.match(raw)
    if cm:
        return classify_response(raw[cm.end():]) if raw[cm.end():].strip() else None
    t = re.sub(r"[^a-z' ]", " ", raw.lower())
    t = re.sub(r"(?<![a-z])'+|'+(?![a-z])", " ", t).strip()   # quote marks typed as apostrophes: ''AYE''
    first = " ".join(t.split()[:4])
    words = set(t.split())
    # the member naming themself: 'Commissioner Tucci is no, yes.' (confirming the clerk's 'you're voting no,
    # correct?', 2019-02-19 p.39)
    # ('Commissioner Tucci, aye.', 2022-10-04 p.52)
    sm = (re.match(r"(?:deputy mayor|mayor|commissioner) [a-z'-]+ (?:is|votes?|says?) (aye|yes|yea|no|nay)\b", t)
          or re.match(r"(?i)\W*(?:deputy mayor|mayor|commissioner) [a-z'-]+, (aye|nay)\b", raw))
    if sm:
        return VoteValue.NAY if sm.group(1).lower() in ("no", "nay") else VoteValue.AYE
    # 'All except for November 7th.' (Petracco on a list of minutes, 2025-02-18 p.5): aye for the rest
    if len(raw) <= 80 and re.match(r"(?i)\W*all\s+(?:of\s+them\s+)?(?:but|except)\b", raw) and not words & {"no", "nay", "abstain"}:
        return VoteValue.AYE
    # ('Voting no.', Commissioner Rogers confirming his vote on Ordinance 3223, 2012-11-20 p.9)
    if re.match(r"^(aye+|yes|yea|i vote yes|vote yes|approve|voting (?:aye|yes|yea))\b", first):  # 'Ayee.': a slip
        if (words & {"nay"} or re.search(r"\bi vote no\b", t)) and not _PARTIAL_EXCEPT.search(raw):
            return None           # says both: leave it for review
        return VoteValue.AYE      # 'Yes, on all but Purchase Order 1300. I vote no on that.': partial exception
    if re.match(r"^(no vote|not voting|did not vote)\b", first):
        return None               # a non-vote while present fits none of the four values
    if re.match(r"^(nay|no|i vote no|vote no|opposed|voting (?:no|nay))\b", first):
        if words & {"aye", "yes", "yea"}:
            # "No, ... aye" is ambiguous: never guess a NAY. A vote stated for all of the measure but part of it
            # stands: 'No --yes on all except the Huddle is a "no".' (2017-06-20 p.45)
            whole = _stated_votes(raw)[1]
            return next(iter(whole)) if len(whole) == 1 and _PARTIAL_EXCEPT.search(raw) else _sentence_vote(raw)
        return VoteValue.NAY
    if re.match(r"^(abstain|i abstain|abstaining|recuse|i recuse|i'?ll abstain|i will abstain|i'?m going to abstain|i'?m abstaining)", first):
        # 'I'll abstain on that one. Aye.' (the executive minutes of one meeting, 2022-11-14 p.5): an abstention on
        # part of the measure, aye on the rest
        closing = re.split(r"(?<=[.!?])\s+", raw.strip())[-1].lower().strip(" .!")
        if re.search(r"\bon\s+(?:that|this|the)\b", t) and closing in ("aye", "yes", "yea"):
            return VoteValue.AYE
        return VoteValue.ABSTAIN
    if re.match(r"^absent\b", first):
        return VoteValue.ABSENT
    # the closing words: 'As amended, aye.', 'Absolutely, aye.', 'Here. Aye.', 'I was looking for -- aye.'
    tail = re.split(r"(?<=[.!?])\s+", re.sub(r"[\s.,;:!?\-'\"]+$", "", raw))[-1]
    last_clause = re.split(r",|;|:|--|\u2014|\.", tail.lower())[-1].strip(" '\"")
    # 'yes' is common in talk ('Song and a dance, yes.' on 2025-05-06 p.5 is a joke, not Tucci's vote): only after
    # an affirmation ('Absolutely, yes.', 'Here. Yes.'); 'aye' after any short lead-in
    lead = t.split()[:-1]
    clause_words = last_clause.split()
    short_aye = (len(raw) <= 60 and not words & {"no", "nay", "abstain", "abstaining", "recuse"}
                 and (last_clause in ("aye", "yea")
                      or (clause_words[-1:] in (["aye"], ["yea"]) and len(clause_words) <= 3
                          and set(clause_words[:-1]) <= _AFFIRMING_WORDS | {"hashtag", "but", "so", "then"})
                      or (last_clause == "yes" and bool(lead) and set(lead) <= _AFFIRMING_WORDS)))
    if re.match(r"^(here|present)\b", first):
        return VoteValue.AYE if short_aye else "ATTENDANCE"
    if re.fullmatch(r"ave|a ye|ay e", t):  # OCR misreads of a bare 'Aye.'
        return VoteValue.AYE
    if short_aye:
        return VoteValue.AYE
    # Remarks first, vote stated explicitly: "I'll vote aye and ...", "I said aye.", "I very proudly vote yes.",
    # "I'm also going to abstain." Every statement in the reply must agree. An abstention also needs a reply that
    # says no aye, yes, no or nay elsewhere ('abstain on the Huddle Inn and vote "yes" for the rest' is left).
    stated, whole = _stated_votes(raw)
    if len(stated) == 1:
        v = next(iter(stated))
        if v != VoteValue.ABSTAIN or not set(_NO_IDIOM.sub(" ", t).split()) & {"aye", "yes", "yea", "no", "nay"}:
            return v
    if len(stated) > 1:
        # different votes on parts of the measure: the one given for all of it stands ('I'll vote "yes" on all
        # and I'll vote "no" on the Huddle', 2017-06-20 p.45; the rest is recorded as a partial exception);
        # otherwise it is left for review
        return next(iter(whole)) if len(whole) == 1 else None
    # "Deputy Chief, good luck in your retirement. Yes." -> the closing word is the vote; "... Heck of a job. Gladly aye."
    if len(raw) < 1500:
        last = re.split(r"(?<=[.!?])\s+", raw.strip())[-1].strip().lower().rstrip(".! ")
        last_words = re.sub(r"[^a-z' ]", " ", last).split()
        if not words & {"no", "nay"} and (
                last in ("aye", "yes", "yea", "i vote yes", "i vote aye")
                or (last_words[-1:] == ["aye"] and len(last_words) <= 3 and set(last_words[:-1]) <= _AFFIRMING_WORDS)):
            return VoteValue.AYE
    if (v := _sentence_vote(raw)) is not None:
        return v
    # 'Again with the exception -- Aye with the exception of September 5th and September 11th.' (2017-10-03 p.13)
    if re.search(r"(?i)(?:--|\u2014|[.])\s*aye,?\s+with\s+the\s+exception\b", raw) and not words & {"no", "nay", "abstain"}:
        return VoteValue.AYE
    # One 'Aye.' standing alone inside the reply, the member then reading on: 'Okay? Aye. WHEREAS, ...',
    # 'The -- my next -- aye. My next resolution is ...', 'Okay. "Aye". One twelve -- number 112-14, we're pulling ...'
    raw_pieces = re.split(r"(?<=[.!?])\s+|--|\u2014", raw)
    pieces = [re.sub(r"[^a-z]", "", x.lower()) for x in raw_pieces]
    if pieces.count("aye") == 1 and not words & {"nay", "abstain", "abstaining", "recuse"} \
            and not re.search(r"\bvote\s+no\b", t):
        k = pieces.index("aye")      # a 'no' said next to it makes it unclear: 'I would say no -- aye.'
        if not re.search(r"\b(?:no|nay)\b", " ".join(raw_pieces[max(0, k - 1):k + 2]).lower()):
            return VoteValue.AYE
    return None


def mixed_stated_votes(text: str) -> bool:
    """True if the reply states different votes for parts of the measure ('I'll vote "yes" on all and I'll vote
    "no" on the Huddle'): the vote for the whole stands and the rest is kept as a partial exception."""
    return len(_stated_votes(text)[0]) > 1


def _first_clause_rest(text: str) -> str:
    """Text after the vote word, e.g. 'Aye. The next one is ...' -> 'The next one is ...'; the vote may be quoted
    ('"AYE." I move the Ordinance.', 2013-04-25 p.20: the motion after the hearing on Ordinance 3230 closed)."""
    m = re.match(r"^\s*\S+?\s?[.!,][\"'\u201d\u2019]*\s+(.*)$", text, re.S)
    if len(text) < 200 and _MOVE_ORDINANCE_BARE.search(text[:m.start(1)] if m else text):
        return text      # the motion before the vote: 'I move the ordinance. Aye.' (Evans, 2011-08-16 p.9)
    return m.group(1) if m else ""


# Where the next item of business begins inside a member's answer
_NEXT_ITEM = re.compile(
    r"(?i)\b(?:whereas|(?:now,?\s+therefore,?\s+)?be\s+it\s+(?:further\s+)?resolved|(?:resolution|ordinance)\s+(?:no\b|number)"
    r"|(?:my|the)\s+next\s+(?:one|resolution|ordinance)|motion\s+(?:to|for)\s+adjourn\w*"
    r"|(?:we|i)\s+(?:also\s+)?have\s+(?:also\s+)?(?:an?\s+|one\s+|another\s+)?(?:application|public\s+hearing|resolution|"
    r"ordinance|executive|minutes))\b")


def _next_item_in_answer(text: str) -> str:
    """The next item of business where a member's answer runs on into it: 'I abstain. BE IT RESOLVED, by the Board of
    Commissioners ... that renewal of club license number 0716-32-020-009 be granted to Carrino DiMaggio ...'
    (2013-07-02 p.21), 'Aye Be it resolved ... that Joseph Donatiello, be appointed Municipal Township Public
    Defender' (2024-01-02 p.18). It begins at the first such words that follow a vote."""
    for m in _NEXT_ITEM.finditer(text):
        if isinstance(classify_response(text[:m.start()]), VoteValue):
            return text[m.start():]
    return ""


_EXCEPT_LIST_END = re.compile(r"(?i)\bexcept(?:ion)?(?:\s+(?:of|for))?\s+(?:(?:deputy\s+mayor|mayor|commissioner)s?\s+"
                              r"[a-z][a-z'-]+\s*(?:,\s*(?:and\s+)?|and\s+))*$")


def _is_call(t: Turn) -> re.Match | None:
    """A clerk calling a member's name. The clerk may be labelled MADAM CLERK, MS PETTAS, etc.;
    any non-member speaker whose whole turn is a name call counts."""
    if _MEMBER.match(t.speaker):
        return None
    if "CLERK" in t.speaker:
        m = _CALL.search(t.text) or _SURNAME_CALL.match(t.text)
        # 'All present, Mayor, except for Commissioner Rogers and Commissioner Petracco.' names, but calls no one
        # (not '... within the exceptions provided for by the statute. Commissioner Tucci?', which is a call)
        if m and _EXCEPT_LIST_END.search(t.text[max(0, m.start() - 120): m.start()]):
            return None
        # 'Okay. Seconded by Commissioner Scarpelli?' asks who seconded; it calls no one (2012-10-02 p.15)
        if m and re.search(r"(?i)\b(?:by|from)\s*$", t.text[:m.start()]):
            return None
        return m
    return _CALL_ONLY.match(t.text)


_UNHEARD_NOTE = re.compile(r"(?i)^\W*\((?:audio|indiscernible|inaudible|break\s+in|loss\s+of)[^()]{0,40}\)\W*$")


def _unheard_call(turns: list[Turn], i: int) -> re.Match | None:
    """A clerk's call the recording lost: 'MADAM CLERK: (Audio interference).' 'COMMISSIONER KELLY: Aye.' (2024-02-20
    p.18). The member who answers with a bare vote is the one called."""
    if "CLERK" not in turns[i].speaker or i + 1 >= len(turns) or not _UNHEARD_NOTE.match(turns[i].text):
        return None
    nm = _MEMBER.match(turns[i + 1].speaker)
    if not nm or not _BARE_VOTE.match(turns[i + 1].text) or not isinstance(classify_response(turns[i + 1].text), VoteValue):
        return None
    return _CALL_ONLY.match(f"Commissioner {nm.group(1).title()}?")


def _votes_in_turn(turns: list[Turn], i: int) -> bool:
    """True when the members give their votes one after another without being called, right after a second:
    'COMMISSIONER PETRACCO: Second.' 'DEPUTY MAYOR EVANS: Aye.' 'COMMISSIONER TUCCI: Aye.' 'COMMISSIONER SCARPELLI:
    Aye.' ... 'MADAM CLERK: Mayor Kelly?' (2025-07-15 p.23). Three members at least, each with a bare vote."""
    if i == 0 or not re.search(r"(?i)\bsecond(?:ed)?\b[\s.,!]*$", turns[i - 1].text):
        return False
    who: list[str] = []
    for t in turns[i:i + 8]:
        nm = _MEMBER.match(t.speaker)
        if nm and _BARE_VOTE.match(t.text) and isinstance(classify_response(t.text), VoteValue):
            if any(_same_member(nm.group(1), n) for n in who):
                break
            who.append(nm.group(1))
        elif not (who and _is_call(t)):
            break
    return len(who) >= 3


# who calls the roll: the clerk, by title or by a name the transcripts use for the clerk, or a speaker the reporter
# did not identify (the reorganization of 2012-05-15)
_CLERK_LABEL = re.compile(r"(?i)CLERK|CLE\s*RK|COURT|MADAM|UNIDENTIFIED|UNKNOWN|SPEAKER|ROSI?A|PETTAS|^$")


def _clerk_called(turns: list[Turn], start: int, end: int) -> bool:
    """True if any call between two turns was made by the clerk or by a speaker who may be the clerk (or the first
    is a member's turn: a call run into it, or votes given in turn)."""
    return any(_is_call(t) and _CLERK_LABEL.search(t.speaker) for t in turns[start:end]) or bool(
        _MEMBER.match(turns[start].speaker))


def _embedded_call(turns: list[Turn], i: int) -> re.Match | None:
    """The clerk's call that the reporter ran into a member's turn: 'COMMISSIONER TUCCI: ... and other matters within
    the exceptions provided for by statute. Commissioner Rogers?' 'COMMISSIONER ROGERS: Aye.' (2017-06-20 p.17). A
    call only when the member named answers next with a vote."""
    t = turns[i]
    sm = _MEMBER.match(t.speaker)
    if not sm or i + 1 >= len(turns) or len(t.text) < 60:
        return None
    m = _CALL.search(t.text)
    if not m or _same_member(m.group(2).upper(), sm.group(1)):
        return None
    nm = _MEMBER.match(turns[i + 1].speaker)
    if (nm and _same_member(nm.group(1), m.group(2).upper())
            and isinstance(classify_response(turns[i + 1].text), VoteValue) and not _yes_then_talk(turns[i + 1].text)):
        return m
    return None


def _mislabelled_call(turns: list[Turn], i: int) -> re.Match | None:
    """A call inside a roll call that the reporter put under a member's name, or that the Mayor made: 'COMMISSIONER
    EVANS: Commissioner Tucci.' 'COMMISSIONER TUCCI: Aye.' (2015-11-23 p.81), 'MAYOR TUCCI: Commissioner Scarpelli?'
    'COMMISSIONER SCARPELLI: ... and I proudly vote aye.' (2022-02-15 p.65). The turn is nothing but the call, and the
    member named answers next with a vote."""
    t = turns[i]
    if not _MEMBER.match(t.speaker) or i + 1 >= len(turns) or not (m := _CALL_ONLY.match(t.text)):
        return None
    nm = _MEMBER.match(turns[i + 1].speaker)
    if nm and _same_member(nm.group(1), m.group(2).upper()) and not _yes_then_talk(turns[i + 1].text) \
            and isinstance(classify_response(turns[i + 1].text), VoteValue):
        return m
    return None


# A vote as a sentence of its own, and then the next business: 'MAYOR PETRACCO: Aye. We will move on to resolutions'
_VOTE_THEN_ON = re.compile(r"(?i)^\W*(?:aye|nay)\b[\"'\u201d\u2019]?\s?[.!][\"'\u201d\u2019]?\s+\S")


def _yes_then_talk(text: str) -> bool:
    """A turn that opens with 'Yes' and goes on to something other than a vote: 'Public hearings from Mr. Tucci.'
    'COMMISSIONER TUCCI: Yes, this is an ordinance to fix the salary of a newly created position ...' (2012-10-16
    p.5) takes the floor, it does not answer a roll call."""
    m = re.match(r"(?i)\W*(?:yes|yeah|yep|okay|ok|sure)\b\W*", text)
    rest = text[m.end():] if m else ""
    return len(rest.split()) > 6 and not isinstance(classify_response(rest), VoteValue)


def _same_member(a: str, b: str) -> bool:
    """The clerk's 'Commissioner Rogers?' answered by 'COMMISSIONER RODGERS:' is the same member."""
    return a == b or (snap_member(a) == snap_member(b) and snap_member(a) in ALL_KEYS)


# Words that start a new motion: a roll call never continues across them.
# ('one second' / 'just a second' is a moment, not a motion seconded: 'Commissioner, just let me interrupt you one
# second, although respectfully.', Mayor Petracco during the 2012-11-20 roll call on Ordinance 3223, p.9)
_NEW_MOTION = re.compile(r"(?i)\b(?:so\s+mov|move\s+(?:it|the|to|that)|i\s+move|(?<!\bone\s)(?<!\ba\s)second(?:ed)?\b"
                         r"(?!\s+(?:reading|meeting|time|one|page|item|half)\b)|resolution\s+no|"
                         r"be\s+it\s+(?:further\s+)?resolved|ordinance\s+(?:no|number)|whereas)")


def _resume_after_debate(turns: list[Turn], i: int, called: list[str], limit: int = 30) -> int | None:
    """The clerk's next call after the Board argues in the middle of a roll call: within ``limit`` turns, every one
    of them a member's or the clerk's (no resident, counsel or unidentified speaker), with no motion, second or new
    reading among them. On 2012-11-20 (pp.10-12) Commissioner Evans voted no on Ordinance 3223 and then argued with
    Mayor Petracco for 23 turns before the clerk called Commissioner Scarpelli."""
    for j in range(i, min(i + limit, len(turns))):
        t = turns[j]
        m = _is_call(t)
        if m:
            pre = t.text[:m.start()]
            if _NEW_MOTION.search(pre) or _ROLL_BREAK.search(pre):
                return None
            return None if any(_same_member(m.group(2).upper(), n) for n in called) else j
        if not (_MEMBER.match(t.speaker) or "CLERK" in t.speaker) or _NEW_MOTION.search(t.text) \
                or _ROLL_BREAK.search(t.text):
            return None
    return None


# ('COMMISSIONER ROGERS: Aye. Commissioner Tucci?' 'COMMISSIONER TUCCI: Aye.', 2015-07-21 p.19: the clerk's call, without
# her label)
_ENDS_IN_CALL = re.compile(r"(?:^|[.!?]\s+)(?:Commissioner|(?:Deputy\s+)?Mayor)\s+[A-Z][a-z]+\s*\?\s*$")


def _is_question(t: Turn) -> bool:
    """A member's question during a roll call ('Could you read that again, Mayor?'), not the clerk calling a name."""
    return t.text.rstrip().endswith("?") and not _is_call(t) and not _ENDS_IN_CALL.search(t.text)


def _resume_index(turns: list[Turn], i: int, called: list[str], limit: int = 6) -> int | None:
    """After an interjection inside a roll call, the index of the clerk's next call of a member not yet called,
    if it comes within ``limit`` turns and no new motion intervenes. None: the roll call has ended."""
    for j in range(i, min(i + limit, len(turns))):
        m = _is_call(turns[j])
        if m:
            # the clerk reading the next resolution and then calling the roll starts a new roll call
            # ('Thank you, Mayor. Whereas Section 8 of the Open Public Meeting Act ... Commissioner Kelly?')
            pre = turns[j].text[:m.start()]
            if _NEW_MOTION.search(pre) or _ROLL_BREAK.search(pre):
                return None
            name = m.group(2).upper()
            return None if any(_same_member(name, n) for n in called) else j
        if _NEW_MOTION.search(turns[j].text) or _ROLL_BREAK.search(turns[j].text):
            return None
    return None


# A roll call never continues past the end of a recording, a continued session or a new meeting notice: on
# 2019-05-07 p.89 the attendance call of the session continued on May 13 followed the meeting's last vote.
_ROLL_BREAK = re.compile(r"(?i)\bend\s+of\s+(?:the\s+)?recording\b|\bcontinuation\s+(?:meeting|of\s+the\s+meeting)\b|"
                         r"\bsession\s+resumed\b|\bmeeting\s+(?:is\s+)?(?:now\s+)?adjourned\b|"
                         r"open\s+public\s+meetings?\s+(?:act|law)|notice\s+of\s+this\s+meeting")


# The meeting notice read just before the attendance call, and the clerk's summary right after it
_MEETING_NOTICE = re.compile(r"(?i)open\s+public\s+meetings?\s+(?:act|law)|notice\s+of\s+this\s+meeting")
_ALL_PRESENT = re.compile(r"(?i)\W*(?:all|everyone(?:'s|\s+is)?|everybody(?:'s|\s+is)?)\s+(?:are\s+)?present\b")
# Who is away, said in the record: the clerk's 'All present, except for Mayor Petracco.' (2015-05-19 p.3),
# 'Commissioner Rogers is absent, excused.', 'Mayor Tucci had to be excused from the meeting.' (2021-03-16 p.20),
# 'Commissioner Tucci has left tonight's meeting.' (2015-07-07 p.20), 'Mayor Petracco, who's not here this evening'
_TITLED = r"(?:deputy\s+mayor|mayor|commissioner)s?\s+([a-z][a-z'-]+)"
_ALL_PRESENT_EXCEPT = re.compile(r"(?i)\b(?:all|everyone(?:'s|\s+is)?)\s+(?:are\s+)?present\b[^.?!]{0,30}?"
                                 r"\bexcept(?:ion)?(?:\s+(?:of|for))?\s+([^.?!]{3,160})")
# ('excused from voting' is a recusal by a member in the room, never a departure)
_EXCUSED = r"excused(?!\s+from\s+(?!the\s+meeting))"
_NAMED_AWAY = re.compile(r"(?i)\b" + _TITLED + r"\s*,?\s+(?:is\s+(?:absent|" + _EXCUSED + r"|not\s+(?:here|present|"
                         r"with\s+us|in\s+attendance))|who(?:'s|\s+is)\s+not\s+(?:here|present|with\s+us)|has\s+left\b|"
                         r"had\s+to\s+(?:leave|be\s+excused)|left\s+(?:the|tonight'?s)\s+meeting|has\s+been\s+" + _EXCUSED + r"|"
                         # 'with the exception of Mayor Cocchiola who exited the public session at 9:13 a.m.' (2012-01-17 p.74)
                         r"(?:who\s+)?(?:has\s+)?exited\s+(?:the\s+)?(?:public\s+session|meeting|room|dais))")
# A member's own word that they are leaving: 'Aye. I am going to be leaving the meeting at this point' (2015-12-01 p.13)
_SELF_LEAVING = re.compile(r"(?i)\bI(?:'m|\s+am)\s+(?:going\s+to\s+(?:be\s+)?)?leaving\s+(?:the\s+meeting|now|"
                           r"at\s+this\s+point)|\bI\s+(?:have|need)\s+to\s+leave\s+(?:now|at\s+this\s+point|the\s+meeting)")
_LEFT_MEETING = re.compile(r"(?i)\bhas\s+left\b|\bleft\s+(?:the|tonight'?s)\s+meeting|had\s+to\s+(?:leave|be\s+excused)")


def presence_events(window: str, day: dt.date | None, known: set[str]) -> list[str]:
    """Members the record shows away, in the order it says so, from the transcript text between two roll calls:
    the clerk's 'All present, except for Mayor Petracco.', 'Commissioner Rogers is absent, excused.',
    'Mayor Tucci had to be excused from the meeting.', or a member's own 'I am going to be leaving the meeting'.
    Only members in ``known`` count. Speaking is not taken as being back in the room: reporters label a reading
    with the name of the member whose item it is ('COMMISSIONER TUCCI: Be it resolved ...' on 2012-10-02 p.18, read
    while he was absent); only a vote or an attendance answer is."""
    events: list[tuple[int, str]] = []
    pos = 0
    for line in window.split("\n"):
        speaker, _, text = line.partition(": ")
        um = _MEMBER.match(speaker) if text else None
        if um:
            who = snap_member(um.group(1), day)
            if who in known:
                events += [(pos + len(speaker) + 2 + m.start(), who) for m in _SELF_LEAVING.finditer(text)]
        names: list[tuple[int, str]] = []
        for m in _ALL_PRESENT_EXCEPT.finditer(line):
            names += [(m.start(1) + n.start(), n.group(1)) for n in re.finditer(r"(?i)" + _TITLED, m.group(1))]
        names += [(m.start(), m.group(1)) for m in _NAMED_AWAY.finditer(line)]
        for at, raw in names:
            who = snap_member(raw, day)
            if who in known:
                events.append((pos + at, who))
        pos += len(line) + 1
    return [who for _, who in sorted(events)]


# Another member answers for the one called: 'COMMISSIONER KELLY: He stepped out.' (2021-04-06 p.46),
# 'MAYOR PETRACCO: Commissioner Tucci has left tonight's meeting.' (2015-07-07 p.20)
_STEPPED_OUT = re.compile(r"(?i)\b(?:he|she|the\s+mayor|commissioner\s+[a-z'-]+)\s+(?:just\s+)?step(?:ped)?\s+(?:out|away)\b"
                          r"|\bhas\s+left\b|\bleft\s+(?:the\s+(?:room|dais|meeting)|tonight'?s\s+meeting)\b")


# A member's short answer given after a remark or a prompt: 'Okay, no.' (after 'I don't know. Are you sure it's a
# no?'), or a correction: 'No, no. All right. I'm mixed up guys, sorry.' (after 'Aye.' and the clerk's 'No?').
_LATE_VOTE = re.compile(r"^\s*(?:(?:okay|ok|all\s+right|alright|then|well|so|oh|sorry),?\s+)?(aye|yes|yea|nay|no|abstain)\b"
                        r"(?:[\s,.!-]+\1\b)?[\s.,!-]*(?P<rest>.*)$", re.I | re.S)
_SELF_CORRECTION = re.compile(r"\b(?:mixed\s+up|i\s+mean|i\s+meant|correction|my\s+mistake|sorry)\b", re.I)
# what prompts a correction: the clerk querying the answer ('No?', 'Is that a no?') or another member saying the
# vote ('No.', 'No --', 'It's a no.')
_VOTE_PROMPT = re.compile(r"^\s*(?:(?:is|was)\s+that\s+(?:an?\s+)?|it'?s\s+an?\s+)?(?:aye|yes|no|nay)\b\W*$", re.I)


# 'I'll vote the same way, Madam Clerk.' / 'I'm going to vote the same way' ('the same way as ...' names whom);
# 'Same.' (Tucci, 2024-10-01 p.20)
_SAME_WAY = re.compile(r"(?i)^\W*(?:and\s+)?(?:(?:i'?ll|i\s+will|i'?m\s+going\s+to|i\s+am\s+going\s+to)\s+vote\s+"
                       r"(?:the\s+)?same\s+way\b(?!\s+as\b)|(?:the\s+)?same(?:\s+here)?\W*$|ditto\W*$)")
# the clerk asking what a member's answer was: 'Was that an aye, Commissioner?'
_VOTE_QUERY = re.compile(r"(?i)\b(?:was|is)\s+that\s+(?:an?\s+)?(aye|yes|yea|no|nay|abstain\w*)\b[^?]{0,40}\?")


# A member who has voted takes the vote back in so many words: 'Okay. I will abstain.' (2014-10-07 p.41, after counsel's
# 'Commissioner, you have to abstain on all of them.'); 'Excuse me. I'm absent/excused.' (p.49, of the minutes of a
# meeting the member had missed). Unlike a bare 'No.', these answer no other question.
_NOW_ABSTAINS = re.compile(r"(?i)^\W*(?:(?:okay|ok|oh|yes|yeah|all\s+right|alright|excuse\s+me|(?:i'?m\s+)?sorry)\W+)*"
                           r"(?:i(?:'ll|\s+will|\s+have\s+to|\s+need\s+to|\s+must|'m\s+going\s+to|\s+am\s+going\s+to)?\s+)?abstain\b")
_NOW_ABSENT = re.compile(r"(?i)^\W*(?:(?:okay|ok|oh|excuse\s+me|(?:i'?m\s+)?sorry)\W+)*i(?:'m|\s+am|\s+was)\s+absent"
                         r"(?:\W+(?:and\s+)?excused)?\W*$")
# the part of a motion that the abstention is for: 'Abstain on the meeting that you were not present with.' /
# 'For July 19, 2016.' (2016-09-06 p.19, a motion to approve the minutes of three sessions)
_FOR_A_PART = re.compile(r"(?i)\b(?:on|for)\s+(?:the\s+(?:meeting|minutes|one|item)s?\s+(?:that|of|for|you|when|where)\b|(?:the\s+)?(?:jan|feb|mar|apr|may|jun|jul|aug|sep|"
                         r"oct|nov|dec)[a-z]*\.?\s+\d|(?:that|item|p\.?\s?o\.?)\s+(?:one|item|number|no\b))")


def _late_vote(text: str) -> VoteValue | None:
    m = _LATE_VOTE.match(text)
    if not m:
        return None
    rest = m.group("rest").strip()
    if rest and not (len(rest) <= 120 and _SELF_CORRECTION.search(rest)):
        return None
    w = m.group(1).lower()
    return VoteValue.AYE if w in ("aye", "yes", "yea") else VoteValue.ABSTAIN if w == "abstain" else VoteValue.NAY


def _takes_back(ex: RollEntry, first: object, t: Turn, prev: Turn | None, at: int) -> bool:
    """A member who has voted yes or no then abstains, or asks to be put down as absent, in so many words: the later
    answer is the vote and the first is kept in ``corrected``; where it is for a part of the motion, the vote stands and
    the words are kept in ``part``. True if the entry was updated."""
    absent = _NOW_ABSENT.match(t.text)
    if first not in (VoteValue.AYE, VoteValue.NAY) or not (absent or _NOW_ABSTAINS.match(t.text)):
        return False
    if _FOR_A_PART.search(t.text) or prev is not None and _FOR_A_PART.search(prev.text):
        said = " \u2026 ".join(filter(None, [f"{prev.speaker}: {_spaces(prev.text)[:200]}" if prev else "", _spaces(t.text)[:200]]))
        if said not in ex.part:
            ex.part = " \u2026 ".join(filter(None, [ex.part, said]))
        return True
    ex.corrected = ex.corrected or ex.raw
    ex.raw, ex.full, ex.page, ex.at = t.text[:300], t.text, t.page, at
    ex.value, ex.issue = (VoteValue.ABSENT if absent else VoteValue.ABSTAIN), ""
    return True


def _vote_after_remark(entries: list[RollEntry], t: Turn, prev: Turn | None = None, at: int = -1) -> bool:
    """'COMMISSIONER KELLY: Could you read that again?' ... 'COMMISSIONER KELLY: Aye.': the bare vote a member
    gives after a remark replaces the unreadable first reply. A member who had answered and, prompted by the clerk
    or another member, answers differently corrects the vote: 'COMMISSIONER ROGERS: Aye.' 'THE CLERK: No?'
    'COMMISSIONER ROGERS: No, no. All right. I'm mixed up guys, sorry.' (2019-02-19 p.40); the first answer is
    kept in ``corrected`` and reported. True if an entry was updated."""
    um = _MEMBER.match(t.speaker)
    if not um:
        return False
    ex = next((e for e in entries if _same_member(e.name, um.group(1))), None)
    if ex is None or (ex.issue and ex.issue != "stepped_out"):
        return False
    first = ex.value if ex.value is not None else (classify_response(ex.raw) if not ex.issue else None)
    if isinstance(first, VoteValue):
        late = _late_vote(t.text)
        prompted = prev is not None and _VOTE_PROMPT.match(prev.text) is not None
        if _takes_back(ex, first, t, prev, at):
            return True
        if late is None or late == first or not (prompted or _SELF_CORRECTION.search(t.text)):
            return False
        ex.corrected = ex.corrected or ex.raw
        ex.raw, ex.full, ex.page, ex.value, ex.at = t.text[:300], t.text, t.page, late, at
        return True
    if _BARE_VOTE.match(t.text):
        # back in the room: the vote replaces 'stepped out'
        ex.raw, ex.full, ex.page, ex.issue, ex.at = t.text[:300], t.text, t.page, "", at
        return True
    late = _late_vote(t.text)
    asked = _VOTE_QUERY.search(prev.text) if prev is not None else None
    if asked and re.match(r"(?i)\W*(?:yes|yeah|yep|correct)\b", t.text):
        # 'MADAM CLERK: Was that an aye, Commissioner?' 'COMMISSIONER ROGERS: Yes, it was.' (2014-08-05 p.75)
        w = asked.group(1).lower()
        late = VoteValue.NAY if w in ("no", "nay") else VoteValue.ABSTAIN if w.startswith("abstain") else VoteValue.AYE
    elif late is None and not ex.issue:
        # the vote given at the end of the member's next turn, after an exchange: 'COMMISSIONER EVANS: 15 years
        # and I probably won't be that old to be gone ...' ... 'COMMISSIONER EVANS: I agree with you. ... That's my
        # understanding and that's why I vote yes.' (2018-04-03 p.26-28). A 'Yes' that opens the turn answers
        # whoever spoke ('UNIDENTIFIED: (Indiscernible). COMMISSIONER EVANS: Yes, it was.', 2022-11-01 p.134;
        # 'MAYOR KELLY: Aye. Commissioner Tucci.' 'COMMISSIONER TUCCI: Yes. Thank you. Whereas, ...'), so only
        # what follows it can be the vote.
        rest = re.sub(r"(?i)^\W*(?:yes|yeah|yep|no|nope|okay|ok)\b\W*", "", t.text)
        said = classify_response(rest) if rest.strip() else None
        late = said if isinstance(said, VoteValue) and said != VoteValue.ABSENT else None
    if late is None:
        return False
    ex.raw, ex.full, ex.page, ex.issue, ex.value, ex.at = t.text[:300], t.text, t.page, "", late, at
    return True


# words of substance before the first name called (not 'Okay.', 'Thank you, Mayor.')
_LEAD_WORDS = re.compile(r"(?i)\b(?!okay\b|thank\b|sorry\b|right\b|commissioner\b|mayor\b|madam\b|sir\b)[a-z]{4,}")

# a new motion, or its second, on the floor
_MOVED_ANEW = re.compile(r"(?im)\bI(?:'ll|\s+will|\s+would\s+like\s+to)?\s+(?:also\s+)?move\b|\bso\s+moved?\b|"
                         r"\bmove\s+(?:the|it|that)\b|:\s*(?:I(?:'ll)?\s+)?second(?:ed)?\s*[.,!]?\s*$")


def _resumes(prev: RollCall, call: RollCall) -> bool:
    """The clerk goes on with a roll call that a member's remarks broke off: the members called now were not called
    before, and nothing was moved in between. 'Oh, I'm sorry. I didn't finish the --' (2025-10-07 p.24); 'Commissioner,
    is it '23 or '22?' (2021-12-21 p.28); 'The second ordinance was --' (2023-07-06 p.11)."""
    if prev.attendance or call.attendance:
        return False
    said, again = ({snap_member(e.name): e.value for e in rc.entries} for rc in (prev, call))
    if not call.window.strip():
        # Not a word in between: the clerk called a member twice, and went on ('Commissioner Tucci?' 'Aye.' 'Commissioner
        # Tucci?' 'She didn't hear you.' 'Aye, I said.' 'Oh, I'm sorry. Commissioner Evans?', 2019-03-05 p.143), or took the
        # roll call from the top ('I apologize. Commissioner Rogers?', 2013-07-16 p.9). The answers are the same.
        return all(None in (said[who], again[who]) or said[who] == again[who] for who in said.keys() & again.keys())
    return (not said.keys() & again.keys() and 3 <= len(said.keys() | again.keys()) <= 5
            and not _MOVED_ANEW.search(call.window) and any(isinstance(v, VoteValue) for v in said.values()))


def _take_up_again(prev: RollCall, call: RollCall) -> None:
    """Add the rest of a roll call to its beginning. The member who broke it off may vote in between: 'COMMISSIONER
    EVANS: -- let's have it on the record and make sure we know that. Aye.' 'MADAM CLERK: Commissioner Evans, for the
    record, that is an aye?' 'COMMISSIONER EVANS: Yes.' (2014-07-15 p.91)."""
    said = [m.groups() for m in re.finditer(r"(?m)^(?:COMMISSIONER|(?:DEPUTY\s+)?MAYOR)\s+([A-Z'-]+)\s*:\s*(.+)$", call.window)]
    for e in prev.entries:
        if e.value is None and not e.uncalled:
            for name, text in reversed(said):
                value = classify_response(text) if snap_member(name) == snap_member(e.name) else None
                if isinstance(value, VoteValue):
                    e.full, e.raw, e.value = f"{e.full or e.raw} ... {text}", text[:300], value
                    e.page, e.issue = call.window_page, ""
                    break
    for e in call.entries:
        first = next((x for x in prev.entries if snap_member(x.name) == snap_member(e.name)), None)
        if first is None:
            prev.entries.append(e)
        elif first.value is None and e.value is not None:
            prev.entries[prev.entries.index(first)] = e
    prev.end = call.end


# A vote said outright: 'aye' has no other use at these meetings, 'yes' has many
_OUTRIGHT = re.compile(r"(?i)\bayes?\b|\bi\s+(?:[a-z]+\s+){0,3}vote\s+(?:yes|no|nay)\b|\babstain(?:ing)?\b|\brecus(?:e|ing)\b")
# the clerk asking a member for the vote: "Commissioner Tucci? I'm not sure if I called your name", 'Commissioner Rogers,
# you said yes?', 'Commissioner Evans, for the record, that is an aye?', 'Mayor, is that -- I need your vote.'
_ASKS_FOR_VOTE = re.compile(r"(?i)\byour\s+(?:vote|name)\b|\bskip(?:ped)?\s+you\b|\byou\s+(?:said|say|voted?)\b|"
                            r"\bthat(?:'s|\s+is|\s+was)?\s+an?\s+(?:aye|yes)\b")
# ('COMMISSIONER TUCCI: Yes.' 'MAYOR COCCHIOLA: And you vote yes.', 2009-03-31 p.94)
_CONFIRMS_VOTE = re.compile(r"(?i)^\W*(?:okay\W+)?(?:(?:and|so)\s+)?(?:you\s+vote|that(?:'s|\s+is|\s+was)\s+an?)\W+(?:yes|aye)\b")
# What ends the time in which a vote can still be given: another motion, a vote by voice, the next reading
_ANEW = re.compile("|".join([_NEW_MOTION.pattern.removeprefix("(?i)"), _ROLL_BREAK.pattern.removeprefix("(?i)"),
                             r"\bmotion\b|\bin\s+favou?r\b|\badjourn"]), re.I)


def _claim_stray_votes(turns: list[Turn], calls: list[RollCall]) -> None:
    """Give a vote a member said outright, but no roll call took up, to the roll call it was said in: one without a vote
    from that member, going on at the time ('COMMISSIONER KELLY: I would like to see it.' 'THE CLERK: Sure.' 'COMMISSIONER
    KELLY: Okay. I'm going to abstain.', 2020-10-06 p.106), just ended with no new motion since ('MAYOR PETRACCO: I
    abstain.' after the clerk's last call, 2012-07-03 p.10), or about to begin, once the motion was made ('COMMISSIONER
    TUCCI: Second.' 'COMMISSIONER SCARPELLI: Aye.' 'MS. ROSARIO: Commissioner Petracco?', 2009-02-03 p.46)."""
    taken = {e.at for rc in calls for e in rc.entries if e.at >= 0 and e.issue != "speaker_mismatch"}
    votes = [rc for rc in calls if not rc.attendance]
    # whom the clerk calls after whom at this meeting
    order: dict[str, Counter[str]] = {}
    for rc in votes:
        for a, b in zip(rc.entries, rc.entries[1:]):
            order.setdefault(snap_member(a.name), Counter())[snap_member(b.name)] += 1

    def precedes(who: str, rc: RollCall) -> bool:
        nxt = order.get(who, Counter()).most_common(1)
        return bool(nxt) and nxt[0][1] >= 3 and nxt[0][0] == snap_member(rc.entries[0].name)

    def lacks(rc: RollCall, who: str) -> bool:
        voted = {snap_member(e.name) for e in rc.entries if isinstance(e.value, VoteValue)}
        return who not in voted and len(voted) < 5

    for i, t in enumerate(turns):
        nm = _MEMBER.match(t.speaker)
        who = snap_member(nm.group(1)) if nm else ""
        if who not in ALL_KEYS or i in taken:
            continue
        if _NOW_ABSTAINS.match(t.text) or _NOW_ABSENT.match(t.text):
            # 'MAYOR PETRACCO: I vote yes for all of them, except for --' 'MR. GENITEMPO: Commissioner, you have to abstain on
            # all of them.' 'MAYOR PETRACCO: Yeah.' ... 'Okay. I will abstain.' (2014-10-07 p.41)
            rc = next((r for r in reversed(votes) if r.start <= i and (i < r.end or i - r.end <= 6 and not any(
                _ANEW.search(x.text) for x in turns[r.end: i]))), None)
            ex = next((e for e in rc.entries if snap_member(e.name) == who and e.at < i), None) if rc else None
            if ex and _takes_back(ex, ex.value, t, turns[i - 1] if i else None, i):
                continue
        value = classify_response(t.text)
        asked = (i > 0 and not _MEMBER.match(turns[i - 1].speaker) and _ASKS_FOR_VOTE.search(turns[i - 1].text)
                 or i + 1 < len(turns) and _CONFIRMS_VOTE.search(turns[i + 1].text))
        if not isinstance(value, VoteValue) or value == VoteValue.ABSENT or not (_OUTRIGHT.search(t.text) or asked):
            continue
        rc = next((r for r in votes if r.start <= i < r.end), None)
        if rc is None:
            said = _OUTRIGHT.search(t.text)
            own = t.text[: said.start()] if said else ""
            before = next((r for r in reversed(votes) if r.end <= i), None)
            unanswered = before is not None and before.entries[-1].value is None and _same_member(before.entries[-1].name, who)
            if before and lacks(before, who) and not _ANEW.search(own) and (
                    # (called last, and heard after the next motion: 'MADAM CLERK: Mayor Tucci.' 'COMMISSIONER SCARPELLI:
                    # Sorry.' 'COMMISSIONER PETRACCO: Second.' 'MAYOR TUCCI: Aye.', 2021-04-20 p.21)
                    unanswered and i - before.end <= 3
                    or i - before.end <= 6 and not any(_ANEW.search(x.text) for x in turns[before.end: i])):
                rc = before
            after = next((r for r in votes if r.start > i), None)
            # (the motion just made, or this member just called)
            moved = _NEW_MOTION.search(own + " " + " ".join(x.text for x in turns[max(0, i - 2): i])) or any(
                (c := _is_call(x)) and _same_member(c.group(2).upper(), who) for x in turns[max(0, i - 8): i])
            # nothing in between but who seconded: 'THE CLERK: Okay. I'm sorry. This was seconded by -- did you second?'
            # or the clerk goes on with the member she always calls next: 'COMMISSIONER EVANS: Aye.' 'MADAM CLERK: Commissioner
            # Scarpelli?' (2015-02-03 p.30); 'Commissioner Rogers, you said yes?' 'Yes.' 'Okay.' (2017-12-05 p.31)
            between = turns[i + 1: after.start] if after else []
            if rc is None and after and after.start - i <= 5 and (
                    moved and all(len(x.text) <= 80 and re.search(r"(?i)\bsecond(?:ed)?\b", x.text) for x in between)
                    or precedes(who, after) and not any(_ANEW.search(x.text) for x in between)):
                rc = after
        if rc is None or not lacks(rc, who):
            continue
        # 'MADAM CLERK: Commissioner Rogers?' 'COMMISSIONER TUCCI: Aye.' (2015-07-07 p.27, Tucci having left): the answer
        # of the member called, under the wrong name, unless that member is heard as well
        called = _is_call(turns[i - 1]) if i else None
        if called and not _same_member(called.group(2).upper(), who) and not any(
                _same_member(called.group(2).upper(), e.name) and isinstance(e.value, VoteValue) for e in rc.entries) and not any(
                _MEMBER.match(x.speaker) and _same_member(_MEMBER.match(x.speaker).group(1), called.group(2).upper())
                and isinstance(classify_response(x.text), VoteValue) for x in turns[i + 1: max(rc.end, i + 1) + 1]):
            continue
        rc.entries[:] = [e for e in rc.entries if snap_member(e.name) != who]
        new = RollEntry(nm.group(1), t.text[:300], value, t.page, full=t.text, uncalled=True, at=i)
        rc.entries.insert(sum(e.at < i for e in rc.entries), new)


def parse_transcript_rollcalls(pages: list[PageText]) -> list[RollCall]:
    turns = to_turns(pages)
    calls: list[RollCall] = []
    found = 0                      # roll calls read so far, those joined to the one before them included
    i = 0
    window_start = 0
    carry = ""
    while i < len(turns):
        in_turn = _votes_in_turn(turns, i)
        if not (_is_call(turns[i]) or in_turn or _embedded_call(turns, i) or _unheard_call(turns, i)):
            i += 1
            continue
        start = i
        entries: list[RollEntry] = []
        if in_turn:
            entries.append(RollEntry(_MEMBER.match(turns[i].speaker).group(1), turns[i].text[:300], None, turns[i].page,
                                     full=turns[i].text, uncalled=True, at=i))
            i += 1
        while i < len(turns):
            m = (_is_call(turns[i]) or (_embedded_call(turns, i) if i == start else _mislabelled_call(turns, i))
                 or _unheard_call(turns, i))
            if not m:
                um = _MEMBER.match(turns[i].speaker)
                nxt_call = i + 1 < len(turns) and _is_call(turns[i + 1])
                after_question = _is_question(turns[i - 1])
                if entries and _vote_after_remark(entries, turns[i], turns[i - 1] if i else None, i):
                    i += 1
                    continue
                # a member's reply whose call the reporter did not take down, inside the roll call
                # (never an answer to a question just asked: 'Could you read that again, Mayor?' 'No.')
                if (entries and um and not after_question
                        and not any(_same_member(um.group(1), e.name) for e in entries)
                        and (_BARE_VOTE.match(turns[i].text) or (len(turns[i].text) <= 40 and nxt_call)
                             # the presiding member, last to vote, goes on with the agenda: 'Aye. We will move on
                             # to resolutions, Commissioner Rogers.' (2012-07-03 p.6; the call was lost to the scan)
                             or (len(entries) >= 3 and _VOTE_THEN_ON.match(turns[i].text)))
                        and classify_response(turns[i].text) is not None):
                    entries.append(RollEntry(um.group(1), turns[i].text[:300], None, turns[i].page, full=turns[i].text,
                                             uncalled=True, at=i))
                    i += 1
                    continue
                # an exchange in the middle of the roll call: resume at the clerk's next call
                # (a member whose call got no readable answer may be called again: 'Commissioner Tucci?' 'COMMISSIONER
                # RODGERS: Correction. ...' 'MADAM CLERK: Okay. Commissioner Tucci?' 2014-02-04 p.5)
                answered = [e.name for e in entries if not e.issue and classify_response(e.raw) is not None]
                # while a member called has not answered, the clerk may come back after a longer exchange:
                # 'Commissioner Tucci, I'm sorry.' ... seven turns on why the ordinance is being defeated ... 'So,
                # Commissioner Tucci, you're voting no, correct?' (2019-02-19 p.38-39)
                # (only in the clerk's roll call: the Mayor's 'Commissioner Tucci.' in public comment gives the floor)
                longer = len(answered) < len(entries) and "CLERK" in turns[start].speaker
                j = _resume_index(turns, i, answered, 8 if longer else 6) if entries else None
                if j is None and entries and len(entries) < 5 and "CLERK" in turns[start].speaker:
                    j = _resume_after_debate(turns, i, answered)
                if j is not None:
                    for k in range(i, j):
                        _vote_after_remark(entries, turns[k], turns[k - 1] if k else None, k)
                    i = j
                    continue
                break
            t = turns[i]
            name = m.group(2).upper()
            if entries and re.match(r"(?i)\W*(?:oh,?\s+)?(?:i'?m\s+)?sorry\b", t.text):
                entries[-1].out_of_turn = True
            prev = next((e for e in entries if _same_member(name, e.name)), None)
            if prev is not None:
                # The clerk calls a member a second time: after an answer, that is the next roll call (the
                # reading of the next resolution was not taken down as a turn of its own); after no answer,
                # the call is repeated and the first one is dropped.
                # A reply taken down without its call ('No.' said while prompting another member) gives way to
                # the member's own call.
                # A member called out of turn ('Commissioner Scarpelli??' 'Aye.' 'I'm sorry. Commissioner Rogers?',
                # 2012-05-15 p.35) is called again in turn.
                if (not prev.issue and not prev.uncalled and not prev.out_of_turn
                        and classify_response(prev.raw) is not None
                        and not (m.re is not _CALL_ONLY and _ACK_RECALL.match(t.text[:m.start()]))):
                    break
                entries.remove(prev)
            nxt = turns[i + 1] if i + 1 < len(turns) else None
            nm = _MEMBER.match(nxt.speaker) if nxt else None
            if nxt and not nm:
                cm = _COURTESY.match(nxt.speaker)
                nm = cm if cm and _same_member(cm.group(1), name) and snap_member(name) in ALL_KEYS else None
            after = turns[i + 2] if i + 2 < len(turns) else None
            am = _MEMBER.match(after.speaker) if after else None
            if nxt and nm and _same_member(nm.group(1), name):
                entries.append(RollEntry(name, nxt.text[:300], None, nxt.page, full=nxt.text, at=i + 1))
                i += 2
                if len(entries) >= 3 and _READING.search(nxt.text, 3) and classify_response(nxt.text) is not None:
                    break
            elif (nxt and nm and am and _same_member(am.group(1), name) and not _STEPPED_OUT.search(nxt.text[:200])
                  and classify_response(nxt.text) is None and isinstance(classify_response(after.text), VoteValue)):
                # another member speaks before the one called answers: 'THE CLERK: Commissioner Petracco?
                # COMMISSIONER TUCCI: My daughter's birthday. COMMISSIONER PETRACCO: Aye.' (2019-05-07 p.85)
                entries.append(RollEntry(name, after.text[:300], None, after.page, full=after.text, at=i + 2))
                i += 3
            elif nxt and nm:
                # The transcript attributes the reply to a different member than the one called; when that
                # member says the one called stepped out or left, the one called cast no vote: ABSENT.
                issue = "stepped_out" if _STEPPED_OUT.search(nxt.text[:200]) else "speaker_mismatch"
                entries.append(RollEntry(name, f"{nxt.speaker}: {nxt.text[:200]}", None, nxt.page, issue, at=i))
                i += 2
            else:
                trailing = t.text[m.end():].strip()
                entries.append(RollEntry(name, trailing or "(no response recorded)", None, t.page, "no_response", at=i))
                i += 1
        if len(entries) < 2:
            continue
        values = []
        before: RollEntry | None = None
        for e in entries:
            if e.value is not None:          # set by a correction or a late answer
                values.append(e.value)
                before = e
                continue
            v = classify_response(e.raw) if not e.issue else (VoteValue.ABSENT if e.issue == "stepped_out" else None)
            if v is None and not e.issue and len(e.full) > len(e.raw):
                # the vote stated at the end of a longer speech ('... So I proudly vote aye.')
                v = classify_response(e.full)
                v = v if isinstance(v, VoteValue) else None
            if (v is None and not e.issue and before is not None and isinstance(before.value, VoteValue)
                    and before.value != VoteValue.ABSENT and _SAME_WAY.match(e.raw)):
                # 'I'll vote the same way, Madam Clerk.' repeats the vote of the member called just before
                v, e.same_as = before.value, before.name
            values.append(v)
            before = e
            if isinstance(v, VoteValue):
                e.value = v
            elif v is None and not e.issue:
                e.issue = "no_response" if re.search(r"no (audible )?response|inaudible", e.raw, re.I) else "unrecognized_response"
        if sum(v is not None for v in values) < min(3, len(values)) and not _clerk_called(turns, start, i):
            # A resident asking the members in turn what they think: 'MR. HENNING: Any other Commissioners? ...
            # Commissioner Evans.' 'COMMISSIONER EVANS: Yes. For most of the Commissioners addressed, if you
            # actually look at why ...' (public comment on a school referendum, 2017-10-03 p.92-94) is no roll call.
            continue
        attendance = sum(1 for v in values if v == "ATTENDANCE") >= len(values) / 2
        if not attendance and "ATTENDANCE" in values:
            # 'COMMISSIONER TUCCI: Aye. ... MAYOR SCARPELLI: Here. THE CLERK: All present, Mayor, except for ...'
            # (2019-06-18 p.15-16): members answering the attendance call with 'Aye' do not make it a vote
            opening = " ".join(t_.text for t_ in turns[max(0, start - 1): start + 1])
            after = turns[i].text if i < len(turns) else ""
            attendance = bool(_MEETING_NOTICE.search(opening) or _ALL_PRESENT.match(after))
        window_turns = turns[window_start:start]
        window = (carry + "\n" if carry else "") + "\n".join(
            f"{w.speaker}: {w.text}" if w.speaker else w.text for w in window_turns)
        # What was said in the turn of the first call, before the name, is part of what was voted on: the reading the call was
        # run into, or the clerk's own words ('Okay, the resolution 153-14 was introduced by Mayor Alphonse Petracco,
        # seconded by Commissioner Joseph Scarpelli. I'm going to read you the roll call. Commissioner Rogers?', 2014-06-17 p.26)
        em = _is_call(turns[start]) or _embedded_call(turns, start)
        if em and not in_turn and _LEAD_WORDS.search(lead := turns[start].text[:em.start()]):
            window += f"\n{turns[start].speaker}: {lead}"
        found += 1
        call = RollCall(found, entries, window, window_turns[0].page if window_turns else turns[start].page,
                        turns[start].page, attendance, start, i)
        if calls and _resumes(calls[-1], call):
            _take_up_again(calls[-1], call)
        else:
            calls.append(call)
        last = turns[i - 1]
        courtesy = _COURTESY.match(last.speaker)       # 'MR. PETRACCO: I abstain. Be it resolved ...' (2013-06-18 p.31)
        a_member = _MEMBER.match(last.speaker) or courtesy and snap_member(courtesy.group(1).upper()) in ALL_KEYS
        carry = _first_clause_rest(last.text) if a_member else ""
        if not carry and a_member and (rest := _next_item_in_answer(last.text)):
            carry = f"{last.speaker}: {rest}"
        if (not carry and entries[-1].value is None and _NEXT_ITEM.search(last.text)
                and (entries[-1].full == last.text or entries[-1].issue == "speaker_mismatch")):
            # 'MADAM CLERK: Deputy Mayor Evans?' 'COMMISSIONER EVANS: BE IT RESOLVED by the board of commissioners ...
            # overcharges for block 14001 C1073 for $164.04 ...' (2014-01-24 p.22): the vote was not taken down, and
            # what was is the reading the next roll call is on (or it is another member's reading: 'MADAM CLERK: Mayor
            # Petracco?' 'COMMISSIONER EVANS: BE IT RESOLVED ... refund overpayment of the property taxes', 2013-01-15)
            carry = f"{last.speaker}: {last.text}"
        window_start = i
    _claim_stray_votes(turns, calls)
    return calls


# ---------------------------------------------------------------------------
# Measure identification for transcript roll calls
# ---------------------------------------------------------------------------

# A motion that can only be procedural, said as the motion itself ('Move the bills.', 'Motion to adjourn.').
_PROCEDURAL_MOTION = re.compile(r"(?i)\b(?:i\s+)?(?:move|motion\s+(?:to|for))\s+(?:to\s+)?(?:approve\s+|accept\s+|pay\s+)?"
                                r"(?:the\s+)?(?:bills|bill\s+list|minutes|adjourn|continue\s+(?:the|this)\s+meeting)\b")


_PUBLIC_COMMENT_CLOSED = re.compile(r"(?i)\bclose\s+(?:the\s+)?public\s+(?:comments?|portion)\b(?!.*\bresol)", re.S)


_CLOSED_SESSION_ITEM = re.compile(r"executive|closed\s+session|private\s+session", re.I)


_PROCEDURAL = [
    ("MINUTES", re.compile(r"\bminutes\b", re.I)),
    ("BILLS", re.compile(r"\bbill list|\bbills\b", re.I)),
    ("COMMUNICATIONS", re.compile(r"\bcommunications?\b|\bcorrespondence\b|event application", re.I)),
    ("REPORTS", re.compile(r"\breports?\b", re.I)),
    # 'we need a motion to go into executive to discuss litigation and -- personnel' (2018-01-16 p.6)
    # (and the closed-session resolution itself: 'WHEREAS, Section 8 of the Open Public Meetings Act ... permits the
    # exclusion of the public from a meeting in certain circumstances')
    # ('We have a need for -- to go into a short executive to discuss two resolutions', 2025-12-02 p.40)
    ("EXEC SESSION", re.compile(r"executive\s+session|\b(?:go|going)\s+(?:in)?to\s+(?:an?\s+)?(?:(?:short|brief|quick)\s+)?"
                                r"executive|closed\s+session"
                                # 'I do have a need for an executive for -- hopefully short, for potential litigation.'
                                # (2017-07-05 p.7), 'just a short executive on contract negotiations' (2019-01-15 p.10)
                                r"|\bneed\s+(?:for\s+)?an?\s+(?:very,?\s+)*(?:(?:short|brief|quick)\s+)?executive\b"
                                r"|\ban?\s+(?:very,?\s+)*(?:short|brief|quick)\s+executive\b"
                                r"|\bexclusion\s+of\s+the\s+public\b", re.I)),
    ("ADJOURN", re.compile(r"\badjourn", re.I)),
    # 'Can I have a motion to continue the meeting until Friday -- ... 11:00 a.m.' (2019-05-07 p.85): the
    # meeting goes on at a later sitting, which is not an adjournment
    ("CONTINUE MEETING", re.compile(r"\bmotion\s+to\s+continue\s+(?:the|this)\s+meeting\b"
                                    r"|\bcontinue\s+(?:the|this)\s+meeting\s+(?:to|until|'?til)\b", re.I)),
    # a hearing whose subject was not identified (an ordinance whose number was not recognised, the budget, a
    # grant application) is not the residents' comment period
    ("PUBLIC HEARING", re.compile(r"\b(?:open|clos)\w*(?:[\s\-_\u2013\u2014|]+of)?[\s\-_\u2013\u2014|]+(?:up[\s\-_\u2013\u2014|]+)?"
                                  r"(?:(?:the|a|this)[\s\-_\u2013\u2014|]+)?public[\s\-_\u2013\u2014|]+hearing", re.I)),
    ("PUBLIC COMMENT", re.compile(r"open (?:up )?(?:the )?(?:meeting|it) to the public|public (?:comment|portion)"
                                  r"|close (?:the )?public(?!\s+hearing)", re.I)),
]


# a turn that moves or seconds the motion: 'COMMISSIONER PETRACCO: Move it.' / 'COMMISSIONER ROGERS: Second.'
# Wording of a closed-session resolution (N.J.S.A. 10:4-12, -13): the public excluded, the matters to be discussed.
_CLOSED_SESSION_TEXT = re.compile(
    r"\bexclu\w*\b.{0,60}?\bpublic\b|\bpublic\b.{0,30}?\bexclu\w*|\bmatters?\s+to\s+be\s+discussed|\bclosed\s+"
    r"(?:executive\s+)?session|\bto\s+discuss\b|\bnegotiations?\b|\blitigation\b|\bpersonnel\b|\battorney[- ]client\b",
    re.I | re.S)
_MOVED_TURN = re.compile(r":\s*(?:I'?ll\s+)?(?:move\s+it|so\s+mov\w*|second(?:ed)?)\b", re.I)
# a resolution moved or read ('I move the resolution.', 'be it resolved'): a procedural word before it is part of
# the resolution's text or of earlier business, not the motion ('... a contract with Viper Communications for the
# Avaya Phone System maintenance ... I move the resolution.', 2015-05-19 -- not the communications vote)
_RES_MOVED = re.compile(r"\bmove\s+(?:the|this)\s+resolution|\bresolution\s+as\s+(?:read|written)"
                        r"|\bbe\s+it\s+(?:further\s+)?resolved", re.I)
# words of a resolution or ordinance, which the clerk's reading of the correspondence does not have
_NOT_CORRESPONDENCE = re.compile(r"\bresol\w*|\bwhereas\b|\bhereby\b|\bordinance\b", re.I)
# a motion that names another step ('Motion to close.'), not going into executive session
_OTHER_MOTION = re.compile(r"\b(?:motion|move)\s+to\s+(?:close|open|adjourn|approve|accept|pay|table|amend|introduce|adopt)\b",
                           re.I)


def _procedural_hits(w: str) -> list[tuple[int, str]]:
    """(position, label) of each procedural keyword that can name the motion put to the vote. A question about
    executive session asked after the motion was moved and seconded is not that motion: 'could we have a motion to
    close the public portion of the meeting? COMMISSIONER PETRACCO: Move it. COMMISSIONER ROGERS: Second. MADAM
    CLERK: Are we going into executive? MAYOR SCARPELLI: Let's close this portion first.' (2017-08-15 p.49); nor is
    one answered by a motion to do something else ('COMMISSIONER PETRACCO: Are we going to executive? MAYOR TUCCI:
    Executive, yes. COMMISSIONER EVANS: Motion to close.', 2021-02-02 p.25). The
    clerk reading the closed-session resolution after the second ('... move into closed executive session to
    discuss: Negotiations?', 2022-07-05 p.42) is not a question about it."""
    last_moved = max((m.start() for m in _MOVED_TURN.finditer(w)), default=-1)
    hits = []
    for mid, rx in _PROCEDURAL:
        for m in rx.finditer(w):
            if mid == "EXEC SESSION" and re.match(r"[^.!?\n;:]{0,40}\?", w[m.end():]) and (
                    m.start() > last_moved >= 0 or _OTHER_MOTION.search(w[m.end():])):
                continue
            # a hearing opened or closed long before the vote is not the motion voted on ('... open public hearing on
            # it. And then we'll move to ...' then the budget amendment moved, 2017-09-11 p.27)
            if mid == "PUBLIC HEARING" and len(w) - m.start() > 700:
                continue
            # A resolution moved after the keyword is the motion voted on. The closed-session resolution is read after
            # the motion to go into executive session, so after 'executive session' it is that resolution only if it
            # reads like one: not the meeting-schedule resolution explaining 'when we do have to go into a public --
            # an executive session, not to keep the public waiting ... I move the resolution' (2014-12-02 p.20).
            if _RES_MOVED.search(w[m.end():]) and (mid != "EXEC SESSION" or not _CLOSED_SESSION_TEXT.search(w)):
                continue
            # 'correspondence' names the clerk's item only when what follows is the reading of it, not 'we had
            # correspondence going back and forth' (2018-11-20) or a motion on the ordinance a letter was about
            # ('We received correspondence from the Planning Board ... to adopt the ordinance as amended', 2015-10-27)
            if mid == "COMMUNICATIONS" and m.group(0).lower() == "correspondence" and (
                    len(w) - m.start() > 1500 or _NOT_CORRESPONDENCE.search(w[m.end():])):
                continue
            # the hearing on the budget: 'Is there anyone else that would like to speak to the board this evening in
            # respect to the 2011 budget? COMMISSIONER EVANS: Move the close the public hearing.' (2011-06-07 p.24)
            if mid == "PUBLIC HEARING" and _BUDGET_HEARING.search(w, max(0, m.start() - 400), m.end()):
                mid = "BUDGET HEARING"
            hits.append((m.start(), mid))
    # A motion 'to go to the --' cut off after an executive session was asked for: 'I do have a need for a very,
    # very short executive ... So we -- for contract negotiating. ... I need a motion to go to the --' (2019-06-06
    # p.7). The clerk's list of the evening's business read in between ('minutes from May 17th for approval and two
    # applications') is not the motion.
    for m in _GO_TO_CUT.finditer(w):
        if _EXEC_WORD.search(w[max(0, m.start() - 1200):m.start()]):
            hits.append((m.start(), "EXEC SESSION"))
    return hits


_GO_TO_CUT = re.compile(r"\bmotion\s+to\s+go\s+(?:in)?to\s+(?:the\s+|an?\s+)?--", re.I)
_EXEC_WORD = re.compile(r"\bexecutive\b|\bclosed\s+session\b|\bconference\s+session\b", re.I)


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
# The resolution a motion acts on, named in its reading, is not the one voted: 'be it resolved ... that Resolution
# number 77-09 be, and is hereby, rescinded. So move.' (2009-03-17 p.26), 'that budget transfer Resolution 305-14,
# adopted on December 2nd, 2014, is hereby rescinded. So moved.' (2014-12-16 p.49)
_ACTED_ON = re.compile(r"(?i)[^.?!]{0,80}?\b(?:is|be)\b,?\s+(?:and\s+is\s+)?hereby,?\s+(?:rescinded|repealed|amended|modified"
                       r"|corrected|revised)\b|,?\s*(?:which\s+was\s+)?adopted\s+(?:on\s+)?(?:January|February|March|April|May"
                       r"|June|July|August|September|October|November|December)\b")
# ('140-21, relating to the Nutley Volunteer Rescue Squad is tabled this evening', 2021-06-15 p.11)
_SET_ASIDE = re.compile(r"(?i)[^.?!]{0,70}?\b(?:tabled|tabling|withdrawn|withdrawing|pulled|pulling|deferred|deferring"
                        r"|postponed|postponing)\b(?![^.?!]*\b(?:untabled|off the table)\b)")
# A resolution set aside before its number is read ('I'm going to pull this Resolution 253-19', 2019-10-15 p.44), or
# put off to a later agenda right after it ('My first resolution, 140-21 ... It should be on ... the agenda for the
# next meeting. My next resolution, 141-21', 2021-06-15 p.12).
# ('I'm going to pull Resolutions 25-22 and 26-22. With your permission, Mayor?', then the text of No. 28-22, 2022-01-18 p.25)
_SET_ASIDE_BEFORE = re.compile(r"(?i)\b(?:pull(?:ing)?|tabl(?:e|ing)|withdraw(?:ing)?|defer(?:ring)?|postpon(?:e|ing)|hold(?:ing)?)"
                               r"\s+(?:this\s+|the\s+|that\s+|these\s+)?(?:resolutions?\s+)?(?:numbers?\s+|nos?\.?\s*)?"
                               r"(?:\d{1,3}(?:\s*-\s*\d{2})?\s*(?:,\s*and|,|and|&)\s*)*$")
# ... or said right after it, up to a comma or two away: '180-21, which is a change order for CME Associates, I'm going
# to table that for this evening ... Next resolution.' (2021-08-03 p.15), 'Resolutions Number 245-25 and 346-25, we'll
# hold those.' (2025-12-02 p.34), 'Resolution number 260-14 is not on the agenda for this evening.' (2014-11-06 p.10),
# 'Resolution No. 25-13 addressing legislation has been moved to the next meeting.' (2013-01-15 p.24), 'Resolution 221-14 is
# not required tonight and will not be read. Next Resolution.' (2014-09-16 p.27, before No. 224-14)
_LAID_BY = re.compile(r"(?i)[^.?!]{0,110}?\b(?:(?:(?:I'm|I\s+am|we're|we\s+are)\s+going\s+to|I'll|I\s+will|we'll|we\s+will)\s+"
                      r"(?:table|hold|pull|withdraw|defer|postpone)\s+(?:that|those|this|it|them)\b"
                      r"|is\s+not\s+(?:on\s+the\s+agenda|required|needed|necessary)\b|will\s+not\s+be\s+(?:read|introduced|offered)\b|(?:has|have)\s+been\s+(?:moved|carried|put\s+off)\s+to\s+(?:the|our)\s+next\s+meeting\b)")
# ... or named by its subject only: 'I have deferred my resolution this evening that's listed concerning broadcasting of our
# commission meetings so that the Commissioners have ample time to discuss this' (2014-04-01 p.26, before the raffle licences)
_DEFERRED_SENTENCE = re.compile(r"(?i)(?<![^\s])[^.?!]{0,120}\b(?:have|has|had|'ve)\s+(?:deferred|tabled|postponed|pulled|withdrawn)\s+"
                                r"(?:my|our|the|this|that|a)\s+(?:\w+\s+){0,3}?resolution\b[^.?!]*[.?!]")
_PUT_OFF = re.compile(r"(?i)\b(?:agenda\s+for\s+the\s+next\s+meeting|on\s+the\s+next\s+(?:meeting'?s?\s+)?agenda"
                      r"|(?:until|to)\s+the\s+next\s+meeting|at\s+(?:a|the)\s+later\s+(?:date|meeting))\b")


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
        if _LAID_BY.match(w[m.end():m.end() + 150]) or _SET_ASIDE_BEFORE.search(w[max(0, m.start(2) - 60):m.start(2)]):
            continue
        a, b, y = int(m.group(2)), int(m.group(5)), m.group(6)
        if m.group(4).lower() in ("through", "thru", "to") and 0 < b - a <= 30:
            out += [f"RES {n}-{y}" for n in range(a, b + 1)]
        else:
            out += [f"RES {a}-{y}", f"RES {b}-{y}"]
    # 'I have four resolutions. 120, 121, 122, 123-18.' (2018-05-01 p.25), the year said once for them all
    for m in re.finditer(rf"\b((?:\d{{1,3}}\s*,\s*)+)(?:and\s+)?(\d{{1,3}})-({yy})\b", w):
        run = [int(n) for n in re.findall(r"\d+", m.group(1))] + [int(m.group(2))]
        if run == list(range(run[0], run[0] + len(run))):
            out += [f"RES {n}-{m.group(3)}" for n in run if f"RES {n}-{m.group(3)}" not in out]
    single = re.compile(r"(\b\w+\s+)?(?:resolution\s+)?(?:number\s+|no\.?\s*)?\b(\d{1,3})-(%s)\b" % yy, re.I)
    singles = list(single.finditer(w))
    for k, m in enumerate(singles):
        pre = (m.group(1) or "").lower()
        # ('moving by resolution of 141-23 and to adopt the 2023 Municipal Budget as amended', 2023-06-20 p.17, is
        # the number itself)
        if re.match(r"(per|rescind|amend|amending|pursuant|by|under|of)\s", pre) and not (
                pre.startswith("of") and re.search(r"(?i)\bresolution\s+$", w[max(0, m.start() - 20):m.start()])):
            continue
        # up to the next number read (or 400 characters): where a put-off to the next meeting would be said
        upto = min(singles[k + 1].start() if k + 1 < len(singles) else len(w), m.end() + 400)
        if (_SET_ASIDE.match(w[m.end():m.end() + 100]) or _LAID_BY.match(w[m.end():m.end() + 150]) or _ACTED_ON.match(w[m.end():m.end() + 120])
                or _SET_ASIDE_BEFORE.search(w[max(0, m.start(2) - 60):m.start(2)])
                or (k + 1 < len(singles) and _PUT_OFF.search(w, m.end(), upto))
                or _OTHER_SERIES.search(w[max(0, m.start(2) - 80):m.start(2)])):
            continue
        rid = f"RES {int(m.group(2))}-{m.group(3)}"
        if rid not in out:
            out.append(rid)
    return out


# Someone who is neither on the Board, nor its clerk, nor the Township's attorney: 'MS. LANDRY:', 'Mr. Moore:' (run into the line
# before, 2022-10-18 p.9). (Members are printed so at times: 'MR. ROGERS: Resolution 215-13 on behalf of Commissioner Evans.')
_FROM_THE_FLOOR = re.compile(r"\bM(?:R|S|RS)\.?\s(?!(?:%s|HARKINS|GENITEMPO|BRUNO)\b)[A-Z][A-Z'-]+\s*:"
                             r"|\bM(?:r|s|rs)\.?\s(?!(?i:%s|harkins|genitempo|bruno)\b)[A-Z][a-z'-]+\s*:" % (("|".join(sorted(ALL_KEYS)),) * 2))
_ANY_LABEL = re.compile(r"\b(?:CLERK|(?:MAYOR|COMMISSIONER)\s[A-Z][A-Z'-]+|M(?:R|S|RS|r|s|rs)\.?\s[A-Z][A-Za-z'-]+)\s*:"
                        r"|\b[A-Z][a-z]+\s[A-Z][A-Za-z'-]+,\s\d{1,4}\s[A-Z][^:\n]{3,40}:")      # 'Rory Moore, 111 Passaic Avenue:'


def _said_in_passing(w: str, spoken: list[str], items: dict[str, AgendaItem]) -> set[str]:
    """Of the resolution numbers said before a vote, those that are not what was moved.

    Asked about from the floor, and not said again once the public was done: on 2022-10-18 a resident asked about Nos.
    280-22 and 275-22 (p.9-10); the motion that followed was No. 278-22's, and the other two were moved later that night.

    Said by a member going over the evening's items, before a motion to go into closed session or to close the public
    comment: 'I have the next resolution, which is 338-16 ... Make a motion to go to public. -- Go to executive.'
    (2016-12-20 p.7-9). A closed-session resolution of that number, or a resolution read after it, is what was moved."""
    if not spoken:
        return set()
    at = {s: [m.start() for m in re.finditer(rf"\b{s[4:].replace('-', chr(92) + 's*-' + chr(92) + 's*')}\b", w)] for s in spoken}
    out: set[str] = set()
    labels = list(_ANY_LABEL.finditer(w))
    floor = [m for m in _FROM_THE_FLOOR.finditer(w)]
    floor += [m for m in labels if "," in m.group(0)]
    if floor:
        last = max(m.start() for m in floor)
        done = next((m.start() for m in labels if m.start() > last), len(w))
        for s, ps in at.items():
            who = max((m.start() for m in labels if ps and m.start() < ps[0]), default=-1)
            if ps and who in {m.start() for m in floor} and ps[-1] < done + 60:
                out.add(s)
    proc = max(_procedural_hits(w), default=None)
    if proc is not None and proc[1] in ("EXEC SESSION", "PUBLIC COMMENT") and len(w) - proc[0] < 700:
        for s, ps in at.items():
            if not ps or proc[0] - ps[-1] < 1500 or _CLOSED_SESSION_ITEM.search(items[s].description if s in items else ""):
                continue
            read = _READS_RESOLUTION.search(w, ps[-1])
            if read is None or proc[1] == "EXEC SESSION" and _CLOSED_SESSION_TEXT.search(w, read.start()):
                out.add(s)
    return out


def _numbers_moved(w: str, yy: str, items: dict[str, AgendaItem]) -> list[str]:
    """The resolution numbers read aloud before a vote that can be what was moved."""
    spoken = _spoken_resolutions(w, yy)
    passing = _said_in_passing(w, spoken, items)
    return [s for s in spoken if s not in passing]


# Between the words: spaces, or a rule the scan left ('COMMISSIONER EVANS: Close the --------------------------- Public
# Hearing.', 2010-12-07 p.52); and the noun forms ('We need a vote on the closure of the public hearing.', p.50;
# 'close of public hearing', 2012-08-21 p.5; 'closing of the Public Hearing', 2025-05-06 p.36).
# what may stand between the words: spaces, dashes and a scan's margin marks ('Move to close L_ the Public Hearing',
# 2010-12-07 p.50). Not nested repeats: a long rule of dashes must not make the search take exponential time.
_HS = r"[\s\-_\u2013\u2014|]+(?:L_[\s\-_\u2013\u2014|]+)?"
# 'Would you close the hearing?' (2012-10-16 p.5); 'I move that the public portion -- I'm sorry -- the public hearing'
# 'COMMISSIONER TUCCI: Is closed.' (2013-12-17 p.21)
_HEARING = re.compile(rf"(open|clos)\w*(?:{_HS}of)?(?:{_HS}up)?(?:(?:{_HS}the)?{_HS}public|{_HS}(?:the|this)){_HS}hearing"
                      rf"|\bmove\b[^.?!]{{0,80}}?\bpublic{_HS}hearing{_HS}(?:(?:COMMISSIONER|MAYOR)\s+[A-Z'-]+:\s*)?"
                      rf"(?:be|is){_HS}(open|clos)ed", re.I)


# The hearing opened and closed in one breath: 'MAYOR TUCCI: Okay, I'll open the public hearing. UNIDENTIFIED SPEAKER:
# Close.' (2012-03-06 p.9), '... we need to open the public hearing. ... COMMISSIONER EVANS: Close it. MAYOR PETRACCO:
# Second.' (2015-12-15 p.38)
_CLOSE_AT_ONCE = re.compile(r":\s*(?:(?:I\s+)?(?:move|motion)\s+to\s+)?close(?:\s+(?:it|that))?\s*\.\s*"
                            r"(?:(?:COMMISSIONER|MAYOR|UNIDENTIFIED|MR\.|MS\.)[A-Z .'-]{0,40}:\s*Second(?:ed)?\W*)?$", re.I)


def _hearing_verbs(text: str) -> list[str]:
    """'open' or 'close' for each motion on a public hearing in the text, in order."""
    verbs = ["close" if (m[1] or m[2]).lower().startswith("clos") else "open" for m in _HEARING.finditer(text)]
    return verbs + ["close"] if verbs[-1:] == ["open"] and _CLOSE_AT_ONCE.search(text) else verbs
# A hearing on the budget, which is no ordinance: 'Is there anyone else that would like to speak to the board this
# evening in respect to the 2011 budget? -- Move the close the public hearing.' (2011-06-07 p.24)
# 'anyone ... that would like to address the board about our budget resolution? ... Move to close the public
# hearing.' (2013-04-25 p.14)
_BUDGET_HEARING = re.compile(r"(?i)\b(?:on|to|regarding|concerning|about|of)\s+(?:the|our)\s+(?:(?:19|20)\d\d\s+)?(?:municipal\s+)?"
                             r"budget\b(?!\s+(?:appropriation|cap\b|transfer))|\bbudget\s+hearing\b"
                             r"|\bhearing\s+on\s+the\s+(?:(?:19|20)\d\d\s+)?(?:municipal\s+)?budget\b")
# The call for comment on the budget itself: 'Anybody else want to be heard on the budget tonight? We need to close the
# public hearing.' (2019-05-07 p.67). Not the cap bank ordinance's hearing, whose talk says it 'will not have any
# impact on our budget' before 'Open up the public hearing on this ordinance.' (3469, 2021-05-04 p.17).
_BUDGET_CALL = re.compile(r"(?i)\b(?:heard|speak|comment|address)\b[^.?!]{0,80}\bbudget\b(?!\s+(?:appropriation|cap\b|transfer))"
                          r"[^.?!]{0,40}[.?!]")


def _budget_heard(w: str, ords_at: list[tuple[int, str]]) -> bool:
    """Whether the window ends with the budget's public hearing being opened or closed, whatever ordinances were
    named in the hours of talk before it."""
    tail = w[-400:]
    return (_BUDGET_CALL.search(tail) is not None and _HEARING_STEP.search(tail) is not None
            and not any(p >= len(w) - 400 for p, _ in ords_at) and not _ORD_MOVED.search(tail))


# Several resolutions put to one vote: 'I will combine', 'vote jointly on both of those', 'I move the resolutions',
# '286 through 289-26'
_COMBINED_RESOLUTIONS = re.compile(r"\bcombin\w*|\bconsolidat\w*|\bjointly\b|\btogether\b(?!\s+with)"
                                   r"|\bmove\s+(?!(?:in|into|on|onto|to|through|forward|ahead|along|over)\b)"
                                   r"(?:(?:the|these|those|both|all)\s+)?(?:\w+\s+){0,2}resolutions\b"
                                   r"|\bmove\s+(?:them|both(?:\s+of\s+them)?|all\s+(?:of\s+)?(?:them|these|those|three|four|five))\b"
                                   r"|\b\d{1,3}(?:\s*-\s*\d{2})?\s*(?:through|thru)\s*\d{1,3}\s*-\s*\d{2}\b"
                                   r"|\b\d{1,3}\s*-\s*\d{2}(?:\s*(?:,\s*(?:and\s+)?|\s+and\s+|\s*&\s*)\d{1,3}\s*-\s*\d{2}\b)+",
                                   re.I)


_JOINING_WORD = re.compile(r"(?i)combin|consolidat|jointly|together")


# What the last motion before a roll call was about. Resolution text often cites ordinances
# ("funds are available in ... Capital Ordinance 3029L"), so an ordinance number alone does not
# make a vote an ordinance vote: the motion closest to the roll call decides.
_RES_MOTION = re.compile(r"\b(?:move|moved|offer|offered|adopt)\w*\s+(?:the\s+|this\s+|that\s+|a\s+)?"
                         r"(?:following\s+)?resolution|\bresolution\s+(?:no\.?|number|#)?\s*\d{1,3}\s*-\s*\d{2}\b"
                         r"|be\s+it\s+(?:further\s+)?resolved"
                         # 'Be resolved by the Board of Commissioners ... that ... the following transfers' (2025-02-04
                         # p.22, after 'We have no ordinances on for a second reading. So moving to resolutions')
                         r"|\bbe\s+resolved\s+(?:by|that)\b", re.I)
_ORD_MOTION = re.compile(r"\b(?:move|moved|introduce|introduced|adopt|adopted|pass|passed)\w*\s+(?:the\s+|this\s+|that\s+|an?\s+)?"
                         r"(?:following\s+|bond\s+)?ordinance|\b(?:first|second|final)\s+reading|\bfinal\s+passage"
                         r"|ordinance\s+(?:on|for)\s+(?:first|second|final)", re.I)
# An ordinance number cited as a funding source or account, not as the measure voted on.
_ORD_REFERENCE_CONTEXT = re.compile(
    r"(?:(?:appropriat\w*|accounts?|fund\w*|monies|certified|charged?|chargeable|authoriz\w*\s+by|pursuant\s+to|"
    r"amend\w*|supplement\w*|repeal\w*|available|described|provided|financed|cancel\w*|balances?)\W+(?:\w+\W+){0,4}"
    r"|\b(?:from|under|in)\s+(?:the\s+)?)$", re.I)
# 'Bond Ordinance No. 3055' / 'Capital Ordinance No. 3104' name the measure itself; the adjective is part of the name
_BUDGET_AMENDMENT = re.compile(r"\s*amend\w*\s+(?:the\s+)?introduced\b.*\bbudget\b", re.I)
_PARTIAL_ABSTAIN = re.compile(r"\b(?:abstain\w*|recus\w*)\b", re.I)
# 'With the exception of December 20th, aye.': part of the measure is excepted without saying how
# '... with the exception of Item 18-01934, which I'm voting no on'; 'Yes on all except Huddle which I'll vote "no"'
_PART_NO = re.compile(r"(?i)\bvot(?:e|ed|ing)\s+[\"'\u201c]?no(?:t\s+in\s+favor)?\b|\bno\s+on\b|\bis\s+a\s+[\"'\u201c]?no\b")
_PARTIAL_EXCEPT = re.compile(r"\bexcept(?:ion|ing)?\b|\bother\s+than\b|\ball\s+but\b|\bon\s+(?:all\s+)?the\s+rest\b", re.I)
_BARE_ORD_NUMBER = re.compile(r"\b(?:number|no\.?|#)\s*(\d{4})(?![0-9A-Za-z])", re.I)
# A motion with no measure named: "I'll move it." / "So moved." / "Move to adopt." / "Motion."
_BARE_MOTION = re.compile(r"\bmove\s+(?:it|that)\b|\bso\s+moved?\b|\bmove\s+(?:to\s+)?adopt\w*|\bmotion\b", re.I)
_NOT_AN_ADOPTION = re.compile(r"resolution|minutes|\bbills?\b|adjourn|executive|closed\s+session|public\s+"
                              r"comment|consent|table\b|\bclose\b|\bopen\b|hearing|amend", re.I)
_ORD_MENTION = re.compile(r"(?:(?:capital|bond|general)\s+)?ordinance\s+(?:number|no\.?|#)?\s*(\d{4})(?![0-9A-Za-z])", re.I)
# The transcript writes a number as it was spoken: 'Ordinance Number 34-65' (thirty-four sixty-five, 2021-03-02),
# 'The next ordinance is 3229' (2013-02-05), 'This is 3591, an ordinance of the Board ...' (2025-07-15),
# 'Open the public hearing. Anybody like to be heard on 3339?' (2016-07-05), 'Ordinance for introduction, 3390, an
# ordinance to amend ...' (2018-06-07).
# One motion that moves several ordinances read in turn ("I move all three ordinances", "move both of these
# ordinances").
_MOVE_SEVERAL_ORDINANCES = re.compile(
    r"\bmove\s+(?:all\s+(?:two|three|four|five|six|\d)|both)\s+(?:of\s+)?(?:these\s+|the\s+|those\s+)?ordinances\b", re.I)

_ORD_MENTION_SPOKEN = re.compile(
    r"(?:(?:capital|bond|general)\s+)?ordinance\s+(?:number|no\.?|#)?\s*(\d{2})[-\u2013 ](\d{2})(?![0-9A-Za-z-])"
    # 'ordinance number 317 8 which is to add a handicapped parking spot on Howard Place' (2011-10-04 p.13)
    r"|\bordinance\s+(?:number\s+|no\.?\s*|#\s*)?(\d{3} \d|\d \d{3}|\d \d \d \d|\d{2} \d \d)(?! ?[0-9A-Za-z-]\d|\d|-)"
    r"|\bordinance\s+is\s+(?:number\s+|no\.?\s*)?(\d{4})(?![0-9A-Za-z])"
    r"|\b(?:this\s+is|it'?s)\s+(?:number\s+)?(\d{4}),?\s+(?:an|the)\s+ordinance\b"
    r"|\bheard\s+on\s+(?:number\s+)?(\d{4})(?![0-9A-Za-z,$])"
    # 'Ordinance for introduction, 3390, an ordinance to amend ...' (2018-06-07 p.84)
    r"|\bordinances?\s+(?:for|on)\s+(?:introduction|adoption|second\s+reading|final\s+(?:reading|passage)"
    r"|(?:a\s+|the\s+)?public\s+hearing)\s*[,:\u2013-]?\s*(?:number\s+|no\.?\s*)?(\d{4})(?![0-9A-Za-z])"
    r"|(?<![\d$.,/:-])(\d{4}),?\s+an\s+ordinance\b"
    # 'I have 3195, which is the ordinance to ...', '... regarding 3196 which is a bond ordinance' (2012-03-06 p.8-9)
    r"|(?<![\d$.,/:-])(\d{4}),?\s+which\s+is\s+(?:an?|the)\s+(?:bond\s+)?ordinance\b"
    # 'First ordinance, 3461, sponsored by Commissioner Kelly. I will open up the public hearing' (2020-12-01 p.18)
    r"|\b(?:first|second|third|fourth|fifth|next|last|final)\s+ordinance\s*[,:\u2013-]?\s*(?:is\s+)?"
    r"(?:number\s+|no\.?\s*)?(\d{4})(?![0-9A-Za-z])", re.I)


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
_MEETING_STEP = (("EXEC SESSION", re.compile(r"executive\s+session|\b(?:go|going)\s+(?:in)?to\s+(?:an?\s+)?"
                                              r"(?:(?:short|brief|quick)\s+)?executive"
                                             r"|closed\s+session", re.I)),
                 ("ADJOURN", re.compile(r"\badjourn", re.I)))
# 'we are deferring ordinance number 3327 at this time -- ... We have regular meeting minutes for November 5th ...
# Move the minutes.' (2015-12-31 p.3)
_ROUTINE_STEP = (("MINUTES", re.compile(r"\b(?:move|motion\s+(?:to|for))\s+(?:to\s+)?(?:approve\s+|accept\s+)?(?:the\s+)?"
                                        r"minutes\b", re.I)),
                 ("BILLS", re.compile(r"\b(?:move|motion\s+(?:to|for))\s+(?:to\s+)?(?:approve\s+|pay\s+)?(?:the\s+)?"
                                      r"(?:bills|bill\s+list)\b", re.I)))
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
    for mid, rx in _MEETING_STEP + _ROUTINE_STEP:
        steps += [(m.start(), mid, m.group(0)) for m in rx.finditer(w)]
    if not steps:
        return None
    pos, kind, said = max(steps)
    if pos < o_pos or len(w) - pos > 700:
        return None
    if kind in ("EXEC SESSION", "ADJOURN", "MINUTES", "BILLS"):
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
    verb = "open" if re.search(r"\bopen", said, re.I) and not _CLOSE_AT_ONCE.search(w[-350:]) else "close"
    return MeasureMatch(f"HEARING ORD {num}", f"Motion to {verb} the public hearing on Ordinance {num}",
                        "approval", "procedural")


def _hearing_ordinance(w: str, agenda: list[AgendaItem], used: set[str],
                       elsewhere: frozenset[str] = frozenset()) -> AgendaItem | None:
    """The ordinance whose public hearing is opened or closed without its number being read: the one ordinance up for
    adoption on the agenda, when the distinctive words of its title were heard in the hearing. On 2022-11-01 the
    hearing on the Franklin Avenue Redevelopment Plan ran from p.11 to p.128 and was closed with 'Can I have a motion
    to close the public hearing?'; the agenda's one ordinance for adoption is No. 3501, 'Adopting the Franklin Avenue
    Redevelopment Plan'.
    elsewhere: the ordinances whose hearing another roll call at this sitting closes by number. Of several left, the
    one whose amount was said, or whose own words were and no other's: 'The next bond ordinance is for the Water
    Utility ... it's for $285,000 in bonds' (2021-10-05 p.15) is No. 3478."""
    cands = [a for a in agenda if a.item_type == "ordinance_adopt" and a.measure_id not in used
             and a.measure_id.split()[-1] not in elsewhere]
    if not cands:
        return None
    heard = _tokens(w)
    words = {a.measure_id: _tokens(a.description) - _GENERIC_AGENDA_WORDS for a in cands}
    if len(cands) == 1:
        own = words[cands[0].measure_id]
        return cands[0] if own and len(own & heard) >= (1 if len(own) <= 3 else 2) else None
    said = _amounts(w)
    by_amount = [a for a in cands if _amounts(a.description) & said]
    if len(by_amount) == 1:
        return by_amount[0]
    hits = []
    for a in cands:
        others = set().union(*(words[b.measure_id] for b in cands if b is not a))
        hits.append((len((words[a.measure_id] - others) & heard), a))
    hits.sort(key=lambda x: -x[0])
    return hits[0][1] if hits[0][0] >= 2 and hits[1][0] == 0 else None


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


_COUNT_WORDS = {"both": 2, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def _count_moved(phrase: str) -> int:
    """How many ordinances 'I move all three ordinances' / 'I move both of these ordinances' moves."""
    m = re.search(r"\b(both|two|three|four|five|six|\d)\b", phrase, re.I)
    said = m.group(1).lower() if m else ""
    return int(said) if said.isdigit() else _COUNT_WORDS.get(said, 0)


def _ordinances_read_together(w: str, items: list[AgendaItem], used: set[str], k: int) -> list[AgendaItem]:
    """The k ordinances (not yet voted on at this sitting) whose titles were read before one motion moved them all:
    each with at least 0.6 of its title's words heard, and every other ordinance at least 0.15 below the k-th. On
    2018-12-04 p.48 the two Roche-site financial agreements (PB-100 Metro, Ordinance 3411, and PB-200 Metro, 3412)
    were read by title and moved with 'So I move both of these ordinances.'"""
    if k <= 0:
        return []
    wt = _tokens(w)
    scored = []
    for a in items:
        at = _tokens(a.description)
        if a.item_type.startswith("ordinance") and a.measure_id not in used and at:
            scored.append((len(at & wt) / len(at), a))
    scored.sort(key=lambda x: -x[0])
    if len(scored) >= k and scored[k - 1][0] >= 0.6 and (len(scored) == k or scored[k - 1][0] - scored[k][0] >= 0.15):
        return [a for _, a in scored[:k]]
    return []


# The ordinance formula closed by 'I move the resolution': 'I move that this ordinance be passed to a second reading
# ... at a second reading on April 18th, 2017. I move the resolution.' (Mayor Scarpelli introducing Ordinance 3352,
# 2017-03-13 p.5; also 2008-07-15, 2017-04-04, 2018-11-20, 2019-09-17, 2023-12-19). The motion is the ordinance;
# the closing words are a slip, not a resolution moved.
_ORD_FORMULA_CLOSED = re.compile(r"(?is)(?:(?:first|second|final)\s+reading|final\s+passage)[^.?]{0,120}[.?]\s*"
                                 r"(?:\w+\s+){0,3}?(?:I\s+)?(?:move|offer)\w*\s+(?:the\s+|this\s+|that\s+)?resolution\b")


# The introduction formula sets the second reading to come, whose words ('second reading', 'final passage') would
# otherwise read as an adoption: 'I move that this ordinance be passed to a second reading advertised in The Nutley
# Sun ... and that further consideration of said ordinance for final passage ... be held at a second reading on April
# 18th, 2017' (Ordinance 3352, 2017-03-13); '... be held at its second meeting on December 18, 2018' (2018-11-20).
# The introduction motion itself (not a recital of an ordinance's history): on 2015-10-27 the agenda listed
# Ordinance 3327 for its public hearing, but the Board re-introduced it as amended: 'I move that this ordinance be
# passed to a second reading ... on November 5th, 2015 ... this is the amended ordinance of the ordinance that was
# first introduced October 16th' (p.5).
_ORD_INTRO_MOTION = re.compile(r"(?i)\bmove\w*\s+(?:that\s+)?(?:this|the|said)\s+ordinance\s+be\s+passed\s+(?:to\s+)?"
                               r"(?:a\s+|its\s+|the\s+)?second\s+reading")


# After an introduction motion read by mistake, another speaker points to the hearing and a fresh motion follows:
# 'I move that this ordinance be passed to its second reading. MAYOR SCARPELLI: Public hearing, Commissioner. ...
# Would anybody like to be heard on Ordinance Number 3515? ... I move the ordinance.' (2023-07-06 p.14)
_SPEAKER_TURN = re.compile(r"\b(?:MADAM CLERK|THE CLERK|CLERK|(?:DEPUTY )?MAYOR [A-Z][A-Z'-]+|COMMISSIONER [A-Z][A-Z'-]+)\s*:")
_READS_RESOLUTION = re.compile(r"(?i)\b(?:whereas|be\s+it\s+(?:further\s+)?resolved|now,?\s+therefore)\b")


# The motion on an ordinance right after its hearing, as the recording or the scan left it: 'I move the order.'
# (2011-12-20 p.9), 'The ordinance.' (2013-03-19 p.71), '(Inaudible) ordinance.' (2012-09-04 p.18), 'Mov e the
# ordinance.' (2023-07-18 p.15), 'Move (indiscernible).' (2016-09-06 p.25), 'Move the others.' (2012-10-16 p.7).
_NOTE = r"\((?:indiscernible|inaudible|off-?\s?mike)[^()]{0,30}\)"
_LOOSE_ORD_MOTION = re.compile(
    rf"(?i)\bmov\s?e\w*\s+(?:to\s+more\s+)?(?:the\s+|these\s+)?(?:\d{{1,2}}\s+){{0,8}}(?:ordinances?|order|others?)\b"
    rf"|\bmove\s+{_NOTE}"
    rf"|(?:^|:|{_NOTE})\s*(?:the\s+)?ordinance\s*[.?]")
# Only a second was taken down ('COMMISSIONER TUCCI: Second.'; '(Indiscernible 7:23:59) Evans. COMMISSIONER EVANS:
# Second.', 2013-04-25 p.5, after the hearing on Ordinance 3235).
_ONLY_SECOND = re.compile(rf"^\W*(?:{_NOTE}\W*)?(?:[A-Z][a-z]+\.\s*)?(?:[A-Z][A-Z .'-]{{2,40}}:\s*)?(?:I'?ll\s+)?"
                          r"[Ss]econd(?:ed)?\W*$", re.I)
# The clerk stops the Board to take the vote on the ordinance; what was called before that is the next business:
# 'Resolutions -- Commissioner -- MADAM CLERK: We need a motion. ... Motion to adopt.' (2015-08-04 p.7); 'We've got to
# move the ordinance.' (2018-10-16 p.52); 'We have to -- did we move that?' (2012-07-03 p.6)
_TAKE_THE_MOTION = re.compile(r"(?i)\bwe\s+need\s+(?:a\s+motion|to\s+move)\b|\bwe(?:'ve\s+got|\s+have|\s+got)\s+to\s+"
                              r"(?:move\b|--\s*did\s+we\s+move\b)")
# 'Motion to table the vote until tomorrow afternoon at 5 p.m.' (2008-07-15 p.42, Ordinance 3063); 'I motion that we
# table a vote on this until tomorrow at noon.' (2009-01-06 p.38, Ordinance 3087)
_TABLE_VOTE = re.compile(r"(?i)\btabl(?:e|ing)\s+(?:the|a|this)\s+vote\b")
# 'Resolution 116-25 would be read tonight if we were adopting our budget. ... I need a motion to table this resolution
# for this evening.' (2025-05-06 p.103)
_TABLE_RESOLUTION = re.compile(r"(?i)\bmotion\s+to\s+table\s+(?:this|the|that)\s+resolution\b")
# 'I make a motion that we continue the public hearing at our next regular commission meeting.' (2011-09-20 p.27)
_CONTINUE_HEARING = re.compile(r"(?i)\bmo(?:tion|ve)\w*\s+(?:that\s+we\s+|to\s+)?continu\w*\s+(?:the|this|that)\s+"
                               r"(?:public\s+)?hearing\b")


def _moved_after_hearing(w: str) -> bool:
    """Whether a short window right after an ordinance's hearing holds the motion on that ordinance: a motion that
    names nothing else, however the reporter took it down, or only the second."""
    s = w.strip()
    asked = _TAKE_THE_MOTION.search(s)
    if asked:
        s = s[asked.start():]
    step = None
    for step in _HEARING_STEP.finditer(s):
        pass
    if step is not None and (_MOVE_ORDINANCE_BARE.search(s, step.end()) or _LOOSE_ORD_MOTION.search(s, step.end())):
        # 'Move to close the public hearing. COMMISSIONER PETRACCO: And to that, I move the ordinance.' (2018-10-16)
        s = s[step.end():]
    if len(s) >= 500 or _NOT_AN_ADOPTION.search(s):
        return False
    return bool(_BARE_MOTION.search(s) or _LOOSE_ORD_MOTION.search(s) or _ONLY_SECOND.match(s))


_HEARING_MOVED = re.compile(rf"(?i)\b(?:open|clos)\w*(?:{_HS}of)?(?:{_HS}up)?(?:{_HS}(?:the|a|this))?(?:{_HS}public)?"
                            rf"{_HS}hearing\b")


def _hearing_moved_last(w: str) -> bool:
    """A motion to open or close a public hearing in the last words before the vote, with no adoption moved after
    it ('COMMISSIONER EVANS: Move to close the public hearing. MAYOR PETRACCO: Second.', 2013-04-25 p.14) -- or a
    bare 'Move to close.' answering a call for comment on the hearing's subject ('MAYOR SCARPELLI: Anybody would like
    to comment on the budget amendment? COMMISSIONER EVANS: Move to close.', 2022-06-07 p.21)."""
    tail = w[-300:]
    last = None
    for last in _HEARING_MOVED.finditer(tail):
        pass
    if last is not None:
        return not re.search(r"(?i)\badopt", tail[last.end():])
    bare = None
    for bare in re.finditer(r"(?i)\bmove\s+to\s+close\s*[.!]", tail):
        pass
    return bare is not None and bool(re.search(
        r"(?i)\b(?:like|wish|want)s?\s+to\s+(?:comment|be\s+heard|speak|address)\b[^?]{0,80}\b(?:budget|amendment|ordinance|"
        r"application|hearing)\b|\bpublic\s+hearing\b", w[max(0, len(w) - 300 + bare.start() - 400):len(w) - 300 + bare.start()]))


# The budget's steps. On the agenda: 'to Amend the 2019 Introduced Municipal Budget for Transitional State Aid',
# '"2014 Municipal Budget Amendment # 2"' (amendment); 'Final Adoption of the 2023 Municipal Budget as amended',
# '(Adoption of 2013 Municipal Budget)' (adoption); '2025 MUNICIPAL BUDGET INTRODUCTION' (introduction). A budget
# printed for its hearing ('2022 MUNICIPAL BUDGET PUBLIC HEARING (INTRODUCED APRIL 5, 2022)') is no step.
def _budget_item_step(desc: str) -> str:
    # (the capital budget's amendment, 'Resolution No. 155-25 2025 Capital Budget Amendment', 2025-06-17 p.3, is
    # no step of the municipal budget)
    if not re.search(r"(?i)\bbudget", desc) or re.search(r"(?i)\bcapital\s+budget", desc):
        return ""
    if re.search(r"(?i)\bamend(?!ed\b)\w*", desc):
        return "amendment"
    if re.search(r"(?i)\badopt", desc):
        return "adoption"
    if re.search(r"(?i)\bintroduction\b", desc):
        return "introduction"
    return ""


# And as moved: 'Move to adopt the budget amendment.' (2020-09-15 p.13), '... the following amendments ... are hereby
# approved in the 2019 budget. So move.' (2019-09-17 p.44); '... the budget herein before set forth is hereby adopted
# ... So move.' (2019-09-17 p.45), 'we just need to now move to adopt. So move to adopt.' (2022-06-07 p.22); 'The
# governing body of the Township of Nutley does hereby approve the budget for introduction. So move.' (2025-04-01 p.36)
_BUDGET_MOVED = (
    ("amendment", re.compile(r"(?i)\badopt\w*\s+(?:the\s+|an\s+)?(?:budget\s+)?amendment|\bamendments?\b[^.]{0,160}\bhereby\s+"
                             r"approved|\bresolution\s+amending\s+the\s+budget|\bmove\s+the\s+(?:budget\s+)?amendment")),
    ("adoption", re.compile(r"(?i)\bhereby\s+adopted\b|\bmove\s+to\s+adopt\s*[.!]|\badopt\s+the\s+(?:\d{4}\s+)?(?:municipal\s+)?"
                            r"budget\b")),
    # ('... said budget be published in the Nutley Sun in the issue of April 13th, 2023. The governing body of the
    # Township of Nutley does hereby approve the following budget for 2023. So moved.', 2023-04-04 p.17)
    ("introduction", re.compile(r"(?i)\bbudget\s+(?:for\s+)?introduction\b|\bintroduc\w+\s+(?:the\s+)?(?:\d{4}\s+)?(?:municipal\s+)?"
                                r"budget\b|\bhereby\s+approve\s+(?:of\s+)?the\s+following\b|\bsaid\s+budget\s+be\s+published\b")),
)


def _budget_motion_step(w: str) -> tuple[str, int]:
    """The budget step moved in the last 700 characters before the vote, and where (from the window's start); ('',
    -1) when the budget is not what was moved."""
    start = max(0, len(w) - 700)
    tail = w[start:]
    if not re.search(r"(?i)\bbudget|\bappropriation", tail):
        return "", -1
    best = ("", -1)
    for step, rx in _BUDGET_MOVED:          # the step whose words come last before the vote
        found = None
        for found in rx.finditer(tail):
            pass
        if found is not None and start + found.start() > best[1]:
            best = (step, start + found.start())
    return best


def _motion_turn(window: str) -> str:
    """The words of the member who made the motion, from their label to the next one: the turn in which a
    resolution is read and moved ('COMMISSIONER EVANS: Be it resolved ... $32,557.12 ... so move.'). A bare 'So
    moved.' takes in the turn before it when that turn reads a resolution ('Whereas ...'); a report of the evening's
    items ('a change order ... It's a decreased amount of $3,491.66 ...') is not a reading (2018-01-16 p.6). With
    no member's motion in the window, its last 600 characters."""
    turns = list(_SPEAKER_TURN.finditer(window))
    for k in range(len(turns) - 1, -1, -1):
        end = turns[k + 1].start() if k + 1 < len(turns) else len(window)
        if _MOVE.search(window, turns[k].end(), end):
            text = window[turns[k].start():end]
            if k > 0 and len(text) < 200 and _READS_RESOLUTION.search(window, turns[k - 1].end(), turns[k].start()):
                text = window[turns[k - 1].start():turns[k].start()] + text
            return text
    return window[-600:]
_HEARING_REDIRECT = re.compile(r"(?i)\bpublic\s+hearing\b|\bbe\s+heard\b")


def _agenda_step(a: AgendaItem, w: str) -> str:
    """The step a motion takes on an agenda ordinance: the agenda's section, unless the introduction motion was read
    for an ordinance listed for adoption (and not then corrected to the hearing by another speaker)."""
    if a.item_type == "ordinance_adopt":
        tail = w[-1500:]
        last = None
        for last in _ORD_INTRO_MOTION.finditer(tail):
            pass
        if last is None:
            return "adoption"
        after = tail[last.end():]
        turn = _SPEAKER_TURN.search(after)
        heard = _HEARING_REDIRECT.search(after, turn.start()) if turn else None
        if heard and re.search(r"(?i)\bmove\b", after[heard.end():]):
            return "adoption"
        return "introduction"
    # 'we did hold a public hearing at the last meeting, February 18th. We did not make a motion to actually move and
    # adopt. So this evening, we're making a motion to adopt the ordinance, ordinance number 3278' (2014-03-04 p.9)
    if _MOTION_TO_ADOPT.search(w[-1500:]) and not _ORD_INTRO_FORMULA.search(w[-1500:]):
        return "adoption"
    return "introduction"


_MOTION_TO_ADOPT = re.compile(r"(?i)\bmotion\s+to\s+(?:actually\s+)?(?:move\s+and\s+)?adopt\s+(?:the|this|said)\s+ordinance\b")
_ORD_INTRO_FORMULA = re.compile(r"(?i)\bpass(?:ed)?\s+(?:to\s+)?(?:a\s+|its\s+|the\s+)?second\s+reading"
                                r"|\bbe\s+held\s+at\s+(?:a\s+|its\s+|the\s+)?second\s+(?:reading|meeting)\s+on\b")


def _ordinance_action(item: AgendaItem | None, w: str, after_hearing: bool = False) -> str:
    """The step an ordinance motion takes when the agenda does not list the ordinance: an introduction when the
    introduction formula was read ('passed to a second reading'); the adoption when the motion follows the close of
    the ordinance's own public hearing (or its amendment), which only a second reading has; else the step the
    ordinance's own files name for the day (item_type 'ordinance_intro' or 'ordinance_adopt'), else what the words
    of the motion say."""
    if _ORD_INTRO_FORMULA.search(w):
        return "introduction"
    if after_hearing:
        return "adoption"
    if item is not None and item.item_type in ("ordinance_intro", "ordinance_adopt"):
        return "adoption" if item.item_type == "ordinance_adopt" else "introduction"
    return "adoption" if re.search(r"second reading|public hearing|final", w, re.I) else (
        "introduction" if re.search(r"first reading|introduc", w, re.I) else "")


# The same slip after remarks in the same turn: 'I move that the ordinance be passed to a second reading ... on January
# 4th, 2011, and I will note two items. Number one, ... And also, the Planning Board has indicated ... I move the
# resolution.' (Mayor Cocchiola introducing Ordinance 3156, 2010-12-07 p.48-50). No one else speaks in between and
# no resolution is read.
_RES_SLIP = re.compile(r"(?i)\b(?:I\s+)?(?:move|offer)\w*\s+(?:the\s+|this\s+|that\s+)?resolution\b")


def _intro_slip_in_turn(window: str) -> tuple[int, int] | None:
    """The span of a closing 'I move the resolution' that ends the speaker's own introduction motion, within 900
    characters of it; None otherwise."""
    last = None
    for last in _RES_SLIP.finditer(window[-300:]):
        pass
    if last is None:
        return None
    at = len(window) - 300 + last.start() if len(window) > 300 else last.start()
    intro = None
    for intro in _ORD_INTRO_MOTION.finditer(window, max(0, at - 900), at):
        pass
    if intro is None:
        return None
    between = window[intro.end():at]
    if _SPEAKER_TURN.search(between) or _READS_RESOLUTION.search(between) or _RES_SLIP.search(between):
        return None
    return at, at + len(last.group(0))


def _resolution_called_ordinance(window: str) -> tuple[int, int] | None:
    """The span of 'move the ordinance' said at the end of a resolution's reading, in the same turn and with no ordinance's
    title or number since: 'Now, therefore, be it resolved ... that DRS Imaging ... be awarded a contract for the scanning
    and archiving of Code Enforcement Documents ... I want to move the ordinance.' (2018-04-03 p.33, Resolution 88-18)."""
    slip = None
    for slip in _ORD_MOVED.finditer(window):
        pass
    read = None
    for read in re.finditer(r"(?i)\bbe\s+it\s+(?:further\s+)?resolved\b", window[:slip.start()] if slip else ""):
        pass
    if read is None or slip is None:
        return None
    between = window[read.end():slip.start()]
    if (_SPEAKER_TURN.search(between) or _ORD_TITLE_READ.search(between) or _ordinance_mentions_at(between)
            or _RES_MOTION.search(window, slip.end())):
        return None
    return slip.start(), slip.end()


def _motion_object(window: str) -> str | None:
    """'resolution' or 'ordinance': whichever kind of motion was made last in the window."""
    if _resolution_called_ordinance(window):
        return "resolution"
    slips = [(m.start(), m.end()) for m in _ORD_FORMULA_CLOSED.finditer(window)]
    in_turn = _intro_slip_in_turn(window)
    if in_turn:
        slips.append(in_turn)
    r = [m.start() for m in _RES_MOTION.finditer(window) if not any(a <= m.start() < b for a, b in slips)]
    o = [m.start() for m in _ORD_MOTION.finditer(window)]
    if not r and not o:
        return None
    return "ordinance" if (o[-1] if o else -1) > (r[-1] if r else -1) else "resolution"


# A number put right as soon as it is said: 'Would anybody like to be heard on ordinance #3359? -- Seeing no one? --
# 58, I'm sorry. I read the wrong number.' (2017-06-08 p.60, the hearing on Ordinance 3358); 'ordinance number 3288
# (sic)? I'm sorry, 89, 3289.' (2014-07-15 p.23).
_NUMBER_CORRECTED = re.compile(r"(?i)\b(\d{2}|\d{4})\s*,\s*I'?m\s+sorry\b|\bI'?m\s+sorry\s*,\s*(\d{2}|\d{4})\b")


def _corrected_number(window: str, end: int, num: str) -> tuple[int, str] | None:
    """The number said in place of `num` within 120 characters after it ('58, I'm sorry' after 3359: 3358), when
    it differs from it by no more than 10; its two digits replace the last two of `num`."""
    m = _NUMBER_CORRECTED.search(window, end, end + 120)
    if not m:
        return None
    said = m.group(1) or m.group(2)
    fixed = num[:2] + said if len(said) == 2 else said
    return (m.start(), fixed) if fixed != num and abs(int(fixed) - int(num)) <= 10 else None


# An ordinance named only to say it is not before the Board: 'ordinance number 3327 is going to be pulled and
# postponed tonight' (2015-11-05 p.6), 'we are deferring ordinance number 3327 at this time' (2015-12-31 p.3), 'the
# public hearing on the proposed Ordinance Number 3397 is not happening this evening', 'you've tabled the Ordinance
# 3397' (2018-11-07, in public comment)
_ORD_SET_ASIDE_BEFORE = re.compile(r"(?i)\b(?:pull(?:ing|ed)?|defer(?:ring|red)?|postpon(?:e|ing|ed)|tabl(?:e|ing|ed)"
                                   r"|withdr[ae]w(?:ing|n)?)\s+(?:the\s+|this\s+)?$")
_ORD_SET_ASIDE_AFTER = re.compile(r"(?i)^[\s,]*(?:is|was|has\s+been|will\s+be|is\s+being)\s+(?:going\s+to\s+be\s+)?"
                                  r"(?:pulled|postponed|deferred|tabled|carried|withdrawn"
                                  r"|not\s+(?:being\s+)?(?:heard|considered|happening|going\s+forward))\b")


# A motion to table an ordinance: 'From our last meeting, I'm looking to table Ordinance 3495. Can I have a motion?
# -- Move it.' (2022-07-05 p.20). Recorded as the typed minutes record one ('Motion to table Ordinance ...').
_TABLE_ORDINANCE = re.compile(
    r"(?i)\b(?:(?:looking|like|want(?:ing)?|going|need|ask(?:ing)?)\s+(?:you\s+)?to|motion\s+to|move\s+(?:to|that\s+we))\s+"
    r"tabl(?:e|ing)\s+(?:the\s+|this\s+)?(?:bond\s+)?ordinance\s*(?:number\s+|no\.?\s*|#\s*)?(\d{4})(?![0-9A-Za-z])"
    r"|\bmove\s+(?:that\s+)?(?:the\s+)?(?:bond\s+)?ordinance\s*(?:number\s+|no\.?\s*|#\s*)?(\d{4})\s+be\s+tabled\b")


def _set_aside(window: str, start: int, end: int) -> bool:
    return bool(_ORD_SET_ASIDE_BEFORE.search(window[max(0, start - 40):start])
                or _ORD_SET_ASIDE_AFTER.match(window[end:end + 80]))


def _ordinance_mentions_at(window: str) -> list[tuple[int, str]]:
    """(position, number) of each ordinance named as the measure itself ('Ordinance No. 3626',
    'Bond Ordinance No. 3055'), skipping account codes ('Ordinance 3029L') and funding/amendment
    references ('available from Bond Ordinance #3055', 'amending Bond Ordinance #2869'). A number corrected as
    soon as it is said counts as the number it was corrected to."""
    out = []
    for m in _ORD_MENTION.finditer(window):
        if _ORD_REFERENCE_CONTEXT.search(window[max(0, m.start() - 120):m.start()]) or _set_aside(window, m.start(),
                                                                                                    m.end()):
            continue
        out.append((m.start(), m.end(), m.group(1)))
    for m in _ORD_MENTION_SPOKEN.finditer(window):
        num = m.group(1) + m.group(2) if m.group(1) else next(g for g in m.groups()[2:] if g).replace(" ", "")
        if (not 2800 <= int(num) <= 3999 or _ORD_REFERENCE_CONTEXT.search(window[max(0, m.start() - 120):m.start()])
                or _set_aside(window, m.start(), m.end())):
            continue
        out.append((m.start(), m.end(), num))
    return sorted(_corrected_number(window, end, num) or (pos, num) for pos, end, num in out)


def _ordinance_mentions(window: str) -> list[str]:
    return [n for _, n in _ordinance_mentions_at(window)]


# Ordinances read as a list: 'Ordinances No. 3252 and 3253' (2013-10-15 p.12), 'Ordinance Number 3254, 3255, 3256'
# (p.13), 'two ordinance introductions, Number 3416 and 3417' (2019-02-19 p.36), 'the next two ordinances, 3594 and
# 3595' (2025-08-05 p.10), or the numbers alone: 'I have 3257, 3258, 3259, 3260.' (2013-11-19 p.34).
_NUMBER_LIST = re.compile(r"(?<![\d$.,/:-])(\d{4})(?![0-9A-Za-z])((?:(?:\s*,\s*(?:and\s+)?|\s+and\s+|\s*&\s*)"
                          r"(?:(?:number|no\.?|#)\s*)?\d{4}(?![0-9A-Za-z]))+)", re.I)
# A motion or a hearing on several ordinances at once: 'I move that these Ordinances be passed to a second reading',
# 'I move the Ordinances', 'I move these ordinances.', 'comment on any of these ordinances?'
_MOVE_PLURAL_ORDINANCES = re.compile(
    r"\bmove[ds]?\s+(?:that\s+)?(?:these|those|the|said)\s+ordinances\b"
    r"|\b(?:these|those|said|the)\s+ordinances\s+be\s+(?:passed|adopted|introduced)\b", re.I)
_PLURAL_ORDINANCES = re.compile(r"\b(?:these|those|said|both|all)\s+(?:\w+\s+)?ordinances\b|\bconsolidate\b", re.I)
# 'Move the ordinance.' / 'I move these ordinances.': a motion with no number, after a hearing on several
# (the margin's line numbers can fall inside it: 'Move the 8 9 1 5 0 ordinance.', 2011-06-07 p.11-12)
_MOVE_ORDINANCE_BARE = re.compile(r"\bmove\w*\s+(?:the\s+|these\s+|those\s+|said\s+)?(?:\d{1,2}\s+){0,8}ordinances?\b", re.I)


def _ordinance_lists_at(window: str, ok: Callable[[str], bool]) -> list[tuple[int, int, list[tuple[int, str]]]]:
    """Each list of two or more ordinance numbers read one after another ('3254, 3255, 3256', '3416 and 3417'):
    (start, end, [(position, number), ...]). A list ends at the first number more than 20 from its first, outside
    2800-3999, said twice or not an ordinance that can be on the floor (`ok`); a list cited as a funding source or
    an amended ordinance ('from the ordinance 3257 and 3258') is not one read for a vote."""
    out = []
    for m in _NUMBER_LIST.finditer(window):
        head = m.group(1)
        if not (2800 <= int(head) <= 3999 and ok(head)):
            continue
        if _ORD_REFERENCE_CONTEXT.search(window[max(0, m.start() - 120):m.start()]):
            continue
        nums = [(m.start(1), head)]
        for k in re.finditer(r"\d{4}", m.group(2)):
            n = k.group(0)
            if not (2800 <= int(n) <= 3999 and abs(int(n) - int(head)) <= 20 and ok(n)) or n in {x for _, x in nums}:
                break
            nums.append((m.start(2) + k.start(), n))
        if len(nums) > 1:
            out.append((m.start(), nums[-1][0] + 4, nums))
    return out


def _read_together(ords_at: list[tuple[int, str]], lists: list[tuple[int, int, list[tuple[int, str]]]]
                   ) -> tuple[list[str], int, int]:
    """The ordinances read together last in a window: (numbers in the order read, where the last was read, where
    the last list ended or -1). The last list, with its numbers read again singly after it ('Ordinance Number 3254,
    3255, 3256 ... Ordinance No. 3255 ... Ordinance No. 3256', 2013-10-15 p.13); a number read singly after the list
    that is not in it means the list is not what was moved, and nothing is returned. With no list, the numbers read
    singly one after another, each within 1,500 characters of the next and 20 of the last ('Ordinance No. 3261 ...
    Ordinance No. 3262 ... Ordinance No. 3263 ... Ordinance No. 3264', 2013-12-17 p.24)."""
    if lists:
        start, end, nums = lists[-1]
        later = [(p, n) for p, n in ords_at if p > end]
        listed = [n for _, n in nums]
        if any(n not in listed for _, n in later):
            return [], -1, -1
        return listed, max([p for p, _ in nums] + [p for p, _ in later]), end
    run: list[tuple[int, str]] = []
    for p, n in reversed(ords_at):
        if run and (run[-1][0] - p > 1500 or abs(int(n[:4]) - int(run[0][1][:4])) > 20):
            break
        run.append((p, n))
    order = list(dict.fromkeys(n for _, n in reversed(run)))
    return (order, run[0][0], -1) if len(order) > 1 else ([], -1, -1)


def shingle_hashes(text: str, n: int = 5) -> set[int]:
    """Word 5-grams of a text, hashed (consistent within one process)."""
    w = re.findall(r"[a-z0-9]+", text.lower())
    return {hash(tuple(w[i:i + n])) for i in range(len(w) - n + 1)}


_FORM_BODY_START = re.compile(r"(?i)\bBE\s*IT\s*RESOLVED\b|\bWHEREAS\b|\bTHAT\s+it\s+is\b")
# (the scan garbles the clerk's certification: '·ownship Clerk of lhc Township ofNullcy', 'opted by lhc Board of
# Commissioners at their re-organization mecling held _May l5. 2012_', Nos. 112-12 and 114-12)
_FORM_BODY_END = re.compile(r"(?i)\bRecord\s*(?:of|f)\s*Vo[tl]e\b|\bI,\s+[^\n]{0,60}(?:Clerk|certify)|\bhereby\s+cer\w{0,4}y\b"
                            r"|\bfull,?\s+true\s+and\s+correct\b|\w{0,8}ship\s+Clerk\s+of\s+\w{2,3}\s+Township"
                            r"|\w{0,8}opted\s+by\s+\w{2,3}\s+Board|\bat\s+their\s+re-?\s?organization")


def _form_body(text: str) -> str:
    """The words a commissioner reads from a form: from its 'BE IT RESOLVED' or first 'WHEREAS' to the clerk's
    certification and vote grid."""
    start = _FORM_BODY_START.search(text)
    if not start:
        return ""
    end = _FORM_BODY_END.search(text, start.end())
    # less the lines a scan makes of signatures and stamps ("__j_UW,IJt,rJ}f.(LL/.d'J.,c'.'.i", No. 113-12)
    return "\n".join(ln for ln in text[start.start(): end.start() if end else len(text)].splitlines()
                     if sum(map(len, re.findall(r"[A-Za-z]{2,}", ln))) >= 0.6 * len(re.sub(r"\s", "", ln)))


class MeasureTexts:
    """The resolutions' own text (each cut from its packet at its own heading), for matching a resolution read
    aloud when its number was not. Wording that three or more resolutions of one year share (the 'non-fair
    and open contract pursuant to N.J.S.A. 19:44A-20.4' and 'be it resolved' boilerplate) is passed in as
    ``common`` and dropped, as is wording two of this meeting's resolutions share; only what is particular to one
    resolution counts."""

    MIN_SHARED = 12        # particular 5-grams the reading must share with the resolution's text
    MARGIN = 3             # ... and at least 3 times as many as with any other resolution
    MIN_ALONE = 9          # ... or this many when it shares none at all with any other

    def __init__(self, texts: dict[str, str], common: frozenset[int] = frozenset()):
        sh = {m: shingle_hashes(t) - common for m, t in texts.items() if t}
        counts: dict[int, int] = {}
        for v in sh.values():
            for g in v:
                counts[g] = counts.get(g, 0) + 1
        self.shingles = {m: {g for g in v if counts[g] < 2} for m, v in sh.items()}
        self.short = {m: self.shingles[m] & shingle_hashes(b) for m, t in texts.items()
                      if m in self.shingles and (b := _form_body(t))}
        self.words = {m: _tokens(t) for m, t in texts.items() if t}
        self.amounts = {m: _amounts(t) for m, t in texts.items() if t}
        self.text = {m: t for m, t in texts.items() if t}

    def without(self, measure_ids: set[str]) -> MeasureTexts:
        """The same texts less the given resolutions (those an earlier sitting of the meeting already voted on)."""
        out = MeasureTexts({})
        out.shingles = {m: v for m, v in self.shingles.items() if m not in measure_ids}
        out.short = {m: v for m, v in self.short.items() if m not in measure_ids}
        out.words = {m: v for m, v in self.words.items() if m not in measure_ids}
        out.amounts = {m: v for m, v in self.amounts.items() if m not in measure_ids}
        return out

    def match_amount(self, window: str, used: set[str], exclude: set[str] = frozenset()) -> str | None:
        """A resolution read too briefly for its 5-grams to count, told by its dollar amount: an amount of $100 or
        more read in the turn that reads and moves it (see _motion_turn) that exactly one resolution's own text
        carries, that resolution not yet voted on. On 2019-01-15 the agenda swapped Nos. 11-19 and 12-19; '... refund
        overpayments of tax charges in the amount of $32,557.12 ...' (transcript p.38) is signed form No. 11-19
        (packet p.3). On 2025-10-07 (p.44) the reading of No. 265-25 shares only boilerplate with the form, but
        '$19,750' for Dassa-Haines is that form's alone. (An amount said in another turn is another item's: a
        commissioner's report of '$60,500' for uniforms, then 'we need a brief executive session', 2020-06-04.)"""
        read = _amounts(_motion_turn(window))
        owners = {m for m, am in self.amounts.items() if am & read}
        if len(owners) != 1:
            return None
        mid = owners.pop()
        return None if mid.startswith("?") or mid in used or mid in exclude else mid

    def match_short(self, window: str, used: set[str], exclude: set[str] = frozenset()) -> str | None:
        """A resolution of one or two sentences, too short to share 12 particular 5-grams: 'that Steven Rogers be
        appointed as Director of Public Affairs' (No. 113-12, 2012-05-15 p.79). The turn that reads and moves it must
        carry most of the wording only that form has, and next to none of any other form's."""
        ws = shingle_hashes(_motion_turn(window))
        scored = sorted(((len(ws & v), len(v), m) for m, v in self.short.items()
                         if m not in used and m not in exclude and v), key=lambda x: -x[0])
        if not scored:
            return None
        n, size, mid = scored[0]
        if n < 3 or n < 0.6 * size or size > 3 * self.MIN_SHARED or mid.startswith("?"):
            return None
        if len(scored) > 1 and scored[1][0] * self.MARGIN > n:
            return None
        return mid

    def score(self, window: str, measure_id: str) -> int:
        """How many of the resolution's particular 5-grams the reading shares."""
        return len(shingle_hashes(window[-6000:]) & self.shingles.get(measure_id, set()))

    def match(self, window: str, used: set[str], exclude: set[str] = frozenset()) -> tuple[str, int] | None:
        ws = shingle_hashes(window[-6000:])
        scored = sorted(((len(ws & v), m) for m, v in self.shingles.items()
                         if m not in used and m not in exclude and v), reverse=True)
        if not scored or scored[0][0] < self.MIN_ALONE:
            return None
        if len(scored) > 1 and scored[1][0] * self.MARGIN > scored[0][0]:
            return None
        if scored[0][0] < self.MIN_SHARED and len(scored) > 1 and scored[1][0]:
            return None
        if scored[0][1].startswith("?"):     # an unnumbered form's own text: the reading is that form's, number unknown
            return None
        return scored[0][1], scored[0][0]


_GENERIC_AGENDA_WORDS = {"approve", "approval", "amend", "amendment", "agreement", "appoint", "appointment",
                         "certif", "change", "contract", "fund", "grant", "period", "program", "public", "purchase",
                         "renewal", "request", "year", "month", "week", "2008", "2009", "2010", "2011", "2012", "2013",
                         "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024",
                         "2025", "2026", "2027"}


def misnumbered_agenda(agenda: list[AgendaItem], texts: MeasureTexts | None) -> frozenset[str]:
    """Agenda resolutions whose printed number the signed forms give to another resolution: the description's own
    words are not in the form of that number, but are in another of the meeting's forms. On 2015-06-16 the agenda
    printed 'Amend Resolution No. 99-15 to Correct Fiscal Year to 2014' as No. 182-15; the signed form No. 182-15
    awards the roadway contract to A.J.M. Contractors, and the amendment is No. 175-15. On 2015-10-06 it printed the
    Township Forester contract as No. 291-15, the number of the signed form congratulating Mayor Petracco. Such an
    item vouches for no reading: the forms decide.

    Where two items read alike, the dollar total tells them apart: the April 4, 2023 agenda printed the $17,850,702.85
    temporary appropriation as No. 90-23 and the water utility's $1,227,363.00 as No. 89-23, the signed forms the
    other way round (see _swapped_total)."""
    if texts is None:
        return frozenset()
    out = set()
    lines = {a.measure_id: a.description for a in agenda if a.description}
    for a in agenda:
        if a.item_type != "resolution" or a.measure_id not in texts.words:
            continue
        # A form the scan left a few words of says nothing about what it is not: No. 251-11, the 2012 meeting
        # schedule (2011-12-06), kept only '... annual ... notice ...'.
        if len(texts.words[a.measure_id]) < 25:
            continue
        # The description's own dollar amount on the form of its number keeps the number, though another form
        # shares more of its words: 'Cancel Charges of $1,283.22/Township Shall Accept Total Settlement of $854.65'
        # is No. 236-14 (2014-10-07), whose words the boilerplate of No. 242-14, another water-billing settlement,
        # also has; and 'Angelo Azzinari ... 96 Stager Street ... $300.00' is No. 253-14 (2014-10-21), though the
        # agenda ran No. 254-14's line into its description.
        if _amounts(a.description) & texts.amounts.get(a.measure_id, set()):
            continue
        words = _tokens(a.description) - _GENERIC_AGENDA_WORDS
        if len(words) < 2:
            continue
        own = len(words & texts.words[a.measure_id])
        other = max((len(words & t) for m, t in texts.words.items() if m != a.measure_id), default=0)
        if own * 2 < len(words) and _carries_line(other, len(words)) and other >= own + 2 or _swapped_total(
                a, words, texts, lines):
            out.add(a.measure_id)
    return frozenset(out)


def _carries_line(shared: int, words: int) -> bool:
    """Whether a signed form with `shared` of an agenda line's `words` own words carries that line: half or more, and
    three at least, or all of a shorter line. ('Memorandum of Understanding for 2021 Transitional Aid', 2021-10-05,
    shares two words of three with No. 265-21, the Hoffmann-La Roche settlement, which mentions a memorandum of
    understanding; the aid resolution's own form is not in the packet.)"""
    return shared >= max(2, (words + 1) // 2) and (shared >= 3 or shared == words)


def _swapped_total(item: AgendaItem, words: set[str], texts: MeasureTexts, lines: dict[str, str]) -> str | None:
    """The one other signed form that has an agenda item's dollar amount, when the form of the item's own number has
    other amounts instead: a form that says as much of what the item is about, and that has not the amount its own
    agenda line gives (else an equal amount is a coincidence: on 2025-11-05 three contract extensions were each paid
    in part from the same ordinance)."""
    amounts, own = _amounts(item.description), texts.amounts.get(item.measure_id, set())
    if not amounts or not own or amounts & own:
        return None
    said = len(words & texts.words.get(item.measure_id, set()))
    found = [m for m, t in texts.words.items() if m != item.measure_id and amounts & texts.amounts.get(m, set())
             and len(words & t) >= max(2, said) and not _amounts(lines.get(m, "")) & texts.amounts.get(m, set())]
    return found[0] if len(found) == 1 else None


def renumbered_agenda(agenda: list[AgendaItem], texts: MeasureTexts | None,
                      misnumbered: frozenset[str]) -> dict[str, str]:
    """For a misnumbered agenda resolution, the number of the one signed form that carries its description: half or
    more of the description's words, and two more than any other form has. The item is still what its description
    says, and a reading of it is that form's: on 2014-10-21 the agenda printed No. 256-14 twice, for the Future
    Sanitation agreement (signed form No. 256-14) and for 'Authorize Advertisement of Sealed Bids/2014-2015
    Acceptance of Recycling Vegetative Waste ...' (signed form No. 256A-14, minutes p.87)."""
    out: dict[str, str] = {}
    if texts is None:
        return out
    lines = {a.measure_id: a.description for a in agenda if a.description}
    for a in agenda:
        if a.measure_id not in misnumbered:
            continue
        words = _tokens(a.description) - _GENERIC_AGENDA_WORDS
        if (to := _swapped_total(a, words, texts, lines)) and not to.startswith("?"):
            out[a.measure_id] = to
            continue
        scored = sorted(((len(words & t), m) for m, t in texts.words.items() if m != a.measure_id), reverse=True)
        if not scored or scored[0][1].startswith("?"):
            continue
        best, mid = scored[0]
        second = scored[1][0] if len(scored) > 1 else 0
        if _carries_line(best, len(words)) and best >= second + 2:
            out[a.measure_id] = mid
    return out


# The Board's members' names, which a reorganization's descriptions print ('Office of the Mayor / Mayor Mauro G.
# Tucci', 2020-05-19) and every reading that night says: no evidence of which item was read, where the description
# has other words. (Surnames and the rarer first names only: 'Joseph' and 'John' are the Eagle Scouts' too, 'Maxwell
# Joseph Meglio', 'Andre John Benitez', 2015-05-19.)
_MEMBER_NAME_TOKENS = frozenset({"joanne", "cocchiola", "evans", "evan", "kelly", "carmen", "orechio", "alphonse",
                                 "petracco", "rogers", "roger", "scarpelli", "mauro", "tucci"})


def _description_tokens(description: str) -> set[str]:
    """The description's tokens for matching, without the members' names when anything else is left."""
    at = _tokens(description)
    return (at - _MEMBER_NAME_TOKENS) or at


# A permit, raffle or street-fair request the clerk reads out and the Board approves in two words: 'The Nutley Elks Lodge #1290
# has submitted an application for a Social Affair Permit ... Need a motion.' 'Move it.' 'Second.' (2017-01-17 p.4). It is an
# item of the communications, whether or not that word is said again: of the 246 votes read this way that are identified
# otherwise, all 246 are COMMUNICATIONS.
_REQUEST_READ = re.compile(r"(?i)\b(?:applications?|petition(?:s|ers)?|permits?|letters?|request(?:s|ed|ing)?|seeking|looking\s+to"
                           r"|permission|asking\s+for|submitted)\b")
_REQUEST_FOR = re.compile(r"(?i)\b(?:social\s+(?:affairs?|fair)|cater\w*|raffles?|50[-/ ]{0,2}50|tricky\s+tray|extend\w*|extension"
                          r"|premises?|street\s+fair|garage\s+sale|block\s+part(?:y|ies)|solicit\w*|sunday\s+letter|event|parades?"
                          r"|procession|pull\s+tabs?|car\s+sale|religious\s+service)\b")
# 'Okay. Motion by Commissioner Tucci, seconded by Commissioner Evans.' (2014-08-05 p.87), 'So Commissioner Evans is the
# second, and Commissioner Tucci moved. Is that correct?' (2019-02-05 p.18): the clerk on who moved, not on what
_WHO_MOVED = re.compile(r"(?i)^\W*(?:(?:okay|so|sure|thank\s+you)\W+)*(?:(?:motion|moved)\s+by\b|commissioner\s+\w+\s+is\s+the\s+second\b)")
_NOT_A_REQUEST = re.compile(r"(?i)\b(?:resolutions?|resolved|whereas|ordinances?|bills?|minutes|hearing|adjourn\w*|executive|bids?"
                            r"|contract)\b")


def _application_read(window: str) -> str:
    """What the clerk read, when it is a request put to the Board and nothing else came before the vote; '' otherwise."""
    turns = re.split(r"\n(?=[A-Z][A-Za-z.' ]{2,40}:)", window)
    for k in range(len(turns) - 1, -1, -1):
        speaker, _, said = turns[k].partition(":")
        if "CLERK" in speaker and len(said) > 60 and not _WHO_MOVED.match(said):
            after = " ".join(turns[k + 1:])
            asks = _REQUEST_READ.search(said) and _REQUEST_FOR.search(said) and not _NOT_A_REQUEST.search(said)
            return said if asks and len(after) < 700 and not _NOT_A_REQUEST.search(after) else ""
    return ""


# The closed-session resolution (N.J.S.A. 10:4-13), which the clerk reads out before the roll call: 'Whereas, Section 8 of the
# Open Public Meetings Act ... permits the exclusion of the public ... Be it further resolved that the time when such discussion
# may be disclosed to the public shall be when and as such disclosure may be made without adversely affecting the Township'
_CLOSED_SESSION_READ = re.compile(r"(?i)\b(?:discussions?|disclosures?)\s+(?:may|can|will|shall)\s+be\s+(?:disclosed|made)\b")


def _closed_session_read(window: str) -> bool:
    """Whether the closed-session resolution is the last thing read before the roll call."""
    read = list(_CLOSED_SESSION_READ.finditer(window, max(0, len(window) - 900)))
    return bool(read) and not _MOVED_ANEW.search(window, read[-1].end())


def _agenda_words_read(description: str, window: str) -> bool:
    """Whether the distinctive words of the agenda's description of a resolution (a vendor, a subject: 'Topology',
    'Liquor', 'Plenary') are in what was read before the vote: two of them, or one when the description has no more
    than three. True when the description has none."""
    words = _description_tokens(description) - _GENERIC_AGENDA_WORDS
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
        # (or after 'hearing': 'The first Public Hearing is number 3153, regarding a Bond Ordinance ...', 2010-12-07 p.50)
        k = max(before.lower().rfind("ordinance"), before.lower().rfind("hearing"))
        if k >= 0 and "resolution" not in before[k:].lower() and not _ORD_REFERENCE_CONTEXT.search(before):
            # set aside, as a named mention would be: 'we're going to be pulling ordinance number 327 -- I'm sorry,
            # 3327' (2015-11-05 p.6), 'the proposed Ordinance Number 3397 is not happening this evening' (2018-11-07)
            at = max(0, m.start() - 120) + k
            if _set_aside(window, m.start(), m.end()) or _ORD_SET_ASIDE_BEFORE.search(window[max(0, at - 40):at]):
                continue
            out.append((m.start(), m.group(1)))
    return out


_MAYOR_APPOINTED = re.compile(r"(?i)\bbe\s+appointed\s+(?:as\s+)?(?:the\s+)?mayor\b")
_MAYOR_APPOINTMENT_ITEM = re.compile(r"(?i)\bappointment\s+of\s+(?:the\s+)?mayor\b")


def _agenda_scores(wt: set[str], mover: str, items: list[AgendaItem],
                   next_for_mover: AgendaItem | None = None,
                   motion_amounts: frozenset[str] = frozenset()) -> list[tuple[float, AgendaItem]]:
    """Agenda items scored against a reading's tokens, best first: the share of the description's content words
    read, with a bonus for a dollar amount read, for the mover's own item and for the mover's next item.
    motion_amounts: the amounts (as _amounts gives them) read in the motion itself, which count however their cents
    are written: the agenda's '$214,000.00' is the '$214,000' read for the 2024 budget transfer (2025-02-04 p.22,
    Resolution 44-25). Amounts said elsewhere in the window count only when written alike, with cents."""
    scored = []
    for a in items:
        at = _description_tokens(a.description)
        if not at:
            continue
        # (one word -- 'Office of the Mayor / Mayor Mauro G. Tucci' once the names are set aside -- is weak evidence)
        score = len(at & wt) / max(len(at), 2)
        if any(t.startswith("$") for t in at & wt) or (motion_amounts and _amounts(a.description) & motion_amounts):
            score += 0.3            # matching dollar amount is strong evidence
        if mover and a.sponsor == mover:
            score += 0.1
        if a is next_for_mover:
            score += 0.15
        scored.append((score, a))
    scored.sort(key=lambda x: -x[0])
    return scored


# Several resolutions put to one vote: 'motion will be to consolidate and approve those three' (2012-03-20 p.18), 'I'll
# consolidate the next several resolutions ... I will identify each vendor' (2018-02-06 p.31), 'of these resolutions
# number 108, number 109, and 110. So moved.' (2017-05-02 p.44).
_CONSOLIDATION = re.compile(r"(?i)\bconsolidat\w*|\bcombin(?:e|ed|ing)\b|\bjointly\b"
                            r"|\bresolutions\s+(?:numbers?\s+)?\d{1,3}\s*,|\bmove\s+(?:(?:the|these|those|all)\s+)?resolutions\b")


def _consolidated_by_amounts(w: str, motion_amounts: frozenset[str], pending: list[AgendaItem]) -> list[AgendaItem]:
    """The pending agenda resolutions a consolidated motion covers, when the Board said it was taking several together
    (in the last 3,000 characters) and the motion read two or more dollar amounts, each one the amount of exactly one
    pending item and no two of them the same item's: all of one sponsor's items, in agenda order. Otherwise none."""
    if len(motion_amounts) < 2 or not _CONSOLIDATION.search(w[-3000:]):
        return []
    picked: list[AgendaItem] = []
    for amt in motion_amounts:
        owners = [a for a in pending if amt in _amounts(a.description)]
        if len(owners) != 1:
            return []
        if owners[0] not in picked:
            picked.append(owners[0])
    if len(picked) < 2 or len(picked) != len(motion_amounts) or len({a.sponsor for a in picked}) > 1:
        return []
    order = {id(a): i for i, a in enumerate(pending)}
    return sorted(picked, key=lambda a: order[id(a)])


def _amounts(text: str) -> set[str]:
    """Dollar amounts of $100 or more, as digits ('$80,750.00' and '$80,750 dollars' are both '80750';
    '$6,981.60' is '6981.60')."""
    out = set()
    for whole, cents in re.findall(r"\$\s?(\d{1,3}(?:,\d{3})+|\d{3,})(?:\.(\d{2}))?", text):
        n = whole.replace(",", "")
        out.add(n if not cents or cents == "00" else f"{n}.{cents}")
    return out


def text_claims(calls: list[RollCall], agenda: list[AgendaItem], measure_texts: MeasureTexts | None,
                yy: str, misnumbered: frozenset[str] = frozenset()) -> dict[int, str]:
    """The resolution each roll call's reading carries the text of: its particular wording, matched with no
    resolution excluded (MeasureTexts.match), where no other number was read aloud at it and, when the agenda
    describes that resolution, the description's own words were read too (a packet can run one resolution's text
    into the next). Keyed by roll call."""
    if measure_texts is None:
        return {}
    by_id = {a.measure_id: a for a in agenda if a.measure_id not in misnumbered}
    res_items = [a for a in agenda if a.item_type == "resolution" and a.measure_id not in misnumbered]
    out: dict[int, str] = {}
    for rc in calls:
        if rc.attendance:
            continue
        hit = measure_texts.match(rc.window, set(), set())
        if hit is None:
            continue
        spoken = set(_numbers_moved(rc.window, yy, by_id))
        if spoken and hit[0] not in spoken:
            continue
        if hit[0] in by_id and not _agenda_words_read(by_id[hit[0]].description, rc.window):
            continue
        # The agenda names another item for this reading, one whose own text the packet lacks (cut into its
        # neighbour's, or never scanned): the text match cannot tell the two apart, so it claims nothing. On
        # 2012-09-18 the Verizon tax-appeal reading (p.17) shares 170 5-grams with Resolution 236-12's text,
        # because the packet runs 236-12 into the Verizon resolution, which has no text of its own.
        sc = _agenda_scores(_tokens(rc.window), _mover(rc.window), res_items)
        if sc and sc[0][0] >= 0.6 and (len(sc) == 1 or sc[0][0] - sc[1][0] >= 0.15):
            other = sc[0][1].measure_id
            if other != hit[0] and len(measure_texts.shingles.get(other, ())) < MeasureTexts.MIN_SHARED:
                continue
        out[rc.seq] = hit[0]
    return out


def _said_not_read(w: str, spoken: set[str], measure_texts: MeasureTexts | None) -> set[str]:
    """Resolution numbers said at a roll call whose own signed texts are on file and were not read there, while the
    reading carries another resolution's text. identify_measures takes the text over such a number, so the number
    does not claim that vote and stays open to the roll call that read it: on 2025-11-17 the Clerk's 'I think,
    319-25.' (p.38) came before No. 318-25's text, and No. 319-25's own text, the zoning revisions work at $135 an
    hour, had been read at the vote on p.25."""
    if measure_texts is None or not spoken:
        return set()
    hit = measure_texts.match(w, set(), set())
    if hit is None or hit[0] in spoken:
        return set()
    if all(len(measure_texts.shingles.get(c, ())) >= MeasureTexts.MIN_SHARED
           and measure_texts.score(w, c) < MeasureTexts.MIN_SHARED for c in spoken):
        return set(spoken)
    return set()


def _packet_number_moved(w: str, mid: str, measure_texts: MeasureTexts) -> bool:
    """Whether a resolution number read out, one the agenda lacks but the meeting's packet carries, is the measure
    moved. Not when what was read is another resolution's own text: on 2025-12-02 (p.44) the Deputy Mayor said 'we
    will move forward on Resolution Number 345-25, which I'll read', then read the Northwest Essex Community Healthcare
    Network agreement, whose signed form is No. 349-25. Nor when the number was only named and a procedural motion
    came after it: 'at which time Ordinance No. 3352 and Resolution No. 69-17 will be considered ... could I have a
    motion to continue the meeting to March 13th' (2017-03-07 p.51)."""
    hit = measure_texts.match(w, set(), set())
    if hit and hit[0] != mid and measure_texts.score(w, mid) < MeasureTexts.MIN_SHARED:
        return False
    num, yy = mid.split()[-1].rsplit("-", 1)
    said = [m.end() for m in re.finditer(rf"\b{re.escape(num)}\s*-\s*{yy}\b", w)]
    if _PROCEDURAL_MOTION.search(w[-300:]) or (said and any(p > said[-1] for p, _ in _procedural_hits(w))):
        return False
    return True


def identify_measures(rc: RollCall, agenda: list[AgendaItem], used: set[str],
                      meeting_date: dt.date | None, last_ordinance: str | None = None,
                      closed_ordinance: str | None = None,
                      measure_texts: MeasureTexts | None = None,
                      spoken_elsewhere: set[str] = frozenset(),
                      ordinance_ok: Callable[[str], bool] | None = None,
                      number_reused: frozenset[str] = frozenset(),
                      text_elsewhere: frozenset[str] = frozenset(),
                      ordinance_files: list[AgendaItem] | None = None,
                      closed_together: tuple[str, ...] = (),
                      heard_closed: frozenset[str] = frozenset(),
                      misnumbered: frozenset[str] = frozenset(),
                      renumbered: dict[str, str] | None = None,
                      heard_elsewhere: frozenset[str] = frozenset(),
                      own_text: str | None = None) -> list[MeasureMatch]:
    """closed_ordinance: the ordinance whose public hearing was closed (or which was amended) by the previous
    roll call; a bare 'I'll move it. -- Second.' right after that is the vote on the ordinance itself.
    ordinance_ok: whether an ordinance number read aloud can be on the floor at this meeting (see
    boc_ingest.plausible_ordinances); a number that cannot is a slip or a citation and does not name the measure.
    number_reused: this meeting's agenda resolutions whose number a signed form or the typed minutes already record
    as adopted at an earlier meeting (the 2024-03-05 agenda numbers 'Recognize March as National Developmental
    Disabilities Awareness Month' 48-24, the number of the closed-session resolution signed on 2024-02-20).
    text_elsewhere: resolutions whose own text another roll call's reading at this sitting carries (see
    text_claims); the words of an agenda description in this reading do not make the vote one of those.
    ordinance_files: the ordinances whose own files name this sitting's day (boc_ingest.ordinance_file_items);
    with the agenda's ordinances they are the ordinances a title read aloud can name.
    closed_together: the ordinances whose public hearing the previous roll call closed together ('3254, 3255, 3256.
    Moving that. Move we close the public hearing.', 2013-11-19 p.33); 'Move the ordinance.' right after it moves
    them all.
    heard_closed: the ordinances whose public hearing an earlier roll call at this sitting closed. A hearing is not
    closed twice: on 2011-06-07 the Board closed the hearing on Ordinance 3166 (p.13), then held and closed the 2011
    budget's hearing (p.24), and only then moved 3166 ('Did we move off it?', p.27).
    heard_elsewhere: the ordinances whose public hearing another roll call at this sitting closes by number.
    misnumbered: agenda resolutions whose printed number the signed forms give to another resolution
    (misnumbered_agenda); they vouch for no reading, and the forms' text decides.
    renumbered: for a misnumbered item, the signed form that carries its description (renumbered_agenda); a reading
    that matches the description is that form's.
    own_text: the resolution whose own text this reading carries (text_claims).
    """
    w = rc.window
    tail = w[-900:]
    closes = _hearing_verbs(w[-350:])[-1:] == ["close"]
    by_id = {a.measure_id: a for a in agenda}
    ord_items = [a for a in agenda if a.item_type.startswith("ordinance")]
    ord_items += [f for f in ordinance_files or () if f.measure_id not in by_id]
    ord_by_id = {a.measure_id: a for a in ord_items}
    yy = f"{meeting_date.year % 100:02d}" if meeting_date else r"\d{2}"
    obj = _motion_object(w)

    def spoken_ordinance(num: str, note: str = "") -> MeasureMatch:
        mid = f"ORD {num}"
        a = by_id.get(mid)
        if a:
            action = _agenda_step(a, w)
        else:
            action = _ordinance_action(ord_by_id.get(mid), w, num == closed_ordinance)
        f = a or ord_by_id.get(mid)
        summary = ((f.description if f else "") or f"Ordinance {num}") + note
        return MeasureMatch(mid, f"{summary} ({action})" if action else summary, action,
                            "spoken" if a or not agenda else "spoken_not_on_agenda")

    def with_others(nums: list[str], n: str, how: str) -> str:
        return f" ({how} Ordinance " + ", ".join(x for x in nums if x != n) + ")"

    # Ordinances: a number read aloud, or "move the ordinance" right after its hearing (last_ordinance is the
    # ordinance whose hearing or amendment was the previous roll call). Skipped when the last motion was on a
    # resolution (its text may cite ordinances).
    ords_at = _ordinance_mentions_at(w) if obj != "resolution" else []
    if ordinance_ok is not None:
        ords_at = [(p, n) for p, n in ords_at if ordinance_ok(n)]
    # 'Ordinance number 3087A cleans up an error in the 2008 salary ordinance' (2009-02-03 p.48): a lettered number only
    # when the agenda or an ordinance's own file lists it (most are account codes: 'Ordinance 3029L')
    lettered = [a.measure_id.split()[-1] for a in ord_items if a.measure_id[-1:].isalpha()] if obj != "resolution" else []
    if lettered:
        ords_at = sorted(ords_at + [(m.start(), n) for n in lettered for m in re.finditer(
            rf"(?i)\bordinance\s+(?:number\s+|no\.?\s*|#\s*)?{n}\b", w)])
    if not ords_at and obj != "resolution" and ord_items:
        ords_at = _agenda_number_mentions_at(w, {a.measure_id.split()[-1] for a in ord_items})
    if obj != "resolution":
        start = max(0, len(w) - 500)
        tab = None
        for tab in _TABLE_ORDINANCE.finditer(w, start):
            pass
        num = next((g for g in tab.groups() if g), None) if tab else None
        if num and 2800 <= int(num) <= 3999 and (ordinance_ok is None or ordinance_ok(num)):
            later = w[tab.end():]
            if not _ordinance_mentions_at(later) and not _ORD_TITLE_READ.search(later) and _MOVE.search(later):
                return [MeasureMatch(f"ORD {num}", f"Motion to table Ordinance {num}", "tabled", "spoken")]
    # A hearing on the budget, though ordinances were named hours before: 'Anybody else want to be heard on the budget
    # tonight? We need to close the public hearing. COMMISSIONER EVANS: Motion to close.' (2019-05-07 p.67)
    if obj != "resolution" and _budget_heard(w, ords_at):
        return [MeasureMatch("BUDGET HEARING", _first_sentence(w[-300:]), "approval", "procedural")]
    # A number no agenda or ordinance file puts before the Board this day, read with the title of one that is:
    # 'Ordinance Number 3272, an Ordinance to Amend an Ordinance Codified in the Code of the Township of Nutley, Chapter
    # 29, entitled "Consumer Protection Department".' (2014-04-01 p.17) is No. 3279, whose own file sets its hearing for
    # that day; 3272 is the rent control ordinance adopted in December 2013.
    if ords_at and obj != "resolution" and f"ORD {ords_at[-1][1]}" not in ord_by_id:
        said_at, said = ords_at[-1]
        titled = _agenda_ordinance(w[said_at: said_at + 600], ord_items, used) if _ORD_TITLE_READ.search(
            w, said_at, said_at + 80) else None
        if titled is not None:
            ords_at = [(p, titled.measure_id.split()[-1] if n == said else n) for p, n in ords_at]
    # A number said long before the motion, with an ordinance's title read since, belongs to the talk, and the
    # motion to the title read: on 2018-11-07 a resident asked in public comment about Ordinance 3397, which had been
    # tabled; the motion (p.75) introduced 'The ordinance ... creating Chapter 115, Officers and Employees, Article
    # XXV, Custodian of Records', No. 3401 on the agenda.
    stale_title = None
    if ords_at and obj != "resolution" and not _HEARING.search(w[-350:]):
        last_said = max(p for p, _ in ords_at)
        title = next((m for m in _ORD_TITLE_READ.finditer(w) if m.start() > last_said), None)
        if title is not None and len(w) - last_said > 2000 and len(w) - title.start() < 1500:
            ords_at, stale_title = [], title.start()

    # Several ordinances read together and then heard or moved at once: a vote on each.
    lists = []
    if obj != "resolution" and stale_title is None:
        def can_be_on_floor(n: str) -> bool:
            return ordinance_ok(n) if ordinance_ok is not None else f"ORD {n}" in ord_by_id
        lists = _ordinance_lists_at(w, can_be_on_floor)
    together, last_read, list_end = _read_together(ords_at, lists) if lists or len(ords_at) > 1 else ([], -1, -1)
    if len(together) > 1:
        after = w[last_read:]
        step = _ordinance_step(w, sorted(set(ords_at) | {(last_read, together[-1])}), last_ordinance)
        if step is not None and step.measure_id.startswith("HEARING ORD ") and step.measure_id.split()[-1] in together:
            # 'Is there anyone here this evening that would like to comment on any of these ordinances? Seeing no
            # one, I move to close the public portion of the meeting.' (2013-12-17 p.24), or the list said just
            # before the motion: '3254, 3255, 3256. Moving that. Move we close the public hearing.' (2013-11-19)
            hearing_at = max(m.start() for m in _HEARING_STEP.finditer(w))
            if _PLURAL_ORDINANCES.search(after) or (list_end >= 0 and 0 <= hearing_at - list_end <= 200):
                verb = "open" if " open " in f" {step.summary} " else "close"
                return [MeasureMatch(f"HEARING ORD {n}", f"Motion to {verb} the public hearing on Ordinance {n}"
                                     + with_others(together, n, "heard together with"), "approval", "procedural")
                        for n in together]
        elif step is None and _MOVE_PLURAL_ORDINANCES.search(after) and not _MOVE_SEVERAL_ORDINANCES.search(tail):
            # 'So we have two ordinance introductions, Number 3416 and 3417 ... I move that this ordinance -- these
            # ordinances be passed to a second reading' (2019-02-19 p.36)
            fresh = [n for n in together if f"ORD {n}" not in used]
            if len(fresh) > 1:
                return [spoken_ordinance(n, with_others(fresh, n, "moved in one motion with")) for n in fresh]
    if (closed_together and not ords_at and not lists and obj != "resolution" and len(w.strip()) < 300
            and (_BARE_MOTION.search(w) or _MOVE_ORDINANCE_BARE.search(w)) and not _NOT_AN_ADOPTION.search(w)):
        # 'Move the ordinance.' after the hearing on 3254, 3255 and 3256 closed together (2013-11-19 p.33)
        fresh = [n for n in closed_together if f"ORD {n}" not in used]
        if len(fresh) > 1:
            action = "introduction" if _ORD_INTRO_FORMULA.search(w) else "adoption"
            out = []
            for n in fresh:
                f = by_id.get(f"ORD {n}") or ord_by_id.get(f"ORD {n}")
                summary = ((f.description if f else "") or f"Ordinance {n}") + with_others(
                    fresh, n, "moved in one motion with")
                out.append(MeasureMatch(f"ORD {n}", f"{summary} ({action})", action, "after_hearing"))
            return out
    ords = [n for _, n in ords_at]
    if not ords and obj != "resolution" and last_ordinance and stale_title is None and not (
            closes and last_ordinance in heard_closed) and (
            re.search(r"\b(move|adopt)\w*\s+(?:the\s+)?ordinance", tail, re.I) or _HEARING_STEP.search(tail)):
        ords = [last_ordinance]
    # the ordinance heard: its hearing was closed by the last roll call, or opened by it and closed with this motion
    # ('Close the public portion of the meeting. MAYOR TUCCI: (Indiscernible) ordinance.', 2012-03-06 p.7)
    heard = closed_ordinance or (last_ordinance if closes or _HEARING_STEP.search(w) else None)
    if heard and f"ORD {heard}" not in used and not ords_at and obj != "resolution" and _moved_after_hearing(w):
        a = ord_by_id.get(f"ORD {heard}")
        # after its own hearing an ordinance is adopted, whatever heading the agenda put it under (3178, 2011-10-04 p.39)
        action = "introduction" if _ORD_INTRO_FORMULA.search(w) else "adoption"
        summary = (a.description if a else "") or f"Ordinance {heard}"
        return [MeasureMatch(f"ORD {heard}", f"{summary} ({action})", action, "after_hearing")]
    # Moved out of turn: the hearings on 3166 and then on the budget closed, 'Go back and move the ordinance on the
    # capital ... bank cap ... Move the ordinance for the cap bank.' (2011-06-07 p.27) is the one ordinance whose
    # hearing was closed at this sitting and which has not been voted on.
    waiting = sorted(n for n in heard_closed if f"ORD {n}" not in used)
    if (len(waiting) == 1 and not ords_at and not heard and not closes and obj != "resolution" and stale_title is None
            and len(w) < 1500 and _MOVE_ORDINANCE_BARE.search(w[-250:]) and not _ORD_INTRO_FORMULA.search(w)
            and not _ORD_TITLE_READ.search(w)):
        a = ord_by_id.get(f"ORD {waiting[0]}")
        summary = (a.description if a else "") or f"Ordinance {waiting[0]}"
        return [MeasureMatch(f"ORD {waiting[0]}", f"{summary} (adoption)", "adoption", "after_hearing")]
    if closed_ordinance and not ords_at and len(w) < 600 and _TABLE_VOTE.search(w):
        return [MeasureMatch(f"ORD {closed_ordinance}", f"Motion to table the vote on Ordinance {closed_ordinance}",
                             "tabled", "after_hearing")]
    if not ords and obj != "resolution" and _HEARING.search(w[-350:]) and not _BUDGET_HEARING.search(w[-400:]):
        # the agenda's one ordinance up for adoption, by the distinctive words of its title; else, of the agenda's
        # and the files' ordinances up for adoption, the one whose title was read (the cannabis ordinance, 3473, on
        # 2021-06-01): a few words are not enough, since a long hearing (the 2017-04-18 budget) mentions 'water'
        def still_open(items: list[AgendaItem]) -> list[AgendaItem]:
            return [x for x in items if not (closes and x.measure_id.split()[-1] in heard_closed)]
        a = _hearing_ordinance(w, still_open(agenda), used, heard_elsewhere) or _agenda_ordinance(
            w, still_open([x for x in ord_items if x.item_type != "ordinance_intro"]), used)
        if a is None and closes and last_ordinance in heard_closed and re.search(r"(?i)\bdid\s+we\b", w[-350:]):
            # the clerk unsure the vote was taken: 'did we move this ordinance? Are we close the hearing.' 'I need a
            # second to close it -- but we did do a second, okay.' (2012-02-07 p.28): the same hearing, closed again
            return [MeasureMatch(f"HEARING ORD {last_ordinance}", f"Motion to close the public hearing on Ordinance "
                                 f"{last_ordinance} (the vote taken again)", "approval", "procedural")]
        if a is not None:
            num = a.measure_id.split()[-1]
            verb = _hearing_verbs(w[-350:])[-1]
            return [MeasureMatch(f"HEARING ORD {num}", f"Motion to {verb} the public hearing on Ordinance {num}",
                                 "approval", "agenda_match" if a.measure_id in by_id else "ordinance_file_match")]
    if ords:
        step = _ordinance_step(w, ords_at, last_ordinance)
        if step:
            return [step]
        last_motion = w[-350:]
        hearing = _hearing_verbs(last_motion)
        if hearing:
            num = ords[-1]
            verb = hearing[-1]
            return [MeasureMatch(f"HEARING ORD {num}", f"Motion to {verb} the public hearing on Ordinance {num}",
                                 "approval", "procedural")]
        # An ordinance already voted on at this sitting is not voted on again: a number still in the window then
        # belongs to the earlier vote, and the ordinance moved now is the one whose title was read, if any.
        fresh = [o for o in ords if f"ORD {o}" not in used]
        if not fresh:
            a = _agenda_ordinance(w, ord_items, used) if _ORD_TITLE_READ.search(w) else None
            if a is None:
                date = meeting_date.isoformat() if meeting_date else "unknown"
                return [MeasureMatch(f"UNIDENTIFIED {date}#{rc.seq}",
                                     _first_sentence(tail[-400:]) + " (ordinance; the number read refers to an "
                                     "ordinance already voted on at this meeting)", "", "unidentified")]
            fresh = [a.measure_id.split()[-1]]
        on_agenda = [o for o in fresh if f"ORD {o}" in ord_by_id]

        # "I move all three ordinances": one vote on every ordinance whose number was read since the last vote, and
        # on those read by title alone when the count said is more (2018-12-04 p.45: 3407 and 3408 by number, the
        # Water Utility bond ordinance, 3409, by its title).
        several = list(dict.fromkeys(fresh))
        many = _MOVE_SEVERAL_ORDINANCES.search(tail)
        by_title: list[AgendaItem] = []
        if many and _count_moved(many.group(0)) > len(several):
            by_title = _ordinances_read_together(
                w, [i for i in ord_items if i.measure_id.split()[-1] not in several], used,
                _count_moved(many.group(0)) - len(several))
        together = several + [i.measure_id.split()[-1] for i in by_title]
        if len(together) > 1 and many:
            out = [spoken_ordinance(o, " (moved in one motion with Ordinance "
                                       + ", ".join(x for x in together if x != o) + ")") for o in together]
            return [dc_replace(m, how="agenda_match" if m.measure_id in by_id else "ordinance_file_match")
                    if m.measure_id.split()[-1] not in several else m for m in out]
        return [spoken_ordinance((on_agenda or fresh)[-1 if _MOVE.search(tail) else 0])]

    # An ordinance moved without its number: the agenda ordinance whose title was read, else unidentified
    # (never the resolution list, and never the previous ordinance once it has been voted on).
    o_end = -1 if _resolution_called_ordinance(w) else max((m.end() for m in _ORD_MOVED.finditer(w)), default=-1)
    r_end = max((m.end() for rx in (_RES_MOTION, re.compile(r"\bresolution\b", re.I)) for m in rx.finditer(w)),
                default=-1)
    p_end = max((m.end() for _, rx in _PROCEDURAL for m in rx.finditer(w)), default=-1)
    # The motion is the last thing moved, though talk may follow it before the vote: 'I move that this ordinance be
    # passed to second reading ... July 18th, 2023. MAYOR SCARPELLI: And those other two introductions ... they are
    # being held, correct? ... Commissioner Evans, the municipal budget. ... THE CLERK: Yes, I need a second for that
    # order. COMMISSIONER PETRACCO: Second.' (2023-06-20 p.15, Ordinance 3520) -- within the mover's turn, it counts
    # up to 1,500 characters back.
    turn = _motion_turn(w)
    t0 = w.rfind(turn) if turn else -1
    in_turn = 0 <= t0 <= o_end <= t0 + len(turn)
    if o_end > max(r_end, p_end) and (len(w) - o_end < 600 or in_turn and len(w) - o_end < 1500):
        many = _MOVE_SEVERAL_ORDINANCES.search(tail)
        group = _ordinances_read_together(w, ord_items, used, _count_moved(many.group(0))) if many else []
        if len(group) > 1:
            out = []
            for a in group:
                others = ", ".join(x.measure_id.split()[-1] for x in group if x is not a)
                on_agenda = a.measure_id in by_id
                action = _agenda_step(a, w) if on_agenda else _ordinance_action(a, w)
                out.append(MeasureMatch(a.measure_id, f"{a.description} (moved in one motion with Ordinance {others})"
                                        + (f" ({action})" if action else ""), action,
                                        "agenda_match" if on_agenda else "ordinance_file_match"))
            return out
        a = _agenda_ordinance(w[stale_title:] if stale_title is not None else w, ord_items, used)
        if a is not None and a.measure_id in by_id:
            action = _agenda_step(a, w)
            return [MeasureMatch(a.measure_id, f"{a.description} ({action})", action, "agenda_match")]
        if a is not None:
            # an ordinance the agenda does not list, named by its own file for this day: 'An Ordinance to amend
            # Chapter 228 ... Handicapped Parking, to Add the Locations Set Forth herein. I move that this Ordinance
            # be passed to a second reading' (2016-04-19, Ordinance 3336; that agenda lists no ordinances)
            action = _ordinance_action(a, w)
            return [MeasureMatch(a.measure_id, f"{a.description} ({action})" if action else a.description, action,
                                 "ordinance_file_match")]
        date = meeting_date.isoformat() if meeting_date else "unknown"
        return [MeasureMatch(f"UNIDENTIFIED {date}#{rc.seq}", _first_sentence(tail[-400:]) + " (ordinance)", "",
                             "unidentified")]

    # A motion to open or close a public hearing, the last thing moved: the vote is that motion, though the hearing's
    # subject was named in it -- 'Does anybody want to be heard on the Resolution Number 88-23, the 2023 Municipal
    # Budget? Seeing no one. ... We move to close all -- close the public hearing.' (2023-05-02 p.17) is not the
    # budget's adoption, nor is a budget hearing closed where the agenda lists the budget's resolution ('PUBLIC
    # HEARING "2011Municipal Budget"'). (Closing a hearing and adopting in one motion is the adoption.)
    hearing_last = _hearing_moved_last(w)

    # Resolutions read aloud.
    spoken = [s for s in _numbers_moved(w, yy, by_id) if s not in used and not hearing_last]
    if spoken and _TABLE_RESOLUTION.search(w[-400:]):
        return [MeasureMatch(spoken[-1], f"Motion to table Resolution {spoken[-1].split()[-1]}"
                             + (f": {by_id[spoken[-1]].description}" if spoken[-1] in by_id else ""), "tabled", "spoken")]
    # An agenda that lists no resolutions cannot vouch for or against a number read aloud: the 2008-2009 agendas
    # letter theirs ('a. Authorize/2008 Budget Transfer/$12,000.00') and number only the ordinances.
    if any(a.item_type == "resolution" for a in agenda):
        cands = [s for s in spoken if s in by_id]
        packet = [s for s in spoken if measure_texts is not None and s in measure_texts.shingles]
        if not cands and packet and _packet_number_moved(w, packet[0], measure_texts):
            # a number the agenda lacks but the meeting's own packet carries, with its signed form: on 2017-03-13
            # Commissioner Petracco moved 'resolution 69-17', the PBA settlement, which the agenda printed as 70-17
            # (twice); the packet's form is No. 69-17
            return [MeasureMatch(packet[0], _first_sentence(tail[-400:]), "adoption", "spoken")]
        if cands:
            # Combined motions name several numbers in one breath; otherwise take the first -- or the one whose
            # description was read, where that is clearly another: 'I'm calling [pulling] resolution number 166-15
            # this evening on to 167-15. I move to reappoint Annmarie Nicolette as certified deputy municipal
            # registrar effective June 5th, 2015 through June 5th, 2018.' (2015-06-02 p.14) moves 167-15, the
            # signed form Commissioner Rogers introduced; 166-15 is Men's Health Week. ('June 5th, 2015 through
            # June 5th, 2018' is a term, not a list.)
            said = [m.start() for c in cands for m in re.finditer(
                rf"\b{c.split()[-1].split('-')[0]}\s*-\s*{c.split('-')[-1]}\b", w)]
            first, last = min(said, default=0), max(said, default=0)
            # the joint motion must reach the last number read: 'Let's move these resolutions. Resolution 35-20,
            # ... I move the resolution.' (2020-02-04 p.53) moves one
            # -- or name the next number itself: 'The next resolution is 60-16 and I will combine it with 61-16.'
            # (2016-03-01 p.12), whose reading then names 61-16 again
            joins = list(_COMBINED_RESOLUTIONS.finditer(w, max(0, first - 200)))
            combined = any(m.end() >= last for m in joins) or any(
                0 < p - m.end() <= 40 for m in joins if _JOINING_WORD.match(m.group(0)) for p in said)
            picks = cands if combined else cands[:1]
            # A number said that is not what was read: its own signed text is on file and was not read, and the
            # reading is another resolution's. 'MADAM CLERK: I think, 319-25. ... COMMISSIONER TUCCI: 318. DEPUTY
            # MAYOR EVANS: I did 39 -- I read that one.', then No. 318-25's text, Ricci Planning's affordable housing
            # consulting (2025-11-17 p.38; No. 319-25 is the zoning revisions work).
            if not combined and measure_texts is not None:
                hit = measure_texts.match(w, used, spoken_elsewhere)
                if hit and hit[0] not in cands and all(
                        len(measure_texts.shingles.get(c, ())) >= MeasureTexts.MIN_SHARED
                        and measure_texts.score(w, c) < MeasureTexts.MIN_SHARED for c in cands):
                    mid = hit[0]
                    desc = by_id[mid].description if mid in by_id and mid not in misnumbered else _first_sentence(tail[-400:])
                    return [MeasureMatch(mid, desc, "adoption", "text_match")]
            if not combined and len(cands) > 1:
                read = _tokens(w[-4000:])

                def share(c: str) -> float:
                    words = _tokens(by_id[c].description) - _GENERIC_AGENDA_WORDS
                    return len(words & read) / len(words) if words and c not in misnumbered else 0.0

                best = max(cands, key=share)
                if share(best) >= 0.5 and share(best) - share(cands[0]) >= 0.3:
                    picks = [best]
            return [MeasureMatch(c, by_id[c].description if c not in misnumbered else _first_sentence(tail[-400:]),
                                 "adoption", "spoken") for c in picks]
    elif spoken and not (measure_texts is not None and spoken[0] in measure_texts.shingles
                         and not _packet_number_moved(w, spoken[0], measure_texts)):
        # (an agenda that lists only ordinances: a number said that the packet's text contradicts is no reading of
        # it -- '... move forward on Resolution Number 345-25, which I'll read', then No. 349-25's text, 2025-12-02)
        return [MeasureMatch(spoken[0], _first_sentence(w), "adoption", "spoken")]

    # An explicit procedural motion just before the vote ('Move the bills.') decides it, however well the talk
    # before it matches an agenda item: on 2024-03-05 a resident spoke about cancer screening, then 'Move the
    # bills.' -- that roll call is the bills, not Resolution 54-24 (Multiple Myeloma Awareness Month).
    # Nor is the motion that closes the public's turn at the microphone the resolution a resident asked about in it: 'could I
    # have a motion to close the public comments. COMMISSIONER TUCCI: So moved.' (2017-02-07 p.20) is not No. 32-17.
    explicit_procedural = bool(_PROCEDURAL_MOTION.search(w[-300:]) or _PUBLIC_COMMENT_CLOSED.search(w[-220:]))
    # Likewise a motion to go into executive session: what is announced for after it does not make the vote that
    # item. On 2022-04-05: 'we do require an executive session this evening. Upon return from the executive session
    # we will have our budget introduction ... I'll entertain that motion.' -- not Resolution 100-22 (2022 Municipal
    # Budget Introduction). Only an agenda item for the closed session itself may then match.
    hits = _procedural_hits(w)
    last_proc = max(hits, default=None)
    exec_motion = (last_proc is not None and last_proc[1] == "EXEC SESSION" and len(w) - last_proc[0] < 400
                   or _closed_session_read(w))
    # The clerk reading the correspondence is the communications vote, however closely a letter's words match a
    # resolution's: 'Let's do correspondence, Madam Clerk. ... One is for the VFW Post 493. They have submitted a
    # letter requesting permission to hold a pull tab raffle ... I need a motion.' (2019-09-17 p.15) -- not
    # Resolution 219-19, which the Board adopted later that night.
    # ('Communications' alone may be a budget line or a role: '$32,200 from Health Insurance to Communications and
    # Technology', 2018-12-18; the emergency management appointments, 2012-03-06.)
    # The reading runs from the first mention ('Madam Clerk, communications?') to the end, which may close with
    # one ('... from 10 a.m. to 5 p.m. ... And that's it for communications.', 2023-08-01 p.5).
    comm_at = min((p for p, mid in hits if mid == "COMMUNICATIONS" and len(w) - p < 1500), default=-1)
    correspondence = (last_proc is not None and last_proc[1] == "COMMUNICATIONS" and comm_at >= 0
                      and re.search(r"\b(?:correspondence|letter|request\w*|application|permit|raffle|invitation)\b",
                                    w[comm_at:], re.I) is not None
                      and not _NOT_CORRESPONDENCE.search(w[comm_at:]))

    # Agenda content match among unused resolutions, favouring the mover's next item. (The words saying that another listed
    # resolution is put off describe that one, not the motion.)
    wt = _tokens(_DEFERRED_SENTENCE.sub(" ", w))
    mover = _mover(w)
    pending = [a for a in agenda if a.item_type == "resolution" and a.measure_id not in used
               and a.measure_id not in misnumbered
               and not (exec_motion and not _CLOSED_SESSION_ITEM.search(a.description))]
    # a misnumbered item, under the number of the signed form that carries its description
    pending_ids = {a.measure_id for a in pending}
    pending += [dc_replace(a, measure_id=renumbered[a.measure_id]) for a in agenda
                if a.item_type == "resolution" and a.measure_id in (renumbered or {})
                and renumbered[a.measure_id] not in used and renumbered[a.measure_id] not in pending_ids
                and not (exec_motion and not _CLOSED_SESSION_ITEM.search(a.description))]
    next_for_mover = next((a for a in pending if a.sponsor == mover), None)
    reused = [a for a in agenda if a.item_type == "resolution" and a.measure_id in number_reused
              and not (exec_motion and not _CLOSED_SESSION_ITEM.search(a.description))]
    # The Mayor's appointment at a reorganization: '... that Mauro G. Tucci be appointed as Mayor of the Township of
    # Nutley ... I proudly move this resolution.' (2020-05-19 p.8) is the agenda's 'APPOINTMENT OF THE MAYOR' -- not
    # 'Office of the Mayor / Mayor Mauro G. Tucci', whose reading is the Walsh Act's preamble (p.28).
    if not explicit_procedural and not hearing_last and _MAYOR_APPOINTED.search(w[-1500:]):
        mayor_items = [a for a in pending if _MAYOR_APPOINTMENT_ITEM.search(a.description)]
        if len(mayor_items) == 1:
            return [MeasureMatch(mayor_items[0].measure_id, mayor_items[0].description, "adoption", "agenda_match")]
    motion_amounts = frozenset(_amounts(_motion_turn(w)))
    # (amounts read without the sign count too: 'Mainiero's Sport Shop ... not to exceed 17, 932; Metuchen Center ... 12,524',
    # one vote on the six recreation contracts Nos. 241-13 to 246-13, 2013-10-15 p.16)
    consolidated = (_consolidated_by_amounts(w, frozenset(_figures_said(_motion_turn(w))), pending)
                    or _consolidated_by_amounts(w, motion_amounts, pending))
    if consolidated and not explicit_procedural and not correspondence and not hearing_last:
        return [MeasureMatch(a.measure_id, a.description, "adoption", "agenda_match") for a in consolidated]
    scored = _agenda_scores(wt, mover, pending + reused, next_for_mover, motion_amounts)
    # A description's words in the talk before a vote are weak evidence beside a resolution's own text: on
    # 2017-01-17 the motion to close the public hearing on the Green Acres application (p.11) has the words of
    # 'Application of Loan for Green Acres Project/Field Turf ... Father Glotzback Park', but the resolution
    # itself was read and moved at p.22, whose reading carries 270 of its particular 5-grams. Where another
    # reading carries the item's text and this one does not, the item is not this vote.
    # (An amount the description gives, read here, is evidence enough: the $80,750.00 of 2011-03-01's emergency
    # appropriations, read as '$80,750 dollars'.)
    claimed_elsewhere = bool(scored) and scored[0][1].measure_id in text_elsewhere and (
        measure_texts is None or measure_texts.score(w, scored[0][1].measure_id) < MeasureTexts.MIN_SHARED) and not (
        _amounts(scored[0][1].description) & _amounts(w[-4000:]))
    if not explicit_procedural and not correspondence and not hearing_last and not claimed_elsewhere and scored and scored[0][0] >= 0.6 and (
            len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.15):
        a = scored[0][1]
        if a in reused and measure_texts is not None and measure_texts.score(w, a.measure_id) >= MeasureTexts.MIN_SHARED:
            # this meeting's own signed form carries the number too, and its text was read: the $350,112 Green Acres loan
            # and grant for Father Glotzbach Park is No. 52-17 (2017-02-21 packet p.6-7), though the closed-session
            # resolution of two weeks before was signed with the same number (2017-02-07 packet p.23)
            return [MeasureMatch(a.measure_id, a.description, "adoption", "text_match")]
        if own_text and own_text != a.measure_id and _text_over_line(w, own_text, a, by_id, used, measure_texts):
            return [MeasureMatch(own_text, by_id[own_text].description, "adoption", "text_match")]
        if a in reused:
            # the reading is this agenda item, whose printed number belongs to another resolution: say what was read
            # and leave the number open, rather than give the vote the next-best item's number
            date = meeting_date.isoformat() if meeting_date else "unknown"
            return [MeasureMatch(f"UNIDENTIFIED {date}#{rc.seq}",
                                 f"{a.description} (the agenda numbers it {a.measure_id.split()[-1]}, a number a signed "
                                 f"form records for a resolution adopted at an earlier meeting)", "adoption", "unidentified")]
        # 'Amend Introduced 2016 Municipal Budget' shares its words with the budget hearing and the budget
        # adoption that follow it; it is the motion only when the amendment is what was moved.
        # A budget item's few words ('(Adoption of 2013 Municipal Budget)') are in much of a budget night's talk:
        # it is the motion only when the motion speaks of the budget -- not the closed-session resolution read at
        # 2013-04-25 p.52, nor 'Move to adjourn' (2011-06-07 p.64), nor 'Move to close.' at the end of the budget
        # amendment's hearing (2022-06-07 p.21).
        # (A budget transfer or temporary appropriation is matched as any other resolution, by its words and amounts;
        # the budget's own steps are left to the step matcher below.)
        budget_item_unmoved = bool(_budget_item_step(a.description)) or bool(
            re.search(r"(?i)\bbudget\b", a.description)
            and re.search(r"(?i)\bpublic\s+hearing\b|\bnotice\b|\bread\s+by\s+title\b|\bpresentation\b", a.description)
            and not re.search(r"(?i)\bbudget|\bappropriation", _motion_turn(w)))
        if not budget_item_unmoved and not (
                _BUDGET_AMENDMENT.match(a.description) and not re.search(r"\bamend", w[-600:], re.I)):
            return [MeasureMatch(a.measure_id, a.description, "adoption", "agenda_match")]

    # The resolution was read aloud but not by number: match the reading to the resolutions' own text -- unless
    # the motion put to the vote is a procedural one ('Move the bills.', minutes, reports), which wins. (Going into
    # executive session is itself a numbered resolution, so that one may match.)
    procedural_motion = (last_proc is not None and len(w) - last_proc[0] < 400 and last_proc[1] != "EXEC SESSION"
                         or correspondence)
    # (A motion that ends 'to adopt the ordinance as amended' is still a resolution where most of a signed form's own words
    # were read: No. 313-15, accepting the Planning Board's changes to the Roche redevelopment plan, 2015-10-27 p.3-4.)
    whole_form = own_text is not None and measure_texts is not None and (
        measure_texts.score(w, own_text) >= max(60, len(measure_texts.shingles[own_text]) / 2))
    if measure_texts is not None and (obj != "ordinance" or whole_form) and not procedural_motion and not explicit_procedural:
        hit = measure_texts.match(w, used, spoken_elsewhere)   # a number read aloud at another vote is that vote's
        if hit is None and not exec_motion:     # not the closed-session motion, whatever amounts were reported
            own = (measure_texts.match_amount(w, used, spoken_elsewhere)
                   or measure_texts.match_short(w, used, spoken_elsewhere))
            hit = (own, 0) if own else None
        # A packet sometimes runs one resolution into the next without new form lines, so the matched text can
        # belong to a neighbour: where the agenda describes the resolution, its own words must also be in the reading.
        if hit and (hit[0] not in by_id or hit[0] in misnumbered or _agenda_words_read(by_id[hit[0]].description, w)):
            mid = hit[0]
            desc = by_id[mid].description if mid in by_id and mid not in misnumbered else _first_sentence(w[-400:])
            return [MeasureMatch(mid, desc, "adoption", "text_match")]

    # The budget's steps: the one agenda item for the step moved ('Move to adopt the budget amendment.' is Resolution
    # 202-20, 'to Amend the 2020 Introduced Municipal Budget for Transitional State Aid'; the adoption read next is
    # No. 203-20, 2020-09-15 pp.13-15), never a closed hearing nor a step moved before a later procedural motion.
    bstep, bat = _budget_motion_step(w) if not hearing_last and not explicit_procedural else ("", -1)
    if bstep and (last_proc is None or bat > last_proc[0]):
        same = [a for a in pending if _budget_item_step(a.description) == bstep]
        if len(same) == 1:
            return [MeasureMatch(same[0].measure_id, same[0].description, "adoption", "agenda_match")]

    # Procedural motions: the keyword mentioned last before the vote wins.
    best: tuple[int, str] | None = None
    for start, mid in hits:
        if best is None or start > best[0]:
            best = (start, mid)
    if best and len(w) - best[0] < 2500:
        return [MeasureMatch(best[1], _first_sentence(w[best[0]:]), "approval", "procedural")]
    if application := _application_read(w):
        return [MeasureMatch("COMMUNICATIONS", _first_sentence(application), "approval", "procedural")]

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


# A motion to rescind a resolution, made with no resolution number of its own: 'The first thing I'd like to do is
# rescind Resolution No. 357-16 which is to cancel by previous Resolution for all Section 20 expenses. So, by this
# statement, 357-16 is hereby rescinded in its entirety. So moved.' (2016-12-29 p.6). An AYE there is a vote to undo
# No. 357-16, not to adopt it, so the vote is not filed under that resolution's own number. ('Resolution 315-16,
# rescind resolution number 289-16 ... So moved.', 2016-12-06 p.34, moves No. 315-16 and is left as it is.)
_RESCIND = re.compile(r"(?i)\brescind\w*\s+(?:of\s+)?(?:the\s+)?resolution\s+(?:no\.?\s*|number\s+)?(\d{1,3})\s*-\s*(\d{2})\b")


def _text_over_line(w: str, own: str, line: AgendaItem, by_id: dict[str, AgendaItem], used: set[str],
                    texts: MeasureTexts | None) -> bool:
    """Whether the resolution whose own text was read is the vote, rather than the agenda line whose words were heard: the
    line's own form was not read, nor the dollar amount it gives, and two or more of the other's own words were. On
    2023-12-19 (p.53) the text of No. 330-23, engineering by Pennoni Associates, has every word of '2023 Budget Transfer /
    Department of Public Works / Total: $20,000' (No. 336-23) but the amount."""
    if texts is None or own in used or own not in by_id or line.item_type != "resolution":
        return False
    amounts = _amounts(line.description)
    words = _description_tokens(by_id[own].description) - _GENERIC_AGENDA_WORDS
    return (bool(amounts) and not amounts & _figures_said(w[-4000:]) and len(words & _tokens(w[-4000:])) >= 2
            and len(texts.shingles.get(line.measure_id, ())) >= MeasureTexts.MIN_SHARED
            and texts.score(w, line.measure_id) < MeasureTexts.MIN_SHARED)


def _rescind_motion(window: str, matches: list[MeasureMatch]) -> list[MeasureMatch]:
    """The vote as a motion to rescind an earlier resolution, when the mover's turn rescinds one resolution and names
    no other, and the roll call was otherwise unidentified or filed under the rescinded number itself."""
    turn = _motion_turn(window)
    found = list(_RESCIND.finditer(turn))
    if not found:
        return matches
    num, yy = found[-1].group(1), found[-1].group(2)
    rid = res_id(num, yy)
    said = {res_id(a, b) for a, b in re.findall(r"\b(\d{1,3})\s*-\s*(%s)\b" % yy, turn)}
    if said - {rid} or not all(mm.measure_id.startswith("UNIDENTIFIED") or mm.measure_id == rid for mm in matches):
        return matches
    return [MeasureMatch(f"RESCIND {rid}", f"Motion to rescind Resolution {rid[4:]}: "
                         + _first_sentence(turn[found[-1].start():], 200), "approval", "procedural")]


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
#   cover page  'March 13, 2017 / Continued Meeting of / March 7, 2017', 'August 22nd, 2017 / Continuation of August 15th, 2017'
#   marker      '(JUNE 11, 2020 PROCEEDINGS COMMENCE)'
#   the clerk   'this is the continued meeting of June 4th, 2020. Today is Thursday, June 11th, 2020.'
#   header      'Board of Commissioners Public Meeting 3/23/10' (a court reporter's running header)
_SESSION_COVER = re.compile(r"(?i)" + _LONG_DATE + r"\s*(?:\d{1,2}:\d{2}\s*[ap]\.?\s*m\.?\s*)?\(?\s*"
                            r"(?:continued\s+meeting|continuation)\s+of\s+" + _LONG_DATE)
_SESSION_COMMENCE = re.compile(r"(?i)\(\s*" + _LONG_DATE + r"\s+proceedings\s+(?:commence|resume)\w*\s*\)")
_SESSION_TODAY = re.compile(r"(?is)continued\s+meeting\s+of\s+" + _LONG_DATE + r".{0,200}?\btoday\s+is\s+" + _LONG_DATE)
# 'This is a continued meeting of a regular meeting held Tuesday, March 19th. Today is Friday, March 22, 2013.'
# 'it's Friday, August 8, 2014. It is 11:10 a.m. This is a continued meeting of Tuesday, August 5th, 2014.'
# 'Board of Commissioners public meeting continuation from August 15th. Today is Tuesday, August 22nd, 2017.'
_SESSION_TODAY2 = re.compile(r"(?is)\b(?:today\s+is|it'?s|it\s+is)\s+" + _LONG_DATE + r".{0,300}?\bcontinu(?:ed\s+meeting|ation)\b"
                             r"|\bcontinu(?:ed\s+meeting|ation)\b.{0,300}?\b(?:today\s+is|it'?s|it\s+is)\s+" + _LONG_DATE)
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
# '(Public Session Resumed on 5/10/2019)': the 2019-05-07 file holds the May 7, May 10 and May 13 sittings.
_SESSION_RESUMED = re.compile(r"(?i)\(\s*(?:public\s+)?(?:session|meeting)\s+(?:resumed|reconvened)\s+on\s+"
                              r"(\d{1,2})\s?/\s?(\d{1,2})\s?/\s?(\d{2,4})\s*\)")
# A transcriber's note where one recording ends and another starts.
_SESSION_BREAK = re.compile(r"(?im)^[ \t]*\((?:additional\s+audio|end\s+of\s+recording|recording\s+[^)]{0,40}?(?:begins|resumes|starts)"
                            r"|meeting\s+(?:was\s+)?continued[^)]*|whereupon[^)]*|recess[^)]*|break\s+in\s+(?:the\s+)?"
                            r"(?:recording|proceedings))\)[ \t]*$")


def session_bounds(pages: list[PageText], file_date: dt.date | None, title: str = ""
                   ) -> list[tuple[int, int, dt.date | None]]:
    """Where each sitting recorded in a minutes file starts: (page index, character offset, date).
    Court-reporter files often bundle a meeting with its continuation(s) on later days; each vote is dated
    by the day it was cast. The file's own date holds unless the record itself names a later sitting
    (1-60 days later): a cover 'Continued Meeting of' or 'Continuation of', a '(Recording of 12/20/18 meeting
    begins)', '(Public Session Resumed on 5/10/2019)' or '(... PROCEEDINGS COMMENCE)' note, the clerk's 'Today is ... continued meeting', a dated running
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
        for rx in (_SESSION_MARKER, _SESSION_RESUMED):
            if found is None:
                m = rx.search(p.text)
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


_STEPPED_OUT_FLAG = "Not called for this vote; "


def build_transcript_votes(
    source_file: str, pages: list[PageText], meeting_date: dt.date | None, agenda: list[AgendaItem],
    title: str = "", measure_texts: MeasureTexts | None = None, adopted_before: frozenset[str] = frozenset(),
    ordinance_ok: Callable[[str], bool] | None = None,
    ordinance_files: Mapping[str, list[AgendaItem]] | None = None,
) -> TranscriptLedger:
    """Votes from a court-reporter transcript, each sitting (meeting, continued meeting) on its own:
    its own attendance roll call and its own date.

    ``ordinance_files``: by ISO date, the ordinances whose own files name that day for their introduction or
    adoption (boc_ingest.ordinance_file_items); each sitting's ordinances are its agenda's and these.

    ``adopted_before``: resolutions a certified form or the typed minutes record as adopted at an earlier meeting.
    A resolution is voted on once, so a later reading that names one ('WHEREAS, Resolution 224-15 was adopted ...
    on Tuesday, August 4th; ... that Resolution No. 224-15 be and is hereby rescinded') is a reference to it, and
    the roll call is about the new resolution."""
    votes: list[VoteRecord] = []
    excs: list[Exception_] = []
    roster: set[str] = set()
    taken: set[str] = set()
    base = 0
    for d, seg in split_sittings(pages, meeting_date, title):
        # A later sitting is the meeting continued (1-60 days on): its resolutions are the same packet's, less those
        # voted on already. On 2017-03-13, the meeting of March 7 continued, Resolution 69-17 (the PBA settlement)
        # was moved by its number, which the agenda had misprinted; only the packet has it.
        # Nor are the agenda's lines for them: the raffle licence for Nutley Unico voted on 2010-03-23 (p.159) is not No.
        # 76-10, the one on the agenda of March 16, voted on that night (p.72).
        later = d != meeting_date
        texts = measure_texts if not later or measure_texts is None else measure_texts.without(taken)
        items = [a for a in agenda if a.measure_id not in taken] if later else agenda
        files = (ordinance_files or {}).get(d.isoformat(), []) if d else []
        led = _build_transcript_sitting(source_file, seg, d, items, texts, adopted_before, ordinance_ok, files)
        taken |= {v.measure_id for v in led.votes if v.measure_id.startswith("RES ") and v.action != "tabled"}
        # Each sitting counts its roll calls from 1; in the file the later sittings' go on from the next hundred. The
        # second roll call of 2012-01-17 (p.4, the Mayor abstaining) and the second of January 25 (p.82), in one file
        # and both on a request to the Clerk, are two votes.
        if base:
            led = TranscriptLedger(
                [v.model_copy(update={"roll_call_seq": v.roll_call_seq + base}) for v in led.votes],
                [dc_replace(e, roll_call_seq=e.roll_call_seq + base) if e.roll_call_seq else e for e in led.exceptions],
                led.roster)
        base = 100 * (1 + max([base] + [v.roll_call_seq for v in led.votes]) // 100)
        votes += led.votes
        roster |= led.roster
        excs += [e if d == meeting_date else
                 Exception_(e.page_number, e.measure_id, e.commissioner, e.raw_text, e.reason, d, e.roll_call_seq)
                 for e in led.exceptions]
    return TranscriptLedger(votes, excs, roster)


_PRESENT_REPLY = re.compile(r"(?i)^\W*(?:here|present|yes)\b")
# ('So, I correct that to $1,165,038. So move. -- You want to just take the roll again? MADAM CLERK: Roll again?', 2017-04-04
# p.55, on Resolution 92-17, though Commissioner Rogers had already said 'Resolution 87-17', the next one)
_REVOTE = re.compile(r"(?i)\bre-?vote\b|\b(?:(?:call|take)\s+the\s+)?roll\s+again\b|\bredo\s+the\s+vote\b")


def _is_revote(window: str) -> bool:
    """True if a member or the clerk calls for the roll call to be taken again just before this one. Said by a
    resident in public comment ('In November, they allowed a revote', 2016-06-21 p.34) it is no revote."""
    turns = re.split(r"\n(?=[A-Z][A-Za-z.' ]{2,40}:)", window)
    return any(_REVOTE.search(t) and re.match(r"(?:(?:DEPUTY\s+)?MAYOR|COMMISSIONER|MADAM\s+CLERK|THE\s+CLERK)\b", t)
               for t in turns[-8:])


def _hearings_closed_by_number(calls: list[RollCall], agenda: list[AgendaItem],
                               ordinance_ok: Callable[[str], bool] | None) -> dict[str, int]:
    """{ordinance number: the last roll call at this sitting whose motion closes its public hearing, by number}."""
    intro = {a.measure_id.split()[-1] for a in agenda if a.item_type == "ordinance_intro"} - {
        a.measure_id.split()[-1] for a in agenda if a.item_type == "ordinance_adopt"}
    out: dict[str, int] = {}
    for rc in calls:
        if rc.attendance or _motion_object(rc.window) == "resolution":
            continue
        ords_at = [(p, n) for p, n in _ordinance_mentions_at(rc.window)
                   if n not in intro and (ordinance_ok is None or ordinance_ok(n))]
        step = _ordinance_step(rc.window, ords_at, None) if ords_at and not _budget_heard(rc.window, ords_at) else None
        if step is not None and step.measure_id.startswith("HEARING ORD ") and "to close" in step.summary:
            out[step.measure_id.split()[-1]] = rc.seq
    return out


def _in_order(rc: RollCall, matches: list[MeasureMatch], identify: Callable[[frozenset[str]], list[MeasureMatch]],
              closes_at: dict[str, int], introduced: set[str]) -> list[MeasureMatch]:
    """The measures of a roll call, put right where they break the order an ordinance goes through at a sitting.

    An ordinance is not adopted before its own hearing closes. 'Ordinance number 3293 amends chapter 700 of the zoning
    code. ... MADAM CLERK: We need to move it, Commissioner. COMMISSIONER EVANS: I move the ordinance.' (2014-08-05
    p.91) is the vote on 3291, whose hearing had just closed; 3293 was heard and moved next. Where no other measure
    is found and the ordinance was moved here, the vote is a motion on it before its hearing ('is this a public
    hearing, I'm assuming?', Ordinance 3220, 2012-10-02 p.14).
    Nor is a hearing held on an ordinance introduced the same night: on 2018-09-04 p.67 the handicapped parking
    ordinance (3394) was read and the Mayor asked who would be heard on '3397', introduced minutes before."""
    if len(matches) != 1:
        return matches
    mm = matches[0]
    num = mm.measure_id.split()[-1]
    if mm.measure_id.startswith("ORD ") and mm.action == "adoption" and closes_at.get(num, 0) > rc.seq:
        other = identify(frozenset({num}))
        if not other[0].measure_id.startswith("UNIDENTIFIED"):
            return other
        if num in _ordinance_mentions(rc.window[-900:]):
            return [MeasureMatch(f"READING ORD {num}", f"Motion on Ordinance {num} before its public hearing", "approval",
                                 "procedural")]
        return other
    if mm.measure_id.startswith("HEARING ORD ") and num in introduced:
        other = identify(frozenset({num}))
        if other[0].measure_id.startswith("HEARING ORD "):
            return other
    if mm.measure_id.startswith("HEARING ORD ") and _CONTINUE_HEARING.search(rc.window[-300:]):
        return [dc_replace(mm, summary=f"Motion to continue the public hearing on Ordinance {num}")]
    return matches


# Roll calls whose words do not say what was voted on, or say it wrongly, tied to their measure by reading the page:
# one row each, with the words that single out the roll call and why it is that measure. (Action 'superseded': a vote
# that was stopped and taken again later; its answers are kept as exceptions, not votes.)
ROLL_CALL_LABELS = Path(__file__).resolve().parent / "reference" / "roll_call_labels.csv"


@lru_cache(maxsize=4)
def _labels_read_by_hand(path: Path) -> dict[str, list[dict[str, str]]]:
    """reference/roll_call_labels.csv by source file."""
    out: dict[str, list[dict[str, str]]] = {}
    if path.exists():
        with path.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                out.setdefault(row["source_file"], []).append(row)
    return out


def _label_summary(measure_id: str, words: str, items: Iterable[AgendaItem]) -> str:
    """What the ledger says of a measure named by hand or by elimination: the row's own words, a motion on an
    ordinance's hearing, or the agenda's line."""
    if words:
        return words
    if measure_id.startswith("HEARING ORD "):
        return f"Motion to close the public hearing on Ordinance {measure_id.split()[-1]}"
    line = next((a.description for a in items if a.measure_id == measure_id and a.description), "")
    kind, _, number = measure_id.partition(" ")
    return line or {"ORD": f"Ordinance {number}", "RES": f"Resolution {number}"}.get(kind, measure_id.capitalize())


def labels_for(source_file: str, calls: list[RollCall], items: list[AgendaItem],
               path: Path = ROLL_CALL_LABELS) -> dict[int, list[MeasureMatch]]:
    """{roll call: its measure}, for the file's roll calls in reference/roll_call_labels.csv. A row holds the page
    of the vote and words said just before it or in its answers; it is used only if exactly one roll call fits both.
    Several rows for one roll call are the several measures it was a vote on.
    (``calls`` are one sitting's: a row for a page outside it belongs to the file's other sitting.)"""
    out: dict[int, list[MeasureMatch]] = {}
    before = {rc.seq: _spaces(rc.window) for rc in calls}
    answers = {rc.seq: _spaces("\n".join(e.full or e.raw for e in rc.entries)) for rc in calls}
    for row in _labels_read_by_hand(path).get(source_file, []):
        page, words = int(row["page_number"]), _spaces(row["words"])
        fits = ([rc.seq for rc in calls if rc.page == page and words in before[rc.seq]]
                or [rc.seq for rc in calls if rc.page == page and words in answers[rc.seq]])
        if not fits and not (any(rc.page <= page for rc in calls) and any(rc.page >= page for rc in calls)):
            continue
        if len(fits) != 1:
            log.warning("%s p.%s: %d roll calls fit the hand-read label %s", source_file, page, len(fits), row["measure_id"])
            continue
        mid, action = row["measure_id"], row["action"]
        summary = _label_summary(mid, row["summary"], items)
        if mid.startswith("ORD ") and action and not row["summary"]:
            summary += f" ({action})"
        out.setdefault(fits[0], []).append(MeasureMatch(mid, summary, action, "read_by_hand"))
    return out


def _spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


_PUT_OFF_ON_AGENDA = re.compile(r"(?i)\W*(?:tabled|pulled|removed|deferred|withdrawn|postponed|moved\s+to)\b")


def the_ordinance_left(read: list[tuple[RollCall, list[MeasureMatch]]], items: list[AgendaItem]
                       ) -> dict[int, list[MeasureMatch]]:
    """The hearing and the vote of the one ordinance left, where a sitting closed one hearing and then moved 'the
    ordinance' without saying which, and one ordinance of those due for adoption that night has no other vote. On
    2020-11-17 (p.9) the Mayor says 'We have one ordinance on second reading. I will open the public hearing.'; it is
    closed, and 'Move the ordinance.' follows: the agenda's one ordinance for adoption is No. 3460. On 2026-01-06
    (p.9) 'one more for this evening', heard and moved after Nos. 3602 and 3603, is No. 3604."""
    due = {a.measure_id: a for a in items
           if a.item_type == "ordinance_adopt" and not _PUT_OFF_ON_AGENDA.match(a.description)}
    for _, found in read:
        for mm in found:
            if mm.action != "introduction":
                due.pop(mm.measure_id, None)
    if len(due) != 1:
        return {}
    (mid, item), = due.items()

    def unnamed(found: list[MeasureMatch]) -> bool:
        return len(found) == 1 and (found[0].measure_id == "PUBLIC HEARING"
                                    or found[0].measure_id.startswith("UNIDENTIFIED"))
    pairs = [(before.seq, rc.seq) for (before, was), (rc, found) in zip(read, read[1:])
             if unnamed(found) and found[0].measure_id != "PUBLIC HEARING" and _moved_after_hearing(rc.window)
             and (unnamed(was) or [mm.measure_id for mm in was] == [f"HEARING {mid}"])
             and _hearing_moved_last(before.window)]
    if len(pairs) != 1:
        return {}
    hearing, vote = pairs[0]
    number = mid.split()[-1]
    return {hearing: [MeasureMatch(f"HEARING {mid}", f"Motion to close the public hearing on Ordinance {number}", "approval",
                                   "only_one_left")],
            vote: [MeasureMatch(mid, f"{item.description} (adoption)", "adoption", "only_one_left")]}


def the_introduction_left(read: list[tuple[RollCall, list[MeasureMatch]]], items: list[AgendaItem]
                          ) -> dict[int, list[MeasureMatch]]:
    """The one ordinance on the agenda for introduction that no vote names, where one unnamed vote moved an ordinance 'to a
    second reading' and some of the ordinance's own words, or its number, were read: 'An ordinance authorizing a special
    emergency appropriation ... for the costs of the revaluation, 3419' (2019-04-16 p.25)."""
    due = {a.measure_id: a for a in items if a.item_type == "ordinance_intro" and not _PUT_OFF_ON_AGENDA.match(a.description)}
    for _, found in read:
        for mm in found:
            due.pop(mm.measure_id, None)
    moved = {rc.seq: _motion_turn(rc.window) for rc, found in read if len(found) == 1
             and found[0].measure_id.startswith("UNIDENTIFIED") and _ORD_INTRO_FORMULA.search(_motion_turn(rc.window))}
    if len(due) != 1 or len(moved) != 1:
        return {}
    (mid, item), = due.items()
    (seq, turn), = moved.items()
    number = mid.split()[-1]
    own = _tokens(item.description) - _GENERIC_AGENDA_WORDS
    if not (re.search(rf"(?<!\d){number[:2]}\W{{0,2}}{number[2:]}(?!\d)", turn) or len(own & _tokens(turn)) >= max(2, len(own) / 3)):
        return {}
    return {seq: [MeasureMatch(mid, f"{item.description} (introduction)", "introduction", "only_one_left")]}


# 'Make a motion we close.' (2016-07-05 p.17), 'I make a motion that we close tonight's session.' (2018-03-20 p.87), 'There's no
# further business this evening.' (2025-11-05 p.60); not 'close the public hearing'
_MOVES_TO_CLOSE = re.compile(r"(?i)\b(?:motion|moves?|need)\b[^.?!]{0,40}\bclose\b(?!\s+(?:the\s+|this\s+)?(?:public|hearing))"
                             r"|\b(?:close|adjourn)\s+(?:the|this|tonight'?s)\s+(?:regular\s+)?(?:portion\s+of\s+the\s+)?(?:meeting|session)\b"
                             r"|\bno\s+(?:further|other)\s+business\b")
_MEETING_ENDED = re.compile(r"(?i)\bmeeting\s+(?:was\s+)?(?:adjourned|concluded|closed)\b|\bend\s+of\s+recording\b|\bproceedings?\s+concluded\b")


def the_meeting_closed(read: list[tuple[RollCall, list[MeasureMatch]]]) -> dict[int, list[MeasureMatch]]:
    """The unnamed vote that ends the meeting: a motion 'to close' that no other vote follows before the recording's
    end ('Anybody else want to address the Board of Commissioners this evening? Seeing none. -- Move that we close.',
    2017-08-01 p.20, the last words of the night), or the last vote, where the transcript prints 'Meeting adjourned at
    8:11 p.m.' in its last answer (2013-02-19 p.30)."""
    out: dict[int, list[MeasureMatch]] = {}
    for k, (rc, found) in enumerate(read):
        if len(found) != 1 or not found[0].measure_id.startswith("UNIDENTIFIED"):
            continue
        # (a workshop's transcript can be bound after the public meeting's, 2019-09-03 p.45)
        if k + 1 < len(read) and not _MEETING_ENDED.search(read[k + 1][0].window[:200]):
            continue
        said = " ".join(e.full or e.raw for e in rc.entries[-1:])
        if _MOVES_TO_CLOSE.search(rc.window[-900:]) or _MEETING_ENDED.search(said):
            out[rc.seq] = [MeasureMatch("ADJOURN", "Motion to close the meeting", "approval", "procedural")]
    return out


# Resolutions passed at nearly every meeting in the same words ('WHEREAS, raffle applications have been received ... the
# aforementioned licenses are approved'): read without the number, nothing but its kind tells such a one from the night's others
_KINDS = tuple((name, re.compile(rx, re.I)) for name, rx in (
    ("raffle licences", r"\braffles?\b"),
    ("recreation refunds", r"\brefund.{0,80}\brecreation"),
    # (within the year's budget, N.J.S.A. 40A:4-58, or of last year's reserves, 40A:4-59: the agendas print either as 'Budget Transfer')
    ("transfers", r"40A:?\s*4\s*-\s*5[89]|budget\s+transfers?|transfers?\s+(?:of\s+)?appropriations?|appropriation\s+reserves?"
                  r"|appropriations?\s+of\s+reserves?"),
    ("water refunds", r"\brefund.{0,80}(?:water|utility)\s*(?:and\s+sewer\s+)?charges?"),
    ("tax refunds", r"\brefund.{0,80}(?:propert(?:y|ies)\s+tax|tax\s+(?:charges|payments|court)|\btaxes)"),
    ("tree permits", r"tree\s+(?:removal\s+)?permit"),
    ("holidays", r"paid\s+holidays|holiday\s+schedule"),
    ("vehicle sales", r"abandoned\s+vehicles?|auction\s+of\s+vehicles?|vehicles?\s+auction"),
    ("honorees", r"\bsalute\s+and\s+congratulate")))


def _kind(text: str) -> str | None:
    words = _spaces(text)
    return next((name for name, rx in _KINDS if rx.search(words)), None)


def _figures_said(text: str) -> set[str]:
    """Dollar figures of $100 or more as a transcript prints them, with the sign or without ('for total of 57, 000',
    'to a total amount of $1.5 million', '$151,e600'), in the form _amounts gives them."""
    out = _amounts(re.sub(r",\s?e?(?=\d{3}\b)", ",", text))
    for whole, cents in re.findall(r"(?<![\d.,-])(\d{1,3}(?:,\s?\d{3})+)(?:\.(\d{2}))?(?![\d-])", text):
        n = re.sub(r"\D", "", whole)
        out.add(n if not cents or cents == "00" else f"{n}.{cents}")
    return out | {str(round(float(m) * 1_000_000)) for m in re.findall(r"\$\s?(\d+(?:\.\d+)?)\s+million", text)}


def _form_figures(text: str) -> set[str]:
    """Every amount of $100 or more in a signed form's own words, with those of a list's columns, which print no dollar sign
    ('25 Florence Street ... 120.00/2023', No. 13-23)."""
    start = _FORM_BODY_START.search(text)
    if not start:
        return set()
    end = _FORM_BODY_END.search(text, start.end())
    body = text[start.start(): end.start() if end else len(text)]
    columns = re.findall(r"(?<![\d.,$-])(\d{1,3}(?:,\d{3})+|\d{3,6})\.(\d{2})(?!\d)", body)
    return _figures_said(body) | {n.replace(",", "") + ("" if cents == "00" else f".{cents}") for n, cents in columns}


def the_resolutions_left(read: list[tuple[RollCall, list[MeasureMatch]]], agenda: list[AgendaItem],
                         texts: MeasureTexts | None, done: frozenset[str]) -> dict[int, list[MeasureMatch]]:
    """A standard resolution read without its number (_KINDS), when it is the one such reading of the sitting not yet tied
    to a resolution and one resolution of its kind has no vote: the raffle licences of 2018-10-16 (p.62), 'I move the
    resolution', are No. 234-18. Of 488 readings whose number is known some other way, 486 are the one resolution of their
    kind that night; the other two are a single vote on two resolutions, and a number another member said in passing
    (2012-08-07 p.16). Several of a kind are told apart by their totals (three transfers of 2009 reserves on 2010-03-16,
    'for total of 57, 000' being No. 81-10, $57,000.00). The last one left must share an amount with the reading, where both
    give any: a list of refunds is read out item by item, without its total.
    A parade's honorees, each with a resolution of their own, are read and voted on together ('I so proudly move this
    resolution', 2019-02-05 p.25: Nos. 40-19 to 44-19)."""
    forms = texts.text if texts else {}
    lines = {a.measure_id: a.description for a in reversed(agenda) if a.item_type == "resolution"}
    taken = {mm.measure_id for _, found in read for mm in found} | done
    free: dict[str, dict[str, tuple[set[str], set[str]]]] = {}     # kind -> resolution -> its totals, all its amounts
    for mid in sorted({*lines, *(m for m in forms if m.startswith("RES "))} - taken,
                      key=lambda m: (int(re.search(r"\d+", m).group()), m)):
        line, form = lines.get(mid, ""), forms.get(mid, "")
        if not _PUT_OFF_ON_AGENDA.match(line) and (kind := _kind(line or _form_body(form)[:1500])):
            listed, printed = _figures_said(line), _form_figures(form)
            free.setdefault(kind, {})[mid] = ({max(x, key=float) for x in (listed, printed) if x}, listed | printed)
    unread: dict[str, dict[int, set[str]]] = {}
    for rc, found in read:
        turn = _motion_turn(rc.window)
        if (len(found) == 1 and found[0].measure_id.startswith("UNIDENTIFIED") and re.search(r"resol", turn, re.I)
                and (kind := _kind(turn))):
            unread.setdefault(kind, {})[rc.seq] = _figures_said(turn)
    out: dict[int, list[str]] = {}
    for kind, calls in unread.items():
        left = dict(free.get(kind, {}))
        if kind == "honorees":
            if len(calls) == 1 and left:
                out[next(iter(calls))] = list(left)
            continue
        while True:                    # a reading that carries the total of one resolution left, and of no other
            sure = {seq: fits[0] for seq, said in calls.items()
                    if len(fits := [m for m, (totals, _) in left.items() if totals & said]) == 1}
            sure = {seq: m for seq, m in sure.items() if list(sure.values()).count(m) == 1}
            if not sure:
                break
            for seq, m in sure.items():
                out[seq] = [m]
                del calls[seq], left[m]
        if len(calls) == 1 and len(left) == 1:
            (seq, said), = calls.items()
            (mid, (_, amounts)), = left.items()
            if not (said and amounts) or said & amounts:
                out[seq] = [mid]
    return {seq: [MeasureMatch(m, lines.get(m) or _resolution_title(forms.get(m, m)), "adoption", "only_one_left") for m in ms]
            for seq, ms in out.items()}


def _build_transcript_sitting(
    source_file: str, pages: list[PageText], meeting_date: dt.date | None, agenda: list[AgendaItem],
    measure_texts: MeasureTexts | None = None, adopted_before: frozenset[str] = frozenset(),
    ordinance_ok: Callable[[str], bool] | None = None, ordinance_files: list[AgendaItem] | None = None,
) -> TranscriptLedger:
    """One sitting's votes. Where reading it leaves one ordinance for the one unnamed hearing and vote, or one resolution
    of a standard kind for the one unnamed reading of that kind, the sitting is read again with that settled."""
    items = [*agenda, *(ordinance_files or [])]
    settled = labels_for(source_file, parse_transcript_rollcalls(pages), items)

    def read() -> tuple[TranscriptLedger, list[tuple[RollCall, list[MeasureMatch]]]]:
        return _read_sitting(source_file, pages, meeting_date, agenda, measure_texts, adopted_before, ordinance_ok,
                             ordinance_files, settled)
    ledger, found = read()
    left = (the_meeting_closed(found) | the_ordinance_left(found, items) | the_introduction_left(found, items)
            | the_resolutions_left(found, agenda, measure_texts, adopted_before))
    if left:
        settled = {**left, **settled}
        ledger, _ = read()
    return ledger


def _read_sitting(
    source_file: str, pages: list[PageText], meeting_date: dt.date | None, agenda: list[AgendaItem],
    measure_texts: MeasureTexts | None, adopted_before: frozenset[str], ordinance_ok: Callable[[str], bool] | None,
    ordinance_files: list[AgendaItem] | None, settled: Mapping[int, list[MeasureMatch]],
) -> tuple[TranscriptLedger, list[tuple[RollCall, list[MeasureMatch]]]]:
    """A sitting's votes, and each roll call with the measures found for it. ``settled``: roll calls whose measure is
    known already (labels_for, the_ordinance_left, the_introduction_left, the_resolutions_left)."""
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
    found: list[tuple[RollCall, list[MeasureMatch]]] = []
    used: set[str] = {m for m in adopted_before if m.startswith("RES ")}   # ordinances are voted on twice
    number_reused = frozenset(a.measure_id for a in agenda if a.item_type == "resolution" and a.measure_id in used)
    claimed = {mm.measure_id for ms in settled.values() for mm in ms}      # settled for one roll call, not another's
    used |= {m for m in claimed if m.startswith("RES ")}
    last_ord: str | None = None
    closed_ord: str | None = None
    closed_together: tuple[str, ...] = ()     # ordinances whose hearing the last roll call closed together
    heard_closed: set[str] = set()            # ordinances whose hearing a roll call at this sitting has closed
    yy = f"{meeting_date.year % 100:02d}" if meeting_date else r"\d{2}"
    lines = {a.measure_id: a for a in agenda}
    spoken_at = {rc.seq: set(_numbers_moved(rc.window, yy, lines)) for rc in calls} if measure_texts else {}
    # a number said at a roll call claims it, unless what was read there is another resolution's text
    spoken_all = {r for rc in calls if rc.seq in spoken_at
                  for r in spoken_at[rc.seq] - _said_not_read(rc.window, spoken_at[rc.seq], measure_texts)}
    misnumbered = misnumbered_agenda(agenda, measure_texts)
    renumbered = renumbered_agenda(agenda, measure_texts, misnumbered)
    claims = text_claims(calls, agenda, measure_texts, yy, misnumbered)
    known_all = known | roster | roster_on(meeting_date)   # the Board's members that day, from the term records
    # Who the record shows away as the meeting goes on. Absent at the start (cover page, first attendance call):
    # until a later attendance call answers 'Here' (a member who joins by phone for a few votes, as on 2017-09-05,
    # is away again afterwards). Said later to be absent or gone: until the member's next recorded vote.
    closes_at = _hearings_closed_by_number(calls, agenda, ordinance_ok)
    introduced = {a.measure_id.split()[-1] for a in agenda if a.item_type == "ordinance_intro"} - {
        a.measure_id.split()[-1] for a in agenda if a.item_type == "ordinance_adopt"}
    away_start = set(absent_at_start)
    absent_now: set[str] = set()
    stepped_out_at: dict[str, int] = {}    # said to have stepped out (page), not heard voting since
    last_vote: tuple[RollCall, list[MeasureMatch], int, int] | None = None   # roll call, measures, where its rows start
    for rc in calls:
        for who in presence_events(rc.window, meeting_date, known_all):
            absent_now.add(who)
            roster.add(who)
        if rc.attendance:
            # a later attendance call (after a conference or executive session): answers update who is present
            for e in rc.entries:
                if e.value == VoteValue.ABSENT or (not _PRESENT_REPLY.match(e.raw)
                                                   and re.search(r"\babsent\b|excused", e.raw, re.I)):
                    absent_now.add(e.name)
                elif _PRESENT_REPLY.match(e.raw) or isinstance(e.value, VoteValue):
                    absent_now.discard(e.name)
                    away_start.discard(e.name)
            continue
        for e in rc.entries:
            if isinstance(e.value, VoteValue) and e.value != VoteValue.ABSENT:
                absent_now.discard(e.name)      # voting: back in the room
                stepped_out_at.pop(e.name, None)
        if last_vote is not None and _is_revote(rc.window):
            # The Board takes the roll call again ('MAYOR SCARPELLI: Revote. ... Madam Clerk -- call the roll
            # again.', 2017-06-20 p.45, after counsel's 'If you'd like to rescind your vote ... and redo the vote'):
            # the measure is the one just voted on, and the first answers no longer stand. They are kept, word for
            # word, as exceptions.
            first_rc, matches, v0, e0 = last_vote
            said = {e.name: e.raw for e in first_rc.entries}
            replaced = [Exception_(r.page_number, r.measure_id, r.commissioner,
                                   f"{r.vote.value}: {said.get(r.commissioner, '(not called)')}", "superseded_by_revote")
                        for r in votes[v0:]]
            # (a member's partial exception on the first roll call is in the quoted answer already)
            voted = {(r.measure_id, r.commissioner) for r in votes[v0:]}
            replaced += [Exception_(x.page_number, x.measure_id, x.commissioner, x.raw_text, "superseded_by_revote")
                         for x in excs[e0:] if (x.measure_id, x.commissioner) not in voted]
            del votes[v0:], excs[e0:]
            excs.extend(replaced)
        else:
            def identify(without: frozenset[str] = frozenset()) -> list[MeasureMatch]:
                """The roll call's measures, leaving out ordinances that cannot be on the floor at this point."""
                def allowed(items: list[AgendaItem] | None) -> list[AgendaItem]:
                    return [a for a in items or () if a.measure_id.removeprefix("ORD ") not in without]
                ok = ordinance_ok if not without else (
                    lambda n: n not in without and (ordinance_ok is None or ordinance_ok(n)))
                return identify_measures(
                    rc, allowed(agenda), used, meeting_date, last_ord if last_ord not in without else None,
                    closed_ord if closed_ord not in without else None, measure_texts,
                    spoken_all - spoken_at.get(rc.seq, set()), ok, number_reused,
                    frozenset(m for q, m in claims.items() if q != rc.seq) - {claims.get(rc.seq)},
                    allowed(ordinance_files), closed_together, frozenset(heard_closed), misnumbered, renumbered,
                    frozenset(n for n, q in closes_at.items() if q != rc.seq), claims.get(rc.seq))

            if rc.seq in settled:
                matches = list(settled[rc.seq])
            else:
                matches = _in_order(rc, identify(), identify, closes_at, introduced)
                taken = frozenset(mm.measure_id.split()[-1] for mm in matches
                                  if mm.measure_id.startswith("ORD ") and mm.measure_id in claimed)
                if taken:
                    matches = _in_order(rc, identify(taken), lambda more: identify(more | taken), closes_at, introduced)
                matches = _rescind_motion(rc.window, matches)
            found.append((rc, matches))
            if matches[0].action == "superseded":      # a vote stopped before it was finished, and taken again later
                excs.extend(Exception_(e.page, matches[0].measure_id, e.name, f"{e.value.value}: {e.raw}", "superseded_by_revote")
                            for e in rc.entries if isinstance(e.value, VoteValue))
                continue
        last_vote = (rc, matches, len(votes), len(excs))
        for mm in matches:
            if mm.measure_id.startswith("ORD ") and mm.action == "introduction":
                introduced.add(mm.measure_id.split()[-1])
            hm = re.fullmatch(r"HEARING ORD (\d+[A-Z]?)", mm.measure_id)
            if hm and "to close" in mm.summary.lower():
                heard_closed.add(hm.group(1))
            elif hm and "to open" in mm.summary.lower():
                heard_closed.discard(hm.group(1))      # reopened
        heard = [re.fullmatch(r"HEARING ORD (\d+[A-Z]?)", mm.measure_id) for mm in matches]
        closed_together = (tuple(h.group(1) for h in heard if h) if len(matches) > 1 and all(heard)
                           and all("to close" in mm.summary.lower() for mm in matches) else ())
        for mm in matches:
            # 'Move the ordinance.' names the ordinance whose hearing (or amendment) was just voted on; once the
            # ordinance itself has been voted on, a later unnumbered motion is about something else
            om = re.match(r"(?:HEARING|AMEND|READING) ORD (\d+[A-Z]?)$", mm.measure_id)
            last_ord = om.group(1) if om else None
            closed_ord = last_ord if om and (mm.measure_id.startswith("AMEND")
                                             or "to close" in mm.summary.lower()) else None
            if mm.measure_id.startswith(("RES ", "ORD ")) and mm.action != "tabled":
                used.add(mm.measure_id)
            called = set()
            for e in rc.entries:
                called.add(e.name)
                if e.value is None:
                    excs.append(Exception_(e.page, mm.measure_id, e.name, e.raw, e.issue or "unrecognized_response",
                                           roll_call_seq=rc.seq))
                    continue
                votes.append(VoteRecord(source_file=source_file, page_number=e.page, meeting_date=meeting_date,
                                        measure_id=mm.measure_id, measure_summary=mm.summary, commissioner=e.name,
                                        vote=e.value, action=mm.action, roll_call_seq=rc.seq, measure_match=mm.how))
                if e.corrected:
                    # 'COMMISSIONER ROGERS: Aye.' 'THE CLERK: No?' 'COMMISSIONER ROGERS: No, no. All right. I'm
                    # mixed up guys, sorry.' (2019-02-19 p.40-41): the corrected answer is the vote; both are kept
                    excs.append(Exception_(e.page, mm.measure_id, e.name, f"{e.corrected.strip()} \u2026 {e.raw.strip()}",
                                           "vote_corrected"))
                # a vote given 'the same way' as another member's carries that member's exception too
                said = next((x.raw for x in rc.entries if x.name == e.same_as), e.raw) if e.same_as else e.raw
                if same_turn_correction(said) is not None:
                    # 'Aye. Oh, I'm sorry. I abstain.' (2020-12-01 p.23): a corrected answer, not part of the
                    # measure excepted
                    if not e.corrected:
                        excs.append(Exception_(e.page, mm.measure_id, e.name, e.raw.strip(), "vote_corrected"))
                elif e.value in (VoteValue.AYE, VoteValue.NAY) and e.part:
                    excs.append(Exception_(e.page, mm.measure_id, e.name, f"{e.raw.strip()} \u2026 {e.part}"[:600],
                                           "partial_abstention", roll_call_seq=rc.seq))
                elif e.value in (VoteValue.AYE, VoteValue.NAY) and _PARTIAL_ABSTAIN.search(said):
                    # 'Aye, with the exception of Item Number 25-00890, which I abstain on.' The vote on the
                    # measure stands; the abstention on part of it is kept, word for word, as an exception.
                    excs.append(Exception_(e.page, mm.measure_id, e.name, e.raw, "partial_abstention",
                                           roll_call_seq=rc.seq))
                elif e.value in (VoteValue.AYE, VoteValue.NAY) and (_PARTIAL_EXCEPT.search(said)
                                                                    or mixed_stated_votes(said)):
                    # 'With the exception of December 20th, aye.': the member excepted part of the measure
                    # without saying whether that part was an abstention or a no; 'Yes, on all but Purchase Order
                    # 1300. I vote no on that.' (2013-03-05 p.4) says so.
                    excs.append(Exception_(e.page, mm.measure_id, e.name, e.raw,
                                           "partial_nay" if e.value is VoteValue.AYE and _PART_NO.search(said) else "partial_exception",
                                           roll_call_seq=rc.seq))
            # Members not captured on this roll call: ABSENT only when the record shows them away at this point
            # (absent at attendance, or said to have left). Otherwise the record is silent -> exception, not a guess.
            for name in sorted(roster - called):
                if name in absent_now or name in away_start:
                    votes.append(VoteRecord(source_file=source_file, page_number=rc.page, meeting_date=meeting_date,
                                            measure_id=mm.measure_id, measure_summary=mm.summary, commissioner=name,
                                            vote=VoteValue.ABSENT, action=mm.action, roll_call_seq=rc.seq,
                                            measure_match=mm.how))
                elif name in stepped_out_at:
                    # not called after stepping out: the record does not say whether the member was back
                    # ('the resolutions I missed', Scarpelli on 2025-07-01 p.129)
                    excs.append(Exception_(rc.page, mm.measure_id, name, f"{_STEPPED_OUT_FLAG}said to have stepped "
                                           f"out on p.{stepped_out_at[name]} and not heard voting since", "not_recorded",
                                           roll_call_seq=rc.seq))
                else:
                    excs.append(Exception_(rc.page, mm.measure_id, name,
                                           "Member present at roll call but no response captured for this vote",
                                           "not_recorded", roll_call_seq=rc.seq))
        # leaving after this vote: 'MAYOR PETRACCO: Aye. I am going to be leaving the meeting at this point'; or
        # gone, as another member said in answer to the call: 'Commissioner Tucci has left tonight's meeting.'
        for e in rc.entries:
            if _SELF_LEAVING.search(e.raw) or (e.issue == "stepped_out" and _LEFT_MEETING.search(e.raw)):
                absent_now.add(e.name)
            elif e.issue == "stepped_out":
                stepped_out_at[e.name] = e.page
    return TranscriptLedger(votes, excs, roster), found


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


# What the table prints between two items when an agenda gives one number to both.
_SECOND_ITEM = re.compile(r" \[the agenda gives this number to a second item(?:, on p\.(\d+))?:\] ")


def _both_items(items: list[AgendaItem]) -> list[AgendaItem]:
    """One entry per number. The clerk now and then gave one number to two resolutions: the October 21, 2014 agenda
    prints No. 256-14 for 'Agreement between Township of Nutley & Contractor/ Collection Removal & Disposal of Solid
    Waste' and again for 'Authorize Advertisement of Sealed Bids/2014-2015 Acceptance of Recycling Vegetative Waste'.
    Both descriptions are kept, in the agenda's order; a number printed twice for the same thing is one item."""
    kept: dict[tuple[str, str], AgendaItem] = {}
    for a in items:
        key = (a.measure_id, a.item_type)
        first = kept.get(key)
        if first is not None and a.item_type == "resolution":
            w1, w2 = _tokens(first.description), _tokens(a.description)
            if w1 and w2 and len(w1 & w2) < 2:
                page = f", on p.{a.page_number}" if a.page_number != first.page_number else ""
                a = AgendaItem(a.measure_id, a.item_type, a.sponsor, f"{first.description} [the agenda gives this "
                               f"number to a second item{page}:] {a.description}", first.page_number)
        kept[key] = a
    return list(kept.values())


def store_agenda(conn: sqlite3.Connection, source_file: str, meeting_date: dt.date | None, items: list[AgendaItem]) -> None:
    items = _both_items(agenda_year_typos(items, meeting_date))
    conn.execute("DELETE FROM agenda_items WHERE source_file = ?", (source_file,))
    conn.executemany(
        "INSERT OR REPLACE INTO agenda_items VALUES (?,?,?,?,?,?,?)",
        [(source_file, a.page_number, _iso(meeting_date), a.measure_id, a.item_type, a.sponsor, a.description)
         for a in items],
    )


def bound_agenda(pages: list[PageText], meeting_date: dt.date | None) -> list[AgendaItem]:
    """The items of the final agenda filed with a meeting's minutes (October 2014 to March 2016), [] if none is.

    It lists what was added after the agenda was posted online: 'No. 268-15/Establish Guidelines for Recording of Board
    Meetings by Private Citizens' (2015-09-15_minutes_Minutes_f09438.pdf p.51) is on no posted agenda. It is the page
    headed AGENDA ('AGEEN DDA', 'AGE DA' in a scan) that prints the meeting's own date, and the pages after it down to
    the ADJOURNMENT heading."""
    if not meeting_date:
        return []
    day = re.compile(rf"(?i)\b{meeting_date:%B}\s+{meeting_date.day}\s*,\s*{meeting_date.year}\b")
    for i, page in enumerate(pages):
        head = re.sub(r"[^A-Za-z]", "", page.text[:60]).upper()
        if not (head.startswith("AGE") and re.search(r"(?i)\bROLL\s+CALL\b", page.text)
                and re.search(r"(?i)\bopen\s+public\s+meeting", page.text) and day.search(page.text[:900])):
            continue
        for n, last in enumerate(pages[i:i + 6], 1):
            if re.search(r"(?im)^\W*ADJOURNMENT\b", last.text):
                return agenda_year_typos(parse_agenda(pages[i:i + n]), meeting_date)
    return []


def store_bound_agenda(conn: sqlite3.Connection, source_file: str, meeting_date: dt.date | None, pages: list[PageText]) -> int:
    """Store the items of the final agenda filed with the minutes (bound_agenda) that the day's posted agendas lack, or
    print with another subject: No. 332-15 was posted for 2015-11-23 as the Advanced Mechanical change order; the final
    agenda has 'Authorize Corrective Action Plan for Audit Year 2014', which is what was signed under that number (the
    change order was passed on 2015-12-15 as No. 376-15). The posted agendas must be stored first."""
    conn.execute("DELETE FROM agenda_items WHERE source_file = ?", (source_file,))
    final = bound_agenda(pages, meeting_date)
    if not final:
        return 0
    posted = {(a.measure_id, a.item_type): _tokens(a.description) for a in load_agenda(conn, meeting_date)}

    def new(a: AgendaItem) -> bool:
        was, now = posted.get((a.measure_id, a.item_type)), _tokens(a.description)
        return was is None or bool(was and now) and len(was & now) < 0.3 * min(len(was), len(now))
    rows = [a for a in final if new(a)]
    store_agenda(conn, source_file, meeting_date, rows)
    return len(rows)


def load_agenda(conn: sqlite3.Connection, meeting_date: dt.date | None) -> list[AgendaItem]:
    """The day's agenda items: the posted agendas', and those only the final agenda filed with the minutes has
    (store_bound_agenda), whose line stands where the two print a number with different subjects."""
    if not meeting_date:
        return []
    rows = conn.execute(
        "SELECT a.measure_id, a.item_type, a.sponsor, a.description, a.page_number, COALESCE(f.document_type, '') = 'minutes' "
        "FROM agenda_items a LEFT JOIN processed_files f ON f.source_file = a.source_file "
        "WHERE a.meeting_date = ? ORDER BY a.rowid", (meeting_date.isoformat(),)).fetchall()
    final = {(r[0], r[1]) for r in rows if r[5]}
    out = []
    for mid, kind, sponsor, description, page, bound in rows:
        if (mid, kind) in final and not bound:
            continue
        *_, description = _SECOND_ITEM.split(description) if (two := _SECOND_ITEM.search(description)) else (description,)
        out.append(AgendaItem(mid, kind, sponsor or "", description, int(two.group(1)) if two and two.group(1) else page))
    return out


def printed_first(conn: sqlite3.Connection, meeting_date: dt.date) -> dict[str, str]:
    """The first of the two items, for each number an agenda of that day gives to two (load_agenda has the second)."""
    return {r[0]: _SECOND_ITEM.split(r[1])[0] for r in conn.execute(
        "SELECT measure_id, description FROM agenda_items WHERE meeting_date = ? AND item_type = 'resolution'",
        (meeting_date.isoformat(),)) if _SECOND_ITEM.search(r[1])}


def _known_meeting(conn: sqlite3.Connection, day: dt.date) -> bool:
    """True if `day` is a scheduled BoC meeting (portal/archive listing), a day a listing names as its continuation
    ('Tuesday, March 7 Continued to Monday, March 13'), or the date of an ingested file."""
    iso = day.isoformat()
    has_meetings = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meetings'").fetchone()
    if has_meetings and conn.execute("SELECT 1 FROM meetings WHERE meeting_date = ? LIMIT 1", (iso,)).fetchone():
        return True
    if has_meetings:
        for (title,) in conn.execute("SELECT title FROM meetings WHERE meeting_date >= ? AND meeting_date < ? AND "
                                     "title LIKE '%ontinu%'", ((day - dt.timedelta(days=60)).isoformat(), iso)):
            m = re.search(r"(?i)\bcontinu\w*\b(?!\s+from\b)", title or "")
            if m and re.search(rf"(?i)\b{day:%B}\s+{day.day}\b", title[m.end():]):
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
    conn.execute("DELETE FROM spoken_votes WHERE source_file = ?", (source_file,))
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
            # The signed form's mark stands; a member whose column it left blank or unreadable (2024-06-18
            # RES 164-24 marks only Tucci, absent) keeps the answer the transcript records. The answer itself is
            # kept beside the form's row, with its page.
            if cv:
                conn.execute("INSERT OR REPLACE INTO spoken_votes (source_file, page_number, meeting_date, measure_id, "
                             "roll_call_seq, commissioner, vote, action, vote_basis) VALUES (?,?,?,?,?,?,?,?,?)",
                             (source_file, v.page_number, day, v.measure_id, v.roll_call_seq, v.commissioner, v.vote.value,
                              v.action, v.vote_basis or "transcript"))
                continue
        conn.execute(
            "INSERT OR REPLACE INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary,"
            " commissioner, vote, action, roll_call_seq, measure_match, vote_basis) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (source_file, v.page_number, _iso(v.meeting_date or meeting_date), v.measure_id, v.measure_summary,
             v.commissioner, v.vote.value, v.action, v.roll_call_seq, v.measure_match, v.vote_basis or "transcript"))
        n += 1
    for e in ledger.exceptions:
        day = _iso(e.meeting_date or meeting_date)
        mid = alias.get((day or "", e.measure_id or ""), e.measure_id)
        if mid == "EXEC SESSION" and e.roll_call_seq is not None:
            # paired with one of the day's signed closed-session resolutions, as its votes are (2020-01-02: two
            # closed sessions, Resolutions 5-20 and 6-20; the form records the members the transcript missed)
            mid = seq_alias.get((day or "", e.roll_call_seq), mid)
        raw, reason = e.raw_text, e.reason
        cv = certified.get((day or "", mid or "", e.commissioner or "")) if reason == "not_recorded" else None
        if cv:
            # The signed form records this member's vote, so the transcript's silence is no gap. A member the
            # transcript shows out of the room, recorded on the form as voting, is a disagreement between the two.
            if not raw.startswith(_STEPPED_OUT_FLAG) or cv == VoteValue.ABSENT.value:
                continue
            raw, reason = f"transcript=not called ({raw[len(_STEPPED_OUT_FLAG):]}) certified={cv}", "source_conflict"
        conn.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id, commissioner,"
                     " raw_text, reason, basis) VALUES (?,?,?,?,?,?,?, 'minutes')",
                     (source_file, e.page_number, day, mid, e.commissioner, raw, reason))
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
    # (the scan clips a page's left edge: '\notion to adopt on second and final reading by ...', 2012-05-01 p.6)
    r"(?:(?:on\s+)?(?:a\s+)?(?:m|(?<![A-Za-z]))otion(?P<what>\s+to\s+[^.]{2,160}?)?\s*(?:was\s+made\s+)?by"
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
TYPED_RES_NUMBER = _TM_RES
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
# 'ROLL CALL:'; 'Evelyn Rosario, Municipal Clerk called the roll:' (a continued meeting, 2010-06-01 minutes p.6)
_TM_ROLL_HEADER = re.compile(r"(?im)^\s*ROLL\s+CALL\s*:|\bcalled\s+the\s+roll\s*:")
# 'Meeting continued to Tuesday, February 9, 2010 ... A continued meeting was held on Tuesday, February 9, 2010':
# what follows happened on that day.
# Also 'Continued Meeting of Tuesday, July 15, 2008 held on Wednesday, July 16 2008' and 'A continued meeting
# of January 26, 2010 was held on Friday, January 29, 2010' (the second date is the sitting); a bare
# 'continued meeting of <date>' names the original meeting and is not a sitting, nor is 'will be held on'.
# 'A continued meeting of the Board of Commissioners was held on Friday, June 4, 2010' (2010-06-01 minutes p.6)
# A heading that names the sitting before the meeting it continues: 'Meeting Minutes September 10, 2012, 9:00 AM,
# continued meeting of September 4, 2012' (2012-09-04 minutes p.24).
_TM_CONTINUED_HEAD = re.compile(r"(?i)meeting\s+minutes\s+(?:[A-Z][a-z]+day,?\s+)?([A-Z][a-z]+\s+\d{1,2},?\s+\d{4})"
                                r"[\s,]+(?:(?:at\s+)?\d{1,2}:\d{2}\s*[ap]\.?\s*m\.?[\s,]*)?(?:&\s*)?"
                                r"(?:continued|reconvened|adjourned)\s+meeting\s+of\b")
_TM_CONTINUED = re.compile(r"(?i)(?:continued|reconvened|adjourned)\s+meeting\s+"
                           r"(?:of\s+(?:[A-Z][a-z]+day,?\s+)?[A-Z][a-z]+\s+\d{1,2},?\s+\d{4}\s+)?"
                           r"(?:of\s+the\s+(?:township\s+of\s+nutley\s+)?board\s+of\s+commissioners\s+)?"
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


# A second layout of the filed form, read from its text layer with the labels after their entries: 'Board of
# Commissioners TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by Commissioner Thomas J. Evans Date February 7,
# 2012 Commissioner Joseph P. Scarpelli 28-12 Seconded by No.' (2012-02-07 p.205); and the pages that open another
# document ('Ordinance No. 3191 Introduced by Commissioner Petracco Introduced on January 17, 2012', p.190; the
# newspaper's 'NOTICE IS HEREBY GIVEN, that the following Ordinance was approved'). Neither belongs to the form before.
_FORM_HEADING = re.compile(r"(?i)\bBOARD\s+OF\s+COMMISSIONERS[^A-Za-z]{1,40}TOWNSHIP\s+OF\s+NUTLEY[\s\S]{0,40}?\bRESOLUTION\b")
_OTHER_HEADING = re.compile(r"(?i)\bOrdinance\s+No\W{0,3}\s*\d{4}|\bNOTICE\s+IS\s+HEREBY\s+GIVEN\b"
                            r"|\bMeeting\s+Minutes\b|\bPUBLIC\s+MEETING\s+\d"
                            # papers filed behind a form that are not part of it: the State's budget sheets
                            # (2011-05-03 p.65), the bill list (2013-07-02 p.56), the departments' monthly reports
                            r"|\bMUNICIPAL\s+DATA\s+SHEET\b|\bNUTLEY\b[^A-Za-z]{0,60}\bBILL\s+LIST\b"
                            r"|\bMonthly\s+Progress\s+Reports?\b|\bDEPARTMENT\s+(?:OF\s+[A-Z &]{4,40}\s+)?\w{4,7}\s+QUARTER\s+REPORT\b")
# The State's budget form gives the number in its heading: 'Introduced by Commissioner Thomas J. Evans Seconded by
# Commissioner Mauro G. Tucci Roll Call: ... RESOLUTION NO. 112-11 ... MUNICIPAL BUDGET NOTICE' (2011-05-03 p.62;
# 'RESOLUTION ti 138-11', 2011-06-07 p.128).
_NUMBERED_HEADING = re.compile(r"(?i)\bRESOLUTION\s+(?:N[o0]|ti|#)\W{0,3}\s*(\d{1,3}[A-H]?)\s*-\s*(\d\d)\b")


# The form's heading and its 'Seconded by:' label with letters lost to the scan: 'TOWN H1P OF N TL Y EW JER EY Resolution
# lnrroduced by: ... econded by: Mayor Alphonse Petracco o. 6-15' (2015-01-06 p.30), 'traduced by: ... 0econded by:'
# (2013-02-19 p.79). Eight such forms had been read as pages of the form before them.
_GARBLED_FORM = re.compile(r"(?i)\b(?:BOARD\s+OF\s+COMMISSIONERS|TOWNSHIP\s+OF\s+NUTLEY)\b[\s\S]{0,120}?\bRESOLUTION\b"
                           r"[\s\S]{0,260}?conded\s+[bh]y\s*[:;.]")


def filed_page_kind(p: PageText) -> str:
    """What a page among the filed papers starts: a resolution's form ('form'), another document ('other': an
    ordinance, a legal notice, the bill list, the State's budget sheets), or nothing ('': it continues the page
    before it)."""
    top = p.text[:300]
    if _OTHER_HEADING.search(top[:160]):
        return "other"
    if _is_attachment_page(p) or is_form_start(p.text) and (_FORM_HEADING.search(top) or _NUMBERED_HEADING.search(top)):
        return "form"
    if _GARBLED_FORM.search(p.text[:450]):
        return "form"
    return ""


def _number_above_label(text: str, yys: set[str]) -> tuple[str | None, bool]:
    """The number of a form whose text gives it before the label ('... 28-12 Seconded by No.') or in its heading
    ('RESOLUTION NO. 112-11'), and whether it was read cleanly."""
    head = text[:900]
    titled = _NUMBERED_HEADING.search(head[:300])
    if titled and titled.group(2) in yys:
        return res_id(titled.group(1), titled.group(2)), True
    sec = re.search(r"(?i)seconded\s*by", head)
    if not sec or not (_FORM_HEADING.search(head[:300]) or is_form_start(text)):
        return None, False
    found = [m for m in _FORM_NUMBER.finditer(head, 0, sec.start()) if _ocr_digits(m.group("yy")) in yys]
    if not found:
        return None, False
    m = found[-1]
    # 'Mauro G. Tucci I 0-12' is 10-12 (2012-01-17 p.118): a mark just before the digits may be one of them
    clean = re.fullmatch(r"[1-9]\d{0,2}[A-H]?-\d\d", m.group(0)) and not re.search(r"\s[Il|1]\s$", head[:m.start()])
    return res_id(_ocr_digits(m.group("num")), _ocr_digits(m.group("yy"))), bool(clean)


def certified_attachment_start(pages: list[PageText]) -> int | None:
    """Index of the first page of certified resolutions/ordinances filed after the minutes text; 0 for a packet
    posted as minutes that is nothing but forms (the reorganization of 2024-05-21, whose first form, the Mayor's
    appointment by Resolution 116-24, had been passed over)."""
    for i, p in enumerate(pages):
        if _is_attachment_page(p):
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
    for cm in sorted([*_TM_CONTINUED.finditer(text), *_TM_CONTINUED_HEAD.finditer(text)], key=lambda x: x.start()):
        # 'Meeting Minutes Tuesday, January 3, 2012 at 7:00 P.M. AND Continued Meeting Held on Friday, January 6,
        # 2012': the heading names both sittings the minutes cover; the later one starts where the body says so
        # ('Continued Meeting Friday, January 6 2012 at 9:00 A.M.', p.5).
        if re.search(r"(?i)\band\s*$", text[max(0, cm.start() - 12):cm.start()]):
            continue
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
