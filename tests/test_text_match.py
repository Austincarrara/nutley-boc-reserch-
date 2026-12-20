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
    from boc_ingest import bound_in_forms
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE processed_files (source_file TEXT, meeting_date TEXT)")
    db.execute("CREATE TABLE pages (source_file TEXT, page_number INTEGER, text TEXT)")
    db.execute("INSERT INTO processed_files VALUES ('m.pdf', '2015-01-20')")
    pages = ["MADAM CLERK: Commissioner Evans.\nCOMMISSIONER EVANS: Aye.\nMAYOR PETRACCO: Aye.\n"
             "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY ... Seconded by: Commissioner Evans No. 99-15",   # transcript
             "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution\nIntroduced by: Commissioner Tucci\n"
             "Seconded by: Commissioner Evans No. 16-15\nWHEREAS, a Request for Qualifications for youth soccer",
             "programs shall be due on Wednesday, February 11, 2015.\nRecord of Vote Rogers Tucci Evans\nYes X X X",
             "Ordinance No. 3302\nAN ORDINANCE TO AMEND CHAPTER 532 RENT CONTROL",           # after the grid
             "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution\nIntroduced by: Commissioner Evans\n"
             "Seconded by: Commissioner Tucci No. 20-15\nWHEREAS, duplicate tax sale certificates. Record of Vote"]
    db.executemany("INSERT INTO pages VALUES ('m.pdf', ?, ?)", list(enumerate(pages, start=1)))
    forms = bound_in_forms(db, "m.pdf")
    assert sorted(forms) == ["RES 16-15", "RES 20-15"]                  # not the 99-15 said in the transcript
    assert "youth soccer" in forms["RES 16-15"] and "February 11, 2015" in forms["RES 16-15"]   # its 2nd page
    assert "RENT CONTROL" not in forms["RES 16-15"]                     # the ordinance page after its grid
