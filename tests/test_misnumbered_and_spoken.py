"""Tying transcript roll calls to resolutions when the agenda's numbers are wrong, the form's number is lettered,
several numbers are spoken, or the motion is a hearing. Lines are copied from the Township's own files."""
from __future__ import annotations

import datetime as dt

from boc_ingest import split_resolution_packet
from boc_models import PageText
from boc_votes import (AgendaItem, MeasureTexts, RollCall, _agenda_scores, _amounts, _motion_object, _said_not_read,
                       _spoken_resolutions, _tokens, identify_measures, misnumbered_agenda, parse_agenda,
                       renumbered_agenda)


def _rc(seq: int, window: str) -> RollCall:
    return RollCall(seq=seq, entries=[], window=window, window_page=1, page=seq, attendance=False)


def _res(mid: str, description: str, sponsor: str = "EVANS") -> AgendaItem:
    return AgendaItem(mid, "resolution", sponsor, description, 2)


# ---- 2019-01-15: the agenda swapped Nos. 11-19 and 12-19; the signed forms decide ----

FORM_11_19 = ("BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by: Commissioner Thomas "
              "J. Evans Date: January 15,2019 Seconded by: Commissioner Mauro G. Tucci No. 11-19 BE IT RESOLVED, by "
              "the Board of Commissioners of the Township of Nutley, in the County of Essex, State of New Jersey, "
              "that the Treasurer be and she is hereby authorized to refund overpayments of the tax charges in the "
              "amount of $32,557.12 for the following accounts: Block/Lot Address Amount/Year 4103/9 11 TENNIS "
              "PLACE $21,833.84/2018 4800/13 41 COEYMAN AVENUE $3,723.29/2017 7602/12 21 RACE STREET "
              "$2,183.11/2018 8902/22 104 CRESTWOOD AVENUE $2,683.57/2018 200/20 16 WINDSOR PLACE $2,133.31/2018")
FORM_12_19 = ("BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by: Commissioner Thomas "
              "J. Evans Date: January 15,2019 Seconded by: Commissioner Mauro G. Tucci No. 12-19 BE IT RESOLVED, by "
              "the Board of Commissioners of the Township of Nutley, in the County of Essex, State of New Jersey, "
              "that the Treasurer be and she is hereby authorized to refund overpayment of the property taxes in the "
              "amount of $797.00 for said year due to a successful tax court judgment. Block & Lot/Qual. Address "
              "Amount/Year 1200/2/C5408 454H RIVER ROAD $797.00/2018")
SWAPPED = [_res("RES 11-19", "Refund overpayment of property tax due to successful tax court judgement for 454 H "
                             "River Road/ Total amount to be refunded $797.00"),
           _res("RES 12-19", "Refund overpayments of tax charges/Various blocks and lots/ Total amount of refunds: "
                             "$32,557.12")]


def test_swapped_agenda_numbers_are_flagged_and_mapped_to_the_forms() -> None:
    mt = MeasureTexts({"RES 11-19": FORM_11_19, "RES 12-19": FORM_12_19})
    mis = misnumbered_agenda(SWAPPED, mt)
    assert mis == {"RES 11-19", "RES 12-19"}
    assert renumbered_agenda(SWAPPED, mt, mis) == {"RES 11-19": "RES 12-19", "RES 12-19": "RES 11-19"}


def test_a_brief_reading_is_told_by_its_amount_and_takes_the_forms_number() -> None:
    """Transcript p.38: the reading is too short for its 5-grams to count; '$32,557.12' is form No. 11-19's."""
    mt = MeasureTexts({"RES 11-19": FORM_11_19, "RES 12-19": FORM_12_19})
    reading = _rc(14, "COMMISSIONER EVANS: Be it resolved, by the Board of Commissioners of the Township of Nutley, "
                      "County of Essex, State of New Jersey, the Treasurer being and she is hereby authorized to "
                      "refund overpayments of tax charges in the amount of $32,557.12 for the tax slots and blocks "
                      "listed below.so move. COMMISSIONER TUCCI: Second.")
    assert mt.match_amount(reading.window, set()) == "RES 11-19"
    mis = misnumbered_agenda(SWAPPED, mt)
    got = identify_measures(reading, SWAPPED, set(), dt.date(2019, 1, 15), measure_texts=mt, misnumbered=mis,
                            renumbered=renumbered_agenda(SWAPPED, mt, mis))
    assert [m.measure_id for m in got] == ["RES 11-19"]
    # without the forms' word, the agenda's printed number would have been taken
    assert identify_measures(reading, SWAPPED, set(), dt.date(2019, 1, 15))[0].measure_id == "RES 12-19"


def test_an_amount_two_forms_carry_decides_nothing() -> None:
    """2014-10-21: Nos. 253-14 and 255-14 both refund $300.00 for landscape drop-off tickets."""
    mt = MeasureTexts({"RES 253-14": "authorized to refund $300.00 to Angelo Azzinari, Angelo's Landscaping, 96 "
                                     "Stager Street", "RES 255-14": "authorized to refund $300.00 to Anthony Meola, A. "
                                                                   "Meola Landscaping, 308 Walnut Street"})
    assert mt.match_amount("refund $300 for drop-off tickets. I move the resolution.", set()) is None


def test_the_forms_own_amount_keeps_its_number_against_shared_boilerplate() -> None:
    """2014-10-07: 'Cancel Charges of $1,283.22 ... Settlement of $854.65' is form No. 236-14, whose words the scan
    garbled ('corrnnissioners', 'canc', 'con') while its amounts survived; No. 242-14, another water-billing
    settlement, shares more of the description's words."""
    garbled = ("BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY No. 236-14 WHERE AS, a discrep an cy has aris en wi th "
               "res pect to wat er con sump tion and bil ling at 167 Mountain view Aven ue account number 5089-0 "
               "NOW, THERE FORE, BE IT RESOL VED by the board of corrnnissioners treas urer is auth to canc wat er "
               "charg in the amou nt of $1,283.22 and the prop erty own er shall pay $839.65 plus $15.00 tax sale "
               "adver tise ment fee for a tot al of $854.65")
    clean = ("WHEREAS, a discrepancy has arisen with respect to water consumption and billing at 12 Other Avenue in "
             "Nutley; NOW, THEREFORE, BE IT RESOLVED that the Township treasurer is hereby authorized to cancel water "
             "charges in the amount of $2,000.00 and the township shall accept a total settlement of $900.00")
    mt = MeasureTexts({"RES 236-14": garbled, "RES 242-14": clean})
    agenda = [_res("RES 236-14", "Discrepancy of Water Consumption & Billing/167 Mountainview Avenue/Cancel Charges of "
                                 "$1,283.22/Township Shall Accept Total Settlement of $854.65")]
    assert misnumbered_agenda(agenda, mt) == frozenset()
    # the same form without its amounts would be taken for another resolution's
    mt_no_amounts = MeasureTexts({"RES 236-14": garbled.replace("$", "USD "), "RES 242-14": clean})
    assert misnumbered_agenda(agenda, mt_no_amounts) == {"RES 236-14"}


def test_a_form_the_scan_left_a_few_words_of_proves_nothing() -> None:
    """2011-12-06: form No. 251-11, the 2012 meeting schedule, kept only a few words in the scan."""
    mt = MeasureTexts({"RES 251-11": "2011 251 annual conded date introduced joanne cocchiola mauro tucci notice",
                       "?1": "please take notice the public meeting schedule of the board of commissioners for 2012 "
                             "is as follows at the municipal building commission chambers one kennedy drive"})
    assert misnumbered_agenda([_res("RES 251-11", "2012 Public Meeting Schedule")], mt) == frozenset()


# ---- lettered forms: 'No. 57A-14', 'No. 256A-14' ----

def test_lettered_form_numbers_are_read() -> None:
    packet = ("BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by: Commissioner Mauro G. "
              "Tucci Date: March 4, 2014 Seconded by: Commissioner Thomas J. Evans No. 57-14 WHEREAS, Charles "
              "DiGiacomo, a Laborer in the Department of Parks and Public Property, has requested a leave of absence "
              "without pay\n"
              "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by: Commissioner Mauro G. "
              "Tucci FOR Mayor Alphonse Petracco Date: March 4, 2014 Seconded by: Commissioner Thomas J. Evans No. "
              "57A-14 WHEREAS the Township of Nutley Zoning Board received $1,000.00 escrow deposit from Mr. Michael "
              "Russ, DMD, PC for property located at 111 Centre Street for professional services\n"
              "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by: Commissioner Joseph P. "
              "Scarpelli Date: October 21, 2014 Seconded by: Commissioner Steven Rogers No. 244A-l4 WHEREAS, "
              "Resolution 244-14 was adopted at the Board of Commissioners meeting held on October 7, 2014\n")
    parts = split_resolution_packet(packet, "14", keep_unnumbered=True)
    assert set(parts) == {"RES 57-14", "RES 57A-14", "RES 244A-14"}
    assert "Russ" in parts["RES 57A-14"] and "DiGiacomo" in parts["RES 57-14"]


def test_a_misnumbered_item_is_matched_under_the_number_of_its_form() -> None:
    """2014-10-21: the agenda printed No. 256-14 twice; the advertisement for bids is signed form No. 256A-14."""
    advert = ("BE IT RESOLVED by the Board of Commissioners of the Township of Nutley, County of Essex, State of New "
              "Jersey, that the Township Clerk is hereby authorized to advertise for sealed bids for 2014-2015 "
              "Acceptance of Recycling Vegetative Waste to include Leaf and Grass Clippings to be received on behalf "
              "of the Board of Commissioners, Commission Chambers, Township Hall, One Kennedy Drive")
    sanitation = ("WHEREAS, the TOWNSHIP advertised for bids on two occasions and received sealed bid proposals on two "
                  "occasions from Future Sanitation, Inc. on May 29, 2014 and then on September 10, 2014 for the "
                  "collection, removal and disposal of all Solid Waste, Bulk Waste and White Goods; and WHEREAS, the "
                  "Specifications required the contractor to post a performance bond")
    mt = MeasureTexts({"RES 256-14": sanitation, "RES 256A-14": advert})
    agenda = [_res("RES 256-14", "Authorize Advertisement of Sealed Bids/2014-2015 Acceptance of Recycling Vegetative "
                                 "Waste to Include Leaf and Grass Clippings/Wednesday, November 12, 2014 at 3:00P.M./ "
                                 "Commission Chambers, Nutley Township Hall, One Kennedy Drive, Nutley, NJ",
                   "SCARPELLI")]
    mis = misnumbered_agenda(agenda, mt)
    assert mis == {"RES 256-14"}
    reading = _rc(16, "COMMISSIONER SCARPELLI: BE IT RESOLVED that the township clerk is hereby authorized to "
                      "advertise for sealed bids for 2014-2015 acceptance of recycling vegetative waste to include leaf "
                      "and grass clippings to be received on behalf of the Board. I move the resolution. COMMISSIONER "
                      "ROGERS: Second.")
    got = identify_measures(reading, agenda, set(), dt.date(2014, 10, 21), measure_texts=mt, misnumbered=mis,
                            renumbered=renumbered_agenda(agenda, mt, mis))
    assert [(m.measure_id, m.how) for m in got] == [("RES 256A-14", "agenda_match")]


def test_an_item_line_whose_No_the_scan_garbled_starts_an_item() -> None:
    """2014-10-21 p.2: 'o. 254-14/...' -- the N was dropped; the item is not part of No. 253-14's description."""
    page = ("RESOLUTIONS (10)\nCommissioner Scarpelli (5):\n"
            "No. 253-14/Refund Payment for Purchase of Landscape Drop-Off Tickets/Angelo Azzinari, Angelo's\n"
            "Landscaping, 96 Stager Street, Nutley, NJ/$300.00\n"
            "o. 254-14/Refund Payment for Purchase of Landscape Drop-Off Tickets/Saverio Guagliardo,\n"
            "Saverio Maintenance LLC, 27 Spring Street, Nutley, NJ/$150.00\n"
            "No.. 255-14/Refund Payment for Purchase of Landscape Drop-Off Tickets/Anthony Meola\n")
    items = {a.measure_id: a.description for a in parse_agenda([PageText(page_number=2, text=page, ocr=False)])}
    assert set(items) == {"RES 253-14", "RES 254-14", "RES 255-14"}
    assert "Guagliardo" not in items["RES 253-14"] and "Guagliardo" in items["RES 254-14"]
    # a line that merely starts with 'o.' is no item
    assert len(parse_agenda([PageText(page_number=1, text="RESOLUTIONS (1)\nNo. 1-14/A\no. that is all", ocr=False)])) == 1


# ---- several numbers spoken ----

def test_a_combining_word_that_names_the_next_number_joins_them() -> None:
    """2016-03-01 p.12: the reading names 61-16 again after the motion to combine."""
    w = ("COMMISSIONER EVANS: The next resolution (inaudible)is 60-16 and I will combine it with 61-16. (inaudible). "
         "BE IT RESOLVED by the Board of Commissioners of the Township of Nutley that the Treasurer be and she is hereby "
         "authorized to refund overpayments of property charges in the -- for Block 940 -- 9104, Lot 6 for $8,771.65 "
         "and in Resolution 61- 16 for Block 900-1-C4092 for $12, total refund of $8,783.65. So move. COMMISSIONER "
         "TUCCI: Second.")
    agenda = [_res("RES 60-16", "Authorized to Refund Overpayments of the Property Tax Charges for 155 Harrison Street "
                                "/ 2016 Total Amount of $8,771.65"),
              _res("RES 61-16", "Authorized to Refund Overpayments of Property Tax Charges/ 421 Manchester Drive/ 2015 "
                                "Total Amount of $12.00")]
    got = identify_measures(_rc(11, w), agenda, set(), dt.date(2016, 3, 1))
    assert sorted(m.measure_id for m in got) == ["RES 60-16", "RES 61-16"]


def test_of_two_numbers_announced_the_one_whose_description_was_read_is_moved() -> None:
    """2015-06-02 p.14: 166-15 (Men's Health Week) is set aside; the reading and the signed form are 167-15's."""
    w = ("MAYOR PETRACCO: We will now move on to resolutions. Commissioner Rogers? COMMISSIONER ROGERS: Thank you, "
         "Mayor. I'm calling resolution number 166-15 this evening on to 167-15. I move to reappoint Annmarie "
         "Nicolette as certified deputy municipal registrar effective June 5th, 2015 through June 5th, 2018. So move. "
         "COMMISSIONER SCARPELLI: Second.")
    agenda = [_res("RES 166-15", "Recognize June 15 Through June 21, 2015 as Men's Health Week", "ROGERS"),
              _res("RES 167-15", "Reappoint Annmarie Nicolette as Certified Deputy Municipal Registrar/Effective June 5, "
                                 "2015 through June 5, 2018", "ROGERS")]
    got = identify_measures(_rc(13, w), agenda, set(), dt.date(2015, 6, 2))
    assert [m.measure_id for m in got] == ["RES 167-15"]


def test_numbers_put_off_or_tabled_are_not_moved() -> None:
    """2025-12-02 p.44: 'We're going to table Resolution Number 346-25 to the next meeting. And tonight we will move
    forward on Resolution Number 345-25'."""
    w = ("DEPUTY MAYOR EVANS: We're going to table Resolution Number 346-25 to the next meeting. And tonight we will "
         "move forward on Resolution Number 345-25, which I'll read")
    assert _spoken_resolutions(w, "25") == ["RES 345-25"]


# ---- hearings ----

def test_an_ordinance_named_by_its_place_in_the_list_is_the_hearing_closed() -> None:
    """2020-12-01 p.18: a resident's question about Resolutions 286 and 287-20 earlier in the window is not the
    motion; the hearing on the first ordinance up for adoption, 3461, is."""
    w = ("MR. MOORE: Rory Moore, 462 Chestnut Street. Mayor Tucci, I believe there's resolutions at 286 and 287-20. "
         "I believe that's on the agenda for this evening. MAYOR TUCCI: This is the Ciccolini property. ... MAYOR "
         "TUCCI: Thank you, Commissioner. I see we have no ordinances this evening for introduction, but we do have "
         "three on second reading. First ordinance, 3461, sponsored by Commissioner Kelly. I will open up the public "
         "hearing for comment. MR. MOORE: This is on the nurse. What is the actual salary? COMMISSIONER KELLY: The "
         "salary will be raised to $70,000 per year. MAYOR TUCCI: No one else? I'll entertain a motion to close the "
         "public hearing. COMMISSIONER KELLY: Motion to close the public hearing. COMMISSIONER PETRACCO: Second.")
    agenda = [AgendaItem("ORD 3461", "ordinance_adopt", "KELLY", "AN ORDINANCE TO AMEND THE SALARIES OF CERTAIN "
                                                                 "OFFICERS AND EMPLOYEES ... PUBLIC HEALTH NURSE", 2),
              AgendaItem("ORD 3462", "ordinance_adopt", "EVANS", "AN ORDINANCE AMENDING CHAPTER 228", 2),
              _res("RES 286-20", "A resolution declaring Block 3100 Lots 28, 29, 30 and 37 a non-condemnation area in "
                                 "need of redevelopment"),
              _res("RES 287-20", "A resolution declaring Block 3100, Lots 21, 23 and 24 an area in need of rehabilitation")]
    got = identify_measures(_rc(5, w), agenda, set(), dt.date(2020, 12, 1))
    assert [m.measure_id for m in got] == ["HEARING ORD 3461"]


def test_the_budget_hearing_has_its_own_label() -> None:
    """2011-06-07 p.24."""
    w = ("MAYOR COCCHIOLA: Is there anyone else that would like to speak to the board this evening in respect to the "
         "2011 budget? COMMISSIONER EVANS: Move the close the public hearing. UNIDENTIFIED COMMISSIONER: Second.")
    got = identify_measures(_rc(11, w), [], set(), dt.date(2011, 6, 7))
    assert [m.measure_id for m in got] == ["BUDGET HEARING"]


def test_an_ordinance_number_pulled_from_the_evening_is_not_the_one_introduced() -> None:
    """2015-11-05 p.6: 'pulling ordinance number 327 -- I'm sorry, 3327'; the salary ordinance introduced next is
    one of two with the same title (3329, 3330), so the vote stays unidentified rather than take 3327."""
    w = ("MAYOR PETRACCO: We're going to be pulling ordinance number 327 -- I'm sorry, 3327 this evening. "
         "COMMISSIONER SCARPELLI: Yes, this is an ordinance introduction, an ordinance to fix the salaries of certain "
         "officers and employees of the Township of Nutley, County of Essex, State of New Jersey, effective January "
         "1st, 2016. I move that the ordinance be passed to a second reading advertised in The Nutley Sun, together "
         "with the notice required by law and that further consideration of said ordinance, final passage by the Board "
         "of Commissioners to be at a second reading on December 1st, 2015. Move the ordinance. COMMISSIONER ROGERS: "
         "Second.")
    title = ('"AN ORDINANCE TO FIX THE SALARIES OF CERTAIN OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF '
             'ESSEX, STATE OF NEW JERSEY, EFFECTIVE JANUARY 1, 2016."')
    agenda = [AgendaItem("ORD 3327", "ordinance_adopt", "PETRACCO", "AN ORDINANCE ADOPTING THE HOFFMANN-LA ROCHE "
                                                                    "REDEVELOPMENT PLAN", 2),
              AgendaItem("ORD 3329", "ordinance_intro", "SCARPELLI", title, 2),
              AgendaItem("ORD 3330", "ordinance_intro", "SCARPELLI", title, 2)]
    got = identify_measures(_rc(5, w), agenda, set(), dt.date(2015, 11, 5))
    assert all(m.measure_id != "ORD 3327" for m in got)


# ---- a number guessed aloud, closed-session motions, ordinals ----

FORM_318_25 = ("BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by: Deputy Mayor Thomas J. "
               "Evans Date: November 17, 2025 No. 318-25 WHEREAS, the Township of Nutley (the \"Township\") has a need "
               "to retain the professional services of Ricci Planning (\"Ricci\"), to provide professional planning and "
               "affordable housing consulting services, including but not limited to the preparation of an updated "
               "Housing Element and Fair Share Plan and Spending Plan (the \"Services\"); and WHEREAS, this contract is "
               "awarded without competitive bidding as a \"Professional Service\" in accordance with N.J.S.A. "
               "19:44A-20.4 or 20.5 of the Local Public Contracts Law because the contract is for professional "
               "services; and WHEREAS, funds are available from Account T-26-909-902 have been certified by the Chief "
               "Financial Officer, said certification being attached to this resolution and/or will be reimbursed by "
               "escrow accounts set up by the redeveloper of the subject property; and WHEREAS, Ricci has submitted a "
               "proposal for the Services and, in accordance with the proposal will perform the Services at an hourly "
               "rate and with the cost not to exceed $5,000.00")
FORM_319_25 = ("BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by: Deputy Mayor Thomas J. "
               "Evans Date: November 17, 2025 No. 319-25 WHEREAS, the Township of Nutley has the need to acquire the "
               "services of an independent professional planning expert to assist the Township with the preparation of "
               "Zoning Ordinance revisions into formal regulatory Zoning Ordinances to be retained on a Non-Fair and "
               "Open basis pursuant to the provisions of N.J.S.A. 40A:11-5; and WHEREAS, Paul Ricci, AICP, P.P., of "
               "Ricci Planning, 177 Monmouth Avenue, possesses the requisite education, experience and licensure to "
               "provide the services at a cost of $135.00 per hour, not to exceed $5,000.00; and WHEREAS, funds will be "
               "available from Account # 6-01-219-205 and will be certified by the Chief Financial Officer, said "
               "certification being subject to the adoption of the 2026 Municipal Budget")


def test_a_number_guessed_aloud_gives_way_to_the_text_then_read() -> None:
    """2025-11-17 p.37-38: the Clerk guesses '319-25' is the one missed; Commissioner Tucci says '318'; the Deputy
    Mayor then reads No. 318-25's text (Housing Element, Account T-26-909-902), not No. 319-25's."""
    w = ("COMMISSIONER SCARPELLI: Did we miss one? MADAM CLERK: I think, 319-25. DEPUTY MAYOR EVANS: Did I miss one? "
         "COMMISSIONER SCARPELLI: I think -- I got 318, but -- MADAM CLERK: Which one? COMMISSIONER TUCCI: 318. DEPUTY "
         "MAYOR EVANS: I did 39 -- I read that one. COMMISSIONER SCARPELLI: I think it's 318. DEPUTY MAYOR EVANS: All "
         "right. Last one. Whereas, the Township of Nutley has a need to retain the professional services of Ricci "
         "Planning to provide professional planning and affordable housing consultation services, including but not "
         "limited to the preparation of an updated Housing Element and Fair Share Plan and Spending Plan. Whereas, this "
         "contract is awarded without competitive bidding as a Professional Service in accordance with NJSA 19:44A-20.4 "
         "or 20.5 of the Local Public Contracts Law because the contract is for professional services. Whereas, funds "
         "are available from Account T-26-909-902, have been certified by the Chief Financial Officer, said "
         "certification being attached to this resolution, and/or will be reimbursed by escrow accounts set up by the "
         "redeveloper of the subject property. Whereas, Ricci has submitted a proposal for services, in accordance with "
         "the proposal, will perform services at an hourly rate and cost not to exceed $5,000. So move. COMMISSIONER "
         "TUCCI: Second.")
    agenda = [_res("RES 318-25", "Award a Professional Services contract to Ricci Planning / Professional planning and "
                                 "affordable housing consulting services / Not to exceed $5,000.00"),
              _res("RES 319-25", "Award a Professional Services contract to Ricci Planning / Professional planning "
                                 "expert to assist with the preparation of Zoning Ordinance revisions / Not to exceed "
                                 "$5,000.00")]
    mt = MeasureTexts({"RES 318-25": FORM_318_25, "RES 319-25": FORM_319_25})
    got = identify_measures(_rc(27, w), agenda, set(), dt.date(2025, 11, 17), measure_texts=mt)
    assert [(m.measure_id, m.how) for m in got] == [("RES 318-25", "text_match")]
    # ... so the number said there does not claim No. 319-25, whose own text was read at the vote on p.25
    assert _said_not_read(w, {"RES 319-25"}, mt) == {"RES 319-25"}
    p25 = ("Whereas, the Township of Nutley has the need to acquire the services of an independent professional planning "
           "expert to assist the Township with the preparation of zoning ordinance revisions into formal regulatory "
           "zoning ordinances to be retained on a non-fair and open basis, pursuant to the provisions of NJSA 40A:11-5. "
           "And whereas, Paul Ricci, Ricci Planning in 177 Monmouth Avenue, Atlantic Heights, New Jersey, possesses the "
           "requisite education, experience, and licensure to provide the services at a cost of $135 an hour, not to "
           "exceed $5,000. Whereas, the anticipated term of the contract is January 1, 2026, through December 31, 2026. "
           "Whereas, funds will be available from Account 6-01-219-205 and will be certified by the Chief Financial "
           "Officer, said certification being subject to the adoption of the 2026 Municipal Budget. So move. "
           "COMMISSIONER TUCCI: Second.")
    got = identify_measures(_rc(19, p25), agenda, set(), dt.date(2025, 11, 17), measure_texts=mt,
                            spoken_elsewhere=set())
    assert [m.measure_id for m in got] == ["RES 319-25"]


def test_a_short_executive_session_is_a_closed_session() -> None:
    """2025-12-02 p.40."""
    w = ("DEPUTY MAYOR EVANS: We have a need for -- to go into a short executive to discuss two resolutions before we "
         "vote on them. MR. BRUNO: Yeah, Deputy Mayor, we're going to need to discuss contract negotiations. MADAM "
         "CLERK: I need a motion, please. COMMISSIONER EVANS: Move it. COMMISSIONER TUCCI: Second.")
    got = identify_measures(_rc(27, w), [_res("RES 345-25", "Award contract")], set(), dt.date(2025, 12, 2))
    assert [m.measure_id for m in got] == ["EXEC SESSION"]


def test_an_amount_said_before_a_closed_session_motion_names_no_resolution() -> None:
    """2020-06-04 p.5: the Mayor lists the evening's resolutions ('for a total of $60,500') and then asks for a brief
    executive session; the motion is the closed session's, not No. 117-20's."""
    w = ("MAYOR TUCCI: Commissioner Petracco's resolution. He has a contract extension award to turn out uniforms for "
         "police, dispatchers, and crossing guard uniforms and equipment through December 31st, 2020, for a total of "
         "$60,500. It's my understanding this evening that before we get to our regular business as listed on the "
         "agenda that we need a brief executive session for reasons of personnel and potential litigation? "
         "COMMISSIONER EVANS: Move it. COMMISSIONER PETRACCO: Second.")
    mt = MeasureTexts({"RES 117-20": "No. 117-20 Contract extension award to Turnout Uniforms, Inc. for Police, "
                                     "Dispatchers and Crossing Guard Uniforms and Equipment, Total: $60,500"})
    agenda = [_res("RES 117-20", "Contract extension award to Turnout Uniforms, Inc. for Police, Dispatchers and "
                                 "Crossing Guard Uniforms and Equipment / Through December 31, 2020 / Total: $60,500",
                   "PETRACCO")]
    assert mt.match_amount(w, set()) is None     # the Mayor's report is not a reading of No. 117-20
    got = identify_measures(_rc(2, w), agenda, set(), dt.date(2020, 6, 4), measure_texts=mt)
    assert [m.measure_id for m in got] == ["EXEC SESSION"]
    # and were it read, the closed-session motion still is not the resolution's
    read = w.replace("MAYOR TUCCI: Commissioner Petracco's resolution.", "MAYOR TUCCI: Whereas, a")
    assert mt.match_amount(read, set()) == "RES 117-20"
    got = identify_measures(_rc(2, read), agenda, set(), dt.date(2020, 6, 4), measure_texts=mt)
    assert [m.measure_id for m in got] == ["EXEC SESSION"]


def test_only_the_turn_that_reads_and_moves_a_resolution_is_searched_for_its_amount() -> None:
    """2018-01-16 p.6: the Mayor's list of the evening's items ('a change order ... a decreased amount of
    $3,491.66') and then 'So moved.' for the closed session; 2025-10-07 p.44: No. 265-25 read in full, its
    '$19,750' well before the end of the reading."""
    mt = MeasureTexts({"RES 19-18": "No. 19-18 Change Order No. 1 Stanziale Construction Hancox decrease $3,491.66",
                       "RES 265-25": "No. 265-25 Dassa-Haines Architectural Group, LLC ... not to exceed $19,750.00"})
    report = ("MAYOR SCARPELLI: Then I have some resolutions. We have a change order from Stanziale Construction for "
              "Hancox. It's a decreased amount of $3,491.66. That's all I have. MAYOR SCARPELLI: So we need a motion to "
              "go into executive to discuss litigation and -- COMMISSIONER TUCCI: So moved. COMMISSIONER ROGERS: Second.")
    assert mt.match_amount(report, set()) is None
    reading = ("DEPUTY MAYOR EVANS: Whereas, Dassa Haines Architectural Group LLC, 74 East Passaic Ave in Nutley has "
               "submitted a proposal indicating that they will provide such services for a sum not to exceed $19,750; "
               + "and Whereas, the contract will prohibit them from making any reportable contributions; " * 8
               + "Be it further resolved that notice of this action shall be printed once in the Nutley Sun. So moved. "
               "COMMISSIONER TUCCI: Second.")
    assert len(reading) - reading.index("$19,750") > 600
    assert mt.match_amount(reading, set()) == "RES 265-25"


def test_the_next_ordinance_named_by_number_is_the_hearing_closed() -> None:
    """2015-10-06 p.94."""
    w = ("COMMISSIONER EVANS: Now, the next ordinance, 3322, relates to funding for capital budgeting and improvement "
         "for our water utility, specifically for relining of sewer lines as most significant appropriation contained "
         "in here. MAYOR PETRACCO: Is there anyone here this evening that would like to comment on this ordinance? "
         "Seeing no one, -- COMMISSIONER EVANS: Move to close the public hearing. COMMISSIONER TUCCI: Second.")
    agenda = [AgendaItem(f"ORD {n}", "ordinance_adopt", "EVANS", f"BOND ORDINANCE {n}", 2)
              for n in (3319, 3320, 3321, 3322, 3323)]
    got = identify_measures(_rc(16, w), agenda, set(), dt.date(2015, 10, 6))
    assert [m.measure_id for m in got] == ["HEARING ORD 3322"]


# ---- amounts read in the motion, and several resolutions moved together ----

def test_an_amount_read_without_cents_is_the_agendas_amount_with_cents() -> None:
    """2025-02-04 p.22: 'We have no ordinances on for a second reading. So moving to resolutions ... Be resolved by
    the Board ... from Unemployment Compensation O/E $214,000 to Economic Redevelopment O/E $214,000. So move.' is
    Resolution 44-25, '2024 Budget Transfer ... Total: $214,000.00'."""
    w = ("MAYOR KELLY: And we are going to table Ordinance Number 3577 this evening. We have no ordinances on for a "
         "second reading. So moving to resolutions, Commissioner Evans.\nCOMMISSIONER EVANS: Thank you. Be resolved by "
         "the Board of Commissioners of the Township of Nutley, County of Essex, New Jersey that in accordance with the "
         "provisions of R.S.40A:4-58, following transfers of appropriations in the '24 Budget, being in the same are "
         "hereby authorized and approved from Unemployment Compensation O/E $214,000 to Economic Redevelopment O/E "
         "$214,000. So move.\nCOMMISSIONER PETRACCO: Second.")
    assert _motion_object(w) == "resolution"
    agenda = [_res("RES 34-25", "Refund overpayment of tax charges / Total: $5,019.35"),
              _res("RES 44-25", "2024 Budget Transfer / Department of Revenue & Finance / Total: $214,000.00")]
    got = identify_measures(_rc(8, w), agenda, set(), dt.date(2025, 2, 4))
    assert [(m.measure_id, m.how) for m in got] == [("RES 44-25", "agenda_match")]


def test_an_amount_said_outside_the_motion_does_not_score_without_cents() -> None:
    """2021-05-18 p.13: the grant's '$500,000' came up in discussion before 'Move to close the public hearing.'"""
    item = _res("RES 124-21", "NJDEP Urban Parks Initiative enabling grant funding resolution in the amount of "
                              "$500,000.00 for Nutley Glotzbach Park Softball Field Improvement Project")
    talk = "The grant is $500,000 for the softball field."
    plain = _agenda_scores(_tokens(talk), "", [item])[0][0]
    read = _agenda_scores(_tokens(talk), "", [item], motion_amounts=frozenset(_amounts(talk)))[0][0]
    assert round(read - plain, 2) == 0.3


def test_a_consolidated_reading_is_a_vote_on_each_resolution_it_reads() -> None:
    """2012-03-20 p.18: 'motion will be to consolidate and approve those three', then the three amounts read."""
    w = ("COMMISSIONER EVANS: Just a real quick -- I'm looking at my first three resolutions, overpayment for property "
         "taxes, overpayment for veteran, overpayment for seniors.\nMAYOR TUCCI: Yeah, you can consolidate those. We'll "
         "just make it, motion will be to consolidate and approve those three.\nCOMMISSIONER EVANS: May it be resolved "
         "by the Board of Commissioners and the Township of Nutley, in the County of Essex, State of New Jersey that the "
         "treasurer, being she is hereby authorized to refund overpayment of property taxes in the amount of $2,253.97, "
         "veterans refund property tax deduction for 2011, $500 and senior citizen property tax deduction for 2011 in "
         "the amount of $750, so move.\nCOMMISSIONER PETRACCO: Second.")
    agenda = [_res("RES 69-12", "Authorize Refund/Overpayment Property Taxes/Block 4903, Lot 8/$2,253.97"),
              _res("RES 70-12", "Award Contract/Tree Removal/$2,900.00", "TUCCI"),
              _res("RES 75-12", "Authorize Refund Veterans Property Tax Deductions/Various Properties/$500.00"),
              _res("RES 76-12", "Authorize Refund/Senior Citizen Property Tax Deductions/Various Properties/$750.00")]
    got = identify_measures(_rc(7, w), agenda, set(), dt.date(2012, 3, 20))
    assert [m.measure_id for m in got] == ["RES 69-12", "RES 75-12", "RES 76-12"]
    # without the Board saying it is taking them together, the same amounts name no single resolution
    alone = w.replace("consolidate those", "do that").replace("consolidate and approve those three", "approve them")
    assert len(identify_measures(_rc(7, alone), agenda, set(), dt.date(2012, 3, 20))) == 1


def test_a_motion_to_rescind_is_not_a_vote_for_the_rescinded_resolution() -> None:
    """2016-12-29 p.6: Commissioner Evans moved to rescind No. 357-16 with no resolution of its own; the roll call is
    the rescinding, not an adoption of No. 357-16. A numbered resolution that rescinds another keeps its own number."""
    from boc_votes import MeasureMatch, _rescind_motion
    w = ("COMMISSIONER EVANS: Yes. Thank you. The first thing I'd like to do is rescind Resolution No. 357-16 which "
         "is to cancel by previous Resolution for all Section 20 expenses. So, by this statement, 357-16 is hereby "
         "rescinded in its entirety. So moved. COMMISSIONER ROGERS: Second.")
    unid = [MeasureMatch("UNIDENTIFIED 2016-12-29#3", "x", "", "unidentified")]
    got = _rescind_motion(w, unid)
    assert [m.measure_id for m in got] == ["RESCIND RES 357-16"] and got[0].how == "procedural"
    assert [m.measure_id for m in _rescind_motion(w, [MeasureMatch("RES 357-16", "x", "adoption", "spoken")])] == [
        "RESCIND RES 357-16"]
    w2 = ("COMMISSIONER ROGERS: Resolution 315-16, rescind resolution number 289-16, the petty cash account that's "
          "listed. So moved. COMMISSIONER PETRACCO: Second.")
    keep = [MeasureMatch("RES 315-16", "x", "adoption", "agenda_match")]
    assert _rescind_motion(w2, keep) == keep
    assert _rescind_motion(w2, unid) == unid


def test_an_answer_corrected_in_the_same_breath_is_the_last_answer() -> None:
    """2020-12-01 p.23: Tucci's 'Aye. Oh, I'm sorry. I abstain.' on Resolution 290-20 is an abstention (as the signed
    form records), not an aye with part of the measure excepted; a recusal from one item stays a partial one."""
    from boc_models import VoteValue
    from boc_votes import classify_response, same_turn_correction
    assert classify_response("Aye. Oh, I'm sorry. I abstain.") == VoteValue.ABSTAIN
    assert same_turn_correction("Yes. Sorry, no.") == VoteValue.NAY
    assert same_turn_correction("Aye.") is None and same_turn_correction("Aye. Sorry, aye.") is None
    said = ("Aye . Commissioner -- I'm sorry. Oh, my God, (indiscernible)e. I have to recuse myself from the holiday "
            "schedule . Retract that --")
    assert same_turn_correction(said) is None and classify_response(said) == VoteValue.AYE
    assert same_turn_correction("No, I'm sorry -- aye.") is None and classify_response("No, I'm sorry -- aye.") is None


# ---- reorganizations and budget nights: what the motion's own words say was moved ----

REORG_2020 = [_res("RES 90-20", "RESOLUTION: APPOINTMENT OF THE MAYOR OF THE TOWNSHIP OF NUTLEY", "SCARPELLI"),
              _res("RES 100-20", "Department of Parks and Public Property / Commissioner Mauro G. Tucci", "SCARPELLI"),
              _res("RES 101-20", "Office of the Mayor / Mayor Mauro G. Tucci", "SCARPELLI")]


def test_the_mayors_appointment_is_the_appointment_item_not_the_office_of_the_mayor_2020() -> None:
    """2020-05-19 p.8: '... that Mauro G. Tucci be appointed as Mayor ...' is Resolution 90-20, the agenda's
    'APPOINTMENT OF THE MAYOR' (its bullet glyph had hidden it), not 'Office of the Mayor / Mayor Mauro G. Tucci'
    (101-20), whose only words besides the Mayor's name are 'Office'; 101-20 was read by number at p.28."""
    reading = _rc(2, "COMMISSIONER SCARPELLI: It is my honor to read this resolution. Be it resolved by the Board of "
                     "Commissioners of the Township of Nutley, County of Essex, State of New Jersey, that Mauro G. "
                     "Tucci be appointed as Mayor of the Township of Nutley serving for two out of the four-year "
                     "term, from May 19th, 2020, to May 17th, 2022. I proudly move this resolution. COMMISSIONER "
                     "EVANS: Second.")
    assert [m.measure_id for m in identify_measures(reading, REORG_2020, set(), dt.date(2020, 5, 19))] == ["RES 90-20"]
    walsh = _rc(13, "MADAM CLERK: Resolution 101-20, introduction by Commissioner Scarpelli? COMMISSIONER SCARPELLI: "
                    "Whereas, the so-called Commission Government Act, or as it's sometimes known as the Walsh Act ... "
                    "So moved. COMMISSIONER EVANS: Second.")
    assert [m.measure_id for m in identify_measures(walsh, REORG_2020, {"RES 90-20"}, dt.date(2020, 5, 19))] == [
        "RES 101-20"]
    scored = _agenda_scores(_tokens("the office of the Mayor, Mauro Tucci"), "", REORG_2020)
    assert next(s for s, a in scored if a.measure_id == "RES 101-20") <= 0.5    # one word is weak evidence


BUDGET_2020 = [_res("RES 202-20", "to Amend the 2020 Introduced Municipal Budget for Transitional State Aid"),
               _res("RES 203-20", "to Adopt the 2020 Municipal Budget as amended (Resolution No. 84-20 introduced "
                                  "May 5, 2020 & Public Hearing June 4, 2020)", ""),
               _res("RES 204-20", "Authorize the Transfer of Funds / 2020 Budget Appropriation Reserves")]


def test_the_budget_step_moved_names_the_budget_resolution_2020() -> None:
    """2020-09-15: the amendment (p.21) and the adoption (p.23) share the budget's words; what the motion says was
    moved -- amending or adopting -- tells them apart. A motion to close the hearing between them is neither."""
    # (the minutes' own words, 2020-09-15 p.13 and p.15)
    close = _rc(7, "COMMISSIONER EVANS: ... it hasn't affected our operating budgets for the year. ... So with that, I "
                   "move for the public hearing. MAYOR TUCCI: Okay. Does anyone -- would anyone like to be heard on the "
                   "budget amendment only? THE CLERK: There's no one on. MAYOR TUCCI: There's no one? COMMISSIONER "
                   "EVANS: Move to close the public hearing. COMMISSIONER KELLY: Second.")
    amend = _rc(8, "COMMISSIONER EVANS: Move to adopt the budget amendment. COMMISSIONER PETRACCO: Second.")
    adopt = _rc(9, "COMMISSIONER EVANS: ... we are moving to adopt the budget tonight. So be it resolved by the Board "
                   "of Commissioners of the Township of Nutley in the County of Essex that the budget herein before "
                   "set forth is hereby adopted and shall constitute an appropriation for the purposes stated of the "
                   "sums therein ... So move. COMMISSIONER PETRACCO: Second.")
    day = dt.date(2020, 9, 15)
    assert [m.measure_id for m in identify_measures(amend, BUDGET_2020, set(), day)] == ["RES 202-20"]
    assert [m.measure_id for m in identify_measures(adopt, BUDGET_2020, {"RES 202-20"}, day)] == ["RES 203-20"]
    assert not identify_measures(close, BUDGET_2020, set(), day)[0].measure_id.startswith("RES 20")


def test_bulleted_and_end_labelled_budget_resolutions_are_agenda_items_2024_2025() -> None:
    """2024-06-18 p.3 and 2025-06-17 p.3 print the budget's resolutions behind a symbol-font bullet (U+F076, which
    starts 1,521 agenda lines) and wrap them over lines that end in 'THE 2024'; the capital budget's amendment is
    no step of the municipal budget."""
    pages = [PageText(page_number=3, text=(
        "2024 MUNICIPAL BUDGET\nCOMMISSIONER THOMAS J. EVANS\n\uf076 RESOLUTION NO. 161-24/ AUTHORIZE THE MUNICIPAL "
        "BUDGET TO BE\nREAD BY TITLE ONLY\n\uf076 2024 MUNICIPAL BUDGET PUBLIC HEARING\n\uf076 RESOLUTION NO. 168-24/ "
        "AUTHORIZE AN AMENDMENT TO THE 2024\nINTRODUCED MUNICIPAL BUDGET (PUBLIC HEARING ON THE\nAMENDMENT AND BUDGET "
        "ADOPTION SCHEDULED FOR WEDNESDAY,\nJUNE 26, 2024 AT 9:30 AM)\n\uf076 2024 MUNICIPAL BUDGET PRESENTATION\n"
        "RESOLUTIONS: (12)\nCommissioner Thomas J. Evans: (4)\nNo. 165-24/ Establishment of a Claimant Certification "
        "policy for invoice payments\n"), ocr=False)]
    got = {a.measure_id: a.description for a in parse_agenda(pages)}
    assert got["RES 161-24"] == "AUTHORIZE THE MUNICIPAL BUDGET TO BE READ BY TITLE ONLY"
    assert got["RES 168-24"].startswith("AUTHORIZE AN AMENDMENT TO THE 2024 INTRODUCED MUNICIPAL BUDGET (PUBLIC")
    assert got["RES 165-24"].startswith("Establishment of a Claimant Certification")
    from boc_votes import _budget_item_step
    assert _budget_item_step("2025 Capital Budget Amendment") == ""
    assert _budget_item_step("Final Adoption of the 2025 Municipal Budget as amended") == "adoption"
