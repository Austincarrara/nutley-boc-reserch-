"""Sittings inside one minutes file, typed sections in transcripts, filed-form numbers and grid columns."""

from __future__ import annotations

import datetime as dt
import re
import sqlite3
from pathlib import Path

import pytest

from boc_members import ALL_KEYS, TERMS, grid_roster, person_on, roster_on
from boc_models import PageText
from boc_votes import (_TM_CONTINUED, build_transcript_votes, build_typed_minutes_votes, form_number,
                       merge_typed_sections, resolve_grid_columns, split_sittings, surname, title_session_date,
                       typed_sections, attachment_measures)

D = dt.date


def P(n: int, text: str) -> PageText:
    return PageText(page_number=n, text=text, ocr=False)


ROLL = ("MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
        "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
        "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
        "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
        "MADAM CLERK: Mayor Cocchiola?\nMAYOR COCCHIOLA: Aye.\n")


# --- sittings -----------------------------------------------------------------------------------

def test_dated_running_header_starts_a_later_sitting():
    pages = [P(1, "Board of Commissioners Public Meeting 3/16/10\ntext"),
             P(2, "Board of Commissioners Public Meeting 3/23/10\ntext"),
             P(3, "Board of Commissioners Public Meeting 3/30/10\ntext")]
    segs = split_sittings(pages, D(2010, 3, 16))
    assert [(d, [p.page_number for p in ps]) for d, ps in segs] == [
        (D(2010, 3, 16), [1]), (D(2010, 3, 23), [2]), (D(2010, 3, 30), [3])]


def test_recording_note_splits_a_page_and_later_statement_does_not_move_it():
    pages = [P(1, "MAYOR SCARPELLI: Merry Christmas, everybody.\n(Meeting continued to 12/20/18)\n"
                  "(Recording of 12/20/18 meeting begins)\nTHE CLERK: -- Rogers."),
             P(2, "THE CLERK: I'd just like to add for the record that today is Thursday,\n"
                  "December 20th, 2018. ... this continued meeting was announced on December 18th, 2018.")]
    segs = split_sittings(pages, D(2018, 12, 18))
    assert [d for d, _ in segs] == [D(2018, 12, 18), D(2018, 12, 20)]
    assert segs[0][1][0].text.endswith("(Meeting continued to 12/20/18)\n")
    assert segs[1][1][0].text.startswith("(Recording of 12/20/18 meeting begins)")
    assert segs[1][1][0].page_number == 1 and segs[1][1][1].page_number == 2


def test_clerk_statement_starts_at_the_break_note_before_it():
    pages = [P(37, "MADAM CLERK: So this meeting will be continued Friday March 18th at 9 a.m.\n"
                   "MAYOR PETRACCO: That concludes our business.\n(Additional audio)\nMAYOR PETRACCO: I'm ready.\n"
                   "MADAM CLERK: Okay. Today is Friday, March 18th, 2016, 9 a.m. This is a continued meeting from")]
    segs = split_sittings(pages, D(2016, 3, 15))
    assert [d for d, _ in segs] == [D(2016, 3, 15), D(2016, 3, 18)]
    assert segs[1][1][0].text.startswith("(Additional audio)")


def test_cover_date_alone_is_not_a_sitting():
    # a court reporter dated the cover the day after the meeting (12-2-25 held Tuesday, December 2nd)
    pages = [P(1, "In The Matter Of:\nIn Re; Nutley Board of Commissioners\nTranscript of Proceedings\nDecember 3, 2025"),
             P(3, "MADAM CLERK: Board of Commissioners Public Meeting Agenda for Tuesday, December 2nd, 2025.")]
    assert [d for d, _ in split_sittings(pages, D(2025, 12, 2))] == [D(2025, 12, 2)]


def test_cover_then_clerk_calls_it_continued():
    pages = [P(84, "TOWNSHIP OF NUTLEY, NEW JERSEY\nBOARD OF COMMISSIONERS\nPUBLIC MEETING TRANSCRIPT OF\n"
                   "PROCEEDINGS :\nMarch 22, 2013\n9:05 a.m.\nBEFORE:"),
             P(85, "MADAM CLERK: Good morning, everyone. This is a\ncontinued meeting of a regular meeting held Tuesday,\n"
                   "March 19th. Today is Friday, March 22, 2013.")]
    assert [d for d, _ in split_sittings(pages, D(2013, 3, 19))] == [D(2013, 3, 22)]


def test_sittings_only_move_forward():
    # the reporter reused the 1-20-2012 header for the January 25 sitting
    pages = [P(55, "TOWNSHIP OF NUTLEY PUBLIC MEETING 1-20-2012\ntext"),
             P(80, "PUBLIC MEETING\nJanuary 25th, 2012\nBEFORE:"),
             P(81, "TOWNSHIP OF NUTLEY PUBLIC MEETING 1-20-2012\nMADAM CLERK: Wednesday, January\n"
                   "25th, 2012. This is a continued meeting of a\ncontinued meeting held on January 20th, 2012.")]
    assert [d for d, _ in split_sittings(pages, D(2012, 1, 17))] == [D(2012, 1, 20), D(2012, 1, 25)]


def test_continuation_cover_and_resumed_notes_start_sittings():
    # a transcript filed under August 15 is the August 22 continuation ('Continuation of', not 'Continued Meeting of')
    pages = [P(1, "TOWNSHIP OF NUTLEY, NEW JERSEY\nBOARD OF COMMISSIONERS ) PUBLIC MEETING\nTRANSCRIPT OF\n"
                  "PROCEEDINGS:\nAugust 22nd, 2017\nContinuation of August 15th, 2017\nBEFORE:"),
             P(2, "MADAM CLERK: Board of Commissioners public meeting continuation from August 15th. "
                  "Today is Tuesday, August 22nd, 2017.")]
    assert [d for d, _ in split_sittings(pages, D(2017, 8, 15))] == [D(2017, 8, 22)]
    # one file, three sittings (2019-05-07 pp. 86, 89)
    pages = [P(85, "COMMISSIONER EVANS: Yes. That's Friday, May 10th, right?"),
             P(86, "MAYOR SCARPELLI: Aye.\nTHE CLERK: The time is 9:53.\n(End of Recording)\n"
                   "(Public Session Resumed on 5/10/2019)\nMAYOR SCARPELLI: Madam Clerk, this is a continuation"),
             P(89, "THE CLERK: The time is now 11:33.\n(End of Recording)\n(Public session resumed on 5/13/2019)\n"
                   "THE CLERK: This is a continuation meeting from May 10, 2019. Today is May 13, 2019")]
    segs = split_sittings(pages, D(2019, 5, 7))
    assert [d for d, _ in segs] == [D(2019, 5, 7), D(2019, 5, 10), D(2019, 5, 13)]
    assert segs[0][1][-1].text.endswith("(End of Recording)\n")
    assert segs[1][1][0].text.startswith("(Public Session Resumed on 5/10/2019)")
    assert segs[2][1][0].text.startswith("(Public session resumed on 5/13/2019)")


def test_form_adopted_at_a_continued_meeting_is_dated_by_it():
    from boc_ingest import continued_sitting_date
    budget = ("BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Continued Meeting of Tuesday, March 19, "
              "2013 Introduced by: Commissioner Thomas J. Evans Date: March 22, 2013 Seconded by: Commissioner Joseph P. "
              "Scarpelli No. 88-13 MUNICIPAL BUDGET NOTICE")
    assert continued_sitting_date(budget, D(2013, 3, 19)) == D(2013, 3, 22)
    # the scan garbles the 'Date' label and the year; the certification line agrees
    garbled = ("Resolution !nlroduced by: Commissioner Joseph Scarpelli Dale.\u00b7 December 9, 2011 (Continued Meetingof "
               "December 6, 20 I J) ... adopted by the Board ofCommissioners at a regular meeting held December 9, 2011 "
               "(Continued Meeti g fDecember 6, 2011.)")
    assert continued_sitting_date(garbled, D(2011, 12, 6)) == D(2011, 12, 9)
    # dated at its own meeting, or no continued meeting named: left as it is
    assert continued_sitting_date("Resolution Continued Meeting of March 19, 2013 Date: March 19, 2013", D(2013, 3, 19)) is None
    assert continued_sitting_date("Resolution Introduced by: Commissioner Tucci Date: March 22, 2013", D(2013, 3, 19)) is None
    # two different later days are not guessed between
    assert continued_sitting_date("Continued Meeting of March 19, 2013 Date: March 22, 2013 ... at a regular meeting "
                                  "held March 25, 2013", D(2013, 3, 19)) is None


def test_forms_of_a_meeting_continued_to_a_later_day_are_dated_by_that_day():
    """2017-03-07, continued to Monday, March 13: the PBA settlement's header 'Date: March 13, 2017 / Continued from
    March 7, 2017 Meeting' (No. 69-17), and the two-column header 'Date: March 13, 2017 Continued / Commissioner
    Alphonse Petracco Meeting of March 7, 2017' (No. 72-17)."""
    from boc_ingest import continued_sitting_date
    from boc_votes import parse_certification_date
    pba = ("Resolution Introduced by: Date: March 13, 2017 Commissioner Alphonse Petracco Continued from March 7, 2017 "
           "Meeting Seconded by: Commissioner Mauro G. Tucci No. 69-17 SETTLEMENT AGREEMENT")
    assert continued_sitting_date(pba, D(2017, 3, 7)) == D(2017, 3, 13)
    closed = ("Resolution Introduced by: Date: March 13, 2017 Continued\nCommissioner Alphonse Petracco Meeting of March "
              "7, 2017\nSeconded by: Commissioner Steven L. Rogers No. 72-17 ... adopted by the Board of Commissioners "
              "at a regular meeting held March 13, 2017")
    assert continued_sitting_date(closed, D(2017, 3, 7)) == D(2017, 3, 13)
    # the scan reads the filled-in blank of the certification with its rule
    assert parse_certification_date("adopted by the Board of Commissioners at a regular meeting held __ M_ar_c_h_1_3 "
                                    ",~2_0_1_7 __") == D(2017, 3, 13)
    # 'continued' in a form's body, no later day named: not moved
    assert continued_sitting_date("the continued use of the field, as discussed at the meeting of March 7, 2017. "
                                  "Date: March 7, 2017", D(2017, 3, 7)) is None


def test_a_form_whose_header_is_a_page_before_its_vote_grid_is_dated_by_the_header():
    """The PBA settlement (No. 69-17) runs onto a second page, where its Record of Vote is; its header on the first
    page says it was adopted at the meeting continued to March 13. A first page that is another form's is not read
    with it."""
    from boc_ingest import redate_certified_resolutions
    c = sqlite3.connect(":memory:")
    c.executescript("""
        CREATE TABLE processed_files (source_file TEXT PRIMARY KEY, meeting_date TEXT);
        CREATE TABLE votes (source_file TEXT, page_number INTEGER, meeting_date TEXT, measure_id TEXT,
                            commissioner TEXT, vote_basis TEXT);
        CREATE TABLE pages (source_file TEXT, page_number INTEGER, text TEXT);
        CREATE TABLE agenda_items (meeting_date TEXT, measure_id TEXT);
        CREATE TABLE vote_exceptions (source_file TEXT, meeting_date TEXT, measure_id TEXT, reason TEXT, basis TEXT);""")
    head = ("BOARD OF COMMISSIONERS Resolution Introduced by: Date: March 13, 2017 Commissioner Alphonse Petracco "
            "Continued from March 7, 2017 Meeting Seconded by: Commissioner Mauro G. Tucci No. {} SETTLEMENT AGREEMENT")
    grid = ("IT IS HEREBY AGREED ... adopted by the Board of Commissioners at a regular meeting held __ M_ar_c_h_1_3 "
            ",~2_0_1_7 __ Record of Vote Commissioner")
    for src, first in (("r.pdf", "69-17"), ("s.pdf", "68-17")):
        c.execute("INSERT INTO processed_files VALUES (?, '2017-03-07')", (src,))
        c.execute("INSERT INTO votes VALUES (?, 2, '2017-03-07', 'RES 69-17', 'EVANS', 'certified_grid')", (src,))
        c.executemany("INSERT INTO pages VALUES (?, ?, ?)", [(src, 1, head.format(first)), (src, 2, grid)])
    redate_certified_resolutions(c)
    assert dict(c.execute("SELECT source_file, meeting_date FROM votes")) == {"r.pdf": "2017-03-13",
                                                                             "s.pdf": "2017-03-07"}


def test_a_day_a_listing_names_as_its_continuation_is_a_known_meeting():
    """'Tuesday, March 7 Continued to Monday, March 13' (the archive listing): a form certified 'at a regular meeting
    held March 13, 2017' keeps that date; a day no listing names is still treated as a slip."""
    from boc_votes import resolve_measure_date
    c = sqlite3.connect(":memory:")
    c.executescript("CREATE TABLE meetings (meeting_key TEXT, source TEXT, meeting_date TEXT, title TEXT, cancelled INT,"
                    " location TEXT, doc_count INT); CREATE TABLE processed_files (source_file TEXT, meeting_date TEXT);")
    c.executemany("INSERT INTO meetings VALUES (?, 'archive', ?, ?, 0, '', 1)",
                  [("a:2017-03-07", "2017-03-07", "Tuesday, March 7 Continued to Monday, March 13"),
                   ("p:2024-09-20", "2024-09-20", "Board of Commissioners Meeting (Continued from 9/17/24)")])
    assert resolve_measure_date(c, D(2017, 3, 13), D(2017, 3, 7)) == (D(2017, 3, 13), None)
    day, note = resolve_measure_date(c, D(2017, 3, 14), D(2017, 3, 7))
    assert day == D(2017, 3, 7) and "not a known meeting date" in note
    day, note = resolve_measure_date(c, D(2024, 9, 27), D(2024, 9, 20))     # 'Continued from' names an earlier day
    assert day == D(2024, 9, 20) and note


def test_title_names_a_later_day():
    assert title_session_date("Minutes - 9/20 M", D(2018, 9, 18)) == D(2018, 9, 20)
    assert title_session_date("BOC Minutes - 12-2-25", D(2025, 12, 2)) == D(2025, 12, 2)
    assert title_session_date("Minutes", D(2018, 9, 18)) == D(2018, 9, 18)


def test_roll_call_across_a_page_header_and_continued_sitting_dates():
    pages = [P(21, "NUTLEY BOARD OF COMMISSIONERS 1-17-2012\nCOMMISSIONER EVANS: So move.\nCOMMISSIONER TUCCI: Second.\n"
                   + ROLL.split("MADAM CLERK: Commissioner Tucci?")[0]),
             P(22, "NUTLEY BOARD OF COMMISSIONERS 1-17-2012\nMADAM CLERK: Commissioner Tucci?" +
                   ROLL.split("MADAM CLERK: Commissioner Tucci?")[1]),
             P(23, "TOWNSHIP OF NUTLEY PUBLIC MEETING 1-20-2012\nCOMMISSIONER EVANS: Motion to adjourn.\n"
                   "COMMISSIONER TUCCI: Second.\n" + ROLL)]
    led = build_transcript_votes("t.pdf", pages, D(2012, 1, 17), [])
    by_day: dict[dt.date | None, set[str]] = {}
    for v in led.votes:
        by_day.setdefault(v.meeting_date, set()).add(v.commissioner)
    assert by_day[D(2012, 1, 17)] == {"SCARPELLI", "PETRACCO", "EVANS", "TUCCI", "COCCHIOLA"}
    assert by_day[D(2012, 1, 20)] == {"SCARPELLI", "PETRACCO", "EVANS", "TUCCI", "COCCHIOLA"}
    assert not [e for e in led.exceptions if e.reason == "not_recorded"]


def test_a_continued_sitting_matches_the_meetings_packet_less_what_was_voted_on_already():
    """The meeting of March 7, 2017 continued on March 13: Resolution 69-17 (the PBA settlement), moved by its number,
    is in the packet but not on the agenda (which misprinted it). A resolution voted on at the first sitting is not
    offered to the second one again by its text."""
    from boc_votes import AgendaItem, MeasureTexts
    roll = ("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nMADAM CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: Aye.\nMADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
            "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\nMADAM CLERK: Mayor Scarpelli?\n"
            "MAYOR SCARPELLI: Aye.\n")
    attendance = roll.replace("Aye.", "Here.")
    refund = ("the tax collector is hereby authorized to refund the overpayment of water charges in the amount of "
              "thirty three dollars and ninety nine cents for the property at one hundred six brookdale avenue")
    pages = [P(4, "NUTLEY BOARD OF COMMISSIONERS 3-7-2017\n" + attendance),
             P(5, "NUTLEY BOARD OF COMMISSIONERS 3-7-2017\nCOMMISSIONER EVANS: Resolution 67-17. Be it resolved that "
                  + refund + ". I move the resolution.\nCOMMISSIONER TUCCI: Second.\n" + roll),
             P(9, "NUTLEY BOARD OF COMMISSIONERS 3-13-2017\n" + attendance),
             P(10, "NUTLEY BOARD OF COMMISSIONERS 3-13-2017\nCOMMISSIONER PETRACCO: I would like to move resolution "
                   "69-17, our settlement agreement with the PBA Local 33. I move the resolution.\nCOMMISSIONER "
                   "TUCCI: Second.\n" + roll),
             P(11, "NUTLEY BOARD OF COMMISSIONERS 3-13-2017\nCOMMISSIONER EVANS: Be it resolved that " + refund +
                   ". I move it again.\nCOMMISSIONER TUCCI: Second.\n" + roll)]
    agenda = [AgendaItem("RES 67-17", "resolution", "EVANS", "Water Charge Adjustment", 2),     # (no words of the text)
              AgendaItem("RES 70-17", "resolution", "PETRACCO", "Settlement Agreement between the Township of Nutley and "
                                                               "PBA Local 33", 2)]
    texts = MeasureTexts({"RES 67-17": refund, "RES 69-17": "SETTLEMENT AGREEMENT BETWEEN THE TOWNSHIP OF NUTLEY AND "
                          "PBA LOCAL 33 AND PBA LOCAL 33 (SUPERIORS) concerning the unfair practice charge"})
    led = build_transcript_votes("m.pdf", pages, D(2017, 3, 7), agenda, measure_texts=texts)
    got = {(v.meeting_date, v.page_number, v.measure_id) for v in led.votes if v.commissioner == "EVANS"}
    assert (D(2017, 3, 7), 5, "RES 67-17") in got and (D(2017, 3, 13), 10, "RES 69-17") in got
    assert not [m for d, pg, m in got if d == D(2017, 3, 13) and pg == 11 and m == "RES 67-17"]
    assert texts.without({"RES 67-17"}).shingles.keys() == {"RES 69-17"}


# --- typed minutes ----------------------------------------------------------------------------

def test_continued_meeting_held_on():
    def sittings(t: str) -> list[str]:
        return [re.sub(r"\s+", " ", m.group(1)) for m in _TM_CONTINUED.finditer(t)]
    assert sittings("Continued Meeting of Tuesday, July 15, 2008\nheld on Wednesday, July 16 2008") == ["July 16 2008"]
    assert sittings("A continued meeting of January 26, 2010 was held on Friday, January 29,\n2010") == ["January 29, 2010"]
    assert sittings("A continued meeting will be held on Friday, September 21, 2012 at") == []
    assert sittings("(Continued Meeting of Tuesday, September 4, 2012)") == []


def test_typed_minutes_heading_naming_both_sittings_does_not_move_votes():
    first = ("Township of Nutley Board of Commissioners Meeting Minutes Tuesday, January 3, 2012 at 7:00 P.M. AND "
             "Continued Meeting Held on Friday, January 6, 2012 at 9:00 A.M.\nROLL CALL:\n"
             "Commissioner Scarpelli -Present\nCommissioner Petracco -Present\nCommissioner Evans -Present\n"
             "Commissioner Tucci -Present\nMayor Cocchiola -Present\n"
             "BILLS: Motion to approve the bills by Commissioner Evans, seconded by Commissioner Tucci. "
             "All ayes on a roll call vote.\n"
             "Mayor Cocchiola announced that this meeting would be continued to Friday, January 6, 2012 at 9:00 A.M.\n")
    later = ("Continued Meeting Friday, January 6 2012 at 9:00 A.M.\nROLL CALL:\n"
             "Commissioner Scarpelli -Present\nCommissioner Petracco -Present\nCommissioner Evans -Present\n"
             "Commissioner Tucci -Present\nMayor Cocchiola -Present\n"
             "ADJOURNMENT: Motion to adjourn by Commissioner Evans, Seconded by Commissioner Scarpelli. "
             "All Ayes on a roll call vote.\n")
    led = build_typed_minutes_votes("t.pdf", [P(1, first), P(5, later)], D(2012, 1, 3), [])
    days = {(v.measure_id, v.meeting_date) for v in led.votes}
    assert ("BILLS", D(2012, 1, 3)) in days and ("ADJOURN", D(2012, 1, 6)) in days
    assert not {d for m, d in days if m == "BILLS"} - {D(2012, 1, 3)}


WORKSHOP = """Township of Nutley
Board of Commissioners
Meeting Minutes
Tuesday, October 4, 2011
ROLL CALL:
Commissioner Scarpelli -Present
Commissioner Petracco -Absent/Excused
Commissioner Evans -Present
Commissioner Tucci -Present
Mayor Cocchiola -Present
The Board of Commissioners at their workshop session reviewed all the agenda items
as listed in attached minutes.
Prior to entering into public session, the Municipal Clerk read the following executive
session resolution. Motion to introduce by Commissioner Tucci, seconded by
Commissioner Evans. All Ayes on a roll call vote, Commissioner Petracco
absent/excused.
Resolution# 211-11
WHEREAS, the Board of Commissioners of the Township of Nutley desires to proceed to closed executive session; and
"""


def test_workshop_minutes_in_a_transcript_file_are_read_and_merged():
    pages = [P(1, WORKSHOP),
             P(2, "MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Here.\n" * 1 + ROLL)]
    secs = typed_sections(pages)
    assert [[p.page_number for p in s] for s in secs] == [[1]]
    typed = build_typed_minutes_votes("t.pdf", secs[0], D(2011, 10, 4), [])
    marks = {v.commissioner: v.vote.value for v in typed.votes if v.measure_id == "RES 211-11"}
    assert marks == {"SCARPELLI": "AYE", "EVANS": "AYE", "TUCCI": "AYE", "COCCHIOLA": "AYE", "PETRACCO": "ABSENT"}
    tr = build_transcript_votes("t.pdf", pages, D(2011, 10, 4), [])
    merged = merge_typed_sections(tr, typed, D(2011, 10, 4))
    assert len([v for v in merged.votes if v.measure_id == "RES 211-11"]) == 5
    # the same measure already in the transcript is not taken twice
    again = merge_typed_sections(merged, typed, D(2011, 10, 4), seq_offset=2000)
    assert len([v for v in again.votes if v.measure_id == "RES 211-11"]) == 5


def test_ordinance_named_inside_a_resolution_is_not_its_header():
    text = """ROLL CALL:
Commissioner Rogers - Present
Commissioner Tucci - Present
Commissioner Evans - Present
Commissioner Scarpelli - Present
Mayor Petracco - Present
The following resolution was adopted:
Resolution No. 238-12
WHEREAS, funds are available from monies received from Community
Development Block Grant in the amount of $164,606.38 for the base bid and
Ordinance #3183 in the amount of $44,833.54 for Alternate Bid #1; and
NOW, THEREFORE BE IT RESOLVED that a contract be awarded.
Introduced by Commissioner Scarpelli , seconded by Commissioner Rogers All ayes on a roll call vote.
"""
    led = build_typed_minutes_votes("t.pdf", [P(39, text)], D(2012, 9, 18), [])
    assert {v.measure_id for v in led.votes} == {"RES 238-12"}


# --- filed forms -------------------------------------------------------------------------------

@pytest.mark.parametrize("header, expected, clean", [
    ("Seconded by: Commissioner Joseph P. Scarpelli No 7-11\nWHEREAS,", "RES 7-11", True),
    ("Seconded by: Commissioner Mauro G. Tucci_ _ _ No. 40-11_oo_oo_oo\nWHEREAS", "RES 40-11", True),
    ("Seconded by: Commissioner Evans N o. _98-11_ _e _e\nBE IT RESOLVED", "RES 98-11", False),
    ("Seconded by:\n_Commissioner Alphonse Petracco 241-1 O_\nWHEREAS", "RES 241-10", False),
    ("Seconded by: Commissioner Mauro G. Tucc,_ _ _ No. 31 3-10 _ _\nBE IT RESOLVED", "RES 313-10", False),
    ("Seconded by: Commissioner Tucci No. 242-10\nWHEREAS, raffle ... License No. 48-10", "RES 242-10", True),
    ("Seconded by: Commissioner Evans N . 311-1 _ _o\nWHEREAS", None, False),
])
def test_form_number(header, expected, clean):
    yy = {"10", "11"}
    mid, was_clean = form_number(header, yy)
    assert mid == expected
    if expected:
        assert was_clean is clean


FORM = ("BOARD OF COMMISSIONERS\nTOWNSHIP OF NUTLEY, NEW JERSEY\nResolution\n"
        "Introduced by: Commissioner Evans Date: January 26, 2010\n")


def test_repaired_number_must_be_known_for_the_meeting():
    pages = [P(85, FORM + "Seconded by: _ _Co nissioner Tucci __ No. - x 7-10_ _\nWHEREAS, purchase"),
             P(86, FORM + "Seconded by: Commissioner Tucci No. 2 7-10_ _\nWHEREAS, purchase")]
    pm, _, notes = attachment_measures(pages, 2010, D(2010, 1, 26), {D(2010, 1, 26): {"RES 27-10"}})
    assert pm == {86: "RES 27-10"}
    assert notes and notes[0].reason == "grid_number_unconfirmed"


# --- grid columns and members -------------------------------------------------------------------

def test_surname_drops_suffix_ocr_and_attendance_words():
    assert surname("Mayor John V. Kelly, HIT") == "KELLY"
    assert surname("Commissioner Tucci (Zoom)") == "TUCCI"
    assert surname("Commissioner Mauro G. Tucci (Teleconference)") == "TUCCI"
    assert surname("Commissioner Thomas J. Evans") == "EVANS"


def test_grid_columns_by_close_match_suffix_and_elimination():
    board = roster_on(D(2021, 1, 19))
    assert board == {"KELLY", "EVANS", "PETRACCO", "SCARPELLI", "TUCCI"}
    assert resolve_grid_columns(["EVANS", "PETRACCE", "SCARPELLI", "TUCEI", "HI"], board, True) == \
        ["EVANS", "PETRACCO", "SCARPELLI", "TUCCI", "KELLY"]
    assert resolve_grid_columns(["EVANS", "HT", "SCARPELLI", "QX", "PETRACCO"], board, True) == \
        ["EVANS", "KELLY", "SCARPELLI", "TUCCI", "PETRACCO"]
    # two unreadable columns and no suffix: both stay unknown
    assert resolve_grid_columns(["EVANS", "QX", "SCARPELLI", "ZOOM", "KELLY"], board, True) == \
        ["EVANS", "?QX", "SCARPELLI", "?ZOOM", "KELLY"]
    # reorganization day: outgoing and incoming members possible, so no elimination
    roster, exact = grid_roster(D(2020, 5, 19))
    assert not exact and {"ROGERS", "KELLY"} <= roster
    assert resolve_grid_columns(["EVANS", "QX", "SCARPELLI", "TUCCI", "PETRACCO"], roster, exact)[1] == "?QX"


def test_member_timeline():
    assert roster_on(D(2008, 5, 6)) == {"ORECHIO", "SCARPELLI", "COCCHIOLA", "TUCCI", "EVANS"}
    assert roster_on(D(2008, 5, 20)) == {"SCARPELLI", "PETRACCO", "COCCHIOLA", "TUCCI", "EVANS"}
    assert roster_on(D(2012, 3, 6)) == {"SCARPELLI", "PETRACCO", "TUCCI", "EVANS"}
    assert roster_on(D(2016, 5, 17)) == {"ROGERS", "SCARPELLI", "PETRACCO", "TUCCI", "EVANS"}
    assert person_on("SCARPELLI", D(2008, 1, 2)) == "Peter C. Scarpelli"
    assert person_on("SCARPELLI", D(2016, 1, 2)) == "Joseph P. Scarpelli"
    assert "IS" not in ALL_KEYS


DB = Path(__file__).resolve().parents[1] / "data" / "boc.sqlite3"


@pytest.mark.skipif(not DB.exists(), reason="no ingested database")
def test_member_evidence_is_verbatim_on_the_cited_page():
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    norm = lambda s: re.sub(r"\s+", " ", s).strip()   # noqa: E731
    for t in TERMS:
        for e in t.evidence:
            row = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?",
                               (e.source_file, e.page_number)).fetchone()
            assert row and norm(e.quote) in norm(row[0]), (t.person, e)


# --- reporter slips in transcript roll calls ----------------------------------------------------

ROLL_2015 = ("MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
             "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
             "MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\n"
             "MADAM CLERK: Commissioner Tucci?\nCOMMISIONER TUCCI: Aye.\n"
             "MADAM CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Aye.\n")


def _voters(led, mid_prefix=""):
    return {v.commissioner: v.vote.value for v in led.votes if v.measure_id.startswith(mid_prefix)}


def test_misspelt_title_and_reply_without_a_transcribed_call():
    # 2015-03-03: 'COMMISIONER TUCCI: Aye.' and a reply whose call the reporter did not take down.
    attendance = ROLL_2015.replace("Aye.", "Here.")
    bills = ("MADAM CLERK: We have the bill list.\nCOMMISSIONER EVANS: Move it.\nCOMMISSIONER ROGERS: Second.\n"
             "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
             "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
             "MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nCOMMISSIONER TUCCI: Aye.\n"
             "MADAM CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Aye.\n")
    led = build_transcript_votes("t.pdf", [P(2, attendance), P(3, bills)], D(2015, 3, 3), [])
    assert _voters(led) == {k: "AYE" for k in ("EVANS", "PETRACCO", "ROGERS", "TUCCI", "SCARPELLI")}
    assert not [e for e in led.exceptions if e.reason == "not_recorded"]


def test_reporter_spelling_of_a_member_is_snapped_to_the_member():
    attendance = ROLL_2015.replace("Aye.", "Here.").replace("Commissioner Rogers?\nCOMMISSIONER ROGERS",
                                                          "Commissioner Rodgers?\nCOMMISSIONER RODGERS")
    vote = ("MADAM CLERK: Minutes of January 7th. I need a motion.\nCOMMISSIONER EVANS: Move it.\n"
            "COMMISSIONER TUCCI: Second.\n" + ROLL_2015.replace("COMMISSIONER ROGERS", "COMMISSIONER RODGERS"))
    led = build_transcript_votes("t.pdf", [P(2, attendance), P(3, vote)], D(2014, 2, 4), [])
    assert "ROGERS" in _voters(led) and "RODGERS" not in _voters(led)


def test_possessive_absence_names_the_member():
    from boc_members import snap_member
    from boc_votes import cover_page_absences, document_roster
    pages = [P(1, "THE CLERK: Commissioner Tucci's absent,\nexcused this evening.\nMADAM CLERK: Commissioner Evans?\n")]
    assert "TUCCI" in cover_page_absences(pages, {"TUCCI", "EVANS"})
    assert not {n for n in document_roster(pages) if "'" in n}
    assert snap_member("TUCCI'S", D(2019, 5, 21)) == "TUCCI"
    assert snap_member("SCARPELI", D(2022, 9, 6)) == "SCARPELLI"
    assert snap_member("IS", None) == "IS" and snap_member("HE'S", None) == "HE'S"


def test_courtesy_title_reply_to_a_called_member():
    roll = ROLL_2015.replace("COMMISSIONER ROGERS: Aye.", "MR. ROGERS: Yes.")
    led = build_transcript_votes("t.pdf", [P(2, ROLL_2015.replace("Aye.", "Here.")),
                                          P(3, "COMMISSIONER EVANS: Move the bills.\nCOMMISSIONER TUCCI: Second.\n" + roll)],
                                 D(2015, 3, 3), [])
    assert _voters(led).get("ROGERS") == "AYE"


# --- offices, ordinance headers -----------------------------------------------------------------

def test_office_evidence_is_verbatim_and_timeline_has_no_gaps():
    from boc_members import DIRECTORS, MAYORS, OFFICES, mayor_on, offices_on
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    norm = lambda s: re.sub(r"\s+", " ", s).strip()   # noqa: E731
    for o in OFFICES:
        for e in o.evidence:
            row = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?",
                               (e.source_file, e.page_number)).fetchone()
            assert row and norm(e.quote) in norm(row[0]), (o.office, o.person, e)
    for a, b in zip(MAYORS, MAYORS[1:]):
        assert a.end == b.start
    assert mayor_on(D(2012, 3, 1)) == "Mauro G. Tucci" and mayor_on(D(2026, 12, 1)) == "John V. Kelly, III"
    day = D(2008, 5, 20)
    while day < D(2026, 12, 1):            # every department has exactly one head every day
        heads = offices_on(day)
        assert len([k for k in heads if k.startswith("Director")]) == 5, day
        day += dt.timedelta(days=30)
    assert offices_on(D(2012, 3, 1))["Director of Public Affairs"] == "Thomas J. Evans"


def test_ordinance_header_dates():
    from boc_ordinances import parse_ordinance_headers
    hdr = ("ORDINANCE NO. 3407\nINTRODUCED BY: COMMISSIONER THOMAS J. EVANS\nINTRODUCED ON: DECEMBER 4, 2018\n"
           "PUBLISHED: DECEMBER 6, 2018\nPUBLIC HEARING: DECEMBER 18, 2018 /ADOPTED DECEMBER 20, 2018\n"
           "PUBLISHED: DECEMBER 27, 2018\nORDINANCE NO. 3407\nBOND ORDINANCE PROVIDING FOR THE RECONSTRUCTION OF "
           "VARIOUS ROADWAYS\nBE IT ORDAINED by the Board")
    (h,) = parse_ordinance_headers("x_Ord_3407_Adopt.pdf", [P(1, hdr), P(2, hdr)])
    assert (h.ord_no, h.introduced_on, h.public_hearing, h.adopted_on, h.published_final) == (
        "3407", D(2018, 12, 4), D(2018, 12, 18), D(2018, 12, 20), D(2018, 12, 27))
    assert h.title.startswith("BOND ORDINANCE PROVIDING")
    intro = hdr.replace("PUBLISHED: DECEMBER 6, 2018", "PUBLISHED:").replace(" /ADOPTED DECEMBER 20, 2018", "")
    (i,) = parse_ordinance_headers("x_Ord_3407_Intro.pdf", [P(1, intro)])
    assert i.file_kind == "intro" and i.adopted_on is None and i.published_intro is None
    assert i.public_hearing == D(2018, 12, 18)          # scheduled, from the introduction copy
    odd = hdr.replace("ORDINANCE NO. 3407\nINTRODUCED", "ORDINANCE NO.: 3476\nINTRODUCED").replace(
        "PUBLIC HEARING: DECEMBER 18, 2018 /ADOPTED DECEMBER 20, 2018", "PUBLIC HEARING AND ADOPTION: AUGUST 16, 2016")
    (o,) = parse_ordinance_headers("x_Ord_3476_Adopt.pdf", [P(1, odd)])
    assert o.ord_no == "3476" and o.adopted_on == D(2016, 8, 16)


def test_certified_ordinance_dated_by_header_adoption():
    from boc_votes import ordinance_adopted_date
    assert ordinance_adopted_date("ORDINANCE NO. 3407\nPUBLIC HEARING: DECEMBER 18, 2018 /ADOPTED DECEMBER 20, 2018") == D(2018, 12, 20)
    assert ordinance_adopted_date("ORDINANCE NO. 3576\nAN ORDINANCE TO AMEND ORDINANCE 3500 adopted February 1, 2022") is None


def test_question_and_joke_inside_a_roll_call_are_not_votes():
    # 2023-08-15: 'COMMISSIONER KELLY: Could you read that again, Mayor?' 'MAYOR SCARPELLI: No.' is not a NAY.
    attendance = ("THE CLERK: Commissioner Kelly?\nCOMMISSIONER KELLY: Here.\nTHE CLERK: Commissioner Evans?\n"
                  "COMMISSIONER EVANS: Here.\nTHE CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Here.\n"
                  "THE CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Here.\nTHE CLERK: Mayor Scarpelli?\n"
                  "MAYOR SCARPELLI: Here.\n")
    vote = ("MAYOR SCARPELLI: Resolution 175-23 to purchase a garbage truck. Move the resolution.\n"
            "COMMISSIONER TUCCI: Second.\nTHE CLERK: Commissioner Kelly?\n"
            "COMMISSIONER KELLY: Could you read that again, Mayor?\nMAYOR SCARPELLI: No.\nCOMMISSIONER KELLY: Aye.\n"
            "THE CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Is that standard shift or automatic?\n"
            "MAYOR SCARPELLI: There are no standard shift trucks anymore, Commissioner, it is all automatic now.\n"
            "COMMISSIONER EVANS: Aye.\nTHE CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
            "THE CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\nTHE CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Aye.\n")
    led = build_transcript_votes("t.pdf", [P(2, attendance), P(3, vote)], D(2023, 8, 15), [])
    assert _voters(led) == {k: "AYE" for k in ("KELLY", "EVANS", "PETRACCO", "TUCCI", "SCARPELLI")}
    assert not led.exceptions


def test_reporter_footer_spliced_into_a_call_is_removed():
    roll = ("THE CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
            "THE CLERK: Commissioner Petracco? Florham Park, NJ -- Shrewsb , NJ (973) 740-1100 ury\n"
            "COMMISSIONER PETRACCO: Aye.\nTHE CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
            "THE CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\nTHE CLERK: Mayor Cocchiola?\nMAYOR COCCHIOLA: Aye.\n")
    led = build_transcript_votes("t.pdf", [P(2, roll.replace("Aye.", "Here.")),
                                          P(3, "COMMISSIONER EVANS: Move the bills.\nCOMMISSIONER TUCCI: Second.\n" + roll)],
                                 D(2009, 3, 3), [])
    assert _voters(led).get("PETRACCO") == "AYE" and len(_voters(led)) == 5


def test_ordinance_vote_action_follows_the_ordinance_header():
    from boc_db import SCHEMA
    from boc_models import VoteRecord, VoteValue
    from boc_ordinances import SCHEMA as ORD_SCHEMA
    from boc_votes import TranscriptLedger, store_transcript
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA + ORD_SCHEMA)
    conn.execute("INSERT INTO ordinance_headers (ord_no, source_file, page_number, file_kind, introduced_on, "
                 "public_hearing, adopted_on, header_text) VALUES ('3407', 'a.pdf', 1, 'adopt', '2018-12-04', "
                 "'2018-12-18', '2018-12-20', 'h')")
    vote = lambda day, act: VoteRecord(source_file="m.pdf", page_number=1, meeting_date=day, measure_id="ORD 3407",  # noqa: E731
                                       measure_summary="", commissioner="EVANS", vote=VoteValue.AYE, action=act,
                                       roll_call_seq=1 if day.day == 4 else 2, measure_match="spoken")
    led = TranscriptLedger([vote(D(2018, 12, 4), "adoption"), vote(D(2018, 12, 18), "")], [], {"EVANS"})
    store_transcript(conn, "m.pdf", D(2018, 12, 4), led)
    got = dict(conn.execute("SELECT meeting_date, action FROM votes").fetchall())
    assert got == {"2018-12-04": "introduction", "2018-12-18": ""}     # hearing night, not final passage


def test_two_closed_sessions_pair_with_their_certified_resolutions():
    """2018-02-06: the clerk certified two closed-session resolutions (47-18, 48-18). The transcript's roll calls on
    going into executive session are those votes, in order, and are not stored a second time; a roll call whose
    votes agree with neither resolution is kept."""
    from boc_db import SCHEMA
    from boc_models import VoteRecord, VoteValue
    from boc_ordinances import SCHEMA as ORD_SCHEMA
    from boc_votes import TranscriptLedger, store_transcript
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA + ORD_SCHEMA)
    members = ("EVANS", "PETRACCO", "TUCCI")
    for mid, absent in (("RES 47-18", "TUCCI"), ("RES 48-18", None)):
        for who in members:
            conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, "
                         "commissioner, vote, action, roll_call_seq, measure_match, vote_basis) VALUES "
                         "('r.pdf', 30, '2018-02-06', ?, 'move into closed executive session to discuss', ?, ?, "
                         "'adoption', 0, 'certified_record', 'certified_grid')",
                         (mid, who, "ABSENT" if who == absent else "AYE"))

    def call(seq: int, absent: str | None = None, nay: str | None = None) -> list[VoteRecord]:
        return [VoteRecord(source_file="m.pdf", page_number=seq, meeting_date=D(2018, 2, 6), measure_id="EXEC SESSION",
                           measure_summary="", commissioner=who,
                           vote=VoteValue.ABSENT if who == absent else VoteValue.NAY if who == nay else VoteValue.AYE,
                           action="approval", roll_call_seq=seq, measure_match="procedural") for who in members]

    store_transcript(conn, "m.pdf", D(2018, 2, 6), TranscriptLedger(call(3, absent="TUCCI") + call(23), [], set(members)))
    assert conn.execute("SELECT COUNT(*) FROM votes WHERE source_file = 'm.pdf'").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM vote_exceptions").fetchone()[0] == 0
    # one roll call whose votes agree with neither resolution: kept, not forced onto one
    store_transcript(conn, "m.pdf", D(2018, 2, 6), TranscriptLedger(call(23, nay="EVANS"), [], set(members)))
    assert conn.execute("SELECT COUNT(*), MIN(measure_id) FROM votes WHERE source_file = 'm.pdf'").fetchone() == (3, "EXEC SESSION")


def test_a_member_the_transcript_missed_on_a_closed_session_vote_is_no_gap_when_the_signed_form_records_them():
    """2020-01-02: two closed sessions on signed forms (Resolutions 5-20, 6-20). The transcript caught only Evans
    and Petracco answering on going into executive session; the form records Tucci and Scarpelli too, so the
    transcript's silence about them is not a 'no answer recorded' gap."""
    from boc_db import SCHEMA
    from boc_models import VoteRecord, VoteValue
    from boc_ordinances import SCHEMA as ORD_SCHEMA
    from boc_votes import Exception_, TranscriptLedger, store_transcript
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA + ORD_SCHEMA)
    members = ("TUCCI", "EVANS", "PETRACCO", "SCARPELLI")
    for mid in ("RES 5-20", "RES 6-20"):
        for who in members:
            conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, "
                         "commissioner, vote, action, roll_call_seq, measure_match, vote_basis) VALUES "
                         "('r.pdf', 3, '2020-01-02', ?, 'move into closed executive session', ?, 'AYE', 'adoption', 0, "
                         "'certified_record', 'certified_grid')", (mid, who))
    heard = [VoteRecord(source_file="m.pdf", page_number=10, meeting_date=D(2020, 1, 2), measure_id="EXEC SESSION",
                        measure_summary="", commissioner=who, vote=VoteValue.AYE, action="approval", roll_call_seq=2,
                        measure_match="procedural") for who in ("EVANS", "PETRACCO")]
    gaps = [Exception_(10, "EXEC SESSION", who, "Member present at roll call but no response captured for this vote",
                       "not_recorded", roll_call_seq=2) for who in ("TUCCI", "SCARPELLI")]
    store_transcript(conn, "m.pdf", D(2020, 1, 2), TranscriptLedger(heard, gaps, set(members)))
    assert conn.execute("SELECT COUNT(*) FROM votes WHERE source_file = 'm.pdf'").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM vote_exceptions").fetchone()[0] == 0
    # a roll call that no signed form covers keeps its gaps
    store_transcript(conn, "m.pdf", D(2020, 1, 2), TranscriptLedger(heard, [Exception_(
        10, "EXEC SESSION", "TUCCI", "Member present at roll call but no response captured for this vote",
        "not_recorded", roll_call_seq=7)], set(members)))
    assert conn.execute("SELECT measure_id, commissioner FROM vote_exceptions").fetchall() == [("EXEC SESSION", "TUCCI")]


def _vote_form(left_border: bool, tilt: int = 0):
    """A Record of Vote table like the Township's: a label column and five member columns, one X per member in
    the Yes row. ``left_border=False`` breaks the left border as the 2012-2014 scans (and hole punches) do."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
    img = Image.new("L", (1700, 2200), 255)            # a letter page at 200 dpi; the table sits near the foot
    d = ImageDraw.Draw(img)
    xs = [90, 350, 580, 825, 1070, 1320, 1570]
    ys = [1700, 1810, 1875, 1940, 2005, 2070]
    for i, y in enumerate(ys):
        d.line([(xs[0], y + tilt * i // 5), (xs[-1], y - tilt + tilt * i // 5)], fill=0, width=3)
    for j, x in enumerate(xs):
        if j == 0 and not left_border:
            for y0 in range(ys[0], ys[-1], 60):          # broken: short dashes, never a long run
                d.line([(x, y0), (x, y0 + 20)], fill=0, width=3)
            continue
        d.line([(x, ys[0]), (x, ys[-1])], fill=0, width=3)
    d.text((105, ys[0] + 40), "Record of Vote", font=font, fill=0)
    for (x0, x1), name in zip(zip(xs[1:], xs[2:]), ["Rogers", "Tucci", "Evans", "Scarpelli", "Petracco"]):
        title = "Mayor" if name == "Petracco" else "Commissioner"
        d.text((x0 + 20, ys[0] + 15), title, font=font, fill=0)
        d.text((x0 + 40, ys[0] + 55), name, font=font, fill=0)
        d.text(((x0 + x1) // 2 - 8, ys[1] + 15), "X", font=font, fill=0)
    for y, label in zip(ys[1:], ["Yes", "No", "Not Voting", "Absent/Excused"]):
        d.text((105, y + 15), label, font=font, fill=0)
    return img.convert("RGB")


@pytest.mark.parametrize("left_border", [True, False])
def test_vote_form_with_a_faint_left_border_keeps_the_first_members_column(left_border):
    """2013-01-15 p.38 (and 2023 forms with a hole punch through the border): the left border was not found as a
    ruled line, so Commissioner Rogers' column was read as the row labels and his votes were lost."""
    from boc_votes import read_vote_grid
    roster = {"ROGERS", "TUCCI", "EVANS", "SCARPELLI", "PETRACCO"}
    g = read_vote_grid(_vote_form(left_border), roster, 1, True)
    assert g is not None and g.columns == ["ROGERS", "TUCCI", "EVANS", "SCARPELLI", "PETRACCO"]
    assert {k: [v.value for v in vs] for k, vs in g.marks.items()} == {m: ["AYE"] for m in g.columns}


def test_form_number_with_ocr_letters_starts_its_own_resolution():
    """2018-04-17 packet: p.12 is printed 'No. I I0-18' (110-18, a closed session certified for April 3). Unread,
    it was filed under 109-18 on p.11, and its April 3 date replaced that resolution's."""
    from boc_models import DocumentType, PageText
    from boc_votes import page_measures
    pages = [PageText(page_number=11, ocr=False, text="Resolution\nIntroduced by Commissioner Thomas J. Evans Date April 17,"
                      "2018\nSeconded by: Commissioner Mauro G. Tucci No. 109-18\nWHEREAS, the Board adopted Resolution "
                      "No.4-18 on January 2, 2018"),
             PageText(page_number=12, ocr=False, text="Resolution\nIntroduced by Commissioner Mauro G. Tucci Date April 3,2018"
                      "\nSeconded by: Commissioner Alphonse Petracco No. I I0-18\nWHEREAS, Section 8 of the Open Public "
                      "Meetings Act"),
             PageText(page_number=13, ocr=False, text="Seconded by: Commissioner Tucci No. I 2 1-18\nWHEREAS, Lot No. 5 - 12")]
    pm, _ = page_measures(pages, DocumentType.RESOLUTION, 2018)
    assert pm == {11: "RES 109-18", 12: "RES 110-18", 13: "RES 121-18"}


def _form(page: int, seconded: str, body: str = "WHEREAS, the Board", date: str = "July 1, 2025"):
    from boc_models import PageText
    return PageText(page_number=page, ocr=False, text=("BOARD OF COMMISSIONERS\nTOWNSHIP OF NUTLEY, NEW JERSEY\n"
                    f"Resolution\nIntroduced by: Commissioner Alphonse Petracco Date: {date}\n"
                    f"Seconded by: {seconded}\n{body}"))


@pytest.mark.parametrize("seconded, body, yy, expected", [
    # a stray mark after the year: the 2025-07-01 form for RES 168-25 (p.5)
    ("Commissioner Mauro G. Tucci 168-258", "WHEREAS, N.J.S.A. 40A:4-87", "25", (["RES 168-25"], "repaired")),
    # no 'No.' at all, and a resolution number in the body (2016-10-04 p.9 had been filed under 216-16)
    ("Commissioner Mauro G. Tucci 238-16", "WHEREAS, Resolution No. 216-16 to appoint", "16", (["RES 238-16"], "printed")),
    # a raffle licence number in the body (2021-06-15 p.22 had been filed under 17-21)
    ("Commissioner Alphonse Petracco No. 149-2]", "WHERKAS, raffle\nStuart E. Edgar License No. 17-21", "21",
     (["RES 149-21"], "repaired")),
    ("Commissioner Alphonse Petracco No I 69-l 9", "WHEREAS", "19", (["RES 169-19"], "repaired")),
    ("Commissioner Steven L. i/o. I 39-19", "WHEREAS", "19", (["RES 139-19"], "repaired")),
    ("Commissioner Thomas J. Evans o. 53-18", "WHEREAS", "18", (["RES 53-18"], "printed")),
    ("Commissioner Mauro G. Tucci No. I s6-I 9", "WHEREAS", "19", (["RES 136-19", "RES 156-19"], "repaired")),
    ("Commissioner Mauro G. Tucci No. 04-23", "WHEREAS", "24", (["RES 4-24"], "off_year")),
    ("_____ Commissioner Thomas J.Evans__ Now 2926", "WHEREAS", "26", (["RES 29-26"], "repaired")),
    ("Commissioner Mauro G. Tucci No.", "WHEREAS", "16", ([], "")),
])
def test_form_number_is_read_from_the_seconded_line(seconded, body, yy, expected):
    from boc_votes import form_number_reading
    assert form_number_reading(_form(1, seconded, body).text, yy) == expected


def test_form_number_below_a_scanned_label():
    """2016-02-02 p.9: the scan put rules and specks between 'Seconded by:' and the seconder's line."""
    from boc_models import PageText
    from boc_votes import form_number_reading
    text = ("Resolution\nIntroduced by: Commissioner Steven L. Rogers Date: February 2,2016\n______\nSeconded by:\n"
            "~ ~ _ _ _ _ _\n_ ____\nL - ~\n______ __\nCommissioner Joseph P. Scarpelli No. 42-16\n____~ ~ __\n"
            "WHEREAS, more than 64 million Americans suffer from one or more forms of cardiovascular disease")
    assert form_number_reading(text, "16") == (["RES 42-16"], "printed")
    assert form_number_reading(PageText(page_number=1, ocr=False, text=text.replace("No. 42-16", "")).text, "16") == ([], "")


def test_repaired_form_numbers_must_be_confirmed():
    """A number that needed OCR repairs is taken when the meeting's agenda or minutes name it or it sits next to
    a confirmed number; otherwise the form's grid is not credited to anything, least of all the form before it."""
    import datetime as dt
    from boc_models import DocumentType
    from boc_votes import page_measures
    day = dt.date(2019, 11, 7)
    pages = [_form(4, "Commissioner Mauro G. Tucci No. 258-19"),
             _form(5, "Commissioner Mauro G. Tucci Now 59-19"),          # 'No. 2' read as 'Now'
             _form(6, "Commissioner Mauro G. Tucci No. 260-19"),
             _form(7, "Commissioner Thomas J. Evans No. r 63-1 9"),       # 163? not near 260, not on the agenda
             _form(8, "Commissioner Thomas J. Evans No. 2 6 2-1 9"),      # named by the agenda
             _form(9, "Commissioner Thomas J. Evans No. 263-l9")]         # next to 262
    known = {day: {"RES 258-19", "RES 260-19", "RES 262-19"}}
    pm, _ = page_measures(pages, DocumentType.RESOLUTION, 2019, known=known, packet_date=day)
    assert pm == {4: "RES 258-19", 5: "RES 259-19", 6: "RES 260-19", 8: "RES 262-19", 9: "RES 263-19"}
    # no records of the meeting at all: a single repaired reading is taken, a misprinted year never
    pm, _ = page_measures([_form(1, "Commissioner Mauro G. Tucci No. I 26-1 8"),
                           _form(2, "Commissioner Mauro G. Tucci No. 04-17")], DocumentType.RESOLUTION, 2018)
    assert pm == {1: "RES 126-18"}


def test_misprinted_year_and_a_form_certified_the_year_before():
    """'No. 04-23' on a form in the January 2, 2024 packet is RES 4-24 when the agenda names it; a form certified
    in December 2023 keeps its 2023 number."""
    import datetime as dt
    from boc_models import DocumentType
    from boc_votes import page_measures
    day = dt.date(2024, 1, 2)
    pages = [_form(1, "Commissioner Mauro G. Tucci No. 3-24", date="January 2, 2024"),
             _form(2, "Commissioner Mauro G. Tucci No. 04-23", date="January 2, 2024"),
             _form(3, "Commissioner Mauro G. Tucci No. 350-23", date="December 19, 2023",
                   body="WHEREAS, the Board\nadopted by the Board of Commissioners at a regular meeting held on "
                        "December 19, 2023")]
    pm, _ = page_measures(pages, DocumentType.RESOLUTION, 2024, known={day: {"RES 3-24", "RES 4-24"}},
                          packet_date=day)
    assert pm == {1: "RES 3-24", 2: "RES 4-24", 3: "RES 350-23"}


def test_a_form_filed_twice_in_a_packet_is_stored_once():
    """2021-09-21: RES 244-21 on p.17 and again on p.32-33. Marks that agree are kept once; a member marked
    differently on two copies is reported and that measure's grids are not stored."""
    from boc_models import VoteValue as V
    from boc_votes import CertifiedResult, CertifiedVote, _merge_repeated_forms
    res = CertifiedResult()
    res.votes = [CertifiedVote("RES 244-21", 17, k, V.AYE) for k in ("EVANS", "KELLY", "PETRACCO")]
    res.votes += [CertifiedVote("RES 244-21", 33, k, V.AYE) for k in ("EVANS", "PETRACCO", "TUCCI")]
    res.votes += [CertifiedVote("RES 245-21", 18, "EVANS", V.AYE), CertifiedVote("RES 245-21", 19, "EVANS", V.ABSENT)]
    _merge_repeated_forms(res)
    assert sorted((v.measure_id, v.page_number, v.commissioner) for v in res.votes) == [
        ("RES 244-21", 17, "EVANS"), ("RES 244-21", 17, "KELLY"), ("RES 244-21", 17, "PETRACCO"),
        ("RES 244-21", 33, "TUCCI")]
    assert [(e.measure_id, e.reason) for e in res.exceptions] == [("RES 245-21", "grid_conflict")]


def test_transcript_fills_members_a_signed_form_left_unmarked():
    """2024-06-18 RES 164-24: the form's grid marks only Tucci (absent). The members it shows no mark for keep the
    answers the transcript records; a member it does mark keeps the form's mark, and a transcript answer that
    differs from it is reported."""
    from boc_db import SCHEMA
    from boc_models import VoteRecord, VoteValue
    from boc_ordinances import SCHEMA as ORD_SCHEMA
    from boc_votes import TranscriptLedger, store_transcript
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA + ORD_SCHEMA)
    conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner, "
                 "vote, action, roll_call_seq, measure_match, vote_basis) VALUES ('r.pdf', 6, '2024-06-18', "
                 "'RES 164-24', '', 'TUCCI', 'ABSENT', 'adoption', 0, 'certified_record', 'certified_grid')")
    said = {"EVANS": VoteValue.AYE, "KELLY": VoteValue.AYE, "TUCCI": VoteValue.AYE}
    votes = [VoteRecord(source_file="m.pdf", page_number=40, meeting_date=D(2024, 6, 18), measure_id="RES 164-24",
                        measure_summary="", commissioner=k, vote=v, roll_call_seq=7, measure_match="spoken",
                        vote_basis="transcript") for k, v in said.items()]
    store_transcript(conn, "m.pdf", D(2024, 6, 18), TranscriptLedger(votes, [], set(said)))
    got = conn.execute("SELECT commissioner, vote, vote_basis FROM votes WHERE measure_id = 'RES 164-24' "
                       "ORDER BY 1").fetchall()
    assert got == [("EVANS", "AYE", "transcript"), ("KELLY", "AYE", "transcript"), ("TUCCI", "ABSENT", "certified_grid")]
    assert conn.execute("SELECT commissioner, reason, raw_text FROM vote_exceptions").fetchall() == [
        ("TUCCI", "source_conflict", "transcript=AYE certified=ABSENT")]


def test_signed_form_settles_a_vote_the_transcript_did_not_capture():
    """A member the transcript did not capture on a measure the signed form records: the form's vote stands and the
    gap is not reported. A member the transcript shows out of the room (not called after stepping out) whom the
    form records as voting yes is a disagreement between the two (2022-08-16 RES 221-22)."""
    from boc_db import SCHEMA
    from boc_ordinances import SCHEMA as ORD_SCHEMA
    from boc_votes import Exception_, TranscriptLedger, store_transcript
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA + ORD_SCHEMA)
    for who, vote in (("TUCCI", "AYE"), ("EVANS", "AYE"), ("KELLY", "ABSENT")):
        conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, "
                     "commissioner, vote, action, roll_call_seq, measure_match, vote_basis) VALUES "
                     "('r.pdf', 5, '2022-08-16', 'RES 221-22', '', ?, ?, 'adoption', 0, 'certified_record', "
                     "'certified_grid')", (who, vote))
    flags = [Exception_(128, "RES 221-22", "TUCCI", "Not called for this vote; said to have stepped out on p.127 and "
                                                    "not heard voting since", "not_recorded"),
             Exception_(128, "RES 221-22", "KELLY", "Not called for this vote; said to have stepped out on p.120 and "
                                                    "not heard voting since", "not_recorded"),
             Exception_(128, "RES 221-22", "EVANS", "Member present at roll call but no response captured for this vote",
                        "not_recorded"),
             Exception_(128, "RES 222-22", "EVANS", "Member present at roll call but no response captured for this vote",
                        "not_recorded")]
    store_transcript(conn, "m.pdf", D(2022, 8, 16), TranscriptLedger([], flags, {"TUCCI", "EVANS", "KELLY"}))
    got = conn.execute("SELECT measure_id, commissioner, reason, raw_text FROM vote_exceptions ORDER BY 1, 2").fetchall()
    assert got == [("RES 221-22", "TUCCI", "source_conflict", "transcript=not called (said to have stepped out on "
                    "p.127 and not heard voting since) certified=AYE"),
                   ("RES 222-22", "EVANS", "not_recorded", "Member present at roll call but no response captured for "
                    "this vote")]
