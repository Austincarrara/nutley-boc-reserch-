"""Answers in a transcript that a page turn, a garbled scan, the reporter's labels or an exchange kept from the clerk's
roll call. The wording is the minutes' own; each test names the meeting and page it comes from."""

from __future__ import annotations

import datetime as dt

from boc_models import PageText, VoteValue
from boc_votes import build_transcript_votes, classify_response, parse_transcript_rollcalls, to_turns

A, B, N, X = VoteValue.AYE, VoteValue.ABSTAIN, VoteValue.NAY, VoteValue.ABSENT


def pages(*texts: str, first: int = 1) -> list[PageText]:
    return [PageText(page_number=first + i, text=t, ocr=False) for i, t in enumerate(texts)]


def rolls(*texts: str) -> list[dict[str, VoteValue | None]]:
    return [{e.name.upper(): e.value for e in rc.entries} for rc in parse_transcript_rollcalls(pages(*texts))]


def call(*pairs: tuple[str, str]) -> str:
    """'Commissioner Evans', 'Aye.' -> the clerk's call and the member's answer."""
    return "".join(f"MADAM CLERK: {who}?\n{who.upper()}: {said}\n" for who, said in pairs)


# ---- the page turns between the call and the answer -----------------------------------------------------------------

def test_a_page_head_between_the_call_and_the_answer():
    """2011-01-04 p.26-27, Ordinance 3156: the abstention came after the page head and a rule."""
    got = rolls("MAYOR COCCHIOLA: And I move the ordinance.\nCOMMISSIONER SCARPELLI: Second.\n"
                "MADAM CLERK: Commissioner\nScarpelli?\nCOMMISSIONER SCARPELLI: Aye.\nMADAM CLERK: Commissioner Petracco?\n",
                "Board of Commissioners Public Meeting 1/4/11\n--- ------\nCOMMISSIONER PETRACCO: Abstain\n(indiscernible).\n"
                "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Mayor Cocchiola?\nMAYOR COCCHIOLA: Aye.\n")
    assert got == [{"SCARPELLI": A, "PETRACCO": B, "EVANS": A, "COCCHIOLA": A}]


def test_a_rule_and_a_page_number_between_the_call_and_the_answer():
    """2014-10-07 p.45-46: "MADAM CLERK: Mayor Petracco?", a line of dashes, the next page, "MAYOR PETRACCO: I abstain."."""
    got = rolls("UNIDENTIFIED SPEAKER: Move it.\nUNIDENTIFIED SPEAKER: Second.\n"
                + call(("Commissioner Tucci", "Aye."), ("Commissioner Evans", "Aye."), ("Commissioner Scarpelli", "I abstain."))
                + "MADAM CLERK: Mayor Petracco?\n'- --------------·--, ---·---------------\n", "MAYOR PETRACCO: I abstain.\n")
    assert got == [{"TUCCI": A, "EVANS": A, "SCARPELLI": B, "PETRACCO": B}]


def test_what_was_said_at_a_page_turn_is_not_taken_for_a_page_head():
    """The mended text keeps every word a person said; only running heads, rules and page numbers go."""
    turns = to_turns(pages("MADAM CLERK: Commissioner Evans?\nPage 24 of 33\n", "COMMISSIONER EVANS: Aye. On page 24 it says so.\n"))
    assert [(t.speaker, t.text.strip()) for t in turns] == [("MADAM CLERK", "Commissioner Evans?"),
                                                           ("COMMISSIONER EVANS", "Aye. On page 24 it says so.")]


# ---- calls and labels in broken letters -----------------------------------------------------------------------------

def test_a_members_label_garbled_inside_the_clerks_turn():
    """2014-11-25 p.34: 'CO!".:'-:IISSIONER SCARPE\ufffdLI: Aye.' stands in the clerk's own turn."""
    got = rolls("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nMADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
                "MADAM CLERK: Commissioner Scarpelli?\nCO!\".:'-:IISSIONER SCARPE\ufffdLI: Aye.\nMADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Aye.\n")
    assert got == [{"ROGERS": A, "TUCCI": A, "SCARPELLI": A, "PETRACCO": A}]


def test_a_clerks_question_is_not_a_garbled_call():
    """'Commissioner Rogers, are you fine at 9:00 a.m.?' asks something; it does not call the roll."""
    got = rolls("MADAM CLERK: Commissioner Rogers, are you fine at 9:00 a.m.?\nCOMMISSIONER ROGERS: Yes.\n"
                "MAYOR PETRACCO: Then we'll do that.\n")
    assert got == []


# ---- answers given outside the clerk's call -------------------------------------------------------------------------

def test_an_answer_after_the_clerks_last_call_was_lost():
    """2012-07-03 p.9-10, the Township Physician's appointment: the clerk's call of the Mayor was not taken down."""
    got = rolls("COMMISSIONER EVANS: So moved.\nCOMMISSIONER SCARPELLI: Second.\n"
                + call(("Commissioner Rogers", "Aye."), ("Commissioner Tucci", "Aye."), ("Commissioner Evans", "Aye."),
                       ("Commissioner Scarpelli", "Aye.")), "MAYOR PETRACCO: I abstain.\nCOMMISSIONER ROGERS: That's all I have, Mr.\nMayor.\n")
    assert got == [{"ROGERS": A, "TUCCI": A, "EVANS": A, "SCARPELLI": A, "PETRACCO": B}]


def test_a_vote_given_after_an_exchange_with_the_clerk():
    """2020-10-06 p.106, Resolution 227-20: 'where's the attached agreement?' ... 'Okay. I'm going to abstain.'"""
    got = rolls("COMMISSIONER EVANS: I move the resolution.\nCOMMISSIONER PETRACCO: Second.\nTHE CLERK: Commissioner Kelly?\n"
                "COMMISSIONER KELLY: Just for clarification,\nwhere's the attached agreement? I didn't see it in my\npacket.\n"
                "THE CLERK: We have it.\nCOMMISSIONER KELLY: We have it?\nTHE CLERK: Absolutely. (Indiscernible) the\nMayor has it? The mayor has it.\n"
                "COMMISSIONER KELLY: I would like to see it.\nTHE CLERK: Sure.\nCOMMISSIONER KELLY: Okay. I'm going to\nabstain.\n"
                "THE CLERK: Okay. I'm sorry. This was\nseconded by -- did you second?\nCOMMISSIONER PETRACCO: I seconded, yeah.\n"
                "THE CLERK: Thank you. Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nTHE CLERK: Commissioner Scarpelli?\n"
                "COMMISSIONER SCARPELLI: Aye.\nTHE CLERK: Mayor Tucci?\nMAYOR TUCCI: Aye.\n")
    assert len(got) == 1
    assert (got[0]["KELLY"], got[0]["EVANS"], got[0]["SCARPELLI"], got[0]["TUCCI"]) == (B, A, A, A)
    assert "PETRACCO" not in got[0]                  # seconded, and was never asked


def test_the_mayor_heard_after_the_next_motion():
    """2021-04-20 p.21: 'THE CLERK: Mayor Tucci.' 'COMMISSIONER SCARPELLI: Sorry.' 'COMMISSIONER PETRACCO: Second.' 'MAYOR TUCCI: Aye.'"""
    first = ("THE CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nTHE CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
             "THE CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye. I move the\nordinance.\nTHE CLERK: Mayor Tucci.\n"
             "COMMISSIONER SCARPELLI: Sorry.\nCOMMISSIONER PETRACCO: Second.\nMAYOR TUCCI: Aye.\nCOMMISSIONER PETRACCO: Second.\n")
    second = ("THE CLERK: Commissioner Kelly?\nCOMMISSIONER KELLY: Aye.\nTHE CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
              "THE CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\nTHE CLERK: Mayor Tucci.\nMAYOR TUCCI: Aye.\n")
    got = rolls(first + second)
    assert got == [{"EVANS": A, "PETRACCO": A, "SCARPELLI": A, "TUCCI": A}, {"KELLY": A, "EVANS": A, "PETRACCO": A, "TUCCI": A}]


def test_an_answer_under_another_members_name_is_not_that_members_vote():
    """2015-07-07 p.27: 'MADAM CLERK: Commissioner Rogers?' 'COMMISSIONER TUCCI: Aye.'; Tucci had left (p.20)."""
    got = rolls("COMMISSIONER EVANS: So move.\nCOMMISSIONER SCARPELLI: Second.\nMADAM CLERK: Commissioner Rogers?\nCOMMISSIONER TUCCI: Aye.\n"
                + call(("Commissioner Evans", "Aye."), ("Commissioner Scarpelli", "Aye."), ("Mayor Petracco", "Aye.")))
    assert len(got) == 1 and "TUCCI" not in got[0] and got[0].get("ROGERS") is None


# ---- a vote taken back ----------------------------------------------------------------------------------------------

def test_counsel_tells_the_mayor_to_abstain_on_all_of_them():
    """2014-10-07 p.41, old executive-session minutes: the last word is 'Okay. I will abstain.'"""
    ps = pages("UNIDENTIFIED SPEAKER: Move the minutes.\nUNIDENTIFIED SPEAKER: Second.\n"
               + call(("Commissioner Evans", "Yes."), ("Commissioner Scarpelli", "I abstain."),
                      ("Mayor Petracco", "I vote yes for all of them, except for -- I have to abstain on --"))
               + "MR. GENITEMPO: Commissioner, you have to abstain on all of them.\nMAYOR PETRACCO: Yeah.\n"
                 "UNIDENTIFIED SPEAKER: On all of them.\nMAYOR PETRACCO: Okay. I will abstain.\n"
                 "MR. GENITEMPO: Can I just sum up -- Mayor, can I summarize what we're doing, just so --\n")
    (rc,) = parse_transcript_rollcalls(ps)
    e = rc.entries[-1]
    assert (e.value, e.raw.strip()) == (B, "Okay. I will abstain.")
    assert e.corrected.startswith("I vote yes for all of them")
    led = build_transcript_votes("t.pdf", ps, dt.date(2014, 10, 7), [])
    assert [(x.reason, x.commissioner) for x in led.exceptions if x.reason == "vote_corrected"] == [("vote_corrected", "PETRACCO")]


def test_a_member_told_to_abstain_after_voting():
    """2016-11-01 p.29: 'Aye.' 'You just need to abstain.' 'You should abstain.' 'Okay. Abstain. I'm sorry. Thank you.'"""
    got = rolls("COMMISSIONER TUCCI: Move it.\nCOMMISSIONER EVANS: Second.\nMADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\n"
                "MADAM CLERK: You just need to abstain.\nUNIDENTIFIED SPEAKER: You should abstain.\nCOMMISSIONER ROGERS: Okay. Abstain. I'm sorry. Thank you.\n"
                "MADAM CLERK: Thank you. Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\nMADAM CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Aye.\n")
    assert got == [{"ROGERS": B, "TUCCI": A, "SCARPELLI": A}]


def test_a_member_asks_to_be_put_down_as_absent():
    """2014-10-07 p.49, minutes of a meeting Evans had missed: 'Excuse me. I'm absent/excused.' 'Absent/excused? Commissioner Scarpelli?'"""
    ps = pages("UNIDENTIFIED SPEAKER: Move it.\nUNIDENTIFIED SPEAKER: Second.\n" + call(("Commissioner Tucci", "Aye ."), ("Commissioner Evans", "Aye."))
               + "MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER EVANS : Excuse me . I'm absent/excused.\n"
                 "MADAM CLERK: Absent/excused? Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI : Aye .\nMADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Aye.\n")
    (rc,) = parse_transcript_rollcalls(ps)
    assert {e.name: e.value for e in rc.entries} == {"TUCCI": A, "EVANS": X, "SCARPELLI": A, "PETRACCO": A}
    assert next(e for e in rc.entries if e.name == "EVANS").corrected == "Aye."


def test_an_abstention_on_one_of_three_sets_of_minutes_leaves_the_vote():
    """2016-09-06 p.18-19: the motion covered July 19, Aug 2 and Aug 16; the clerk took the abstention 'For July 19, 2016.'"""
    ps = pages("COMMISSIONER TUCCI: Second.\nMADAM CLERK: Second. Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\n"
               "MADAM CLERK: Does Commissioner Rogers have to\nALAN GENITEMPO: Abstain on the meeting that you were not present with.\n"
               "COMMISSIONER ROGERS: Oh, I'm sorry. I abstain. Thank you, Madam Clerk.\nMADAM CLERK: For July 19, 2016.\n"
               "COMMISSIONER ROGERS: Abstain. Thank you.\nMADAM CLERK: Thank you. Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
               "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Aye.\n")
    (rc,) = parse_transcript_rollcalls(ps)
    rogers = next(e for e in rc.entries if e.name == "ROGERS")
    assert rogers.value == A and "For July 19, 2016." in rogers.part and not rogers.corrected
    assert rogers.part.count("I abstain. Thank you, Madam Clerk.") == 1
    led = build_transcript_votes("t.pdf", ps, dt.date(2016, 9, 6), [])
    assert ("partial_abstention", "ROGERS") in [(x.reason, x.commissioner) for x in led.exceptions]


def test_no_said_to_something_else_changes_no_vote():
    """2014-12-31 p.6: 'Commissioner Rogers, you have nothing today?' 'No.'"""
    got = rolls("COMMISSIONER TUCCI: Second.\n" + call(("Commissioner Rogers", "Aye."), ("Commissioner Evans", "Aye."),
                                                       ("Mayor Petracco", "Aye. Commissioner Rogers, you have nothing today?"))
                + "COMMISSIONER ROGERS: No.\nMAYOR PETRACCO: Okay.\n")
    assert got == [{"ROGERS": A, "EVANS": A, "PETRACCO": A}]


# ---- one reply ------------------------------------------------------------------------------------------------------

def test_replies_checked_against_the_page():
    said = {"I proudly vote aye.": A, "I recuse myself.": B, "Okay. I will abstain.": B,
            "I'm not going to abstain on all four of them. So I vote aye.": A}
    assert {t: classify_response(t) for t in said} == said
