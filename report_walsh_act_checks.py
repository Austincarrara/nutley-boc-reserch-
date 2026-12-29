"""reports/walsh_act/*.csv: red-flag checks for the Walsh Act structural-risk review (reports/walsh_act/).

Each check reads the knowledge base read-only and writes one CSV beside the write-up. A row in these files is a
question for a record request, not a finding: see reports/walsh_act/04_forensic_checks.md for what each check means,
what it cannot show, and which record would settle it.

    python report_walsh_act_checks.py            # uses data/boc.sqlite3 (unpack seed/ first; see README)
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
    write("prior_year_reserve_transfers.csv", ["adopted", "measure", "reserves_of_year", "month", "flag",
                                               "largest_line_read", "source"], rows)


def change_orders(c: sqlite3.Connection) -> None:
    """Contracts whose change orders at least doubled the original price."""
    rows = c.execute("SELECT meeting_date, measure_id, contractor, professional, original_amount, new_total, "
                     "ROUND(percent_of_original, 1), purpose, source_file, page_number FROM change_orders "
                     "WHERE percent_of_original >= 100 AND replaced_by IS NULL ORDER BY percent_of_original DESC").fetchall()
    write("change_orders_doubled.csv", ["date", "measure", "contractor", "professional_services", "original_amount",
                                        "new_total", "percent_over_original", "purpose", "source"],
          [list(r[:8]) + [f"{r[8]} p.{r[9]}"] for r in rows])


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


if __name__ == "__main__":
    main()
