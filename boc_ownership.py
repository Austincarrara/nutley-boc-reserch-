"""Who is behind a business: entities, the people and parents on record for them, and addresses they share.

``business_entities``    one row per business, whatever way its name is printed
``business_principals``  who owns, runs, signs for or holds a licence for it, each with file, page and words
``address_clusters``     addresses (or registered agents) that two or more names share
``ownership_filings``    papers the Township holds or that were filed with it: ownership forms (blank ones too) and the
                         disclosure certifications its resolutions mention. They aim the OPRA requests.
``ownership_imports``    rows of files the user downloaded elsewhere (see ``data/outside/README.md``)

The first four are worked out afresh at each rebuild from Township pages, the hand-read rows in ``reference/`` and the
imported files, so a rebuild never adds a row twice. No other table is touched.

Rules that keep it accurate:
* a share is stored only where a record prints it; an owner without one has role ``owner_pct_not_stated``;
* an officer, manager or signatory is never counted as an owner;
* two names are one business only if they agree after case, punctuation and 'LLC'/'Inc.' are dropped, and an 'X, Inc.'
  and an 'X, LLC' stay two businesses;
* a person's own street address is not stored; addresses are those printed for the business.

    python boc_ownership.py                          # rebuild the tables
    python boc_ownership.py --who "Jane Example"     # every business a person or agent is on record for
    python boc_ownership.py --chain "Example LLC"    # its owners, up through parent companies
    python boc_ownership.py --import-dores FILE      # also --import-elec-be, --import-dba, --import-abc, --import-modiv
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import difflib
import hashlib
import json
import logging
import re
import shutil
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

import boc_names
from boc_business import on_page
from boc_config import get_settings
from boc_disclosures import SCHEMA as DISCLOSURE_SCHEMA

log = logging.getLogger("boc_ownership")

SCHEMA = """
CREATE TABLE IF NOT EXISTS business_entities (
    entity_id TEXT PRIMARY KEY, legal_name TEXT NOT NULL,
    normalized_name TEXT NOT NULL,       -- upper case, no punctuation, no 'LLC' or 'Inc.'
    entity_type TEXT,                    -- LLC | Corp | Partnership | SoleProp | DBA | Trust; NULL: not printed
    nj_dores_id TEXT, status TEXT, formation_date TEXT, registered_agent TEXT, primary_address TEXT, mailing_address TEXT,
    source_type TEXT NOT NULL            -- township_record | outside_record | both
);
CREATE INDEX IF NOT EXISTS ix_entity_name ON business_entities(normalized_name);
CREATE TABLE IF NOT EXISTS business_principals (
    entity_id TEXT NOT NULL, person_or_parent_entity_name TEXT NOT NULL,
    role TEXT NOT NULL,                  -- owner_10pct_plus | officer | manager | registered_agent | dba_filer
                                         -- | liquor_licensee | deed_signatory | fds_business_interest; and, so that
                                         -- nothing is overstated: owner_under_10pct | owner_pct_not_stated
                                         -- | no_10pct_holder (the record says nobody holds 10%) | attorney | associated
    ownership_pct REAL, effective_date TEXT, source_file TEXT NOT NULL, page_number INTEGER, verbatim_quote TEXT NOT NULL,
    document_type TEXT NOT NULL,         -- township_record | outside_record
    principal_kind TEXT NOT NULL,        -- person | entity | none
    principal_entity_id TEXT,            -- when the principal is itself a business: the next link of the chain
    basis TEXT NOT NULL,                 -- hand-read | read by program | imported
    url TEXT NOT NULL DEFAULT '', checked INTEGER  -- 1 the quote is on its stored page; 0 it is not; NULL no stored page
);
CREATE INDEX IF NOT EXISTS ix_principal_entity ON business_principals(entity_id);
CREATE INDEX IF NOT EXISTS ix_principal_name ON business_principals(person_or_parent_entity_name);
CREATE TABLE IF NOT EXISTS address_clusters (
    cluster_id TEXT NOT NULL, normalized_address TEXT NOT NULL,
    basis TEXT NOT NULL,                 -- same suite or box | same street address | same registered agent
    member_name TEXT NOT NULL, member_kind TEXT NOT NULL, -- business | licensee | property owner | donor
    entity_id TEXT, address_as_printed TEXT NOT NULL, source_file TEXT NOT NULL, page_number INTEGER,
    verbatim_quote TEXT NOT NULL, document_type TEXT NOT NULL, members INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_cluster ON address_clusters(cluster_id);
CREATE TABLE IF NOT EXISTS ownership_filings (
    entity_id TEXT NOT NULL,
    kind TEXT NOT NULL,                  -- land_use_form | land_use_form_blank | land_use_applicant | disclosure_certification
    filing_date TEXT, measure_id TEXT, source_file TEXT NOT NULL, page_number INTEGER NOT NULL, verbatim_quote TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ownership_imports (
    source_file TEXT NOT NULL, row_number INTEGER NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL,
    PRIMARY KEY (source_file, row_number)
);
"""
PEOPLE = """
CREATE TABLE IF NOT EXISTS people_names (    -- everyone named in the structured records, one row per person and capacity
    name TEXT NOT NULL, last_name TEXT NOT NULL,
    person_key TEXT NOT NULL,                -- first and last name, lower case
    capacity TEXT NOT NULL,                  -- commissioner | official | official's spouse | appointee | business principal
                                             -- | campaign donor | land-use lawyer or witness | party to a sale | property owner,
                                             -- or a role a document states beside the name (boc_names.py): lawyer, speaker, applicant ...
    detail TEXT NOT NULL, source_file TEXT NOT NULL, page_number INTEGER, document_type TEXT NOT NULL,
    variant_of TEXT NOT NULL DEFAULT ''       -- person_key of the commoner name this one probably misspells or shortens
);
CREATE INDEX IF NOT EXISTS ix_people_key ON people_names(person_key);
CREATE INDEX IF NOT EXISTS ix_people_last ON people_names(last_name);
"""
SCHEMA += PEOPLE
DERIVED = ("people_names", "business_entities", "business_principals", "address_clusters", "ownership_filings")
OWNER_ROLES = ("owner_10pct_plus", "owner_under_10pct", "owner_pct_not_stated")
Role = Literal["owner_10pct_plus", "officer", "manager", "registered_agent", "dba_filer", "liquor_licensee",
               "deed_signatory", "fds_business_interest", "owner_under_10pct", "owner_pct_not_stated",
               "no_10pct_holder", "attorney", "associated"]
NOBODY = "nobody holds 10 percent or more"

# ---------------------------------------------------------------- names
_SUFFIX = {"LLC": r"L\.?\s?L\.?\s?C\.?|LIMITED LIABILITY COMPANY", "Corp": r"INC(?:ORPORATED)?\.?|CORP(?:ORATION)?\.?|P\.?C\.?|LTD\.?",
           "Partnership": r"L\.?L\.?P\.?|L\.?P\.?(?:-[IVX]+)?|PARTNERSHIP", "Trust": r"TRUST"}
_ANY_SUFFIX = r"(?:L\.?L\.?C\.?|L\.?L\.?P\.?|L\.?P\.?|P\.C\.|Inc\.?|Incorporated|Corp\.?|Corporation|Ltd\.?)(?![A-Za-z])"
_BUSINESS_WORD = re.compile(
    r"(?i)\b(?:llc|l\.l\.c|llp|l\.p|inc|corp|corporation|incorporated|company|co|ltd|trust|partners|partnership|properties|"
    r"realty|holdings?|associates|group|bank|investments?|enterprises|services|township|county|city|state|board|school|church|"
    r"club|post|association|foundation|university|hospital|health|markets?|entity|restaurant|grill|bar|pub|inn|tavern|"
    r"plan|estate|capital|industries|contractors|construction|auto|recycling|towing)\b|&|\d")


def entity_type(name: str) -> str | None:
    for kind, rx in _SUFFIX.items():
        if re.search(rf"(?i)(?:^|[\s,.])(?:{rx})\s*$", re.sub(r"\([^)]*\)", "", name).strip()):
            return kind
    return None


def normalize_name(name: str) -> str:
    """'O'Toole Scrivo, L.L.C. (counsel)' -> 'OTOOLE SCRIVO'. A trust keeps its word: 'X Trust' is not 'X'."""
    s = re.sub(r"\([^)]*\)", " ", name).upper().replace("&", " AND ")
    s = re.sub(r"['\u2019`]", "", s).strip(" .,")
    s = re.sub(r"^THE\s+", "", s)
    for kind in ("LLC", "Partnership", "Corp"):
        s = re.sub(rf"[\s,]+(?:{_SUFFIX[kind]})$", "", s.strip(" .,"))
    s = re.sub(r"[\s,]+(?:COMPANY|CO)\.?$", "", s.strip(" .,"))
    return re.sub(r"(?<= )1$", "I", " ".join(re.findall(r"[A-Z0-9]+", s)))      # OCR prints 'PB Nutclif I' with a 1


def is_person(name: str) -> bool:
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name)          # 'Pat Example (spouse of Sam Example)'
    words = [w for w in re.findall(r"[A-Za-z.'\u2019-]+", name) if w.strip(".")]
    return 2 <= len(words) <= 5 and not _BUSINESS_WORD.search(name)


def person_key(name: str) -> str:
    """First and last name, lower case: 'Gerard P. Tucci, Jr.' -> 'gerard tucci'. '' for anything but a person."""
    name = re.sub(r"\s*\([^)]*\)\s*$", "", name)
    bare = re.sub(r"(?i)[,\s]+(?:jr|sr|ii|iii|iv|esq|cpa|ms|mr|mrs|dr)\b\.?", "", name)
    w = re.findall(r"[a-z]+", re.sub(r"['\u2019]", "", bare).lower())
    return f"{w[0]} {w[-1]}" if len(w) > 1 and is_person(name) else ""


def owners_listed(name: str) -> list[str]:
    """The people in a tax list's owner field: 'EXAMPLE, PAT & JAMIE' -> ['PAT EXAMPLE', 'JAMIE EXAMPLE'], and the couple 'Pat & Jamie
    Example'. Any other name is kept as printed."""
    if (couple := re.fullmatch(r"(\w+) & (\w+) (\w+)", name.strip())) and not _BUSINESS_WORD.search(name.replace("&", "")):
        return [f"{couple[1]} {couple[3]}", f"{couple[2]} {couple[3]}"]
    m = re.fullmatch(r"([^,&]+),\s*([^,]+?)", name.strip())
    if not m or re.fullmatch(r"(?i)(?:jr|sr|ii|iii|iv|esq)\.?", m[2]):
        return [name]
    return [f"{g.strip()} {m[1].strip()}" for g in re.split(r"\s*(?:&|\band\b)\s*", m[2], flags=re.I) if g.strip()]


def split_people(name: str, role: str) -> list[str]:
    """'A B and C D' under a plural role ('owners', 'principals') is two people; a firm's name is never split."""
    if not re.search(r"(?i)owners|principals|members", role):
        return [name]
    parts = [p.strip() for p in re.split(r",\s+(?!(?:Jr|Sr|I{2,3})\b)|\s+and\s+", name) if p.strip()]
    return parts if all(is_person(p) for p in parts) else [name]


def role_of(words: str, pct: float | None, source_kind: str = "") -> tuple[Role, float | None]:
    """The role a record's words support, and the share. Nothing here turns an officer into an owner."""
    w = words.lower()
    each = re.search(r"(\d+(?:\.\d+)?)\s*(?:%|percent) each", w)
    pct = pct if pct is not None else float(each.group(1)) if each else None
    if "no shareholders" in w or "nonprofit" in w:
        return "no_10pct_holder", None
    if re.search(r"\bsole (?:member|owner|proprietor|shareholder)", w):
        return "owner_10pct_plus", 100.0
    if pct is not None:
        return ("owner_10pct_plus" if pct >= 10 else "owner_under_10pct"), pct
    if re.search(r"\bowners?\b|\bparent\b|\bmember of the owning\b", w):
        return "owner_pct_not_stated", None
    if source_kind == "county_register" and re.search(r"manag|president|member|officer", w):
        return "deed_signatory", None
    if re.search(r"managing member|\bmanager\b", w):
        return "manager", None
    if re.search(r"president|chief|officer|partner|principal|founder|secretary|treasurer|director", w):
        return "officer", None
    return "associated", None


# ---------------------------------------------------------------- addresses
_STREET = {"STREET": "ST", "AVENUE": "AVE", "ROAD": "RD", "BOULEVARD": "BLVD", "DRIVE": "DR", "PLACE": "PL", "LANE": "LN",
           "PARKWAY": "PKWY", "TURNPIKE": "TPKE", "HIGHWAY": "HWY", "PLAZA": "PLZ", "COURT": "CT", "TERRACE": "TER",
           "CIRCLE": "CIR", "SQUARE": "SQ", "CENTER": "CTR", "CENTRE": "CTR", "MOUNT": "MT", "EAST": "E", "WEST": "W",
           "NORTH": "N", "SOUTH": "S", "FIRST": "1ST", "SECOND": "2ND", "THIRD": "3RD"}
_WAYS = "ST|AVE|RD|BLVD|DR|PL|LN|PKWY|TPKE|HWY|PLZ|CT|TER|CIR|SQ|WAY|BROADWAY"


class Address(BaseModel):
    street: str                    # '777 TERRACE AVE' or 'PO BOX 295'
    unit: str = ""                 # 'STE 607', 'FL 2'
    place: str = ""                # 5-digit ZIP, or the town where no ZIP is printed

    @property
    def key(self) -> str:
        return " ".join(x for x in (self.street, self.unit, self.place) if x)


def normalize_address(raw: str) -> Address | None:
    """One form for one address: '777 Terrace Avenue, Suite 607, Hasbrouck Heights, New Jersey 07604' and
    '777 Terrace Ave. Ste 607 Hasbrouck Hts NJ 07604-1234' agree. None when there is no street number or P.O. box."""
    s = re.sub(r"[\u2018\u2019'`.]", "", (raw or "").upper().replace("NEW JERSEY", "NJ").replace("NEW YORK", "NY"))
    s = re.sub(r"\bA VENUE\b", "AVENUE", re.sub(r"\s+", " ", s))
    zips = re.findall(r"\b(\d{5})(?:-\d{4})?\b(?!\s*[A-Z]{3,})", s)
    zip5 = zips[-1] if zips else ""
    box = re.search(r"\bP\s?-?O\s?-?\s*BOX\s*#?\s*(\d+)", s)
    town = ""
    m = re.search(r"([A-Z][A-Z -]+?),?\s+(?:NJ|NY|PA|CT|IL)\b", s)
    if m:
        town = re.split(rf"\b(?:{_WAYS}|{'|'.join(_STREET)}|SUITE|STE|FLOOR|FL|UNIT)\b", m.group(1))[-1].strip(" -")
    if box:
        return Address(street=f"PO BOX {box.group(1)}", place=zip5 or town)
    s = re.sub(r"[^A-Z0-9#/ -]", " ", s)
    words = " ".join(_STREET.get(w, w) for w in s.split())
    hit = re.search(rf"\b(\d+[A-Z]?(?:\s?-\s?\d+)?) ((?:[A-Z0-9]+ ){{0,4}}?(?:{_WAYS}))\b(?: ([NSEW])\b)?|\b(\d+) ((?:ROUTE|RT|US HWY) \d+)\b", words)
    if not hit:
        return None
    street = f"{hit.group(1)} {hit.group(2)}" if hit.group(1) else f"{hit.group(4)} {hit.group(5)}"
    unit = re.search(r"\b(?:SUITE|STE|UNIT|RM|ROOM) ?#? ?([A-Z]?-?\d+[A-Z]?|[A-Z])\b", words)
    floor = re.search(r"\b(\d+)(?:ST|ND|RD|TH) (?:FLOOR|FL)\b", words)
    u = f"STE {unit.group(1)}" if unit else f"FL {floor.group(1)}" if floor else ""
    return Address(street=re.sub(r"\s?-\s?", "-", street), unit=u, place=zip5 or town)


# ---------------------------------------------------------------- the book the rebuild fills
class Principal(BaseModel):
    entity_id: str
    person_or_parent_entity_name: str = Field(min_length=2)
    role: Role
    ownership_pct: float | None = Field(default=None, ge=0, le=100)
    effective_date: str | None = None
    source_file: str
    page_number: int | None = None
    verbatim_quote: str = Field(min_length=2)
    document_type: Literal["township_record", "outside_record"]
    principal_kind: Literal["person", "entity", "none"]
    principal_entity_id: str | None = None
    basis: Literal["hand-read", "read by program", "imported"]
    url: str = ""


class Book:
    """Collects entities, principals and addresses, and joins the spellings of one name."""

    def __init__(self) -> None:
        self.entities: dict[str, dict] = {}
        self.by_key: dict[str, list[str]] = defaultdict(list)
        self.principals: list[Principal] = []
        self.addresses: list[dict] = []
        self.filings: list[dict] = []

    def near(self, key: str, kind: str | None) -> str | None:
        """An entity on file that a scanned spelling stands for: all but a letter or two the same ('Cowan's Crafto'), or
        cut short ('Columbian Club of Nut'). Digits must agree, and an LLC never joins an Inc."""
        if len(key) < 10:
            return None
        for other, ids in self.by_key.items():
            if len(other) < 10 or re.sub(r"\D", "", other) != re.sub(r"\D", "", key):
                continue
            if other.startswith(key) or key.startswith(other) or difflib.SequenceMatcher(None, other, key).ratio() >= 0.93:
                for eid in ids:
                    have = self.entities[eid]["entity_type"]
                    if not kind or not have or have == kind:
                        return eid
        return None

    def entity(self, name: str, source: str, kind: str | None = None, scanned: bool = False, **facts: str | None) -> str:
        """The id for a name, made on first sight. A name printed without 'LLC' or 'Inc.' joins the first that has one.
        ``scanned``: the name was read by program from a scan, so a near spelling on file is the same business."""
        name = re.sub(r"\s+", " ", name).strip(" ,;")
        norm, kind = normalize_name(name), kind or entity_type(name)
        key = norm.replace(" ", "")                      # OCR splits words: 'W oodcroft Steakhouse'
        if not key:
            raise ValueError(f"no name in {name!r}")
        found = None
        for eid in self.by_key[key]:
            have = self.entities[eid]["entity_type"]
            if not kind or not have or have == kind:
                found = eid
                break
        if not found and scanned:
            found = self.near(key, kind)
        if not found:
            found = key.lower() + (f"-{(kind or 'x').lower()}" if self.by_key[key] else "")
            self.by_key[key].append(found)
            self.entities[found] = dict(entity_id=found, legal_name=re.sub(r"\s*\([^)]*\)\s*$", "", name), normalized_name=norm,
                                        entity_type=kind, nj_dores_id=None, status=None, formation_date=None,
                                        registered_agent=None, primary_address=None, mailing_address=None, source_type=source)
        e = self.entities[found]
        if kind and not e["entity_type"]:
            e["entity_type"], e["legal_name"] = kind, re.sub(r"\s*\([^)]*\)\s*$", "", name)
        if e["source_type"] != source:
            e["source_type"] = "both"
        for k, v in facts.items():
            if v:
                e[k] = v
        return found

    def principal(self, eid: str, name: str, role: Role, source: str, **kw) -> None:
        name = re.sub(r"\s+", " ", name).strip(" ,;")
        kind = "none" if role == "no_10pct_holder" else "person" if is_person(name) else "entity"
        pid = self.entity(name, source, scanned=kw.get("basis") == "read by program") if kind == "entity" else None
        if pid != eid:
            self.principals.append(Principal(entity_id=eid, person_or_parent_entity_name=name, role=role, document_type=source,
                                             principal_kind=kind, principal_entity_id=pid, **kw))

    def on_record(self, eid: str, name: str, role: str) -> bool:
        """Is a near spelling already there in that role? (OCR reads 'Carol L. LoCurcio' as 'Cafol L. Locurcio'.)"""
        return any(p.entity_id == eid and (p.role == role or {p.role, role} <= set(OWNER_ROLES)) and difflib.SequenceMatcher(
            None, p.person_or_parent_entity_name.lower(), name.lower()).ratio() > 0.8 for p in self.principals)

    def address(self, eid: str | None, name: str, raw: str, member_kind: str, source: str, src: str, page: int | None,
                quote: str) -> None:
        a = normalize_address(raw)
        if a and a.place:
            self.addresses.append(dict(entity_id=eid, name=name, raw=raw.strip(" ,;"), a=a, member_kind=member_kind,
                                       document_type=source, source_file=src, page_number=page, quote=quote))
            e = self.entities.get(eid or "")
            if e and not e["primary_address"] and member_kind == "business":
                e["primary_address"] = raw.strip(" ,;")


def _flat(t: str | None) -> str:
    return re.sub(r"\s+", " ", t or "").strip()


def _first_line(m: re.Match) -> str:
    return _flat(m.group(0))[:300]


# ---------------------------------------------------------------- 1. rows already read by hand
_TOWNSHIP_KINDS = {"township_record", "testimony", "land_use_application"}


def _from_reference(conn: sqlite3.Connection, book: Book) -> None:
    have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    if "business_owners" in have:
        for biz, name, role, pct, as_of, kind, src, url, page, quote in conn.execute(
                "SELECT business, name, role, percent, as_of, source_kind, source, url, page_number, quote FROM business_owners"):
            source = "township_record" if kind in _TOWNSHIP_KINDS else "outside_record"
            eid = book.entity(biz, source)
            if not name or role.startswith("care-of"):
                continue
            r, p = role_of(f"{role} {name if 'no shareholders' in name else ''}", pct, kind)
            for one in split_people(name, role):
                book.principal(eid, NOBODY if r == "no_10pct_holder" else one, r, source, ownership_pct=p, effective_date=as_of,
                               source_file=src, page_number=page, verbatim_quote=quote, basis="hand-read", url=url or "")
    if "property_deals" in have:
        for seller, signed, buyer, day, kind, src, page, quote in conn.execute(
                "SELECT seller, seller_signed_by, buyer, event_date, source_kind, source, page_number, quote FROM property_deals"):
            source = "township_record" if kind in _TOWNSHIP_KINDS else "outside_record"
            for party in (seller, buyer):
                for one in re.split(r"\s+and\s+(?=[\dA-Z])", party):
                    if entity_type(one):
                        book.entity(one, source)
            who, _, title = signed.partition(",")
            sellers = [s for s in re.split(r"\s+and\s+(?=[\dA-Z])", seller) if entity_type(s)]
            if who and is_person(who) and sellers and not seller.startswith("Township"):
                for s in sellers:
                    eid = book.entity(s, source)
                    if not book.on_record(eid, who, "deed_signatory"):
                        book.principal(eid, who, "deed_signatory", source, effective_date=day, source_file=src, page_number=page,
                                       verbatim_quote=f"{who},{title}", basis="hand-read")
    if "licence_transfers" in have:
        for day, no, seller, st, buyer, bt, src, page, quote in conn.execute(
                "SELECT meeting_date, licence_no, seller, seller_trade_name, buyer, buyer_trade_name, source_file, page_number, "
                "quote FROM licence_transfers"):
            for legal, trade in ((seller, st), (buyer, bt)):
                eid = book.entity(legal, "township_record")
                if trade and normalize_name(trade) != normalize_name(legal):
                    did = book.entity(trade, "township_record", "DBA")
                    book.principal(did, legal, "liquor_licensee", "township_record", effective_date=day, source_file=src,
                                   page_number=page, verbatim_quote=quote, basis="hand-read")
    if "vendor_totals" in have:
        for (vendor,) in conn.execute("SELECT vendor FROM vendor_totals WHERE kind = 'seller'"):
            book.entity(vendor, "township_record")
    if "land_use_appearances" in have:
        for person, firm, src, page, quote, day in conn.execute(
                "SELECT a.person, a.firm, a.source_file, a.page_number, a.quote, d.meeting_date FROM land_use_appearances a LEFT JOIN "
                "processed_files d ON d.source_file = a.source_file WHERE a.person IS NOT NULL AND a.firm IS NOT NULL AND a.role LIKE '%lawyer%'"):
            eid = book.entity(firm, "township_record")
            if is_person(person) and not book.on_record(eid, person, "attorney"):
                book.principal(eid, person, "attorney", "township_record", effective_date=day, source_file=src, page_number=page,
                               verbatim_quote=quote, basis="hand-read")


# ---------------------------------------------------------------- 2. forms under N.J.S.A. 40:55D-48.1 and 52:25-24.2
_FORM = re.compile(r"(?i)40:55\s?[D0o]\s?-?\s?48\.[1lI]|52:\s?25-24\.?2")
_FORM_ROW = re.compile(r"(?im)^\s*Name:?[ \t]+(?P<name>[A-Z][^\n]*?)[ \t]+Add?ress[ \t:]*(?P<addr>[^\n]*?)[ \t]*Interest[ _:]*(?P<pct>\d{1,3}(?:\.\d+)?)\s*%")
_N = r"(?:[\w,&' -]|\.(?! [A-Z][a-z]{2}))"       # letters of a name; '. Bau...' starts a new sentence
_OWNS = re.compile(rf"(?P<owner>[A-Z]{_N}{{3,90}}?) owns (?P<pct>\d{{1,3}}(?:\.\d+)?)\s?% (?:of the )?(?:membership )?interest in (?P<ent>[A-Z]{_N}{{3,80}}?(?:LLC|L\.L\.C\.|L\.P\.|LP|Inc\.|Partnership))")
_ENTIRELY = re.compile(rf"(?P<ent>[A-Z]{_N}{{3,90}}?),?(?: the Applicant,)? is (?:entirely|wholly|100% )\s?-?owned by (?P<owner>[A-Z]{_N}{{3,90}}?(?:LLC|L\.L\.C\.|L\.P\.(?:-[IVX]+)?|Partnership[\w -]{{0,12}}|Inc\.|Trust|(?<=[a-z]{{3}})))\s?(?:\.(?=\s|$)|$)")
_NO_HOLDER = re.compile(r"There are no individuals or entities who own 10% or more of the interest in (?P<ent>[A-Z][\w.,&' -]{3,90}?)\.(?=\s|$)")
_NONE_ON_FORM = re.compile(r"(?i)No (?:share|stock)holder owns 10% or more[^.\n]{0,60}|has no owners or members|is not owned by any natural persons?")
_APPLICANT = re.compile(r"(?im)APPLICANT[^\n]{0,25}\n\s*Name:?\s+(?P<name>[^\n]{3,110})(?:\n\s*Address[;:]?\s+(?P<addr>[^\n]{5,120}))?")


def parse_chain(text: str) -> list[tuple[str, str, float | None, str]]:
    """(business, owner, percent, words) for the sentences a rider uses, up every tier it lists. An owner of '' means the
    rider says nobody holds 10 percent. Lines are joined first: riders wrap mid-sentence."""
    t, out = _flat(text), []
    t = re.sub(r"(?:^|(?<=\. ))(?:Item )?\d+\.\s", "", t)
    for m in _ENTIRELY.finditer(t):
        out.append((m["ent"], m["owner"], 100.0, m.group(0)))
    for m in _OWNS.finditer(t):
        out.append((m["ent"], m["owner"], float(m["pct"]), m.group(0)))
    for m in _NO_HOLDER.finditer(t):
        out.append((m["ent"], "", None, m.group(0)))
    return [(e.strip(" ,"), re.sub(r"^.*(?<=\. )", "", o).strip(" ,"), p, q) for e, o, p, q in out]


def _legal(raw: str) -> str:
    """Cut the scanner's noise after 'LLC' or 'Inc.': 'Diamond Springs Real Estate Investment, LLC. ? pee'."""
    m = re.match(rf"(.+?\b{_ANY_SUFFIX})", raw)
    return (m.group(1) if m else raw).strip(" |,")


def _from_forms(conn: sqlite3.Connection, book: Book, stats: dict) -> None:
    pages = defaultdict(list)
    for src, page, text, day in conn.execute(
            "SELECT p.source_file, p.page_number, p.text, d.meeting_date FROM pages p JOIN processed_files d USING (source_file) "
            "WHERE d.document_type IN ('planning_board', 'other_board', 'resolution', 'minutes') AND p.source_file IN (SELECT "
            "source_file FROM pages WHERE text LIKE '%48.%' AND text LIKE '%10%' OR text LIKE '%52:25-24%' OR text LIKE '%owned by%')"):
        pages[src].append((page, text or "", day))
    for src, rows in pages.items():
        rows.sort()
        applicant, addr, raw_name = None, None, ""
        if any(_FORM.search(t) for _, t, _ in rows):
            for page, text, day in rows:
                m = _APPLICANT.search(text)
                if m and applicant is None and not re.match(r"(?i)address|telephone", m["name"]):
                    applicant, addr, raw_name = _legal(m["name"]), (m["addr"], page), m["name"]
        two = bool(raw_name and len(re.findall(rf"\b{_ANY_SUFFIX}", raw_name)) > 1)
        eid = None
        by_hand = {p.page_number: p.entity_id for p in book.principals if p.source_file == src and p.basis == "hand-read"}
        if applicant and (not re.match(r"[A-Z0-9]", applicant) or re.search(r"(?i)\besq", raw_name)):
            applicant = None                             # the scanner garbled it, or the lawyer's name stands there
        if applicant and entity_type(applicant):
            app = book.entity(applicant, "township_record", scanned=True)
            if addr and addr[0]:
                book.address(app, applicant, addr[0], "business", "township_record", src, addr[1], _flat(addr[0]))
            eid = None if by_hand else app
        for page, text, day in rows:
            for ent, owner, pct, words in parse_chain(text):
                if not entity_type(ent) or (owner and not (entity_type(owner) or is_person(owner) or "Partnership" in owner)):
                    continue
                e = book.entity(ent, "township_record")
                role: Role = "no_10pct_holder" if not owner else role_of("owner", pct)[0]
                if not book.on_record(e, owner or NOBODY, role):
                    book.principal(e, owner or NOBODY, role, "township_record", ownership_pct=pct, effective_date=day, source_file=src,
                                   page_number=page, verbatim_quote=words, basis="read by program")
            form = _FORM.search(text)
            none = _NONE_ON_FORM.search(text) if form or "Business Entity Disclosure" in text else None
            if form and page in by_hand and _FORM_ROW.search(text):
                book.filings.append(dict(entity_id=by_hand[page], kind="land_use_form", filing_date=day, measure_id=None,
                                         source_file=src, page_number=page, verbatim_quote=form.group(0)))
                continue
            if not (form or none) or not eid or two:
                continue
            filled = False
            for m in _FORM_ROW.finditer(text):
                filled, pct = True, float(m["pct"])
                who = m["name"].strip(" _.:")
                if len(who) > 4 and pct <= 100 and not book.on_record(eid, who, "owner_10pct_plus"):
                    book.principal(eid, who, role_of("owner", pct)[0], "township_record", ownership_pct=pct, effective_date=day,
                                   source_file=src, page_number=page, verbatim_quote=_first_line(m), basis="read by program")
            for m in re.finditer(r"(?m)^(?P<name>[A-Z][A-Za-z&.' -]{4,60}?) \d+ [^\n]{8,80}? (?P<pct>\d{2,3})%\s*$", text if form else ""):
                filled = True
                if not book.on_record(eid, m["name"], "owner_10pct_plus"):
                    book.principal(eid, m["name"], "owner_10pct_plus", "township_record", ownership_pct=float(m["pct"]), effective_date=day,
                                   source_file=src, page_number=page, verbatim_quote=_first_line(m), basis="read by program")
            if none:
                filled = True
                if not book.on_record(eid, NOBODY, "no_10pct_holder"):
                    book.principal(eid, NOBODY, "no_10pct_holder", "township_record", effective_date=day, source_file=src, page_number=page,
                                   verbatim_quote=_flat(none.group(0)), basis="read by program")
            if form and re.search(r"(?i)disclosure\s+statement", text):
                filled = filled or bool(re.search(r"(?i)see (?:rider|attach)|entirely owned|owns \d", text))
                book.filings.append(dict(entity_id=eid, kind="land_use_form" if filled else "land_use_form_blank", filing_date=day,
                                         measure_id=None, source_file=src, page_number=page, verbatim_quote=form.group(0)))
                stats["forms_read"] = stats.get("forms_read", 0) + 1


# ---------------------------------------------------------------- 3. resolutions: licences, trade names, agents, certifications
_LICENCE = re.compile(r"(?m)^\s*0716-\s?(?P<a>\d\s?\d)-\s?(?P<b>\d{3})-\s?(?P<c>\d{3})\s*\*?\s*(?P<rest>[A-Z][^\n]{4,140})(?:\n\s*(?:T/A|TIA|T/a|t/a)\s+(?P<ta>[^\n]{3,70}))?")
_AGENT = re.compile(r"(?P<ent>[A-Z][\w.&,' -]{2,60}?" + _ANY_SUFFIX + r"),?\s*\((?:R|r)egistered (?:A|a)gent:?\s*(?P<who>[A-Z][A-Za-z.' -]{4,40})\)")
_TRADING = re.compile(r"(?P<ent>(?:[A-Z][\w.&'-]*,? ){1,5}" + _ANY_SUFFIX + r"),? ?(?:T/A|t/a|d/b/a|D/B/A|trading as) (?P<ta>[A-Z][\w&'.-]*(?: (?:[A-Z&][\w&'.-]*|of|and|the)){0,5})")
_CERTIFIED = re.compile(r"(?P<who>[A-Z][\w.,&' -]{2,110}?),? (?:has|have) completed(?: and submitted)? a (?:Business Entity Disclosure Certif|business entity disclosure certif|Business Disclosure Entity Certif)\w+[^.;]{0,230}")
_FIRM_AT = re.compile(r"(?P<who>[A-Z](?:(?!\s\d{1,2}\.\s?[A-Z])[\w.&,' -]){2,70}?" + _ANY_SUFFIX + r"),? (?:(?:with )?(?:offices |located |an office )?(?:of|at|in) )?(?P<addr>(?:\d+[A-Z]?(?:-\d+)? [A-Z][\w.' -]{2,40}|P\.?O\.? ?[Bb]ox \d+)(?:(?!\s\d{1,2}\.\s?[A-Z])[^;:()]){0,70}?(?:NJ|N\.J\.|New Jersey|NY|New York|PA)\.? ?\d{5})")
_RES_NO = re.compile(r"\bNo\.?\s*(\d{1,3}[A-Z]?)\s?-\s?(\d\d)\b")
_LEAD = re.compile(r"(?i)^.*\b(?:whereas'?,?|wl-iereas,?|address of company|transfer|appoint|refund|bid was|applicant is|bidders,|when|with|from|awarded to|to|that|by|between|offices? of|firm of|resolved,?|and(?= [A-Z][\w ,.&']+(?:LLC|Inc|Corp)))\s+(?=[A-Z0-9])")
_NOT_TRADE = re.compile(r"(?i)\s*\b(?:Consumption|Distribution|Plenary|Club) Licen.*$|\s+(?:Avenue|Street)\s*$|\s+(?:Plenary Retail|has submitted|located|liquor license|and|EP|DBA|TO(?= [A-Z]|$)|to|Suite|\(Inactive|(?:Janu|Febru)ary|August)\b(?! (?:Grill|Bistro|Spa|Towing|Cocktails|Spirits)).*$")


def _firm(raw: str) -> str:
    """The firm at the end of a phrase: 'WHEREAS, the law offices of Scarinci and Hollenbeck, LLC' -> 'Scarinci ...'."""
    s = re.sub(r"(?i)^(?:the|attorneys?)\s+(?:law\s+)?(?:firm\s+)?", "", _LEAD.sub("", raw)).strip(" ,-")
    s = re.sub(r"^(?:of|firm|finn),?\s*(?=[A-Zl])", "", re.sub(r"^A (?=[A-Z][a-z]+ [A-Z])", "", s))
    s = re.sub(r"^l(?=[a-z])", "I", s)                                         # 'lnglesino' is Inglesino
    s = re.split(r",? \d+ [A-Z]|,? (?:DBA|d/b/a|T/A|TIA)\b|,? the firm$|,? a Nutley resident", s)[0]
    s = re.sub(rf"^.*\b{_ANY_SUFFIX},? (?=[A-Z].*\b{_ANY_SUFFIX}$)", "", s)     # two firms run together: the last
    who, _, rest = s.partition(" of ")
    if rest and is_person(re.sub(r"(?i),?\s*(?:jr|esq|aicp|p\.p)\b\.?", "", who).strip(" ,.")):
        s = re.sub(r"(?i)^the (?:law )?(?:firm|finn) of ", "", rest)            # 'John Example of Example Planning'
    s = re.sub(r"^.*\boflnglesino", "Inglesino", re.sub(r"^.*\bNJ \d{5} \d\. ", "", s))
    for wrong, right in _SCANNED_AS.items():
        s = s.replace(wrong, right)
    return s.strip(" ,-")


# scanner misreadings of firms printed correctly elsewhere in the same records
_SCANNED_AS = {"Milleniurn": "Millennium", "Vith Hendrlcks": "Hendricks", "Rudennan": "Ruderman", "GovDelive1y": "GovDelivery",
               "Pearhnau": "Pearlman", "LIB Water": "UB Water", "Tree Plus": "Trees Plus", "ofNew": "of New", "Jo-Kao": "Jo-Ka",
               "Crafto": "Craft", "W oodcroft": "Woodcroft", "Woodcraft": "Woodcroft", "JIGG": "JJGG",
               "Ilarmon": "Harmon",
               "Nutley Town Center Urban": "Nutley Town Center Redevelopers Urban"}   # the board's papers shorten it
_GENERIC = {"GRILL", "NUTLEY", "FIBER", "COMPANY", "CONSULTING", "HOLLENBECK", "WYCISKALA AND TAYLOR", "PHOENIX", "KLEIN",
            "MS BARTLETT", "PASSAIC AVENUE PLENARY RETAIL", "NICOLETTE AUTO BODY WORKS TWIN", "SON GENERAL CONSTRUCTION",
            "TERMS", "URBAN STUDIOS", "WASTE SOLUTIONS", "FIRM", "NEW JERSEY", "NUTLEY NEW JERSEY", "SONS", "SIDING",
            "WATER SERVICE", "WORLD WAR II", "SON GENERAL CONTRACTIN", "SON GENERAL CONTRACTING"}       # what is left when a scan loses the front of a name


def _usable(firm: str) -> bool:
    n = normalize_name(firm)
    return len(n) > 3 and n not in _GENERIC and bool(re.match(r"[A-Z0-9]", firm)) and not re.search(
        r"(?i)township|principal offices|, suite|resolution|check number|retail consumption", firm)


def licence_rows(text: str) -> list[tuple[str, str, str, str, str]]:
    """(licence number, licensee, trade name, premises, words) from a renewal resolution's table."""
    out = []
    for m in _LICENCE.finditer(text):
        no = "0716-" + "-".join(re.sub(r"\s", "", m[k]) for k in "abc")
        rest = _flat(m["rest"])
        cut = re.match(rf"(.+?\b{_ANY_SUFFIX})(.*)$", rest) or re.match(r"(.+?)(?=\s\d[\d-]*\s+(?:[NSEW]\w* )?[A-Z])(.*)$", rest)
        if not cut:
            continue
        ta = _NOT_TRADE.sub("", _NOT_TRADE.sub("", _flat(m["ta"] or ""))).strip(" ,")
        prem = re.sub(r"\s*(?:Plenary|Club Lic).*$", "", cut.group(2)).strip(" ,")
        out.append((no, cut.group(1).strip(), ta, prem, _flat(m.group(0))))
    return out


def _from_resolutions(conn: sqlite3.Connection, book: Book, stats: dict) -> None:
    licences: dict[tuple[str, str], tuple] = {}
    certs: dict[tuple[str, str], dict] = {}
    seen_addr: set[tuple[str, str]] = set()
    named: dict[tuple[str, str, str], tuple] = {}
    for src, page, text, day, kind in conn.execute(
            "SELECT p.source_file, p.page_number, p.text, d.meeting_date, d.document_type FROM pages p JOIN processed_files d "
            "USING (source_file) WHERE d.document_type IN ('resolution', 'minutes', 'agenda') AND p.text IS NOT NULL "
            "ORDER BY d.document_type = 'resolution' DESC, d.meeting_date"):
        if "0716-" in text and kind == "resolution":
            for no, legal, trade, prem, words in licence_rows(text):
                licences[(normalize_name(legal), normalize_name(trade))] = (no, legal, trade, prem, words, src, page, day)
        t = None
        if "gistered Agent" in text or "gistered agent" in text:
            t = _flat(text)
            for m in _AGENT.finditer(t):
                firm = re.sub(r"^.*0716-[\d-]+ ", "", _firm(m["ent"]))
                if _usable(firm):
                    named.setdefault((firm, m["who"].strip(), "registered_agent"), (src, page, day, m.group(0)))
        if kind != "minutes" and "0716-" not in text and re.search(r"(?i)t/a|d/b/a|trading as", text):
            t = t or _flat(text)
            for m in _TRADING.finditer(t):
                ta = _NOT_TRADE.sub("", m["ta"]).strip(" ,.")
                firm = _firm(m["ent"])
                if normalize_name(ta) not in ("", "NUTLEY", normalize_name(firm)) and _usable(firm) and not re.search(rf"\b{_ANY_SUFFIX}", ta):
                    named.setdefault((ta, firm, "dba_filer"), (src, page, day, m.group(0)))
        if re.search(r"(?i)disclosure\s+(?:entity\s+)?certif", text):
            t = t or _flat(text)
            for m in _CERTIFIED.finditer(t):
                who = re.sub(r"(?i),?\s+Certified Public Account.*$|^(?:said|the)\s+(?:corporation|firm)$", "", _firm(m["who"]))
                nos = {f"RES {int(re.sub(r'[^0-9]', '', a))}-{b}" for a, b in _RES_NO.findall(text)}
                if _usable(who) and day:
                    certs.setdefault((normalize_name(who).replace(" ", ""), day), dict(
                        name=who, kind="disclosure_certification", filing_date=day, measure_id=nos.pop() if len(nos) == 1 and kind == "resolution" else None,
                        source_file=src, page_number=page, verbatim_quote=m.group(0)))
        if kind != "agenda" and re.search(r"\d{5}", text):
            t = t or _flat(text)
            for m in _FIRM_AT.finditer(t):
                if re.search(r"\s\d{1,2}\.\s?[A-Z]", m["addr"]):
                    continue                              # ran on into the next bidder of a numbered list
                firm, a = _firm(m["who"]), normalize_address(m["addr"])
                k = (normalize_name(firm).replace(" ", ""), a.key if a else "")
                if a and _usable(firm) and k not in seen_addr and entity_type(firm):
                    seen_addr.add(k)
                    book.address(book.entity(firm, "township_record", scanned=True), firm, m["addr"], "business", "township_record", src, page, m.group(0)[-240:])
    for no, legal, trade, prem, words, src, page, day in licences.values():
        legal = re.sub(r"\s+T/A$", "", legal)
        for wrong, right in _SCANNED_AS.items():
            legal, trade = legal.replace(wrong, right), trade.replace(wrong, right)
        eid = book.entity(legal, "township_record", scanned=True)
        if prem:
            book.address(eid, legal, prem + ", Nutley, NJ 07110", "licensee", "township_record", src, page, words)
        if trade and normalize_name(trade) != normalize_name(legal):
            did = book.entity(trade, "township_record", "DBA", scanned=True)
            book.principals = [p for p in book.principals if not (p.entity_id == did and p.role == "liquor_licensee"
                                                                  and p.principal_entity_id == eid)]
            book.principal(did, legal, "liquor_licensee", "township_record", effective_date=day, source_file=src, page_number=page,
                           verbatim_quote=words, basis="read by program")
    for (a, b, role), (src, page, day, words) in named.items():
        eid = book.entity(a, "township_record", "DBA" if role == "dba_filer" else None, scanned=True)
        if not any(p.entity_id == eid and normalize_name(p.person_or_parent_entity_name) == normalize_name(b) for p in book.principals):
            book.principal(eid, b, role, "township_record", effective_date=day, source_file=src, page_number=page, verbatim_quote=words,
                           basis="read by program")
        if role == "registered_agent":
            book.entities[eid]["registered_agent"] = b
    keys = sorted(book.by_key, key=len)
    for (key, _), f in certs.items():
        whole = key if key in book.by_key else next((k for k in keys if len(key) >= 8 and k.startswith(key)), None)
        eid = book.by_key[whole][0] if whole and book.by_key[whole] else book.entity(f["name"], "township_record", scanned=True)
        book.filings.append({"entity_id": eid, **{k: v for k, v in f.items() if k != "name"}})
    stats["licensees"], stats["certifications"] = len(licences), len(certs)


_APPLIED = (re.compile(r"(?:Applicant|APPLICANT)(?:'s Name)?(?: is| was)?[:, -]{1,4}(?P<ent>[A-Z0-9][\w.&' ]{2,50}?,? ?" + _ANY_SUFFIX + ")"),
            re.compile(r"(?P<ent>[A-Z0-9][\w.&' ]{2,50}?,? ?" + _ANY_SUFFIX + r"),? ?\(?(?:the|as)? ?[\"\u201c]?Applicant\b"))
_NOT_APPLICANT = re.compile(r"(?i)counsel|attorney|di ?biasi|\bp\.c\.|legal notice|^(?:this firm|treasurer|mr|ms|mrs|on behalf)\b")


def _from_applicants(conn: sqlite3.Connection, book: Book, stats: dict) -> None:
    """Companies the Planning and Zoning Boards' papers call the applicant: one filing per company, its latest page."""
    found: dict[str, dict] = {}
    for src, page, text, day in conn.execute(
            "SELECT p.source_file, p.page_number, p.text, d.meeting_date FROM pages p JOIN processed_files d USING (source_file) WHERE "
            "d.document_type IN ('planning_board', 'other_board') AND p.text LIKE '%pplicant%' ORDER BY d.meeting_date"):
        t = _flat(text)
        for rx in _APPLIED:
            for m in rx.finditer(t):
                name = re.sub(r"^(?:.*\b(?:represents|SHEET TITLE|Name)\s+)", "", m["ent"]).strip()
                name = re.sub(r"(?<=[a-z,])(?=(?:LLC|Inc))", " ", re.sub(r"(?<=[a-z.])(?=[A-Z][a-z])", " ", name))
                for wrong, right in _SCANNED_AS.items():
                    name = name.replace(wrong, right)
                if _usable(name) and not _NOT_APPLICANT.search(name):
                    eid = book.entity(name, "township_record", scanned=True)
                    found[eid] = dict(entity_id=eid, kind="land_use_applicant", filing_date=day, measure_id=None, source_file=src,
                                      page_number=page, verbatim_quote=m.group(0))
    book.filings += found.values()
    stats["applicants"] = len(found)


# ---------------------------------------------------------------- 4. officials' disclosures (an outside record)
def _from_disclosures(conn: sqlite3.Connection, book: Book) -> None:
    done = set()
    for name, whose, filer, spouse, year, file, page in conn.execute(
            "SELECT i.name, i.whose, s.filer, s.spouse_name, s.year_of_service, s.file_name, i.page_number FROM disclosure_items i JOIN "
            "disclosure_statements s USING (fds_id) WHERE i.section = 'D' AND i.none_reported = 0 AND i.name <> '' "
            "ORDER BY s.year_of_service DESC"):
        filer = re.sub(r"(?i)[\s\d]+$|\s+(?:ms|mrs|mr)\.?$", "", filer).strip()
        filer = filer.title() if filer.islower() or filer.isupper() else filer
        who = {"Spouse": f"{spouse or 'Spouse'} (spouse of {filer})", "Dependent": ""}.get(whose, filer)
        if not who or is_person(name) or not normalize_name(name) or (normalize_name(name), who.lower()) in done:
            continue
        done.add((normalize_name(name), who.lower()))
        legal, _, trade = re.sub(r"(?i)\s+(?:dba|d/b/a|t/a)\s+", "|", name).partition("|")
        eid = book.entity(legal, "outside_record")
        if trade:
            book.principal(book.entity(trade, "outside_record", "DBA"), legal, "dba_filer", "outside_record", effective_date=f"{year}-01-01",
                           source_file=file, page_number=page, verbatim_quote=name, basis="read by program")
        book.principals.append(Principal(entity_id=eid, person_or_parent_entity_name=who, role="fds_business_interest",
                                         effective_date=f"{year}-01-01", source_file=file, page_number=page, verbatim_quote=name,
                                         document_type="outside_record", principal_kind="person", basis="read by program"))


# ---------------------------------------------------------------- 5. files the user downloads (offline)
NUTLEY = "0716"                    # Essex County (07), Nutley Township (16), in licence numbers and in MOD-IV
_COLUMNS: dict[str, dict[str, str]] = {   # field -> pattern for the column heading
    "dores": {"name": r"^(?:business|entity|company)? ?(?:entity )?name$|^business name|^name of business", "id": r"(?:entity|business) ?(?:id|number|no)|^id$",
              "type": r"^(?:entity |business |filing )?type", "status": r"status", "formed": r"(?:formation|incorp|filing|filed|formed|registration).*date|^date (?:formed|filed)",
              "agent": r"^(?:registered )?agent(?: name)?$", "agent_addr": r"agent.*(?:addr|office)|registered office",
              "addr": r"^(?:main |principal |primary )?business address|^main address|^address$", "mail": r"mailing", "who": r"(?:principal|officer|member|manager|director|associated).*name|^principals?$|^officers?$|^associated names?$",
              "title": r"title|^role|principal type", "pct": r"percent|ownership|interest|%"},
    "elec_be": {"name": r"business.*name|^name$|^filer", "addr": r"^(?:business )?address", "year": r"year", "who": r"(?:officer|partner|principal|owner|contributor|individual).*name|^contributor$",
                "title": r"relationship|title|position", "pct": r"percent|%", "public": r"public entity|agency|government", "amount": r"contract.*(?:amount|value)",
                "recipient": r"recipient|candidate|committee", "gift": r"contribution.*amount", "gift_date": r"contribution.*date"},
    "dba": {"name": r"trade ?name|business name|^dba|alternate name", "who": r"owner|filer|registrant|applicant|conducted by|^name$", "addr": r"business address|^address",
            "formed": r"(?:filing|filed|recorded).*date|^date", "id": r"(?:file|instrument|certificate|document).*(?:no|number|#)"},
    "abc": {"id": r"licen[sc]e.*(?:no|num|#)|^licen[sc]e$", "name": r"licensee.*name|^licensee$|corporate name|^name$", "trade": r"trade|t/a|dba", "addr": r"address|street|premises",
            "town": r"^city|municipality", "zip": r"zip", "status": r"status", "agent": r"agent"},
    "modiv": {"muni": r"(?:district|muni).*(?:code|cd|#)|^(?:district|muni|pcl_mun|cd_code)$", "block": r"block", "lot": r"^(?:pcl_?)?lot$|property lot", "class": r"class", "loc": r"prop.*loc|location|property address",
              "name": r"owner.*name|^owner$", "street": r"owner.*(?:street|address|addr)|mailing.*(?:street|address)|st_address|street address",
              "city": r"city", "zip": r"zip"},
}
_NEEDED = {"dores": ("name",), "elec_be": ("name",), "dba": ("name", "who"), "abc": ("id", "name"), "modiv": ("name", "street", "block")}
_TITLES = {"dores": "NJ DORES business entity export", "elec_be": "NJ ELEC Business Entity Annual Statement (Form BE) export",
           "dba": "Essex County Clerk trade name records", "abc": "NJ ABC retail licensee listing (Nutley rows)",
           "modiv": "NJ MOD-IV property list (Nutley rows)"}
_PRIVATE_COL = re.compile(r"(?i)(?:officer|principal|owner|member|contributor|partner|registrant|filer).*(?:addr|street|city|state|zip|phone|e-?mail)|ssn|social|phone|e-?mail|birth")


def read_table(path: Path) -> list[tuple[int, list[str]]]:
    """(row number, cells) of a .csv, tab-separated .txt or .xlsx file."""
    ext = path.suffix.lower()
    if ext == ".xlsx":
        from boc_campaign import read_xlsx_rows
        return read_xlsx_rows(path)
    if ext not in (".csv", ".txt", ".tsv"):
        raise ValueError(f"{path.name}: open it in a spreadsheet program and save it as .csv or .xlsx first")
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig") if _is_utf8(raw) else raw.decode("cp1252")
    delim = "\t" if text.split("\n", 1)[0].count("\t") > 1 else ","
    return [(i, row) for i, row in enumerate(csv.reader(text.splitlines(), delimiter=delim), 1) if any(c.strip() for c in row)]


def _is_utf8(raw: bytes) -> bool:
    try:
        raw.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def match_columns(kind: str, header: list[str]) -> dict[str, int]:
    found: dict[str, int] = {}
    for field, rx in _COLUMNS[kind].items():
        for i, h in enumerate(header):
            if i not in found.values() and re.search(rx, re.sub(r"[_\s]+", " ", h).strip().lower().replace("st address", "st_address")):
                found[field] = i
                break
    return found


def parse_export(kind: str, rows: list[tuple[int, list[str]]]) -> tuple[list[tuple[int, dict[str, str], str]], dict[str, int]]:
    """[(row number, fields, the row's words)] and a tally of rows left out. The heading may follow title lines."""
    for n, (_, head) in enumerate(rows[:15]):
        cols = match_columns(kind, head)
        if all(f in cols for f in _NEEDED[kind]):
            break
    else:
        raise ValueError(f"no heading row with {', '.join(_NEEDED[kind])}; the first row is {rows[0][1] if rows else 'empty'}. "
                         "data/outside/README.md lists the columns each importer reads.")
    out, left = [], defaultdict(int)
    for rn, cells in rows[n + 1:]:
        cells = [c.strip() for c in cells] + [""] * (len(head) - len(cells))
        d = {f: cells[i] for f, i in cols.items() if cells[i]}
        if not d.get("name"):
            left["no name"] += 1
            continue
        if kind == "abc" and not re.sub(r"\D", "", d.get("id", "")).startswith(NUTLEY):
            left["another town"] += 1
            continue
        if kind == "modiv":
            if "muni" in cols and re.sub(r"\D", "", d.get("muni", "")).zfill(4) != NUTLEY:
                left["another town"] += 1
                continue
            plain = re.sub(r"\s*(?:&|\band\b)\s*", " ", d["name"], flags=re.I)      # 'SAMPLE, QUINN & ROBIN' is a couple, not a firm
            if not (entity_type(plain) or _BUSINESS_WORD.search(plain)):
                # a private owner: the name and the parcel, never the street (it is usually their home)
                d = {k: v for k, v in d.items() if k in ("name", "block", "lot", "class")}
                out.append((rn, d, " | ".join(f"{k.title()}: {v}" for k, v in d.items())))
                left["private owners (name and parcel only)"] += 1
                continue
        # the row as a page others can cite; people's own addresses and phone numbers are left out
        words = " | ".join(f"{head[i].strip()}: {c}" for i, c in enumerate(cells) if c and i < len(head)
                           and not (kind != "modiv" and _PRIVATE_COL.search(re.sub(r"_", " ", head[i])) and i not in cols.values()))
        out.append((rn, d, words))
    return out, dict(left)


def import_export(conn: sqlite3.Connection, kind: str, path: Path) -> dict[str, int]:
    """Store a downloaded file's rows once (SHA-256). Run ``rebuild`` afterwards."""
    conn.executescript(SCHEMA)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if conn.execute("SELECT 1 FROM processed_files WHERE sha256 = ?", (sha,)).fetchone():
        return {"skipped_duplicate": 1}
    rows, left = parse_export(kind, read_table(path))
    name = f"outside_{kind}_" + re.sub(r"[^A-Za-z0-9._-]+", "_", path.name)
    dest = get_settings().data_dir / "outside" / "ownership" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != path.resolve():
        shutil.copyfile(path, dest)
    with conn:
        for t in ("pages", "ownership_imports", "processed_files"):
            conn.execute(f"DELETE FROM {t} WHERE source_file = ?", (name,))
        conn.execute("INSERT INTO processed_files (sha256, source_file, source_url, meeting_date, document_type, title, page_count, "
                     "ocr_pages) VALUES (?, ?, NULL, NULL, 'outside_record', ?, ?, 0)", (sha, name, _TITLES[kind], len(rows)))
        conn.executemany("INSERT INTO pages (source_file, page_number, text, ocr) VALUES (?, ?, ?, 0)", [(name, n, w) for n, _, w in rows])
        conn.executemany("INSERT INTO ownership_imports VALUES (?, ?, ?, ?)", [(name, n, kind, json.dumps(d)) for n, d, _ in rows])
    return {"rows": len(rows), **left}


def _iso(v: str | None) -> str | None:
    for f in ("%m/%d/%Y", "%Y-%m-%d", "%m-%d-%Y", "%m/%d/%y"):
        try:
            return dt.datetime.strptime((v or "").strip()[:10], f).date().isoformat()
        except ValueError:
            pass
    return None


def _pct(v: str | None) -> float | None:
    m = re.search(r"\d+(?:\.\d+)?", v or "")
    return float(m.group(0)) if m and float(m.group(0)) <= 100 else None


def _from_imports(conn: sqlite3.Connection, book: Book) -> None:
    for src, rn, kind, data, words in conn.execute(
            "SELECT i.source_file, i.row_number, i.kind, i.data, p.text FROM ownership_imports i JOIN pages p ON p.source_file = "
            "i.source_file AND p.page_number = i.row_number ORDER BY i.source_file, i.row_number").fetchall():
        d, o = json.loads(data), "outside_record"
        if kind == "modiv" and not d.get("street"):
            continue                                      # a private owner: listed in people_names only
        cite = dict(source_file=src, page_number=rn, basis="imported")
        day = _iso(d.get("formed"))
        if kind == "elec_be":
            known = normalize_name(d["name"]).replace(" ", "") in book.by_key
            if not known and "nutley" not in f"{d.get('public', '')} {d.get('recipient', '')}".lower():
                continue                                  # the State's list covers every town: keep firms that deal with Nutley
        if kind == "dba":
            eid = book.entity(d["name"], o, "DBA", formation_date=day)
            for one in split_people(re.sub(r"\s*;\s*", " and ", d["who"]), "owners"):
                book.principal(eid, one, "dba_filer", o, effective_date=day, verbatim_quote=words, **cite)
        elif kind == "abc":
            eid = book.entity(d["name"], o, status=d.get("status"))
            if d.get("trade") and normalize_name(d["trade"]) and normalize_name(d["trade"]) != normalize_name(d["name"]):
                book.principal(book.entity(d["trade"], o, "DBA"), d["name"], "liquor_licensee", o, verbatim_quote=words, **cite)
        else:
            facts = dict(nj_dores_id=d.get("id"), status=d.get("status"), formation_date=day, registered_agent=d.get("agent"),
                         primary_address=d.get("addr"), mailing_address=d.get("mail")) if kind == "dores" else {}
            printed = {"LLC": r"limited liab|llc", "Partnership": r"partner", "Corp": r"corp|profit"}
            typ = next((k for k, rx in printed.items() if re.search(rx, d.get("type", "").lower())), None) if kind == "dores" else None
            eid = book.entity(d["name"], o, entity_type(d["name"]) or typ, **facts)
        if d.get("agent"):
            book.principal(eid, d["agent"], "registered_agent", o, verbatim_quote=words, **cite)
            if d.get("agent_addr"):
                book.address(eid, d["name"], d["agent_addr"], "business", o, src, rn, words)
        if kind in ("dores", "elec_be") and d.get("who"):
            for one in re.split(r"\s*;\s*", d["who"]):
                role, pct = role_of(d.get("title") or "officer", _pct(d.get("pct")))
                if len(one) > 3:
                    book.principal(eid, one, role, o, ownership_pct=pct, effective_date=f"{d['year'][:4]}-01-01" if d.get("year") else None,
                                   verbatim_quote=words, **cite)
        if kind == "modiv":
            raw = ", ".join(x for x in (d.get("street"), d.get("city"), d.get("zip")) if x)
            book.entities[eid]["mailing_address"] = book.entities[eid]["mailing_address"] or raw
            book.address(eid, d["name"], raw, "property owner", o, src, rn, words)
        elif d.get("addr"):
            place = ", Nutley, NJ" if kind == "abc" and "nutley" not in d["addr"].lower() else ""
            book.address(eid, d["name"], d["addr"] + place + (f" {d['zip']}" if d.get("zip") else ""),
                         "licensee" if kind == "abc" else "business", o, src, rn, words)
            if d.get("mail"):
                book.address(eid, d["name"], d["mail"], "business", o, src, rn, words)


# ---------------------------------------------------------------- 6. shared addresses
def cluster(addresses: Iterable[dict], agents: Iterable[dict] = ()) -> list[dict]:
    """Rows for each address two or more different names share. A match on the suite or box is stronger than one on the
    street number alone, so each has its own basis; the weaker is listed only when it adds a name."""
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in addresses:
        a: Address = r["a"]
        exact = bool(a.unit) or a.street.startswith("PO BOX")
        if exact:
            groups[("same suite or box", a.key)].append(r)
        if not a.street.startswith("PO BOX"):
            groups[("same street address", f"{a.street} {a.place}")].append(r)
    for r in agents:
        groups[("same registered agent", f"AGENT {normalize_name(r['raw'])}")].append(r)

    def names(rows: list[dict]) -> dict[str, dict]:
        out: dict[str, dict] = {}
        for r in rows:
            out.setdefault(r["entity_id"] or normalize_name(r["name"]), r)
        return out
    strong = {frozenset(names(v)) for (b, _), v in groups.items() if b == "same suite or box"}
    out = []
    for (basis, key), rows in sorted(groups.items()):
        who = names(rows)
        if len({" ".join(normalize_name(r["name"]).split()[:1]) for r in who.values()}) < 2 and basis != "same registered agent":
            continue                                                 # 'AJM Contractors' and 'AJM Construction'
        if len(who) < 2 or (basis == "same street address" and frozenset(who) in strong):
            continue
        for r in who.values():
            out.append(dict(cluster_id=hashlib.sha1(f"{basis}|{key}".encode()).hexdigest()[:10], normalized_address=key, basis=basis,
                            member_name=r["name"], member_kind=r["member_kind"], entity_id=r["entity_id"], address_as_printed=r["raw"],
                            source_file=r["source_file"], page_number=r["page_number"], verbatim_quote=r["quote"],
                            document_type=r["document_type"], members=len(who)))
    return out


# ---------------------------------------------------------------- 7. everyone by name
_PEOPLE_SQL = (   # capacity, provenance, table, query for (name, detail, file, page); the donor's row number is the page
    ("commissioner", "township_record", "member_terms", "SELECT person, 'Board of Commissioners', source_file, page_number FROM member_terms"),
    ("official", "outside_record", "disclosure_statements", "SELECT s.filer, COALESCE((SELECT GROUP_CONCAT(DISTINCT p.position || ', ' || p.agency) "
     "FROM disclosure_positions p WHERE p.fds_id = s.fds_id), ''), s.file_name, s.page_start FROM disclosure_statements s ORDER BY s.year_of_service DESC"),
    ("official's spouse", "outside_record", "disclosure_statements", "SELECT spouse_name, 'spouse of ' || filer, file_name, page_start FROM "
     "disclosure_statements WHERE spouse_name <> '' ORDER BY year_of_service DESC"),
    ("appointee", "township_record", "appointments", "SELECT person, post, source_file, page_number FROM appointments ORDER BY start DESC"),
    ("campaign donor", "outside_record", "campaign_contributions", "SELECT contributor, 'gave $' || printf('%.2f', SUM(amount)) || ' to ' || recipient || "
     "CASE WHEN MAX(employer) <> '' THEN '; employer ' || MAX(employer) ELSE '' END, source_file, MIN(row_number) FROM campaign_contributions "
     "WHERE is_individual = 1 GROUP BY contributor_key, contributor, recipient, source_file"),
    ("land-use lawyer or witness", "township_record", "land_use_appearances", "SELECT person, role || ': ' || COALESCE(firm, matter_id), source_file, page_number "
     "FROM land_use_appearances WHERE person IS NOT NULL"),
    ("party to a sale", "", "property_deals", "SELECT buyer, 'bought: ' || property || ' (' || event_date || ')', source, page_number FROM property_deals "
     "UNION ALL SELECT seller, 'sold: ' || property || ' (' || event_date || ')', source, page_number FROM property_deals"),
)


def _people(conn: sqlite3.Connection, book: Book) -> list[dict]:
    have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    raw = [("business principal", p.document_type, p.person_or_parent_entity_name, f"{p.role.replace('_', ' ')}: {book.entities[p.entity_id]['legal_name']}",
            p.source_file, p.page_number) for p in book.principals if p.principal_kind == "person"]
    for capacity, source, table, sql in _PEOPLE_SQL:
        if table in have:
            for names, detail, src, page in conn.execute(sql):
                for part in re.split(r"(?<=Inc\.) and |(?<=LLC) and ", names):       # 'Acme, Inc. and Pat Example'
                    for name in owners_listed(part) if "&" in part else [part]:
                        raw.append((capacity, source or ("township_record" if re.search(r"\.(?:pdf|html)$", src) else "outside_record"), name,
                                    detail, src, page))
    for src, rn, data in conn.execute("SELECT source_file, row_number, data FROM ownership_imports WHERE kind = 'modiv'"):
        d = json.loads(data)
        raw += [("property owner", "outside_record", one, f"block {d.get('block', '?')} lot {d.get('lot', '?')}", src, rn)
                for one in owners_listed(d["name"])]
    out, seen = [], set()
    for capacity, source, name, detail, src, page in raw:
        name = re.sub(r"\s*\([^)]*\)\s*$|[\s\d]+$", "", _flat(name)).strip(" ,")
        key = person_key(name)
        if not key or re.search(r"(?i)private|not named|homes", name) or (key, capacity, detail) in seen:
            continue
        seen.add((key, capacity, detail))
        out.append(dict(name=name.title() if name.isupper() else name, last_name=key.split()[-1], person_key=key, capacity=capacity, detail=detail,
                        source_file=src, page_number=page, document_type=source, variant_of=""))
    known = Counter()
    for r in out:
        known[r["person_key"]] += 1
    for r in boc_names.people_in_records(conn, person_key, known):
        out.append({**{k: r[k] for k in ("name", "person_key", "capacity", "detail", "source_file", "page_number", "document_type", "variant_of")},
                    "last_name": r["person_key"].split()[-1]})
    return out


def name_overlaps(conn: sqlite3.Connection, surname: bool = False) -> list[dict]:
    """People on file in two or more capacities, by first and last name; with ``surname``, last names shared by different people
    in two or more capacities, one of them inside government. A shared name is a lead to check, not proof of a tie."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in _rows(conn, "SELECT * FROM people_names ORDER BY capacity, name, detail"):
        groups[r["last_name"] if surname else r["variant_of"] or r["person_key"]].append(r)
    inside = {"commissioner", "official", "appointee", "appointed by the Board", "member of a Township board", "Township officer or employee",
              "commissioner or mayor (roster since 1912)", "candidate for commissioner"}
    same_trade = {"lawyer", "land-use lawyer or witness", "engineer, planner or accountant", "person with a title, employer not stated"}
    out = []
    for key, rows in sorted(groups.items()):
        caps = {r["capacity"] for r in rows}
        if surname and (len({r["person_key"] for r in rows}) < 2 or not caps & inside or not caps - inside or len(key) < 3):
            continue
        # filing a disclosure, being appointed and sitting on the Board are one capacity here
        if not surname and len({"official" if c in inside else "professional" if c in same_trade else c for c in caps}) < 2:
            continue
        out += [{"overlap": key, **r} for r in rows]
    return out


# ---------------------------------------------------------------- rebuild
def rebuild(conn: sqlite3.Connection) -> dict[str, int]:
    conn.executescript(SCHEMA)
    if "variant_of" not in {r[1] for r in conn.execute("PRAGMA table_info(people_names)")}:       # an index made before this column
        conn.execute("ALTER TABLE people_names ADD COLUMN variant_of TEXT NOT NULL DEFAULT ''")
    conn.executescript(DISCLOSURE_SCHEMA)
    book, stats = Book(), {}
    _from_reference(conn, book)
    _from_forms(conn, book, stats)
    _from_resolutions(conn, book, stats)
    _from_applicants(conn, book, stats)
    _from_disclosures(conn, book)
    _from_imports(conn, book)
    agents = [dict(entity_id=p.entity_id, name=book.entities[p.entity_id]["legal_name"], raw=p.person_or_parent_entity_name,
                   member_kind="business", document_type=p.document_type, source_file=p.source_file, page_number=p.page_number,
                   quote=p.verbatim_quote) for p in book.principals if p.role == "registered_agent"]
    clusters = cluster(book.addresses, agents)
    lost = 0
    with conn:
        for t in DERIVED:
            conn.execute(f"DELETE FROM {t}")
        _put(conn, "business_entities", book.entities.values())
        rows = []
        for p in book.principals:
            ok = on_page(conn, p.source_file, p.page_number, p.verbatim_quote) if p.page_number else None
            ok = None if ok is False and p.basis == "hand-read" else ok      # boc_business reports on those
            lost += ok is False
            rows.append({**p.model_dump(), "checked": None if ok is None else int(ok)})
        _put(conn, "business_principals", rows)
        _put(conn, "address_clusters", clusters)
        people = _people(conn, book)
        _put(conn, "people_names", people)
        _put(conn, "ownership_filings", book.filings)
    return {"entities": len(book.entities), "principals": len(book.principals), "filings": len(book.filings),
            "clusters": len({c["cluster_id"] for c in clusters}), "people": len(people), "quotes_not_found": lost, **stats}


def _put(conn: sqlite3.Connection, table: str, rows: Iterable[dict]) -> None:
    for r in rows:
        conn.execute(f"INSERT INTO {table} ({', '.join(r)}) VALUES ({', '.join('?' * len(r))})", tuple(r.values()))


# ---------------------------------------------------------------- reading it back
class Link(BaseModel):
    """One end of an ownership chain."""
    path: list[str]                      # business, parent, ..., last name
    kind: Literal["person", "entity", "none"]
    share: float | None                  # the shares multiplied along the path; None when one isn't stated
    role: str
    sources: list[str]


def _rows(conn: sqlite3.Connection, sql: str, args: tuple = ()) -> list[dict]:
    cur = conn.execute(sql, args)
    return [dict(zip([c[0] for c in cur.description], r)) for r in cur]


def find_entity(conn: sqlite3.Connection, name: str) -> str | None:
    norm, kind = normalize_name(name), entity_type(name)
    rows = [r for r in conn.execute("SELECT entity_id, entity_type FROM business_entities WHERE REPLACE(normalized_name, ' ', '') = ?",
                                    (norm.replace(" ", ""),))]
    return next((e for e, t in rows if t == kind), rows[0][0] if rows else None)


def vendors_of(conn: sqlite3.Connection) -> dict[str, tuple[str, float, int]]:
    """{entity_id: (name in vendor_totals, paid, payments)} for the sellers on the bill lists. The bill lists' name can carry a
    note, 'Public Service Electric & Gas (PSE&G)', that the business's own name does not."""
    out = {}
    for vendor, paid, n in conn.execute("SELECT vendor, paid, payments FROM vendor_totals WHERE kind = 'seller'").fetchall():
        if eid := find_entity(conn, vendor):
            out[eid] = (vendor, paid, n)
    return out


def owner_chains(conn: sqlite3.Connection, entity_id: str, _path: tuple[str, ...] = (), _share: float | None = 100.0,
                 _src: tuple[str, ...] = ()) -> list[Link]:
    """Every chain of owners above a business, through parent companies, to a person or to where the record stops.
    Each business's latest statement counts: an older form's shares are out of date. A loop ends the chain."""
    name = conn.execute("SELECT legal_name FROM business_entities WHERE entity_id = ?", (entity_id,)).fetchone()[0]
    rows = _rows(conn, "SELECT * FROM business_principals WHERE entity_id = ? AND role IN ('owner_10pct_plus', 'owner_under_10pct', "
                       "'owner_pct_not_stated', 'no_10pct_holder', 'liquor_licensee', 'dba_filer') ORDER BY effective_date DESC", (entity_id,))
    stated = [r for r in rows if r["ownership_pct"] is not None or r["role"] == "no_10pct_holder"]
    use = [r for r in stated if r["effective_date"] == stated[0]["effective_date"]] if stated else rows
    if use and all(r["role"] in ("liquor_licensee", "dba_filer") for r in use):
        use = [r for r in use if r["effective_date"] == use[0]["effective_date"]]      # who holds the name now
    path, out = (*_path, name), []
    for r in use:
        src = (*_src, f"{r['source_file']} p.{r['page_number']}" if r["page_number"] else r["source_file"])
        whole = r["role"] in ("liquor_licensee", "dba_filer")       # a trade name has no owners apart from its holder
        pct = 100.0 if whole and len(use) == 1 else r["ownership_pct"]
        share = None if _share is None or pct is None else round(_share * pct / 100, 4)
        nxt, who = r["principal_entity_id"], r["person_or_parent_entity_name"]
        if nxt and nxt != entity_id and who not in path:
            up = owner_chains(conn, nxt, path, share, src)
            if up:
                out += up
                continue
        out.append(Link(path=[*path, who], kind=r["principal_kind"], share=share, role=r["role"], sources=list(src)))
    seen, uniq = set(), []
    for x in out:
        if tuple(x.path) not in seen:
            seen.add(tuple(x.path))
            uniq.append(x)
    return uniq


STATUS = {"known": "people who own 10% or more are named", "nobody": "the statement says nobody holds 10%",
          "share_missing": "an owner is named, but no share is printed", "company": "the record stops at a company, trust or plan",
          "officer": "only an officer, manager or signatory is named", "unknown": "nobody is named"}


def owner_status(conn: sqlite3.Connection, entity_id: str) -> str:
    """A key of STATUS. 'known' and 'nobody' are settled; every other one is a gap."""
    links = owner_chains(conn, entity_id)
    people = [x for x in links if x.kind == "person"]
    dead_ends = [x for x in links if x.kind == "entity" and (x.share is None or x.share >= 10)]
    if any(x.role == "owner_10pct_plus" or x.role in ("liquor_licensee", "dba_filer") for x in people) and not dead_ends:
        return "known"
    if dead_ends:
        return "company"
    if any(x.role == "owner_pct_not_stated" for x in people):
        return "share_missing"
    if any(x.kind == "none" for x in links):
        return "nobody"
    named = conn.execute("SELECT 1 FROM business_principals WHERE entity_id = ? AND role IN ('officer', 'manager', 'deed_signatory', "
                         "'associated', 'fds_business_interest', 'owner_under_10pct')", (entity_id,)).fetchone()
    return "officer" if named else "unknown"


def businesses_of(conn: sqlite3.Connection, name: str) -> list[dict]:
    """Reverse look-up: every business a person, parent or registered agent of that name is on record for."""
    conn.create_function("person_key", 1, person_key, deterministic=True)
    conn.create_function("norm_name", 1, normalize_name, deterministic=True)
    where, arg = ("person_key(p.person_or_parent_entity_name) = ?", person_key(name)) if person_key(name) else \
        ("norm_name(p.person_or_parent_entity_name) = ?", normalize_name(name))
    return _rows(conn, f"SELECT e.legal_name, p.* FROM business_principals p JOIN business_entities e USING (entity_id) WHERE {where} "
                       "ORDER BY e.legal_name, p.effective_date DESC", (arg,))


def main() -> None:
    from boc_db import connect
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for kind in _COLUMNS:
        ap.add_argument(f"--import-{kind.replace('_', '-')}", type=Path, metavar="FILE", help=_TITLES[kind])
    ap.add_argument("--who", help="every business this person or registered agent is on record for")
    ap.add_argument("--chain", help="a business's owners, up through its parents")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    conn = connect()
    if a.who:
        for r in businesses_of(conn, a.who):
            print(f"{r['legal_name']}: {r['role']} {r['ownership_pct'] or ''} | {r['source_file']} p.{r['page_number']} | {r['document_type']} | \"{r['verbatim_quote'][:160]}\"")
        return
    if a.chain:
        eid = find_entity(conn, a.chain)
        for x in owner_chains(conn, eid) if eid else []:
            print(" <- ".join(x.path), f"({x.share:g}%)" if x.share is not None else "(share not stated)", "|", "; ".join(x.sources))
        print("Status:", STATUS[owner_status(conn, eid)] if eid else "no such business on file")
        return
    for kind in _COLUMNS:
        if path := getattr(a, f"import_{kind}"):
            print(kind, import_export(conn, kind, path))
    print(rebuild(conn))


if __name__ == "__main__":
    main()
