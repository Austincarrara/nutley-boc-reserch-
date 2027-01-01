# Weights and data fixes

Written December 25, 2026, as the twenty-sixth review, and rescored in each review since. I measured how much each kind of evidence should count, repaired the payment lists, filled some gaps with labelled estimates and rescored every finding. There are now 264.

## Answer

- **The payment data had real holes.** About $12.2 million of payments were missing, and $3.3 million of payroll lines were counted as bills. Both are now fixed in a separate table.
- **The findings mostly held.** About a dozen published totals moved, nearly all by about 5% or less. One firm's total was 24% too low, because I had missed misspelled versions of its name.
- **Known schedules can fill some gaps.** School and sewer bills are paid in fixed amounts, so I can work out what two missing bill lists mostly held. That makes an innocent answer to the missing $770,000 for 777 Bloomfield Avenue more likely.
- **Weights now rank every finding.** Ten of 264 score "High" on both scales. In an earlier round it was 26 of 231. **The evidence didn't get worse. My scoring got stricter.** The weights used to rest on only 25 of my past mistakes. Now they use every one I have logged, so my sums now stand at 0.73, below the line for "High". Small changes in that one setting move many findings, so read the order more than the label.
- **The weights aren't a lie detector.** They would have flagged only one of the 55 past mistakes I tested. They show where to look first, not what is true.

## What I fixed in the data

| Problem | Fix | Amount |
|---|---|---:|
| 299 payment lines missing from the table | Read again from the bill lists | $8,869,361.60 |
| The October 20, 2026 list was mostly unread | Read by eye, 186 lines. All six department totals agree | $5,011,905.34, was $1,671,541.42 |
| 62 payroll lines on four lists were counted as bills | Removed | $3,289,874.67 |
| 35 amounts were misread, such as 7s read as 1s | Corrected from the page | $56,522.46 net |
| Department columns were shifted on dozens of lists | Changed 708 lines | none; only the department changes |

**The test:** each bill list prints its own total. Before the fixes, 223 of 257 lists matched theirs. Now 246 do. Department totals on the 47 repaired lists went from 99 matching to 200, out of 246.

**Still open:** ten lists are off by $9,993.88 in all, and the January 17, 2023 file has no payees at all. Every list is in [`data/bill_list_check.csv`](data/bill_list_check.csv).

## The best proof that the repair worked

The Township pays the schools twice a month in equal amounts, and the audits report the yearly total. I had not used the audits to make the repairs, so they are a fair test.

| Year | In the database | After repairs and three filled-in payments | Audit | Off by |
|---|---:|---:|---:|---:|
| 2016 | $55,339,381 | $55,339,381 | $55,339,380 | $1 |
| 2017 | $51,749,875 | $56,409,285 | $56,409,282 | $3 |
| 2018 | $57,444,752 | $57,444,752 | $57,444,758 | $6 |
| 2019 | $59,281,468 | $59,281,468 | $59,281,466 | $2 |
| 2020 | $60,137,117 | $60,137,117 | $60,137,117 | $0 |
| 2021 | $59,571,160 | $62,159,269 | $62,159,269 | $0 |
| 2022 | $63,991,153 | $63,991,153 | $63,991,153 | $0 |
| 2023 | $58,917,905 | $64,219,877 | $64,219,877 | $0 |
| 2024 | $66,349,584 | $66,349,584 | $66,349,584 | $0 |
| 2025 | $65,929,452 | $68,754,968 | $68,754,968 | $0 |

Through 2021 the audit figure is school tax plus State aid passed on to the schools. This also clears the Township on one point: across $614 million, I found no school payment missing or paid twice.

## Gaps I filled with estimates

These are estimates, not records. Each is in [`data/missing_records_estimated.csv`](data/missing_records_estimated.csv).

| Missing | Estimate | How far to trust it |
|---|---|---|
| School payments on January 17 and February 21, 2023, and April 15, 2025 | $2,650,986, $2,650,986 and $2,825,516 | High. Both years then match the audits to the dollar |
| Sewer commission payments on January 17, 2023 and April 15, 2025 | $998,720.49 and $1,180,865.89 | High. It is paid four times a year, and the audits show both years paid in full |
| The rest of the January 17, 2023 list | $1,554,109.03 | The amount is firm. The payees are unknown |
| The rest of the April 15, 2025 list | $1,907,263.27 | The amount is firm. The payees are unknown |
| 289 agenda resolutions from 2024 to 2026 with no vote or minutes on file | About 281 passed | Fair for the group, useless for any one item |
| Abstentions or "No" votes hidden among them | About 3 | Same |
| Totals of the February 21, 2023, September 15, 2026 and December 15, 2026 lists | About $4.1 million, $5.8 million and $5.8 million | Low. Half of such guesses miss by 16% or more |

**What this changes for 777 Bloomfield Avenue.** The missing $770,000 in [finding YYY](EARLIER_RESEARCH_REVIEW.md) was probably on the April 15, 2025 list:

- Revenue and Finance plus Water and Sewer came to $5,027,330.99 that night. The school and sewer payments take up $4,006,381.89, which leaves $1,020,949.10.
- Ordinary spending by those two departments on the other 23 lists of 2025 ran from $111,482 to $749,035. That leaves out county tax, debt, pensions and other 777 payments. So something large and unusual was there.
- Take out $770,000 and $250,949.10 is left, which is a normal amount.
- Only the list itself can prove it. Letters 10 and 17 ask for it.

## MMMMM. Two nights with no payee list on file

- **January 17, 2023:** the file named "Bill List" holds only the payroll page. The Clerk read a grand total of $6,114,572.73, of which $910,757.21 was payroll (minutes p.6). That leaves $5,203,815.52 with no payees.
- **April 15, 2025:** no list is on file. The Clerk read $6,935,429.38, of which $1,021,784.22 was payroll (minutes p.5). That leaves $5,913,645.16.
- **Together:** $11,117,460.68. About $7.7 million of it was regular school and sewer payments, if my estimates are right.
- **In fairness:** the totals were read aloud by department, and the full lists were probably available at Town Hall.
- **Also missing:** agendas name bill lists for February 21, 2023, September 15, 2026 and December 15, 2026, and none is on file.

## How the weights work

Each finding gets three numbers, multiplied together:

1. **Will it hold?** The chance that no part of the claim needs correcting. Each kind of evidence it rests on lowers the score.
2. **Does it matter,** if there is no good explanation?
3. **Is there an ordinary explanation?** The more likely one is, the lower the score.

| Evidence | Weight | Where it comes from |
|---|---:|---|
| Printed words, votes and figures | 0.94 | Measured: 14 of 235. I misread what a page meant, or trusted a slip on it |
| My transcript of a recording | 0.95 | My judgment. I checked the key quotes with a second, stronger program |
| Two names, dates or IDs match | 0.75 | Measured: 5 of 21 |
| My own sums and comparisons | 0.73 | Measured: 24 of 90 |
| "Not found" | 0.85, then cut again for missing records | Measured: 12 of 81 |
| Outside records | 0.90 | My judgment. The script can't recheck them |
| My reading of a law | 0.70 | My judgment. No lawyer or State office has confirmed any |

- **How I count.** The first number is every mistake of that kind I have logged, caught before publishing or not. The second is how many findings rest on that evidence today. So it is a careful guess, not an exact error rate. The list is in [`data/mistake_evidence.csv`](data/mistake_evidence.csv).
- **"Not found" depends on the year.** Votes are on file for 97% of 2023 agenda resolutions, 88% of 2025, 74% of 2024 and only 51% of 2026.
- **A shared surname is close to a coin flip.** Among 45 donors whose surname matched a paid firm's name and who told the State where they work, 26 worked there. That is 58%, so I still mark those `[LEAD-UNVERIFIED]`.
- **I didn't score officials' statements.** I picked ones that looked doubtful, so any rate would be unfair to them.
- **The rest is judgment:** how much something matters, and how likely an innocent answer is. All weights are in [`data/evidence_weights.csv`](data/evidence_weights.csv).

## What the weights changed

| | Finding | Before | Now |
|---|---|---|---|
| 8 | Police and fire vehicles bought as an "emergency" 27 months after the storm | Not in my top ten, and no letter | Ranked 1, and in new Letter 17 |
| JJJJ | Water notices 7 and 12 months late | Not in my top ten | Ranked 2 |
| 1 | Two lawyers' gifts during their firm's no-bid contract | No letter | In the top twenty, and in Letter 17 |
| TT, HH, QQQQ, MMM | 200 Metro tax, late transfers, ambulance billing, spill cleanup | In my top ten | Lower. They lean on my reading of a law or on missing records. The first now has a likely innocent answer |
| LL, NNN, YYY, LLLL, Z | Pension bill, data center, the $770,000, federal water orders, the bid limit | High or Medium | Low. "Not found" is weak for those years |

Rank isn't the same as urgency. Letters 1 and 9 still go first, because one receipt can settle ZZ, and Letter 9 asks about federal money that had to be spent by December 31, 2026.

**How steady is the ranking?** I changed every weight at random 2,000 times. The top 14 stayed in the top 30 at least 87% of the time, and the whole top 20 at least 25% of the time. So only the top 14 are firm. Below that it is closer to a toss-up, and small differences don't mean much.

**Would it have caught my mistakes?** Almost never. I scored each past mistake without letting it count toward its own weight. Only one of the 55 fell below the middle score: TT, the tax-deal shortfall, which also leaned on my reading of a law. The weights had moved it out of my top ten before I found the innocent answer. All 55 came from sums, matches, missing records or misread pages, and 176 of the 264 findings rest on at least one of the first three. Checking the source is still the only real test.

## My errors this round corrected

- **Missing payments.** The database had already marked 35 bill lists as not adding up, or having no total. I hadn't looked. My "99.8% of payments match the page" test only checked lines that had been loaded, so it couldn't see missing ones.
- **"Bill lists add up."** I said that of 2019 to 2025 in [TAX_DEALS_AND_RESERVES.md](TAX_DEALS_AND_RESERVES.md). The November 30, 2021 file held a second list worth $2,830,058.62 that was never loaded.
- **Viridian Environmental.** One report gave $283,323.12. It left out payments under misspelled names. The right figure is $350,949.65.
- **A near miss.** A repaired line looked like a new $41,465.80 truck repair with no public award. It was a payroll transfer that shared an order number. I caught it on the page image.

| Total | Before | Now |
|---|---:|---:|
| Nutley Jr. Raider Booster Club | $259,074.87 (123 payments) | $272,750.71 (126) |
| Nutley Family Service Bureau | $505,057.19 | $515,473.82 |
| Inglesino firm | $2,888,198.27 | $2,946,529.06 |
| F. Basso Jr. (garbage) | $13,946,443.01 | $13,967,284.67 |
| National Fuel Oil | $3,503,021.06 | $3,529,084.19 |
| Antonelli firm (labor law) | $276,805.00 | $280,655.00 |
| O'Toole Scrivo | $276,612.50 | $276,907.50 |
| Gabriele Roofing, 2026 regular order | $88,450.00 | $97,722.08, under a $100,000 limit |

These findings didn't change: the 56 large orders with no vendor named, the Storm Ida orders, the leaf and brush contract, and the test of which commissioner's department pays which donors.

## Where the fixes are, and how to use them

- **The fixes are in [`data/payment_fixes.csv`](data/payment_fixes.csv),** one row each, with the file and page. `build_research.py` applies them before it adds anything up.
- **The main database is unchanged.** You asked me not to change existing files. Anyone who queries `data/boc.sqlite3` directly still gets the old totals. Building the fixes in would mean making new `seed/` files and rerunning the project's own tests.
- **Private people** on the repaired lines appear as "(a person; see the page)".

## Limits

- Some repaired lines have a misread payee or order number. The amounts are firmer than the names.
- On 18 repaired lists, at least one department total is still off.
- Bill lists before 2016 are printed inside the minutes and aren't in the database. I read 113 of them for the firms in these reports ([LIMITS_LIFTED.md](LIMITS_LIFTED.md)).
- The mistakes I counted are only the ones I found, so the real error rates are probably higher.
