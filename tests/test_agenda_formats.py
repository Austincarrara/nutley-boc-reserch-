"""The agenda reader on the layouts the Township used from 2008 to 2019, with lines copied from the agendas."""
from __future__ import annotations

from boc_models import PageText
from boc_votes import parse_agenda


def _items(*pages: str) -> dict[str, tuple[str, str, str]]:
    out = parse_agenda([PageText(page_number=i + 1, text=t, ocr=False) for i, t in enumerate(pages)])
    return {a.measure_id: (a.item_type, a.sponsor, a.description) for a in out}


def test_sponsor_first_ordinances_and_public_hearings_2008() -> None:
    """2008-02-19: the sponsor before the number, a page header inside the list, and the ordinances up for adoption
    under 'PUBLIC HEARINGS: (1)'."""
    got = _items(
        "BILLS:\nPage 2/Agenda February 19, 2008\nORDINANCE INTRODUCTIONS: (2)\n"
        "COMMISSIONER THOMAS J. EVANS/ORDINANCE NO. 3055\n"
        '"BOND ORDINANCE AMENDING BOND ORDINANCE #2869 PROVIDING\n'
        "FORWATER DISTRIBUTION SYSTEM IMPROVEMENTS IN THE TOWNSHIP\n"
        'OF NUTLEY, IN THE COUNTY OF ESSEX, NEW JERSEY." (Public Hearing March 18,\n2008)\n'
        "Commissioner Orechio/Ordinance No. 3054\n"
        '"AN ORDINANCE TO AMEND CHAPTER 240 OF THE CODE OF THE\n'
        'TOWNSHIP OF NUTLEY, SECTION 240-44 ENTITLED POLITICAL SIGNS."\n(Public Hearing March 18, 2008)\n'
        "PUBLIC HEARINGS: (1)\nAll Advertised in the Nutley Sun issue of Thursday January 24, 2008\n"
        "COMMISSIONER THOMAS J. EVANS/ORDINANCE NO. 3053\n"
        '"ORDINANCE PROVIDING FOR RECONSTRUCTION OF THE ROADWAY ON PASSAIC\n'
        "AVENUE (SECTION 3), IN THE TOWNSHIP OF NUTLEY\"\nRESOLUTIONS: (1)\nCommissioner Evans (1)\n"
        "No. 41-08/Authorize Refund Overpayment of Taxes/Various Properties\n")
    assert got["ORD 3055"][:2] == ("ordinance_intro", "EVANS")
    assert got["ORD 3054"][:2] == ("ordinance_intro", "ORECHIO")
    assert "POLITICAL SIGNS" in got["ORD 3054"][2]
    assert got["ORD 3053"][:2] == ("ordinance_adopt", "EVANS")
    assert "Advertised" not in got["ORD 3053"][2] and "Agenda" not in got["ORD 3055"][2]
    assert got["RES 41-08"][:2] == ("resolution", "EVANS")


def test_ordinance_headings_without_a_colon_and_a_budget_hearing_among_them_2011() -> None:
    """2011-06-07: 'ORDINANCE INTRODUCTIONS (4)' with no colon, a bond ordinance, and the budget's hearing printed
    after the last ordinance up for adoption, which is not part of that ordinance's title but a resolution of its
    own."""
    got = _items(
        "BILLS:\nORDINANCE INTRODUCTIONS (4)\nCommissioner Evans/Bond Ordinance No. 3171\n"
        '"BOND ORDINANCE PROVIDING FOR DONNA COURT ACQUISITION AND REMEDIATION\n'
        'AND AUTHORIZING $190,000 BONDS OR NOTES OF THE TOWNSHIP FOR FINANCING PART OF THE COST THEREOF."\n'
        "(Public Hearing July 5, 2011)\n"
        "ORDINANCE PUBLIC HEARINGS (2)\nCommissioner Evans/Ordinance No. 3166\n"
        '"AN ORDINANCE TO EXCEED THE MUNICIPAL BUDGET APPROPRIATION LIMITS AND TO\nESTABLISH A CAP BANK"\n'
        'Budget Resolution No. 138-11\nPUBLIC HEARING "2011Municipal Budget"\n'
        "RESOLUTIONS: (14)\nCommissioner Scarpelli (2)\n"
        'No. 125-11/Award Contract/"2010 Reconstruction of Various Street"/A.J.M. Contractors, Inc.\n')
    assert got["ORD 3171"][:2] == ("ordinance_intro", "EVANS")
    assert "$190,000 BONDS" in got["ORD 3171"][2]
    assert got["ORD 3166"][:2] == ("ordinance_adopt", "EVANS")
    assert got["ORD 3166"][2].endswith('CAP BANK"')
    assert got["RES 138-11"] == ("resolution", "", 'PUBLIC HEARING "2011Municipal Budget"')
    assert got["RES 125-11"][:2] == ("resolution", "SCARPELLI")


def test_resolutions_printed_with_their_label_outside_the_resolutions_list() -> None:
    """Budget resolutions under the hearings and a reorganization's resolutions, each printed as 'Resolution No.',
    with the sponsor first, or with the number ending the line (2020-05-19, 2021-08-17, 2022-05-03, 2023-06-20,
    2025-04-01, 2026-08-04 layouts)."""
    got = _items(
        "RESOLUTIONS:\nAppointments of Newly Elected Members of the Governing Body\n"
        "Resolution No. 91-20 / John V. Kelly, III / Introduction by Commissioner Evans\n"
        "Resolution No. 92-20 / Thomas J. Evans / Introduction by Commissioner Kelly\n"
        "Department Assignments\nDepartment of Public Affairs / Commissioner John V. Kelly, III\n"
        "Resolution No. 96-20 / Introduction by Commissioner Evans\n"
        "ORDINANCE(S) ON SECOND READING AND PUBLIC HEARING(S): (2)\n"
        "COMMISSIONER THOMAS J. EVANS / MUNICIPAL BUDGET\n(INTRODUCED ON APRIL 4, 2023)\n"
        "Resolution No. 127-23 to adopt amendment to the 2023 Introduced Municipal\n"
        "Budget (Introduced June 6, 2023)\n"
        "\u2756 Public Hearing on the amended 2023 Municipal Budget\n"
        "Resolution No. 141-23 Final Adoption of the 2023 Municipal Budget as amended\n"
        "\u2756 Public Hearing and Adoption for the Amendment to 2021 Municipal Budget,\nResolution No. 186-21\n"
        "\u2756 Final Adoption of the 2021 Municipal Budget, Resolution No. 204-21\n"
        "2025 MUNICIPAL BUDGET INTRODUCTION\nRESOLUTION NO. 95-25 / COMMISSIONER THOMAS J. EVANS\n"
        "COMMISSIONER THOMAS J. EVANS / RESOLUTION NO 100-22\n2022 MUNICIPAL BUDGET PUBLIC HEARING (INTRODUCED APRIL 5, 2022)\n"
        "RESOLUTIONS: (5)\nMayor John V. Kelly, III: (5)\n"
        "No. 188-26 / Resolution of the Township of Nutley acknowledging the assignment of\n"
        "certain rights and obligations relating to municipal consent previously granted to\n"
        "telecommunications providers and confirming that all terms and conditions of\n"
        "Resolution No. 286-12 remain in full force and effect\n")
    assert got["RES 91-20"] == ("resolution", "EVANS",
                                "Appointments of Newly Elected Members of the Governing Body / John V. Kelly, III")
    assert got["RES 92-20"] == ("resolution", "KELLY",
                                "Appointments of Newly Elected Members of the Governing Body / Thomas J. Evans")
    assert got["RES 96-20"] == ("resolution", "EVANS", "Department of Public Affairs / Commissioner John V. Kelly, III")
    assert got["RES 127-23"] == ("resolution", "EVANS",
                                 "to adopt amendment to the 2023 Introduced Municipal Budget (Introduced June 6, 2023)")
    assert got["RES 141-23"][2] == "Final Adoption of the 2023 Municipal Budget as amended"
    assert got["RES 186-21"][2] == "Public Hearing and Adoption for the Amendment to 2021 Municipal Budget"
    assert got["RES 204-21"][2] == "Final Adoption of the 2021 Municipal Budget"
    assert got["RES 95-25"] == ("resolution", "EVANS", "2025 MUNICIPAL BUDGET INTRODUCTION")
    assert got["RES 100-22"] == ("resolution", "EVANS", "2022 MUNICIPAL BUDGET PUBLIC HEARING (INTRODUCED APRIL 5, 2022)")
    # a resolution named inside another one's words is no item of its own
    assert "RES 286-12" not in got
    assert got["RES 188-26"][2].endswith("Resolution No. 286-12 remain in full force and effect")


def test_labelled_resolution_words_come_from_below_when_the_line_above_is_the_roll_call() -> None:
    """2010-07-06: the resolution follows the roll call, so its words are the line below and its sponsors the ones
    it names, not the roll call's last member."""
    got = _items("ROLL CALL:\nCommissioner Scarpelli\nCommissioner Petracco\nCommissioner Evans\nCommissioner Tucci\n"
                 "Mayor Cocchiola\nResolution No. 180-10 Introduction by Mayor Cocchiola & Commissioner Tucci\n"
                 '"Congratulating The Nutley High School Varsity Softball Team"\nMINUTES:\nNone.\n')
    assert got["RES 180-10"] == ("resolution", "COCCHIOLA, TUCCI",
                                 '"Congratulating The Nutley High School Varsity Softball Team"')


def test_two_sponsors_of_one_ordinance_2013() -> None:
    got = _items("ORDINANCE INTRODUCTIONS: (3)\nMayor Petracco AND Commissioner Evans/Ordinance No. 3232\n"
                 '"AN ORDINANCE TO AMEND ... SECTION 33 ENTITLED "LIMITS ESTABLISHED" TO ADD THE LOCATIONS SET FORTH\n'
                 'THEREIN." (Franklin Avenue) (Public Hearing Tuesday, March 19, 2013)\n')
    assert got["ORD 3232"][:2] == ("ordinance_intro", "PETRACCO, EVANS")


def test_resolution_heading_with_its_count_before_the_colon_2015() -> None:
    """2015-02-03: 'RESOLUTIONS (17):' and 'Commissioner Rogers (1):' (count, then colon), which the reader used to
    skip, losing every resolution on most 2015 agendas."""
    got = _items(
        "ORDINANCE INTRODUCTIONS:\nORDINANCE PUBLIC HEARINGS:\nCommissioner Rogers/Ordinance No. 3303:\n"
        '"AN ORDINANCE TO AMEND AN ORDINANCE TO FIX THE SALARIES OF CERTAIN\n'
        'OFFICERS AND EMPLOYEES OF THE TOWNSHIP OF NUTLEY, COUNTY OF ESSEX,\nSTATE OF NEW JERSEY, EFFECTIVE JANUARY 1, 2015."\n'
        "RESOLUTIONS (17):\nEP/RMC/15",
        "Agenda - Tuesday, February 3, 2015\nCommissioner Rogers (1):\n"
        "No. 46-15/Proclaim February 2015 as National Heart Health Month\nCommissioner Tucci (5):\n"
        "No. 37-15/ Salute and Congratulate Grand Marshal Chuck O'Mara of the Nutley Irish American\nAssociation\n"
        "MEETING OPEN TO THE PUBLIC:\n")
    assert got["ORD 3303"][:2] == ("ordinance_adopt", "ROGERS")
    assert got["RES 46-15"][:2] == ("resolution", "ROGERS")
    assert got["RES 37-15"][:2] == ("resolution", "TUCCI")
    assert got["RES 37-15"][2].endswith("Irish American Association")


def test_second_reading_heading_and_a_not_adopted_note_2019() -> None:
    got = _items(
        "ORDINANCE INTRODUCTIONS: (2)\nCOMMISSIONER THOMAS J. EVANS/ ORDINANCE NO. 3416\n"
        "ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A\n"
        "FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING\nA TAX EXEMPTION (PUBLIC HEARING MARCH 5, 2019)\n"
        "ORDINANCE(S) ON SECOND READING AND PUBLIC HEARING(S): (4)\n"
        "COMMISSIONER THOMAS J. EVANS/ ORDINANCE NO. 3411 (NOT ADOPTED)\n"
        "ORDINANCE OF THE TOWNSHIP OF NUTLEY AUTHORIZING THE EXECUTION OF A\n"
        "FINANCIAL AGREEMENT WITH PB - 100 METRO URBAN RENEWAL, LLC AND GRANTING\nA TAX EXEMPTION (INTRODUCED DECEMBER 4, 2018)\n")
    assert got["ORD 3416"][:2] == ("ordinance_intro", "EVANS")
    assert got["ORD 3411"][:2] == ("ordinance_adopt", "EVANS")
    assert got["ORD 3411"][2].startswith("(NOT ADOPTED) ORDINANCE OF THE TOWNSHIP")


def test_the_current_layout_is_unchanged_2024() -> None:
    got = _items("ORDINANCE INTRODUCTION(S): (3)\nORDINANCE NO. 3554/COMMISSIONERS THOMAS J. EVANS\n"
                 "ORDINANCE PROVIDING FOR VARIOUS IMPROVEMENTS TO BE UNDERTAKEN IN\n"
                 "AND BY THE TOWNSHIP OF NUTLEY (PUBLIC HEARING JULY 2,\n2024)\n")
    assert got["ORD 3554"][:2] == ("ordinance_intro", "EVANS")
    assert got["ORD 3554"][2].startswith("ORDINANCE PROVIDING FOR VARIOUS IMPROVEMENTS")


def test_a_title_or_starred_note_on_the_ordinance_line_starts_a_new_item_2008_2014() -> None:
    """2014-11-06 p.1 printed Ordinance 3300's title on the line with its number, and 2008-08-19 a starred note; each
    must start its own item instead of running on into the ordinance before it."""
    got = _items(
        "ORDINANCE INTRODUCTIONS (3):\nCommissioner Evans/Ordinance No. 3299\n"
        '"AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 228,\n'
        'ENTITLED VEHICLES AND TRAFFIC." (PUBLIC HEARING DECEMBER 2, 2014)\n'
        'Commissioner Evans/Ordinance No. 3300 "AN ORDINANCE TO AMEND AN ORDINANCE\n'
        'CODIFIED IN THE CODE OF THE TOWNSHIP OF NUTLEY, CHAPTER 700, ENTITLED ZONING." (PUBLIC HEARING DECEMBER 2, 2014)\n'
        "Mayor Cocchiola/ Ordinance No. 3070 *(PUBLIC HEARING WILL BE HELD AT THE NEXT\n"
        'BOARD OF COMMISSIONERS MEETING) "AN ORDINANCE TO AMEND THE CODE."\n'
        "Commissioner Evans/Ordinance No. 3071*(PUBLIC HEARING WILL BE HELD AT THE\nNEXT MEETING)\n")
    assert "3300" not in got["ORD 3299"][2] and "ZONING" not in got["ORD 3299"][2]
    assert got["ORD 3300"][:2] == ("ordinance_intro", "EVANS") and "CHAPTER 700, ENTITLED ZONING" in got["ORD 3300"][2]
    assert got["ORD 3070"][:2] == ("ordinance_intro", "COCCHIOLA") and "3071" not in got["ORD 3070"][2]
    assert got["ORD 3071"][:2] == ("ordinance_intro", "EVANS")


def test_a_slash_scanned_as_I_after_the_number_2025() -> None:
    """2025-07-01 p.2: 'ORDINANCE NO. 3594 I COMMISSIONER THOMAS J. EVANS' is an item, while notes that merely start
    with an ordinance's number are not."""
    got = _items(
        "ORDINANCE INTRODUCTIONS:\nORDINANCE NO. 3594 I COMMISSIONER THOMAS J. EVANS\n"
        "BOND ORDINANCE APPROPRIATING $1,897,000.00 AND AUTHORIZING\n"
        "ORDINANCE NO. 3595 / COMMISSIONER THOMAS J. EVANS\nBOND ORDINANCE PROVIDING FOR THE ACQUISITION OF NEW\n"
        "ORDINANCE PUBLIC HEARINGS:\nOrdinance No. 3275 was duly introduced by Mayor Petracco at the Board of\n")
    assert got["ORD 3594"][:2] == ("ordinance_intro", "EVANS") and "$1,897,000.00" in got["ORD 3594"][2]
    assert got["ORD 3595"][:2] == ("ordinance_intro", "EVANS")
    assert "ORD 3275" not in got


def test_headings_with_a_bracket_the_scan_bent_2014_2025() -> None:
    """'RESOLUTIONS: (23}' hid all of the December 2, 2025 items, 'RESOLUTIONS: {111' all of April 1, 2014's, and
    'ORDINANCE PUBLIC HEARINGS: {1)' the ordinance under it."""
    got = _items(
        "ORDINANCE(S) ON SECOND READING AND PUBLIC HEARING(S):\nNone.\nRESOLUTIONS: (23}\nCommissioner Thomas J. Evans: (5)\n"
        "No. 339-25/ Resolution to rescind Resolution No. 315-25/Overpayment of utility\ncharges\n"
        "Commissioner Mauro G. Tucci: (3}\nNo. 335-25/ Authorize and approve 2025 Budget Transfer in the amount of\n$90,000.00\n")
    assert got["RES 339-25"] == ("resolution", "EVANS", "Resolution to rescind Resolution No. 315-25/Overpayment of utility charges")
    assert got["RES 335-25"][1:] == ("TUCCI", "Authorize and approve 2025 Budget Transfer in the amount of $90,000.00")
    got = _items(
        "ORDINANCE PUBLIC HEARINGS: {1)\nCommissioner Rogers/Ordinance No. 3279\n"
        '"AN ORDINANCE TO AMEND AN ORDINANCE CODIFIED IN THE CODE OF THE\nTOWNSHIP OF NUTLEY, CHAPTER 29".\n'
        "RESOLUTIONS: {111\nCommissioner Rogers (3)\nNo. 75-14/Nutley Walks to School Program\n"
        "Commissioner Tucci (21\nNo. ;81-14/Broadcasting of Commission Meetings\n")
    assert got["ORD 3279"][:2] == ("ordinance_adopt", "ROGERS")
    assert got["RES 75-14"][1:] == ("ROGERS", "Nutley Walks to School Program")
    assert got["RES 81-14"][0] == "resolution"


def test_item_numbers_the_scan_smudged() -> None:
    got = _items(
        "RESOLUTIONS: (9)\nCommissioner Tucci (1)\n"
        ",o. 118-I 4/Honor & Congratulate Members & Coaches/Girls Seventh Grade Basketball\nTeam , ~. : ~~~\n"
        "Commissioner Evans (6)\nNo.. 27.2 -14/Authorize Issue of Duplicate Tax Sale Certificates/US Bank\n"
        "No. 58/14/Authorize Award of Contract/Reliance Graphics, Inc.\n"
        "No.. 2.4 4A-14/Amendment To Resolution 244-14/Award of Contract to AJM Contractors\n")
    assert got["RES 118-14"][1:] == ("TUCCI", "Honor & Congratulate Members & Coaches/Girls Seventh Grade Basketball Team")
    assert got["RES 272-14"][2].startswith("Authorize Issue of Duplicate Tax Sale")
    assert got["RES 58-14"][2] == "Authorize Award of Contract/Reliance Graphics, Inc."
    assert got["RES 244A-14"][2].startswith("Amendment To Resolution 244-14")


def test_sponsor_headings_the_scan_broke() -> None:
    """A heading that was not read left its resolutions under the sponsor before it."""
    got = _items(
        "RESOLUTIONS: (12)\nCommissioner Rogers :(1)\nNo. 42-16 / National Heart Health Month\n"
        "Commissioner Tu cci: (2) ~ ~\nNo. 45-16/Award of Contract for Tree Removal Services\n"
        "Commissioner Evans :( 3)\nNo. 39-16 / Authorize Firm as Counsel Concerning Affordable Housing\n"
        "Com.i sioner Scarpelli (5):\nNo. 37-16 / Authorize Advertisement for Sealed Bids\n")
    assert {k: v[1] for k, v in got.items()} == {"RES 42-16": "ROGERS", "RES 45-16": "TUCCI", "RES 39-16": "EVANS",
                                                 "RES 37-16": "SCARPELLI"}


def test_items_listed_outside_the_resolutions_section() -> None:
    """2016-05-17: the budget's adoption with the public hearings; 2026-06-04: three items under '2026 MUNICIPAL BUDGET';
    2015-09-23: a special meeting's own heading; 2026-04-07: an item after a note on the line before it."""
    got = _items("ORDINANCE PUBLIC HEARINGS: (1)\nCommissioner Evans/Ordinance No. 3337\n"
                 '"AN ORDINANCE TO EXCEED THE MUNICIPAL BUDGET APPROPRIATION LIMITS AND TO ESTABLISH A CAP BANK"\n'
                 "2016 Municipal Budget\nPublic Hearing: No. 100-16 / Budget Adoption (INTRODUCED APRIL 19, 2016)\n"
                 "RESOLUTIONS: (9)\nCommissioner Tucci:(1)\nNo. 152-16/ Monsignor Owens Park Development Project\n")
    assert got["RES 100-16"] == ("resolution", "", "Budget Adoption (INTRODUCED APRIL 19, 2016)")
    assert got["RES 152-16"][1] == "TUCCI" and "Budget Adoption" not in got["ORD 3337"][2]
    got = _items("COMMUNICATIONS: (5)\n2026 MUNICIPAL BUDGET\nCOMMISSIONER THOMAS J. EVANS\n"
                 "No. 142-26 / Final Adoption of the 2026 Municipal Budget as amended\nORDINANCE INTRODUCTIONS: (0)\nRESOLUTIONS: (1)\n"
                 "Commissioner Thomas J. Evans: (1)\nNo. 137-26 / Refund overpayment of tax charges\n(TABLED) No. 140-26 / Change Order No. 4\n")
    assert got["RES 142-26"][2] == "Final Adoption of the 2026 Municipal Budget as amended"
    assert got["RES 137-26"][1] == "EVANS" and got["RES 140-26"][1:] == ("EVANS", "Change Order No. 4")
    got = _items("BOARD OF COMMISSIONERS RESOLUTIONS:\nNo. 277-15/Amend Municipal Shared Services Defense Agreement\n")
    assert got == {"RES 277-15": ("resolution", "", "Amend Municipal Shared Services Defense Agreement")}


def test_items_without_their_no_and_the_end_of_the_list() -> None:
    """2018-02-20 p.3 leaves 'No.' off three items; what follows the list is not part of its last item."""
    got = _items("RESOLUTIONS: (9)\nCommissioner Evans: (1)\nNo.50-18 / Refund Permit Fee to Holy Family Catholic Church\n"
                 "Mayor Scarpelli: (3)\n49-18 / Special Ruling to Permit Renewal of Inactive License\n"
                 "56-18 / Authorize Transfer of 2017 Appropriation Reserves / Water\n"
                 "MEETING OPEN TO THE PUBLIC (5 MINUTES):\nADJOURNMENT:\n")
    assert got["RES 49-18"][1:] == ("SCARPELLI", "Special Ruling to Permit Renewal of Inactive License")
    assert got["RES 56-18"][2] == "Authorize Transfer of 2017 Appropriation Reserves / Water"
    # an amount or another number at the start of a line is not an item
    assert _items("RESOLUTIONS: (1)\nMayor Tucci (1)\nNo. 60-12/Authorize Refund Overpayment Water Charges/License\n21-12/$40.00\n") == {
        "RES 60-12": ("resolution", "TUCCI", "Authorize Refund Overpayment Water Charges/License 21-12/$40.00")}


def test_an_item_with_a_placeholder_for_its_number_is_left_out() -> None:
    """'No. 000-25 / ... TABLED' (2025-12-02 p.4), 'No. 00-23' (2023-10-17 p.3, adopted as No. 253-23)."""
    got = _items("RESOLUTIONS: (3)\nMayor John V. Kelly, III: (3)\nNo. 349-25 / Authorize an agreement with Northwest Essex\n"
                 "No. 000-25 / Authorize the payment of $50,000 pursuant to an agreement TABLED\n"
                 "No. 347-25/ Person-to-person transfer of Plenary Retail Consumption License\n")
    assert set(got) == {"RES 349-25", "RES 347-25"}
