# Fund flows: where the money sits, moves and waits

Researched December 28, 2026, on the branch `research-fund-flows`. This track looked for ways money could be parked, moved between funds or kept off the main budget. It read the year-end balance sheets of every audit from 2013 to 2025 (all are in the database; the audit PDFs are on nutleynj.org under *Budget and Financial Documents › Audits*), their "Comments and Recommendations" pages, the Annual Financial Statements, and the agendas, ordinances and resolutions that go with them.

It builds on what earlier reports already cover and does not repeat them: the growing savings accounts (WW) and storm reserve (VV) in [TAX_DEALS_AND_RESERVES.md](../TAX_DEALS_AND_RESERVES.md), leftover budget money voted into the capital fund (HH), old idle projects (IIIII) and Storm Ida borrowing (GGGGG) in [STORM_MONEY_AND_OLD_PROJECTS.md](../STORM_MONEY_AND_OLD_PROJECTS.md), the housing fund (ZZ) and forfeiture fund (DDD) in [HOUSING_SEWER_AND_TRUST_FUNDS.md](../HOUSING_SEWER_AND_TRUST_FUNDS.md), the debt claims (EEEE, KK), the State checklist on repeated audit problems (WWWW), the federal rescue money (WWWWWW), the flood grant (BB, HHHHH) and the campus tax-deal money (HHHHHHHHH).

"Not found" means not found in the posted records, not that it doesn't exist. Nothing here says anyone took money. Each item is a documented question with the ordinary explanation beside it.

## The short version

- **The 2025 audit says records were missing and the contracts law was broken twice.** During a turnover in the finance office in December 2025, backup papers for some expenses, payroll included, "was obtained but not properly kept on file", and "there were two instances where public contracts law was not properly followed". The audit doesn't say which contracts or how much. This is the most important new item, because it is the auditor's own finding and the details are one records request away.
- **Money from the dissolved rescue squad has sat untouched for four years.** The Township accepted the squad's leftover assets in 2021 (RES 195-21) and took in $255,144.08 in 2022. The balance was the same at the end of 2022, 2023, 2024 and 2025. I found no vote on what it may be spent on. I also found no public result from the $15,000 accountants' review of the squad that the Board ordered in July 2020. The squad told the IRS that a former officer had misappropriated money (finding A).
- **Some employees' health premiums were taken after tax, for more than one year.** The 2023 audit says the error was found by the administration, fixed in 2024, and that an accounting firm was hired to review "all years impacted", file amended tax reports and make employees whole. The number of employees, the years, the cost of the review and the payments to employees aren't public.
- **Two water bond ordinances from 2015 and 2016 have been spent without the borrowing behind them.** ORD 3322 and ORD 3343 were in the red by $181,605 at the end of 2024 and by $256,049 at the end of 2025. Auditors noted this every year from 2021. In 2022 they were told the gap would be funded in future water budgets, but it grew.
- **The audit advice on old grant receivables was called "resolved" in 2018, but a $1,069,012.20 federal flood grant receivable then stayed on the books, unchanged, for seven more years.** It was cut to $547,012.20 only in 2025, and the 2025 audit again asks the Township to collect or cancel old grant balances.
- **By 2023 the Current Fund was holding $19.5 million that belonged to other funds.** That was about 41% of its $47.8 million cash. The amount rose from about $6.5 million in 2015 and was paid back almost in full in 2024. No money was lost, but for years the main fund's cash was not what it looked like.
- **Twelve small accounts, $175,839.99 in all, didn't move for 8 to 13 years.** Some are leftover grant money that may have to go back to the grantor.

Ten fund-flow items I checked turned out to be normal. They are listed at the end.

## Ranked concerns

| # | Label | Concern | Amount | How sure | Main innocent explanation |
|---:|---|---|---:|---|---|
| 1 | FF1 | 2025 audit: missing backup for some expenses, including payroll, and two breaches of public contracts law | not stated | High that the audit says it; the contracts are unknown | Staff turnover; the auditor found no material weakness and no "clear-cut violations" in its payment test |
| 2 | FF2 | Rescue-squad dissolution money held with no use voted; the 2020 accountants' review of the squad isn't public | $255,144.08 (review up to $15,000) | High on the figures; low on why | Money may be restricted to EMS, or held until the squad's affairs and IRS questions are closed |
| 3 | FF3 | Health premiums taken after tax for several years; outside review; cost unknown | not stated | High that it happened | A set-up error that the administration found and reported itself |
| 4 | FF4 | Water ordinances 3322 and 3343 spent ahead of their financing, deficit growing | $256,049 (end of 2025) | High | A common timing gap; the auditor didn't think it needed a formal recommendation |
| 5 | FF5 | Old grant receivables called "resolved" in 2018 but kept unchanged until 2025 | $1,069,012.20 | High on the figures | Reimbursement grants can take years to close, and a receivable moves no cash |
| 6 | FF6 | Current Fund held up to $19.5 million owed to the trust and capital funds | $19,489,640.89 at end of 2023 | High | Funds shared bank accounts; the debts were printed and repaid in 2024 |
| 7 | FF7 | Twelve small reserves untouched for 8 to 13 years | $175,839.99 | High | Restricted money that can't be spent elsewhere; closing it may need the grantor or the State |

Labels FF1 to FF7 are listed in [fund_flows_findings.csv](fund_flows_findings.csv), in the same columns as `data/findings_index.csv`. I kept them out of that file because it feeds the project's weighting and ranking checks, and four other tracks are adding findings at the same time. Merging them in is a separate step. On December 29, 2026 all twenty fund-flow findings, FF1 to FF20, were added to the index when the tracks were merged.

---

## FF1. The 2025 audit's two unnamed breaches and missing papers

**What the records show.** The 2025 audit, *Comments and Recommendations*, p.163 (file p.163 of `undated_financial_2025_Audit_14b4b2.pdf`):

> "During our review of the financial records it was noted the finance office was going through a transition in personnel in December of 2025. During this transition it was noted that the required back up documentation for certain expenses including payroll expenses was obtained but not properly kept on file. Additionally, there were two instances where public contracts law was not properly followed."

Its recommendation 2 (p.165) asks management to "ensure proper record retention and adherence to public contracts law". This is the first time since at least 2014 that a Nutley audit has made a recommendation about the contracts law (database table `audit_recommendations`, 2014 to 2025).

**In fairness.** The same audit found no material weakness or significant deficiency (p.156) and, in its payment test, "None were noted" as "clear-cut violations" (p.161). Management says new procedures started after year end. "Not properly followed" can mean a paperwork slip, such as a missing certification, rather than an unbid award.

**Why it matters.** The audit doesn't name the two contracts, their amounts or the expenses whose papers were missing. Other reports flag contracts approved late (DDDDDD), emergency awards (N, 8) and orders just under the bid limit. These two may or may not be among them.

**What would settle it.** The auditor's list of the two instances, the 2025 corrective action plan (State rules require one within 60 days of receiving the audit, N.J.A.C. 5:30-6.5), and the vouchers whose backup was missing. See OPRA request 1.

## FF2. The rescue squad's money

**What the records show.**
- ORD 3449, "Ordinance Dissolving the Nutley Volunteer Emergency Rescue Squad", was introduced July 21, 2020 (agenda p.2; minutes pp.16–20).
- On July 9, 2020 the Board hired Geltrude and Company, LLC of Nutley, for up to $15,000, to do "a forensic audit of the Nutley Volunteer Rescue Squad" (resolutions of 7-9-20, p.24; minutes p.28). At the July 21, 2020 meeting it was clarified that the July 2, 2020 proposal was for "agreed upon procedures", not an audit (minutes p.24).
- The squad signed an agreement with the Township on April 5, 2021 to hand over its EMS operations (minutes of May 4, 2021, pp.42–43). On August 17, 2021 the Board accepted the squad's "Plan of Complete Liquidation and Dissolution", "including the receipt of its remaining assets, following the payment of all debts and outstanding obligations" (RES 195-21, resolutions p.7; minutes pp.46–47). Evans said "the remaining assets will return to the township" (minutes p.10).
- In 2022 the Current Fund took in $255,144.08 under "Dissolution of Nutley Volunteer Emergency Rescue Squad" (2022 audit, Schedule A-4, p.91).
- The same amount is printed at the end of 2022 and 2023 (2023 audit p.13), 2024 (2024 Annual Financial Statement p.7) and 2025 (2025 audit p.13). Nothing was spent and nothing was added.
- I found no vote saying what the reserve may be spent on, and no posted copy of the liquidation plan, its list of assets, or the Geltrude report. I searched agendas, resolutions and minutes from July 2020 to June 2023 for "rescue squad" and "first aid squad" near money words, and every Township record for "255,144".

**In fairness.** A dissolved charity's assets often have to go to a similar public purpose, so the Township may be holding the money for ambulance service until a lawyer or the Attorney General's charities office agrees. That would explain the delay. The money is printed openly in every audit.

**Why it matters.** The squad's own IRS return reported that a former officer misappropriated $131,527 (finding A in [ORGANIZATIONS.md](../ORGANIZATIONS.md)). Residents haven't been told what the Township received when the squad was closed, or what will happen to it.

**What would settle it.** The Geltrude report, the liquidation plan with its list of assets and debts, the squad's final bank statements, any restriction on their use, and the Township's plan for the reserve. See OPRA request 2.

## FF3. Health premiums taken after tax

**What the records show.** The 2023 audit (p.159):

> "health insurance deductions, for certain employees, were being deducted after tax, and not pre-tax. ... The Township has engaged an accounting firm to perform a comprehensive review of all years impacted, and report on its findings. Revised tax filings reports will be completed and employee remediation will occur."

It also recommends that "all new employees ... have their payroll information reviewed prior to receiving wages". The Board's corrective action plan of September 3, 2024 repeats this (resolutions of 9-3-24, p.2). The 2024 audit's section on the corrective action plan says this "prior year recommendation 1" "has been resolved".

**In fairness.** The Township found the error and reported it. Taking a premium after tax costs the *employee* some tax, not the Township. Fixing it is normal.

**Why it matters.** The audit doesn't say how many employees, how many years, what the accounting firm cost, or what was paid back. I found no resolution naming the firm. I searched agendas and resolutions from October 2023 to June 2025 that mention payroll. Some refunds may have come from the Township's budget.

**What would settle it.** The firm's contract and report, the number of amended W-2s, and any payments to employees. See OPRA request 3.

## FF4. Two water ordinances spent ahead of their money

**What the records show.**
- ORD 3322 (agenda September 1, 2015, p.1): water supply and distribution, "appropriating $297,000 ... and authorizing the issuance of $297,000 bonds or notes".
- ORD 3343 (agenda July 19, 2016, p.2): water supply and distribution, $178,000, with $169,100 in bonds or notes.
- The auditors noted a Water Utility Capital ordinance over five years old "with a deficit cash balance": one in 2021 (2021 audit p.165), two in 2022 (p.163) and 2023 (p.161), and named them as ORD 3322 and ORD 3343 in 2024, at $181,605 (2024 audit p.164), and $256,049 in 2025 (2025 audit p.162).
- In 2022 the auditors wrote that "funding for these ordinances will be included in the Water Utility Operating Fund's future budgets". By 2025 the gap was 41% larger than in 2024.
- **Added in round 2.** The gap grew because ORD 3343 kept being spent, eight and nine years after adoption, with its $169,100 of bonds still not issued. The water capital schedule (D-12) shows $54,091.29 charged to ORD 3343 in 2024 and $74,443.52 in 2025, leaving $34,121.01 (2025 audit PDF p.133, 2024 audit PDF p.135; [capital_ordinance_balances.csv](capital_ordinance_balances.csv)). The 2025 charge equals the deficit's growth that year ($256,049 − $181,605 = $74,444). ORD 3322's $23,851.65 hasn't moved since 2024.

**In fairness.** Towns often spend on a project first and borrow later, and the amount is small next to a water budget. The auditor didn't make it a formal recommendation. The 2025 audit says the Township "has a plan to review ordinances".

**Why it matters.** Until the borrowing is done, the money comes from other water cash. A deficit that grows ten years after the ordinance suggests spending is continuing without the borrowing. This links to the water findings SSSSSSS (money approved but unspent) and AAAAAAAA (blank project plans).

**What would settle it.** The ledger for both ordinances (Schedule D-12 detail) showing each payment and date, and the plan to fund them. See OPRA request 4.

## FF5. Old grant receivables "resolved" but kept

**What the records show.**
- 2017 audit, recommendation 3 (p.158): "The Township determine whether it is feasible to continue to pursue collection of older General Capital Fund grants receivable or whether they should be canceled."
- 2018 audit, corrective action plan (p.158): recommendations "2a, 3a, 4a and 5a were resolved in 2018".
- The federal Repetitive Flood Claims receivable was $1,069,012.20 at the end of 2014 (2015 audit p.35) and still $1,069,012.20 at the end of 2024 (2024 audit p.36): eleven year-ends unchanged. It dropped to $547,012.20 in 2025 (2025 audit p.35).
- The State transportation receivable was $1,154,604.50 at the end of 2022 (2022 audit p.38) and $386,624.49 at the end of 2025.
- 2025 audit, recommendation 1 (p.165): "review older appropriated grant reserves for recognition, and pursue the Department of Transportation receivables for collection" and the State environmental grants and loans.

**In fairness.** "Resolved" may mean the Township decided to keep pursuing the grant, which the 2017 advice allowed. The 2025 drop matches the $522,000 credited to the flood grant (findings BB and HHHHH), so that money did arrive in the end.

**Why it matters.** An uncollected grant is counted as money coming in. While it sits on the books it covers spending that may in fact fall on taxpayers. The State checklist answers on repeated audit problems (WWWW) rely on the word "resolved".

**What would settle it.** The grant agreement, every reimbursement request and the federal or State closeout letter. See OPRA request 5.

## FF6. The Current Fund held other funds' money

**What the records show.** The Current Fund's balance sheet lists what it owes the other funds (amounts at December 31; [fund_flows_balances.csv](fund_flows_balances.csv) gives the page for each):

| Year | Owed to Trust funds | Owed to General Capital | Owed to Water Capital | Total |
|---|---:|---:|---:|---:|
| 2015 | $3,847,498.19 | $2,605,051.65 | $5,253 | about $6.46 million |
| 2020 | $5,405,121 | $9,198,134 | $488,140 | about $15.09 million |
| 2023 | $5,966,277.12 | $13,038,363.77 | $485,000.00 | $19,489,640.89 |
| 2024 | $24,560.26 | $117,500.00 | none printed | $142,060.26 |

At the end of 2023 the Current Fund showed $47,757,412.46 in cash (2023 audit p.12), so about 41% of it was owed to other funds. As early as 2009 the auditors advised "All interfund balances be liquidated on a timely basis and that every effort be made to limit interfund activity" (2009 audit p.144).

**In fairness.** Each amount is printed as a debt, so the surplus isn't overstated. Many towns pool cash in one bank account. The balances were cleared in 2024. That was the first year the audits show grant money in a fund of its own, and around when the auditors' advice on using the new finance system was being carried out.

**Why it matters.** For years, money raised for capital projects and dedicated trusts sat in the main operating fund. A reader of the Current Fund's cash would have thought the Township had far more spending money than it did. Interfund balances are also where mistakes and misposting hide most easily.

**What would settle it.** The bank statements behind each fund at the end of 2023, and the 2024 entries that cleared the balances.

## FF7. Accounts that never move

| Account (fund) | Amount | Unchanged at year end |
|---|---:|---|
| Reserve for local improvements (capital) | $35,621.00 | 2012 to 2025 |
| Sealer of weights and measures (trust) | $26,570.75 | 2017 to 2025 |
| Fiber optics reserve (capital) | $21,250.00 | 2015 to 2025 |
| SAFER grant reserve (current) | $20,668.14 | 2017 to 2023 |
| Recycling tonnage grant reserve (current) | $15,918.85 | 2012 to 2023 |
| Master plan review reserve (current) | $13,610.00 | 2013 to 2025 |
| Mayor's wellness program (trust) | $11,435.57 | about $11,436 since 2015 |
| Bullet-proof vest grant reserve (current) | $11,255.25 | 2020 to 2023 |
| Municipal Alliance program (trust) | $7,625.31 | 2012 to 2023 |
| Fire truck insurance proceeds (current) | $7,481.03 | 2022 to 2025 |
| Redesign of Nutley streets (capital) | $3,154.09 | 2012 to 2025 |
| Safety achievement award (current) | $1,250.00 | 2016 to 2023 |
| **Total** | **$175,839.99** | |

Pages are in [fund_flows_balances.csv](fund_flows_balances.csv). **Round 2:** grant reserves moved to a separate Federal and State Grant Fund in 2024. Its 2025 schedule of appropriated reserves (A-13, 2025 audit pp.101–102) shows that the SAFER ($20,668.14), safety award ($1,250.00), recycling tonnage "Prior Years" ($15,918.85), Partners for Healthy Lifestyles ($2,382.17), alcohol education ($3,067.11) and Municipal Alliance "Prior Years" ($6,621.26) balances were still untouched at the end of 2025. Clean Communities money also sits there: $14,300.80 marked "2017", and $100,346.50 marked "Prior Years", of which $5,108.33 was spent in 2025.

**In fairness.** These are small and visible, and dedicated money can't simply be moved to the budget. Some grants must be returned rather than kept.

**Why it matters.** Mostly as housekeeping. An account that never moves is either money owed back to a grantor or money that could lower taxes once properly cancelled.

---

## Checked, and it looks normal

- **The 2019 special emergency appropriation.** $550,000 for a property revaluation (ORD 3419, adopted May 21, 2019; Evans called it "fully funded" in the minutes, p.21). It was charged off at $110,000 a year to zero by 2024, as the law allows (N.J.S.A. 40A:4-53, 40A:4-55).
- **The State's Municipal Relief Fund aid.** $273,736.76 (2022) and $547,357.95 (2023) were held a year and then used in the next budget (2023 and 2024 budgets, Section B). The 2025 loss of this aid was announced publicly (news posts of May 14 and July 25, 2025).
- **Prepaid taxes of $5,689,108 at the end of 2017.** Many New Jersey residents prepaid 2018 taxes in December 2017, before the new federal limit on deducting them. It fell back to $635,878 the next year.
- **Delinquent taxes and tax liens.** Taxes owed fell from $2,183,622 (2012) to about $1.2 million, and the audits list no tax liens held by the Township at the end of 2021 to 2025.
- **The $4.5 million in "Sale of municipal assets" at the end of 2025** matches the known Franklin Avenue sale (see JJJJJJJJ).
- **Fund balance.** It grew steadily, from $5,952,565.09 (2015) to $8,905,489 (2025). This is already covered by the surplus findings.
- **Litigation settlement reserve.** It is used in yearly steps, as the `settlement_money.csv` table shows.
- **Unemployment trust.** It fell from $722,373.82 (2022) to $298,679.57 (2025). This fits claims being paid from it. No unusual transfer out was found.
- **Community Environmental Health Act trust.** It grew from $499,632.92 (2012) to $1,752,363.90 (2023), then fell to $1,422,373.49 (2025). This is a dedicated fee account that is being spent again. The 2018 figure read from the scan is unreliable and is not used.
- **Audit recommendations from 2014 to 2017** repeated four years running (old court tickets, cancelling idle ordinances, an independent check on water-bill changes). The State-checklist side of this is already finding WWWW.

## Records to request (OPRA)

Each one is addressed to the Township Clerk, Township of Nutley, One Kennedy Drive, Nutley, NJ 07110, under N.J.S.A. 47:1A-1 et seq. They are drafts and have not been sent.

1. **The 2025 audit's contracts findings.** "The Corrective Action Plan for the 2025 annual audit as submitted to the Division of Local Government Services, and any written communication from the auditor (management letter or list of exceptions) identifying the 'two instances where public contracts law was not properly followed' and the expenses whose 'back up documentation' was 'not properly kept on file', as described on page 17 of the 2025 audit's Comments and Recommendations."
2. **The rescue-squad money.** "All records showing the source and any restriction on the $255,144.08 recorded in 2022 as 'Reserve for Dissolution of Nutley Volunteer Emergency Rescue Squad', including the deposit record, the Plan of Complete Liquidation and Dissolution accepted by RES 195-21 with its schedule of assets and debts, the April 5, 2021 memorandum of agreement, the report or findings delivered by Geltrude and Company, LLC under the July 9, 2020 engagement (not to exceed $15,000), and any resolution or correspondence about using these funds, 2020 to the present."
3. **The payroll review.** "The engagement letter, invoices and final report of the accounting firm hired to review health insurance deductions taken after tax (2023 audit, Payroll recommendation), and records showing the number of employees affected, the years covered, the number of corrected W-2 forms and the total paid to employees or to tax authorities as a result."
4. **The water ordinances.** "The ledgers for Water/Sewer Utility Capital Ordinances 3322 (2015) and 3343 (2016), listing every expenditure with date, payee and amount, and any record of a plan or budget line to fund the deficit cash balances reported as $181,605 (2024) and $256,049 (2025)."
5. **The flood grant receivable.** "The Repetitive Flood Claims grant agreement(s) behind the $1,069,012.20 General Capital Fund receivable, every reimbursement request submitted and payment received, and any closeout or cancellation letter, 2012 to the present."
6. **The economic development reserve (open since finding WW).** "Records showing the source of each addition to, and the purpose of, the General Capital Fund 'Reserve for Economic Development Project', which grew from $246,000 (2015) to $1,227,977.72 (2024)."

## Leads I couldn't close

- **What the economic development reserve is.** The audits and statements name it but don't explain it. It has grown every year but two since 2015 ($246,000 to $1,227,977.72) and has never been drawn on.
- **The police outside-duty account.** The 2017 audit said off-duty police billing didn't follow the State's rules (Local Finance Notice 2000-14). The account appears on the trust balance sheet through 2016, and this extract couldn't follow it after that. The 2018 plan calls the advice resolved.
- **The Federal and State Grant Fund since 2024.** Its balance sheet uses a different layout that this extract doesn't read yet. It is where the 2025 audit's "older appropriated grant reserves" are.
- **State filings online.** I relied on the copies of the audits, Annual Financial Statements and debt statements already in the database, not on fresh downloads from the State's site. A check against the State's own copies would confirm that none was revised after posting.
- **The water and general capital ordinances with "unexpended balances"** that the 2025 audit mentions (p.162). Finding IIIII covers ten. A full list with years would need the Schedule C-5 and D-12 pages read line by line.


---

# Round 2 (December 29, 2026)

This round worked the open leads from round 1. Three are new findings (FF8–FF10). FF4 and FF7 were extended above. Two leads were closed as no concern.

| # | Label | Concern | Amount | How sure | Main innocent explanation |
|---:|---|---|---:|---|---|
| 8 | FF8 | The "economic development project" reserve was built from leftover operating money in nine moves, with no vote found for any of them, and it has never been spent | $1,227,977.72 | High on the figures; "no vote" depends on records posted | Saving leftovers for a future redevelopment cost is lawful, and the auditor printed each move |
| 9 | FF9 | The police off-duty account: officers paid before employers paid, a deficit covered by the budget, then the account closed and the money moved into the main fund | $20,965.95 deficit; fees swing from $36,698.50 to $255,432.50 a year | Medium | A change of bookkeeping that the State allows; the fees follow the number of jobs |
| 10 | FF10 | The full list of idle capital ordinances: $3.50 million in 37 general ordinances didn't move in 2025, and $1.30 million in nine hasn't moved since at least 2017 | $3,503,531.04 | High on the figures | Some balances wait for grants or closeouts. Earlier findings cover the largest |

## FF8. The economic development reserve: where it came from

**What the records show.** The General Capital Fund's "Reserve for Economic Development Project" is filled only from leftover money in the previous year's operating budget (its *appropriation reserves*). The audits print each move:

| Budget year the money was left over from | Moved in | Amount | Where printed |
|---|---|---:|---|
| 2014 | 2015 | $246,000.00 | 2015 audit p.92 (A-11), p.101 (C-3) |
| 2015 | 2016 | $82,000.00 | 2016 audit p.75 (note), p.103 (C-3) |
| 2016 | 2017 | $75,150.00 | 2017 audit p.95 (A-11). The note on p.76 says $71,150; the balance grew by $75,150 |
| 2017 | 2018 | $150,000.00 | 2018 audit p.99 (A-11) |
| 2018 | 2019 | $27,200.00 | 2019 audit p.102 (A-11), p.76 (note) |
| 2019 | 2020 | $81,495.00 | 2020 audit p.104 (A-11) |
| 2020 | 2021 | $258,849.97 | 2021 audit p.105 (A-11) |
| 2021 | 2022 | $189,782.75 | 2022 audit p.103 (A-11), p.78 (note) |
| 2023 | 2024 | $117,500.00 | 2024 audit p.100 (A-11), p.75 (note) |
| **Total** | | **$1,227,977.72** | equals the balance at the end of 2024 and 2025 (2025 audit p.35) |

- **Nothing has ever come out.** The balance went up every time and never down (round-1 table).
- **The operating line it sits beside.** Each budget has an "Economic Redevelopment Project, Other Expenses" line (account 20-140) of $250,000 to $461,981. Part of it goes unspent each year: for example $227,596.05 of $450,000 in 2022 (2023 adopted budget p.55) and $108,575.83 of $350,000 in 2023 (2024 adopted budget p.46). The audits don't say which lines each move came from.
- **No vote found.** None of the nine amounts appears in any posted agenda, resolution or minutes. Earlier finding HH found a vote for each yearly move into the *capital improvement fund*. I found none for these.
- **One record points the other way.** On January 6, 2015 the Board cancelled the unspent $210,000 of the "Economic Development Project, Other Expenses" line "so that the unexpended balance may be credited to Surplus" (RES 6-15, minutes p.30). The 2015 audit still shows $246,000 of 2014 leftover money moved into this reserve (p.92). Either the money came from other lines, or the cancellation and the move overlap.

**In fairness.** Putting leftover money aside for a capital purpose is allowed, and the auditor printed every move. Redevelopment costs are often repaid later by developers (Evans said so on August 17, 2021, minutes p.22), so a reserve may be meant to cover costs that aren't repaid. The votes may sit inside year-end resolutions worded differently, or in minutes that were never posted.

**Why it matters.** $1.23 million of tax money was raised for operating costs, left unspent, and parked in the capital fund under a name with no stated project. No ordinance spends it, and the public hasn't been told what it is for. In 2025 the operating line was overspent and topped up to $461,981 (2026 adopted budget p.32), while the reserve wasn't touched.

**What would settle it.** The finance office's year-end entries for each move, any resolution behind them, and any written purpose for the reserve. See OPRA request 6 (round 1), now narrowed by the table above.

## FF9. The police off-duty account

**What the records show.**
- **2017 audit (p.156).** Billing and collection for officers' outside duty "are not occurring prior to the performance of services and payment of salaries to the police officers which is not in accordance with Local Finance Notice 2000-14", "resulting in a deferred charge on the balance sheet of the Other Trust Fund". The 2017 notes show a deficit of $20,966 in the off-duty reserve (p.61), and Current Fund advances of $80,708 and $50,000 to it (p.76).
- **2018.** The deficit, $20,965.95, was paid from the "Current Fund Budget Appropriation" (2018 audit, B-4, PDF p.102). Taxpayers covered the shortfall. The 2018 plan called the advice resolved (p.158).
- **2019 onward.** The account's last activity is in 2019: $2,962.50 in and $122,049.55 out (2019 audit pp.105–106). It is not on the trust balance sheet after that.
- **The Current Fund's "Police Outside Services – Administrative Fees"** (Statement of Revenue, A-2):

| Year | Amount | Page |
|---|---:|---|
| 2014 | $36,698.50 | 2014 audit p.17 |
| 2017 | $80,707.65 | 2017 audit p.17 |
| 2019 | $231,737.85, plus $121,524.55 "Prior Year Reimbursements" | 2019 audit p.18 |
| 2020 | $255,432.50 | 2020 audit p.19 |
| 2021 | $231,820.00 | 2021 audit p.19 |
| 2022 | $127,445.00 | 2022 audit p.19 |
| 2023 | $78,275.00 | 2023 audit p.18 |
| 2024 | $74,717.85 | 2024 audit p.19 |

**In fairness.** The State lets towns run off-duty work through a trust account or the operating budget. A move to the operating budget would explain both the account closing and larger figures landing in revenue. The 2019 "prior year reimbursements" look like late payments catching up. The fall after 2021 may simply mean fewer paid details.

**Why it matters.** Off-duty work is paid by private contractors and utilities, not by taxpayers. When officers are paid before the contractor pays, the budget carries the risk, and in 2018 it paid $20,965.95 of it. Since 2019 these jobs leave no separate trail in the audits. It isn't possible to see what was billed, what was collected, or what is still owed.

**What would settle it.** The off-duty billing and collection ledger for 2017 to 2025, the hourly rate and fee ordinance, the unpaid balances by contractor, and the resolution or finance memo that closed the trust account. See OPRA request 7.

## FF10. Every capital ordinance that sits still

[capital_ordinance_balances.csv](capital_ordinance_balances.csv) lists every ordinance in the audits' Schedules of Improvement Authorizations (C-5 general, D-12 water/sewer) for 2017 to 2025, 638 rows. It was built from the audit PDFs because the scanned page text can't be read for these landscape tables ([capital_ordinances_extract.py](capital_ordinances_extract.py)). An ordinance is "idle" in a year when its row shows no activity.

- **37 general capital ordinances were idle in 2025, holding $3,503,531.04.** Some are new ones waiting to start (ORD 3592, $700,000, August 2025; ORD 3593, $137,000).
- **Nine have not moved in any year from 2017 to 2025, holding $1,300,963.17.** (One water ordinance, ORD 2994, also hasn't moved: $2,539.76.) The largest are Donna Court ORD 3172 ($756,759.46) and ORD 3171 ($413,170.40), then ORD 3149 ($80,774.13, 2010), ORD 3324 (East Centre Street paving, $45,867.63, 2015) and five small ones. Donna Court and several others are already in findings IIIII and in [STORM_MONEY_AND_OLD_PROJECTS.md](../STORM_MONEY_AND_OLD_PROJECTS.md). What's new here is the complete list.
- **Water.** Four water ordinances from 2018 to 2021 (3409, 3424, 3457 and 3478), of about $235,000 each, were each idle in 2025, holding $933,683.96 between them. This extends finding SSSSSSS.
- **What the audits said.** From 2014 to 2017 every audit recommended reviewing idle authorizations "for possible cancellation". From 2018 on there was no formal recommendation, though the same balances stayed. In 2025 the auditor noted "various older ordinances ... with unexpended balances" and made no recommendation because the Township "currently has a plan to review ordinances" (2025 audit p.162).
- **No repurposing found.** I found no ordinance from 2015 on that amends an earlier bond ordinance to change its purpose.

**In fairness.** Idle balances aren't missing money. They are authority to spend, often backed by grants still owed or borrowing never done. Cancelling them is housekeeping.

**Why it matters.** Funded balances that never move are tax or borrowed money that could pay down debt or lower the levy once cancelled.

## Leads closed in round 2

- **Revised State filings: none found.** I downloaded fresh copies of all 80 audits, Annual Financial Statements, debt statements and adopted budgets that the Township posts (2008 to 2026). All 80 are byte-for-byte identical (SHA-256) to the copies the database was built from ([fresh_copies_check.csv](fresh_copies_check.csv)). The State's Division of Local Government Services doesn't post town-by-town PDF copies of these filings. Its website offers only State-aid and summary spreadsheets, so the Township's posted copies are the public versions. A copy as filed with the State would need a records request to the Division.
- **The 2024–2025 grant fund** is now read (FF7 above). Its 2025 receivables of $3,599,794.17 are mostly new State and federal awards (Safe Routes to School $557,000, Bloomfield Avenue $422,179, the State operating aid grant $250,000, and the inclusive playground grant $403,000; 2025 audit p.95). They are not old balances.

## More records to request (round 2)

7. **Police off-duty work.** "For 2017 through 2025: the ledger of police outside-duty (off-duty) jobs billed, amounts collected and amounts outstanding by vendor; the ordinance or resolution setting the hourly rate and administrative fee; and any resolution or memorandum closing the Other Trust Fund 'Reserve for Police Outside Duty' in or after 2019."
8. **Economic development reserve moves.** "The journal entries, resolutions or memoranda authorizing each transfer of unexpended appropriation reserves to the General Capital Fund 'Reserve for Economic Development Project' in 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022 and 2024 (amounts $246,000.00; $82,000.00; $75,150.00; $150,000.00; $27,200.00; $81,495.00; $258,849.97; $189,782.75; $117,500.00), identifying the budget lines each came from."
9. **Water ordinance 3343 spending.** "Vouchers, purchase orders and invoices charged to Water/Sewer Utility Capital Ordinance 3343 in 2024 and 2025 (totals $54,091.29 and $74,443.52)."

## Leads still open

- Which lines of each year's leftover budget money went into the economic development reserve (request 8).
- How off-duty police pay is recorded since 2019 (request 7).
- A check of State aid as certified by the State against the aid each budget expected. The State's aid spreadsheets are posted on its Municipal State Aid page and weren't compared this round.
- Schedules for 2015 and 2016 are scans whose layout this extract can't read. The ordinance list starts in 2017.

## How this was made

`python3 research/tracks/fund_flows_extract.py` reads every audit's balance-sheet pages from `data/boc.sqlite3` and writes `fund_flows_balances.csv` (374 rows), with the file and page for each figure. Scanned audits from before 2018 have reading errors. A figure is used here only when the next year's audit prints the same amount or I read it on the page. Quotations come from the page text in the database, with the reading errors corrected. Totals in this file were added by script and are checked by the extract. Round 2 added `capital_ordinances_extract.py` (needs the audit PDFs; run it with the folder that holds them) and `fresh_copies_check.csv`.


# Round 3 (December 29, 2026)

This round followed the leads left open in round 2. It also checked every year's revenue against the budget and listed every late move of leftover money. There are four new findings (FF11–FF14). FF8 and FF10 are updated. The State-aid check and the tax-collection and surplus trends came out mostly clean (below).

New files: [revenue_realized_extract.py](revenue_realized_extract.py) writes [revenue_realized.csv](revenue_realized.csv), which holds every line of the Current Fund Statement of Revenue (audit schedule A-2) for 2009 to 2025, with its PDF page. Rows the script couldn't reconcile are marked "check", and figures quoted below were read on the page. [late_reserve_transfers.csv](late_reserve_transfers.csv) lists the late transfers. [capital_ordinances_extract.py](capital_ordinances_extract.py) now reads the scanned 2015 and 2016 schedules with Tesseract OCR. It added 171 rows to [capital_ordinance_balances.csv](capital_ordinance_balances.csv), and the 2017–2025 rows are unchanged.

| # | Label | Concern | Amount | How sure | Main innocent explanation |
|---:|---|---|---:|---|---|
| 11 | FF11 | In March 2021 the Board moved $160,000 of leftover 2020 health-insurance money into the 2020 economic-development line, a move the law allows only when a line is short of money for its bills. The line then put $258,849.97 into the idle capital reserve | $160,000 (of $258,849.97) | Medium-high on the figures; the reading of the law is mine | The finance office may have expected redevelopment bills that never came |
| 12 | FF12 | The Board voted on January 6, 2015 to send $210,000 of the 2014 economic-development money back to surplus (RES 6-15). The books show no cancellation, and $246,000 of that line went into the capital reserve instead | $210,000 voted; $246,000 moved | High on the records | A later decision that wasn't posted may have replaced the vote |
| 13 | FF13 | Seven votes from 2019 to 2026 moved $11,195,000 of the previous year's leftover money after March 31. That includes $750,000 into the 2025 police-and-fire pension line in April 2026, although the 2025 audit shows that line fully spent | $11,195,000 | High on the votes; the legal reading is a question | Auditors printed the moves without comment, and the money paid for public projects |
| 14 | FF14 | Twice, a budget amendment that cut the tax levy added a payment from the school board for crossing guards ($476,000 in 2017, $300,000 in 2023). Neither arrived that year, and the 2023 payment doesn't appear the next year either | $776,000 anticipated; $300,000 never shown as received | High on the audits | The school board may have paid late into another account, or the two boards may have agreed to an offset |

## FF8 updated. Where the economic development reserve came from

**Which budget line.** The audits point to the economic-development line itself. Each year's schedule of prior-year appropriation reserves (A-11) charges that line almost in full, and the move into the capital reserve always fits inside the charge. The auditor's notes describe the money as "unexpended 2015 appropriation reserve balances for economic development project of $82,000" (2016 audit p.75), with the same wording for 2016, 2017, 2018, 2019 and 2020 (2017 p.76, 2018 p.76, 2019 p.76, 2020 p.77), and "$117,500 from 2023 appropriation reserves for a economic development project" (2024 audit p.75).

| Moved in | Line's leftover at start | After transfers in | Charged | Into the capital reserve | Other charges (computed) | Audit pages |
|---|---:|---:|---:|---:|---:|---|
| 2015 | $272,083.31 | $272,083.31 | $271,933.92 | $246,000.00 | $25,933.92 | 2015 pp.89, 92 |
| 2016 | $189,617.62 | $189,617.62 | $189,056.48 | $82,000.00 | $107,056.48 | 2016 pp.91, 94 |
| 2017 | $75,689.71 | $75,689.71 | $75,688.79 | $75,150.00 | $538.79 | 2017 pp.92, 95 |
| 2018 | $247,146.10 | $247,146.10 | $247,124.63 | $150,000.00 | $97,124.63 | 2018 pp.96, 99 |
| 2019 | $118,521.47 | $218,521.47 | $218,502.14 | $27,200.00 | $191,302.14 | 2019 pp.99, 102 |
| 2020 | $161,966.75 | $161,966.75 | $161,965.97 | $81,495.00 | $80,470.97 | 2020 pp.101, 104 |
| 2021 | $186,148.10 | $346,148.10 | $346,148.10 | $258,849.97 | $87,298.13 | 2021 pp.102, 105 |
| 2022 | $402,935.51 (incl. $150,000 "reimbursements") | same | same | $189,782.75 | $213,152.76 | 2022 pp.100, 103 |
| 2024 | $197,318.17 | $197,318.17 | $196,968.65 | $117,500.00 | $79,468.65 | 2024 pp.98, 100 |

"Other charges" is the charged figure minus the move. It isn't printed and may include bills paid on the line. In 2023 nothing went into the reserve. That year $250,000 of the line's leftover 2022 money was sent to the Capital Improvement Fund instead (RES 309-23, December 5, 2023, p.11).

**Transfers into the line.** In two years, leftover money from other lines was moved into the economic-development line under N.J.S.A. 40A:4-59 before the move to the reserve:
- **2019.** RES 26-19 (January 15, $50,000 from unemployment), RES 61-19 (February 19, $50,000 from group insurance) and RES 79-19 (March 19, $50,000 from group insurance): $150,000 voted. The 2019 audit shows only $100,000 added (p.99). The other charges that year, $191,302.14, were larger than the line's own $118,521.47, so the extra money was needed for bills.
- **2021.** RES 57-21 (March 16, 2021, p.29): $160,000 from group insurance. See FF11.

**Still no vote for the moves themselves.** None of the nine moves into the reserve appears in a posted resolution under any wording I tried ("Economic Development Project", "Economic Redevelopment", "Reserve for Economic", and every 40A:4-59 and 40A:4-58 resolution from 2015 to 2026).

**The 2015 conflict, resolved.** See FF12. The vote to send $210,000 to surplus wasn't carried out in the books, and the money went to the reserve.

## FF11. Health-insurance money routed through the economic-development line in 2021

**What the records show.**
- On March 16, 2021 the Board moved $160,000 of leftover 2020 group-insurance money (0-01-526-200) into the 2020 "Econ Development O/E" line (0-01-226-200) under N.J.S.A. 40A:4-59 (RES 57-21, p.29).
- 40A:4-59 allows this only when a prior-year reserve "is insufficient to pay the claims authorized or incurred during said preceding year".
- The line already had $186,148.10 left over (2021 audit p.102). In 2021 it was charged $346,148.10, of which $258,849.97 went into the capital "Reserve for Economic Development Project" (p.105). The other charges come to $87,298.13 (computed), less than half of what the line already held.
- So the $160,000 wasn't needed to pay 2020 bills. On these figures, at least $72,701.87 of the $258,849.97 parked in the capital reserve ($258,849.97 less the line's own $186,148.10) must have come from the health-insurance money.

**In fairness.** In March the finance office may have expected 2020 redevelopment bills, such as redevelopment legal and planning invoices, that never came. Health insurance was budgeted high every year (finding RRRR), so this was spare money either way. The auditor printed the move.

**Why it matters.** The transfer law serves to pay last year's bills. Here it took money from one line, passed it through another, and parked it in a reserve with no stated purpose, where it still sits.

**How sure.** High on the figures, which are printed. The legal reading is mine.

**What would settle it.** The 2020 claims charged to 0-01-226-200 in 2021, and the CFO's worksheet behind RES 57-21 (OPRA request 10).

## FF12. The 2015 vote to send economic-development money to surplus

**What the records show.**
- **January 6, 2015, RES 6-15 (minutes p.30, read aloud on p.15).** The Board cancelled the unexpended $210,000 of "Economic Development Project, Other Expenses" "so that the unexpended balances may be credited to Surplus", "effective December 31, 2014". Four yes votes are recorded, with one commissioner absent.
- **2014 audit, A-3 (p.20).** The 2014 economic-redevelopment line, $365,000, shows $137,633.70 paid or charged, $227,366.30 reserved, and nothing in the "Balance Canceled" column.
- **2015 audit, A-11 (p.89).** The line's 2014 leftover of $272,083.31 was charged $271,933.92, and only $149.39 lapsed to surplus. Page 92 shows $246,000 of 2014 leftover money sent to the General Capital Fund "Reserve for Economic Development Project".
- **December 31, 2014 (minutes p.14).** A resident asked for an accounting of how the line's money was spent. Commissioner Evans answered that the invoices "are available by an OPRA request". On May 17, 2016 (p.25), asked whether the 2015 line went "back into the general ledger", he said leftovers "drop to ... the reserve. They regenerate our ... fund balance". That year $82,000 of it went into the capital reserve instead (2016 audit p.94).

**Reading.** The money the Board voted to return to surplus stayed in the line. Most of it, along with more, then went into a capital reserve that no vote created. The vote and the books can't both be right.

**In fairness.** A cancellation needs the CFO to book it. The Board may have changed course in a decision that wasn't posted, or a capital resolution may exist that the posted records don't include. The amounts stayed in Township accounts.

**How sure.** High that the vote and the books disagree. The cause is unknown.

**What would settle it.** The 2014 and 2015 general-ledger entries for account 4-01-226-200 and any later resolution about RES 6-15 (OPRA request 11).

## FF13. Leftover money moved after March 31, every case from 2015 to 2026

This builds on finding HH in [CLAIMS_VS_RECORDS.md](../CLAIMS_VS_RECORDS.md), which counted only the moves into the Capital Improvement Fund. I searched every posted resolution, agenda and set of minutes from 2015 to 2026 that cites 40A:4-59 or 40A:4-58. Every transfer voted after March 31 of the year after the money was budgeted is listed below. In the posted records, every such transfer from 2015 to 2018 was voted by March 31.

| Leftover from | Voted | Resolution | Law cited | Total | Where it went |
|---|---|---|---|---:|---|
| 2018 | Nov 7, 2019 | RES 277-19 (p.30) | 40A:4-59 | $1,375,000 | Capital Improvement Fund |
| 2019 | Jan 5, 2021 | RES 1-21 (p.1) | 40A:4-59 | $500,000 | Capital Improvement Fund (from group insurance), after 2019 money should have lapsed |
| 2020 | Nov 4, 2021 | RES 285-21 (minutes pp.30–31; sheet not posted) | read as "R.S. 48:4-59" | $1,680,000 | Snow removal $1,400,000; Capital Improvement Fund $280,000 |
| 2022 | Dec 5, 2023 | RES 309-23 (pp.10–11) | 40A:4-59 | $1,500,000 | Capital Improvement Fund |
| 2023 | Nov 7, 2024 | RES 327-24 (pp.4–5) | 40A:4-59 | $1,890,000 | Capital Improvement Fund |
| 2024 | Jun 17, 2025 | RES 161-25 (p.13) | 40A:4-59 | $2,000,000 | Capital Improvement Fund |
| 2025 | Apr 21, 2026 | RES 83-26 (pp.1–2) | 40A:4-58 | $2,250,000 | Capital Improvement Fund $1,500,000; Police & Fire Retirement System (5-01-244-241) $750,000 |
| **Total** | | | | **$11,195,000** | Capital $9,045,000; snow $1,400,000; pension $750,000 |

- **RES 83-26 is $2,250,000, not $1,500,000.** The database text of the April 21, 2026 resolution is garbled. I read the page images: the "TO" column has "Police & Fire Retirement Sys-I/S CAP 5-01-244-241 $750,000.00" and "Capital Improvement Fund O/E 5-01-802-200 1,500,000.00", with $2,250,000 taken from 24 lines (including $770,000 of group insurance, $215,000 of police pay and $200,000 of fire pay). Finding HH lists only the $1,500,000.
- **The pension line was already spent.** The 2025 audit (A-3, p.25) shows the 2025 police-and-fire pension appropriation of $4,365,072.00 paid or charged in full, with nothing reserved. 40A:4-59 allows moves only into a prior-year line that is short of money for that year's bills. I found no 2025 pension bill left unpaid. One possibility, which I haven't confirmed, is that the 2026 State pension bill, due April 1, was paid partly from 2025 leftovers.
- **RES 161-25.** The record shows $2,000,000 from more than two dozen lines, all to the Capital Improvement Fund (4-01-802-256). The $60,000 in it is the Haz-Mat stipend pay line it came *from*, not a sum sent to capital.
- **The law cited.** 40A:4-58 covers transfers within the current year's budget in its last two months. 40A:4-59 covers prior-year leftovers only "during the first 3 months" of the next year. Leftovers unspent at the end of that next year "shall forthwith lapse" (40A:4-60) and go back to surplus.
- **Effect on surplus.** Money that lapses becomes next year's surplus and lowers taxes. The amount lapsing fell from $2,038,106.67 (2020 audit A-1, p.13) to $192,501.33 (2025 audit p.14) as these late moves grew.
- **December 15, 2020, for comparison.** RES 316-20 moved $500,000 of the *current* 2020 budget to capital under 40A:4-58, in time. RES 1-21 replaced it with 2019 money, as finding HH notes.

**In fairness.** Every move is printed in the audits, and no auditor objected. The money stayed with the Township and paid for capital projects and snow removal. The Township could argue that the capital line was "insufficient to fulfill its purpose". The State may also have allowed more time in guidance I didn't find.

**How sure.** High on the votes and amounts. The legal question needs the Division of Local Government Services or the auditor to answer.

**What would settle it.** The CFO's request and any State approval for each late transfer, the auditor's view, and for RES 83-26 the 2025 pension claims it paid (OPRA request 12).

## FF14. Revenue added at the last minute that didn't arrive

The budget can count a revenue only if it is reasonably certain. A revenue that doesn't arrive comes out of the year's surplus. I compared each audit's "anticipated" and "realized" columns for every revenue line from 2009 to 2025 (revenue_realized.csv). Most shortfalls are small or are grants offset by spending. Two stand out because a budget amendment added them on the same day it cut the tax levy:

- **2017: school crossing guards, $476,000.** RES 181-17 (September 5, 2017; posted in the September 11 file, p.1) cut State "Replacement Revenue" by $2,000,000. To help fill the gap it added "Reimbursement for School Crossing Guards" ($0 to $476,000) and $701,789 from the tax-appeal reserve, and the local tax for municipal purposes fell by exactly $476,000 ($39,184,374.69 to $38,708,374.69). The 2017 audit shows $0 realized and a deficit of $476,000 (A-2, p.14). $437,715.40 arrived in 2018 as prior-year revenue (2018 audit p.17), $38,284.60 short.
- **2023: school-board contribution for crossing guards, $300,000.** RES 127-23 (June 8, 2023, p.1) added "BOE Contribution for Crossing Guards" ($0 to $300,000). The levy line fell from $43,377,892.46 to $42,043,801.46. The 2023 audit shows $0 realized and a deficit of $300,000 (A-2, p.16). The 2024 audit's list of prior-year revenue received (p.19) doesn't include it. The 2022 and 2025 audits show the $300,000 received in those years.
- **Smaller items.**
  - The rescue-squad donations budgeted from 2011 to 2017 fell short in all but 2014: $100,000 anticipated and $58,000 received (2011); $50,000 and $40,000 (2012); $50,000 and $12,326.86 (2013); $10,000 and $0 (2015); $10,000 and $4,510.43 (2016); $10,000 and $0 (2017). This adds to FF2.
  - In 2014, $250,000 of "Reserve for Contingency – Hoffman-LaRoche Redevelopment" was anticipated and $0 realized (2014 audit A-2, p.15).
  - In 2023 two payments came in late. The PB Nutclif excess sewer charge ($149,000 anticipated, $0) arrived in 2024 ($149,160.04). The senior housing payment in lieu of taxes ($101,000, $0) brought in $30,963.95 in 2024 (2024 audit p.19).

**In fairness.** Crossing guards protect schoolchildren, and the two boards share the cost. The 2023 money may have been paid late into another account, or offset against something the Township owed the school district. The Township absorbed both shortfalls, and its surplus still grew.

**How sure.** High that the 2023 audit shows nothing received. Medium that it was never paid, since it could be booked under another name.

**What would settle it.** The 2023 crossing-guard agreement or invoice to the Board of Education and the deposit record (OPRA request 13).

## FF10 updated. The 2015 and 2016 schedules

OCR of the 2015 and 2016 schedules (C-5 pp.107–109 and D-12 p.126 in 2015; C-5 pp.109–111 and D-12 p.128 in 2016) adds 171 rows. **Seven of the nine never-moving general ordinances, and water ordinance 2994, already showed the same balance at the end of 2014.** Each is idle in the 2015 audit with the same opening and closing balance. They are Donna Court ORD 3171 ($413,170.40) and ORD 3172 ($756,759.46), and ORDs 2776, 2900, 3106 and 3196. ORD 3149 ($80,774.13) and ORD 3292 ($1,218.29) last moved in 2015. ORD 3324 (East Centre Street) held $125,000.00 through 2015 and dropped to $45,867.63 in 2016. That settles the question in [STORM_MONEY_AND_OLD_PROJECTS.md](../STORM_MONEY_AND_OLD_PROJECTS.md) about the earlier Donna Court scan: both balances, $1,169,929.86 together, are unchanged from the end of 2014 to the end of 2025.

## State aid: anticipated versus received

- **Formula aid matched every year.** From 2009 to 2025, the Consolidated Municipal Property Tax Relief Aid and Energy Receipts Tax that each budget counted on equal the amount the audit shows received, to the dollar (revenue_realized.csv, A-2 pages). There is no gap to cover.
- **Discretionary aid was set by amendment.** "Replacement Revenue", State aid "to replace loss of $85m of assessed value due Hoffman-La Roche site closure" (May 20, 2014 minutes p.54), was introduced at one figure and amended to the State's award:

| Year | Introduced | Final | How the gap was handled | Record |
|---|---:|---:|---|---|
| 2014 | $969,380 | $2,750,153 | Aid rose | May 6, 2014 minutes p.184 |
| 2015 | $5,239,802 | $5,500,000 | Aid rose | June 2, 2015 minutes p.43 |
| 2017 | $4,675,000 | $2,675,000, then $3,675,000 | Tax-appeal reserve used ($701,789, then $346,596) and the $476,000 crossing-guard revenue (FF14) | RES 181-17, RES 195-17 |
| 2019 | $3,485,000 | $3,250,000 | Surplus used rose from $4,654,000 to $5,027,114; police and fire pay cut $75,000 each and group insurance $100,000; municipal levy cut $760,000 | RES 225-19 (Sept 17, 2019, p.12) |

The audits show the final figures received: $5,500,000 (2015, 2016), $3,675,000 (2017), $4,100,000 (2018), $3,250,000 (2019, 2020), $162,500 (2021). In 2021–2022 the budget showed $2,600,000 of property-tax relief aid. A June 7, 2022 amendment moved $462,793 of it to the Energy Receipts Tax line, with the same total (RES, June 7, 2022, p.19).
- **Not done.** I didn't download the State's own aid spreadsheets, because a web search didn't find a direct file. The amendments above show the Township matching the State's figures. The State's award letters would confirm them (OPRA request 14).

## Trends that look normal

- **Tax collection.** The share of each year's levy collected in the same year stayed between 97.90% (2010) and 98.96% (2024). It was 98.77% in 2025 (each audit's "Comparison of Tax Levies and Collections Currently").
- **Surplus.** Fund balance rose from $5,157,972.96 (end of 2010) to $8,905,489.03 (end of 2025). The budget used $3.8 million to $5.51 million of it a year, and each year added back $3.58 million to $5.95 million ("Excess in Revenue", A-1). That growth is steady and printed. The one link to a concern is FF13: the late transfers moved money that would otherwise have lapsed into surplus.

## More records to request (round 3)

10. **2021 economic-development transfer.** "For RES 57-21 (March 16, 2021): the CFO's worksheet or memo requesting the transfer of $160,000 from 2020 Group Insurance (0-01-526-200) to 2020 Economic Development O/E (0-01-226-200), and the list of 2020 claims charged to 0-01-226-200 in 2021."
11. **RES 6-15.** "The general-ledger entries for account 4-01-226-200 (2014 Economic Development Project O/E) from December 31, 2014 to December 31, 2015, including any entry carrying out RES 6-15 (January 6, 2015) and any later resolution amending or rescinding it."
12. **Late reserve transfers.** "For RES 277-19, 1-21, 285-21, 309-23, 327-24, 161-25 and 83-26: the CFO's transfer request, any correspondence with the Division of Local Government Services or the auditor about their timing, and for RES 83-26 the 2025 Police and Firemen's Retirement System invoice or claim paid from account 5-01-244-241."
13. **2023 crossing-guard contribution.** "The 2023 agreement, invoice or correspondence with the Nutley Board of Education on its $300,000 contribution for crossing guards, and the receipt or deposit record, or a statement that none was received."
14. **State aid.** "The Division of Local Government Services' award or certification letters for Replacement Revenue (Hoffman-La Roche) aid to Nutley for 2014 through 2021."

## Leads still open after round 3

- What the economic development reserve is for (requests 6 and 8).
- Whether the $300,000 for 2023 was ever paid (request 13).
- What the $750,000 pension transfer paid (request 12).
- Comparing the State's aid spreadsheets against the budgets (request 14).
- How $6,093,000 of leftover money reached the trust reserves (findings VV and WW). The audits show it as "Due to Other Trust Funds". I didn't match those moves to votes this round.


# Round 4 (December 29, 2026): final sweep

This round worked the four leads left after round 3: how $6,093,000 of leftover money reached the trust reserves, the State's own aid spreadsheets, the 2023 crossing-guard money, and anything in the extracts not yet examined. There are six new findings (FF15–FF20). FF14 and the State-aid section are updated. New tables: [trust_reserve_moves.csv](trust_reserve_moves.csv) and [state_aid_comparison.csv](state_aid_comparison.csv).

| # | Label | Concern | Amount | How sure | Ordinary explanation |
|---|---|---|---:|---|---|
| 15 | FF15 | Leftover budget money from six years went into four trust reserves in round amounts. No resolution in the posted records names a trust reserve as the destination | $6,093,000 | High on the amounts; "no vote" means none posted | Year-end charges the CFO books under the budget's dedication-by-rider; the auditors printed every move |
| 16 | FF16 | In 2026 the payroll summaries charged $195,560.16 to the storm reserve, in eight bill lists from March to October. I found no resolution authorizing use of the reserve | $195,560.16 | High on the bill lists; medium on "no resolution" | Winter storm and storm-debris wages; bill lists are voted on |
| 17 | FF17 | The State's aid certification shows $1,800,000 of property-tax relief aid (CMPTRA) for 2021. The Township budgeted and booked $2,600,000 | $800,000 | High that the two records differ; low that money is wrong | The $800,000 was converted from transitional aid during 2021, and the State's sheet records it as 2022 |
| 18 | FF18 | The 2023 school-board $300,000 for crossing guards never shows up later. The Mayor said in 2026 the Board "took on the cost" of crossing guards to help the school district | $300,000 | High that it isn't in the 2024 or 2025 revenue lists | A deliberate decision to help the school district, but the 2023 budget still counted it |
| 19 | FF19 | Employee health-benefit contributions were collected a year late three times | $87,790.43; $62,586.80; $178,547.90 | High on the figures | Retiree, leave or COBRA payments that arrive after year end |
| 20 | FF20 | The catch-all "Refunds/Reimbursements" revenue swings from $30,062.73 to $536,759.40 a year with no breakdown | $432,694.38 in 2024 | High on the figures; nothing known about the contents | Insurance-pool and vendor refunds that vary year to year |

## FF15. How $6,093,000 reached the trust reserves

Finding WW counted $6,093,000 of leftover budget money moved to trust accounts from 2018 to 2025. Each audit's Schedule of Appropriation Reserves (A-11) shows where the money went. It came from the previous year's leftovers. Each row below is a "Due to Other Trust Funds" line in the "Paid or Charged" total:

| Leftover from | Audit page | Sick and vacation | Storm recovery | Self-insurance | Unemployment | Total |
|---|---|---:|---:|---:|---:|---:|
| 2017 | 2018 audit p.99 | $600,000 | $550,000 | $239,000 | | $1,389,000 |
| 2018 | 2019 audit p.102 | $256,000 | | | | $256,000 |
| 2019 | 2020 audit p.104 | | $580,000 | | | $580,000 |
| 2020 | 2021 audit p.105 | $557,000 | $1,450,000 | $101,000 | $60,000 | $2,168,000 |
| 2022 | 2023 audit p.101 | $500,000 | $200,000 | | | $700,000 |
| 2024 | 2025 audit p.99 | $400,000 | $300,000 | $240,000 | $60,000 | $1,000,000 |
| **Total** | | **$2,313,000** | **$3,080,000** | **$580,000** | **$120,000** | **$6,093,000** |

The 2021 and 2023 leftovers (2022 audit p.103 and 2024 audit p.100) sent nothing to trusts.

- **The amounts reach the trust balances.** In 2025 the sick-and-vacation reserve went from $1,288,610.99, plus $400,000 in, less $792,605.41 paid out, to $896,005.58. The self-insurance reserve went from $340,000.00, plus $240,000 in, less $225,099.75 paid, to $354,900.25 (2025 audit B balance sheet p.31, A-11 p.99, B-4 cash p.105).
- **The votes.** I read every posted resolution, agenda and set of minutes from 2016 to 2026 that cites 40A:4-59 or 40A:4-58, or that mentions appropriation reserves together with sick leave, storm, self-insurance or unemployment. None names a trust reserve as the destination of a transfer. The transfer resolutions found move money between budget lines (for example RES of January 15, 2019 p.31, $55,000 from Unemployment to Economic Development and the Attorney; RES of February 18, 2020 p.16, $296,000 among operating lines). The only partial link is **RES 285-21** (November 4, 2021, minutes pp.30–31, sheet not posted; FF13), which moved $1,400,000 of 2020 leftovers into snow removal. That money then went into the storm trust (finding VV). The other $4,693,000 has no vote naming its destination.
- **The laws the records cite.** No transfer document cites a law for these moves. The posted records cite two laws in this area. The budget's "Dedication by Rider – (N.J.S.A. 40A:4-39)" sheet lists "Accumulated Absences", "Storm Recovery Trust" and "Unemployment Compensation Insurance" as dedicated trusts (2020 budget sheet, in the 2020-05-05 report file p.68). The State checklist cites N.J.S.A. 40A:4-62.1 for the storm reserve: "Unexpended balances budgeted annually for storm recovery purposes may be lapsed into the reserve" (2019 Best Practices p.4). A rider lets a trust take in and spend its dedicated revenue. It doesn't by itself move leftover money from other lines. I didn't see a self-insurance trust in the part of the rider list read.
- **Sick-leave funding.** The CFO told the Board on April 24, 2018 that the reserve was funded at $1,620,194.99 against $412,814.72 unfunded at the end of 2017 (2018-05-01 report pp.1–3; the May 1, 2018 minutes, p.15: "80 percent of it is fully funded"). At the end of 2025 the liability was $2,895,224.63 and the reserve held $896,006 (2025 audit notes, p.70). The share funded fell from about 80% to about 31% (896,006 ÷ 2,895,225), even with $2,313,000 added from leftovers.

**In fairness.** Funding sick-leave, insurance and storm reserves is prudent and every move is printed. The CFO may book these as year-end charges under the rider without a separate vote, and the auditor made no comment. The storm part depends on how 40A:4-62.1 is read (finding VV).

**How sure.** High on the amounts and pages. "No vote" means none in the posted records. Votes before 2016 aren't relevant, because every move here is from 2018 on.

**What would settle it.** The journal entries and any authorizing resolution or CFO memo for each "Due to Other Trust Funds" charge, with the budget lines charged (OPRA request 15).

## FF16. Payroll charged to the storm reserve in 2026

The bill lists' payroll summaries show charges to the "Reserve for Storm Recovery": March 3, 2026 p.10 ($82,670.31); March 17 p.6 ($54,750.55); April 7 p.8 ($715.08); July 7 p.8 ($5,463.60); August 4 p.6 ($42,223.68); August 18 p.5 ($2,225.47); September 1 p.6 ($5,466.07); October 6 p.8 ($2,045.40). The total is **$195,560.16**. Earlier ones were August 3, 2021 p.7 ($3,132.66), September 7, 2021 p.6 ($1,249.80) and November 14, 2022 p.5 ($81,680.94). The 2025 audit shows only $915 spent from the reserve in 2025, and $2,017,733.21 left at year end (p.105, p.31). I searched every 2024–2026 resolution and agenda for "storm". None authorizes use of the reserve, though N.J.S.A. 40A:4-62.1 requires "passage of a resolution of the governing body" (finding VV).

**In fairness.** Winter 2026 storm work explains the March charges. Summer storm cleanup could explain the August charge. The Board votes on every bill list, and that may be taken as approval.

**How sure.** High on the amounts. Medium that no specific resolution exists, since a bill-list vote may be treated as the resolution.

**What would settle it.** The payroll detail behind each charge, the storm events, and any resolution authorizing use of the reserve in 2026 (OPRA request 16).

## FF17. The State's aid spreadsheets against the budgets

I downloaded the State's Certification of State Aid files for 2009 to 2026 (`csa_xls_<year>.xls`) and the Certification of State Aid Schedules for 2018 to 2026 (`aidcert1819.xlsx` to `aidcert2627.xlsx`) from the DLGS Municipal State Aid page (https://www.nj.gov/dca/dlgs/resources/Muni_StateAid.shtml). I then compared Nutley's row (M-code 0716) with each audit's realized revenue ([state_aid_comparison.csv](state_aid_comparison.csv)).

- **Every year matches except three.** CMPTRA, Energy Receipts Tax, transitional ("Replacement Revenue") aid and Municipal Relief Fund aid match to the dollar for 2009–2012, 2014–2017, 2019, 2020, 2022, 2024 and 2025. The 2013 file is a calculator with no flat table, but the audit's total ($2,647,630.42) equals the State's unchanged total for 2012 and 2014.
- **2021: $800,000.** The State's sheets show 2021 CMPTRA of $1,800,000 ("Transitional Aid to be converted to CMPTRA" $1,800,000, aidcert2122.xlsx). The next year's sheet still gives "2021 Final CMPTRA" as $1,800,000 and 2021 transitional aid as $162,500, then lists $800,000 more "to be converted" in 2022 (aidcert2223.xlsx). Nutley's budget amendment of July 20, 2021 (RES p.2; again August 3, 2021, p.10) cut Transitional Aid from $962,500 to $162,500 and raised CMPTRA from $1,800,000 to $2,600,000. The 2021 audit shows $2,600,000 realized (p.15). Commissioner Evans said on October 5, 2021 that the Township had negotiated "a permanent aid amount going forward for $2,600,000" (minutes p.24). The April 2021 introduction slides said $1,800,000 had been converted so far (2021-04-06 report p.6). The cash total is the same either way. The State's sheet books the extra $800,000 as 2022 permanent aid. Nutley booked it as 2021 permanent aid.
- **2018: the split.** The State's 2018 figures are CMPTRA $112,462 and ETR $2,535,168. The 2018 audit shows $179,300 and $2,468,330, the 2017 split. The total, $2,647,630, is the same.
- **2023 Municipal Relief Fund: $116.05.** The State lists $547,474. The 2024 budget used $547,357.95 (2024 audit p.16).

**In fairness.** The 2021 amendment followed a later State decision, and the audit confirms the cash. Labels can differ when aid is converted in the middle of a year. The other two gaps are tiny or only a split.

**How sure.** High that the records differ. Low that anything is wrong with the money.

**What would settle it.** The State's 2021 aid notices and payment record for the $800,000 (OPRA request 17, which extends request 14).

## FF18 (updates FF14). The 2023 crossing-guard money

- **Not in 2024 or 2025.** The 2024 audit's list of prior-year revenue received (p.19) and the 2025 list (p.18) don't include it. The 2025 list does include other school-board items ($12,500 bulk waste and $7,500 fiber optic). No other revenue line in the 2024 or 2025 audit names the school board except physician services ($4,408 in 2024, p.17).
- **The pattern by year** (revenue_realized.csv; 2026 budget sheet 10, p.26):

| Year | Budgeted | Received that year | Record |
|---|---:|---:|---|
| 2022 | $300,000 | $300,000 | 2022 audit p.16 |
| 2023 | $300,000 | $0 | 2023 audit p.16 |
| 2024 | not budgeted | — | 2024 audit A-2 |
| 2025 | $300,000 | $300,000 | 2025 audit p.16 |
| 2026 | not budgeted | — | 2026 budget p.26 |

- **The school district's audits.** The NJ Department of Education's posted reports for Nutley's district (fiscal years ending June 2023, 2024 and 2025: `/education/finance/fp/acfr/search/23|24|25/3750.pdf`) never use the words "crossing" or "guard", and they don't itemize payments to the Township. They can't settle it.
- **The Township's explanation.** Mayor Kelly's 2026 State of the Township (June 11, 2026, news post p.1): "As a way to financially assist the BOE's financial struggles, the BOC took on the cost of providing crossing guards".

**In fairness.** If the Board decided to forgo the 2023 payment to help the district, the shortfall was a policy choice and the Township's surplus absorbed it. The 2025 payment shows the arrangement continued in some years.

**How sure.** High that the $300,000 for 2023 isn't recorded as received in 2023, 2024 or 2025. Medium that it was never paid at all, since an offset can't be ruled out.

**What would settle it.** The Township side is OPRA request 13. The school board side is OPRA request 19.

## FF19. Employee health contributions collected a year late

The lists of "Miscellaneous Revenue Not Anticipated" include "Employee Health Benefits Contributions" for a prior year: $87,790.43 for 2018 (2019 audit p.18), $62,586.80 for 2019 (2020 audit p.19) and $178,547.90 for 2021 (2022 audit p.19). Contributions taken through payroll arrive in the same year. These look like amounts billed or collected after the fact. This sits beside FF3, where health premiums were taken after tax.

**In fairness.** Employees on leave, retirees and COBRA participants often pay late. The money was collected and counted.

**How sure.** High on the amounts. Unknown on who paid and why.

**What would settle it.** The receipt detail for these three entries (OPRA request 18).

## FF20. "Refunds/Reimbursements" swings

The same lists show "Refunds/Reimbursements" of $112,762.79 (2013), $453,159.88 (2017), $536,759.40 (2018), $298,992.85 (2019), $166,138.11 (2020), $30,062.73 (2021), $44,619.55 (2022), $58,891.23 (2023), $432,694.38 (2024) and $55,246.75 (2025) (A-2 last page, pp.17–19 in each audit). There's no breakdown. "Other Miscellaneous" rose from $1,935.37 (2023, p.18) to $60,998.28 (2025, p.18).

**In fairness.** Joint insurance fund dividends, vendor credits and voided prior-year checks often land here, and they vary.

**How sure.** High on the figures. Nothing is known about the contents.

**What would settle it.** The ledger detail for this revenue account in 2017, 2018 and 2024, and for "Other Miscellaneous" in 2025 (OPRA request 18).

## Checked in round 4, and it looks normal

- **Cancellations at year end.** The amounts "cancelled" in the Current Fund operations statement are small: $95.80 (2021, 2022), $525.48 (2023), $13,746.13 (2025) (A-1, pp.14–15). Leftovers lapsing to surplus fell from $2,038,106.67 (2020) to $192,501.33 (2025), already covered in FF13.
- **Sick-leave payouts in 2026.** Payroll charges to "Reserve for Accrued Sick & Vacation" ($164,997.29 on March 3, 2026 p.10; $110,508.58 on July 7, 2026 p.8) are leave payouts. They are covered by the pay track.

## More records to request (round 4)

15. **Trust reserve moves.** "For each 'Due to Other Trust Funds' charge against prior-year appropriation reserves shown on Schedule A-11 of the 2018, 2019, 2020, 2021, 2023 and 2025 audits (Accumulated Sick and Vacation Pay, Storm Recovery, Self Insurance and Unemployment Insurance; $6,093,000 in total): the journal entry, the budget lines charged, and any resolution, CFO memorandum or other authorization."
16. **Storm reserve payroll, 2026.** "The payroll detail (department, employee count, hours, storm event) for each 2026 payroll charge to the Reserve for Storm Recovery, and any 2025 or 2026 resolution authorizing expenditures from that reserve under N.J.S.A. 40A:4-62.1."
17. **2021 State aid.** "The Division of Local Government Services' notices, and the Township's receipt records, for 2021 Transitional Aid and Consolidated Municipal Property Tax Relief Aid, including the conversion of $800,000 of transitional aid to CMPTRA reflected in the July 20, 2021 budget amendment."
18. **Unanticipated revenue detail.** "The general-ledger detail for the Current Fund miscellaneous revenue not anticipated accounts 'Refunds/Reimbursements' (2017, 2018, 2024), 'Other Miscellaneous' (2025), and 'Employee Health Benefits Contributions – prior year' (received 2019, 2020, 2022), showing payer, date and amount."
19. **To the Nutley Board of Education's records custodian.** "Any agreement, resolution, invoice or payment record concerning a contribution to the Township of Nutley for school crossing guards for calendar years 2022 through 2026, and any record of a decision not to pay the 2023 contribution."
20. **Interfund balances (FF6).** "The December 31, 2023 bank reconciliations for each Township fund sharing a Current Fund bank account, and the 2024 journal entries that settled the Current Fund's balances due to the Trust, General Capital and Water Capital funds."
21. **Idle reserves and ordinances (FF7, FF10).** "Any record since 2014 of a plan, resolution or grantor correspondence about cancelling or using the balances of the twelve unchanged reserves listed in the 2025 audit and the general capital ordinances with balances unchanged since 2017 (including Ordinances 3171 and 3172, Donna Court)."

# Fund flows: what's settled, what needs records

**Settled from the posted records**
- How the economic development reserve was filled: nine moves of leftover money, 2015–2024 (FF8).
- The RES 6-15 conflict: the money went to the reserve, not to surplus (FF12).
- Where the $6,093,000 of trust money came from, by year and by reserve (FF15).
- State formula aid matches the State's own spreadsheets in every year checked, apart from the three items in FF17.
- None of the 80 posted audits, statements, debt statements and budgets was revised after posting (round 2 fresh-copy check).
- The 2015–2016 ordinance schedules: the Donna Court balances haven't changed since 2014 (FF10).
- Closed as normal: the 2019 special emergency, Municipal Relief Fund aid, 2017 prepaid taxes, tax liens, the asset sale, litigation and unemployment trusts, Community Environmental Health Act trust, year-end cancellations, county open space and PILOT checks.

**Open, with the request that would settle each**

| Item | What's open | OPRA draft |
|---|---|---|
| FF1 | Which two contracts broke the law and whose backup was missing | 1 |
| FF2 | Restrictions on the $255,144.08; the 2020 review report | 2 |
| FF3 | Firm, cost, years and repayments for the after-tax premiums | 3 |
| FF4 | Spending and funding plan for water ordinances 3322 and 3343 | 4, 9 |
| FF5 | Status of the $1,069,012.20 flood grant receivable and its cut to $547,012.20 | 5 |
| FF6 | The cash behind the $19.5 million owed to other funds, and how it was settled | 20 |
| FF7 | Whether the twelve idle reserves must be returned or can be used | 21 |
| FF8 | Purpose of the economic development reserve and the authority for each move | 6, 8 |
| FF9 | Off-duty police billing since 2017 and closing of the trust account | 7 |
| FF10 | Plan for $3.5 million of idle capital ordinances | 21 |
| FF11 | What the $160,000 moved by RES 57-21 paid | 10 |
| FF12 | The ledger entries that overrode RES 6-15 | 11 |
| FF13 | The legal basis for $11,195,000 moved late, and what the $750,000 pension move paid | 12 |
| FF14 / FF18 | Whether the 2023 $300,000 was ever paid, offset or forgiven | 13, 19 |
| FF15 | The authority for each trust charge (all but RES 285-21's $1,400,000) | 15 |
| FF16 | The resolution and storm events behind $195,560.16 of 2026 storm-reserve payroll | 16 |
| FF17 | Which year the State counts the $800,000 of 2021 aid in | 17, 14 |
| FF19, FF20 | What is in the late health contributions and the refund swings | 18 |
| State aid | Replacement Revenue award letters, 2014–2021 | 14 |

None of these requests has been sent. This track has run out of leads it can support from posted records. Everything left needs one of the requests above.
