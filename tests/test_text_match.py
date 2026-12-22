"""Matching a resolution read aloud (its number not spoken) to the resolution's own filed text."""
from boc_ingest import split_resolution_packet
from boc_votes import MeasureTexts, _agenda_words_read, shingle_hashes

# 2019-04-02 packet: the form's heading is garbled by OCR, so the cut is made at the form's own lines.
PACKET = (
    "BOann or CoIIMISSIoNERS\nTowNsurp op Nurr-nv, Nnw JBnsny\nResolution\n"
    "Introduced by: Commissioner Steven L. Rogers Date April 2, 2019\n"
    "Seconded by Commissioner Thomas J. Evans No. 94-19\n"
    "WHEREAS, April has been designated as National Donate Life Month;\n"
    "Introduced by: Commissioner Mauro G. Tucci Date April 2, 2019\n"
    "Seconded by: Commissioner Thomas J. Evans No. 95-19\n"
    "WHEREAS, the Township wishes to approve Change Order No. 1 for Topology NJ, L.L.C.;\n")

COMMON = "now therefore be it resolved by the board of commissioners of the township of nutley"
TEXTS = {
    "RES 1-20": COMMON + " that national donate life month is recognized and residents are encouraged to register as "
                         "organ and tissue donors at the motor vehicle commission",
    "RES 2-20": COMMON + " that a contract for electrical services be awarded to tsuj corporation of wayne new jersey "
                         "in the amount of ninety thousand dollars",
}
READING = ("Whereas, national donate life month is recognized and residents are encouraged to register as organ and "
           "tissue donors at the motor vehicle commission. I move the resolution. COMMISSIONER EVANS: Second.")


def test_packet_split_on_form_lines_when_heading_is_garbled():
    parts = split_resolution_packet(PACKET)
    assert set(parts) == {"RES 94-19", "RES 95-19"}
    assert "Donate Life" in parts["RES 94-19"] and "Topology" not in parts["RES 94-19"]
    assert "Topology" in parts["RES 95-19"]


def test_text_match_uses_only_wording_particular_to_one_resolution():
    mt = MeasureTexts(TEXTS, frozenset(shingle_hashes(COMMON)))
    hit = mt.match(READING, used=set())
    assert hit is not None and hit[0] == "RES 1-20" and hit[1] >= MeasureTexts.MIN_SHARED
    assert mt.match(COMMON + ". So move.", used=set()) is None           # boilerplate alone identifies nothing
    assert mt.match(READING, used={"RES 1-20"}) is None                  # already matched to an earlier roll call
    assert mt.match(READING, used=set(), exclude={"RES 1-20"}) is None   # its number is spoken at another vote


def test_agenda_words_must_be_in_the_reading():
    plenary = ("The Board of Commissioners & Chief of Police are permitting Plenary Retail Distribution "
               "Establishments to Change Hours of Operation on Christmas Eve")
    # 2018-12-18: the Premier Vision Care reading shares only 'chief' with the liquor-hours resolution's agenda line
    assert not _agenda_words_read(plenary, "the Chief Financial Officer certified funds for a contract with Premier "
                                           "Vision Care. So move.")
    assert _agenda_words_read(plenary, "Plenary Retail Distribution Licensees may be open on Christmas Eve. I move.")
    # a short description needs one of its words: 'Announce 2021 Board of Commissioners Meeting Schedule'
    assert _agenda_words_read("Announce 2021 Board of Commissioners Meeting Schedule",
                              "may hold an end of the year meeting on Thursday. I move the resolution.")
    assert _agenda_words_read("", "anything")


# 2013-02-19 minutes: the signed forms are bound in after the transcript; the scan scrambled one form's labels
SCRAMBLED = ("BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Mayor Alphonse Petracco February 19, "
             "2013 Introduced by: Date: Commissioner Joseph P. Scarpelli No. Seconded by: 56-13 BE IT RESOLVED by the "
             "Board of Commissioners of the Township of Nutley that Resolution 323-12 adopted on December 18, 2012 "
             "entitled AUTHORIZATION TO ACCEPT A SUB GRANT AWARD is hereby rescinded. Record of Vote\n")


def test_a_number_whose_labels_the_scan_scrambled_is_read_from_the_header_only() -> None:
    assert set(split_resolution_packet(SCRAMBLED)) == set()                      # packets: as before
    assert set(split_resolution_packet(SCRAMBLED, "13")) == {"RES 56-13"}        # not 323-12, not the 2013 date
    later_reference = SCRAMBLED.replace("56-13 ", "").replace("Resolution 323-12", "Resolution 45-13")
    assert set(split_resolution_packet(later_reference, "13")) == set()          # a number after RESOLVED is a reference
    dated = SCRAMBLED.replace("56-13 ", "2-19-13 ")
    assert set(split_resolution_packet(dated, "13")) == set()                    # part of a date


def test_an_unnumbered_form_is_kept_as_a_blocker_and_never_given_a_number() -> None:
    unreadable = SCRAMBLED.replace("56-13 ", "6-0 J 3 ")
    parts = split_resolution_packet(unreadable + SCRAMBLED.replace("56-13", "57-13")
                                    .replace("is hereby rescinded", "is accepted with thanks for the federal funds"),
                                    "13", keep_unnumbered=True)
    assert sorted(parts) == ["?1", "RES 57-13"]
    heading_only = "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution\n"
    assert "?1" not in split_resolution_packet(heading_only, "13", keep_unnumbered=True)   # a fragment, not a form
    texts = {"?1": COMMON + TEXTS["RES 1-20"][len(COMMON):], "RES 2-20": TEXTS["RES 2-20"]}
    mt = MeasureTexts(texts, frozenset(shingle_hashes(COMMON)))
    assert mt.match(READING, used=set()) is None      # the reading is the unnumbered form's: no neighbour's number


def test_forms_bound_into_minutes_are_read_from_heading_to_vote_grid() -> None:
    import sqlite3
    from boc_db import SCHEMA
    from boc_ingest import bound_in_forms
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    db.execute("INSERT INTO processed_files (sha256, source_file, meeting_date, document_type, page_count, ingested_at) VALUES "
               "('x', 'm.pdf', '2015-01-20', 'minutes', 5, '')")
    pages = ["MADAM CLERK: Commissioner Evans.\nCOMMISSIONER EVANS: Aye.\nMAYOR PETRACCO: Aye.\n"
             "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY ... Seconded by: Commissioner Evans No. 99-15",   # transcript
             "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution\nIntroduced by: Commissioner Tucci\n"
             "Seconded by: Commissioner Evans No. 16-15\nWHEREAS, a Request for Qualifications for youth soccer",
             "programs shall be due on Wednesday, February 11, 2015.\nRecord of Vote Rogers Tucci Evans\nYes X X X",
             "Ordinance No. 3302\nAN ORDINANCE TO AMEND CHAPTER 532 RENT CONTROL",           # after the grid
             "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution\nIntroduced by: Commissioner Evans\n"
             "Seconded by: Commissioner Tucci No. 20-15\nWHEREAS, duplicate tax sale certificates. Record of Vote"]
    db.executemany("INSERT INTO pages VALUES ('m.pdf', ?, ?, 0)", list(enumerate(pages, start=1)))
    forms = bound_in_forms(db, "m.pdf")
    assert sorted(forms) == ["RES 16-15", "RES 20-15"]                  # not the 99-15 said in the transcript
    assert "youth soccer" in forms["RES 16-15"] and "February 11, 2015" in forms["RES 16-15"]   # its 2nd page
    assert "RENT CONTROL" not in forms["RES 16-15"]                     # the ordinance page after its grid


# ---- a resolution's own text read at one roll call outranks its agenda description's words at another ----

def _rc(seq: int, window: str):
    from boc_votes import RollCall
    return RollCall(seq=seq, entries=[], window=window, window_page=1, page=seq, attendance=False)


GREEN_ACRES = ("RES 23-17", "Application of Loan for Green Acres Project/Field Turf for The Soccer Field at Father "
                            "Glotzback Park Project/ Funding in the amount of $1,000,000.00")
GREEN_ACRES_TEXT = ("WHEREAS the State of New Jersey Department of Environmental Protection Green Acres Program "
                    "provides loans and grants to municipal and county governments and nonprofit organizations for "
                    "assistance in the acquisition and development of lands for outdoor recreation and conservation "
                    "purposes; the applicant agrees to comply with all applicable federal, state, and local laws, "
                    "rules, and regulations in its performance of the project; and that this resolution shall take "
                    "effect immediately")
HEARING = ("This is the public hearing on the Township's application to the Green Acres program for the field turf "
           "at the soccer field at Father Glotzback Park. Would anybody like to address the Board of Commissioners on "
           "this project? Seeing none -- COMMISSIONER TUCCI: I move to close the public hearing. COMMISSIONER "
           "PETRACCO: Second.")


def test_a_reading_carrying_a_resolutions_text_claims_it_from_an_agenda_match_elsewhere() -> None:
    """2017-01-17: the motion to close the Green Acres hearing (p.11) has the agenda description's words; the
    resolution itself was read and moved at p.22. The hearing motion is not the resolution."""
    import datetime as dt
    from boc_votes import AgendaItem, identify_measures, text_claims
    agenda = [AgendaItem(GREEN_ACRES[0], "resolution", "TUCCI", GREEN_ACRES[1], 2),
              AgendaItem("RES 24-17", "resolution", "EVANS", "Enter Into An Agreement With The Borough Of North "
                                                             "Arlington For Use Of Its Police Pistol Range", 2)]
    mt = MeasureTexts({"RES 23-17": GREEN_ACRES_TEXT, "RES 24-17": "the borough of north arlington agrees to let "
                       "the nutley police department use its police pistol range for firearms qualification"})
    hearing, reading = _rc(9, HEARING), _rc(14, GREEN_ACRES_TEXT + ". I move the resolution. COMMISSIONER ROGERS: "
                                                                 "Second.")
    claims = text_claims([hearing, reading], agenda, mt, "17")
    assert claims == {14: "RES 23-17"}
    day = dt.date(2017, 1, 17)
    # the motion's own words ('I move to close the public hearing') settle it, with or without the claim
    assert identify_measures(hearing, agenda, set(), day, measure_texts=mt)[0].measure_id == "PUBLIC HEARING"
    got = identify_measures(hearing, agenda, set(), day, measure_texts=mt, text_elsewhere=frozenset({"RES 23-17"}))
    assert got[0].measure_id == "PUBLIC HEARING"
    # talk with the description's words before a bare motion: without the claim it would take the resolution
    talk = _rc(10, "COMMISSIONER TUCCI: We talked about the application of the loan for the Green Acres project, "
                   "the field turf for the soccer field at Father Glotzback Park. So moved. COMMISSIONER PETRACCO: "
                   "Second.")
    assert identify_measures(talk, agenda, set(), day, measure_texts=mt)[0].measure_id == "RES 23-17"
    assert identify_measures(talk, agenda, set(), day, measure_texts=mt,
                             text_elsewhere=frozenset({"RES 23-17"}))[0].measure_id != "RES 23-17"
    assert identify_measures(reading, agenda, set(), day, measure_texts=mt)[0].measure_id == "RES 23-17"


def test_an_amount_read_keeps_the_agenda_match_and_a_textless_rival_voids_a_claim() -> None:
    """2011-03-01: the emergency appropriations reading names '$80,750 dollars', the agenda's '$80,750.00': it is
    Resolution 54-11 whatever another reading's text says. And that other reading (the water utility's $10,000,
    Resolution 55-11, whose text the packet lacks) claims nothing: its text match cannot tell 54-11 from 55-11."""
    import datetime as dt
    from boc_votes import AgendaItem, identify_measures, text_claims
    agenda = [AgendaItem("RES 54-11", "resolution", "EVANS", "Emergency Temporary Appropriations/2011 Budget/"
                                                             "$80,750.00", 3),
              AgendaItem("RES 55-11", "resolution", "EVANS", "Emergency Temporary Appropriations/2011 Water "
                                                             "Utility Budget/$10,000.00", 3)]
    boiler = ("WHEREAS 40A:4-20 provides that where contracts, commitments or payments are to be made prior to the "
              "final adoption of the 2011 budget, emergency appropriations may be lawfully made for the purpose of "
              "meeting the demands; and such appropriations will be provided for in the 2011 budget as follows")
    mt = MeasureTexts({"RES 54-11": boiler + " Parks and Public Property, Utilities, Fuel and Oil", "RES 55-11": ""})
    general = _rc(15, "Department of Parks and Public Property, Utilities, Fuel and Oil: $15,750 dollars, for a total "
                      "of $80,750 dollars, emergency appropriations for the 2011 budget. So moved. UNIDENTIFIED "
                      "COMMISSIONER: Second.")
    water = _rc(16, boiler.replace("2011 budget as follows", "2011 water utility budget as follows") + ". Water -- "
                    "purchase of water meters: $10,000 dollars. So moved. UNIDENTIFIED COMMISSIONER: Second.")
    assert mt.match(water.window, set())[0] == "RES 54-11"       # the text alone points at the wrong resolution
    assert text_claims([general, water], agenda, mt, "11") == {}
    day = dt.date(2011, 3, 1)
    got = identify_measures(general, agenda, set(), day, measure_texts=mt, text_elsewhere=frozenset({"RES 54-11"}))
    assert got[0].measure_id == "RES 54-11"
    # without the amount read, a claim elsewhere would have taken it
    vague = _rc(15, general.window.replace("$80,750 dollars", "the total"))
    got = identify_measures(vague, agenda, set(), day, measure_texts=mt, text_elsewhere=frozenset({"RES 54-11"}))
    assert got[0].measure_id != "RES 54-11"


def test_a_number_read_out_that_the_agenda_misprints_is_taken_from_the_packet() -> None:
    """2017-03-13 p.8: 'I would like to move resolution 69-17, our settlement agreement between the Township of Nutley
    and the PBA Local 33 ...'. The agenda printed the settlement as 70-17 (twice); the packet's signed form is No.
    69-17. A number in neither the agenda nor the packet is not taken."""
    import datetime as dt
    from boc_votes import AgendaItem, identify_measures
    desc = "Settlement Agreement between the Township of Nutley and PBA Local 33 and PBA Local 33 (Superiors)"
    agenda = [AgendaItem("RES 70-17", "resolution", "PETRACCO", desc, 2), AgendaItem("RES 70-17", "resolution",
                                                                                     "PETRACCO", desc, 2)]
    packet = MeasureTexts({"RES 69-17": "SETTLEMENT AGREEMENT BETWEEN THE TOWNSHIP OF NUTLEY AND PBA LOCAL 33 AND PBA "
                                        "LOCAL 33 (SUPERIORS) WHEREAS, the PBA Local 33 and the SOA filed an Unfair "
                                        "Practice Charge with the Public Employment Relations Commission"})
    rc = _rc(4, "So with that being said, I would like to move resolution 69-17, our settlement agreement between the "
                "Township of Nutley and the PBA Local 33 and the PBA Local 33 (Superior Officers) (indiscernible). I move "
                "the resolution.\nCOMMISSIONER TUCCI: Second.")
    day = dt.date(2017, 3, 13)
    assert identify_measures(rc, agenda, set(), day, measure_texts=packet)[0].measure_id == "RES 69-17"
    assert identify_measures(rc, agenda, set(), day, measure_texts=MeasureTexts({}))[0].measure_id != "RES 69-17"
    # named for later, then a motion to continue the meeting (2017-03-07 p.51): not the resolution
    later = _rc(22, "we will be continuing this meeting to March 13th at 7 o'clock in the commission chambers, at which "
                    "time Ordinance No. 3352 and Resolution No. 69-17 will be considered at that time. MAYOR SCARPELLI: "
                    "So could I have a motion to continue the meeting to March 13th at 7:00 p.m.?\nCOMMISSIONER ROGERS: "
                    "Make a motion.\nCOMMISSIONER PETRACCO: Second.")
    assert identify_measures(later, agenda, set(), dt.date(2017, 3, 7), measure_texts=packet)[0].measure_id != "RES 69-17"


def test_a_number_said_in_error_does_not_outrank_the_text_read() -> None:
    """2025-12-02 p.44: 'tonight we will move forward on Resolution Number 345-25, which I'll read', then the Northwest
    Essex Community Healthcare Network agreement was read: its signed form is No. 349-25."""
    import datetime as dt
    from boc_votes import AgendaItem, identify_measures
    agenda = [AgendaItem("ORD 3600", "ordinance_intro", "", "an ordinance", 1)]     # the agenda lists no resolutions
    nwe = ("RESOLUTION FOR AN AGREEMENT MADE BETWEEN NORTHWEST ESSEX COMMUNITY HEALTHCARE NETWORK, A NON-PROFIT "
           "CORPORATION (HEREINAFTER REFERRED TO AS THE AGENCY) AND THE TOWNSHIP OF NUTLEY for the provision of public "
           "health nursing services to the residents of the municipality during the calendar year")
    packet = MeasureTexts({"RES 349-25": nwe, "RES 345-25": "pursuant to N.J.S.A. 40:67-23.2 the township shall "
                                                            "reimburse qualified private communities for snow removal"})
    rc = _rc(28, "We're going to table Resolution Number 346-25 to the next meeting. And tonight we will move forward on "
                 "Resolution Number 345-25, which I'll read, is a -- " + nwe + ". So move.\nCOMMISSIONER TUCCI: Second.")
    assert identify_measures(rc, agenda, set(), dt.date(2025, 12, 2), measure_texts=packet)[0].measure_id == "RES 349-25"
