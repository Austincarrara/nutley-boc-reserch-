"""Who recurs across the records, who was appointed to what, and what each side of the ledger shows.

Three tables, rebuilt from stored records and two hand-read reference files:

* ``appointments`` (``reference/appointments.csv``): who was put in which public post, by which resolution or by whom,
  in the record's own words. Every quote is looked up on its page at each rebuild; the Board's votes are joined on.
* ``recurring_names`` (``reference/recurring_names.csv``): firms and nonprofits that turn up in several kinds of record,
  with what the Township paid them, what the Board voted, and what ELEC's file lists as given in their name.
* ``named_person_gifts``: campaign gifts whose giver has the same first and last name as an appointed official or a
  business owner on record. That is a match on a name, not proof of identity; ELEC's employer and town are kept beside it.

``campaign_contributions`` is an outside record (ELEC, supplied by the user); everything else is a Township record.

Usage:
    python boc_connections.py        # rebuild the tables (a few seconds, no network)
"""
from __future__ import annotations

import csv
import logging
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from pydantic import BaseModel, Field

from boc_business import on_page
from boc_db import connect
from boc_disclosures import SCHEMA as DISCLOSURE_SCHEMA
from boc_landuse import ZB_MEMBERS

log = logging.getLogger(__name__)
REFERENCE = Path(__file__).resolve().parent / "reference"

SCHEMA = """
CREATE TABLE IF NOT EXISTS appointments (
    post TEXT NOT NULL, person TEXT, appointed_by TEXT NOT NULL, start TEXT, ends TEXT, measure_id TEXT, meeting_date TEXT,
    ayes INTEGER, nays INTEGER, abstentions INTEGER, source_file TEXT NOT NULL, page_number INTEGER NOT NULL,
    quote TEXT NOT NULL, note TEXT, checked INTEGER);
CREATE TABLE IF NOT EXISTS recurring_names (
    name TEXT PRIMARY KEY, kind TEXT NOT NULL, does TEXT, owners TEXT, payments INTEGER, paid REAL, measures INTEGER,
    ayes INTEGER, nays INTEGER, abstentions INTEGER, abstained TEXT, gifts INTEGER, given REAL, given_to TEXT, gift_rows TEXT);
CREATE TABLE IF NOT EXISTS named_person_gifts (
    person TEXT NOT NULL, basis TEXT NOT NULL CHECK (basis IN ('appointed official', 'business owner or officer')),
    post TEXT NOT NULL, member_key TEXT NOT NULL, gift_date TEXT, amount REAL NOT NULL,
    elec_employer TEXT, elec_town TEXT, sheet_row INTEGER NOT NULL, PRIMARY KEY (basis, person, sheet_row));
"""


class Appointment(BaseModel):
    post: str = Field(min_length=3)
    person: str
    appointed_by: str = Field(min_length=3)
    start: str = Field(pattern=r"^(\d{4}(-\d\d){0,2})?$")
    ends: str = Field(pattern=r"^(\d{4}-\d\d-\d\d)?$")
    measure_id: str = Field(pattern=r"^(RES \d+[A-Z]?-\d\d)?$")
    meeting_date: str
    source_file: str
    page: int
    quote: str = Field(min_length=10)
    note: str


class RecurringName(BaseModel):
    name: str
    kind: str
    vendor: str          # how its row in vendor_totals begins, or 'key:<GLOB>' on payments.vendor_key
    owner_like: str
    gift_words: str
    measure_words: str
    does: str


def _load(name: str, model: type[BaseModel], folder: Path) -> list:
    with (folder / name).open(newline="", encoding="utf-8") as fh:
        return [model(**r) for r in csv.DictReader(fh)]


def _name_key(name: str) -> tuple[str, str] | None:
    """(first, last) of a printed name, without titles, initials and suffixes."""
    words = [w for w in re.sub(r"[^A-Z ]", " ", name.upper()).split()
             if len(w) > 1 and w not in ("JR", "SR", "II", "III", "MR", "MRS", "MS", "MISS", "DR", "ESQ")]
    return (words[0], words[-1]) if len(words) > 1 else None


def votes_by_measure(conn: sqlite3.Connection) -> dict[str, list[tuple[str, str]]]:
    out: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for m, who, v in conn.execute("SELECT measure_id, commissioner, vote FROM votes WHERE action <> 'superseded'"):
        out[m].append((who, v))
    return out


def _payments(conn: sqlite3.Connection, vendor: str) -> tuple[int, float]:
    if not vendor:
        return 0, 0.0
    if vendor.startswith("key:"):
        r = conn.execute("SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM payments WHERE vendor_key GLOB ?", (vendor[4:],))
    else:
        r = conn.execute("SELECT COALESCE(SUM(payments), 0), COALESCE(SUM(paid), 0) FROM vendor_totals "
                         "WHERE substr(vendor, 1, ?) = ?", (len(vendor), vendor))
    n, total = r.fetchone()
    return n, round(total, 2)


def _officials(conn: sqlite3.Connection) -> dict[tuple[str, str], tuple[str, str]]:
    """Appointed officials by (first, last) name: the posts they disclosed, or the post a resolution gave them."""
    out: dict[tuple[str, str], tuple[str, str]] = {}
    for person, post in conn.execute("SELECT person, post FROM appointments WHERE person <> '' AND person NOT LIKE '% and %'"):
        if (k := _name_key(person)) is not None:
            out[k] = (person, post)
    for person, post in conn.execute(
            "SELECT s.filer, p.agency || ': ' || p.position FROM disclosure_statements s JOIN disclosure_positions p "
            "USING (fds_id) WHERE s.member_key IS NULL AND p.entity LIKE '%Nutley%' ORDER BY s.year_of_service"):
        if (k := _name_key(person)) is not None:
            out[k] = (person, re.sub(r"\s+", " ", post))
    for name in ZB_MEMBERS:                                         # members who left before the statements on file
        if (k := _name_key(name)) is not None:
            out.setdefault(k, (name, "Zoning Board member"))
    return out


def _owners(conn: sqlite3.Connection) -> dict[tuple[str, str], tuple[str, str]]:
    found: dict[tuple[str, str], tuple[str, list[str]]] = {}
    for names, business, role in conn.execute("SELECT name, business, role FROM business_owners WHERE name <> '' ORDER BY rowid"):
        for person in re.split(r";| and ", names):
            if (k := _name_key(person)) is not None:
                found.setdefault(k, (person.strip(), []))[1].append(f"{business}: {role}")
    return {k: (who, "; ".join(dict.fromkeys(roles))) for k, (who, roles) in found.items()}


def rebuild(conn: sqlite3.Connection, folder: Path = REFERENCE) -> dict[str, int]:
    for t in ("appointments", "recurring_names", "named_person_gifts"):
        conn.execute(f"DROP TABLE IF EXISTS {t}")
    conn.executescript(SCHEMA)
    conn.executescript(DISCLOSURE_SCHEMA)                           # a new database has no disclosures yet
    votes = votes_by_measure(conn)
    stats = {"appointments": 0, "quotes_not_found": 0, "recurring_names": 0, "named_person_gifts": 0}
    for a in _load("appointments.csv", Appointment, folder):
        ok = on_page(conn, a.source_file, a.page, a.quote)
        if ok is not True:
            stats["quotes_not_found"] += 1
            log.warning("appointment quote not on its page any more: %s p.%s", a.source_file, a.page)
        n = Counter(v for _, v in votes.get(a.measure_id, []))
        voted = bool(n)
        conn.execute("INSERT INTO appointments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (a.post, a.person, a.appointed_by, a.start or None, a.ends or None, a.measure_id or None, a.meeting_date,
                      n["AYE"] if voted else None, n["NAY"] if voted else None, n["ABSTAIN"] if voted else None,
                      a.source_file, a.page, a.quote, a.note or None, int(ok is True)))
        stats["appointments"] += 1
    texts = conn.execute("SELECT measure_id, description FROM agenda_items UNION SELECT measure_id, measure_summary FROM votes").fetchall()
    gifts = conn.execute("SELECT row_number, contributor, employer, is_individual, amount, member_key, contribution_date, "
                         "location FROM campaign_contributions ORDER BY row_number").fetchall()
    for r in _load("recurring_names.csv", RecurringName, folder):
        rx, gx = re.compile(r.measure_words, re.I), re.compile(r.gift_words, re.I)
        measures = sorted({m for m, t in texts if t and re.match(r"(RES|ORD) \d", m or "") and rx.search(t) and votes.get(m)})
        n = Counter(v for m in measures for _, v in votes[m])
        out = Counter(who for m in measures for who, v in votes[m] if v in ("ABSTAIN", "NAY"))
        given = [g for g in gifts if gx.search(f"{g[1] if not g[3] else ''} | {g[2] or ''}")]
        to = Counter()
        for g in given:
            to[g[5]] += g[4]
        n_paid, paid = _payments(conn, r.vendor)
        owners = [o[0] for o in conn.execute("SELECT DISTINCT name FROM business_owners WHERE name <> '' AND "
                                             "substr(business, 1, ?) = ?", (len(r.owner_like), r.owner_like))]
        conn.execute("INSERT INTO recurring_names VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (r.name, r.kind, r.does, "; ".join(owners) or None, n_paid, paid, len(measures), n["AYE"], n["NAY"],
                      n["ABSTAIN"], "; ".join(f"{w} {k}" for w, k in out.most_common()) or None, len(given),
                      round(sum(to.values()), 2), "; ".join(f"{w} {v:,.2f}" for w, v in to.most_common()) or None,
                      ",".join(str(g[0]) for g in given) or None))
        stats["recurring_names"] += 1
    has_terms = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'member_terms'").fetchone()
    members = {_name_key(m[0]) for m in conn.execute("SELECT DISTINCT person FROM member_terms")} if has_terms else set()
    for basis, people in (("appointed official", _officials(conn)), ("business owner or officer", _owners(conn))):
        by_last = defaultdict(list)
        for (first, last), who in people.items():
            if (first, last) not in members or basis != "appointed official":
                by_last[last].append((first, *who))
        for rn, giver, employer, individual, amount, member, day, town in gifts:
            k = _name_key(giver) if individual else None
            for first, person, post in by_last.get(k[1], []) if k else []:
                if first == k[0] or (min(len(first), len(k[0])) >= 3 and (first.startswith(k[0]) or k[0].startswith(first))):
                    conn.execute("INSERT INTO named_person_gifts VALUES (?,?,?,?,?,?,?,?,?)",
                                 (person, basis, post, member, day, amount, employer, town, rn))
                    stats["named_person_gifts"] += 1
    conn.commit()
    return stats


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    print(rebuild(connect()))
