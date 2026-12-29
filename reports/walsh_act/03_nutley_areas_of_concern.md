# 3. Nutley: areas of concern, ranked

**How to read this file.** Each item is a *concern*: a pattern in public records that matches a risk in `01`. None of them is a finding that anyone broke the law. Each has an innocent explanation that the records named in `05` could confirm. Confidence describes how sure we are that **the facts stated are accurate and worth a records request**, not how likely wrongdoing is.

- **High**: the facts come straight from primary documents in this repo or from ELEC's own export, and the only open question is an explanation we cannot see (for example a refund).
- **Medium**: the facts are solid, but a key link (who owns what, what a payment was for) is inferred.
- **Low**: a pattern or a name match worth one records request, and no more.

Sources: `file.pdf p.N` is a document in `data/` (see `data/MANIFEST.csv`). "ELEC row N" is a row of the ELEC contribution export in this repo (`reports/elec_contributions*.csv`; rebuilt by `report_walsh_act_checks.py` into `pay_to_play_timing.csv`).

## Ranked summary

| # | Concern | Confidence | Risk rows |
|---|---|---|---|
| C1 | Campaign gifts from firms that then got no-bid ("non-fair and open") contracts in the same commissioner's department, in apparent conflict with N.J.S.A. 19:44A-20.5 and the firms' own certifications | **High** (Antonelli Kantor Rivera, Dassa-Haines); **Medium** (O'Toole Scrivo) | R4 |
| C2 | 777 Bloomfield Avenue: $9.8M purchase-with-renovation from an LLC group that includes a commissioner's brother, built outside public bidding; abstention claim vs recorded votes | **High** (facts); **Medium** (significance) | R4, R7 |
| C3 | Four transfers of prior-year appropriation reserves adopted after the three-month window in N.J.S.A. 40A:4-59, largest line $1,375,000 | **High** (facts); **Medium** (legal meaning) | R2, R11 |
| C4 | Professional-services contracts that more than doubled through amendments, including 29 that started at or under the $17,500 pay-to-play threshold and were pushed over it | **Medium** | R4 |
| C5 | Montillo Electric LLC: about $1.15M in Nutley payments to a company that shares a name and address with a Lyndhurst commissioner's firm found in violation of ethics law | **Medium** (identity link); **Low** (any Nutley impropriety) | R4 |
| C6 | Tax-abatement (PILOT) billing not reconciled to the contracts (2024 audit), plus On3 PILOT revenue used to pay for 777 Bloomfield | **Medium** | R6, R9 |
| C7 | Off-budget and controlled entities: the rescue squad's 2020 financial review; trust accounts | **Low–Medium** | R9 |
| C8 | Budget-process signals: recurring emergency appropriations, Chapter 159 insertions up from 3–7 a year to 25, year-end spending, flat surplus, levy at the cap | **Low** (each alone is routine) | R2, R3, R8 |
| C9 | What the audits did not flag | **Medium** | R11 |
| C10 | Name-match items: "MAURO TUCCI" retiree lines; 2016 payments to a law firm | **Low** | R12, R9 |

---

## C1. Campaign gifts before and during no-bid contracts

**The rule.** A municipality may not award a contract over $17,500 other than through a "fair and open" process to a business entity that made a reportable contribution, in the previous year, to the candidate committee of any member of the governing body, or that makes one during the contract term (N.J.S.A. 19:44A-20.5; [text](https://statutes.laws.com/2027/new-jersey/title-19/section-19-44-a/19-44-a-20-5/)). Since 2023 the reportable threshold is "over $200" ([LFN 2023-14](https://nj.gov/dca/dlgs/lfns/2023/2023-14.pdf)). The firm must certify before the award (20.8). A firm can cure a gift if it asks for, and gets, a refund within 60 days of the gift (20.9).

### C1a. Antonelli Kantor Rivera (labor counsel), **High**

| Date | Event | Source |
|---|---|---|
| 2023-10-19 | ANTONELLI KANTOR RIVERA (type BUSINESS/CORP) gives $300 to Petracco's committee | ELEC row 301 |
| 2023-12-05 | RES 305-23: "Award of Non-Fair and Open contract to Ramon E. Rivera Esq., for Labor Counsel", $75,000, Dec 1, 2023 – Dec 31, 2024 (47 days after the gift) | agenda + resolution, `pay_to_play_timing.csv` |
| 2024-04-04 | The firm gives $1,000 to Petracco's committee, **during the contract term** | ELEC row 316 |
| 2024-10-15 | RES 294-24: non-fair-and-open labor counsel for 2025, for the Department of Public Safety, which Petracco directs. The resolution says the firm "certifies that the firm has not made any reportable contributions to a political or candidate's committee in the Township of Nutley in the previous one year" | `2024-10-15_resolution_BOC_Resolutions_-_10-15-24_35b8d1.pdf` p.25 |

**What it could mean.** On its face, ELEC's data shows two contributions that the statute treats as disqualifying, and a certification that says there were none.
**Innocent explanations.** The committee refunded both gifts within 60 days (20.9), or ELEC's data misattributes them.
**What would settle it.** Petracco committee R-1 reports showing refunds; the firm's Business Entity Disclosure Certification and Chapter 271 form for both awards (`05` items 1–2). **Context:** the same firm gave $2,500 to Bloomfield officials on the day Bloomfield approved its $125,000 contract ([Shore News Network, Dec 16, 2026](https://www.shorenewsnetwork.com/bloomfield-council-majority-defends-vendor-campaign-cash-after-12-1-tax-levy-hike/)).

### C1b. Dassa-Haines Architectural Group, **High**

- 2024-03-21: DASSA HAINES ARCHITECTURAL GROUP LLC (BUSINESS/CORP) gives $250 to Tucci's committee (ELEC row 973), and Joseph Haines (employer "Dassa Haines Arch Group") gives $250 the same day (row 1008).
- 2024-11-07: RES 323-24, "Award of a non-fair and open contract to Dassa-Haines Architectural Group, LLC", $38,000, architectural services for the Department of Parks and Public Property, which Tucci directs. The resolution refers to a Business Entity Disclosure Certification (`2024-11-07_resolution_BOC_Resolutions_-_11-7-24_307a8a.pdf` p.11).
- The firm's gift is $250, above the $200 threshold and 231 days before the award.

**Innocent explanation / what settles it:** a refund within 60 days; the certification itself (`05` items 1–2).

### C1c. O'Toole Scrivo (outside counsel; tax-appeal counsel), **Medium**

- 2024-06-04: Kevin J. O'Toole and Thomas P. Scrivo (employer "OTOOLE SCRIVO LLC") give $1,000 each to Tucci's 2028 committee (ELEC rows 971, 972). The firm then held RES 296-23 (non-fair-and-open, $25,000, Nov 20, 2023 – Nov 19, 2024).
- 2024-12-03: RES 361-24, non-fair-and-open, $25,000, Business Entity Disclosure Certification submitted.
- 2025-01-07: RES 8-25, non-fair-and-open tax-appeal counsel, $42,000. The resolution says the firm has "not made any reportable disqualifying contributions…".
- Earlier: $1,000 each on 2020-03-16.

**Why only Medium.** These are gifts by individuals. They count against the firm only if the person owns more than 10% of it (N.J.S.A. 19:44A-20.7). The 2023 amendment's text is unclear on that attribution. Ownership is not in the record. **What settles it:** the firm's ownership disclosure (Chapter 271 form); a refund record.

### Control case: Thomas Greco

Greco gave $500 gifts in 2019–2020 (to Tucci, Petracco and Scarpelli). His first non-fair-and-open award came on 2021-11-30, more than a year later, so the statute was not triggered. This shows the check does not flag every donor.

---

## C2. 777 Bloomfield Avenue

**Already documented in this repo** (`reports/who_sells_to_whom.md`). New points here:

- **The deal.** The Township bought the building for $9.8M from 777 Nutley LLC and 413 Nutley LLC. The owners named in this repo's records are Grogan, Gerard Tucci (who signed the deed), Gambino and Canella. On 2025-09-16 Commissioner Tucci said: "I have a brother who is part of an investment group who actually purchased that property" (`2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf` p.49).
- **Built outside public bidding.** On 2025-01-07 Commissioner Evans said "the seller has the ability to do these renovations and do it much quicker than if we were to do it through public contracting law which we don't have to do" (`2025-01-07_minutes_BOC_Meeting_Minutes_-_1-7-25_414b6d.pdf` p.20). The Township said the cost would be met from the Board of Education's lease payments plus On3 PILOT revenue, with no residential tax increase ([Patch, Jan 10, 2025](https://patch.com/new-jersey/belleville/nutley-buys-building-school-district-no-tax-increase-officials); [nutleynj.org](https://www.nutleynj.org/news/post/20572/)).
- **The abstention claim vs the record.** On 2025-09-16 Evans said Tucci "has not participated in any votes, and on every item of the payments … on our bill list, he has abstained from voting on that item" (same minutes, p.46). The minutes show Tucci voting aye on the whole bill list on Jan 21, 2025 (a list that included $2.5M for the building), on Apr 1 and Jul 1, 2025, and on RES 271-24. The minutes may not record an abstention on a single line inside a list vote, so they cannot settle whether he abstained line by line; the clerk's roll-call record would.
- **The money.** Payments found in 2025 total $9,030,000, which is $770,000 short of the price. Minutes are missing for two meetings, which may hold the rest.
- **The bigger picture.** The Parks column of the bill lists rose from $10.3M (2020) to $21.3M (2026) (`department_columns_by_year.csv`). Some of that is likely this building.

**Why it matters (R4, R7).** A purchase-with-renovation lets a seller do construction that, done by the Township, would be publicly bid (N.J.S.A. 40A:11). The Local Government Ethics Law (40A:9-22.5) bars an official from acting where a relative has an interest.
**What settles it:** the contract of sale, appraisals, renovation scope and invoices, the closing statement, any Local Finance Board approval, and the vote record per payment (`05` item 4).

---

## C3. Prior-year reserve transfers outside the window

N.J.S.A. 40A:4-59 lets the board transfer the prior year's appropriation reserves "during the first 3 months" of the new year ([text](https://statutes.laws.com/2027/new-jersey/title-40-a/section-40-a-4/40-a-4-59/)). Of the 23 prior-year reserve transfers found, 19 fall in Jan–Mar. Four cite 40A:4-59 but were adopted much later:

| Measure | Adopted | Reserves of | Largest line | Note |
|---|---|---|---|---|
| RES 277-19 | 2019-11-07 | 2018 | $1,375,000 (from 8-01-802-200) | `2019-11-07_resolution_Resolutions_535108.pdf` p.30 |
| RES 309-23 | 2023-12-05 | 2022 | $280,000 | agenda total $1,500,000, labelled "2024 Budget" |
| RES 327-24 | 2024-11-07 | 2023 | $310,000 (Garbage) | agenda total $1,890,000; agenda lists it as 326-24 |
| RES 161-25 | 2025-06-17 | 2024 | $180,000 (Garbage) | |

Commissioner Evans (Revenue and Finance) introduced all four. No audit recommendation mentions them (`reports/audit_recommendations.csv`).
**Innocent explanations.** The reserves may have been formally cancelled and re-dedicated by another route; the statutory citation may be boilerplate; the Division may have approved them. **What settles it:** the CFO's and auditor's explanation and the year-end reserve schedules in the Annual Financial Statement (`05` item 3).

---

## C4. Change orders and contract growth

`change_orders_doubled.csv`: **39 contracts at least doubled** through amendments, 33 of them professional services, averaging 145.6% over the original. Change-order caps (N.J.A.C. 5:30-11, 20%) do not apply to professional services. Examples:

- Inglesino: RES 66-14, +300%.
- O'Toole Scrivo On3 counsel: $50,000 grew to $148,516 (RES 140-26).
- Millennium Strategies: RES 359-22, +225%.

**29 contracts started at or under $17,500 and were later pushed above it**; 17 of them are Viridian Environmental. Starting below the pay-to-play threshold and then amending upward is a known way to avoid fair-and-open procurement. It is also what happens when work turns out bigger than expected.
**What settles it:** the anticipated-value certifications and each amendment's justification (`05` item 5).

**One-bidder awards.** `bid_actions.csv` shows 17 awards on a single bid, totalling $5.2M, including Future Sanitation's 2014 solid-waste contract of $4.734M (RES 256-14). A single bid is legal but limits price competition.

---

## C5. Montillo Electric LLC

- Nutley's contracts with "Montillo Electric LLC, 319 Ridge Rd, Lyndhurst" were publicly bid: RES 321-23 (electrical, $90,000), RES 136-24 (generator, $1,124,000), RES 278-24 (extension) and RES 278-26 (time extension). Payments total $1,148,455 for 2024–2026, of which $903,764 was in 2025.
- On May 30, 2025 the Local Finance Board issued a Notice of Violation against former Lyndhurst Commissioner John Montillo Jr. He had voted on at least four school-related matters while the school district paid his company, Montillo Electric, LLC, $168,835 (2012–2017). The fine was waived ([Transparency NJ, July 25, 2025](https://transparencynj.com/2025/07/25/former-lyndhurst-commissioner-found-to-have-violated-ethics-rules-but-state-agency-waives-fine-due-to-vague-attorney-conversation/)).
- **The link to Nutley's vendor rests on the name and the Lyndhurst address only.** Nothing ties any Nutley official to the company. The concern is due diligence: whether Nutley's bid review looked at the company's ethics history and at the generator contract's extensions.

---

## C6. PILOTs and tax abatements

- The 2024 audit recommends that "the Township prepare a separate billing analysis that is agreed and reconciled to the tax abatement contracts" (`undated_financial_2024_Audit_1ec713.pdf` p.166). That means PILOT billings were not being checked against the contracts.
- On3's financial agreements share PILOT revenue with the schools, which is unusual: normally 95% goes to the town and 5% to the county ([TAPinto, Mar 6, 2019](https://www.tapinto.net/towns/nutley/sections/business-and-finance/articles/nutley-commissioners-approve-next-round-of-on3-projects-prism-drops-tax-appeals); [Planet Princeton](https://planetprinceton.com/2026/04/27/fact-brief-do-pilots-hurt-taypayers-schools-and-libraries/)).
- On3 PILOT revenue is being used to pay for 777 Bloomfield (C2). O'Toole Scrivo's On3 counsel contract nearly tripled (C4).
- A public OPRA request for On3 PILOT records was posted on OPRAmachine in Aug 2026 (seen in search; outcome not checked).
**What settles it:** PILOT billing and receipts reconciled to each financial agreement; how the school share is computed and paid (`05` item 6).

## C7. Controlled and off-budget entities

- Nutley Volunteer Emergency & Rescue Squad: the Public Safety director issued a 2020 statement on a financial review of the squad ([TAPinto, July 14, 2020](https://www.tapinto.net/towns/nutley/sections/government/articles/commissioner-alphonse-petracco-the-director-of-public-safety-of-the-nutley-board-of-commissioners-statement-on-financial-review-of-nutley-volunteer-emergency-rescue-squad)). The repo does not have the review itself.
- Trust accounts (police outside duty, escrow, affordable housing): the 2017 audit flagged outside-duty billing and collections (`undated_financial_2017_Audit_c752aa.pdf` p.158).
- The board met in closed session on 294 dates. Closed-session minutes are the record of what was discussed (`05` item 8).

## C8. Budget-process signals (routine alone, notable together)

- Emergency temporary appropriations recur most years, 14 in 2019.
- Chapter 159 grant insertions: 3–7 a year in 2016–2022, then 10 (2023), 12 (2024), 25 (2025) and 25 (2026).
- Year-end spending: Nov–Dec share of purchasing was 10–25%, highest in 2021 (24.8%).
- Surplus anticipated in the budget stays flat at about $4.6M–5.5M.
- The levy rose from $43.88M (2025) to $47.02M (2026). The 2024 levy sat exactly at the cap, using a $1.78M cap bank.

See `04` for how each was measured.

## C9. What the audits did not flag

The annual audit is a compliance audit. It is not a fraud examination, and the auditor is itself a professional-services appointee (R11).
- 2021 and 2022 audits: "NONE".
- 2023: payroll and health-benefit deductions.
- 2024: #2, the tax-abatement reconciliation (C6).
- 2025: #2, "ensure proper record retention and adherence to public contracts law".

None mentions the four late reserve transfers (C3), the pay-to-play timing (C1), or 777 Bloomfield (C2). The 2025 public-contracts finding is worth asking about directly: which contracts prompted it?

## C10. Name-match items (low priority)

- **"MAURO TUCCI"** appears in 18 semiannual June/December payment lines in the Parks column, totalling $86,328. They are listed among retirees, right after NJSHBP-RETIREE, so this is most likely a retiree health-benefit reimbursement. It is a name match only. Ask what the lines are for (`05` item 9).
- **Piro Zinna Cifelli (law firm), 2016:** $3,432,595.12 (2016-10-18) and $903,634 (2016-06-21). These are probably closing or trust pass-throughs: the 8 CB Realty purchase was $3,425,000. They make 2016 look concentrated in `purchasing_concentration.csv`. Confirm with the closing statements (`05` item 10).

## Not concerns (checked and set aside)

- Purchasing concentration is moderate. The top-10 payee share is 33–46% and HHI is 160–394. The top payee (Basso, solid waste) at 9–12% is expected for a garbage contract.
- The Nutley **Board of Education**'s financial problems (forensic audit, Oct 2026; [TAPinto](https://www.tapinto.net/towns/nutley/sections/education/articles/the-wild-west-overspending-accounting-overrides-nutley-boe-financial-situation-explained)) belong to a separate body. They matter here only because the district is now the Township's tenant at 777 Bloomfield.
