"""``reports/who_sells_to_whom.md``: who sells property, goods, services and liquor licences, and who owns the businesses.

Everything comes from the database. ``boc_business.py`` holds the sales, the owners and the licence transfers with the
words they rest on; the votes and the bill-list payments are the ledger's own. The few sentences written here quote a
page, and a quotation that is no longer on its page is left out and logged, not printed.

People are named in the role a public record gives them.
"""

from __future__ import annotations

import datetime as dt
import logging
import re
import sqlite3
from collections import defaultdict
from typing import NamedTuple

from boc_business import on_page
from report_boc import OUT_DIR, _law_clause, cell, cite, flat, table, write_csv

log = logging.getLogger(__name__)

FILE = "who_sells_to_whom.md"
THRESHOLD = 250_000

# what each measure behind a sale did, in plain words
DID = {
    "ORD 3066": "Borrow up to $298,300 for the purchase", "ORD 3083": "Allow the sale of the lot",
    "ORD 3085": "Lease the land to the Board of Education", "ORD 3171": "Set aside $854,500, partly a federal grant",
    "ORD 3172": "Set aside $1,644,000 from a federal grant", "ORD 3206": "Accept the building",
    "ORD 3233": "Buy the three lots", "ORD 3325": "Buy the property", "ORD 3326": "Buy the property",
    "ORD 3331": "Borrow up to $855,900 for the purchase", "ORD 3332": "Borrow up to $3,333,000 for the purchase",
    "ORD 3334": "Allow the sale of the lot", "ORD 3374": "Convey the strip of street",
    "ORD 3497": "Adopt the redevelopment plan", "ORD 3562": "Grant the tax exemption (payments in lieu of taxes)",
    "ORD 3571": "Grant the tax exemption (payments in lieu of taxes)",
    "ORD 3574": "Set aside $9,800,000 and borrow up to $8,000,000", "ORD 3575": "Buy the building and the corner lot",
    "ORD 3576": "Move the tax exemption to Soho Park Realty", "ORD 3591": "Give up the public's rights in the street",
    "RES 1-25": "Approve the purchase agreement", "RES 13-25": "Issue notes of up to $8,000,000",
    "RES 379-25": "Refund $1,750.00 in land-use fees to 777 Nutley and the restaurant", "RES 110-16": "Test the soil of both 2016 purchases",
    "RES 140-22": "Pay off the rest of the 2016 purchase, $1,294,316.00",
    "RES 286-20": "Declare the lots an area in need of redevelopment", "RES 356-22": "Name the redeveloper",
    "RES 382-24": "Approve the redevelopment agreement", "RES 139-25": "Waive the redeveloper's housing fees",
    "RES 212-25": "Amend the redevelopment agreement", "RES 118-26": "Approve the developer's agreement",
    "RES 203-26": "Name ORO NJ LLC the redeveloper", "RES 348-25": "Transfer the restaurant's liquor licence",
    "RES 249-17": "Approve the agreement with the buyer", "RES 156-09": "Sell the lot to the higher of two bidders",
    "RES 50-22": "Declare the pool club an area that could be condemned", "RES 137-22": "Settle the owner's lawsuit",
    "RES 154-23": "Approve the redevelopment agreement", "RES 383-24": "Move the agreement to Soho Park Realty",
    "RES 207-16": "Agree with Roche not to condemn the site", "RES 36-20": "Consent to the sale of Building 100",
    "RES 224-20": "Consent to the sale of 111 Ideation Way", "RES 58-22": "Consent to the sale of Building 200",
    "RES 27-17": "Award the lease", "RES 12-18": "Cancel the lease", "RES 41-18": "Return the $3,246.00 deposit",
    "RES 337-19": "Renew the lease for 20 years", "RES 177-20": "Lease the land for 25 years",
}

_KIND_SOURCE = {"county_register": "deed", "state_sales_file": "State sales file"}


class OfficerBusiness(NamedTuple):
    """A business a Township officer or board member named on a State disclosure form, and the Township also paid."""
    role: str
    business: str
    relation: str
    form: str                      # the disclosure file and page
    keys: tuple[str, ...] = ()     # payments.vendor_key patterns; empty: use the firm's vendor_totals row
    vendor: str = ""


OFFICER_BUSINESSES = (
    OfficerBusiness("Zoning Board member", "Artistic Fence Co.", "their own business",
                    "FDSFiles_11.pdf p.68-69", ("ARTISTICFENCE*",)),
    OfficerBusiness("Zoning Board member", "The Delgen Press, Inc.", "a source of income",
                    "FDSFiles_20.pdf p.7; FDSFiles_13.pdf p.10", ("*DELGENPRESS*",)),
    OfficerBusiness("Municipal Clerk's office (purchasing agent)", "Dynamic Municipal Consulting LLC",
                    "a source of income", "FDSFiles_11.pdf p.1", ("DYNAMICMUNICIPAL*",)),
    OfficerBusiness("Township Attorney (before that, Public Defender)", "Bruno and Ferraro", "their law firm",
                    "FDSFiles_18.pdf p.33; FDSFiles_11.pdf p.15", ("BRUNO*FERRARO*",)),
    OfficerBusiness("Former Township Attorney, also a Planning Board member", "Piro Zinna", "their law firm",
                    "FDSFiles_18.pdf p.18-19; FDSFiles_12.pdf p.40", vendor="Law firm of Piro"),
    OfficerBusiness("Zoning Board attorney", "Gaccione Pomaco, P.C.", "their law firm", "FDSFiles_12.pdf p.1",
                    vendor="Gaccione"),
    OfficerBusiness("Rent Leveling Board attorney", "Genova Burns LLC", "their law firm",
                    "FDSFiles_18.pdf p.46; FDSFiles_12.pdf p.47", ("GENOVABURNS*",)),
    OfficerBusiness("Planning and Zoning Board engineer", "Pennoni Associates, Inc.", "their employer",
                    "FDSFiles_13.pdf p.66; FDSFiles_18.pdf p.37", vendor="Pennoni"),
)

# the Township's yearly contracts with Northwest Essex Community Healthcare Network, read one by one (some agenda lines
# don't name it); later ones are found by its name
NECHN = ("RES 48-08", "RES 170-09", "RES 57-12", "RES 329-12", "RES 301-13", "RES 302-14", "RES 370-15", "RES 279-16",
         "RES 149-17", "RES 271-17", "RES 289-18", "RES 257-19", "RES 290-20", "RES 295-21", "RES 284-22", "RES 239-23",
         "RES 336-24", "RES 349-25")

# the clauses behind these sales: (what it governs here, citation, the clause's first and last words)
LAWS = (
    ("Who owns a firm that bids", "N.J.S.A. 52:25-24.2",
     r"unless prior to the receipt of the bid or accompanying the bid.*?own 10 percent or more of its stock, of any class"),
    ("Who owns a company that applies to a land-use board", "N.J.S.A. 40:55D-48.1",
     r"shall list the names and addresses of all stockholders.*?as the case may be"),
    ("Buying a building with the renovation included", "N.J.S.A. 40A:12-5",
     r"Whether the acquisition of any real property is by lease.*?as a condition of acquisition"),
    ("Selling Township land", "N.J.S.A. 40A:12-13",
     r"\(a\) By open public sale at auction to the highest bidder"),
    ("Selling Township land to a redeveloper", "N.J.S.A. 40A:12A-8",
     r"lease or convey property or improvements to any other party.{0,60}without public bidding.*?redevelopment plan"),
    ("Selling surplus vehicles", "N.J.S.A. 40A:11-36",
     r"Any contracting unit by resolution of its governing body may authorize.*?not needed for public use"),
    ("Giving up a street that was never opened", "N.J.S.A. 40:67-19",
     r"the governing body may by ordinance release and extinguish the public right.*?part of those lands"),
    ("Transferring a liquor licence", "N.J.S.A. 33:1-26", r"Licenses are not transferable except as hereinafter provided"),
    ("When an official must step aside", "N.J.S.A. 40A:9-22.5",
     r"No local government officer or employee shall act in his official capacity.*?independence of judgment"),
    ("Who counts as immediate family", "N.J.S.A. 40A:9-22.3", r"\"Member of immediate family\" means.*?same household"),
    ("What officials must disclose each year", "N.J.S.A. 40A:9-22.6",
     r"Each source of income, earned or unearned, exceeding \$2,000.*?preceding calendar year"),
)


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------

def usd(x: float | None) -> str:
    if x is None:
        return "not stated"
    return f"${x:,.0f}" if abs(x - round(x)) < 0.005 and abs(x) >= 100_000 else f"${x:,.2f}"


def cents(x: float) -> str:
    return f"${x:,.2f}"


def day(iso: str) -> str:
    """'2025-12-01' -> 'Dec 1, 2025'; '2010-09' -> 'Sep 2010'; '2013' -> '2013'."""
    if len(iso or "") == 10:
        d = dt.date.fromisoformat(iso)
        return f"{d:%b} {d.day}, {d.year}"
    return f"{dt.date.fromisoformat(iso + '-01'):%b %Y}" if len(iso or "") == 7 else (iso or "")


def _list(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


class Outcome(NamedTuple):
    """How the Board decided a measure, and where that can be checked."""
    tally: str                     # '4–0, Tucci abstained' or 'no vote online'
    on: str = ""                   # the meeting's date
    page: str = ""                 # the cited page of the vote, else of the agenda line

    def __str__(self) -> str:
        return f"{self.tally} ({day(self.on)})" if self.on else self.tally


def outcome(conn: sqlite3.Connection, measure: str) -> Outcome:
    """The Board's final vote on a measure, or its introduction when no final vote is online."""
    calls: dict[tuple, dict[str, str]] = defaultdict(dict)
    pages: dict[tuple, int] = {}
    for md, src, seq, action, who, vote, pg in conn.execute(
            "SELECT meeting_date, source_file, roll_call_seq, action, commissioner, vote, page_number FROM votes "
            "WHERE measure_id = ? AND action <> 'superseded'", (measure,)):
        k = (md, src, seq, action)
        calls[k][who] = vote
        pages[k] = min(pg, pages.get(k, pg))
    if not calls:
        r = conn.execute("SELECT source_file, page_number FROM agenda_items WHERE measure_id = ? ORDER BY meeting_date DESC, "
                         "page_number LIMIT 1", (measure,)).fetchone()
        return Outcome("no vote online", "", cite(*r) if r else "")
    final = [k for k in calls if k[3] != "introduction"]
    pool = final or list(calls)
    last = max(k[0] for k in pool)
    key = max((k for k in pool if k[0] == last), key=lambda k: (len(calls[k]), k[1]))
    votes = calls[key]
    said = defaultdict(list)
    for who in sorted(votes):
        said[votes[who]].append(who.title())
    text = f"{len(said['AYE'])}–{len(said['NAY'])}"
    for vote, word in (("ABSTAIN", "abstained"), ("ABSENT", "absent")):
        if said[vote]:
            text += f", {_list(said[vote])} {word}"
    if len(votes) < 5:
        text += f", only {len(votes)} answers recorded"
    if not final:
        text = f"introduced {text}; no final vote online"
    # where the minutes and the signed form disagree about a member, say so
    for who, raw in conn.execute("SELECT DISTINCT commissioner, raw_text FROM vote_exceptions WHERE measure_id = ? AND "
                                 "meeting_date = ? AND reason = 'source_conflict'", (measure, last)):
        spoken = re.match(r"transcript=(\w+) certified=\w+$", raw)
        if spoken:
            text += f" on the signed form; the minutes record \"{spoken.group(1).lower()}\" for {who.title()}"
    return Outcome(text, last, cite(key[1], pages[key]))


def _file(conn: sqlite3.Connection, tail: str) -> str | None:
    """The stored file whose name ends in this hash, or None when the Township has replaced it."""
    r = conn.execute("SELECT source_file FROM processed_files WHERE source_file LIKE ? OR source_file LIKE ?",
                     (f"%{tail}.pdf", f"%{tail}.html")).fetchone()
    return r[0] if r else None


def said(conn: sqlite3.Connection, tail: str, page: int, words: str) -> str:
    """'"words" (`file` p.N)' when the words are on that page; '' (and a warning) when they are not."""
    src = _file(conn, tail)
    if src and on_page(conn, src, page, words):
        return f"\"{words}\" ({cite(src, page)})"
    log.warning("not quoted, no longer on its page: %s p.%s: %s", tail, page, words[:60])
    return ""


def where(kind: str, source: str, url: str, page: int | None) -> str:
    """Where a row comes from: a stored page, a deed, the State's file, or a web page with its link."""
    if url:
        return f"[{source}]({url})" + (f" p.{page}" if page else "")
    if re.search(r"\.(pdf|html)$", source):
        return cite(source, page)
    return source.replace("N.J. Division of Taxation, SR-1A sales file", "State sales file") + (f", p.{page}" if page else "")


def _price(row: sqlite3.Row) -> str:
    if row["price"] is not None:
        return usd(row["price"])
    return {"lease": "lease", "township_releases": "no price"}.get(row["kind"], "not stated")


def _deals(conn: sqlite3.Connection, deal: str | None = None, *kinds: str) -> list[sqlite3.Row]:
    sql, args = "SELECT * FROM property_deals WHERE 1 = 1", []
    if deal:
        sql, args = sql + " AND deal = ?", [*args, deal]
    if kinds:
        sql, args = sql + f" AND kind IN ({','.join('?' * len(kinds))})", [*args, *kinds]
    return conn.execute(sql + " ORDER BY event_date, rowid", args).fetchall()


def _measures(rows: list[sqlite3.Row]) -> list[str]:
    seen = dict.fromkeys(m for r in rows for m in r["measures"].split(";") if m)
    return sorted(seen, key=lambda m: (m.split("-")[-1] if m.startswith("RES") else "", m))


# ---------------------------------------------------------------------------
# blocks
# ---------------------------------------------------------------------------

def sales_table(rows: list[sqlite3.Row]) -> str:
    return table(["Date", "Seller", "Buyer", "What", "Price", "Source"],
                 [(day(r["event_date"]), r["seller"] + (f" (signed by {r['seller_signed_by']})" if r["seller_signed_by"] else ""),
                   r["buyer"], r["property"], _price(r), where(r["source_kind"], r["source"], "", r["page_number"]))
                  for r in rows])


def notes(rows: list[sqlite3.Row]) -> str:
    out = [f"- *{r['property']}* ({day(r['event_date'])}). {r['note']}" for r in rows if r["note"]]
    return "\n".join(out) + "\n" if out else ""


def votes_table(conn: sqlite3.Connection, measures: list[str]) -> str:
    def when(m: str) -> str:
        r = conn.execute("SELECT MIN(meeting_date) FROM (SELECT meeting_date FROM votes WHERE measure_id = ? UNION ALL "
                         "SELECT meeting_date FROM agenda_items WHERE measure_id = ?)", (m, m)).fetchone()
        return r[0] or ""
    rows = []
    for m in sorted(measures, key=lambda m: (when(m), m)):
        o = outcome(conn, m)
        rows.append((m, DID.get(m, ""), o.tally, day(o.on), o.page))
    return table(["Measure", "What it did", "Board vote", "Date", "Page"], rows)


def quotes(conn: sqlite3.Connection, deal: str) -> str:
    out = []
    for r in conn.execute("SELECT * FROM deal_quotes WHERE deal = ? AND COALESCE(checked, 1) = 1 ORDER BY said_on, page_number",
                          (deal,)):
        out.append(f"- **{r['about']}.** {r['speaker']}, {day(r['said_on'])}: \"{r['quote']}\" "
                   f"({cite(r['source_file'], r['page_number'])})")
    return "\n".join(out) + "\n" if out else ""


def _who(r: sqlite3.Row) -> str:
    if not r["name"]:
        return "not found"
    pct = f", {r['percent']:g}%" if r["percent"] is not None and "%" not in r["role"] else ""
    return f"{r['name']} ({r['role']}{pct})"


def owners_table(conn: sqlite3.Connection, sql: str, args: tuple = ()) -> str:
    rows = conn.execute("SELECT * FROM business_owners WHERE " + sql + " ORDER BY rowid", args).fetchall()
    return table(["Business", "Owner or officer", "As of", "Source", "Note"],
                 [(r["business"], _who(r), day(r["as_of"]), where(r["source_kind"], r["source"], r["url"], r["page_number"]),
                   r["note"]) for r in rows])


def item_vote(conn: sqlite3.Connection, member: str, on: str, po: str) -> tuple[str, str]:
    """What the minutes record for one member on one bill-list item that night, and the page: the exception they
    stated for its purchase order, else their answer on the whole list."""
    r = conn.execute("SELECT source_file, page_number FROM vote_exceptions WHERE commissioner = ? AND meeting_date = ? AND "
                     "reason = 'partial_abstention' AND instr(REPLACE(raw_text, '-', ''), REPLACE(?, '-', '')) > 0",
                     (member, on, po or "?")).fetchone()
    if r:
        return "abstained on this item", cite(*r)
    r = conn.execute("SELECT v.vote, v.source_file, v.page_number, p.text FROM votes v JOIN pages p USING (source_file, "
                     "page_number) WHERE v.commissioner = ? AND v.meeting_date = ? AND v.measure_id = 'BILLS' "
                     "AND v.action <> 'superseded'", (member, on)).fetchone()
    if not r:
        return "no minutes online", ""
    if r[0] == "ABSENT":
        return "absent", cite(r[1], r[2])
    moved = re.search(rf"(?i)move the bills\.\s*(?:COMMISSIONER|MAYOR) {member}: second", flat(r[3]))
    return (f"{r[0].lower()} on the whole list, no exception stated" + (", after seconding the motion" if moved else ""),
            cite(r[1], r[2]))


# ---------------------------------------------------------------------------
# sections
# ---------------------------------------------------------------------------

def _bloomfield(conn: sqlite3.Connection) -> list[str]:
    deal = "777 Bloomfield Avenue"
    rows = _deals(conn, deal)
    if not rows:
        return []
    out = ["### 2.1 777 Bloomfield Avenue, now the Early Childhood Center\n", sales_table(rows), notes(rows),
           "\n**Who owned the sellers, and the restaurant next door**\n", owners_table(conn, "deal = ?", (deal,))]

    # the 2023 and 2025 prices
    early = [r for r in rows if r["kind"] == "earlier_sale"]
    bought = next((r for r in rows if r["kind"] == "township_buys"), None)
    if len(early) == 2 and bought:
        paid = sum(r["price"] for r in early)
        out += ["\n**The two prices side by side**\n",
                table(["Part", "What the sellers paid Roche, " + day(early[0]["event_date"]),
                       "What Commissioner Evans said the Township was paying for, Jan 7, 2025"],
                      [("The building", usd(early[0]["price"]) + " (four of six units)", "\"in the 2.2 range from our appraisal\""),
                       ("The corner lot", usd(early[1]["price"]), "\"about $600,000\""),
                       ("The renovation", "not part of it", "\"$7 million\""),
                       ("Total", usd(paid), usd(bought["price"]))]),
                "This isn't a profit figure. The sellers chose how to split the 2023 price between the two deeds. The "
                "restaurant next door owned the other two units. The Township's price includes the renovation, and no record "
                "online shows what that cost the sellers.\n"]

    out += ["\n**How the Board voted**\n", votes_table(conn, _measures(rows))]
    study = said(conn, "c109df", 19, "to determine the feasibility of acquiring property for public use")
    if study:
        o = outcome(conn, "RES 271-24")
        out.append("Two months before the first of these ordinances was introduced, the Board set aside up to $150,000 "
                   f"{study}. The resolution, RES 271-24, didn't name the property. It passed {o.tally} on {day(o.on)}, and "
                   "Commissioner Tucci voted aye.\n")

    # payment by payment
    pays = conn.execute("SELECT meeting_date, COALESCE(po_number, ''), amount, source_file, page_number FROM payments "
                        "WHERE vendor_key GLOB '777NUTLEY*' ORDER BY meeting_date").fetchall()
    if pays:
        lines, count = [], defaultdict(int)
        for md, po, amount, src, pg in pays:
            vote, page = item_vote(conn, "TUCCI", md, po)
            if md[:4] == "2025":
                count[vote.split(" on ")[0].split(",")[0]] += 1
            lines.append((day(md), po, cents(amount), cite(src, pg), vote, page))
        bought_2025 = sum(p[2] for p in pays if p[0][:4] == "2025")
        out += ["\n**What the Township paid, and Commissioner Tucci's recorded vote each time**\n",
                table(["Bill list", "P.O. number", "Amount", "Page", "Tucci's vote", "Minutes"], lines),
                f"The 2025 payments add up to {usd(bought_2025)}, which is {usd(bought['price'] - bought_2025)} less than the "
                "price. No other payment of that size to the sellers is on a bill list online. For the "
                f"{sum(count.values())} payments of 2025 the minutes record {count['abstained']} abstentions, "
                f"{count['absent']} absences and {count['aye']} plain \"aye\" votes; {count['no minutes online']} meetings have "
                "no minutes online. The clerk read out department totals those nights, not the payees.\n",
                # Added 2026-12-29 (correction): the 2025 audit settles where the rest went.
                "*Updated 2026-12-29:* the 2025 audit's analysis of General Capital Fund cash shows $9,800,000.00 disbursed for "
                "Ord. 3574 in 2025 ($8,000,000.00 of note proceeds and $1,800,000.00 from the Capital Improvement Fund) and "
                "nothing left unexpended (`undated_financial_2025_Audit_14b4b2.pdf` p.113, C-3; p.114, C-4). The difference "
                "from the bill lists was therefore paid in 2025 outside the posted lists, most likely at the Dec 1, 2025 "
                "closing. The closing statement would confirm it.\n"]
    out += ["\n**What was said**\n", quotes(conn, deal)]
    rep = said(conn, "c1e1a3", 2, "introduced Mr. Gerard Tucci as the representative for the owners")
    out.append("\n**What the records don't show**\n\n"
               "- No record opened says which of the four owners is Commissioner Tucci's brother. The commissioner said a "
               "brother \"is part of an investment group who actually purchased that property\" "
               "(`2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf` p.49). The ownership form lists "
               "a Gerard Tucci with 25%" + (f", and the Planning Board's minutes say the owners' lawyer {rep}" if rep else "") +
               ". *Added 2026-12-29 (second review), pointers, not proof:* ELEC lists a Gerard Tucci of Nutley, \"business "
               "owner\" or \"management\" at Newark Pool Co., as giving to Commissioner Tucci's committees (six gifts, "
               "2012–2016); the commissioner's own 2020 disclosure statement lists \"Newark Pool Co. DBA Nutley Pool and "
               "Spa\" as his business interest (`FDSFiles_20.pdf` p.10); and a commercial business directory "
               "(myhomepro.org) lists Gerard Tucci as owner of Nutley Pools, 682 Passaic Avenue. A 2015 newspaper item names "
               "another brother, Thomas Tucci Jr. (The Observer, Nov 24, 2015). None of these says Gerard Tucci is the "
               "brother; a deed, a probate record or the LLC's filings would.\n"
               "- The Dec 2, 2025 bill list, the day after the deed, pays Guardian Title Services, LLC $24,442.00 "
               "(P.O. 25-04024) from the Revenue and Finance column, where every 777 payment was charged; Commissioner "
               "Tucci voted \"Aye, with the exception of Item Number 25-04024\" "
               "(`2025-12-02_minutes_BOC_Minutes_-_12-2-25_4d9c5b.pdf` p.5). The bill list doesn't say what it was "
               "for; a title charge for the 777 closing is likely but not shown (added 2026-12-29).\n- Commissioner Evans said Commissioner Tucci abstained \"on every item of the payments\". The table above "
               "shows three lists where the minutes record a plain \"aye\".\n- The appraisal, the purchase agreement, the "
               "renovation bills and the lease to the school district aren't online.\n")
    a = said(conn, "329f5a", 19, "to evaluate the area to determine whether designation of the Study Area as a condemnation "
                                 "\"area in need of redevelopment\" is appropriate")
    b = said(conn, "2c2d16", 34, "GOOD FAITH NEGOTIATIONS, IN ADVANCE OF CONDEMNATION PROCEEDINGS TO ACQUIRE CERTAIN REAL PROPERTY")
    if a and b:
        x, y = outcome(conn, "RES 83-21"), outcome(conn, "RES 299-21")
        out.append("\n**About two years before the investors bought it,** the Board had looked at taking the site itself. "
                   f"RES 83-21, passed {x.tally} on {day(x.on)}, asked the Planning Board to study 777 and 800 Bloomfield "
                   f"Avenue and three nearby lots {a}. RES 299-21, passed {y.tally} on {day(y.on)}, covered the corner lot and "
                   f"much of the Roche campus: {b}. No outcome was found online.\n")
    return out


def _bought(conn: sqlite3.Connection) -> str:
    out = ["## 2. Property the Township bought\n", *_bloomfield(conn)]
    deal = "Franklin Avenue town centre"
    rows = _deals(conn, deal)
    out += ["\n### 2.2 Franklin Avenue town centre\n",
            "The Township bought the Ciccolini property here in 2016 and sold it, with one more lot, to a redeveloper in "
            "2025. The redeveloper bought most of the neighbouring lots from their owners.\n", sales_table(rows), notes(rows),
            "\n**Who owns the companies**\n", owners_table(conn, "deal = ?", (deal,)),
            "\n**How the Board voted**\n", votes_table(conn, _measures(rows)), "\n**What was said**\n", quotes(conn, deal)]
    gel = said(conn, "c07e39", 18, "because of the conflict that was out there.")
    if gel:
        o = outcome(conn, "RES 154-20")
        out.append("\n**One seller's accounting firm was also hired by the Township.** The Board chose Geltrude and Company, "
                   "whose address was then 513 Franklin Avenue, for a forensic audit of the Volunteer Rescue Squad (RES 154-20, "
                   f"passed {o.tally} on {day(o.on)}; {o.page}). Commissioner Petracco said twelve days later that the firm was "
                   f"being replaced {gel}.\n")
    others = [r for r in _deals(conn, None, "township_buys") if r["deal"] not in ("777 Bloomfield Avenue", deal)]
    out += ["\n### 2.3 Other purchases\n", sales_table(others), notes(others), "\n**How the Board voted**\n",
            votes_table(conn, _measures(others)), "\n**What was said**\n",
            *[quotes(conn, d) for d in dict.fromkeys(r["deal"] for r in others)]]
    return "\n".join(out)


def _sold(conn: sqlite3.Connection) -> str:
    surplus = [r for r in _deals(conn, None, "township_sells") if r["deal"].startswith("Surplus")]
    land = [r for r in _deals(conn, None, "township_sells") if not r["deal"].startswith("Surplus")]
    lease = _deals(conn, None, "lease", "township_releases")
    total = sum(r["price"] or 0 for r in surplus)
    return "\n".join([
        "## 3. Property the Township sold, leased or gave up\n", "### 3.1 Land\n", sales_table(land), notes(land),
        "\n**How the Board voted**\n", votes_table(conn, _measures([r for r in land if r["deal"] != "Franklin Avenue town centre"])),
        *[quotes(conn, d) for d in dict.fromkeys(r["deal"] for r in land) if d != "Franklin Avenue town centre"],
        "\n### 3.2 Leases and a street given up\n",
        "For a lease, the seller is the landlord and the buyer is the tenant.\n", sales_table(lease), notes(lease),
        votes_table(conn, _measures(lease)),
        "\n### 3.3 Surplus vehicles and equipment\n",
        f"{len(surplus)} awards since 2018 add up to {usd(total)}. Sales through the auction site PropertyRoom.com and at towing "
        "yards aren't here, because the resolutions don't state what they brought in.\n",
        table(["Date", "Buyer", "What", "Price", "Measure", "Board vote", "Source"],
              [(day(r["event_date"]), r["buyer"], r["property"], _price(r), r["measures"], outcome(conn, r["measures"]),
                cite(r["source"], r["page_number"])) for r in surplus]), notes(surplus)])


def _private(conn: sqlite3.Connection) -> str:
    out = ["## 4. Private sales the Board had a part in\n",
           "The Township was neither buyer nor seller here. The Board approved a plan, a tax exemption, a redevelopment "
           "agreement or a licence tied to the property.\n"]
    for n, deal in enumerate(("116 Harrison Street (Diamond Spring)", "Roche campus", "507 Franklin Avenue (former Bella Luce)",
                              "800 Bloomfield Avenue"), 1):
        rows = _deals(conn, deal)
        if not rows:
            continue
        out += [f"\n### 4.{n} {deal}\n", sales_table(rows), notes(rows), "\n**Who owns the companies**\n",
                owners_table(conn, "deal = ?", (deal,))]
        if _measures(rows):
            out += ["\n**How the Board voted**\n", votes_table(conn, _measures(rows))]
        q = quotes(conn, deal)
        if q:
            out += ["\n**What was said**\n", q]
        if deal.startswith("116"):
            out.append("\nTwo of the four owners of 777 Nutley, LLC, Robert Grogan and John Canella, also owned the company "
                       "that sold this property. The two ownership forms give the same post-office box for Robert Grogan. "
                       "Resolution 383-24 says the Township was told of the sale on December 5, 2023; the deed is dated Aug 22, 2024. No record "
                       "opened names a commissioner's relative as an owner of Diamond Spring.\n")
    return "\n".join(out)


def _people_key(name: str) -> str:
    w = re.findall(r"[a-z]+", re.sub(r"(?i)\b(jr|sr|iii?)\b\.?", "", name).lower())
    return f"{w[0]} {w[-1]}" if len(w) > 1 else name.lower()


def shared_owners(conn: sqlite3.Connection) -> list[tuple[str, list[str]]]:
    """People the rows name for more than one business: [(name, [business, ...]), ...]."""
    by: dict[str, dict[str, None]] = defaultdict(dict)
    names: dict[str, str] = {}
    for biz, name in conn.execute("SELECT business, name FROM business_owners WHERE name <> '' ORDER BY rowid"):
        for one in re.split(r",\s+|\s+and\s+", name):
            if len(one.split()) > 1:
                by[_people_key(one)][biz] = None
                names.setdefault(_people_key(one), one)
    return [(names[k], list(v)) for k, v in by.items() if len(v) > 1]


def _others(conn: sqlite3.Connection) -> str:
    return "\n".join([
        "## 5. Other businesses and their owners\n",
        "These owners were named on an application to the Planning or Zoning Board, in testimony, or in a Board record. Firms "
        "that sell to the Township are in section 6.\n",
        owners_table(conn, "deal = '' AND business NOT IN (SELECT vendor FROM vendor_totals)"),
        "\n### 5.1 The same person behind more than one company\n",
        table(["Person", "Companies"], [(n, "; ".join(b)) for n, b in shared_owners(conn)])])


def _firms(conn: sqlite3.Connection) -> str:
    owners: dict[str, list[sqlite3.Row]] = defaultdict(list)
    for r in conn.execute("SELECT * FROM business_owners ORDER BY rowid"):
        owners[r["business"]].append(r)
    rows = conn.execute("SELECT * FROM vendor_totals WHERE kind = 'seller' ORDER BY paid DESC").fetchall()
    first, last = conn.execute("SELECT MIN(meeting_date), MAX(meeting_date) FROM payments").fetchone()

    def owner(v: str) -> str:
        return "; ".join(f"{_who(o)}, {where(o['source_kind'], o['source'], o['url'], o['page_number'])}"
                         if o["name"] else f"not named: {o['note']}" for o in owners[v]) if owners[v] else ""

    out = ["## 6. Firms that sell goods and services to the Township\n",
           f"These {len(rows)} firms were paid {usd(sum(r['paid'] for r in rows))} on the bill lists online, {day(first)} to "
           f"{day(last)}. Every private seller paid {usd(THRESHOLD)} or more in all is listed, as far as the scanned names can "
           "be read. Smaller ones are listed where they matter elsewhere or where a Board record names their owner. Schools, "
           "the county, water and sewer authorities, pensions, insurance funds, payroll and bond payments are left out. "
           "Different spellings of a name are added together. The owner column is empty where no public record or company page "
           "naming one was found.\n",
           table(["Firm", "What it sells", "Paid", "Payments", "First to last", "Owner or officer on record",
                  "Contract or list", "Note"],
                 [(r["vendor"], r["sells"], cents(r["paid"]), r["payments"], f"{r['first_payment']} to {r['last_payment']}",
                   owner(r["vendor"]), " ".join(x for x in (r["measure_id"], cite(r["source_file"], r["page_number"])) if x),
                   r["note"]) for r in rows])]

    # the firms' own campaign gifts (name matches; section 6.8 of the knowledge report has the rest)
    gifts: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(lambda: [0, 0.0]))
    for keys, who, n, amount in conn.execute(
            "SELECT name_key, member_key, contributions, contributed FROM campaign_vendor_matches "
            "WHERE match_basis = 'contributor' AND individual = 0"):
        for r in rows:
            if any(k.rstrip("*").startswith(keys) or keys.startswith(k.rstrip("*")) for k in r["vendor_keys"].split(";")
                   if len(k.rstrip("*")) >= 6 and not k.startswith("*")):
                g = gifts[r["vendor"]][who]
                g[0], g[1] = g[0] + n, g[1] + amount
                break
    if gifts:
        out += ["\n### 6.1 Firms on this list that gave to a commissioner's campaign in the firm's own name\n",
                "From the ELEC contributions file, matched by name. "
                "Section 6.8 of the knowledge report covers these gifts and the pay-to-play rules.\n",
                table(["Firm", "Gifts"], [(v, "; ".join(f"{w.title()} {cents(a)} ({n} gift{'s' if n > 1 else ''})"
                                                       for w, (n, a) in g.items()))
                                          for v, g in sorted(gifts.items(), key=lambda kv: -sum(x[1] for x in kv[1].values()))])]
    return "\n".join(out)


def _not_sales(conn: sqlite3.Connection) -> str:
    rows = conn.execute("SELECT * FROM vendor_totals WHERE kind IN ('refund', 'lien') ORDER BY kind DESC, paid DESC").fetchall()
    return "\n".join([
        "## 7. Payments that look like sales but aren't\n",
        "These companies were paid large sums without selling anything to the Township. Some got tax refunds, settlements or "
        "service payments for property they own. The others buy unpaid tax bills at auction: when the owner pays, the money "
        "passes through the Township to them. Banks that hold such liens for investors were paid too and aren't all listed.\n",
        table(["Company", "Why it was paid", "Paid", "Payments", "First to last", "Record", "Note"],
              [(r["vendor"], r["sells"], cents(r["paid"]), r["payments"], f"{r['first_payment']} to {r['last_payment']}",
                " ".join(x for x in (r["measure_id"], cite(r["source_file"], r["page_number"])) if x), r["note"])
               for r in rows])])


def _own_businesses(conn: sqlite3.Connection) -> str:
    plain = ("Township of Nutley", "State of NJ PERS", "Social Security", "Rental", "Landlord", "Job", "County of Essex",
             "Nutley BOE")
    held: dict[tuple[str, str], list] = {}
    for key, year, file, page, name in conn.execute(
            "SELECT s.member_key, s.year_of_service, s.file_name, i.page_number, i.name FROM disclosure_items i JOIN "
            "disclosure_statements s USING (fds_id) WHERE s.member_key <> '' AND i.none_reported = 0 AND i.whose = 'Self' AND "
            "i.section IN ('A', 'C', 'D') ORDER BY s.member_key, s.year_of_service"):
        if name in plain:
            continue
        name = "their own practice (listed under the member's name)" if name.startswith("[filer") else name
        h = held.setdefault((key, re.sub(r"^.*DBA ", "", name)), [set(), f"{file} p.{page}"])
        h[0].add(year)
    pattern = {"Petracco and Sons Deli": ("PETRACCO*",), "Nutley Pool and Spa": ("NUTLEYPOOL*", "NEWARKPOOL*"),
               "PricewaterhouseCoopers LLC": ("PRICEWATERHOUSE*", "PWC*"), "NECHN": ("NORTHWESTESSEXCOMM*", "*NWESSEX*")}

    def paid(keys: tuple[str, ...]) -> str:
        n, total = conn.execute("SELECT COUNT(*), SUM(amount) FROM payments WHERE " +
                                " OR ".join(["vendor_key GLOB ?"] * len(keys)), keys).fetchone()
        return f"{cents(total)} in {n} payments" if n else "no payment found"

    rows = [(key.title(), name, ", ".join(str(y) for y in sorted(years)), src,
             paid(pattern[name]) if name in pattern else "not looked up by name")
            for (key, name), (years, src) in held.items() if key]
    for key, first, last in conn.execute("SELECT member_key, MIN(year_of_service), MAX(year_of_service) FROM "
                                         "disclosure_statements WHERE member_key <> '' GROUP BY 1"):
        if key not in {k for k, _ in held}:
            rows.append((key.title(), "none listed", f"{first} to {last}", "", ""))
    out = ["## 8. The commissioners' own businesses\n",
           "From the State disclosure forms supplied for this project. Jobs, rentals, pensions and Township pay are left "
           "out. Commissioner Tucci's only form on file is for 2020.\n",
           table(["Commissioner", "Business or employer", "Forms", "Form page", "Paid by the Township"], rows)]
    ceo = said(conn, "ro-g-tucci", 1, "He previously served as the CEO of Northwest Essex Community Healthcare Network")
    named = conn.execute("SELECT DISTINCT measure_id FROM agenda_items WHERE description LIKE '%NECHN%' OR description LIKE "
                         "'%Northwest Essex%'").fetchall()
    rows = []
    for m in dict.fromkeys([*NECHN, *(r[0] for r in named)]):
        r = conn.execute("SELECT meeting_date, vote, source_file, MIN(page_number) FROM votes WHERE measure_id = ? AND "
                         "commissioner = 'TUCCI' AND action <> 'superseded' GROUP BY 1, 2, 3 ORDER BY 1 DESC", (m,)).fetchone()
        a = conn.execute("SELECT meeting_date, source_file, page_number, description FROM agenda_items WHERE measure_id = ?",
                         (m,)).fetchone()
        e = conn.execute("SELECT raw_text, source_file, page_number FROM vote_exceptions WHERE measure_id = ? AND commissioner = "
                         "'TUCCI' AND reason = 'source_conflict'", (m,)).fetchone()
        if r and e:
            spoken = re.sub(r"^transcript=(\w+).*", r"\1", e[0]).lower()
            rows.append((r[0], m, f"{r[1].lower()} on the signed form, \"{spoken}\" in the minutes",
                         f"{cite(r[2], r[3])}; {cite(e[1], e[2])}"))
        elif r:
            rows.append((r[0], m, r[1].lower(), cite(r[2], r[3])))
        elif a:
            rows.append((a[0], m, "tabled, no vote" if "(TABLED" in a[3].upper() else "no vote online", cite(a[1], a[2])))
    if rows:
        out.append("\n**NECHN** is Northwest Essex Community Healthcare Network, a nonprofit the Township pays for health "
                   "services." + (f" The Township's website says of Commissioner Tucci: {ceo}." if ceo else "") +
                   " It doesn't say when. Commissioner Tucci's recorded vote on each NECHN contract:\n")
        out.append(table(["Date", "Resolution", "Tucci's vote", "Source"], [(day(d), m, v, c) for d, m, v, c in sorted(rows)]))
    lines = []
    for b in OFFICER_BUSINESSES:
        if b.vendor:
            r = conn.execute("SELECT paid, payments FROM vendor_totals WHERE vendor LIKE ?", (b.vendor + "%",)).fetchone()
            text = f"{cents(r[0])} in {r[1]} payments" if r else "not looked up"
        else:
            text = paid(b.keys)
        lines.append((b.role, b.business, b.relation, f"`{b.form}`", text))
    out += ["\n### 8.1 Businesses that other Township officers and board members disclosed, and the Township paid\n",
            "People are listed by role, not by name. Several of these firms hold the job through the Board's own contract, so "
            "the payments are what the contract provides for.\n",
            table(["Role", "Business", "Disclosed as", "Form", "Paid by the Township"], lines)]
    return "\n".join(out)


def _licences(conn: sqlite3.Connection) -> str:
    rows = conn.execute("SELECT * FROM licence_transfers ORDER BY meeting_date, measure_id").fetchall()
    def firm(name: str, trade: str) -> str:
        return name + (f" ({trade})" if trade else "")
    return "\n".join([
        "## 9. Liquor licences that changed hands\n",
        f"The Board approved {len(rows)} transfers in the records online. The resolutions don't give the price or name the "
        "people behind the companies. The licence applications do, and the Clerk holds them.\n",
        table(["Date", "Resolution", "From", "To", "Premises", "Board vote", "Source", "Note"],
              [(day(r["meeting_date"]), r["measure_id"], firm(r["seller"], r["seller_trade_name"]),
                firm(r["buyer"], r["buyer_trade_name"]), r["premises"], outcome(conn, r["measure_id"]),
                cite(r["source_file"], r["page_number"]), r["note"]) for r in rows])])


def _law(conn: sqlite3.Connection) -> str:
    rows = []
    for what, citation, rx in LAWS:
        words = _law_clause(conn, citation, rx)
        if words:
            rows.append((what, citation, f"\"{words}\""))
        else:
            log.warning("clause not found: %s", citation)
    return "\n".join(["## 10. The law behind these sales, in its own words\n", table(["Subject", "Law", "Text"], rows),
                      "A brother isn't \"immediate family\" under that definition. Whether an "
                      "official had an \"indirect\" or \"personal involvement\" is a question for the State's Local Finance "
                      "Board. This report doesn't answer it.\n"])


def _missing() -> str:
    return ("## 11. What the records don't show, and who holds it\n\n"
            "Ask the Municipal Clerk for these under the Open Public Records Act (OPRA):\n\n"
            "1. **777 Bloomfield Avenue:** the appraisal, the installment purchase agreement, the renovation bills and progress "
            "certificates, the closing statement showing how the last $770,000 was paid outside the posted bill lists "
            "(the 2025 audit shows it disbursed in 2025), the Guardian Title invoice behind P.O. 25-04024, and the lease to "
            "the Board of Education.\n"
            "2. **Who owns the firms that win bids:** the ownership statement each bidder must file (N.J.S.A. 52:25-24.2). It "
            "would name the owners of F. Basso Jr. and the paving, roofing and field contractors.\n"
            "3. **Who owns the redevelopers:** the ownership pages of the applications and agreements of Nutley Town Center "
            "Redevelopers, Soho Park Realty and ORO NJ.\n"
            "4. **Liquor licences:** the ownership pages of the transfer applications, and any stated price.\n"
            "5. **The 2020 CAN-AM Defender sold for $200.00 (RES 43-26):** the bids opened Feb 24, 2026 and the signed "
            "resolution. The posted form's vote table is blank.\n"
            "6. **Missing minutes** of Dec 3 and 17, 2024, and Mar 18 and Sept 2, 2025, when 777 Bloomfield Avenue was "
            "introduced or paid for.\n\n"
            "**Another way to find a company's officers:** the State sells a status report on any company for $5.00 "
            "([fee list](https://www.nj.gov/treasury/revenue/fees.shtml)). It lists the registered agent and the officers, "
            "directors or managers on file ([what a report contains](https://www.nj.gov/treasury/revenue//guiderequest.shtml)). "
            "It doesn't list owners' shares, and none was bought for this report.\n")


def _plain(name: str) -> str:
    """A company's name for comparing: without a remark in brackets, 'Inc.', 'LLC', 'Company' or punctuation."""
    bare = re.sub(r"\([^)]*\)", " ", name)
    return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"(?i)\b(?:l\.?l\.?c|inc|corp|company)\b\.?", " ", bare).lower()))


def behind(conn: sqlite3.Connection, party: str, on: str, depth: int = 2) -> str:
    """Who is on record behind a company that sold or bought: the owners or officers in the record nearest in time to
    the sale, any manager or principal another record names, and the people behind a parent company."""
    rows = conn.execute("SELECT * FROM business_owners WHERE name <> '' ORDER BY rowid").fetchall()
    known = {_plain(r["business"]) for r in rows}
    out: list[str] = []
    seen: set[str] = set()
    for one in [party] if _plain(party) in known else re.split(r"\s+and\s+(?=[\dA-Z])", party):
        mine = [r for r in rows if _plain(r["business"]) == _plain(one)]
        if not mine:
            continue
        near = min((abs((dt.date.fromisoformat(r["as_of"]) - dt.date.fromisoformat(on)).days), r["as_of"]) for r in mine)[1]
        # an older form's shares are out of date; a manager or principal named elsewhere is not
        named = [r for r in mine if (r["as_of"] == near or r["percent"] is None) and r["name"] not in seen]
        seen |= {r["name"] for r in named}
        shares = {r["percent"] for r in named}
        if len(named) > 1 and len(shares) == 1 and None not in shares:
            out.append(f"{_list([r['name'] for r in named])} ({shares.pop():g}% each)")
            continue
        for r in named:
            upper = behind(conn, r["name"], on, depth - 1) if depth > 1 else ""
            out.append(_who(r) + (f", and behind it {upper}" if upper else ""))
    return "; ".join(out)


def glance(conn: sqlite3.Connection, least: int = 500_000) -> str:
    """The main property sales in one table: what sold, for how much, and who is on record on each side."""
    def side(party: str, on: str) -> str:
        if party.startswith("Township of Nutley"):
            return "**Township of Nutley**"
        who = behind(conn, party, on)
        return party + (f": {who}" if who else "")
    rows = conn.execute("SELECT * FROM property_deals WHERE price >= ? ORDER BY kind LIKE 'township%' DESC, price DESC, event_date",
                        (least,)).fetchall()
    return table(["Price", "Date", "What", "Seller, and who is behind it", "Buyer, and who is behind it"],
                 [(usd(r["price"]), day(r["event_date"]), r["property"], side(r["seller"], r["event_date"]),
                   side(r["buyer"], r["event_date"])) for r in rows])


def top_sellers(conn: sqlite3.Connection, n: int = 15) -> str:
    """The firms the Township paid the most on the bill lists, with the owner or officer on record."""
    owners: dict[str, list[str]] = defaultdict(list)
    for r in conn.execute("SELECT * FROM business_owners WHERE name <> '' AND role NOT LIKE '%under its contract%' ORDER BY rowid"):
        owners[r["business"]].append(_who(r))
    rows = conn.execute("SELECT vendor, sells, paid FROM vendor_totals WHERE kind = 'seller' ORDER BY paid DESC LIMIT ?", (n,))
    return table(["Paid since 2016", "Firm", "What it sells the Township", "Who owns or runs it, on record"],
                 [(cents(r["paid"]), r["vendor"], r["sells"], "; ".join(owners[r["vendor"]]) or "none found") for r in rows])


def points(conn: sqlite3.Connection) -> str:
    """The numbered short answer. Its section numbers are those of this report."""
    sellers = conn.execute("SELECT vendor, sells, paid FROM vendor_totals WHERE kind = 'seller' ORDER BY paid DESC").fetchall()
    named = conn.execute("SELECT COUNT(DISTINCT vendor) FROM vendor_totals v JOIN business_owners b ON b.business = v.vendor "
                         "WHERE v.kind = 'seller' AND b.name <> '' AND b.role NOT LIKE '%under its contract%'").fetchone()[0]
    known = {r[0] for r in conn.execute("SELECT DISTINCT business FROM business_owners WHERE name <> '' AND role NOT LIKE "
                                        "'%under its contract%'")}
    top15 = sum(v in known for v, _, _ in sellers[:15])
    missing = [re.sub(r",? (?:Inc\.|LLC|Rubbish Removal, Inc\.)$", "", v) for v, _, _ in sellers[:15] if v not in known]
    gap = f"No name could be confirmed for {_list(missing).rstrip('.')}. " if missing else ""
    top = "; ".join(f"{re.sub(r' [(].*', '', v)} {usd(p)} ({s[0].lower() + s[1:]})" for v, s, p in sellers[:6])
    campus = _deals(conn, "Roche campus")
    roche = sum(r["price"] or 0 for r in campus if r["event_date"][:4] == "2016")
    resold = "Since then " + _list([f"{r['property'].split(',')[0]} sold for {usd(r['price'])} ({day(r['event_date'])})" for r in
                                    sorted(campus, key=lambda r: -(r["price"] or 0)) if r["event_date"][:4] > "2016"])
    nechn = conn.execute("SELECT SUM(amount) FROM payments WHERE vendor_key GLOB 'NORTHWESTESSEXCOMM*' OR vendor_key GLOB "
                         "'*NWESSEX*'").fetchone()[0]
    return ("1. **The largest purchase is 777 Bloomfield Avenue, $9,800,000.** The sellers were 777 Nutley, LLC and 413 Nutley, "
            "LLC. A Planning Board form lists four owners of 777 Nutley with 25% each: Robert Grogan, Gerard Tucci, Charles "
            "Gambino and John Canella. Gerard Tucci signed the deed. The two companies had paid Roche $1,800,000 in Dec 2023 "
            "for four of the building's six units and the corner lot. The Township's price includes a full renovation, which Commissioner Evans "
            "put at $7 million. Commissioner Tucci told the public that a brother belongs to the group that bought it "
            "(section 2.1).\n"
            "2. **On Franklin Avenue the Township was buyer, then seller.** It paid 8 CB Realty, LLC (Robert V. Ciccolini) "
            "$3,425,000 in 2016. In Dec 2025 it sold that land and one more lot for $4,500,000 to a company of JMF Properties "
            "(section 2.2).\n"
            f"3. **The largest private sales are on the former Roche campus.** Roche sold it in 2016 for {usd(roche)} to two "
            "companies behind the ON3 project, partly owned by Baupost funds, with Prism's Eugene Diaz as managing member. "
            f"{resold} (section 4.2).\n"
            "4. **Two investors were in two of these deals.** Robert Grogan and John Canella owned half of 777 Nutley. They also "
            "owned all of Diamond Spring, which sold the pool club at 116 Harrison Street for $6,150,000 in Aug 2024, while its "
            "tax exemption was before the Board (section 4.1).\n"
            f"5. **{len(sellers)} firms sold the Township {usd(sum(p for _, _, p in sellers))} of goods and services** on the bill "
            f"lists since 2016. The six largest: {top} (section 6).\n"
            f"6. **Who owns or runs the firm is on record for {named} of those {len(sellers)}, including {top15} of the 15 paid the most.** "
            f"{gap}The Township holds signed ownership statements from bidders but doesn't post them (section 11).\n"
            "7. **The commissioners' own businesses:** no payment to Nutley Pool and Spa, Petracco and Sons Deli or "
            f"PricewaterhouseCoopers is on the bill lists. The Township paid NECHN {usd(nechn)}. Commissioner Tucci once ran "
            "that nonprofit, and abstained or was absent on each of its contracts since 2012 (section 8).\n")


# ---------------------------------------------------------------------------
# cross-links: owners and firms beside gifts, addresses, disclosures and votes (tables from boc_ownership.py)
# ---------------------------------------------------------------------------

class CrossLink(NamedTuple):
    """One tie between two records, with what it rests on and where both ends can be checked."""
    kind: str
    business: str
    who: str                       # the principal, a spouse, the firm itself or people listing it as employer
    tie: str
    rests_on: str
    sources: tuple[str, ...]       # each with its page or row and its provenance
    entity_id: str = ""
    member: str = ""


def _prov(document_type: str) -> str:
    return "official Township record" if document_type == "township_record" else "outside record"


def _cited(src: str, page: int | None, document_type: str) -> str:
    at = (f"`{src}` " + (f"row {page}" if src.endswith((".xlsx", ".csv")) else f"p.{page}")) if page else src
    return f"{at} ({_prov(document_type)})"


def _firm_key(name: str) -> str:
    """'NEWARK POOLS LLC', 'Newark Pool Co.' and 'NEWARK POOL COMPANY LLC' agree; general names give ''."""
    from boc_campaign import _GENERIC_KEYS, payee_family
    k = payee_family(name)
    return "" if len(k) < 6 or k in _GENERIC_KEYS else k.rstrip("S")


def _principals(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute("SELECT e.legal_name, p.* FROM business_principals p JOIN business_entities e USING (entity_id) "
                        "WHERE p.role NOT IN ('no_10pct_holder', 'dba_filer', 'liquor_licensee') ORDER BY e.legal_name, "
                        "p.role LIKE 'owner%' DESC, p.ownership_pct IS NULL, p.effective_date DESC").fetchall()


def donor_links(conn: sqlite3.Connection) -> list[CrossLink]:
    """Firms and their principals who gave to a commissioner: under the firm's name, by a principal, by the spouse a
    principal's own disclosure names, or by people who list the firm as employer."""
    from boc_ownership import person_key
    gifts = conn.execute("SELECT * FROM campaign_contributions ORDER BY contribution_date").fetchall()
    by_person, by_firm, by_employer = defaultdict(list), defaultdict(list), defaultdict(list)
    for g in gifts:
        if g["is_individual"]:
            by_person[person_key(g["contributor"] or "")].append(g)
        else:
            by_firm[_firm_key(g["contributor"] or "")].append(g)
        by_employer[_firm_key(g["employer"] or "")].append(g)
    spouses = {person_key(f): s for f, s in conn.execute(
        "SELECT filer, spouse_name FROM disclosure_statements WHERE spouse_name <> ''")} if conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'disclosure_statements'").fetchone() else {}
    out: list[CrossLink] = []

    def add(kind: str, biz: str, who: str, rows: list, rests: str, src: tuple[str, ...], eid: str) -> None:
        per: dict[str, list] = defaultdict(list)
        for g in rows:
            per[g["recipient"]].append(g)
        for to, gs in per.items():
            yrs = sorted({(g["contribution_date"] or "")[:4] for g in gs} - {""})
            at = ", ".join(str(g["row_number"]) for g in gs[:12]) + (" and others" if len(gs) > 12 else "")
            out.append(CrossLink(kind, biz, who, f"{len(gs)} gift{'s' * (len(gs) > 1)}, {cents(sum(g['amount'] for g in gs))}, to {to.title()} "
                                 f"({'\u2013'.join(sorted({yrs[0], yrs[-1]}))})" if yrs else f"{len(gs)} gifts to {to.title()}", rests,
                                 (*src, f"`{gs[0]['source_file']}` rows {at} (outside record)"), eid, gs[0]["member_key"] or ""))
    done = set()
    for p in _principals(conn):
        spouse_of = re.sub(r"^.*\(spouse of (.+)\)$", r"\1", p["person_or_parent_entity_name"])
        k = person_key(spouse_of)
        if p["principal_kind"] != "person" or not k or (p["entity_id"], k, spouse_of != p["person_or_parent_entity_name"]) in done:
            continue
        if p["role"] == "fds_business_interest" and not dealings(conn, p["entity_id"]):
            continue                                    # an official's own investment that never met the Township
        done.add((p["entity_id"], k, spouse_of != p["person_or_parent_entity_name"]))
        src = (_cited(p["source_file"], p["page_number"], p["document_type"]),)
        firm = _firm_key(p["legal_name"])
        if spouse_of == p["person_or_parent_entity_name"]:
            same = [g for g in by_person.get(k, []) if firm and _firm_key(g["employer"] or "") == firm]
            rest = [g for g in by_person.get(k, []) if g not in same]
            role = p["role"].replace("_", " ")
            if same:
                add("principal gave", p["legal_name"], f"{spouse_of} ({role})", same, "same name, and ELEC lists this firm as the employer", src, p["entity_id"])
            if rest:
                add("principal gave", p["legal_name"], f"{spouse_of} ({role})", rest, "same first and last name only", src, p["entity_id"])
        if spouses.get(k) and by_person.get(person_key(spouses[k])):
            add("spouse gave", p["legal_name"], f"{spouses[k]} (spouse of {spouse_of})", by_person[person_key(spouses[k])],
                "the spouse named in the filer's own disclosure; same first and last name", src, p["entity_id"])
    firms: dict[str, sqlite3.Row] = {}
    for e in conn.execute("SELECT DISTINCT e.entity_id, e.legal_name, v.source_file, v.page_number FROM business_entities e JOIN vendor_totals v "
                          "ON v.kind = 'seller' AND v.vendor = e.legal_name UNION SELECT DISTINCT e.entity_id, e.legal_name, f.source_file, f.page_number "
                          "FROM business_entities e JOIN ownership_filings f USING (entity_id)").fetchall():
        k = _firm_key(e["legal_name"])
        if k and k not in firms:                        # 'Gaccione Pomaco' and 'Gaccione & Pomaco' are one giver
            firms[k] = e
    for k, e in firms.items():
        src = (_cited(e["source_file"], e["page_number"], "township_record"),) if e["source_file"] else ()
        if by_firm.get(k):
            add("firm gave", e["legal_name"], "the firm itself", by_firm[k], "same business name", src, e["entity_id"])
        named = [g for g in by_employer.get(k, []) if g["is_individual"]]
        if named:
            add("employees gave", e["legal_name"], ", ".join(sorted({g["contributor"].title() for g in named})) + " (listing it as employer)", named,
                "the employer ELEC prints; an employee isn't an owner", src, e["entity_id"])
    return sorted(set(out), key=lambda x: (x.kind, x.business, x.who))


def certified_then_gave(conn: sqlite3.Connection) -> list[tuple]:
    """Firms whose certification a resolution relies on, with a gift over $200 in the firm's own name in the 365 days before:
    (firm, meeting, measure, gift date, amount, recipient, certification page, ELEC row)."""
    out = []
    gifts = [(g, _firm_key(g["contributor"] or "")) for g in conn.execute(
        "SELECT * FROM campaign_contributions WHERE is_individual = 0 AND amount > 200 AND contribution_date IS NOT NULL")]
    for f in conn.execute("SELECT f.*, e.legal_name FROM ownership_filings f JOIN business_entities e USING (entity_id) WHERE f.kind = "
                          "'disclosure_certification' AND f.filing_date IS NOT NULL ORDER BY f.filing_date").fetchall():
        k, on = _firm_key(f["legal_name"]), dt.date.fromisoformat(f["filing_date"])
        for g, gk in gifts:
            if k and gk == k and 0 <= (on - dt.date.fromisoformat(g["contribution_date"][:10])).days <= 365:
                out.append((f["legal_name"], f["filing_date"], f["measure_id"] or "", g["contribution_date"][:10], g["amount"],
                            g["recipient"].title(), _cited(f["source_file"], f["page_number"], "township_record"),
                            f"`{g['source_file']}` row {g['row_number']} (outside record)", f["verbatim_quote"]))
    return out


def dealings(conn: sqlite3.Connection, entity_id: str) -> list[str]:
    """What a business has to do with the Township, in a few words each."""
    name = conn.execute("SELECT legal_name FROM business_entities WHERE entity_id = ?", (entity_id,)).fetchone()
    if not name:
        return []
    out = [f"paid {usd(r[1])}" for r in conn.execute("SELECT vendor, paid FROM vendor_totals WHERE kind = 'seller' AND (vendor = ? OR "
                                                     "instr(vendor, ? || ' ('))", (name[0], name[0]))]
    if conn.execute("SELECT 1 FROM property_deals WHERE instr(seller, ?) OR instr(buyer, ?)", (name[0], name[0])).fetchone():
        out.append("party to a property sale")
    kinds = {r[0] for r in conn.execute("SELECT DISTINCT kind FROM ownership_filings WHERE entity_id = ?", (entity_id,))}
    if kinds & {"land_use_form", "land_use_form_blank", "land_use_applicant"}:
        out.append("land-use applicant")
    if "disclosure_certification" in kinds:
        out.append("no-bid contract certification")
    if conn.execute("SELECT 1 FROM business_principals WHERE principal_entity_id = ? AND role = 'liquor_licensee'", (entity_id,)).fetchone():
        out.append("liquor licensee")
    return out


def address_links(conn: sqlite3.Connection) -> list[tuple[str, str, list[tuple[str, str, str]]]]:
    """[(address, basis, [(name, dealings, source)])] for addresses or agents that different businesses share."""
    groups: dict[tuple[str, str], list] = defaultdict(list)
    for r in conn.execute("SELECT * FROM address_clusters ORDER BY basis, normalized_address, member_name"):
        groups[(r["normalized_address"], r["basis"])].append(
            (r["member_name"], "; ".join(dealings(conn, r["entity_id"] or "")) or r["member_kind"],
             _cited(r["source_file"], r["page_number"], r["document_type"])))
    return [(a, b, rows) for (a, b), rows in groups.items()]


def entity_votes(conn: sqlite3.Connection, entity_id: str, member: str) -> list[tuple[str, str, str, str]]:
    """How one commissioner voted on measures that name a business: (measure, date, vote, page)."""
    from boc_campaign import resolutions_naming
    name = conn.execute("SELECT legal_name FROM business_entities WHERE entity_id = ?", (entity_id,)).fetchone()[0]
    ms = {m.split(" (")[0] for m in resolutions_naming(conn, [name])}
    for (m,) in conn.execute("SELECT measures FROM property_deals WHERE instr(seller, ?) OR instr(buyer, ?)", (name, name)):
        ms |= {x for x in m.split(";") if x}
    out = []
    for m in ms:
        for md, vote, src, pg in conn.execute("SELECT meeting_date, vote, source_file, MIN(page_number) FROM votes WHERE measure_id = ? AND "
                                              "commissioner = ? AND action NOT IN ('superseded', 'introduction') GROUP BY 1, 2", (m, member)):
            out.append((m, md, vote, cite(src, pg)))
    return sorted(set(out), key=lambda r: (r[1], r[0]))


def official_overlaps(conn: sqlite3.Connection) -> list[CrossLink]:
    """Where an official's own disclosure meets a business on record: the disclosed business deals with the Township, or a
    business's principal works for or owns the firm the official disclosed. ``member`` is set for commissioners, whose
    votes ``entity_votes`` then lists."""
    from boc_ownership import find_entity, person_key
    disclosed: dict[str, list] = defaultdict(list)
    out: list[CrossLink] = []
    for i in conn.execute("SELECT i.name, i.whose, i.section, i.page_number, s.filer, s.spouse_name, s.file_name, s.year_of_service, s.member_key, (SELECT "
                          "GROUP_CONCAT(DISTINCT p.position) FROM disclosure_positions p WHERE p.fds_id = s.fds_id) AS post FROM "
                          "disclosure_items i JOIN disclosure_statements s USING (fds_id) WHERE i.none_reported = 0 AND i.section IN ('A', 'D') "
                          "AND i.whose IN ('Self', 'Spouse') ORDER BY s.year_of_service DESC").fetchall():
        for part in re.split(r"(?i)\s+(?:dba|d/b/a|t/a)\s+", i["name"]):
            if k := _firm_key(part):
                disclosed[k].append(i)
            eid = find_entity(conn, part)
            deals = dealings(conn, eid) if eid else []
            if deals:
                filer = i["filer"].title() if i["filer"].islower() or i["filer"].isupper() else i["filer"]
                who = f"{i['spouse_name'] or 'spouse'} (spouse of {filer})" if i["whose"] == "Spouse" else filer
                what = "source of income" if i["section"] == "A" else "business interest"
                name = conn.execute("SELECT legal_name FROM business_entities WHERE entity_id = ?", (eid,)).fetchone()[0]
                if not any(x.entity_id == eid and x.who.startswith(who) and x.kind == "disclosed business deals with the Township" for x in out):
                    out.append(CrossLink("disclosed business deals with the Township", name, f"{who}, {i['post']}" if i["post"] else who, "; ".join(deals),
                                         f"disclosed as a {what} for {i['year_of_service']}",
                                         (_cited(i["file_name"], i["page_number"], "outside_record"),), eid, i["member_key"] or ""))
    seen = set()
    for p in _principals(conn):
        k = person_key(p["person_or_parent_entity_name"])
        if p["principal_kind"] != "person" or not k or p["role"] == "fds_business_interest" or (p["entity_id"], k) in seen:
            continue
        seen.add((p["entity_id"], k))
        for g in conn.execute("SELECT DISTINCT contributor, employer, occupation, source_file, MIN(row_number) AS row_number FROM campaign_contributions "
                              "WHERE is_individual = 1 AND employer <> '' GROUP BY contributor, employer").fetchall():
            ek = _firm_key(g["employer"])
            if person_key(g["contributor"]) != k or not ek:
                continue
            hit = disclosed.get(ek)
            if hit and _firm_key(p["legal_name"]) != ek and not any(x.kind.startswith("shares") and x.entity_id == p["entity_id"] and k == person_key(x.who.split(" (")[0]) for x in out):
                i = hit[0]
                out.append(CrossLink("shares a business with an official", p["legal_name"], f"{p['person_or_parent_entity_name']} ({p['role'].replace('_', ' ')})",
                                     f"ELEC lists {g['employer'].title()} as the employer ({(g['occupation'] or 'no occupation given').lower()}); {i['filer']} "
                                     f"disclosed \"{i['name']}\" for {i['year_of_service']}",
                                     "same business name in both records, and the giver's first and last name",
                                     (_cited(p["source_file"], p["page_number"], p["document_type"]), f"`{g['source_file']}` row {g['row_number']} (outside record)",
                                      _cited(i["file_name"], i["page_number"], "outside_record")), p["entity_id"], i["member_key"] or ""))
    return out


def _short_answer(conn: sqlite3.Connection) -> str:
    return ("## 1. The short answer\n\n" + points(conn) +
            "\n### 1.1 The main property sales at a glance\n\n"
            "Sales of $500,000 or more: the Township's own first, then the private sales the Board had a part in. Sections 2 to 4 "
            "cite the deed or State record for each sale and the source for each owner. The owners are those in the record nearest "
            "to the sale, which can be a year or more away. A company with no name after it has no owner in the records opened.\n\n"
            + glance(conn) + "\n\n"
            "### 1.2 The 15 firms paid the most\n\n"
            "Totals add up the bill lists from 2016 to 2026; section 6 has all of them with their sources.\n\n"
            + top_sellers(conn) + "\n")


def build(conn: sqlite3.Connection, today: str) -> str | None:
    """Write ``reports/who_sells_to_whom.md`` and its CSV files. Returns the file's name, or None with no data."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'property_deals'").fetchone() or \
            not conn.execute("SELECT 1 FROM property_deals LIMIT 1").fetchone():
        return None
    head = ("# Who sells to whom, and who owns the businesses\n\n"
            f"Nutley Board of Commissioners knowledge base, built {day(today)}. It covers land and buildings, goods and "
            "services, surplus equipment and liquor licences. Sales, owners and votes carry the page, deed or website they came "
            "from. Totals add up the bill lists.\n\n"
            "**How to read it.** People are named in the role a public record gives them.\n\n"
            "**Sources.** A file name in `this style` is a Township document. \"Essex County Register, instrument …\" is a deed in "
            "the [Register's public search](https://press.essexregister.com/prodpress/TermsOfUse.aspx). \"State sales file\" is the "
            "[Division of Taxation's list of deeds](https://www.nj.gov/treasury/taxation/lpt/statdata.shtml).\n")
    parts = [head, _short_answer(conn), _bought(conn), _sold(conn), _private(conn), _others(conn), _firms(conn),
             _not_sales(conn), _own_businesses(conn), _licences(conn), _law(conn), _missing()]
    (OUT_DIR / FILE).write_text("\n".join(p.rstrip() + "\n" for p in parts), encoding="utf-8")
    for name in ("property_deals", "business_owners", "licence_transfers", "vendor_totals"):
        cur = conn.execute(f"SELECT * FROM {name}")
        write_csv(f"{name}.csv", [d[0] for d in cur.description], [tuple(r) for r in cur])
    return FILE


if __name__ == "__main__":
    from boc_db import readonly_conn

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    db = readonly_conn()
    db.row_factory = sqlite3.Row
    print(build(db, dt.date.today().isoformat()))
