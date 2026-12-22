"""Ordinance votes named from the ordinances' own files, hearings, and numbers corrected as they are said."""
import datetime as dt
import sqlite3

from boc_models import PageText
from boc_votes import AgendaItem, build_transcript_votes

ROLL_2016 = ("MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
             "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\n"
             "MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\n"
             "MADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
             "MADAM CLERK: Mayor Scarpelli?\nMAYOR SCARPELLI: Aye.\n")
INTRO = ("I move that this Ordinance be passed to a second reading and advertised in The Nutley Sun together with the "
         "Notice required by law and that further consideration of said Ordinance for final passage by the Board of "
         "Commissioners be held at its second reading on May 17th, 2016. So move.\nCOMMISSIONER TUCCI: Second.\n")
PARKING = ("AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "
           "VEHICLES AND TRAFFIC, PARTICULARLY ARTICLE VII (SPECIAL ZONES AND AREAS), SECTION 29A ENTITLED HANDICAPPED "
           "PARKING, TO ADD THE LOCATIONS SET FORTH HEREIN")
CAP_BANK = ("CALENDAR YEAR 2016 ORDINANCE TO EXCEED THE MUNICIPAL BUDGET APPROPRIATION LIMITS AND TO ESTABLISH A CAP "
            "BANK (N.J.S.A. 40A: 4-45.14)")


def _measures(led) -> dict[int, tuple[str, str, str]]:
    out: dict[int, tuple[str, str, str]] = {}
    for v in led.votes:
        out.setdefault(v.roll_call_seq, (v.measure_id, v.action, v.measure_match))
    return out


def test_an_ordinance_moved_by_its_title_alone_is_named_by_its_own_file():
    """2016-04-19 pp.36-37: two ordinances introduced by title, their numbers never said; the agenda parsed from the
    packet lists no ordinances, but each ordinance's own file names April 19, 2016 as its introduction."""
    text = ("COMMISSIONER PETRACCO: An Ordinance to amend an ordinance codified in the Code of the Township of Nutley, "
            "Chapter 228, entitled Vehicles and Traffic, particularly Article VII, Special Zones and Areas, Section "
            "29A entitled: Handicapped Parking, to Add the Locations Set Forth herein. " + INTRO + ROLL_2016 +
            "COMMISSIONER EVANS: This is the calendar year ordinance to exceed the municipal budget appropriation "
            "limits and to establish a cap bank. It's the 2.5 percent limit which we are not there this year, so we "
            "had a difference we're allowed to include in a bank. " + INTRO + ROLL_2016)
    files = {"2016-04-19": [AgendaItem("ORD 3336", "ordinance_intro", "PETRACCO", PARKING, 1),
                            AgendaItem("ORD 3337", "ordinance_intro", "EVANS", CAP_BANK, 1)]}
    agenda = [AgendaItem("RES 99-16", "resolution", "TUCCI", "Award a contract for tree removal", 1)]
    led = build_transcript_votes("t.pdf", [PageText(page_number=36, text=text, ocr=False)], dt.date(2016, 4, 19),
                                 agenda, ordinance_files=files)
    assert sorted(_measures(led).values()) == [("ORD 3336", "introduction", "ordinance_file_match"),
                                               ("ORD 3337", "introduction", "ordinance_file_match")]
    # without the files the same motions stay unidentified
    led = build_transcript_votes("t.pdf", [PageText(page_number=36, text=text, ocr=False)], dt.date(2016, 4, 19),
                                 agenda)
    assert all(m.startswith("UNIDENTIFIED") for m, _, _ in _measures(led).values())


def test_a_title_two_files_share_names_neither():
    """2024-10-01: Ordinances 3563 and 3564 both carry the handicapped-parking title, differing only in the address
    in their bodies; a motion that reads the title names neither."""
    text = ("COMMISSIONER PETRACCO: An ordinance to amend an ordinance codified in the Code of the Township of Nutley, "
            "Chapter 228, entitled Vehicles and Traffic, particularly Article VII, special zones and areas, section "
            "29A entitled Handicapped Parking to add the location set forth thereon for 43 Evelyn Street. " + INTRO
            + ROLL_2016)
    files = {"2016-04-19": [AgendaItem("ORD 3336", "ordinance_intro", "PETRACCO", PARKING, 1),
                            AgendaItem("ORD 3338", "ordinance_intro", "PETRACCO", PARKING, 1)]}
    led = build_transcript_votes("t.pdf", [PageText(page_number=1, text=text, ocr=False)], dt.date(2016, 4, 19), [],
                                 ordinance_files=files)
    assert [m for m, _, _ in _measures(led).values()] == ["UNIDENTIFIED 2016-04-19#1"]


def test_a_long_hearing_is_not_given_to_a_file_ordinance_by_a_stray_word():
    """2017-04-18 p.40: the motion to close the budget hearing, after remarks that mention water; Ordinance 3352
    (water rates) was up for adoption that night by its file, but its title was not read."""
    text = ("MAYOR SCARPELLI: We will now open the public hearing on the 2017 municipal budget.\nCOMMISSIONER EVANS: "
            "The surplus we generate was used to reduce the tax levy; if we didn't do that, this year the tax levy "
            "would be $5 million higher. We have more to do on some other lines, and the water utility pays its own "
            "way, as the article in the paper said. I want to thank my Board of Commissioners for their support in "
            "getting the budget together. We'll get that motion to close the public hearing.\nMAYOR SCARPELLI: Need a "
            "second.\nCOMMISSIONER TUCCI: Second.\n" + ROLL_2016)
    # the title as its file's header gives it (running into the ordinance's first section)
    water = AgendaItem("ORD 3352", "ordinance_adopt", "SCARPELLI", "AN ORDINANCE TO AMEND ORDINANCE 412 OF THE CODE OF "
                       "THE TOWNSHIP OF NUTLEY, ENTITLED WATER AND MORE SPECIFICALLY, CHAPTER 685, ARTICLE I, "
                       "REGULATIONS AND RATES CHAPTER 685 ARTICLE I Water Use Regulations and Rates \u00a7 685-1 "
                       "DEFINITIONS For the purposes of this chapter, the words contained in this section shall have the "
                       "following meanings unless specifically stated or unless some other meaning is obvi", 1)
    led = build_transcript_votes("t.pdf", [PageText(page_number=40, text=text, ocr=False)], dt.date(2017, 4, 18), [],
                                 ordinance_files={"2017-04-18": [water]})
    assert [m for m, _, _ in _measures(led).values()] == ["PUBLIC HEARING"]


def test_the_agendas_one_ordinance_for_adoption_keeps_its_hearing_when_the_files_name_another():
    """2022-11-01 pp.11-129: the agenda lists one ordinance for adoption (3501, the Franklin Avenue Redevelopment
    Plan); the files name 3502 for adoption that night too. The long hearing that closes with 'Can I have a motion to
    close the public hearing?' is still 3501's, and 'Move the ordinance.' adopts it."""
    roll = ("THE CLERK: Commissioner Kelly.\nCOMMISSIONER KELLY: Aye.\nTHE CLERK: Commissioner Evans.\n"
            "COMMISSIONER EVANS: Aye.\nTHE CLERK: Commissioner Petracco.\nCOMMISSIONER PETRACCO: Aye.\n"
            "THE CLERK: Mayor Scarpelli.\nMAYOR SCARPELLI: Aye.\n")
    text = ("MAYOR SCARPELLI: The public hearing on the Franklin Avenue Redevelopment Plan is open. A RESIDENT: Will "
            "the redevelopment bring more traffic and parking onto Franklin Avenue? MAYOR SCARPELLI: Can I have a "
            "motion to close the public hearing?\nCOMMISSIONER EVANS: So moved.\nCOMMISSIONER KELLY: Second.\n" + roll +
            "COMMISSIONER EVANS: Move the ordinance.\nCOMMISSIONER KELLY: Second.\n" + roll)
    plan = AgendaItem("ORD 3501", "ordinance_adopt", "SCARPELLI", "AN ORDINANCE OF THE BOARD OF COMMISSIONERS OF THE "
                      "TOWNSHIP OF NUTLEY ADOPTING THE FRANKLIN AVENUE REDEVELOPMENT PLAN", 1)
    stopping = AgendaItem("ORD 3502", "ordinance_adopt", "PETRACCO", "AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN "
                          "THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228 ENTITLED VEHICLES AND TRAFFIC, STOPPING OR "
                          "STANDING PROHIBITED DURING CERTAIN HOURS", 1)
    led = build_transcript_votes("t.pdf", [PageText(page_number=128, text=text, ocr=False)], dt.date(2022, 11, 1),
                                 [plan], ordinance_files={"2022-11-01": [plan, stopping]})
    got = _measures(led)
    assert [got[s][:2] for s in sorted(got)] == [("HEARING ORD 3501", "approval"), ("ORD 3501", "adoption")]


def test_a_number_corrected_as_it_is_said_counts_as_the_corrected_number():
    """2017-06-08 pp.59-61: the hearing on Ordinance 3358 is closed after 'Would anybody like to be heard on ordinance
    #3359? -- Seeing no one? -- 58, I'm sorry. I read the wrong number.', and 'I move the ordinance, thank you.' is
    the vote adopting 3358 (3359 had been introduced that night)."""
    text = ("COMMISSIONER PETRACCO: Tonight I have a public hearing on ordinance #3358, an ordinance to amend an "
            "ordinance codified in the Code of the Township of Nutley, Chapter 34, entitled Court Municipal. I make "
            "the motion to open up the public hearing.\nCOMMISSIONER ROGERS: Second.\n" + ROLL_2016 +
            "MAYOR SCARPELLI: Would anybody like to be heard on ordinance #3359?\nCOMMISSIONER PETRACCO: Seeing no "
            "one?\nMAYOR SCARPELLI: 58, I'm sorry. I read the wrong number. Seeing none.\nCOMMISSIONER PETRACCO: I make "
            "a motion to close it.\nCOMMISSIONER ROGERS: Second.\n" + ROLL_2016 +
            "COMMISSIONER PETRACCO: I move the ordinance, thank you.\nMADAM CLERK: I need a second.\n"
            "COMMISSIONER TUCCI: Second.\n" + ROLL_2016)
    led = build_transcript_votes("t.pdf", [PageText(page_number=59, text=text, ocr=False)], dt.date(2017, 6, 8), [])
    got = _measures(led)
    assert [got[s][:2] for s in sorted(got)] == [("HEARING ORD 3358", "approval"), ("HEARING ORD 3358", "approval"),
                                                ("ORD 3358", "adoption")]


def test_a_motion_right_after_its_hearing_closed_is_the_adoption():
    """2013-12-17 p.20 (no agenda or ordinance file online): 'Well, we closed it, now we have to move it. -- Move the
    ordinance.' The ordinance whose hearing was just closed is adopted; nothing in the motion's words says so."""
    roll = ("MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Commissioner Tucci?\n"
            "COMMISSIONER TUCCI: Aye.\nMADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Aye.\n")
    text = ("MAYOR PETRACCO: Is there anyone who would like to be heard on Ordinance 3273? Seeing no one, I move to "
            "close the public hearing.\nCOMMISSIONER TUCCI: Second.\n" + roll +
            "MAYOR PETRACCO: Well, we closed it, now we have to move it.\nCOMMISSIONER EVANS: Move the ordinance.\n"
            "COMMISSIONER TUCCI: Second.\n" + roll)
    led = build_transcript_votes("t.pdf", [PageText(page_number=20, text=text, ocr=False)], dt.date(2013, 12, 17), [])
    got = _measures(led)
    assert [got[s][:2] for s in sorted(got)] == [("HEARING ORD 3273", "approval"), ("ORD 3273", "adoption")]


def test_ordinance_file_items_lists_each_days_ordinances_from_their_headers():
    from boc_ingest import ordinance_file_items
    from boc_ordinances import SCHEMA
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    rows = [  # ord_no, source_file, file_kind, introduced_on, public_hearing, adopted_on, title
        ("3336", "i.pdf", "intro", "2016-04-19", "2016-05-17", None, "HANDICAPPED PARKING"),
        ("3336", "a.pdf", "adopt", "2016-04-19", "2016-05-17", "2016-05-17", "HANDICAPPED PARKING"),
        # Ordinance 3577: one adoption copy names March 18, the other its re-introduction that day
        ("3577", "a1.pdf", "adopt", "2025-02-18", "2025-03-18", "2025-03-18", "TOBACCO AND HEMP"),
        ("3577", "a2.pdf", "adopt", "2025-03-18", "2025-04-15", "2025-04-15", "TOBACCO AND HEMP"),
    ]
    conn.executemany("INSERT INTO ordinance_headers (ord_no, source_file, page_number, file_kind, introduced_on, "
                     "public_hearing, adopted_on, title, header_text) VALUES (?,?,1,?,?,?,?,?,'')", rows)
    items = ordinance_file_items(conn, dt.date(2016, 1, 1), dt.date(2025, 12, 31))
    kinds = {(d, a.measure_id): a.item_type for d, xs in items.items() for a in xs}
    assert kinds == {("2016-04-19", "ORD 3336"): "ordinance_intro", ("2016-05-17", "ORD 3336"): "ordinance_adopt",
                     ("2025-02-18", "ORD 3577"): "ordinance_intro", ("2025-03-18", "ORD 3577"): "ordinance",
                     ("2025-04-15", "ORD 3577"): "ordinance_adopt"}
    assert items["2016-04-19"][0].description == "HANDICAPPED PARKING"
    assert ordinance_file_items(conn, dt.date(2016, 5, 1), dt.date(2016, 6, 30)) == {
        "2016-05-17": [AgendaItem("ORD 3336", "ordinance_adopt", "", "HANDICAPPED PARKING", 1)]}


ROLL_2018 = ("MADAM CLERK: Commissioner Rogers?\nCOMMISSIONER ROGERS: Aye.\nMADAM CLERK: Commissioner Tucci?\n"
             "COMMISSIONER TUCCI: Aye.\nMADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\n"
             "MADAM CLERK: Commissioner Petracco?\nCOMMISSIONER PETRACCO: Aye.\nMADAM CLERK: Mayor Scarpelli?\n"
             "MAYOR SCARPELLI: Aye.\n")
SECOND_READING = ("I move that this ordinance be passed to a second reading and advertised in the Nutley Sun, together "
                  "with a notice required by law, and that further consideration of said ordinance for final passage by "
                  "the Board of Commissioners be held at its second reading on December 18th, 2018. ")
FILES_2018 = {"2018-12-04": [
    AgendaItem("ORD 3407", "ordinance_intro", "EVANS", "BOND ORDINANCE PROVIDING FOR THE RECONSTRUCTION OF VARIOUS "
               "ROADWAYS AND SIDEWALKS IN THE TOWNSHIP OF NUTLEY, IN THE COUNTY OF ESSEX, NEW JERSEY", 1),
    AgendaItem("ORD 3408", "ordinance_intro", "EVANS", "BOND ORDINANCE APPROPRIATING $1,670,000, AND AUTHORIZING THE "
               "ISSUANCE OF $1,586,500 BONDS OR NOTES OF THE TOWNSHIP, FOR VARIOUS IMPROVEMENTS", 1),
    AgendaItem("ORD 3409", "ordinance_intro", "EVANS", "BOND ORDINANCE APPROPRIATING $256,600, AND AUTHORIZING THE "
               "ISSUANCE OF $243,750 BONDS OR NOTES OF THE TOWNSHIP, FOR VARIOUS WATER UTILITY IMPROVEMENTS", 1),
    AgendaItem("ORD 3410", "ordinance_intro", "EVANS", "ORDINANCE PROVIDING FOR THE DIGITAL ARCHIVING OF CODE "
               "ENFORCEMENT AND MUNICIPAL CLERK'S OFFICE RECORDS", 1),
    AgendaItem("ORD 3411", "ordinance_intro", "EVANS", "ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF "
               "A FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING A TAX EXEMPTION", 1),
    AgendaItem("ORD 3412", "ordinance_intro", "EVANS", "ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF "
               "A FINANCIAL AGREEMENT WITH PB - 200 METRO URBAN RENEWAL, LLC AND GRANTING A TAX EXEMPTION", 1)]}


def test_ordinances_moved_in_one_motion_are_each_named_by_number_or_title():
    """2018-12-04 pp.45-48: 'I move all three ordinances' after 3407 and 3408 were read by number and the Water
    Utility bond ordinance (3409) by its title; then the two Roche-site financial agreements, read by title, moved
    with 'So I move both of these ordinances.'"""
    text = ("COMMISSIONER EVANS: Ordinance Number 3407, bond ordinance providing for the reconstruction of various "
            "roadways and sidewalks in the Township of Nutley. " + SECOND_READING + "The next ordinance is 3408, bond "
            "ordinance appropriating $1,670,000 authorizing the issuance of $1,586,500 in bonds or notes for various "
            "improvements. " + SECOND_READING + "The last bond ordinance is for the Water Utility, a bond ordinance "
            "appropriating $256,600, and authorizing the issuance of $243,750 in bonds or notes of the Township for "
            "various water utility improvements. " + SECOND_READING + "I move all three ordinances.\n"
            "COMMISSIONER TUCCI: Second.\n" + ROLL_2018 +
            "COMMISSIONER EVANS: The next two ordinances relate to the financing agreements on the Hoffman La Roche "
            "site. Ordinance of the Township of Nutley authorizing the execution of a financial agreement with PB-100 "
            "Metro Urban Renewal LLC, and granting a tax exemption. " + SECOND_READING + "The second ordinance related "
            "to that, 3412: Ordinance of the Town of Nutley authorizing the execution of the financing agreement with "
            "PB-200 Metro Urban Renewal LLC, and granting a tax exemption. " + SECOND_READING + "So I move both of "
            "these ordinances.\nCOMMISSIONER TUCCI: Second.\n" + ROLL_2018)
    led = build_transcript_votes("t.pdf", [PageText(page_number=45, text=text, ocr=False)], dt.date(2018, 12, 4), [],
                                 ordinance_files=FILES_2018)
    per_rc: dict[int, set[tuple[str, str]]] = {}
    for v in led.votes:
        per_rc.setdefault(v.roll_call_seq, set()).add((v.measure_id, v.action))
    assert [per_rc[s] for s in sorted(per_rc)] == [
        {("ORD 3407", "introduction"), ("ORD 3408", "introduction"), ("ORD 3409", "introduction")},
        {("ORD 3411", "introduction"), ("ORD 3412", "introduction")}]


ROLL_2013 = ("MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: Aye.\nMADAM CLERK: Commissioner Scarpelli?\n"
             "COMMISSIONER SCARPELLI: Aye.\nMADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Aye.\n"
             "MADAM CLERK: Mayor Petracco?\nMAYOR PETRACCO: Aye.\n")


def _per_roll_call(led) -> list[set[tuple[str, str]]]:
    per_rc: dict[int, set[tuple[str, str]]] = {}
    for v in led.votes:
        per_rc.setdefault(v.roll_call_seq, set()).add((v.measure_id, v.action))
    return [per_rc[s] for s in sorted(per_rc)]


def _salary_ordinances(n: str) -> bool:      # the numbers that could be on the floor in late 2013
    return 3240 <= int(n) <= 3280


def test_ordinances_read_as_a_list_and_moved_together_are_each_introduced():
    """2013-10-15 pp.12-13: 'Ordinances No. 3252 and 3253 ... I move that these Ordinances be passed for a second
    reading', then 'This is Ordinance Number 3254, 3255, 3256 ... I move the Ordinances.' One vote introduces each."""
    text = ("COMMISSIONER EVANS: Ordinances No. 3252 and 3253 relate to the fixing the salaries for our non-union "
            "employees for the years 2013 and 2014. So I will speak them together. An Ordinance to fix the salaries of "
            "certain officers and employees of the Township of Nutley, effective January 1, 2013. I move that these "
            "Ordinances be passed for a second reading and advertisement in the Nutley Sun together with the notice "
            "required by law and that further consideration of said Ordinance for final passage by the Board of "
            "Commissioners be held at its second reading on November 19th, 2013. So moved.\nCOMMISSIONER TUCCI: "
            "Second.\n" + ROLL_2013 +
            "COMMISSIONER SCARPELLI: This is Ordinance Number 3254, 3255, 3256 which fixes the salaries for the "
            "Teamsters Local for the years 2013, 2014 and 2015. An ordinance to fix the salaries of certain officers "
            "and employees, effective January 1, 2013. Ordinance No. 3255 for effective January 1, 2014 and Ordinance "
            "No. 3256 effective January 1, 2015. I move that these Ordinances be passed to a second reading, "
            "advertised in the Nutley Sun together with the notice required by law. I move the Ordinances.\n"
            "COMMISSIONER TUCCI: Second.\n" + ROLL_2013)
    led = build_transcript_votes("t.pdf", [PageText(page_number=12, text=text, ocr=False)], dt.date(2013, 10, 15), [],
                                 ordinance_ok=_salary_ordinances)
    assert _per_roll_call(led) == [{("ORD 3252", "introduction"), ("ORD 3253", "introduction")},
                                   {("ORD 3254", "introduction"), ("ORD 3255", "introduction"),
                                    ("ORD 3256", "introduction")}]


def test_ordinances_heard_together_are_each_heard_and_then_adopted_by_one_bare_motion():
    """2013-11-19 pp.31-35: '3252 and 3253 is to fix the salaries ... comment on those ordinances? ... Close the public
    hearing.' then 'Move the ordinance.'; '3254, 3255, 3256. Moving that. Move we close the public hearing.' then
    'Move the ordinance.'"""
    text = ("COMMISSIONER EVANS: 3252 and 3253 is to fix the salaries for non-union employees effective January 1, "
            "2013 and January 1, 2014.\nMAYOR PETRACCO: Is there anyone here this evening that would like to comment "
            "on those ordinances? Being no one.\nCOMMISSIONER EVANS: Close the public hearing.\nCOMMISSIONER TUCCI: "
            "Second.\n" + ROLL_2013 + "COMMISSIONER EVANS: Move the ordinance.\nCOMMISSIONER TUCCI: Second.\n" + ROLL_2013 +
            "MAYOR PETRACCO: Is there anyone this evening that would like to comment on Ordinance number 3254? Being no "
            "one.\nCOMMISSIONER SCARPELLI: Can we close the public hearing?\nCOMMISSIONER TUCCI: Second.\nMAYOR "
            "PETRACCO: Oh, I'm sorry, 32 --\nCOMMISSIONER SCARPELLI: 3254, 3255, 3256. Moving that. Move we close the "
            "public hearing.\nCOMMISSIONER TUCCI: Second.\n" + ROLL_2013 +
            "COMMISSIONER SCARPELLI: Move the ordinance.\nCOMMISSIONER TUCCI: Second.\n" + ROLL_2013)
    led = build_transcript_votes("t.pdf", [PageText(page_number=31, text=text, ocr=False)], dt.date(2013, 11, 19), [],
                                 ordinance_ok=_salary_ordinances)
    assert _per_roll_call(led) == [
        {("HEARING ORD 3252", "approval"), ("HEARING ORD 3253", "approval")},
        {("ORD 3252", "adoption"), ("ORD 3253", "adoption")},
        {("HEARING ORD 3254", "approval"), ("HEARING ORD 3255", "approval"), ("HEARING ORD 3256", "approval")},
        {("ORD 3254", "adoption"), ("ORD 3255", "adoption"), ("ORD 3256", "adoption")}]


def test_ordinances_read_one_by_one_and_heard_together():
    """2013-12-17 pp.24-25: each FMBA salary ordinance read by its number, then 'comment on any of these ordinances?
    Seeing no one, I move to close the public portion of the meeting.' and 'I move these ordinances.'"""
    text = ("MAYOR PETRACCO: So the first ordinance No. 3261, an ordinance to fix the salaries of certain officers and "
            "employees effective January 1st, 2013, FMBA Local 44 and 44A. The second one is the same, effective date "
            "January 1st 2014. That was Ordinance No. 3262. Okay. And Ordinance No. 3263 the effective date is "
            "January 1st, 2015. The next one is Ordinance No. 3264. Our effective dates are January 1st, 2016. Is there "
            "anyone here this evening that would like to comment on any of these ordinances? Seeing no one, I move to "
            "close the public portion of the meeting.\nCOMMISSIONER TUCCI: Second.\n" + ROLL_2013 +
            "MAYOR PETRACCO: I move these ordinances.\nCOMMISSIONER TUCCI: Second.\n" + ROLL_2013)
    led = build_transcript_votes("t.pdf", [PageText(page_number=24, text=text, ocr=False)], dt.date(2013, 12, 17), [],
                                 ordinance_ok=_salary_ordinances)
    assert _per_roll_call(led) == [{(f"HEARING ORD {n}", "approval") for n in ("3261", "3262", "3263", "3264")},
                                   {(f"ORD {n}", "adoption") for n in ("3261", "3262", "3263", "3264")}]


def test_a_hearing_held_together_does_not_join_votes_taken_one_by_one():
    """2025-08-05 pp.10-11: 'the next two ordinances, 3594 and 3595 ... Does anyone wish to comment on these
    ordinances this evening? Seeing no one, close the public hearing.' Each is then adopted on its own roll call."""
    roll = ("THE CLERK: Commissioner Kelly?\nCOMMISSIONER KELLY: Aye.\nTHE CLERK: Commissioner Petracco?\n"
            "COMMISSIONER PETRACCO: Aye.\nTHE CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: Aye.\n"
            "THE CLERK: Deputy Mayor Evans?\nDEPUTY MAYOR EVANS: Aye.\n")
    text = ("DEPUTY MAYOR EVANS: Okay. So the next two ordinances, 3594 and 3595, this is our regular authorization for "
            "capital improvement in the Township. 3595 is actually for a utility vehicle for the water utility. Does "
            "anyone wish to comment on these ordinances this evening? Seeing no one, close the public hearing.\n"
            "COMMISSIONER PETRACCO: Second.\n" + roll + "DEPUTY MAYOR EVANS: Ordinance 3594?\nCOMMISSIONER SCARPELLI: "
            "Second.\n" + roll + "DEPUTY MAYOR EVANS: Ordinance Number 3595?\nCOMMISSIONER PETRACCO: Second.\n" + roll)
    agenda = [AgendaItem("ORD 3594", "ordinance_adopt", "EVANS", "CAPITAL ORDINANCE", 1),
              AgendaItem("ORD 3595", "ordinance_adopt", "EVANS", "WATER UTILITY CAPITAL ORDINANCE", 1)]
    led = build_transcript_votes("t.pdf", [PageText(page_number=10, text=text, ocr=False)], dt.date(2025, 8, 5), agenda)
    assert _per_roll_call(led) == [{("HEARING ORD 3594", "approval"), ("HEARING ORD 3595", "approval")},
                                   {("ORD 3594", "adoption")}, {("ORD 3595", "adoption")}]


def test_a_number_moved_after_a_plural_description_is_the_one_voted_on():
    """2021-09-07 p.24: three bond ordinances described together, 'then we'll vote on them individually ... I move
    these ordinances to be passed to a second reading ... I move Ordinance Number 3477.' Only 3477 is voted on."""
    text = ("COMMISSIONER EVANS: I'm going to describe the three ordinances that are all the bond ordinances, and then "
            "we'll vote on them individually. The first ordinance, 3477, is in the amount of $598,000. The second "
            "ordinance, 3478, covers the Water Utility improvements for $285,000. So with that, I move these "
            "ordinances to be passed to a second reading and advertised in the Nutley Sun. I move Ordinance Number "
            "3477. So moved.\nCOMMISSIONER PETRACCO: Second.\n" + ROLL_2016.replace("Rogers", "Kelly").replace(
                "ROGERS", "KELLY").replace("Scarpelli", "Tucci").replace("SCARPELLI", "TUCCI"))
    led = build_transcript_votes("t.pdf", [PageText(page_number=24, text=text, ocr=False)], dt.date(2021, 9, 7), [],
                                 ordinance_ok=lambda n: 3460 <= int(n) <= 3500)
    assert [{m for m, _ in s} for s in _per_roll_call(led)] == [{"ORD 3477"}]


def test_a_roll_call_interrupted_by_long_explanations_and_an_argument_keeps_every_answer():
    """2012-11-20 pp.6-13: the introduction of Ordinance 3223 (the police table of organization) failed, 'three no's,
    two yeses'. Rogers explains his vote at length, the Mayor interrupts him 'one second', Rogers votes no; Evans
    votes no and argues with the Mayor for twenty turns before the clerk calls Commissioner Scarpelli."""
    text = ("MAYOR PETRACCO: Ordinance Number 3223. This is an ordinance to change the table of organization of the "
            "police department. I move that this ordinance be passed to a second meeting and advertising letter sent "
            "together with the notice required by law and that further consideration of said ordinance for final "
            "passage by a vote of commissioners to be held at its second meeting on December 18th, 2013. I move the "
            "ordinance.\nUNIDENTIFIED SPEAKER: Second.\n"
            "MADAM CLERK: Commissioner Rogers.\nCOMMISSIONER ROGERS: Before I vote, I like to explain why I'm voting and "
            "what I'm voting. I would need to look at a strategic plan that includes future patrol methodologies.\n"
            "MAYOR PETRACCO: Commissioner, just let me interrupt you one second, although respectfully. Tonight is an "
            "introduction and then if this passes, it goes into a public hearing.\nCOMMISSIONER ROGERS: Sure, sure.\n"
            "MAYOR PETRACCO: Thank you.\nCOMMISSIONER ROGERS: But what I'm sharing with the public is why I'm voting no. "
            "Thank you.\nMADAM CLERK: Commissioner Rogers, you're voting no?\nCOMMISSIONER ROGERS: Voting no.\n"
            "MADAM CLERK: Commissioner Evans?\nCOMMISSIONER EVANS: I know I had a comment and my vote is no.\n"
            "MADAM CLERK: Uh-huh.\n"
            + "".join(f"COMMISSIONER EVANS: We have spoken about this and we disagree, point {k}.\nMAYOR PETRACCO: "
                      f"That's not true, point {k}.\n" for k in range(10)) +
            "MADAM CLERK: Commissioner Scarpelli?\nCOMMISSIONER SCARPELLI: I would welcome a hearing on the plans to go "
            "forward so I'm going to vote yes.\nMADAM CLERK: Commissioner Tucci?\nCOMMISSIONER TUCCI: Until I can do a "
            "side-by-side with the current structure versus what the proposed structure is, my vote is no.\n"
            "MADAM CLERK: Mayor Petracco.\nMAYOR PETRACCO: I vote yes and I will try this ordinance again.\n"
            "MADAM CLERK: For the record, the ordinance, I have three no's, two yeses.\n")
    led = build_transcript_votes("t.pdf", [PageText(page_number=6, text=text, ocr=False)], dt.date(2012, 11, 20), [],
                                 ordinance_ok=lambda n: 3200 <= int(n) <= 3240)
    assert {(v.measure_id, v.action) for v in led.votes} == {("ORD 3223", "introduction")}
    assert {v.commissioner: v.vote.value for v in led.votes} == {
        "ROGERS": "NAY", "EVANS": "NAY", "SCARPELLI": "AYE", "TUCCI": "NAY", "PETRACCO": "AYE"}


def test_ordinance_headers_printed_inside_minutes_are_read_in_each_layout():
    """2010-2015 minutes print each ordinance in full, its header in several layouts: labels with or without
    colons, on one line or several, with an ADOPTED line in an adoption copy; a list of ordinances for hearing
    (the title before any label) has no header and is skipped."""
    from boc_ordinances import parse_minutes_ordinance_headers
    pages = [
        PageText(page_number=1, text=(
            "ORDINANCE # 3289\nINTRODUCED BY: MAYOR ALPHONSE PETRACCO\nINTRODUCED ON: JUNE 17, 2014\n"
            "PUBLIC HEARING: JULY 15, 2014\nORDINANCE NO. 3289\nAN ORDINANCE TO AMEND AN ORDINANCE ENTITLED \"AN "
            "ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS\"\nBE IT ORDAINED BY THE BOARD OF COMMISSIONERS")),
        PageText(page_number=2, text=(
            "Ordinance No. 3238, Introduced by Mayor Alphonse Petracco, Introduced on May 7, 2013\n"
            "Public Hearing & Adoption: Tuesday, June 4, 2013\n(\nOrdinance No. 3238 '\nI\n\"AN ORDINANCE TO AMEND "
            "AN ORDINANCE ENTITLED \"AN ORDINANCE TO FIX THE SALARIES\"\nBE IT ORDAINED BY THE BOARD")),
        PageText(page_number=3, text=(
            "ORDINANCE No. 3148\nINTRODUCED BY COMMISSIONER EV ANS\nINTRODUCED OCTOBER 5, 2010\nADVERTISED IN THE "
            "NUTLEY SUN ISSUE OF THURSDAY, OCTOBER 14, 2010\nPUBLIC HEARING TUESDAY, NOVEMBER 9, 2010 (PREVIOUSLY "
            "SCHEDULED FOR THURSDAY, NOVEMBER 4, 2010)\nADOPTED NOVEMBER9,2010\nORDINANCE NO. 3148\nAN ORDINANCE To "
            "AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228\nBE IT ENACTED by the "
            "Board")),
        PageText(page_number=4, text=(
            "Ordinance No. 3157\nIntroduced by Mayor Joanne Cocchiola\nIntroduced on Tuesday, December 7, 2010\n"
            "Public Hearing Tuesday, January 4, 201 1\nOrdinance No. 3157\nAN ORDINANCE TO AMEND CHAPTER 532 OF THE "
            "CODE OF THE TOWNSHIP OF NUTLEY, ENTITLED RENT CONTROL\nSection 532-14 of the Code of the Township")),
        PageText(page_number=5, text=(
            "ORDINANCE NO. 3325\n\"AN ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE ACQUISITION OF LAND\" "
            "(INTRODUCED ON OCTOBER 20, 2015)\nBOARD OF COMMISSIONERS/ORDINANCE NO. 3327")),
    ]
    got = {h.ord_no: h for h in parse_minutes_ordinance_headers("2014-06-17_minutes_x.pdf", pages)}
    assert set(got) == {"3289", "3238", "3148", "3157"}
    assert all(h.file_kind == "minutes" for h in got.values())
    h = got["3289"]
    assert (h.introduced_by, h.introduced_on, h.public_hearing, h.adopted_on) == (
        "MAYOR ALPHONSE PETRACCO", dt.date(2014, 6, 17), dt.date(2014, 7, 15), None)
    assert h.title.startswith("AN ORDINANCE TO AMEND AN ORDINANCE ENTITLED")
    h = got["3238"]
    assert (h.introduced_by, h.introduced_on, h.public_hearing) == (
        "Mayor Alphonse Petracco", dt.date(2013, 5, 7), dt.date(2013, 6, 4))
    h = got["3148"]
    assert (h.introduced_on, h.public_hearing, h.adopted_on) == (
        dt.date(2010, 10, 5), dt.date(2010, 11, 9), dt.date(2010, 11, 9))
    h = got["3157"]
    assert (h.introduced_on, h.public_hearing) == (dt.date(2010, 12, 7), dt.date(2011, 1, 4))
    assert h.title.endswith("ENTITLED RENT CONTROL")


def test_minutes_headers_skip_pulled_ordinances_wrapped_lines_and_transcript_sentences():
    """A header printed under 'PULLED NOT INTRODUCED' (2013-05-07 p.45: No. 3239 was not introduced that night)
    records no dates; 'Ordinance No. 3105) (Public Hearing December 15, 2009)' is the wrapped end of an agenda
    line; a transcript sentence naming an ordinance gives no introduction date; when a hearing was tabled and
    rescheduled the last hearing printed is kept (No. 3230, 2013-04-25 p.168)."""
    from boc_ordinances import parse_minutes_ordinance_headers
    pages = [
        PageText(page_number=45, text=(
            "PULLED NOT INTRODUCED AT THIS (\nMEETING TUESDAY, MAY 7, 2013)\nOrdinance No. 3239\nIntroduced by "
            "Commissioner Joseph P. Scarpelli\nIntroduced on Tuesday, May 7, 2013\nPublic Hearing Tuesday, June 4, "
            "2013\nOrdinance No. 3239\nAN ORDINANCE TO AMEND CHAPTER 700 OF THE CODE OF THE TOWNSHIP OF NUTLEY")),
        PageText(page_number=2, text=(
            "Commissioner Petracco/Ordinance No. 3125 \"AN ORDINANCE TO FIX THE SALARIES\" (amending\n"
            "Ordinance No. 3105) (Public Hearing December 15, 2009)\nCommissioner Petracco made a motion")),
        PageText(page_number=52, text=(
            "ORDINANCE NO. 3368. Tonight, ladies and\ngentlemen, we have a public hearing, the first one was\n"
            "introduced by myself on September 5th, 2017.\nAN ORDINANCE TO AMEND THE CODE OF THE TOWNSHIP")),
        PageText(page_number=168, text=(
            "Ordinance No. 3230\nIntroduced by Mayor Alphonse Petracco\nIntroduced on February 19, 2013\n"
            "Initial Public Hearing: March 19, 2013 (Tabled)\nNew Public Hearing & Adoption: Thursday April 25, 2013\n"
            "Ordinance No. 3230\nAN ORDINANCE TO AMEND AN ORDINANCE ENTITLED \"AN ORDINANCE TO FIX THE SALARIES\"")),
    ]
    got = {h.ord_no: h for h in parse_minutes_ordinance_headers("2013-04-25_minutes_x.pdf", pages)}
    assert set(got) == {"3230"}
    assert (got["3230"].introduced_on, got["3230"].public_hearing) == (dt.date(2013, 2, 19), dt.date(2013, 4, 25))


def test_title_reading_handles_ocr_without_spaces_and_an_unlisted_verb():
    from boc_ordinances import parse_minutes_ordinance_headers, parse_ordinance_headers
    page = PageText(page_number=44, text=(
        "Ordinance No. 3275\nIntroducedbyMayorPetracco\nIntroduced onJanuary7,2014\nPublic HearingFebruary 18,2014\n"
        "\"ANORDINANCE ToAMEND ANORDINANCE CODIFIED INTHE CODE OFTHE TOWNSHIP\nOFNUTLEY, ENTITLED \"POLICE "
        "DEPARTMENT\"\nBE IT ORDAINED"))
    h = parse_minutes_ordinance_headers("2014-02-18_minutes_x.pdf", [page])[0]
    assert (h.introduced_on, h.public_hearing) == (dt.date(2014, 1, 7), dt.date(2014, 2, 18))
    assert h.title.startswith("ANORDINANCE ToAMEND")
    page = PageText(page_number=1, text=(
        "ORDINANCE NO. 3449\nINTRODUCED BY: COMMISSIONER ALPHONSE PETRACCO\nINTRODUCED ON: JULY 21, 2020\n"
        "PUBLISHED: JULY 30, 2020\nPUBLIC HEARING: AUGUST 18, 2020\nPUBLISHED: AUGUST 27, 2020\nORDINANCE NO. 3449\n"
        "ORDINANCE DISSOLVING THE NUTLEY VOLUNTEER EMERGENCY RESCUE SQUAD\nWHEREAS, the Township may adopt an "
        "ordinance to that effect; and"))
    h = parse_ordinance_headers("2020-07-21_ordinance_Ord_3449_Intro.pdf", [page])[0]
    assert h.title == "ORDINANCE DISSOLVING THE NUTLEY VOLUNTEER EMERGENCY RESCUE SQUAD"
