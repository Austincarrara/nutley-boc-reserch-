# Contracts, procurement and vendors

Procurement track, researched December 28, 2026, from the database restored from `seed/` and the Township's posted agendas, resolutions, minutes and bill lists. Tables: [vendor_spend_by_year.csv](../data/vendor_spend_by_year.csv) and [professional_orders_vs_awards.csv](../data/professional_orders_vs_awards.csv), both made by [procurement_tables.py](procurement_tables.py). "Not found" means not found in the posted records. It does not show that a record doesn't exist.

These are documented anomalies and open questions about public records, not accusations. Each one lists an ordinary explanation and the record that would settle it.

## Executive summary

- **The money.** The 113 firms that sell to the Township were paid $107,091,516.53 on the bill lists from 2016 to 2026 (corrected payments, as in the main build). Ten firms took $57,606,794.58 of it, 54%. The largest seller is the joint insurance fund ($16,811,279), then the garbage hauler ($13,967,285).
- **Long no-bid professional contracts.** The Township engineer (Pennoni Associates) has been hired every year since at least 2011 under "non-fair and open" contracts, at the same $165,000 limit each year. The auditor (Nisivoccia) has held the audit since at least 2010. The law allows this when the contract is advertised after the award and the firm files its gift forms. It still means that for 16 or more years no other engineering or audit firm was asked for a price in any record I found.
- **Three new findings** (ranked below): two firms whose orders ran past every award I could find for them, and one vendor gift to the commissioner who then introduced that vendor's contract extension.
- **Most other procurement questions were already in the report.** Emergency purchases (8, N, U, W), no-bid legal work (4, R, S), gifts from contractors (1, K, M), purchases not named in any vote (9, Z), change orders and loose limits (NN, QQ, RR, SS), and the heating contractor (QQQQQQQQ, RRRRRRRR) are covered elsewhere. I did not repeat them.

## Ranked concerns

| Rank in this track | Label | In plain words | Amount | It might be fine because | Sure? |
|---:|---|---|---:|---|---|
| 1 | QQQQQQQQQ | Turn Out Uniforms gave Petracco $200 during its contract. 110 days later Petracco introduced its $168,500 extension | $200 gift; $168,500 extension | The contract was publicly bid, so the State's pay-to-play limits don't apply, and $200 is small | High on the facts |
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

**Why it matters.** Under N.J.S.A. 19:44A-20.27, a business that receives $50,000 or more in a year from public contracts and gives to an officeholder who awards contracts must file a yearly statement with ELEC. Turn Out Uniforms crossed $50,000 from Nutley alone in 2024 and 2025. Whether it filed can be checked on ELEC's site. It also bears on the reason given for the award, which changed between the vote and the signed copy ([PPPP](../PARTY_COMMITTEES_AND_SOURCES.md)).

**Ordinary explanation.** The uniform contract was publicly bid (bids opened April 10, 2024, per PPPP). Publicly bid contracts are outside the State's pay-to-play limits, and $200 is under the $300 figure in Nutley's former gift ordinance (K, L, O). The gift may have been for a dinner ticket, and an extension of a bid contract usually goes to the same winner anyway.

**How sure.** High on the gift, the dates and the vote. Whether the ELEC statement exists is unknown.

**What would settle it.** ELEC's 2026 annual Business Entity statement list for Turn Out Uniforms, Inc. (online at elec.nj.gov; my fetch of that site got a 403, so it needs a person in a browser), and the bid tally (Letter 8).

## The vendor table

[vendor_spend_by_year.csv](../data/vendor_spend_by_year.csv) has one row for each of the 113 sellers in the database's vendor list, plus the joint insurance fund. It gives total paid per year from 2016 to 2026, the number of agenda resolutions whose text names the firm, and the award method those lines state (non-fair and open, fair and open, State contract, cooperative, emergency, bid, change order or extension). The method is read from the one-line agenda summaries, so "not stated" is common and does not mean no process was followed.

What it shows:

- **Non-fair and open firms, paid 2016–2026:** Delta Dental $3,508,500; the Inglesino law firm $2,942,299; Pennoni $2,110,620; Nisivoccia $1,876,904; Millennium Strategies $532,618; Piro Zinna $405,711; Edmunds GovTech $395,466; Scarinci & Hollenbeck $388,698; Thomas Greco Publishing $379,250; Topology $349,452; Viridian $332,833; Hendricks Appraisal $299,960.
- **Paid $250,000 or more with no agenda line naming the firm:** PSE&G, Advanced Enterprises Recycling ($725,905), Fire & Safety Services ($707,014), W.B. Mason ($680,226), Mobile Techtronics ($645,747), Philip M. Casciano / PMC Associates ($544,984), Waste Management ($541,202), A. Gingerelli Construction ($440,271), Amazon, Setcon, Flemington Ford, Wright National Flood Insurance, Morton Salt, Nielsen Ford, Coronis Health, Lombardy Overhead Doors, Viola Brothers ($312,176), TSUJ, CEMCO, Bobcat of North Jersey and Cliffside Body. Most of these are State-contract or co-op sellers approved in group resolutions that list no vendor (see [state_contract_resolutions.csv](../data/state_contract_resolutions.csv)), or are covered by findings 9, Z and the repeat-order table.
- **Joint insurance fund:** $16,811,279 over eleven years, paid as Suburban Essex JIF and later Suburban Metro JIF. Yearly totals run from $885,796 (2023) to $2,097,789 (2026). JIF membership is exempt from bidding, so this is context, not a finding. The broker who advises on it is the C. Walter Searle agency (K, M, SSSSSSSS).

## Pay-to-play: the yearly ELEC statement test

N.J.S.A. 19:44A-20.27 makes a business file a yearly statement with ELEC if it (a) got $50,000 or more in a calendar year from public contracts and (b) gave to an officeholder who awards contracts. I matched every business gift in the ELEC spreadsheet (database table `campaign_vendor_matches`, business givers only) to the Township's payments in the year of the gift and the year before. Only one business clears $50,000 from Nutley alone: Turn Out Uniforms (QQQQQQQQQ). Gifts by a firm's employees count only if they are owners, officers or partners, which the spreadsheet doesn't say. Payments from other towns also count toward the $50,000, so this test can only find, not rule out.

## Checked, and it looks normal

- **Millennium Strategies (grant writing).** Its yearly orders roughly match its awards once the 2021–2023 disaster-reimbursement awards and change orders are added (for example 2022: $74,919.96 ordered, $75,000 awarded).
- **Delta Dental.** Orders stay under each year's limit ($355,000 to $375,000). Insurance is exempt from bidding.
- **Garbage, uniforms, legal limits, change orders.** Already covered by AA, RR, PP, 4 and NN.

## OPRA requests

All to the Township Clerk, Township of Nutley, One Kennedy Drive, Nutley, NJ 07110, under N.J.S.A. 47:1A-1 et seq. Use the State form; the fields it asks for are in the existing letters.

1. **Auditor's 2025 orders.** "Purchase orders 25-00274, 25-01713 and 25-03779 issued to Nisivoccia, LLP, with the invoices, vouchers and any engagement letter, proposal or resolution under which each was issued; and the same for purchase orders 18-01436 and 18-01901."
2. **Engineer's orders and accounts.** "For each purchase order issued to Pennoni Associates, Inc. numbered 18-, 19-, 23-, 24- or 25-, the purchase order showing the account charged, the invoice, and any task order, proposal or resolution authorizing the work; and the escrow ledger entries for any developer escrow charged for Pennoni's fees in 2018, 2019 and 2023 to 2025."
3. **Uniform contract.** "The bid tabulation for uniforms opened April 10, 2024; the contract and any extension documents for RES 150-24, RES 359-24 and RES 11-26; and any political contribution disclosure (N.J.S.A. 19:44A-20.26) or Business Entity Disclosure Certification submitted by Turn Out Uniforms, Inc. from 2024 to date."
4. **Professional service notices.** "The newspaper notices of award published under N.J.S.A. 40A:11-5(1)(a)(i) for the Township engineer and the Registered Municipal Accountant contracts for 2018 to 2027, with each firm's Business Entity Disclosure Certification and Determination of Value."

From ELEC (online, or by request to ELEC): Form BE annual statements filed by Turn Out Uniforms, Inc., Pennoni Associates, Inc., Nisivoccia LLP, Inglesino Taylor LLC and F. Basso Jr. Rubbish Removal, Inc. for 2019 to 2026.

## Leads not closed

- **ELEC's pay-to-play lists.** The fetch of elec.nj.gov's pay-to-play pages got a 403 (a bot check). The Form BE statements for the vendors above need someone to look them up in a browser.
- **What the unnamed sellers sold.** Fire & Safety Services ($707,014), Advanced Enterprises Recycling ($725,905) and Philip M. Casciano / PMC Associates ($544,984) are never named in an agenda line. The vouchers would say what for.
- **NJ Comptroller notices.** A contract over $2,000,000 must be reported to the State Comptroller within 20 business days of award (N.J.S.A. 52:15C-10). The garbage contract would qualify. I couldn't check the Comptroller's records.
- **Who owns the engineer's and auditor's work.** Their contracts are renewed without competition. A request for proposals would show what the market charges.

## Limits

- Order years come from the purchase-order number and may not match the contract year.
- The award list for each firm is built from agenda lines and funds certificates; a resolution with an unreadable scan could be missing.
- The vendor table covers the firms in the database's vendor list (113 sellers, about $107 million), not every payee.
