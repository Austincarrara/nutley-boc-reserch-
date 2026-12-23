"""The Clerk's published notices: ordinances introduced and adopted (with the roll call the notice prints), contracts and
change orders. The wording is the notices' own; each test names the file it comes from."""

from __future__ import annotations

import datetime as dt
import sqlite3

import boc_notices as bn
from boc_db import SCHEMA
from boc_models import PageText, VoteValue

D = dt.date
A, X, B = VoteValue.AYE, VoteValue.ABSENT, VoteValue.ABSTAIN

ADOPTED_3627 = """Township of Nutley
County of Essex
FINAL ADOPTION OF
ORDNANCE NO. 3627
NOTICE IS HEREBY GIVEN that the following Ordinance was approved for final adoption
by the Board of Commissioners Township of Nutley, Essex County, New Jersey at a meeting
held on Tuesday, December 1, 2026.
AN ORDINANCE TO AMENDA AN ORDINANCE CODIFIED IN THE CODE OF THE
TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEHICLES AND TRAFFIC",
PARTICULARLY ARTICLE VII ("SPECIAL ZONES AND AREAS"), SECTION 29A
ENTITLED "HANDICAPPED PARKING", TO REMOVE THE LOCATION SET
FORTH THEREIN. REMOVE VARIOUS STREETS.
Commissioner Thomas J. Evans "AYE"
Commissioner Mauro G. Tucci "AYE"
Commissioner Joseph P. Scarpelli "AYE"
Commissioner Alphonse Petracco "AYE"
Mayor John V. Kelly, III "AYE"
Eleni Pettas, RMC, CMC, MMC
Municipal Clerk
Post: www.nutleynj.org/publicnotices
Township Bulletin Board / Wednesday, December 2, 2026
"""
INTRODUCED_3627 = """Township of Nutley
County of Essex
ORDINANCE INTRODUCTION
NOTICE IS HEREBY GIVEN that the following Ordinance was introduced and passed upon
first reading at a regular meeting of the Board of Commissioners, Township of Nutley, Essex
County, New Jersey on the 6th day of November, 2026, and that said Ordinance will be taken up
for further consideration for final passage at a regular meeting of the Board of Commissioners to
be held on the 1st day of December, 2026, at 7:00 P.M., or as soon thereafter as said matter can
be reached, at which time and place all persons who may interested therein will be given an
opportunity to be heard concerning same.
ORDINANCE NO. 3627
AN ORDNANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE
TOWNSHIP OF NUTLEY, CHAPTER 228, ENTITLED "VEHICLES AND TRAFFIC"
Eleni Pettas, RMC, CMC
Municipal Clerk
Post: www.nutleynj.org/publicnotices
Township Bulletin Board / Friday, November 6, 2026
"""
AWARDS_DEC_1 = """Township of Nutley
County of Essex
NOTICE OF CONTRACTS AND CHANGE ORDER AWARDED
The Township of Nutley has awarded the following contracts at their meeting held on December 1, 2026.
The contracts and resolutions authorizing them are on file and available for public inspection in the office of
the Municipal Clerk, 1 Kennedy Drive, Nutley, New Jersey 07110.
Resolution Number: 342-26
Contract Award Type: Non-fair-and-open pursuant to N.J.S.A. 19:44A-20.5
Awarded to: Millennium Strategies, LLC, 60 Columbia Road, Suite 230, Morristown, NJ 07960
Duration: January 1, 2027 through December 31, 2027
Nature and Type of Contract: Grant consulting services
Amount of Contract: Not to exceed $43,200.00
Resolution Number: 351-26
Contract Award Type: Non-fair and open pursuant to N.J.S.A. 19:44A 20.4 or 20.5
Awarded to: Visual Computer Solutions, Inc.
Duration: November 1, 2026 through October 31, 2026
Nature and Type of Contract: Renewal and maintenance of time clocks and attendance equipment
Amount of Contract: Not to exceed $4,213.55
"""


def P(text: str, n: int = 1) -> PageText:
    return PageText(page_number=n, text=text, ocr=False)


def test_an_adoption_notice_gives_the_day_the_title_and_every_vote():
    (n,) = bn.parse_ordinance_notice("a.pdf", [P(ADOPTED_3627)])
    assert (n.ord_no, n.step, n.meeting_date) == ("3627", "adoption", D(2026, 12, 1))
    assert n.votes == {"EVANS": A, "TUCCI": A, "SCARPELLI": A, "PETRACCO": A, "KELLY": A}
    assert n.posted_on == D(2026, 12, 2) and "HANDICAPPED PARKING" in n.title and "Commissioner" not in n.title


def test_an_introduction_notice_gives_the_hearing_day_and_no_votes():
    (n,) = bn.parse_ordinance_notice("i.pdf", [P(INTRODUCED_3627)])
    assert (n.ord_no, n.step, n.meeting_date, n.hearing_date) == ("3627", "introduction", D(2026, 11, 6), D(2026, 12, 1))
    assert n.votes == {}


def test_a_meeting_day_is_put_right_only_when_one_meeting_fits():
    (n,) = bn.parse_ordinance_notice("i.pdf", [P(INTRODUCED_3627)])
    met = {D(2026, 11, 5), D(2026, 12, 1)}
    fixed = bn.settle_day(n, "ORD 3627", {"ORD 3627": {D(2026, 11, 5), D(2026, 12, 1)}}, met)
    assert fixed.meeting_date == D(2026, 11, 5)
    assert fixed.note == "The notice prints November 6, 2026; the Board met on November 5, 2026."
    # the Board did meet on the day printed; or two meetings that week took the measure up; or none did
    assert bn.settle_day(n, "ORD 3627", {"ORD 3627": {D(2026, 11, 5)}}, met | {D(2026, 11, 6)}) is n
    assert bn.settle_day(n, "ORD 3627", {"ORD 3627": {D(2026, 11, 5), D(2026, 11, 10)}}, met | {D(2026, 11, 10)}) is n
    assert bn.settle_day(n, "ORD 3627", {}, met) is n


def test_contract_awards_are_read_one_by_one():
    got = {n.measure_id: n for n in bn.parse_contract_notice("c.pdf", [P(AWARDS_DEC_1)])}
    assert set(got) == {"RES 342-26", "RES 351-26"}
    n = got["RES 342-26"]
    assert n.awarded_to.startswith("Millennium Strategies, LLC") and n.amount == 43200.0 and n.meeting_date == D(2026, 12, 1)
    assert n.work == "Grant consulting services" and n.kind == "contract"
    assert bn.check_term(n) is n
    assert bn.check_term(got["RES 351-26"]).note == ("The notice prints a term from November 1, 2026 through October 31, 2026, "
                                                     "which ends before it begins.")


def contract(**kw) -> bn.ContractNotice:
    return bn.ContractNotice(**{"source_file": "c.pdf", "page_number": 1, "measure_id": "RES 15-22", "meeting_date": D(2022, 6, 7),
                                "awarded_to": "The LandTek Group, Inc., 105 Sweenydale Avenue Bay Shore, New York 11706", **kw})


def test_a_resolution_number_is_put_right_by_the_firm_it_names():
    """The notice of the turf-field award prints 'Resolution Number: 15-22'; Resolution 155-22 names the firm."""
    day = {"RES 155-22": "WHEREAS, bids were received ... The LandTek Group, Inc. ... be awarded a contract",
           "RES 156-22": "BE IT RESOLVED that the Treasurer is hereby authorized to refund overpayment of taxes"}
    fixed = bn.settle_number(contract(), day)
    assert (fixed.measure_id, fixed.printed_id) == ("RES 155-22", "RES 15-22")
    assert "The notice prints Resolution No. 15-22" in fixed.note
    # two resolutions of that day name the firm: nothing is changed; nor where the printed one names it
    assert bn.settle_number(contract(), day | {"RES 157-22": "payment to The LandTek Group, Inc."}).measure_id == "RES 15-22"
    assert bn.settle_number(contract(measure_id="RES 155-22"), day).note == ""


def test_an_amount_that_is_none_of_the_resolutions_own_is_noted():
    """RES 223-22: the notice prints '$614,652.50', the resolution '$311,643.01' and its three accounts."""
    text = "not to exceed $311,643.01 ... Account #T-19-909-901 $203,000.00, #G-04-167-401 $103,223.29, #G-04-170-401 $5,419.72"
    n = contract(measure_id="RES 223-22", amount=614652.50)
    assert bn.check_amount(n, "r.pdf", 9, text).note.startswith("The notice prints $614,652.50; the resolution prints $311,643.01")
    assert bn.check_amount(contract(amount=311643.01), "r.pdf", 9, text).note == ""
    # accounts added up; twelve of a monthly charge ($6,367.25 a month, RES 24-22); no figure in the resolution
    assert bn.check_amount(contract(amount=306223.29), "r.pdf", 9, text).note == ""
    assert bn.check_amount(contract(amount=76407.00), "r.pdf", 1, "in the amount of $6,367.25 per month").note == ""
    assert bn.check_amount(contract(amount=500.0), "r.pdf", 1, "as set forth in the attached agreement").note == ""
    # 'reflecting a Cost savings of $15,600 per year' is not the price (RES 92-23)
    saving = "a proposal in the amount of $1,980.00 per month ($23,760.00 yearly) reflecting a Cost savings of $15,600 per year"
    assert "$15,600.00; the resolution prints $1,980.00, $23,760.00" in bn.check_amount(contract(amount=15600.0), "r.pdf", 16, saving).note


def test_a_posting_day_before_the_meeting_is_dropped_and_noted():
    n = contract(measure_id="RES 228-24", meeting_date=D(2024, 8, 20), posted_on=D(2024, 7, 11))
    fixed = bn.check_posting(n)
    assert fixed.posted_on is None and fixed.note == "The notice prints July 11, 2024, before the meeting, as the day it ran."


# ---- the ledger -----------------------------------------------------------------------------------------------------

def ledger() -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.executescript(SCHEMA)
    c.executescript(bn.SCHEMA)
    return c


def vote(c: sqlite3.Connection, who: str, value: str, day: str = "2026-12-01", mid: str = "ORD 3627", basis: str = "transcript") -> None:
    c.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner, vote, action, "
              "roll_call_seq, measure_match, vote_basis) VALUES ('m.pdf', 12, ?, ?, '', ?, ?, 'adoption', 4, '', ?)", (day, mid, who, value, basis))


def test_an_adoption_with_no_other_record_is_entered_from_the_notice():
    c = ledger()
    (n,) = bn.parse_ordinance_notice("a.pdf", [P(ADOPTED_3627)])
    assert bn.store_adoption_votes(c, [n, n]) == {"adoptions_added": 1, "votes_added": 5}      # posted twice, entered once
    assert c.execute("SELECT DISTINCT vote_basis, measure_match, action, source_file FROM votes").fetchall() == [
        ("legal_notice", "printed_in_notice", "adoption", "a.pdf")]
    bn.clear_votes(c)
    assert c.execute("SELECT COUNT(*) FROM votes").fetchone() == (0,)


def test_the_minutes_stand_where_the_notice_differs():
    """Ordinances 3156 and 3157 (Jan 4, 2011): the notices print an AYE for Tucci, whom the transcript shows absent."""
    c = ledger()
    vote(c, "EVANS", "AYE")
    vote(c, "TUCCI", "ABSENT")
    (n,) = bn.parse_ordinance_notice("a.pdf", [P(ADOPTED_3627)])
    stats = bn.store_adoption_votes(c, [n])
    assert stats == {"votes_agree": 1, "source_conflict": 1, "notice_only": 3}
    assert c.execute("SELECT COUNT(*), SUM(vote_basis = 'legal_notice') FROM votes").fetchone() == (2, 0)
    raw = c.execute("SELECT raw_text FROM vote_exceptions WHERE reason = 'source_conflict'").fetchone()[0]
    assert "the transcript has ABSENT (m.pdf p.12)" in raw


def test_an_introduction_vote_is_not_the_adoption():
    c = ledger()
    vote(c, "EVANS", "AYE", day="2026-11-05")
    (n,) = bn.parse_ordinance_notice("a.pdf", [P(ADOPTED_3627)])
    assert bn.store_adoption_votes(c, [n])["adoptions_added"] == 1
