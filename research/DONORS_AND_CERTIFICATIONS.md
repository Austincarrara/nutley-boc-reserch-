# Donors, gift certifications and emergency contracts

Researched December 24, 2026. This is the fifth part of the research, after [FINDINGS.md](FINDINGS.md), [ORGANIZATIONS.md](ORGANIZATIONS.md), [CONNECTIONS.md](CONNECTIONS.md) and [GIFT_LIMITS_AND_OVERSIGHT.md](GIFT_LIMITS_AND_OVERSIGHT.md). It compares what contractors certified about campaign gifts with what the State's election file (ELEC) shows. It also traces Petracco's largest donor and lists the no-bid emergency contracts I found since 2016.

"Not found" means not in the posted records I searched. `python3 research/build_research.py` rechecks the Township quotations, votes, gifts and payments. It can't recheck outside websites.

## Short version

| | Finding | Amount | How strong | What would settle it |
|---|---|---:|---|---|
| R | The Township's labor law firm gave Petracco $1,000. Six months later Petracco introduced its next contract, which says the firm gave nothing reportable in the past year | $1,300 in gifts; $75,000 contract | Strongest lead in this research | The signed certification, and any refund |
| S | Three more firms show the same kind of gap | $2,800 in gifts | Strong for one, weaker for two | Same, plus who owns each firm |
| T | A national transit union gave Petracco the State maximum twice. I found no reason for it | $32,800 | On the record; the reason is unknown | Who asked for it, and why |
| U | A 2022 riverbank "emergency" shows no payment to the contractor in the four years since | $100,000 cap | Strong question | Whether the work was done, and by whom |
| V | ShopRite gave to all five commissioners, who later approved its liquor license transfer | $15,600 in gifts since 2010 | On the record; weak alone | |
| W | An April 2024 "emergency" for accounting help came three months after the finance chief left, and names no one to be paid | $25,000 cap | On the record | Who was hired, and the invoices |

## R. The labor law firm

**The law.** For a no-bid ("non-fair and open") contract over $17,500, a firm can't have made a reportable gift to a sitting member's campaign in the year before. It also can't make one "during the term of that contract" (N.J.S.A. 19:44A-20.5). The line for a reportable gift dropped from over $300 to over $200 after the June 2023 primary ([Skadden summary](https://www.skadden.com/insights/publications/2023/04/new-jersey-governor-signs-significant-pay-to-play)). So the $300 gift below counts only under the newer line. The $1,000 gift counts under either.

**What happened with Antonelli, Kantor and Rivera**

| Date | Event | Source |
|---|---|---|
| Dec 6, 2022 | First contract, $75,000, for December 2022 through 2023. Petracco introduces it | RES 350-22, `2022-12-06_resolution_BOC_Resolutions_-_12-6-22_567e8e.pdf` p.19 |
| Oct 19, 2023 | The firm gives Petracco $300, during that contract | ELEC row 301 |
| Dec 5, 2023 | $45,000 more on the first contract, and a second one for $75,000 through 2024. Petracco introduces both. The second says the firm "has not made any reportable contributions" in the past year | RES 304-23 and 305-23, `2023-12-05_resolution_BOC_Resolutions_-_12-5-23_556523.pdf` pp.5–6 |
| Apr 4, 2024 | The firm gives Petracco $1,000, during the second contract | ELEC row 316 |
| Oct 15, 2024 | 194 days later, a third contract for $75,000. Petracco introduces it and reads the same statement aloud: the firm "has not made any reportable contributions" in the past year | RES 294-24, `2024-10-15_resolution_BOC_Resolutions_-_10-15-24_35b8d1.pdf` p.25; `2024-10-15_minutes_BOC_Minutes_-_10-15-24_2fedb3.pdf` pp.39–40 |

ELEC lists the giver as the firm itself (type "BUSINESS/CORP"), not one of its lawyers. So unlike finding 1, there is no question about who owns it. Petracco received both gifts and voted yes all four times. The firm has been paid $280,655.00 since 2023.

The October 2024 resolution also cites a firm "proposal dated December 1, 2024", 47 days in the future. That may mean an old form was edited without a new certification in hand.

**Added in the eighteenth review.** The second contract was also paid past its limit: $79,782.50 on order 24-00807 against $75,000. I found no vote raising it. Some of those bills may belong to the first contract, which ended $11,545.00 under its limit ([HHHH](DEBT_BUDGET_FORMS_AND_LEAVE_PAY.md)).

**What is new here.** The repo's older table of 32 gifts to check (`reports/boc_knowledge_report.md`) already lists these gifts by timing, along with O'Toole Scrivo's in S. It doesn't compare them with what the firms certified.

**Against**
- A gift can be cured if the firm asks for it back and gets it within 60 days (N.J.S.A. 19:44A-20.9). The file shows no refund, but I can't rule one out.
- I haven't seen the certification, only what the resolution says about it.
- The campaign could have listed the firm by mistake for one of its lawyers.
- The firm was first hired before either gift. Its 2026 contract came more than a year after the last one.
- Petracco has introduced every labor counsel contract I found since 2010, so that part is routine. The file shows no gifts from the firm that had the work before, Scarinci & Hollenbeck.
- Only ELEC can decide whether there was a violation.

## S. Three more firms

I compared the 421 resolution pages since 2016 that mention a gift certification with every gift of $200 or more. Besides the firm in R and the one in [finding 1](FINDINGS.md#1-gifts-during-a-no-bid-contract), three matched. All are in `data/certifications_vs_gifts.csv`.

| Firm | Gifts | Contract | Weak point |
|---|---|---|---|
| **Dassa-Haines Architectural Group** | $250 from the firm and $250 from Joseph Haines to Tucci, Mar 21, 2024 | RES 323-24, 231 days later: $38,000, introduced by Tucci. Says the firm made no reportable gifts | Only just over the $200 line. No vote or minutes are on file. Haines also co-owned [285 Nutley Avenue](LIMITS_LIFTED.md#qqqqqq-the-house-at-285-nutley-avenue), where the Township agreed in 2022 to cover the owners' own negligence |
| **O'Toole Scrivo** | $1,000 each from Kevin O'Toole and Thomas Scrivo to Tucci, June 4, 2024 | Given during RES 296-23 ($25,000, no-bid). RES 361-24, 8-25 and 9-25 followed within 217 days, up to $117,000 in all | The gifts count as the firm's only if each owns more than 10%. No record on file says |
| **Bruno & Ferraro** (Township Attorney's firm) | $300 from the firm to Petracco, Oct 19, 2023 | Two days after RES 259-23, and 362 days before RES 300-24 | Each contract is capped at $15,000, under the $17,500 line, so the State ban may not apply |

- The Dassa-Haines resolution says the contract will bar "Viridian Environmental Consultants" from giving. That is a different company, so the wording was probably copied from another contract (`2024-11-07_resolution_BOC_Resolutions_-_11-7-24_307a8a.pdf` p.11).
- Tucci seconded RES 296-23 and RES 361-24, and voted yes on both.
- The statement was read aloud. On the Township's recording of December 3, 2024, RES 361-24 says the firm and its owners "have not made any reportable disqualifying contributions to a political or candidate committee … in the previous one year". The two $1,000 gifts were six months old. The Board also added $25,000 to the firm's contract on August 20, 2024 (RES 214-24), 77 days after the gifts.
- **What this suggests.** The Township may be accepting these statements without checking them against ELEC's public file. That check takes minutes.
- **Against.** Some of these donors gave long before their firms were hired. Thomas Scrivo gave Tucci $1,000 in March 2020, and Steven Martino (finding 1) gave Tucci $1,750 between 2012 and 2020. Their firms' first Township contracts I found were in November 2023 and April 2022.
- **A second test.** I also looked for every individual donor of $100 or more since 2015 among the people named in 1,514 contract pages. It found only Martino and the insurance agency in [finding K](GIFT_LIMITS_AND_OVERSIGHT.md#k-the-insurance-agency-and-nutleys-gift-limit).
- **Limit.** A partner who is named in neither the firm's name nor the contract would still be missed.

## T. The transit union's $32,800

The Amalgamated Transit Union's national political account is Petracco's largest donor. It gave three times: $1,000, $15,400 and $16,400 (ELEC rows 319 to 321). That is a fifth of the $166,225 Petracco has reported since 2010.

- **It fits the State maximum exactly, twice.** A political committee may give a candidate $16,400 per election (N.J.S.A. 19:44A-11.3). The first two gifts add up to $16,400 for the May 2024 election. The third, reported June 2, 2026, came two years after that election. ELEC's export still labels it 2024, as it does all of Petracco's later gifts. If it really was counted toward 2024, the total would be twice the limit, so the campaign's own report is worth checking.
- **Federal records confirm it.** The union's own IRS filings list all three to Petracco's committee, for "NJ Township Commissioner" ([IRS bulk data](https://forms.irs.gov/app/pod/dataDownload/dataDownload)).
- **It is unusual.** Only two other New Jersey candidates' own committees ever got more than $15,000 at once from this account: Craig Coughlin's Assembly campaign ($17,300) and Jim McGreevey's run for Jersey City mayor ($16,400). Other town and county candidates since 2020 mostly got $500 to $2,500 (`data/transit_union_gifts.csv`).
- **An earlier Nutley gift.** The same account gave $8,200 in March 2020 to Daniel Carnicella, who ran for commissioner that May and lost. That was also the State maximum at the time.
- **What I couldn't find.** Nothing on file connects Petracco, Carnicella or the Township to the union. The Township has no contract with it that I found, and Petracco's financial disclosures list a deli and rental property.
- **Against.** Unions may lawfully back candidates. Counted across two elections, these gifts are within the limit, and they were publicly reported.

**Correction.** My last report said labor groups gave Petracco $5,600. That left out this account, because ELEC files it as a trade association. The right figure is $38,400 of $41,950 given to all members. [That section](GIFT_LIMITS_AND_OVERSIGHT.md#union-gifts-and-labor-contracts) is now fixed.

## U. Emergency contracts since 2016

New Jersey lets a town skip bidding when an emergency "requires the immediate delivery of goods or the performance of services" (N.J.S.A. 40A:11-6). These are the ones I found. Details are in `data/emergency_contracts.csv`.

| Date | Contractor and reason | Cap | Paid |
|---|---|---:|---:|
| Jun 8, 2016 | F. Basso takes over the garbage contract | none stated | not traced |
| Nov 20, 2018 | Suburban/City Inspection, elevator checks after the last firm closed | $16,100 | $16,000 |
| Nov 20, 2018 | **Gabriele Roofing**, Public Safety roof | $45,000 | $45,000 |
| Jan 15, 2019 | Cummins, fire engine | $38,959 | $33,117 |
| Apr 7, 2020 | Millennium Strategies, COVID grants | none; $180 an hour | $25,920 |
| Aug 17, 2021 | Caravella, demolition at 537 Franklin Avenue | $175,000 | $175,000 |
| Nov 14, 2022 | **Sanzari, Third River bank** | $100,000 | **none found** |
| Dec 19, 2023 | **Koch 33 Ford**, vehicles | $156,579 | $156,579 |
| Apr 2, 2024 | **No firm named**, temporary accounting help | $25,000 | not traced |
| Apr 16, 2024 | FF1, fire engine | $10,581 | $10,581 |
| Apr 15, 2025 | Montana, sewer main | $60,000, later $60,821 | $60,821 |
| Mar 3, 2026 | **Gabriele Roofing**, garage and Town Hall roofs | $395,000 | $393,000 |

**The riverbank.** RES 326-22 warned that the next big storm could undermine Passaic Avenue, collapse the sidewalk and break utility lines (`2022-11-14_resolution_BOC_Resolutions_-_11-14-22_e65b89.pdf` p.12). It passed 3-0, with two members absent. The bill lists show no payment to Sanzari until March 2025, and that $560,000 was for a different job, cleaning the Memorial Park pond (RES 339-24). I found no later mention of the riverbank job in any posted record. Either the work wasn't done, someone else did it, or the payment isn't posted. If the danger was real, it matters which.

**The vehicles.** The emergency notice for this purchase is on file, and it is plain. On December 15, 2023, Petracco certified to the Purchasing Agent that the "Date of emergency" was "August 31, 2021". The reason given was that vehicles were destroyed in Ida and "it has been difficult to purchase replacement vehicles due to supply chain issues". The Purchasing Agent approved it for up to $170,000 (`2023-12-19_resolution_BOC_Resolutions_-_12-19-23_449dac.pdf` p.38, handwritten; I read the page image). The law requires the notice to give "the time of its occurrence", and this one does. The question is whether a 27-month-old loss still "requires the immediate delivery of goods". See [finding 8](FINDINGS.md#8-the-december-2023-vehicle-emergency).

**The roofer.** Gabriele has now had both emergency roof contracts, in 2018 and 2026. Tucci introduced each. It has also been the Township's regular roofer. See [finding N](GIFT_LIMITS_AND_OVERSIGHT.md#n-the-395000-emergency-roof).

**537 Franklin Avenue looks ordinary.** The Township paid exactly the cap. Tucci said insurance would cover it, and the 2021 audit shows $204,528.62 in insurance money (p.93). The audit doesn't say which claim that was. The resolution blames "a storm" without naming or dating it. Tucci later called it "a partial roof collapse" (`2022-05-03_minutes_BOC_Minutes_-_5-3-22_8af240.pdf` p.15).

**The Storm Ida orders stand out more against this list.** The Board publicly approved emergencies as small as $10,581. I still found no public award for the five Ida orders, worth $2,155,113, in [finding 2](FINDINGS.md#2-storm-ida-work).

## V. ShopRite and its liquor license

- **Gifts.** Nutley ShopRite, its owner or a manager gave $15,600 to all five current members since 2010: Petracco $6,000, Tucci $5,600, Evans $2,000, Kelly $1,000 and Scarpelli $1,000. Of that, $10,200 came between February 2023 and April 2024 (`data/shoprite_gifts.csv`).
- **License.** On January 7, 2025 the Board voted 5-0 to move a bar's liquor license to ShopRite Wines & Spirits (RES 6-25, introduced by Kelly).
- **Store.** On November 18, 2026 the Planning Board approved a two-story liquor store beside the supermarket, 9-0.
- **Against.** License transfers are routine, and the resolution says the application was complete and the funding was reviewed. Neither commissioner on the Planning Board voted on the store. No one mentioned the gifts at the vote. The gift limits above cover contracts, not licenses. The Township also buys small amounts of groceries from the store.

## W. The accounting emergency and the finance chief's office

RES 85-24 (April 2, 2024) says the finance chief "abruptly departed his position" and that this "constitute[s] an emergency pursuant to N.J.S.A. 40A:11-6". It lets the Purchasing Agent pay up to $25,000 for temporary help. It passed 4-0, with Kelly absent (`2024-04-02_resolution_BOC_Resolutions_-_4-2-24_63399e.pdf` p.12).

| Finance chief | Dates in the audits |
|---|---|
| Rosemary Costa | to February 28, 2022 |
| John Ditinyak | March 1, 2022 to January 2, 2024 |
| Heather McNamara | January 23 to April 5, 2024 |
| Stephanie Santana | from April 5, 2024; last signs January 20, 2026 |
| Deyanira Bartlett | from February 2, 2026 (RES 21-26) |

- **Timing.** "His" fits Ditinyak, who had been gone three months. The Board had already hired a replacement on December 19, 2023, through Phoenix Consulting Group at $150 an hour (RES 348-23). That contract states no cap. Phoenix has been paid $46,000.50 on it.
- **Who was paid.** The resolution names no one. One individual who appears nowhere else on the bill lists got five round payments from the finance department, $15,560 in all, from February to May 2024 (orders 24-00528, 24-00711, 24-00985, 24-01030 and 24-01270). The first two came before the resolution. The lists don't say what they were for, so this is only a possible match. `[LEAD-UNVERIFIED]` *Added January 1, 2027:* all five divide evenly by $80 an hour (36, 30, 35, 45.5 and 48 hours), which fits temporary help and makes the match a little stronger.
- **Why it may matter.** Auditors made no recommendations for 2021 or 2022, then two each for 2023, 2024 and 2025. The 2024 ones include reconciling the tax-deal billings in [finding C](ORGANIZATIONS.md#3-tax-deal-billings-that-dont-match-collections). The timing overlaps with the turnover; it doesn't prove a cause.
- **Against.** The amount is small, bills had to be paid, and State filings were due. The wording may also have been loose, since McNamara left that same week.
- **Checked and fine.** Santana's four-year term is dated January 1, 2024, before Santana arrived. State law sets that date (N.J.S.A. 40A:9-140.10), and Evans explained it at the meeting.

## Checked, and nothing found

- **A possible match, dropped.** One $2,500 Tucci donor has nearly the same name as ShopRite's president. The donor lists a different business, so I didn't count it.
- **Other business donors.** I checked about 30 more against payments and agendas, including All Purpose Cleaning ($3,000 to Petracco) and Jamie's Cigar Bar ($6,000 to Tucci). I found no Township contract with any of them.
- **The former Township Attorney's firm.** Two people with partners' surnames each gave Tucci $500 in May 2016, seven months before contracts to Piro, Zinna, Cifelli, Paris & Genitempo (RES 353-16 and 355-16). Both list other businesses, so the link is surnames only. `[LEAD-UNVERIFIED]`

## Records to request

1. The signed Business Entity Disclosure Certifications for RES 305-23, 294-24, 323-24, 296-23, 214-24, 361-24, 8-25 and 9-25, and any gift refunds.
2. The ownership disclosures for O'Toole Scrivo and Iacullo, Martino & Reinitz.
3. Petracco's ELEC reports for October 2023, April 2024 and June 2026, which should show the checks themselves.
4. For the riverbank: the emergency notice, any contract or invoice, and photos from before and after.
5. The Township's procedure, if any, for checking certifications against ELEC.
6. For the accounting emergency: the written notice, and the invoices behind the five orders listed in W.

## Limits

- Gifts come from the ELEC export on file. It may be incomplete, and it lists the date the campaign reported. For one union gift that is three weeks earlier than the union's own date.
- **A search error, now fixed.** My earlier phrase searches could miss words split across two lines of a scan. I reran the main "not found" claims on unbroken text, including the ones about the Storm Ida firms, the riverbank, the transit union, the rescue squad loss, the Raiders club and the sewer commission. They held. The rerun added the accounting emergency in W, 25 certification pages in S, and 12 pages in [finding O](GIFT_LIMITS_AND_OVERSIGHT.md#o-certifying-to-an-ordinance-that-wasnt-there), where 17 meetings became 18.
- The IRS file covers only what the union filed electronically.
- Several resolutions here were posted unsigned, so their votes come from minutes or later copies.

## Sources outside the Township record

- [Skadden: 2023 changes to New Jersey's gift rules](https://www.skadden.com/insights/publications/2023/04/new-jersey-governor-signs-significant-pay-to-play)
- [IRS political organization filings, bulk data](https://forms.irs.gov/app/pod/dataDownload/dataDownload), file A–G dated December 20, 2026
- [New Jersey's 2023 campaign finance act](https://pub.njleg.gov/Bills/2022/AL23/30_.HTM)
