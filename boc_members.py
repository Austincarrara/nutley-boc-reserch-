"""Who sat on the Nutley Board of Commissioners, and when (from the records themselves).

The vote ledger names members by surname as the records do ('SCARPELLI', 'KELLY'). Two different
people share the surname SCARPELLI: Peter C. Scarpelli (to May 20, 2008) and Joseph P. Scarpelli
(from May 20, 2008). Every period below cites the page that shows it; ``tests/test_members.py``
checks each quote against the stored page text.

Used to read the certified Record of Vote grids (a column whose header OCR is garbled is the one
member of the sitting Board not otherwise read) and to answer questions about membership.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Evidence:
    source_file: str
    page_number: int
    quote: str


@dataclass(frozen=True)
class Term:
    key: str                      # surname as used in the votes table
    person: str
    start: dt.date | None         # first day on the Board in this record set (None: before the records)
    end: dt.date | None           # first day no longer on the Board (None: still serving)
    evidence: tuple[Evidence, ...] = field(default_factory=tuple)

    def serving(self, day: dt.date) -> bool:
        return (self.start is None or self.start <= day) and (self.end is None or day < self.end)


_REORG_2008 = Evidence(
    "2008-05-20_minutes_Minutes_19e5f3.pdf", 3,
    "administered the oaths of office to each newly elected member of the Governing Body. "
    "Commissioner Joseph P. Scarpelli Commissioner Alphonse Petracco Commissioner Thomas J. Evans")
_ROLL_2008 = Evidence(
    "2008-05-20_minutes_Minutes_19e5f3.pdf", 1,
    "Commissioner Carmen A. Orechio - Absent Commissioner Peter C. Scarpelli - Present")
_FAREWELL_2008 = Evidence(
    "2008-05-20_minutes_Minutes_19e5f3.pdf", 1,
    "those who have so faithfully served this office, Commissioner Orechio and Commissioner Scarpelli")
_RESIGN_2012 = Evidence(
    "2012-01-17_minutes_Minutes_5f3800.pdf", 90, "Resigned Effective Noon January 31 2012")
_ROLL_2012 = Evidence(
    "2012-05-15_agenda_Agenda_2d7713.pdf", 1,
    "ROLL CALL: Commissioner Rogers Commissioner Tucci Commissioner Evans Commissioner Scarpelli Mayor Petracco")
_ROLL_2020_05_05 = Evidence(
    "2020-05-05_agenda_Agenda_98c95d.pdf", 1,
    "ROLL CALL: Commissioner Steven L. Rogers Commissioner Mauro G. Tucci Commissioner Thomas J. Evans "
    "Commissioner Alphonse Petracco Mayor Joseph P. Scarpelli")
_OUTGOING_2020 = Evidence(
    "2020-05-19_minutes_Minutes_a83fed.pdf", 45, "To outgoing Commissioner Rogers")
_KELLY_2020 = Evidence(
    "2020-05-19_minutes_Minutes_a83fed.pdf", 2, "JOHN V. KELLY, III, COMMISSIONER")
# The Board as it sat before the May 20, 2008 reorganization (the earliest online agenda, and the roll call
# taken that day before the new Board was sworn in).
_JAN_2008 = Evidence(
    "2008-01-02_agenda_Agenda_3b70fc.pdf", 1,
    "ROLL CALL: Commissioner Evans Commissioner Tucci Commissioner Orechio Commissioner Scarpelli Mayor Cocchiola")
_ROLL_OUT_2008 = Evidence(
    "2008-05-20_minutes_Minutes_19e5f3.pdf", 1,
    "ROLL CALL: Commissioner Thomas J. Evans - Present Commissioner Mauro G.Tucci - Present Commissioner "
    "Carmen A. Orechio - Absent Commissioner Peter C. Scarpelli - Present Mayor Joanne Cocchiola Cocchiola - Present")
_OATH_2008B = Evidence(
    "2008-05-20_minutes_Minutes_19e5f3.pdf", 4, "Commissioner Mauro G. Tucci Commissioner Joanne Cocchiola BE IT RESOLVED")
_BOARD_2020 = Evidence(
    "2020-05-19_minutes_Minutes_a83fed.pdf", 2,
    "BOARD OF COMMISSIONERS: MAURO G. TUCCI, MAYOR JOSEPH P. SCARPELLI, COMMISSIONER ALPHONSE PETRACCO, "
    "COMMISSIONER THOMAS J. EVANS, COMMISSIONER JOHN V. KELLY, III, COMMISSIONER")
_FORM_2024 = Evidence(
    "2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf", 1,
    "Record of Vote Commissioner Commissioner Commissioner Commissioner Mayor John V. Kelly, III Thomas J. Evans "
    "Alphonse Petracco Mauro G. Tucci Joseph P. Scarpelli")

D = dt.date
TERMS: tuple[Term, ...] = (
    Term("ORECHIO", "Carmen A. Orechio", None, D(2008, 5, 20), (_JAN_2008, _ROLL_OUT_2008, _FAREWELL_2008)),
    Term("SCARPELLI", "Peter C. Scarpelli", None, D(2008, 5, 20), (_JAN_2008, _ROLL_OUT_2008, _FAREWELL_2008)),
    Term("COCCHIOLA", "Joanne Cocchiola", None, D(2012, 1, 31), (_JAN_2008, _ROLL_OUT_2008, _OATH_2008B, _RESIGN_2012)),
    Term("TUCCI", "Mauro G. Tucci", None, None, (_JAN_2008, _ROLL_OUT_2008, _OATH_2008B, _ROLL_2012, _BOARD_2020, _FORM_2024)),
    Term("EVANS", "Thomas J. Evans", None, None, (_JAN_2008, _ROLL_OUT_2008, _REORG_2008, _ROLL_2012, _BOARD_2020, _FORM_2024)),
    Term("SCARPELLI", "Joseph P. Scarpelli", D(2008, 5, 20), None, (_REORG_2008, _ROLL_2012, _BOARD_2020, _FORM_2024)),
    Term("PETRACCO", "Alphonse Petracco", D(2008, 5, 20), None, (_REORG_2008, _ROLL_2012, _BOARD_2020, _FORM_2024)),
    Term("ROGERS", "Steven L. Rogers", D(2012, 5, 15), D(2020, 5, 19), (_ROLL_2012, _ROLL_2020_05_05, _OUTGOING_2020)),
    Term("KELLY", "John V. Kelly, III", D(2020, 5, 19), None, (_KELLY_2020, _BOARD_2020, _FORM_2024)),
)


@dataclass(frozen=True)
class Statement:
    """Something said on the record about a member's service before the online records begin (2008).
    It is evidence that it was said, by whom and when; the records it refers to are not online."""
    key: str
    person: str
    said_on: dt.date
    speaker: str
    evidence: Evidence


_M08_FILE = "2008-05-20_minutes_Minutes_19e5f3.pdf"
HISTORY: tuple[Statement, ...] = (
    Statement("ORECHIO", "Carmen A. Orechio", D(2008, 5, 20), "Mayor Cocchiola", Evidence(
        _M08_FILE, 2, "Commissioner, former Mayor, Senator, and dean of our Board, Carmen Orechio with 40 years of service")),
    Statement("ORECHIO", "Carmen A. Orechio", D(2008, 5, 20), "Commissioner Tucci", Evidence(
        _M08_FILE, 3, "Commissioner Orechio has dedicated 40 years of his life to this Township probably more than "
                      "anyone, and that was 40 years of elected life")),
    Statement("SCARPELLI", "Peter C. Scarpelli", D(2008, 5, 20), "Mayor Cocchiola", Evidence(
        _M08_FILE, 2, "Commissioner and former Mayor Pete Scarpelli, with almost 25 years of service")),
    Statement("SCARPELLI", "Peter C. Scarpelli", D(2008, 5, 20), "Commissioner Tucci", Evidence(
        _M08_FILE, 3, "I thank you for your 25 years of service")),
    Statement("SCARPELLI", "Peter C. Scarpelli", D(2008, 5, 20), "Commissioner Peter C. Scarpelli", Evidence(
        _M08_FILE, 3, "sad about my colleague for 24 years who I sat together with for years")),
    Statement("COCCHIOLA", "Joanne Cocchiola", D(2008, 5, 20), "Mayor Cocchiola", Evidence(
        _M08_FILE, 2, "my introduction to being a member of this Board was really a wonderful experience for me when "
                      "he served as Mayor and I was a Commissioner")),
    Statement("TUCCI", "Mauro G. Tucci", D(2008, 5, 20), "Commissioner Tucci", Evidence(
        _M08_FILE, 3, "been both an honor and a privilege serving with you the past 8 years")),
)

ALL_KEYS: frozenset[str] = frozenset(t.key for t in TERMS)

@dataclass(frozen=True)
class Office:
    """A member holding an office: Mayor, or Director of a department (Walsh Act: the Board elects its Mayor
    from among its members and assigns each member a department at its organization meeting after the May
    election)."""
    office: str                   # 'Mayor' | 'Director of Public Affairs' | ...
    key: str
    person: str
    start: dt.date
    end: dt.date | None           # first day the next holder took office (None: holds it on the latest record)
    evidence: tuple[Evidence, ...]
    note: str = ""

    def holding(self, day: dt.date) -> bool:
        return self.start <= day and (self.end is None or day < self.end)


def _ev(src: str, page: int, quote: str) -> Evidence:
    return Evidence(src, page, quote)


_M08 = "2008-05-20_minutes_Minutes_19e5f3.pdf"
_M12 = "2012-05-15_minutes_Minutes_02b658.pdf"
_R16 = "2016-05-17_resolution_BOC_Resolutions_-_5-17-16_Re-Org_a4bf39.pdf"
_R20 = "2020-05-19_resolution_Resolutions_975d1e.pdf"
_R24 = "2024-05-21_minutes_BOC_Reorg_Resolutions_-_5-21-24_978b4f.pdf"

_EARLY_NOTE = ("first seen in the online record on this date; the office was held earlier, before the online "
               "records begin")
MAYORS: tuple[Office, ...] = (
    Office("Mayor", "COCCHIOLA", "Joanne Cocchiola", D(2008, 1, 2), D(2008, 5, 20), (_JAN_2008, _ROLL_OUT_2008),
           _EARLY_NOTE),
    Office("Mayor", "COCCHIOLA", "Joanne Cocchiola", D(2008, 5, 20), D(2012, 1, 31),
           (_ev(_M08, 4, "Joanne Cocchiola be appointed as Mayor of the Township of Nutley"), _RESIGN_2012)),
    Office("Mayor", "TUCCI", "Mauro G. Tucci", D(2012, 1, 31), D(2012, 5, 15),
           (_ev("2012-01-17_minutes_Minutes_5f3800.pdf", 13, "Mauro G. Tucci be and is hereby appointed Mayor of the "
                "Township of Nutley effective January 31, 2012 and through the remainder of"),),
           "appointed Jan 17, 2012 to fill the vacancy left by Mayor Cocchiola's resignation"),
    Office("Mayor", "PETRACCO", "Alphonse Petracco", D(2012, 5, 15), D(2016, 5, 17),
           (_ev(_M12, 21, "Alphonse Petracco be appointed as mayor of the township of Nutley"),)),
    Office("Mayor", "SCARPELLI", "Joseph P. Scarpelli", D(2016, 5, 17), D(2020, 5, 19),
           (_ev(_R16, 1, "Joseph P. Scarpelli be appointed as Mayor ofthe Township ofNutley"),)),
    Office("Mayor", "TUCCI", "Mauro G. Tucci", D(2020, 5, 19), D(2022, 5, 17),
           (_ev(_R20, 1, "Mauro G. Tucci be appointed as Mayor of the Township of Nutley, serving for two (2) years "
                "out of the four-(4) year term, from May 19, 2020 through May 17, 2022"),)),
    Office("Mayor", "SCARPELLI", "Joseph P. Scarpelli", D(2022, 5, 17), D(2024, 5, 21),
           (_ev("2022-05-17_resolution_BOC_Resolutions_-_5-17-22_a7f342.pdf", 1,
                "Joseph P. Scarpelli be appointed as Mayor of the Township of Nutley, serving for two (2) years out of "
                "the four-(4) year term, from May 17, 2022 through May 21, 2024"),)),
    Office("Mayor", "KELLY", "John V. Kelly, III", D(2024, 5, 21), None,
           (_ev(_R24, 1, "John V. Kelly, III be appointed as Mayor of the Township of Nutley"),)),
)

_DEPTS = ("Public Affairs", "Revenue and Finance", "Public Safety", "Public Works", "Parks and Public Property")
# (reorganization day, department, key, person, source, page, quote)
_DIRECTOR_ROWS = (
    (D(2008, 5, 20), "Public Works", "SCARPELLI", "Joseph P. Scarpelli", _M08, 4, "Joseph P. Scarpelli be appointed as Director of Public Works"),
    (D(2008, 5, 20), "Public Safety", "PETRACCO", "Alphonse Petracco", _M08, 4, "Alphonse Petracco be appointed as Director of Public Safety"),
    (D(2008, 5, 20), "Revenue and Finance", "EVANS", "Thomas J. Evans", _M08, 4, "Thomas J. Evans be appointed as Director of Revenue and Finance"),
    (D(2008, 5, 20), "Parks and Public Property", "TUCCI", "Mauro G. Tucci", _M08, 4, "Mauro G. Tucci be appointed as Director of Parks and Public Property"),
    (D(2008, 5, 20), "Public Affairs", "COCCHIOLA", "Joanne Cocchiola", _M08, 5, "Joanne Cocchiola be appointed as Director of Public Affairs"),
    (D(2012, 5, 15), "Parks and Public Property", "TUCCI", "Mauro G. Tucci", _M12, 25, "Mauro G. Tucci be appointed as director of parks and public property"),
    (D(2012, 5, 15), "Revenue and Finance", "EVANS", "Thomas J. Evans", _M12, 26, "Thomas J. Evans be appointed as director of revenue and finance"),
    (D(2012, 5, 15), "Public Works", "SCARPELLI", "Joseph P. Scarpelli", _M12, 27, "Joseph P. Scarpelli be appointed as director of public works"),
    (D(2012, 5, 15), "Public Safety", "PETRACCO", "Alphonse Petracco", _M12, 28, "Alphonse Petracco be appointed director of public safety"),
    (D(2012, 5, 15), "Public Affairs", "ROGERS", "Steven L. Rogers", _M12, 79, "Steven Rogers be appointed as Director of Public Affairs"),
    (D(2016, 5, 17), "Parks and Public Property", "TUCCI", "Mauro G. Tucci", _R16, 3, "Mauro G. Tucci be appointed as Director of Parks and Public Property"),
    (D(2016, 5, 17), "Revenue and Finance", "EVANS", "Thomas J. Evans", _R16, 4, "Thomas J. Evans be appointed as Director of Revenue and Finance"),
    (D(2016, 5, 17), "Public Safety", "PETRACCO", "Alphonse Petracco", _R16, 5, "Alphonse Petracco be appointed as Director of Public Safety"),
    (D(2016, 5, 17), "Public Works", "SCARPELLI", "Joseph P. Scarpelli", _R16, 6, "Joseph P. Scarpelli be appointed as Director of Public Works"),
    (D(2016, 5, 17), "Public Affairs", "ROGERS", "Steven L. Rogers", "2016-05-17_resolution_Resolutions_b9493b.pdf", 2, "Steven L. Rogers be appointed as Director of Public Affairs"),
    (D(2020, 5, 19), "Public Affairs", "KELLY", "John V. Kelly, III", _R20, 2, "John V. Kelly, III be appointed as Director of Public Affairs"),
    (D(2020, 5, 19), "Revenue and Finance", "EVANS", "Thomas J. Evans", _R20, 3, "Thomas J. Evans be appointed as Director of Revenue and Finance"),
    (D(2020, 5, 19), "Public Safety", "PETRACCO", "Alphonse Petracco", _R20, 4, "Alphonse Petracco be appointed as Director of Public Safety"),
    (D(2020, 5, 19), "Public Works", "SCARPELLI", "Joseph P. Scarpelli", _R20, 5, "Joseph P. Scarpelli be appointed as Director of Public Works"),
    (D(2020, 5, 19), "Parks and Public Property", "TUCCI", "Mauro G. Tucci", _R20, 6, "Mauro G. Tucci be appointed as Director of Parks and Public Property"),
    (D(2024, 5, 21), "Revenue and Finance", "EVANS", "Thomas J. Evans", _R24, 2, "Thomas J. Evans be appointed as Director of Revenue and Finance"),
    (D(2024, 5, 21), "Parks and Public Property", "TUCCI", "Mauro G. Tucci", _R24, 3, "Mauro G. Tucci be appointed as Director of Parks and Public Property"),
    (D(2024, 5, 21), "Public Works", "SCARPELLI", "Joseph P. Scarpelli", _R24, 4, "Joseph P. Scarpelli be appointed as Director of Public Works"),
    (D(2024, 5, 21), "Public Safety", "PETRACCO", "Alphonse Petracco", _R24, 5, "Alphonse Petracco be appointed as Director of Public Safety"),
    (D(2024, 5, 21), "Public Affairs", "KELLY", "John V. Kelly, III", _R24, 6, "John V. Kelly, III be appointed as Director of Public Affairs"),
)
_REORGS = sorted({r[0] for r in _DIRECTOR_ROWS})
# Between Mayor Cocchiola's resignation (noon, Jan 31, 2012) and the May 15, 2012 organization meeting, the
# Board agreed on the record at the Jan 20, 2012 continued meeting that Commissioner Evans would oversee
# Public Affairs; no resolution appointing a Director for that interval was found.
_EVANS_PA_2012 = _ev("2012-01-17_minutes_Minutes_5f3800.pdf", 86,
                     "there's consensus that Commissioner Evans can oversee that department")


def _directors() -> tuple[Office, ...]:
    out: list[Office] = []
    for day, dept, key, person, src, page, quote in _DIRECTOR_ROWS:
        nxt = next((d for d in _REORGS if d > day), None)
        end = nxt
        if key == "COCCHIOLA":
            end = D(2012, 1, 31)
        out.append(Office(f"Director of {dept}", key, person, day, end, (_ev(src, page, quote),)))
        if key == "COCCHIOLA":
            out.append(Office(f"Director of {dept}", "EVANS", "Thomas J. Evans", D(2012, 1, 31), nxt, (_EVANS_PA_2012,),
                              "oversight agreed by consensus on the record (Jan 20, 2012), not by a recorded "
                              "appointing resolution"))
    return tuple(out)


# Department heads on the Board that sat until May 20, 2008, where the online record names the department.
# (No online page names the departments of Commissioners Evans and Orechio before that day.)
EARLY_DIRECTORS: tuple[Office, ...] = (
    Office("Director of Public Affairs", "COCCHIOLA", "Joanne Cocchiola", D(2008, 1, 2), D(2008, 5, 20),
           (_ev("2008-01-02_agenda_Agenda_3b70fc.pdf", 1, "Mayor Cocchiola/Department of Public Affairs/December 2007"),),
           _EARLY_NOTE),
    Office("Director of Public Works", "SCARPELLI", "Peter C. Scarpelli", D(2008, 1, 15), D(2008, 5, 20),
           (_ev("2008-01-15_agenda_Agenda_b29c0e.pdf", 1,
                "Commissioner Scarpelli/Department of Public Works/Various/August - December 2007"),), _EARLY_NOTE),
    Office("Director of Parks and Public Property", "TUCCI", "Mauro G. Tucci", D(2008, 5, 6), D(2008, 5, 20),
           (_ev("2008-05-06_minutes_Minutes_8e30fb.pdf", 7,
                "I, Commissioner Mauro G. Tucci, Director of Parks and Public Property of the Township of Nutley"),),
           _EARLY_NOTE),
)
DIRECTORS: tuple[Office, ...] = _directors()
OFFICES: tuple[Office, ...] = MAYORS + EARLY_DIRECTORS + DIRECTORS


def offices_on(day: dt.date) -> dict[str, str]:
    """{'Mayor': 'John V. Kelly, III', 'Director of Public Safety': 'Alphonse Petracco', ...} on ``day``."""
    return {o.office: o.person for o in OFFICES if o.holding(day)}


def mayor_on(day: dt.date) -> str | None:
    return next((o.person for o in MAYORS if o.holding(day)), None)

# Members whose name carries a generational suffix ('John V. Kelly, III'): a grid header read only as the
# suffix ('HIT', 'TIT' for 'III') can be no one else.
SUFFIXED: frozenset[str] = frozenset(t.key for t in TERMS if re.search(r",\s*(?:I{2,3}|IV|Jr\.?|Sr\.?)$", t.person))


def roster_on(day: dt.date | None) -> set[str]:
    """Surnames of the members serving on ``day`` (the noon resignation of Jan 31, 2012 counts from that day:
    no vote was taken that afternoon). Empty for an unknown date."""
    if day is None:
        return set()
    return {t.key for t in TERMS if t.serving(day)}


def grid_roster(day: dt.date | None) -> tuple[set[str], bool]:
    """Members who could sign a vote on ``day``, and whether that is exactly the sitting Board. On a day the
    Board changed (a reorganization), both the outgoing and incoming members are possible."""
    if day is None:
        return set(ALL_KEYS), False
    changing = any(t.start == day or t.end == day for t in TERMS)
    if changing:
        before = {t.key for t in TERMS if t.serving(day - dt.timedelta(days=1))}
        return before | roster_on(day), False
    return roster_on(day), True


def snap_member(name: str, day: dt.date | None = None, cutoff: float = 0.8) -> str:
    """A transcript's spelling of a member's surname, snapped to the member key when it is a close and unique
    match to a member who could have sat that day: "TUCCI'S" -> TUCCI, 'RODGERS' -> ROGERS, 'SCARPELI' ->
    SCARPELLI. Anything else is returned unchanged (and is later reported, never stored as a member's vote)."""
    import difflib
    n = re.sub(r"['’]S$", "", (name or "").upper().strip())
    if n in ALL_KEYS:
        return n
    pool = sorted(grid_roster(day)[0] if day else ALL_KEYS)
    best = difflib.get_close_matches(n, pool, n=2, cutoff=cutoff)
    if len(best) == 1 or (best and difflib.SequenceMatcher(None, n, best[0]).ratio()
                          - difflib.SequenceMatcher(None, n, best[1]).ratio() >= 0.1):
        return best[0]
    return name


def person_on(key: str, day: dt.date | None) -> str | None:
    """Full name of the member with this surname serving on ``day`` (SCARPELLI: Peter C. before
    May 20, 2008, Joseph P. after)."""
    for t in TERMS:
        if t.key == key and (day is None or t.serving(day)):
            return t.person
    return None


MEMBER_SCHEMA = """
CREATE TABLE IF NOT EXISTS member_terms (
    member_key   TEXT NOT NULL,     -- surname as in votes.commissioner
    person       TEXT NOT NULL,
    start_date   TEXT,              -- NULL: before the first record (2008)
    end_date     TEXT,              -- first day no longer serving; NULL: serving on the latest record
    source_file  TEXT NOT NULL,
    page_number  INTEGER NOT NULL,
    quote        TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS member_offices (
    office       TEXT NOT NULL,     -- 'Mayor' | 'Director of Public Safety' | ...
    member_key   TEXT NOT NULL,
    person       TEXT NOT NULL,
    start_date   TEXT NOT NULL,
    end_date     TEXT,              -- first day the next holder took office; NULL: holds it on the latest record
    source_file  TEXT NOT NULL,
    page_number  INTEGER NOT NULL,
    quote        TEXT NOT NULL,
    note         TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS member_history (  -- statements on the record about service before 2008
    member_key   TEXT NOT NULL,
    person       TEXT NOT NULL,
    said_on      TEXT NOT NULL,
    speaker      TEXT NOT NULL,
    source_file  TEXT NOT NULL,
    page_number  INTEGER NOT NULL,
    quote        TEXT NOT NULL
);
"""


def sync_member_tables(conn) -> int:
    """Write the membership and office timelines (one row per supporting quote) into SQLite so the agent can
    query them read-only. Returns the number of rows written."""
    conn.executescript(MEMBER_SCHEMA)
    conn.execute("DELETE FROM member_terms")
    conn.execute("DELETE FROM member_offices")
    conn.execute("DELETE FROM member_history")
    iso = lambda d: d.isoformat() if d else None   # noqa: E731
    n = 0
    for h in HISTORY:
        conn.execute("INSERT INTO member_history VALUES (?,?,?,?,?,?,?)",
                     (h.key, h.person, iso(h.said_on), h.speaker, h.evidence.source_file, h.evidence.page_number,
                      h.evidence.quote))
        n += 1
    for t in TERMS:
        for e in t.evidence:
            conn.execute("INSERT INTO member_terms VALUES (?,?,?,?,?,?,?)",
                         (t.key, t.person, iso(t.start), iso(t.end), e.source_file, e.page_number, e.quote))
            n += 1
    for o in OFFICES:
        for e in o.evidence:
            conn.execute("INSERT INTO member_offices VALUES (?,?,?,?,?,?,?,?,?)",
                         (o.office, o.key, o.person, iso(o.start), iso(o.end), e.source_file, e.page_number, e.quote, o.note))
            n += 1
    return n
