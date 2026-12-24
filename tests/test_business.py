"""Who sells to whom: loading the hand-read rows, checking their quotes, adding up the bill lists, and the report's and the
agent's use of them. The names below are made up; the shapes are those of the reference files."""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

import pytest
from pydantic import ValidationError

import boc_agent
import boc_business as bb
import report_business as rb
from boc_db import connect

MINUTES = "2030-03-05_minutes_Minutes_aaaaaa.pdf"
FORM = "2030-02-01_planning_board_Application_bbbbbb.pdf"

DEALS = [dict(deal="10 Main Street", event_date="2030-03-20", recorded="2030-04-02", kind="township_buys",
              seller="Main Holdings, LLC and Corner Lot, LLC", seller_signed_by="Ann Example, Member",
              buyer="Township of Nutley", property="10 Main Street", block_lot="1/2", price="900000", measures="ORD 9001;RES 5-30",
              source_kind="county_register", source="Essex County Register, instrument 1", page_number="2",
              quote="nine hundred thousand", read="eye", note=""),
         dict(deal="10 Main Street", event_date="2028-06-01", recorded="", kind="earlier_sale", seller="Old Works Inc.",
              seller_signed_by="", buyer="Main Holdings, LLC", property="10 Main Street, two units", block_lot="1/2",
              price="", measures="", source_kind="state_sales_file", source="N.J. Division of Taxation, SR-1A sales file 2028",
              page_number="", quote="", read="data", note="Price not stated.")]
OWNERS = [dict(business="Main Holdings, LLC", deal="10 Main Street", name=n, role="owner", percent="50", as_of="2030-02-01",
               source_kind="land_use_application", source=FORM, url="", page_number="2", quote=f"Name {n}", read="text", note="")
          for n in ("Ann Example", "Bob Sample")]
OWNERS += [dict(business="Paving Co.", deal="", name="Carl Test", role="president", percent="", as_of="2029-01-01",
                source_kind="trade_directory", source="A directory", url="https://example.org/paving", page_number="", quote="Carl Test",
                read="web", note=""),
           dict(business="Diner, Inc.", deal="", name="Ann Example and Dora Sample", role="owners, 50% each", percent="",
                as_of="2029-01-01", source_kind="testimony", source=MINUTES, url="", page_number="3", quote="words not there",
                read="text", note="")]
QUOTES = [dict(deal="10 Main Street", said_on="2030-03-05", speaker="Commissioner Evans", about="The price", source_file=MINUTES,
               page_number="3", quote="We're paying nine hundred thousand … for the building")]
LICENCES = [dict(meeting_date="2030-03-05", measure_id="RES 6-30", licence_no="0716-33-001-002", kind="person to person",
                 seller="Old Pub, Inc.", seller_trade_name="The Pub", buyer="New Pub, LLC", buyer_trade_name="", premises="1 Side Street",
                 effective="2030-03-05", source_file=MINUTES, page_number="4", quote="heretofore issued to Old Pub, Inc.", note="")]
VENDORS = [dict(vendor="Paving Co.", vendor_keys="PAVINGCO*", kind="seller", sells="Road paving", measure_id="", source_file="",
                page_number="", quote="", set_aside="30-00009", note=""),
           dict(vendor="Lien Buyer, LLC", vendor_keys="LIENBUYER*", kind="lien", sells="Not a sale", measure_id="", source_file="",
                page_number="", quote="", set_aside="", note="")]


def _write(folder: Path, name: str, rows: list[dict]) -> None:
    with (folder / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


@pytest.fixture
def db(tmp_path: Path) -> sqlite3.Connection:
    for name, rows in (("property_deals.csv", DEALS), ("deal_quotes.csv", QUOTES), ("business_owners.csv", OWNERS),
                       ("licence_transfers.csv", LICENCES), ("vendor_groups.csv", VENDORS)):
        _write(tmp_path, name, rows)
    conn = connect(Path(":memory:"))
    conn.executemany("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?, ?, ?, 0)", [
        (FORM, 2, "Main Holdings, LLC\nName Ann Example Interest 50%\nName  Bob Sample Interest 50%"),
        (MINUTES, 3, "COMMISSIONER EVANS: We\u2019re paying nine hundred\nthousand, in all, for the building and\nthe lot."),
        (MINUTES, 4, "license heretofore issued to Old Pub, Inc. for premises"),
        (MINUTES, 6, "COMMISSIONER EVANS: Move the bills. COMMISSIONER TUCCI: Second. MADAM CLERK: Commissioner Tucci? "
                     "COMMISSIONER TUCCI: Aye.")])
    conn.executemany(
        "INSERT INTO payments (source_file, page_number, line_no, meeting_date, po_number, vendor, vendor_key, amount, raw_line) "
        "VALUES ('bills.pdf', 1, ?, ?, ?, ?, ?, ?, '')",
        [(1, "2030-01-02", "30-00001", "PAVING CO.", "PAVINGCO", 100.10),
         (2, "2030-03-05", None, "PAVING COMPANY", "PAVINGCOMPANY", 50.0),
         (3, "2030-03-05", "30-00009", "PAVING CO", "PAVINGCO", 999.0),
         (4, "2030-03-05", "30-00003", "LIEN BUYER LLC", "LIENBUYERLLC", 7.0)])
    conn.commit()
    bb.rebuild(conn, tmp_path)
    return conn


# ---- loading and checking -------------------------------------------------------------------------------------------

def test_rows_are_validated():
    with pytest.raises(ValidationError):
        bb.PropertyDeal(**{**DEALS[0], "kind": "gift"})
    with pytest.raises(ValidationError):
        bb.PropertyDeal(**{**DEALS[0], "measures": "Resolution 5"})
    with pytest.raises(ValidationError):
        bb.BusinessOwner(**{**OWNERS[0], "percent": "250"})
    assert bb.PropertyDeal(**DEALS[1]).price is None                          # an empty price is "not stated", not zero


def test_quotes_are_looked_up_on_their_pages(db):
    assert bb.on_page(db, MINUTES, 3, "We're paying nine hundred thousand … for the building") is True    # quotes, line ends, gaps
    assert bb.on_page(db, MINUTES, 3, "for the building … We're paying") is False                         # in the page's order
    assert bb.on_page(db, MINUTES, 99, "anything") is None
    checked = {(r["business"], r["name"]): r["checked"] for r in db.execute("SELECT * FROM business_owners")}
    assert checked[("Main Holdings, LLC", "Ann Example")] == 1
    assert checked[("Paving Co.", "Carl Test")] is None                       # an outside web page
    assert checked[("Diner, Inc.", "Ann Example and Dora Sample")] == 0       # its words are no longer on the page
    assert bb._checked(db, "gone.pdf", 1, "words") == 0                       # a file the Township has replaced
    assert db.execute("SELECT checked FROM property_deals WHERE price = 900000").fetchone()[0] is None   # a deed


def test_loading_twice_changes_nothing(db, tmp_path):
    tables = ("property_deals", "deal_quotes", "business_owners", "licence_transfers", "vendor_totals")
    first = {t: [tuple(r) for r in db.execute(f"SELECT * FROM {t}")] for t in tables}
    stats = bb.rebuild(db, tmp_path)
    assert first == {t: [tuple(r) for r in db.execute(f"SELECT * FROM {t}")] for t in tables}
    assert stats["quotes_not_found"] == 1 and stats["business_owners"] == 4


def test_a_firms_spellings_are_added_together_less_the_orders_set_aside(db):
    r = db.execute("SELECT * FROM vendor_totals WHERE vendor = 'Paving Co.'").fetchone()
    assert (r["payments"], r["paid"], r["first_payment"], r["last_payment"]) == (2, 150.10, "2030-01-02", "2030-03-05")
    # a line without a purchase-order number is kept, although NULL NOT IN (...) is not true in SQL


# ---- the report -----------------------------------------------------------------------------------------------------

def test_the_people_behind_a_party(db):
    assert rb.behind(db, "Main Holdings, LLC and Corner Lot, LLC", "2030-03-20") == "Ann Example and Bob Sample (50% each)"
    assert rb.behind(db, "Nobody, LLC", "2030-03-20") == ""
    assert rb.shared_owners(db) == [("Ann Example", ["Main Holdings, LLC", "Diner, Inc."])]


def test_the_sales_and_sellers_tables(db):
    sales = rb.glance(db, least=500_000)
    assert "| $900,000 | Mar 20, 2030 | 10 Main Street |" in sales and "**Township of Nutley**" in sales
    assert "Old Works" not in sales                                           # no price stated
    top = rb.top_sellers(db)
    assert "| $150.10 | Paving Co. | Road paving | Carl Test (president) |" in top and "Lien Buyer" not in top


def test_the_vote_on_one_bill_list_item(db):
    db.executemany("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner, vote, "
                   "action, roll_call_seq, measure_match, vote_basis) VALUES (?, 6, '2030-03-05', 'BILLS', '', ?, 'AYE', 'approval', 1, "
                   "'', 'transcript')", [(MINUTES, "TUCCI"), (MINUTES, "EVANS")])
    assert rb.item_vote(db, "TUCCI", "2030-03-05", "30-00001")[0] == \
        "aye on the whole list, no exception stated, after seconding the motion"
    assert rb.item_vote(db, "TUCCI", "2030-01-02", "30-00001") == ("no minutes online", "")
    db.execute("INSERT INTO vote_exceptions (source_file, page_number, meeting_date, measure_id, commissioner, raw_text, reason, basis) "
               "VALUES (?, 6, '2030-03-05', 'BILLS', 'TUCCI', 'Aye, except Item Number 3000001, which I abstain on.', "
               "'partial_abstention', 'transcript')", (MINUTES,))
    assert rb.item_vote(db, "TUCCI", "2030-03-05", "30-00001") == ("abstained on this item", f"`{MINUTES}` p.6")
    assert rb.item_vote(db, "TUCCI", "2030-03-05", "30-00003")[0].startswith("aye on the whole list")


def test_the_outcome_of_a_measure(db):
    votes = {"EVANS": "AYE", "KELLY": "AYE", "PETRACCO": "ABSENT", "SCARPELLI": "NAY", "TUCCI": "ABSTAIN"}
    db.executemany("INSERT INTO votes (source_file, page_number, meeting_date, measure_id, measure_summary, commissioner, vote, action, "
                   "roll_call_seq, measure_match, vote_basis) VALUES (?, 5, '2030-03-05', 'RES 5-30', '', ?, ?, 'adoption', 2, '', "
                   "'transcript')", [(MINUTES, k, v) for k, v in votes.items()])
    o = rb.outcome(db, "RES 5-30")
    assert str(o) == "2–1, Tucci abstained, Petracco absent (Mar 5, 2030)" and o.page == f"`{MINUTES}` p.5"
    assert rb.outcome(db, "RES 404-30").tally == "no vote online"


def test_amounts_and_dates():
    assert rb.usd(900000.0) == "$900,000" and rb.usd(8250.5) == "$8,250.50" and rb.usd(None) == "not stated"
    assert rb.day("2030-03-05") == "Mar 5, 2030" and rb.day("2030-03") == "Mar 2030" and rb.day("2030") == "2030"


# ---- the agent ------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("question, terms", [
    ("Who owns 777 Nutley, LLC, and what did the Township pay for the property?", ["777 Nutley"]),
    ("Did Diamond Spring get a tax exemption?", ["Diamond Spring"]),
    ("Who sold 537 Franklin Avenue to the Township?", ["537 Franklin"]),
    ("Which firms sell the most to the Township?", []),
    ("What liquor licences changed hands in 2019?", []),
])
def test_the_names_in_a_question(question, terms):
    got = boc_agent.business_terms(question)
    assert [t.replace(" Avenue", "") for t in got] == terms


def test_the_agents_queries(db):
    def rows(q: str, years: list[str] | None = None) -> list[dict]:
        return [dict(r) for sql, args in boc_agent.business_sql(q, years or []) for r in db.execute(sql, args)]
    named = rows("Who owns Main Holdings, LLC?")
    assert {"Ann Example", "Bob Sample"} <= {r.get("name") for r in named}
    assert any(r.get("provenance") == "a deed in the Essex County Register (outside record)" for r in named)
    assert [r["vendor"] for r in rows("Which firms sell the most to the Township?")] == ["Paving Co."]
    assert [r["buyer"] for r in rows("Which liquor licences changed hands in 2030?", ["2030"])] == ["New Pub, LLC"]
    assert rows("Which liquor licences changed hands in 2029?", ["2029"]) == []
    assert {r["event_date"] for r in rows("What property did the Township buy in 2030?", ["2030"])} == {"2030-03-20"}
