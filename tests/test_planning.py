"""The Planning Board's records (boc_planning.py): its calendar listing, and the Mayor's and the commissioner's lines
in its minutes. Its roll calls are kept in their own table and never reach the Board of Commissioners' vote ledger;
the other Planning Board members are private citizens and are not stored."""
import sqlite3

import boc_planning as bp

KEYS = ["EVANS", "SCARPELLI", "TUCCI", "KELLY", "PETRACCO", "ROGERS", "COCCHIOLA", "ORECHIO"]


def _a(href: str, text: str) -> str:
    return f'<a href="{href}">{text}</a>'


def test_a_calendar_listing_gives_meetings_and_files_and_skips_drawings():
    items = [{"id": 94038, "start_date_short": "2025-08-27", "title": "Special Planning Board Meeting",
              "agenda_links": [_a("https://example.org/a.pdf", "PB Agenda - 8-27-25.pdf")],
              "minute_links": [_a("https://example.org/m.pdf", "PB Minutes - 8-27-25.pdf")],
              "attachment_links": [_a("https://example.org/p.pdf", "Diamond Springs - Submission Site Plan 11-14-23.pdf"),
                                   _a("https://example.org/r.pdf", "777-789 Bloomfield Avenue - Engineering Review Letter.pdf")],
              "audio_links": [_a("https://example.org/x.mp3", "Audio")],
              "calendar_links": [_a("https://example.org/cal", "Add")]},
             {"id": 1, "start_date_short": "2016-02-03", "title": "Planning Board Meeting - CANCELLED"}]
    meetings, docs = bp.parse_listing(items)
    assert meetings == [("pb:94038", "2025-08-27", "Special Planning Board Meeting", 0, 4, 1),
                        ("pb:1", "2016-02-03", "Planning Board Meeting - CANCELLED", 1, 0, 0)]
    assert [(d[6], d[7]) for d in docs] == [
        ("Planning Board agenda: PB Agenda - 8-27-25.pdf", "pending"),
        ("Planning Board minutes: PB Minutes - 8-27-25.pdf", "pending"),
        ("Planning Board attachment: Diamond Springs - Submission Site Plan 11-14-23.pdf", "skipped"),
        ("Planning Board attachment: 777-789 Bloomfield Avenue - Engineering Review Letter.pdf", "pending")]
    assert {d[5] for d in docs} == {"planning_board"} and {d[3] for d in docs} == {"pb:94038"}


def test_drawings_are_told_from_reports():
    assert bp.drawing("Diamond Springs - Submission Site Plan 11-14-23.pdf")
    assert bp.drawing("Architectural Elevations.pdf")
    for t in ("Windsor Place Investigation Study.pdf", "536-544 Washington Avenue - SECOND PLANNING REVIEW 8-3-26.pdf",
              "EXHIBIT LIST.pdf", "Exhibit and Witness List.pdf"):
        assert not bp.drawing(t), t


def test_answers_are_normalized():
    cases = {"present": "PRESENT", "Remote Present": "PRESENT", "Excused": "EXCUSED", "absent": "ABSENT",
             "not present": "ABSENT", "Yes": "YES", "aye": "YES", "Approved": "YES", "Remote Approved": "YES",
             "No": "NO", "nay": "NO", "Abstained": "ABSTAIN", "Recused": "RECUSED"}
    for raw, want in cases.items():
        assert bp.normalize_answer(raw) == want, raw


MINUTES_P1 = """TOWNSHIP OF NUTLEY
PLANNING BOARD MEETING MINUTES
Wednesday, April 2, 2025
Roll Call
./ Mr. Malfitano - Excused
yMr. Del Tufo, Secretary - Present
rp
Mr. Koribanick, Mayor's Designee -- Present
Mr. Kozyra -- Excused -- Diane McGovern, Esq. covered
CommissionerScarpelli- Present (via Zoom)
r44ayor Kelly - Present
Mr. Contella, Alternate - Present (sat for Malfitano)
Meeting Minutes
The Meeting Minutes for the March 19, 2025 meeting were accepted by the Board.
Site Plan Approval - 382 Franklin Avenue
Mayor Scarpelli said no
The proceedings in this matter were voice recorded. The recital of facts in the Minutes is not intended to be all-
inclusive but is a summary and highlight of the complete record made before the Planning Board.
1"""

MINUTES_P2 = """A motion was made and passed to accept the application with the stipulations.
Mr. Del Tufo -- Yes
Mr. Koribanick -- Yes
Commissioner Scarpelli -- Yes (as to Form)
Mayor Kelly - No
Mr. Contella, Yes
Old Business
None"""


def test_the_mayor_and_commissioner_lines_are_read_and_no_one_else_is_kept():
    rows = bp.member_records("pb.pdf", "2025-04-02", [(1, MINUTES_P1), (2, MINUTES_P2)], KEYS)
    got = [(r[1], r[4], r[5], r[6], r[7], r[8]) for r in rows]
    assert got == [(1, "attendance", "SCARPELLI", "Commissioner", "PRESENT", "via Zoom"),
                   (1, "attendance", "KELLY", "Mayor", "PRESENT", ""),
                   (2, "vote", "SCARPELLI", "Commissioner", "YES", "as to Form"),
                   (2, "vote", "KELLY", "Mayor", "NO", "")]
    vote = rows[3]
    assert vote[10] == "Site Plan Approval - 382 Franklin Avenue"           # the heading above the vote
    assert vote[11].startswith("A motion was made and passed to accept the application")
    assert vote[13] == 5 and vote[14] == "YES 4, NO 1"                       # every member's answer counted
    assert vote[15] == 1          # the member the roll call names as the Mayor's designee voted with the Mayor
    assert rows[2][15] == 0       # only the Mayor's line carries that flag
    # the private members' names are not stored anywhere in the rows
    assert not any("Koribanick" in str(x) or "Del Tufo" in str(x) for r in rows for x in r[:10])


def test_a_heading_is_a_property_or_an_application_not_a_sentence():
    for t in ("293Prospect Street Subdivision", "Hearing - Major Subdivision Application", "111 Ideation Way (Modern Meadow)",
              "Site Plan Approval - 382 Franklin Avenue", "Ordinance No. 3608"):
        assert bp._heading(t), t
    for t in ("A2 ~-- Notice of Hearing", 'not included in the February application and she replied, "Correct."',
              "the First Amendment to the Redevelopment Agreement. The existing Redevelopment",
              "Mr. Arcuti made a motion to approve the Clover Street subdivision"):
        assert not bp._heading(t), t


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE processed_files (sha256 TEXT, source_file TEXT PRIMARY KEY, source_url TEXT, meeting_date TEXT,
            document_type TEXT, title TEXT, page_count INTEGER, ocr_pages INTEGER, doc_format TEXT);
        CREATE TABLE pages (source_file TEXT, page_number INTEGER, text TEXT, ocr INTEGER);
        CREATE TABLE member_terms (member_key TEXT, person TEXT, start_date TEXT, end_date TEXT, source_file TEXT,
            page_number INTEGER, quote TEXT);
        CREATE TABLE votes (source_file TEXT, meeting_date TEXT, measure_id TEXT, commissioner TEXT, vote TEXT);
    """)
    for k in KEYS:
        conn.execute("INSERT INTO member_terms VALUES (?,?,NULL,NULL,'x.pdf',1,'')", (k, k.title()))
    conn.execute("INSERT INTO processed_files VALUES ('a','pb.pdf',NULL,'2025-04-02','planning_board',"
                 "'Planning Board minutes: PB Minutes - 4-2-25.pdf',2,0,'text')")
    conn.execute("INSERT INTO processed_files VALUES ('b','ag.pdf',NULL,'2025-04-02','planning_board',"
                 "'Planning Board agenda: PB Agenda - 4-2-25.pdf',1,0,'text')")
    conn.executemany("INSERT INTO pages VALUES (?,?,?,0)", [("pb.pdf", 1, MINUTES_P1), ("pb.pdf", 2, MINUTES_P2),
                                                           ("ag.pdf", 1, MINUTES_P2)])
    return conn


def test_the_table_is_rebuilt_from_minutes_only_and_the_vote_ledger_is_untouched():
    conn = _db()
    assert bp.build_member_records(conn) == 4
    assert bp.build_member_records(conn) == 4                  # rebuilt whole, never doubled
    assert conn.execute("SELECT COUNT(DISTINCT source_file) FROM pb_member_records").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM votes").fetchone()[0] == 0
    assert conn.execute("SELECT kind, answer FROM pb_member_records WHERE member_key = 'KELLY' ORDER BY block_seq"
                        ).fetchall() == [("attendance", "PRESENT"), ("vote", "NO")]
