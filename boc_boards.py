"""The Township's other boards' public records: the Zoning Board of Adjustment, the Historic Preservation Commission,
the Rent Leveling Board, the Shade Tree Commission and the Library Board of Trustees.

These are not the Board of Commissioners. State law keeps elected officials off the zoning board (N.J.S.A. 40:55D-69:
"No member may hold any elective office or position under the municipality") and has the Mayor appoint the historic
preservation and shade tree commissions (40:55D-107, 40:64-1); the Mayor sits on the library board of trustees
(40:54-9). The Board refers matters to these boards, funds them and defends their decisions in court, so their
records are where the Board and its members appear from outside.

Each board's calendar on the Township's meetings portal (ids 694-698) is read the same way as the Planning Board's
(``boc_planning``). Every link goes into ``remote_documents`` with document type ``other_board`` and that board's
meeting date, so it is downloaded once and ingested once (SHA-256), with OCR for scans; the file's title starts with
the board's name ("Zoning Board of Adjustment minutes: ..."). Meetings go into ``board_meetings``, never into
``meetings``. Plan sets, drawings and property-application papers are fetched with the other files
(``BOC_FETCH_DRAWINGS``, ``BOC_FETCH_BOARD_ATTACHMENTS``; both default true).

``board_mentions`` keeps every sentence in those records that names the Board of Commissioners, or a commissioner or
the Mayor by title and surname ("Commissioner Tucci", "Mayor Scarpelli"), verbatim with its page. A surname without
a title is not counted: private residents share these surnames.

Usage:
    python boc_boards.py                    # discover, download and ingest everything new
    python boc_boards.py --discover-only
    python boc_boards.py --mentions-only    # re-read the mentions from stored text
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import re
import sqlite3
import time
from dataclasses import dataclass

from boc_db import connect
from boc_models import DocumentType
from boc_planning import parse_listing
from boc_scrape import PORTAL_LIST, REQUEST_DELAY_S, _get, _session, init_scrape_schema

log = logging.getLogger(__name__)

FIRST_YEAR = 2014


@dataclass(frozen=True)
class Board:
    calendar_id: int
    code: str          # meeting-key prefix and remote_documents source suffix
    name: str          # as the Township's portal names it


BOARDS: tuple[Board, ...] = (
    Board(694, "zb", "Zoning Board of Adjustment"),
    Board(695, "st", "Shade Tree Commission"),
    Board(696, "hpc", "Historic Preservation Commission"),
    Board(697, "lib", "Library Board of Trustees"),
    Board(698, "rl", "Rent Leveling Board"),
)
BOARD_NAMES = tuple(b.name for b in BOARDS)

SCHEMA = """
CREATE TABLE IF NOT EXISTS board_meetings (
    meeting_key  TEXT PRIMARY KEY,        -- '<board code>:<portal id>'
    board        TEXT NOT NULL,           -- 'Zoning Board of Adjustment', ...
    meeting_date TEXT NOT NULL,
    title        TEXT NOT NULL,
    cancelled    INTEGER NOT NULL,
    doc_count    INTEGER NOT NULL,
    audio_count  INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_board_meetings_date ON board_meetings(board, meeting_date);

-- Sentences in the other boards' records that name the Board of Commissioners, or a commissioner or the Mayor by
-- title and surname. Verbatim (whitespace collapsed); private persons named in them are not masked here, only in
-- the reports.
CREATE TABLE IF NOT EXISTS board_mentions (
    source_file  TEXT NOT NULL,
    page_number  INTEGER NOT NULL,
    meeting_date TEXT,
    board        TEXT NOT NULL,
    kind         TEXT NOT NULL,           -- 'member' (a commissioner or the Mayor by title) or 'board'
    member_key   TEXT NOT NULL,           -- EVANS, TUCCI, ...; '' for kind 'board'
    title_used   TEXT NOT NULL,           -- 'Commissioner', 'Mayor' or the Board's name as printed
    quote        TEXT NOT NULL,
    PRIMARY KEY (source_file, page_number, kind, member_key, quote)
);
CREATE INDEX IF NOT EXISTS ix_board_mentions_member ON board_mentions(member_key, meeting_date);
"""


# Board attachments include a resident's or a business's application for one property. They are public records
# posted on the Township portal and are fetched unless BOC_FETCH_BOARD_ATTACHMENTS is false.
_KEEP_ATTACHMENT = re.compile(r"(?i)\bminutes\b|\bresolutions?\b|\breports?\b|\bmemo(?:randum)?\b|\bmonument\b")
SKIP_REASON = "a property application's papers (listed, not fetched: BOC_FETCH_BOARD_ATTACHMENTS is false)"


def keep_attachment(name: str) -> bool:
    """Fetch this board attachment? Default is every posted attachment. With BOC_FETCH_BOARD_ATTACHMENTS false,
    only the board's own minutes, resolutions, reports, memos and monument applications are kept."""
    from boc_config import get_settings
    if get_settings().fetch_board_attachments:
        return True
    return bool(_KEEP_ATTACHMENT.search(name))


def board_of(title: str) -> str | None:
    """The board a stored file belongs to, from its title ('Zoning Board of Adjustment minutes: ...')."""
    return next((n for n in BOARD_NAMES if title.startswith(n)), None)


def discover(conn: sqlite3.Connection, years: list[int] | None = None, boards: tuple[Board, ...] = BOARDS,
             sess=None) -> dict[str, dict[str, int]]:
    """Read each board's calendar for each year; record new meetings and links (a link is never added twice)."""
    conn.executescript(SCHEMA)
    init_scrape_schema(conn)
    sess = sess or _session()
    years = years or list(range(FIRST_YEAR, dt.date.today().year + 1))
    out: dict[str, dict[str, int]] = {}
    for b in boards:
        src = f"portal_{b.code}"
        before = conn.execute("SELECT COUNT(*) FROM remote_documents WHERE source = ?", (src,)).fetchone()[0]
        n_meet = 0
        for y in years:
            params = {"selected_calendar_ids": b.calendar_id, "start_date": f"01/01/{y}", "end_date": f"12/31/{y}",
                      "search": "", "sort_order": "date_start", "current_webpage": "meeting"}
            r = _get(sess, PORTAL_LIST, params=params)
            time.sleep(REQUEST_DELAY_S)
            meetings, docs = parse_listing(json.loads(r.text or "[]"), body=b.name, key_prefix=b.code, source=src,
                                           doc_type=DocumentType.OTHER_BOARD.value)
            n_meet += len(meetings)
            conn.executemany(
                "INSERT INTO board_meetings VALUES (?,?,?,?,?,?,?) ON CONFLICT(meeting_key) DO UPDATE SET "
                "meeting_date=excluded.meeting_date, title=excluded.title, cancelled=excluded.cancelled, "
                "doc_count=excluded.doc_count, audio_count=excluded.audio_count",
                [(k, b.name, d, t, c, n, a) for k, d, t, c, n, a in meetings])
            conn.executemany("INSERT OR IGNORE INTO remote_documents (url, source, meeting_date, meeting_id, "
                             "meeting_title, doc_type, title, status) VALUES (?,?,?,?,?,?,?,?)", docs)
            conn.commit()
        from boc_config import get_settings
        if get_settings().fetch_board_attachments:
            conn.execute("UPDATE remote_documents SET status = 'pending', error = NULL WHERE source = ? AND "
                         "status = 'skipped' AND title LIKE ?", (src, f"{b.name} attachment:%"))
        else:
            for url, title in conn.execute("SELECT url, title FROM remote_documents WHERE source = ? AND status IN "
                                           "('pending', 'skipped') AND title LIKE ?",
                                           (src, f"{b.name} attachment:%")).fetchall():
                if not keep_attachment(title.split(": ", 1)[-1]):
                    conn.execute("UPDATE remote_documents SET status = 'skipped', error = ? WHERE url = ?",
                                 (SKIP_REASON, url))
        if get_settings().fetch_drawings:
            conn.execute("UPDATE remote_documents SET status = 'pending', error = NULL WHERE source = ? AND "
                         "status = 'skipped' AND (error IS NULL OR error NOT LIKE ?)",
                         (src, "a property application's papers%"))
        conn.commit()
        after = conn.execute("SELECT COUNT(*) FROM remote_documents WHERE source = ?", (src,)).fetchone()[0]
        out[b.name] = {"meetings": n_meet, "new_links": after - before}
    return out


# ---------------------------------------------------------------------------
# Sentences naming the Board of Commissioners or one of its members
# ---------------------------------------------------------------------------

SURNAMES = {"COCCHIOLA": "Cocchiola", "EVANS": "Evans", "KELLY": "Kelly", "ORECHIO": "Orechio",
            "PETRACCO": "Petracco", "ROGERS": "Rogers", "SCARPELLI": "Scarpelli", "TUCCI": "Tucci"}
_NAMES = "|".join(SURNAMES.values())
# 'Commissioner Tucci', 'Comm. Evans', 'Mayor Joseph P. Scarpelli', 'COMMISSIONER EVANS'; the title and the surname
# in any case, a first name only capitalized (so 'the Commissioner and Kelly Street' is not a mention)
_MEMBER = re.compile(r"\b(?P<title>(?i:Commissioner|Comm\.|Mayor))\s+(?:[A-Z][A-Za-z]{1,10}\.?\s+(?:[A-Z]\.\s+)?)?"
                     r"(?P<name>(?i:" + _NAMES + r"))\b")
# 'Commissioners Petracco and Tucci' (HPC, 2025-05-15)
_MEMBERS = re.compile(r"\bCommissioners\s+(?P<names>(?:" + _NAMES + r")(?:\s*,\s*(?:" + _NAMES + r"))*\s*,?\s*and\s+(?:"
                      + _NAMES + r"))\b")
# the Board itself; a bare 'the Commissioners' too ('until after the Commissioners pass an Ordinance', Rent Leveling
# Board, 2025-04-10), but not 'Commissioners Petracco and Tucci' (members), nor a bare 'Commissioners' before any
# name (another commission's own members), nor 'Commission Chambers' (a room)
_BOARD = re.compile(r"\b(?P<title>Board\s+of\s+Commissioners|BOARD\s+OF\s+COMMISSIONERS|Township\s+Commissioners|"
                    r"Nutley\s+Commissioners|BOC|Commissioners(?!\s+[A-Z][a-z]))\b")
# sentence ends: a period, ? or ! followed by a space and a capital, never after an honorific or an initial
_SENT_END = re.compile(r"(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bDr)(?<!\bSt)(?<!\bNo)(?<!\bComm)(?<!\b[A-Z])[.?!](?=\s+[A-Z(\"'])")


# a list item starting a line: a bullet ('•', '▪', an outline 'o'), '2.', 'iv.', 'b)' or 'V.'
_LIST_MARK = r"(?:[•▪◦●■➢]|o\b|\(?\d{1,2}[.)]|\(?[a-z][.)]|\(?[ivx]{1,4}[.)]|[IVX]{1,4}\.)"
_ITEM = re.compile(r"\n[ \t]*(?=" + _LIST_MARK + r"\s)")
_MARKER = re.compile(r"^" + _LIST_MARK + r"\s+")


def sentences(text: str) -> list[str]:
    """The page's text cut into list items (minutes are often bulleted) and then sentences, whitespace collapsed;
    a run without a stop is cut at 600 characters."""
    out: list[str] = []
    for item in _ITEM.split(text or ""):
        flat = _MARKER.sub("", re.sub(r"\s+", " ", item).strip())     # the bullet or number is not part of a quote
        start = 0
        for m in _SENT_END.finditer(flat):
            out.append(flat[start:m.end()].strip())
            start = m.end()
        out.append(flat[start:].strip())
    cut: list[str] = []
    for s in filter(None, out):
        while len(s) > 600:
            i = s.rfind(" ", 0, 600)
            cut.append(s[: i if i > 200 else 600])
            s = s[i if i > 200 else 600:].strip()
        cut.append(s)
    return cut


def mentions(source_file: str, meeting_date: str | None, board: str,
             pages: list[tuple[int, str]]) -> list[tuple]:
    """Rows for ``board_mentions`` from one file's pages."""
    rows: list[tuple] = []
    seen: set[tuple] = set()
    for pg, text in pages:
        for s in sentences(text):
            named = [(m.group("name").upper(), "Mayor" if m.group("title").lower() == "mayor" else "Commissioner")
                     for m in _MEMBER.finditer(s)]
            named += [(n.upper(), "Commissioners") for m in _MEMBERS.finditer(s)
                      for n in re.findall(_NAMES, m.group("names"))]
            for key, title in named:
                k = (pg, "member", key, s)
                if k not in seen:
                    seen.add(k)
                    rows.append((source_file, pg, meeting_date, board, "member", key, title, s))
            m = _BOARD.search(s)
            if m:
                k = (pg, "board", "", s)
                if k not in seen:
                    seen.add(k)
                    rows.append((source_file, pg, meeting_date, board, "board", "", re.sub(r"\s+", " ", m.group(1)), s))
    return rows


def build_mentions(conn: sqlite3.Connection) -> int:
    """Re-read every stored other-board file (copies of another file are skipped); returns the rows written."""
    conn.execute("DROP TABLE IF EXISTS board_mentions")
    conn.executescript(SCHEMA)
    has_copies = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'document_copies'").fetchone()
    files = conn.execute(
        "SELECT source_file, meeting_date, title FROM processed_files WHERE document_type = ?"
        + (" AND source_file NOT IN (SELECT source_file FROM document_copies)" if has_copies else "")
        + " ORDER BY meeting_date, source_file", (DocumentType.OTHER_BOARD.value,)).fetchall()
    n = 0
    for src, md, title in files:
        board = board_of(title or "") or "Other board"
        pages = conn.execute("SELECT page_number, text FROM pages WHERE source_file = ? ORDER BY page_number",
                             (src,)).fetchall()
        rows = mentions(src, md, board, pages)
        conn.executemany("INSERT OR IGNORE INTO board_mentions VALUES (?,?,?,?,?,?,?,?)", rows)
        n += len(rows)
    conn.commit()
    return conn.execute("SELECT COUNT(*) FROM board_mentions").fetchone()[0] if n else 0


def sync(conn: sqlite3.Connection, years: list[int] | None = None, ingest: bool = True) -> dict:
    """Discover, download what is new, and ingest it (every listed year unless ``years`` is given)."""
    from boc_ingest import ingest_all
    from boc_scrape import download_pending
    out: dict = {"discover": discover(conn, years)}
    out["download"] = download_pending(conn)
    if ingest:
        out["ingest"] = ingest_all(types={DocumentType.OTHER_BOARD.value})
    out["mentions"] = build_mentions(conn)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--discover-only", action="store_true")
    ap.add_argument("--years", nargs="*", type=int)
    ap.add_argument("--mentions-only", action="store_true", help="only re-read the mentions from stored text")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    conn = connect()
    if args.mentions_only:
        print({"mentions": build_mentions(conn)})
    elif args.discover_only:
        print(discover(conn, args.years))
    else:
        print(sync(conn, args.years))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
