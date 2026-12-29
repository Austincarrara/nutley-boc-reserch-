# Contracts, procurement and vendors

Procurement track, researched December 28, 2026, from the database restored from `seed/` and the Township's posted agendas, resolutions, minutes and bill lists. Tables: [vendor_spend_by_year.csv](../data/vendor_spend_by_year.csv) and [professional_orders_vs_awards.csv](../data/professional_orders_vs_awards.csv), both made by [procurement_tables.py](procurement_tables.py). "Not found" means not found in the posted records. It does not show that a record doesn't exist.

These are documented anomalies and open questions about public records, not accusations. Each one lists an ordinary explanation and the record that would settle it.

## Executive summary

- **The money.** The 113 firms that sell to the Township were paid $107,091,516.53 on the bill lists from 2016 to 2026 (corrected payments, as in the main build). Ten firms took $57,606,794.58 of it, 54%. The largest seller is the joint insurance fund ($16,811,279), then the garbage hauler ($13,967,285).
- **Long no-bid professional contracts.** The Township engineer (Pennoni Associates) has been hired every year since at least 2011 under "non-fair and open" contracts, at the same $165,000 limit each year. The auditor (Nisivoccia) has held the audit since at least 2010. The law allows this when the contract is advertised after the award and the firm files its gift forms. It still means that for 16 or more years no other engineering or audit firm was asked for a price in any record I found.
- **Three new findings** (ranked below): two firms whose orders ran past every award I could find for them, and one vendor gift to the commissioner who then introduced that vendor's contract extension.
- **Round 2 (December 29, 2026)** adds four documented questions (PR1–PR4). The biggest: Pennoni's own ELEC filing reports a $150 gift to Mayor Scarpelli's fund 40 days before he introduced Pennoni's next no-bid contract, which recites that Pennoni had made no such gifts. ELEC's lists also show Turn Out Uniforms never filed a yearly statement from 2019 to 2025 (QQQQQQQQQ). Two of the three unnamed sellers turned out to be ordinary: a fire engine and the county's bulky-waste site.
- **Most other procurement questions were already in the report.** Emergency purchases (8, N, U, W), no-bid legal work (4, R, S), gifts from contractors (1, K, M), purchases not named in any vote (9, Z), change orders and loose limits (NN, QQ, RR, SS), and the heating contractor (QQQQQQQQ, RRRRRRRR) are covered elsewhere. I did not repeat them.

## Ranked concerns

| Rank in this track | Label | In plain words | Amount | It might be fine because | Sure? |
|---:|---|---|---:|---|---|
| 1 | QQQQQQQQQ | Turn Out Uniforms gave Petracco $200 during its contract. 110 days later Petracco introduced its $168,500 extension. *Round 2:* the firm has no ELEC annual statement on file for any year 2019–2025 | $200 gift; $168,500 extension | The contract was publicly bid, so the State's pay-to-play limits don't apply, and $200 is small | High on the facts |
| 2 | OOOOOOOOO | The auditor got two 2025 orders, $86,050 together, that no resolution I found names. Its 2025 orders reached $247,218 on a $175,000 contract | $86,050 | The orders may pay for the prior year's audit, or for work approved some other way | Medium |
| 3 | PPPPPPPPP | The engineer's orders passed every award I found in five of ten years | $324,081.57 in those years; $115,357.73 net over ten | Developer escrow and capital projects may pay the engineer outside the yearly contract | Medium |
| 4 | (see 9, Z) | Twenty-one sellers were each paid $250,000 or more with no agenda line that names them. Most are utilities, State-contract or co-op vendors | $15,131,013.10 (with PSE&G) | State and co-op contracts are approved in group resolutions that list no vendors | Medium |
| 5 | (context) | The engineer and the auditor have been re-hired without competition since at least 2011 and 2010 | $2,110,620 and $1,876,904 paid 2016–2026 | Allowed under N.J.S.A. 19:44A-20.5 with the certifications, which the resolutions recite | High on the facts |

## OOOOOOOOO. The auditor's two extra 2025 orders

**What the records show.**

- RES 289-24 (October 15, 2024) hired Nisivoccia, LLP as Registered Municipal Accountant for January 1 to December 31, 2025, "Not to exceed $175,000" (agenda line).
- Its main order, PO 25-00274, was paid $48,782.00 on April 1, 2025 (bill list p.1), $52,520.00 on July 15, 2025 (p.1) and $59,866.00 on March 17, 2026 (p.1): $161,168.00, inside the limit.
- Two more orders went to the same firm: **PO 25-01713, $53,550.00**, on the June 3, 2025 bill list (p.2, split $19,221.21 current fund and $34,328.79 water and sewer), and **PO 25-03779, $32,500.00**, on the November 17, 2025 bill list (p.1). Together $86,050.00.
- I found no 2025 agenda line, resolution or minutes page that awards Nisivoccia anything beyond the audit. The only other 2025 mentions are the auditor concurring in a balance cancellation (March 4, 2025 resolutions p.2) and the audit filing (July 1, 2025 minutes p.115).
- All 2025 orders: $247,218.00 against the $175,000 contract, $72,218.00 over.
- The same pattern is smaller in other years ([professional_orders_vs_awards.csv](../data/professional_orders_vs_awards.csv)): 2018 orders were $184,853.00 on a $153,805 award (two extra orders, 18-01901 $18,775 and 18-01436 $10,750).

**Why it matters.** A professional-services contract above the bid threshold needs a Board resolution and a published notice (N.J.S.A. 40A:11-5(1)(a)(i)). Extra work by the auditor itself also raises an independence question: the firm that checks the books shouldn't be doing much of the work it checks.

**Ordinary explanation.** The order year may not match the audit year. The 2019 orders equal the 2018 award to the cent ($153,805), which suggests orders sometimes pay the year before. The extra orders may be the end of the 2024 audit, the hourly health-withholding fix approved in RES 156-24 (June 6, 2024, no cap printed), budget help after the finance chief left in 2024 (see W), or a State-required report.

**How sure.** Medium. The payments are printed. What they paid for is not.

**What would settle it.** The two purchase orders and the invoices behind them ([OPRA request 1](#opra-requests)).

## PPPPPPPPP. The engineer's orders against its awards

**What the records show.**

- Every yearly contract since 2016 says "not to exceed $165,000.00 for general engineering services", charged to a current-fund account (for example RES 330-23, December 19, 2023 resolutions p.18–19).
- I added every other award that names Pennoni in the posted resolutions and funds certificates: a 2016 tax map survey ($18,982, RES 358-16), a 2019 traffic study ($24,500, RES 159-19, partly escrow), a 2019 water model ($92,500, RES 273-19, water capital fund), 2021 condemnation engineering ($25,000, November 4, 2021 resolutions p.41) and a 2022 drainage study ($85,000, RES 28-22).
- Orders grouped by the year on the purchase-order number, against those awards:

| Order year | Orders paid | Awards found | Over |
|---|---:|---:|---:|
| 2018 | $247,487.00 | $165,000.00 | $82,487.00 |
| 2019 | $373,954.60 | $282,000.00 | $91,954.60 |
| 2023 | $201,611.61 | $165,000.00 | $36,611.61 |
| 2024 | $226,550.32 | $165,000.00 | $61,550.32 |
| 2025 | $216,478.04 | $165,000.00 | $51,478.04 |
| **Five years** | | | **$324,081.57** |

- Other years ran under. Over 2016–2025 as a whole, orders were $2,011,339.73 against $1,895,982.00 in awards found: **$115,357.73 net over**.
- Almost every Pennoni order is charged to Public Works on the bill lists. The lists don't show the account.

**Ordinary explanation.** Likely. Township engineers usually also review developers' plans, paid from the developers' escrow deposits, and design capital projects paid from bond ordinances. Neither needs to fit inside the $165,000 general contract, and the awards for that work may not name the firm in a way I could search.

**How sure.** Medium. The order totals are computed from printed bill lists. The awards list may be incomplete.

**What would settle it.** The purchase orders with their account numbers, and any task orders or capital awards to Pennoni for those years ([OPRA request 2](#opra-requests)).

## QQQQQQQQQ. A uniform vendor's gift, then the extension

**What the records show.**

- ELEC's list of gifts to Board members (the project's spreadsheet `outside_All_Nutley_BoC_ELEC_Contributions.xlsx`, row 292) shows **TURN OUT UNIFORMS, INC**, a business, giving **$200** to **PETRACCO, ALPHONSE** on **October 2, 2025**.
- At that time the firm held the 2025 contract for police, dispatcher and crossing guard uniforms, up to $159,500 (RES 359-24, December 3, 2024, 5-0).
- On **January 20, 2026**, 110 days after the gift, **Petracco introduced** RES 11-26, a contract extension to Turnout Uniforms for 2026, up to **$168,500.00** (agenda p.3). It passed 5-0, Petracco voting yes (resolutions p.6).
- The Township paid the firm $57,642.50 in 2024 and $75,691.64 in 2025 ([vendor_spend_by_year.csv](../data/vendor_spend_by_year.csv)).

**Why it matters.** Under N.J.S.A. 19:44A-20.27(a), a business that gives to an officeholder who awards public contracts, and that received $50,000 or more in the year from public contracts, must file a yearly statement with ELEC. ELEC's rule goes further: N.J.A.C. 19:25-26.4(a) and ELEC's short form (Form BEsf, rev. January 2025) require a statement from every business that got $50,000 or more, even one that gave nothing. Turn Out Uniforms got more than $50,000 from Nutley alone in 2019, 2021, 2023, 2024 and 2025, and gave $200 in 2025. It also bears on the reason given for the award, which changed between the vote and the signed copy ([PPPP](../PARTY_COMMITTEES_AND_SOURCES.md)).

**Round 2: the ELEC check (December 29, 2026).** ELEC's yearly pay-to-play downloads for 2019–2025 (`P2P_<year>_BusinessEntities.csv`, `_Contracts.csv`, `_Contributions.csv` from elec.nj.gov) list no statement from Turn Out Uniforms, Turnout Uniforms or any other name containing "Turn Out" in any of the seven years. Every firm whose name contains "uniform" was checked. Uniform firms that did file include Bob's Uniform Shop and Aramark/Vestis, so uniform sellers do appear on the list. Paid on Nutley's bill lists in the years with no statement: 2019 $66,680.85, 2021 $60,739.98, 2023 $50,534.63, 2024 $57,642.50, 2025 $75,691.64 ([elec_statements_check.csv](../data/elec_statements_check.csv)). The October 2, 2025 gift falls in calendar 2025, whose statements were due in early 2026. The download holds 1,989 statements for 2025, filed up to March 30, 2026. ELEC didn't offer a 2026 file.

**Ordinary explanation.** The uniform contract was publicly bid (bids opened April 10, 2024, per PPPP). Publicly bid contracts are outside the State's pay-to-play limits, and $200 is under the $300 figure in Nutley's former gift ordinance (K, L, O). The gift may have been for a dinner ticket, and an extension of a bid contract usually goes to the same winner anyway.

**How sure.** High on the gift, the dates and the vote. Medium-high that no statement was filed: the download is ELEC's own list, but a statement filed under a name I didn't think of, or filed late after the download, would be missed.

**What would settle it.** A search of ELEC's filer list by the firm's address or federal ID, or a question to ELEC (OPRA request 9 below); the Business Entity Disclosure Certification and political contribution disclosure on file with the Township (OPRA request 3); and the bid tally (Letter 8).

## Round 2 (December 29, 2026)

Sources added in this round: ELEC's pay-to-play downloads for 2019–2025 ([elec_statements_check.csv](../data/elec_statements_check.csv), [elec_vs_bill_lists.csv](../data/elec_vs_bill_lists.csv), both made by [procurement_round2.py](procurement_round2.py)); the State Comptroller's notice rules; other towns' resolutions naming the same sellers; and the posted Nutley resolutions, bill lists and minutes already in the database.

| Rank in round 2 | Label | In plain words | Amount | It might be fine because | Sure? |
|---:|---|---|---:|---|---|
| 1 | PR1 | Pennoni's own ELEC statement reports a $150 gift to Mayor Scarpelli's re-election fund on Oct 27, 2022, while it held two no-bid Nutley contracts. 40 days later Scarpelli introduced its next no-bid contract, which says Pennoni certified it had made no reportable gifts | $150 gift; $165,000 contract | Small, openly reported by the firm; may be treated as not "reportable", or refunded | Medium-high on the facts; the legal effect is open |
| 2 | PR2 | Firms paid $50,000+ by Nutley with no ELEC statement in that year: F. Basso in 2020, PMC Associates in 2022, Turn-Out Fire & Safety in 2025 (plus Turn Out Uniforms, in QQQQQQQQQ) | $1,124,649.96; $93,512.48; $113,889.40 | Under the statute a firm that gave nothing need not file; only ELEC's rule asks for a short form | Medium |
| 3 | PR3 | The two garbage contracts ($4,692,000 in 2019; $8,219,500 in 2024) were over the State Comptroller's reporting limit. No posted record shows the Comptroller was told | $12,911,500 | The notice is emailed to the Comptroller and wouldn't usually be in the agenda papers | Low |
| 4 | PR4 | Police radio orders from PMC Associates above Nutley's $30,000 bid limit, with no vote naming the firm or a State contract number | $194,672.03 on four orders | PMC holds a State radio contract (A83900), which needs no bid | Medium on the facts; likely fine |

### PR1. Pennoni's gift to the mayor's fund, then its 2023 contract

**What the records show.**

- Pennoni Associates' ELEC annual statement for 2022 (filed March 29, 2023; `P2P_2022_Contributions.csv`) lists a contribution of **$150.00** on **October 27, 2022** to the **"Re-Election Fund of Dr. Joseph P. Scarpelli."** Joseph P. Scarpelli was a Nutley commissioner and the mayor at the time (member_terms; RES 341-22 names him "Mayor Joseph P. Scarpelli").
- On that date Pennoni held two Nutley contracts awarded without the fair-and-open process: the 2022 general engineering contract (RES 350-21, December 7, 2021, up to $165,000, January 1 to December 31, 2022) and the hydraulic or drainage study (RES 28-22, January 18, 2022, "Award of non-fair and open contract"; $85,000 per round 1).
- On **December 6, 2022**, 40 days after the gift, **Mayor Scarpelli introduced RES 341-22**, which gave Pennoni the 2023 contract "as a non-fair and open contract pursuant to the provisions of N.J.S.A. 19:44A-20.5", up to $165,000. Its recital says Pennoni "has completed and submitted a Business Entity Disclosure Certification which certifies that said corporation has not made any reportable contributions to a political or candidate committee in the Township of Nutley in the previous one year" (December 6, 2022 resolutions p.8).
- The gift isn't in the Township ELEC spreadsheet the project uses, which lists Scarpelli's itemized gifts from October 15 to November 7, 2022 but none from Pennoni. At $150, it was probably under the level at which a candidate has to name the giver.

**Why it matters.** N.J.S.A. 19:44A-20.5 bars a town from awarding a non-fair-and-open contract over $17,500 to a business that gave "a contribution that is reportable by the recipient" to the candidate committee of a sitting town official in the year before. It also bars a business holding such a contract from giving during the contract's term. The certification the resolution relies on says no such gift was made.

**Ordinary explanation.** It's $150, and Pennoni reported it itself, which isn't what someone hiding a gift would do. Whether a gift this small is "reportable by the recipient" (it may be reported only within an unnamed total) is a legal question I can't settle. The certification may have been signed by staff who didn't know of a branch office's gift, or the gift may have been refunded. The certification also speaks of "the Township of Nutley" committees, and a candidate committee's name doesn't show which office it serves. [PRISM_PEOPLE.md](../PRISM_PEOPLE.md) says "No gifts found" for Pennoni. That was right for the Township spreadsheet but is overtaken by this ELEC record.

**How sure.** Medium-high that the gift, its date and the award happened as stated (two official records). The ELEC entry's recipient name matches the mayor's, and his committee was raising money that month. Whether the law was broken is open.

**What would settle it.** Scarpelli's committee reports (ELEC Form R-1) for the 2022 quarter, to see whether the $150 was received and kept or refunded; Pennoni's Business Entity Disclosure Certification dated around November 2022 (OPRA request 5).

### PR2. Firms with no ELEC statement in a year they got $50,000+ from Nutley

**What the records show** ([elec_statements_check.csv](../data/elec_statements_check.csv)):

- **F. Basso Jr. Rubbish Removal** filed every year from 2019 to 2025 except **2020**, when Nutley paid it **$1,124,649.96**. Its other statements are short forms with no contracts listed, which ELEC's Form BEsf uses for "no contributions".
- **Philip M. Casciano Associates (PMC Associates)** filed for 2023, 2024 and 2025 but not **2022**, when Nutley paid it **$93,512.48**.
- **Turn-Out Fire & Safety** has no statement under that name for **2025**, when Nutley paid it **$113,889.40**.
- **Nisivoccia**, **Fire & Safety Services** (2020–2025) and PMC filed short forms with no contracts. Pennoni and the Inglesino firm filed full statements (see the table below).

**Ordinary explanation.** Likely for most of these. The statute (N.J.S.A. 19:44A-20.27(a)) requires a statement only from a firm that made a contribution. ELEC's rule and its short form ask every firm with $50,000 or more to file, but a firm that gave nothing and skipped the short form has, at most, missed paperwork. Basso's 2020 gap is the one worth a question because of the contract's size.

**How sure.** Medium. The names were matched by hand; a firm filing under a parent or a different name would be missed.

**What would settle it.** ELEC's records for these firms (OPRA request 9).

### PR3. Notice to the State Comptroller for the garbage contracts

**What the records show.**

- N.J.S.A. 52:15C-10 makes a town notify the Office of the State Comptroller (OSC) within 20 business days of awarding a contract above a threshold. That threshold was more than **$2,500,000** from July 1, 2020 ([Local Finance Notice 2020-14R](https://www.nj.gov/dca/dlgs/lfns/2020/2020-14R.pdf)), and more than **$3,000,000** from July 1, 2025 ([OSC notice, June 1, 2025](https://nj.gov/comptroller/about/work/contracting/docs/OSC_Threshold_Adjustment.pdf); [OSC reminder letter, August 26, 2026](https://www.nj.gov/comptroller/reports/2026/20260826.shtml)). I didn't confirm the 2015–2020 figure.
- **RES 247-19** (October 15, 2019) gave F. Basso the five-year garbage contract for **$4,692,000**. **RES 261-24** (September 17, 2024; also on the September 3 agenda as RES 238-24) gave it the next five years for **$8,219,500** ([garbage_contracts.csv](../data/garbage_contracts.csv)). Both are above every threshold that applied.
- No posted Township record mentions the Comptroller. A search of every page in the database for "Office of the State Comptroller" finds only the statute texts.
- OSC doesn't publish the notices it receives from towns. Its oversight page says it posts only COVID-19 recovery contracts ([OSC Public Contracting Oversight](https://nj.gov/comptroller/about/work/contracting/index.shtml)).

**Ordinary explanation.** Likely. Notices go to OSC by email or online form, and a town wouldn't normally put the confirmation in its agenda papers. Not finding it here shows nothing either way.

**How sure.** Low. This is a records gap, not evidence of a missed notice.

**What would settle it.** The notices and OSC's acknowledgements (OPRA requests 6 and 7). The 2024 award also went with $1,349,460 in carts that the resolution doesn't break out ([PURCHASING_AND_GRANTS.md](../PURCHASING_AND_GRANTS.md)), which OSC's review would have seen.

### PR4. Police radio orders from PMC Associates

**What the records show.**

- Philip M. Casciano Associates, Inc., d/b/a PMC Associates, 8 Crown Plaza, Suite 106, Hazlet, NJ 07730, is a manufacturers' representative for two-way radios. Jersey City's Res. 22-366 (May 11, 2022) says it "is in possession of State contract A83900" for radios ([Jersey City document 67667](https://cityofjerseycity.civicweb.net/document/67667/)). A 2026 Jersey City fact sheet cites "NJ State Contract 83900 - T0109" for a PMC purchase of Motorola radios ([document 450344](https://cityofjerseycity.civicweb.net/document/450344/)).
- Nutley paid PMC $544,983.71 from 2016 to 2026. Nearly all of it is charged to Public Safety, and $163,768.35 of it came in 2025 alone.
- Four orders were above Nutley's $30,000 bid limit (RES 237-17, to September 2025; [bid_limits.csv](../data/bid_limits.csv)): **19-00963 $42,416.97** (paid July 2, 2019, bill list p.2), **21-04012 $30,784.34** (October 4, 2022, p.2), **24-02918 $31,288.50** (November 21, 2024, p.2) and **24-04120 $90,182.22** (May 20, 2025, p.1). Together: $194,672.03.
- No agenda line, resolution or minutes page names PMC or Casciano. The yearly State-contract resolutions since 2017 name no vendor ([state_contract_resolutions.csv](../data/state_contract_resolutions.csv)). [TAX_DEALS_AND_RESERVES.md](../TAX_DEALS_AND_RESERVES.md) already ties order 24-04120 by timing to a $240,000 transfer to police spending on December 17, 2024.

**Ordinary explanation.** Likely. Radios bought under a State contract need no bid, and PMC has one. N.J.A.C. 5:34-7.29 calls for a governing-body resolution for State-contract buys above the bid limit, which Nutley seems to meet with blanket yearly resolutions that list no vendors. That practice is covered in findings 9 and Z.

**How sure.** Medium that the orders went through without a vote naming the firm. Likely fine on the law.

**What would settle it.** The four purchase orders with the State contract numbers on them (OPRA request 8).

### ELEC-reported Nutley amounts against the bill lists

ELEC's full statements list what each firm received from each public body. Pennoni lists one "Township of Nutley" line a year. The Inglesino firm lists "Township of Nutley – Special Development" (plus "Litigation Counsel" lines of $107.50 in 2019 and $473 in 2020), and separately the Nutley Board of Education ($82,620 to $210,749 a year, not counted below) and a small Nutley share of its joint insurance fund work (not counted). Bill lists are by payment year (corrected payments, [vendor_spend_by_year.csv](../data/vendor_spend_by_year.csv)).

| Year | Pennoni, ELEC | Pennoni, bill lists | Inglesino, ELEC | Inglesino, bill lists |
|---|---:|---:|---:|---:|
| 2019 | $289,758.00 | $273,180.47 | $236,893.35 | $247,830.55 |
| 2020 | $173,344.00 | $195,315.13 | $285,054.40 | $260,904.42 |
| 2021 | $193,497.00 | $186,509.50 | $203,631.00 | $240,852.72 |
| 2022 | $247,866.00 | $229,778.30 | $377,313.00 | $455,881.93 |
| 2023 | $190,619.00 | $230,567.80 | $165,716.50 | $185,549.42 |
| 2024 | $255,406.00 | $193,714.26 | $228,088.00 | $231,403.94 |
| 2025 | $281,497.00 | $265,214.21 | $527,736.40 | $525,877.13 |
| **2019–2025** | **$1,631,987.00** | **$1,574,279.67** | **$2,024,432.65** | **$2,148,300.11** |

- **Pennoni** reported **$57,707.33 more** than the bill lists show over seven years, and reported more than its $165,000 general contract in every year. That backs PPPPPPPPP: the firm's own filing says it took in more than the general contract each year. The other work can include the awards listed in PPPPPPPPP and developer escrow reviews, which may be paid from trust bill lists or by check outside the regular lists.
- **Inglesino** reported **$123,867.46 less** than the bill lists show. The yearly gaps change direction, so most of it is likely timing (bills approved in December, paid in January). The biggest gap is 2022: $377,313.00 reported against $455,881.93 paid. Some of the paid amount may be for matters the firm files under another Nutley line, or under the joint insurance fund.
- Neither comparison points to hidden payments. They do mean the ELEC figures can't be used as a check on the Township's totals to the dollar.

### The three sellers no vote names: what they sold

- **Fire & Safety Services, Ltd. ($707,014): a fire engine.** RES 261-19 (November 7, 2019, introduced by Petracco) approved a Pierce Enforcer pumper "and Related Accessories" for $593,676.65 through the H-GAC BUY co-op, naming Pierce Manufacturing. Funds came from capital ordinances 3408 ($200,000) and 3425 ($100,000) and two other accounts ($93,676.65 and $200,000) (November 7, 2019 resolutions p.8–9). Fire & Safety Services of South Plainfield is Pierce's New Jersey dealer ([Pierce dealer page](https://www.piercemfg.com/find-a-dealer/fire-safety-services-ltd)). Order 19-03577 was paid $357,038.05 on February 4, 2020 and $224,034.80 on October 6, 2020 (bill lists p.2): **$581,072.85, inside the $593,676.65 approved.** The rest, $125,940.76 over ten years, comes in smaller orders (from $1,327 to $26,570 a year), likely parts and service. **Looks normal.** One small question: $357,038.05 was paid three months after the award, which may have been a prepayment discount.
- **Advanced Enterprises Recycling ($725,905): the county's bulky-waste transfer station.** Already explained in [SUGGESTED_QUERIES_TESTED.md](../SUGGESTED_QUERIES_TESTED.md): 52 of its 68 bills are exact tons at the Essex County Utilities Authority's price. Confirmed this round: Essex County's solid waste plan names the Advanced Enterprises Recycling transfer station at 540 Doremus Avenue, Newark, as the county's designated site for bulky waste, under a contract with the ECUA ([Essex County ordinance](https://ecode360.com/ES1525/document/753188197.pdf)). Montclair hires the same firm (d/b/a DART) under the ECUA co-op (R-26-071, February 24, 2026, [Montclair](https://ecode360.com/documents/MO0769/public/753234474.pdf)). Payments are by the Department of Public Affairs. **Looks normal.** Nutley could still name the ECUA arrangement in a resolution, as Montclair does.
- **PMC Associates ($544,984): police radios.** See PR4.

### People behind employee gifts

Seventy-four individual gifts in the Township ELEC spreadsheet list an employer that matches a Township seller. Under N.J.S.A. 19:44A-20.7, a person's gift counts as the firm's only if that person owns or controls more than 10% of it. What the records show:

- **Name partners of the law firms** (Iacullo and Martino of Iacullo, Martino & Reinitz; O'Toole and Scrivo of O'Toole Scrivo) and **Thomas Greco** of Thomas Greco Publishing ("business owner") are almost certainly owners. Those gifts are already in [DONORS_AND_CERTIFICATIONS.md](../DONORS_AND_CERTIFICATIONS.md), [GIFT_LIMITS_AND_OVERSIGHT.md](../GIFT_LIMITS_AND_OVERSIGHT.md) and FINDINGS.
- **Turn Out Uniforms**: the only gift tied to a person there is Joseph Chiusolo, "salespersons", $250 to Tucci on February 12, 2016 (spreadsheet row 1115). Nothing shows him to be an owner, and the repo's business records don't name the firm's officers.
- **Atlantic Scale** (John McGuire, "office worker", $550 to Petracco 2023–2025): the firm was paid $392 to $1,262 a year. Not material.
- **New from ELEC's own business filings** (gifts the firms reported to Nutley members, 2019–2025): Neglia Engineering $225 (February 26, 2019) and $300 (January 29, 2020) to Tucci; Lite DePalma Greenberg $500 to Tucci (March 2, 2020); Bruno Associates $150 to Tucci (March 1, 2023) and $100 to Evans (May 16, 2023); Foundation Risk Partners (d/b/a Fairview Insurance Agency) $500 (July 18, 2023) and $300 (February 16, 2024) to Kelly. Also Antonelli Kantor, O'Toole Scrivo, Chasan Lamparello and Pennoni, all covered elsewhere or in PR1. Neglia's next Nutley award (RES 78-22, March 15, 2022) came more than a year later. Bruno Associates' first order is numbered 23-04238 (paid February 20, 2024, $2,236) and its Nutley payments stay under $17,500 a year. Lite DePalma and Foundation Risk Partners have no payments on the bill lists except one $3,500 order to a "Foundation" payee in 2019, which may be a different firm. **Nothing new above the $17,500 line**, other than PR1.

### Other patterns in the vendor table

Splitting orders under the bid limit, repeat orders and new firms are already tested in [near_limit_orders.csv](../data/near_limit_orders.csv), [neighboring_orders.csv](../data/neighboring_orders.csv), [back_to_back_orders.csv](../data/back_to_back_orders.csv), [repeat_orders_by_year.csv](../data/repeat_orders_by_year.csv) and [new_companies_hired.csv](../data/new_companies_hired.csv). Two of the neighboring pairs involve PMC (20-03375 with NJ Fire Equipment, $46,020.56 together; 23-04169 with East Coast Emergency Lighting, $39,090.72), both different sellers, so not splitting by one firm. I didn't find a new pattern worth a label this round.

## The vendor table

[vendor_spend_by_year.csv](../data/vendor_spend_by_year.csv) has one row for each of the 113 sellers in the database's vendor list, plus the joint insurance fund. It gives total paid per year from 2016 to 2026, the number of agenda resolutions whose text names the firm, and the award method those lines state (non-fair and open, fair and open, State contract, cooperative, emergency, bid, change order or extension). The method is read from the one-line agenda summaries, so "not stated" is common and does not mean no process was followed.

What it shows:

- **Non-fair and open firms, paid 2016–2026:** Delta Dental $3,508,500; the Inglesino law firm $2,942,299; Pennoni $2,110,620; Nisivoccia $1,876,904; Millennium Strategies $532,618; Piro Zinna $405,711; Edmunds GovTech $395,466; Scarinci & Hollenbeck $388,698; Thomas Greco Publishing $379,250; Topology $349,452; Viridian $332,833; Hendricks Appraisal $299,960.
- **Paid $250,000 or more with no agenda line naming the firm:** PSE&G, Advanced Enterprises Recycling ($725,905), Fire & Safety Services ($707,014), W.B. Mason ($680,226), Mobile Techtronics ($645,747), Philip M. Casciano / PMC Associates ($544,984), Waste Management ($541,202), A. Gingerelli Construction ($440,271), Amazon, Setcon, Flemington Ford, Wright National Flood Insurance, Morton Salt, Nielsen Ford, Coronis Health, Lombardy Overhead Doors, Viola Brothers ($312,176), TSUJ, CEMCO, Bobcat of North Jersey and Cliffside Body. Most of these are State-contract or co-op sellers approved in group resolutions that list no vendor (see [state_contract_resolutions.csv](../data/state_contract_resolutions.csv)), or are covered by findings 9, Z and the repeat-order table.
- **Joint insurance fund:** $16,811,279 over eleven years, paid as Suburban Essex JIF and later Suburban Metro JIF. Yearly totals run from $885,796 (2023) to $2,097,789 (2026). JIF membership is exempt from bidding, so this is context, not a finding. The broker who advises on it is the C. Walter Searle agency (K, M, SSSSSSSS).

## Pay-to-play: the yearly ELEC statement test

N.J.S.A. 19:44A-20.27 makes a business file a yearly statement with ELEC if it (a) got $50,000 or more in a calendar year from public contracts and (b) gave to an officeholder who awards contracts. *(Round 2 correction: ELEC's rule, N.J.A.C. 19:25-26.4(a), and its Form BEsf ask every business with $50,000 or more to file, using a short form when it gave nothing. See PR2.)* I matched every business gift in the ELEC spreadsheet (database table `campaign_vendor_matches`, business givers only) to the Township's payments in the year of the gift and the year before. Only one business clears $50,000 from Nutley alone: Turn Out Uniforms (QQQQQQQQQ). Gifts by a firm's employees count only if they are owners, officers or partners, which the spreadsheet doesn't say. Payments from other towns also count toward the $50,000, so this test can only find, not rule out.

## Checked, and it looks normal

- **Millennium Strategies (grant writing).** Its yearly orders roughly match its awards once the 2021–2023 disaster-reimbursement awards and change orders are added (for example 2022: $74,919.96 ordered, $75,000 awarded).
- **Delta Dental.** Orders stay under each year's limit ($355,000 to $375,000). Insurance is exempt from bidding.
- **Garbage, uniforms, legal limits, change orders.** Already covered by AA, RR, PP, 4 and NN.

- **Round 2.** Fire & Safety Services was paid for a fire engine approved by RES 261-19. Advanced Enterprises Recycling is the county's bulky-waste site. Nisivoccia, Fire & Safety Services, PMC (2023–2025) and F. Basso (except 2020) filed ELEC short forms saying they made no contributions. See Round 2.

## OPRA requests

All to the Township Clerk, Township of Nutley, One Kennedy Drive, Nutley, NJ 07110, under N.J.S.A. 47:1A-1 et seq. Use the State form; the fields it asks for are in the existing letters.

1. **Auditor's 2025 orders.** "Purchase orders 25-00274, 25-01713 and 25-03779 issued to Nisivoccia, LLP, with the invoices, vouchers and any engagement letter, proposal or resolution under which each was issued; and the same for purchase orders 18-01436 and 18-01901."
2. **Engineer's orders and accounts.** "For each purchase order issued to Pennoni Associates, Inc. numbered 18-, 19-, 23-, 24- or 25-, the purchase order showing the account charged, the invoice, and any task order, proposal or resolution authorizing the work; and the escrow ledger entries for any developer escrow charged for Pennoni's fees in 2018, 2019 and 2023 to 2025."
3. **Uniform contract.** "The bid tabulation for uniforms opened April 10, 2024; the contract and any extension documents for RES 150-24, RES 359-24 and RES 11-26; and any political contribution disclosure (N.J.S.A. 19:44A-20.26) or Business Entity Disclosure Certification submitted by Turn Out Uniforms, Inc. from 2024 to date."
4. **Professional service notices.** "The newspaper notices of award published under N.J.S.A. 40A:11-5(1)(a)(i) for the Township engineer and the Registered Municipal Accountant contracts for 2018 to 2027, with each firm's Business Entity Disclosure Certification and Determination of Value."

5. **Pennoni's 2023 certification.** "The Business Entity Disclosure Certification, political contribution disclosure (N.J.S.A. 19:44A-20.26) and Determination of Value submitted by or for Pennoni Associates, Inc. for RES 350-21, RES 28-22 and RES 341-22, and any correspondence about contributions by Pennoni Associates, Inc. or its principals from October 1, 2022 to December 31, 2022."
6. **Comptroller notices (to the Township).** "All notices, forms and correspondence sent to or received from the Office of the State Comptroller under N.J.S.A. 52:15C-10 about the solid waste collection contracts awarded by RES 247-19 (October 15, 2019) and RES 261-24 (September 17, 2024), including any acknowledgement, document request or review letter."
7. **Comptroller notices (to OSC).** To the Office of the State Comptroller, Records Custodian, P.O. Box 024, Trenton, NJ 08625: "Any post-award notice under N.J.S.A. 52:15C-10 received from the Township of Nutley, Essex County, from January 1, 2019 to date, with the date received and any acknowledgement or letter OSC sent in reply."
8. **Radio orders.** "Purchase orders 19-00963, 21-04012, 24-02918, 24-04120 and 25-04303 issued to Philip M. Casciano Associates, Inc. (PMC Associates), with the quotes, invoices and the State contract or cooperative contract number relied on for each, and any resolution authorizing them."
9. **ELEC statements.** To the Election Law Enforcement Commission, P.O. Box 185, Trenton, NJ 08625: "Business Entity annual statements (Form BE or BEsf), filed or late, for calendar years 2019 to 2025 by Turnout Uniforms, Inc. (also Turn Out Uniforms, Inc.), Turn-Out Fire & Safety, and F. Basso Jr. Rubbish Removal, Inc. for calendar 2020; and any notice ELEC sent those firms about a missing statement."

From ELEC (online, or by request to ELEC): Form BE annual statements filed by Turn Out Uniforms, Inc., Pennoni Associates, Inc., Nisivoccia LLP, Inglesino Taylor LLC and F. Basso Jr. Rubbish Removal, Inc. for 2019 to 2026. *(Round 2: the 2019–2025 lists were downloaded and checked; see QQQQQQQQQ, PR1, PR2. The 2026 list isn't out yet.)*

## Leads not closed

- **ELEC 2026.** ELEC has not published calendar-2026 statements, so whether Turn Out Uniforms files for 2026, the year of its extension, can't be checked yet.
- **Turn Out Uniforms' owners.** No NJ business record in the repo names its officers. The State business registry (paid search) or the firm's Business Entity Disclosure Certification would.
- **Whether the $150 to Scarpelli was "reportable" or refunded** (PR1). This needs his committee's reports and probably a legal opinion.
- **Comptroller notices** (PR3). OSC doesn't publish them; only records requests will answer this.
- **Pennoni's extra receipts.** ELEC shows Pennoni taking in $173,344 to $289,758 a year from Nutley against a $165,000 general contract. The escrow ledgers (OPRA request 2) would show how much was developer-funded.
- **Inglesino 2022.** The firm reported $78,568.93 less than the bill lists show for 2022. The firm's invoices by matter would show why. (A records request for its bills is among those the transparency track found unanswered.)
- **Who owns the engineer's and auditor's work.** Their contracts are renewed without competition. A request for proposals would show what the market charges.

## Limits

- Order years come from the purchase-order number and may not match the contract year.
- The award list for each firm is built from agenda lines and funds certificates; a resolution with an unreadable scan could be missing.
- The vendor table covers the firms in the database's vendor list (113 sellers, about $107 million), not every payee.
