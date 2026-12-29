# Weights and data fixes

Written December 25, 2026, as the twenty-sixth review, and rescored in each review since. I measured how much each kind of evidence should count, repaired the payment lists, filled some gaps with labelled estimates and rescored every finding. There are now 300.

## Answer

- **The payment data had real holes.** About $12.2 million of payments were missing, and $3.3 million of payroll lines were counted as bills. Both are now fixed in a separate table.
- **The findings mostly held.** About a dozen published totals moved, nearly all by about 5% or less. One firm's total was 24% too low, because I had missed misspelled versions of its name.
- **Known schedules can fill some gaps.** School and sewer bills are paid in fixed amounts, so I can work out what two missing bill lists mostly held. That makes an innocent answer to the missing $770,000 for 777 Bloomfield Avenue more likely.
- **Weights now rank every finding.** Twenty of 300 score "High" on both scales after leads round 2 on December 29, 2026. After the six research tracks were merged it was sixteen of 294. Before the merge it was fourteen of 231, and 26 before the error counts were rebuilt from tagged mistakes on December 28, 2026. Before the weights it was 28 of 127. The number moves a lot with one setting: my sums now stand at 0.77, under the line for "High". Last round they were at 0.78, and only thirteen findings made it. **Most of that jump is the line, not better evidence.** The same thing happened in the thirty-eighth review: nine older findings rose a grade, three of them into "High" on both, only because two new "not found" findings nudged that weight from 0.84 to 0.85.
- **The weights aren't a lie detector.** They would have flagged only one of the 35 past mistakes I tested. They show where to look first, not what is true.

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
| Printed words, votes and figures | 1.00 | Measured: 253 findings use it, and none failed because a page was misread |
| My transcript of a recording | 0.95 | My judgment. I checked the key quotes with a second, stronger program |
| Two names, dates or IDs match | 0.80 | Measured: 6 of 31 needed correcting |
| My own sums and comparisons | 0.77 | Measured: 21 of 91 |
| "Not found" | 0.91, then cut again for missing records | Measured: 8 of 95 |
| Outside records | 0.90 | My judgment. The script can't recheck them |
| My reading of a law | 0.70 | My judgment. No lawyer or State office has confirmed any |

- **"Not found" depends on the year.** Votes are on file for 97% of 2023 agenda resolutions, 88% of 2025, 74% of 2024 and only 51% of 2026.
- **A shared surname is close to a coin flip.** Among 45 donors whose surname matched a paid firm's name and who told the State where they work, 26 worked there. That is 58%, so I still mark those `[LEAD-UNVERIFIED]`.
- **I didn't score officials' statements.** I picked ones that looked doubtful, so any rate would be unfair to them.
- **The rest is judgment:** how much something matters, and how likely an innocent answer is. All weights are in [`data/evidence_weights.csv`](data/evidence_weights.csv).

## What the weights changed

| | Finding | Before | Now |
|---|---|---|---|
| 8 | Police and fire vehicles bought as an "emergency" 27 months after the storm | Not in my top ten, and no letter | Ranked 1, and in new Letter 17 |
| JJJJ | Water notices 7 and 12 months late | Not in my top ten | Ranked 2 |
| 1 | Two lawyers' gifts during their firm's no-bid contract | No letter | In the top ten, and in Letter 17 |
| TT, HH, QQQQ, MMM | 200 Metro tax, late transfers, ambulance billing, spill cleanup | In my top ten | Lower. They lean on my reading of a law or on missing records. The first now has a likely innocent answer |
| LL, NNN, YYY, LLLL, Z | Pension bill, data center, the $770,000, federal water orders, the bid limit | High or Medium | Low. "Not found" is weak for those years |

Rank isn't the same as urgency. Letters 1 and 9 still go first, because one receipt can settle ZZ and a federal deadline falls on December 31.

**How steady is the ranking?** I changed every weight at random 2,000 times. The top 14 stayed in the top 30 at least 57% of the time, and the whole top 20 at least 27% of the time. (I had written 98% for all 20, and that stopped being true when I added findings.) Below about rank 25 it is close to a toss-up, so don't read much into small differences there.

**Would it have caught my mistakes?** Almost never. I scored each past mistake without letting it count toward its own weight. Only one of the 35 fell below the middle score: TT, the tax-deal shortfall, which also leaned on my reading of a law. The weights had moved it out of my top ten before I found the innocent answer. All 35 came from sums, matches or missing records, but 199 of the 300 findings rest on at least one of those. Checking the source is still the only real test.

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

## Continued research on the scoring model (December 28, 2026)

*Added later, on the local branch `boc-model-research-continued`. Nothing above this heading was changed.*

The scoring above is the only quantitative model in this research: it turns each finding's evidence, a judgment of how much it matters, and a judgment of how likely an ordinary explanation is into one priority score and a rank. This section reruns it, tests how far its results can be trusted, and tries reasonable changes. Every number below comes from [`model_check.py`](model_check.py), and the full output is in [`model_check_results.csv`](model_check_results.csv). The script reads `data/findings_index.csv` and changes no other file.

### The published results reproduce

- The script repeats the scoring in `build_research.py`. It matches the committed rank and priority of all 231 findings, and the committed steadiness of all 231.
- Weights: printed 1.00, math 0.81, not found 0.86, match 0.88, outside 0.90, law reading 0.70, recording 0.95.
- 26 of 231 findings score "High" on both scales. The top ten are 8, JJJJ, EEEE, BBBBB, CCCCC, VVVVV, WWWW, XXX, NNNNN and PPPPPPP.
- The top 14 stay in the top 30 at least 93.15% of the time, and the top 20 at least 65.00%. With five other random seeds, the top-14 figure ranges from 92.2% to 93.8%, and the top-20 figure from 65.6% to 67.9%. The steadiness result is not an accident of the seed.
- The backtest also reproduces: 1 of the 25 past mistakes scores below the median chance it holds (0.81).

### What the checks found

**1. The "High" grade sits on a cliff.** 46 findings have a chance-it-holds of exactly 0.81, and 74 are between 0.78 and 0.82. If the math weight were 0.79, 18 findings would be "High" on both scales instead of 26. At 0.80 or above it is 26.

**2. The error counts behind the weights are out of date.** The mistake list in [HOW_RELIABLE_IS_THIS.md](HOW_RELIABLE_IS_THIS.md) has grown from 44 entries to 51 since the error counts were last changed, but the counts stayed at 14 math, 9 "not found" and 2 match. Meanwhile new findings raised the math weight from 0.75 to 0.81, because each new finding counts as a success unless a mistake is logged. The script does not record which mistake was counted under which kind, so I classified the later mistakes myself:

| Later mistake | Counted as |
|---|---|
| 18 votes changed a yearly project plan; it was 21 | math (narrow and broad) |
| The Franklin Avenue lots held about 120 parking spaces; at least 128 | math (narrow and broad) |
| The three Roche deals collected $14,185,722; $14,054,657 | math (narrow and broad) |
| Neighbors were paid four times what the Township got, without comparing land values | math (broad only) |
| The top 20 stay in the top 30 at least 98% of the time; 87% | math (broad only) |
| The Zoning Board has no say over fences | not found (broad only) |

One more later miscount, "Nutley had eight complaints at the State records council" (it was nine), was logged in the same round that raised the "not found" count from 8 to 9, so it may already be counted. I left it out of both counts. Misreadings, law readings and the duplicate finding are not counted in either.

| | Math weight | "Not found" weight | High on both | Top ten |
|---|---:|---:|---:|---|
| As published | 0.81 | 0.86 | 26 | unchanged |
| Later mistakes, narrow (math 17) | 0.77 | 0.86 | 18 | same ten, same order |
| Later mistakes, broad (math 19, not found 10) | 0.74 | 0.85 | 18 | same ten, same order |

The eight that drop out of "High" on both are 5, II, ZZ, EEEE, DDDDD, GGGGG, YYYYYY and EEEEEEEEE. All eight rest on printed words plus math. EEEE, rank 3, stays third, but its priority falls from 81 to 77 (narrow) or 74 (broad).

**3. The measured weights are uncertain.** A 95% interval around each measured weight is wide: math 0.711 to 0.885, "not found" 0.764 to 0.928, match 0.686 to 0.971, printed 0.982 to 1.000. Scoring every weight at the bottom of its interval leaves 10 findings "High" on both, but the same ten stay at the top.

**4. The backtest cannot flag most mistakes.** It scores each past mistake by the weight of its kind of evidence, not by the finding's own score. The 13 math mistakes each get 0.82, just above the median of 0.81, and 161 of 231 findings score at or below 0.82. So "1 of 25" mostly reflects that the math weight is near the middle, not a test of the findings themselves.

A closer test is to look at findings that were later corrected, as they were scored just before the correction:

| Finding | What changed | Rank then | Chance it holds then | Priority percentile then |
|---|---|---:|---:|---:|
| 10 | Overtime growth 71% corrected to 76% | 49 of 127 | 84% | 0.64 |
| SSS | A newsletter says the cart ordinance was rescinded | 89 of 127 | 65% | 0.31 |
| TTT | A newsletter says the rates were tabled | 21 of 127 | 73% | 0.85 |
| TT | The 200 Metro shortfall "now looks wrong" | 45 of 139 | 58% | 0.68 |
| AAAAAA | Recordings fill in six of the 11 nights | 21 of 152 | 79% | 0.91 |
| NNNNNN | Missing minutes 53 corrected to 55 | 16 of 163 | 77% | 0.91 |
| EEEEE | Closed-session minutes are given to people who ask | 88 of 167 | 57% | 0.49 |

Three of the seven (TTT, AAAAAA, NNNNNN) were in the top 21 at the time, and four had a priority in the top third or better. Seven cases are too few to measure the model, but they agree with the published warning: a high rank does not mean a finding is safe from correction.

**5. The ranking is driven mostly by judgment, not by the measured evidence.** Splitting the spread of the priority scores, the evidence part ("chance it holds") accounts for 7.4%, "how much it matters" for 51.5%, and "ordinary explanation" for 41.0%. Ranking by the two judged inputs alone correlates 0.935 with the published ranking (Spearman). Ranking by evidence alone correlates 0.235.

**6. The top ten survives every change tried.** It stays the same ten under: no hand-grade cap, no records-on-file multiplier, weakest evidence instead of the product, average weight instead of the product, later mistakes counted, and weights at the bottom of their intervals. The hand-grade cap lowers 18 scores and holds "High" on both at 26 instead of 28. Removing the records-on-file multiplier keeps 18 of the 25 findings that make up the tied top 20.

**7. Ties are common, so exact positions below the top are soft.** 221 of 231 findings share their rounded priority with at least one other, and there are only 44 distinct scores. If ties were broken by the order of the index instead of by label, 145 findings would change position. The top ten stays the same set.

### Does the model still hold?

Yes for what it is used for: pointing to where to look first. The top ten is stable under every check. No for the grade counts: "26 of 231 High on both" depends on the math weight staying at or above 0.80, and counting the later mistakes puts it at 0.77 or 0.74, with 18 "High" on both. No alternative scoring tried here did better at spotting mistakes, and there are too few corrected findings to fit or test a predictive model.

### Recommended next steps

1. Record, for each mistake in HOW_RELIABLE_IS_THIS.md, which kind of evidence failed, and update the counts. Then the weights stop drifting up as findings are added.
2. Report "High" with its margin, for example "26, or 18 if the later mistakes are counted", instead of one number.
3. Show "chance it holds" beside the priority, so readers don't read a high rank as strong evidence.
4. Keep a dated copy of the index each round, so later corrections can be checked against the rank a finding had before it was corrected.

## Improvements built in (December 28, 2026)

*Added on the local branch `boc-model-research-continued`. The section above records the checks made before these changes.*

### 1. The error counts now come from tagged mistakes

Each of the 51 mistakes in [HOW_RELIABLE_IS_THIS.md](HOW_RELIABLE_IS_THIS.md) is now tagged with the kind of evidence that failed, in [`data/mistake_evidence.csv`](data/mistake_evidence.csv), with a short reason for each tag. `build_research.py` counts the tags instead of using hand-set numbers, and fails if the tag file does not list exactly the mistakes in the log, in the same order. A new mistake therefore cannot be left out of the weights without the build saying so.

The earlier counts (printed 0, math 14, "not found" 9, match 2) were set by hand and stopped changing after the mistake log reached 44 entries. Which mistakes they counted was never recorded, so the tags are my reading of each mistake, not a copy of the old assignment.

| Tag | Mistakes |
|---|---:|
| Math: a wrong sum, count or comparison | 21 |
| "Not found": a search missed a record that exists | 8 |
| Match: a name, date, number or title matched wrongly | 6 |
| Law reading | 1 |
| Unclear: could fit more than one kind, or is an interpretation error rather than a misread page | 13 |
| Not an evidence error: a duplicate label, and a mistyped search that gave the same answer once fixed | 2 |

Unclear mistakes are not counted, as asked. No mistake was tagged as a misread page, so printed stays at 0.

| Weight | Before | Now |
|---|---:|---:|
| Printed words, votes and figures | 1.00 | 1.00 |
| My own sums and comparisons | 0.81 | 0.72 (21 of 75) |
| "Not found" | 0.86 | 0.88 (8 of 67) |
| Two names, dates or IDs match | 0.88 | 0.68 (6 of 19) |

### 2. The High count, with its margin

**14 of 231 findings now score "High" on both scales.** It was 26 before the counts were rebuilt. The twelve that dropped out are 1, 5, R, II, MM, ZZ, III, EEEE, DDDDD, GGGGG, YYYYYY and EEEEEEEEE. EEEE, still rank 3, is no longer "High" on the facts: its evidence score fell from 81% to 72%.

The margin:

| Variant | High on both |
|---|---:|
| Tagged counts, as now used | 14 |
| Old hand-set counts | 26 |
| All 13 unclear mistakes counted as math | 14 |
| All 13 unclear mistakes counted as "not found" | 10 |
| All 13 unclear mistakes counted as match | 14 |
| Each measured weight at the bottom of its 95% interval | 10 |
| Math weight raised to 0.80 | 22 |

So the count is 14, and between 10 and 26 depending on how the unclear mistakes and the uncertainty in the weights are treated.

### 3. Evidence score beside priority

In [`data/findings_index.csv`](data/findings_index.csv), `chance_it_holds` (the evidence score) already sat directly before `priority`, and still does. The top-ten table in [START_HERE.md](START_HERE.md) now has an "Evidence score" column, so a high rank is not read as firm evidence. For example, EEEE is rank 3 with an evidence score of 72%.

### 4. Dated snapshots

- [`snapshots/findings_index_2026-12-28_before-tagged-weights.csv`](snapshots/findings_index_2026-12-28_before-tagged-weights.csv): the index as committed before the counts were rebuilt.
- [`snapshots/findings_index_2026-12-28_tagged-weights.csv`](snapshots/findings_index_2026-12-28_tagged-weights.csv): the index after.

Later corrections can be compared with the rank and evidence score a finding had in these files.

### 5. Ties and a finding-level backtest

**Ties.** The index has a new column, `tied_ranks`, giving the range of places shared by findings with the same priority. 221 of 231 findings are tied with at least one other. The single `rank` still breaks ties by label, so quoted ranks do not move for that reason.

**Top ten.** It is unchanged: 8, JJJJ, EEEE, BBBBB, CCCCC, VVVVV, WWWW, XXX, NNNNN, PPPPPPP. Ranks 11 to 14 changed: 1, III, MM and R, which rest on a match, fell out of the top 20, and CCCCCCC, AAAAAA, DDDDDDD and NNNNNN moved up.

**Steadiness fell.** The top 14 now stay in the top 30 at least 65% of the time (was 93%), and the top 20 at least 11% (was 65%). The lower match weight makes findings that rest on a match move more when the weights are varied.

**Finding-level backtest.** The old backtest scored each mistake by its evidence type. The new one scores the finding itself, as it stood just before it was corrected, for the seven findings whose text was later corrected (10, SSS, TTT, TT, AAAAAA, NNNNNN, EEEEE). A finding counts as flagged if its evidence score was below the median of its index at that time.

| | Flagged | AUC |
|---|---:|---:|
| As scored at the time | 4 of 7 | 0.679 |
| Rescored with the tagged weights | 3 of 7 | 0.552 |

AUC is the chance that a corrected finding has a lower evidence score than a random other finding; 0.5 is no better than chance. With seven cases this is weak evidence, and it does not show that the tagged weights find mistakes better. The evidence score is still not a reliable warning that a finding will be corrected.

All figures in this section come from `build_research.py` and [`model_check.py`](model_check.py); the check output is in [`model_check_results.csv`](model_check_results.csv).


## Checking the top findings against public sources (December 28, 2026)

This round leaves the scoring model as rebuilt in the section above and rechecks the substance of the highest-ranked findings against the public sources themselves. Nothing here changes a rank, a weight or the High count: 14 of 231 are High on both, within the range 10 to 26 given above. No finding below was found to be wrong. Files were downloaded again on December 28, 2026 and compared by SHA-256 with the copies stored in the database.

### EEEE (rank 3, evidence score 72%): the debt "drop"

This is the weakest evidence score in the top ten, so it was rechecked first.

- The posted [2024 Annual Debt Statement](https://www.nutleynj.org/media/Budget%20and%20Financial%20Documents/Annual%20Debt%20Statements/2024%20Annual%20Debt%20Statement.pdf) is byte-identical to the stored copy (SHA-256 `bb3d41e3…`). It still reads "FILED 1/27/2025" and "Date Prepared: 1/13/2025", with net debt $25,432,159.52.
- The posted [2024 Audit](https://www.nutleynj.org/media/Budget%20and%20Financial%20Documents/Audits/2024%20Audit.pdf) is byte-identical to the stored copy (`e6a35148…`), and the [2026 budget presentation](https://www.nutleynj.org/media/Budget%20and%20Financial%20Documents/Budget/2026%20Adopted%20Municipal%20Budget%20Presentation%20with%20Certified%20Tax%20Rate.pdf) is too (`66560107…`).
- The posted [2025 Annual Debt Statement](https://www.nutleynj.org/media/Budget%20and%20Financial%20Documents/Annual%20Debt%20Statements/2025%20Annual%20Debt%20Statement.pdf) gives net debt $21,787,325.36, and the posted [2025 Audit](https://www.nutleynj.org/media/Budget%20and%20Financial%20Documents/Audits/2025-audit.pdf) gives $21,603,288 and again says its debt figures are "in agreement with the Annual Debt Statement filed by the Chief Financial Officer". Both match the stored copies.
- The [budget and financial documents page](https://www.nutleynj.org/budget-and-financial-documents) lists one 2024 Annual Debt Statement. No amended 2024 statement is posted.

Result: the finding holds as written. Whether a corrected 2024 statement was filed with the State but not posted is still open, and only a request to the State or the Township can settle it.

### JJJJ (rank 2): late water notices

- EPA's facility report for system NJ0716001, read on December 28, 2026 ([data service](https://echodata.epa.gov/echo/dfr_rest_services.get_dfr?output=JSON&p_id=NJ0716001)), still lists drinking water as "Enforcement Priority", with 12 of 12 quarters in serious violation. The drinking-water data in that report were extracted on October 7, 2026, and the three-year window still ends June 30, 2026.
- The same report still shows violation 5055, a public-notice violation starting January 1, 2026, as "Unaddressed", with a State notice of violation on January 26, 2026. Violation 5054, the corrosion-treatment violation for January–June 2025, still shows the State asking for public notice on November 28, 2025, and no "public notification received" entry.
- EPA's [system search download](https://echo.epa.gov/files/echodownloads/SDWA_system_search_download.zip) (file dated October 23, 2026) lists 161 active New Jersey community water systems serving at least 10,000 people. Nutley's three-year quarterly history is "SSSSSSSSSSSSU". It is the only one of the 161 with "S" in all 12 quarters, and 9 of the 161 are an enforcement priority now. This matches the finding's count.
- The Township's [water and sewer page](https://www.nutleynj.org/departments/watersewer) still lists five notices: monitoring requirements not met for January–December 2025 (dated June 30, 2026), monitoring requirements not met for January–June 2024, the corrosion-treatment notice for January–June 2023, the Level 1 assessment notice, and a 2022 monitoring notice. No notice for the 2025 corrosion-treatment violation is listed.
- The posted [2023 corrosion-treatment notice](https://www.nutleynj.org/media/WaterDept/Public%20Notification/NJ0716001%20-%20PN%20-%20Failure%20to%20Meet%20Established%20WQP%20Jan-June%202023.pdf) is dated September 20, 2024, and says the problem "is currently resolved and has not occurred in subsequent monitoring periods". The posted [Level 1 assessment notice](https://www.nutleynj.org/media/WaterDept/Public%20Notification/Failure%20to%20Perform%20Level%201%20Assessment%209-5-2024.pdf) is dated September 5, 2024.
- The posted [June 30, 2026 notice](https://www.nutleynj.org/media/WaterDept/Public%20Notification/public-notice---monitoring-requirements-2025---6-30-26.pdf) covers missed monitoring only: the sampling point for corrosion-treatment checks, and one iron and manganese sample. It does not mention the 2025 treatment violation.
- The posted [2025 water quality report](https://www.nutleynj.org/media/WaterDept/Water%20Quality%20Reports/2025-water-quality-report.pdf) still says "our drinking water is safe and meets all federal and state requirements", and its notice text covers the missed monitoring.

Result: the finding holds. One small date difference: EPA records the coliform notice as received on September 6, 2024, while the notice itself is dated September 5, 2024. The finding uses September 5, the date on the notice.

### Finding 8 (rank 1): the emergency vehicle purchase

The December 19, 2023 minutes (p.44) were read again. After the emergency purchase from Koch 33 Ford for $156,579, Commissioner Petracco said: "I believe they're still part of the state bid that we used." A search of every stored page for "Koch" together with "state contract" or "state bid" finds only that page. No record found names Koch 33 Ford as a State-contract vendor. The State contract site returned a CAPTCHA page, so it could not be checked. This stays open.

### BBBBB (ranks 4–8): distress aid answers

All six applications were downloaded again from the State's transitional aid pages and read, as images where the file is a scan.

| Application | Pay answer | Hotel answer |
|---|---|---|
| [2016](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2016_data/2016_tran_aid/nutley_2016_application.pdf), p.6 and p.8 | "Mayor.... $2700.00 annually", "Commissioners.... $2250.00 annually" | "N/A" |
| [2017](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2018_data/2018_tran_aid/nutley_2017_application.pdf), p.6 and p.8 | "Mayor....$2,700, annually", "Commissioners (4)....$2,250.00, annually" | "N/A" |
| [2018](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2019_data/2019_tran_aid/Nutley_CY2018_TA_Application.pdf) | pay only, $2,700 and $2,250 | "N/A" |
| [2019](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2020_data/2020_tran_aid/Nutley_CY2019_TA_Application.pdf) | pay only, $2,700 and $2,250 | "N/A" |
| [2020](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2021_data/2021_tranaid/CY2020_Nutley_TA_Application.pdf), p.7 and p.8 | "Each Commissioner receives $2,250.00, annually", "The Mayor receives an additional $450.00, annually" | "N/A" |
| [2021](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2022_data/2022_tran_aid/CY2021_Nutley_TA_Application.pdf), p.8 and p.9 | same wording as 2020 | "N/A" |

None of the six pay answers mentions health benefits. Result: the finding holds.

### CCCCC (ranks 4–8): the medical school, told two ways

- To the State, the [2019 application](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2020_data/2020_tran_aid/Nutley_CY2019_TA_Application.pdf) says "All understood this use would create a permanent need for aid" and gives a permanent tax loss of $2.3 million, and says the medical school lease "generates $600k annually".
- The [2020 application](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2021_data/2021_tranaid/CY2020_Nutley_TA_Application.pdf), p.9, says tax revenue fell "from $3.1 million in 2013 to approximately $580,000 under the PILOT agreement" and that the Township "could not and cannot afford the permanent revenue loss arising from this use".
- The [2021 application](https://www.nj.gov/dca/divisions/dlgs/resources/muni_st_docs/2022_data/2022_tran_aid/CY2021_Nutley_TA_Application.pdf), p.5, says "The permanent revenue loss related to the medical school alone is over $3.0 million ($3.6 less Pilot revenues of $490,000)".
- At home, the minutes still say the deal "results in this medical school" being paid "the equivalent of full taxation on the site" (October 16, 2018, p.22), that the agreement "had to pay 100 percent of the municipal and school tax" (November 7, 2018, p.135), and "we negotiated them at 100% coverage for our local tax" (May 5, 2020, p.13).

Result: the finding holds.

### PPPPPPP (ranks 9–10): over the approved supply

- The State's [supply sheet for Nutley](https://www.nj.gov/cgi-bin/dep/watersupply/pwsdetail.pl?id=0716001) still says "Last Updated: 07/24/2024". It shows deficits of -0.302 MGD, -9.352 MGM and -116.833 MGY, peaks of 3.902 MGD and 120.952 MGM in 08/2022 and 1,211.833 MGY in 2021, and the comment "Bulk purchases from NJDWSC 3.0 mgd; includes 120% overdraft provision. Contract with Kearny expired and it will be not renewed."
- The November 1, 2022 minutes, p.54, still read: resident, "I remember a while ago, you saying that Nutley was maxed out on water"; Mayor Scarpelli, "We are not at our maximum water capacity at the present time."

Result: the finding holds. The State has not posted a newer sheet, so whether a later review changed the figures is still open.

### Two open items in the research brief

A separate branch, `cursor/further-research-searle-tucci-180c` (commit fb2bba0, not merged here), reported progress on two open items in `RESEARCH_BRIEF.md`. Its quotes were checked against the stored pages:

- Petracco said he did business with Searle on March 3, 2015 (p.8, "I abstain. I do some business with Searle Insurance."), November 23, 2015 (p.77, "I will abstain. I do some business with Searle.") and December 5, 2017 (p.20, "I have to abstain, only because I do business with Bobby Searle."). The vote table records his abstentions on Searle or World Insurance measures ending on December 5, 2017. On October 7, 2025 the minutes record the extension with "Walter Searle Agency LLC/World Insurance Associates" (p.42). What the business was, and when it ended, is still not stated in any record found.
- Commissioner Tucci said "I have a brother who is part of an investment group who actually purchased that property" (September 16, 2025, p.49). Minutes name a brother Gerard on May 20, 2008 (p.17), February 7, 2012 (p.10), May 15, 2012 (p.68) and May 17, 2016 (p.62), and name the other brother as Tom or Tommy. The Planning Board attachment lists Gerard Tucci as an owner of 777 Nutley LLC (August 27, 2025, p.2). No record found says in one place that the brother is Gerard Tucci, and the commissioner also has a son named Gerard. This narrows the item but does not settle it.

### Still open

- Whether Koch 33 Ford sold under a State contract (finding 8).
- Whether a corrected 2024 debt statement was filed (EEEE).
- The supply contracts behind the State's sheet (PPPPPPP).
- The four brief items that need a records request, a download or a browser: ownership statements and pay-to-play certifications, State business exports, the Mayor's appointment letters, and Zoning Board disclosures for 2021 to 2025.

### WWWW (ranks 4–8): the State checklist

The State's [Best Practices results file](https://www.nj.gov/dca/dlgs/programs/best_practices_docs/2025/CY2011-SFY2012%20through%20CY2025-SFY2026%20Best%20Practices%20Results.xlsx), marked "As of January 20, 2026", was downloaded on December 28, 2026.

- Nutley's answers on whether earlier audit findings were repeated match the finding: Yes for 2016 Q10, 2017 Q9, 2018 Q10, 2019 Q18, 2021 Q24 and 2022 Q30, and N/A for 2025 Q20.
- The health-coverage answers also match: No in 2014 (Q35), 2015 (Q35) and 2016 (Q22), then Yes in 2017 (Q17) and 2018 (Q52).
- Scores: 2016 is 23 and 2017 is 21, as the finding says. Of 565 towns with a 2017 score, 188 scored 21, as the finding says.
- **Correction.** The finding gave Nutley's 2018 score as 53. The State file gives **48**, from 38 Yes and 10 N/A answers. The minimum stays 46. With the audit answer corrected the score would be 47, and with both answers corrected it would be 46, which still meets the minimum. The 2018 row in [STATE_CHECKLIST_LEAD_AND_HOUSING.md](STATE_CHECKLIST_LEAD_AND_HOUSING.md) and the two 2018 rows in [`data/state_checklist_answers.csv`](data/state_checklist_answers.csv) are corrected. The finding's main point, that the 2017 score met the minimum exactly, is unchanged.
- The posted audits repeat the finding's account of carried-over recommendations: the 2015 audit says recommendations 1a, 2a, 3a and 5a from 2014 "are included in the current year recommendations"; the 2016 audit says 1a, 2a and 3a; the 2017 audit says 1a, 2a and 3a; the 2018 and 2019 audits each say one recommendation and "the unresolved portion" of another. The 2024 audit lists two recommendations.
- On November 8, 2017 (minutes p.10) Evans said "we have exceeded the minimum requirement". The [2017 State notice](https://nj.gov/dca/divisions/dlgs/lfns/17/2017-14.pdf) says municipalities "must receive positive credit" on "a minimum of 21 questions in order to avoid withholding of aid." So the finding is right that Nutley's 21 met the minimum exactly. The results workbook's introduction lists 20 for 2017, which does not match that notice.

### VVVVV, XXX and NNNNN (ranks 4–10)

- **VVVVV.** The January 7, 2025 minutes, p.26, thank "Commission Tucci and Commissioner Evans, who served on that ad-hoc committee" and say the later subcommittee's work "culminated into this event tonight". On June 8, 2023 (pp.36–37) Tucci said the Mayor "appointed Commissioner Evans and myself to serve on it with a group from the Board of Ed" and "We spoke about additional sites for pre-K". The finding holds.
- **XXX.** The January 21, 2025 bill list, p.1, has order 25-00211, "777NUTLEY,LLC", $2,500,000. The vote table records Tucci as "AYE" on BILLS that night. The adopted ORD 3574 says it takes effect "twenty (20) days after the first publication thereof after final adoption", and the ordinance table gives its final publication as January 16, 2025. The finding holds.
- **NNNNN.** The State's [September 2016 pension board minutes](https://nj.gov/treasury/pensions/documents/board-agendas/pers/pers0916.pdf) list "Thomas Evans; Alan Genitempo, attorney" among those present, and record "Evans, Thomas - Nutley Twp. - Eligibility for enrollment in PERS" as "Denied". The [October 2018 decision letter](https://nj.gov/www.nj.gov/treasury/pensions/documents/board-agendas/fads/fad-evans-pers-0918.pdf) says "Mr. Genitempo inquired regarding your eligibility" and that Evans "failed to exercise due diligence in correcting any alleged mistake". The finding holds. Whom the attorney represented is still not stated.

### AAAAAA and NNNNNN (ranks 12–14): minutes not posted

The Township's public meeting list ([meetings page](https://www.nutleynj.org/meetings/20/), read through its list service on December 28, 2026) was checked for a minutes file on each of the eleven nights in AAAAAA: April 16, August 20, September 3 and November 7, 2024; March 18, August 19 and September 2, 2025; and March 3, August 4, September 1 and November 5, 2026. None of the eleven has a minutes file posted now. The same list still shows minutes for the nights around them, such as October 1, 2024, April 15, 2025 and October 20, 2026. Both findings still hold.

### CCCCCCC and DDDDDDD (ranks 11 and 12–14): the settlement and the agreements

- **CCCCCCC.** The minutes still say, on June 19, 2018 (p.100), "it's going to have to be formally approved by the board, which means that it should be in public"; on December 18, 2018 (p.58), "There's no formal agreement"; and on February 5, 2019 (p.29), "we've now reached a settlement, and that settlement agreement has been signed." The vote and agenda tables have no measure naming Mecca or this settlement between June 2018 and December 2019. The settlement resolutions in that span are the COAH settlement (RES 238-18), a tax appeal settlement (RES 69-19) and a Teamsters contract (RES 324-19). The finding holds. A closed-session authorization would not appear in these tables.
- **DDDDDDD.** The minutes still say the documents "will not be available for public view at this time until they are executed" (August 2, 2016, p.33), and when a resident asked on August 16, 2016 whether they were online, Mayor Scarpelli said "No, they're not" (p.25). No signed copy is among the stored documents. The finding holds.

### RRR (ranks 15–16): the rescue-money ordinances

- The [public notices page](https://www.nutleynj.org/publicnotices), read on December 28, 2026, lists 2026 ordinance introduction notices from ORD 3605 through ORD 3635 and adoption notices from ORD 3602 through ORD 3633. It lists none for ORD 3630 or ORD 3631, while it does list introduction and adoption notices for ORD 3629, ORD 3632 and ORD 3633.
- The posted [November 23, 2026 special meeting notice](https://www.nutleynj.org/media/Public%20Notices/2026/Sunshine%20Notices/2026%20BOC%20Special%20Meeting%20Ordinance%20Amendment%20ARPA.pdf) and [December 3, 2026 special meeting notice](https://www.nutleynj.org/media/Public%20Notices/2026/Sunshine%20Notices/2026%20BOC%20Special%20Meeting%20Ordinance%20Amendment%20ARPA%20Public%20Hearing.pdf) both say the meeting is about "Ordinance No. 3534 (ARPA Grant Ordinance) and Ordinance No. 3625 (Fully Funded Ordinance)", at 9:30 A.M. via Zoom. ORD 3534 is the 2023 handicapped-parking ordinance. The ordinance adopted as ORD 3630 is titled as amending ordinance #3554, the ARPA ordinance adopted July 2, 2024. ORD 3631 amends #3625.
- The meeting list shows no minutes for either special meeting. It does link a YouTube recording for each ([November 23](https://youtu.be/mBzk5Uzn2a4), [December 3](https://youtu.be/bTHXIWxmLnw)). Those recordings were not reviewed in this round, so the votes remain as the newsletter reported them.

Result: the finding holds. The notices may still have run in a newspaper.

### FFFFFFFFF (ranks 15–16): yearly profit reports

A new search of every stored page for "excess profit", "allowable profit" and "excess net profit" finds those phrases only in the stored text of State laws. "Annual audit report" in Township records refers to the Township's own audit, such as RES 236-24 and RES 200-25 on corrective action plans. No posted record found mentions a profit report from a tax-deal owner. The finding holds, with the same limit: the reports may be at Town Hall without being posted.

## Merging the six research tracks (December 29, 2026)

The model branch and the five research tracks (fund flows, procurement, payroll, redevelopment, transparency) were merged into one branch, and every finding was rescored with the tagged-mistake weights.

- **Findings:** 231 before the merge, 283 after. The tracks' own index rows were kept as written: OOOOOOOOO, PPPPPPPPP and QQQQQQQQQ (procurement), PY0a to PY0d (payroll), RDA to RDE (redevelopment) and TR1 to TR10 (transparency). Thirty findings that the tracks had kept out of the index were added: FF1 to FF20 from [tracks/fund_flows_findings.csv](tracks/fund_flows_findings.csv), PR1 to PR4 from [tracks/procurement.md](tracks/procurement.md), and PY1 to PY4, PY6 and PY7 from [tracks/payroll.md](tracks/payroll.md). PY5 is a note that the police and fire contracts were found, not a question, so it has no row.
- **Records on file for the added "not found" rows:** 0.9, the value the tracks used for their own rows, except FF16, which rests on 2026 votes and uses the measured 0.51.
- **Weights:** the error counts still come from the tagged mistakes, but more findings now use each kind of evidence, so the measured weights rose: sums and comparisons 0.76 (21 of 90), "not found" 0.91 (8 of 91), matches 0.74 (6 of 24).
- **"High" on both scales:** sixteen of 283, up from fourteen of 231. The two new ones are RRR and FF1. The top ten did not change.
- **Steadiness:** the top 14 stayed in the top 30 at least 57% of the time, and the whole top 20 at least 2%. More findings crowd the top 30, so the order below the top ten is less steady than before.
- **Labels:** every label is unique. The build now accepts three label shapes: letters only (for example QQQQQQQQQ), two letters and a number with an optional lower-case letter (FF1, PR1, PY0a, TR10), and numbers.

## Merging the related-entities, ownership and connection-map branches (December 29, 2026)

Three more branches were merged into `boc-research-combined`: `research-related-entities` (RE1 to RE7), `research-ownership` (OW1 to OW4) and `research-connections` (the connection map and [CONNECTIONS.md](CONNECTIONS.md)).

- **Findings:** 283 before, 294 after. Each branch's index rows were kept as written, and every finding was rescored together.
- **Weights:** more findings now use each kind of evidence, so the measured weights are sums and comparisons 0.77 (21 of 91), "not found" 0.91 (8 of 95) and matches 0.78 (6 of 28).
- **"High" on both scales:** still sixteen of 294. The top ten did not change: 8, JJJJ, EEEE, BBBBB, CCCCC, VVVVV, WWWW, XXX, NNNNN, PPPPPPP.
- **Where the new findings rank:** RE2 68, RE1 97, OW3 131, OW2 141, RE3 186, OW1 200, RE6 221, RE4 240, RE5 241, OW4 269, RE7 290.
- **Steadiness:** the top 14 stayed in the top 30 at least 57% of the time, and the whole top 20 at least 15% of the time (it was 2%).
- **Connection map:** rebuilt with `build_network.py`, which now reads the RE and OW findings. It has 3,624 nodes and 8,818 edges (was 3,613 and 8,781).
- **All areas of concern:** every "rank N of 283" label in [ALL_AREAS_OF_CONCERN.md](ALL_AREAS_OF_CONCERN.md) now shows the current rank of 294, and the eleven new findings and their 13 draft records requests were added there. None of the drafts has been sent.

## Leads round 2 (December 29, 2026)

After the merge I followed the leads in [CONNECTIONS.md](CONNECTIONS.md): county party gifts under Ordinance 3403, gift dates, the Rent Leveling Board, county party payments and the library's deposits ([tracks/leads_round2.md](tracks/leads_round2.md)).

- **Findings:** 294 before, 300 after. The six new ones are CN1 to CN6.
- **Weights:** more findings now use each kind of evidence, so the measured weights are sums and comparisons 0.77 (21 of 91), "not found" 0.91 (8 of 95) and matches 0.80 (6 of 31). The match weight was 0.78.
- **"High" on both scales:** twenty of 300, up from sixteen of 294. None of the new findings is in that group. Four older findings that rest on a match, 1, R, MM and III, rose to "High" on the facts because the match weight rose. The top ten did not change: 8, JJJJ, EEEE, BBBBB, CCCCC, VVVVV, WWWW, XXX, NNNNN, PPPPPPP.
- **Where the new findings rank:** CN1 130, CN2 131, CN3 132 (tied 126 to 135), CN4 253, CN5 254 (tied 249 to 272), CN6 290 (tied 290 to 300).
- **Steadiness:** the top 14 stayed in the top 30 at least 57% of the time, and the whole top 20 at least 27% of the time (it was 15%).
- **Connection map:** rebuilt with `build_network.py`. It has 3,630 nodes and 8,845 edges (was 3,624 and 8,818).
- **All areas of concern:** every rank label in [ALL_AREAS_OF_CONCERN.md](ALL_AREAS_OF_CONCERN.md) now shows the current rank of 300, and the six new findings and their six draft records requests were added there. None of the drafts has been sent.
