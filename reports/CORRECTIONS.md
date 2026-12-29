# Corrections log — 2026-12-29

A review of the round 1 and round 2 Walsh Act research (`reports/walsh_act/`, branch `research/walsh-act-round2`, commit 19df9e2). Every claim below was checked against the meeting packets, minutes, audits and ELEC rows in `data/boc.sqlite3` (page text, not the original PDFs) and against the statutes in the `law_sections` table. Everything here remains a **concern to check**, not a finding of wrongdoing.

Edited text carries "(corrected 2026-12-29: …)" or "(updated/added 2026-12-29)" notes. Where a CSV or report comes from a script, the script was fixed and rerun: `report_walsh_act_checks.py`, `report_connections.py` and `report_business.py`.

**Totals:** 12 material corrections, 15 minor.

## Material corrections

| # | File(s) | Old claim | New claim | Evidence |
|---|---|---|---|---|
| M1 | `03` C2; `05` #4, #18, next steps; `06` §2b; `07` rank 3 and leads; `who_sells_to_whom.md` §2.1 (`report_business.py`) | About $770,000 of the 777 Bloomfield price is "missing". The minutes of two unposted meetings may hold the rest. | It is not missing. The 2025 audit shows the full $9,800,000 for Ord. 3574 disbursed in 2025 ($8,000,000 note plus $1,800,000 from the Capital Improvement Fund), with nothing left unexpended. The posted bill lists show $9,030,000, so $770,000 was paid outside them, most likely at the Dec 1, 2025 closing. Only the closing statement would show how. | 2025 audit p.113 (C-3), p.114 (C-4) |
| M2 | `03` C2 | Round 1 said the minutes might not record line-item abstentions on bill lists, so the abstention statement could not be tested. | The minutes do record them. Tucci voted "Aye except" on 777 lines on May 6, Jun 3, Jun 17 and Jul 15, 2025, and was absent twice. He seconded and voted a plain "Aye" on the full bill lists of Jan 21 ($2.5M for the building), Apr 1 ($255,000) and Jul 1, 2025 ($425,000), $3,180,000 in all. Minutes for two meetings are not posted. This contradicts the Sep 16, 2025 statement that he abstained on every payment item. | 2025 minutes, as cited in `03` C2 |
| M3 | `07` rank 1 and correction 4; `06` §3; `05` #17; `reserve_to_capital_sweeps.csv` (`report_walsh_act_checks.py`) | About $9.5M of prior-year reserves swept into the Capital Improvement Fund, 2019–2026. | About **$9.9M**: $9,254,000 in the audits' Capital Improvement Fund schedules (C-6) for 2019–2025, plus at least $599,000 in RES 83-26 (Apr 2026). For 2022 reserves (RES 309-23), C-6 credits $1,709,000, against $1.5M in the resolution and $1,412,025 in the reserve schedule. The CSV now carries 7 C-6 audit rows. | 2019–2025 audits, C-6 pages (e.g. 2023 audit p.116, 2020 audit p.120) |
| M4 | `03` C3 table; `07` rank 1; `06` §3 | RES 277-19's "largest line" was $1,375,000. RES 327-24's and RES 161-25's largest lines were garbage. The sweeps came "mostly from inside-cap group insurance and salary lines". | $1,375,000 is RES 277-19's total paid into the fund. The largest source each time was Group Insurance: $700,000 (277-19), $450,000 (327-24) and $600,000 (161-25). Group insurance was the largest single source in most years, but not in RES 309-23. Salary lines and many small operating lines make up the rest. | `2019-11-07_resolution` pp.30–31; 2024-11-07 and 2025-06-17 resolutions |
| M5 | `03` C4; `04` #5; `06` §6; `07` rank 7; `viridian_change_orders.csv` (`report_walsh_act_checks.py`) | 29 contracts that started at or under $17,500 were pushed over it, 17 of them Viridian. 15 Viridian change orders "crossed" $17,500. | 29 change-order **resolutions** covering about **15 contracts**, 5 of them Viridian's. Only 4 Viridian orders in the table actually crossed the line (RES 128-18, 113-19, 279-19, 64-24), plus one order missing from the table on the $15,000 groundwater contract. 15 of the 23 orders left a contract above the line. The CSV keeps the old test as `total_above_17500`, and `crossed_17500_with_this_order` now requires the prior total to be at or under $17,500. | `change_orders` table; regenerated CSV |
| M6 | `06` §5, §7; `07` rank 4; `05` #22 | RES 144-25 ($177,996.71) was an unexplained settlement document; the question was who pays whom. | It is the Township refunding PB Nutclif. On 3/22/2022 the Essex County Construction Board of Appeals found $127,608.31 improperly charged to the developer's escrow, and a second appeal found $52,418.81. The Township agreed to refund $141,893.52 and return $36,103.19 of escrow (PO 25-01885). | 2025-06-17 resolutions p.7 |
| M7 | `07` leads; `06` §5 | No ELEC donor links for the 777 investors. | Grogan, Canella and Gambino: none. But a Gerard Tucci (employer Newark Pool Co., the business Commissioner Tucci disclosed) gave Commissioner Tucci's committees $2,385 in six gifts, 2012–2016. That was 8+ years before the purchase, it is a same-name match, and it was already listed in `ownership_links.md`. | `campaign_contributions`; `reports/ownership_links.md` |
| M8 | `connections.md` §1 (`report_connections.py`) | The O'Toole Scrivo row counted all of its gifts as O'Toole Scrivo's. | 5 of those gifts ($3,948 to Kelly and Tucci) came from people at O'Toole Fernandez Weiner Van Lieu, an earlier, different firm that the name match caught. Gifts from people listing O'Toole Scrivo itself: 4 ($4,000). A footnote now says so. The pay-to-play rows in `03` and `06` were unaffected. | `campaign_contributions` employer field |
| M9 | `03` C1c | Gifts by individuals count against the firm only through 19:44A-20.7, and the 2023 amendment left the attribution unclear. | The attribution rule is **19:44A-20.6**, which treats gifts by an owner of more than 10% as the firm's; "interest" is defined in 20.7. 20.6 was not amended in 2023, so the rule still applies. Ownership is still unknown. | `law_sections` 19:44A-20.6, 20.7 |
| M10 | `03` C1a; `04` B | Antonelli Kantor Rivera's $300 gift was tested only against RES 305-23. | The gift also fell inside the term of the firm's earlier non-fair-and-open labor-counsel award, RES 350-22 ($75,000, Dec 1, 2022 – Dec 31, 2023). On the same night as RES 305-23, the Board also approved RES 304-23, a $45,000 change order to the firm. | 2022-12-06 agenda p.4; 2023-12-05 agenda p.3 |
| M11 | `06` §1b | 7 gift–award pairs within 365 days, and Searle only before RES 70-12 and RES 31-14. | It is 7 rows but 6 distinct pairs (Antonelli is listed twice). The same data also shows Searle $500 gifts followed by awards whose agenda text does not say "fair and open": RES 67-15 ($34,500, 18 days after a Feb 13, 2015 gift) and RES 308-16. From 2018 to 2024 the Searle awards are described as fair-and-open. | `pay_to_play_all_vendors.csv`; agendas |
| M12 | `03` C8; `04` #13 | Only the 2024 levy sat exactly at the cap. | The 2025 levy ($43,876,408.12) also equals its maximum allowable, with a $1,862,161 capital-improvements exclusion. The 2026 levy is $1,823,456 under its cap. | `reports/levy_cap.csv`; `budget_levy` |

## Minor corrections

| # | File(s) | Old | New | Evidence |
|---|---|---|---|---|
| m1 | `03` C3, C9 | "No audit mentions" the reserve transfers. | The audits record them in the reserve and C-6 schedules but make no comment or recommendation. | audit C-6 pages; `audit_recommendations.csv` |
| m2 | `03` control case | Greco's 2021 award came more than a year after his gifts. | RES 323-21 was $5,000, below the line. The first award above it, RES 299-24 ($81,000, 2024-10-15), came 4+ years after his last gift. The conclusion is unchanged. | 2021-11-30 and 2024-10-15 agendas |
| m3 | `03` C5; `06` §4 | Montillo's Nutley contracts were "publicly bid". | RES 321-23 is described as fair-and-open. The agenda does not say how the generator contract was awarded. | agendas for RES 321-23, 136-24 |
| m4 | `03` C5; `04` #16 | Montillo identity: Medium. | Confirmed (round 2): no Nutley-official tie and no gifts. Impropriety confidence Low. | `06` §4 |
| m5 | `06` §1b; `07` rank 10 | ShopRite gave to all five commissioners; $15k–$27k a year. | The store gave to four commissioners; an employee gave to the fifth (Scarpelli). Several gifts were added. Purchases ran $4,371–$27,156 a year, and were above $17,500 in 2016 and 2023–2026. | `campaign_contributions`; bill lists |
| m6 | `03` C2 | Ethics-law wording cited 40A:9-22.5 for a "relative". | It is 22.5(d). "Immediate family" (22.3) means only a spouse or a dependent child in the same household, so for a brother the question is "personal involvement". | `law_sections` |
| m7 | `03` C1b | The Dassa-Haines resolution "refers to" a disclosure certification. | It quotes the certification text. Its next clause names Viridian, apparently a copy error. | 2024-11-07 resolutions p.11 |
| m8 | `06` §3 | "Six of the eight" resolutions fall outside the window. | Six of the **seven** found; the 2020 resolution was not found. RES 1-21 replaced RES 316-20, which called the same $500,000 a 2020 budget transfer under 40A:4-58. | 2020-12-15 resolutions p.11; 2020 audit C-6 p.120 |
| m9 | `06` §5; `07` rank 4 | Inglesino "litigation counsel", about $2.89M. | Redevelopment and litigation counsel: $2,888,198 on lines naming Inglesino, versus $2,910,500.29 across all name variants in `who_sells_to_whom.md`. | bill lists |
| m10 | `01` R1 | "The person who certifies the books is also a voting legislator." | The commissioner who directs finance is a voting member and the vice president; the appointed CFO certifies the books. | minutes; budget and audit certifications |
| m11 | `01` R2 | Nutley test: "four transfers after March". | Updated to the round-2 finding: yearly sweeps into the Capital Improvement Fund, 6 of 7 outside the window. | `06` §3 |
| m12 | `prior_year_reserve_transfers.csv` (`report_walsh_act_checks.py`) | A column named as if it held the transfer amount. | Renamed `largest_amount_in_first_900_chars` (it is a text-scan heuristic). | script |
| m13 | `elec_summary_review.md` | "ELEC refuses automated access", so nothing could be checked. | Round 2 reached ELEC's public search API (`report_walsh_act_elec_live.py`) and confirmed the itemized gifts. Summary totals and filing dates are still unchecked. | `elec_live_*.csv` |
| m14 | `elec_summary_review.md` | Refund status of the gifts unknown. | ELEC's live data shows no refund or adjustment of either gift. | `elec_live_refund_check.csv`; `06` §1a |
| m15 | `elec_summary_review.md` | Turn Out Uniforms' $200 gift to Petracco listed as a pay-to-play timing item. | Added: exactly $200 is not **above** the $200 reporting threshold, so on its own it would not count under 19:44A-20.5. | 19:44A-8 as amended by P.L.2023 c.30 (LFN 2023-14) |

## Checked and confirmed accurate

- Pay-to-play law: the >$200 reporting threshold since P.L.2023 c.30, the $17,500 limit, and that party-committee gifts no longer bar awards since 2023 (19:44A-20.5); 20.8 certification; 20.9 60-day refund cure.
- Budget-transfer law: 40A:4-58 (last two months; no transfers from the Capital Improvement Fund) and 40A:4-59 (first three months, prior-year reserves); both need a 2/3 vote.
- 47 and 231 days (gift-to-award gaps in `03` C1); ELEC rows 301, 316, 971, 972, 973 and 1008.
- 777 Bloomfield: $9,030,000 on bill lists (92%) paid before the deed; BAN of 3/14/25 at 4.25%; about $340k first-year interest; 2/3 bond-ordinance vote.
- Capital Improvement Fund balances: 2021 $3,133,612; 2022 $3,237,296; 2025 $5,922,451 (C-6).
- Montillo $1,148,455 paid, 2024–2026. The Local Finance Board decision is about Lyndhurst (Bergen County): violations of 40A:9-22.5(d) and (e), $200 fine waived.
- Inglesino about $2.89M; closed sessions on 294 dates / 553 entries; MAURO TUCCI 18 bill-list lines, $86,328.
- Levy figures ($43.88M 2025, $47.02M 2026); RES 294-24 certification text.
- Walsh Act statutes 40:72-10, -11, -12 and 40:73-6.
- `connection_explorer_review.md`: accurate, no change.
- Spot checks of `02` comparative cases (Musto, Hague, Matthews).

## Could not be verified

- The original PDFs (not on the box). Everything was checked against stored page text; the 2025 audit text is stored mirror-reversed and was read reversed.
- Refunds of gifts made outside ELEC's records (for example, by a committee's own R-1 filings).
- Firm ownership (Form BE / Chapter 271 disclosures), so whether any individual donor holds more than 10% of a vendor.
- Which 777 Bloomfield owner is the commissioner's brother, and the closing statement showing how the last $770,000 was paid.
- The resolution for the 2020-reserve ($280,000) transfer booked in the 2021 audit.
- The full text of Viridian's change order #2 on the $15,000 groundwater contract.
- Most external cases in `02_comparative_case_file.md` beyond the spot checks.
- `overview.html` and `boc_knowledge_report` were not re-audited line by line.

## Also worth a look (new, not corrections)

- A $24,442 payment to Guardian Title on Dec 2, 2025, on which Tucci abstained. Worth asking whether it relates to the 777 closing. (Updated in the second review: it was paid the day after the deed, from the same column as the 777 payments; no other Guardian Title payment is on any bill list.)
- Dassa-Haines change order RES 107-26 ($10,900 → $27,700), another contract pushed over $17,500. (Updated in the second review: the change order was never adopted online. The work was rescinded and re-awarded at $27,700 as a new contract; see R2-M3.)


## Second review pass (2026-12-29)

Scope: the files the first pass skipped were re-read line by line: `boc_knowledge_report.md`, `overview.html`, `connections.md`, `connection_explorer_review.md`, `names_newly_found.md`, `ownership_gaps.md`, `elec_summary_review.md`, `opra_requests.md`, `who_sells_to_whom.md` and `ownership_links.md`. Every quotation in them was machine-checked against its cited page: 364 of 409 in the knowledge report and 74 of 111 in the smaller reports matched automatically, and every miss was read by hand. The misses were quotes spanning two pages, shortened titles, statute text and OCR spellings, except for the two citation fixes below. Every case in `walsh_act/02_comparative_case_file.md` was re-checked against a primary or news source. Generated files were fixed in their scripts and rebuilt. The `overview.html` tests/eval line now says they were not rerun, because pytest isn't installed on this box.

### Material

| # | File | Old | New | Evidence |
|---|---|---|---|---|
| R2-M1 | `report_boc.py` → `boc_knowledge_report.md` §timing, `campaign_timing.csv`; `overview_boc.py` → `overview.html` "gifts from a firm close to a contract" | All 32 timing rows were presented alike, and the overview table showed them as contract leads | 12 of 32 rows pair a gift with a resolution that is not a contract: 10 of Commissioner Evans's own gifts against RES 127-16, 132-16, 84-20, 92-20 and 97-20 (his appointments and budget items), Ferraro against RES 35-13 (a designation), and Santoro against RES 297-25 (a tax exemption). The new column `resolution_is_contract` marks them, and the overview keeps only the 20 contract rows | The cited resolutions' own text |
| R2-M2 | `report_walsh_act_checks.py` → `reserve_to_capital_sweeps.csv`; `06` §3; `07` rank 1; `03` C3; `01` R2; `05` #16 | The 2020-reserves ($280,000) resolution was "not found", so "six of the seven resolutions found" were outside the window | It is RES 285-21, adopted Nov 4, 2021 (5-0), read into the minutes. It moves $1,680,000 of 2020 reserves: $1,400,000 to Snow Removal O/E and $280,000 to the Capital Improvement Fund, citing "R.S. 48:4-59" (sic). The count is now **7 of 8** outside the 3-month window, so the concern is stronger | `2021-11-04_minutes_BOC_Minutes_-_11-4-21_6864d8.pdf` pp.30–31; 2021 audit C-6 p.121 |
| R2-M3 | `report_walsh_act_checks.py` → `change_orders_doubled.csv` (new `adoption_record` column); `03` C4; `07` | Dassa-Haines RES 107-26 was listed as another contract pushed over $17,500 by change order ($10,900 → $27,700) | RES 107-26 ($16,800) is on the May 5, 2026 agenda only; the posted resolutions skip from 106-26 to 108-26, and no vote is recorded. On May 19, 2026 the Board rescinded RES 54-26 (RES 122-26) and awarded a new $27,700 non-fair-and-open contract with a disclosure certification (RES 123-26), 4-0 with Tucci absent. The firm's ELEC gifts (Mar 21, 2024) are outside the one-year window. **The lead is weaker**; what remains is why the March value was $10,900 | `2026-05-05_agenda_BOC_Agenda_-_5-5-26_46d9b3.pdf` p.3; `2026-05-19_resolution_BOC_Resolutions_-_5-19-26_605ab6.pdf` pp.2–5; RES 54-26 of Mar 3, 2026 (its posted vote form is blank) |

### Minor

| # | File | Old | New | Evidence |
|---|---|---|---|---|
| R2-m1 | `elec_summary_review.md` | "The report's timing table has 20 rows" | 32 rows, of which 20 are contract rows (6 Antonelli, 8 O'Toole, 6 others) and 12 are not contract matches | `campaign_timing.csv` |
| R2-m2 | `viridian_change_orders.csv`; `06` §6 | RES 128-18 was one row; "plus an order missing from the table on the $15,000 groundwater contract" | Two rows: Tremont Garage $8,614.00 ($15,100 → $23,714) and 228 Chestnut St. $2,428.39 (→ $17,727.45). Both crossed $17,500, and the "missing" order is the second one | `2018-05-15_resolution_Resolutions_2dbe50.pdf` p.3 (resolution titled "Change Order No. 1", total $11,042.39) |
| R2-m3 | `overview.html` (777 bullet), `connection_explorer_review.md` | Only the bill-list total, $9,030,000 | Adds that the 2025 audit shows the full $9,800,000 disbursed in 2025 ($8,000,000 notes + $1,800,000 Capital Improvement Fund) | 2025 audit C-3 p.113 and p.116, checked against the original PDF from nutleynj.org |
| R2-m4 | `connection_explorer_review.md` §2 | The list of Tucci's other abstentions left out Dec 2, 2025 | Adds "Aye, with the exception of Item Number 25-04024" (Guardian Title Services, $24,442.00) | `2025-12-02_minutes_…4d9c5b.pdf` p.5; `2025-12-02_bill_list_…77d4b9.pdf` p.2 |
| R2-m5 | `connection_explorer_review.md` | RES 379-25 quote cited to resolution p.52 | The quoted wording is on the agenda (p.2); the resolution words it slightly differently | `2025-12-16_agenda_BOC_Agenda_-_12-16-25_a9deda.pdf` p.2 |
| R2-m6 | `report_business.py` → `who_sells_to_whom.md` | Brother quote uncited | Cited; adds pointers (not proof) on the brother: ELEC Gerard Tucci's employer is Newark Pool Co., the business in the commissioner's 2020 disclosure; myhomepro.org lists Gerard Tucci as owner of Nutley Pools; *The Observer* (Nov 24, 2015) names a brother Thomas Tucci Jr. | `2025-09-16_minutes_…c9bd55.pdf` p.49; `FDSFiles_20.pdf` p.10 |
| R2-m7 | `who_sells_to_whom.md` (OPRA list, 777 notes); `05` #18; `06` §2b | "the record of the last $770,000" | The closing statement showing how it was paid outside the bill lists, plus the Guardian Title invoice for P.O. 25-04024 | as R2-m3, R2-m4 |
| R2-m8 | `06` §2b | "(one of whose owners is a commissioner's brother)" | Changed to say the commissioner stated that his brother is in the investment group; which owner is the brother is not shown | `2025-09-16` minutes p.49 |
| R2-m9 | `02` B.3 Wildwood | "almost $609,000" for the three officials | Over $608,900 for Byron, over $286,500 for Troiano and over $103,000 for Mikulski | NJ Attorney General release |
| R2-m10 | `02` Roque (West New York) | "about $250,000 in bribes", "June 2015" | $200,000 alleged, 2007–2014, tried on a single count of commercial bribery (acquitted Dec 21, 2016) | NorthJersey.com |
| R2-m11 | `02` Jersey City | "date of the later change not verified"; "1913–1960s" | Mayor-council plan effective July 1, 1961 | Local Geohistory Project |
| R2-m12 | `02` Hoboken | *Bucino v. Malone* "not re-read" | Re-read: Walsh Act since 1915; Plan D voted at the 1952 general election | 12 N.J. 330 (1953) |
| R2-m13 | `02` Atlantic City | "by direct petition" | Effective July 1, 1982; "direct petition" flagged as unconfirmed | Local Geohistory Project |
| R2-m14 | `07` | (none) | Adds a "Second review" section with the reframed leads | as above |
| R2-m15 | `overview.html` header | "Tests: 531 passed Eval: 36/36" | States that they were not rerun at this build | pytest isn't installed on the box |

### Confirmed in this pass

- `boc_knowledge_report.md` and `who_sells_to_whom.md` rebuild from the database identically apart from the build date (before this pass's script changes).
- `elec_summary_review.md`:
  - 9 of 37 elections show expenses above contributions.
  - RES 294-24 passed 5-0; Kelly was absent for RES 305-23.
  - Antonelli's yearly bill-list sums total $276,805.
  - There is one negative ELEC row (318 Realty, −$500, 2018).
  - The 19:44A-20.27 heading is correct.
- `connection_explorer_review.md`: the $9,030,000 bill-list total, Tucci's ABSTAIN on ORD 3562 and the RES 379-25 votes are correct.
- 777 Nutley, LLC on the bill lists: 13 lines, $9,046,750 = $9,030,000 + the $1,750 fee refund (Feb 3, 2026) + $15,000 (Dec 1, 2026).
- 413 Kingsland (lot 17) last sold for $100,000 on Dec 18, 2023 (Book 20230, Page 76854), matching the repo; NJParcels shows lot 18 now exempt.
- 2025 audit (original PDF): C-3 p.113 (BAN $8,000,000; $9,800,000 disbursed; $1,800,000 from the Capital Improvement Fund) and p.116 (ORD 3574 authorized $9.8M; $9.8M paid or charged). C-6, 2019–2025: $9,254,000.
- `02` cases confirmed as written:
  - Musto: 1981 indictment, 1982 conviction, 7 years.
  - North Bergen: Bunero and Longo, 5 years (Nov 12, 2015); Wiley pleaded guilty Sept 11, 2012.
  - Wildwood: re-indictment July 31, 2023; Byron's plea; the case against Troiano and Mikulski was dropped.
  - Fallacara: 72 months.
  - McCallum: Dec 2, 2025.
  - Bid Rig: 44 charged; Cammarano $25,000.
  - *Cuccia v. LFB*, A-2462-22 (Oct 15, 2024).
  - OSC reports on Parsippany (9/17/2024), Irvington (7/8/2025), Conner Strong/PERMA and Edgewater; the SCI Orange report (1998).
  - LFN 2023-14.
  - Bloomfield and the Board of Education forensic audit ($9M).
  - The Walsh Act list matches; Sea Isle City left July 1, 2007.
  - Hague; Nucky Johnson (1941, 10 years); Usry (indicted 1989).

### Open items retried

| Item | Result |
|---|---|
| ELEC Form BE / Chapter 271 filings | Not reached. The ELEC pay-to-play download got a 403 and then a bot-check page. Still unverified |
| 777 closing statement and deed | The deed (Dec 1, 2025) is known only from a hand-read county record. The closing statement isn't online. The OPRAmachine request holding the installment agreement got a 403. Audit: the $770,000 was disbursed in 2025 outside the bill lists |
| Which owner is the brother | Pointers only (R2-m6). Still unproven |
| $280,000 2020-reserve resolution | **Found**: RES 285-21 (R2-M2) |
| Viridian change order #2 | **Found**: the 228 Chestnut part of RES 128-18 (R2-m2) |
| Original PDFs | They can be downloaded from nutleynj.org (`remote_documents.url`). The 2025 audit and the Dec 2, 2025 bill list were checked against their originals; the rest were not |

### Still unverified

- Firm ownership (Form BE / Chapter 271), and so whether any donor holds more than 10% of a vendor; the ELEC pay-to-play data.
- The 777 closing statement, the installment agreement, the Guardian Title invoice, and which owner is the brother.
- Refunds of gifts made outside ELEC's records.
- Whether RES 107-26 was withdrawn or adopted without being posted.
- Atlantic City "by direct petition".
- The original PDFs other than the two named above.
- The tests and the eval were not rerun.
