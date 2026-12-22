"""The Township's other boards (boc_boards.py): their calendars are read like the Planning Board's, residents'
property applications are listed but never fetched, and only sentences naming the Board of Commissioners, or a
commissioner or the Mayor by title, are kept as mentions. Nothing here reaches the Board's vote ledger or counts."""
import sqlite3

import boc_boards as bb
from boc_models import OTHER_BODY_SQL, OTHER_BODY_TYPES


def _a(href: str, text: str) -> str:
    return f'<a href="{href}">{text}</a>'


def test_a_board_listing_is_stored_under_its_own_name_type_and_key():
    items = [{"id": 5001, "start_date_short": "2024-11-18", "title": "",
              "agenda_links": [_a("https://example.org/a.pdf", "ZBA Agenda 11-18-24.pdf")],
              "minute_links": [_a("https://example.org/m.pdf", "ZBA Minutes 11-18-24.pdf")],
              "attachment_links": [_a("https://example.org/p.pdf", "10 White Terrace.pdf")]}]
    meetings, docs = bb.parse_listing(items, body="Zoning Board of Adjustment", key_prefix="zb", source="portal_zb",
                                      doc_type="other_board")
    assert meetings == [("zb:5001", "2024-11-18", "Zoning Board of Adjustment Meeting", 0, 3, 0)]
    assert [(d[1], d[3], d[5], d[6]) for d in docs] == [
        ("portal_zb", "zb:5001", "other_board", "Zoning Board of Adjustment agenda: ZBA Agenda 11-18-24.pdf"),
        ("portal_zb", "zb:5001", "other_board", "Zoning Board of Adjustment minutes: ZBA Minutes 11-18-24.pdf"),
        ("portal_zb", "zb:5001", "other_board", "Zoning Board of Adjustment attachment: 10 White Terrace.pdf")]
    assert bb.board_of(docs[1][6]) == "Zoning Board of Adjustment"
    assert bb.board_of("Planning Board minutes: x.pdf") is None


def test_property_applications_are_not_fetched_but_board_papers_are():
    for keep in ("RLB Minutes - 10-8-26.pdf", "UN Monument Application.pdf", "Resolution 2024-3.pdf",
                 "Engineer's Report.pdf"):
        assert bb.keep_attachment(keep), keep
    for skip in ("33 Forest Avenue.pdf", "2 Kenzel Avenue - 6.21.21 ZBA Application.pdf",
                 "Revised Fence Options 36 Prospect St.pdf", "111 Alexander Avenue Scanned ZBA Application.pdf"):
        assert not bb.keep_attachment(skip), skip


def test_sentences_are_not_cut_after_an_honorific_or_an_initial():
    s = bb.sentences("Mr. Smith asked about the fence. Commissioner Thomas J. Evans was present.\nThe Board of "
                     "Commissioners will be advised. Dr. Jones agreed")
    assert s == ["Mr. Smith asked about the fence.", "Commissioner Thomas J. Evans was present.",
                 "The Board of Commissioners will be advised.", "Dr. Jones agreed"]
    assert all(len(x) <= 600 for x in bb.sentences("word " * 400))


def test_only_titled_members_and_the_board_are_mentions():
    pages = [(1, "Commissioner Tucci, liaison to the Board, was present. Mr. Kelly, the applicant's architect, "
                 "testified. The property is on Kelly Street. Mayor Joseph P. Scarpelli sent a letter."),
             (2, "The matter will be referred to the Board of Commissioners. COMMISSIONER EVANS spoke.")]
    rows = bb.mentions("zb.pdf", "2023-05-15", "Zoning Board of Adjustment", pages)
    got = [(r[1], r[4], r[5], r[6]) for r in rows]
    assert got == [(1, "member", "TUCCI", "Commissioner"), (1, "member", "SCARPELLI", "Mayor"),
                   (2, "board", "", "Board of Commissioners"), (2, "member", "EVANS", "Commissioner")]
    assert rows[0][7] == "Commissioner Tucci, liaison to the Board, was present."
    assert not [r for r in rows if r[5] == "KELLY"]                 # a private Mr. Kelly and Kelly Street are not


def test_plural_titles_name_each_member_and_a_bare_commissioners_is_the_board():
    pages = [(1, "Mr. Levendusky sent an email to Commissioners Petracco and Tucci to set up a meeting. "
                 "Mr. Salvador Scarpelli reported that the Commissioners are looking to amend the sewage code. "
                 "The meeting was held in the Commission Chambers.")]
    rows = bb.mentions("x.pdf", "2025-05-15", "Rent Leveling Board", pages)
    assert [(r[4], r[5], r[6]) for r in rows] == [("member", "PETRACCO", "Commissioners"),
                                                  ("member", "TUCCI", "Commissioners"),
                                                  ("board", "", "Commissioners")]
    assert rows[2][7].startswith("Mr. Salvador Scarpelli reported")   # a board member, not Commissioner Scarpelli
    assert not [r for r in rows if r[5] == "SCARPELLI"]


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE processed_files (sha256 TEXT, source_file TEXT PRIMARY KEY, source_url TEXT, meeting_date TEXT,
            document_type TEXT, title TEXT, page_count INTEGER, ocr_pages INTEGER, doc_format TEXT);
        CREATE TABLE pages (source_file TEXT, page_number INTEGER, text TEXT, ocr INTEGER);
        CREATE TABLE document_copies (source_file TEXT PRIMARY KEY, same_as TEXT);
        CREATE TABLE votes (source_file TEXT, meeting_date TEXT, measure_id TEXT, commissioner TEXT, vote TEXT);
    """)
    conn.executemany("INSERT INTO processed_files VALUES (?,?,NULL,?,?,?,1,0,'text')", [
        ("a", "zb.pdf", "2023-05-15", "other_board", "Zoning Board of Adjustment minutes: ZBA Minutes 5-15-23.pdf"),
        ("b", "zb_copy.pdf", "2023-05-15", "other_board", "Zoning Board of Adjustment minutes: copy.pdf"),
        ("c", "hpc.pdf", "2022-05-19", "other_board", "Historic Preservation Commission minutes: HPC 5-19-22.pdf"),
        ("d", "boc.pdf", "2023-05-16", "minutes", "Minutes")])
    text = "Commissioner Tucci was present. The Board of Commissioners adopted the plan."
    conn.executemany("INSERT INTO pages VALUES (?,1,?,0)", [("zb.pdf", text), ("zb_copy.pdf", text),
                                                           ("hpc.pdf", "Mayor Kelly attended."), ("boc.pdf", text)])
    conn.execute("INSERT INTO document_copies VALUES ('zb_copy.pdf', 'zb.pdf')")
    return conn


def test_mentions_are_rebuilt_from_other_boards_only_and_never_doubled():
    conn = _db()
    assert bb.build_mentions(conn) == 3
    assert bb.build_mentions(conn) == 3                    # rebuilt whole, never doubled
    rows = conn.execute("SELECT source_file, board, kind, member_key FROM board_mentions ORDER BY 1, 3").fetchall()
    assert rows == [("hpc.pdf", "Historic Preservation Commission", "member", "KELLY"),
                    ("zb.pdf", "Zoning Board of Adjustment", "board", ""),
                    ("zb.pdf", "Zoning Board of Adjustment", "member", "TUCCI")]
    assert conn.execute("SELECT COUNT(*) FROM votes").fetchone()[0] == 0


def test_other_bodies_are_one_exclusion_list():
    assert set(OTHER_BODY_TYPES) == {"planning_board", "other_board"}
    assert OTHER_BODY_SQL == "('planning_board', 'other_board')"
