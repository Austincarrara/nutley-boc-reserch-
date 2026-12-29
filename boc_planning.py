"""The Nutley Planning Board's public records: its meeting calendar, agendas, minutes, resolutions and reports.

The Planning Board is not the Board of Commissioners, but two of its members come from it. The Township's Planning
Board page says the board is "composed of the Mayor, a Commissioner appointed by the Board of Commissioners, a
township official appointed by the Mayor, and six volunteer citizens", so the Mayor's and that commissioner's
attendance and votes there are part of their public record.

The calendar (id 693 on the Township's meetings portal, 2016 to date) is read the same way as the Board's own
(``boc_scrape``). Every link goes into ``remote_documents`` with document type ``planning_board`` and the Planning
Board meeting's date, so it is downloaded once and ingested once (SHA-256), with OCR for scanned minutes. The
meetings go into ``pb_meetings``, never into ``meetings``: nothing here feeds the Board of Commissioners' meeting list
or its vote ledger. Plan sets, drawings and exhibits are fetched with the other hearing papers
(``BOC_FETCH_DRAWINGS``, default true).

Usage:
    python boc_planning.py                 # discover, download and ingest everything new
    python boc_planning.py --discover-only
    python boc_planning.py --members-only  # re-read every member's lines from stored minutes
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import logging
import re
import sqlite3
import time
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

from boc_db import connect
from boc_models import DocumentType
from boc_scrape import PORTAL_LIST, REQUEST_DELAY_S, _fix_url, _get, _session, init_scrape_schema

log = logging.getLogger(__name__)

PB_CALENDAR_ID = 693
FIRST_YEAR = 2016
SOURCE = "portal_pb"

SCHEMA = """
CREATE TABLE IF NOT EXISTS pb_meetings (
    meeting_key  TEXT PRIMARY KEY,        -- 'pb:<portal id>'
    meeting_date TEXT NOT NULL,
    title        TEXT NOT NULL,
    cancelled    INTEGER NOT NULL,
    doc_count    INTEGER NOT NULL,
    audio_count  INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_pb_meetings_date ON pb_meetings(meeting_date);

-- Every Planning Board member's lines in that board's own minutes: its roll calls (attendance) and its recorded
-- votes. Never part of the Board of Commissioners' vote ledger (``votes``).
CREATE TABLE IF NOT EXISTS pb_member_records (
    source_file  TEXT NOT NULL,        -- the Planning Board minutes file
    page_number  INTEGER NOT NULL,     -- the page of the member's line
    meeting_date TEXT NOT NULL,        -- the Planning Board meeting's date (its calendar)
    block_seq    INTEGER NOT NULL,     -- the roll call's order in the file
    kind         TEXT NOT NULL,        -- 'attendance' (the meeting's roll call) or 'vote'
    member_key   TEXT NOT NULL,        -- EVANS, SCARPELLI, TUCCI, KELLY, ...
    seat         TEXT NOT NULL,        -- 'Mayor' or 'Commissioner', as the minutes print it
    answer       TEXT NOT NULL,        -- PRESENT, EXCUSED, ABSENT; YES, NO, ABSTAIN, RECUSED
    note         TEXT NOT NULL,        -- words after the answer: 'via Zoom', 'left before hearing started', 'as to Form'
    raw_line     TEXT NOT NULL,        -- the line as printed
    subject      TEXT,                 -- for a vote: the nearest heading above it ('293 Prospect Street Subdivision')
    motion       TEXT,                 -- for a vote: the minutes' words just before the roll call
    motion_page  INTEGER,
    block_size   INTEGER NOT NULL,     -- how many members the roll call lists
    block_tally  TEXT NOT NULL,        -- every member's answers counted: 'YES 7, NO 2'
    designee_also_voted INTEGER NOT NULL DEFAULT 0,  -- on a Mayor's vote: the member the meeting's roll call names
                                       -- as the Mayor's designee also cast a vote on the same motion (N.J.S.A.
                                       -- 40:55D-23: Class I is 'the mayor or the mayor's designee in the absence
                                       -- of the mayor'); the designee is shown by position only
    PRIMARY KEY (source_file, block_seq, member_key)
);
CREATE INDEX IF NOT EXISTS ix_pb_member_date ON pb_member_records(meeting_date);
"""

# Kinds of link the portal gives a meeting, and the words put before the file's own name.
KINDS = {"agenda_links": "agenda", "minute_links": "minutes", "resolution_links": "resolutions",
         "staff_report_links": "staff report", "attachment_links": "attachment"}
# Hearing papers that are drawings rather than text.
DRAWINGS = re.compile(r"(?i)\b(?:plans?|plan\s+set|drawings?|elevations?|cross\s+sections?|renderings?|streetscape|"
                      r"exhibits?(?:\s+set)?|truck\s+turn|survey|floor\s+plans?|site\s+plan)\b")


def drawing(title: str) -> bool:
    """A plan set or exhibit, not a report: 'Diamond Springs - Submission Site Plan 11-14-23.pdf' is; 'Windsor Place
    Investigation Study.pdf', '536-544 Washington Avenue - SECOND PLANNING REVIEW 8-3-26.pdf' and 'EXHIBIT LIST.pdf'
    are not."""
    return bool(DRAWINGS.search(title)) and not re.search(
        r"(?i)review|report|study|letter|memo|comments?|response|\blists?\b|summary|witness", title)


def parse_listing(items: list[dict], *, body: str = "Planning Board", key_prefix: str = "pb", source: str = SOURCE,
                  doc_type: str = DocumentType.PLANNING_BOARD.value) -> tuple[list[tuple], list[tuple]]:
    """One year's portal listing: (meeting rows, document rows) for ``pb_meetings`` and ``remote_documents``. The
    other boards' calendars (``boc_boards``) are read the same way, under their own name, key and source."""
    meetings, docs = [], []
    for m in items:
        day = dt.date.fromisoformat(m["start_date_short"])
        mid, title = str(m["id"]), (m.get("title") or f"{body} Meeting").strip()
        n = audio = 0
        for key, val in m.items():
            if not key.endswith("_links") or key in ("calendar_links", "add_to_calendar_links"):
                continue
            for html in val or []:
                for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
                    url, name = _fix_url(a["href"]), a.get_text(strip=True)
                    if key in ("audio_links", "video_links"):
                        audio += 1
                        continue
                    kind = KINDS.get(key, key.removesuffix("_links").replace("_", " "))
                    from boc_config import get_settings
                    skip_drawing = (kind == "attachment" and drawing(name) and not get_settings().fetch_drawings)
                    docs.append((url, source, day.isoformat(), f"{key_prefix}:{mid}", title, doc_type,
                                 f"{body} {kind}: {name}", "skipped" if skip_drawing else "pending"))
                    n += 1
        meetings.append((f"{key_prefix}:{mid}", day.isoformat(), title, int(bool(re.search(r"(?i)cancel", title))), n,
                         audio))
    return meetings, docs


def discover(conn: sqlite3.Connection, years: list[int] | None = None, sess=None) -> dict[str, int]:
    """Read the Planning Board calendar for each year and record new meetings and links (a link is never added twice)."""
    conn.executescript(SCHEMA)
    init_scrape_schema(conn)
    sess = sess or _session()
    years = years or list(range(FIRST_YEAR, dt.date.today().year + 1))
    before = conn.execute("SELECT COUNT(*) FROM remote_documents WHERE source = ?", (SOURCE,)).fetchone()[0]
    n_meet = 0
    for y in years:
        params = {"selected_calendar_ids": PB_CALENDAR_ID, "start_date": f"01/01/{y}", "end_date": f"12/31/{y}",
                  "search": "", "sort_order": "date_start", "current_webpage": "meeting"}
        r = _get(sess, PORTAL_LIST, params=params)
        time.sleep(REQUEST_DELAY_S)
        meetings, docs = parse_listing(json.loads(r.text or "[]"))
        n_meet += len(meetings)
        conn.executemany("INSERT INTO pb_meetings VALUES (?,?,?,?,?,?) ON CONFLICT(meeting_key) DO UPDATE SET "
                         "meeting_date=excluded.meeting_date, title=excluded.title, cancelled=excluded.cancelled, "
                         "doc_count=excluded.doc_count, audio_count=excluded.audio_count", meetings)
        conn.executemany("INSERT OR IGNORE INTO remote_documents (url, source, meeting_date, meeting_id, meeting_title, "
                         "doc_type, title, status) VALUES (?,?,?,?,?,?,?,?)", docs)
        conn.commit()
    from boc_config import get_settings
    if get_settings().fetch_drawings:
        conn.execute("UPDATE remote_documents SET status = 'pending', error = NULL WHERE source = ? AND status = 'skipped'",
                     (SOURCE,))
        conn.commit()
    after = conn.execute("SELECT COUNT(*) FROM remote_documents WHERE source = ?", (SOURCE,)).fetchone()[0]
    return {"meetings": n_meet, "new_links": after - before}


# ---------------------------------------------------------------------------
# The Mayor's and the commissioner's lines in the Planning Board's minutes
# ---------------------------------------------------------------------------

# 'Mayor Scarpelli - Present', 'Commissioner Tucci -- Remote Approved', 'CommissionerEvans- Abstained',
# 'Mr. Del Tufo, Yes', 'Ms. Tangorra - Chanperson - present', 'Commissioner Tucci -- Present (left before hearing started)'
_ANSWER = (r"(?P<ans>remote(?:ly)?\s+(?:present|approved|yes)|not\s+present|present|excused|absent|approved|yes|no|aye|"
           r"nay|abstain(?:ed|s)?|recus(?:ed|es|al))")
# the answer is matched in any case; a name must start with a capital ('Mayor Scarpelli said no' is not a vote)
# a note after the answer: '(left before hearing started)', '- Diana McGovern, Esq. sat in for Mr. Kozyra'
_TAIL = (r"(?:\s*[-–—~=_:,;]+\s*|\s+)(?i:" + _ANSWER + r")\b[\s.,]*"
         r"(?P<note>\(.*?\)?|\(.*|[-–—;]+\s*\w.*|(?i:sat|sitting|arrived|left)\b.*)?[\s.,;:\-–—(]*$")
_NARRATIVE = r"(?!.*\b(?:said|says|stated|asked|would|will|that|which|made|motion|voted?|feels?|thinks?|replied)\b)"
_ENTRY = re.compile(r"^" + _NARRATIVE + r"[\s|:;»«*•~_.,'\"]*(?:(?:Mr|Ms|Mrs|Miss|Dr)\b\.?|Commissioner|Mayor)\s*[A-Z].{0,60}?"
                    + _TAIL)
_SEAT = re.compile(r"^[\s|:;»«*•~_.,'\"]*(?P<seat>Commissioner|Mayor)\s*(?P<name>[A-Z][A-Za-z'’]+(?:\s+[A-Z][A-Za-z'’]+)?)"
                   + _TAIL)
# lines that may sit inside a roll call printed across a page break: the minutes' footer, page numbers, blanks,
# and scanner marks ('rp', ',,', 'd' beside a signed roll call, 2016-03-02 and 2026-02-04)
_FILLER = re.compile(r"(?i)^\s*$|voice\s*recorded|recital\s*of\s*facts|all[\s-]*inclusive|summary\s*and\s*highlight|"
                     r"complete\s*record|^\W*\d{1,3}\W*$|^\W*\w{0,2}\W*$|^\W*the\s*planning\s*board\.?\s*$|^=== p\.\d+$")
# a check mark scanned in front of a name ('yMr. Del Tufo', 'L,Mr. Kozyra', './ Mr. Malfitano', 'r/Dr. Marchese') and the
# seats misread by OCR ('r44ayor Kelly', 'ClommissionerScarpelli', 2025-10-29 and 2026-02-04)
_MARK = re.compile(r"^\s*(?:[^\sA-Za-z]{1,3}|[A-Za-z][^\sA-Za-z]{0,2}|[^\sA-Za-z]{1,2}[a-z])\s*(?=(?:Mr|Ms|Mrs|Dr)\b|Commiss|Mayor)")
_SEAT_OCR = [(re.compile(r"^\s*[\w/\\|]{0,3}ayor\b"), "Mayor"),
             (re.compile(r"^\s*\W{0,2}C\W?[li1]?o(?:m|rn){2}i?s{1,2}i?o?ner"), "Commissioner")]


def clean_line(line: str) -> str:
    """A roll-call line with a scanned check mark removed and an OCR-misread seat restored."""
    line = _MARK.sub("", line)
    for rx, seat in _SEAT_OCR:
        line = rx.sub(seat, line, count=1)
    return line
_VOTE_ANSWERS = {"YES", "NO", "ABSTAIN"}      # a roll call with any of these is a vote ('Recused' also appears in
                                             # attendance roll calls, 2026-06-17)
_SEAT_LOOSE = re.compile(r"^\s*(?P<seat>Commissioner|Mayor)\s*(?P<name>[A-Za-z][A-Za-z'’ ]{1,20}?)\s*[-–—~=_:,;]+\s*"
                         r"(?i:" + _ANSWER + r")\b")
_HEADING_WORDS = re.compile(r"(?i)\b(?:street|avenue|ave\.?|place|road|boulevard|blvd|way|drive|lane|terrace|parkway|"
                            r"court|circle|application|subdivision|site\s+plan|resolution|redevelopment|master\s+plan|"
                            r"ordinance|variance|signage|landmark|investigation|amendment|study|hearing|historic)\b")
_MOTION_WORDS = re.compile(r"(?i)\bmotion\b|\bmoved\b|\bseconded\b|\bvote\b|\bapprov")


def normalize_answer(ans: str) -> str:
    a = re.sub(r"\s+", " ", ans.lower())
    if a.startswith("abstain"):
        return "ABSTAIN"
    if a.startswith("recus"):
        return "RECUSED"
    if a in ("no", "nay"):
        return "NO"
    if a in ("yes", "aye", "approved") or a.startswith("remote") and not a.endswith("present"):
        return "YES"
    if a == "excused":
        return "EXCUSED"
    if a in ("absent", "not present"):
        return "ABSENT"
    return "PRESENT"                        # 'present', 'remote present'


@dataclass
class RollEntry:
    line: str
    page: int
    answer: str
    note: str
    seat: str | None = None                 # 'Mayor' / 'Commissioner' for those lines, else None
    name: str | None = None


@dataclass
class RollBlock:
    entries: list[RollEntry] = field(default_factory=list)
    start: int = 0                          # index of the first line
    end: int = 0                            # index after the last line

    @property
    def kind(self) -> str:
        return "vote" if any(e.answer in _VOTE_ANSWERS for e in self.entries) else "attendance"

    @property
    def tally(self) -> str:
        n: dict[str, int] = {}
        for e in self.entries:
            n[e.answer] = n.get(e.answer, 0) + 1
        return ", ".join(f"{k} {v}" for k, v in sorted(n.items(), key=lambda kv: -kv[1]))


def _numbered_lines(pages: list[tuple[int, str]]) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    for pg, text in pages:
        out.append((pg, f"=== p.{pg}"))
        out.extend((pg, ln.rstrip()) for ln in text.splitlines())
    return out


def roll_blocks(pages: list[tuple[int, str]]) -> tuple[list[tuple[int, str]], list[RollBlock]]:
    """Every roll call in one set of minutes: runs of 'Name - answer' lines (a run may cross a page break)."""
    lines = _numbered_lines(pages)
    blocks: list[RollBlock] = []
    cur: RollBlock | None = None
    gap = 0
    for i, (pg, raw) in enumerate(lines):
        ln = clean_line(raw) if len(raw) <= 120 else raw
        m = _ENTRY.match(ln) if len(ln) <= 120 else None
        if m:
            # 'Commissioner Sca elli - present' (2016-03-02): a name split by OCR, read only with a printed separator
            s = _SEAT.match(ln) or _SEAT_LOOSE.match(ln)
            e = RollEntry(line=raw.strip(" |:;»«*•~_"), page=pg, answer=normalize_answer(m.group("ans")),
                          note=(m.group("note") or "").strip("() .,-–—;"), seat=s.group("seat").title() if s else None,
                          name=s.group("name") if s else None)
            if cur is None:
                cur = RollBlock(start=i)
                blocks.append(cur)
            cur.entries.append(e)
            cur.end = i + 1
            gap = 0
            continue
        if cur is not None:
            gap += 1
            if not _FILLER.search(ln) or gap > 8:
                cur, gap = None, 0
    return lines, [b for b in blocks if len(b.entries) >= 3]   # a roll call lists the board, not one or two names


# Everyone the minutes list as a member since 2016 (appointed officials; their votes are public record). A scan prints
# the same name many ways ('Malfit¿no', 'Goitiandia' as '(loitiandia', 'Del Tufo' as 'Del I'ufo'): an entry counts only
# when it is close to one of these.
PB_MEMBERS = ("Malfitano", "Contella", "Kucinski", "Del Tufo", "Smith", "Tangorra", "Arcuti", "Marchese", "Hamilton",
              "Kirk", "Greengrove", "Algieri", "Koribanick", "Rempusheski", "Goitiandia", "Castro", "Barry", "McGovern",
              "Evans", "Scarpelli", "Tucci", "Kelly", "Michels")
_MEMBER_KEYS = {re.sub(r"[^a-z]", "", m.lower()): m for m in PB_MEMBERS}
_CALL_ENTRY = re.compile(
    r"(?<![A-Za-z])(?:M[rs]s?|Dr|Com[a-z]*er|Corn[a-z]*er|Mayor|[Il1][rn]?4?r|\\?4s|Me)[.,]?\s*"
    r"(?P<n>[A-Z(][A-Za-z'’‘\[\]¿!|()1.]{1,12}(?:\s+[A-Za-z'’‘\[\]¿!|()1]{1,10}){0,2}?)"
    r"(?:[^A-Za-z]{0,4}(?:Vice[\s-]*Chair\w*|Chair\w*|S[ec]{1,2}\w?retary|Alt\w*|Recording\s*S\w+))?[^A-Za-z]{1,9}"
    r"(?P<a>(?:remote(?:ly)?\s+)?(?:approved|y[ecao]s|no|nay|abstain(?:ed|s)?|recused?|excused|absent|present|"
    r"not\s+present))\b(?!\s*(?:body|one|longer))", re.I)
_PAGE_FOOT = re.compile(r"\d{0,2}\s*Th.{1,3}proceedings in.{0,300}?Planning Board\.?\s*(?:\d{1,2}(?=\s|$))?", re.I)


@dataclass
class VoteCall:
    """One Planning Board vote with every member's answer."""
    entries: list[tuple[str, str, int]]     # member (as in PB_MEMBERS), answer, page
    start: int                              # index of the first and last line among ``_numbered_lines``
    end: int

    @property
    def tally(self) -> str:
        n: dict[str, int] = {}
        for _, a, _ in self.entries:
            n[a] = n.get(a, 0) + 1
        return ", ".join(f"{k} {v}" for k, v in sorted(n.items(), key=lambda kv: -kv[1]))


def _member(raw: str) -> str | None:
    """The member a scanned name stands for: 'lVlalfitano' is Malfitano; a name on nobody's list is None."""
    k = re.sub(r"[^a-z]", "", raw.lower())
    close = difflib.get_close_matches(k, _MEMBER_KEYS, n=1, cutoff=0.7)
    return _MEMBER_KEYS[close[0]] if close else None


def vote_calls(lines: list[tuple[int, str]]) -> list[VoteCall]:
    """Every vote in one set of minutes with each member's answer, read across lines and page breaks.

    ``roll_blocks`` reads one 'Name - answer' line at a time, so a name the scan garbled ends its roll call early and a
    page break can cut one vote in two; here the text runs on, page footers are skipped and names are matched to the
    list of members."""
    text, marks = "", []
    for i, (_, ln) in enumerate(lines):
        if ln.startswith("=== p."):
            continue
        marks.append((len(text), i))
        text += _collapse(ln) + " "
    text = _PAGE_FOOT.sub(lambda m: " " * len(m.group(0)), text)

    def line_at(at: int) -> int:
        return next((i for o, i in reversed(marks) if o <= at), 0)

    groups: list[list[tuple[str, str, int, int, int]]] = []     # member, answer, page, from, to
    at = 0
    while (m := _CALL_ENTRY.search(text, at)) is not None:
        who = _member(m.group("n")) or (m.group("n").strip() if re.search(r"[A-Za-z]{3,}", m.group("n") or "") else None)
        if who is None:
            at = m.start() + 2
            continue
        at = m.end()
        answer = "YES" if re.fullmatch(r"y.s", m.group("a").lower()) else normalize_answer(m.group("a"))
        last = groups[-1] if groups else None
        between = _collapse(text[last[-1][4]:m.start()]) if last else ""
        if last is None or len(between) > 70 or who in {e[0] for e in last} or re.search(
                r"\bVOTE\b|(?i:\broll\s*call)", between):
            groups.append(last := [])
        last.append((who, answer, lines[line_at(m.start())][0], m.start(), m.end()))
    out: list[VoteCall] = []
    for g in groups:
        votes = sum(a in _VOTE_ANSWERS for _, a, *_ in g)
        if len(g) >= 3 and votes > sum(a == "PRESENT" for _, a, *_ in g):
            out.append(VoteCall([e[:3] for e in g], line_at(g[0][3]), line_at(g[-1][4] - 1)))
    return out


def _heading(t: str) -> bool:
    """A heading above an item: '293 Prospect Street Subdivision', 'Hearing - Major Subdivision Application',
    'Redevelopment Plans Consistency Review Presentation'; not a sentence, an exhibit ('A2 -- Notice of Hearing') or
    a quotation."""
    if not 4 <= len(t) <= 70 or t.endswith((".", ",", ";", ":")) or re.search(r"[\"“”]", t):
        return False
    if not re.match(r"[A-Z0-9]", t) or re.match(r"(?i)(?:mr|ms|mrs|dr)\b|(?:ex\.?\s*)?[A-Z]{1,2}-?\d+\b(?!\s*[-–]?\s*\d)", t):
        return False
    if not _HEADING_WORDS.search(t) or re.search(r"(?i)\bmotion\b|\bmoved\b|\bseconded\b|\bvoted?\b", t):
        return False                         # ('Site Plan Approval - 382 Franklin Avenue' is a heading)
    words = [w for w in re.findall(r"[A-Za-z]{4,}", t)]
    caps = sum(w[0].isupper() for w in words)
    return t[0].isdigit() or not words or caps / len(words) >= 0.6


def _collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _subject_and_motion(lines: list[tuple[int, str]], lo: int, hi: int) -> tuple[str | None, str | None, int | None]:
    """The heading nearest above a vote and the minutes' words just before it (lines lo..hi-1 lie between the
    previous roll call and this one)."""
    body = [(pg, ln) for pg, ln in lines[lo:hi] if not _FILLER.search(ln)]
    subject = None
    for pg, ln in reversed(body[-3:]):          # 'VOTE - 777-789 Bloomfield Avenue' (2025 minutes)
        v = re.match(r"^\W*vote\s*(?:[-–—:]+|on\b)\s*(?P<s>\S.{2,90})$", ln.strip(), re.I)
        if v:
            subject = _collapse(v.group("s"))
            break
    for pg, ln in ([] if subject else reversed(body)):
        t = ln.strip(" |:;»«*•~_")
        if _heading(t):
            subject = _collapse(t)
            break
    # the motion: from the last sentence that names a motion or a vote, to the roll call
    tail = body[-30:]
    text = "\n".join(ln for _, ln in tail)
    # sentence starts, not the name after a title ('Mr. Arcuti made a motion' starts at 'Mr.')
    starts = [m.start() for m in re.finditer(r"(?:^|(?<=[.:]\s)|(?<=\n))[A-Z]", text)
              if not re.search(r"\b(?:Mr|Ms|Mrs|Dr|St|No)\.\s*$", text[:m.start()])]
    motion, mpage = None, None
    for st in reversed(starts):
        seg = text[st:]
        if _MOTION_WORDS.search(seg[:300]):
            motion = _collapse(seg)[:500]
            # the page the motion starts on
            upto = text[:st].count("\n")
            mpage = tail[min(upto, len(tail) - 1)][0]
            break
    return subject, motion, mpage


def member_records(source_file: str, meeting_date: str, pages: list[tuple[int, str]],
                   member_keys: list[str]) -> list[tuple]:
    """``pb_member_records`` rows for one set of Planning Board minutes: every member named on a roll call,
    including the Mayor, the commissioner, and the appointed members."""
    lines, blocks = roll_blocks(pages)
    calls = vote_calls(lines)
    rows: list[tuple] = []
    prev_end = 0
    seq = 0
    told: VoteCall | None = None                # the vote the last block belonged to, and its subject and motion
    kept: tuple = (None, None, None)
    # 'Mr. Koribanick, Mayor's Designee -- Present' (the attendance roll call names the designee)
    designee = next((m.group(1) for b in blocks if b.kind == "attendance" for e in b.entries
                     if (m := re.search(r"(?i)^\W*(?:Mr|Ms|Mrs|Miss|Dr)\.?\s*([A-Z][A-Za-z'’]{2,})[^-–—]{0,30}designee",
                                        e.line))), None)
    for b in blocks:
        subject = motion = mpage = None
        # the whole vote this block is (part of): a page break or a garbled name cuts a block short
        call = next((c for c in calls if c.start < b.end and b.start <= c.end), None) if b.kind == "vote" else None
        if call is not None and call is told:
            subject, motion, mpage = kept
        else:
            seq += 1
            if b.kind == "vote":
                subject, motion, mpage = _subject_and_motion(lines, prev_end, b.start)
        told, kept = call, (subject, motion, mpage)
        whole = call is not None and len(call.entries) >= len(b.entries)
        prev_end = max(b.end, call.end + 1) if whole else b.end
        designee_voted = int(b.kind == "vote" and designee is not None and any(
            not e.seat and e.answer in _VOTE_ANSWERS and re.search(r"\b" + re.escape(designee[:5]), e.line)
            for e in b.entries))
        seen: set[str] = set()
        for e in b.entries:
            key = None
            seat = e.seat or "Member"
            raw = e.name or ""
            if not raw:
                m = re.search(r"(?:Mr|Ms|Mrs|Miss|Dr|Commissioner|Mayor)\.?\s*"
                              r"([A-Z][A-Za-z'’]+(?:\s+[A-Z][A-Za-z'’]+)?)", e.line)
                raw = m.group(1) if m else ""
            if e.seat and raw:
                hit = difflib.get_close_matches(re.sub(r"[^A-Z]", "", raw.upper()), member_keys, n=1, cutoff=0.75)
                key = hit[0] if hit else None
            if key is None and raw:
                who = _member(raw)
                if who:
                    boc = difflib.get_close_matches(re.sub(r"[^A-Z]", "", who.upper()), member_keys, n=1, cutoff=0.75)
                    key = boc[0] if boc else who.upper()
                elif raw and re.search(r"[A-Za-z]{3,}", raw):
                    key = re.sub(r"\s+", " ", raw).strip().upper()
            if not key or key in seen:
                continue
            seen.add(key)
            rows.append((source_file, e.page, meeting_date, seq, b.kind, key, seat, e.answer, e.note, e.line,
                         subject, motion, mpage, len(call.entries) if whole else len(b.entries),
                         call.tally if whole else b.tally,
                         designee_voted if e.seat == "Mayor" and e.answer in _VOTE_ANSWERS else 0))
    return rows


def build_member_records(conn: sqlite3.Connection) -> int:
    """Rebuild ``pb_member_records`` from the stored text of every Planning Board minutes file (no OCR)."""
    conn.execute("DROP TABLE IF EXISTS pb_member_records")       # derived from page text: rebuilt whole
    conn.executescript(SCHEMA)
    keys = [r[0] for r in conn.execute("SELECT DISTINCT member_key FROM member_terms")] if conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'member_terms'").fetchone() else []
    copies = {r[0] for r in conn.execute("SELECT source_file FROM document_copies")} if conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'document_copies'").fetchone() else set()
    n = 0
    for src, md in conn.execute("SELECT source_file, meeting_date FROM processed_files WHERE document_type = ? AND "
                                "title LIKE 'Planning Board minutes:%' ORDER BY meeting_date",
                                (DocumentType.PLANNING_BOARD.value,)).fetchall():
        if src in copies or not md:
            continue
        pages = conn.execute("SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number",
                             (src,)).fetchall()
        rows = member_records(src, md, pages, keys)
        conn.executemany("INSERT OR IGNORE INTO pb_member_records VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        n += len(rows)
    conn.commit()
    return n


def sync(conn: sqlite3.Connection, years: list[int] | None = None, ingest: bool = True) -> dict:
    """Discover, download what is new, and ingest it (every year from 2016 unless ``years`` is given)."""
    from boc_ingest import ingest_all
    from boc_scrape import download_pending
    out: dict = {"discover": discover(conn, years)}
    out["download"] = download_pending(conn)
    if ingest:
        out["ingest"] = ingest_all(types={DocumentType.PLANNING_BOARD.value})
    out["member_records"] = build_member_records(conn)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--discover-only", action="store_true")
    ap.add_argument("--years", nargs="*", type=int)
    ap.add_argument("--members-only", action="store_true",
                    help="only rebuild the Planning Board member lines from stored minutes text")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    conn = connect()
    if args.members_only:
        print({"member_records": build_member_records(conn)})
    elif args.discover_only:
        print(discover(conn, args.years))
    else:
        print(sync(conn, args.years))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
