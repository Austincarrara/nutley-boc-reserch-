"""Who sells to whom: property, goods and services, liquor licences, and who owns the businesses.

Four kinds of sale come before the Board: land and buildings the Township buys or sells, private sales the Board had to
approve or was told of, goods and services sold to the Township, and liquor licences that change hands. The rows were
read by hand and are kept in ``reference/`` with the words they rest on:

* ``property_deals.csv``: seller, buyer, price and date of each sale, with who signed for the company;
* ``deal_quotes.csv``: what members and resolutions said about a sale, verbatim;
* ``business_owners.csv``: who owns or runs a business, as a public record states it;
* ``licence_transfers.csv``: each licence transfer the Board approved;
* ``vendor_groups.csv``: the firms the Township pays most, every spelling of the name on the bill lists (``*`` stands
  for any letters), and an agenda line saying what the firm sells.

``rebuild`` loads them, looks each quote up on the page it cites and stores the result (``checked``), and adds up the
bill lists for each firm. Where a row comes from:

* ``township_record``, ``testimony``, ``land_use_application``: a page in this knowledge base (or, for the Zoning Board's
  applications, a file on the Township's website, with its link);
* ``county_register``: a deed or index entry in the Essex County Register's public search, an outside record;
* ``state_sales_file``: the Division of Taxation's published list of deeds (price, date, block and lot; no names);
* ``company_statement``: the company's own website or press release;
* ``press``: a trade paper or magazine;
* ``trade_directory``: a directory of contractors, which prints what the firm told it;
* ``other_government``: another public body's website (the State's insurance department, a purchasing cooperative).

The table names people only as owners or officers of a business, in the role the record states. Buyers and sellers who
are private individuals stay unnamed. A shared name, address or owner is a fact about the records, not proof of a
conflict of interest.
"""

from __future__ import annotations

import csv
import logging
import re
import sqlite3
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator

log = logging.getLogger(__name__)

REFERENCE = Path(__file__).resolve().parent / "reference"

SCHEMA = """
CREATE TABLE IF NOT EXISTS property_deals (
    deal             TEXT NOT NULL,      -- the property the sales belong to, e.g. '777 Bloomfield Avenue'
    event_date       TEXT NOT NULL,      -- the deed's date (YYYY, YYYY-MM or YYYY-MM-DD)
    recorded         TEXT NOT NULL,      -- the day the County recorded it
    kind             TEXT NOT NULL,      -- township_buys | township_sells | township_releases (a street given up, no sale)
                                         -- | earlier_sale | private_sale | lease (seller = landlord, buyer = tenant)
    seller           TEXT NOT NULL,
    seller_signed_by TEXT NOT NULL,
    buyer            TEXT NOT NULL,
    property         TEXT NOT NULL,
    block_lot        TEXT NOT NULL,
    price            REAL,               -- NULL: not stated, or a token sum described in the note
    measures         TEXT NOT NULL,      -- the Board's ordinances and resolutions, 'ORD 3575;RES 1-25'
    source_kind      TEXT NOT NULL,
    source           TEXT NOT NULL,      -- a source_file, or 'Essex County Register, instrument 2026000770'
    page_number      INTEGER,
    quote            TEXT NOT NULL,
    read             TEXT NOT NULL,      -- text | eye (read from the picture of the page) | data
    note             TEXT NOT NULL,
    checked          INTEGER             -- 1: the quote is on the stored page; 0: it no longer is; NULL: not a stored page
);
CREATE TABLE IF NOT EXISTS deal_quotes (
    deal TEXT NOT NULL, said_on TEXT NOT NULL, speaker TEXT NOT NULL, about TEXT NOT NULL, source_file TEXT NOT NULL,
    page_number INTEGER NOT NULL, quote TEXT NOT NULL, checked INTEGER
);
CREATE TABLE IF NOT EXISTS business_owners (
    business TEXT NOT NULL,
    deal     TEXT NOT NULL,              -- the property_deals.deal it took part in; '' for other businesses
    name     TEXT NOT NULL,              -- '' where the record names no owner (the note says so)
    role TEXT NOT NULL, percent REAL, as_of TEXT NOT NULL,
    source_kind TEXT NOT NULL, source TEXT NOT NULL, url TEXT NOT NULL, page_number INTEGER, quote TEXT NOT NULL,
    read TEXT NOT NULL, note TEXT NOT NULL, checked INTEGER
);
CREATE TABLE IF NOT EXISTS licence_transfers (
    meeting_date TEXT NOT NULL, measure_id TEXT NOT NULL, licence_no TEXT NOT NULL, kind TEXT NOT NULL,
    seller TEXT NOT NULL, seller_trade_name TEXT NOT NULL, buyer TEXT NOT NULL, buyer_trade_name TEXT NOT NULL,
    premises TEXT NOT NULL, effective TEXT NOT NULL, source_file TEXT NOT NULL, page_number INTEGER NOT NULL,
    quote TEXT NOT NULL, note TEXT NOT NULL, checked INTEGER
);
CREATE TABLE IF NOT EXISTS vendor_totals (
    vendor        TEXT PRIMARY KEY,
    kind          TEXT NOT NULL,         -- seller | property | refund | lien
    sells         TEXT NOT NULL,         -- what for, in plain words
    payments      INTEGER NOT NULL,      -- payment lines on the bill lists, all spellings of the name together
    paid          REAL NOT NULL,
    first_payment TEXT, last_payment TEXT,
    measure_id    TEXT NOT NULL,         -- one agenda line that says what the firm was hired for
    source_file   TEXT NOT NULL, page_number INTEGER, quote TEXT NOT NULL,
    vendor_keys   TEXT NOT NULL,         -- payments.vendor_key patterns, ';' between them
    set_aside     TEXT NOT NULL,         -- purchase orders left out: money that only passed through the firm
    note          TEXT NOT NULL, checked INTEGER
);
"""

SourceKind = Literal["township_record", "testimony", "land_use_application", "county_register", "state_sales_file",
                     "company_statement", "press", "trade_directory", "other_government"]


class _Row(BaseModel):
    """A reference row: empty cells are '' for text and None for numbers."""

    @field_validator("*", mode="before")
    @classmethod
    def _blank(cls, v: object, info) -> object:
        if isinstance(v, str) and not v.strip() and info.field_name in ("price", "percent", "page_number"):
            return None
        return v.strip() if isinstance(v, str) else v


class PropertyDeal(_Row):
    deal: str = Field(min_length=3)
    event_date: str = Field(pattern=r"^\d{4}(-\d\d){0,2}$")
    recorded: str = Field(pattern=r"^(\d{4}-\d\d-\d\d)?$")
    kind: Literal["township_buys", "township_sells", "township_releases", "earlier_sale", "private_sale", "lease"]
    seller: str
    seller_signed_by: str
    buyer: str
    property: str
    block_lot: str
    price: float | None
    measures: str = Field(pattern=r"^((ORD \d+[A-Z]?|RES \d+[A-Z]?-\d\d)(;|$))*$")
    source_kind: SourceKind
    source: str
    page_number: int | None
    quote: str
    read: Literal["text", "eye", "data"]
    note: str


class DealQuote(_Row):
    deal: str
    said_on: str = Field(pattern=r"^\d{4}-\d\d-\d\d$")
    speaker: str
    about: str
    source_file: str
    page_number: int
    quote: str = Field(min_length=10)


class BusinessOwner(_Row):
    business: str
    deal: str
    name: str                      # '' where the record names no owner (the note says so)
    role: str
    percent: float | None = Field(ge=0, le=100)
    as_of: str = Field(pattern=r"^\d{4}-\d\d-\d\d$")
    source_kind: SourceKind
    source: str
    url: str
    page_number: int | None
    quote: str
    read: Literal["text", "eye", "data", "web"]
    note: str


class LicenceTransfer(_Row):
    meeting_date: str = Field(pattern=r"^\d{4}-\d\d-\d\d$")
    measure_id: str
    licence_no: str = Field(pattern=r"^0716-\d\d-\d{3}-\d{3}$")
    kind: Literal["person to person", "place to place", "person to person and place to place"]
    seller: str
    seller_trade_name: str
    buyer: str
    buyer_trade_name: str
    premises: str
    effective: str
    source_file: str
    page_number: int
    quote: str
    note: str


class VendorGroup(_Row):
    vendor: str
    vendor_keys: str = Field(pattern=r"^[A-Z0-9*]+(;[A-Z0-9*]+)*$")
    kind: Literal["seller", "property", "refund", "lien"]
    sells: str
    measure_id: str
    source_file: str
    page_number: int | None
    quote: str
    set_aside: str
    note: str


_MARKS = str.maketrans({"“": '"', "”": '"', "’": "'", "‘": "'", "–": "-", "—": "-", "\u00a0": " "})


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip().translate(_MARKS)


def on_page(conn: sqlite3.Connection, source_file: str, page: int | None, quote: str) -> bool | None:
    """Is the quote on that stored page? '…' in a quote stands for words left out. None: there is no such page."""
    row = conn.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?", (source_file, page)).fetchone()
    if row is None:
        return None
    text, at = _flat(row[0]), 0
    for part in re.split(r"\s*(?:…|\.\.\.)\s*", _flat(quote)):
        found = text.find(part, at)
        if found < 0:
            return False
        at = found + len(part)
    return True


def _checked(conn: sqlite3.Connection, source: str, page: int | None, quote: str, read: str = "text") -> int | None:
    """1 found, 0 not found; None for an outside record, or words read from the picture that the stored text garbles."""
    if not quote or page is None:
        return None
    found = on_page(conn, source, page, quote)
    if found is None:
        # a page of this knowledge base that is gone (a file replaced by the Township), not an outside record
        return 0 if re.search(r"\.(pdf|html)$", source) else None
    return 1 if found else (0 if read == "text" else None)


def _load(name: str, model: type[_Row], folder: Path) -> list[_Row]:
    with (folder / name).open(newline="", encoding="utf-8") as f:
        return [model(**{k: v for k, v in r.items() if k in model.model_fields}) for r in csv.DictReader(f)]


def _insert(conn: sqlite3.Connection, table: str, rows: list[dict]) -> None:
    for r in rows:
        conn.execute(f"INSERT INTO {table} ({', '.join(r)}) VALUES ({', '.join('?' * len(r))})", tuple(r.values()))


def vendor_total(conn: sqlite3.Connection, g: VendorGroup) -> tuple[int, float, str | None, str | None]:
    """(payment lines, total, first, last) of the group's spellings on the bill lists, less the orders set aside."""
    keys = g.vendor_keys.split(";")
    where = "(" + " OR ".join(["vendor_key GLOB ?"] * len(keys)) + ")"
    aside = [p for p in g.set_aside.split(";") if p]
    if aside:
        where += f" AND COALESCE(po_number, '') NOT IN ({','.join('?' * len(aside))})"
    n, total, first, last = conn.execute(
        f"SELECT COUNT(*), COALESCE(SUM(amount), 0), MIN(meeting_date), MAX(meeting_date) FROM payments WHERE {where}",
        (*keys, *aside)).fetchone()
    return n, round(total, 2), first, last


def rebuild(conn: sqlite3.Connection, folder: Path = REFERENCE) -> dict[str, int]:
    """Load the reference rows, check their quotes against the stored pages and add up each firm's payments."""
    conn.executescript(SCHEMA)
    stats: dict[str, int] = {}
    lost: list[str] = []
    with conn:
        for table in ("property_deals", "deal_quotes", "business_owners", "licence_transfers", "vendor_totals"):
            conn.execute(f"DELETE FROM {table}")
        for table, name, model in (("property_deals", "property_deals.csv", PropertyDeal),
                                   ("deal_quotes", "deal_quotes.csv", DealQuote),
                                   ("business_owners", "business_owners.csv", BusinessOwner),
                                   ("licence_transfers", "licence_transfers.csv", LicenceTransfer)):
            out = []
            for row in _load(name, model, folder):
                d = row.model_dump()
                src = d.get("source") or d.get("source_file") or ""
                d["checked"] = _checked(conn, src, d["page_number"], d["quote"], d.get("read", "text"))
                if d["checked"] == 0:
                    lost.append(f"{name}: {src} p.{d['page_number']}")
                out.append(d)
            _insert(conn, table, out)
            stats[table] = len(out)
        out = []
        for g in _load("vendor_groups.csv", VendorGroup, folder):
            n, total, first, last = vendor_total(conn, g)
            checked = _checked(conn, g.source_file, g.page_number, g.quote)
            if checked == 0:
                lost.append(f"vendor_groups.csv: {g.source_file} p.{g.page_number}")
            out.append({**g.model_dump(), "payments": n, "paid": total, "first_payment": first, "last_payment": last,
                        "checked": checked})
        _insert(conn, "vendor_totals", out)
        stats["vendor_totals"] = len(out)
    stats["quotes_not_found"] = len(lost)
    for where in lost:
        log.warning("quote not on its page any more: %s", where)
    return stats


if __name__ == "__main__":
    from boc_db import connect

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print(rebuild(connect()))
