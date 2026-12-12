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
