"""Votes named by what is left of the night's agenda, numbers said in passing, several sittings in one file, and the
final agendas filed with the minutes. The wording is the minutes' and agendas' own; each test names where it comes from."""

from __future__ import annotations

import datetime as dt
import sqlite3

import pytest

from boc_db import SCHEMA
from boc_models import PageText, VoteValue
from boc_votes import (AgendaItem, _application_read, _next_item_in_answer, _numbers_moved, _sponsor_names, bound_agenda,
                       build_transcript_votes, load_agenda, parse_agenda, store_agenda, store_bound_agenda)

D = dt.date


def P(n: int, text: str) -> PageText:
    return PageText(page_number=n, text=text, ocr=False)


def roll(tucci: str = "Aye.") -> str:
    return ("MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
            "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
            "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
            f"MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: {tucci}\n"
            "MADAM CLERK: Mayor Cocchiola?\nMAYOR COCCHIOLA: Aye.\n")


def labels(text: str, day: dt.date, agenda: list[AgendaItem]) -> list[tuple[str, str]]:
    led = build_transcript_votes("t.pdf", [P(1, text)], day, agenda)
    return [x for _, x in sorted({(v.roll_call_seq, (v.measure_id, v.action)) for v in led.votes})]


def item(mid: str, kind: str, sponsor: str, words: str) -> AgendaItem:
    return AgendaItem(mid, kind, sponsor, words, 1)


# ---- several sittings in one file ------------------------------------------------------------------------------------

def test_the_same_vote_at_two_sittings_in_one_file_is_kept_twice():
    """2010-03-16_minutes_Minutes_df5af5.pdf holds the meetings of March 16, 23 and 30, each counting its roll calls from
    1: a vote of the first with the number and label of one of the second had been overwritten by it."""
    closed = "COMMISSIONER EVANS: I make a motion that we go into executive session.\nCOMMISSIONER TUCCI: Second.\n"
    pages = [P(1, "Board of Commissioners Public Meeting 3/16/10\n" + closed + roll("I abstain.")),
             P(2, "Board of Commissioners Public Meeting 3/23/10\n" + closed + roll())]
    led = build_transcript_votes("2010-03-16.pdf", pages, D(2010, 3, 16), [])
    tucci = [(v.meeting_date, v.measure_id, v.vote) for v in led.votes if v.commissioner == "TUCCI"]
    assert tucci == [(D(2010, 3, 16), "EXEC SESSION", VoteValue.ABSTAIN), (D(2010, 3, 23), "EXEC SESSION", VoteValue.AYE)]
    keys = [(v.roll_call_seq, v.measure_id, v.commissioner) for v in led.votes]
    assert len(keys) == len(set(keys)) == 10
    assert {v.roll_call_seq for v in led.votes if v.meeting_date == D(2010, 3, 23)} == {101}


# ---- the only one left -----------------------------------------------------------------------------------------------

def test_the_one_ordinance_on_second_reading():
    """2020-11-17 p.9: 'We have one ordinance on second reading. I will open the public hearing.' The agenda's one is 3460."""
    text = ("MAYOR TUCCI: We have one ordinance on second reading. I will open the public hearing.\n"
            "COMMISSIONER EVANS: Move to close the public hearing.\nCOMMISSIONER PETRACCO: Second.\n" + roll() +
            "COMMISSIONER EVANS: Move the ordinance.\nCOMMISSIONER PETRACCO: Second.\n" + roll())
    agenda = [item("ORD 3460", "ordinance_adopt", "EVANS", "AN ORDINANCE TO AMEND CHAPTER 228 ENTITLED VEHICLES AND TRAFFIC")]
    assert labels(text, D(2011, 6, 7), agenda) == [("HEARING ORD 3460", "approval"), ("ORD 3460", "adoption")]


def test_two_ordinances_due_leave_the_vote_unnamed():
    text = ("MAYOR TUCCI: I will open the public hearing.\nCOMMISSIONER EVANS: Move to close the public hearing.\n"
            "COMMISSIONER PETRACCO: Second.\n" + roll() + "COMMISSIONER EVANS: Move the ordinance.\n"
            "COMMISSIONER PETRACCO: Second.\n" + roll())
    agenda = [item(f"ORD {n}", "ordinance_adopt", "EVANS", f"AN ORDINANCE TO AMEND CHAPTER {n}") for n in (3460, 3461)]
    assert not [m for m, _ in labels(text, D(2011, 6, 7), agenda) if m.startswith("ORD ")]


def test_the_vote_that_ends_the_meeting():
    """2017-08-01 p.20: 'Anybody else want to address the Board of Commissioners this evening? Seeing none.'"""
    text = ("MAYOR COCCHIOLA: Anybody else want to address the Board of Commissioners this evening? Seeing none.\n"
            "COMMISSIONER TUCCI: Move that we close.\nCOMMISSIONER EVANS: Second.\n" + roll())
    assert labels(text, D(2011, 8, 2), []) == [("ADJOURN", "approval")]


# ---- numbers said in passing -----------------------------------------------------------------------------------------

def test_a_number_a_resident_asked_about_is_not_what_was_moved():
    """2022-10-18 p.9-12: Nos. 280-22 and 275-22 were asked about from the floor; the motion was No. 278-22's."""
    text = ("MR. SMITH: I have a question about Resolution 280-22 and Resolution 275-22. What are they for?\n"
            "COMMISSIONER EVANS: I will explain both when we come to them.\nMR. SMITH: Thank you.\n"
            "MAYOR COCCHIOLA: Anybody else? Seeing none.\n"
            "COMMISSIONER EVANS: Resolution 278-22. Be it resolved that the Township Treasurer refund the sum of $1,250.00. "
            "I so move.\nCOMMISSIONER TUCCI: Second.\n")
    agenda = {f"RES {n}-22": item(f"RES {n}-22", "resolution", "EVANS", "") for n in (275, 278, 280)}
    assert _numbers_moved(text, "22", agenda) == ["RES 278-22"]


def test_a_request_the_clerk_reads_is_known_as_one():
    """2012-01-17 p.4: the vote on which Mayor Cocchiola abstained."""
    read = ("MADAM CLERK: Yes Mayor. I have one\nitem of correspondence from the Franklin\nSteakhouse. The Franklin Steakhouse is\n"
            "seeking permission to submit an application to\nthe Division of ABC for a petition to extend a\nliquor license "
            "premises for an event to be\nheld on Saturday, March 3rd, 2012.\nI need a motion, Mayor.\n"
            "COMMISSIONER SCARPELLI: Moved.\nCOMMISSIONER PETRACCO: Second.\n")
    assert "Franklin" in _application_read(read)
    assert labels(read + roll(), D(2012, 1, 17), []) == [("COMMUNICATIONS", "approval")]
    assert _application_read("MADAM CLERK: Resolution 21-12, sponsored by Commissioner Evans, be it resolved that the Township "
                             "Treasurer issue a check.\nCOMMISSIONER TUCCI: So moved.\n") == ""


def test_an_answer_that_runs_into_the_next_resolution():
    """2024-01-02 p.18."""
    said = "Aye Be it resolved by the Board of Commissioners that Joseph Donatiello, be appointed Municipal Township Public Defender"
    assert _next_item_in_answer(said).startswith("Be it resolved")
    assert _next_item_in_answer("Aye. Thank you all for coming.") == ""


# ---- sponsors --------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("printed, sponsor", [
    ("COMMISSIONER ALPHONSE PETRACO", "PETRACCO"),                       # 2020-02-04
    ("Mayor Alphonse Petrraco", "PETRACCO"),                             # 2012-01-17
    ("COMMISSIONER THOMAS J. EVAIIS", "EVANS"),                          # 2019-04-02
    ("COMMISSIONER THOMAS J.", "EVANS"),                                 # 2025-07-01: the surname was left out
    ("JOSEPH P. SCARPELLI AND COMMISSIONER THOMAS J. EVANS", "SCARPELLI, EVANS"),
    ("MAYOR MAURO G. TUCCI ON BEHALF OF THE BOARD OF COMMISSIONERS", "TUCCI"),
])
def test_sponsors_as_the_members_spell_their_names(printed, sponsor):
    assert _sponsor_names(printed) == sponsor


def test_a_title_that_is_a_sentence_about_the_board_is_not_the_sponsors():
    """2021-03-16 p.2 (sponsor had been read as 'ORDINANCE') and 2017-08-15 p.2 ('ADOPT')."""
    items = parse_agenda([P(2, "ORDINANCE (S) INTRODUCTIONS: (2)\nORDINANCE NO. 3467/ COMMISSIONER JOSEPH P. SCARPELLI\n"
                               "The Board of Commissioners for the Township of Nutley adopted Ordinance\n"
                               "#3013 on July 5, 2007 entitled Chapter 622 Stormwater Control\n"
                               "COMMISSIONER STEVEN L. ROGERS / ORDINANCE NO. 3368\n"
                               "THE BOARD OF COMMISSIONERS BELIEVES IT IS IN THE BEST INTEREST OF THIS TOWNSHIP TO ADOPT\n"
                               "REASONABLE REGULATIONS TO REDUCE COST")])
    assert [(i.measure_id, i.sponsor, i.description[:28]) for i in items] == [
        ("ORD 3467", "SCARPELLI", "The Board of Commissioners f"), ("ORD 3368", "ROGERS", "THE BOARD OF COMMISSIONERS B")]


# ---- the final agenda filed with the minutes --------------------------------------------------------------------------

FINAL = ("AGEEN DDA\nTuesday, September 15, 2015\nROLL CALL\nMeeting notice under the Open Public Meetings Act\n"
         "RESOLUTIONS: (2)\nCommissioner Evans: (2)\nNo. 267-15/Authorize Award of Contract/Reliance Graphics, Inc.\n"
         "No. 268-15/Establish Guidelines for Recording of Board Meetings by Private Citizens\nADJOURNMENT")


def test_the_agenda_filed_with_the_minutes_adds_what_the_posted_one_lacks():
    """2015-09-15_minutes_Minutes_f09438.pdf p.51: No. 268-15 is on no posted agenda."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    day = D(2015, 9, 15)
    store_agenda(conn, "agenda.pdf", day, [item("RES 267-15", "resolution", "EVANS",
                                                "Authorize Award of Contract/Reliance Graphics, Inc.")])
    pages = [P(50, "transcript"), P(51, FINAL)]
    assert [a.measure_id for a in bound_agenda(pages, day)] == ["RES 267-15", "RES 268-15"]
    assert store_bound_agenda(conn, "minutes.pdf", day, pages) == 1
    assert "Recording of Board Meetings" in {a.measure_id: a.description for a in load_agenda(conn, day)}["RES 268-15"]
    assert bound_agenda(pages, D(2015, 10, 6)) == []                      # another meeting's agenda
