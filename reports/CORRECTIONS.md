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

- A $24,442 payment to Guardian Title on Dec 2, 2025,, on which Tucci abstained. Worth asking whether it relates to the 777 closing.
- Dassa-Haines change order RES 107-26 ($10,900 → $27,700), another contract pushed over $17,500.
