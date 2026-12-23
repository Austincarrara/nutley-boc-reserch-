"""Sections 6.18 to 6.20 of the knowledge report: what happened to the Board's contracts before and after the award.

6.18  change orders (contracts raised or lowered after they were awarded), set beside the State's rules
6.19  the yearly list of change orders over 20 percent that the Township files with its budget
6.20  bidding: contracts with one bidder, rejected bids, and what followed

Every figure comes from the tables ``boc_contracts.py`` builds; every quotation from a stored page or law. The
sections state what the papers say and do not judge it.
"""

from __future__ import annotations

import datetime as dt
import re
import sqlite3
from collections import Counter, defaultdict

from boc_contracts import _FAMILIES
from report_boc import _has, _law_clause, _roll_call, cell, cite, flat, page_quote, table, vote_words, write_csv

OVER = 20.0049          # 'more than 20 percent', clear of the rounding of an exact 20


def usd(v: float | None) -> str:
    return "" if v is None else f"-${-v:,.2f}" if v < 0 else f"${v:,.2f}"


def _rows(conn: sqlite3.Connection, sql: str, args: tuple = ()) -> list[dict]:
    cur = conn.execute(sql, args)
    names = [d[0] for d in cur.description]
    return [dict(zip(names, tuple(r))) for r in cur.fetchall()]


def _number(measure: str) -> tuple[int, int, str]:
    """'RES 74-14' -> (2014, 74, ''), so that resolutions sort in the order they were numbered."""
    m = re.search(r"(\d+)([A-Z]?)-(\d\d)$", measure or "")
    return (2000 + int(m[3]), int(m[1]), m[2]) if m else (0, 0, measure or "")


def orders(conn: sqlite3.Connection) -> list[dict]:
    """The change orders in the order they were approved, without the ones a later resolution replaced."""
    rows = _rows(conn, "SELECT * FROM change_orders WHERE replaced_by IS NULL")
    return sorted(rows, key=lambda r: (r["meeting_date"], _number(r["measure_id"])))


def firm_names(rows: list[dict]) -> dict[str, str]:
    """One name to print for each firm, whatever its papers call it from year to year."""
    printed = {key: name for key, _, name in _FAMILIES}
    seen: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        seen[r["contractor_family"]][r["contractor"]] += 1
    return {k: printed.get(k) or n.most_common(1)[0][0] for k, n in seen.items()}


def _work(r: dict) -> str:
    return cell(r["purpose"], 90)


def _short(measure: str) -> str:
    return (measure or "").removeprefix("RES ")


def _listing(ids: list[str]) -> str:
    return ", ".join(_short(m) for m in sorted(ids, key=_number))


def _fullest_votes(conn: sqlite3.Connection, day: str, measure: str) -> list[dict]:
    """The votes of the fullest roll call on a measure that day."""
    top = conn.execute("SELECT source_file, roll_call_seq FROM votes WHERE meeting_date = ? AND measure_id = ? "
                       "GROUP BY source_file, roll_call_seq ORDER BY COUNT(*) DESC, source_file LIMIT 1", (day, measure)).fetchone()
    if not top:
        return []
    return _rows(conn, "SELECT commissioner, vote, vote_basis, source_file, page_number FROM votes WHERE meeting_date = ? "
                 "AND measure_id = ? AND source_file = ? AND roll_call_seq = ?", (day, measure, top[0], top[1]))


def vote_summary(conn: sqlite3.Connection, measures: list[tuple[str, str]]) -> tuple[int, Counter, list[tuple]]:
    """(measures with a recorded vote, votes by kind, every NAY and ABSTAIN with the words that go with it)."""
    held, kinds, apart = 0, Counter(), []
    for day, mid in measures:
        votes = _fullest_votes(conn, day, mid)
        held += bool(votes)
        for v in votes:
            kinds[v["vote"]] += 1
            if v["vote"] in ("NAY", "ABSTAIN"):
                words = vote_words(conn, v["commissioner"], day, mid, v["source_file"], v["page_number"], v["vote_basis"])
                apart.append((day, mid, v["commissioner"].title(), v["vote"], words, cite(v["source_file"], v["page_number"])))
    return held, kinds, apart


def _law(conn: sqlite3.Connection, citation: str, rx: str) -> str:
    """'"the clause" (citation)', or '' when the law is not on file."""
    words = _law_clause(conn, citation, rx)
    return f"\"{words}\" ({citation})" if words else ""


# ---------------------------------------------------------------- 6.18

def change_orders_section(conn: sqlite3.Connection) -> str:
    if not _has(conn, "change_orders"):
        return ""
    rows = orders(conn)
    if not rows:
        return ""
    names = firm_names(rows)
    every = conn.execute("SELECT COUNT(*) FROM change_orders").fetchone()[0]
    replaced = _rows(conn, "SELECT measure_id, replaced_by FROM change_orders WHERE replaced_by IS NOT NULL")
    up = [r for r in rows if (r["change_amount"] or 0) > 0]
    down = [r for r in rows if (r["change_amount"] or 0) < 0]
    agenda_only = [r for r in rows if r["amount_basis"] == "agenda"]
    no_percent = [r for r in rows if r["percent_of_original"] is None]
    out = ["\n### 6.18 Change orders: contracts whose price changed after the award\n",
           f"A change order changes the work and the price of a contract the Board has already awarded. The Board's papers online "
           f"show **{every}** of them ({rows[0]['meeting_date'][:4]}–{rows[-1]['meeting_date'][:4]}). "
           + (f"{len(replaced)} were replaced by a corrected resolution ("
              + "; ".join(f"{_short(r['measure_id'])} by {_short(r['replaced_by'])}" for r in replaced)
              + ") and are left out below. " if replaced else "")
           + f"Of the other {len(rows)}, {len(up)} raised a contract, by {usd(sum(r['change_amount'] for r in up))} in all, and "
           f"{len(down)} lowered one, by {usd(-sum(r['change_amount'] for r in down))}.\n",
           f"Each amount is read from the resolution's own words, or from the agenda for the {len(agenda_only)} whose resolution is "
           "not online. A percentage counts all of the contract's change orders up to then against its price at award; "
           f"{len(no_percent)} have none, because the award or an earlier order was not found. The full list, with the words behind "
           "each figure, is `reports/change_orders.csv`.\n"]
    out.append("**The State's rule.** " + " ".join(x for x in (
        _law(conn, "N.J.A.C. 5:30-11.3", r"Total number of change orders executed for a particular contract.*?authorized by these rules\."),
        "It exempts emergencies and says it \"shall not apply to professional and consultant contracts\" (N.J.A.C. 5:30-11.6(d))."
        if _law_clause(conn, "N.J.A.C. 5:30-11.6", r"shall not apply to professional and consultant contracts") else "",
        "For any other contract, going over 20 percent takes a written certification from the contractor, a request to the Board, a "
        "resolution, a newspaper notice and a report to the State:",
        _law(conn, "N.J.A.C. 5:30-11.9", r"Such a change shall not be permitted when the factual circumstances.*?for the additional work\."),
        _law(conn, "N.J.A.C. 5:30-11.9", r"Generally such change orders are not justifiable.*?abuse of these rules\.")) if x) + "\n")

    years: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        years[r["meeting_date"][:4]].append(r)
    over = [r for r in rows if (r["percent_of_original"] or 0) > OVER]
    out.append(table(["Year", "Change orders", "Raised by", "Lowered by", "Over 20%: professional services", "Over 20%: other contracts"],
                     [(y, len(rs), usd(sum(r["change_amount"] or 0 for r in rs if (r["change_amount"] or 0) > 0)),
                       usd(-sum(r["change_amount"] or 0 for r in rs if (r["change_amount"] or 0) < 0) or 0.0),
                       sum(r["professional"] for r in rs if r in over), sum(not r["professional"] for r in rs if r in over))
                      for y, rs in sorted(years.items())]))

    other = [r for r in over if not r["professional"]]
    out.append(f"\n**Contracts other than professional services raised more than 20% in all ({len(other)} change orders).** \"Professional\" "
               "is this report's reading of the contract (legal, engineering, planning, appraisal, environmental and other consulting "
               "services). The rule's limit covers the contracts in this table unless an exemption applies; whether one does is not "
               "something these papers settle.\n")
    out.append(table(["Date", "Resolution", "Contract", "Price at award", "After this order", "What the resolution says it was for", "Vote"],
                     [(r["meeting_date"], r["measure_id"], f"{names[r['contractor_family']]}: {_work(r)}", usd(r["original_amount"]),
                       f"{usd(r['new_total'])} (+{r['percent_of_original']:.1f}%)",
                       f"\"{cell(r['reason'], 260)}\" ({cite(r['source_file'], r['page_number'])})" if r["reason"]
                       else ("the resolution is not online" if r["amount_basis"] == "agenda" or r["quote_file_spoken"] else "it does not say")
                       + f" ({cite(r['source_file'], r['page_number'])})",
                       _roll_call(conn, r["meeting_date"], r["measure_id"])) for r in _with_spoken(other)]))

    contracts: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        contracts[(r["contractor_family"], r["award_measure"] or r["measure_id"])].append(r)
    doubled = []
    for (fam, award), rs in contracts.items():
        last = max(rs, key=lambda r: r["percent_of_original"] or -999)
        if (last["percent_of_original"] or 0) >= 99.995:
            doubled.append((last["percent_of_original"], fam, award, rs, last))
    doubled.sort(key=lambda x: (-x[0], x[2]))
    out.append(f"\n**Contracts that doubled or more ({len(doubled)}).** Change orders of at least 100% of the price at award:\n")
    out.append(table(["Contract", "Awarded by", "Price at award", "Change orders", "Total after them", "Increase", "Kind"],
                     [(f"{names[fam]}: {_work(last)}", award if award != last["measure_id"] else "", usd(last["original_amount"]),
                       _listing([r["measure_id"] for r in rs if (r["change_amount"] or 0) > 0]), usd(last["new_total"]),
                       f"+{pct:.1f}%", "professional" if last["professional"] else "other") for pct, fam, award, rs, last in doubled]))

    firms: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        firms[r["contractor_family"]].append(r)
    net = {k: sum(r["change_amount"] or 0 for r in rs) for k, rs in firms.items()}
    top = sorted((k for k in firms if net[k] > 0), key=lambda k: -net[k])[:12]
    out.append("\n**Firms whose contracts were raised most:**\n")
    out.append(table(["Firm", "Change orders", "Net change", "Over 20%", "Years"],
                     [(names[k], len(firms[k]), usd(net[k]), sum(r in over for r in firms[k]),
                       "–".join(dict.fromkeys((firms[k][0]["meeting_date"][:4], firms[k][-1]["meeting_date"][:4])))) for k in top]))

    out.append(_after_the_term(conn, rows, names))
    held, kinds, apart = vote_summary(conn, [(r["meeting_date"], r["measure_id"]) for r in rows])
    out.append(f"\n**How the Board voted.** {held} of the {len(rows)} have a recorded vote: {kinds['AYE']:,} ayes, {kinds['NAY']} "
               f"{'nay' if kinds['NAY'] == 1 else 'nays'}, {kinds['ABSTAIN']} abstentions and {kinds['ABSENT']} absences. None was voted "
               "down. Every vote other than an aye:\n" if all(_passed(conn, r) for r in rows) else
               f"\n**How the Board voted.** {held} of the {len(rows)} have a recorded vote: {kinds['AYE']:,} ayes, {kinds['NAY']} nays, "
               f"{kinds['ABSTAIN']} abstentions and {kinds['ABSENT']} absences. Every vote other than an aye:\n")
    by_id = {r["measure_id"]: r for r in rows}
    out.append(table(["Date", "Resolution", "Contract", "Member", "Vote", "What was said or written"],
                     [(d, m, f"{names[by_id[m]['contractor_family']]}, {usd(by_id[m]['change_amount'])}", who, vote,
                       words or f"no reason recorded ({src})") for d, m, who, vote, words, src in apart]))

    write_csv("change_orders.csv",
              ["date", "resolution", "firm", "firm_as_printed", "work", "kind", "order_no", "change", "price_at_award", "earlier_orders",
               "total_after", "percent_of_award", "award_resolution", "award_source", "contract_term_ends", "term_words", "stated_reason",
               "money_for_time_already_past", "on_yearly_list", "replaced_by", "votes", "note", "words_the_amount_was_read_from",
               "source_file", "page_number"],
              [(r["meeting_date"], r["measure_id"], names.get(r["contractor_family"], r["contractor"]), r["contractor"], r["purpose"],
                "professional" if r["professional"] else "other", r["order_no"], r["change_amount"], r["original_amount"], r["earlier_orders"],
                r["new_total"], r["percent_of_original"], r["award_measure"], r["award_source"], r["term_ends"], r["term_words"], r["reason"],
                r["after_term"], r["list_year"], r["replaced_by"], _roll_call(conn, r["meeting_date"], r["measure_id"]), r["note"], r["quote"],
                r["source_file"], r["page_number"])
               for r in sorted(_rows(conn, "SELECT * FROM change_orders"), key=lambda r: (r["meeting_date"], _number(r["measure_id"])))])
    return "\n".join(out)


def _with_spoken(rows: list[dict]) -> list[dict]:
    """Mark the orders known only from the words said at the meeting (their resolution is not online)."""
    for r in rows:
        r["quote_file_spoken"] = "_minutes_" in r["source_file"] and r["meeting_date"] >= "2016"
    return rows


def _passed(conn: sqlite3.Connection, r: dict) -> bool:
    votes = Counter(v["vote"] for v in _fullest_votes(conn, r["meeting_date"], r["measure_id"]))
    return not votes or votes["AYE"] > votes["NAY"]


def _after_the_term(conn: sqlite3.Connection, rows: list[dict], names: dict[str, str]) -> str:
    """Change orders approved after the contract's own last day, contract by contract."""
    late: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        if r["term_ends"] and r["meeting_date"] > r["term_ends"] and (r["change_amount"] or 0) > 0:
            late[(r["contractor_family"], r["award_measure"])].append(r)
    if not late:
        return ""
    n, total = sum(len(rs) for rs in late.values()), sum(r["change_amount"] for rs in late.values() for r in rs)
    out = [f"\n**Approved after the contract's printed term had ended ({n} change orders on {len(late)} contracts, {usd(total)}).** The award "
           "(or the resolution that extended it) prints the contract's term; these change orders were voted on after its last day. "
           "Some awards say the contract \"may be extended as approved by this governing body\", and work ordered in time may be billed "
           "later; the papers do not say which applies.\n",
           " ".join(x for x in ("The State's rule:", _law(conn, "N.J.A.C. 5:30-11.5", r"The resolution described in \(a\)3 above shall be "
                                r"passed before execution.*?until the resolution is passed\."),
                                "The law on how long contracts may run, before its list of exceptions (public works projects are one):",
                                _law(conn, "N.J.S.A. 40A:11-15", r"All contracts for the provision or performance of goods or services shall "
                                     r"be awarded for a period not to exceed 24 consecutive months.*?12 consecutive months\.")) if x) + "\n"]
    body = []
    for (fam, award), rs in sorted(late.items(), key=lambda kv: -sum(r["change_amount"] for r in kv[1])):
        last = dt.date.fromisoformat(rs[-1]["meeting_date"]) - dt.date.fromisoformat(rs[-1]["term_ends"])
        body.append((f"{names[fam]}: {_work(rs[-1])}", award, usd(rs[-1]["original_amount"]),
                     f"\"{cell(rs[-1]['term_words'], 170)}\"", "; ".join(f"{_short(r['measure_id'])} ({r['meeting_date']}) {usd(r['change_amount'])}" for r in rs),
                     usd(sum(r["change_amount"] for r in rs)), f"{last.days:,}"))
    out.append(table(["Contract", "Awarded by", "Price at award", "Term, in the papers' words", "Change orders after it ended", "Added",
                      "Days from the end to the last one"], body))
    said = [r for r in rows if r["after_term"]]
    if said:
        shown = [r for r in said if re.search(r"(?i)remainder of 20|provided in 20|services from|contract term", r["after_term"])]
        out.append(f"\nIn {len(said)} change orders the resolution itself says the money was for time or work already past. "
                   f"{len(said) - len(shown)} say the services \"have exceeded\" the contract. The others name the period:\n")
        out.append(table(["Date", "Resolution", "Firm", "Amount", "The resolution's words"],
                         [(r["meeting_date"], r["measure_id"], names[r["contractor_family"]], usd(r["change_amount"]),
                           f"\"{cell(_core(r['after_term']), 240)}\" ({cite(r['source_file'], r['page_number'])})") for r in shown]))
    return "\n".join(out)


def _core(words: str) -> str:
    """The part of a resolution's clause that says what the change order pays for."""
    m = re.search(r"(?i)change\s+order\s*(?:no\.?|#)?\s*\d+\s*(?:is\s+needed|:)", words)
    return words[m.start():].split(" The money ")[0] if m else words


# ---------------------------------------------------------------- 6.19

def yearly_lists_section(conn: sqlite3.Connection) -> str:
    """6.19: the over-20-percent list each budget must carry, beside the Board's own resolutions."""
    if not _has(conn, "change_order_lists") or not _has(conn, "change_orders"):
        return ""
    pages = _rows(conn, "SELECT * FROM change_order_list_pages ORDER BY list_year, source_file, page_number")
    if not pages:
        return ""
    rows, names = orders(conn), firm_names(orders(conn))
    listed = _rows(conn, "SELECT * FROM change_order_lists ORDER BY list_year, source_file, page_number, row_no")
    on_list: dict[int, set[str]] = defaultdict(set)
    for r in listed:
        if r["measure_id"]:
            on_list[r["list_year"]].add(r["measure_id"])
    anywhere = set().union(*on_list.values()) if on_list else set()
    by_year: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        if (r["percent_of_original"] or 0) > OVER:
            by_year[int(r["meeting_date"][:4])].append(r)
    out = ["\n### 6.19 The yearly list of change orders over 20 percent\n",
           " ".join(x for x in (
               "Every budget must report the previous year's change orders over 20 percent to the State:",
               _law(conn, "N.J.A.C. 5:30-11.9", r"The clerk or secretary of the governing body of each contracting unit shall report to the "
                    r"Director.*?exceeded the 20 percent limitation\."),
               "The form is headed: \"The following is a complete list of all change orders which caused the originally awarded contract "
               "price to be exceeded by more than 20 percent.\" It asks for a copy of each resolution and of the newspaper notice, and has a box to "
               "tick for a year without any (`undated_financial_2026_Adopted_Municipal_Budget_7efcce.pdf` p.94).") if x) + "\n",
           "The table sets each year's list beside the change orders the Board approved that year. Professional services are outside "
           "the 20 percent limit, so leaving them off may be right; in most years the Township listed them anyway.\n"]
    body, missing_other, missing_prof = [], [], []
    for y in sorted({p["list_year"] for p in pages} | set(by_year)):
        ps = [p for p in pages if p["list_year"] == y]
        over = by_year.get(y, [])
        gone = [r for r in over if r["measure_id"] not in anywhere]
        if ps:
            missing_other += [r for r in gone if not r["professional"]]
            missing_prof += [r for r in gone if r["professional"]]
        best = max(ps, key=lambda p: (p["rows_listed"], p["state"].startswith("lists"), "Adopted" in p["source_file"]), default=None)
        filed = [p for p in ps if p["state"].startswith("lists")]
        if best is None:
            state = "not due yet"
        elif filed:
            state = f"{sum(1 for r in listed if r['list_year'] == y)} entries"
        elif any(p["state"].startswith("says") for p in ps):
            p = best = next(p for p in ps if p["state"].startswith("says"))
            state = "\"See attached File\"; no attachment online"
        else:
            ticked = [p for p in ps if p["box"] == "ticked"]
            state = f"blank in all {len(ps)} copies; \"no change order\" box " + ("ticked" if ticked else "not ticked") if len(ps) > 1 else \
                "blank; \"no change order\" box " + ("ticked" if ticked else "not ticked")
        body.append((y, sum(not r["professional"] for r in over), sum(r["professional"] for r in over), state,
                     _listing([r["measure_id"] for r in gone if not r["professional"]]) if best else "",
                     _listing([r["measure_id"] for r in gone if r["professional"]]) if best else "",
                     cite(best["source_file"], best["page_number"]) if best else ""))
    out.append(table(["Year", "Over 20%: other contracts", "Over 20%: professional", "The list filed with the next budget",
                      "Other contracts not on any list", "Professional ones not on any list", "Source"], body))
    if missing_other:
        out.append(f"\n**{len(missing_other)} change orders on contracts other than professional services are on no list.** They total "
                   f"{usd(sum(r['change_amount'] for r in missing_other))}. The resolutions of three of them say themselves that the limit was passed:"
                   "\n" if len(_say_over(missing_other)) == 3 else
                   f"\n**{len(missing_other)} change orders on contracts other than professional services are on no list.** They total "
                   f"{usd(sum(r['change_amount'] for r in missing_other))}.\n")
        for r in _say_over(missing_other):
            out.append(f"- {r['measure_id']} ({r['meeting_date']}, {names[r['contractor_family']]}): \"{r['said_over']}\" "
                       f"({cite(r['source_file'], r['page_number'])})")
        out.append("\n" + table(["Date", "Resolution", "Contract", "Price at award", "This change", "In all", "Source"],
                                [(r["meeting_date"], r["measure_id"], f"{names[r['contractor_family']]}: {_work(r)}", usd(r["original_amount"]),
                                  usd(r["change_amount"]), f"+{r['percent_of_original']:.1f}%", cite(r["source_file"], r["page_number"]))
                                 for r in missing_other]))
    out.append(_notices(conn))
    small = [r for r in rows if r["measure_id"] in anywhere and r["percent_of_original"] is not None and r["percent_of_original"] <= OVER]
    if small:
        per = Counter(r["list_year"] for r in small)
        out.append(f"\n**The lists also hold change orders that did not pass 20 percent:** {len(small)} by the figures here ("
                   + ", ".join(f"{n} in the {y} list" for y, n in sorted(per.items())) + ").\n")
    differ = [r for r in rows if r["list_original"]]
    if differ:
        out.append("\n**Prices on the list that differ from the award.** The list prints another original price than the resolution that awarded "
                   "the contract:\n")
        out.append(table(["Resolution", "Firm", "Price on the list", "Price in the award", "Award", "Percent by the award"],
                         [(f"{r['measure_id']} ({r['meeting_date']})", names[r["contractor_family"]], usd(r["list_original"]), usd(r["original_amount"]),
                           f"{r['award_measure'] or ''} ({_plain_source(r['award_source'])})", f"{r['percent_of_original']:.1f}%" if r["percent_of_original"] is not None else "")
                          for r in differ]))
    out.append(_audits_silent(conn))
    return "\n".join(x for x in out if x)


def _plain_source(source: str | None) -> str:
    m = re.search(r"([\w.()-]+\.pdf) p\.(\d+)", source or "")
    return cite(m[1], int(m[2])) if m else cell(source, 90)


def _say_over(rows: list[dict]) -> list[dict]:
    """The orders whose own resolution says the change passes the limit, with those words."""
    out = []
    for r in rows:
        if r.get("over_words"):
            out.append({**r, "said_over": r["over_words"]})
    return out


def _notices(conn: sqlite3.Connection) -> str:
    """The newspaper notices the rule asks for, where the papers online hold them."""
    found = _rows(conn, "SELECT * FROM change_order_notices ORDER BY published_on") if _has(conn, "change_order_notices") else []
    if not found:
        return ""
    return ("\nThe newspaper notice the rule asks for is online for these change orders only:\n\n"
            + table(["Resolution", "Newspaper", "Published", "Source"],
                    [(r["measure_id"], r["newspaper"], r["published_on"], cite(r["source_file"], r["page_number"])) for r in found]))


def _audits_silent(conn: sqlite3.Connection) -> str:
    """The rule's summary in the yearly audit: which audits online mention change orders at all."""
    audits = _rows(conn, "SELECT source_file, title FROM processed_files WHERE document_type = 'financial' AND title LIKE '%Audit' ORDER BY title")
    if not audits:
        return ""
    naming = [a for a in audits if conn.execute("SELECT 1 FROM pages WHERE source_file = ? AND (text LIKE '%change order%' OR text LIKE '%5:30-11%') "
                                                "LIMIT 1", (a["source_file"],)).fetchone()]
    rule = _law(conn, "N.J.A.C. 5:30-11.9", r"A summary of the report shall be included as supplemental material in the annual audit of the contracting unit\.")
    if not rule:
        return ""
    if naming:
        return f"\n**The audits.** The rule adds: {rule}. {len(naming)} of the {len(audits)} audits online mention change orders.\n"
    return (f"\n**The audits.** The rule adds: {rule} None of the {len(audits)} audits online ({audits[0]['title'][:4]}–{audits[-1]['title'][:4]}) "
            "contains the words \"change order\".\n")


# ---------------------------------------------------------------- 6.20

_KINDS = (("one bidder", "One bidder, contract awarded"), ("one bidder, rejected", "One bidder, bid rejected"), ("rejected", "All bids rejected"),
          ("re-advertised", "Bids too high, advertised again"), ("time to award expired", "Time to award ran out"))


def bidding_section(conn: sqlite3.Connection) -> str:
    """6.20: contracts with a single bidder, rejected bids, and what the Board did next."""
    if not _has(conn, "bid_actions"):
        return ""
    rows = _rows(conn, "SELECT * FROM bid_actions")
    if not rows:
        return ""
    rows.sort(key=lambda r: (r["meeting_date"], _number(r["measure_id"])))
    by = {r["measure_id"]: r for r in rows}
    n = Counter(r["kind"] for r in rows)
    out = ["\n### 6.20 Bidding: one bidder, rejected bids and what followed\n",
           f"The Board's papers say in {len(rows)} resolutions that only one bid or proposal came in, or that bids were rejected. The count of "
           "single bidders is a minimum: most awards do not say how many bids were received.\n",
           table(["What the papers say", "Resolutions"], [(label, n[k]) for k, label in _KINDS if n[k]])]
    out.append("\n" + " ".join(x for x in (
        "**The law.** The Board may reject all bids for listed reasons, such as",
        _law(conn, "N.J.S.A. 40A:11-13.2", r"The lowest bid substantially exceeds the cost estimates for the goods or services;?").replace(";\"", "\"") + ","
        if _law_clause(conn, "N.J.S.A. 40A:11-13.2", r"The lowest bid substantially exceeds the cost estimates for the goods or services") else "",
        "or a wish to revise the specifications. After two failed rounds of bidding",
        _law(conn, "N.J.S.A. 40A:11-5", r"a contract may then be negotiated and may be awarded upon adoption of a resolution by a two-thirds "
             r"affirmative vote of the authorized membership of the governing body")) if x) + ".\n")
    single = [r for r in rows if r["kind"] == "one bidder"]
    out.append(f"\n**Awarded with one bidder or proposal ({len(single)}):**\n")
    out.append(table(["Date", "Resolution", "What was bid", "Firm", "Amount", "The papers' words", "Vote"],
                     [(r["meeting_date"], r["measure_id"], cell(r["subject"], 110) + ("" if r["what"] == "contract" else f" ({r['what']})"),
                       cell(r["firm"], 60), usd(r["amount"]), f"\"{cell(r['quote'], 220)}\" ({cite(r['source_file'], r['page_number'])})",
                       _roll_call(conn, r["meeting_date"], r["measure_id"])) for r in single]))
    refused = [r for r in rows if r["kind"] != "one bidder"]
    reasons = Counter(r["reason"] or "none stated" for r in refused)
    out.append(f"\n**Rejected, advertised again or left to run out ({len(refused)}).** The reasons given: "
               + ", ".join(f"{k} {v}" for k, v in reasons.most_common()) + ".\n")
    out.append(table(["Date", "Resolution", "What was bid", "Reason", "What was said or written", "Vote"],
                     [(r["meeting_date"], r["measure_id"], cell(r["subject"], 110) + ("" if r["what"] == "contract" else f" ({r['what']})"),
                       r["reason"] or "none stated",
                       (f"\"{cell(r['said'], 200)}\" ({cite(r['said_file'], r['said_page'])})" if r["said"]
                        else f"\"{cell(r['quote'], 200)}\" ({cite(r['source_file'], r['page_number'])})"),
                       _roll_call(conn, r["meeting_date"], r["measure_id"])) for r in refused]))
    out.append(_what_followed(conn, by))
    held, kinds, apart = vote_summary(conn, [(r["meeting_date"], r["measure_id"]) for r in rows])
    out.append(f"\n**How the Board voted.** {held} of the {len(rows)} have a recorded vote: {kinds['AYE']} ayes, {kinds['NAY']} nays, "
               f"{kinds['ABSTAIN']} {'abstention' if kinds['ABSTAIN'] == 1 else 'abstentions'} and {kinds['ABSENT']} absences."
               + (" " + "; ".join(f"{who} {vote.lower()}ed on {m} ({d}): {words or 'no reason recorded'} ({src})"
                                  for d, m, who, vote, words, src in apart) + "." if apart else "") + "\n")
    write_csv("bid_actions.csv",
              ["date", "resolution", "kind", "what", "subject", "firm", "amount", "reason", "votes", "papers_words", "source_file", "page_number",
               "said_at_the_meeting", "said_file", "said_page"],
              [(r["meeting_date"], r["measure_id"], r["kind"], r["what"], r["subject"], r["firm"], r["amount"], r["reason"],
                _roll_call(conn, r["meeting_date"], r["measure_id"]), r["quote"], r["source_file"], r["page_number"], r["said"], r["said_file"],
                r["said_page"]) for r in rows])
    return "\n".join(out)


def _what_followed(conn: sqlite3.Connection, by: dict[str, dict]) -> str:
    """Three purchases followed from the first bids to the last payment. Each statement stands on a stored row or page."""
    out = ["\n**What followed the rejected bids, in three purchases:**\n"]

    def order(mid: str) -> dict | None:
        got = _rows(conn, "SELECT * FROM change_orders WHERE measure_id = ?", (mid,)) if _has(conn, "change_orders") else []
        return got[0] if got else None

    def paid(pos: tuple[str, ...]) -> float:
        marks = ",".join("?" * len(pos))
        return conn.execute(f"SELECT COALESCE(SUM(amount), 0) FROM payments WHERE po_number IN ({marks})", pos).fetchone()[0] if _has(conn, "payments") else 0.0

    waste = [by.get(m) for m in ("RES 145-14", "RES 225-14", "RES 256-14", "RES 257-14")]
    if all(waste):
        a, b, c_, d = waste
        src = "2014-10-21_minutes_Minutes_83052a.pdf"
        said = page_quote(conn, src, 17, "We had a contract that we didn't get an increase in over five years", "years")
        monthly = page_quote(conn, src, 78, "from $72,000.00 to $78,900.00", "$78,900.00")
        out.append(f"- **Garbage collection, 2014.** The only bid, from one firm, was rejected twice as over the estimate ({a['measure_id']}, {a['meeting_date']}; "
                   f"{b['measure_id']}, {b['meeting_date']}). On {c_['meeting_date']} the Board approved a negotiated five-year contract with the same firm, "
                   f"{c_['firm']}, for {usd(c_['amount'])} ({c_['measure_id']}, {cite(c_['source_file'], c_['page_number'])}; "
                   f"{_roll_call(conn, c_['meeting_date'], c_['measure_id'])})"
                   + (f", and raised the monthly price for October 2014 \"{monthly}\" ({d['measure_id']}, {cite(src, 78)})" if monthly else "") + "."
                   + (f" Rogers at the meeting: \"{said}\" ({cite(src, 17)})." if said else ""))
    facade, more = [by.get(m) for m in ("RES 309-15", "RES 26-16", "RES 66-16")], order("RES 165-16")
    if all(facade) and more:
        out.append(f"- **Facade of 44 Park Avenue, 2015–2016.** Bids came in over budget ({facade[0]['measure_id']}), were rejected ({facade[1]['measure_id']}) and "
                   f"were sought again ({facade[2]['measure_id']}). The contract went to {more['contractor']} for {usd(more['original_amount'])} ({more['award_measure']}); "
                   f"a change order of {usd(more['change_amount'])}, {more['percent_of_original']:.0f}% of the price, followed on {more['meeting_date']} "
                   f"({more['measure_id']}, {cite(more['source_file'], more['page_number'])}). The bill lists show {usd(paid(('16-01305', '16-02135')))} paid on its two "
                   "purchase orders.")
    roof = order("RES 288-21")
    if by.get("RES 253-21") and roof:
        r = by["RES 253-21"]
        out.append(f"- **Library skylight, 2020–2021.** The first contractor \"went out of business\"; the contract went to {r['firm']} for {usd(r['amount'])} "
                   f"({r['measure_id']}: \"{cell(r['quote'], 200)}\", {cite(r['source_file'], r['page_number'])}), and was raised by {usd(roof['change_amount'])} six weeks later "
                   f"({roof['measure_id']}: \"{cell(roof['reason'], 200)}\", {cite(roof['source_file'], roof['page_number'])}).")
    return "\n".join(out) + "\n" if len(out) > 1 else ""


def contract_sections(conn: sqlite3.Connection) -> list[str]:
    return [s for s in (change_orders_section(conn), yearly_lists_section(conn), bidding_section(conn)) if s]
