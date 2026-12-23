"""How a signed vote form is described: the agenda's line for its number, unless the form's own words show that the
agenda gave the number to something else. Words copied from the agendas and forms."""
from __future__ import annotations

import datetime as dt
import sqlite3

import pytest

from boc_db import SCHEMA
from boc_ingest import _another_matter, describe_signed_forms
from boc_votes import MeasureTexts, _resolution_title, load_agenda, parse_agenda, printed_first, store_agenda
from boc_models import PageText

HEAD = "BOARD OF COMMISSIONERS TOWNSHIP OF NUTLEY, NEW JERSEY Resolution Introduced by: {who} Date: {day} Seconded by: No. {no} "
FUTURE = ("WHEREAS, the TOWNSHIP has rejected both of the CONTRACTOR'S bids by Resolution No. 145-14, dated June 17, 2014 and by "
          "Resolution No. 225-14, dated September 16, 2014; NOW, THEREFORE, BE IT RESOLVED that the agreement with Future Sanitation, "
          "Inc. for the collection, removal and disposal of solid waste, bulk waste, vegetative waste, leaves and grass clippings for "
          "five years from November 1, 2014 through October 31, 2019 in the amount of $4,734,000.00 is hereby approved.")
CLOSED = ("WHEREAS, Section 8 of the Open Public Meetings Act, Chapter 231, P.L. 1975 permits the exclusion of the public from a meeting "
          "in certain circumstances; and WHEREAS, the Board of Commissioners is of the opinion that such circumstances presently exist; "
          "NOW, THEREFORE, BE IT RESOLVED by the Board of Commissioners that the public shall be excluded from discussion of the "
          "hereinafter specified subject matters: contract negotiations, litigation and personnel.")


def _db(day: str, agenda: str, forms: dict[str, str], stored: str = "BE IT RESOLVED by the Board of Commissioners") -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    date = dt.date.fromisoformat(day)
    store_agenda(conn, "agenda.pdf", date, parse_agenda([PageText(page_number=1, text=agenda, ocr=False)]))
    for mid in forms:
        conn.execute("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner, vote, action, "
                     "roll_call_seq, measure_match, vote_basis) VALUES ('packet.pdf', 1, ?, ?, ?, 'ROGERS', 'AYE', 'adoption', 0, "
                     "'certified', 'certified_grid')", (day, mid, stored))
    return conn


def _described(conn: sqlite3.Connection, day: str, forms: dict[str, str]) -> dict[str, str]:
    date = dt.date.fromisoformat(day)
    describe_signed_forms(conn, date, load_agenda(conn, date), MeasureTexts(forms))
    return dict(tuple(r) for r in conn.execute("SELECT measure_id, measure_summary FROM votes"))


def test_a_number_the_agenda_prints_for_two_items() -> None:
    """The October 21, 2014 agenda gives No. 256-14 to the five-year solid-waste contract and to a bid advertisement; the
    signed form is the contract's."""
    agenda = ("RESOLUTIONS (14):\nCommissioner Rogers (5):\nNo. 256-14/Agreement between Township of Nutley & Contractor/ Collection "
              "Removal & Disposal\nof Solid Waste\nMayor Petracco (1):\nNo. 256-14/Authorize Advertisement of Sealed Bids/2014-2015 "
              "Acceptance of Recycling Vegetative\nMaterials\n")
    conn = _db("2014-10-21", agenda, {"RES 256-14": FUTURE})
    assert printed_first(conn, dt.date(2014, 10, 21))["RES 256-14"].startswith("Agreement between Township of Nutley & Contractor")
    assert load_agenda(conn, dt.date(2014, 10, 21))[0].description.startswith("Authorize Advertisement of Sealed Bids")
    row = conn.execute("SELECT description FROM agenda_items").fetchone()[0]
    assert "[the agenda gives this number to a second item:]" in row      # both are kept in the table
    got = _described(conn, "2014-10-21", {"RES 256-14": FUTURE})
    assert got["RES 256-14"] == "Agreement between Township of Nutley & Contractor/ Collection Removal & Disposal of Solid Waste"


def test_a_number_the_agenda_gives_to_something_else() -> None:
    """On June 15, 2021 No. 140-21, the rescue squad's dissolution on the agenda, went to the closed session instead."""
    agenda = ("RESOLUTIONS: (1)\nCommissioner Evans: (1)\nNo. 140-21 / Acknowledge and accept the Plan of Complete Liquidation and "
              "Dissolution of\nthe Nutley Volunteer Emergency and Rescue Squad\n")
    got = _described(_db("2021-06-15", agenda, {"RES 140-21": CLOSED}), "2021-06-15", {"RES 140-21": CLOSED})
    assert "Rescue Squad" not in got["RES 140-21"]
    assert got["RES 140-21"].startswith("NOW, THEREFORE, BE IT RESOLVED by the Board of Commissioners that the public shall be excluded")


def test_two_numbers_the_agenda_swapped() -> None:
    """January 15, 2019: the agenda has Nos. 11-19 and 12-19 the other way round from the signed forms."""
    agenda = ("RESOLUTIONS: (2)\nCommissioner Evans: (2)\nNo. 11-19 / Refund of Overpayment of Taxes / 25 Rutgers Place / Hawthorne Title\n"
              "No. 12-19 / Refund of Overpayment of Taxes / 118 Prospect Street / Wellington Agency\n")
    base = ("WHEREAS, the Tax Collector has advised that {a} was overpaid by {b} in the amount of ${c} for the fourth quarter of two "
            "thousand eighteen and that the money should be returned to the payor; NOW, THEREFORE, BE IT RESOLVED by the Board of "
            "Commissioners that the Chief Financial Officer be authorized to refund {b} for the account at {a}.")
    forms = {"RES 11-19": base.format(a="118 Prospect Street", b="Wellington Agency", c="2,101.11"),
             "RES 12-19": base.format(a="25 Rutgers Place", b="Hawthorne Title", c="1,873.45")}
    got = _described(_db("2019-01-15", agenda, forms), "2019-01-15", forms)
    assert "Prospect Street" in got["RES 11-19"] and "Rutgers Place" in got["RES 12-19"]


def test_the_agendas_line_stands_when_the_form_bears_it_out() -> None:
    assert _another_matter("Agreement between Township of Nutley & Contractor/ Collection Removal & Disposal of Solid Waste", FUTURE) is False
    assert _another_matter("Acknowledge and accept the Plan of Complete Liquidation and Dissolution of the Rescue Squad", CLOSED) is True
    # an amount or a resolution number in common is enough, however different the other words
    assert _another_matter("Rescind Resolution No. 145-14 / Petty Cash Account / Department Heads", FUTURE) is False
    assert _another_matter("Proclaim Autism Month", "BE IT RESOLVED that it is so.") is False     # too short a form to tell


@pytest.mark.parametrize("text, title", [
    (HEAD.format(who="Commissioner Evans", day="April 2, 2024", no="101-24") + "RESOLUTION AUTHORIZING THE CANCELLATION OF GRANT "
     "APPROPRIATIONS WHEREAS, the Township was awarded a grant", "RESOLUTION AUTHORIZING THE CANCELLATION OF GRANT APPROPRIATIONS"),
    (HEAD.format(who="Commissioner Tucci", day="May 1, 2018", no="125-18") + "WHEREAS, Joseph P. Scarpelli asked; NOW, THEREFORE, BE IT "
     "RESOLVED by the Board of Commissioners that a total of $18,718.70 be refunded to Mr. Smith, 1 Main Street. BE IT FURTHER RESOLVED "
     "that copies be sent.", "NOW, THEREFORE, BE IT RESOLVED by the Board of Commissioners that a total of $18,718.70 be refunded to "
     "Mr. Smith, 1 Main Street."),
])
def test_what_a_form_says_it_is_about(text: str, title: str) -> None:
    assert _resolution_title(text) == title


def test_a_grant_put_into_the_budget_is_not_a_budget_transfer() -> None:
    """RES 294-20 (2020-12-01): the agenda's line says 'Budget Transfer'; the form inserts a $6,000 grant."""
    form = HEAD.format(who="Commissioner Alphonse Petracco", day="December 1, 2020", no="294-20") + (
        "WHEREAS, N.J.S.A. 40A: 4-87 provides that the Director of the Division of Local Government Services may approve the insertion of "
        "any special item in the budget of any county or municipality when such item shall have been made available by law; SECTION 1: NOW, "
        "THEREFORE, BE IT RESOLVED, that the Board of Commissioners hereby requests the Director to approve the insertion of an item of "
        "revenue in the budget of the year 2020 in the sum of $6,000.00 for the Drive Sober or Get Pulled Over 2020 grant.")
    agenda = "RESOLUTIONS: (1)\nCommissioner Alphonse Petracco: (1)\nNo. 294-20 / 2020 Budget Transfer / Department of Public Safety / Total: $6,000.00\n"
    got = _described(_db("2020-12-01", agenda, {"RES 294-20": form}), "2020-12-01", {"RES 294-20": form})["RES 294-20"]
    assert "Transfer" not in got and "insertion" in got.lower()
    moved = form.replace("40A: 4-87", "40A:4-58").replace("insertion of", "transfer of")
    assert "Budget Transfer" in _described(_db("2020-12-01", agenda, {"RES 294-20": moved}), "2020-12-01", {"RES 294-20": moved})["RES 294-20"]
