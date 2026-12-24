"""Re-posted copies are counted once; different documents that share wording are never merged."""

from __future__ import annotations

import sqlite3

import boc_dedupe
from boc_db import SCHEMA
from boc_rag import FTS_SCHEMA


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA + FTS_SCHEMA)
    return conn


def _file(conn, src, date, dtype, pages: list[str]) -> None:
    conn.execute("INSERT INTO processed_files (sha256, source_file, meeting_date, document_type, title, page_count,"
                 " ocr_pages) VALUES (?,?,?,?,?,?,0)", (src * 2, src, date, dtype, src, len(pages)))
    conn.executemany("INSERT INTO pages VALUES (?,?,?,0)", [(src, i, t) for i, t in enumerate(pages, start=1)])
    conn.execute("INSERT INTO chunks (chunk_id, source_file, page_number, page_end, meeting_date, document_type,"
                 " text) VALUES (?,?,1,1,?,?,?)", (src + "-0", src, date, dtype, pages[0]))


SALARY = ("ORDINANCE NO. {n} INTRODUCED BY: COMMISSIONER THOMAS J. EVANS AN ORDINANCE TO FIX THE SALARIES OF "
          "CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX, STATE OF NEW JERSEY, "
          "EFFECTIVE JANUARY 1, {y}. BE IT ORDAINED BY THE BOARD OF COMMISSIONERS OF THE TOWNSHIP OF NUTLEY "
          "that the salaries of certain officers and employees shall be as follows: Director of Public Affairs "
          "$2,250.00 $2,250.00 Health Officer $90,000.00 $150,000.00 Keyboarding Clerk 1 $30,000.00 $100,000.00")

# laid out as the forms are: the "Introduced by" and "Seconded by ... No." lines are separate lines in every packet
PACKET = ("Resolution\nIntroduced by: Commissioner Tucci Date: January 5, 2016\nSeconded by: Commissioner Evans "
          "No. {n}-16\nWHEREAS the "
          "Township of Nutley requires the purchase of road salt for the winter season and the vendor has been "
          "selected under the state contract; NOW THEREFORE BE IT RESOLVED by the Board of Commissioners of the "
          "Township of Nutley that the purchase is approved in an amount not to exceed ten thousand dollars "
          "and the Chief Financial Officer is authorized to issue payment upon delivery and inspection {x}")


def test_adopt_file_repeating_intro_is_a_copy_of_the_earlier_posting():
    conn = _db()
    text = SALARY.format(n=3620, y=2026)
    _file(conn, "2026-08-04_ordinance_Ord_3620_Intro.pdf", "2026-08-04", "ordinance", [text])
    _file(conn, "2026-08-18_ordinance_Ord_3620_Adopt.pdf", "2026-08-18", "ordinance", [text])
    copies = boc_dedupe.find_copies(conn)
    assert copies == [("2026-08-18_ordinance_Ord_3620_Adopt.pdf", "2026-08-04_ordinance_Ord_3620_Intro.pdf",
                       1.0, "identical_text")]
    stats = boc_dedupe.mark_copies(conn, copies)
    assert stats["chunks_removed"] == 1
    assert conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0] == 2          # what was posted is kept
    assert conn.execute("SELECT chunk_id FROM chunk_tombstones").fetchall() == [("2026-08-18_ordinance_Ord_3620_Adopt.pdf-0",)]


def test_similar_ordinances_are_never_merged():
    conn = _db()
    _file(conn, "2017-07-05_ordinance_Ord_3364_Intro.pdf", "2017-07-05", "ordinance", [SALARY.format(n=3364, y=2017)])
    _file(conn, "2017-07-05_ordinance_Ord_3365_Intro.pdf", "2017-07-05", "ordinance", [SALARY.format(n=3365, y=2018)])
    assert boc_dedupe.find_copies(conn) == []


def test_portal_and_archive_scans_of_one_packet_match_despite_ocr_noise():
    conn = _db()
    a = [PACKET.format(n=101, x="dated January 5"), PACKET.format(n=102, x="dated January 5")]
    b = [PACKET.format(n=101, x="dat ed Ja nuary S").replace("purchase is", "purchasc is"),
         PACKET.format(n=102, x="dated Janu ary 5").replace("Financial", "Financia l")]
    _file(conn, "2016-01-05_resolution_BOC_Resolutions_-_1-5-16.pdf", "2016-01-05", "resolution", a)
    _file(conn, "2016-01-05_resolution_Resolutions.pdf", "2016-01-05", "resolution", b)
    copies = boc_dedupe.find_copies(conn)
    assert len(copies) == 1 and copies[0][3] == "same_packet_ocr"


def test_packets_with_different_resolution_numbers_are_not_copies():
    conn = _db()
    _file(conn, "2016-01-05_resolution_A.pdf", "2016-01-05", "resolution", [PACKET.format(n=101, x="")])
    _file(conn, "2016-01-05_resolution_B.pdf", "2016-01-05", "resolution", [PACKET.format(n=105, x="")])
    assert boc_dedupe.find_copies(conn) == []


def _vote(conn, src, who, vote, measure="RES 1-16", date="2016-01-05"):
    conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary,"
                 " commissioner, vote, action, roll_call_seq, measure_match, vote_basis) "
                 "VALUES (?,1,?,?,'',?,?,'adoption',1,'certified_record','certified_grid')",
                 (src, date, measure, who, vote))


def test_two_readings_of_one_certified_form_become_one_and_disagreement_is_not_guessed():
    conn = _db()
    for src, dtype in (("packet.pdf", "resolution"), ("archive.pdf", "resolution"), ("minutes.pdf", "minutes")):
        conn.execute("INSERT INTO processed_files (sha256, source_file, meeting_date, document_type, page_count,"
                     " ocr_pages) VALUES (?,?,'2016-01-05',?,1,0)", (src, src, dtype))
    for who in ("EVANS", "TUCCI", "PETRACCO"):
        _vote(conn, "packet.pdf", who, "AYE")
    for who, v in (("EVANS", "AYE"), ("TUCCI", "NAY"), ("PETRACCO", "AYE"), ("ROGERS", "AYE")):
        _vote(conn, "archive.pdf", who, v)
    _vote(conn, "minutes.pdf", "SCARPELLI", "ABSENT")
    stats = boc_dedupe.dedupe_certified_votes(conn)
    rows = conn.execute("SELECT commissioner, vote, source_file FROM votes ORDER BY commissioner").fetchall()
    assert rows == [("EVANS", "AYE", "archive.pdf"), ("PETRACCO", "AYE", "archive.pdf"),
                    ("ROGERS", "AYE", "archive.pdf"), ("SCARPELLI", "ABSENT", "minutes.pdf")]
    exc = conn.execute("SELECT commissioner, reason, raw_text FROM vote_exceptions").fetchall()
    assert [(e[0], e[1]) for e in exc] == [("TUCCI", "source_conflict")]
    assert "packet.pdf: AYE" in exc[0][2] and "archive.pdf: NAY" in exc[0][2]
    assert stats["conflicts"] == 1 and stats["dates"] == ["2016-01-05"]
    # running it again changes nothing and does not repeat the exception
    boc_dedupe.dedupe_certified_votes(conn)
    assert conn.execute("SELECT COUNT(*) FROM vote_exceptions").fetchone()[0] == 1


def test_minutes_also_posted_behind_another_meetings_agenda_link_are_one_copy():
    """The 'Agenda' link of February 16, 2010 serves the February 2, 2010 minutes, scanned a second time; the file posted
    as what it is stays, and its votes are counted once."""
    conn = _db()
    body = [f"MEETING MINUTES February 2, 2010 page {i}. " + PACKET.format(n=20 + i, x="as certified by the clerk")
            for i in range(1, 5)]
    rescanned = [t.replace("approved in an amount", "approved in an arnount", 1) for t in body]
    _file(conn, "2010-02-16_agenda_Agenda_16ac14.pdf", "2010-02-02", "minutes", rescanned)
    _file(conn, "2010-02-02_minutes_Minutes_3f7305.pdf", "2010-02-02", "minutes", body)
    copies = boc_dedupe.find_copies(conn)
    assert [(c[0], c[1]) for c in copies] == [("2010-02-16_agenda_Agenda_16ac14.pdf", "2010-02-02_minutes_Minutes_3f7305.pdf")]


def test_roll_calls_read_from_a_second_copy_of_the_minutes_are_not_counted_twice():
    # the Feb 2, 2010 minutes are also behind the "Agenda" link of Feb 16, 2010; votes stored from the second file
    # before it was known to be a copy must go, and the kept file's stay
    conn = _db()
    text = " ".join(f"No. {n}-10 Introduced by Commissioner Tucci, seconded by Commissioner Evans. All ayes on a roll "
                    f"call vote. Resolution number {n} concerns item {n * 7} of the calendar." for n in range(30, 60))
    _file(conn, "2010-02-02_minutes_Minutes_3f.pdf", "2010-02-02", "minutes", [text])
    _file(conn, "2010-02-16_agenda_Agenda_16.pdf", "2010-02-16", "minutes", [text])
    for src in ("2010-02-02_minutes_Minutes_3f.pdf", "2010-02-16_agenda_Agenda_16.pdf"):
        conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner,"
                     " vote, action, roll_call_seq, measure_match, vote_basis) VALUES (?,1,'2010-02-02','RES 33-10','',"
                     "'TUCCI','AYE','adoption',1,'minutes_record','minutes_summary')", (src,))
    stats = boc_dedupe.mark_copies(conn, boc_dedupe.find_copies(conn))
    assert stats["minutes_votes_removed"] == 1
    assert conn.execute("SELECT source_file FROM votes").fetchall() == [("2010-02-02_minutes_Minutes_3f.pdf",)]


def test_what_a_file_blacks_out_is_not_read():
    """The bid tally for tree removal (posted by the Township) covers numbers with black pen strokes 24 points wide; its text
    layer still holds them. A signature's thin stroke or a highlighter covers nothing."""
    from boc_pdf import _blacked_out

    class Page:
        def __init__(self, *annots):
            self.annots = [{"x0": 0, "x1": 9, "top": 0, "bottom": 9, "data": a} for a in annots]
    ink = {"Subtype": "/'Ink'", "C": [0, 0, 0], "BS": {"W": 24}}
    assert len(_blacked_out(Page(ink))) == 1
    assert not _blacked_out(Page({**ink, "BS": {"W": 1}}, {**ink, "C": [1, 0.9, 0.4]}, {**ink, "Subtype": "/'Link'"}, {"Subtype": "/'Ink'"}))
