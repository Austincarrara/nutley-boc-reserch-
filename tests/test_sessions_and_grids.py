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


# --- typed minutes ----------------------------------------------------------------------------

def test_continued_meeting_held_on():
    def sittings(t: str) -> list[str]:
        return [re.sub(r"\s+", " ", m.group(1)) for m in _TM_CONTINUED.finditer(t)]
    assert sittings("Continued Meeting of Tuesday, July 15, 2008\nheld on Wednesday, July 16 2008") == ["July 16 2008"]
    assert sittings("A continued meeting of January 26, 2010 was held on Friday, January 29,\n2010") == ["January 29, 2010"]
    assert sittings("A continued meeting will be held on Friday, September 21, 2012 at") == []
    assert sittings("(Continued Meeting of Tuesday, September 4, 2012)") == []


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
