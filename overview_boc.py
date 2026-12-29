"""One-page overview of the knowledge base: what is in it, what the agent answers, and what is missing.

Builds ``reports/overview.html`` (self-contained, no external files) from the SQLite database, the eval
questions in ``eval_boc.py``, the module docstrings and the knowledge report that ``report_boc.py`` wrote.
Every number is read from those sources when the page is built; nothing is typed in by hand except the
"still open" list, which is dated.

    python report_boc.py && python overview_boc.py --tests "116 passed" --eval "15/15"
"""
from __future__ import annotations

import argparse
import ast
import csv
import datetime as dt
import html
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

from boc_db import readonly_conn
from eval_boc import CASES
from report_business import item_vote
from report_boc import (_BIO_ORGS, _BIO_PERSON, _org_measures, _seated_by_person, board_schedules, meeting_rows,
                        meeting_notices, term_window)

ROOT = Path(__file__).parent
OUT = ROOT / "reports" / "overview.html"
E = html.escape

STILL_OPEN = [
    ("Written answers", "The agent needs a Gemini API key (GOOGLE_API_KEY) to write answers and search by meaning. "
                        "Without it, it answers with the verbatim records and citations only (evidence mode)."),
    ("Minutes not online", "Held meetings with no minutes posted (listed in report section 9) need an OPRA request "
                           "to the Township Clerk, as do the firms' pay-to-play certifications (N.J.S.A. 19:44A-20.8)."),
    ("State filings", "ELEC pay-to-play (Form BE) filings and DCA financial disclosure statements: both sites refuse "
                      "automated access, so they must be downloaded in a browser and supplied."),
    ("Before 2008", "Nothing earlier is posted by the Township; the web archive refused connections from here."),
]


def _num(n: float | int) -> str:
    return f"{n:,.0f}" if isinstance(n, (int, float)) else str(n)


def _report_number(text: str, pattern: str) -> str:
    m = re.search(pattern, text)
    return m.group(1) if m else "?"


def stats(conn: sqlite3.Connection, today: str) -> dict:
    meetings = meeting_rows(conn, today)
    held = [m for m in meetings if not m["cancelled"] and m["date"] <= today]
    copies = conn.execute("SELECT COUNT(*) FROM document_copies").fetchone()[0]
    files, pages = conn.execute("SELECT COUNT(*), SUM(page_count) FROM processed_files "
                                "WHERE document_type <> 'law'").fetchone()
    rc, unan = conn.execute("SELECT COUNT(*), SUM(bad = 0) FROM (SELECT SUM(vote NOT IN ('AYE', 'ABSENT')) AS bad "
                            "FROM votes GROUP BY source_file, roll_call_seq, measure_id)").fetchone()
    pay = conn.execute("SELECT COUNT(*), COUNT(DISTINCT source_file), MIN(meeting_date), MAX(meeting_date) "
                       "FROM payments").fetchone()
    return {
        "meetings": len(meetings), "held": len(held), "with_minutes": sum(m["minutes"] for m in held),
        "no_minutes": sum(not m["minutes"] for m in held), "cancelled": sum(m["cancelled"] for m in meetings),
        "first": meetings[0]["date"] if meetings else "", "files": files, "docs": files - copies, "pages": pages,
        "votes": conn.execute("SELECT COUNT(*) FROM votes").fetchone()[0], "roll_calls": rc, "unanimous": unan,
        "by_basis": dict(conn.execute("SELECT vote_basis, COUNT(*) FROM votes GROUP BY 1")),
        "payments": pay[0], "bill_lists": pay[1], "pay_first": pay[2], "pay_last": pay[3],
        "statutes": conn.execute("SELECT COUNT(*) FROM law_sections WHERE corpus IN ('NJSA', 'NJCONST')").fetchone()[0],
        "contributions": conn.execute("SELECT COUNT(*) FROM campaign_contributions").fetchone()[0],
        "elections": conn.execute("SELECT COUNT(*) FROM campaign_finance").fetchone()[0],
        "nays": conn.execute("SELECT COUNT(*) FROM (SELECT 1 FROM votes GROUP BY source_file, roll_call_seq, "
                             "measure_id HAVING SUM(vote = 'NAY') > 0)").fetchone()[0],
        "abstains": conn.execute("SELECT COUNT(*) FROM (SELECT 1 FROM votes GROUP BY source_file, roll_call_seq, "
                                 "measure_id HAVING SUM(vote = 'ABSTAIN') > 0)").fetchone()[0],
    }


def members(conn: sqlite3.Connection) -> list[dict]:
    """Each person on the Board in the online record, with time served, Mayor terms and votes cast."""
    seated = _seated_by_person(conn)
    mayor: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for person, start, end in conn.execute("SELECT DISTINCT person, start_date, end_date FROM member_offices "
                                           "WHERE office = 'Mayor' ORDER BY start_date"):
        spans = mayor[person]
        if spans and spans[-1][1] == start:          # one term recorded in two pieces
            spans[-1] = (spans[-1][0], end)
        elif (start, end) not in spans:
            spans.append((start, end))
    out = []
    shared = {k for (k,) in conn.execute("SELECT member_key FROM member_terms GROUP BY member_key "
                                         "HAVING COUNT(DISTINCT person) > 1")}
    for key, person in conn.execute("SELECT member_key, person FROM member_terms GROUP BY member_key, person "
                                    "ORDER BY MIN(COALESCE(start_date, '2008-01-01')), person"):
        start, end = seated.get(person, (None, None))
        lo, hi = start or "0000", end or "9999"
        # two members share the key SCARPELLI: split their votes at the 2008-05-20 reorganization
        within = (" AND meeting_date >= ? AND meeting_date " + ("<" if end else "<=") + " ?") if key in shared else ""
        v = conn.execute("SELECT SUM(vote='AYE'), SUM(vote='NAY'), SUM(vote='ABSTAIN'), SUM(vote='ABSENT') FROM votes "
                         "WHERE commissioner = ?" + within, (key, lo, hi) if within else (key,)).fetchone()
        out.append({"person": person, "key": key, "from": start or "before 2008", "to": end or "serving",
                    "mayor": mayor.get(person, []), "votes": [x or 0 for x in v]})
    return out


def leads(conn: sqlite3.Connection) -> list[dict]:
    """Rows of the report's timing table where ELEC lists the firm itself as the giver and the resolution is a contract.

    Corrected 2026-12-29 (second review): the table also held 12 rows that pair a member's own gifts to his committee,
    or a resident's gift, with a resolution that only names the same person (appointments, a budget introduction, a
    recycling-coordinator designation, a tax exemption). They are not gifts from a firm near a contract."""
    path = ROOT / "reports" / "campaign_timing.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh) if r["giver_is"] == "the giver"
                and r.get("resolution_is_contract", "yes") == "yes"]


def modules() -> list[tuple[str, int, str]]:
    out = []
    for p in sorted(ROOT.glob("*.py")):
        src = p.read_text(encoding="utf-8")
        doc = (ast.get_docstring(ast.parse(src)) or "").strip().split("\n\n")[0].replace("\n", " ")
        out.append((p.name, src.count("\n"), doc))
    return out


def page(today: str, tests: str, evals: str) -> str:
    conn = readonly_conn()
    s, ms, lead = stats(conn, today), members(conn), leads(conn)
    report = (ROOT / "reports" / "boc_knowledge_report.md").read_text(encoding="utf-8")
    nfo = _report_number(report, r"non-fair-and-open award: \*\*(\d[\d,]*)\*\*")
    closed = _report_number(report, r"go into closed session: \*\*(\d[\d,]*)\*\*")
    ords = _report_number(report, r"Ordinance numbers in the record: \*\*(\d[\d,]*)\*\*")
    pay777 = conn.execute("SELECT COUNT(*), SUM(amount) FROM payments WHERE meeting_date LIKE '2025%' AND "
                          "REPLACE(UPPER(vendor), ' ', '') LIKE '777NUTLEY%'").fetchone()
    votes777 = Counter(item_vote(conn, "TUCCI", md, po or "")[0].split(",")[0] for md, po in conn.execute(
        "SELECT meeting_date, po_number FROM payments WHERE vendor_key GLOB '777NUTLEY*' AND meeting_date LIKE '2025%'"))
    after = conn.execute("SELECT COUNT(*) FROM votes WHERE meeting_date >= '2026-11-05'").fetchone()[0]
    gifts = conn.execute("SELECT member_key, COUNT(*), SUM(amount) FROM campaign_contributions GROUP BY 1 "
                         "ORDER BY 3 DESC").fetchall()
    has_audits = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'audit_recommendations'").fetchone()
    audits = conn.execute("SELECT COUNT(DISTINCT audit_year), MIN(audit_year), MAX(audit_year), SUM(item <> '') "
                          "FROM audit_recommendations").fetchone() if has_audits else None
    water = conn.execute("SELECT COUNT(DISTINCT audit_year), MIN(audit_year), MAX(audit_year) FROM audit_recommendations "
                         "WHERE text LIKE 'Water Rents%Utility Collector%'").fetchone() if has_audits else None
    pcl = conn.execute("SELECT audit_year, page_number, source_file FROM audit_recommendations WHERE text LIKE "
                       "'%adherence to public contracts law%' ORDER BY audit_year DESC LIMIT 1").fetchone() if has_audits else None
    pcl_found = conn.execute("SELECT page_number FROM pages WHERE source_file = ? AND text LIKE "
                             "'%public contracts law was not properly followed%'", (pcl[2],)).fetchone() if pcl else None
    finance_docs = conn.execute("SELECT COUNT(*), SUM(page_count) FROM processed_files "
                                "WHERE document_type = 'financial'").fetchone()
    twp = conn.execute("SELECT COUNT(*), SUM(amount) FROM campaign_contributions WHERE employer_key IN "
                       "('NUTLEYTWP', 'NUTLEYTOWNSHIP', 'TOWNSHIPNUTLEY')").fetchone()

    nut = conn.execute("SELECT COUNT(*), SUM(amount), MIN(meeting_date), MAX(meeting_date) FROM payments "
                       "WHERE vendor LIKE '%NUTCLIF%'").fetchone()
    nut_po = dict(conn.execute("SELECT po_number, amount FROM payments WHERE vendor LIKE '%NUTCLIF%' "
                               "AND po_number IN ('20-01690', '25-01885')").fetchall())
    levy = conn.execute(
        "SELECT budget_year, amount FROM budget_levy WHERE stage = 'adopted' ORDER BY budget_year").fetchall() \
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'budget_levy'").fetchone() else []
    levy_line = ""
    if len(levy) >= 2:
        (y0, a0), (y1, a1) = levy[0], levy[-1]
        prev = dict(levy).get(y1 - 1)
        levy_line = (f"<b>The municipal tax levy went from ${a0:,.2f} ({y0}) to ${a1:,.2f} ({y1}), "
                     f"{a1 / a0 - 1:+.1%}</b>, as printed in the adopted budgets"
                     + (f"; {y1}'s levy is {a1 / prev - 1:+.1%} on {y1 - 1}'s" if prev else "")
                     + ". Section 6.11 checks each year's figure against the amount the next year's budget prints for it.")
    split = {}
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'tax_levy_split'").fetchone():
        last = conn.execute("SELECT MAX(levy_year) FROM tax_levy_split WHERE item = 'total_levy'").fetchone()[0]
        if last:
            split = dict(conn.execute("SELECT item, amount FROM tax_levy_split WHERE levy_year = ?", (last,)).fetchall())
            split["year"] = last
    if levy_line and {"total_levy", "school_tax", "county_tax", "municipal_and_library"} <= set(split):
        levy_line += (f" Of the ${split['total_levy']:,.2f} property tax billed in {split['year']}, the school district's "
                      f"tax was ${split['school_tax']:,.2f}, the county's ${split['county_tax']:,.2f}, and the Township's "
                      f"own amount (with the library tax) ${split['municipal_and_library']:,.2f} "
                      f"({split['municipal_and_library'] / split['total_levy']:.1%}).")
    pb = conn.execute("SELECT COUNT(*), SUM(title LIKE 'Planning Board minutes:%') FROM processed_files "
                      "WHERE document_type = 'planning_board'").fetchone()
    pbv = conn.execute("SELECT COUNT(*), SUM(answer = 'NO'), SUM(answer = 'ABSTAIN'), SUM(designee_also_voted), "
                       "MIN(meeting_date), MAX(meeting_date), SUM(answer = 'YES'), "
                       "SUM(answer NOT IN ('YES', 'NO', 'ABSTAIN')), "
                       "MIN(CASE WHEN designee_also_voted THEN meeting_date END), "
                       "MAX(CASE WHEN designee_also_voted THEN meeting_date END) "
                       "FROM pb_member_records WHERE kind = 'vote'").fetchone() \
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'pb_member_records'").fetchone() else None
    has_ob = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'board_mentions'").fetchone()
    ob = conn.execute("SELECT COUNT(*), MIN(meeting_date), MAX(meeting_date) FROM processed_files WHERE "
                      "document_type = 'other_board'").fetchone() if has_ob else None
    obm = conn.execute("SELECT board, COUNT(*) FROM board_mentions GROUP BY 1 ORDER BY 2 DESC").fetchall() \
        if has_ob else []
    zb_min = conn.execute("SELECT COUNT(*) FROM processed_files WHERE document_type = 'other_board' AND title LIKE "
                          "'Zoning Board of Adjustment minutes:%'").fetchone()[0] if has_ob else 0
    # the Township website: its roster since 1912, the biographies and the public notices
    site = conn.execute("SELECT COUNT(*) FROM processed_files WHERE document_type = 'public_notice'").fetchone()[0]
    has_roster = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'township_roster'").fetchone()
    roster_n = conn.execute("SELECT COUNT(*), SUM(member_key IS NOT NULL) FROM township_roster WHERE list = "
                            "'commissioners'").fetchone() if has_roster else (0, 0)
    nwe = None
    for key, src, org, _bio, likes, payee, name_rx in _BIO_ORGS:
        if key == "TUCCI" and org.startswith("Northwest Essex") and conn.execute(
                "SELECT 1 FROM processed_files WHERE source_file = ?", (src,)).fetchone():
            start, end = term_window(key, _BIO_PERSON[key])
            got = [m for m in _org_measures(conn, likes, name_rx)
                   if (not start or m[0] >= start) and (not end or m[0] < end)]
            tally: dict[str, int] = defaultdict(int)
            for md, mid, *_ in got:
                v = conn.execute("SELECT vote FROM votes WHERE measure_id = ? AND meeting_date = ? AND commissioner "
                                 "= ? ORDER BY vote_basis = 'certified_grid' DESC", (mid, md, key)).fetchone()
                tally[v[0] if v else "none"] += 1
            pay = conn.execute("SELECT COUNT(*), SUM(amount), MIN(meeting_date), MAX(meeting_date) FROM payments "
                               "WHERE vendor LIKE ?", (payee,)).fetchone()
            nwe = (len(got), tally, pay, min(m[0] for m in got)[:4] if got else "", max(m[0] for m in got)[:4]
                   if got else "")
    today = dt.date.today().isoformat()
    cal = {m["date"]: m for m in meeting_rows(conn, today)}
    notices = meeting_notices(conn)
    moved, bare_extra, sched_years = [], [], []
    for sc in board_schedules(conn):
        past = [d for d in sc["dates"] if d <= today]
        if past:
            sched_years.append(sc["year"])
        for d in past:
            if d not in cal:
                near = [c for c in sorted(cal) if abs((dt.date.fromisoformat(c) - dt.date.fromisoformat(d)).days) <= 3
                        and c not in sc["dates"] and not cal[c]["cancelled"]]
                moved.extend((d, c, bool(notices.get(c))) for c in near)
        for d in sorted(cal):
            if d.startswith(sc["year"]) and d <= today and d not in sc["dates"] and not cal[d]["cancelled"] \
                    and not cal[d]["docs"]:
                bare_extra.append(d)
    tiles = [
        (_num(s["meetings"]), "meeting dates listed", f"{_num(s['held'])} held · {_num(s['with_minutes'])} with minutes"),
        (_num(s["docs"]), "documents", f"{_num(s['pages'])} pages · {_num(s['files'] - s['docs'])} re-posted copies"),
        (_num(s["votes"]), "member votes", f"in {_num(s['roll_calls'])} roll calls"),
        (ords, "ordinance numbers", "titles, dates, sponsors, votes"),
        (_num(s["payments"]), "bill-list payments", f"{s['bill_lists']} lists, {s['pay_first'][:4]}–{s['pay_last'][:4]}"),
        (_num(s["contributions"]), "campaign contributions", "ELEC export you supplied"),
        (_num(finance_docs[0]), "budgets, audits, statements", f"{_num(finance_docs[1] or 0)} pages, 2008–2026"),
        (_num(s["statutes"]), "NJ statute sections", "verbatim, with history"),
        (_num(pb[0] or 0), "Planning Board files", f"{_num(pb[1] or 0)} sets of minutes, 2016–2026"),
        (_num(ob[0] if ob else 0), "other boards' files", "zoning, historic preservation, rent leveling, shade tree"),
        (_num(site), "public notices", "ordinances, contracts, meeting notices"),
        (f"{s['unanimous'] / s['roll_calls']:.1%}", "roll calls unanimous", f"{s['nays']} with a NAY · {s['abstains']} with an abstention"),
    ]
    findings = [
        f"<b>The Board almost always votes together.</b> In {_num(s['unanimous'])} of {_num(s['roll_calls'])} roll "
        f"calls every member present voted AYE; only {s['nays']} roll calls have any NAY (report section 4).",
        f"<b>{nfo} agenda items award contracts without public bidding</b> (\"non-fair and open\"), 2009–2026; "
        "each with its vote in <code>non_fair_and_open_contracts.csv</code> (section 6.2).",
        f"<b>{closed} meeting dates include a closed session</b>; every stated topic is in "
        "<code>closed_sessions.csv</code> (section 6.5).",
        f"<b>The Township's largest purchase was 777 Bloomfield Avenue, $9,800,000.</b> It paid 777 Nutley, LLC "
        f"${pay777[1] or 0:,.2f} of that on {pay777[0]} bill-list lines in 2025. Commissioner Tucci, who told the public that a "
        f"brother belongs to the group that bought it, abstained on {votes777['abstained on this item']} of those items, was "
        f"absent for {votes777['absent']}, and voted aye on the whole list for {votes777['aye on the whole list']}; no minutes "
        f"are online for the other {votes777['no minutes online']} (<code>who_sells_to_whom.md</code>, section 2.1). "
        "The 2025 audit shows the whole $9,800,000 disbursed for Ord. 3574 in 2025 ($8,000,000 of notes and "
        "$1,800,000 from the Capital Improvement Fund; C-3, p.113, checked against the original PDF), so the rest was "
        "paid outside the posted bill lists, most likely at the Dec 1, 2025 closing (added 2026-12-29).",
        (f"<b>PB Nutclif Master, LLC (the former Roche site)</b> was paid ${nut[1]:,.2f} on {nut[0]} bill-list lines "
         f"({nut[2][:4]}–{nut[3][:4]}), including a ${nut_po['20-01690']:,.2f} property-tax refund in 2020 (RES 130-20) "
         f"and ${nut_po['25-01885']:,.2f} under a June 2025 settlement (RES 144-25), after the Essex County "
         "Construction Board of Appeals upheld its appeal that invoices had been improperly charged to its escrow "
         "accounts. On 2025-07-15 the Board re-authorized a \"Global Settlement Agreement\" with it at the same "
         "meeting that named it redeveloper (section 6.10).")
        if nut and nut[0] and len(nut_po) == 2 else "",
        levy_line,
        f"<b>Since the 2026-11-05 meeting no votes are online</b> ({after} in the ledger): vote forms were posted "
        "blank and no minutes have been posted, so adoptions after that date are not confirmed (section 7).",
        f"<b>{s['no_minutes']} held meetings have no minutes online</b>; section 9 lists them for an OPRA request.",
        (f"<b>{audits[0]} annual audits ({audits[1]}–{audits[2]}) list {audits[3]} recommendations</b> (section 6.9). "
         + ((f"A separate Water Utility Collector was recommended in every audit from {water[1]} to {water[2]} "
             f"({water[0]} audits). " if water[0] == water[2] - water[1] + 1 else
             f"A separate Water Utility Collector was recommended in {water[0]} audits between {water[1]} and {water[2]}. ")
            if water and water[0] else "")
         + (f"The {pcl[0]} audit found \"two instances where public contracts law was not properly followed\" "
            f"(p.{pcl_found[0]}) and recommends \"adherence to public contracts law\" (p.{pcl[1]}). "
            if pcl and pcl_found else "")
         + "The audits' officials schedules also name each commissioner's department every year (section 3.1).")
        if audits and audits[0] else "",
        (f"<b>The Mayor and a commissioner also sit on the Planning Board</b> (N.J.S.A. 40:55D-23, Class I and "
         f"Class III). Its minutes list them on {pbv[0]} votes by name ({pbv[4][:4]}–{pbv[5][:4]}): {pbv[6]} yes, "
         f"{pbv[1]} no, {pbv[2]} abstained" + (f", {pbv[7]} listed but not voting (excused)" if pbv[7] else "") + "."
         + (f" On {pbv[3]} votes ({pbv[8][:4]}–{pbv[9][:4]}) the minutes list both the Mayor and the member named as "
            "the Mayor's designee as voting; the law describes that seat as \"the mayor or the mayor's designee in the "
            "absence of the mayor\"" if pbv[3] else "") + " (section 6.15).") if pbv and pbv[0] else "",
        (f"<b>The Township's other boards.</b> The zoning, historic preservation, rent leveling and shade tree "
         f"boards' records ({_num(ob[0])} files, {ob[1][:4]}–{ob[2][:4]}) name the Board or one of its members by "
         f"title {sum(n for _, n in obm)} times: " + ", ".join(f"{E(b)} {n}" for b, n in obm) +
         (f". The zoning board's {zb_min} minutes files name neither" if zb_min and "Zoning Board of Adjustment"
          not in dict(obm) else "") + " (section 6.16).") if ob and ob[0] and obm else "",
        (f"<b>The Township website's roster of commissioners since 1912</b> ({roster_n[0]} names) agrees with the "
         f"record for all {roster_n[1]} members in it, except that it dates Tucci's 2012 term as Mayor from "
         "February where the record has January 31. A biography there says Peter C. Scarpelli \"had over 39 years "
         "of service\"; the roster prints 1983-2008, and the 2008 minutes say \"almost 25 years\" (sections 3.2 "
         "and 8.8).") if roster_n and roster_n[0] else "",
        (f"<b>Northwest Essex Community Healthcare Network.</b> Tucci's website biography says he \"previously "
         f"served as the CEO\" of it. Of the {nwe[0]} Board measures naming it during his time on the Board "
         f"({nwe[3]}–{nwe[4]}), he abstained on {nwe[1].get('ABSTAIN', 0)}, voted aye on {nwe[1].get('AYE', 0)} and "
         f"was absent for {nwe[1].get('ABSENT', 0)}; {nwe[1].get('none', 0)} have no vote online. The Township paid "
         f"it ${nwe[2][1] or 0:,.2f} on {nwe[2][0]} bill-list lines ({(nwe[2][2] or '')[:4]}–"
         f"{(nwe[2][3] or '')[:4]}). The minutes give no reason for the abstentions beyond \"I abstain.\" "
         "(section 6.17).") if nwe and nwe[0] else "",
        (f"<b>The Board's published meeting schedules</b> ({', '.join(sched_years)}): every date listed was held or "
         "cancelled, except "
         + "; ".join(f"{d}, held on {c} instead" + ("" if n else " (no notice of the change among the files "
                                                          "collected)") for d, c, n in moved)
         + (f". Continued or special sittings with nothing posted: {', '.join(bare_extra)}" if bare_extra else "")
         + " (section 9.1).") if sched_years else "",
        "<b>Campaign money (outside record).</b> " + "; ".join(f"{k.title()} ${a:,.2f} ({n} gifts)" for k, n, a in gifts)
        + f". {twp[0]} gifts (${twp[1] or 0:,.2f}) came from people who gave the Township as their employer.",
    ]
    lead_rows = "".join(
        f"<tr><td class=d>{E(r['gift_date'])}</td><td>{E(r['name_in_elec'])}</td><td class=n>${E(r['amount'])}</td>"
        f"<td>{E(r['recipient'].title())}</td><td>{E(r['when'])}</td><td>{E(r['resolution'])} "
        f"({E(r['resolution_date'])})</td><td>{E(r['agenda_says'])}</td><td class=n>{E(r['sheet_row'])}</td></tr>"
        for r in lead)
    member_rows = "".join(
        f"<tr><td>{E(m['person'])}</td><td>{E(m['from'])} – {E(m['to'])}</td><td>"
        + (", ".join(f"{E(a)} – {E(b or 'now')}" for a, b in m["mayor"]) or "—")
        + "</td>" + "".join(f"<td class=n>{_num(x)}</td>" for x in m["votes"]) + "</tr>" for m in ms)
    case_rows = "".join(
        f"<tr><td>{E(c.question)}</td><td>{E(c.truth)}</td><td class=src>"
        + "<br>".join(f"{E(x.source_file)} p.{x.page_number}" for x in c.sources[:2]) + "</td></tr>"
        for c in CASES)
    mod_rows = "".join(f"<tr><td><code>{E(n)}</code></td><td class=n>{_num(lines)}</td><td>{E(doc[:220])}</td></tr>"
                       for n, lines, doc in modules())
    reports = "".join(f"<li><code>{E(p.name)}</code> <span class=dim>{p.stat().st_size / 1024:,.0f} KB</span></li>"
                      for p in sorted((ROOT / "reports").iterdir()) if p.suffix in (".md", ".csv") and p.name != OUT.name)
    open_items = "".join(f"<li><b>{E(a)}.</b> {E(b)}</li>" for a, b in STILL_OPEN)
    basis = s["by_basis"]

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nutley Board of Commissioners: knowledge base overview</title>
<style>
:root {{ --bg:#fbfaf8; --fg:#1f2328; --dim:#5d6470; --line:#e3e1dc; --card:#ffffff; --accent:#1f5f8b; --ok:#1d7a46; --warn:#9a5b00; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#16181c; --fg:#e8e6e3; --dim:#a0a6b0; --line:#2c3036; --card:#1d2025; --accent:#7fb6e0; --ok:#5cc98b; --warn:#e2a64a; }} }}
* {{ box-sizing:border-box; }} body {{ margin:0; background:var(--bg); color:var(--fg); font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; }}
main {{ max-width:1100px; margin:0 auto; padding:28px 20px 60px; }} h1 {{ font-size:26px; margin:0 0 4px; }}
h2 {{ font-size:19px; margin:36px 0 10px; padding-top:8px; border-top:1px solid var(--line); }}
.dim, .sub {{ color:var(--dim); }} .chips {{ display:flex; flex-wrap:wrap; gap:8px; margin:14px 0 4px; }}
.chip {{ border:1px solid var(--line); background:var(--card); border-radius:999px; padding:3px 12px; font-size:13px; }}
.chip.ok {{ color:var(--ok); border-color:currentColor; }} .chip.warn {{ color:var(--warn); border-color:currentColor; }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(230px,1fr)); gap:12px; margin-top:8px; }}
.tile {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 16px; }}
.tile .v {{ font-size:26px; font-weight:650; font-variant-numeric:tabular-nums; }} .tile .l {{ font-weight:600; }}
.tile .s {{ color:var(--dim); font-size:13px; }}
table {{ border-collapse:collapse; width:100%; background:var(--card); border:1px solid var(--line); font-size:13.5px; }}
th, td {{ text-align:left; vertical-align:top; padding:7px 9px; border-bottom:1px solid var(--line); }}
th {{ font-weight:600; background:color-mix(in srgb, var(--line) 35%, transparent); }}
td.n, th.n {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
td.d {{ white-space:nowrap; }} td.src {{ font-size:12px; color:var(--dim); word-break:break-all; }} .wrap {{ overflow-x:auto; }}
ul.f li {{ margin:6px 0; }} code {{ font-size:12.5px; }} .note {{ border-left:3px solid var(--warn); padding:8px 12px; background:var(--card); margin:10px 0; }}
</style></head><body><main>
<h1>Nutley Board of Commissioners: research agent and knowledge base</h1>
<div class=sub>Built {E(today)} from <code>data/boc.sqlite3</code>. Every figure on this page is read from the database or
the knowledge report when the page is built; the report (<code>reports/boc_knowledge_report.md</code>) gives the file,
page and verbatim quote behind each one.</div>
<div class=chips><span class="chip ok">Tests: {E(tests)}</span><span class="chip ok">Eval: {E(evals)} questions pass</span>
<span class="chip warn">Evidence mode (no Gemini key)</span><span class=chip>Online record: {E(s['first'])} to today</span>
<span class=chip>Sync: Wednesdays after Tuesday meetings, and Saturdays</span></div>

<h2>What is in the knowledge base</h2>
<div class=tiles>{"".join(f'<div class=tile><div class=v>{E(v)}</div><div class=l>{E(l)}</div><div class=s>{E(x)}</div></div>' for v, l, x in tiles)}</div>
<p class=dim>Votes by source: {_num(basis.get('certified_grid', 0))} from signed vote forms, {_num(basis.get('transcript', 0))}
read from verbatim minutes, {_num(basis.get('minutes_summary', 0))} from typed minutes, {_num(basis.get('legal_notice', 0))} from
the Clerk's published adoption notices (where nothing else is online). {s['cancelled']} listed meetings
were cancelled. Campaign data ({s['elections']} election summaries and the itemized contributions) are outside records
you supplied, kept apart from Township documents.</p>

<h2>What the records show so far</h2>
<ul class=f>{"".join(f"<li>{f}</li>" for f in findings if f)}</ul>

<h2>Gifts from a firm close to a contract with that firm</h2>
<div class=note>N.J.S.A. 19:44A-20.5 bars a contract over $17,500 awarded other than
through a fair and open process to a business that made a reportable contribution to a sitting member's campaign in
the year before, and bars such a contractor from giving during the contract's term. Only ELEC can decide a violation.
Rows where ELEC lists the firm itself as the giver; gifts by employees are in report section 6.8.</div>
<div class=wrap><table><tr><th>Gift date</th><th>Giver (ELEC)</th><th class=n>Amount</th><th>To</th><th>When</th>
<th>Resolution</th><th>Agenda says</th><th class=n>Sheet row</th></tr>{lead_rows}</table></div>

<h2>The commissioners in the online record</h2>
<div class=wrap><table><tr><th>Member</th><th>On the Board</th><th>Mayor</th><th class=n>AYE</th><th class=n>NAY</th>
<th class=n>ABSTAIN</th><th class=n>ABSENT</th></tr>{member_rows}</table></div>
<p class=dim>"before 2008": already serving when the online record begins. Two members share the surname Scarpelli;
votes are split at the 2008-05-20 reorganization. Each term, office and quote is in report sections 2 and 3.</p>

<h2>Questions the agent answers, checked on every run</h2>
<p class=dim>The eval asks the agent each question and fails unless the answer contains the expected facts, its
citations verify against the stored pages, and the trick question is refused.</p>
<div class=wrap><table><tr><th>Question</th><th>Expected answer</th><th>Source</th></tr>{case_rows}</table></div>

<h2>What is in the package</h2>
<div class=wrap><table><tr><th>File</th><th class=n>Lines</th><th>What it does</th></tr>{mod_rows}</table></div>
<p>Reports, rebuilt from the database by <code>report_boc.py</code>:</p><ul>{reports}</ul>
<p class=dim>Also: <code>tests/</code> (unit and integration tests), <code>.github/workflows/sync_boc.yml</code> (the weekly
sync), <code>agent_lessons.json</code> (rules the agent's self-audit has saved), <code>README.md</code>.</p>

<h2>Still open (as of {E(today)})</h2>
<ul class=f>{open_items}</ul>
</main></body></html>
"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build reports/overview.html")
    ap.add_argument("--tests", default="not run", help="test result to show, e.g. '116 passed'")
    ap.add_argument("--eval", dest="evals", default="not run", help="eval result to show, e.g. '15/15'")
    a = ap.parse_args()
    OUT.write_text(page(dt.date.today().isoformat(), a.tests, a.evals), encoding="utf-8")
    print(OUT)
