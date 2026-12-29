# Connection map: how the areas link up

Built December 29, 2026. This section is new. An interactive version is the Page "Nutley Board of Commissioners – Connection Map" (https://cursor.com/canvas/store-abf18007-c0fa-4100-ba79-9d71d00b0a8c/82400915-fc56-44f9-b452-05415685cce1). The earlier write-up (December 24) follows below it, unchanged.

Everything here comes from public records: Township minutes, agendas, resolutions, ordinances and bill lists; ELEC campaign reports; ELEC pay-to-play filings (Form BE, 2019–2025, in `/workspace/elec-p2p`); financial disclosure statements; and land-use records already in this repository. A connection is a documented fact, not an accusation. Most of them have an ordinary explanation, which is given against each one.

## How the map was made

`research/build_network.py` reads the database and the ELEC files and writes two tables:

- `data/network_nodes.csv`: 3,630 nodes. They are 1,104 firms, 969 people, 819 measures, 300 findings, 169 companies (from business filings), 151 public bodies, 70 properties, 40 political committees and 8 officials.
- `data/network_edges.csv`: 8,845 edges. Each one has a source. (Rebuilt December 29, 2026 after the related-entities and ownership tracks were merged, so the eleven RE and OW findings are in the map. Rebuilt again after leads round 2, so CN1 to CN6 are in the map.)
  - Votes: 3,213 voted_on, 374 absent_for and 19 abstained_on edges, plus 819 sponsored.
  - Money and contracts: 894 awarded_contract, 888 donated_to (from committee reports), 628 paid_by_township, 64 vendor_reported_gift (a gift a vendor itself reported to ELEC) and 48 reported_contract_with.
  - Jobs, roles and ownership: 369 employed_by, 185 income_from, 175 appointed_to, 175 owns and 124 officer_of.
  - Property and land use: 60 party_to_deal, 30 represented, 26 located_at, 16 appeared_for, 15 partner_of and 1 registered_agent_for.
  - Links to findings: 539 appears_in_finding.
  - Same or possibly same person: 36 same_person and 80 possibly_same_as.
  - Family: 3 related_to.

How names were matched:

- Firm names were matched after removing punctuation and endings such as Inc. and LLC. Known spelling variants were joined by hand (the Piro firm, the Inglesino firm, the Township and the Board of Education).
- A person's name was joined across tables only when a second fact matched, usually a shared employer or firm. Those links are called same_person and marked "probable".
- A person whose name matched but nothing else did stays a separate node, linked by a "possible" possibly_same_as edge. These links are never used as evidence below.
- Each finding was linked to the people and firms named in its own text.
- Pay-to-play gifts were kept only where the recipient is a Nutley official or a local or county committee (Nutley, Essex, Belleville, Bloomfield, Clifton, the 28th District). Gifts to committees elsewhere are counted on the firm's node but not drawn.
- The ELEC pay-to-play tables repeat each gift once for every contract a firm reports, so gifts were de-duplicated before they were counted.

Centrality was measured on the people-and-money graph, leaving out roll-call votes. Leaving out the officials, the nodes that link the most separate parts of the map are:

- the Planning Board, the Board of Education and the Zoning Board
- Nutley Park ShopRite (land use, donations and redevelopment)
- Pennoni Associates (engineering, donations, findings)
- several land-use board members and applicants' professionals
- Gaccione Pomaco
- 777 Nutley, LLC

Of the officials, Commissioner Evans touches all seven themes.

## Top connections not stated in any earlier finding

Each one was checked against the source files named. "Confidence" means how sure we are that the facts are right and connected, not how serious they are.

### 1. Pennoni's Essex County party gifts while Ordinance 3403 was in force

- **What the records show.**
  - ORD 3403 was adopted on 2018-12-04. Evans introduced it. It barred the Township from giving a professional services or extraordinary unspecifiable services contract to a business that, in the year before, gave more than $500 in a calendar year to a County of Essex political or party committee (2018-12-04_ordinance_Ord_3403_Adopt_becc10.pdf pp.2–4).
  - Pennoni's own pay-to-play filings list gifts to "Essex County Victory 2020, JCC" (a joint candidates committee): $600 on 2020-02-13, $3,000 on 05-28, $2,000 on 07-23 and $1,000 plus $2,000 on 10-15. That is $8,600 in all (P2P_2020_Contributions.csv rows 4615, 4624, 4633, 4668, 4669).
  - It also gave $400 to the "Essex County Democratic Comm, CPC" on 2019-04-04 (P2P_2019 row 6215), $500 to "Essex County Victory 2023, JCC" on 2021-09-30 (P2P_2021 row 5742) and $900 to DiVincenzo for Essex County Executive on 2022-02-24 (P2P_2022 row 5284).
  - Other "Victory 2020/2021/2022, JCC" gifts do not name a county, so they are not counted here.
  - The Commission then re-appointed Pennoni as Township engineer: RES 283-20 on 2020-12-01 ($165,000, Scarpelli sponsoring, 5–0; 2020-12-01 agenda p.3) and RES 350-21 on 2021-12-07 (5–0).
  - ORD 3539 repealed 3403 on 2024-01-16, citing the State's Elections Transparency Act, which voided local pay-to-play rules from 2023-01-01 (2024-01-16_ordinance_BOC_Ord_3539_Adopt_96f775.pdf p.1).
- **Why it is new.** GIFT_LIMITS_AND_OVERSIGHT.md lists the county-party test under 3403 as "not tested". This is that test.
- **Innocent explanation.** A joint candidates committee may not count as a "County of Essex political committee" under the ordinance. The firm may also have filed the sworn statement the ordinance required and been cleared.
- **Confidence: high** for the facts. Whether they broke the ordinance is an open legal question.

### 2. The labor counsel's county-party gifts before its first Nutley award

- **What the records show.**
  - Antonelli Kantor Rivera first got the Township's labor counsel work under RES 350-22 on 2022-12-06 (Petracco sponsoring). It was renewed under RES 305-23, 294-24, 322-25 and 295-26, and the Township paid it $276,805 over 2023–26.
  - Its 2022 filing lists $600 to DiVincenzo on 01/23/2022 (P2P_2022 row 265), $350 to the "Essex County Democratic Committee (Victory 2022)" on 08/05/2022 (row 276) and $500 to "Victory 2022" on 11/01/2022 (row 293).
  - In 2023 it gave the Essex County Democratic Committee $3,000 (02/24), $1,500 (05/23) and $2,500 (11/08) (P2P_2023 rows 277, 301, 321).
- **Why it is new.** The firm's gifts to Petracco were known. Its county-party gifts in the year before its first contract, while 3403 still applied to 2022 awards, were not.
- **Innocent explanation.**
  - Only $350 is plainly to the county party. The $500 "Victory 2022" gift may be a different committee, so the $500 limit may not have been passed.
  - The 2023 gifts fall inside the period the State law voided.
- **Confidence: medium.**

### 3. Chasan Lamparello: Board of Education work and Tucci gifts dated after the election

- **What the records show.**
  - Chasan Lamparello Mallon & Cappuzzo reports Nutley Public Schools contracts of $11,476.50 (P2P_2024_Contracts row 3486) and $110,020.50 (P2P_2025_Contracts row 6950). It also reports Passaic Valley Sewerage Commission (PVSC) work in every year from 2019 to 2025.
  - The firm reports these gifts to Tucci's committee: $1,800 from Thomas R. Kobin on 02/25/2020 (P2P_2020 row 701), $2,000 from the firm on 03/01/2024 (P2P_2024 row 1155) and $1,000 from Thomas R. Kobin on 03/14/2024 (row 1188).
  - Tucci's committee records the $2,000 from the firm and a $1,000 gift from Lisa Kobin both on 2024-06-04, after the May 2024 election, and Kobin's $1,800 on 2020-04-07 (campaign_contributions rows 969, 968, 1071; tucci_2024_3839444.pdf).
- **Why it is new.** The December 24 write-up says no Township work was found for this firm. The school-district contracts and the mismatch between the two sets of dates are new.
- **Innocent explanation.** The Board of Education is a separate body that the Commission does not vote on. Tucci was also a PVSC commissioner, which would explain the tie. The dates may just differ between when a gift was given and when it was deposited.
- **Confidence: high** for the facts. The meaning is unclear.

### 4. The Township's ballot printer gives heavily to the Essex County Democratic Party

- **What the records show.**
  - The Township paid Reliance Graphics $13,950 (2016-05-03 bill list p.2), $25,122.81 (2020-06-04 p.1) and $28,250 (2024-08-06 p.1). The 2020 contract is described as "Ballot printing and mailing".
  - The firm's own filings list gifts to the Essex Democratic committees of $3,000 (2019), $21,750 (2020, "Victory 2020 Essex"), $5,000 (2021), $8,000 (2022), $9,500 (2023), $8,000 (2024) and $12,000 (2025). That is $67,250, mostly undated (rows 6799, 5051, 6381, 6008, 7772, 7287, 7747).
- **Why it matters.** It joins election administration with county party money.
- **Innocent explanation.** Printing is probably not a professional service under ORD 3403. The county's election printers are few, and this one gives across the county.
- **Confidence: high** for the facts. **Concern: low.**

### 5. Township professionals fund the County Executive while a commissioner holds a County job

- **What the records show.**
  - These gifts to DiVincenzo for Essex County Executive come from the firms' pay-to-play filings:
    - O'Toole Scrivo, $15,600: Kevin O'Toole and Thomas Scrivo gave $2,600 each on 2022-03-29 and $5,200 each on 2025-04-25.
    - The Inglesino partners, $3,000: six gifts of $500 on 2022-02-15.
    - Pennoni, $1,500.
    - Antonelli Kantor, $600.
    - Neglia, $500.
  - Commissioner Scarpelli is an Essex County employee (Executive Secretary, County Mental Health Advisory Board; see data/connections.csv).
- **Innocent explanation.** These firms also work for the County and give widely. Nothing shows the gifts were tied to Nutley decisions.
- **Confidence: high** for the facts. **Concern: low.**

### 6. A Rent Leveling Board member reports rental and realty businesses

- **What the records show.**
  - Lori Ann Monaco's financial disclosures for 2020 (FDSFiles_19.pdf pp.32–33) and 2026 (FDSFiles_13.pdf pp.24–25) list "Rental Income FAP". They also list business interests in Franklin Avenue Properties, Monaco Realty LLC and List4Lower Realty LLC.
  - The Rent Leveling Board hears landlords' applications for rent increases (ORD 3380, 2018).
- **Why it is new.** She appears only in the name index. No finding links a landlord interest to this board.
- **Innocent explanation.** Rent boards often include a landlord member on purpose. The 2018 rules on who sits on the board, and the board's minutes, were not found.
- **Confidence: high** for the facts. **Concern: low to medium** until the minutes are read.

### 7. Shared vendors with Belleville's governing team

- **What the records show.**
  - Neglia Engineering, Millennium Strategies (the Township's grant writer, paid $532,618) and CME Associates all report gifts to Belleville Mayor Melham's committees and to Belleville Victory in 2019–2025, according to their own filings.
  - Tucci was Belleville's Township manager in 2016–2019, as stated in the December 24 write-up below.
- **Innocent explanation.** Regional engineering and grant firms work for many nearby towns.
- **Confidence: medium.** **Concern: low.**

### 8. One architect links four themes

- **What the records show.**
  - Joseph Haines of Dassa-Haines Architectural Group shows up in four places:
    - The firm is paid by the Township.
    - He and the firm gave Tucci $250 each on 2024-03-21.
    - He represented 777 Nutley's owners in 2025.
    - He co-owns 285 Nutley Avenue with Jeff Blank. That is the house the fire department used for training under a hold-harmless agreement (RES 202-22; 2022-07-19 resolution p.4).
  - A Joseph Haines is also a trustee of the Nutley Family Service Bureau, which the Township paid $515K. That last match rests on the name only.
- **Why it is new.** Each piece is in some report. No single finding joins them.
- **Confidence: probable.** The match to the Family Service Bureau trustee is **possible** only.

## New leads

1. Ask the Clerk for the sworn pay-to-play statements filed under ORD 3403 for Pennoni (2019–2022) and Antonelli Kantor (2022).
2. Read the Essex County Democratic Committee and "Victory" joint committee reports. Check whether money passed through to Nutley candidates, and what party role Evans holds.
3. Compare the Nutley Board of Education's vendors and contracts with the Township's: Chasan Lamparello, the Inglesino firm, Schenck Price and Acrisure. Lerch Vinci & Higgins (the Board of Education's auditor) gave the Essex County Democratic Committee $12,600.
4. Look at the Rent Leveling Board's membership rules, minutes and recusals since 2018.
5. Check which vendors Belleville and Nutley share, and how the work was awarded in each town.
6. Look up the registered agents and members in the State business registry for every LLC in the property deals. The data now holds only one agent.
7. Check the Library's deposits ($9.85M at Spencer Savings Bank) and its board.
8. Compare when donors and committees each report a gift, for every vendor. Item 3 above shows the dates can differ.

---

# Connections in and outside the Township record

Researched December 24, 2026. This adds outside sources to the Township database: Passaic Valley Sewerage Commission agendas and vendor lists, State pension files, federal loan records, news reports and a law firm's website. "None found" means not found in what I searched.

`[LEAD-UNVERIFIED]` marks a link that rests only on a matching name or address. The full list of links, with sources and the facts against each, is `data/connections.csv`. Run `python3 research/build_research.py` to recheck the Township quotations, votes and totals. It can't recheck the outside sources.

## Short version

| # | Connection | How strong | What would settle it |
|---|---|---|---|
| 1 | Commissioner Tucci's brother chaired the regional sewer commission for about ten years. The Township paid it $31.2 million from 2016 until then. One of its law firms was also the Township's, and another gave to Tucci's campaign | On the record | Any ethics advice or recusal letter |
| 2 | Tucci named Gerard as a brother and "partner" in public. This all but answers which 777 Bloomfield owner is the brother | On the record | A signed relationship disclosure |
| 3 | A Gerard Tucci bought a 2020 Parks vehicle for $200. An older truck offered with it got no bids and brought $425 as scrap | Name match | The bid sheet and bill of sale |
| 4 | Tucci drew a full State pension while managing Belleville and serving in Nutley | Dates on the record; whether allowed is unknown | A ruling from the State pension office |
| 5 | The Township's Purchasing Agent and its Fire Chief are married, and the public record of the hire doesn't say so | On the record | A written plan for Fire Department orders |
| 6 | Commissioner Scarpelli works for Essex County and moves the Township's County grant agreements | On the record | The County job description |
| 7 | Tucci chairs the insurance fund and sponsored all 13 awards I found to one insurance agency | On the record | The other firms' proposals |

## 1. The sewer commission

**The tie.** Thomas Tucci Jr. served on the Passaic Valley Sewerage Commission from 2014 through 2025 and chaired it until May 6, 2025. Commissioner Tucci has thanked "my brothers, Gerard and Tommy" (`2016-05-17_minutes_Minutes_22cd74.pdf` p.62). Patch called Thomas Tucci the commissioner's brother when the Governor nominated Thomas in 2013.

**What crosses over**

| Item | Detail |
|---|---|
| Township payments | $31,240,366.16 from February 2016 until the chair changed; $38,667,270.84 to date (`data/sewer_commission_payments.csv`) |
| A credit discussed in public | On March 21, 2017, Tucci explained a drop in the sewer bill: "a credit that we got because of an error -- an internal error that was made at Passaic Valley" (`2017-03-21_minutes_Minutes_46b8eb.pdf` p.9). The page doesn't mention the brother |
| A joint purchasing group | On March 3, 2020, Tucci seconded and voted for RES 58-20, which joined the commission's purchasing group. The commission's own agenda for April 9, 2020 lists an item to approve Nutley as a member, with Thomas Tucci Jr. as chairman |
| Piro, Zinna, Cifelli, Paris & Genitempo | Counsel to both bodies. Its partner Alan Genitempo was Township Attorney from 2016 until becoming municipal judge in 2022. The firm is on every approved counsel list from 2016 to 2028 |
| Chasan Lamparello Mallon & Cappuzzo | The commission's labor counsel. The firm gave Commissioner Tucci $2,000 on June 4, 2024, and its partner Thomas Kobin gave $1,800 on April 7, 2020. I found no Township work for this firm and no gifts to any other commissioner |
| Gift timing | The commission took up its approved counsel list on July 16, 2020 and July 22, 2024, about three months and seven weeks after those gifts. Thomas Tucci Jr. was chairman both times |
| A commission employee | Marco Canova gave Commissioner Tucci $700 on February 27, 2019 |

I found no page where Commissioner Tucci tells the public about the brother's seat, and no recorded abstention tied to a sewer payment.

**Facts against**

- The commission bills every member town. I found no sign that Nutley was treated better or worse.
- The Governor nominates commission members. The Township doesn't.
- Piro's work there is far older than the family tie. A lawyers' directory says James Piro was the commission's counsel from 1983 to 2011.
- Chasan was on the approved list, and was being paid, before either gift. Each list names a dozen or more firms. The agendas don't show how anyone voted.
- State ethics law defines immediate family as a spouse or dependent child in the same household, so a brother is outside that definition. Whether another part of the law applies is for the State's Local Finance Board.

**The successor.** Joshua Zielinski, a partner at O'Toole Scrivo, took the seat in January 2026. That firm is the Township's outside counsel and has been paid $276,907.50 since 2024. The Governor nominated Zielinski and the Senate confirmed. I found no link between the two facts.

## 2. Gerard Tucci

**Who Gerard is.** The repo listed as an open question which owner of 777 Nutley, LLC is the commissioner's brother. Read together, these pages all but answer it:

| Date | Words | Source |
|---|---|---|
| Feb 7, 2012 | "I have two wingmen: my brothers. Gerard … And my brother Tom." | `2012-02-07_minutes_Minutes_41e94f.pdf` p.10 |
| May 15, 2012 | "my brother, Gerard … He's not only my brother and my partner, but he's also my friend" | `2012-05-15_minutes_Minutes_02b658.pdf` p.68 |
| Aug 27, 2025 | "Mr. Gerard Tucci as the representative for the owners" of 777 Bloomfield | `2025-08-27_planning_board_Planning_Board_minutes_PB_Minutes_-_8-27-25_c1e1a3.pdf` p.2 |
| Sep 16, 2025 | "I have a brother who is part of an investment group who actually purchased that property" | `2025-09-16_minutes_BOC_Minutes_-_9-16-25_c9bd55.pdf` p.49 |

**A shared business.** Tucci's 2020 disclosure lists an interest in "Newark Pool Co. DBA Nutley Pool and Spa". The 2012 gift records list Gerard Tucci as a business owner at Newark Pool Company LLC. So the two had a business tie as well as a family one. Tucci said of 777 Bloomfield, "I have no interest whatsoever in that building" (p.48 of the 2025 minutes), and abstained on its main votes. `reports/connection_explorer_review.md` covers three bill lists where the minutes show a plain yes.

**Caution.** The commissioner also has a son named Gerard (`2012-02-07_minutes_Minutes_41e94f.pdf` p.9).

### The $200 vehicle `[LEAD-UNVERIFIED]`

- Tucci's Parks Department offered two vehicles for sealed bids in November 2025 and again in February 2026. Tucci moved the second offer and voted for it (RES 26-26).
- "Gerard Tucci" was the high bidder for the 2020 Can-Am Defender, with 5,337 miles, at $200.00. Tucci introduced the award (RES 43-26, March 3, 2026). The posted vote form is blank and no minutes are on file.
- The other vehicle, a 2012 GMC Canyon with 61,086 miles, drew no bids. The Township scrapped it for $425.00 (`2026-05-19_resolution_BOC_Resolutions_-_5-19-26_605ab6.pdf` p.13).
- In October and December 2020 the Parks Department paid Motorcycle Mall $21,170.11 and $10,208.86. That Belleville dealer sells Can-Am. The bill lists don't say what was bought.

**Against.** The sale was advertised twice with sealed bids. The vehicle's condition isn't stated, and it may not have run. Old Township vehicles often sell for a few hundred dollars. The buyer could be the brother, the son or someone else with that name.

### Tree crews at 800 Bloomfield Avenue `[LEAD-UNVERIFIED]`

Tucci said the brother's group also bought 800 Bloomfield Avenue. The sale closed on December 18, 2023. Township tree crews then logged work at that address on seven dates from March 2024 to January 2025, including removing trees and stumps. Tucci presents those tree reports.

**Against.** The trees may stand on Township land beside the road or the park next door. Crews also worked there in January 2019, when Roche owned it. Since January 2024 I counted seven dated entries for this address. Most addresses have one to three, but one other private one, 393 Chestnut Street, has eight.

## 3. Tucci's other public job and pension

- **Pension.** State files show Mauro G. Tucci retired from the State's public employee pension system in November 2006. The pension was $4,256.19 a month in every year-end file from 2012 on, and $51,074.28 was paid in full in 2016.
- **Belleville.** Patch reports that Tucci became Belleville's interim manager in January 2016 and its permanent manager in June 2016, at "$139,500 to $150,000". Tucci was a Nutley commissioner throughout. I couldn't find the exact end date; Belleville hired a new administrator in May 2019.
- **The question.** New Jersey limits some public work after retirement, with exceptions that turn on dates, pay and type of contract. I couldn't establish which rule applied. It's a question for the Division of Pensions and Benefits, not a finding.
- **Disclosed.** Tucci listed State pension income in 2020. The Belleville job appears in Tucci's Township biography. I found no mention of it in the minutes.

**Belleville donors.** People listed as Belleville public employees gave Nutley commissioners $4,535 in 19 gifts from 2014 to 2024: Kelly $2,410, Tucci $1,250, Petracco $625 and Scarpelli $250 (`data/belleville_employer_gifts.csv`). The largest giver is Police Chief Mark Minichini, at $2,710. One $300 gift to Tucci came on February 8, 2016, weeks after Tucci became manager; Minichini was named provisional chief that July. **Against:** the amounts are small, Minichini had given to Kelly since 2014, and I didn't find who made the appointment.

**`[LEAD-UNVERIFIED]`** Kevin Esposito held the Belleville manager's job before Tucci and still works for the town. A Kevin M. Esposito signed the August 2025 sale of 521 Franklin Avenue, inside the town centre project, for $990,000. A Kevin Esposito gave Kelly $350 and Tucci $225. The buyer was private, and I found no vote by either commissioner on that sale.

## 4. The Purchasing Agent and the Fire Chief

- The Board hired Denise Cafone as Purchasing Agent on September 16, 2025, 5-0, at $1,500 a month without bidding (RES 247-25). The firm has been paid $20,250. It was hired again for 2027 at up to $18,000 (RES 275-26, 5-0), though the first appointment already ran to September 2028.
- Cafone and Fire Chief Paul Cafone name each other as spouse on their 2026 State disclosures. The resolutions and the minutes of the 2025 hire don't mention it.
- The Purchasing Agent handles orders for every department, including Fire. I found no written plan for who approves Fire Department orders.
- Denise Cafone gave Petracco, the Public Safety commissioner, $1,000 on March 28, 2024. Paul Cafone gave Petracco $100 on the day of the hire.

**Against.** Both disclosed the marriage to the State. Evans, not Petracco, proposed the hire and said it saved "over $100,000" against replacing a retiree. The $1,000 gift falls outside the one-year period the firm certified.

## 5. Scarpelli and Essex County

Scarpelli works for Essex County (State pension file: $63,044) and serves as "Executive Secretary to the Essex County Mental Health Advisory Board", according to the Township's website. Scarpelli moved and voted for the Township's County grant agreements (RES 142-17, 230-17, 142-23, 163-26 and 305-25). On December 19, 2023, Scarpelli also voted to accept $6,736.60 from the County's Division of Mental Health & Addiction Services (RES 338-23).

**Against.** Scarpelli disclosed the County income in 2020 and 2026. The money goes to the Township, and most of it is road grants run by Scarpelli's own department. I found no sign the County job covers grants.

## 6. The insurance fund

- Tucci chairs the Suburban Metro Joint Insurance Fund, which the Township has paid $15,421,307.13 since 2016. The school board also belongs.
- The Township hires a risk manager to deal with that fund. Tucci sponsored all 13 awards I found, from 2010 to 2026, and each went to the C. Walter Searle agency or its new owner (`data/risk_manager_awards.csv`).
- The December 2026 award, up to $60,000, is "Paid by the Suburban Metro Joint Insurance Fund".
- People at the agency gave Tucci $7,000 in 11 gifts.

**Against.** State law expects a Board member or employee to sit on the fund. The awards were advertised, and firms hired that way may give. The posted record doesn't show whether anyone else applied.

## 7. Smaller links

- **Finance chief.** Deyanira Bartlett was a Township consultant in 2025 ($14,935 paid on that order) and became Chief Financial Officer in February 2026. Both votes were 5-0. Bartlett disclosed outside income from Montclair and Livingston.
- **Rescue squad.** Federal records show two pandemic loans to the squad in 2020: $113,109 on April 28 and $150,000 on June 12. The squad told the IRS that a former officer misappropriated money in 2019 and 2020. I found nothing that ties the loans to the loss, and no outcome in the criminal case.
- **Zoning member's firm.** John Cafone's 2026 disclosure confirms ownership of Artistic Fence, which the Township has paid $32,076.77 since 2016, or $60,337.03 since 2010 counting older bill lists ([SSSSSS](LIMITS_LIFTED.md#ssssss-firms-tied-to-zoning-board-members)). The posted term ended December 31, 2025.
- **Former Township lawyers on the State payroll.** Joanne Cocchiola and Angelo Servidio are Superior Court judges. Angelo Cifelli is a deputy attorney general.

## Checked, with nothing found

- Kelly's law firm, Norris McLaughlin: no Township payments.
- Mercury Public Affairs lobbied for the Township in 2020 and was paid by the sewer commission in 2024 and 2025. Nothing else ties the two.
- I compared 782 names on the commission's vendor lists with Township vendors and donors. Beyond the items above, the overlaps were utilities, truck dealers and suppliers.
- Federal pandemic loans to other Township vendors look ordinary.
- A Steven Martino is on Belleville's pension roll, and a lawyer of that name holds Nutley work. I couldn't show they are the same person, so don't treat it as a link.

## Records to request

1. Any ethics advice, recusal letter or disclosure about Thomas Tucci Jr.'s sewer commission seat, 2014 to 2025.
2. All bids received on February 24, 2026, the bill of sale for the Can-Am Defender, and the 2020 Motorcycle Mall invoices.
3. Work orders and tree locations for 800 Bloomfield Avenue, March 2024 to January 2025.
4. From the sewer commission: payments by year to Piro and to Chasan, and the votes on the counsel lists of July 2020 and July 2024.
5. From Belleville: Tucci's contract, start and end dates, and any letter to the pension system.
6. The Purchasing Agent's contract and any rule for Fire Department orders.
7. Proposals received for risk manager since 2010.

## Limits

- Sewer commission vendor lists show names over $17,500, not amounts. I found lists for 2016 to 2019, 2024 and 2025 only.
- Pension files identify people by name, not birth date.
- The Newark Pool interest comes from the 2020 disclosure. No later Tucci disclosure is on file.
- Two New Jersey news sites that cover this area don't allow automated reading, so I didn't open them.
- The State's campaign finance site also refuses automated reading. Gift totals come from the export on file.

## Sources outside the Township record

- Patch: [2013 nomination](https://patch.com/new-jersey/belleville/nutley-resident-nominated-to-pvsc), [January 2016 Belleville manager](https://patch.com/new-jersey/belleville/belleville-town-manager-resigns-amid-dual-office-controversy), [July 2016 permanent manager and provisional chief](https://patch.com/new-jersey/belleville/belleville-retains-town-manager-welcomes-provisional-police-chief), [2019 Belleville administrator](https://patch.com/new-jersey/belleville/belleville-has-new-business-administrator-anthony-iacano), [May 2025 change of chair](https://patch.com/new-jersey/newarknj/nj-sewerage-commission-has-new-chair-first-time-decade)
- Sewer commission: [January 2026 press release](https://nj.gov/pvsc/news/press/2026/pdf/20260116.pdf), [agenda archive](https://www.nj.gov/pvsc/home/public/agenda/approved/agenda_archive.html), [April 9, 2020 agenda](https://www.nj.gov/pvsc/home/public/agenda/pdf/20200409.pdf), [July 16, 2020 agenda](https://www.nj.gov/pvsc/home/public/agenda/pdf/20200716.pdf), [July 22, 2024 agenda](https://www.nj.gov/pvsc/home/public/agenda/pdf/20240722.pdf), [2025 vendor list](https://www.nj.gov/pvsc/home/public/financial/pdf/2025_Vendor_List.pdf), [2024 to 2026 counsel list](https://www.nj.gov/pvsc/home/forms/pdf/Approved_Special_Legal_Counsel_List_2024_2026.pdf)
- [Chasan Lamparello: governmental law page](https://www.chasanlaw.com/practice-area/governmental-law/)
- [Martindale: James M. Piro](https://www.martindale.com/attorney/james-m-piro-1111463/) (read through a search result only)
- State open data: [pension members](https://data.nj.gov/resource/44xg-bswk.json), [pension payments](https://data.nj.gov/resource/nma7-ti96.json), [State payroll](https://data.nj.gov/resource/iqwc-r2w7.json)
- [USAspending](https://www.usaspending.gov) (federal loans)
- [Motorcycle Mall](https://www.motorcyclemall.com/New-Inventory-2026-Can-Am-Defender-XT-HD9-Belleville-New-Jersey-17950843) (Can-Am dealer)
