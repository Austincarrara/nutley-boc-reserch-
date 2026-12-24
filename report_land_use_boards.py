"""Planning, Zoning, Rent Leveling and Historic Preservation boards, 2024-2026.

    python report_land_use_boards.py        # read-only; writes reports/cross_board_audit/09_land_use_boards.md

Everything comes from the ``land_use_*.csv`` tables and ``board_rosters.csv`` in ``reference/``. Payments join only on the
payee spellings listed in ``land_use_crosscheck.csv``, letter for letter; nothing is scored for similarity. The build
stops if a quotation isn't on the page it cites or if a listed payee has no payment.
"""
import collections
import csv
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REF = ROOT / "reference"
OUT = ROOT / "reports" / "cross_board_audit" / "09_land_use_boards.md"
SINCE, ASOF = "2025-01-01", "2026-12-24"
QUOTES = str.maketrans({"“": '"', "”": '"', "’": "'", "‘": "'", "–": "-", "—": "-", "\u200b": "", "\u00a0": " "})


def read(name):
    with open(REF / name, newline="") as f:
        return list(csv.DictReader(f))


def flat(text):
    return re.sub(r"\s+", " ", (text or "").translate(QUOTES)).strip()


def money(x):
    return f"${x:,.2f}"


def table(head, rows):
    cell = lambda s: str(s).replace("|", "\\|") or "—"
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(cell, r)) + " |" for r in rows] + [""]


def cite(r, prefix=""):
    return f"`{r[prefix + 'source_file']}` p.{r[prefix + 'page']}"


def check(con, rows, prefix=""):
    for r in rows:
        name, page, quote = r[prefix + "source_file"], r[prefix + "page"], r[prefix + "quote"]
        if prefix and not name:
            continue
        got = con.execute("select text from pages where source_file=? and page_number=?", (name, int(page))).fetchone()
        if not quote or flat(quote) not in flat(got and got[0]):
            raise SystemExit(f"Quotation not on {name} p.{page}: {quote!r}")


def main():
    con = sqlite3.connect(f"file:{ROOT / 'data' / 'boc.sqlite3'}?mode=ro", uri=True)
    apps, pros, cons, bills, refs, ros, names, ev = (read(n) for n in (
        "land_use_applications.csv", "land_use_professionals.csv", "land_use_consultants.csv", "land_use_invoices.csv",
        "land_use_referrals.csv", "board_rosters.csv", "land_use_crosscheck.csv", "land_use_evidence.csv"))
    for rows in (apps, pros, cons, bills, refs, ev):
        check(con, rows)
    check(con, refs, "boc_")
    known = {a["matter_id"] for a in apps}
    if stray := {p["matter_id"] for p in pros} - known:
        raise SystemExit(f"Professionals for unknown matters: {stray}")

    pays = collections.defaultdict(list)
    for v, a, d in con.execute("select vendor, amount, meeting_date from payments where meeting_date >= ?", (SINCE,)):
        pays[v].append((d, a or 0))
    spellings = {n["name"]: [p for p in n["township_payee_exact"].split("|") if p] for n in names}
    if idle := [p for ps in spellings.values() for p in ps if p not in pays]:
        raise SystemExit(f"Listed payees with no payment: {idle}")
    paid = {n: [x for p in ps for x in pays[p]] for n, ps in spellings.items()}
    total = lambda n: sum(a for _, a in paid[n])

    # invoices: what the minutes approve, and which are listed twice
    seen = collections.defaultdict(list)
    for b in bills:
        seen[b["payee"], b["amount"], b["note"] if "wice" in b["note"] or "Same" in b["note"] else (b["invoice_no"], b["approved_on"], b["what_for"], b["quote"])].append(b)
    payee = {"Pennoni Associates": "PENNONI ASSOCIATES INC", "Klein Traffic Consulting": "KLEIN TRAFFIC CONSULTING, LLC", "Ricci Planning": "RICCI PLANNING LLC",
             "Ostergaard Acoustical Associates": "OSTERGAARD ACOUSTICAL ASSOCIAT", "Michael Rubin": "LAW OFFICE OF MICHAEL S. RUBIN"}

    def settled(b):
        """Bill lists that pay exactly this amount to this payee, from a week before the approval on."""
        start = (date.fromisoformat(b["approved_on"]) - timedelta(days=7)).isoformat()
        return [d for d, a in pays[payee[b["payee"]]] if abs(a - float(b["amount"])) < 0.005 and d >= start]

    firm = [b for b in bills if b["payee"] in payee]
    first = {}
    for b in firm:
        first.setdefault((b["payee"], b["amount"], "" if b["note"].startswith("Listed twice") else b["approved_on"]), b)
    twice = [b for b in first.values() if b["note"].startswith("Listed twice")]
    for b in twice:
        if len(settled(b)) != 1:
            raise SystemExit(f"{b['payee']} {b['amount']} was paid {len(settled(b))} times; the report says once")
    unpaid = [b for b in first.values() if not settled(b)]
    early = [b for b in first.values() if settled(b) and settled(b)[0] < b["approved_on"]]
    last = max(d for rows in pays.values() for d, _ in rows)

    haines = [p for p in pros if p["person"] == "Joseph Haines"]
    corvino = [p for p in pros if p["person"] == "Salvatore Corvino"]
    where = {a["matter_id"]: a for a in apps}
    entity = [a for a in apps if not re.match(r"Private|Not named on", a["applicant_entity"]) and a["matter_id"] != "zba-354hig" or a["board"] == "Planning Board"]
    evid = collections.defaultdict(list)
    for e in ev:
        evid[e["flag"]].append(e)
    src = lambda k: "; ".join(cite(e) for e in evid[k])
    by_board = collections.Counter(a["board"] for a in apps)
    addresses = lambda ps: ", ".join(where[p["matter_id"]]["address"].split(" (")[0] for p in ps)
    done = collections.Counter(r["outcome"].split(";")[0].split(":")[0] for r in refs)

    o = ["# 9. Land-use and rent boards, 2024–2026", "",
         f"Built from records to {ASOF}. Source files are the Township's posted PDFs. Tags are the same as in `01`–`08`; `[LEAD-UNVERIFIED]` means a pattern that needs a document and isn't a finding of fact.", "",
         "**The short version**", "",
         f"- **Holdovers.** No case is proved. Five Rent Leveling Board members and its attorney have posted terms that ended December 31, 2025, and all six were still serving on November 12, 2026. The minutes say some members' terms were renewed but don't say whose.",
         f"- **Architect on both sides.** Joseph Haines's firm was paid {money(total('Dassa Haines Architectural Group'))} by the Township in 2025–2026 while appearing in {len(haines)} applications before the two boards, one of them Haines's own.",
         f"- **Engineer on both sides.** The Township hired Bowman Consulting on November 5, 2025. Bowman staff testified for the Franklin Avenue developer on November 12, the night it was approved.",
         "- **No applicant's lawyer** was found on a Township or school-board payment list in 2025–2026.",
         f"- **Referrals.** Of {len(refs)} recommendations, 3 were adopted, 1 was adopted without the requested edit, and 1 led to a different change. The board says it hears nothing back.", "",
         "None of this shows that a rule was broken.", "",
         "## 1. Rosters and expired terms", "",
         f"`reference/board_rosters.csv` has {len(ros)} rows: current members, attorneys and secretaries from the Township's web pages, and people who served earlier in 2024–2026. "
         "In the holdover column, `unclear` means the posted date or term doesn't match the law or the minutes.", ""]
    o += table(["Seat", "Posted term ends", "What the records show", "Source"], [
        ["Rent Leveling Board: Del Plato, Graves, Monaco, Parisi, Tedesco", "2025-12-31", "All five are on the November 12, 2026 roll. January minutes: \"other members whose term of office were renewed\", unnamed. Probably an out-of-date web page", src("rlb")],
        ["Rent Leveling Board attorney: Joseph Hannon", "2025-12-31", "Attended through November 12, 2026. No 2026 reappointment found", src("hannon")],
        ["Planning Board Class III: Commissioner Scarpelli", "2028-05-16", "The law gives Class II and III members one-year terms; the page posts four years. No yearly reappointment was found", "N.J.S.A. 40:55D-23(b), `law_sections`"],
        ["Planning Board Class IV: Mark Arcuti, chair", "2029-12-31", "The page posts nine years from 2021; the law says four. Arcuti's 2026 disclosure gives December 31, 2025", "N.J.S.A. 40:55D-23(b); `FDSFiles_11.pdf` p.10"],
        ["Planning Board Class II, 2025: Kathy Rempusheski", "not posted", "This seat is for a municipal official. The Commissioners replaced Rempusheski on another committee from September 1, 2025 \"due to the retirement\". Rempusheski kept voting in the Class II seat through December. Whether another Township post continued isn't shown. Now an alternate", src("classii")]])
    o += ["**How another board handled it.** When James Levendusky's Historic Preservation term ended in May 2024, the minutes recorded it and Levendusky sat out until reappointed that August (" + src("levendusky") + ").", "",
          "**Too many votes.** The January 7, 2026 Planning Board reorganization records ten yes votes on a nine-seat board. One regular member was absent, but both alternates voted (" + src("ten") + "). Votes by both the Mayor and the Mayor's designee are covered in `02_red_flag_ledger.md` V9.", "",
          "**Ending on December 31, 2026:** " + ", ".join(f"{r['person_name']} ({r['body'].replace(' Board of Adjustment', '').replace(' Board', '').replace(' Committee', '')})" for r in ros if r["term_end"] == "2026-12-31") + ".", "",
          "## 2. Applications, 2025–2026", "",
          f"{len(apps)} applications: {by_board['Planning Board']} at Planning and {by_board['Zoning Board of Adjustment']} at Zoning. The full list is `reference/land_use_applications.csv`; each professional, with a quotation, is in `reference/land_use_professionals.csv`. "
          "The table shows Planning Board cases and Zoning cases with a company as applicant. Private homeowners' names are left out.", ""]
    team = collections.defaultdict(list)
    for p in pros:
        who = p["person"] + (f" ({p['firm']})" if p["firm"] and p["person"] else p["firm"])
        team[p["matter_id"]].append((p["role"], who))
    pick = lambda m, pat: "; ".join(w for r, w in team[m] if re.search(pat, r))
    o += table(["Address", "Applicant", "Attorney", "Planner", "Engineer", "Architect", "Outcome", "Source"],
               [[a["address"], a["applicant_entity"] or "not named", pick(a["matter_id"], "attorney"), pick(a["matter_id"], "planner"), pick(a["matter_id"], "engineer"), pick(a["matter_id"], "architect"), a["outcome"], cite(a)] for a in entity])
    o += ["## 3. Township-side consultants and invoices", "",
          "Meetings whose minutes name each person, 2025–2026. Being named isn't always attending. Every line is in `reference/land_use_consultants.csv`.", ""]
    met = collections.defaultdict(lambda: collections.Counter())
    info = {}
    for c in cons:
        met[c["person"]][c["board"]] += 1
        info[c["person"]] = (c["firm"], c["role"])
    o += table(["Who", "Firm", "Role", "Planning", "Zoning"], [[n, *info[n], b["Planning Board"], b["Zoning Board of Adjustment"]] for n, b in sorted(met.items(), key=lambda x: -sum(x[1].values()))])
    sums = collections.defaultdict(lambda: [0, 0.0])
    for b in bills:
        if b["payee"].startswith("Zoning"):
            continue
        sums[b["payee"]][0] += 1
        sums[b["payee"]][1] += float(b["amount"])
    o += [f"**Invoices approved in Planning Board minutes** ({sum(n for n, _ in sums.values())} entries, `reference/land_use_invoices.csv`). Totals count every entry, including those listed twice.", ""]
    o += table(["Payee", "Entries", "Total approved"], [[k, n, money(a)] for k, (n, a) in sorted(sums.items(), key=lambda x: -x[1][1])])
    o += ["- **Listed twice, paid once.** " + "; ".join(f"Pennoni #{b['invoice_no']} ({money(float(b['amount']))}), paid {settled(b)[0]}" for b in twice) + ".",
          "- **Same wording approved twice.** Kozyra's $800 Franklin Avenue review and Blank's $150 for the May 21, 2025 minutes (June 4 and July 2, 2025); Santasieri's $150 for the April 2, 2025 minutes (April 30 and May 21, 2025). These payees' fees aren't on the bill lists, so I can't tell whether they were paid twice.",
          "- **Paid before the board approved it:** " + ("; ".join(f"{b['payee']} {money(float(b['amount']))}, paid {settled(b)[0]}, approved {b['approved_on']}" for b in early) or "none") + ".",
          f"- **No matching payment yet:** " + ("; ".join(f"{b['payee']} {money(float(b['amount']))}, approved {b['approved_on']}" for b in unpaid) or "none") + f". The latest bill list on file is {last}.",
          "- **Zoning** approved only a $150 secretary's fee at each meeting.",
          f"- **Disputed review charges.** PB Nutclif Master, LLC, the Roche applicant, was paid {money(total('PB Nutclif Master, LLC'))} on June 17, 2025 to settle two appeals over consultants' invoices charged to its escrow accounts (RES 144-25, {src('escrow')}).", "",
          "## 4. Recommendations sent to the Commissioners", ""]
    o += table(["#", "Topic", "Sent or voted", "What the board asked", "Result", "Detail", "Source"],
               [[r["no"], r["topic"], r["sent_or_voted"], r["what_it_asked"], f"**{r['outcome']}**" + (f" ({r['boc_measure']})" if r["boc_measure"] else ""), r["detail"], cite(r) + ("; " + cite(r, "boc_") if r["boc_source_file"] else "")] for r in refs])
    o += [f"- On November 18, 2026 the board's attorney said that, apart from e-mails sending the items over, \"they have no communications\" from the Commissioners on their status ({src('noreply')}). A tracking sheet was drafted on December 2.",
          "- N.J.S.A. 40:55D-26 lets the Commissioners reject a recommendation by a majority of the full board, with reasons in the minutes. No Commissioners' minutes are posted for April 7 or August 18, 2026, so items 2 and 10 can't be checked.",
          "- No referral sent straight from the Zoning Board was found; its ideas went through the yearly Joint Meeting.", "",
          "## 5. Database cross-check", "",
          "The database has no tables named `vendors`, `resolutions` or `redevelopment`. I used `payments`, `agenda_items` and `votes`, and `property_deals` with `business_entities`. `vote_exceptions` exists.", ""]
    hits = [n for n in names if paid[n["name"]] or n["also_in_database"]]
    o += table(["Name", "Side", "Township payments 2025–2026", "Elsewhere in the database"],
               [[n["name"], n["kind"], f"{money(total(n['name']))} in {len(paid[n['name']])}" if paid[n["name"]] else "none found", n["also_in_database"]] for n in hits])
    o += ["**No match in payments or awards:** " + ", ".join(n["name"] for n in names if n not in hits) + ".", "",
          "- **`vote_exceptions`.** No recusal is tied to an applicant here except Commissioner Tucci's on 777 Nutley, LLC. The other hits are blank vote tables (RES 265-25, RES 54-26, ORD 3608, ORD 3622) and Mayor Kelly voting by Zoom on RES 304-25.",
          "- **School board.** None of the applicants' professionals is a payee on its 2025–2026 bill lists. Nutley Shop-Rite, Inc., related to applicant Vintom, LLC, is a school vendor (`05_shared_vendors.md`).",
          "- **Kept apart.** The Township pays STONEFIELD INVEST. FUND IV, LLC. Nothing links it to Stonefield Engineering & Design, so it isn't matched.", "",
          "## 6. Flags", "",
          "### (a) Expired seats", "", "See section 1. Nothing here is confirmed as an unlawful holdover; the appointment letters would settle it.", "",
          "### (b) Private applicants' firms with public contracts", ""]
    o += table(["Who", "Private side", "Public side", "Source"], [
        ["Joseph Haines, Dassa Haines Architectural Group", f"{len(haines)} applications: {addresses(haines)}", f"{money(total('Dassa Haines Architectural Group'))} in {len(paid['Dassa Haines Architectural Group'])} Township payments; awards RES 323-24 to RES 245-26 (fire stations, health department, field house)", src("haines")],
        ["Bowman Consulting Group", "Engineer, planner and traffic engineer for the Franklin Avenue developer, October 15 to November 12, 2025", f"RES 304-25, November 5, 2025: survey for the Kingsland Street redevelopment, paid {money(total('Bowman Consulting Group'))}", src("bowman")],
        ["Salvatore Corvino", f"{len(corvino)} applications: {addresses(corvino)}", "Seat on the Historic Preservation Committee. No Township payment found, so this is a dual role and not a contract", src("corvino")],
        ["Richard Procanik", "Engineer for the Roche applicant, 2025, with Colliers", "Board's reviewer, November 2026, with Pennoni, on a different application", src("procanik")],
        ["Diana Powell McGovern, Zoning Board attorney", "Gaccione Pomaco, which McGovern lists as an income source, last found for a Zoning applicant in 2023", f"The firm was paid {money(total('Gaccione Pomaco, PC'))} in 2025–2026, with awards to defend the Zoning Board", "`02_red_flag_ledger.md` V3"]])
    o += ["No lawyer who appeared for an applicant in 2025–2026 meets the test in the request (a paid Township or school-board contract at the same time). Haines and Bowman do, as an architect and an engineering firm.", "",
          "### (c) Shared surnames and addresses", "",
          "Every line is `[LEAD-UNVERIFIED]`. A shared surname doesn't show that people are related.", "",
          f"- `[LEAD-UNVERIFIED]` **Graziano.** Architect Vincent C. Graziano drew plans for 16 Whitford Avenue; Frank Graziano chairs the Zoning Board. No recusal is recorded ({src('vgraziano')}).",
          "- `[LEAD-UNVERIFIED]` **Tolve.** Daniel and Gregory Tolve both sit on the Zoning Board.",
          "- `[LEAD-UNVERIFIED]` **Cafone.** John Cafone sits on the Zoning Board; Paul Cafone is Fire Chief.",
          "- `[LEAD-UNVERIFIED]` **Kozyra.** Barry Kozyra is Planning Board attorney; Cheryl Kozyra is on the Shade Tree Committee.",
          "- `[LEAD-UNVERIFIED]` **310 Kingsland Street.** Shared by PB Nutclif Master, LLC and Prism Capital Partners, LLC, whose principal, Eugene Diaz, testified for the applicant.",
          "- `[LEAD-UNVERIFIED]` **P.O. Box 295, Florham Park.** Shared by 777 Nutley, LLC and Diamond Springs Real Estate Investments, LLC, an earlier owner of 35 Evergreen Avenue.", "",
          "## 7. Limits", "",
          "- **Missing minutes.** Zoning minutes aren't posted for February, June, September and October 2025, or April, June and December 2026. Agendas, later resolution lists and notices of action fill part of the gap. Historic Preservation minutes stop at August 2026.",
          "- **\"None found\"** means not in the posted files searched. It doesn't show that something doesn't exist.",
          "- **Scan quality.** Many 2025–2026 minutes are poor scans. Quotations keep the scanning errors, and a few names are marked as unclear.",
          "- **Records to request:** 2026 appointment letters for the Rent Leveling Board and its attorney; yearly Class III appointments; the resolution designating 300 Kingsland Street; the Commissioners' minutes for April 7 and August 18, 2026; the Planning Board's tracking sheet.", ""]
    OUT.write_text("\n".join(o))
    print(f"{OUT.relative_to(ROOT)}: {len(apps)} applications, {len(pros)} professionals, {len(cons)} consultant lines, {len(bills)} invoices, {len(refs)} referrals, {len(ros)} roster rows; {dict(done)}")


if __name__ == "__main__":
    main()
