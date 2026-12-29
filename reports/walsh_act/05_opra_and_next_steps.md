# 5. OPRA requests and next steps

Requests go to the Township Clerk under the Open Public Records Act (N.J.S.A. 47:1A-1 et seq.). Ask for the records by resolution number and date, and ask for electronic copies. ELEC records are public at elec.nj.gov. Items are ordered by the concern they test (`03`).

## A. Records requests

| # | Record | Custodian | Tests | Why |
|---|---|---|---|---|
| 1 | Business Entity Disclosure Certifications, Political Contribution Disclosure forms (N.J.S.A. 19:44A-20.26) and Chapter 271 forms for RES 305-23, RES 294-24, RES 296-23, RES 323-24, RES 361-24 and RES 8-25 | Township Clerk / Purchasing | C1 | Shows what each firm certified and who owns it (the 10% attribution rule) |
| 2 | Candidate-committee reports (R-1 / quarterly) and any refunds by the committees of Commissioners Petracco and Tucci, Oct 2023 – present; specifically ELEC rows 301, 316, 971, 972, 973, 1008 | ELEC (elec.nj.gov) | C1 | A refund within 60 days (19:44A-20.9) would cure the gift |
| 3 | The CFO's and auditor's explanation of RES 277-19, RES 309-23, RES 327-24 and RES 161-25; the appropriation-reserve schedules in the Annual Financial Statements for 2018, 2022, 2023, 2024; any Division of Local Government Services correspondence about them | CFO; Township auditor | C3 | Whether late transfers were lawful by another route |
| 4 | 777 Bloomfield Avenue: contract of sale, all amendments, appraisals, renovation scope and invoices, closing statement, deed, any Local Finance Board filings, and the clerk's roll call for each payment line (Jan 21, Apr 1, Jul 1, 2025; RES 271-24); the minutes of the two meetings missing from the repo | Clerk; CFO; Township attorney | C2 | Price vs appraisal; whether renovations would have required bidding; how the recusal was recorded; how the last $770,000 was paid (the 2025 audit shows it disbursed in 2025; corrected 2026-12-29) |
| 5 | For each contract in `change_orders_doubled.csv`: the original certification of anticipated value, each amendment's justification, and the certification of funds | Purchasing; CFO | C4 | Whether contracts were sized under $17,500 on purpose |
| 6 | PILOT and tax-abatement billing and receipts by financial agreement (On3 and others), 2019–2026; the reconciliation the 2024 audit asked for; how the school share is computed and paid | Tax Collector; CFO | C6 | The 2024 audit finding |
| 7 | Nutley Volunteer Emergency & Rescue Squad: the 2020 financial review and any later reports or agreements with the Township | Department of Public Safety | C7 | The review referred to in the 2020 statement |
| 8 | Closed-session minutes for 2023–2026 (released portions), especially those about 777 Bloomfield, labor counsel and tax appeals | Clerk | C2, C7 | 294 closed-session dates on record |
| 9 | What the 18 "MAURO TUCCI" lines in the Parks column are (e.g. retiree benefit reimbursement), with the authorizing policy | CFO / Payroll | C10 | Resolve a name match |
| 10 | Closing statements and trust-account records for the 2016 payments to Piro Zinna Cifelli ($3,432,595.12 on 2016-10-18; $903,634 on 2016-06-21) | CFO; Township attorney | C10 | Confirm they were real-estate closings |
| 11 | Annual Financial Statements, user-friendly budgets and Best Practices Inventory responses, 2016–2026 | CFO; [DLGS](https://www.nj.gov/dca/dlgs/) | C8, C9 | Budget-to-actual, surplus and reserve detail not on bill lists |
| 12 | Bid tabulations for the 17 one-bidder awards in `bid_actions.csv`, and plan-holder lists | Purchasing | C4 | Why only one bidder |
| 13 | The 2025 auditor's management letter behind recommendation #2 ("adherence to public contracts law") | Auditor; CFO | C9 | Which contracts prompted it |
| 14 | Montillo Electric LLC: bid documents, contractor's statement of ownership, and the change orders and extensions for RES 136-24, RES 278-24 and RES 278-26 | Purchasing | C5 | Ownership; why the generator contract was extended |
| 15 | Statements of Financial Interest of each commissioner (Local Finance Board) | DCA / LFB | C2, C5 | Disclosed business interests |

## B. Next steps for the research

1. **File items 1–4 first.** They test the two strongest concerns.
2. **Check ELEC directly** for refunds and for gifts to party committees (they no longer bar awards but show the relationship).
3. **Add the Annual Financial Statements** to `data/` so budget-to-actual and reserve lapses can be measured, not inferred from bill lists.
4. **Extend the firms list** in `report_walsh_act_checks.py` with every professional appointee in the reorganization resolutions, then rerun.
5. **Consider a complaint only after the records are in.** If refunds are absent, pay-to-play questions go to ELEC and the Division of Local Government Services; LGEL questions to the Local Finance Board; procurement questions to the [Office of the State Comptroller](https://www.nj.gov/comptroller/) (which takes tips). That is a decision for the repo owner, not this report.
6. **Charter options.** If the research leads to a question about the form itself, the Faulkner Act lets voters elect a charter study commission (N.J.S.A. 40:69A-1 et seq.). See `02` §A.3 for towns that changed.

## C. Round 2 additions (Dec 29, 2026)

These add to section A; items 1–15 still stand. See `06_round2_deep_dives.md` and `07_concerns_update.md`.

| # | Record | Ask | Round-2 concern | Why |
|---|---|---|---|---|
| 16 | For RES 277-19, RES 1-21 (and rescinded RES 316-20), RES 98-22, RES 309-23, RES 327-24, RES 161-25 and RES 83-26: the CFO's request memo, the certification that each receiving reserve was "insufficient", and any DLGS approval or correspondence; the signed copy of RES 285-21 (Nov 4, 2021; $280,000 of 2020 reserves to the fund), which is online only as read into the minutes (updated 2026-12-29: the resolution was found) | CFO; Clerk; DLGS | Rank 1 | Whether the sweeps into the Capital Improvement Fund had a lawful basis |
| 17 | Why RES 309-23 moved $1,500,000 while the 2023 audit's reserve schedule shows $1,412,025 (p.101) and its Capital Improvement Fund schedule credits $1,709,000 from 2022 reserves (C-6, p.116) | CFO; auditor | Rank 1 | Reconcile the three figures and find the source of the other $209,000 (corrected 2026-12-29) |
| 18 | 777 Bloomfield closing statement (Dec 1, 2025), the wire or check for the final ~$770,000, any escrow agreement, mortgage, lien or performance bond protecting payments made before title, the title-insurance policy, and the Guardian Title Services invoice and voucher for P.O. 25-04024 ($24,442.00, paid Dec 2, 2025; added 2026-12-29) | CFO; Township attorney | Rank 3 | How the last $770k was paid (the 2025 audit's C-3, p.113, shows it disbursed in 2025); what secured $9.03M paid before title (updated 2026-12-29) |
| 19 | PO 26-04166 ($15,000 to 777 Nutley, LLC, Dec 1, 2026 bill list) and PO 26-00157 ($1,750, Feb 3, 2026) with backup | Purchasing; CFO | Rank 3 | Purpose of post-closing payments to the seller |
| 20 | The supplemental debt statement for the installment purchase (N.J.S.A. 40A:12-5) and the BAN closing documents for the $8,000,000 note of Mar 14, 2025 and its renewal | CFO | Rank 3 | Debt compliance; whether the lease covers interest |
| 21 | Minutes (or recordings) of Mar 18, 2025 and Sep 2, 2025 | Clerk | Rank 3 | They approved $955,634 and $762,366 to 777 Nutley, LLC |
| 22 | The Prism / PB Nutclif Master settlement under RES 141-25 and the settlement document under RES 144-25 ($177,996.71; the resolution shows it is a refund to PB Nutclif of escrow charges an appeals board found improper, plus escrow balances), with the invoices that were charged to the escrow (updated 2026-12-29) | Township attorney; Clerk | Rank 4 | Terms, data-center use, PILOT effect |
| 23 | Inglesino, Webster, Wyciskala & Taylor invoices 2022–2026 by matter | CFO | Rank 4 | About $2.89M paid since 2016 |
| 24 | Any contract or purchasing agreement with Nutley Park ShopRite, and what the purchases were for | Purchasing | Rank 10 | Gifts to all five commissioners; yearly spend sometimes above $17,500 |

### Next steps added in round 2
- Item 2 above is partly answered: ELEC's live data (pulled Dec 29, 2026) shows no refund or adjustment for the C1 gifts. The R-1 PDFs remain worth getting.
- Done 2026-12-29: the 2025 audit's cash analysis (C-3, p.113) and deferred-charges schedule (C-4, p.114) show Ord. 3574's $9.8M disbursed in 2025. Read from the stored page text; the PDFs themselves are not in the repo.
- Pull NJ business-formation records for 777 Nutley, LLC, 413 Nutley, LLC, Viridian and Montillo Electric (paid service) and ELEC Business Entity Annual Disclosures (Form BE) for the three law/architecture firms.
