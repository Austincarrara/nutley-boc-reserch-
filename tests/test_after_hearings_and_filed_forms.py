"""Votes right after an ordinance's hearing, calls the scans garbled, and the numbers of the signed forms filed with
the minutes. The wording is the minutes' own; each test names the meeting and page it comes from."""

from __future__ import annotations

import datetime as dt
import sqlite3

import pytest

from boc_db import SCHEMA
from boc_ingest import bound_in_forms, own_identity
from boc_models import DocumentMeta, DocumentType, PageText, VoteValue
from boc_pdf import second_column_at
from boc_votes import (AgendaItem, MeasureTexts, _hearing_verbs, _noted_vote, _spoken_resolutions, _tidy_note, _tm_roll_calls,
                       attachment_measures, build_transcript_votes, filed_page_kind, parse_agenda, parse_transcript_rollcalls, to_turns)

D = dt.date


def P(n: int, text: str) -> PageText:
    return PageText(page_number=n, text=text, ocr=False)


ROLL = ("MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
        "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
        "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
        "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
        "MADAM CLERK: Mayor Cocchiola?\nMAYOR COCCHIOLA: Aye.\n")


def labels(text: str, day: dt.date, agenda: list[AgendaItem], **kw) -> list[tuple[str, str]]:
    led = build_transcript_votes("t.pdf", [P(1, text)], day, agenda, **kw)
    return [x for _, x in sorted({(v.roll_call_seq, (v.measure_id, v.action)) for v in led.votes})]


def adopt(no: str, title: str) -> AgendaItem:
    return AgendaItem(f"ORD {no}", "ordinance_adopt", "EVANS", title, 1)


# ---- calls the scans garbled ----------------------------------------------------------------------------------------

def votes_of(text: str) -> list[tuple[str, str]]:
    calls = parse_transcript_rollcalls([P(1, text)])
    return [(e.name.upper(), str(getattr(e.value, "value", e.value))) for rc in calls for e in rc.entries]


def test_garbled_titles_and_clerk_labels_still_call_the_roll():
    """2012-06-05 p.17 ('Cormnissioner'), 2014-11-25 p.28 ('MADAM CLER!,:', 'MADAM CL: ;::RK:'), 2012-07-03 p.34."""
    text = ("UNIDENTIFIED SPEAKER: Move the ordinance.\nUNIDENTIFIED SPEAKER: Second.\n"
            "THE CLERK: Cormnissioner Rogers.\nCOMMISSIONER ROGERS: Aye.\n"
            "MADAM CLER!,: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
            "MADAM CL: ;::RK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
            "( 25 MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
            "THE CLERK: Mayor Petracco.\nMAYOR PETRACCO: Aye.\n")
    assert votes_of(text) == [("ROGERS", "AYE"), ("TUCCI", "AYE"), ("EVANS", "AYE"), ("SCARPELLI", "AYE"),
                              ("PETRACCO", "AYE")]
    # an ordinary word before a surname is not a title
    assert "conversation TUCCI" in to_turns([P(1, "MR. HENNING: a conversation TUCCI had")])[0].text


def test_a_lost_call_and_answers_given_in_turn_are_votes():
    """2024-02-20 p.18: '(Audio interference).' for the call; 2025-07-15 p.23: four answers before the first call."""
    lost = ("COMMISSIONER EVANS: So moved.\nCOMMISSIONER TUCCI: Second.\n"
            "MADAM CLERK: (Audio interference).\nCOMMISSIONER KELLY: Aye.\n"
            "MADAM CLERK: Commissioner Evans.\nCOMMISSIONER EVANS: Aye.\n"
            "MADAM CLERK: Commissioner Petracco.\nCOMMISSIONER PETRACCO: Aye.\n"
            "MADAM CLERK: Mayor Scarpelli.\nMAYOR SCARPELLI: Aye.\n")
    assert votes_of(lost) == [("KELLY", "AYE"), ("EVANS", "AYE"), ("PETRACCO", "AYE"), ("SCARPELLI", "AYE")]
    in_turn = ("COMMISSIONER TUCCI: So move.\nCOMMISSIONER PETRACCO: Second.\nDEPUTY MAYOR EVANS: Aye.\n"
               "COMMISSIONER TUCCI: Aye.\nCOMMISSIONER SCARPELLI: Aye.\nCOMMISSIONER PETRACCO: Aye.\n"
               "MADAM CLERK: Mayor Kelly?\nMAYOR KELLY: Aye.\n")
    assert [n for n, v in votes_of(in_turn) if v == "AYE"] == ["EVANS", "TUCCI", "SCARPELLI", "PETRACCO", "KELLY"]


def test_a_resident_asking_the_members_what_they_think_is_no_roll_call():
    """2017-10-03 p.92-94: public comment on a school referendum."""
    text = ("MR. HENNING: Any other Commissioners? Commissioner Rogers.\n"
            "COMMISSIONER ROGERS: I'm very, very concerned about the tax rate. So, at this point, I'm opposed to it and "
            "that's my answer. Thank you.\n"
            "MR. HENNING: Thank you. Commissioner Petracco.\n"
            "COMMISSIONER PETRACCO: I have to say I -- I have to kind of echo Commissioner Rogers point of, you know, "
            "the taxes continuing to go up.\n"
            "MR. HENNING: Commissioner Evans.\n"
            "COMMISSIONER EVANS: Yes. For most of the Commissioners addressed, if you actually look at why the ratables "
            "went down, you'd see that.\n")
    assert parse_transcript_rollcalls([P(92, text)]) == []


# ---- the vote right after an ordinance's hearing ----------------------------------------------------------------------

@pytest.mark.parametrize("said, verbs", [
    ("COMMISSIONER EVANS: Close the --------------------------- Public Hearing.", ["close"]),       # 2010-12-07 p.52
    ("We need a vote on the closure of the public hearing.", ["close"]),                          # 2010-12-07 p.50
    ("Would you close the hearing?", ["close"]),                                                  # 2012-10-16 p.5
    ("I move that the public portion -- I'm sorry -- the public hearing COMMISSIONER TUCCI: Is closed.", ["close"]),
    ("MAYOR TUCCI: Okay, I'll open the public hearing. UNIDENTIFIED SPEAKER: Close.", ["open", "close"]),   # 2012-03-06
    ("we need to open the public hearing. COMMISSIONER EVANS: Close it. MAYOR PETRACCO: Second.", ["open", "close"]),
    ("Open up the public hearing.", ["open"]),
])
def test_hearing_motions_in_the_words_used(said, verbs):
    assert _hearing_verbs(said) == verbs


def test_line_numbers_inside_the_motion_do_not_hide_the_adoption():
    """2011-06-07 p.11-12: 'Move the 8 9 1 5 0 ordinance.' (the page's line numbers) is the vote on Ordinance 3165."""
    text = ("COMMISSIONER EVANS: A public hearing regarding the changes to handicap parking spots on Dodd Street and "
            "Hillside Avenue. It's number 3165. There's no one. Motion to close the public hearing.\n"
            "UNIDENTIFIED COMMISSIONER: Second.\n" + ROLL +
            "COMMISSIONER EVANS: Move the 8 9 1 5 0 ordinance.\nUNIDENTIFIED COMMISSIONER: Second.\n" + ROLL)
    got = labels(text, D(2011, 6, 7), [adopt("3165", "HANDICAPPED PARKING")])
    assert got == [("HEARING ORD 3165", "approval"), ("ORD 3165", "adoption")]


def test_an_ordinance_moved_after_another_items_hearing_is_the_one_heard_and_not_voted_on():
    """2011-06-07 p.13-27: the hearings on 3166 and on the budget close; 'Go back and move the ordinance on the capital
    ... bank cap ... Move the ordinance for the cap bank.' is the vote on 3166."""
    text = ("COMMISSIONER EVANS: Is there anyone here this evening that would like to address the board with respect to "
            "ordinance number 31 66? No one. Motion to close the public hearing.\nUNIDENTIFIED COMMISSIONER: Second.\n"
            + ROLL +
            "MAYOR COCCHIOLA: Is there anyone else that would like to speak to the board this evening in respect to the "
            "2011 budget?\nCOMMISSIONER EVANS: Move the close the public hearing.\nUNIDENTIFIED COMMISSIONER: Second.\n"
            + ROLL +
            "COMMISSIONER EVANS: The point of order, Mayor. Go back and move the ordinance on the capital\n"
            "MADAM CLERK: I thought we did.\nCOMMISSIONER EVANS: bank cap. Move the ordinance for the cap bank .\n"
            "UNIDENTIFIED COMMISSIONER: Second.\n" + ROLL)
    got = labels(text, D(2011, 6, 7), [adopt("3166", "CAP BANK")])
    assert got == [("HEARING ORD 3166", "approval"), ("BUDGET HEARING", "approval"), ("ORD 3166", "adoption")]


@pytest.mark.parametrize("motion", [
    "UNIDENTIFIED SPEAKER: (Indiscernible) the ordinance.\nUNIDENTIFIED SPEAKER: Second.\n",        # 3196, 2012-03-06 p.9
    "COMMISSIONER EVANS: I move the order.\nCOMMISSIONER TUCCI: Second.\n",                         # 2011-12-20 p.9
    "COMMISSIONER EVANS: Move (indiscernible).\nCOMMISSIONER TUCCI: Second.\n",                     # 2016-09-06 p.25
    "MADAM CLERK: We need to move the ordinance.\nCOMMISSIONER EVANS: So moved.\nCOMMISSIONER TUCCI: Second.\n",
    "COMMISSIONER TUCCI: Second.\n",                                                                # 2013-04-25 p.5
])
def test_the_motion_after_the_hearing_as_the_recording_left_it(motion):
    text = ("COMMISSIONER EVANS: I have another public hearing regarding 3196 which is a bond ordinance to finish "
            "capitalizing the estimated cost for renovating the police desk in public safety in the amount of "
            "$300,000.\nMAYOR COCCHIOLA: Okay, I'll open the public hearing.\nUNIDENTIFIED SPEAKER: Close.\n"
            "UNIDENTIFIED SPEAKER: Second.\n" + ROLL + motion + ROLL)
    got = labels(text, D(2012, 3, 6), [adopt("3196", "BOND ORDINANCE POLICE DESK")])
    assert got == [("HEARING ORD 3196", "approval"), ("ORD 3196", "adoption")]


def test_a_number_the_scan_spaced_out_and_a_hearing_continued_from_the_last_meeting():
    """2011-10-04 p.13 and p.39: 'ordinance number 317 8'; the agenda lists 3178 under introductions, but a vote after
    its own hearing is the adoption."""
    text = ("COMMISSIONER EVANS: ordinance number 317 8 which is to add a handicapped parking spot on Howard Place. Is "
            "there anyone else that would like to address the board this evening on this matter? Move to close the public "
            "hearing.\nCOMMISSIONER SCARPELLI: Second.\n" + ROLL +
            "COMMISSIONER EVANS: Move the ordinance.\nCOMMISSIONER TUCCI: Second.\n" + ROLL)
    intro = AgendaItem("ORD 3178", "ordinance_intro", "PETRACCO", "HANDICAPPED PARKING", 1)
    assert labels(text, D(2011, 10, 4), [intro]) == [("HEARING ORD 3178", "approval"), ("ORD 3178", "adoption")]


def test_an_adoption_moved_at_the_meeting_after_the_hearing():
    """2014-03-04 p.8-9: 'We did not make a motion to actually move and adopt.' The agenda heads the item 'ORDINANCE
    PUBLIC HEARINGS: ADOPTION OF ORDINANCE', which the reader took for part of the introductions."""
    text = ("MAYOR PETRACCO: Okay. I have an ordinance that we had the public meeting that we did hold a public hearing at "
            "the last meeting, February 18th. We did not make a motion to actually move and adopt. So this evening, we're "
            "making a motion to adopt the ordinance, ordinance number 3278, an ordinance to amend an ordinance entitled "
            "an ordinance to fix the salaries of certain officers. And that would be ordinance 3278.\nMAYOR PETRACCO: "
            "Okay. I move the ordinance. So we need a second.\nCOMMISSIONER EVANS: Second.\n"
            "MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nMADAM CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: Aye.\nMADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
            "MADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Aye.\n")
    intro = AgendaItem("ORD 3278", "ordinance_intro", "PETRACCO", "SALARIES OF CERTAIN OFFICERS", 2)
    assert labels(text, D(2014, 3, 4), [intro]) == [("ORD 3278", "adoption")]
    items = parse_agenda([P(1, "ORDINANCE INTRODUCTIONS: (1)\nCommissioner Rogers/Ordinance No. 3279\n\"AN ORDINANCE TO "
                               "AMEND CHAPTER 29\""),
                          P(2, "ORDINANCE PUBLIC HEARINGS: ADOPTION OF ORDINANCE\nA public hearing concerning ordinance no. "
                               "3278 was duly held on Tuesday,\nFebruary 18, 2014.\nMayor Petracco/Ordinance No. 3278\n"
                               "\"AN ORDINANCE TO AMEND THE SALARIES\"")])
    assert {i.measure_id: i.item_type for i in items} == {"ORD 3279": "ordinance_intro", "ORD 3278": "ordinance_adopt"}


def test_typed_motion_with_its_first_letter_cut_off():
    """2012-05-01 p.6: the scan clipped the page's left edge, 'otion to adopt on second and final reading by ...'."""
    text = ("Ordinance No. 3201\nMotion to open the public hearing by Mayor Tucci seconded by Commissioner Evans. All ayes on "
            "a roll call vote.\notion to close the public hearing by Commissioner Evans, seconded by Commissioner Scarpelli. "
            "All Ayes.\notion to adopt on second and final reading by Commissioner Evans, seconded by Commissioner "
            "Scarpelli. All ayes on a roll call vote.\n")
    rcs = _tm_roll_calls(text, lambda at: 6, "2012-05-01", {})
    assert [(r.mid, r.action) for r in rcs][-1] == ("ORD 3201", "adoption")
    assert len(rcs) == 3
    # 'promotion to ...' is no motion
    assert _tm_roll_calls("the promotion to Captain by Commissioner Petracco, seconded by Commissioner Evans.",
                          lambda at: 1, "2012-05-01", {}) == []


def test_the_vote_before_an_ordinances_own_hearing_is_not_its_adoption():
    """2014-08-05 p.91: 'Ordinance number 3293 ... We need to move it, Commissioner.' is the vote on 3291, whose
    hearing had just closed; 3293 is heard and moved next."""
    text = ("COMMISSIONER EVANS: Ordinance number 3291. Anybody to be heard? Motion to close the public hearing.\n"
            "COMMISSIONER TUCCI: Second.\n" + ROLL +
            "COMMISSIONER EVANS: Ordinance number 3293 amends chapter 700 of the zoning code.\n"
            "MADAM CLERK: We need to move it, Commissioner.\nCOMMISSIONER EVANS: I move the ordinance.\n"
            "COMMISSIONER TUCCI: Second.\n" + ROLL +
            "COMMISSIONER EVANS: Ordinance number 3293. Anybody to be heard? Motion to close the public hearing.\n"
            "COMMISSIONER TUCCI: Second.\n" + ROLL +
            "COMMISSIONER EVANS: Move the ordinance.\nCOMMISSIONER TUCCI: Second.\n" + ROLL)
    got = labels(text, D(2014, 8, 5), [adopt("3291", "SALARIES"), adopt("3293", "ZONING CODE CHAPTER 700")])
    assert got == [("HEARING ORD 3291", "approval"), ("ORD 3291", "adoption"),
                   ("HEARING ORD 3293", "approval"), ("ORD 3293", "adoption")]


def test_votes_put_off_are_tabled_not_adopted():
    """2008-07-15 p.42 (Ordinance 3063) and 2025-05-06 p.103 (Resolution 116-25)."""
    text = ("COMMISSIONER EVANS: Ordinance number 3063. Anybody to be heard? Motion to close the public hearing.\n"
            "COMMISSIONER TUCCI: Second.\n" + ROLL +
            "COMMISSIONER EVANS: Motion to table the vote until tomorrow afternoon at 5 p.m.\nCOMMISSIONER TUCCI: Second.\n"
            + ROLL)
    assert labels(text, D(2008, 7, 15), [adopt("3063", "BOND ORDINANCE")])[-1] == ("ORD 3063", "tabled")
    res = ("COMMISSIONER EVANS: Resolution 116-25 would be read tonight if we were adopting our budget. We are not. I need "
           "a motion to table this resolution for this evening.\nCOMMISSIONER TUCCI: Second.\n" + ROLL)
    item = AgendaItem("RES 116-25", "resolution", "EVANS", "Adopt the 2025 municipal budget", 3)
    assert labels(res, D(2025, 5, 6), [item]) == [("RES 116-25", "tabled")]


# ---- the signed forms filed with the minutes ---------------------------------------------------------------------------

def form(n: int, number: str, body: str, by: str = "Commissioner Evans", date: str = "May 15, 2012") -> PageText:
    return P(n, f"BOARD OF COMMISSIONERS\nTOWNSHIP OF NUTLEY, NEW JERSEY\nResolution\nIntroduced by: {by} Date: {date}\n"
                f"Seconded by: Commissioner Tucci No. {number}\nBE IT RESOLVED, by the Board of Commissioners of the Township "
                f"of Nutley, County of Essex, State of New Jersey that {body}\nRecord of Vote Commissioner Mayor\nYes X X X X X")


def test_an_unreadable_number_is_settled_by_the_forms_filed_around_it():
    """2012-05-15 p.78-84: 'No. I 12-12', '113-12', '11t-12_t', '118-12': the clerk filed them in number order."""
    day = D(2012, 5, 15)
    pages = [form(78, "I 12-12", "Alphonse Petracco be appointed as Mayor."), form(79, "113-12", "Steven Rogers be appointed."),
             form(80, "114-12", "Mauro G. Tucci be appointed."), form(81, "115-12", "Thomas J. Evans be appointed."),
             form(82, "11t-12_t", "Joseph P. Scarpelli be appointed."), form(83, "117-12", "the meetings be held.")]
    got, _, _ = attachment_measures(pages, 2012, day, {day: {"RES 113-12"}})
    assert [got[n] for n in range(78, 84)] == [f"RES {n}-12" for n in (112, 113, 114, 115, 116, 117)]


def test_the_count_never_overrules_the_digits_that_were_read():
    """A form that reads '125-12' between 113-12 and 115-12 is not made 114-12."""
    day = D(2012, 5, 15)
    pages = [form(1, "113-12", "a."), form(2, "I25-I2", "b."), form(3, "115-12", "c.")]
    got, _, _ = attachment_measures(pages, 2012, day, {day: {"RES 113-12", "RES 115-12"}})
    assert got.get(2) != "RES 114-12"


def test_what_a_filed_page_starts():
    """The second form layout and the State's budget form start a form; an ordinance, a legal notice, the bill list and
    the State's budget sheets belong to no form (2012-02-07 p.190 and p.205, 2011-05-03 p.62 and p.65)."""
    turned = ("Board of Commissioners\nTOWNSHIP OF NUTLEY, NEW JERSEY\nResolution\nFebruary 7, 2012\nIntroduced by "
              "Commissioner Thomas J. Evans Date\nCommissioner Joseph P. Scarpelli 28-12\nSeconded by No.\nRESOLUTION "
              "AUTHORIZING THE EXECUTION AND DELIVERY OF LOAN AGREEMENTS")
    budget = ("Introduced by Commissioner Thomas J. Evans\nSeconded by Commissioner Mauro G. Tucci\nRoll Call:\n\"Aye\"\n"
              "RESOLUTION NO. 112-11\nPetracco Absent/Excused")
    assert [filed_page_kind(P(1, t)) for t in (turned, budget)] == ["form", "form"]
    for other in ("Ordinance No. 3191\nIntroduced by Commissioner Petracco\nIntroduced on January 17, 2012",
                  "NOTICE IS HEREBY GIVEN, that the following Ordinance was approved for final adoption",
                  "ORIGINAL'\n2011 MUNICIPAL DATA SHEET\n(MUST ACCOMPANY 2011 BUDGET)\nMUNICIPALITY: Township of Nutley"):
        assert filed_page_kind(P(1, other)) == "other"
    assert filed_page_kind(P(1, "WHEREAS, the Township has the funds; and\nWHEREAS, the CFO certifies them")) == ""
    # labels that lost letters to the scan: 6-15 (2015-01-06 p.30) was taken for a page of 5-15, 59-13 (2013-02-19 p.79)
    for garbled in ("BOARD OF COMMISSIONERS\nTOWN H1P OF N TL Y EW JER EY\nResolution\nlnrroduced by: Commissioner Mauro a "
                    "Tucci read for Commission ThomasJ. Evans Date: January 6, 2015\neconded by: Mayor Alphonse Petracco o. 6-15",
                    "BOARD OF COMMISSIONERS\nTOWNSHIP OF NUTLEY, NEW JERSEY\nResolution\ntraduced by: Mayor Alphonse Petracco "
                    "Dale: - -\n0econded by: Commissioner Joseph P. Scarpelli No. 59-13"):
        assert filed_page_kind(P(1, garbled)) == "form"
    got, _, _ = attachment_measures([P(205, turned), P(206, "WHEREAS, more of the same resolution"),
                                     P(207, "Ordinance No. 3191\nIntroduced by Commissioner Petracco")], 2012, D(2012, 2, 7))
    assert got == {205: "RES 28-12", 206: "RES 28-12"}      # the ordinance is not a page of 28-12


def test_a_one_sentence_resolution_is_known_by_its_own_words():
    """The 2012 reorganization: 'that Steven Rogers be appointed as Director of Public Affairs' (No. 113-12)."""
    boiler = ("BE IT RESOLVED, by the Board of Commissioners of the Township of Nutley, County of Essex, State of New Jersey "
              "that {} .\nI, Evelyn Rosario, Township Clerk of the Township of Nutley, do hereby certify that the foregoing "
              "is a true copy")
    texts = MeasureTexts({"RES 113-12": boiler.format("Steven Rogers be appointed as Director of Public Affairs"),
                          "RES 114-12": boiler.format("Mauro G. Tucci be appointed as Director of Parks and Public Property"),
                          "RES 115-12": boiler.format("Thomas J. Evans be appointed as Director of Revenue and Finance")})
    said = ("MR. EVANS: Be it resolved by the Board of Commissioners of the Township of Nutley, County of Essex, State of New "
            "Jersey that {} . So moved. MR. TUCCI: Second.")
    assert texts.match_short(said.format("Steven Rogers be appointed as Director of Public Affairs"), set()) == "RES 113-12"
    # a department no form of this set names stays unnamed
    assert texts.match_short(said.format("Alphonse Petracco be appointed director of public safety"), set()) is None


def test_bound_in_forms_take_their_settled_numbers():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO processed_files (sha256, source_file, meeting_date, document_type, page_count, ingested_at) VALUES "
                 "('x', 'm.pdf', '2012-05-15', 'minutes', 4, '')")
    pages = [P(1, "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nMAYOR PETRACCO: Motion to adjourn."),
             form(2, "113-12", "Steven Rogers be appointed as Director of Public Affairs."),
             form(3, "11t-12_t", "Joseph P. Scarpelli be appointed as Director of Public Works."),
             form(4, "115-12", "Thomas J. Evans be appointed as Director of Revenue and Finance.")]
    conn.executemany("INSERT INTO pages VALUES ('m.pdf', ?, ?, 0)", [(p.page_number, p.text) for p in pages])
    forms = bound_in_forms(conn, "m.pdf")
    assert sorted(forms) == ["RES 113-12", "RES 114-12", "RES 115-12"]
    assert "Public Works" in forms["RES 114-12"]


# ---- files the Township's links mislabel, and sheets with two transcript pages --------------------------------------------

def test_a_file_is_what_its_own_heading_says():
    """The August 20, 2013 links are swapped; the 'Agenda' of February 16, 2010 is the minutes of February 2, 2010."""
    def meta(kind: DocumentType, day: dt.date) -> DocumentMeta:
        return DocumentMeta(source_file="f.pdf", meeting_date=day, document_type=kind, title="")
    minutes = [P(1, "Township of Nutley\nMeeting Minutes\nTuesday, February 2, 2010")]
    got = own_identity(meta(DocumentType.AGENDA, D(2010, 2, 16)), minutes, transcript=False)
    assert (got.document_type, got.meeting_date) == (DocumentType.MINUTES, D(2010, 2, 2))
    agenda = [P(1, "Agenda - Tuesday, August 20, 2013\nCALL TO ORDER"), P(2, "RESOLUTIONS: (8)")]
    got = own_identity(meta(DocumentType.MINUTES, D(2013, 8, 20)), agenda, transcript=False)
    assert (got.document_type, got.meeting_date) == (DocumentType.AGENDA, D(2013, 8, 20))
    # a file that is what its link says is left alone, and so is a transcript posted as minutes
    kept = meta(DocumentType.MINUTES, D(2013, 8, 20))
    assert own_identity(kept, [P(1, "TOWNSHIP OF NUTLEY PUBLIC MEETING 8-20-2013")], transcript=True) is kept


def test_a_sheet_with_two_transcript_pages_side_by_side():
    """The 2016-01-05 minutes print four transcript pages to a sheet, each with its line numbers 1-25."""
    def numbers(x: float) -> list[dict]:
        return [{"text": str(n), "x0": x, "x1": x + 8, "top": top * 300 + n * 11.0} for top in (0, 1) for n in range(1, 26)]
    sheet = numbers(40) + numbers(330) + [{"text": "ordinance", "x0": 60, "x1": 110, "top": 30.0}]
    assert second_column_at(sheet) == pytest.approx(329)
    assert second_column_at(numbers(40)) is None                     # one numbered page
    assert second_column_at([{"text": "7", "x0": 40, "x1": 46, "top": 10.0}]) is None


def test_a_resolution_put_off_as_it_is_named_is_not_what_the_vote_is_on():
    # 2021-08-03 p.15: the tax refund (181-21) was voted, not the change order the speaker had just tabled
    said = ("I have three resolutions for this evening. The first one, 80 -- 180-21, which is a change order for CME "
            "Associates, I'm going to table that for this evening and revisit it at our next meeting. Next resolution. Be "
            "it resolved by the Board of Commissioners that the Treasurer be authorized to refund overpayments of tax "
            "charges in the amount of $996.10 for Block 2900, Lot 17. So move.")
    assert _spoken_resolutions(said, "21") == []
    # 2014-11-06 p.10 and 2025-12-02 p.34
    assert _spoken_resolutions("Resolution number 260-14 is not on the agenda for this evening. It's been pulled for the "
                                  "future meeting. Shall I continue?", "14") == []
    assert _spoken_resolutions("Then for Mayor Kelly, Resolutions Number 245-25 and 346-25, we'll hold those. We're "
                                  "going to need a short executive.", "25") == []
    # a number read and voted keeps its label, whatever is held afterwards
    assert _spoken_resolutions("Resolution 12-21, authorizing a tax refund. So moved. I'll hold it to three minutes.", "21") \
        == ["RES 12-21"]


# ---- roll calls broken off, split names, notes beside the marks -----------------------------------------------------

def test_a_roll_call_broken_off_by_a_remark_is_one_vote():
    """2025-10-07 p.23-24: 'Oh, I'm sorry. I didn't finish the --'."""
    text = ("COMMISSIONER EVANS: I move the resolution.\nCOMMISSIONER SCARPELLI: Second.\n"
            "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
            "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Yes. I want to thank Deputy Mayor Evans.\n"
            "COMMISSIONER PETRACCO: Our pleasure. Okay. Whereas, Italian American --\n"
            "MADAM CLERK: Oh, I'm sorry. I didn't finish the --\nCOMMISSIONER PETRACCO: I'm so sorry.\n"
            "MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
            "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
            "MADAM CLERK: Mayor Kelly?\nMAYOR KELLY: Aye.\n")
    calls = parse_transcript_rollcalls([P(1, text)])
    assert [[e.name.upper() for e in rc.entries] for rc in calls] == [["EVANS", "TUCCI", "SCARPELLI", "PETRACCO", "KELLY"]]
    # a new motion in between: two votes
    two = text.replace("MADAM CLERK: Oh, I'm sorry. I didn't finish the --\n", "COMMISSIONER PETRACCO: I move the resolution.\n")
    assert len(parse_transcript_rollcalls([P(1, two)])) == 2


def test_a_member_who_broke_off_the_roll_call_votes_in_between():
    """2014-07-15 p.90-91: 'let's have it on the record and make sure we know that. Aye.'"""
    text = ("COMMISSIONER SCARPELLI: Move the ordinance.\nCOMMISSIONER TUCCI: Second.\n"
            "MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\n"
            "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
            "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: With the proviso that we revisit this.\n"
            "UNIDENTIFIED SPEAKER: That is, in fact, a condition, correct.\n"
            "MADAM CLERK: Commissioner Evans, for the record, that is an aye?\nCOMMISSIONER EVANS: Yes.\n"
            "MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
            "MADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Aye.\n")
    assert dict(votes_of(text)) == dict.fromkeys(("ROGERS", "TUCCI", "EVANS", "SCARPELLI", "PETRACCO"), "AYE")
    assert len(parse_transcript_rollcalls([P(1, text)])) == 1


def test_names_the_scan_split_are_joined():
    """2010-01-26 p.51: 'COMMISSIONER TUC CI', 'MAYOR COCC HIOLA'."""
    text = ("UNIDENTIFIED SPEAKER: Move the ordinance.\nUNIDENTIFIED SPEAKER: Second.\n"
            "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
            "MADAM CLERK: Commissioner Tuc ci?\nCOMMISSIONER TUC CI: Aye.\n"
            "MADAM CLERK: Mayor Cocc hiola?\nMAYOR COCC HIOLA: Aye.\n")
    assert dict(votes_of(text)) == dict.fromkeys(("EVANS", "TUCCI", "COCCHIOLA"), "AYE")


@pytest.mark.parametrize(("read", "note"), [
    ("XX Via Phone", "Via Phone"), ("»¢ Via Video Conference", "Via Video Conference"), ("a via Zoom", "via Zoom"),
    ("(Exited the meeting@@ 7:59PM)", "(Exited the meeting @ 7:59PM)"), ("Abst ained", "ABSTAINED"),
    ("X (Due to Conflict)", "(Due to Conflict)"), ("Excused from 8:45PM to 8:52PM", "Excused from 8:45PM to 8:52PM")])
def test_notes_are_kept_without_the_mark(read, note):
    assert _tidy_note(read) == note


def test_a_note_says_what_the_mark_means():
    """Cocchiola, 2010-12-30 p.62 (typed in the Absent/Excused row); Tucci, 2017-08-15 p.3 (in the Not Voting row)."""
    assert _noted_vote(VoteValue.ABSENT, "ABSTAINED DUE TO CONFLIECT") == VoteValue.ABSTAIN
    assert _noted_vote(VoteValue.ABSTAIN, "Stepped Away") == VoteValue.ABSENT
    assert _noted_vote(VoteValue.AYE, "Via Phone") == VoteValue.AYE
