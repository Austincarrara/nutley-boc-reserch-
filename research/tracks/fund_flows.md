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

Labels FF1 to FF7 are listed in [fund_flows_findings.csv](fund_flows_findings.csv), in the same columns as `data/findings_index.csv`. I kept them out of that file because it feeds the project's weighting and ranking checks, and four other tracks are adding findings at the same time. Merging them in is a separate step.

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
