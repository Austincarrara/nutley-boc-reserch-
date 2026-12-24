"""Cross-board audit: who and what the Board of Commissioners shares with Nutley's other public bodies.

    python report_cross_board.py        # read-only; writes reports/cross_board_audit/

Writes ``baseline_entities.json`` and four Markdown files. The database is opened read-only. Every figure, vote and page
number is looked up when the report is built; quotations come from ``reference/cross_board_facts.csv``, and a Township
quotation that is no longer on its page stops the build. School-board figures come from
``reference/school_board_vendors.csv`` (cheques on the posted bill lists, January 2025 to December 14, 2026).

Source tags: [DB] Township record in the database, [WEB-OFFICIAL] school-board file or Township web page,
[OUTSIDE] state or county data set, [LEAD-UNVERIFIED] a pattern that still needs a document.
"""
from __future__ import annotations

import csv
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel

from boc_config import get_settings
from report_boc import cell, flat, table

ROOT = Path(__file__).parent
OUT = ROOT / "reports" / "cross_board_audit"
DB, WEB, OUTSIDE, LEAD = "[DB]", "[WEB-OFFICIAL]", "[OUTSIDE]", "[LEAD-UNVERIFIED]"
READ_ON = "2026-12-24"                       # the day the live roster pages and school files were read
TOO_RECENT = "2026-11-15"                    # minutes of later meetings may simply not be approved yet
SITE = "https://www.nutleynj.org/"
_SUFFIX = re.compile(r"\b(INC|INCORPORATED|LLC|L L C|LLP|PC|P C|PA|P A|CORP|CORPORATION|CO|COMPANY|LTD|THE|AND)\b")


class Fact(BaseModel):
    fact_id: str
    tier: str
    source: str
    date: str
    page_number: int
    url: str
    quote: str


def vendor_key(name: str) -> str:
    """A payee's name without punctuation, 'Inc.' and the like, so the two bodies' spellings can be compared exactly."""
    s = re.split(r"\(|/ ?DBA| DBA ", name.upper().replace("&", " AND "))[0]
    return " ".join(_SUFFIX.sub(" ", re.sub(r"[^A-Z0-9]+", " ", re.sub(r"['.]", "", s))).split())


def usd(v: float) -> str:
    return f"${v:,.2f}"


class Evidence:
    """Look-ups that return a finished citation, so no count or page is typed by hand."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.c = conn
        self.facts = {r["fact_id"]: Fact(**r) for r in csv.DictReader(open(ROOT / "reference/cross_board_facts.csv"))}
        self.school = {r["vendor_key"]: r for r in csv.DictReader(open(ROOT / "reference/school_board_vendors.csv"))}
        self.totals = list(csv.DictReader(open(ROOT / "reports/vendor_totals.csv")))
        for f in self.facts.values():
            if f.tier == "DB":
                row = conn.execute("SELECT text FROM pages WHERE source_file=? AND page_number=?", (f.source, f.page_number)).fetchone()
                if not row or flat(f.quote) not in flat(row[0]):
                    raise ValueError(f"{f.fact_id}: the quotation isn't on {f.source} p.{f.page_number}")

    def cite(self, fid: str) -> str:
        f = self.facts[fid]
        if f.tier == "DB":
            return f"{DB} `pages`: `{f.source}` p.{f.page_number}"
        return f"{WEB} {f.url} p.{f.page_number} ({f.date})"

    def quote(self, fid: str) -> str:
        return f"\"{self.facts[fid].quote}\" {self.cite(fid)}"

    def vote(self, measure: str, action: str = "adoption") -> str:
        rows = self.c.execute("SELECT id, meeting_date, commissioner, vote, source_file, page_number FROM votes WHERE measure_id=? "
                              "AND action=? ORDER BY id", (measure, action)).fetchall()
        if not rows:
            raise ValueError(f"no {action} vote for {measure}")
        ayes = sum(r[3] == "AYE" for r in rows)
        rest = "; ".join(f"{r[2].title()} {r[3].lower()}" for r in rows if r[3] != "AYE")
        return (f"{measure}, {rows[0][1]}: {ayes} aye{', ' + rest if rest else ''} "
                f"({DB} `votes` id {rows[0][0]}–{rows[-1][0]}, `{rows[0][4]}` p.{rows[0][5]})")

    def agenda(self, measure: str) -> str:
        r = self.c.execute("SELECT meeting_date, description, source_file, page_number FROM agenda_items WHERE measure_id=?", (measure,)).fetchone()
        return f"{measure}, {r[0]}, \"{flat(r[1])}\" ({DB} `agenda_items`, `{r[2]}` p.{r[3]}); no roll call online"

    def paid_row(self, *likes: str) -> tuple[int, float, str, str]:
        """Payments, total, first and last date. '=Name' uses the hand-checked spelling groups in reports/vendor_totals.csv."""
        if any(len(x) < 4 for x in likes):
            raise ValueError(f"vendor pattern too short to be a name: {likes}")
        if likes[0].startswith("="):
            r = next(r for r in self.totals if r["vendor"].startswith(likes[0][1:]))
            return int(r["payments"]), float(r["paid"]), r["first_payment"], r["last_payment"]
        where = " OR ".join("vendor LIKE ?" for _ in likes)
        return self.c.execute(f"SELECT COUNT(*), COALESCE(SUM(amount), 0), MIN(meeting_date), MAX(meeting_date) FROM payments WHERE {where}",
                              likes).fetchone()

    def paid(self, *likes: str) -> str:
        n, t, a, b = self.paid_row(*likes)
        if not n:
            raise ValueError(f"no payments like {likes}")
        how = f"spellings grouped in `reports/vendor_totals.csv` as {likes[0][1:]!r}" if likes[0].startswith("=") else f"vendor like {' or '.join(repr(x) for x in likes)}"
        return f"{usd(t)} in {n} payments, {a} to {b} ({DB} `payments`, {how})"

    def school_paid(self, key: str) -> str:
        r = self.school[key]
        n = int(r["cheques"])
        return (f"{usd(float(r['paid']))} in {n} cheque{'s' * (n != 1)}, {r['first_cheque']} to {r['last_cheque']}; largest "
                f"#{r['largest_cheque']} ({WEB} {r['url']} p.{r['page_number']})")

    def seen(self, board: str, pattern: str) -> str:
        """In how many of a board's posted minutes a name appears, with the latest page."""
        like = {"Planning": "(p.source_file LIKE '%planning_board%' OR p.source_file LIKE '%PB_Minutes%')", "Zoning": "p.source_file LIKE '%Zoning_Board%'",
                "Rent": "p.source_file LIKE '%Rent_Leveling%'", "Historic": "p.source_file LIKE '%Historic_Pres%'"}[board]
        rx, last, days = re.compile(pattern, re.I), None, set()
        for d, s, p, t in self.c.execute("SELECT f.meeting_date, p.source_file, p.page_number, p.text FROM pages p JOIN processed_files f "
                                         f"USING(source_file) WHERE {like} AND p.source_file LIKE '%inutes%' AND f.meeting_date IS NOT NULL "
                                         "ORDER BY f.meeting_date, p.source_file, p.page_number"):
            if rx.search(t or "") and not (last and last[0] == d):
                last = (d, s, p)
                days.add(d)
        return "—" if not last else f"in the minutes of {len(days)} meeting{'s' * (len(days) != 1)}; latest `{last[1]}` p.{last[2]} {DB}"

    def gifts(self, *rows: int) -> str:
        q = self.c.execute("SELECT recipient, contribution_date, amount FROM campaign_contributions WHERE row_number IN "
                           f"({','.join('?' * len(rows))}) ORDER BY contribution_date", rows).fetchall()
        if len(q) != len(rows):
            raise ValueError(f"gift rows {rows}")
        by: dict[str, list] = defaultdict(list)
        for who, d, a in q:
            by[who.split(",")[0].title()].append((d or "undated", a))
        text = "; ".join(f"{usd(sum(a for _, a in v))} to {w} ({', '.join(d for d, _ in v)})" for w, v in by.items())
        return f"{text} ({OUTSIDE} ELEC, `campaign_contributions` row{'s' * (len(rows) != 1)} {', '.join(map(str, rows))})"

    def fds(self, filer: str, year: int, text: str) -> str:
        """Cite the disclosure page on which a filer lists an income source, interest or spouse."""
        r = self.c.execute("SELECT s.file_name, i.page_number, s.fds_id FROM disclosure_statements s JOIN disclosure_items i USING(fds_id) WHERE "
                           "s.filer LIKE ? AND s.year_of_service=? AND i.name LIKE ? ORDER BY i.page_number LIMIT 1",
                           (f"%{filer}%", year, f"%{text}%")).fetchone()
        r = r or self.c.execute("SELECT file_name, page_start, fds_id FROM disclosure_statements WHERE filer LIKE ? AND year_of_service=? AND "
                                "spouse_name LIKE ?", (f"%{filer}%", year, f"%{text}%")).fetchone()
        r = r or self.c.execute("SELECT s.file_name, p.page_number, s.fds_id FROM disclosure_statements s JOIN disclosure_positions p USING(fds_id) "
                                "WHERE s.filer LIKE ? AND s.year_of_service=? AND p.position LIKE ?", (f"%{filer}%", year, f"%{text}%")).fetchone()
        if not r:
            raise ValueError(f"nothing disclosed: {filer} {year} {text}")
        return f"{OUTSIDE} DCA disclosure {year}, `{r[0]}` p.{r[1]}, id {r[2]}"

    def law(self, section: str, quote: str) -> str:
        r = self.c.execute("SELECT text, citation FROM law_sections WHERE section=?", (section,)).fetchone()
        if not r or flat(quote) not in flat(r[0]):
            raise ValueError(f"{section}: quotation not in the statute on file")
        return f"{r[1]}: \"{quote}\" ({DB} `law_sections`)"

    def missing(self, board: str, tag: str) -> list[str]:
        have = {r[0] for r in self.c.execute("SELECT meeting_date FROM processed_files WHERE source_file LIKE ? AND source_file LIKE '%inutes%'", (f"%{tag}%",))}
        held = {r[0] for r in self.c.execute("SELECT meeting_date FROM board_meetings WHERE board=? AND cancelled=0 AND meeting_date<=?", (board, READ_ON))}
        return sorted(held - have)


ALIASES = {"777 Nutley": "777 Nutley", "Public Service": r"PSE&G|Public Service Electric", "Inglesino": "Inglesino", "Philip M. Casciano": "Casciano", "W.B. Mason": r"W\.? ?B\.? Mason",
           "A.J.M.": r"A\.? ?J\.? ?M\.? Contract", "D.L.S.": r"D\.? ?L\.? ?S\.? Contract", "D&L": r"D ?(&|and) ?L Paving", "F. Basso": "Basso", "S. Rotondi": "Rotondi", "Joseph M.": "Sanzari",
           "Louis Garg": "Gargiulo", "A. Ging": "Gingerelli", "AT&T": r"AT ?& ?T", "CDW": r"\bCDW", "SHI ": r"\bSHI\b", "IPS": r"\bIPS\b", "Law firm": r"Piro,? ?Zinna", "Turnout": "Turnout Uniform",
           "Turn-Out": "Turn-?Out Fire", "Cifelli": r"Cifelli (&|and) Son", "Beyer": "Beyer (Ford|Fleet|Bros)", "Fire & Safety": r"Fire (&|and) Safety Serv"}


def vendor_pattern(name: str) -> re.Pattern:
    """A vendor's first two distinctive words, or its listed alias; never a single common word."""
    alias = next((v for k, v in ALIASES.items() if name.startswith(k)), None)
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]{2,}", re.sub(r"\(.*", "", name)) if vendor_key(w)]
    return re.compile(alias or r"\W+".join(map(re.escape, words[:2])), re.I)


def baseline(e: Evidence) -> dict:
    """Phase 1: the watchlist the other bodies' records are checked against."""
    owners = {r["business"]: r for r in csv.DictReader(open(ROOT / "reports/ownership_gaps.csv"))}
    nfo = list(csv.DictReader(open(ROOT / "reports/non_fair_and_open_contracts.csv")))
    agenda = e.c.execute("SELECT measure_id, description FROM agenda_items WHERE item_type='resolution' AND description IS NOT NULL").fetchall()
    vendors = []
    for r in sorted((r for r in e.totals if r["kind"] in ("seller", "property")), key=lambda r: -float(r["paid"]))[:50]:
        rx = vendor_pattern(r["vendor"])
        flags = [x["measure"] for x in nfo if rx.search(x["agenda_text"])]
        gap = owners.get(r["vendor"], {})
        vendors.append({"vendor": r["vendor"], "sells": r["sells"], "paid": float(r["paid"]), "payments": int(r["payments"]),
                        "resolutions_2008_on": len({m for m, d in agenda if rx.search(d)}), "non_fair_and_open": flags,
                        "owner_status": gap.get("status", "not checked"), "missing_ownership_record": gap.get("status") == "unknown",
                        "source": "reports/vendor_totals.csv (payments table)", "tag": DB})
    posts = [dict(zip(("post", "person", "start", "ends", "measure_id", "source_file", "page_number"), r), tag=DB) for r in e.c.execute(
        "SELECT post, person, start, ends, measure_id, source_file, page_number FROM appointments WHERE person IS NOT NULL ORDER BY post, start")]
    firms = [{"firm": n, "role": role, "paid": e.paid_row(*p)[1], "payments": e.paid_row(*p)[0], "tag": DB} for n, role, p in PROFESSIONALS]
    seats = [dict(zip(("filer", "body", "position", "term_expires", "file", "page_number"), r), tag=OUTSIDE) for r in e.c.execute(
        "SELECT s.filer, p.agency, p.position, p.term_expires, s.file_name, p.page_number FROM disclosure_statements s JOIN disclosure_positions p "
        "USING(fds_id) WHERE s.year_of_service=2026 ORDER BY p.agency, s.filer")]
    return {"built_from": "data/boc.sqlite3, opened read-only", "records_to": READ_ON, "top_vendors": vendors, "appointed_posts": posts,
            "professional_firms": firms, "projects": [{"project": n, "key_measures": m, "tag": DB} for n, m in PROJECTS], "officials_2026": seats}


OTOOLE = "=O'Toole Scrivo"
CLASS_I = "Class I--the mayor or the mayor's designee in the absence of the mayor"
PROFESSIONALS = [
    ("Inglesino firm (several names)", "redevelopment, affordable-housing and general special counsel", ("=Inglesino",)),
    ("O'Toole Scrivo", "employment, tax and ON3 redevelopment counsel", (OTOOLE,)),
    ("Antonelli Kantor (Rivera)", "labor counsel", ("ANTONELLI%",)),
    ("Bruno and Ferraro", "outside litigation counsel", ("BRUNO AND FERRARO%",)),
    ("Gaccione Pomaco", "outside litigation counsel for the Zoning Board", ("=Gaccione",)),
    ("Hawkins Delafield & Wood", "bond counsel", ("HAWKINS%",)),
    ("Genova Burns", "railroad-matter counsel, 2018–2021 contracts", ("GENOVA BURNS%",)),
    ("Piro Zinna", "land-use and tax-appeal counsel, contracts through 2022", ("=Law firm of Piro",)),
    ("Nisivoccia", "Township auditor", ("=Nisivoccia",)),
    ("Pennoni Associates", "engineer", ("=Pennoni",)),
    ("Ricci Planning", "planner to the land-use boards", ("RICCI%PLAN%",)),
    ("DMR Architects", "redevelopment planner to 2025", ("=DMR Architects",)),
    ("FAR Planning", "redevelopment planner from 2025", ("FAR PLAN%",)),
    ("Klein Traffic Consulting", "traffic reviewer", ("KLEIN TRAFFIC%",)),
    ("Ostergaard Acoustical Associates", "noise reviewer", ("OSTERGAARD%",)),
    ("Dassa Haines Architects", "architect", ("DASSA%",)),
    ("Appraisal Systems", "revaluation appraiser", ("APPRAISAL SYSTEMS%",)),
    ("Hendricks Appraisal", "tax-appeal appraiser", ("HENDRICKS APPR%",)),
    ("C. Walter Searle / World Associates", "insurance consultant and risk manager", ("C%SEARLE%",)),
]
PROJECTS = [
    ("ON3 / former Hoffmann-La Roche site", ["RES 199-16", "ORD 3346", "RES 186-18", "ORD 3416", "ORD 3417", "RES 58-22", "RES 189-25", "ORD 3600", "ORD 3617"]),
    ("777 Bloomfield Avenue", ["ORD 3574", "ORD 3575", "RES 1-25", "RES 13-25", "RES 379-25"]),
    ("Franklin Avenue / Ciccolini", ["RES 356-22", "ORD 3571", "RES 382-24", "RES 118-26"]),
    ("Diamond Spring", ["RES 137-22", "RES 154-23", "ORD 3562", "RES 383-24", "ORD 3576"]),
    ("536–544 Washington Avenue", []),
]

HEAD = (f"Built from records to {READ_ON}. Tags: {DB} Township record in this database; {WEB} school-board file or Township web page; {OUTSIDE} "
        f"State or County data (ELEC gifts, DCA financial disclosures); {LEAD} a pattern that still needs a document and isn't a finding of fact.\n\n")


def matrix(e: Evidence) -> str:
    def tw(*likes: str) -> str:
        n, t, a, b = e.paid_row(*likes)
        return f"{usd(t)}, {n} payments, {a[:4]}–{b[:4]}"

    def bo(key: str) -> str:
        r = e.school[key]
        return f"{usd(float(r['paid']))}, {r['cheques']} cheque{'s' * (r['cheques'] != '1')} (e.g. {r['url'].split('/')[-1]} p.{r['page_number']})"

    none = "none found"
    P, W, O = DB, WEB, OUTSIDE
    firms = [
        ("Inglesino firm", "lawyers", tw("=Inglesino"), bo("INGLESINO WYCISKALA TAYLOR DRISCOLL") + "; listed as \"Attorney\"", e.seen("Planning", "inglesino"), e.seen("Zoning", "inglesino"), "", P + " " + W),
        ("Nisivoccia, LLP", "auditor", tw("=Nisivoccia"), bo("NISIVOCCIA"), "—", "—", "", P + " " + W),
        ("C. Walter Searle Agency / World Associates, LLC", "insurance consultant", tw("C%SEARLE%"), "appointed risk consultant 2025 and 2026; no cheque in its name", "—", "—", "14 gifts to three commissioners " + O, P + " " + W + " " + O),
        ("Pennoni Associates", "engineer", tw("=Pennoni"), none, e.seen("Planning", "pennoni"), e.seen("Zoning", "pennoni"), "", P),
        ("Ricci Planning", "planner", tw("RICCI%PLAN%"), none, e.seen("Planning", "paul ricci|ricci planning"), e.seen("Zoning", "paul ricci|ricci planning"), "", P),
        ("DMR Architects", "redevelopment planner", tw("=DMR Architects"), none, e.seen("Planning", r"\bDMR\b"), "—", "", P),
        ("FAR Planning", "redevelopment planner", tw("FAR PLAN%"), none, e.seen("Planning", "far ?planning"), "—", "", P),
        ("Klein Traffic Consulting", "traffic reviewer", tw("KLEIN TRAFFIC%"), none, e.seen("Planning", "klein traffic"), "—", "", P),
        ("Gaccione Pomaco", "lawyers", tw("=Gaccione"), none, e.seen("Planning", "gaccione") + "; for applicants", e.seen("Zoning", "gaccione") + "; for applicants", "income source of the Zoning Board attorney " + O, P + " " + O),
        ("Dassa Haines Architects", "architect", tw("DASSA%"), none, e.seen("Planning", "dassa|haines") + "; for applicants", e.seen("Zoning", "dassa|haines") + "; mostly for applicants", "", P),
        ("Thomas DiBiasi (DiBiasi & Rinaldi)", "applicants' lawyer", "no payment found", none, e.seen("Planning", "dibias[ie]"), e.seen("Zoning", "dibias[ie]"), "gifts to three commissioners " + O, P + " " + O),
        ("Salvatore Corvino Architect & Planner, LLC", "applicants' architect and planner", "no payment found", none, e.seen("Planning", "corvino"), e.seen("Zoning", "corvino"), "Corvino is a Historic Preservation member", P + " " + O),
        ("Genova Burns", "lawyers", tw("GENOVA BURNS%"), none, "—", "—", "income source of the Rent Leveling Board attorney " + O, P + " " + O),
        ("Piro Zinna", "lawyers", tw("=Law firm of Piro"), none, e.seen("Planning", "piro,? zinna"), "—", "income source of Mayor's designee Koribanick " + O, P + " " + O),
        ("Advanced Mechanical", "heating and cooling contractor", tw("%ADVANCED MECH%"), bo("ADVANCED MECHANICAL"), "—", "—", "", P + " " + W),
        ("Artistic Fence", "fence contractor", tw("ARTISTIC FENCE%"), bo("ARTISTIC FENCE"), e.seen("Planning", "artistic fence"), "—", "listed employer of Zoning member John Cafone " + O, P + " " + W + " " + O),
        ("Nutley Family Service Bureau", "social services", tw("=Nutley Family Service"), bo("NUTLEY FAMILY SERVICE BUREAU"), "—", "—", "", P + " " + W),
        ("777 Nutley, LLC", "seller of 777 Bloomfield Ave", tw("777%NUTLEY%"), "not paid; the district pays the Township to use the building", e.seen("Planning", "777 bloomfield|grogan"), "—", "", P + " " + W),
        ("371 Franklin Ave Nutley, LLC", "landlord", "no payment found", bo("371 FRANKLIN AVE NUTLEY"), "—", "—", "", W),
    ]
    people = [
        ("John V. Kelly III", "Mayor", "Commissioner", "—", "Class I seat", "—", "", P + " " + O),
        ("Joseph P. Scarpelli", "Commissioner", "Commissioner", "—", "Class III seat", "—", "", P + " " + W),
        ("Thomas J. Evans", "Deputy Mayor", "Commissioner; led the 777 purchase", "named by its president as working on property purchases", "—", "—", "", P),
        ("Jonathan Bruno", "Township Attorney", e.vote("RES 170-26"), "—", "attends", "attends the joint meeting", "", P),
        ("Diana Powell McGovern", "Zoning Board attorney", "—", "—", e.seen("Planning", r"diana.{0,12}mc ?govern"), e.seen("Zoning", r"mc ?govern"), "2026 income: Gaccione Pomaco " + O, P + " " + O),
        ("Barry Kozyra", "Planning Board attorney", "—", "on the spouse's disclosure lines " + O, "attorney", "—", "spouse's name matches a Shade Tree member " + LEAD, P + " " + O),
        ("Joseph Hannon", "Rent Leveling Board attorney", "—", "—", "—", "—", e.seen("Rent", "hannon"), P),
        ("Daniel Fraginals", "elected school member", "—", "member from Jan 6, 2025", "—", "still listed present to July 21, 2025", "", P + " " + W),
        ("Salvatore Ferraro", "school board president", "Township's block-grant representative", "president", "attends joint meetings", "—", "", P + " " + W),
        ("Denise Cafone", "Township purchasing agent", e.vote("RES 275-26"), "—", "—", "—", "spouse is Fire Chief Paul Cafone " + O, P + " " + O),
        ("Luke Michels", "resident member", "—", "—", "Class II member per disclosure " + O, "—", "Historic Preservation alternate " + O, O),
    ]
    shared = []
    keys: dict[str, list] = defaultdict(lambda: [0, 0.0])
    for v, a in e.c.execute("SELECT vendor, COALESCE(amount, 0) FROM payments WHERE vendor IS NOT NULL"):
        k = keys[vendor_key(v)]
        k[0] += 1
        k[1] += a
    for r in e.totals:            # use the checked spelling groups where there is one
        keys[vendor_key(r["vendor"])] = [int(r["payments"]), float(r["paid"])]
    for k, r in e.school.items():
        if keys[k][0] and k != "TOWNSHIP OF NUTLEY":
            shared.append((r["name"], usd(float(r["paid"])), r["cheques"], usd(keys[k][1]), keys[k][0], f"{r['url'].split('/')[-1]} p.{r['page_number']}", f"{WEB} {DB}"))
    cols = ["Entity", "Role/Firm", "BOC", "BOE", "Planning", "Zoning", "Other", "Provenance Tag"]
    return ("# 1. Overlap matrix\n\n" + HEAD +
            "**How to read it.** BOC figures are bill-list payments since January 2016 (`payments` table). BOE figures are cheques on the school board's posted "
            "bill lists from January 2025 to December 14, 2026, so the two aren't the same span. \"In the minutes of N meetings\" counts meetings whose posted minutes print the "
            "name; it isn't a count of applications. A dash means nothing was found, which isn't proof of no tie. The Library Board and Shade Tree Committee post "
            "no bill lists, and the land-use and Rent Leveling boards are paid through the Township.\n\n"
            "## Firms on two or more bodies\n\n" + table(cols, firms) +
            "\n## People on, or tied to, two or more bodies\n\nCommissioners' seats on the Planning Board are **statutory**: " +
            e.law("40:55D-23", "Class I--the mayor") + "; " + e.law("40:55D-23", "Class III--a member of the governing body to be appointed by it") +
            ". Everything else in this table is discretionary.\n\n" + table(cols, people) +
            f"\n## Vendors on both bill lists ({len(shared)})\n\nMatched on the exact name after dropping punctuation and \"Inc.\", \"LLC\" and the like, so a "
            "different spelling can be missed and some Township totals are minimums. Most are utilities, insurers and general suppliers, which any two public bodies "
            "in one town would share. School figures leave out one unreadable batch entry of September 29, 2025 ($1,963,549.36). People paid by name are left out.\n\n" +
            table(["Vendor", "School board paid", "Cheques", "Township paid", "Payments", "School source (largest cheque)", "Tag"], shared))


def bill_list_votes(e: Evidence) -> list[tuple]:
    """Tucci's answer on each bill list that paid 777 Nutley, LLC."""
    out = []
    for d, a, src, p in e.c.execute("SELECT meeting_date, amount, source_file, page_number FROM payments WHERE vendor LIKE '777%NUTLEY%' ORDER BY meeting_date"):
        v = e.c.execute("SELECT id, vote, source_file, page_number FROM votes WHERE meeting_date=? AND commissioner='TUCCI' AND measure_id='BILLS'", (d,)).fetchone()
        x = e.c.execute("SELECT id, raw_text FROM vote_exceptions WHERE meeting_date=? AND commissioner='TUCCI' AND reason='partial_abstention'", (d,)).fetchone()
        said = "no minutes online" if not v else "absent" if v[1] == "ABSENT" else f"abstained on this item: \"{flat(x[1])}\"" if x else "plain aye"
        ref = f"`votes` id {v[0]}{f', `vote_exceptions` id {x[0]}' if x else ''}, `{v[2]}` p.{v[3]}" if v else "—"
        out.append((d, usd(a), said, f"{DB} `{src}` p.{p}; {ref}"))
    return out


def ledger(e: Evidence) -> str:
    bills = bill_list_votes(e)
    n = {k: sum(b[2].startswith(k) for b in bills) for k in ("abstained", "plain", "absent", "no minutes")}
    verified = [
        ("The 777 Bloomfield Avenue school building ties the Township, the school board and a commissioner's relative together", [
            f"The Township bought the building and paid the seller {e.paid('777%NUTLEY%')}.",
            f"One of the four 25% owners is Gerard Tucci; another is Robert Grogan {e.cite('own777b')}.",
            f"Commissioner Tucci said: {e.quote('tucci_brother')}. And: {e.quote('tucci_nointerest')}.",
            f"Tucci abstained on the purchase and its financing: {e.vote('ORD 3574')}; {e.vote('ORD 3575')}; {e.vote('RES 1-25')}; {e.vote('RES 13-25')}.",
            f"The school board approved a shared-services agreement to use it: {e.quote('boe777_agmt')}. Its cheque reads {e.quote('boe777_rent')}. The Deputy Mayor "
            f"described the deal in public: {e.quote('evans_rent')}.",
            f"{LEAD} Which owner is the brother, and what the lease and appraisal say, isn't in the records (see `04_opra_targets.md`)."]),
        ("What was said about the 777 payments doesn't match the roll calls", [
            f"The Deputy Mayor said of Commissioner Tucci: {e.quote('evans_abst')}.",
            f"Of {len(bills)} bill lists that paid the seller, the minutes show {n['abstained']} abstentions on the item, {n['plain']} plain ayes, {n['absent']} absences, "
            f"and {n['no minutes']} meetings with no minutes online (table below) {DB}. The plain ayes include the lists of January 21, April 1 and July 1, 2025, "
            "which carried $3,180,000.00 of the purchase money; the fourth carried a $1,750.00 refund.",
            f"{LEAD} A plain aye on a whole bill list may be an oversight. It is a gap in the recusal record, not proof of a benefit."]),
        ("The Zoning Board's attorney lists as an employer a firm that has worked on both sides of that board", [
            f"Diana Powell McGovern's 2026 disclosure lists Gaccione Pomaco, P.C. as an income source ({e.fds('McGovern', 2026, 'Gaccione')}). The 2020 one lists a different firm "
            f"({e.fds('McGovern', 2020, 'Zimmerer')}).",
            f"Gaccione Pomaco represented applicants before the Zoning Board while McGovern was its attorney, last on March 20, 2023: {e.cite('gacc_board')}. The records don't show "
            "McGovern was with the firm then.",
            f"The Township has since hired the firm to defend the Zoning Board in court: {e.vote('RES 168-23')}; {e.vote('RES 283-23')}; {e.vote('RES 333-24')}; {e.vote('RES 358-25')}. "
            f"Each is described as non-fair-and-open. Paid so far: {e.paid('=Gaccione')}.",
            f"{LEAD} When McGovern joined the firm, and whether any conflict was disclosed, isn't in the records."]),
        ("One law firm has worked for the Township on redevelopment and for the school board", [
            f"The Inglesino firm: Township {e.paid('=Inglesino')}; school board {e.school_paid('INGLESINO WYCISKALA TAYLOR DRISCOLL')}. School list: {e.quote('ing_boe')}.",
            f"At the Planning Board it {e.quote('ing_pb')}.",
            f"{LEAD} The two bodies sign agreements with each other, 777 among them. Whether the firm advised either side on one isn't shown online."]),
        ("One audit firm audits both bodies", [
            f"Nisivoccia: Township {e.paid('=Nisivoccia')}; school board {e.school_paid('NISIVOCCIA')}. School appointment: {e.quote('nis_boe')}. Latest Township award: {e.agenda('RES 298-26')}.",
            f"{LEAD} Sharing an auditor is common. What to check is how money moving between the two bodies was tested."]),
        ("A Historic Preservation member appears for private applicants before the Zoning and Planning boards", [
            f"Salvatore Corvino holds the Class A seat and lists an architecture firm in the same name ({e.fds('Corvino', 2026, 'Architect & Planner')}).",
            f"Since the current term began in January 2023, Corvino is named for applicants at: {e.cite('corv1')}; {e.cite('corv2')}; {e.cite('corv3')}; {e.cite('corv4')}; {e.cite('corv5')}; "
            f"{e.cite('corv6')}; and {e.quote('corv7')}.",
            f"{LEAD} Whether this counts as representing an applicant is a legal question; the statute is quoted in `03_holdover_and_recusal_log.md`. No ruling on this situation is on file."]),
        ("The purchasing agent and the Fire Chief are married", [
            f"Denise and Paul Cafone each name the other as spouse ({e.fds('Denise D Cafone', 2026, 'Paul Cafone')}; {e.fds('Paul Cafone', 2026, 'Denise Cafone')}).",
            f"The Board hired the purchasing agent by {e.vote('RES 247-25')} and {e.vote('RES 275-26')}. The second award names Dynamic Municipal Consulting, LLC.",
            f"{LEAD} The point to check is who signs off on Fire Department purchases."]),
        ("The school board still pays rent at 371 Franklin Avenue, and sublet it to its own school physician", [
            f"Latest cheque: {e.quote('rent371')}. Rent paid: {e.school_paid('371 FRANKLIN AVE NUTLEY')}.",
            f"It {e.quote('sub371')}. The amendment names the subtenant: {e.quote('sub371b')}. That practice is also the district's appointed physician: {e.cite('phys')}.",
            f"{LEAD} The lease terms, the subtenant's rent and the landlord's owner aren't posted, so whether the district gets its cost back is unknown."]),
        ("The Mayor and the Mayor's stand-in both voted on the same Planning Board matters", [
            f"The seat belongs to one person at a time: {e.law('40:55D-23', CLASS_I)}.",
            f"Both Mayor Kelly and designee Koribanick are recorded voting yes on April 2, 2025 ({DB} `{e.facts['c95'].source}` p.4), twice on June 18, 2025 "
            f"({e.cite('mayor_des')}, and p.4), and on March 4, 2026 ({DB} `{e.facts['pb304'].source}` p.4).",
            f"Each of those votes had at least seven other ayes ({DB}, same pages), so one fewer would not have changed a result."]),
        ("The Planning Board attorney's spouse is tied to the school board", [
            f"Barry Kozyra's 2026 disclosure lists the Nutley Board of Education under the spouse's gifts, reimbursements or prepaid expenses ({e.fds('Kozyra', 2026, 'Nutley Board of Education')}). "
            f"The 2020 one listed it as the spouse's income source ({e.fds('Kozyra', 2020, 'Nutley Board of Education')}).",
            f"A 2018 proclamation says {e.quote('koz_wife')}. A Cheryl Kozyra is posted as a Shade Tree Committee member ({WEB} {SITE}shade-tree-committee, {READ_ON}).",
            f"{LEAD} That the two are the same person rests on the name. School projects do come before the Planning Board, so any recusal is worth checking."]),
        ("One insurance consultant serves both bodies and gave to commissioners", [
            f"Township: {e.paid('C%SEARLE%')}. School board: {e.quote('searle_boe')}, and again for 2026 {e.cite('searle_boe26')}.",
            f"Gifts under the agency's or its listed employees' names: {e.gifts(1085, 1086, 1087, 1180, 488, 226, 227, 457, 458, 1236, 1088, 1179, 1181, 1235)}. "
            "Two more under a matching name list no employer (rows 1023 and 1024).",
            f"Commissioner Petracco has abstained on its contracts, for example: {e.vote('RES 267-17')}."]),
    ]
    leads = [
        ("Two of the four 777 owners are also named as Diamond Spring's owners; Commissioner Tucci voted on Diamond Spring", [
            f"Robert Grogan and John Canella owned Diamond Spring Real Estate Investment, Inc. (75% and 25%) and half of 777 Nutley, LLC ({e.cite('ownDS')}; {e.cite('own777')}).",
            f"Tucci voted aye on Diamond Spring's settlement and redevelopment agreement: {e.vote('RES 137-22')}; {e.vote('RES 154-23')}. Both came before 777 Nutley, LLC bought its building on December 18, 2023 ({OUTSIDE} Essex County Register, instrument 2023076853). Tucci abstained on its tax agreement: {e.vote('ORD 3562')}. On the night he abstained on 777 he "
            f"seconded and voted for moving that agreement to a new owner: {e.vote('ORD 3576')}.",
            f"{LEAD} No record shows a Tucci relative in the Diamond Spring company, or why Tucci abstained in September 2024 and voted aye in January 2025. It is a question to ask, not a violation."]),
        ("Mayor Kelly and the O'Toole Scrivo firm", [
            f"In 2014, in a county race, Kelly put money into the Kelly campaign and listed O'Toole Fernandez Weiner Van Lieu as employer: {e.gifts(174, 175)}. Township payments to O'Toole Scrivo began in 2024: {e.paid(OTOOLE)}.",
            f"Kelly voted for the first contract and later ones: {e.vote('RES 296-23')}; {e.vote('RES 361-24')}; {e.vote('RES 8-25')}.",
            f"Kelly's 2026 disclosure gives each income source only as \"Job\", with the address withheld under Daniel's Law ({e.fds('John V. Kelly', 2026, 'Job')}).",
            f"{LEAD} Whether O'Toole Scrivo is the same firm renamed, and whether Kelly worked there at the time of these votes, isn't in the records."]),
        ("Law firms that gave to a commissioner before a no-bid contract", [
            f"Antonelli Kantor Rivera: {e.gifts(301, 316)}; contracts {e.vote('RES 305-23')} and {e.vote('RES 294-24')}.",
            f"Bruno and Ferraro: {e.gifts(296)}; contract {e.vote('RES 300-24')}.",
            f"People listing O'Toole Scrivo as employer: {e.gifts(971, 972, 1079, 1084)}.",
            f"{LEAD} Each contract relies on a certification that isn't online. The limit in force on each date and the ELEC Form BE filings would settle whether any was wrong."]),
        ("Planning Board members' and advisers' own ties", [
            f"Mayor's designee Michael Koribanick lists the Piro Zinna firm as an income source ({e.fds('Koribanick', 2026, 'Piro Zinna')}). The Township paid that firm {e.paid('=Law firm of Piro')}. "
            "That leaves out two 2016 payments that were closing money for land purchases, not fees.",
            f"Rent Leveling attorney Joseph Hannon lists Genova Burns ({e.fds('Hannon', 2026, 'Genova Burns')}), which the Township paid {e.paid('GENOVA BURNS%')}.",
            f"{LEAD} No vote or case has been found where these ties overlapped."]),
        ("Zoning Board members and Township or school vendors", [
            f"A David Scheidel sat on the Zoning Board ({e.cite('scheidel')}), and Advanced Mechanical's website names a Dave Scheidel as president and founder ({OUTSIDE} advancedmechanicalcorp.com/about/history, `business_principals`). The firm was paid {e.paid('%ADVANCED MECH%')} and {e.school_paid('ADVANCED MECHANICAL')}.",
            f"A John Cafone listed Artistic Fence as employer ({e.gifts(993)}), and Planning minutes link the two: {e.quote('artistic')}. The firm was paid {e.paid('ARTISTIC FENCE%')} and "
            f"{e.school_paid('ARTISTIC FENCE')}.",
            f"{LEAD} The first rests on the name alone. No recusal question has been found in either case."]),
        ("People who sit on boards and gave to commissioners", [
            f"Mark Arcuti (Planning chair): {e.gifts(849, 850, 992)}. Daniel Tolve (Zoning): {e.gifts(659, 837, 1089)}. Diana McGovern (Zoning attorney): {e.gifts(871)}. "
            f"Brenda Sherman (Library): {e.gifts(880, 881, 890, 940, 941)}. Joseph Hannon (Rent Leveling attorney): {e.gifts(384)}. Bradford Graves (Rent Leveling): {e.gifts(1006)}.",
            f"{LEAD} Matched by name only. A gift by itself shows nothing about an appointment or a vote."]),
        ("Gifts under the purchasing agent's and the Fire Chief's names", [
            f"Denise Cafone: {e.gifts(339)}. Paul Cafone: {e.gifts(340)}; the second gift is dated the day of the first appointment vote.",
            f"{LEAD} Matched by name; both list Cafone Contractors as employer. Same-day timing alone shows nothing about the vote."]),
        ("A $200 sale of a Township vehicle", [
            f"{e.agenda('RES 43-26')}.",
            f"{LEAD} The buyer has the same name as the part-owner of 777 Nutley, LLC. Nothing on file says they are the same person. The bid sheet would show who else bid."]),
    ]
    loop = [
        ("ON3 / Roche site", "PB Nutclif Master, LLC and related companies", e.vote("RES 186-18"), e.vote("ORD 3417") + "; " + e.vote("ORD 3600"), "Plan review and site plans: " + e.cite("mayor_des")),
        ("Franklin Avenue", "Nutley Town Center Redevelopers Urban Renewal Entity, LLC", e.vote("RES 356-22"), e.vote("ORD 3571"), f"Site plan, Nov 12, 2025: {DB} `{e.facts['ntc'].source}` p.{e.facts['ntc'].page_number}"),
        ("Diamond Spring", "Diamond Spring Real Estate Investment, then Soho Park Realty", e.vote("RES 154-23"), e.vote("ORD 3562") + "; " + e.vote("ORD 3576"), f"Final site plan, Apr 2, 2025: {DB} `{e.facts['c95'].source}` p.4"),
        ("777 Bloomfield Avenue", "777 Nutley, LLC", "none: bought outright", "none", f"Application with owners listed: {e.cite('own777')}"),
        ("536–544 Washington Avenue", "Galaxy Invest", "none found", "none found", f"Hearings open: {e.cite('galaxy')}"),
    ]
    body = "# 2. Red-flag ledger\n\n" + HEAD
    body += ("**The short version.** The bodies share lawyers, an auditor, planners and a building. Several people hold or are close to more than one post. Those overlaps are documented. "
             "The records don't show that any of them changed a decision or broke a law; the items that raise that question are listed as leads.\n\n")
    for title, items in (("VERIFIED_STRUCTURAL_OVERLAP", verified), ("LEAD_REQUIRING_VERIFICATION", leads)):
        body += f"## {title}\n\n"
        for i, (h, bullets) in enumerate(items, 1):
            body += f"### {title[0]}{i}. {h}\n\n" + "".join(f"- {b}\n" for b in bullets) + "\n"
            if h.startswith("What was said"):
                body += table(["Bill list", "Paid to 777 Nutley, LLC", "Commissioner Tucci's answer", "Source"], bills) + "\n"
    body += ("## Shared services and property between the Township and the schools\n\n" + table(["What", "Record"], [
        ("Work toward one joint agreement (\"One Nutley\")", e.vote("RES 138-23") + "; the final terms aren't posted"),
        ("Solid waste for the schools, 2024–2029", e.vote("RES 112-25")),
        ("Ambulance service", e.vote("RES 229-25")),
        ("DeMuro Park, 25-year lease", e.vote("RES 177-20")),
        ("Township bonds for school buildings and fields", e.vote("ORD 3592")),
        ("Township to school board, bill lists", e.paid("%NUTLEY%BOARD OF ED%", "%NUTLEY BR% OF ED%")),
        ("School board to Township, bill lists", e.school_paid("TOWNSHIP OF NUTLEY") + f"; the $220,000.00 for 777 is at {e.cite('boe777_rent')}"),
        ("Future purchases", f"School president Ferraro, Feb 18, 2026: {e.quote('jm_evans')}")]) +
             "\n## From the land-use boards to the Commissioners\n\n" + table(["Site", "Applicant", "Named redeveloper", "Tax agreement", "Land-use board"], loop) +
             f"\nThe same outside planner, Francis Reiner, presented for DMR Architects and then for FAR Planning: {e.cite('reiner1')}; {e.cite('reiner2')}. Lawyer Thomas DiBiasi appeared for applicants at both land-use "
             f"boards and gave {e.gifts(368, 369, 1060, 1127, 857)}.\n")
    return body


def holdover(e: Evidence) -> str:
    live = lambda p: f"{WEB} {SITE}{p} ({READ_ON})"       # noqa: E731
    seats = [
        ("Rent Leveling Board", "Marilyn Del Plato, Bradford Graves, Lori Monaco, Dr. Gerard Parisi, Stephen Tedesco", "12/31/2025", "Web page out of date, probably not holdovers: " + e.quote("ray"),
         live("rent-leveling-board") + "; " + e.fds("Del Plato", 2026, "Member")),
        ("Rent Leveling Board", "Joseph Hannon, attorney", "12/31/2025", "No 2026 reappointment found; still attending: " + e.seen("Rent", "hannon"), live("rent-leveling-board") + "; " + e.fds("Hannon", 2026, "Rent Leveling Board Attorney")),
        ("Shade Tree Committee", "Greg Palma, Anthony Biondi Jr., Joseph Cocuzza, Cheryl Kozyra, Denis Williams", "5/1/2023", "All five posted terms expired. No reappointment found", live("shade-tree-committee")),
        ("Library Board", "Brenda C. Sherman, treasurer", "12/31/2025", "Posted term expired. No reappointment found, and no 2026 disclosure on file. The same page says trustees serve four-year terms; the statute says five", live("library-board-of-trustees")),
        ("Planning Board", "Mark Arcuti, Gerard Del Tufo, Larry Marchese, Frank Contella, Barry Kozyra (attorney)", "12/31/2025 on the disclosures", "The web page shows renewed terms, so the disclosures look out of date. Arcuti's posted "
         "term runs nine years, 1/1/2021 to 12/31/2029", live("planning-board") + "; " + e.fds("Arcuti", 2026, "Chairman")),
        ("Zoning Board", "John Cafone, Marc Calicchio, Robin LePre, Lorraine Castro, Diana Powell McGovern (attorney)", "2024 or 2025 on the disclosures", "The web page shows 2026 renewals, so the disclosures look out of date",
         live("zoning-board-of-adjustment") + "; " + e.fds("John Cafone", 2026, "Member")),
    ]
    dual = [
        ("Statutory", "Mayor Kelly", "Commissioner and Planning Board Class I", "Required by law", e.fds("John V. Kelly", 2026, "Class I")),
        ("Statutory", "Commissioner Scarpelli", "Commissioner and Planning Board Class III", "Required by law", live("planning-board")),
        ("Statutory, but doubled", "Mayor Kelly and designee Michael Koribanick", "One Class I seat", "Both recorded voting on the same matters: see V9 in `02_red_flag_ledger.md`", e.fds("Koribanick", 2026, "Designee")),
        ("Statutory", "Theresa Ruffo; Superintendent's designee Jerilyn Margulies", "Library Board seats", "The law seats the Mayor and the superintendent", e.fds("Ruffo", 2026, "Designee") + "; " + e.fds("Margulies", 2026, "Designee")),
        ("Discretionary", "Daniel Fraginals", "Zoning Board and school board, January to July 2025", f"Elected to the school board: {e.cite('frag_boe')}. Still listed present at Zoning: {e.cite('frag_zb1')}; {e.cite('frag_zb2')}; "
         f"{e.cite('frag_zb3')}; {e.cite('frag_zb4')}. Not listed from August 2025", "see left"),
        ("Discretionary", "Luke Michels", "Planning Board Class II and Historic Preservation alternate", "The two disclosures disagree with the Planning web page, which doesn't list him", e.fds("Michels", 2026, "Class II")),
        ("Discretionary", "Salvatore Ferraro", "School board president and Township block-grant representative", e.vote("RES 355-25"), "see left"),
        ("Data conflict", "Paul Cafone", "Fire Chief; discloses \"Chairman\" of the Planning Board", "The web page and minutes show Arcuti as chair", e.fds("Paul Cafone", 2026, "Chairman")),
        ("Discretionary", "Salvatore Corvino", "Historic Preservation Class A member; private architect", "Appears for applicants: see V6 in `02_red_flag_ledger.md`", e.fds("Corvino", 2026, "Class A")),
    ]
    recusal = [
        ("Done", "Lorraine Kucinski, Planning Board", f"Spouse Charles Kucinski sat on the school board. Abstained on all three school applications found: {e.cite('kuc_yant')}; {e.cite('kuc21')}; {e.cite('kuc22')}. "
         f"Spouse named at {e.fds('Kucinski', 2020, 'Charles Kucinski')}"),
        ("Done, reason given", "Salvatore Ferraro, school board", e.quote("ferraro_wife")),
        ("Done, reason given", "Diana Powell McGovern, Zoning attorney", "Told the board that " + e.quote("mcg_prior")),
        ("Partly done", "Commissioner Tucci on 777", "Abstained on every 777 purchase and financing measure with a recorded vote, but not on every bill list: see V2 in `02_red_flag_ledger.md` " + DB),
        ("To review", "Commissioner Tucci on Diamond Spring", "One abstention, then two ayes: see L1. " + LEAD),
        ("To review", "Mayor Kelly on O'Toole Scrivo", "Employer unnamed on the disclosures: see L2. " + LEAD),
        ("To review", "Diana Powell McGovern", "Firm's cases before and for the Zoning Board: see V3. When McGovern joined is unknown. " + LEAD),
        ("To review", "Salvatore Corvino", "Paid work before sister boards: see V6. " + LEAD),
    ]
    law = [
        e.law("40A:9-22.5", "No local government officer or employee or business organization in which he has an interest shall represent any person or party other than the local government in connection with any cause, proceeding, "
              "application or other matter pending before any agency in the local government in which he serves"),
        e.law("40:55D-23", "No member of the planning board shall be permitted to act on any matter in which he has, either directly or indirectly, any personal or financial interest"),
        e.law("40:55D-69", "No member may hold any elective office or position under the municipality"),
        e.law("40:54-10", "shall appoint a citizen for a term of five years"),
        e.law("40A:9-22.6", "the name and address of each source"),
    ]
    years = {r[0]: r[1] for r in e.c.execute("SELECT member_key, GROUP_CONCAT(DISTINCT year_of_service) FROM disclosure_statements WHERE member_key IS NOT NULL GROUP BY 1")}
    return ("# 3. Holdover seats, dual seats and recusals\n\n" + HEAD +
            "## Expired terms, as posted\n\nAn expired date on a web page isn't proof that someone is serving without an appointment. The Mayor's appointment letters would show it, and they aren't online.\n\n" +
            table(["Body", "Who", "Term ended", "What the records show", "Source"], seats) +
            "\n## People in two seats\n\n" + table(["Kind", "Who", "Seats", "Note", "Source"], dual) +
            "\n## Recusals\n\n" + table(["Status", "Who", "Record"], recusal) +
            "\n## The law these are tested against\n\n" + "".join(f"- {x}\n" for x in law) +
            f"\nTwo Local Finance Board opinions come close but don't settle the Corvino question. Opinion 91-020 found a council member's factual testimony before the planning board not prohibited. Opinion 12-013 found a zoning "
            f"member with a spouse in elected office barred from a surveying contract with the town (`reference/ethics_opinions.csv`, from the State's published digest {OUTSIDE}). Whether 40:55D-69 reaches a school-board seat, "
            "a separate public body, is also a question for a lawyer. No New Jersey text on file says how long an expired member may stay on, so none is quoted.\n\n"
            "## Disclosure forms on file\n\n" + table(["Commissioner", "Years on file", "Missing here", "Tag"], [
                (k.title(), y.replace(",", ", "), ", ".join(str(n) for n in range(2020, 2027) if str(n) not in y) or "none", OUTSIDE) for k, y in sorted(years.items())]) +
            "\n\"Missing here\" means not in the files supplied to this project. It doesn't mean the form wasn't filed.\n")


def opra(e: Evidence) -> str:
    zb, hp = e.missing("Zoning Board of Adjustment", "Zoning_Board"), e.missing("Historic Preservation Commission", "Historic_Pres")
    rl, st, lib = e.missing("Rent Leveling Board", "Rent_Leveling"), e.missing("Shade Tree Commission", "Shade_Tree"), e.missing("Library Board of Trustees", "Library_Board")
    boc = [r["date"] for r in csv.DictReader(open(ROOT / "reports/meetings.csv")) if r["cancelled"] == "False" and r["minutes"] == "False" and r["date"] <= READ_ON]
    old = lambda ds: [d for d in ds if d < TOO_RECENT]       # noqa: E731
    gaps = list(csv.DictReader(open(ROOT / "reports/ownership_gaps.csv")))
    unknown = [g for g in gaps if g["status"] == "unknown"]
    partial = [g for g in gaps if g["status"] not in ("known", "nobody")]
    items = [
        ("777 Bloomfield Avenue file", f"Appraisal, signed agreement and construction invoices not posted {DB} {WEB}", "Clerk; BOE"),
        ("10% owners of vendors, redevelopers and applicants", f"{len(partial)} businesses without a full owner list, {len(unknown)} of them with nothing on file (`reports/ownership_gaps.csv`) {DB}", "Clerk"),
        ("Pay-to-play certifications and ELEC Form BE filings", f"None posted for the firms in V3, L2 and L3 {DB}", "Clerk; ELEC"),
        ("Board of Commissioners minutes", f"{len(boc)} held meetings with no minutes online {DB}", "Clerk"),
        ("Commissioners' disclosure forms", f"2021–2025 for four commissioners isn't in this project's files, nor is Tucci's 2026 form {OUTSIDE}", "DCA"),
        ("School forensic review", f"Only slides are posted. They say {e.quote('pkf_proc')}", "BOE"),
        ("Joint meetings of the Township and school board", f"No school minutes for Feb 19, 2025 or Feb 18, 2026. The Planning Board's minutes prove both were held: {e.cite('jm25')}; {e.cite('jm26')}", "BOE"),
        ("Appointment letters", f"None posted for the seats in `03_holdover_and_recusal_log.md` {DB}", "Clerk"),
        ("Zoning Board minutes", f"{len(zb)} meetings, {len(old(zb))} of them before {TOO_RECENT} {DB}", "Clerk"),
        ("Rent Leveling minutes", f"{len(rl)} meetings, {len(old(rl))} of them before {TOO_RECENT} {DB}", "Clerk"),
        ("Historic Preservation minutes", f"{len(hp)} meetings, {len(old(hp))} of them before {TOO_RECENT} {DB}", "Clerk"),
        ("Shade Tree and Library minutes", f"{len(st)} and {len(lib)} listed meetings without minutes in this project's files {DB}", "Clerk; Library"),
    ]
    ranked = [(i, *x) for i, x in enumerate(items, 1)]
    clerk = [
        ("Lease or shared-services agreement for 777 Bloomfield Avenue, every appraisal, and the closing file", "V1"),
        ("Purchase order 25-00890 with its invoices and approvals, and any recusal letter from Commissioner Tucci on 777 or Diamond Spring", "V2, L1"),
        ("Invoice for the $15,000.00 paid to 777 Nutley, LLC on December 1, 2026 (P.O. 26-04166)", "V1"),
        ("Shared-services agreements with the school board since 2022, including the one that followed RES 138-23", "Shared services"),
        ("Contracts, Business Entity Disclosure Certifications and C.271 forms for Gaccione Pomaco, O'Toole Scrivo, Antonelli Kantor Rivera, and Bruno and Ferraro, 2022–2026", "V3, L2, L3"),
        ("Diana Powell McGovern's appointment letters, and any conflict disclosure about Gaccione Pomaco", "V3"),
        ("Statements of ownership (N.J.S.A. 52:25-24.2) for the best-paid vendors; ready-made letters are in `reports/opra_requests.md`", "Ownership"),
        ("10% ownership form (N.J.S.A. 40:55D-48.1) for the 536–544 Washington Avenue applicant, printed as both \"Galaxy Invest, LLC\" and \"Galaxy Invest, Inc.\"", "Land use"),
        ("Ownership disclosures for Nutley Town Center Redevelopers Urban Renewal Entity, LLC and Soho Park Realty Urban Renewal, LLC", "Land use"),
        ("The Mayor's appointment and reappointment letters since January 1, 2023 for the Planning, Zoning, Rent Leveling, Historic Preservation, Shade Tree and Library boards", "Holdovers"),
        ("Any resignation letter from Daniel Fraginals to the Zoning Board, 2024–2025", "Dual seats"),
        ("Letters naming a Mayor's designee to the Planning Board, 2024–2026", "V9"),
        ("Bid sheets for the vehicle sold under RES 43-26", "L8"),
        ("Purchasing procedure for the Fire Department since September 16, 2025", "V7"),
        ("Minutes, or recordings where no minutes exist, of the meetings listed below", "Minutes"),
    ]
    boe = [
        ("Minutes of the joint meetings of February 19, 2025, and February 18, 2026, and of the April 7, 2015 joint closed session if now releasable", "Joint meetings"),
        ("Approved minutes of September 28, October 26, November 16 and December 14, 2026, and of the work sessions of December 1, 2025, and April 13, May 4, October 5, November 2 and December 7, 2026", "Minutes"),
        ("Signed 777 Bloomfield Avenue agreement, with the State Monitor's, county office's and Commissioner of Education's approvals: " + e.quote("boe777_cond"), "V1"),
        ("371 Franklin Avenue lease, sublease and amendment, rent received from the subtenant, and the landlord's ownership statement", "V8"),
        ("PKF O'Connor Davies' full report, engagement letter and any draft findings. Its slides recommend the district " + e.quote("pkf_related"), "Forensic review"),
        ("Contracts and invoices for the Inglesino firm, 2024–2026", "V4"),
        ("Nisivoccia proposals and the score sheet for the audit contract", "V5"),
        ("World Associates / C. Walter Searle contract, and commissions paid by insurers", "V11"),
        ("The September 29, 2025 batch BAT001 payment by payee ($1,963,549.36)", "Vendor match"),
    ]
    state = [
        ("NJ ELEC", "Form BE (Business Entity Annual Statement) for the four law firms above, Pennoni, Nisivoccia and F. Basso Jr., 2020–2025; county and local party committee reports", "www.elec.nj.gov"),
        ("NJ Department of Community Affairs, Local Government Services", "Financial disclosures 2021–2025 for Evans, Petracco and Scarpelli, 2021–2026 for Tucci, 2020 for Kelly, and 2021–2025 for the land-use board members", "fds.dca.nj.gov"),
        ("NJ School Ethics Commission", "Disclosure forms of Nutley school board members and administrators (N.J.S.A. 18A:12-25 and 12-26)", "NJ Department of Education"),
        ("NJ Department of Education", "State Monitor Jeanette Makus's reports on Nutley, and the approval of the 777 agreement", "NJ Department of Education"),
        ("NJ Division of Revenue (DORES)", "Status reports for 777 Nutley, LLC; 413 Nutley, LLC; 800 Nutley, LLC; Diamond Spring Real Estate Investment; 371 Franklin Ave Nutley, LLC; Galaxy Invest; Dynamic Municipal Consulting, LLC", "www.njportal.com"),
        ("Essex County Register / Tax Board", "Deed and lease memoranda for 371 Franklin Avenue; MOD-IV tax list for Nutley", "Essex County"),
    ]
    lists = "".join(f"- **{n}** ({len(ds)}): {', '.join(ds) or 'none'}\n" for n, ds in (
        ("Board of Commissioners", boc), ("Zoning Board of Adjustment", zb), ("Rent Leveling Board", rl), ("Historic Preservation", hp), ("Shade Tree", st), ("Library Board", lib)))
    return ("# 4. OPRA targets and gap ledger\n\n" + HEAD + "\"Missing\" means not found online or in this project's files. It doesn't mean the record doesn't exist. The minutes law: " +
            e.law("10:4-14", "promptly available to the public") + ".\n\n## Gaps, ranked\n\nRanked by how much each one would settle.\n\n" +
            table(["Rank", "Gap", "What is missing", "Who holds it"], ranked) +
            "\n## Township Clerk (custodian for the Commissioners and the appointed boards)\n\n" + table(["Ask for", "Settles"], clerk) +
            f"\n## School district: Business Administrator / Board Secretary\n\nCustodian: {e.quote('boe_cust')}.\n\n" + table(["Ask for", "Settles"], boe) +
            "\n## County and State\n\n" + table(["Office", "Ask for", "Where"], state) +
            f"\n## Meeting dates with no minutes found {DB}\n\nFrom the Township calendar (`board_meetings`, `reports/meetings.csv`). Minutes of meetings after {TOO_RECENT} may not be approved yet. The Library keeps its own site, "
            f"which this project couldn't read, so its minutes may be posted there. The Planning Board has minutes for every agenda date except December 16, 2026.\n\n{lists}")


def main() -> None:
    conn = sqlite3.connect(f"file:{get_settings().sqlite_path}?mode=ro", uri=True)
    e = Evidence(conn)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "baseline_entities.json").write_text(json.dumps(baseline(e), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, build in (("01_overlap_matrix.md", matrix), ("02_red_flag_ledger.md", ledger), ("03_holdover_and_recusal_log.md", holdover), ("04_opra_targets.md", opra)):
        (OUT / name).write_text(build(e), encoding="utf-8")
        print(OUT / name)


if __name__ == "__main__":
    main()
