"""reports/walsh_act/*.csv: red-flag checks for the Walsh Act structural-risk review (reports/walsh_act/).

Each check reads the knowledge base read-only and writes one CSV beside the write-up. A row in these files is a
question for a record request, not a finding: see reports/walsh_act/04_forensic_checks.md for what each check means,
what it cannot show, and which record would settle it.

    python report_walsh_act_checks.py            # uses data/boc.sqlite3 (unpack seed/ first; see README)
    python report_walsh_act_checks.py --round2   # only the round-2 checks (see 06_round2_deep_dives.md)
"""
from __future__ import annotations

import collections
import csv
import datetime as dt
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "reports" / "walsh_act"
DB = ROOT / "data" / "boc.sqlite3"

# Payees whose money passes through the Township (school and county taxes, pensions, health benefits, debt service,
# regional utilities, the library, payroll) and the one-off 777 Bloomfield Avenue purchase. Left out of the
# concentration figures so they measure purchasing.
PASS_THROUGH = ("TREASUREROFSCHOOL", "TREASURERSCHOOL", "COUNTYOFESSEX", "CEDE", "NJSHBP", "POLICEFIRE", "PUBLICEMPLOYEES",
                "PASSAICVALLEYSEWERAGE", "NORTHJERSEYDIST", "PASSAICVALLEYWATER", "NUTLEYFREEPUBLICLIBRARY", "TNPAYROLL",
                "SUBURBANMETROJIF", "JPMORGAN", "ESSEXCTYUTIL", "TREASURERSTATE", "STATEOFNEWJERSEY", "STATEOFNJ",
                "PAYROLLAGENCY", "777NUTLEY", "COUNTYESSEX", "SUBESSEXJIF", "SUBURBANESSEX", "PUBLICEMPL",
                "PASSAICVALLEYSEW", "NUTLEYPUBLICLIBRARY", "NUTLEYBOARDOFEDUCATION", "USBANKCUST", "TDBANK",
                "ESSEXCOUNTYUTIL", "DEPARTMENTOFPUBLICSAFETY")

# Firms the Township hired without a fair-and-open process, and the spellings ELEC uses for them or their people.
# (award text pattern, ELEC contributor/employer pattern). Hand-kept so that a shared common word never makes a match.
FIRMS = [
    ("ANTONELLI|RIVERA", "ANTONELLI"),
    ("DASSA", "DASSA|HAINES ARCH"),
    ("O'TOOLE|OTOOLE|O TOOLE|SCRIVO", "O'TOOLE SCRIVO|OTOOLE SCRIVO|SCRIVO"),
    ("GRECO", "GRECO PUBLISH|THOMAS GRECO"),
    ("MILLENNIUM|MILLENIUM", "MILLENNIUM STRAT|MILLENIUM STRAT"),
    ("INGLESINO", "INGLESINO"),
    ("GACCIONE", "GACCIONE"),
    ("PENNONI", "PENNONI"),
    ("DMR ARCH", "DMR ARCH"),
    ("GTBM", "GTBM"),
    ("VIRIDIAN", "VIRIDIAN"),
    ("TOPOLOGY", "TOPOLOGY"),
    ("NEGLIA", "NEGLIA"),
    ("SCARINCI", "SCARINCI"),
    ("NISIVOCCIA", "NISIVOCCIA"),
    ("PIRO, ZINNA|PIRO ZINNA|CIFELLI", "PIRO ZINNA|CIFELLI PARIS"),
]

NON_FAIR = re.compile(r"non[- ]?fair|professional services contract|non-fair-and-open", re.I)


def conn() -> sqlite3.Connection:
    if not DB.exists():
        sys.exit(f"{DB} not found: unpack the database from seed/ first (see README)")
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def write(name: str, headers: list[str], rows: list) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)
    print(f"{name}: {len(rows)} rows")


def day(s: str) -> dt.date:
    return dt.date.fromisoformat(s[:10])


def pay_to_play(c: sqlite3.Connection) -> None:
    """ELEC gifts over $200 from a firm (or a person ELEC lists at that firm) in the year before a non-fair-and-open
    or professional-services award to that firm, and gifts made while such a contract was running."""
    gifts = c.execute("SELECT row_number, member_key, contributor, employer, contributor_type, contribution_date, amount "
                      "FROM campaign_contributions WHERE contribution_date IS NOT NULL AND amount > 200").fetchall()
    awards = c.execute("SELECT DISTINCT meeting_date, measure_id, description, source_file, page_number FROM agenda_items "
                       "WHERE item_type = 'resolution' AND meeting_date IS NOT NULL").fetchall()
    rows = []
    for award_pat, elec_pat in FIRMS:
        ap, ep = re.compile(award_pat, re.I), re.compile(elec_pat, re.I)
        firm_awards = [a for a in awards if ap.search(a[2] or "") and NON_FAIR.search(a[2] or "")]
        for row, member, who, employer, kind, gdate, amt in gifts:
            as_giver = bool(ep.search(who or ""))
            as_employer = bool(ep.search(employer or ""))
            if not (as_giver or as_employer):
                continue
            for md, mid, desc, sf, pg in firm_awards:
                days = (day(md) - day(gdate)).days
                if 0 <= days <= 365:
                    rows.append([gdate, row, member, who, employer or "", kind, f"{amt:.2f}",
                                 "the firm itself" if as_giver and kind != "INDIVIDUAL" else "a person ELEC lists at the firm",
                                 md, mid, days, (desc or "")[:200], f"{sf} p.{pg}"])
    rows.sort()
    write("pay_to_play_timing.csv", ["gift_date", "elec_sheet_row", "recipient", "giver_as_elec_lists", "employer_as_elec_lists",
                                     "elec_contributor_type", "amount", "giver_is", "award_date", "award_measure",
                                     "days_gift_before_award", "award_agenda_text", "award_source"], rows)


def reserve_transfers(c: sqlite3.Connection) -> None:
    """Resolutions transferring the prior year's appropriation reserves under N.J.S.A. 40A:4-59, which allows such
    transfers 'during the first 3 months' of the year; a later month is flagged for a question to the CFO and auditor."""
    rows = []
    seen = set()
    for sf, pg, text in c.execute("SELECT source_file, page_number, text FROM pages WHERE source_file LIKE '%esolution%' "
                                  "AND text LIKE '%40A:4-59%'"):
        for m in re.finditer(r"No\.\s*(\d{1,3}-\d{2})", text):
            seg = text[m.start(): m.start() + 900]
            if "40A:4-59" not in seg:
                continue
            ym = re.search(r"transfer\(?s?\)? of (\d{4}) Appropriation Reserves", seg, re.I)
            amounts = [float(a.replace(",", "")) for a in re.findall(r"\$\s?([\d,]+\.\d{2})", seg)]
            date = sf[:10]
            key = (date, m.group(1))
            if key in seen:
                continue
            seen.add(key)
            rows.append([date, "RES " + m.group(1), ym.group(1) if ym else "", int(date[5:7]),
                         "after March" if int(date[5:7]) > 3 else "", f"{max(amounts):.2f}" if amounts else "", f"{sf} p.{pg}"])
    rows.sort()
    # Corrected 2026-12-29: this is the largest dollar figure in the first 900 characters after the resolution number,
    # which can be the total or the 'to' line (RES 277-19: $1,375,000 is the Capital Improvement Fund line and the total),
    # not the largest 'from' line. Round 1 read it as the largest source line. See reserve_to_capital_sweeps.csv.
    write("prior_year_reserve_transfers.csv", ["adopted", "measure", "reserves_of_year", "month", "flag",
                                               "largest_amount_in_first_900_chars", "source"], rows)


def change_orders(c: sqlite3.Connection) -> None:
    """Contracts whose change orders at least doubled the original price."""
    rows = c.execute("SELECT meeting_date, measure_id, contractor, professional, original_amount, new_total, "
                     "ROUND(percent_of_original, 1), purpose, source_file, page_number FROM change_orders "
                     "WHERE percent_of_original >= 100 AND replaced_by IS NULL ORDER BY percent_of_original DESC").fetchall()
    # Added 2026-12-29 (second review): a row read only from an agenda listing, with no vote on record, may never have
    # been adopted. RES 107-26 (Dassa-Haines, May 5, 2026) is such a row: the posted resolutions skip from 106-26 to
    # 108-26, and on May 19, 2026 the Board rescinded the original award (RES 122-26) and re-awarded the work as a
    # $27,700 non-fair-and-open contract (RES 123-26).
    def record(mid: str, sf: str) -> str:
        voted = c.execute("SELECT 1 FROM votes WHERE measure_id = ? LIMIT 1", (mid,)).fetchone()
        if voted:
            return "vote on record"
        return "agenda listing only; no adopted resolution or vote online" if "_agenda_" in sf else "no vote on record"
    write("change_orders_doubled.csv", ["date", "measure", "contractor", "professional_services", "original_amount",
                                        "new_total", "percent_over_original", "purpose", "source", "adoption_record"],
          [list(r[:8]) + [f"{r[8]} p.{r[9]}", record(r[1], r[8])] for r in rows])


def concentration(c: sqlite3.Connection) -> None:
    """Purchasing by year: share paid in November-December bill lists, top-10 payee share, and the
    Herfindahl-Hirschman index (HHI, 0-10,000) of payees, leaving out pass-through payees."""
    by = collections.defaultdict(list)
    for md, key, vendor, amt in c.execute("SELECT meeting_date, vendor_key, vendor, amount FROM payments "
                                          "WHERE meeting_date IS NOT NULL AND amount > 0"):
        if not key.startswith(PASS_THROUGH):
            by[md[:4]].append((md, key, vendor, amt))
    rows = []
    for y in sorted(by):
        lines = by[y]
        total = sum(x[3] for x in lines)
        per = collections.Counter()
        name = {}
        for md, key, vendor, amt in lines:
            per[key] += amt
            name.setdefault(key, vendor)
        top = per.most_common(10)
        rows.append([y, len(lines), round(total, 2), round(sum(x[3] for x in lines if x[0][5:7] in ("11", "12")) / total, 4),
                     round(sum(a for _, a in top) / total, 4), round(sum((a / total * 100) ** 2 for a in per.values())),
                     "; ".join(f"{name[k]} {a / total:.1%}" for k, a in top[:5])])
    write("purchasing_concentration.csv", ["year", "lines", "purchasing_total", "share_nov_dec", "share_top10", "hhi",
                                           "top5_payees"], rows)


def departments(c: sqlite3.Connection) -> None:
    """Bill-list money by the department column each line is charged to (each department has one commissioner as
    director). Health benefits and insurance are charged across departments, so these are allocations, not purchases."""
    rows = c.execute("SELECT substr(meeting_date,1,4), ROUND(SUM(public_affairs),2), ROUND(SUM(revenue_finance),2), "
                     "ROUND(SUM(public_safety),2), ROUND(SUM(public_works),2), ROUND(SUM(parks_property),2), "
                     "ROUND(SUM(water_sewer_utility),2), ROUND(SUM(amount),2) FROM payments WHERE meeting_date IS NOT NULL "
                     "GROUP BY 1 ORDER BY 1").fetchall()
    write("department_columns_by_year.csv", ["year", "public_affairs", "revenue_finance", "public_safety", "public_works",
                                             "parks_public_property", "water_sewer_utility", "all_lines"], rows)


def one_bidder(c: sqlite3.Connection) -> None:
    rows = c.execute("SELECT meeting_date, measure_id, kind, firm, amount, subject, reason, source_file, page_number "
                     "FROM bid_actions ORDER BY meeting_date").fetchall()
    write("bid_actions.csv", ["date", "measure", "kind", "firm", "amount", "subject", "reason", "source"],
          [list(r[:7]) + [f"{r[7]} p.{r[8]}"] for r in rows])


def main() -> None:
    c = conn()
    pay_to_play(c)
    reserve_transfers(c)
    change_orders(c)
    concentration(c)
    departments(c)
    one_bidder(c)


# ---------------------------------------------------------------------------------------------------------------
# Round 2 checks (reports/walsh_act/06_round2_deep_dives.md). Same rules: read-only, one CSV per check, every row is
# a question for a records request, not a finding.
# ---------------------------------------------------------------------------------------------------------------

def norm(s: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (s or "").upper())


PUBLIC_BODIES = re.compile(r"COMMISSION|SEWERAGE|AUTHORITY|COUNTY|STATEOF|TOWNSHIP|BOARDOFED", re.I)
AWARD_WORDS = re.compile(r"award|contract|agreement|change order|appoint", re.I)


def pay_to_play_all(c: sqlite3.Connection) -> None:
    """Every ELEC gift over $200 to a commissioner's candidate committee from a giver (or a giver's employer) that is
    also a Township payee, set against (a) payments to that payee in the 365 days after the gift and (b) awards that
    name the payee in the 365 days after the gift, split by whether the agenda text calls them non-fair-and-open.
    Pairs come from the existing campaign_vendor_matches table (exact or near-exact normalized names), so no loose
    word matching. Public bodies are dropped. 'over_300' marks gifts above the pre-2023 reportable threshold."""
    gifts = c.execute("SELECT row_number, member_key, contributor, contributor_key, employer, employer_key, contributor_type,"
                      " contribution_date, amount FROM campaign_contributions WHERE contribution_date IS NOT NULL AND amount > 200"
                      ).fetchall()
    awards = c.execute("SELECT DISTINCT meeting_date, measure_id, description, source_file, page_number FROM agenda_items "
                       "WHERE item_type = 'resolution' AND meeting_date IS NOT NULL").fetchall()
    awards = [(md, mid, desc, sf, pg, norm(desc)) for md, mid, desc, sf, pg in awards if AWARD_WORDS.search(desc or "")]
    pays = collections.defaultdict(list)
    for md, vendor, amt in c.execute("SELECT meeting_date, vendor, amount FROM payments WHERE meeting_date IS NOT NULL AND amount > 0"):
        pays[norm(vendor)].append((md, amt))
    rows = []
    for basis, key, member, payee_names in c.execute("SELECT match_basis, name_key, member_key, payee_names FROM campaign_vendor_matches"):
        if PUBLIC_BODIES.search(key or "") or len(key or "") < 8:
            continue
        payee_keys = {norm(p) for p in (payee_names or "").split(";") if norm(p)}
        by_employer = basis.startswith("employer")
        similar = "similar" in basis
        for row, mk, who, wkey, emp, ekey, kind, gdate, amt in gifts:
            if mk != member:
                continue
            k = ekey if by_employer else wkey
            if not k or not (k == key or (similar and (k.startswith(key) or key.startswith(k)))):
                continue
            g = day(gdate)
            paid = [(md, a) for pk in payee_keys for md, a in pays.get(pk, []) if 0 <= (day(md) - g).days <= 365]
            hits = [(md, mid, desc, sf, pg) for md, mid, desc, sf, pg, nd in awards
                    if key in nd and 0 <= (day(md) - g).days <= 365]
            nonfair = [h for h in hits if NON_FAIR.search(h[2] or "")]
            prior_nonfair = [mid for md, mid, desc, sf, pg, nd in awards
                             if key in nd and NON_FAIR.search(desc or "") and 0 < (g - day(md)).days <= 365]
            first = (nonfair or hits or [None])[0]
            rows.append([gdate, row, member, who, emp or "", kind, f"{amt:.2f}", "yes" if amt > 300 else "no", basis,
                         key, round(sum(a for _, a in paid), 2), len(paid), len(hits), len(nonfair),
                         first[0] if first else "", first[1] if first else "",
                         (day(first[0]) - g).days if first else "", (first[2] or "")[:160] if first else "",
                         f"{first[3]} p.{first[4]}" if first else "", "; ".join(sorted(set(prior_nonfair)))])
    rows.sort(key=lambda r: (-(r[13] > 0), -float(r[10]), r[0]))
    write("pay_to_play_all_vendors.csv",
          ["gift_date", "elec_sheet_row", "recipient", "giver_as_elec_lists", "employer_as_elec_lists", "elec_contributor_type",
           "amount", "over_300", "match_basis", "vendor_key", "paid_next_365_days", "payment_lines_next_365_days",
           "awards_naming_vendor_next_365_days", "non_fair_awards_next_365_days", "first_award_date", "first_award_measure",
           "days_gift_to_award", "first_award_text", "first_award_source", "non_fair_awards_in_365_days_before_gift"], rows)


def reserve_sweeps(c: sqlite3.Connection) -> None:
    """Prior-year appropriation reserves moved into the Capital Improvement Fund (budget line 802), read two ways:
    (1) the transfer resolutions (any year, any month) and (2) the 'Capital Improvement Fund' line in each audit's
    schedule of prior-year appropriation reserves. N.J.S.A. 40A:4-59 allows prior-year reserve transfers only in the
    first 3 months and only to reserves 'insufficient to pay the claims' of the prior year."""
    rows = []
    for sf, pg, md, text in c.execute(
            "SELECT p.source_file, p.page_number, f.meeting_date, p.text FROM pages p JOIN processed_files f "
            "ON f.source_file = p.source_file WHERE f.document_type = 'resolution' AND p.text LIKE '%Appropriation%Reserve%' "
            "AND (p.text LIKE '%4-59%' OR p.text LIKE '%4-58%') ORDER BY f.meeting_date"):
        nxt = c.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?", (sf, pg + 1)).fetchone()
        both = text + "\n" + (nxt[0] if nxt and "Resolution" not in nxt[0][:200] else "")
        if "802-" not in both:
            continue
        m = re.search(r"No\.?\s*(\d+)-(\d+)", text)
        num = ""
        if m:  # OCR sometimes drops the last digit of the year suffix ("1-2]" for 1-21)
            suffix = m.group(2) if len(m.group(2)) == 2 else (md[2:4] if md else m.group(2))
            num = f"RES {m.group(1)}-{suffix}"
        yr = re.search(r"(\d{4})\s+Appropriation\s+Reserve", text)
        statute = "40A:4-59" if "4-59" in text else ("40A:4-58" if "4-58" in text else "")
        to_cif = re.findall(r"802-2\d\d\s*\$?([\d,]+\.\d\d)", both)
        rows.append(["resolution", md, num, yr.group(1) if yr else "", statute,
                     md[5:7] if md else "", "; ".join(f for f in ("after March" if md and int(md[5:7]) > 3 else "",
                                "reserves more than a year old" if md and yr and int(md[:4]) > int(yr.group(1)) + 1 else "") if f),
                     "; ".join(to_cif), f"{sf} p.{pg}"])
    for sf, pg, text in c.execute("SELECT source_file, page_number, text FROM pages WHERE source_file LIKE 'undated_financial_20%_Audit_%'"):
        flat = text.replace("\n", " ")
        for m in re.finditer(r'Excluded From "?CAPS"?:? ?Capital Improvement Fund ([\d,]+\.\d\d)', flat):
            yr = re.search(r"Analysis of Balance December 31, (\d{4})", flat)
            rows.append(["audit schedule", "", "", yr.group(1) if yr else "", "", "", "", m.group(1), f"{sf} p.{pg}"])
    # (3) The General Capital Fund's own schedule of the Capital Improvement Fund (C-6) states the amount credited
    # from prior-year appropriation reserves. It is the audited inflow; the reserve-schedule line above can differ
    # (2022 reserves: $1,412,025 on the reserve line, $1,709,000 credited on C-6). Added 2026-12-29.
    for sf, pg, text in c.execute("SELECT source_file, page_number, text FROM pages WHERE source_file LIKE 'undated_financial_20%_Audit_%' "
                                  "AND text LIKE '%SCHEDULE OF CAPITAL IMPROVEMENT FUND%' AND text LIKE '%GENERAL CAPITAL FUND%'"):
        flat = re.sub(r"\s+", " ", text)
        m = re.search(r"(\d{4}) Appropriation Reserves(?: - Due from Current Fund)? ([\d,]+\.\d\d)", flat)
        if m:
            rows.append(["audit C-6 schedule", "", "", m.group(1), "", "", "", m.group(2), f"{sf} p.{pg}"])
    # (4) Added 2026-12-29 (second review): transfers read into the minutes with no posted resolution form. RES 285-21
    # (Nov 4, 2021) moved $1,680,000 of 2020 reserves, $280,000 of it to the Capital Improvement Fund; the clerk's
    # transcript prints the statute as "R.S. 48:4-59", so the 4-59 search above missed it.
    found = {r[2] for r in rows}
    for sf, pg, md, text in c.execute(
            "SELECT p.source_file, p.page_number, f.meeting_date, p.text FROM pages p JOIN processed_files f "
            "ON f.source_file = p.source_file WHERE f.document_type = 'minutes' AND p.text LIKE '%appropriation reserves%' "
            "ORDER BY f.meeting_date"):
        nxt = c.execute("SELECT text FROM pages WHERE source_file = ? AND page_number = ?", (sf, pg + 1)).fetchone()
        both = re.sub(r"\s+", " ", text + " " + (nxt[0] if nxt else ""))
        for m in re.finditer(r"(\d{1,3})-(\d{2});? Be it resolved.{0,300}?transfers? of (\d{4}) appropriation reserves", both, re.I):
            seg = both[m.end(): m.end() + 1500]
            cif = re.search(r"Capital Improvement Fund (?:for )?\$?([\d,]+)", seg)
            num = f"RES {m.group(1)}-{m.group(2)}"
            if not cif or num in found:
                continue
            found.add(num)
            yr = m.group(3)
            rows.append(["minutes (no resolution form found)", md, num, yr, "4-59 (printed '48:4-59')" if "48:4-59" in both else "",
                         md[5:7], "; ".join(f for f in ("after March" if int(md[5:7]) > 3 else "",
                                                       "reserves more than a year old" if int(md[:4]) > int(yr) + 1 else "") if f),
                         cif.group(1) + ".00", f"{sf} p.{pg}"])
    write("reserve_to_capital_sweeps.csv", ["record", "adopted", "measure", "reserves_of_year", "statute_cited", "month",
                                            "flag", "amounts_on_802_lines", "source"], rows)


def bloomfield_777(c: sqlite3.Connection) -> None:
    """Every bill-list line to the 777 Bloomfield Avenue sellers, with a running total against the $9.8M price."""
    rows, run = [], 0.0
    for md, vendor, amt, po, sf, pg in c.execute(
            "SELECT meeting_date, vendor, amount, po_number, source_file, page_number FROM payments "
            "WHERE vendor_key LIKE '777NUTLEY%' OR vendor_key LIKE '413NUTLEY%' ORDER BY meeting_date"):
        run += amt
        rows.append([md, vendor, f"{amt:.2f}", po or "", f"{run:.2f}", f"{9_800_000 - run:.2f}", f"{sf} p.{pg}"])
    write("bloomfield_777_payments.csv", ["meeting_date", "payee", "amount", "po_number", "running_total",
                                          "left_of_9800000", "source"], rows)


def vendor_ledgers(c: sqlite3.Connection) -> None:
    """Bill-list lines and contract actions for the vendors named in 06 (Montillo Electric, Viridian)."""
    rows = []
    for label, pat in (("Montillo Electric", "%MONTILLO%"), ("Viridian Environmental", "%VIRIDIAN%")):
        for md, vendor, amt, po, sf, pg in c.execute(
                "SELECT meeting_date, vendor, amount, po_number, source_file, page_number FROM payments "
                "WHERE vendor_key LIKE ? AND amount > 0 ORDER BY meeting_date", (pat,)):
            rows.append([label, "payment", md, "", vendor, f"{amt:.2f}", po or "", f"{sf} p.{pg}"])
        for md, mid, desc, sf, pg in c.execute(
                "SELECT DISTINCT meeting_date, measure_id, description, source_file, page_number FROM agenda_items "
                "WHERE description LIKE ? OR description LIKE ? ORDER BY meeting_date",
                (pat.replace("%", "%", 1), "%" + label.split()[0] + "%")):
            rows.append([label, "agenda", md, mid, (desc or "")[:200], "", "", f"{sf} p.{pg}"])
    write("vendor_ledgers_montillo_viridian.csv", ["vendor", "record", "date", "measure", "payee_or_text", "amount",
                                                   "po_number", "source"], rows)


def viridian_growth(c: sqlite3.Connection) -> None:
    """Viridian's change-order history: original contract size against the $17,500 pay-to-play line."""
    rows = c.execute("SELECT meeting_date, measure_id, purpose, order_no, change_amount, original_amount, new_total, "
                     "percent_of_original, source_file, page_number FROM change_orders "
                     "WHERE contractor LIKE '%IRIDIAN%' ORDER BY meeting_date").fetchall()
    # Corrected 2026-12-29: the round-2 column marked every order that left a contract above $17,500 (15 rows), not
    # the order that took it across. 'total_above_17500' keeps the old test; 'crossed_17500_with_this_order' now
    # requires the total before this order (new_total - change_amount) to be at or under $17,500.
    # Corrected 2026-12-29 (second review): RES 128-18, titled "Change Order No. 1", covers two contracts: $8,614.00
    # for the Tremont Garage ($15,100 -> $23,714.00) and $2,428.39 for 228 Chestnut St., the $15,000 groundwater
    # contract (after RES 218-17's $299.06: $15,299.06 -> $17,727.45). That second part is the "order missing from
    # the table" in the first correction pass; RES 180-18 (order 3, $2,942.50 -> $20,669.95) confirms the sum.
    # 2018-05-15_resolution_Resolutions_2dbe50.pdf p.3.
    split = {"RES 128-18": [("Ground Water Investigation Services, Tremont Garage", 1, 8614.00, 15100.0, 23714.00),
                            ("Ground Water Investigation Services, 228 Chestnut St. (the $15,000 contract's 2nd order)",
                             2, 2428.39, 15000.0, 17727.45)]}
    expanded = []
    for md, mid, p, o, ch, orig, tot, pct, sf, pg in rows:
        for sp, so, sch, sorig, stot in split.get(mid, [(p, o, ch, orig, tot)]):
            spct = pct if mid not in split else round((stot - sorig) / sorig * 100, 2)
            expanded.append((md, mid, sp, so, sch, sorig, stot, spct, sf, pg))
    out = [[md, mid, p, o, ch, orig, tot, pct, "yes" if (orig or 0) <= 17500 < (tot or 0) else "",
            "yes" if (tot or 0) > 17500 and (tot or 0) - (ch or 0) <= 17500 else "",
            f"{sf} p.{pg}"] for md, mid, p, o, ch, orig, tot, pct, sf, pg in expanded]
    write("viridian_change_orders.csv", ["meeting_date", "measure", "purpose", "order_no", "change_amount",
                                         "original_amount", "new_total", "percent_of_original",
                                         "total_above_17500", "crossed_17500_with_this_order", "source"], out)


def related_party_votes(c: sqlite3.Connection) -> None:
    """Commissioner Tucci's recorded votes on measures that name the 777 Bloomfield sellers, the companies their
    owners also held (Diamond Spring, 800 Nutley), or the buyer of the Diamond Spring site (Soho Park)."""
    pat = ("%777 Nutley%", "%413 Nutley%", "%777 Bloomfield%", "%Diamond Spring%", "%Soho Park%", "%800 Nutley%",
           "%789 Bloomfield%")
    q = " OR ".join("description LIKE ?" for _ in pat)
    measures = c.execute(f"SELECT DISTINCT meeting_date, measure_id, description FROM agenda_items WHERE {q}", pat).fetchall()
    rows = []
    for md, mid, desc in measures:
        for vmd, com, vote, sf, pg in c.execute(
                "SELECT meeting_date, commissioner, vote, source_file, page_number FROM votes WHERE measure_id = ? "
                "AND upper(commissioner) LIKE '%TUCCI%'", (mid,)):
            rows.append([vmd, mid, vote, (desc or "")[:180], f"{sf} p.{pg}"])
    rows = sorted({tuple(r) for r in rows})
    write("tucci_related_party_votes.csv", ["vote_date", "measure", "tucci_vote", "agenda_text", "source"], rows)


def round2() -> None:
    c = conn()
    for fn in (pay_to_play_all, reserve_sweeps, bloomfield_777, vendor_ledgers, viridian_growth, related_party_votes):
        fn(c)


if __name__ == "__main__":
    if "--round2" in sys.argv:
        round2()
    else:
        main()
        round2()

