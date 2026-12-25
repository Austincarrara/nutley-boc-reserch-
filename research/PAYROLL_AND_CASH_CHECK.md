# Payroll, cash and approval checks

Researched December 25, 2026, as part of the twenty-seventh review. I rebuilt payroll one pay date at a time, then tested eight years of audited spending against what the Board approved. Nothing here proves a rule was broken.

## Answer

- **I had the overtime figure wrong.** It rose 76% from 2019 to 2025, not 71%.
- **The money adds up.** What auditors say was paid out matches what the Board approved to within 1.5% in every year from 2018 to 2025.
- **The approvals are less tidy than the money.** Totals left out payrolls, one list was approved by telephone, and one police settlement had a term nobody mentioned aloud.

| | Finding | Amount | How strong |
|---|---|---:|---|
| PPPPP | Two late-2026 bill lists print a grand total that leaves out a payroll, and two more payrolls appear on no list on file | $2,236,549.71 left out | Strong; probably clerical |
| QQQQQ | A 2021 bill list is marked approved by telephone, 11 days before the public vote | $3,727,497.62 | Strong on the words; the call isn't explained |
| RRRRR | A contractor dropped a third of its bill after the Township challenged it. The resolution doesn't say what was wrong | $82,746.61 of $242,231.72 | Strong; the Township caught it |
| SSSSS | An architect's contract was extended six months after it had ended, and a second was replaced rather than changed | $38,000 and $27,700 | Medium |
| TTTTT | The 2017 police settlement dropped the Township's claim that officers were overpaid. Nobody said so at the public vote | $86,385 | Strong on the words; the claim was never proven |

## Correction: overtime

**What went wrong.** The Board often approves two payrolls in one night. The database table I used keeps only the first. I rebuilt the figures from 511 payroll amounts, each traced to a page.

| Year | Regular pay | Overtime | Share |
|---|---:|---:|---:|
| 2018 | $20,537,790.83 | $1,006,342.25 | 4.9% |
| 2019 | $21,136,481.50 | $1,060,610.88 | 5.0% |
| 2020 | $21,217,419.23 | $1,056,172.68 | 5.0% |
| 2021 | $21,890,695.63 | $1,429,777.17 | 6.5% |
| 2022 | $22,993,990.59 | $1,323,699.86 | 5.8% |
| 2023 (one payroll missing) | $22,950,146.53 | $1,476,151.30 | 6.4% |
| 2024 | $25,074,584.83 | $1,557,185.15 | 6.2% |
| **2025** | **$26,605,412.76** | **$1,865,598.83** | **7.0%** |

From 2019 to 2025 overtime rose 76% and regular pay 26%. These figures leave out back pay, stipends, and the separate COVID and storm overtime of 2020 and 2021.

**Where it grew**

| Department | 2019 | 2025 | Change |
|---|---:|---:|---:|
| Public Safety | $483,604 | $856,947 | +77% |
| Water and sewer | $296,984 | $435,937 | +47% |
| Public Works | $139,633 | $265,243 | +90% |
| Parks | $133,540 | $214,504 | +61% |

The 2025 column leaves out one payroll with $57,935.26 of overtime, because the minutes give only its total. Every department grew, so this isn't one commissioner's issue. Raises explain part of it. The records don't give reasons for the overtime.

## Checked, and it looks normal: eight years of cash

This was my broadest test for hidden spending. Audits show how much cash left the Township's accounts. I compared that with every bill list and payroll the Board approved.

| Year | Paid out, per audit* | Difference | Share |
|---|---:|---:|---:|
| 2018 | $141,490,690.03 | −$1,362,543.65 | −1.0% |
| 2019 | $134,570,527.77 | −$2,043,867.25 | −1.5% |
| 2020 | $139,773,045.34 | −$891,878.23 | −0.6% |
| 2021 | $150,579,783.17 | −$1,097,165.02 | −0.7% |
| 2022 | $151,822,843.76 | −$138,417.15 | −0.1% |
| 2023 | $154,100,298.17 | $180,756.07 | 0.1% |
| 2024 | $157,344,423.40 | $282,678.08 | 0.2% |
| 2025 | $175,440,753.12 | −$1,675,526.04 | −1.0% |

- A **positive** difference would be money that left without an approval on file. The largest is 0.2%.
- The negative ones are probably mostly employees' share of health premiums, which appears in both payroll and bills.
- *I left out transfers between the Township's own accounts. All 362 audit lines I counted, with pages, are in [`cash_paid_lines.csv`](data/cash_paid_lines.csv).
- The 2023 line rests partly on my estimate for a missing bill list and payroll.
- **What this can't show:** a small wrong payment, or a payment that was approved but described badly.

## PPPPP. Totals that leave out a payroll

| Bill list | Bills | Payrolls listed | Printed grand total | Left out |
|---|---:|---|---:|---:|
| Nov 5, 2026 (pp.6–7) | $9,943,344.21 | Oct 9 and Oct 23 | $11,036,215.08 | $1,108,780.18 |
| Dec 1, 2026 (pp.11–12) | $9,316,445.63 | Nov 6 and Nov 20 | $10,407,218.74 | $1,127,769.53 |

Earlier lists with two payrolls added both. The payrolls of August 28 and September 11, 2026, about $1.1 million each, appear on no list on file.

**Facts against.** All four payrolls are printed on the November and December lists, so the Board could see them. The two missing ones were probably on the September 15 list, which isn't posted.

**A related correction.** On October 20, 2026 the Board voted again on the September 1 list because "we need to make a correction" (minutes p.6). Nobody said what changed. The total read aloud, $14,771,063.90, matches the file posted now, so that file may be the corrected one.

## QQQQQ. Approved by telephone

- The November 30, 2021 list has a section marked "(Approved on 11/19/2021 - Telephone Call)". It covers $2,830,058.62 in bills and an $897,439.00 payroll (pp.10–11).
- No meeting is on file between November 4 and November 30.
- On November 30 all five members voted for it in public. The Clerk said only "First one is for November 19th" (minutes p.17). Nobody mentioned a telephone call.
- It happened again on a small matter. The August 19, 2025 agenda lists a concert item as "memorialization of phone vote taken on August 15, 2025" (p.1).

**Why it matters.** State law lets a board meet by telephone, but the public must get notice and a chance to follow it (N.J.S.A. 10:4-8 and 10:4-9). In September 2018 the Board held two telephone meetings and has transcripts of both.

**Facts against.** The school payment was $2,588,109.00 of the total, and payroll most of the rest. Both had fixed dates. The public vote may have cured any problem. I can't tell whether the money went out before November 30.

## RRRRR. The rescue squad building bill

- On December 2, 2025 the Board hired Murray Contracting for $242,231.72 through a purchasing co-op, to alter the inside of 119 Chestnut Street (RES 343-25).
- On July 8, 2026 the Township disputed $82,746.61 of the bill. Murray "agreed to credit the disputed amount".
- On November 5, 2026 the Board was asked to settle at $159,485.11, which is 34% less (RES 322-26, p.35).

**In fairness, this is the Township doing its job.** The open question is how a price could be a third too high. The resolution doesn't say whether work was dropped, not done, or billed wrongly. I found no payment to Murray and no recorded vote on the settlement.

## SSSSS. The architect

- RES 323-24 hired Dassa-Haines for $38,000 for 12 months from November 7, 2024. The Board extended it on May 19, 2026, "through November 6, 2026" (RES 131-26). By then it had been over for six months.
- The firm's fire station job began at $10,900, and a $16,800 change was approved on May 5, 2026. Two weeks later the Board cancelled the first contract and awarded a new one for $27,700, exactly the two added together (RES 122-26 and 123-26).

**Facts against.** The amounts are small. Replacing the contract may have fixed a paperwork problem, since the change was more than 20% of the first price. This firm also worked on 777 Bloomfield Avenue.

**A smaller mismatch.** An October 6, 2026 agenda capped a payroll consultant at $4,500. The resolution allows $6,000 (RES 273-26, p.18).

## TTTTT. The police settlement

- In March 2017 the Board approved RES 69-17, settling two complaints the police unions had filed with the State labor board. It gave raises of 3% a year for 2017 to 2020 and confirmed that newer officers get no longevity pay.
- The same agreement says the Township had claimed officers "were overpaid for work completed for 'outside employment,' totaling $86,385.00", and that it "will not seek reimbursement" (pp.1–2).
- Before the vote Petracco said "I'm not going to read it verbatim" and described the raises and the longevity change (minutes p.6). I found no mention of the $86,385 in the minutes.
- Evans did say part of the raise "goes to settle litigation" (p.10). Commissioner Rogers abstained on a lawyer's advice.

**The audit adds a clue.** Outside jobs are ones where a private company pays for an officer. The 2017 audit found these jobs weren't being billed and collected before officers were paid, as State guidance requires. The account ended 2017 short by $20,965.95 (pp.31, 156). The comment is gone from later audits, and the shortage was covered in 2018.

**Facts against.** Both sides denied doing anything wrong. The unions never agreed that officers were overpaid. Giving up a disputed claim is a normal part of a settlement, and the term is printed in the posted resolution.

## Records to request

These are in Letters 17 and 18 of the [action plan](ACTION_PLAN.md).

1. The payrolls of August 28 and September 11, 2026, and corrected totals for the November 5 and December 1 lists.
2. The September 1, 2026 list before and after its correction.
3. The notice, minutes or any record of the November 19, 2021 telephone call.
4. Murray Contracting's invoice, the July 8, 2026 dispute letter and the revised invoice.
5. How the $86,385 was worked out, and who bore the cost.
6. Overtime by department and reason from 2019 on.

## Limits

- "Not found" means not in the posted files. Most 2026 meetings have no minutes on file.
- A few payroll amounts were read by eye from poor scans. The table marks them.
- The legal readings are mine and need confirming.

Data: [`payroll_by_pay_date.csv`](data/payroll_by_pay_date.csv), [`overtime_by_year.csv`](data/overtime_by_year.csv), [`overtime_by_department.csv`](data/overtime_by_department.csv) and [`cash_paid_vs_approved.csv`](data/cash_paid_vs_approved.csv).
