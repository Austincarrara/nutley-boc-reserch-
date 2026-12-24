"""reports/connections.md: who recurs, who was appointed, who was paid, and what the records show for and against an
"inner circle". Every figure is computed from the database at build time; the prose states what each match rests on."""
from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict

from boc_db import readonly_conn
from boc_landuse import ZB_MEMBERS
from boc_names import applicants
from boc_ownership import person_key
from report_boc import OUT_DIR, cite, table, write_csv

FILE = "connections.md"
LEGAL = ("Township Attorney", "Municipal Court Judge", "Municipal Prosecutor", "Public Defender")
ELEC = "ELEC's contributions file, an outside record supplied by the user"


def usd(x: float | None) -> str:
    return f"${x or 0:,.2f}"


def _own_votes(conn: sqlite3.Connection, member: str, words: str) -> list[tuple]:
    """A member's votes on the resolutions whose agenda line or stored summary holds the words, oldest first."""
    return conn.execute(
        "SELECT meeting_date, measure_id, vote, source_file, MIN(page_number) FROM votes WHERE commissioner = ? AND action <> 'superseded' AND "
        "measure_id LIKE 'RES %' AND measure_id IN (SELECT measure_id FROM agenda_items WHERE description LIKE ? UNION "
        "SELECT measure_id FROM votes WHERE measure_summary LIKE ?) GROUP BY 1, 2, 3 ORDER BY 1, 2", (member, words, words)).fetchall()


def figures(conn: sqlite3.Connection) -> dict:
    one = lambda sql, *a: conn.execute(sql, a).fetchone()                                           # noqa: E731
    f: dict = {}
    f["board"] = dict(conn.execute("SELECT vote, COUNT(*) FROM votes WHERE action <> 'superseded' GROUP BY 1").fetchall())
    f["names"] = conn.execute("SELECT * FROM recurring_names ORDER BY paid DESC").fetchall()
    f["named_votes"] = one("SELECT SUM(ayes), SUM(nays), SUM(abstentions) FROM recurring_names")
    givers = {r[0] for r in conn.execute("SELECT DISTINCT person FROM named_person_gifts WHERE basis LIKE 'business%'")}
    # no gift in the firm's name, by anyone listing it as employer, or by anyone with the name of an owner on record
    f["silent"] = [(r[0], r[5]) for r in f["names"] if not r[11] and not givers & set((r[3] or "").split("; "))]
    f["sellers"] = one("SELECT COUNT(*), SUM(paid) FROM vendor_totals WHERE kind = 'seller'")
    f["top10"] = one("SELECT SUM(paid) FROM (SELECT paid FROM vendor_totals WHERE kind = 'seller' ORDER BY paid DESC LIMIT 10)")[0]
    f["all_gifts"] = one("SELECT COUNT(*), SUM(amount) FROM campaign_contributions")
    f["official"] = one("SELECT COUNT(*), SUM(amount), COUNT(DISTINCT person) FROM named_person_gifts WHERE basis = 'appointed official'")
    f["owner"] = one("SELECT COUNT(*), SUM(amount), COUNT(DISTINCT person) FROM named_person_gifts WHERE basis LIKE 'business%'")
    f["legal"] = sorted({r[0] for r in conn.execute(
        f"SELECT person FROM appointments WHERE post IN ({','.join('?' * 4)})", LEGAL)})
    f["two_posts"] = conn.execute(
        f"SELECT person, GROUP_CONCAT(DISTINCT post) FROM appointments WHERE post IN ({','.join('?' * 4)}) GROUP BY 1 "
        "HAVING COUNT(DISTINCT post) > 1 ORDER BY 1", LEGAL).fetchall()
    f["appt_votes"] = one("SELECT COUNT(*), SUM(nays), SUM(abstentions) FROM (SELECT DISTINCT measure_id, nays, abstentions "
                          "FROM appointments WHERE ayes IS NOT NULL)")
    f["zoning"] = Counter()
    for outcome, names in conn.execute("SELECT outcome, names FROM zoning_entries WHERE outcome IN ('approved', 'approved in part', 'denied')"):
        outcome = outcome.replace(" in part", "")
        f["zoning"][("named" if names and any(x in names for x in ("DiBiasi", "Gaccione", "Gonchar", "Inglesino", "Mascera"))
                     else "none", outcome)] += 1
    f["pb"] = dict(conn.execute("SELECT answer, COUNT(*) FROM land_use_votes GROUP BY 1").fetchall())
    f["pb_items"] = one("SELECT COUNT(*) FROM land_use_items")[0]
    return f


def zoning_applicants(conn: sqlite3.Connection) -> tuple[Counter, list[tuple], list[tuple]]:
    """Decided Zoning Board cases by whether the applicant shares a full name with a campaign donor: the counts, the donors' cases,
    and the cases of people who later sat on that board. Lawyers applying for a client are left out."""
    gifts: dict[str, list[tuple]] = defaultdict(list)
    for who, amount, to, day, row in conn.execute("SELECT contributor, amount, recipient, contribution_date, row_number FROM "
                                                  "campaign_contributions ORDER BY contribution_date"):
        if key := person_key(who):
            gifts[key].append((to.split(",")[0], amount, day, row))
    lawyers = {r[0] for r in conn.execute("SELECT person_key FROM people_names WHERE capacity LIKE '%lawyer%'")}
    seats = {person_key(m): m for m in ZB_MEMBERS}
    n, donors, members = Counter(), [], []
    for day, applicant, client, address, outcome, yes, no, src, page in conn.execute(
            "SELECT meeting_date, applicant, client, address, outcome, yes, no, source_file, page_number FROM zoning_entries WHERE outcome IN "
            "('approved', 'approved in part', 'denied') ORDER BY meeting_date, entry_no"):
        keys = {person_key(x) for part in (applicant, client) if part for x in applicants(part)} - lawyers
        gave = [g for k in sorted(keys) for g in gifts.get(k, [])]
        n["donor" if gave else "other", outcome] += 1
        votes = f"{yes}–{no}" if yes is not None else f"{no} against" if no is not None else "not printed"
        case = (day, applicant, address, outcome, votes, cite(src, page))
        if gave:
            donors.append((*case[:5], "; ".join(f"{to.title()} {usd(a)} {d} (row {r})" for to, a, d, r in gave), case[5]))
        for m in {seats[k] for k in keys if k in seats}:
            first = conn.execute("SELECT MIN(f.meeting_date) FROM pages p JOIN processed_files f USING (source_file) WHERE p.page_number = 1 AND "
                                 "p.source_file LIKE '%Zoning%minutes%' AND p.text LIKE ?", (f"%{m.split()[-1]}%",)).fetchone()[0]
            members.append((*case[:5], first, case[5]))
    return n, donors, members


def _share(yes: int, *others: int) -> str:
    return f"{100 * yes / (yes + sum(others)):.1f}%" if yes + sum(others) else "none"


def _firm_votes(conn: sqlite3.Connection) -> list[tuple]:
    rows = []
    for (firm,) in conn.execute("SELECT DISTINCT firm FROM land_use_appearances WHERE firm IS NOT NULL ORDER BY 1").fetchall():
        n = dict(conn.execute(
            "SELECT v.answer, COUNT(*) FROM land_use_votes v JOIN land_use_items i ON i.source_file = v.source_file AND "
            "i.vote_no = v.vote_no WHERE i.matter_id IN (SELECT matter_id FROM land_use_appearances WHERE firm = ?) GROUP BY 1",
            (firm,)).fetchall())
        roles, people, items = conn.execute(
            "SELECT GROUP_CONCAT(DISTINCT role), GROUP_CONCAT(DISTINCT person), (SELECT COUNT(*) FROM land_use_items WHERE "
            "matter_id IN (SELECT matter_id FROM land_use_appearances WHERE firm = ?)) FROM land_use_appearances WHERE firm = ?",
            (firm, firm)).fetchone()
        if items > 1:
            rows.append((firm, people or "", roles, items, n.get("YES", 0), n.get("NO", 0),
                         sum(n.get(k, 0) for k in ("ABSTAIN", "RECUSED", "EXCUSED", "PRESENT"))))
    return sorted(rows, key=lambda r: -r[3])


def build(conn: sqlite3.Connection) -> None:
    f = figures(conn)
    b, (na, nn, nb) = f["board"], f["named_votes"]
    z, pb = f["zoning"], f["pb"]
    searle = _own_votes(conn, "PETRACCO", "%searle%")
    nechn = _own_votes(conn, "TUCCI", "%northwest essex%")
    s_aye, s_ab = [r for r in searle if r[2] == "AYE"], [r for r in searle if r[2] == "ABSTAIN"]
    last_ab = max(r[0] for r in s_ab)
    since = [r for r in searle if r[0] > last_ab]
    n_ab, n_aye = [r for r in nechn if r[2] == "ABSTAIN"], [r for r in nechn if r[2] == "AYE"]
    seller = conn.execute("SELECT COUNT(*), SUM(amount), MIN(gift_date), MAX(gift_date), GROUP_CONCAT(sheet_row) FROM "
                          "named_person_gifts WHERE person = 'Gerard Tucci' AND basis LIKE 'business%'").fetchone()
    out = ["# Connections: who recurs, who was appointed, and who was paid\n",
           "This tests one question: do the records show an inner circle around the Nutley Board of Commissioners? Township "
           f"records and {ELEC}, are kept apart and labelled.\n",
           "## The short answer\n",
           "The records show **a small group holding the Township's legal posts in turn, and a few documented personal ties to "
           "firms the Township pays**. They don't show the pattern a pay-for-access circle would leave: most of the largest "
           "vendors gave nothing that ELEC's file lists, and the Board votes for almost everything, recurring name or not.\n",
           "**What supports the theory**\n",
           f"- **{len(f['legal'])} people have filled the main legal posts.** That covers the Township Attorney, judge, prosecutor and "
           f"public defender in the records online since 2008. {len(f['two_posts'])} of them held more than one: "
           + "; ".join(f"{p} ({posts.replace(',', ', ')})" for p, posts in f["two_posts"]) + ".",
           f"- **Nobody voted against an appointment.** Of {f['appt_votes'][0]} appointment resolutions with a recorded vote, "
           f"none has a nay. There are {f['appt_votes'][2]} abstentions, one of them Commissioner Cocchiola's on Cocchiola's own "
           "appointment as judge (RES 267-11).",
           "- **Commissioner Petracco stopped abstaining on an insurance agency Petracco did business with.** On Dec 5, 2017: "
           f"\"I have to abstain, only because I do business with Bobby Searle.\" ({cite(_src(conn, 'b40fd2'), 20)}). Petracco "
           f"abstained on {len(s_ab)} of the C. Walter Searle agency's resolutions, the last that day. On the {len(since)} since "
           f"then, Petracco voted aye {sum(r[2] == 'AYE' for r in since)} times, abstained {sum(r[2] == 'ABSTAIN' for r in since)} "
           f"times and was absent {sum(r[2] == 'ABSENT' for r in since)} times. Petracco also voted aye on "
           f"{len(s_aye) - sum(r[2] == 'AYE' for r in since)} earlier ones. The record doesn't say what the business was, whether it "
           "ended, or who paid whom.",
           f"- **The 777 Bloomfield sale.** Commissioner Tucci said a brother was in the investment group "
           f"({cite(_src(conn, 'c9bd55'), 49)}). One owner is named Gerard Tucci. ELEC lists {seller[0]} gifts totalling "
           f"{usd(seller[1])} to Commissioner Tucci from someone of that name, {seller[2]} to {seller[3]}. The name and town match; "
           "no record on file confirms it's the same person, and none says which owner is the brother. The last gift came years "
           "before the sale.",
           f"- **Appointees and staff gave.** {f['official'][2]} appointed officials or employees share a name with a donor: "
           f"{f['official'][0]} gifts, {usd(f['official'][1])}, or {100 * f['official'][1] / f['all_gifts'][1]:.1f}% of all the "
           "money in the file.\n",
           "**What goes against it**\n",
           f"- **Most recurring firms aren't donors.** {len(f['silent'])} of the {len(f['names'])} recurring names, paid "
           f"{usd(sum(p for _, p in f['silent']))} between them, have no gift in the firm's name, from anyone listing it as "
           "employer, or from anyone with the name of an owner on record. ELEC often leaves the employer blank, so a gift could be missed.",
           f"- **Recurring names get the same votes as everyone else.** Aye was {_share(na, nn, nb)} of the votes cast on them, "
           f"against {_share(b['AYE'], b['NAY'], b['ABSTAIN'])} on everything. The Board cast {b['NAY']} nays in "
           f"{sum(b[k] for k in ('AYE', 'NAY', 'ABSTAIN')):,} votes, so a yes vote singles nobody out. The gap is members stepping aside.",
           f"- **Regular lawyers don't win more at the Zoning Board.** It approved "
           f"{_share(z[('named', 'approved')], z[('named', 'denied')])} of decided applications naming one of the regular "
           f"land-use lawyers, and {_share(z[('none', 'approved')], z[('none', 'denied')])} of the rest. Harder cases are more "
           "likely to bring a lawyer.",
           f"- **Some ties were followed by stepping aside.** Tucci abstained on {len(n_ab)} resolutions for the nonprofit Tucci "
           f"once ran, and voted aye on {len(n_aye)} ({', '.join(r[1] for r in n_aye)}).\n",
           "**What the records can't settle:** why anyone was appointed or hired, what was said in private, and who owns most of "
           "these firms. Bidders' ownership and pay-to-play statements are held by the Clerk and aren't online.\n",
           "## 1. Who benefitted, and how the Board voted\n",
           "Paid = bill lists, 2016 on. Votes = recorded votes on measures naming the firm, 2008 on. Gifts = "
           f"{ELEC}: in the firm's name, or from people listing it as employer.\n"]
    out.append(table(["Name", "What it does", "Owner or officer on record", "Paid", "Measures", "Aye", "Nay", "Abstain", "Who abstained",
                      "Gifts", "To"],
                     [(r[0], r[2], r[3] or "none on file", usd(r[5]), r[6], r[7], r[8], r[9], r[10] or "", r[11], r[13] or "")
                      for r in f["names"]]))
    out.append(f"\nThe ten best-paid sellers took {usd(f['top10'])} of the {usd(f['sellers'][1])} paid to {f['sellers'][0]} sellers "
               f"({100 * f['top10'] / f['sellers'][1]:.0f}%). See [who_sells_to_whom.md](who_sells_to_whom.md) for owners and deeds.\n")
    out.append("## 2. Votes by members on firms they had a stated tie to\n")
    out.append(table(["Member", "Tie, in the record's words", "Date", "Resolution", "Vote", "Source"],
                     [("Petracco", "\"I do some business with Searle Insurance\" (Mar 3, 2015)", *r[:3], cite(r[3], r[4])) for r in searle]
                     + [("Tucci", "once ran Northwest Essex Community Healthcare Network (Township website)", *r[:3], cite(r[3], r[4])) for r in nechn]))
    out.append("\n## 3. Who was appointed to what\n")
    appts = conn.execute("SELECT post, person, appointed_by, start, ends, measure_id, ayes, nays, abstentions, source_file, "
                         "page_number, quote, note FROM appointments ORDER BY post, start").fetchall()
    out.append(table(["Post", "Person", "Appointed by", "From", "To", "Resolution", "Vote (aye-nay-abstain)", "Source"],
                     [(r[0], r[1] or "(general statement)", r[2], r[3] or "", r[4] or "", r[5] or "",
                       f"{r[6]}-{r[7]}-{r[8]}" if r[6] is not None else "none recorded", cite(r[9], r[10])) for r in appts]))
    out.append("\n### In their own words\n")
    out += [f"- {r[1] or r[12]}: \"{r[11]}\" ({cite(r[9], r[10])})" for r in appts if not r[2].startswith("Board of")]
    out.append(f"\n## 4. How appointees voted on the recurring names\n\nThe Planning Board's {f['pb_items']} recorded votes since "
               f"2018 hold {pb.get('YES', 0)} yes and {pb.get('NO', 0)} no answers. Firms that appeared in more than one vote:\n")
    out.append(table(["Firm", "Who appeared", "Role", "Votes", "Yes", "No", "Stepped aside or abstained"], _firm_votes(conn)))
    out.append("\nEvery vote with a \"no\":\n")
    out.append(table(["Date", "Matter", "Decision", "Tally", "Who voted no", "Source"], [
        (d, m, dec, t, who, cite(s, p)) for d, m, dec, t, who, s, p in conn.execute(
            "SELECT i.meeting_date, i.matter, i.decision, i.tally, GROUP_CONCAT(v.member, ', '), i.source_file, i.page_number FROM "
            "land_use_items i JOIN land_use_votes v ON v.source_file = i.source_file AND v.vote_no = i.vote_no WHERE v.answer = 'NO' "
            "GROUP BY i.source_file, i.vote_no ORDER BY 1")]))
    out.append("\nThe Zoning Board's minutes print a tally, not each member's answer, so its members can't be compared this way.\n")
    za, zd, zm = zoning_applicants(conn)
    won = {g: za[g, "approved"] + za[g, "approved in part"] for g in ("donor", "other")}
    out.append("\n### 4.1 Donors and future members who applied to the Zoning Board\n")
    out.append(f"**Applicants who share a name with a campaign donor won {won['donor']} of {won['donor'] + za['donor', 'denied']} decided cases since "
               f"2016. Everyone else won {won['other']} of {won['other'] + za['other', 'denied']} ({_share(won['other'], za['other', 'denied'])}).** "
               "The board approves nearly everything, so a donor's approval says little on its own. The match is on first and last name only, and "
               f"many gifts came years before or after the case. Lawyers applying for clients are left out. Gifts are from {ELEC}.\n")
    out.append(table(["Decided", "Applicant", "Decision", "Vote", "Gifts under that name", "Source"], [(*r[:2], *r[3:]) for r in zd]))
    out.append("\nThese applicants share a name with someone who sat on the board. The date shows when that name first appears on page 1 of the "
               "board's minutes, where attendance is listed:\n")
    out.append(table(["Decided", "Applicant", "Decision", "Vote", "First listed at a meeting", "Source"], [(*r[:2], *r[3:]) for r in zm]))
    out.append("## 5. Gifts from people who share a name with an official or an owner\n")
    out.append(f"From {ELEC}. **Each row is a match on a name, not proof of identity.** The employer ELEC prints can support it or "
               "count against it. Officials are listed by post.\n")
    by = defaultdict(lambda: [0, 0.0, set(), "9", "0", []])
    for person, basis, post, mem, d, amt, emp, _town, rn in conn.execute("SELECT * FROM named_person_gifts ORDER BY gift_date"):
        g = by[(basis, person, post, mem)]
        g[0] += 1; g[1] += amt; g[2].add(emp or "blank"); g[3] = min(g[3], d or "9"); g[4] = max(g[4], d or "0"); g[5].append(str(rn))
    out.append(table(["Post or business", "Gave to", "Gifts", "Total", "Employer ELEC prints", "First", "Last", "Sheet rows"],
                     [(post if basis.startswith("app") else f"{person} ({post})", mem, g[0], usd(g[1]), ", ".join(sorted(g[2])), g[3],
                       g[4], ", ".join(g[5])) for (basis, person, post, mem), g in sorted(by.items(), key=lambda x: (x[0][0], -x[1][1]))]))
    out.append("\n## 6. Records that would settle it\n\n"
               "- The ownership statement each bidder files (N.J.S.A. 52:25-24.2) and each firm's pay-to-play certification.\n"
               "- The Mayor's appointment letters for the Planning, Zoning, Library and Rent Leveling Boards.\n"
               "- Zoning Board members' financial disclosures for 2021 to 2025.\n"
               "- Commissioner Petracco's disclosures for the years of the Searle votes, against the agency's contracts.\n"
               "- The appraisal and purchase agreement for 777 Bloomfield Avenue.\n")
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / FILE).write_text("\n".join(out) + "\n", encoding="utf-8")
    write_csv("recurring_names.csv", ["name", "kind", "does", "owner_or_officer", "payments", "paid", "measures_voted", "ayes", "nays",
                                      "abstentions", "who_abstained", "elec_gifts", "elec_given", "elec_given_to", "elec_sheet_rows"], f["names"])
    write_csv("appointments.csv", ["post", "person", "appointed_by", "start", "ends", "measure_id", "ayes", "nays", "abstentions",
                                   "source_file", "page_number", "quote", "note"], appts)


def _src(conn: sqlite3.Connection, tag: str) -> str:
    return conn.execute("SELECT source_file FROM processed_files WHERE source_file LIKE ?", (f"%{tag}.%",)).fetchone()[0]


if __name__ == "__main__":
    build(readonly_conn())
    print(OUT_DIR / FILE)
