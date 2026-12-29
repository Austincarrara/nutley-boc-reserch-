# 4. Red-flag indicators and forensic checks, run on Nutley's data

All checks are reproducible: `python report_walsh_act_checks.py` reads `data/boc.sqlite3` read-only and writes the CSVs in this folder. Budget figures not produced by the script come from the existing tables `budget_levy`, `budget_levy_cap` and `agenda_items`.

**Bill-list caveat.** Bill lists record *payments by department column*. Revenue and Finance carries pass-throughs (school and county taxes, pensions, debt service, health benefits). For the purchasing checks, payees on the pass-through list in the script (`PASS_THROUGH`) are excluded. The list is hand-kept, so totals are approximate.

## A. Indicator checklist

| # | Indicator (what auditors and inspectors look for) | Where it comes from | Nutley check | Result | Status |
|---|---|---|---|---|---|
| 1 | Contribution to an official, then a no-bid award within 1 year (or during the term) | N.J.S.A. 19:44A-20.5; [LFN 2023-14](https://nj.gov/dca/dlgs/lfns/2023/2023-14.pdf) | `pay_to_play_timing.csv` | 10 gift–award pairs; firm-level gifts above threshold before Antonelli Kantor Rivera and Dassa-Haines awards (Antonelli's $300 gift also fell during its RES 350-22 contract term; added 2026-12-29) | **Red flag** (`03` C1) |
| 2 | Certification contradicted by ELEC data | N.J.S.A. 19:44A-20.8 | Resolution text vs ELEC rows | RES 294-24 certifies no reportable gifts in the past year; ELEC shows two | **Red flag** |
| 3 | Prior-year reserve transfers outside Jan–Mar | N.J.S.A. 40A:4-59 | `prior_year_reserve_transfers.csv` | 4 of 23 after March (Nov 2019, Dec 2023, Nov 2024, Jun 2025). Round 2: these and others move reserves into the Capital Improvement Fund; 6 of the 7 such resolutions fall outside the window (`06` §3; updated 2026-12-29) | **Red flag** (`03` C3) |
| 4 | Contracts amended to ≥2× original | OSC Edgewater; N.J.A.C. 5:30-11 | `change_orders_doubled.csv` | 39 (33 professional services), average +145.6% | **Amber** (`03` C4) |
| 5 | Contract started ≤ $17,500 then pushed above it | 19:44A-20.5 threshold | same | 29 change-order resolutions on about 15 contracts (5 Viridian Environmental) (corrected 2026-12-29: round 1 counted change orders as contracts) | **Amber** |
| 6 | Bid with a single bidder | Local Public Contracts Law, 40A:11-4 | `bid_actions.csv` | 17 awards, $5.2M (Future Sanitation 2014, $4.734M, RES 256-14) | **Amber** |
| 7 | Vendor concentration (top-10 share, HHI) | standard procurement analytics | `purchasing_concentration.csv` | top-10 33–46%, HHI 160–394 (unconcentrated by the usual < 1,500 benchmark); Basso (solid waste) 6–12% | **Normal** |
| 8 | Year-end spending surge (Nov–Dec share) | "use it or lose it" pattern; 40A:4-58 | same | 10–25% of purchasing; peak 24.8% in 2021; 2026 10.2% (year not complete) | **Normal/amber** (2019 22%, 2021 25%) |
| 9 | Department spending jumps | R1 | `department_columns_by_year.csv` | Parks $10.3M (2020) → $21.3M (2026); water/sewer utility $2.2M (2020) → $8.5M (2026); Public Affairs $2.5M (2021) → $5.0M (2026) | **Amber**: explainable by 777 Bloomfield and capital work, but should be confirmed |
| 10 | Recurring emergency appropriations | 40A:4-20, 40A:4-46 | `agenda_items` | Recur most years; 14 in 2019 | **Amber** (usually means a late budget) |
| 11 | Chapter 159 grant insertions | 40A:4-87 | `agenda_items` | 3 (2016), 6, 5, 5, 3, 7, 7 (2022), 10 (2023), 12 (2024), 25 (2025), 25 (2026) | **Amber**: more grants or more money moved through grant lines; check grant ledgers |
| 12 | Surplus trend | DLGS best practice | `budget_levy` | Surplus anticipated flat at about $4.6M–5.5M | **Normal** |
| 13 | Levy at the cap, using cap banks | N.J.S.A. 40A:4-45.14 | `budget_levy_cap` | 2024 and 2025 levies exactly at cap (2024 using a $1.78M cap bank); 2026 $1.82M under it; levy $43.88M (2025) → $47.02M (2026), +7.2% | **Amber** (pressure, not misconduct) |
| 14 | Audit findings repeated or missing | N.J.S.A. 40A:5-4 | `reports/audit_recommendations.csv` | 2021–22 "NONE"; 2024 PILOT reconciliation; 2025 public contracts law; none on 1–3 above | **Amber** (`03` C9) |
| 15 | Vendor tied to an official or relative | LGEL 40A:9-22.5 | `reports/who_sells_to_whom.md`, `business_principals` | 777 Bloomfield (brother of a commissioner) | **Red flag (disclosed)** (`03` C2) |
| 16 | Vendor with an ethics or enforcement history | LFB notices; OSC; DOJ | name/address match | Montillo Electric LLC (`03` C5); identity confirmed, no tie to a Nutley official, no gifts (`06` §4; updated 2026-12-29) | **Amber → Low** |
| 17 | Votes that are almost always unanimous | R1 | `votes` | 99.5% unanimous (`RESEARCH_BRIEF.md`) | **Structural** (typical of the form) |

## B. Notes on method

**Pay-to-play matching (1–2).** The script does not use loose name matching. An earlier version did, and it produced false hits (e.g. "SPECIAL", "564 FRANKLIN"). Instead it pairs a hand-kept list of firms (`FIRMS` in the script) with ELEC contributor and employer patterns. For each gift it finds the next non-fair-and-open award to the same firm and the days between. **Limits:** the ELEC export in the repo covers the commissioners' candidate committees, not party committees (which no longer bar awards after 2023). Refunds may not be visible. Individual gifts count against a firm only for owners of more than 10%.

**Reserve transfers (3).** The script finds resolutions whose text cites 40A:4-59 or "appropriation reserves", reads the reserve year and the largest dollar line, and flags any adopted after March.

**Change orders (4–5).** From the `change_orders` table: original amount, final amount, and the share of growth.

**Concentration (7–8).** HHI = sum of squared payee shares (×10,000) across purchasing payees, per year. Payee names are not de-duplicated (e.g. "F.BASSO,JR.RUBBISH REMOVAL" vs "BASSO INC"), which slightly understates concentration.

**Department columns (9).** Bill-list totals by department column. 2026 is through the latest bill list in the database.

## C. What these checks cannot do

- They see only what the Township published. Payments outside bill lists (payroll, debt service details, trust accounts) are missing.
- They cannot see ownership of companies beyond what is in `business_principals`.
- A red flag means "ask for the records", not "something wrong happened".
