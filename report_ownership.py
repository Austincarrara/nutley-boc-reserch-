"""Who still can't be named behind a business, the OPRA requests that would settle it, and the ties that can be shown now.

    python report_ownership.py          # after boc_ownership.py

Writes to ``reports/``:
``ownership_links.md``        ties between owners, donors, officials' disclosures, shared addresses and votes, each cited
``ownership_gaps.md`` + csv   businesses ranked by what the Township paid them, with what is known of their owners
``opra_requests.md``          one request draft for each business still open, and one for the best paid together
``names_newly_found.md`` + csv  people the index missed until the documents' text was read, and where else each appears
``business_entities.csv``, ``business_principals.csv``, ``people_names.csv``, ``name_overlaps.csv``

Every row carries its file, page and whether it is an official Township record or an outside record. Names are printed in
full. Street addresses inside quotations about a person are cut, since they can be a home.
"""
from __future__ import annotations

import logging
import re
import sqlite3
from collections import Counter, defaultdict

from pydantic import BaseModel

from boc_business import on_page
from boc_campaign import resolutions_naming
from boc_names import READ_FROM_TEXT
from boc_ownership import NOBODY, STATUS, name_overlaps, owner_chains, owner_status, person_key, vendors_of
from report_boc import OUT_DIR, cell, flat, table, write_csv
from report_business import (_cited, _prov, address_links, certified_then_gave, donor_links, entity_votes, official_overlaps, usd)

log = logging.getLogger("report_ownership")

SETTLED = ("known", "nobody")
_STREET = re.compile(r"\b\d{1,5}[A-Z]?\s+(?:[A-Z][\w.'’-]*\s+){1,4}(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Place|Pl|Court|Ct|Terrace|Ter|"
                     r"Boulevard|Blvd|Way|Circle|Parkway)\b\.?")
_PUBLIC = re.compile(r"(?i)\btownship\b|\bcounty\b|\bboard of education\b|\bstate of\b")

LAWS = {   # letter: (section on file, what the record is called)
    "a": ("N.J.S.A. 52:25-24.2", "the Statement of Ownership Disclosure filed with each bid or proposal"),
    "b": ("N.J.S.A. 19:44A-20.26", "the C.271 Political Contribution Disclosure form and the Business Entity Disclosure Certification filed for each "
                                   "contract awarded without public bidding"),
    "c": ("N.J.S.A. 40:55D-48.1", "the list of everyone owning 10 percent or more, filed with each application to the Planning Board or the Zoning Board "
                                  "of Adjustment, with any lists required of parent companies by N.J.S.A. 40:55D-48.2"),
    "d": ("N.J.S.A. 40A:20-5", "each annual disclosure of the persons having an ownership interest in the project, filed by the urban renewal entity"),
}


class Gap(BaseModel):
    entity_id: str
    name: str
    group: str                     # vendor | redevelopment | applicant
    paid: float = 0.0
    payments: int = 0
    status: str
    known: str = ""                # what is on record short of an owner
    asks: list[str]
    records: list[str] = []        # resolutions and applications that name it
    settled: bool = False


def _people_on_file(conn: sqlite3.Connection, eid: str) -> str:
    got = conn.execute("SELECT person_or_parent_entity_name, role, ownership_pct, source_file, page_number, document_type FROM business_principals "
                       "WHERE entity_id = ? AND role NOT IN ('attorney', 'no_10pct_holder') ORDER BY role LIKE 'owner%' DESC, effective_date DESC",
                       (eid,)).fetchall()
    seen: dict[str, str] = {}
    for name, role, pct, src, page, kind in got:
        seen.setdefault(name, f"{name} ({role.replace('_', ' ')}{f', {pct:g}%' if pct is not None else ''}; {_cited(src, page, kind)})")
    return "; ".join(list(seen.values())[:4])


def gaps(conn: sqlite3.Connection) -> list[Gap]:
    """Every vendor, redevelopment entity and land-use applicant with its owner status, best paid first; a business counts once."""
    filed: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for eid, kind, day in conn.execute("SELECT entity_id, kind, filing_date FROM ownership_filings ORDER BY filing_date DESC"):
        filed[eid][kind].append(f"land-use application on file, {day}" if day else "land-use application on file")
    paid = vendors_of(conn)
    # who sold to the Township, bought from it, or bought a redevelopment property
    parties = {n for (n,) in conn.execute("SELECT seller FROM property_deals WHERE kind = 'township_buys' UNION SELECT buyer FROM property_deals "
                                          "WHERE kind IN ('township_sells', 'private_sale')")}
    out = []
    for eid, name in conn.execute("SELECT entity_id, legal_name FROM business_entities ORDER BY legal_name").fetchall():
        applied = [c for k in ("land_use_form", "land_use_form_blank", "land_use_applicant") for c in filed[eid][k]]
        renewal = bool(re.search(r"(?i)urban renewal", name))
        if _PUBLIC.search(name) or not (eid in paid or applied or renewal or name in parties):
            continue
        group = "vendor" if eid in paid else "redevelopment" if renewal or name in parties else "applicant"
        status = owner_status(conn, eid)
        certified = filed[eid]["disclosure_certification"]
        asks = (["a", "b"] if eid in paid else []) or (["b"] if certified else [])
        asks += ["c"] * bool(applied or group == "redevelopment") + ["d"] * renewal
        named = sorted(resolutions_naming(conn, [name]), key=lambda m: m[-11:-1], reverse=True)[:12] if eid in paid or group == "redevelopment" else []
        _, total, n = paid.get(eid, ("", 0, 0))
        out.append(Gap(entity_id=eid, name=name, group=group, paid=total, payments=n, status=status,
                       known=_people_on_file(conn, eid), asks=asks, records=named + list(dict.fromkeys(applied))[:3], settled=status in SETTLED))
    order = {"vendor": 0, "redevelopment": 1, "applicant": 2}
    return sorted(out, key=lambda g: (order[g.group], -g.paid, g.name))


def request_items(g: Gap) -> list[str]:
    out = []
    for letter in g.asks:
        law, what = LAWS[letter]
        out.append(f"({letter}) {what[0].upper()}{what[1:]} ({law}).")
    return out


# A firm whose name changed over the years, as its own invoices print it on the bill lists: the Clerk files under those names.
_FILED_AS = {"Inglesino firm": "the Inglesino law firm (on the bill lists as Inglesino, Webster, Wyciskala; Inglesino, Pearlman, Wyciskala; "
                               "and Inglesino Taylor)"}


def draft(g: Gap) -> str:
    """One OPRA request, ready to copy into the Township's form."""
    where = f"\n\nTo help you find them, the Township's records name this business in: {'; '.join(g.records)}." if g.records else ""
    return (f"To: Municipal Clerk and Custodian of Records, Township of Nutley\n"
            f"Re: Request under the Open Public Records Act, N.J.S.A. 47:1A-1 et seq.\n\n"
            f"Please send me electronic copies of these records for {_FILED_AS.get(g.name, g.name)}, from January 1, 2016 to today:\n\n"
            + "\n".join(request_items(g)) + where +
            "\n\nIf any of these was never filed or is no longer held, please say which. If part of a record is withheld, please send the rest "
            "and give the legal ground for each redaction. Home street addresses may be redacted.\n\n"
            "[Your name]\n[Your e-mail or postal address]")


def law_on_file(conn: sqlite3.Connection, section: str) -> bool:
    return bool(conn.execute("SELECT 1 FROM pages WHERE source_file = ? LIMIT 1", (section,)).fetchone())


def _gap_report(conn: sqlite3.Connection, rows: list[Gap]) -> str:
    open_ = [g for g in rows if not g.settled]
    vendors = [g for g in rows if g.group == "vendor"]
    v_open = [g for g in vendors if not g.settled]
    out = ["# Businesses whose owners are still unknown\n",
           f"**{len(open_)} of {len(rows)}** businesses are open: the records on file don't name the people who own 10 percent or more. "
           f"They include {len(v_open)} of the {len(vendors)} best-paid vendors, which received {usd(sum(g.paid for g in v_open))} of the "
           f"{usd(sum(g.paid for g in vendors))} paid to those vendors on the bill lists (2016 on).\n",
           "State law has bidders and many land-use applicants file these names with the Township (N.J.S.A. 52:25-24.2, 40:55D-48.1), so the "
           "Township should hold many of them. `opra_requests.md` has a request draft for each.\n",
           "How a business is graded: " + "; ".join(f"**{k.replace('_', ' ')}** ({v})" for k, v in STATUS.items()) + ". Only *known* and *nobody* are "
           "settled. An officer isn't counted as an owner.\n"]
    for group, title in (("vendor", "Vendors, by total paid"), ("redevelopment", "Redevelopment and property-sale entities"),
                         ("applicant", "Planning and Zoning Board applicants")):
        part = [g for g in rows if g.group == group]
        out.append(f"\n## {title}\n\nOpen: {sum(not g.settled for g in part)} of {len(part)}. Status counts: "
                   + ", ".join(f"{k.replace('_', ' ')} {n}" for k, n in Counter(g.status for g in part).most_common()) + ".\n")
        head = ["Business", "Status", "On record", "Ask for"]
        body = [[g.name, g.status.replace("_", " "), g.known or "nobody", "none" if g.settled else ", ".join(f"({a})" for a in g.asks)] for g in part]
        if group == "vendor":
            head[1:1] = ["Paid", "Payments"]
            body = [[r[0], usd(g.paid), g.payments, *r[1:]] for r, g in zip(body, part)]
        out.append(table(head, body))
    out.append("\nPaid totals come from the Township's bill lists (official Township record). Letters refer to the records listed in "
               "`opra_requests.md`.\n")
    return "\n".join(out)


def _opra_report(conn: sqlite3.Connection, rows: list[Gap]) -> str:
    open_ = [g for g in rows if not g.settled]
    top = [g for g in open_ if g.group == "vendor"][:15]
    missing = [law for law, _ in LAWS.values() if not law_on_file(conn, law)]
    if missing:
        log.warning("cited in the drafts but not in the law library: %s", missing)
    out = ["# OPRA request drafts: who owns these businesses\n",
           f"{len(open_)} drafts, one for each business in `ownership_gaps.md` that is still open. **Start with the combined request**: it covers "
           f"the {len(top)} best-paid open vendors ({usd(sum(g.paid for g in top))}) in one letter.\n",
           "Before sending:\n",
           "- Put your own name and address in. Use the Township's OPRA form if the Clerk asks for it.\n"
           "- The Clerk has 7 business days to answer, or 14 if you will use the records commercially, and you must say if you will "
           "(N.J.S.A. 47:1A-5).\n"
           "- A denial can be challenged in Superior Court or before the Government Records Council within 45 days (N.J.S.A. 47:1A-6).\n"
           "- These drafts aren't legal advice. Nothing here has been sent.\n",
           "What each letter asks for:\n",
           "\n".join(f"- ({k}) {what[0].upper()}{what[1:]}: {law}." for k, (law, what) in LAWS.items()) + "\n",
           "\n## Combined request: the best-paid open vendors\n"]
    combined = Gap(entity_id="", name="the businesses listed below", group="vendor", status="unknown", asks=["a", "b"])
    listing = "\n".join(f"{i}. {_FILED_AS.get(g.name, g.name)}" for i, g in enumerate(top, 1))
    out.append("```text\n" + draft(combined).replace("\n\nIf any of these", f"\n\nBusinesses:\n{listing}\n\nIf any of these", 1) + "\n```\n")
    for group, title in (("vendor", "Vendors"), ("redevelopment", "Redevelopment and property-sale entities"), ("applicant", "Land-use applicants")):
        part = [g for g in open_ if g.group == group]
        if part:
            out.append(f"\n## {title}\n")
        for g in part:
            why = STATUS[g.status] + (f"; paid {usd(g.paid)}" if g.paid else "")
            out.append(f"### {g.name}\n\nOn file now: {why}.\n\n```text\n{draft(g)}\n```\n")
    return "\n".join(out)


def _vote_words(votes: list[tuple[str, str, str, str]], limit: int = 8) -> str:
    if not votes:
        return "no recorded vote on a measure naming it"
    n = Counter(v for _, _, v, _ in votes)
    apart = [f"{v.lower()} on {m}, {d} ({c})" for m, d, v, c in votes if v != "AYE"]
    return ", ".join(f"{k.lower()} {c}" for k, c in n.most_common()) + (": " + "; ".join(apart[:limit]) if apart else "")


_POOL = (   # the words behind the first two sections; a quotation no longer on its page is left out
    ("2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf", 49, "I have a brother who is part of an investment group who actually purchased that "
     "property, along with 800 Bloomfield Avenue and the parking lot on the corner."),
    ("2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf", 2, "introduced Mr. Gerard Tucci as the representative for "
     "the owners"),
    ("2026-03-03_resolution_BOC_Resolutions_-_3-3-26_82acd2.pdf", 19, "Introduced by: Commissioner Mauro G. Tucci"),
    ("2026-03-03_resolution_BOC_Resolutions_-_3-3-26_82acd2.pdf", 19, "the surplus items be sold to the highest bidder, Gerard Tucci."),
)


def _links_report(conn: sqlite3.Connection) -> str:
    out = ["# Ties between owners, donors, officials and votes\n",
           "Each row gives what the match rests on and where to check both ends. *Official Township record* and *outside record* are marked on every "
           "source. A name that matches in two records can belong to two people unless a record says otherwise.\n"]
    # 1 officials
    hits = official_overlaps(conn)
    out.append("\n## 1. Officials' own disclosures that meet a business dealing with the Township\n")
    out.append(table(["Business", "Official or principal", "Tie", "Rests on", "Votes by that commissioner", "Sources"],
                     [[x.business, x.who, x.tie, x.rests_on, _vote_words(entity_votes(conn, x.entity_id, x.member)) if x.member else "not a commissioner",
                       "; ".join(x.sources)] for x in hits]))
    # 2 people on the property and surplus sales who also gave
    sales = []
    for r in conn.execute("SELECT event_date, seller, buyer, property, price, measures, source, page_number, quote, note, source_kind FROM property_deals ORDER BY "
                          "event_date").fetchall():
        for side, who in (("bought", r[2]), ("sold", r[1])):
            g = conn.execute("SELECT recipient, COUNT(*), SUM(amount), GROUP_CONCAT(row_number, ', '), source_file FROM campaign_contributions WHERE "
                             "is_individual = 1 AND contributor_key = (SELECT contributor_key FROM campaign_contributions WHERE UPPER(contributor) = "
                             "UPPER(?) LIMIT 1) GROUP BY recipient", (who,)).fetchall()
            for to, n, amount, at, src in g:
                kind = "township_record" if r[10] == "township_record" else "outside_record"
                sales.append([r[0], who, f"{side} {r[3]} for {usd(r[4] or 0)}", f"{n} gifts, {usd(amount)}, to {to.title()}", r[5], r[9],
                              f"{_cited(r[6], r[7], kind)}; `{src}` rows {at} (outside record)"])
    out.append("\n## 2. People in a sale with the Township who also gave to a commissioner\n")
    out.append(table(["Date", "Person", "Sale", "Gifts", "Measure", "Note", "Sources"], sales))
    pool = [(s, p, q) for s, p, q in _POOL if on_page(conn, s, p, q)]
    if pool:
        out.append("\nThe Township's own words on this:\n")
        out += [f"- \"{q}\" ({_cited(s, p, 'township_record')})" for s, p, q in pool]
    # 3 donors
    links = donor_links(conn)
    names = {"principal gave": "A person on record for the business gave", "spouse gave": "The spouse of such a person gave",
             "firm gave": "The business itself gave", "employees gave": "People who listed it as their employer gave"}
    out.append(f"\n## 3. Businesses and their people who gave to a commissioner ({len(links)} rows)\n")
    for kind, title in names.items():
        part = [x for x in links if x.kind == kind]
        out.append(f"\n### {title}\n\n" + table(["Business", "Giver", "Gifts", "Rests on", "Sources"],
                                               [[x.business, x.who, x.tie, x.rests_on, "; ".join(x.sources)] for x in part]))
    # 4 certifications
    out.append("\n## 4. Gifts over $200 in the year before a resolution relied on the firm's certification\n\n"
               "Each resolution says the firm certified it had made no reportable contributions that would bar the contract. The gift is in the "
               "firm's own name in ELEC's file. The reporting limit in force on each date isn't settled by the records on file; the current one is "
               "\"in excess of $200\" (N.J.S.A. 19:44A-8).\n")
    out.append(table(["Firm", "Contract", "Gift", "The resolution's words", "Sources"],
                     [[f, f"{m}, {d}", f"{usd(a)} to {to}, {gd}", cell(_STREET.sub("[address]", q), 260), f"{c}; {e}"]
                      for f, d, m, gd, a, to, c, e, q in certified_then_gave(conn)]))
    # 5 addresses
    out.append("\n## 5. Addresses and registered agents that different businesses share\n\n"
               "The same suite, box or building. A shared building alone doesn't tie two businesses; ELEC's file has no addresses, so donors can't be "
               "matched this way.\n")
    out.append(table(["Address or agent", "Basis", "Businesses and their dealings", "Sources"],
                     [[a, b.replace("_", " "), "; ".join(f"{n} ({d})" for n, d, _ in rows), "; ".join(dict.fromkeys(s for *_, s in rows))]
                      for a, b, rows in address_links(conn)]))
    # 6 chains
    chains = []
    for eid, name in conn.execute("SELECT entity_id, legal_name FROM business_entities ORDER BY legal_name").fetchall():
        for x in owner_chains(conn, eid):
            if len(x.path) > 2 and x.role not in ("liquor_licensee", "dba_filer"):
                chains.append([" ← ".join(x.path), f"{x.share:g}%" if x.share is not None else "not stated" if x.kind != "none" else NOBODY,
                               "; ".join(dict.fromkeys(x.sources))])
    out.append("\n## 6. Businesses owned through other businesses\n\nRead left to right: each is owned by the next.\n")
    out.append(table(["Chain", "Share of the first business", "Sources"], chains))
    # 7 names
    over = name_overlaps(conn)
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in over:
        groups[r["overlap"]].append(r)
    last = name_overlaps(conn, surname=True)
    out.append(f"\n## 7. The same name in different roles\n\n**{len(groups)}** first-and-last names appear in two or more roles. "
               f"{len({r['overlap'] for r in last})} last names are shared by an official and by someone in another role; that alone doesn't show they are "
               "related. Every row, with its source, is in `name_overlaps.csv`, and everyone on file is in `people_names.csv`.\n")
    out.append(table(["Name", "Roles"], [[rows[0]["name"], "; ".join(dict.fromkeys(f"{r['capacity']}: {cell(r['detail'], 90)}" for r in rows))]
                                         for rows in groups.values()]))
    return "\n".join(out)


_GOVERNMENT = {"Township officer or employee", "appointed by the Board", "member of a Township board", "secretary of a Township board", "appointee", "official",
               "candidate for commissioner", "commissioner", "commissioner or mayor (roster since 1912)"}
_TRADE = {"lawyer", "engineer, planner or accountant", "person with a title, employer not stated", "land-use lawyer or witness"}
_SITTING = {"commissioner", "commissioner or mayor (roster since 1912)"}


def _people(conn: sqlite3.Connection) -> dict[str, list[dict]]:
    """Everyone in the index, misspellings and short forms put with the name they probably stand for."""
    cur = conn.execute("SELECT * FROM people_names ORDER BY capacity, name, detail")
    keys, out = [c[0] for c in cur.description], defaultdict(list)
    for r in cur:
        r = dict(zip(keys, r))
        out[r["variant_of"] or r["person_key"]].append(r)
    return out


def _names_report(conn: sqlite3.Connection) -> str:
    everyone = _people(conn)
    text = set(READ_FROM_TEXT)
    new = {k: v for k, v in everyone.items() if all(r["capacity"] in text for r in v)}
    more = {k: v for k, v in everyone.items() if k not in new and any(r["capacity"] in text for r in v)}
    roles = lambda rows, pick: "; ".join(dict.fromkeys(f"{r['capacity']}: {cell(r['detail'], 110)}" for r in rows if pick(r["capacity"])))
    gifts: dict[tuple[str, str], list[str]] = defaultdict(list)
    for who, day, amount, to in conn.execute("SELECT contributor, contribution_date, amount, recipient FROM campaign_contributions ORDER BY contribution_date"):
        gifts[person_key(who)].append(f"{usd(amount)} to {to.split(',')[0].title()}, {day}")
    given = lambda rows: "; ".join(g for k in dict.fromkeys(r["person_key"] for r in rows) for g in gifts.get(k, []))
    cite = lambda rows, pick: "; ".join(dict.fromkeys(_cited(r["source_file"], r["page_number"], r["document_type"]) for r in rows if pick(r["capacity"])))
    name = lambda rows: min((r for r in rows), key=lambda r: (bool(r["variant_of"]), -len(r["name"])))["name"]
    line = lambda rows, a, b: [name(rows), roles(rows, a), roles(rows, b), cite(rows, lambda c: a(c) or b(c))]
    sitting = lambda rows: any(r["capacity"] in _SITTING for r in rows)
    out = ["# People the index had missed\n",
           f"The index of names used to hold {len(everyone) - len(new):,} people, all from tables: donors, filers, owners, appointees. Reading every "
           f"Township document for people named in a stated role adds **{len(new):,}** and gives **{len(more):,}** already on file a further role. "
           f"It now holds **{len(everyone):,}** people.\n",
           "Each row cites the first page that states the role; `people_names.csv` has them all. A matching first and last name can still be two "
           "people. \"Probably\" marks a spelling that looks like a misread or short form of a commoner name.\n",
           "## 1. How many, by role\n"]
    count = Counter((r["capacity"], k in new) for k, v in everyone.items() for r in {r["capacity"]: r for r in v}.values())
    out.append(table(["Role stated in the documents", "New people", "Already on file"],
                     [[c, count[c, True], count[c, False]] for c in sorted(READ_FROM_TEXT, key=lambda c: -count[c, True])]))

    gave = [v for v in everyone.values() if not sitting(v) and any(r["capacity"] == "campaign donor" for r in v)
            and any(r["capacity"] in text & _GOVERNMENT for r in v)]
    out.append(f"\n## 2. Donors the documents show in a Township role ({len(gave)})\n\nThe gifts are from the ELEC file (outside record). Giving is lawful; "
               "the dates show which came first. Gifts under a short form of the name count only where the index has matched the two.\n")
    out.append(table(["Person", "Gifts", "Township role", "Sources"],
                     [[name(v), given(v), *line(v, lambda c: c == "campaign donor", lambda c: c in _GOVERNMENT)[2:]] for v in gave]))
    paid = [v for v in everyone.values() if not sitting(v) and any(r["capacity"] == "campaign donor" for r in v)
            and any(r["capacity"] == "paid by the Township" for r in v)]
    out.append(f"\n## 3. Donors the Township paid by name ({len(paid)})\n\nPeople paid $1,000 or more in all. The bill lists give no reason. "
               "Amounts paid each June and December fit the Township Code's refund of Medicare premiums to retired employees, \"semiannually\" "
               "(§ 127-32, `2022-09-06_ordinance_BOC_Ord_3496_Adopt_eb698e.pdf` p.10). A payment here isn't a contract unless a resolution says so.\n\n"
               "Isaac Moradi (also printed \"Morad\"), Robert Rothman and Dianne Clemente were most likely being repaid tax liens, not paid for work. "
               "An investor pays an owner's overdue tax bill at the Township's tax sale; when the owner settles, the money passes through the Township. "
               "The bill lists print these three beside tax-lien funds and charge them to Revenue & Finance (`2016-02-16_bill_list_Bill_List_a416fe.pdf` p.2, "
               "`2016-11-01_bill_list_Bill_List_94d494.pdf` p.2, `2020-03-03_bill_list_Bill_List_ac4515.pdf` p.2). The audits carry an account "
               "for it, \"Redemption of Outside Liens\" (`undated_financial_2016_Audit_7c8325.pdf` p.83). That's a reading of the pattern: no page says it "
               "of these three by name.\n")
    out.append(table(["Person", "Gifts", "Paid", "Sources"],
                     [[name(v), given(v), *line(v, lambda c: c == "campaign donor", lambda c: c == "paid by the Township")[2:]] for v in paid]))
    own = [v for v in everyone.values() if not sitting(v) and any(r["capacity"] == "business principal" for r in v)
           and any(r["capacity"] in text and r["capacity"] not in ("lawyer", "engineer, planner or accountant") for r in v)]
    out.append(f"\n## 4. People behind a business who also turn up elsewhere ({len(own)})\n")
    out.append(table(["Person", "Business", "Elsewhere", "Sources"],
                     [line(v, lambda c: c == "business principal", lambda c: c != "business principal") for v in own]))
    ran = [v for v in everyone.values() if any(r["capacity"] == "candidate for commissioner" for r in v)]
    out.append(f"\n## 5. Everyone who ran for commissioner, 2008 on, and where else they appear ({len(ran)})\n")
    out.append(table(["Person", "Votes", "Elsewhere", "Sources"],
                     [line(v, lambda c: c == "candidate for commissioner", lambda c: c != "candidate for commissioner") for v in ran]))
    two = [v for v in new.values() if len({"office" if r["capacity"] in _GOVERNMENT else "trade" if r["capacity"] in _TRADE else r["capacity"] for r in v}) > 1]
    out.append(f"\n## 6. New people with two or more roles ({len(two)})\n")
    out.append(table(["Person", "Roles", "Sources"], [[name(v), roles(v, bool), cite(v, bool)] for v in two]))
    out.append("\n## 7. What isn't here\n\n"
               "- **Children.** Team, scout, school and scholarship lists are skipped, and so is any speaker whose words suggest they are at school.\n"
               "- **People named only for a disability, illness or crime against them.**\n"
               "- **Names with no role beside them,** such as people paying small fees in the 2011-2013 cash receipts, and people paid under $1,000 in all.\n"
               "- **Speakers who gave only a last name,** and names the scans garble beyond reading.\n")
    return "\n".join(out)


def write_exports(conn: sqlite3.Connection, rows: list[Gap]) -> None:
    write_csv("ownership_gaps.csv", ["business", "group", "paid", "payments", "status", "on_record", "ask_for", "records"],
              [(g.name, g.group, f"{g.paid:.2f}", g.payments, g.status, g.known, "" if g.settled else " ".join(g.asks), "; ".join(g.records)) for g in rows])
    cols = ["legal_name", "entity_type", "nj_dores_id", "status", "formation_date", "registered_agent", "primary_address", "mailing_address", "source_type"]
    write_csv("business_entities.csv", cols, conn.execute(f"SELECT {', '.join(cols)} FROM business_entities ORDER BY legal_name").fetchall())
    got = conn.execute("SELECT e.legal_name, p.person_or_parent_entity_name, p.role, p.ownership_pct, p.effective_date, p.source_file, p.page_number, "
                       "p.verbatim_quote, p.document_type, p.basis, p.url, p.principal_kind FROM business_principals p JOIN business_entities e USING "
                       "(entity_id) ORDER BY 1, 3, 2").fetchall()
    write_csv("business_principals.csv", ["business", "person_or_parent", "role", "ownership_pct", "effective_date", "source_file", "page", "quote",
                                          "provenance", "basis", "url"],
              [(*r[:7], _STREET.sub("[address]", flat(r[7])) if r[11] == "person" else flat(r[7]), _prov(r[8]), *r[9:11]) for r in got])
    head = ["name", "last_name", "capacity", "detail", "source_file", "page_or_row", "provenance"]
    pick = lambda r: (r["name"], r["last_name"], r["capacity"], r["detail"], r["source_file"], r["page_number"], _prov(r["document_type"]))
    cur = conn.execute("SELECT * FROM people_names ORDER BY last_name, person_key, capacity, detail")
    keys = [c[0] for c in cur.description]
    write_csv("people_names.csv", head, [pick(dict(zip(keys, r))) for r in cur])
    text = set(READ_FROM_TEXT)
    write_csv("names_newly_found.csv", ["probably", *head], [(r["variant_of"].title(), *pick(r)) for rows in _people(conn).values()
                                                             if all(r["capacity"] in text for r in rows) for r in rows])
    write_csv("name_overlaps.csv", ["match", *head], [("first and last name", *pick(r)) for r in name_overlaps(conn)]
              + [("last name only", *pick(r)) for r in name_overlaps(conn, surname=True)])


def build(conn: sqlite3.Connection) -> dict[str, int]:
    rows = gaps(conn)
    for name, text in (("ownership_gaps.md", _gap_report(conn, rows)), ("opra_requests.md", _opra_report(conn, rows)),
                       ("ownership_links.md", _links_report(conn)), ("names_newly_found.md", _names_report(conn))):
        (OUT_DIR / name).write_text(text, encoding="utf-8")
    write_exports(conn, rows)
    return {"businesses": len(rows), "open": sum(not g.settled for g in rows)}


def main() -> None:
    from boc_db import connect
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print(build(connect()))


if __name__ == "__main__":
    main()
