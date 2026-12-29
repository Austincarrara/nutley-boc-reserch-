# Leads round 2: county party money, shared vendors, the rent board, the library and gift dates

Researched December 29, 2026, after the related-entities, ownership and connection-map branches were merged (294 findings). This round follows the leads listed in [CONNECTIONS.md](../CONNECTIONS.md). "Not found" means not in the records I searched. Every item is a question, and each one has an ordinary explanation.

Pay-to-play filings are the yearly files `P2P_<year>_Contributions.csv` and `P2P_<year>_Contracts.csv` from the State Election Law Enforcement Commission (ELEC). Committee receipts and spending come from ELEC's public search, https://njelecefilesearch.com, using the entity numbers given below.

## Short version

| | Question | Amount | How strong |
|---|---|---:|---|
| CN1 | Did the Inglesino firm, the Township's main outside counsel, give Essex County joint-candidate committees more than Ordinance 3403 allowed while it kept getting professional-service contracts? | $5,500 (2020), $6,000 (2021), $3,000 (2022) | Strong on the gifts and awards; whether a county joint committee counted is a legal question |
| CN2 | Did Pennoni's gifts to the same Essex committees, some reported without the county's name, pass the limit before its yearly reappointments? | $8,600 in 2020; $5,000 in 2021 and $4,100 in 2022 reported as "Victory" | Strong on the 2020 gifts; the 2021–2022 match is by amount |
| CN3 | Tucci's committee dated four law-firm gifts from March 2024 as June 4, 2024, after the May 14 election, and first reported them in October | $5,500 as the donors reported it | Strong on the dates; the reason is unknown |
| CN4 | Two Rent Leveling Board members report rental income and rental property, and the code sets no landlord or tenant seats | | On the record; no conflict shown |
| CN5 | The county Democratic committee paid the Nutley Democratic committee $2,500, $2,400 and $2,400 in 2021–2023 | $7,300 | On the record; routine party support |
| CN6 | The library keeps deposits at Spencer Savings Bank, which is not on the Township's own list of depositories | $1.94M to $2.81M a year reported | Weak; the library is a separate body |

## What Ordinance 3403 covered

`2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf`, adopted December 4, 2018, effective 20 days later. ORD 3539 repealed it on January 16, 2024, back to January 1, 2023 (`2024-01-16_ordinance_BOC_Ord_3539_Adopt_96f775.pdf` p.1).

- **Contracts.** Professional services and extraordinary unspecifiable services, including "banking, insurance or other consulting service" (p.3, §1(a)).
- **Recipients that count.** (i) a Nutley candidate, candidate committee or joint candidates committee, or an office holder with ultimate responsibility for the award; (ii) "any Township of Nutley or County of Essex political committee or political party committee"; (iii) any continuing political committee or PAC "that regularly engages in the support of Township of Nutley municipal or County of Essex elections" (p.3). The definitions include "every political party committee of the County of Essex" and committees that regularly support Essex candidates (p.2).
- **Limits.** $300 a year to a candidate; $500 to a joint candidates committee for mayor or governing body; $300 to a Nutley party committee; "$500 maximum per calendar year to a County of Essex political committee or political party committee"; $500 to any PAC; and $2,500 in all, counting partners, officers and owners of 10% or more (pp.2, 4).
- **Look-back.** "within one calendar year immediately preceding the date of the contract or agreement" (p.3). This can be read as the 12 months before, or as the calendar year before. I tested both.
- **Other rules.** Gifts before the effective date don't count (§2). Renewals count as new contracts (§3). A sworn statement was required before each award (§4). A violation could be cured by a refund within 30 days after the ELEC report was published (§5). Only lowest-bid and emergency contracts were exempt; fair-and-open contracts were not (§6, p.6).

## Which "Victory" committees were Essex County committees

Many vendor filings name a recipient only as "Victory 2020", "Victory 2021" or "Victory 2022". ELEC's entity list shows the Essex County Democratic joint candidates committees under the candidates' names:

- 399056, "GILL RICHARDSON SEBOLD ... VICTORY 2020", Essex County, 2020 primary.
- 417681, "... ESSEX COUNTY VICTORY 2020", 2020 general.
- 422508, "SEBOLD LUCIANO GILL COOPER RICHARDSON & MERCADO", Essex County, 2023 primary. Its receipts run from 2021-02-22 to 2023-06-06.
- 454419, "SEBOLD GREER COOPER ... VICTORY", Essex County, 2023 general.

I matched unnamed "Victory" gifts to these committees' own receipts by contributor, amount and a deposit date 0 to 120 days later (`data/vendor_party_gifts_ord3403.csv`, `data/essex_committee_receipts.csv`):

- **Inglesino partners.** All 48 gifts to "Victory 2020", "Victory 2021" and "Victory 2022" match receipts of these Essex committees. For example, six partners gave $500 each on 2020-06-19 (P2P_2020 rows 3289, 3298, 3307, 3316, 3325, 3334), and committee 399056 records $500 from each on 2020-06-27. Six gave $166.66 or $166.70 on the same day (rows 3290, 3299, 3308, 3317, 3326, 3335), and the committee records those amounts on 2020-07-17.
- **Pennoni.** Its 2021 and 2022 "Victory" gifts match committee 422508 by amount: $3,000 on 2021-04-01 and $2,000 on 2021-06-24 (P2P_2021 rows 5655, 5702) against $3,000 on 2021-05-04 and $2,000 on 2021-09-16; $600, $1,500 and $2,000 in 2022 (P2P_2022 rows 5285, 5313, 5336) against $600 on 2022-04-29, $1,500 on 2022-06-30 and $2,000 on 2022-09-08. The committee also records a Pennoni $3,000 on 2021-02-22 and $500 on 2021-11-04 that Pennoni's filing does not show under those amounts, so the match is by amount, not one to one.
- **Millennium.** $350 on 2022-07-20 (P2P_2022 row 4644) matches $350 from Ed Farmer on 2022-09-22. $300 on 2022-09-29 (row 4599) has no match.
- **Not matched.** Pennoni's four "Victory 2020" gifts in 2019 ($4,200; P2P_2019 rows 6258–6261), Antonelli's $500 on 2020-10-20 (P2P_2020 row 104) and $500 on 2022-11-01 (P2P_2022 row 293), CME's "Victory 2019" $2,600 (P2P_2019 row 1382), and several CME "Victory 2021" gifts. CME's other 2021 gifts do match committee 422508.

## CN1. The Inglesino firm's Essex County gifts while it held Township legal contracts

- **The gifts.** The firm's partners reported these gifts to "Victory" committees, all matched to Essex County joint candidates committees:
  - 2020: $4,000.00 to the 2020 primary committee and $1,500.00 to the 2020 general committee, $5,500.00 in all (P2P_2020 rows 3289–3336).
  - 2021: $6,000.00 (P2P_2021 rows 3441–3528).
  - 2022: $3,000.00 (P2P_2022 rows 3463–3529).
  - Each partner's own share stayed at or under $1,000 a year, but the ordinance counts partners together (p.2).
- **The awards.** The Board awarded the firm professional-service contracts, several marked non-fair and open:
  - 2020-08-18, RES 184-20 and 185-20, special redevelopment counsel, Tucci (2020-08-18 agenda p.3).
  - 2020-11-17, RES 270-20 ($95,000) and RES 276-20 ($95,000), Evans (2020-11-17 agenda pp.2–3).
  - 2020-12-15, RES 300-20, OPRA and OPMA counsel, non-fair and non-open (2020-12-15 agenda p.3).
  - 2021: RES 74-21 and 75-21 (2021-04-06), RES 232-21, 250-21 and 251-21 (2021-09-21), RES 276-21 (2021-10-19), RES 346-21 and 351-21 (2021-12-07).
  - 2022: RES 133-22 (2022-05-03), RES 158-22 (2022-06-07), RES 321-22 and 322-22 (2022-11-14), RES 360-22 (2022-12-06).
- **The test.** Under the 12-month reading, the August 2020 awards came after the June 2020 gifts. Under the prior-calendar-year reading, the 2021 awards followed the 2020 gifts, and the 2022 awards followed the 2021 gifts. In each case the firm's total was over $500 and over the $2,500 aggregate.
- **Ordinary explanation (possible).** A joint candidates committee for county candidates may not be a "County of Essex political committee" or a PAC under the ordinance. The firm may have filed the sworn statement and been cleared, or cured a gift by refund.
- **How sure.** High on the gifts, the matches and the awards. Whether the ordinance was breached is an open legal question.
- **What would settle it.** The firm's sworn statements under §4 for each award, and any refund records under §5.

## CN2. Pennoni's Essex County gifts before its reappointments

- **The gifts.**
  - 2020: $8,600 to "Essex County Victory 2020, JCC" (P2P_2020 rows 4615, 4624, 4633, 4668, 4669). Committee 399056 records Pennoni $600 on 2020-03-11 and $3,000 on 2020-06-20, and committee 417681 records $2,000 on 2020-09-10.
  - 2021: $5,000 reported as "Victory 2021, JCC" (P2P_2021 rows 5655, 5702), plus $500 to "Essex County Victory 2023, JCC" (row 5742), which is not over $500 by itself.
  - 2022: $4,100 reported as "Victory 2022" or "Victory 2023" (P2P_2022 rows 5285, 5313, 5336).
  - 2019: $400 to the Essex County Democratic Committee (P2P_2019 row 6215), under $500, and $4,200 to "Victory 2020" (rows 6258–6261), not matched.
- **The awards.** RES 283-20 (2020-12-01, $165,000), RES 350-21 (2021-12-07, $165,000), RES 28-22 (2022-01-18, non-fair and open) and RES 341-22 (2022-12-06, $165,000), all sponsored by Scarpelli.
- **The test.** The 2020 gifts were over $500 before the December 2020 award on either reading. The 2021 awards followed the 2020 gifts. If the 2021 and 2022 "Victory" gifts went to the Essex committee, the January and December 2022 awards also followed gifts over $500.
- **Ordinary explanation (possible).** Same as CN1. Pennoni may also have treated the joint committee as outside the ordinance.
- **How sure.** High for 2020. Medium for 2021–2022, because that match is by amount.
- **Already in the repo.** CONNECTIONS.md item 1 raised the 2020 gifts and left the unnamed "Victory" gifts uncounted. This item adds the committee match.

## Other vendors checked against Ordinance 3403

| Vendor | Gifts that count | Awards 2019–2022 | Result |
|---|---|---|---|
| Antonelli Kantor Rivera | $350 to "Essex County Democratic Committee (Victory 2022)" on 2022-08-05 (P2P_2022 row 276); $500 "Victory 2022" on 2022-11-01 (row 293), not matched | RES 350-22, 2022-12-06 | Not over $500 on confirmed gifts |
| CME Associates | Some 2021 "Victory 2021" gifts match committee 422508; Greg Valesi gave Kelly $300 and $500 in Sept–Oct 2022 (P2P_2022 rows 1292, 1293) | RES 59-21, 2021-03-16, before the 2021 gifts | No gift over the limit found before the award; the Kelly gifts came later |
| Millennium Strategies | $350 matched, $300 unmatched, 2022 | RES 277-20, RES 182-21, change orders | Under $500 |
| Neglia | $225 and $300 to Tucci (P2P_2019 row 5475; P2P_2020 row 4227) | RES 146-20, RES 78-22 | Not over $300 |
| Hendricks Appraisal | $200 to Evans (P2P_2019 row 3416) | Yearly contracts | Not over $300 |
| Delta Dental | $300 "Victory 2022" (P2P_2022 row 2400), not matched | RES 291-19, RES 354-21 | Under $500 |
| Reliance Graphics | Essex party gifts of $3,000 to $21,750 | Printing | Probably not a professional service |
| O'Toole Scrivo | $1,000 each from two partners to Tucci, 2020-03-16 | No Township contract found before 2024 (payments start 2024-02-20) | No award in the ordinance period found |
| All vendors | No vendor in the sweep reported a gift to a Nutley municipal party committee | | Nothing to test |

## CN3. Law-firm gifts dated in March by the donors and in June by Tucci's committee

- **What the donors reported.** Chasan Lamparello Mallon & Cappuzzo reported $2,000 to Tucci's committee on 2024-03-01 (P2P_2024 row 1155). Thomas R. Kobin of that firm reported $1,000 on 2024-03-14 (row 1188). Kevin J. O'Toole reported $1,000 and Thomas Scrivo $2,500, both on 2024-03-18 (rows 5827, 5836).
- **What the committee reported.** Its 2024 third-quarter report, filed 2024-10-10, lists "LAMPARELLO, CHASAN" $2,000, Kevin J. O'Toole $1,000 and Thomas P. Scrivo $1,000, all dated 2024-06-04, and "KOBIN, LISA" $1,000 on 2024-06-04 (`tucci_2024_3839444.pdf` pp.5–6; campaign_contributions rows 968, 969, 971, 972). Lisa Kobin and Thomas R. Kobin have different first names, so I do not treat them as the same person.
- **The election reports.** The 29-day pre-election report (filed 2024-04-15), the 11-day report (filed 2024-05-02) and the 20-day post-election report (filed 2024-06-03) do not list these gifts. The election was 2024-05-14. The gifts first appear on the report filed four months after the election.
- **Other gifts compared.** In 2020, Kobin's $1,800 dated 2020-02-25 by the donor (P2P_2020 row 701) is dated 2020-04-07 by the committee (row 1071), and Lite DePalma's $500 dated 2020-03-02 (row 3772) is dated 2020-04-07 (row 1038). Neglia, O'Toole and Scrivo in 2020, Antonelli to Petracco, and Fairview to Kelly match within a day (`data/donor_vs_committee_dates.csv`).
- **Ordinary explanation (possible).** A committee reports the date it received a check, which can be later than the date the donor wrote it. Checks can also be held. The Scrivo amount differs, which TR10 already covers.
- **How sure.** High on the dates. The reason is unknown.
- **Already in the repo.** TR10 covers the Scrivo amount and notes the Chasan dates. This item adds that none of the March gifts appeared on the reports filed before or just after the election.

## CN4. Rent Leveling Board members who report rental income

- **The code.** §532-7 creates a board of "seven regular members and two alternate members" who act "in the event of absence or disqualification". Members are "appointed by the governing body" for three years, without pay (eCode360, Chapter 532). I found no rule reserving seats for landlords or tenants. ORD 3380 (2018) changes hardship and capital-improvement procedures, not membership.
- **The disclosures.** Lori Ann Monaco lists "Rental Income FAP", Franklin Avenue Properties, and Monaco Realty LLC or List4Lower Realty LLC (FDSFiles_19.pdf pp.32–33; FDSFiles_13.pdf pp.24–25). Stephen Tedesco lists "Social Security/Real Estate" and fourteen "Rental Property" interests, several in Nutley (FDSFiles_13.pdf pp.30–33). The other members' disclosures show no rental business.
- **The minutes.** Posted minutes from October 2024 to November 2026 show both members present at meetings. None records a recusal, abstention or conflict. In 2025 the board heard tenant complaints about 3 Franklin Avenue (2025-02-13 minutes p.2; 2025-04-10 p.1; 2025-05-08 p.1; 2025-06-12 p.1; resolved by 2025-11-13 p.1). Nothing shows who owns that building, so I do not link it to Franklin Avenue Properties.
- **Ordinary explanation (likely).** Landlords can serve on rent boards, and a member would step aside only if a matter touched the member's own property. No such matter appears in the minutes.
- **How sure.** High on the disclosures and the code. No conflict is shown.

## CN5. County party payments to the Nutley Democratic committee

- The Essex County Democratic Committee reported payments to the Nutley Democratic committee of $2,500 on 2021-11-05 (ELEC entity 421579), $2,400 on 2022-11-10 (entity 430646) and $2,400 on 2023-11-14 (entity 443065) (`data/essex_committee_payments_to_town_committees.csv`). It paid other town committees in the same weeks.
- Its expense search returned no records for 2019 and 2020, so those years are not checked.
- No payment to a commissioner's own campaign appears in the expenses available.
- Commissioner Evans gave $500 to the Essex joint committee 454419 on 2025-11-17, listed with employer "Township of Nutley" (ELEC entity 454419 contributions). That is a personal gift, not a vendor gift.
- Evans, Scarpelli and Kelly have been elected to local party committees, and a 2025 campaign list names Evans "Nutley Democratic Chair" (PARTY_COMMITTEES_AND_SOURCES.md). I found no commissioner listed among the county party's officers (https://www.essexdems.org/leadership).
- **Ordinary explanation (likely).** County parties routinely fund town committees before elections.

## CN6. The library's deposits at Spencer Savings Bank

- Spencer Savings Bank reported a "Deposit Account" for the Nutley Free Public Library dated 2008-02-01, with amounts of $2,564,988.13 (P2P_2022_Contracts row 17142), $2,814,489.84 (2023 row 19043), $2,526,362.00 (2024 row 17905) and $1,944,229.24 (2025 row 25231). The $9.85M in CONNECTIONS.md is these four yearly amounts added together, not one balance.
- The Township's cash management plans name its depositories: Capital One, Citizens, TD Bank, US Bank, Valley National and the New Jersey Cash Management Fund in 2024 (2024-05-21 reorg resolutions p.18), and Capital One, Liberty Bank, TD Bank, US Bank, Valley National and the fund in 2026 (2026-04-07 resolutions p.17). Spencer is not listed. The library board is separate and adopts its own plan.
- The library trustees' disclosures show no Spencer Savings employment or interest: Greenfeder (FDSFiles_12.pdf pp.53–58), Ritacco (FDSFiles_13.pdf pp.7–9), Salvatore Scarpelli (FDSFiles_10.pdf pp.7–9), Osieja (FDSFiles_13.pdf pp.60–62), Ruffo (FDSFiles_13.pdf pp.36–37). Salvatore Scarpelli is not shown to be Commissioner Joseph P. Scarpelli; the names differ.
- No library audit or interest rate is posted, so I could not compare rates.
- **Ordinary explanation (likely).** Spencer is a local bank, and the library may have named it in its own depository resolution.

## Board of Education vendors and Township vendors

- **Inglesino.** The firm reports Nutley Board of Education legal services of $140,246 (P2P_2021_Contracts row 11585), $184,054 (2022 row 11189), $134,605 (2023 row 13360), $210,749 (2024 row 11420) and $36,172.50 (2025 row 18650). The Township paid Inglesino firms on bill lists from 2016 to 2026. This overlap is already in `reports/cross_board_audit/05_shared_vendors.csv` (rank 4).
- **Acrisure.** It reported employee-benefit brokerage for the Township (2021-01-01) and the Board of Education (2021-07-01), paid by commissions (P2P_2021_Contracts rows 193, 379).
- **Board of Education only.** Chasan Lamparello ($11,476.50 in 2024 row 3486; $110,020.50 in 2025 row 6950), Schenck Price ($95,957 in 2019; $61,624 in 2020; $18,672.50 in 2024), Lerch Vinci & Higgins, McManimon, Wilentz, Acacia and Di Cara Rubino show no Township bill-list payments. Only Chasan shows gifts to a commissioner (CN3).
- **Ordinary explanation.** School boards hire their own professionals, and a firm can serve both bodies lawfully.

## Belleville vendors and Tucci's Belleville tenure

- Neglia worked for Nutley from at least 2010 (RES 154-10, 2010-06-15, Tucci sponsoring), before Tucci became Belleville's manager in 2016 (CONNECTIONS.md). Belleville's Neglia contracts include a Main Street traffic study (2018-10-30) and Municipal Stadium work (2020-05-22 and 2020-06-23, P2P_2020 row 13016 and P2P_2021 row 14426). Nutley's later Neglia awards were RES 146-20 (2020-07-09, $7,600) and RES 78-22 (2022-03-15, $37,400), both Tucci sponsored.
- Millennium worked for Nutley from at least 2010 (RES 206-10) and reported Belleville grant writing from 2016-06-01 ($51,600; P2P_2022 row 12726). Nutley's Millennium awards were mostly sponsored by Evans.
- **Result.** Both firms worked for Nutley years before Tucci's Belleville job, so the timing does not suggest the Belleville job brought them to Nutley.

## Companies in the property deals

- The State business list gives 777 Nutley LLC (0451057006, formed 2023-12-08) and 800 Nutley LLC (0451005838, formed 2023-08-07), both in Florham Park (`data/state_business_registry.csv`). It gives no members.
- Deed signers already recorded: Robert Grogan for 800 Nutley, LLC (Essex instrument 2026041811) and Gerard Tucci as managing member of 413 Nutley, LLC (instrument 2026000770) (`data/ownership_links.csv`).
- SEC full-text search found no filing naming 777 Nutley, 800 Nutley, 413 Nutley or Diamond Spring Real Estate. The LCI 100 Metro filings name Laulima Capital Investors as sponsor (BANK 2020-BNK27 term sheet, accession 0001539497-20-000814).
- The county register's images need a browser.

## Checked and found normal

- No vendor reported a gift to a Nutley municipal party committee in the 2019–2025 pay-to-play files.
- Antonelli, Millennium, Neglia, Hendricks and Delta Dental were not over the Ordinance 3403 limits on confirmed gifts.
- Most donor and committee dates match within a day.
- The Rent Leveling Board minutes record no recusal, and no matter is tied to a member's property.
- Neglia and Millennium worked for Nutley before 2016.
- No library trustee disclosed a Spencer Savings tie.

## Leads I couldn't close

- Whether a county joint candidates committee counted under Ordinance 3403. That is a legal question.
- County committee expenses for 2019 and 2020, which the ELEC search did not return.
- The Nutley Democratic committee's own reports, which returned no itemized contributions in the ELEC search.
- Library audits, bank resolutions and interest rates.
- LLC members, which need paid State reports or the county register.

## Draft records requests (none sent)

- **CN-D1. Sworn statements under Ordinance 3403.** To the Nutley Clerk: "Every sworn contribution statement received under Section 4 of Ordinance 3403 from Inglesino, Webster, Wyciskala & Taylor, LLC and Pennoni Associates, Inc. for contracts awarded from December 24, 2018 to December 31, 2022, and any notice or refund under Section 5."
- **CN-D2. Gift dates.** To the Nutley Clerk, for forwarding if needed, or a request to the committee's treasurer: "The deposit records for contributions to the Committee to Re-Elect Mauro G. Tucci dated March to June 2024, including the gifts from Chasan Lamparello Mallon & Cappuzzo, Kobin, Kevin J. O'Toole and Thomas Scrivo."
- **CN-D3. Rent Leveling Board.** To the Nutley Clerk: "The resolutions appointing Rent Leveling Board members from 2018 to 2026, and any written recusal or conflict notice filed by a member."
- **CN-D4. Library deposits.** To the Nutley Free Public Library Board of Trustees: "The board's cash management plan and depository resolutions for 2022 to 2025, the GUDPA eligibility notices from its banks, and the yearly audit's list of bank balances and interest."
- **CN-D5. Nutley party committee reports.** To the Nutley Clerk, if held locally: "Any campaign finance reports of the Nutley Democratic County Committee filed with the Township."
- **CN-D6. Company owners.** To the Nutley Clerk and Planning Board secretary: "Any ownership disclosure filed by 800 Nutley, LLC, 777 Nutley, LLC or 413 Nutley, LLC."
