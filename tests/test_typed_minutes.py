"""Regression tests for the typed-minutes vote parser (the clerk's summaries, 2008-2012) and for
transcript detection. Each case is a pattern found in the real Nutley minutes; the text is a
trimmed copy of it, so these run without the database or the PDFs."""
from __future__ import annotations

import datetime as dt

from boc_models import PageText, VoteValue
from boc_pdf import is_transcript
from boc_votes import (build_typed_minutes_votes, certified_attachment_start, drop_repeated_pages,
                       minutes_body_pages, surname)

ROLL = """Township of Nutley
Board of Commissioners
Meeting Minutes
ROLL CALL:
Commissioner Scarpelli - Present
Commissioner Petracco - Present
Commissioner Evans - Present
Commissioner Tucci - Present
Mayor Cocchiola - Present
"""


def run(*pages: str, date: dt.date = dt.date(2009, 11, 17)):
    ps = [PageText(page_number=i, text=t, ocr=False) for i, t in enumerate(pages, start=1)]
    led = build_typed_minutes_votes("test.pdf", ps, date, [])
    votes = {(v.measure_id, v.commissioner): v.vote for v in led.votes}
    return votes, led


def test_explicit_quoted_ayes_and_absences_per_member():
    # 2009-11-17: each member's vote is written out; two members are noted absent
    votes, _ = run(ROLL + """BILLS:
Motion to approve the bills by Commissioner Scarpelli, seconded by
Commissioner Petracco. Commissioner Scarpelli "Aye", Commissioner Petracco
"Aye" and Mayor Cocchiola" Aye". (Commissioners Evans & Tucci absent)
""")
    assert votes[("BILLS", "SCARPELLI")] == VoteValue.AYE
    assert votes[("BILLS", "COCCHIOLA")] == VoteValue.AYE
    assert votes[("BILLS", "EVANS")] == VoteValue.ABSENT
    assert votes[("BILLS", "TUCCI")] == VoteValue.ABSENT


def test_vote_by_telephone_is_still_an_aye():
    votes, _ = run(ROLL + """BILLS:
Motion to approve the bills by Commissioner Scarpelli, seconded by Commissioner Petracco.
Commissioner Scarpelli "Aye", Commissioner Petracco "Aye", Commissioner Evans Via Telephone
Conference Call "Aye", Mayor Cocchiola" Aye". (Commissioner Tucci Absent)
""")
    assert votes[("BILLS", "EVANS")] == VoteValue.AYE
    assert votes[("BILLS", "TUCCI")] == VoteValue.ABSENT


def test_no_vote_not_present_is_absent_not_nay():
    # 2010-07-06: "Commissioner Scarpelli No Vote, was not present during roll call"
    votes, _ = run(ROLL + """RESOLUTIONS:
No. 176-10
BE IT RESOLVED that the commodity resale system is approved.
Introduced by Mayor Cocchiola, seconded by Commissioner Tucci. All ayes on a roll call vote.
Commissioner Scarpelli No Vote, was not present during roll call.
""", date=dt.date(2010, 7, 6))
    assert votes[("RES 176-10", "SCARPELLI")] == VoteValue.ABSENT
    assert votes[("RES 176-10", "EVANS")] == VoteValue.AYE


def test_full_name_roll_call_lines():
    # 2018-08-20 special meeting: names with initials, an absent member, a mayor
    votes, led = run("""Township of Nutley
Board of Commissioners
Special Meeting Minutes
ROLL CALL:
Commissioner Steven L. Rogers - Present
Commissioner Mauro G. Tucci - Present (Via phone)
Commissioner Thomas J. Evans - Present (Via phone)
Commissioner Alphonse Petracco - Absent / Excused
Mayor Joseph P. Scarpelli - Present
RESOLUTION:
No. 186-18
BE IT RESOLVED that the thing is approved.
Introduced by the Board of Commissioners; read by Mayor Scarpelli. Seconded by Commissioner Tucci.
All ayes on a roll call vote.
""", date=dt.date(2018, 8, 20))
    assert votes[("RES 186-18", "ROGERS")] == VoteValue.AYE
    assert votes[("RES 186-18", "PETRACCO")] == VoteValue.ABSENT
    assert {"ROGERS", "TUCCI", "EVANS", "PETRACCO", "SCARPELLI"} <= led.roster


def test_surname_from_full_names():
    assert surname("Mauro G.Tucci") == "TUCCI"
    assert surname("John V. Kelly, III") == "KELLY"
    assert surname("Joanne Cocchiola Cocchiola") == "COCCHIOLA"


def test_quoted_all_ayes():
    votes, _ = run(ROLL + """ADJOURNMENT:
Motion to adjourn by commissioner Scarpelli, seconded by Commissioner Tucci. All "Ayes".
Meeting adjourned at 2:40 P.M.
""")
    assert votes[("ADJOURN", "EVANS")] == VoteValue.AYE


def test_clerk_list_of_who_voted_after_a_reorganization():
    # 2008-05-20 reorganization: the opening roll call is the outgoing Board; after the oath the clerk
    # lists who voted. A member not on the list (left the Board) gets no vote.
    votes, _ = run("""ROLL CALL:
Commissioner Thomas J. Evans - Present
Commissioner Mauro G.Tucci - Present
Commissioner Carmen A. Orechio - Absent
Commissioner Peter C. Scarpelli - Present
Mayor Joanne Cocchiola Cocchiola - Present
RESOLUTIONS:
No. 154-08
BE IT RESOLVED that the thing is approved.
Introduced by Mayor Cocchiola, seconded by Commissioner Evans. All Ayes on a roll call vote.
Commissioner Scarpelli, Commissioner Petracco, Commissioner Evans, Commissioner Tucci and Mayor Cocchiola
""", date=dt.date(2008, 5, 20))
    assert votes[("RES 154-08", "PETRACCO")] == VoteValue.AYE
    assert ("RES 154-08", "ORECHIO") not in votes
    assert len([k for k in votes if k[0] == "RES 154-08"]) == 5


def test_names_followed_by_via_telephone_are_not_a_voter_list():
    # 2010-02-09: the names say who joined by phone, not who voted
    votes, _ = run(ROLL + """RESOLUTIONS:
No. 44-10
BE IT RESOLVED that the grants consultant is appointed.
Introduced by Commissioner Evans, seconded by Commissioner Tucci (via telephone
conference). All ayes on a roll call vote. Commissioners Scarpelli, Petracco & Tucci via
telephone conference.
""", date=dt.date(2010, 2, 2))
    assert len([k for k in votes if k[0] == "RES 44-10"]) == 5
    assert all(v == VoteValue.AYE for k, v in votes.items() if k[0] == "RES 44-10")


def test_continued_meeting_votes_carry_their_own_date_and_roll_call():
    # 2012-01-03 continued to Friday, January 6, 2012; one member absent at the continuation
    _, led = run(ROLL + """BILLS:
Motion to approve the bills by Commissioner Scarpelli, seconded by Commissioner Petracco. All ayes.
Continued Meeting Friday, January 6 2012 at 9:00 A.M.
ROLL CALL:
Commissioner Scarpelli -PresenWia Telephone Conference
Commissioner Petracco -Absent
Commissioner Evans -Present
Commissioner Tucci -PresenWia Telephone Conference
Mayor Cocchiola -Present
RESOLUTIONS:
No. 6-12
BE IT RESOLVED that the thing is approved.
Introduced by Commissioner Evans, seconded by Commissioner Tucci. All ayes on a roll call vote.
""", date=dt.date(2012, 1, 3))
    by = {(v.measure_id, v.commissioner): v for v in led.votes}
    assert by[("BILLS", "PETRACCO")].meeting_date == dt.date(2012, 1, 3)
    assert by[("BILLS", "PETRACCO")].vote == VoteValue.AYE
    assert by[("RES 6-12", "PETRACCO")].meeting_date == dt.date(2012, 1, 6)
    assert by[("RES 6-12", "PETRACCO")].vote == VoteValue.ABSENT
    assert by[("RES 6-12", "SCARPELLI")].vote == VoteValue.AYE


def test_wrapped_reference_is_not_the_ordinance_header():
    # 2009-11-17: Ordinance 3123 amends 3105; the reference wraps to the start of a line
    votes, _ = run(ROLL + """ORDINANCE INTRODUCTION:
Commissioner Evans/Ordinance No. 3123
"AN ORDINANCE TO AMEND CHAPTER 228, HANDICAPPED PARKING." (Evergreen Avenue)(Amend/Correct
Ordinance No. 3105) (Public Hearing December 15, 2009)
Commissioner Evans made a motion that this
ordinance be introduced and passed for first reading and be advertised accordingly.
Motion was seconded by Commissioner Scarpelli. All ayes.
""")
    assert ("ORD 3123", "EVANS") in votes
    assert not any(k[0] == "ORD 3105" for k in votes)


def test_ordinance_marked_not_introduced_gets_no_vote():
    # 2010-09-21: "ORDINANCE NO. 3148 NOT INTRODUCED AT THIS MEETING"
    votes, _ = run(ROLL + """ORDINANCE INTRODUCTIONS:
Commissioner Evans/Ordinance No. 3147
"AN ORDINANCE TO FIX SALARIES."
Commissioner Evans made a motion that this ordinance be introduced and
passed for first reading and be advertised accordingly. Motion was seconded by
Commissioner Tucci. All ayes. Commissioner Evans read by title only.
Commissioner Evans/Ordinance No. 3148
"AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS."
ORDINANCE NO. 3148 NOT INTRODUCED AT THIS MEETING
ADJOURNMENT:
Motion to adjourn by Commissioner Scarpelli, seconded by Commissioner Tucci. All ayes.
""", date=dt.date(2010, 9, 21))
    assert ("ORD 3147", "EVANS") in votes
    assert not any(k[0] == "ORD 3148" for k in votes)


def test_body_text_naming_the_board_is_not_an_attachment():
    # 2008-02-19 p3: a resolution typed into the minutes, not a filed certified form
    body = PageText(page_number=3, text="RESOLUTIONS: (13)\nNo. 52-08 BE IT RESOLVED by the BOARD OF COMMISSIONERS, of "
                    "the TOWNSHIP OF NUTLEY, that the Clerk advertise.\nIntroduced by Mayor Cocchiola, seconded by "
                    "Commissioner Evans. All Ayes on a roll call vote.", ocr=False)
    form = PageText(page_number=4, text="BOARD OF COMMISSIONERS\nTOWNSHIP OF NUTLEY, NEW JERSEY\nRESOLUTION\nIntroduced by "
                    "Commissioner Thomas J. Evans Date November 9, 2010\nSeconded by Commissioner Mauro G. Tucci", ocr=False)
    first = PageText(page_number=1, text=ROLL, ocr=False)
    assert certified_attachment_start([first, body]) is None
    assert certified_attachment_start([first, body, form]) == 2
    assert [p.page_number for p in minutes_body_pages([first, body, form])] == [1, 3]


def test_a_repeated_page_is_read_once():
    last = ROLL + "ADJOURNMENT:\nMotion to adjourn by Commissioner Scarpelli, seconded by Commissioner Petracco.\n" \
                  "All ayes on a roll call vote. Meeting adjourned at 7:39 P.M.\nATTEST:\nEvelyn Rosario, RMC, CMC\n"
    pages = [PageText(page_number=1, text=last, ocr=False),
             PageText(page_number=2, text=last + "x_ ___ signed /JI t1 ;/7", ocr=False)]
    assert [p.page_number for p in drop_repeated_pages(pages)] == [1]
    votes, led = run(last, last + "x_ ___ signed /JI t1 ;/7")
    assert len([v for v in led.votes if v.measure_id == "ADJOURN"]) == 5


def test_transcript_followed_by_filed_attachments_is_a_transcript():
    numbered = "\n".join(f"{i} COMMISSIONER EVANS: line {i} of the hearing" for i in range(1, 26))
    typed = "Township of Nutley\nRESOLUTION\nBE IT RESOLVED that the thing is approved.\n" * 3
    pages = [PageText(page_number=i, text=numbered, ocr=False) for i in range(1, 17)]
    pages += [PageText(page_number=i, text=typed, ocr=False) for i in range(17, 56)]
    assert is_transcript(pages)            # 16 of 55 pages (29%) but a leading run of transcript pages
    assert not is_transcript([PageText(page_number=i, text=typed, ocr=False) for i in range(1, 40)])
